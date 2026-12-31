"""Follows dots through frames sent to it. One process, one model, one run at a time.

worker.py WEIGHTS [cuda|cpu]. Everything is little-endian.

In:   R  run u32, wide u32, high u32, hd u32, fps f32, dots u32, then per dot: group u32, first u32, last u32, x f32, y f32
         A new run. The one before it, if unfinished, is dropped. A group is dots on one thing, side by side, with the
         same `first` and `last`: the run's frames it is followed on. x, y: pixels of the frame, 0, 0 its very corner.
      F  the run's next frame, as yuv420p, `wide` x `high`, both even
      G  group u32, n u32, then x f32, y f32 for each of the run's first n frames: roughly where that thing goes
      E  no more frames
Out:  A  ready
      W  run u32, first u32, frames u32, dots u32, then the dots' numbers u32, then x, y, score f32 for each frame's dots
      D  run u32, all of it is sent
      X  length u32, what went wrong

The model sees 512 x 384 pixels, too few for a small thing in a whole frame. So every group gets a close-up that moves,
turns and grows with it. The thing then hardly changes in the model's eyes, which keeps the dots from sliding.
"""

import queue
import struct
import sys
import threading

import numpy as np
import torch
import torch.nn.functional as F

from model import HIGH, STEP, STRIDE, WIDE, WINDOW, Model

GRID, GRID_EVERY = 5, 12  # helper dots all over the close-up show the model how the rest moves. New ones every 12 windows
SURE = 0.6
FEW = 0.25  # fewer of its dots seen than this, and a thing counts as lost
LIKE = 1.25  # how much more like the thing the best place must be than the second best, to look there when searching
HARD = 4000 / 1080  # how hard things speed up, in frame heights a second a second: how much room a close-up leaves


def read(inbox, newest):
    """Reads ahead, so frames arrive while the graphics card works."""
    pipe, size = sys.stdin.buffer, 0

    def take(n):
        b = pipe.read(n)
        if len(b) != n:
            raise EOFError
        return b

    try:
        while True:
            tag = take(1)
            if tag == b"R":
                run, wide, high, hd, fps, n = struct.unpack("<IIIIfI", take(24))
                kind = np.dtype([("group", "<u4"), ("first", "<u4"), ("last", "<u4"), ("x", "<f4"), ("y", "<f4")])
                dots = np.frombuffer(take(20 * n), kind)
                size, newest[0] = wide * high * 3 // 2, run
                guides = {}
                inbox.put(("R", run, (wide, high, hd, fps, dots, guides)))
            elif tag == b"G":
                group, n = struct.unpack("<II", take(8))
                guides[group] = np.frombuffer(take(8 * n), "<f4").reshape(-1, 2).astype(np.float64)
            elif tag == b"F":
                inbox.put(("F", newest[0], take(size)))
            elif tag == b"E":
                inbox.put(("E", newest[0], None))
    except EOFError:
        newest[0] = None
        inbox.put(("Q", None, None))


def say(tag, *parts):
    out = sys.stdout.buffer
    out.write(tag + b"".join(p if isinstance(p, bytes) else struct.pack("<I", p) for p in parts))
    out.flush()


class Film:
    """The last frames, on the graphics card, with a half and a quarter size for close-ups that show much at once."""

    def __init__(s, wide, high, hd, device):
        s.wide, s.high, s.device = wide, high, device
        kr, kb = (0.2126, 0.0722) if hd else (0.299, 0.114)
        kg = 1 - kr - kb
        k = 2 / 255
        y, c = k * 255 / 219, k * 255 / 224
        s.mix = torch.tensor([[y, 0, c * 2 * (1 - kr)], [y, -c * 2 * (1 - kb) * kb / kg, -c * 2 * (1 - kr) * kr / kg], [y, c * 2 * (1 - kb), 0]], device=device)
        s.base = s.mix @ torch.tensor([16.0, 128.0, 128.0], device=device) + 1
        s.sizes = []

    def add(s, frames):
        w, h, n = s.wide, s.high, len(frames)
        raw = torch.frombuffer(bytearray(b"".join(frames)), dtype=torch.uint8).view(n, -1).to(s.device).float()
        y, uv = raw[:, : w * h].view(n, 1, h, w), raw[:, w * h :].view(n, 2, h // 2, w // 2)
        new = []
        for i in range(4):
            new.append((y, uv))
            y = F.avg_pool2d(y, 2)
            if i:
                uv = F.avg_pool2d(uv, 2)
        s.sizes = [tuple(torch.cat([a[-WINDOW:], b]) for a, b in zip(o, m)) for o, m in zip(s.sizes, new)] if s.sizes else new

    def __len__(s):
        return s.sizes[0][0].shape[0]

    def close_up(s, frames, view):
        """The close-ups `view` `[n, 4]` (a, b, x, y: see `spot`) of the kept frames `frames`, for the model."""
        zoom = float(torch.hypot(view[:, 0], view[:, 1]).max())
        i = min(max(int(np.floor(np.log2(max(zoom, 1e-6)) + 0.35)), 0), 3)
        at = torch.stack(torch.meshgrid(torch.arange(WIDE, device=s.device) + 0.5, torch.arange(HIGH, device=s.device) + 0.5, indexing="xy"), -1)
        at = spot(view[:, None], at.reshape(1, -1, 2)).view(-1, HIGH, WIDE, 2) * torch.tensor([2 / s.wide, 2 / s.high], device=s.device) - 1
        yuv = torch.cat([F.grid_sample(p[frames], at, mode="bilinear", padding_mode="border", align_corners=False) for p in s.sizes[i]], 1)
        return torch.einsum("cd,ndhw->nchw", s.mix, yuv) - s.base[:, None, None]


def spot(view, at):
    """A place in the close-up, in the frame. The view's middle is at x, y, and a, b turn and scale."""
    x, y = at[..., 0] - WIDE / 2, at[..., 1] - HIGH / 2
    a, b = view[..., 0], view[..., 1]
    return torch.stack([a * x - b * y + view[..., 2], b * x + a * y + view[..., 3]], -1)


def unspot(view, at):
    x, y = at[..., 0] - view[..., 2], at[..., 1] - view[..., 3]
    a, b = view[..., 0], view[..., 1]
    d = a * a + b * b
    return torch.stack([(a * x + b * y) / d + WIDE / 2, (a * y - b * x) / d + HIGH / 2], -1)


def moved(home, at, score, was, slack):
    """The move, turn and growth most dots agree on: a, b, x, y of the thing's middle, and whether any dot was seen.

    `home` `[n, 2]` is where the dots began, from the thing's middle. It works as `agreed` in core/paint.blood does.
    """
    on = score >= SURE
    if on.sum() < max(len(on) * 0.1, 1):
        return was, False
    p, q = home[on], at[on]
    a, b, x, y = was
    fit = np.array([a, b, x, y], np.float64)
    guess = lambda f: np.stack([f[0] * p[:, 0] - f[1] * p[:, 1] + f[2], f[1] * p[:, 0] + f[0] * p[:, 1] + f[3]], 1)
    fit[2:] += np.median(q - guess(fit), 0)
    for _ in range(3):
        off = np.hypot(*(guess(fit) - q).T)
        keep = off <= max(2.5 * np.median(off), slack)
        u, v = p[keep], q[keep]
        mu, mv = u.mean(0), v.mean(0)
        u, v = u - mu, v - mv
        d = (u * u).sum()
        if d > 1e-6 and len(u) > 2:
            fit[0], fit[1] = (u * v).sum() / d, (u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]).sum() / d
        fit[2:] = mv - [fit[0] * mu[0] - fit[1] * mu[1], fit[1] * mu[0] + fit[0] * mu[1]]
    return fit, True


class Group:
    """One thing being followed."""

    def __init__(s, ids, dots, high, fps, device):
        s.ids, s.first, s.last, s.device = ids, int(dots["first"][0]), int(dots["last"][0]), device
        s.start = np.stack([dots["x"], dots["y"]], 1).astype(np.float64)
        s.middle = (s.start.min(0) + s.start.max(0)) / 2
        s.home = s.start - s.middle
        half = np.abs(s.home).max(0) + 4
        # Room round the thing: some to recognise it by, and for how far it can get in a step beyond where it is expected.
        s.room = 0.5 * HARD * high * (STEP / fps) ** 2
        s.zoom = max(max(half[0] * 1.35, half[0] + s.room) * 2 / WIDE, max(half[1] * 1.35, half[1] + s.room) * 2 / HIGH, 0.2)
        s.close = min(s.zoom, high / HIGH)
        # Before anything is known of how it moves, a wide look.
        s.wide = min(s.close * 3.5, max(high / HIGH, s.close))
        s.zoom, s.known = s.close, {}  # what the dots look like, from each distance
        s.fits = {}  # frame -> a, b, x, y
        s.views = {}  # frame -> the close-up it was seen in
        s.levels = s.looks = s.state = s.helpers = s.age = None
        s.good = s.guide = None

    def expect(s, frames):
        """Where the thing should be on frames not looked at yet: by its guide, or else it goes on as it went."""
        if s.good is None:
            here, at, rate = np.array([1.0, 0.0, *s.middle]), s.first, np.zeros(4)
        else:
            at, here, rate = s.good
        out = []
        for f in frames:
            n = max(f - at, 0)
            # Out of sight it slowly comes to rest. Turning and growing are guesses that go wrong sooner.
            far, near = (1 - 0.98**n) / 0.02, min(n, 8)
            c = complex(*here[:2]) * np.exp((rate[0] + 1j * rate[1]) * near)
            to = here[2:] + rate[2:] * far
            if s.guide is not None and n > 0:
                to = here[2:] + s.guide[min(f, len(s.guide) - 1)] - s.guide[min(at, len(s.guide) - 1)]
            out.append(np.array([c.real, c.imag, *to]))
        return out

    def learn_pace(s, at0, fits, seen):
        """Remembers the last frame it was well seen on, and how it moved there."""
        solid = [i for i, k in enumerate(seen) if k >= 0.5]
        if not solid:
            return
        i = solid[-1]
        run = [j for j in solid if i - 6 <= j]
        rate = s.good[2] if s.good is not None else np.zeros(4)
        if len(run) > 2:
            j = run[0]
            c = complex(*fits[i][:2]) / complex(*fits[j][:2])
            rate = np.array([np.log(abs(c)), np.angle(c), *(fits[i][2:] - fits[j][2:])]) / (i - j)
        s.good = at0 + i, fits[i], rate

    def view(s, fit):
        return [fit[0] * s.zoom, fit[1] * s.zoom, fit[2], fit[3]]


@torch.inference_mode()
def window(model, film, groups, at0, have, slack):
    """Follows every group through one window of 16 frames, the last `have` of which are real."""
    device, first_kept = film.device, at0 - (film.at - len(film))
    real = [min(first_kept + i, len(film) - 1) for i in range(WINDOW)]
    # A thing that has just begun is looked at from further away first, to learn where it goes.
    begun = [g for g in groups if not g.fits]
    for g in begun:
        g.zoom = g.wide
    if begun:
        fresh(model, film, [(g, [np.array([1.0, 0.0, *g.middle])] * WINDOW) for g in begun], real, at0)
        for g in begun:
            fits, _ = settle(g, at0, have, slack)
            g.stamps = stamps(g)
            g.zoom, g.levels, g.fits = g.close, None, {at0 + i: f for i, f in enumerate(fits)}
    # Look at what hasn't been looked at.
    wants = []
    for g in groups:
        if g.levels is None:
            wants.append((g, 0, [g.fits[at0 + i] for i in range(WINDOW)]))
            g.fits, g.state, g.helpers = {}, None, None
        else:
            wants.append((g, WINDOW - STEP, g.expect(range(at0 + WINDOW - STEP, at0 + WINDOW))))
    look(model, film, wants, real)
    solve(model, groups, at0)
    # The thing went further than expected: look again, now knowing where to.
    for tries in range(2):
        again = []
        for g in groups:
            fits, _ = settle(g, at0, have, slack)
            off = max((np.hypot(*(fits[i][2:] - g.view_of[i][2:])) for i in range(have)), default=0)
            bent = max((abs(np.angle(complex(*fits[i][:2]) / complex(*g.view_of[i][:2]))) for i in range(have)), default=0)
            solid = np.flatnonzero(g.ok)
            missed = len(solid) and not g.ok[solid[0] : solid[-1]].all()
            if off > g.room * 0.5 + g.zoom * 24 or bent > 0.35 or missed and not tries:
                again.append((g, 0, fits))
        if not again:
            break
        look(model, film, again, real, True)
        solve(model, [g for g, _, _ in again], at0)
    # Lost, or lost before: look where it should be, then search the whole picture for it.
    for g in groups:
        fits, share = settle(g, at0, have, slack)
        if share >= FEW:
            continue
        kept = g.levels, g.shown, g.view_of, g.state, g.helpers, g.age
        there = g.expect(range(at0, at0 + WINDOW)) if g.good else fits
        for where in (lambda: there, lambda: search(model, film, g, there, real, at0, have)):
            there = where()
            if there is None:
                break
            fresh(model, film, [(g, there)], real, at0)
            _, share = settle(g, at0, have, slack)
            if share >= FEW:
                break
        if share < FEW:
            g.levels, g.shown, g.view_of, g.state, g.helpers, g.age = kept
    for g in groups:
        fits, _ = settle(g, at0, have, slack, True)
        for i in range(have):
            g.fits[at0 + i] = fits[i]
        for f in [f for f in g.fits if f < at0]:
            del g.fits[f]


def search(model, film, g, there, real, at0, have):
    """Finds the thing anywhere in the picture by its look: where it is on every frame of the window, or None."""
    frames = [i for i in range(have - 1, max(g.first - at0, 0) - 1, -5)][:3]
    # As big and as turned as it was last, as it was at the start, and between.
    last = complex(*there[have - 1][:2])
    ways = [last] if 0.75 < abs(last) < 1.35 and abs(np.angle(last)) < 0.4 else [last, np.sqrt(last), 1 + 0j]
    # The newest frame says whether it is back. The two before it are only searched if it is.
    (new, at), way = max(((hunt(model, film, g, way, [real[frames[0]]])[0], way) for way in ways), key=lambda t: t[0][0])
    if new < LIKE:
        return None
    found = [(new, frames[0], at)] + [(s, i, p) for (s, p), i in zip(hunt(model, film, g, way, [real[i] for i in frames[1:]]), frames[1:])]
    top = max(found, key=lambda f: f[0])
    good = sorted((i, p) for s, i, p in found if s >= LIKE and np.hypot(*(p - top[2])) <= abs(i - top[1]) * film.wide / 60) or [top[1:]]
    x, y = (np.interp(range(WINDOW), [i for i, _ in good], [p[k] for _, p in good]) for k in (0, 1))
    return [np.array([way.real, way.imag, x[i], y[i]]) for i in range(WINDOW)]


def hunt(model, film, g, way, frames):
    """On each frame, the place most like the thing, and how much more so than the next best place."""
    a, b = way.real * g.wide, way.imag * g.wide
    # Close-ups side by side, turned and scaled as the thing was, that cover the whole picture.
    turn = lambda x, y: (a * x - b * y + film.wide / 2, b * x + a * y + film.high / 2)
    size = np.hypot(a, b)
    row = lambda one: one * np.arange(-(k := int(np.ceil(np.hypot(film.wide, film.high) / 2 / size / one - 0.5))), k + 1)
    xs, ys = row(WIDE), row(HIGH)
    out = np.hypot(WIDE, HIGH) / 2 * size * 0.8
    inside = lambda x, y: -out < x < film.wide + out and -out < y < film.high + out
    keep = [(r, c) for r, y in enumerate(ys) for c, x in enumerate(xs) if inside(*turn(x, y))]
    views = torch.tensor([[a, b, *turn(xs[c], ys[r])] for r, c in keep], dtype=torch.float32, device=film.device)
    h, w, r = HIGH // STRIDE, WIDE // STRIDE, g.stamps.shape[2] // 2
    found = []
    for i in frames:
        wall = torch.zeros(1, g.stamps.shape[1], len(ys) * h, len(xs) * w, device=film.device)
        for n in range(0, len(keep), 16):
            v = views[n : n + 16]
            tiles = model.look(film.close_up(torch.full((len(v),), i, device=film.device), v))[0]
            for (y, x), tile in zip(keep[n : n + 16], tiles):
                wall[0, :, y * h : y * h + h, x * w : x * w + w] = tile.permute(2, 0, 1)
        like = F.conv2d(wall, g.stamps, padding=r)[0].amax(0)
        y, x = divmod(int(like.argmax()), like.shape[1])
        top = float(like[y, x])
        like[max(y - r - 2, 0) : y + r + 3, max(x - r - 2, 0) : x + r + 3] = 0
        x, y = (x + 0.5) * STRIDE + xs[0] - WIDE / 2, (y + 0.5) * STRIDE + ys[0] - HIGH / 2
        found.append((top / max(float(like.max()), 1e-3), np.array(turn(x, y))))
    return found


def stamps(g):
    """The thing's look from far away, to search with: its dots' features laid out as they are, a little turned and resized."""
    looks, home = g.known[g.wide][0][:, :, 24].float(), torch.tensor(g.home / g.wide / STRIDE, dtype=torch.float32, device=g.device)
    r = int(home.abs().max() * 1.3) + 2
    r, out = min(r, HIGH // STRIDE // 2 - 1), []
    for grow in (0.8, 1.0, 1.25):
        for turn in (-0.35, 0.0, 0.35):
            c, d = grow * np.cos(turn), grow * np.sin(turn)
            at = torch.stack([c * home[:, 0] - d * home[:, 1], d * home[:, 0] + c * home[:, 1]], 1).round().long() + r
            at = at[:, 1].clamp(0, 2 * r) * (2 * r + 1) + at[:, 0].clamp(0, 2 * r)
            sum_ = torch.zeros((2 * r + 1) ** 2, looks.shape[1], device=g.device).index_add_(0, at, looks)
            n = torch.zeros(len(sum_), device=g.device).index_add_(0, at, torch.ones(len(at), device=g.device))
            out.append((sum_ / n.clamp_min(1)[:, None] / (n > 0).sum()).T.view(-1, 2 * r + 1, 2 * r + 1))
    return torch.stack(out)


def fresh(model, film, wants, real, at0):
    """Looks at the whole window from where the things should be, and guesses that every dot sits where it did at the start."""
    for g, _ in wants:
        g.state = g.helpers = None
    look(model, film, [(g, 0, fits) for g, fits in wants], real)
    solve(model, [g for g, _ in wants], at0)


def look(model, film, wants, real, again=False):
    views, frames = [], []
    for g, start, fits in wants:
        views += [g.view(f) for f in fits]
        frames += real[start:]
    seen = [[] for _ in range(4)]
    v = torch.tensor(np.array(views), dtype=torch.float32, device=film.device)
    for a in range(0, len(frames), 16):
        part = model.look(film.close_up(torch.tensor(frames[a : a + 16], device=film.device), v[a : a + 16]))
        for i in range(4):
            seen[i].append(part[i])
    seen, n = [torch.cat(a) for a in seen], 0
    for g, start, fits in wants:
        mine, views = [a[n : n + len(fits)] for a in seen], v[n : n + len(fits)]
        n += len(fits)
        if again and g.state is not None:
            # The guesses so far, as seen in the new close-ups.
            g.state[0] = (unspot(views[None], spot(g.shown[None], g.state[0] * STRIDE + 0.5)) - 0.5) / STRIDE
            # Where it wasn't seen, the guesses are worth nothing.
            blind = torch.tensor(~g.ok, device=film.device)
            home = torch.tensor(g.home / g.zoom + [WIDE / 2, HIGH / 2], dtype=torch.float32, device=film.device)
            g.state[0] = torch.where(blind[None, :, None], ((home - 0.5) / STRIDE)[:, None], g.state[0])
            g.state[1:] = [a.masked_fill(blind[None], 0) for a in g.state[1:]]
        g.fresh = again or start == 0
        g.levels = mine if start == 0 else [torch.cat([a, b]) for a, b in zip(g.levels, mine)]
        g.shown = views if start == 0 else torch.cat([g.shown, views])
        g.view_of = list(fits) if start == 0 else g.view_of + list(fits)


def solve(model, groups, at0):
    device = groups[0].device
    for g in groups:
        if g.state is None:
            i = max(g.first - at0, 0)
            home = torch.tensor(g.home / g.zoom + [WIDE / 2, HIGH / 2], dtype=torch.float32, device=device)
            if g.zoom not in g.known:
                # The close-up on the first frame isn't centred on the thing if the wide look was a little off.
                start = (unspot(g.shown[i][None], torch.tensor(g.start, dtype=torch.float32, device=device)) - 0.5) / STRIDE
                g.known[g.zoom] = model.learn(g.levels, torch.full((len(home),), i, device=device), start)
            home, g.looks = (home - 0.5) / STRIDE, g.known[g.zoom]
            zero = torch.zeros(len(home), WINDOW, device=device)
            g.state = [home[:, None].expand(-1, WINDOW, -1).clone(), zero, zero.clone()]
        if g.helpers is None or g.age >= GRID_EVERY:
            i = 0 if g.helpers is None else WINDOW - STEP
            x, y = torch.meshgrid(torch.linspace(24, WIDE - 24, GRID, device=device), torch.linspace(24, HIGH - 24, GRID, device=device), indexing="xy")
            spots = torch.stack([x, y], -1).view(-1, 2) / STRIDE
            fresh = model.learn(g.levels, torch.full((len(spots),), i, device=device), spots)
            zero = torch.zeros(len(spots), WINDOW, device=device)
            g.helpers, g.age = [fresh, [spots[:, None].expand(-1, WINDOW, -1).clone(), zero, zero.clone()]], 0
    n = max(len(g.ids) for g in groups) + GRID * GRID
    looks, state, there = [], [], torch.zeros(len(groups), n, dtype=torch.bool, device=device)
    for j, g in enumerate(groups):
        m = len(g.ids) + GRID * GRID
        there[j, :m] = True
        looks.append([F.pad(torch.cat([a, b]), (0, 0, 0, 0, 0, n - m)) for a, b in zip(g.looks, g.helpers[0])])
        at, seen, sure = (torch.cat([a, b]) for a, b in zip(g.state, g.helpers[1]))
        state.append((F.pad(at, (0, 0, 0, 0, 0, n - m)), F.pad(seen, (0, 0, 0, n - m)), F.pad(sure, (0, 0, 0, n - m))))
    levels = [torch.cat([g.levels[i] for g in groups]) for i in range(4)]
    out = model.follow(levels, [torch.cat([a[i] for a in looks]) for i in range(4)], *(torch.cat([a[i] for a in state]) for i in range(3)), None if bool(there.all()) else there)
    for j, g in enumerate(groups):
        m = len(g.ids)
        mine = [a.view(len(groups), n, *a.shape[1:])[j] for a in out]
        g.state = [a[:m].clone() for a in mine]
        g.helpers[1] = [a[m : m + GRID * GRID].clone() for a in mine]


def settle(g, at0, have, slack, final=False):
    """The thing's place on every frame of the window, from its dots, and what share of them is seen."""
    at = spot(g.shown[None], g.state[0] * STRIDE + 0.5).cpu().numpy().astype(np.float64)
    score = (g.state[1].sigmoid() * g.state[2].sigmoid()).float().cpu().numpy()
    fits, was = [None] * WINDOW, np.array([1.0, 0.0, *g.middle])
    begin, g.ok = max(g.first - at0, 0), np.zeros(WINDOW, bool)
    if g.fits and at0 - 1 in g.fits:
        was = g.fits[at0 - 1]
    elif g.fits:
        was = g.fits[min(g.fits)]
    for i in range(begin, WINDOW):
        ok = False
        if i < have:
            now, ok = moved(g.home, at[:, i], score[:, i], was, slack)
            # Nothing seen: it is where it was expected.
            was = now if ok else np.array(g.view_of[i])
        fits[i] = was
        g.ok[i] = ok
    for i in range(begin):
        fits[i] = fits[begin]
    # Between two frames it was seen on, it is between the two places.
    solid = np.flatnonzero(g.ok)
    for i, j in zip(solid[:-1], solid[1:]):
        for k in range(i + 1, j):
            fits[k] = fits[i] + (fits[j] - fits[i]) * (k - i) / (j - i)
    if final:
        g.found = at, score
        # What comes next is expected from the frames that are final now.
        g.learn_pace(at0, fits[:have], (score[:, :have] >= SURE).mean(0) * (np.arange(have) >= begin))
    return fits, float((score[:, begin:have] >= SURE).mean()) if have > begin else 1.0


@torch.inference_mode()
def follow(model, device, run, what, inbox, newest):
    """One run. Returns the message that ended it, if that was a new run or the end."""
    wide, high, hd, fps, dots, guides = what
    film, slack = Film(wide, high, hd, device), max(wide / 1280, 1.0)
    film.at = 0
    waiting = []
    if len(dots):
        cuts = np.flatnonzero(np.diff(dots["group"].astype(np.int64))) + 1
        for ids in np.split(np.arange(len(dots)), cuts):
            waiting.append(Group(ids, dots[ids], high, fps, device))
    groups, at0, over = [], 0, False
    while not over:
        new, need = [], WINDOW if film.at == 0 else STEP
        while len(new) < need:
            tag, of, what = inbox.get()
            if tag in "RQ":
                return tag, of, what
            if of != run:
                continue
            if tag == "E":
                over = True
                break
            new.append(what)
        if new:
            film.add(new)
            film.at += len(new)
        have = film.at - at0
        if have <= 0:
            break
        groups = [g for g in groups if g.last >= at0]
        joins = [g for g in waiting if g.first < at0 + have]
        for g in joins:
            g.guide = guides.get(int(dots["group"][g.ids[0]]))
        waiting = [g for g in waiting if g.first >= at0 + have]
        groups += joins
        for a in range(0, len(groups), 8):
            window(model, film, groups[a : a + 8], at0, have, slack)
        if newest[0] != run:
            continue
        # The first half is final. The rest is looked at again with the frames after it.
        final = have if over else STEP
        if groups:
            ids = np.concatenate([g.ids for g in groups]).astype("<u4")
            out = np.concatenate([np.concatenate([g.found[0], g.found[1][..., None]], -1) for g in groups])[:, :final]
            for g, n in zip(groups, np.cumsum([0] + [len(g.ids) for g in groups])):
                if at0 <= g.first < at0 + final:
                    out[n : n + len(g.ids), g.first - at0] = np.c_[g.start, np.ones(len(g.ids))]
            say(b"W", run, at0, final, len(ids), ids.tobytes(), out.transpose(1, 0, 2).astype("<f4").tobytes())
        else:
            say(b"W", run, at0, final, 0)
        for g in groups:
            on = lambda a: torch.cat([a[:, STEP:], a[:, -1:].expand(-1, STEP, *a.shape[2:])], 1)
            # The next close-ups go where the thing is expected, so a dot that holds still in them moves with it.
            g.state, g.helpers[1] = [on(a) for a in g.state], [on(a) for a in g.helpers[1]]
            g.levels, g.shown, g.view_of = [a[STEP:] for a in g.levels], g.shown[STEP:], g.view_of[STEP:]
            g.age += 1
        at0 += STEP
    say(b"D", run)
    if device == "cuda":
        torch.cuda.empty_cache()
    return None


def main():
    device = sys.argv[2] if len(sys.argv) > 2 else ("cuda" if torch.cuda.is_available() else "cpu")
    inbox, newest = queue.Queue(maxsize=64), [None]
    threading.Thread(target=read, args=(inbox, newest), daemon=True).start()
    model = Model().ready(sys.argv[1], device)
    say(b"A")
    message = None
    while True:
        tag, run, what = message or inbox.get()
        message = None
        if tag == "Q":
            return
        if tag == "R" and newest[0] == run:
            message = follow(model, device, run, what, inbox, newest)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001 - whatever it is, the app has to hear of it
        text = f"{type(e).__name__}: {e}".encode()[:2000]
        say(b"X", len(text), text)
        raise

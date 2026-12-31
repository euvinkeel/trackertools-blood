"""CoTracker3, the online model: finds where points went, 16 frames at a time.

The network is Meta's (github.com/facebookresearch/co-tracker, commit 82e02e8, CC BY-NC 4.0: LICENSE-cotracker.md),
cut down to what tracking uses. Parameter names are Meta's, so their weights load as they are. The faster order of
evaluation (whole 8x8 windows gathered, one matrix product per point, half precision) follows fastforks 0.5.1
(github.com/kleinicke/fastforks), which carries the same licence for this model.
"""

import torch
import torch.nn.functional as F
from torch import nn

WIDE, HIGH = 512, 384  # the size the model was trained on
WINDOW, STEP = 16, 8
STRIDE, RADIUS, LEVELS, ITERS = 4, 3, 4, 4  # Meta takes 6 rounds; 4 come to the same on our clips


class Block(nn.Module):
    def __init__(s, a, b, stride):
        super().__init__()
        s.conv1 = nn.Conv2d(a, b, 3, stride, 1)
        s.conv2 = nn.Conv2d(b, b, 3, 1, 1)
        s.downsample = nn.Sequential(nn.Conv2d(a, b, 1, stride)) if stride != 1 else None

    def forward(s, x):
        y = F.relu(norm(s.conv2(F.relu(norm(s.conv1(x)), inplace=True))), inplace=True)
        return F.relu((norm(s.downsample(x)) if s.downsample else x) + y, inplace=True)


def norm(x):
    """Instance norm. The statistics are in full precision."""
    v, m = torch.var_mean(x, dim=(2, 3), keepdim=True, unbiased=False)
    a = (v.float() + 1e-5).rsqrt()
    return torch.addcmul((-m.float() * a).to(x.dtype), x, a.to(x.dtype))


class Eye(nn.Module):
    """A picture to a map of features, a quarter of its size."""

    def __init__(s):
        super().__init__()
        s.conv1 = nn.Conv2d(3, 64, 7, 2, 3)
        s.layer1 = nn.Sequential(Block(64, 64, 1), Block(64, 64, 1))
        s.layer2 = nn.Sequential(Block(64, 96, 2), Block(96, 96, 1))
        s.layer3 = nn.Sequential(Block(96, 128, 2), Block(128, 128, 1))
        s.layer4 = nn.Sequential(Block(128, 128, 2), Block(128, 128, 1))
        s.conv2 = nn.Conv2d(416, 256, 3, 1, 1)
        s.conv3 = nn.Conv2d(256, 128, 1)

    def forward(s, x):
        size = x.shape[2] // STRIDE, x.shape[3] // STRIDE
        x = F.relu(norm(s.conv1(x)), inplace=True)
        maps = []
        for layer in (s.layer1, s.layer2, s.layer3, s.layer4):
            x = layer(x)
            maps.append(F.interpolate(x, size, mode="bilinear", align_corners=True))
        return s.conv3(F.relu(norm(s.conv2(torch.cat(maps, 1))), inplace=True))


class Mlp(nn.Module):
    def __init__(s, a, b, c, tanh):
        super().__init__()
        s.fc1, s.fc2, s.tanh = nn.Linear(a, b), nn.Linear(b, c), "tanh" if tanh else "none"

    def forward(s, x):
        return s.fc2(F.gelu(s.fc1(x), approximate=s.tanh))


class Attention(nn.Module):
    def __init__(s, n):
        super().__init__()
        s.to_q, s.to_kv, s.to_out = nn.Linear(n, n), nn.Linear(n, 2 * n), nn.Linear(n, n)

    def forward(s, x, of, mask=None):
        b, n, c = x.shape
        q = s.to_q(x).view(b, n, 8, c // 8).transpose(1, 2)
        k, v = s.to_kv(of).view(b, of.shape[1], 2, 8, c // 8).permute(2, 0, 3, 1, 4)
        return s.to_out(F.scaled_dot_product_attention(q, k, v, mask).transpose(1, 2).reshape(b, n, c))


class Layer(nn.Module):
    def __init__(s, n, cross=False):
        super().__init__()
        s.cross = cross
        if cross:
            s.norm_context, s.cross_attn = nn.LayerNorm(n), Attention(n)
        else:
            s.attn = Attention(n)
        s.mlp = Mlp(n, 4 * n, n, True)

    def forward(s, x, of=None, mask=None):
        y = F.layer_norm(x, x.shape[-1:], eps=1e-6)
        x = x + (s.cross_attn(y, s.norm_context(of), mask) if s.cross else s.attn(y, y))
        return x + s.mlp(F.layer_norm(x, x.shape[-1:], eps=1e-6))


class Mind(nn.Module):
    """Looks along each point's path, and across points through 64 go-betweens, and says how to move each point."""

    def __init__(s, n=384):
        super().__init__()
        s.input_transform, s.flow_head, s.vis_conf_head = nn.Linear(1110, n), nn.Linear(n, 2), nn.Linear(n, 2)
        s.virual_tracks = nn.Parameter(torch.zeros(1, 64, 1, n))  # (Meta's spelling)
        s.time_blocks = nn.ModuleList(Layer(n) for _ in range(3))
        s.space_virtual_blocks = nn.ModuleList(Layer(n) for _ in range(3))
        s.space_point2virtual_blocks = nn.ModuleList(Layer(n, True) for _ in range(3))
        s.space_virtual2point_blocks = nn.ModuleList(Layer(n, True) for _ in range(3))

    def forward(s, x, there):
        """`x` `[groups, points, frames, 1110]`. Groups don't see each other. `there` `[groups, points]`: False where a group has fewer."""
        g, n, f, _ = x.shape
        t = torch.cat([s.input_transform(x), s.virual_tracks.expand(g, -1, f, -1)], 1)
        mask = None if there is None else there.repeat_interleave(f, 0)[:, None, None]
        for time, across, back, gather in zip(s.time_blocks, s.space_virtual_blocks, s.space_point2virtual_blocks, s.space_virtual2point_blocks):
            t = time(t.flatten(0, 1)).view(g, n + 64, f, -1).transpose(1, 2).flatten(0, 1)
            points, between = t[:, :n], t[:, n:]
            between = across(gather(between, points, mask))
            t = torch.cat([back(points, between), between], 1).view(g, f, n + 64, -1).transpose(1, 2)
        t = t[:, :n]
        return torch.cat([s.flow_head(t), s.vis_conf_head(t)], -1)


class Model(nn.Module):
    def __init__(s):
        super().__init__()
        s.fnet, s.updateformer, s.corr_mlp = Eye(), Mind(), Mlp(49 * 49, 384, 256, False)
        s.register_buffer("time_emb", torch.zeros(1, WINDOW, 1110))

    def ready(s, weights, device):
        kept = torch.load(weights, map_location="cpu", weights_only=True)
        s.load_state_dict(kept.get("model", kept))
        s.half = torch.float16 if device == "cuda" else torch.float32
        s.to(device, s.half).eval().requires_grad_(False)
        s.fnet.to(memory_format=torch.channels_last)
        s.across = torch.arange(-RADIUS, RADIUS + 2, device=device)
        s.scale = torch.tensor([WIDE / STRIDE, HIGH / STRIDE] * 2, device=device)
        s.waves = torch.arange(10, device=device, dtype=torch.float32).exp2()
        return s

    def look(s, x):
        """Pictures `[n, 3, HIGH, WIDE]`, -1 to 1, to their features at four sizes, `[n, h, w, 128]` each."""
        x = x.to(s.half).contiguous(memory_format=torch.channels_last)
        f = s.fnet(x)
        levels = [f / torch.linalg.vector_norm(f, dim=1, keepdim=True, dtype=torch.float32).clamp_min(1e-6)]
        for _ in range(LEVELS - 1):
            levels.append(F.avg_pool2d(levels[-1], 2))
        return [m.permute(0, 2, 3, 1).to(s.half).contiguous() for m in levels]

    def around(s, f, frame, at):
        """The 8x8 whole pixels of `f` around `at` `[.., 2]` on frames `frame`, and how far past the pixel each is."""
        _, h, w, c = f.shape
        whole = at.floor()
        xs = (whole[..., :1].long() + s.across).clamp_(0, w - 1)
        ys = (whole[..., 1:].long() + s.across).clamp_(0, h - 1)
        return f.view(-1, c)[(frame * (h * w))[..., None, None] + ys[..., None, :] * w + xs[..., :, None]], at - whole

    @staticmethod
    def between(g, part):
        """8x8 whole pixels to 7x7 places `part` of the way between them."""
        part = part.to(g.dtype)
        g = torch.lerp(g[..., :, :7, :], g[..., :, 1:, :], part[..., 1, None, None, None])
        return torch.lerp(g[..., :7, :, :], g[..., 1:, :, :], part[..., 0, None, None, None])

    def learn(s, levels, frame, at):
        """What each point looks like: `at` `[n, 2]` (feature pixels) on `frame` `[n]`. Per level `[n, 128, 49]`."""
        out = []
        for i, f in enumerate(levels):
            g, part = s.around(f, frame, at / 2**i)
            out.append(s.between(g.float(), part).flatten(1, 2).transpose(1, 2).to(s.half).contiguous())
        return out

    def likeness(s, levels, looks, frame, at):
        n, t, _ = at.shape
        out = torch.empty(n, t, LEVELS * 256, device=at.device, dtype=s.half)
        for a in range(0, n, 1024):
            b = min(n, a + 1024)
            for i, f in enumerate(levels):
                g, part = s.around(f, frame[a:b], at[a:b] / 2**i)
                c = torch.matmul(g.view(b - a, t * 64, -1), looks[i][a:b]).view(b - a, t, 8, 8, 49)
                out[a:b, :, i * 256 : i * 256 + 256] = s.corr_mlp(s.between(c, part).flatten(2))
        return out

    def follow(s, levels, looks, at, seen, sure, there=None):
        """Where the points are in one window.

        `levels` holds the groups' windows one after another. `looks`, `at` `[groups * points, WINDOW, 2]` and `seen`,
        `sure` `[groups * points, WINDOW]` hold the groups' points one after another, as guessed so far. `there`
        `[groups, points]` says which are real.
        """
        groups = levels[0].shape[0] // WINDOW
        n = at.shape[0] // groups
        frame = torch.arange(groups * WINDOW, device=at.device).view(groups, 1, WINDOW).expand(-1, n, -1).reshape(-1, WINDOW)
        for _ in range(ITERS):
            move = at[:, 1:] - at[:, :-1]
            steps = torch.cat([F.pad(-move, (0, 0, 0, 1)), F.pad(move, (0, 0, 1, 0))], -1) / s.scale
            w = (steps[..., None, :] * s.waves[:, None]).flatten(-2)
            w = torch.sin(torch.cat([w, w + 0.5 * torch.pi], -1))
            x = torch.cat([seen[..., None].to(s.half), sure[..., None].to(s.half), s.likeness(levels, looks, frame, at), steps.to(s.half), w.to(s.half)], -1)
            d = s.updateformer((x + s.time_emb[0]).view(groups, n, WINDOW, -1), there).float().flatten(0, 1)
            at, seen, sure = at + d[..., :2], seen + d[..., 2], sure + d[..., 3]
        return at, seen, sure

"""Makes the graphs beside this file. For developers: the app never runs it, and no Python is needed to use them.

    python make.py WEIGHTS OUT        (needs torch 2.14.1, onnx, onnxscript)

look.onnx and solve.onnx are the network of ../model.py written down for ONNX Runtime. That network is Meta's CoTracker3
(github.com/facebookresearch/co-tracker, commit 82e02e8), under CC BY-NC 4.0: ../LICENSE-cotracker.md. So the graphs are
too: they may be passed on with this note, and not be used commercially. What was changed: see ../model.py, and below.
They hold none of Meta's weights, only the place of each in Meta's own file, scaled_online.pth, which is read from there and
halved when a graph opens. match.onnx has nothing of Meta's. solve-mac.onnx is solve.onnx once more, for a Mac.
"""

import mmap
import os
import sys

import numpy as np
import onnx
import torch
import torch.nn.functional as F
from onnx import TensorProto as P
from onnx import helper as h
from onnx import numpy_helper as nh
from torch import nn

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import model as M
from model import HIGH, ITERS, LEVELS, RADIUS, STRIDE, WIDE, WINDOW, Attention, Mlp, Model

HALF, FILE = torch.float16, "scaled_online.pth"
NOTE = "The network of Meta's CoTracker3 (online), without its weights. github.com/facebookresearch/co-tracker, CC BY-NC 4.0. Changed: written as an ONNX graph by trackertools, see make.py."


# The same sums as model.py's, in the shapes DirectML is quick at.
def attention(s, x, of, mask=None):
    k, v = s.to_kv(of).chunk(2, -1)
    more = (None, mask) if mask is not None else ()
    return s.to_out(torch.onnx.ops.symbolic("com.microsoft::MultiHeadAttention", (s.to_q(x), k, v) + more, dict(num_heads=8), dtype=x.dtype, shape=x.shape, version=1))


def mlp(s, x):
    return s.fc2(F.gelu(s.fc1(x.reshape(-1, x.shape[-1])), approximate=s.tanh)).view(*x.shape[:-1], -1)


M.norm, Attention.forward, Mlp.forward = lambda x: F.instance_norm(x, eps=1e-5), attention, mlp


def around(f, frame, at):
    """The 8x8 whole pixels round `at`, and how far past the pixel it is."""
    high, wide, c = f.shape[1:]
    whole = at.floor()
    r = torch.arange(-RADIUS, RADIUS + 2)
    xs, ys = (whole[..., :1].long() + r).clamp(0, wide - 1), (whole[..., 1:].long() + r).clamp(0, high - 1)
    i = (frame * (high * wide))[..., None, None] + ys[..., None, :] * wide + xs[..., :, None]
    return f.reshape(-1, c).index_select(0, i.reshape(-1)).view(*i.shape, c), at - whole


def blend(c, part):
    """8x8 pixels to the 7x7 places between them, as two small matrix products: along x, then along y."""
    e = torch.eye(8)
    a, b = e[:7], e[1:]
    wx, wy = ((a + (b - a) * part.reshape(-1, 2)[:, k, None, None]).to(c.dtype) for k in (0, 1))
    c = torch.matmul(wx, c.reshape(-1, 8, 392)).view(-1, 7, 8, 49)
    return torch.matmul(wy[:, None], c).reshape(-1, WINDOW, 2401)


class Look(nn.Module):
    """Pictures `[n, 3, HIGH, WIDE]` to their maps at four sizes."""

    def __init__(s, m):
        super().__init__()
        s.fnet = m.fnet

    def forward(s, x):
        f = s.fnet(x.to(HALF)).float()
        levels = [f / (f * f).sum(1, keepdim=True).sqrt().clamp_min(1e-6)]
        for _ in range(LEVELS - 1):
            levels.append(F.avg_pool2d(levels[-1], 2))
        return tuple(a.permute(0, 2, 3, 1).to(HALF) for a in levels)


class Solve(nn.Module):
    """model.follow: maps `[g*16, h, w, 128]`, looks `[g*n, 128, 49]`, at `[g*n, 16, 2]`, seen and sure `[g*n, 16]`, there `[g, n]`."""

    def __init__(s, m):
        super().__init__()
        s.net, s.mlp = m.updateformer, m.corr_mlp
        s.register_buffer("time", m.time_emb[0])
        s.register_buffer("scale", torch.tensor([WIDE / STRIDE, HIGH / STRIDE] * 2))
        s.register_buffer("waves", torch.arange(10.0).exp2())

    def mind(s, x, mask):
        g, n, f, _ = x.shape
        t = torch.cat([s.net.input_transform(x), s.net.virual_tracks.expand(g, -1, f, -1)], 1)
        for time, across, back, gather in zip(s.net.time_blocks, s.net.space_virtual_blocks, s.net.space_point2virtual_blocks, s.net.space_virtual2point_blocks):
            t = time(t.reshape(-1, f, 384)).view(g, -1, f, 384).transpose(1, 2).reshape(g * f, -1, 384)
            points, b = t[:, :n], t[:, n:]
            b = across(gather(b, points, mask))
            t = torch.cat([back(points, b), b], 1).view(g, f, -1, 384).transpose(1, 2)
        t = t[:, :n]
        return torch.cat([s.net.flow_head(t), s.net.vis_conf_head(t)], -1)

    def forward(s, l0, l1, l2, l3, k0, k1, k2, k3, at, seen, sure, there):
        g, n = there.shape
        frame = (torch.arange(g)[:, None, None] * WINDOW + torch.arange(WINDOW)).expand(-1, n, -1).reshape(-1, WINDOW)
        mask = there.to(torch.int32)[:, None].expand(-1, WINDOW, -1).reshape(-1, n)
        for _ in range(ITERS):
            move = at[:, 1:] - at[:, :-1]
            steps = torch.cat([F.pad(-move, (0, 0, 0, 1)), F.pad(move, (0, 0, 1, 0))], -1) / s.scale
            w = (steps[..., None, :] * s.waves[:, None]).flatten(-2)
            w = torch.sin(torch.cat([w, w + 0.5 * torch.pi], -1))
            like = []
            for i, (f, look) in enumerate(zip((l0, l1, l2, l3), (k0, k1, k2, k3))):
                c, part = around(f, frame, at / 2**i)
                c = blend(torch.matmul(c.reshape(-1, WINDOW * 64, 128), look).view(-1, WINDOW, 8, 8, 49), part)
                like.append(s.mlp(c.view(-1, 2401)).view(-1, WINDOW, 256))
            x = torch.cat([seen[..., None].to(HALF), sure[..., None].to(HALF), *like, steps.to(HALF), w.to(HALF)], -1)
            d = s.mind((x + s.time).view(g, n, WINDOW, 1110), mask).float().view(-1, WINDOW, 4)
            at, seen, sure = at + d[..., :2], seen + d[..., 2], sure + d[..., 3]
        return at, seen, sure


def written(net, args, ins, outs, sizes):
    p = "tmp.onnx"
    torch.onnx.export(net, args, p, input_names=ins, output_names=outs, dynamic_shapes=sizes, opset_version=20, dynamo=True, external_data=False, optimize=True, verbose=False)
    m = onnx.load(p)
    os.remove(p)
    for x in m.graph.node:
        # "0 means 0" is what no reshape here needs, and DirectML stumbles over it.
        if x.op_type == "Reshape":
            del x.attribute[:]
        # The same formula in one step.
        if x.op_type == "Gelu" and any(a.name == "approximate" and a.s == b"tanh" for a in x.attribute):
            x.op_type, x.domain = "FastGelu", "com.microsoft"
            del x.attribute[:]
    if not any(o.domain == "com.microsoft" for o in m.opset_import):
        m.opset_import.append(h.make_opsetid("com.microsoft", 1))
    return m


def bare(m, kept, raw):
    """Takes the weights out, and puts in where Meta's file has them."""
    half = lambda a: np.ascontiguousarray(a).astype(np.float16).tobytes()
    known = {}  # what a halved weight looks like -> its name, and whether it is turned over
    for n, v in kept.items():
        if v.numel() >= 8:
            a = v.float().numpy()
            if v.dim() == 2:
                known.setdefault(half(a.T), (n, True))
            known[half(a)] = n, False
    g, front, keep, used = m.graph, [], [], {}
    for t in g.initializer:
        hit = known.get(t.raw_data or nh.to_array(t).tobytes()) if t.data_type == P.FLOAT16 else None
        if hit is None:
            a = nh.to_array(t)
            assert a.size <= 128 or len(np.unique(a)) <= 2, f"{t.name} looks like a weight"
            keep.append(t)
            continue
        n, turned = hit
        if n not in used:
            b = kept[n].contiguous().numpy().tobytes()
            at = raw.find(b)
            assert at > 0 and kept[n].dtype == torch.float32, n
            e = P(name="w." + n, data_type=P.FLOAT, dims=kept[n].shape, data_location=P.EXTERNAL)
            for k, v in (("location", FILE), ("offset", at), ("length", len(b))):
                e.external_data.add(key=k, value=str(v))
            keep.append(e)
            used[n] = e.name
        src = used[n]
        if turned:
            front.append(h.make_node("Transpose", [src], [t.name + ".t"], perm=[1, 0]))
            src = t.name + ".t"
        elif list(t.dims) != list(kept[n].shape):
            keep.append(nh.from_array(np.array(t.dims, np.int64), t.name + ".s"))
            front.append(h.make_node("Reshape", [src, t.name + ".s"], [t.name + ".r"]))
            src = t.name + ".r"
        front.append(h.make_node("Cast", [src], [t.name], to=P.FLOAT16))
    nodes = front + list(g.node)
    del g.node[:], g.initializer[:], g.value_info[:]
    g.node.extend(nodes)
    g.initializer.extend(keep)
    for x in [m, g, *g.node, *g.input, *g.output, *g.initializer]:
        x.doc_string = ""
        if hasattr(x, "metadata_props"):
            del x.metadata_props[:]
    m.doc_string = NOTE
    return m


def match():
    """How much every place of a map looks like each of some dots. The program adds these up to what a whole thing looks like, much faster than one convolution with a stamp that is nearly empty."""
    nodes = [
        h.make_node("Cast", ["map"], ["full"], to=P.FLOAT),
        h.make_node("Transpose", ["full"], ["turned"], perm=[1, 0]),
        h.make_node("MatMul", ["looks", "turned"], ["like"]),
    ]
    places = HIGH // STRIDE * (WIDE // STRIDE)
    ins = [h.make_tensor_value_info("map", P.FLOAT16, [places, 128]), h.make_tensor_value_info("looks", P.FLOAT, ["prints", 128])]
    return h.make_model(h.make_graph(nodes, "match", ins, [h.make_tensor_value_info("like", P.FLOAT, ["prints", places])]), opset_imports=[h.make_opsetid("", 17)], ir_version=8)


def for_mac(m):
    """solve.onnx as ONNX Runtime's WebGPU takes it: which dots are there as numbers to add, and places counted in 32 bits, because it has no 64."""
    g = m.graph
    const = {t.name: t for t in g.initializer}
    by = {o: x for x in g.node for o in x.output}
    short, before = {}, {}  # before: a node's name for its first output -> what has to come right before it

    def small(name, user):
        """A whole number, or many, in 32 bits."""
        if name in short:
            return short[name]
        x = by.get(name)
        if name in const:
            short[name] = name + ".32"
            g.initializer.append(nh.from_array(nh.to_array(const[name]).astype(np.int32), name + ".32"))
        elif x is not None and x.op_type in ("Add", "Mul", "Clip", "Unsqueeze", "Reshape", "Expand"):
            short[name] = name
            numbers = 1 if x.op_type in ("Unsqueeze", "Reshape", "Expand") else len(x.input)
            for i in range(numbers):
                x.input[i] = small(x.input[i], x)
        elif x is not None and x.op_type == "Cast":
            short[name] = name
            x.attribute[0].i = P.INT32
        else:
            short[name] = name + ".32"
            before.setdefault(user.output[0], []).append(h.make_node("Cast", [name], [name + ".32"], to=P.INT32))
        return short[name]

    bias = {}
    for name, a in (("bias.shape", np.array([1, 8, 64, 1])), ("bias.axes", np.array([1, 2])), ("bias.low", np.array(-60000, np.float16)), ("bias.one", np.array(1, np.int32))):
        g.initializer.append(nh.from_array(a, name))
    for x in g.node:
        if x.op_type == "Gather" and by.get(x.input[1]) is not None and by[x.input[1]].op_type == "Reshape":
            x.input[1] = small(x.input[1], x)
        if x.op_type == "MultiHeadAttention" and len(x.input) > 4 and x.input[4]:
            k = x.input[4]
            if k not in bias:
                bias[k] = k + ".bias"
                before.setdefault(x.output[0], []).extend([
                    h.make_node("Sub", ["bias.one", k], [k + ".not"]),
                    h.make_node("Cast", [k + ".not"], [k + ".half"], to=P.FLOAT16),
                    h.make_node("Mul", [k + ".half", "bias.low"], [k + ".low"]),
                    h.make_node("Unsqueeze", [k + ".low", "bias.axes"], [k + ".wide"]),
                    h.make_node("Expand", [k + ".wide", "bias.shape"], [k + ".bias"]),
                ])
            x.input[4] = ""
            x.input.append(bias[k])
    nodes = [y for x in g.node for y in (*before.get(x.output[0], []), x)]
    del g.node[:]
    g.node.extend(nodes)
    return m


def main(weights, out):
    m = Model()
    kept = torch.load(weights, map_location="cpu", weights_only=True)
    kept = kept.get("model", kept)
    m.load_state_dict(kept)
    m.to(HALF).eval().requires_grad_(False)
    raw = open(weights, "rb")
    raw = mmap.mmap(raw.fileno(), 0, access=mmap.ACCESS_READ)
    maps, auto, n = [torch.rand(32, 96 >> i, 128 >> i, 128).to(HALF) for i in range(4)], {0: torch.export.Dim.AUTO}, 10
    levels = ["l0", "l1", "l2", "l3"]
    look = written(Look(m), (torch.rand(3, 3, HIGH, WIDE),), ["x"], levels, ({0: torch.export.Dim("pictures")},))
    args = (*maps, *[torch.rand(n, 128, 49).to(HALF) for _ in range(4)], torch.rand(n, 16, 2) * 50, torch.zeros(n, 16), torch.zeros(n, 16), torch.ones(2, 5, dtype=torch.bool))
    ins = [*levels, "k0", "k1", "k2", "k3", "at", "seen", "sure", "there"]
    solve = written(Solve(m), args, ins, ["at_", "seen_", "sure_"], (*[auto] * 11, {0: torch.export.Dim("groups"), 1: torch.export.Dim("points")}))
    for i in [*solve.graph.input, *solve.graph.output]:
        if i.name != "there":
            d = i.type.tensor_type.shape.dim[0]
            d.Clear()
            d.dim_param = "frames" if i.name[0] == "l" else "dots"
    for name, g in (("look", bare(look, kept, raw)), ("solve", bare(solve, kept, raw)), ("match", match())):
        onnx.save(g, os.path.join(out, name + ".onnx"))
        print(name, os.path.getsize(os.path.join(out, name + ".onnx")), "bytes")
    onnx.save(for_mac(onnx.load(os.path.join(out, "solve.onnx"), load_external_data=False)), os.path.join(out, "solve-mac.onnx"))


if __name__ == "__main__":
    main(*sys.argv[1:])

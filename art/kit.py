"""Simple shapes, soft two-tone shading and scatter tools for the game's backgrounds."""
import bpy, math, random
import numpy as np

W, L, PAD = 36.0, 108.0, 12.0  # field width, repeat length and overlap. One unit is 10 game units.
Y0 = -(L + PAD) / 2
SUN = (-0.42, 0.42, 0.80)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


def reset(ambient="b9d4f2", sun="fff1d6", light=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear(); PROTOS.clear()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    sc.cycles.device = "GPU"; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPTIX"; sc.cycles.max_bounces = 3
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (*lin(ambient), 1); b.inputs[1].default_value = .62 * light
    l = bpy.data.lights.new("s", "SUN"); l.energy = 2.35 * light; l.angle = .03; l.color = lin(sun)
    o = bpy.data.objects.new("s", l); sc.collection.objects.link(o)
    from mathutils import Vector
    o.rotation_euler = Vector(SUN).to_track_quat("Z", "Y").to_euler()


def render(path, q, samples):
    sc = bpy.context.scene
    c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.ortho_scale = L + PAD; c.clip_end = 500
    o = bpy.data.objects.new("c", c); o.location = (0, 0, 120); sc.collection.objects.link(o); sc.camera = o
    sc.render.resolution_x = int(1024 * q); sc.render.resolution_y = int(1024 * q * (L + PAD) / W)
    sc.cycles.samples = samples
    sc.render.image_settings.file_format = "PNG"; sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


MATS, PROTOS = {}, {}


def mat(color, glow=0.0):
    """A flat color that steps to a cooler, darker tone on the side away from the sun."""
    k = (color, glow)
    if k in MATS: return MATS[k]
    m = bpy.data.materials.new(color); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    n = lambda kind: t.nodes.new("ShaderNode" + kind)
    c = lin(color); dark = (c[0] * .50, c[1] * .56, c[2] * .70)
    g, d, r, b, o = n("NewGeometry"), n("VectorMath"), n("ValToRGB"), n("BsdfDiffuse"), n("OutputMaterial")
    d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = SUN
    e = r.color_ramp.elements
    e[0].position, e[0].color = .40, (*dark, 1); e[1].position, e[1].color = .47, (*c, 1)
    t.links.new(g.outputs["Normal"], d.inputs[0]); t.links.new(d.outputs["Value"], r.inputs[0]); t.links.new(r.outputs[0], b.inputs[0])
    out = b.outputs[0]
    if glow:
        em, add = n("Emission"), n("AddShader")
        em.inputs[0].default_value = (*c, 1); em.inputs[1].default_value = glow
        t.links.new(out, add.inputs[0]); t.links.new(em.outputs[0], add.inputs[1]); out = add.outputs[0]
    t.links.new(out, o.inputs[0])
    MATS[k] = m
    return m


class Shape:
    """Collects simple solids into one mesh."""
    def __init__(s): s.v, s.f, s.m, s.sm, s.mats = [], [], [], [], []

    def add(s, v, f, color, smooth=False, glow=0.0):
        k = (color, glow)
        if k not in s.mats: s.mats.append(k)
        n = len(s.v); s.v += [tuple(map(float, p)) for p in v]; s.f += [tuple(n + i for i in q) for q in f]
        s.m += [s.mats.index(k)] * len(f); s.sm += [smooth] * len(f)
        return s

    def ball(s, x, y, z, r, color, sy=1, sz=1, lump=0.0, glow=0.0, rnd=random):
        a, b = 20, 10; v, f = [], []; ph = rnd.random() * 9
        for i in range(b + 1):
            t = math.pi * i / b
            for j in range(a):
                u = 2 * math.pi * j / a; k = r * (1 + lump * math.sin(3 * u + ph) * math.sin(2 * t + ph))
                v.append((x + k * math.sin(t) * math.cos(u), y + sy * k * math.sin(t) * math.sin(u), z + sz * k * math.cos(t)))
        for i in range(b):
            for j in range(a): f.append((i * a + j, (i + 1) * a + j, (i + 1) * a + (j + 1) % a, i * a + (j + 1) % a))
        return s.add(v, f, color, True, glow)

    def cone(s, x, y, z, r0, r1, h, color, n=24, turn=0.0, smooth=None, glow=0.0):
        v = [(x + r * math.cos(turn + 2 * math.pi * j / n), y + r * math.sin(turn + 2 * math.pi * j / n), zz) for r, zz in ((r0, z), (r1, z + h)) for j in range(n)]
        s.add(v, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], color, n > 10 if smooth is None else smooth, glow)
        if r1 > 0: s.add(v[n:], [tuple(range(n))], color, False, glow)
        return s

    def box(s, x, y, z, sx, sy, sz, color, turn=0.0, glow=0.0, top=1.0):
        c, d = math.cos(turn), math.sin(turn); v = []
        for k, q in ((0, 1.0), (1, top)):
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                px, py = a * sx / 2 * q, b * sy / 2 * q; v.append((x + px * c - py * d, y + px * d + py * c, z + k * sz))
        return s.add(v, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], color, False, glow)

    def roof(s, x, y, z, sx, sy, h, color, hip=0.0):
        a, b = sx / 2, sy / 2; r = b - hip
        v = [(x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z), (x, y - r, z + h), (x, y + r, z + h)]
        return s.add(v, [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)], color)

    def ring(s, x, y, z, R, r, color, squash=1.0, a0=0.0, a1=2 * math.pi, glow=0.0):
        A, B = 36, 10; v = []; full = a1 - a0 > 6.28; f = []
        for i in range(A + (not full)):
            t = a0 + (a1 - a0) * i / A
            for j in range(B):
                p = 2 * math.pi * j / B; v.append((x + (R + r * math.cos(p)) * math.cos(t), y + (R + r * math.cos(p)) * math.sin(t), z + squash * r * math.sin(p)))
        n = A + (not full)
        for i in range(A):
            for j in range(B): f.append((i * B + j, ((i + 1) % n) * B + j, ((i + 1) % n) * B + (j + 1) % B, i * B + (j + 1) % B))
        return s.add(v, f, color, True, glow)

    def leaf(s, x, y, z, length, width, turn, color, droop=.4, rise=.3):
        c, d = math.cos(turn), math.sin(turn); v = []
        for i in range(7):
            t = i / 6; w = width * math.sin(math.pi * min(t * .92 + .06, 1)) ** .8; h = z + rise * math.sin(t * 2.4) - droop * t * t
            for e, q in ((-1, 0), (0, .10 * width), (1, 0)): v.append((x + c * t * length - d * e * w / 2, y + d * t * length + c * e * w / 2, h + q))
        return s.add(v, [q for i in range(6) for q in ((i * 3, i * 3 + 3, i * 3 + 4, i * 3 + 1), (i * 3 + 1, i * 3 + 4, i * 3 + 5, i * 3 + 2))], color)

    def flat(s, pts, z, color, glow=0.0): return s.add([(x, y, z) for x, y in pts], [tuple(range(len(pts)))], color, False, glow)

    def data(s):
        me = bpy.data.meshes.new("p"); me.from_pydata(s.v, [], s.f)
        for k in s.mats: me.materials.append(mat(*k))
        me.polygons.foreach_set("material_index", s.m); me.polygons.foreach_set("use_smooth", s.sm)
        return me


def place(me, x, y, z, size, turn=0.0):
    """Adds a copy, repeated so the picture's top and bottom match."""
    for v in (y - L, y, y + L):
        if Y0 - 14 < v + Y0 < -Y0 + 14:
            o = bpy.data.objects.new("i", me); o.location = (x, v + Y0, z); o.scale = (size,) * 3; o.rotation_euler = (0, 0, turn)
            bpy.context.scene.collection.objects.link(o)


# ---------- Ground ----------

STEP = .1
xs = np.arange(-W / 2 - 2, W / 2 + 2 + STEP, STEP); ys = np.arange(0, L, STEP)
X, Y = np.meshgrid(xs, ys)


def noise(size, seed, x=X, y=Y):
    """Smooth noise from 0 to 1 that repeats every L units along y."""
    out, amp, tot = 0, 1.0, 0
    for o in range(3):
        n = max(2, round(L / size * 2 ** o)); s = L / n; r = np.random.default_rng(seed * 7 + o).random((n, 64))
        gx, gy = x / s + 20.3, y / s; ix, iy = np.floor(gx).astype(int), np.floor(gy).astype(int); fx, fy = gx - ix, gy - iy
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy); g = lambda a, b: r[(iy + b) % n, (ix + a) % 64]
        out = out + amp * ((g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy); tot += amp; amp *= .38
    return out / tot


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Ground:
    def __init__(s, tones, seed, patch=9, crisp=.015):
        s.seed = seed; s.z = np.zeros_like(X); s.free = np.ones_like(X, bool); s.glow = np.zeros_like(X)
        n = noise(patch, seed); c = np.broadcast_to(np.array(lin(tones[0])), X.shape + (3,)).copy()
        s.c = c
        for i, t in enumerate(tones[1:]): s.paint(smooth(.54 + i * .1 - crisp, .54 + i * .1 + crisp, noise(patch * (1 - .25 * i), seed + i * 5)), t)

    def paint(s, m, color, glow=0.0):
        m = np.clip(np.asarray(m, float), 0, 1)
        s.c = s.c * (1 - m[..., None]) + np.array(lin(color)) * m[..., None]; s.glow = s.glow * (1 - m) + glow * m
        return s

    def below(s, d, water, edge, bank, depth=1.0, glow=0.0, wave=None):
        """Sinks everything where d < 0. d is the distance to the shore."""
        s.paint(smooth(1.5, 1.4, d), bank); s.paint(smooth(.05, -.05, d), edge, glow); s.paint(smooth(-.65, -.75, d), water, glow)
        if wave:
            w = noise(3.2, s.seed + 40, X * .45); s.paint(smooth(-1.2, -1.4, d) * smooth(.035, .025, abs(w - .5)), wave, glow)
        s.z -= depth * smooth(.15, -.35, d); s.free &= d > .6
        return s

    def river(s, width, colors, swing=5.0, at=0.0, **k):
        t = 2 * math.pi * Y / L
        s.mid = lambda y: at + swing * np.sin(2 * math.pi * y / L + s.seed) + swing * .5 * np.sin(4 * math.pi * y / L + s.seed * 2)
        d = abs(X - s.mid(Y)) - width / 2 + (noise(5, s.seed + 9) - .5) * 1.6
        s.free_river = d
        return s.below(d, *colors, **k)

    def lakes(s, amount, colors, size=15, **k):
        return s.below((noise(size, s.seed + 21) - amount) * -size * 1.7, *colors, **k)

    def path(s, width, color, edge, swing=6.0, at=0.0, seed=3):
        m = at + swing * np.sin(2 * math.pi * Y / L + seed) + swing * .4 * np.sin(6 * math.pi * Y / L + seed)
        d = abs(X - m) - width / 2 + (noise(3, s.seed + 13) - .5) * .7
        s.paint(smooth(.35, .3, d), edge); s.paint(smooth(.05, 0, d), color); s.free &= d > .5
        return s

    def terraces(s, colors, size=22, rise=.9, seed=0):
        n = noise(size, s.seed + 31 + seed); n = (n - n.min()) / (n.max() - n.min()) * len(colors) * .999
        k = np.floor(n); f = n - k
        for i, c in enumerate(colors): s.paint(k == i, c)
        s.z += (k + smooth(0, .035, f) - 1) * rise; s.level = k
        s.free &= (f > .12) & (f < .9)
        return s

    def build(s):
        """Makes the ground mesh, with the ends overlapping."""
        rows = np.arange(int(round((L + PAD + 2) / STEP))) - int(1 / STEP); idx = rows % len(ys); nx, ny = len(xs), len(rows)
        P = np.empty((ny, nx, 3), np.float32); P[..., 0] = xs; P[..., 1] = (rows * STEP + Y0)[:, None]; P[..., 2] = s.z[idx]
        i = np.arange((ny - 1) * nx).reshape(ny - 1, nx)[:, :-1].ravel(); q = np.stack([i, i + 1, i + nx + 1, i + nx], 1).astype(np.int32)
        me = bpy.data.meshes.new("g"); me.vertices.add(nx * ny); me.vertices.foreach_set("co", P.ravel()); me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel())
        me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(q), bool)); me.update()
        a = me.color_attributes.new("c", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([s.c[idx], s.glow[idx][..., None]], -1).astype(np.float32).ravel())
        m = bpy.data.materials.new("g"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); n = lambda k: t.nodes.new("ShaderNode" + k)
        v, d, e, add, o = n("VertexColor"), n("BsdfDiffuse"), n("Emission"), n("AddShader"), n("OutputMaterial"); v.layer_name = "c"
        for x in (d, e): t.links.new(v.outputs[0], x.inputs[0])
        t.links.new(v.outputs[1], e.inputs[1]); t.links.new(d.outputs[0], add.inputs[0]); t.links.new(e.outputs[0], add.inputs[1]); t.links.new(add.outputs[0], o.inputs[0])
        me.materials.append(m); ob = bpy.data.objects.new("g", me); bpy.context.scene.collection.objects.link(ob)

    def at(s, a, x, y): return a[int(y / STEP) % len(ys), min(max(int((x - xs[0]) / STEP), 0), len(xs) - 1)]

    def scatter(s, protos, n, gap, size, rnd, where=None, turn=True, sink=0.0, edge=2.0, taken=None):
        """Spreads copies around without overlaps. `gap` is measured between edges, in units."""
        pts = taken if taken is not None else s.__dict__.setdefault("pts", []); got = tries = 0
        while got < n and tries < n * 80:
            tries += 1; x, y, r = rnd.uniform(-W / 2 - edge, W / 2 + edge), rnd.uniform(0, L), rnd.uniform(*size)
            ok = s.at(s.free, x, y) if where is None else s.at(where, x, y)
            if not ok or any((x - a) ** 2 + min(abs(y - b), L - abs(y - b)) ** 2 < ((r + c) * .92 + gap) ** 2 for a, b, c in pts): continue
            pts.append((x, y, r)); got += 1
            place(rnd.choice(protos), x, y, float(s.at(s.z, x, y)) - sink, r, rnd.uniform(0, 6.28) if turn is True else (turn or 0) if not isinstance(turn, tuple) else rnd.choice(turn))
        return s

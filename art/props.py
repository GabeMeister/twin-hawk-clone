"""Things to put in the backgrounds. Each is about 1 unit in radius, seen from above."""
import math
from kit import Shape

T = 2 * math.pi


def many(f, rnd, n=3): return [f(rnd).data() for _ in range(n)]


def tree(c1, c2, trunk="6b4c36"):
    def f(r):
        s = Shape(); s.cone(0, 0, 0, .16, .12, 1.0, trunk, 8); k = r.randint(5, 6); o = r.random() * T
        for i in range(k): a = o + i * T / k; s.ball(.52 * math.cos(a), .52 * math.sin(a), 1.0 + r.random() * .15, .48, c1, lump=.05, rnd=r)
        s.ball(0, 0, 1.35, .62, c1, lump=.05, rnd=r); s.ball(-.18, .18, 1.62, .42, c2, lump=.05, rnd=r); return s
    return f
def pine(c1, c2, tip=None):
    """A fir with pointed branches. With `tip`, snow sits on the top."""
    def f(r):
        s = Shape(); n = 8
        for i, (z, q) in enumerate(((.2, 1.0), (.7, .78), (1.2, .54), (1.65, .32))):
            o = r.random() * 3; c = tip if tip and i > 1 else (c1, c2)[i % 2]
            v = [(q * (1 if k % 2 else .66) * math.cos(o + k * T / 2 / n), q * (1 if k % 2 else .66) * math.sin(o + k * T / 2 / n), z) for k in range(2 * n)] + [(0, 0, z + .95)]
            s.add(v, [(k, (k + 1) % (2 * n), 2 * n) for k in range(2 * n)], c)
        return s
    return f
def palm(c1="4f9a54", c2="77bb62"):
    def f(r):
        s = Shape(); s.cone(0, 0, 0, .10, .08, 1.5, "8a6a48", 8); o = r.random() * T
        for i in range(8): s.leaf(0, 0, 1.5, r.uniform(.9, 1.1), .34, o + i * T / 8, c1 if i % 2 else c2, .8, .35)
        return s
    return f
def acacia(c1, c2):
    def f(r):
        s = Shape(); s.cone(0, 0, 0, .10, .07, 1.2, "7a5a40", 7)
        for i in range(4): a = i * T / 4 + r.random(); s.ball(.4 * math.cos(a), .4 * math.sin(a), 1.3 + i * .05, .56, c2 if i == 3 else c1, sz=.22, rnd=r)
        return s
    return f
def bare(c="6d5f5a"):
    def f(r):
        s = Shape(); s.cone(0, 0, 0, .16, .05, 1.6, c, 7); o = r.random() * T
        for i in range(6):
            a = o + i * T / 6 + r.uniform(-.2, .2); l = r.uniform(.7, 1.0); s.leaf(0, 0, .8 + i * .1, l, .13, a, c, -.2, .3)
            s.leaf(l * .5 * math.cos(a), l * .5 * math.sin(a), 1.0 + i * .1, .42, .08, a + .7, c, -.1, .2)
        return s
    return f
def bamboo(c1, c2):
    def f(r):
        s = Shape()
        for i in range(6):
            x, y = r.uniform(-.6, .6), r.uniform(-.6, .6); s.cone(x, y, 0, .07, .06, 2.0, c2, 7); o = r.random() * T
            for j in range(5): s.leaf(x, y, 2.0, r.uniform(.4, .6), .15, o + j * T / 5, c1 if (i + j) % 2 else c2, .3, .15)
        return s
    return f
def rock(c="8d9096", top=None):
    def f(r):
        s = Shape(); n = r.randint(6, 8); o = r.random() * 3
        def ringed(x, y, q, h, col):
            a = [(o + i * T / n, q * r.uniform(.8, 1.05)) for i in range(n)]
            v = [(x + k * math.cos(t), y + k * math.sin(t), 0) for t, k in a] + [(x + k * .62 * math.cos(t), y + k * .62 * math.sin(t), h) for t, k in a]
            s.add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], col); s.add(v[n:], [tuple(range(n))], top or col)
        ringed(0, 0, .85, .8, c); ringed(.65, -.5, .36, .35, c); return s
    return f
def crystal(c1, c2, glow=.12):
    def f(r):
        s = Shape(); o = r.random() * T
        for i in range(6):
            a = o + i * T / 6; d = 0 if i == 0 else .5; h = 1.9 if i == 0 else r.uniform(.7, 1.3); q = .36 if i == 0 else .25; x, y = d * math.cos(a), d * math.sin(a)
            s.cone(x, y, 0, q * .8, q, h * .7, c1 if i % 2 else c2, 6, a, False, glow); s.cone(x, y, h * .7, q, 0, h * .4, c2 if i % 2 else c1, 6, a, False, glow)
        return s
    return f
def mushroom(cap, spot, stem="e9dcc3", glow=0):
    def f(r):
        s = Shape(); s.cone(0, 0, 0, .3, .22, .8, stem, 12); s.cone(0, 0, .7, 1.0, .72, .28, cap, 26, glow=glow); s.ball(0, 0, .98, .74, cap, sz=.55, glow=glow)
        for i in range(6): a = i * T / 6 + .3; s.ball(.62 * math.cos(a), .62 * math.sin(a), 1.12, .14, spot, sz=.4)
        s.ball(0, 0, 1.36, .2, spot, sz=.4); return s
    return f
def flower(petal, mid="e8c45a"):
    def f(r):
        s = Shape(); o = r.random() * T
        for i in range(4): s.leaf(0, 0, .1, 1.0, .3, o + .4 + i * T / 4, "5f9a55", .1, .1)
        for i in range(6): s.leaf(0, 0, .45, .72, .46, o + i * T / 6, petal, .1, .2)
        s.ball(0, 0, .52, .2, mid, sz=.6); return s
    return f
def bush(c1, c2):
    def f(r):
        s = Shape()
        for i in range(4): a = i * T / 4 + r.random(); s.ball(.45 * math.cos(a), .45 * math.sin(a), .25, .48, c1, sz=.8, rnd=r)
        s.ball(-.08, .08, .5, .46, c2, sz=.8, rnd=r); return s
    return f
def grass(c1, c2):
    def f(r):
        s = Shape(); o = r.random() * T
        for i in range(8): s.leaf(0, 0, .05, r.uniform(.6, 1.0), .16, o + i * T / 8, c1 if i % 2 else c2, .25, .4)
        return s
    return f
def cactus(c="5f9468", c2="85b581"):
    def f(r):
        s = Shape(); s.cone(0, 0, 0, .3, .28, 1.5, c, 12); s.ball(0, 0, 1.5, .3, c2)
        for a in (0, math.pi): x = .62 * math.cos(a); s.ball(x * .55, 0, .7, .34, c, sy=.5, sz=.5); s.cone(x, 0, .65, .19, .18, .5, c, 10); s.ball(x, 0, 1.15, .19, c2)
        return s
    return f
def reed(c="7f9a58"): return grass(c, "a3b56c")
def lily(c="5c9a62", bloom="e7a6bd"):
    def f(r):
        s = Shape(); o = r.random() * T; pts = [(.95 * math.cos(o + .35 + i * (T - .7) / 22), .95 * math.sin(o + .35 + i * (T - .7) / 22)) for i in range(23)] + [(0, 0)]
        s.flat(pts, .06, c); s.flat([(x * .8, y * .8) for x, y in pts], .08, "74b073")
        if bloom and r.random() < .5:
            for i in range(7): s.leaf(0, 0, .15, .45, .24, i * T / 7, bloom, 0, .3)
        return s
    return f

def house(wall, roof, hip=.35):
    def f(r):
        s = Shape(); l = r.uniform(1.5, 1.9); s.box(0, 0, 0, 1.15, l - .15, .8, wall); s.roof(0, 0, .75, 1.4, l, .75, roof, hip); s.box(.32, .3, .8, .2, .2, .75, wall); return s
    return f
def tower(wall, roof, n=20):
    def f(r):
        s = Shape(); s.cone(0, 0, 0, .75, .68, 2.2, wall, n); s.cone(0, 0, 2.2, .95, 0, 1.3, roof, n); return s
    return f
def keep(wall, roof, top="b8b2a4"):
    def f(r):
        s = Shape(); s.box(0, 0, 0, 1.5, 1.5, .9, wall); s.box(0, 0, .9, 1.25, 1.25, .03, top); s.box(0, 0, .9, .75, .75, .8, wall); s.box(0, 0, 1.7, .9, .9, .55, roof, top=.05)
        for a in (-1, 1):
            for b in (-1, 1): s.cone(a * .75, b * .75, 0, .3, .28, 1.3, wall, 16); s.cone(a * .75, b * .75, 1.3, .38, 0, .6, roof, 16)
            for i in range(4): s.box(a * .68, -.4 + i * .27, .9, .12, .14, .14, wall); s.box(-.4 + i * .27, a * .68, .9, .14, .12, .14, wall)
        return s
    return f
def steps(c1, c2, stair, n=5):
    def f(r):
        s = Shape(); h = .24
        for i in range(n): q = 2 * (1 - i * .16); s.box(0, 0, i * h, q, q, h, c1 if i % 2 else c2)
        s.box(0, 0, n * h, .5, .5, .32, c2); s.box(0, 0, n * h + .32, .62, .62, .1, stair)
        for k in range(4):
            a = k * T / 4
            for i in range(9): t = i / 9; d = 1.08 - .74 * t; s.box(d * math.cos(a), d * math.sin(a), 0, .12, .36, .1 + n * h * t, stair if i % 2 else c1, a)
        return s
    return f
def pyramid(c1, c2):
    def f(r):
        s = Shape(); s.box(0, 0, 0, 2.15, 2.15, .1, c2); s.box(0, 0, .1, 1.95, 1.95, 1.35, c1, top=.14); s.box(0, 0, 1.4, .29, .29, .22, c2, top=.02); return s
    return f
def dome(wall, top, n=26):
    def f(r):
        s = Shape(); s.box(0, 0, 0, 1.7, 1.7, .7, wall); s.cone(0, 0, .7, .72, .7, .2, wall, n); s.ball(0, 0, .9, .68, top, sz=.85); s.cone(0, 0, 1.45, .07, .02, .3, wall, 8); return s
    return f
def pod(c="dfe5ea", c2="7fa9bd"):
    def f(r):
        s = Shape(); s.cone(0, 0, 0, 1.0, .95, .2, "aab3bd", 26); s.ball(0, 0, .2, .82, c, sz=.7); s.ring(0, 0, .42, .77, .05, c2); s.cone(0, 0, .74, .26, .24, .08, c2, 16); s.box(.95, 0, 0, .5, .4, .35, c); return s
    return f
def igloo(r):
    s = Shape(); s.ball(0, 0, 0, .85, "e9f2f8", sz=.8); s.ring(0, 0, .3, .8, .035, "bcd3e2"); s.ring(0, 0, .52, .56, .03, "bcd3e2"); s.box(0, -.9, 0, .5, .5, .42, "d4e4ee"); return s
def tent(c1, c2, n=8):
    def f(r):
        s = Shape(); o = r.random()
        for i in range(n):
            a, b = o + i * T / n, o + (i + 1) * T / n; q = [(math.cos(a), math.sin(a)), (math.cos(b), math.sin(b))]; c = c1 if i % 2 else c2
            s.add([(x, y, .5) for x, y in q] + [(0, 0, 1.45)] + [(x * .95, y * .95, 0) for x, y in q], [(0, 1, 2), (3, 4, 1, 0)], c)
        s.ball(0, 0, 1.46, .08, c1); return s
    return f
def umbrella(c1, c2): return lambda r: tent(c1, c2, 10)(r)
def mill(wall="efe6d4", roof="b0604c", blade="f3eee2"):
    def f(r):
        s = Shape(); s.cone(0, 0, 0, .55, .42, 1.6, wall, 12); s.cone(0, 0, 1.6, .5, 0, .5, roof, 12); o = r.random()
        for i in range(4): a = o + i * T / 4; s.box(.55 * math.cos(a), .55 * math.sin(a), 2.0, 1.05, .26, .04, blade, a); s.box(.55 * math.cos(a), .55 * math.sin(a), 2.04, 1.1, .05, .04, "8a6a50", a)
        s.ball(0, 0, 2.05, .12, "8a6a50"); return s
    return f
def block(walls, accent):
    def f(r):
        s = Shape(); c = r.choice(walls); k = r.randint(0, 3); h = r.uniform(1.0, 2.6)
        if k == 0: s.box(0, 0, 0, 1.7, 1.7, h, c); s.box(0, 0, h, 1.45, 1.45, .02, accent); s.box(.3, .3, h, .5, .4, .25, c)
        elif k == 1: s.box(0, 0, 0, 1.7, 1.7, h * .6, c); s.box(0, 0, 0, 1.1, 1.1, h, c); s.box(0, 0, h, .5, .5, .3, accent)
        elif k == 2: s.box(-.42, 0, 0, .8, 1.7, h, c); s.box(.45, .3, 0, .85, 1.05, h * .6, walls[0]); s.box(.45, .3, h * .6, .6, .7, .03, accent)
        else: s.cone(0, 0, 0, .85, .85, h, c, 28); s.cone(0, 0, h, .62, .62, .04, accent, 28)
        return s
    return f
def pillar(c="d9d3c2", c2="b9b19c"):
    def f(r):
        s = Shape(); n = 6; o = r.random()
        for i in range(n):
            a = o + i * T / n; h = r.choice((.25, .7, 1.3, 1.3)); x, y = .78 * math.cos(a), .78 * math.sin(a); s.box(x, y, 0, .36, .36, .12, c2, a); s.cone(x, y, .12, .13, .12, h, c, 12)
            if h > 1: s.box(x, y, h + .1, .34, .34, .12, c2, a)
        s.cone(0, 0, 0, .5, .5, .08, c2, 24); return s
    return f
def hall(c="ebe5d6", roof="c98b6a"):
    def f(r):
        s = Shape(); s.box(0, 0, 0, 1.5, 2.1, .18, c); s.roof(0, 0, .95, 1.3, 1.9, .32, roof)
        for i in range(5):
            for a in (-1, 1): s.cone(a * .58, -.85 + i * .425, .18, .08, .08, .8, c, 8)
        return s
    return f
def gate(c="b5543f"):
    def f(r):
        s = Shape(); s.box(0, 0, 1.3, 2.1, .24, .14, c); s.box(0, 0, 1.0, 1.7, .14, .1, c); s.box(0, 0, 1.44, 2.25, .3, .05, "4b4650")
        for a in (-1, 1): s.cone(a * .7, 0, 0, .13, .11, 1.3, c, 10)
        return s
    return f
def obelisk(c, c2):
    def f(r): s = Shape(); s.box(0, 0, 0, .9, .9, .2, c2); s.box(0, 0, .2, .5, .5, 2.2, c, top=.7); s.box(0, 0, 2.4, .35, .35, .3, c2, top=.05); return s
    return f
def grave(c="9a9ea8"):
    def f(r):
        s = Shape(); s.box(0, -.25, 0, .8, 1.3, .06, "6f6a5e"); k = r.random()
        if k < .6: s.box(0, .5, 0, .75, .22, .8, c); s.ball(0, .5, .8, .375, c, sy=.3, sz=.6)
        else: s.box(0, .5, 0, .18, .18, 1.1, c); s.box(0, .5, .65, .7, .18, .18, c)
        return s
    return f
def boat(hull, sail):
    def f(r):
        s = Shape(); p = [(0, 1.0), (.34, .45), (.38, -.4), (.26, -.9), (-.26, -.9), (-.38, -.4), (-.34, .45)]; n = len(p)
        v = [(x * .8, y * .9, 0) for x, y in p] + [(x, y, .35) for x, y in p]; s.add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], hull); s.flat([(x * .82, y * .88) for x, y in p], .36, "c9a678")
        s.cone(0, .05, .3, .05, .04, 1.4, "7a5a40", 7)
        if sail: s.add([(-.62, .15, 1.2), (.62, .15, 1.2), (.7, -.12, .75), (-.7, -.12, .75), (.6, .02, .45), (-.6, .02, .45)], [(0, 1, 2, 3), (3, 2, 4, 5)], sail)
        else: s.box(0, -.4, .35, .42, .5, .3, "e8e2d2")
        return s
    return f
def berg(r):
    s = rock("9fc6da", "eef6fa")(r); return s
def donut(ice, base="d9a869"):
    def f(r):
        s = Shape(); s.ring(0, 0, .3, .64, .34, base, .9); s.ring(0, 0, .4, .64, .3, ice, .95)
        for i in range(12): a = i * T / 12 + r.random() * .3; q = r.uniform(.5, .78); s.box(q * math.cos(a), q * math.sin(a), .66, .14, .05, .05, r.choice(("fff4e2", "8cc7c0", "f0d27a")), r.random() * 3)
        return s
    return f
def cake(c1, c2, top="c9545c"):
    def f(r):
        s = Shape(); s.cone(0, 0, 0, 1.0, 1.0, .5, c1, 30); s.cone(0, 0, .5, .72, .72, .42, c2, 30); s.cone(0, 0, .92, .42, .42, .36, c1, 30); s.ball(0, 0, 1.36, .16, top)
        for i in range(12): a = i * T / 12; s.ball(.86 * math.cos(a), .86 * math.sin(a), .5, .1, c2)
        return s
    return f
def swirl(c1, c2):
    def f(r):
        s = Shape(); n = 12; s.box(0, -1.5, .08, .12, 1.4, .1, "f4ecdc"); s.cone(0, 0, 0, .94, .94, .2, c1, 36)
        for i in range(0, n, 2):
            a = [(q / 8, (i + 1.6 * q / 8) * T / n) for q in range(9)]; b = [(q / 8, (i + 1 + 1.6 * q / 8) * T / n) for q in range(8, 0, -1)]
            s.flat([(.92 * q * math.cos(t), .92 * q * math.sin(t)) for q, t in a + b], .21, c2)
        return s
    return f
def cane(c1="c95560", c2="f6eee4"):
    def f(r):
        s = Shape(); n = 12
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            if t0 < .62: y = -.95 + t0 / .62 * 1.4; s.box(.35, y + .06, .05, .24, 1.4 / (n * .62) + .01, .22, c1 if i % 2 else c2)
            else: a0 = (t0 - .6667) / .3333 * math.pi; a1 = (t1 - .6667) / .3333 * math.pi; s.ring(0, .5, .16, .35, .13, c1 if i % 2 else c2, 1, max(a0, 0), a1)
        return s
    return f
def drop(c, glow=0):
    def f(r): s = Shape(); s.cone(0, 0, 0, .9, .75, .35, c, 24, glow=glow); s.ball(0, 0, .35, .72, c, sz=.8); s.cone(-.1, .1, .8, .3, 0, .5, c, 16); return s
    return f
def gear(c, c2, n=10):
    def f(r):
        s = Shape(); s.cone(0, 0, 0, .78, .78, .3, c, 36)
        for i in range(n): a = i * T / n; s.box(.86 * math.cos(a), .86 * math.sin(a), 0, .3, .28, .3, c, a)
        s.cone(0, 0, .3, .58, .58, .04, c2, 36); s.cone(0, 0, .3, .24, .24, .16, c, 20); return s
    return f
def coral(c1, c2):
    def f(r):
        s = Shape(); o = r.random() * T
        for i in range(7):
            a = o + i * T / 7
            for j in range(4): d = .22 + j * .22; b = a + (r.uniform(-.25, .25) if j else 0); s.ball(d * math.cos(b), d * math.sin(b), .3 + j * .16, .17 - j * .015, c1 if (i + j) % 2 else c2)
        return s
    return f
def star(c="d98a5c"):
    def f(r): s = Shape(); o = r.random() * T; [s.leaf(0, 0, .15, 1.0, .5, o + i * T / 5, c, .15, .1) for i in range(5)]; return s
    return f
def pumpkin(c="d07f3c", c2="b86a30"):
    def f(r):
        s = Shape()
        for i in range(8): a = i * T / 8; s.ball(.42 * math.cos(a), .42 * math.sin(a), .42, .42, c if i % 2 else c2, sz=.95)
        s.cone(0, 0, .75, .1, .06, .35, "5f7a45", 7); s.leaf(0, 0, .85, .6, .36, r.random() * T, "6f9450", .2, .1); return s
    return f
def book(cs):
    def f(r):
        s = Shape(); z = 0
        for i in range(r.randint(1, 3)): t = r.uniform(-.4, .4); c = r.choice(cs); s.box(0, 0, z, 1.2, 1.65, .05, c, t); s.box(.03, 0, z + .05, 1.1, 1.55, .2, "efe6d2", t); s.box(0, 0, z + .25, 1.2, 1.65, .05, c, t); s.box(0, 0, z + .3, .7, .12, .01, "e2cd92", t); z += .3
        return s
    return f
def shelf(cs, wood="8a6248"):
    def f(r):
        s = Shape(); s.box(0, 0, 0, 2.6, .8, 1.3, wood); x = -1.2
        while x < 1.1: w = r.uniform(.1, .2); s.box(x + w / 2, 0, 1.3, w * .92, r.uniform(.45, .62), r.uniform(.15, .4), r.choice(cs)); x += w
        return s
    return f
def lantern(c, glow=.7):
    def f(r): s = Shape(); s.box(0, 0, .6, 1.3, 1.3, 1.1, c, glow=glow); s.box(0, 0, 1.7, 1.55, 1.55, .3, "4a3f4c", top=.45); [s.box(a * .62, b * .62, .55, .14, .14, 1.2, "4a3f4c") for a in (-1, 1) for b in (-1, 1)]; return s
    return f
def cloud(c="f4f6fb"):
    def f(r):
        s = Shape(); n = r.randint(5, 7)
        for i in range(n): a = i * T / n; q = r.uniform(.36, .5); s.ball(.6 * math.cos(a), .38 * math.sin(a), q * .4, q, c, sz=.7)
        s.ball(0, 0, .3, .55, c, sz=.8); return s
    return f
def isle(top, side, deco):
    def f(r):
        s = Shape(); n = 14; o = [r.uniform(.82, 1.05) for _ in range(n)]
        p = [(o[i] * math.cos(i * T / n), o[i] * math.sin(i * T / n)) for i in range(n)]
        v = [(x, y, 1.6) for x, y in p] + [(x * .97, y * .97, 1.45) for x, y in p] + [(x * .35, y * .35, .2) for x, y in p]
        s.add(v[:n], [tuple(range(n))], top); s.add(v, [(i + n, (i + 1) % n + n, (i + 1) % n, i) for i in range(n)] + [(i + 2 * n, (i + 1) % n + 2 * n, (i + 1) % n + n, i + n) for i in range(n)], side)
        for k in range(3): a = r.random() * T; q = r.uniform(.25, .6); x, y = q * math.cos(a), q * math.sin(a); [s.ball(x + e * .12, y + g * .12, 1.8, .2, deco, lump=.05) for e, g in ((-1, 0), (1, 0), (0, 1))]; s.ball(x, y, 1.95, .19, deco)
        return s
    return f
def planet(c1, c2, ring=None):
    def f(r):
        s = Shape(); s.ball(0, 0, 0, .7 if ring else .95, c1)
        s.ring(0, 0, .28, .60 if ring else .87, .05, c2); s.ball(-.12, .12, .3, .5 if ring else .7, c2)
        if ring: s.cone(0, 0, .02, 1.12, 1.12, .02, ring, 40); s.cone(0, 0, .03, .86, .86, .02, c2, 40); s.ball(0, 0, .06, .7, c1); s.ball(-.12, .12, .22, .56, c2)
        return s
    return f
def crater(rim, floor):
    def f(r): s = Shape(); s.ring(0, 0, 0, .82, .2, rim, .9); s.cone(0, 0, .01, .74, .74, .02, floor, 30); return s
    return f
def pool(rim, water, inner, glow=0):
    def f(r): s = Shape(); s.ring(0, 0, 0, .86, .16, rim, .9); s.cone(0, 0, .02, .84, .84, .03, water, 30, glow=glow); s.cone(0, 0, .06, .55, .55, .01, inner, 30, glow=glow); return s
    return f
def bale(r): s = Shape(); s.cone(0, 0, 0, .8, .8, .7, "d3b266", 24); s.ring(0, 0, .7, .5, .03, "b8954f"); s.ring(0, 0, .7, .25, .03, "b8954f"); return s
def crate(cs):
    def f(r):
        s = Shape(); c = r.choice(cs); s.box(0, 0, 0, .95, 2.1, .85, c)
        for i in range(6): s.box(0, -.85 + i * .34, .85, .88, .1, .04, c)
        return s
    return f
def brick(cs):
    def f(r):
        s = Shape(); c = r.choice(cs); a, b = r.choice(((2, 2), (2, 3), (2, 4))); u = .46; s.box(0, 0, 0, a * u, b * u, .45, c)
        for i in range(a):
            for j in range(b): s.cone((i - (a - 1) / 2) * u, (j - (b - 1) / 2) * u, .45, .14, .14, .1, c, 14)
        return s
    return f
def cube(cs):
    def f(r): s = Shape(); c = r.choice(cs); s.box(0, 0, 0, 1.3, 1.3, 1.3, "e8d6b4"); s.box(0, 0, 1.3, 1.05, 1.05, .03, c); s.box(0, 0, 1.33, .5, .5, .02, "f3e8d0", .78); return s
    return f
def ribs(c="e6dcc6"):
    def f(r):
        s = Shape()
        for i in range(8):
            y = -.9 + i * .22; w = .55 * math.sin(math.pi * (i + 1.5) / 10) + .12; s.ball(0, y, .3, .1, c)
            for a in (-1, 1): s.leaf(0, y, .3, w * 1.4, .1, math.pi / 2 - a * 1.35, c, .3, .3)
        s.ball(0, 1.05, .3, .3, c, sy=1.25, sz=.7); [s.ball(a * .12, 1.15, .5, .07, "7a6a58") for a in (-1, 1)]; return s
    return f
def egg(c="ece2cd", c2="a9b890"):
    def f(r): s = Shape(); s.ring(0, 0, .1, .7, .25, "9a7a54"); [s.ball(x, y, .35, .3, c, sy=1.25) for x, y in ((-.28, 0), (.28, .1), (0, -.3))]; return s
    return f
def cup(c, tea="a8653c"):
    def f(r): s = Shape(); s.cone(0, 0, 0, 1.05, 1.1, .1, c, 34); s.cone(0, 0, .1, .4, .68, .62, c, 30); s.ring(0, 0, .72, .66, .05, c); s.cone(0, 0, .71, .62, .62, .04, tea, 30); s.ring(.82, 0, .5, .2, .06, c); return s
    return f
def wheel(cs):
    def f(r):
        s = Shape(); s.cone(0, 0, 0, 1.0, 1.0, .12, "e9dfce", 36); s.ring(0, 0, .5, .8, .05, "f2ece0")
        for i in range(8): a = i * T / 8; s.box(.4 * math.cos(a), .4 * math.sin(a), .48, .8, .06, .05, "f2ece0", a); s.cone(.8 * math.cos(a), .8 * math.sin(a), .4, .17, .17, .25, cs[i % len(cs)], 12)
        s.cone(0, 0, .4, .2, .2, .25, cs[0], 16); return s
    return f
def rocket(r):
    s = Shape(); s.cone(0, 0, 0, 1.0, 1.0, .1, "8f98a3", 8)
    for i in range(3): a = i * T / 3; s.box(.42 * math.cos(a), .42 * math.sin(a), .1, .6, .1, .8, "b0604c", a)
    s.cone(0, 0, .1, .4, .44, 1.6, "e8ebee", 24); s.cone(0, 0, 1.7, .44, 0, .9, "b0604c", 24); return s
def plane(c="9fb4c4", c2="6f8ca6"):
    def f(r):
        s = Shape(); s.ball(0, 0, .4, .16, c, sy=6.0); s.add([(-1, -.25, .4), (0, .3, .4), (1, -.25, .4), (1, -.42, .4), (0, -.1, .4), (-1, -.42, .4)], [(0, 5, 4, 1), (1, 4, 3, 2)], c); s.add([(-.38, -.92, .45), (0, -.62, .45), (.38, -.92, .45), (0, -.85, .45)], [(0, 3, 1), (1, 3, 2)], c2); return s
    return f
def train(c):
    def f(r):
        s = Shape(); s.box(0, 0, .1, .62, 2.2, .6, c); s.box(0, 0, .7, .5, 2.1, .1, c, top=.8)
        for i in range(3): s.box(0, -.7 + i * .7, .8, .26, .3, .06, "c9ccd0")
        return s
    return f
def car(cs):
    def f(r): s = Shape(); c = r.choice(cs); s.box(0, 0, .1, .85, 1.8, .3, c); s.box(0, -.1, .4, .72, .95, .25, "4d5a6b", top=.8); s.box(0, -.12, .65, .55, .6, .02, c); return s
    return f
def chip(r):
    s = Shape(); s.box(0, 0, 0, 1.5, 1.5, .3, "39434a"); s.box(0, 0, .3, 1.0, 1.0, .03, "55626b")
    for i in range(6):
        for a in (-1, 1): s.box(a * .85, -.6 + i * .24, 0, .25, .1, .1, "c2b27e"); s.box(-.6 + i * .24, a * .85, 0, .1, .25, .1, "c2b27e")
    return s
def pencil(c):
    def f(r): s = Shape(); s.box(0, 0, 0, .3, 1.7, .28, c); s.box(0, -.95, 0, .3, .22, .28, "d99aa0"); s.add([(-.15, .85, 0), (.15, .85, 0), (.15, .85, .28), (-.15, .85, .28), (0, 1.25, .14)], [(3, 2, 4), (0, 3, 4), (2, 1, 4)], "e7cfa2"); return s
    return f
def hive(c, c2):
    def f(r): s = Shape(); s.cone(0, 0, 0, 1.0, 1.0, .3, c2, 6, math.pi / 6, False); s.cone(0, 0, .3, .8, .8, .01, c, 6, math.pi / 6, False); return s
    return f

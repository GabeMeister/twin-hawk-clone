"""Every place in the game, in order. Run: python art/places.py OUT_DIR SCALE SAMPLES [name ...]

The game shuffles them. Their order here must match places.js."""
import math, os, random, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import kit
from kit import Ground, X, Y, L, W, noise, smooth
from props import *

# Water colors: deep, edge, bank, wave highlight.
RIVER = ("4f9fa8", "7fc0bd", "c9b98a"); SEA = ("3f8fae", "72bcc4", "e0cf9f"); ICE = ("a9cfe0", "c9e2ec", "e3edf3")
FULL = np.ones_like(X, bool)
STONE = ("a9a698", "8f8d80")


def cells(size):
    """Which grid square each point is in, and where inside it. `size` must divide L."""
    return np.floor((X + W / 2) / size), np.floor(Y / size), (X + W / 2) % size, Y % size

def rnd2(i, j, seed, rep):
    t = np.random.default_rng(seed).random((rep, 64)); return t[(j % rep).astype(int), (i % 64).astype(int)]

def roads(g, size, width, road, line, walk):
    i, j, u, v = cells(size); d = np.minimum(np.minimum(u, size - u), np.minimum(v, size - v)) - width / 2
    g.paint(d < .5, walk); g.paint(d < 0, road)
    dash = lambda a, b: (np.minimum(a, size - a) < .09) & (np.mod(b, 2) < 1) & (np.minimum(b, size - b) > width / 2 + .4)
    g.paint(dash(u, v) | dash(v, u), line); g.free &= d > .5

def lots(g, size, protos, scale, rnd, skip=.0, turn=(0, math.pi / 2, math.pi, -math.pi / 2)):
    for j in range(round(L / size)):
        for i in range(-1, math.ceil(W / size) + 1):
            if rnd.random() < skip: continue
            x, y = -W / 2 + (i + .5) * size, (j + .5) * size
            if abs(x) < W / 2 + size: kit.place(rnd.choice(protos), x, y, 0, scale, rnd.choice(turn))

def fields(g, size, pairs, seed, gap=.35, row=.9, edge="b7a878"):
    i, j, u, v = cells(size); r = rnd2(i, j, seed, round(L / size)); k = np.floor(r * len(pairs)).astype(int)
    across = np.floor(r * 97) % 2 == 0; s = np.where(across, v, u) % row
    for n, (a, b) in enumerate(pairs): g.paint((k == n), a); g.paint((k == n) & (s < row * .5), b)
    g.z += np.where(s < row * .5, .18, 0); d = np.minimum(np.minimum(u, size - u), np.minimum(v, size - v)); g.paint(d < gap, edge); g.z = np.where(d < gap, 0, g.z)

def checker(g, size, a, b):
    i, j, u, v = cells(size); g.paint((i + j) % 2 == 0, a); g.paint((i + j) % 2 == 1, b)

def planks(g, width, a, b, line):
    i = np.floor((X + W / 2) / width); g.paint(rnd2(i, np.floor((Y + i * 7.3) / 13.5), 5, 8) > .5, b); u = (X + W / 2) % width
    g.paint((u < .07) | ((Y + i * 7.3) % 13.5 < .07), line)

def shore(g, colors, side, at, swing=3.5):
    d = side * (X - at - swing * np.sin(2 * math.pi * Y / L + g.seed) - swing * .4 * np.sin(6 * math.pi * Y / L)) + (noise(6, g.seed + 3) - .5) * 2.5
    g.below(d, *colors, depth=.5); return d


P = {}
def theme(title, **light):
    def add(f): P[f.__name__] = (title, light, f); return f
    return add


@theme("Jungle")
def jungle(r):
    g = Ground(("4d8b4c", "5b9a53", "42794a"), 1).river(5, RIVER, wave="8fcdc6")
    g.scatter(many(tree("3f7d48", "5a9c55"), r, 4), 70, -.5, (2.0, 3.0), r); g.scatter(many(palm(), r), 40, -.6, (1.6, 2.3), r); g.scatter(many(grass("5da356", "3f7d48"), r), 60, 0, (.6, 1.0), r); return g
@theme("Candy shop")
def candy(r):
    g = Ground(("e9c3c4",), 2); checker(g, 4.5, "e7bfc3", "f1ddd0")
    g.scatter(many(cake("f1e4d3", "d98f9c"), r) + many(cake("c8a07e", "f1e4d3"), r, 2), 9, 1.2, (2.6, 3.4), r); g.scatter(many(donut("d98f9c"), r) + many(donut("8a5a44"), r) + many(donut("9cc9bd"), r), 14, 1, (1.7, 2.3), r)
    g.scatter(many(swirl("e8d9c4", "c96a78"), r, 1) + many(swirl("f0e2c8", "79b0a8"), r, 1), 10, 1.2, (1.6, 2.0), r); g.scatter(many(cane(), r, 1), 10, .8, (1.6, 2.1), r); return g
@theme("Aztec desert")
def desert(r):
    g = Ground(("d8b77f", "dfc18c", "cfab74"), 3, 12).path(3, "e3cb9b", "c9a771")
    g.scatter(many(steps("c79f6c", "d9b682", "b57f58"), r, 1), 4, 5, (5.2, 6.4), r, turn=(0,)); g.scatter(many(pillar("dcc79b", "bfa273"), r), 5, 2, (1.8, 2.4), r); g.scatter(many(cactus(), r, 1), 18, 1, (.9, 1.4), r); g.scatter(many(rock("b98f62", "d0a878"), r), 18, 1, (.6, 1.4), r); return g
@theme("Winter wonderland", sun="fff4e6", ambient="bcd3f5")
def winter(r):
    g = Ground(("dbe6ee", "e6eef3", "cfdeea"), 4, 13).lakes(.63, ICE, depth=.4)
    g.scatter(many(pine("4f7f78", "6a9a8e", "eaf2f6"), r, 4), 70, -.2, (1.5, 2.4), r); g.scatter(many(igloo, r, 1), 4, 2, (2.0, 2.4), r); g.scatter(many(rock("9fb2c2", "e6eef4"), r), 16, .5, (.6, 1.3), r); return g
@theme("Ocean")
def ocean(r):
    g = Ground(("93bf72", "a4ca7c"), 5, 8).below((noise(26, 77) - .64) * 45, "3f8fae", "79c4c6", "e3d3a2", depth=.9, wave="5fa8c0")
    land = g.free.copy(); sea = (noise(26, 77) - .64) * 45 < -3; g.scatter(many(palm(), r), 40, -.4, (1.2, 1.9), r, land); g.scatter(many(boat("a8694c", "f0e8d8"), r, 1) + many(boat("5f7f96", "dcb06a"), r, 1), 7, 5, (1.6, 2.1), r, sea); return g
@theme("City")
def city(r):
    g = Ground(("a7b7a0",), 6); roads(g, 9, 2.2, "6f7884", "c9ccc4", "b4b8b6"); lots(g, 9, many(block(["b8bfc6", "a3b1bf", "c9bfae", "b59f90"], "8b98a6"), r, 9) + many(tree("6f9f6a", "8ab87c"), r, 2), 2.7, r); g.scatter(many(car(["b0604c", "d9c27a", "5f86a3", "e2e2dc"]), r, 5), 22, 1, (.55, .6), r, where=~g.free, turn=(0,)); return g

@theme("Great plains")
def plains(r):
    g = Ground(("8fb56a", "9dc074", "7fa862"), 7, 14).path(2.2, "d6c08c", "b3ab6c"); g.scatter(many(tree("6b9f58", "8bbb68"), r), 20, .5, (1.6, 2.6), r); g.scatter(many(pillar(), r), 5, 2, (1.8, 2.3), r); g.scatter(many(rock("9a9c96"), r), 14, 1, (.6, 1.3), r); g.scatter(many(grass("a9ca7c", "7fa862"), r), 60, 1, (.5, .8), r); return g
@theme("Cherry blossom valley")
def blossom(r):
    g = Ground(("9fbf84", "adc98e", "dfb9bf"), 8, 11).river(3.6, RIVER, 4, 4, wave="8fcdc6").path(1.6, "dccaa0", "b5b17c", 2, -12); g.scatter(many(tree("dba0ae", "ecc0c6"), r, 4), 48, 0, (1.7, 2.8), r); g.scatter(many(gate(), r, 1), 4, 2, (1.8, 2.1), r, turn=(0,)); g.scatter(many(rock(), r), 12, .5, (.6, 1.1), r); return g
@theme("Autumn forest")
def autumn(r):
    g = Ground(("b99a5c", "c5a766", "a98a52"), 9).path(2.4, "d8c194", "a3854e"); g.scatter(many(tree("c0703f", "d68f4f"), r) + many(tree("b58a3c", "d1aa55"), r) + many(tree("9f5340", "bd6d4d"), r), 75, -.3, (1.6, 2.8), r); g.scatter(many(rock("8f8a7e"), r), 14, .4, (.6, 1.2), r); return g
@theme("Volcano", ambient="b8a9c4", sun="ffd9b8")
def volcano(r):
    g = Ground(("5d545e", "6a5f67", "50484f"), 10).river(3.4, ("c9623a", "dd8a4a", "443c44"), glow=.35, depth=1.3).lakes(.70, ("c9623a", "dd8a4a", "443c44"), glow=.35); g.scatter(many(rock("4a4249", "6e636b"), r, 5), 60, 0, (.8, 2.4), r); g.scatter(many(crater("6a5d63", "b5573a"), r, 1), 5, 1, (2.0, 2.8), r); g.scatter(many(bare("3f383d"), r), 12, .5, (1.2, 1.7), r); return g
@theme("Mushroom woods")
def mushrooms(r):
    g = Ground(("6f8f6b", "7d9c74", "63825f"), 11).path(2, "b8ab84", "7f8a62"); g.scatter(many(mushroom("b4574e", "efe3cf"), r, 1) + many(mushroom("8a6f9e", "e4d6e6"), r, 1) + many(mushroom("c99a55", "f3e6c8"), r, 1), 36, .1, (1.3, 3.0), r); g.scatter(many(bush("587f58", "76a06c"), r), 34, .2, (.8, 1.3), r); g.scatter(many(grass("8fb07f", "5b7f58"), r), 30, .3, (.6, .9), r); return g
@theme("Crystal cave", ambient="9fb0e8", sun="d9e0ff", light=.85)
def crystals(r):
    g = Ground(("565a7e", "62678c", "4b4e70"), 12).lakes(.62, ("4a8fa6", "6fb3bf", "6a6e94"), glow=.12); g.scatter(many(crystal("7fb6cf", "a6d3e0"), r) + many(crystal("9a86c9", "bfaee2"), r) + many(crystal("c98fb8", "e0b5d2"), r, 2), 40, .2, (1.1, 2.6), r); g.scatter(many(rock("4a4d6e", "666b92"), r), 40, .1, (.8, 1.8), r); return g
@theme("Sky islands")
def skyislands(r):
    g = Ground(("8fbfe0", "9ccae6", "84b5da"), 13, 18); g.scatter(many(isle("93bd72", "a58a70", "6b9f58"), r, 5), 13, 1.2, (2.6, 4.8), r); g.scatter(many(cloud(), r, 4), 34, .2, (1.4, 2.8), r, turn=(0,)); return g
@theme("Outer space", ambient="8f97d8", sun="fff0dc", light=.9)
def space(r):
    g = Ground(("2c2f55", "343864", "3d3a6e"), 14, 20); n = noise(1.1, 91); g.paint(smooth(.80, .82, n), "7d84b8"); g.scatter(many(planet("b8785e", "d39a78"), r, 1) + many(planet("5f8fa8", "86b5c4"), r, 1) + many(planet("c9a86a", "e0c890", "a08c78"), r, 1) + many(planet("8a78b5", "aa9ad0"), r, 1), 9, 2.5, (2.0, 4.0), r); g.scatter(many(rock("5f6088", "7f80a8"), r), 26, .6, (.5, 1.3), r); return g
@theme("Moon base", ambient="aab4d8")
def moonbase(r):
    g = Ground(("a3a6b2", "adb0bb", "989ba8"), 15, 14); g.path(2, "bcbfc8", "8f929e"); g.scatter(many(pod(), r, 1), 8, 1.5, (2.0, 2.8), r); g.scatter(many(rocket, r, 1), 3, 2, (2.0, 2.4), r); g.scatter(many(crater("b6b9c4", "8c8f9c"), r, 1), 26, .5, (.9, 2.8), r); return g
@theme("Coral reef")
def reef(r):
    g = Ground(("4fa0a8", "5cadb0", "d3c79c"), 16, 10); g.scatter(many(coral("c97a72", "dd9a88"), r) + many(coral("c9a060", "e0c07f"), r) + many(coral("9a7fb0", "b89fcc"), r), 46, .1, (1.2, 2.4), r); g.scatter(many(grass("4f8f76", "6fae8a"), r), 40, .2, (.9, 1.6), r); g.scatter(many(star(), r, 1), 8, 1, (.9, 1.2), r); g.scatter(many(rock("6f8f94", "86a6a8"), r), 18, .3, (.8, 1.6), r); return g
@theme("Swamp", ambient="b4c8b8")
def swamp(r):
    g = Ground(("6d7a4e", "798658", "5f6c47"), 17).lakes(.47, ("56705c", "6c8768", "7f7a50"), depth=.5); water = ~g.free; g.scatter(many(bare("5c5347"), r), 24, .5, (1.6, 2.5), r); g.scatter(many(lily("6f9458", None), r), 40, .3, (.7, 1.2), r, water); g.scatter(many(reed(), r), 50, .2, (.7, 1.1), r); g.scatter(many(bush("5f7448", "7a8f56"), r), 24, .2, (1.0, 1.7), r); return g
@theme("Graveyard", ambient="9fa8d6", sun="dfe0ff", light=.85)
def graveyard(r):
    g = Ground(("66735f", "707d68", "5b6756"), 18).path(2.4, "9a9484", "565f50"); g.scatter(many(hall("9d9aa2", "5f5f74"), r, 1), 3, 3, (2.6, 3.0), r, turn=(0,)); g.scatter(many(grave("b0b4bf"), r, 5), 46, .5, (1.4, 1.8), r, turn=(0, .1, -.1)); g.scatter(many(bare("4c4648"), r), 14, .5, (1.7, 2.5), r); g.scatter(many(pumpkin("a8683c", "8f5834"), r, 1), 7, .6, (1.2, 1.5), r); return g
@theme("Pumpkin patch")
def pumpkins(r):
    g = Ground(("93854f", "9f9058", "877a48"), 19); fields(g, 12, [("8f7d4c", "7f9450"), ("97854f", "8a9a55")], 3, .9, 1.5, "c9b27c"); g.scatter(many(pumpkin(), r, 2), 40, .7, (1.5, 2.3), r); g.scatter(many(house("d9c9a8", "9a5444"), r, 2), 4, 2, (2.4, 2.8), r, turn=(0, math.pi / 2)); g.scatter(many(bale, r, 1), 9, .6, (1.0, 1.2), r); return g
@theme("Farmland")
def farm(r):
    g = Ground(("9db46a",), 20); fields(g, 12, [("c9b260", "b89f50"), ("86a75c", "759750"), ("a98a5c", "977a50"), ("a9c072", "98b064")], 8, .7, 1.2, "c9b98a"); g.scatter(many(house("e6dcc6", "a8523f"), r, 2), 6, 2.5, (2.3, 2.8), r, turn=(0, math.pi / 2)); g.scatter(many(mill(), r, 2), 3, 3, (2.4, 2.8), r); g.scatter(many(tree("6b9f58", "8bbb68"), r), 14, .8, (1.4, 2.0), r); g.scatter(many(bale, r, 1), 10, .8, (.8, 1.0), r); return g
@theme("Lavender fields")
def lavender(r):
    g = Ground(("a9b884",), 21); u = (X + 1.5 * np.sin(2 * math.pi * Y / L * 2)) % 2.4; g.paint(u < 1.3, "9a86b8"); g.paint((u > .3) & (u < .8), "b19fcb"); g.z += np.where(u < 1.3, .4, 0); d = abs((Y % 36) - 18); g.paint(d < 1.6, "d3c298"); g.z = np.where(d < 1.6, 0, g.z); g.scatter(many(house("e9dcc0", "b98a68"), r, 2), 5, 4, (2.4, 2.8), r, turn=(0, math.pi / 2)); g.scatter(many(pine("5f8560", "77a072"), r), 16, 1, (1.1, 1.6), r); return g
@theme("Tulip fields")
def tulips(r):
    g = Ground(("93b56c",), 22); k = np.floor((Y % 27) / 4.5).astype(int); cs = ("cf7d76", "e2b765", "93b56c", "d9a0b4", "ece0c8", "93b56c")
    for i, c in enumerate(cs): g.paint(k == i, c)
    s = (X % 1.0) < .3; g.paint(s, "7f9f5c"); g.below(abs(X - 9) - 1.6, *RIVER, depth=.8); g.scatter(many(mill(), r, 2), 5, 4, (2.8, 3.3), r); g.scatter(many(house("d8b79a", "8f5a4a"), r, 2), 4, 3, (2.0, 2.4), r, turn=(0,)); return g
@theme("Bamboo grove")
def bamboogrove(r):
    g = Ground(("8aa468", "96b072", "7c965f"), 23).path(3, "d3c7a0", "9a9c6c"); g.scatter(many(bamboo("6fa05a", "9cc074"), r, 5), 90, -.5, (1.6, 2.6), r); g.scatter(many(rock("8f948c", "a6b094"), r), 14, .3, (.7, 1.3), r); g.scatter(many(hall("d9c9a8", "5d6f6a"), r, 1), 3, 2, (2.4, 2.8), r, turn=(0,)); return g
@theme("Rice terraces")
def rice(r):
    g = Ground(("86a85e",), 24).terraces(("7fb3a6", "8fbf9a", "93b86a", "a3c474", "b4cf80", "94b866"), 24, .7); g.scatter(many(palm(), r), 18, 1, (1.2, 1.7), r); g.scatter(many(house("cdb48c", "a88a58"), r, 2), 6, 1, (1.6, 2.0), r); return g
@theme("Red canyon")
def canyon(r):
    g = Ground(("b8734f",), 25).terraces(("9a5a42", "b06a4a", "c17f58", "cf9468", "dcab7e"), 26, 1.5); g.river(2.6, ("5f9fa0", "86bcb4", "b06a4a"), 6); g.scatter(many(cactus(), r, 1), 14, 1, (.8, 1.2), r); g.scatter(many(rock("a5654a", "cf9468"), r), 26, .4, (.6, 1.6), r); return g
@theme("Savanna")
def savanna(r):
    g = Ground(("cfae66", "d8b972", "c29f5c"), 26, 13).lakes(.70, ("6f9f9a", "8fb8aa", "b89458")); g.scatter(many(acacia("7f8f4c", "98a65a"), r, 4), 30, .6, (1.8, 3.0), r); g.scatter(many(grass("dcc584", "b8954f"), r), 80, .2, (.6, 1.0), r); g.scatter(many(rock("a88a68"), r), 12, .5, (.7, 1.4), r); return g
@theme("Oasis")
def oasis(r):
    g = Ground(("dfc08a", "e6ca98", "d3b27c"), 27, 14).lakes(.63, ("4fa3a8", "7cc4bd", "9ab070"), 20); near = kit.smooth(.50, .52, noise(20, 48)) > .5; g.scatter(many(palm(), r), 44, -.3, (1.4, 2.1), r, near & g.free); g.scatter(many(tent("b5604c", "ead9b8"), r, 1) + many(tent("5f8f96", "ead9b8"), r, 1), 8, 1.5, (1.6, 2.1), r); return g
@theme("Land of pyramids")
def pyramids(r):
    g = Ground(("dcbc84", "e4c793", "d0ad75"), 28, 15).river(3.6, ("4f98a3", "7fbfba", "93a866"), 3, 11); g.scatter(many(pyramid("dcbd8a", "c9a46e"), r, 1), 6, 2, (3.4, 6.0), r, turn=(0,)); g.scatter(many(obelisk("d3b383", "b89460"), r, 1), 7, 1.5, (1.4, 1.7), r, turn=(0,)); g.scatter(many(palm(), r), 16, .5, (1.1, 1.6), r); return g
@theme("White island town")
def santorini(r):
    g = Ground(("d9cdb4", "e0d5be"), 29); d = shore(g, SEA, -1, 7); g.scatter(many(dome("f0ede4", "5b8db8"), r, 1), 12, .4, (1.6, 2.2), r, turn=(0,)); g.scatter(many(block(["f0ede4", "e8e2d4"], "d9d2c2"), r, 5), 34, .2, (1.2, 1.8), r, turn=(0,)); g.scatter(many(bush("c98aa0", "dba6b6"), r), 20, .1, (.6, .9), r); g.scatter(many(boat("5b8db8", "f3efe6"), r, 1), 5, 3, (1.4, 1.8), r, d < -3); return g
@theme("Castle kingdom")
def castle(r):
    g = Ground(("89ad68", "96b972", "7c9f5f"), 30, 13).river(3, RIVER, 4, -9).path(2, "d3c196", "9fa56c", 4, 7); g.scatter(many(keep("b7b2a6", "5f7f9f"), r, 1), 4, 3, (4.0, 5.0), r, turn=(0,)); g.scatter(many(house("e0d4ba", "a86a50"), r, 3), 16, .6, (1.4, 1.8), r, turn=(0, math.pi / 2)); g.scatter(many(tree("5f9455", "7cb066"), r), 24, .3, (1.4, 2.2), r); return g
@theme("Fishing village")
def fishing(r):
    g = Ground(("9ab57a", "a6c084"), 31); d = shore(g, SEA, 1, 0, 4); g.scatter(many(house("e3d6be", "7a94a3"), r, 2) + many(house("d9c2a0", "b06a54"), r, 2), 18, .5, (1.5, 2.0), r, turn=(0, math.pi / 2)); g.scatter(many(boat("b5654c", None), r, 1) + many(boat("5f86a0", "efe6d4"), r, 1), 16, 1.2, (1.2, 1.7), r, d < -2.5)
    for i in range(6): s = Shape(); s.box(0, 0, 0, 7, 1.0, .5, "a58560"); [s.box(x, 0, .5, .08, 1.0, .02, "8a6c4c") for x in np.arange(-3.2, 3.4, .7)]; y = 9 + i * 18; x = float(xs_at(d, y)); kit.place(s.data(), x - 2.6, y, -.2, 1)
    return g
def xs_at(d, y): row = d[int(y / kit.STEP)]; return kit.xs[int(np.argmin(abs(row)))]
@theme("Pirate cove")
def pirates(r):
    g = Ground(("8fb56e", "9cc078"), 32); f = (noise(24, 95) - .60) * 42; g.below(f, "357f94", "66b3b4", "dcc68f", depth=.9, wave="4f97a8"); g.scatter(many(palm(), r), 34, -.3, (1.2, 1.9), r); g.scatter(many(rock("7d7a74"), r), 18, .2, (.8, 1.8), r, f < -.5); g.scatter(many(boat("6b4c3a", "45424c"), r, 1), 6, 4, (2.6, 3.2), r, f < -3.5); g.scatter(many(crate(["a5784c"]), r, 1), 8, .5, (.6, .8), r); return g
@theme("Iceberg bay", ambient="b8d2f2")
def icebergs(r):
    g = Ground(("5f9dbb", "6ba8c3", "5592b2"), 33, 14); g.scatter(many(berg, r, 7), 34, .5, (1.4, 4.2), r); g.scatter(many(berg, r, 5), 50, .1, (.4, .9), r); g.scatter(many(boat("a85a4a", None), r, 1), 3, 3, (1.4, 1.7), r); return g
@theme("Aurora tundra", ambient="8fb8c8", sun="cfe8e0", light=.8)
def aurora(r):
    g = Ground(("a9bfd0", "b6cad8", "9ab2c6"), 34, 14); a = noise(30, 61, X * .5); g.paint(smooth(.05, 0, abs(a - .5)) * .55, "86cbb0"); g.paint(smooth(.05, 0, abs(a - .62)) * .4, "a894cf"); g.scatter(many(pine("3f6670", "557f85", "cfdfe8"), r, 3), 44, .2, (1.3, 2.2), r); g.scatter(many(tent("a8604f", "d8c7a8"), r, 1), 5, 2, (1.5, 1.8), r); g.scatter(many(rock("7f93a8", "c2d2de"), r), 20, .4, (.7, 1.5), r); return g
@theme("Hot springs")
def hotsprings(r):
    g = Ground(("cdb68c", "d8c39a", "bfa67c"), 35, 12); g.scatter(many(pool("e2cfa0", "5fa9b0", "4489a0"), r, 1) + many(pool("d9a56a", "7fc0b0", "4f9fb0"), r, 1), 20, .5, (1.6, 4.0), r); g.scatter(many(rock("a08f78", "bfae92"), r), 34, .2, (.6, 1.5), r); g.scatter(many(pine("5f8a66", "78a279"), r), 18, .4, (1.2, 1.8), r); return g
@theme("Sunny beach")
def beach(r):
    g = Ground(("ead6a6", "f0dfb4"), 36); d = shore(g, ("4fa9bd", "8fd0cc", "dcc691"), 1, -2, 3); g.scatter(many(umbrella("d9786a", "f4ecdc"), r, 1) + many(umbrella("5fa0b0", "f4ecdc"), r, 1) + many(umbrella("e0b85f", "f4ecdc"), r, 1), 20, .8, (1.2, 1.6), r); g.scatter(many(palm(), r), 16, .3, (1.5, 2.1), r, X > 9); g.scatter(many(star(), r, 1), 6, 1, (.5, .7), r); g.scatter(many(boat("dcb06a", "f4ecdc"), r, 1), 5, 4, (1.4, 1.7), r, d < -4); return g
@theme("Lotus pond")
def lotus(r):
    g = Ground(("4f8f8c", "5a9a94", "478480"), 37, 13); g.scatter(many(lily(), r, 6), 90, .05, (1.0, 2.6), r); g.scatter(many(rock("8a9488", "9cae8c"), r), 12, .4, (.8, 1.6), r); g.scatter(many(hall("c9b48e", "a8503f"), r, 1), 2, 4, (2.8, 3.0), r, turn=(0,)); return g
@theme("Lantern festival", ambient="6f78b8", sun="b9c0f0", light=.7)
def lanterns(r):
    g = Ground(("4b4f6e", "545877"), 38).river(4, ("3f5f86", "55799c", "5f5a6c"), 4); g.scatter(many(house("6b5f6e", "8a4a4c"), r, 3), 18, .5, (1.8, 2.3), r, turn=(0, math.pi / 2)); g.scatter(many(lantern("b8685a", .3), r, 1), 14, 1.2, (1.3, 1.7), r); g.scatter(many(tree("4a6a66", "5f8078"), r), 24, .2, (1.2, 1.9), r); return g
@theme("Neon city", ambient="5f68b0", sun="a8b0f0", light=.7)
def neon(r):
    g = Ground(("3a3d5c",), 39); roads(g, 9, 2.0, "2f3150", "6f78b0", "45496c"); i, j, u, v = cells(9); e = np.minimum(np.minimum(u, 9 - u), np.minimum(v, 9 - v)); g.paint((abs(e - 1.6) < .1) & (rnd2(i, j, 4, 12) > .5), "4f9fb0", .35); g.paint((abs(e - 1.6) < .1) & (rnd2(i, j, 4, 12) <= .5), "9a62a8", .35); lots(g, 9, many(block(["545a86", "4a4f78", "5f5688"], "6f9fb8"), r, 6) + many(block(["545a86", "4a4f78"], "9f72b0"), r, 5), 2.5, r); return g
@theme("Toy room")
def toys(r):
    g = Ground(("d3ab78",), 40); planks(g, 3, "d3ab78", "cba06c", "b78c5a"); cs = ["c9665a", "5f8fb0", "d9b45c", "6fa574"]; s = Shape(); s.cone(0, 0, 0, 1, 1, .04, "7f9fb0", 48); s.cone(0, 0, .04, .84, .84, .01, "e6dcc6", 48); s.cone(0, 0, .05, .76, .76, .01, "7f9fb0", 48); g.scatter([s.data()], 3, 3, (6, 7.5), r, taken=[]); g.scatter(many(brick(cs), r, 9), 36, .5, (1.3, 2.3), r); g.scatter(many(cube(cs), r, 5), 14, .6, (1.0, 1.4), r); g.scatter(many(car(cs), r, 4), 8, .8, (1.1, 1.4), r); return g
@theme("Library")
def library(r):
    g = Ground(("9a7252",), 41); planks(g, 2.25, "9a7252", "8f684a", "7a573c"); m = abs(X) < 5; g.paint(m, "7f4f50"); g.paint((abs(X) < 4.5) & (abs(X) > 4.2), "c9a86a"); cs = ["9f5a4c", "5f7f8c", "7f8f62", "b8935a", "75607f"]
    for j in range(18):
        for a in (-1, 1): kit.place(r.choice(many(shelf(cs), r, 1)), a * 13, 3 + j * 6, 0, 3.0); 
    g.scatter(many(book(cs), r, 8), 26, .6, (1.0, 1.5), r, X * X < 60); return g
@theme("Clockwork")
def clockwork(r):
    g = Ground(("a5845c", "ad8d64"), 42, 16); i, j, u, v = cells(9); g.paint((u < .12) | (v < .12), "8a6c4a"); g.scatter(many(gear("c9a05f", "dcb878"), r, 1) + many(gear("a87850", "c0906a", 14), r, 1) + many(gear("8f9698", "aeb4b4", 12), r, 1), 34, .05, (1.4, 5.0), r); g.scatter(many(gear("b5915c", "d0ac74", 8), r, 1), 30, .05, (.7, 1.1), r); return g
@theme("Shipping port")
def port(r):
    g = Ground(("a3a8a6", "abb0ae"), 43); g.below(-(X - 9), "4a8ba0", "6fa9b4", "8f9492", depth=1.2, wave="5f9db0"); cs = ["b5654c", "5f86a0", "c9a45c", "6f9a7c", "9a9fa6"]; pr = many(crate(cs), r, 10)
    for j in range(24):
        for i in range(5):
            if j % 4 != 3 and r.random() < .85: kit.place(r.choice(pr), -16 + i * 4.4, 2.2 + j * 4.5, 0, 1.9, 0)
    s = many(boat("8a5048", None), r, 1); [kit.place(s[0], 14.5, 14 + k * 27, -1, 6.5) for k in range(4)]; return g
@theme("Rail yard")
def rails(r):
    g = Ground(("a59a86", "aea28e", "9a8f7c"), 44, 8)
    for k in range(6):
        x = -15 + k * 6; d = X - x; g.paint((abs(d) < 1.0) & (Y % 1.2 < .45), "7d6550"); g.paint((abs(abs(d) - .62) < .09), "d0d3d4"); y = 0
        while y < 102:
            if r.random() < .55: kit.place(train(r.choice(["a85a4a", "5f7f96", "c4a45c", "6f8f6c"]))(r).data(), x, y + 4, 0, 3.0)
            y += 7.2
    g.scatter(many(bush("7f9460", "96aa70"), r), 24, .2, (.5, .9), r, (abs((X + 18) % 6 - 0) < 1)); return g
@theme("Airport")
def airport(r):
    g = Ground(("93b072", "9cb87a"), 45, 14); m = abs(X + 5) < 5; g.paint(abs(X + 5) < 5.4, "c9ccc6"); g.paint(m, "7d858c"); g.paint((abs(X + 5) < .2) & (Y % 6 < 3.4), "e6e6de"); g.paint((abs(abs(X + 5) - 4.4) < .12), "e6e6de"); g.paint(X > 5, "a9afb0"); g.paint(abs(X - 5) < .15, "d9b45c")
    for k in range(9): kit.place(many(plane("a9bac6", r.choice(["b5654c", "5f86a0", "c9a45c"])), r, 1)[0], 11.5, 6 + k * 12, 0, 4.4, math.pi / 2)
    for k in range(3): kit.place(many(plane(), r, 1)[0], -5, 18 + k * 36, 0, 4.4)
    return g
@theme("Race track")
def racetrack(r):
    g = Ground(("86ab62", "93b86c"), 46, 12); m = 6 * np.sin(2 * math.pi * Y / L) + 3.5 * np.sin(6 * math.pi * Y / L); d = abs(X - m); g.paint(d < 5.4, "dccfae"); k = (d < 4.6) & (d > 4.0); g.paint(k, "ece6d8"); g.paint(k & (Y % 2.4 < 1.2), "c06052"); g.paint(d < 4.0, "767d86"); g.paint((d < .1) & (Y % 4 < 2), "c9ccc6"); g.free &= d > 6; g.paint((d < 4) & (Y > 50) & (Y < 52) & ((np.floor(X) + np.floor(Y)) % 2 == 0), "eceae2")
    for i in range(9): y = 6 + i * 11.7; c = 6 * math.sin(T * y / L) + 3.5 * math.sin(3 * T * y / L); sl = (6 * T / L * math.cos(T * y / L) + 3.5 * 3 * T / L * math.cos(3 * T * y / L)); kit.place(many(car(["c06052", "5f86a0", "dcb45c", "e6e6de"]), r, 1)[0], c + r.choice((-2, 2)), y, 0, 1.2, -math.atan(sl))
    g.scatter(many(tree("5f9455", "7cb066"), r), 30, .3, (1.3, 2.0), r); g.scatter(many(tent("c06052", "f0e8d8"), r, 1), 6, 1, (1.3, 1.6), r); return g
@theme("Golf course")
def golf(r):
    g = Ground(("7fa85f", "88b166"), 47, 14); f = noise(17, 72); g.paint(smooth(.55, .56, f), "a3c97a"); s = smooth(.55, .56, f) * ((np.floor((X + Y) / 1.6) % 2) == 0); g.paint(s, "aed084"); g.free &= f < .53; g.lakes(.73, RIVER); b = noise(9, 33); g.paint(smooth(.72, .73, b), "e8d8a8"); g.scatter(many(tree("5a8f52", "76ab62"), r), 50, .1, (1.3, 2.3), r); return g
@theme("Theme park")
def fair(r):
    g = Ground(("d6c4a2", "decdae"), 48, 12).path(4, "e8dcc2", "c2ae8a"); cs = ["c9665a", "5f9aa8", "dcb45c", "8a78a8"]; g.scatter(many(wheel(cs), r, 1), 5, 1.5, (4.0, 5.0), r); g.scatter(many(tent("c9665a", "f4ecdc", 12), r, 1) + many(tent("5f9aa8", "f4ecdc", 12), r, 1) + many(tent("dcb45c", "f4ecdc", 12), r, 1), 16, .8, (1.7, 2.8), r); g.scatter(many(tree("6b9f58", "8bbb68"), r), 26, .3, (1.0, 1.5), r); return g
@theme("Snowy village", ambient="b0c4f0", sun="ffe9cc")
def snowtown(r):
    g = Ground(("d6e1eb", "e1e9f0", "c9d7e4"), 49, 12).path(2.6, "c4bfb8", "b8c8d6"); g.scatter(many(house("a5745c", "eef3f7"), r, 3) + many(house("8a6450", "eef3f7"), r, 2), 24, .7, (1.8, 2.5), r, turn=(0, math.pi / 2, .3)); g.scatter(many(pine("4a7568", "638f7e", "eaf2f6"), r, 3), 40, .1, (1.2, 1.9), r); return g
@theme("Honeycomb")
def honeycomb(r):
    g = Ground(("b98a3f",), 50); a = 2.0; dx, dy = a * math.sqrt(3), a * 1.5; ny = round(L / dy); pr = [hive(c, "c4944a")(r).data() for c in ("d2ab62", "d9b46f", "cba358", "d9b46f", "be9450")]
    for j in range(ny):
        for i in range(-7, 8): kit.place(r.choice(pr), (i + (j % 2) / 2) * dx, j * L / ny, r.choice((0, 0, .25, .5)), a * .97)
    return g
@theme("Tea party")
def teaparty(r):
    g = Ground(("cfd9c6",), 51); i, j, u, v = cells(4.5); g.paint(i % 2 == 0, "b9cbb4"); g.paint((j % 2 == 0), "c2d2bc"); g.paint((i % 2 == 0) & (j % 2 == 0), "a8bea6"); g.scatter(many(cup("f0e9dc"), r, 1) + many(cup("9fb8c9", "b87a4a"), r, 1) + many(cup("d9a5a5"), r, 1), 14, .8, (2.4, 3.2), r); g.scatter(many(cake("f1e4d3", "d9a0a0"), r) + many(cake("e0c49a", "f3ead8"), r), 8, .8, (2.0, 2.6), r); g.scatter(many(flower("dba6b6"), r) + many(flower("e8d9a8", "c98a4a"), r), 16, .8, (1.0, 1.5), r); return g
@theme("Dinosaur valley")
def dinosaurs(r):
    g = Ground(("8a9f5c", "97ab66", "a98f62"), 52, 11).river(3, ("5f9a8f", "86b8a4", "a3905e")); g.scatter(many(ribs(), r, 1), 6, 1.5, (3.4, 4.6), r); g.scatter(many(egg(), r, 1), 6, 1, (1.4, 1.7), r); g.scatter(many(palm("5a8f4c", "7fae5c"), r), 34, -.2, (1.5, 2.4), r); g.scatter(many(grass("6f9a50", "94b868"), r), 40, .1, (1.0, 1.6), r); g.scatter(many(rock("8f8470"), r), 14, .3, (.8, 1.8), r); return g
@theme("Enchanted forest", ambient="7f9ad0", sun="c8dcf0", light=.8)
def enchanted(r):
    g = Ground(("47706e", "507c78", "3f6564"), 53).river(3, ("5fa3b8", "8ccbd0", "4a6f70"), glow=.12); g.scatter(many(tree("3f7a7c", "5b9a94"), r, 4) + many(tree("5f6fa0", "7f8fbc"), r, 2), 54, 0, (1.6, 2.8), r); g.scatter(many(mushroom("7fc0c4", "dff0ea", glow=.15), r, 1), 20, .4, (.8, 1.4), r); g.scatter(many(pillar("a9bcc0", "889ea4"), r), 4, 1.5, (1.9, 2.3), r); return g
@theme("Sunken ruins", ambient="86c4d0", sun="d6f0ec", light=.9)
def sunken(r):
    g = Ground(("5c9a9c", "68a6a6", "528e92"), 54, 13).path(3, "8fb5a8", "5a9594"); g.scatter(many(pillar("b4cbbf", "93b0a6"), r), 10, 1, (2.2, 3.2), r); g.scatter(many(hall("aec6bb", "7f9f9c"), r, 1), 4, 2, (2.8, 3.4), r, turn=(0, .3, 1.2)); g.scatter(many(coral("b88a90", "cfa6a4"), r) + many(grass("4f8f7c", "70ab90"), r), 50, .2, (.8, 1.6), r); return g
@theme("Circuit board")
def circuit(r):
    g = Ground(("3f7a68", "44806d"), 55, 20); i, j, u, v = cells(3); a, b = rnd2(i, np.floor(Y / 9), 3, 12), rnd2(np.floor((X + 18) / 9), j, 9, 36); g.paint((abs(u - 1.5) < .14) & (a > .45), "82b58f"); g.paint((abs(v - 1.5) < .14) & (b > .5), "82b58f"); g.paint((np.hypot(u - 1.5, v - 1.5) < .4) & (rnd2(i, j, 6, 36) > .72), "c2b27e")
    g.scatter(many(chip, r, 1), 13, 1.5, (1.8, 3.2), r, turn=(0,)); c = lambda col: (lambda q: Shape().cone(0, 0, 0, .8, .8, 1.3, col, 24).cone(0, 0, 1.3, .6, .6, .02, "c9ced0", 24)); g.scatter(many(c("5a6f86"), r, 1) + many(c("8a6a5c"), r, 1), 12, .8, (1.5, 2.0), r); return g
@theme("Rainbow clouds", ambient="d6cdf0")
def rainbow(r):
    g = Ground(("b9c9ea", "c6d2ee", "d6c6e6"), 56, 16); m = 5 * np.sin(2 * math.pi * Y / L + 1); 
    for k, c in enumerate(("dc9a9a", "e6bc92", "e8dba0", "a9cfa8", "9fc0dc", "b9a6d6")): g.paint(abs(X - m - (k - 2.5) * 1.1) < .56, c)
    g.scatter(many(cloud("f3f2f8"), r, 4) + many(cloud("ecdcea"), r, 2), 44, .1, (1.6, 3.6), r, turn=(0,)); g.scatter(many(keep("efe9f2", "b59fcf", "e2d8ea"), r, 1), 4, 1, (2.6, 3.2), r, turn=(0,)); return g


if __name__ == "__main__":
    out, q, samples = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
    for i, (name, (title, light, make)) in enumerate(P.items()):
        if sys.argv[4:] and name not in sys.argv[4:]: continue
        random.seed(name); np.random.seed(i); kit.reset(**light)
        try: make(random.Random(zlib.crc32(name.encode()))).build(); kit.render(f"{out}/{name}.png", q, samples); print("DONE", name, flush=True)
        except Exception as e: import traceback; print("FAIL", name, traceback.format_exc()[-500:], flush=True)

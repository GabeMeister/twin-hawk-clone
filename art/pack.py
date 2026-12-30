"""Turns the renders into web pictures. Run: python art/pack.py RENDER_DIR server/web"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
from kit import L, PAD
from places import P

src, web = sys.argv[1:]
os.makedirs(f"{web}/art", exist_ok=True)
rows, total = [], 0
for name, (title, _, _) in P.items():
    im = Image.open(f"{src}/{name}.png").convert("RGB")
    # Keep exactly one repeat from the middle, so the top meets the bottom.
    cut = round(im.height * PAD / 2 / (L + PAD))
    im = im.crop((0, cut, im.width, cut + round(im.height * L / (L + PAD)))).resize((1024, 3072), Image.LANCZOS)
    im.save(f"{web}/art/{name}.webp", quality=80, method=6)
    total += os.path.getsize(f"{web}/art/{name}.webp")
    rows.append(f'  ["{name}", "{title}", {list(im.resize((1, 1), Image.BOX).getpixel((0, 0)))}],')
with open(f"{web}/places.js", "w") as f:
    f.write("// Made by art/pack.py. Picture, title, and the color to show until the picture loads.\n// The order must match the place numbers in lib.rs.\nexport const PLACES = [\n" + "\n".join(rows) + "\n];\n")
print(len(rows), "places,", total // 1024, "KB")

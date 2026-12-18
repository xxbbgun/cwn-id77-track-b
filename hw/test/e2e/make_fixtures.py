"""Test images for StormEye (see hw/docs/TEST-DATA.md).

Run: python make_fixtures.py [outdir] [--parquet train.parquet]

With --parquet the base picture of each fixture is a real satellite image from the dataset,
taken from the TRAIN zone only (rank 401+ per label, never the hidden-eval ranks 1-400 / 2651+),
and chosen to agree with what the mock answers for the name: p >= 50 -> a "damaged" image,
p < 50 -> an "undamaged" image. Mock mode still decides from the name; the picture only makes
the screens readable. Every channel is clamped to <= 229 first, so the only "white" pixels
(R, G, B all >= 230, rule R3) are the rows painted white on purpose -> W stays exact.
Without --parquet the base is plain gray (128,128,128).
The boundary images of R3 / R4 / G7 and house.png are ALWAYS plain gray, exactly as the spec says.
"""
import io
import os
import re
import sys
import zlib
import struct

from PIL import Image

args = [a for a in sys.argv[1:]]
PARQUET = None
if "--parquet" in args:
    i = args.index("--parquet")
    PARQUET = args[i + 1]
    del args[i:i + 2]
OUT = args[0] if args else os.path.join(os.path.dirname(__file__), "fixtures")
os.makedirs(OUT, exist_ok=True)
GRAY = (128, 128, 128)

POOL = {0: [], 1: []}  # dataset label: 0 = damaged, 1 = undamaged
if PARQUET:
    import pyarrow.parquet as pq
    t = pq.read_table(PARQUET)
    rank = {0: 0, 1: 0}
    for img, lab in zip(t.column("image").to_pylist(), t.column("label").to_pylist()):
        rank[lab] += 1
        if 401 <= rank[lab] <= 2400 and len(POOL[lab]) < 80:  # train zone only
            POOL[lab].append(img["bytes"])
USED = {0: 0, 1: 0}


def base(name, w, h):
    m = re.match(r"^p(\d{1,3})(?:[_.\-]|$)", name, re.I)
    p = int(m.group(1)) if m else 10
    if not POOL[0]:
        return Image.new("RGB", (w, h), GRAY)
    lab = 0 if p >= 50 else 1
    raw = POOL[lab][USED[lab] % len(POOL[lab])]
    USED[lab] += 1
    im = Image.open(io.BytesIO(raw)).convert("RGB").resize((w, h), Image.BICUBIC)
    return im.point(lambda v: min(v, 229))


def gray(name, w=128, h=128, white_rows=0, real=True):
    # real=False: plain gray base exactly as the spec writes it (R3 / R4 / G7 boundaries, house.png)
    im = base(name, w, h) if real else Image.new("RGB", (w, h), GRAY)
    for y in range(white_rows):
        for x in range(w):
            im.putpixel((x, y), (255, 255, 255))
    im.save(os.path.join(OUT, name), format="PNG")


def padded_png(name, total):
    """valid PNG padded with an ancillary chunk so the file is exactly `total` bytes."""
    im = base(name, 128, 128)
    path = os.path.join(OUT, name)
    im.save(path, format="PNG")
    data = open(path, "rb").read()
    iend = data.rfind(b"IEND") - 4
    need = total - len(data) - 12
    chunk = struct.pack(">I", need) + b"zzZz" + b"\0" * need
    chunk += struct.pack(">I", zlib.crc32(b"zzZz" + b"\0" * need) & 0xFFFFFFFF)
    out = data[:iend] + chunk + data[iend:]
    assert len(out) == total, (len(out), total)
    open(path, "wb").write(out)


for p in [0, 10, 30, 34, 35, 36, 39, 40, 41, 45, 49, 50, 65, 69, 70, 71, 72, 90, 100]:
    gray(f"p{p}.png")
gray("p72_a.png")
gray("p72_b.png")
gray("p101.png")  # outside 0-100 → mock default p10 (CH-1 1e)
# boundary images stay plain gray as written in the spec (section 9) and REQUIREMENTS BR-R3 / BR-R4 / BR-MOCK
for rows in (59, 60, 61):
    gray(f"p10_w{rows}.png", 100, 100, rows, real=False)
gray("p90_w61.png", 100, 100, 61, real=False)
for w in (99, 100, 101):
    gray(f"p10_s{w}.png", w, 128, real=False)
gray("p90_s99.png", 99, 128, real=False)
gray("house.png", real=False)
gray("p10_fail2.png")
gray("p10_poison.png")
for i in range(1, 32):
    gray(f"p10_n{i:02d}.png")
padded_png("p10_5mb.png", 5 * 1024 * 1024)
padded_png("p10_5mb_plus1.png", 5 * 1024 * 1024 + 1)
open(os.path.join(OUT, "not_image.gif"), "wb").write(b"GIF89a\x01\x00\x01\x00\x00\x00\x00;")
print("fixtures →", OUT, len(os.listdir(OUT)))

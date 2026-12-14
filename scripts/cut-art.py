"""Cut the supplied PitStop asset pack into runtime sprites.

Source: public/assets/assets (generated concept sheets with soft alpha).
Output: public/art/v2 (portraits, mechanic frame strips, cars, painted rooms).

The sheets use near-binary alpha, so a fixed threshold yields clean cutouts.
Run with: uv run --system-certs --no-project --with pillow --with numpy --with scipy python scripts/cut-art.py
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "public/assets/assets"
OUT = ROOT / "public/art/v2"
CUT = 110


def clean(image: Image.Image) -> Image.Image:
    data = np.array(image.convert("RGBA"))
    data[..., 3] = np.where(data[..., 3] >= CUT, 255, 0)
    return Image.fromarray(data)


def trim(image: Image.Image) -> Image.Image:
    return image.crop(image.getbbox())


def components(image: Image.Image, min_area=1500):
    mask = np.array(image)[..., 3] > 0
    labels, _ = ndimage.label(ndimage.binary_dilation(mask, iterations=10))
    boxes = []
    for i, (ys, xs) in enumerate(ndimage.find_objects(labels)):
        if (mask[ys, xs] & (labels[ys, xs] == i + 1)).sum() >= min_area:
            boxes.append((xs.start, ys.start, xs.stop, ys.stop))
    return boxes


def portraits():
    sheet = clean(Image.open(SRC / "characters/crew-portraits.png"))
    names = ["chief", "wrench", "polish", "scout", "turbo", "inspector", "circuit", "shield", "replay"]
    cols, rows = (0, 483, 950, 1448), (0, 360, 702, 1086)
    for i, name in enumerate(names):
        r, c = divmod(i, 3)
        face = trim(sheet.crop((cols[c], rows[r], cols[c + 1], rows[r + 1])))
        side = max(face.size)
        square = Image.new("RGBA", (side, side))
        square.paste(face, ((side - face.width) // 2, side - face.height))
        square.resize((256, 256), Image.LANCZOS).save(OUT / f"crew/{name}.png", optimize=True)


def mechanics():
    """Eight frames per role: front, back, face-left, face-right, walk-left, walk-right, work, alert."""
    sheet = clean(Image.open(SRC / "characters/mechanics-sprite-sheet.png"))
    boxes = components(sheet)
    rows: dict[int, list] = {}
    for box in boxes:
        rows.setdefault(min(range(4), key=lambda r: abs((box[1] + box[3]) / 2 - (185 + r * 250))), []).append(box)
    cell, half = 240, 120
    for row, role in enumerate(["wrench", "polish", "scout", "foreman"]):
        frames = sorted(rows[row])
        assert len(frames) == 8, (role, len(frames))
        strip = Image.new("RGBA", (cell * 8, cell))
        for i, box in enumerate(frames):
            sprite = trim(sheet.crop(box))
            strip.paste(sprite, (i * cell + (cell - sprite.width) // 2, cell - 4 - sprite.height))
        strip.resize((half * 8, half), Image.LANCZOS).save(OUT / f"sprites/{role}.png", optimize=True)


def locksmith():
    """The Locksmith's own art: a 512 px portrait and a 1920 x 240 sheet of eight 240 px poses.

    Frames are trimmed, scaled by one shared factor so the standing pose matches Scout's
    height, and bottom-aligned on the crew baseline in 120 px cells. Without the sheet the
    Locksmith falls back to Scout's frames recoloured violet."""
    portrait_src = SRC / "characters/locksmith-portrait.png"
    if portrait_src.exists():
        face = trim(clean(Image.open(portrait_src)))
        side = max(face.size)
        square = Image.new("RGBA", (side, side))
        square.paste(face, ((side - face.width) // 2, side - face.height))
        square.resize((256, 256), Image.LANCZOS).save(OUT / "crew/locksmith.png", optimize=True)
    sheet_src = SRC / "characters/locksmith-sheet.png"
    if sheet_src.exists():
        sheet = clean(Image.open(sheet_src))
        frames = [trim(sheet.crop((i * 240, 0, i * 240 + 240, 240))) for i in range(8)]
        scout = Image.open(OUT / "sprites/scout.png").convert("RGBA").crop((0, 0, 120, 120))
        target = scout.getbbox()[3] - scout.getbbox()[1]
        scale = target / frames[0].height
        cell = 120
        strip = Image.new("RGBA", (cell * 8, cell))
        for i, frame in enumerate(frames):
            w, h = max(1, round(frame.width * scale)), max(1, round(frame.height * scale))
            sprite = frame.resize((w, h), Image.LANCZOS)
            strip.paste(sprite, (i * cell + (cell - w) // 2, cell - 2 - h), sprite)
        strip.save(OUT / "sprites/locksmith.png", optimize=True)
        return
    strip = Image.open(OUT / "sprites/scout.png").convert("RGBA")
    rgba = np.asarray(strip).copy()
    hsv = np.asarray(strip.convert("RGB").convert("HSV")).astype(np.int16)
    # Pillow hue runs 0-255; Scout's suit sits around 150-175 (blue). Rotate it to violet.
    blue = (hsv[..., 0] > 135) & (hsv[..., 0] < 190) & (hsv[..., 1] > 60)
    hsv[..., 0] = np.where(blue, (hsv[..., 0] + 30) % 256, hsv[..., 0])
    rgb = np.asarray(Image.fromarray(hsv.astype(np.uint8), "HSV").convert("RGB"))
    rgba[..., :3] = np.where(blue[..., None], rgb, rgba[..., :3])
    Image.fromarray(rgba, "RGBA").save(OUT / "sprites/locksmith.png", optimize=True)


def cars():
    for sheet_name, picks in {
        "classic-car-sheet": {"coupe": 0, "coupe-open": 1, "coupe-glow": 2},
        "formula-car-sheet": {"formula": 0, "formula-glow": 1, "formula-open": 3},
    }.items():
        sheet = clean(Image.open(SRC / f"vehicles/{sheet_name}.png"))
        boxes = sorted(components(sheet, 20000), key=lambda b: (b[1] > 520, b[0]))
        for name, index in picks.items():
            car = trim(sheet.crop(boxes[index]))
            car.resize((car.width * 3 // 4, car.height * 3 // 4), Image.LANCZOS).save(OUT / f"cars/{name}.png", optimize=True)


def rooms():
    for src, name in [("classic-garage-background", "classic"), ("grand-prix-background", "grand-prix")]:
        room = Image.open(SRC / f"environments/{src}.png").convert("RGB")
        room.save(OUT / f"rooms/{name}.webp", quality=92, method=6)
        room.resize((648, 389), Image.LANCZOS).save(OUT / f"rooms/{name}-preview.webp", quality=90, method=6)


if __name__ == "__main__":
    for folder in ("crew", "sprites", "cars", "rooms"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)
    portraits()
    mechanics()
    locksmith()
    cars()
    rooms()
    print("wrote", sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*.png")))

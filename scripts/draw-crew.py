"""Draw PitStop's original mechanic sprite sheets, portraits and portable equipment."""

from pathlib import Path

from PIL import Image, ImageDraw


OUT = Path(__file__).resolve().parents[1] / "public" / "art"
OUT.mkdir(parents=True, exist_ok=True)
INK = "#1a1c27"
NAVY = "#3b4759"
STEEL = "#849395"
WHITE = "#eadfc1"
PALETTES = {
    "wrench": ("#702c31", "#b34338", "#e3634d", "#ffae7a"),
    "polish": ("#80511f", "#ce851d", "#f4ae2b", "#ffe489"),
    "scout": ("#293965", "#3c5e99", "#5589cf", "#9ac8f5"),
    "foreman": ("#734724", "#ad692e", "#da9451", "#f5c883"),
    "locksmith": ("#3e2a5c", "#6a4295", "#9466cc", "#cfb0f5"),
}


def mechanic(role, frame):
    """Draw into one fixed cell so feet remain anchored during each cycle."""
    shade, mid, lit, rim = PALETTES[role]
    im = Image.new("RGBA", (32, 40))
    d = ImageDraw.Draw(im)
    backwards = frame in (3, 4)
    profile = frame in (5, 6, 7, 8)
    on_step = frame in (1, 3, 5, 7)
    working = frame in (9, 10)
    bob = int(on_step or frame == 10)

    def shape(points, color, edge=None):
        d.polygon([(x, y + bob) for x, y in points], color, edge)

    def box(coords, color):
        x, y, u, v = coords
        d.rectangle((x, y + bob, u, v + bob), color)

    def line(points, color):
        d.line([(x, y + bob) for x, y in points], color)

    # Rigid-soled work boots, canvas trouser legs, overalls and utility belt.
    for x, lift in ((9, int(on_step)), (17, int(frame in (2, 4, 6, 8)))):
        shape([(x, 28), (x + 6, 28), (x + 6, 36-lift), (x+4, 37-lift),
               (x-1, 37-lift), (x-1, 34-lift), (x, 33-lift)], INK)
        box((x+1, 30, x+5, 33-lift), NAVY)
        box((x, 35-lift, x+4, 35-lift), "#54535a")
    shape([(8, 19), (22, 19), (25, 24), (24, 30), (21, 32),
           (9, 32), (7, 29)], mid, INK)
    box((10, 23, 13, 29), shade)
    box((15, 23, 20, 29), lit)
    box((12, 22, 13, 28), "#596779")
    box((19, 22, 20, 28), "#485267")
    box((10, 29, 22, 30), "#39343a")
    box((15, 29, 17, 30), STEEL)
    shape([(7, 21), (10, 22), (10, 28), (8, 31), (5, 30), (4, 26)], mid, INK)
    box((5, 27, 8, 29), "#51484c")
    box((5, 24, 6, 25), rim)
    shape([(21, 21), (24, 21), (27, 24), (27, 29), (24, 31),
           (21, 28)], lit, INK)
    box((23, 27, 26, 29), "#51484c")

    # Wide enamel helmet, raised edge, rubber gasket, reflective face shield.
    shape([(7, 5), (11, 2), (20, 2), (24, 4), (27, 8), (28, 12),
           (28, 17), (24, 21), (20, 23), (10, 23), (5, 19),
           (3, 16), (3, 10)], shade, INK)
    shape([(6, 9), (9, 5), (13, 3), (20, 3), (24, 6), (26, 9),
           (26, 13), (18, 13), (6, 15)], mid)
    shape([(8, 8), (11, 5), (19, 4), (22, 6), (20, 8), (12, 9)], lit)
    line([(9, 7), (12, 5), (17, 4)], rim)
    box((6, 12, 8, 16), lit)
    if backwards:
        shape([(7, 13), (25, 12), (26, 17), (22, 21), (10, 21), (6, 18)], mid)
        box((10, 17, 23, 18), shade)
        box((13, 19, 20, 20), "#2c3341")
    else:
        x = 5 if profile else 9
        right = 21 if profile else 27
        shape([(x+2, 10), (right-2, 9), (right, 11), (right, 16),
               (right-3, 19), (x+2, 20), (x, 17), (x, 12)], INK)
        shape([(x+2, 12), (right-3, 11), (right-1, 12), (right-3, 16),
               (x+3, 18), (x+2, 17)], "#233b4a")
        line([(x+3, 12), (right-3, 11)], "#7aa6ad")
        box((right-6, 12, right-5, 15), "#93dfdd")
        box((right-4, 12, right-4, 13), "#e6f7de")
        box((x+4, 19, right-5, 19), "#67646a")
        if profile:
            box((22, 12, 25, 17), shade)
            box((22, 13, 24, 15), lit)
    if working or frame == 11:
        offset = int(frame == 10)
        if role == "scout" or role == "foreman":
            shape([(17, 25), (25, 23), (28, 29), (19, 32)], "#70878d", INK)
            shape([(19, 26), (24, 25), (25, 28), (20, 30)], "#56c9bd" if role == "scout" else WHITE)
            box((21, 26, 23, 26), "#3e746f")
        elif role == "locksmith":
            # Brass padlock held at chest height, shackle lifting on the second work frame.
            d.arc((20, 18-offset+bob, 26, 25-offset+bob), 180, 360, INK, 2)
            d.arc((21, 19-offset+bob, 25, 24-offset+bob), 180, 360, STEEL, 1)
            shape([(19, 22), (27, 22), (27, 29), (19, 29)], "#c99a3a", INK)
            box((20, 23, 26, 23), "#f2cf72")
            box((22, 25, 23, 27), INK)
        elif role == "wrench":
            line([(22, 29), (29, 21-offset)], INK)
            line([(22, 28), (28, 21-offset)], STEEL)
            shape([(26, 21-offset), (26, 18-offset), (27, 19-offset), (29, 19-offset),
                   (30, 17-offset), (30, 21-offset), (28, 23-offset)], STEEL)
        else:
            shape([(19, 26-offset), (25, 22-offset), (29, 25-offset), (26, 29-offset)], "#6ab4bb", INK)
            line([(20, 26-offset), (25, 23-offset)], "#a7dbd1")
    if frame in (7, 8):
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im


def draw_equipment():
    cart = Image.new("RGBA", (36, 28))
    d = ImageDraw.Draw(cart)
    d.rectangle((3, 6, 32, 23), INK)
    d.rectangle((4, 8, 30, 21), "#a14338")
    d.polygon([(2, 6), (5, 3), (32, 3), (34, 6), (31, 9), (2, 9)], "#d66e4c", INK)
    d.rectangle((6, 5, 28, 6), "#51414a")
    for y in (10, 14, 18):
        d.rectangle((5, y, 27, y+2), "#773239")
        d.line((7, y, 25, y), "#c9b5a1")
    for x in (5, 27):
        d.rectangle((x, 23, x+3, 26), INK)
        d.point((x+1, 25), STEEL)
    d.line((8, 4, 14, 3), WHITE)
    d.line((22, 4, 25, 2), STEEL)
    cart.save(OUT / "toolbox.png")

    cart = Image.new("RGBA", (30, 38))
    d = ImageDraw.Draw(cart)
    d.rectangle((5, 30, 24, 34), INK)
    for x in (6, 21):
        d.rectangle((x, 33, x+2, 36), INK)
    d.rectangle((10, 15, 19, 30), INK)
    d.rectangle((12, 16, 16, 29), STEEL)
    d.polygon([(3, 3), (24, 2), (27, 5), (26, 17), (4, 18), (2, 15)], "#586675", INK)
    d.rectangle((5, 5, 23, 14), "#163e4b")
    d.line([(6, 11), (10, 11), (13, 7), (15, 12), (18, 9), (22, 9)], "#79d7c4")
    d.polygon([(4, 19), (23, 18), (25, 21), (5, 23)], "#9da5a0", INK)
    cart.save(OUT / "diagnostics.png")


import sys

for name in (sys.argv[1:] or PALETTES):
    sheet = Image.new("RGBA", (384, 40))
    for index in range(12):
        sheet.alpha_composite(mechanic(name, index), (index * 32, 0))
    sheet.save(OUT / f"{name}.png")
    portrait = mechanic(name, 0).crop((0, 0, 32, 32))
    portrait.save(OUT / f"{name}-portrait.png")

if len(sys.argv) == 1:
    draw_equipment()

"""Write Tiled maps for the painted playgrounds.

Each room is the supplied painting (an image layer) over a 30 x 18 grid of
16 px cells: the painting is 1619 x 971, so one cell covers ~54 source pixels.
Blocked rectangles trace furniture in the painting; anchors name where the
car parks and where each mechanic rests and works. Edit the tables below and
rerun: python scripts/draw-rooms.py
"""
import json
from pathlib import Path

W, H, T = 30, 18, 16
OUT = Path(__file__).resolve().parents[1] / "public/art/floors"

ROOMS = {
    "old-garage": {
        "image": "../v2/rooms/classic.webp",
        # (x0, y0, x1, y1) inclusive cell rectangles that crew cannot cross.
        "blocked": [
            (0, 0, 29, 5),      # brick wall, benches, shutter frame
            (0, 6, 8, 6), (21, 6, 29, 6),  # bench fronts
            (0, 7, 6, 12),      # oil shelves, tyre rack, plant
            (0, 13, 2, 16), (3, 13, 6, 16), (6, 15, 7, 16),  # boxes, tool cart, bin
            (11, 8, 18, 14),    # lift posts and the parked car
            (22, 6, 23, 8),     # track poster stand
            (23, 7, 29, 13),    # shelving, tyre rack, creeper
            (21, 10, 24, 13), (20, 13, 21, 13),  # diagnostics desk, stool
            (23, 14, 28, 15),   # inspection lamp
            (0, 17, 29, 17),    # floor grate
        ],
        "anchors": {
            "entry": (240, -60), "car": (240, 184),
            "foreman.home": (328, 104),
            "wrench.home": (136, 120), "wrench.work": (232, 248),
            "polish.home": (344, 248), "polish.work": (312, 184),
            "scout.home": (136, 216), "scout.work": (168, 184),
            "locksmith.home": (264, 104), "locksmith.work": (312, 232),
        },
    },
    "pit-lane": {
        "image": "../v2/rooms/grand-prix.webp",
        "blocked": [
            (0, 0, 29, 2), (0, 3, 10, 5), (19, 3, 29, 5),  # gantry, benches; door stays open
            (7, 5, 7, 5), (22, 5, 23, 5),  # stools
            (0, 6, 5, 9), (5, 7, 8, 9),    # tyre rack, tool cart
            (1, 10, 5, 13), (5, 11, 8, 13),  # wing rack, cart and tank
            (12, 6, 17, 13),               # parked single-seater
            (22, 7, 25, 9), (25, 6, 29, 10),  # telemetry cart, racks
            (23, 11, 29, 12),              # jack, stands, flight case
            (0, 14, 8, 15), (21, 14, 29, 15),  # barriers
            (0, 16, 29, 17),               # live pit lane
        ],
        "anchors": {
            "entry": (240, -60), "car": (240, 160),
            "foreman.home": (328, 104),
            "wrench.home": (152, 168), "wrench.work": (248, 232),
            "polish.home": (344, 184), "polish.work": (296, 168),
            "scout.home": (136, 104), "scout.work": (184, 152),
            "locksmith.home": (360, 104), "locksmith.work": (184, 200),
        },
    },
}


def build(room):
    grid = [0] * (W * H)
    for x0, y0, x1, y1 in room["blocked"]:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                grid[y * W + x] = 1
    for name, (x, y) in room["anchors"].items():
        if name not in ("car", "entry"):
            assert grid[(y // T) * W + x // T] == 0, f"{name} sits on a blocked cell"
    objects = [{"id": i + 1, "name": n, "x": x, "y": y, "point": True, "type": "", "rotation": 0, "visible": True,
                "width": 0, "height": 0} for i, (n, (x, y)) in enumerate(room["anchors"].items())]
    return {
        "type": "map", "version": "1.10", "tiledversion": "1.11.0", "orientation": "orthogonal",
        "renderorder": "right-down", "infinite": False, "width": W, "height": H, "tilewidth": T, "tileheight": T,
        "nextlayerid": 4, "nextobjectid": len(objects) + 1, "tilesets": [],
        "layers": [
            {"id": 1, "name": "Painted room", "type": "imagelayer", "image": room["image"], "visible": True,
             "opacity": 1, "x": 0, "y": 0, "offsetx": 0, "offsety": 0, "repeatx": False, "repeaty": False},
            {"id": 2, "name": "Anchors", "type": "objectgroup", "objects": objects, "visible": True, "opacity": 1,
             "x": 0, "y": 0, "draworder": "topdown"},
            {"id": 3, "name": "Collision", "type": "tilelayer", "data": grid, "width": W, "height": H,
             "visible": False, "opacity": 1, "x": 0, "y": 0},
        ],
    }


if __name__ == "__main__":
    for name, room in ROOMS.items():
        (OUT / f"{name}.tmj").write_text(json.dumps(build(room), indent=1) + "\n", encoding="utf8")
        print("wrote", name)

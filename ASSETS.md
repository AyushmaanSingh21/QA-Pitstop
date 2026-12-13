# Garage artwork

All runtime assets are in `public/art/`. Coordinates below use the top-left as origin. Nearest-neighbor scaling preserves the sprite edges.

| Asset | PNG dimensions | Use |
| --- | --- | --- |
| `garage.png` | 960 × 540, opaque, indexed | Station architecture, desks, fixed furnishings and floor. The bay is empty. |
| `car.png` | 104 × 156, RGBA | Independently selectable teal coupe, nose up. |
| `wrench.png`, `polish.png`, `scout.png`, `locksmith.png`, `foreman.png` | 384 × 40 each, RGBA | Twelve horizontal frames, each 32 × 40, with consistent foot positions. |
| `wrench-portrait.png`, `polish-portrait.png`, `scout-portrait.png`, `locksmith-portrait.png`, `foreman-portrait.png` | 32 × 32 each, RGBA | Front-facing portraits for crew selection and activity details. |
| `toolbox.png` | 36 × 28, RGBA | Mobile red rolling tool cabinet. |
| `diagnostics.png` | 30 × 38, RGBA | Freestanding diagnostic display and wheeled stand. |

## Frame guide

| Index | Pose |
| --- | --- |
| 0 | Idle, facing south |
| 1–2 | Walk south |
| 3–4 | Walk north |
| 5–6 | Walk west |
| 7–8 | Walk east |
| 9–10 | Work cycle with role-specific wrench, detailing cloth, tablet or clipboard |
| 11 | Hold finished work pose |

The center of the shutter is at (510, 82). The service bay extends approximately from (395, 146) to (635, 476). The three left workstations occupy x=0–230. The right workstation and storage shelves occupy x=758–960. The central walkway begins at y=115. These bounds describe the artwork.

## Source and reproduction

The background and car were created with the built-in image generation tool. The artists' briefs were:

- **Workshop.** A 16:9 orthographic pixel-art mechanic's workshop with three compact computer stations down the left edge, a top-center shutter, a foreman's desk and shelving at right, and an empty yellow-striped bay on worn charcoal concrete. Warm tungsten lights and muted industrial metal. No vehicles, characters, text or interface in the background.
- **Car.** A north-facing jade teal 1970s rally coupe seen directly from above, with twin cream racing stripes, a stenciled browser icon, chrome bumpers and ivory headlights. A tightly framed transparent sprite in crisp square pixel clusters.

The other assets are original pixel drawings. Regenerate those PNGs with Python and Pillow by running `python scripts/draw-crew.py` from the repository root. Pass role names (for example `python scripts/draw-crew.py locksmith`) to redraw only those sheets. Locksmith holds a brass padlock in its two work frames. The shipped images are ready to load directly. Runtime and frontend builds have no Python dependency.

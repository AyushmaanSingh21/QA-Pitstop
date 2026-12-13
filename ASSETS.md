# Garage artwork

## Production handoff

Use [the machine-readable inventory](docs/workshops/asset-manifest.json) for exact filenames, canvas and frame sizes, frame order, anchors, alpha, layer, dependencies and delivery status. [Old Garage](docs/workshops/old-garage.json) and [Grand Prix](docs/workshops/pit-lane.json) are proposed production configurations validated against the [workshop schema](docs/workshops/workshop.schema.json). Asset references in those files are manifest IDs; map paths are repository-relative. Existing prototype PNG dimensions are measured in the inventory.

Deliver a north-up orthographic 16px grid. Show south-facing furniture surfaces with a common light direction. Old Garage uses a coupe at the lift with Chief northeast, Wrench west, Polish east and Scout by the entry. Grand Prix uses a north pit lane, a nose-up open-wheel car and a pit-wall desk. Keep service positions clear around the vehicle. Provide layered source files with matching stems under `art-source/<theme>/`, original source/licence details and native transparent PNGs at the paths in the manifest. No baked UI, labels, ground shadows in character sheets or embedded crew in background art.

**First art batch.** Supply Old Garage floor/wall tiles, desk, workbench, 64?112 closed coupe, and Chief/Wrench sheets. The proposed 40?24 grid is 640?384. Each 832?48 crew strip holds 26 unpadded 32?48 frames, feet at (16,44). Approve silhouette, alignment, hit targets, foot position and clearance before producing remaining states. Use the same geometry in Grand Prix. Deliver an ICO with 16, 32, 48 and 256px frames. Future specialists and optional audio can wait for an implemented capability. Export previews from the built room.

**Acceptance.** Match frame and atlas boundaries at 1? and 2? nearest neighbor. Keep car overlays on the identical canvas. Check each home-to-service route, unique service slots, and occlusion on both sides of a prop. Drive work, waiting, verification and completion poses from recorded states. Keep incoming assets outside the runtime registry until reviewed.

## Existing artwork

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

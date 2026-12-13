# Image prompts for the PitStop QA redesign

Each prompt below makes one image the app needs. Paste the **shared style** block first, then the asset's prompt. Save every result as a PNG with a transparent background, unless the asset says otherwise, at the path given. The app picks up the report cars automatically once the files exist, and I'll wire in the rest.

The playground rooms and floor sprites are not in this list on purpose: the floor stays as it is.

## Shared style (paste before every prompt)

> 16-bit pixel art in the style of a modern indie racing-management game. Crisp, hard pixel edges, no anti-aliasing blur, no gradients except stepped pixel shading, 1px dark outline (#16161A). Limited palette: racing red #D71F2B with shade #A3121C and highlight #FF6B72, white #FFFFFF, cool greys #F1F1F3 #D1D1D7 #64646D, ink #16161A, British racing green #2F5D46 with shade #1E3D2E for car paint, cream stripe #EFE3C2, chrome #C9CDD3, warning amber #E9A11A used sparingly, success green #1F7A46. Even, soft top-left lighting. Transparent background. No text, no letters, no numbers, no logos, no watermark, no UI frames. Centered subject with even padding.

## 1. Report hero cars (highest priority)

A top-down view of the same classic coupe in three conditions. The report page shows one of them beside the verdict and pins the five car systems onto it, so all three must share **exactly the same framing**:

- Canvas 1200 × 780 px.
- Straight top-down view with the **nose pointing right**.
- The car fills about 92% of the width, centred vertically.
- Headlights at the far right, the cabin and roof slightly left of centre, and a cream racing stripe running nose to tail.

The pins sit at these points (left %, top %), so the damage should appear there: locks at roof centre (22, 50), steering at the windscreen (42, 50), engine at the bonnet (70, 50), lights at the upper headlight (84, 17), tyres at the lower front wheel arch (62, 90).

**1a. `public/art/v2/report/car-ready.png`**: "Ready to ship"
> Top-down pixel-art classic coupe, nose pointing right, freshly serviced and polished: glossy British racing green paint with a cream centre stripe, sparkling chrome bumpers, bright headlights, a few small four-point sparkle glints on the bonnet and roof, inflated tyres just visible under the arches, a small checkered-flag ribbon tied to the rear bumper. Proud, showroom clean.

**1b. `public/art/v2/report/car-not-yet.png`**: "Not yet"
> The same top-down pixel-art coupe, same framing, now visibly broken in five specific places: (1) the roof and driver door: a broken red padlock hanging open from the door handle and the door slightly ajar; (2) the windscreen: a spider-web crack; (3) the bonnet: dented, slightly lifted, with grey pixel smoke puffs and one small orange spark; (4) the upper-right headlight: smashed and dark, with a dented front wing beside it; (5) the lower front wheel: flat, squashed tyre bulging out of the arch. A few oil drips on the ground under the engine. Still clearly the same car, damaged rather than destroyed.

**1c. `public/art/v2/report/car-unknown.png`**: "Couldn't tell"
> The same top-down pixel-art coupe, same framing, half covered by a light grey dust sheet draped over the rear half, with an amber-and-ink striped caution sawhorse beside the front left corner and a small amber warning triangle on the bonnet. The car looks paused for inspection, not damaged.

## 2. System badges for the report (one per car system, two states each)

Used in the "Car systems" list beside the car. Canvas **128 × 128**, transparent. The subject fills 80% of the canvas. Use the same angle (three-quarter top view) and pixel scale for all ten.

| File | Prompt |
| --- | --- |
| `public/art/v2/report/system-locks-ok.png` | A closed, shiny chrome padlock with a small green check sparkle. |
| `public/art/v2/report/system-locks-broken.png` | A snapped red padlock, shackle broken open, a small key lying beside it. |
| `public/art/v2/report/system-engine-ok.png` | A clean straight-six engine block, chrome valve cover, a calm green indicator light. |
| `public/art/v2/report/system-engine-broken.png` | The same engine block smoking, one red warning light and a loose wrench beside it. |
| `public/art/v2/report/system-lights-ok.png` | A round classic headlight glowing warm white inside a clean chrome ring. |
| `public/art/v2/report/system-lights-broken.png` | The same headlight cracked and dark, the chrome ring dented. |
| `public/art/v2/report/system-steering-ok.png` | A three-spoke wooden racing steering wheel, upright and centred. |
| `public/art/v2/report/system-steering-broken.png` | The same steering wheel bent with one spoke snapped, tilted to one side. |
| `public/art/v2/report/system-tyres-ok.png` | A single racing tyre with a red-rimmed wheel, full tread, standing upright. |
| `public/art/v2/report/system-tyres-broken.png` | The same tyre flat and sagging, with a nail stuck in the tread. |

## 3. Empty states and outcomes

Canvas **480 × 320**, transparent. These sit in the garage pages above one line of copy.

**3a. `public/art/v2/states/no-runs.png`**: Recent runs, nothing yet
> An empty, swept garage bay seen at a three-quarter angle: a red car lift with no car on it, a neatly coiled air hose, a toolbox with its lid closed, a small red flag on a stand waiting. Calm and inviting.

**3b. `public/art/v2/states/all-clear.png`**: Report with no failed checks
> A small pixel mechanic in a red helmet and white overalls giving a thumbs-up beside the classic green coupe, a checkered flag waving above them, a few confetti pixels in red and white.

**3c. `public/art/v2/states/disconnected.png`**: Runner not connected or connection lost
> A red power cable unplugged from a workshop wall socket, the plug lying on the floor with two small sparks and a dangling tag, a dim amber lamp above.

**3d. `public/art/v2/states/in-progress.png`**: Report page while the inspection is still running
> The classic green coupe raised on a red lift, bonnet open, a mechanic's legs sticking out from underneath on a creeper, a clipboard on the floor beside them.

## 4. The Locksmith, drawn properly

The Locksmith currently borrows the pack's Shield portrait and a violet recolour of Scout's frames. These two assets give it its own look. Match the existing crew exactly: a full-face racing helmet with a dark visor, overalls, chunky boots, the same proportions and outline weight as Wrench, Polish and Scout.

**4a. `public/assets/assets/characters/locksmith-portrait.png`**: portrait, canvas 512 × 512, transparent
> Head-and-shoulders pixel-art portrait of a security mechanic: violet #B892FF racing helmet with a dark visor, violet and ink overalls with a small padlock emblem patch, a ring of keys on a carabiner held up beside the helmet, confident pose, facing three-quarter left.

**4b. `public/assets/assets/characters/locksmith-sheet.png`**: walking sprite strip, canvas 1920 × 240, transparent
> Eight evenly spaced full-body frames of the same violet security mechanic, each frame in a 240 × 240 cell, feet on the same baseline, in this order: facing camera, facing away, facing left, facing right, walking left mid-stride, walking right mid-stride, kneeling and working on a lock with a pick tool, standing alert with three small exclamation lines above the helmet.

## 5. App icon

**5a. `public/icon-512.png`** (also export 256, 64, 32 and 16 for the Windows .ico and the favicon): canvas 512 × 512, transparent
> A bold pixel-art app icon: a rounded-square badge in racing red #D71F2B with a 1px darker rim, a white checkered racing flag on a short pole in the centre, crossed with a small chrome wrench behind the pole. Readable at 16 px, so keep shapes chunky and few.

## Checklist after generating

1. Check that all three report cars share the same framing by stacking them as layers. The bonnet, headlights and wheel arches should line up.
2. Trim nothing. Keep the exact canvas sizes above so the pins land on the right parts.
3. Drop the files at the listed paths and tell me. I'll wire the system badges, empty states, Locksmith art and icon into the app and re-run the screenshots.

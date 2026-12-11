# PitStop QA design system · Workshop paper

The shell is a calm paper workshop. All the colour and motion lives in the framed pixel room. Reference renders are in [docs/verification/ui-redesign](docs/verification/ui-redesign/).

## Tokens (`src/style.css :root`)

| Role | Token | Value | Use |
| --- | --- | --- | --- |
| Ground | `--ground` | `#f6f3ec` | Page background |
| Surface | `--surface` | `#fffdf8` | Cards, panels, inputs |
| Sunk | `--sunk` / `--rail` | `#efe9dd` / `#f2ede3` | Sidebar, tracks, insets |
| Lines | `--line`, `--line-2` | `#e4dccb`, `#d2c7b1` | Hairlines, control borders |
| Ink | `--ink`, `--ink-2`, `--ink-3` | `#1d1b17`, `#4c473d`, `#6f6759` | Text, ≥4.5:1 on paper |
| Accent | `--amber`, `--amber-ink`, `--amber-wash`, `--amber-line` | `#f4b52f`, `#7d5205`, `#fdf0cf`, `#ecc96f` | Primary action, selection, focus, the Chief |
| Status | `--red`, `--green`, `--blue` and their `-wash` tints | | Defect, pass or working, low severity and Scout |
| Stage | `--stage` | `#221f1b` | Frame around the painted room |

The colour strategy is restrained: paper neutrals plus one amber accent. Red appears only for defects. Primary buttons are amber with ink text. Focus is a 2px `--amber-ink` ring.

## Type

- **Barlow** for the UI. Headings are 700 weight with −0.035em tracking.
- **Silkscreen** (pixel) only for crew names, the stage label and inspector titles, echoing Munder's pixel headers.
- **IBM Plex Mono** only for IDs, times, URLs, counts and chips.
- No eyebrow labels above headings. Onboarding headings highlight one word with an amber marker (`<mark>`).

## Shell

- **Top bar** (54px): brand mark, version chip, sample or live badge, Service intake, New service.
- **Sidebar** (264px; a 68px icon rail below 1000px; a drawer below 660px): workspace card, primary navigation, a "Crew on the floor" roster with portrait, role, presence and progress, and Crew, Settings and Help pinned at the bottom.

## Floor

- **Rooms:** painted rooms from the asset pack are Tiled image layers over 30×18 walk grids (`scripts/draw-rooms.py`), rendered by PixiJS at 3×.
- **Crew:** helmeted mechanics use eight-frame strips from `scripts/cut-art.py`. Each has a name tag with live status and a speech bubble taken from recorded events. The bonnet opens while a specialist works, and the car glows on hover.
- **Stage frame:** an ink double border. The playground picker floats in the top-left of the frame.
- **Inspector:** docked to the right (resizable). Worker, finding and report panels use an amber header with a pixel title.

## Components

- Paper `tile` cards: header with portrait or icon and a chip, a body, then actions.
- Underline `tabs`.
- `chip`, `status-pill`, `severity`.
- Segmented switches.
- `record-line` lists.
- Centred modals (16px radius, blurred backdrop).
- Onboarding uses one 760px card over the blurred painted room, with six-segment amber progress.

## Motion

- Cards ease in with `cubic-bezier(0.16,1,0.3,1)`.
- Presence dots pulse while working.
- Floor motion comes only from events. Reduced motion and the low-resource preference place actors at their destination.

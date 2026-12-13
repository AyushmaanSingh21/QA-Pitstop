# PitStop QA design system · Racing white

The shell is a calm white workshop with one racing-red accent. All the colour and motion lives in the framed pixel room. Reference renders are in [docs/verification/ui-redesign](docs/verification/ui-redesign/).

## Tokens (`src/style.css :root`)

| Role | Token | Value | Use |
| --- | --- | --- | --- |
| Ground | `--ground` | `#f7f7f8` | Page background |
| Surface | `--surface` | `#ffffff` | Cards, panels, inputs |
| Sunk | `--sunk` / `--rail` | `#f1f1f3` / `#fbfbfc` | Sidebar, tracks, insets |
| Lines | `--line`, `--line-2` | `#e5e5e9`, `#d1d1d7` | Hairlines, control borders |
| Ink | `--ink`, `--ink-2`, `--ink-3` | `#16161a`, `#44444c`, `#64646d` | Text, ≥4.5:1 on white |
| Accent | `--brand`, `--brand-hover`, `--brand-ink`, `--brand-wash`, `--brand-line` | `#d71f2b`, `#b8141f`, `#a3121c`, `#fff1f1`, `#f4c3c6` | Primary action, selection, focus, the Chief |
| Status | `--red`, `--green`, `--blue`, `--amber` and their `-wash` tints | | Defect, pass, low severity, and medium severity or "needs a look" |
| Stage | `--stage` | `#221f1b` | Frame around the painted room |

The colour strategy is restrained: white and cool-grey neutrals plus one racing-red accent. Primary buttons are red with white text. Focus is a 2px red ring. Because the brand is red, defects always carry a text label or severity chip, never colour alone. Amber survives only as a status colour for medium severity and unsettled results. The painted playground keeps its own colours.

## Type

- **Barlow** for the UI. Headings are 700 weight with −0.035em tracking.
- **Silkscreen** (pixel) only for crew names, the stage label and inspector titles, echoing Munder's pixel headers.
- **IBM Plex Mono** only for IDs, times, URLs, counts and chips.
- No eyebrow labels above headings. Onboarding headings highlight one word with a `<mark>`.

## Shell

- **Top bar** (54px): brand mark, version chip, sample or live badge, Service intake, New service.
- **Sidebar** (264px; a 68px icon rail below 1000px; a drawer below 660px): workspace card, primary navigation, a "Crew on the floor" roster with portrait, role, presence and progress, and Crew, Settings and Help pinned at the bottom.

## Floor

- **Rooms:** painted rooms from the asset pack are Tiled image layers over 30×18 walk grids (`scripts/draw-rooms.py`), rendered by PixiJS at 3×.
- **Crew:** helmeted mechanics use eight-frame strips from `scripts/cut-art.py`. Each has a name tag with live status and a speech bubble taken from recorded events. The bonnet opens while a specialist works, and the car glows on hover.
- **Stage frame:** an ink double border. The playground picker floats in the top-left of the frame.
- **Inspector:** docked to the right (resizable). Worker and finding panels use a tinted header with a pixel title.

## Components

- Paper `tile` cards: header with portrait or icon and a chip, a body, then actions.
- Underline `tabs`.
- `chip`, `status-pill`, `severity`.
- Segmented switches.
- `record-line` lists.
- Centred modals (16px radius, blurred backdrop).
- Onboarding uses one 760px card over the blurred painted room, with six-segment red progress.

## Intake and report pages

- **Garage intake** (`/local`): the form on the left; a sticky ticket preview (website, crew, checks, permission, project folder, AI crew) with the authorization and Start button, and recent runs, on the right.
- **Desktop intake** (`desktop/setup.html`): no artwork. Grouped sections (website, what to check, AI crew, optional hosted planning) beside a sticky "This connection" summary with Connect.
- **Report** is a full page in the garage, not a dialog. A verdict hero sits beside a top-down car (`public/art/v2/report/car-top.png`) with a pin on each system: Locks (security), Engine (reliability and functional), Lights and bodywork (visual and accessibility), Steering (journeys) and Tyres (performance). Failed checks damage their system; smoke rises when the engine fails. Selecting a system filters the findings. The repair prompt, the deploy checklist and crew notes sit in a sticky side column.

## Motion

- Cards ease in with `cubic-bezier(0.16,1,0.3,1)`.
- Presence dots pulse while working.
- Floor motion comes only from events. Reduced motion and the low-resource preference place actors at their destination.

# PitStop desktop design system

Production target for the Windows workspace and browser-connected garage. The reference room puts the car at the center, the crew within reach of the car and evidence beside the floor. Preserve that reading order in both playgrounds. The 14 reference screenshots inform setup, capability selection and the contextual worker dock. Use PitStop artwork throughout.

| Surface or interaction | Specification |
|---|---|
| Shell | Paddock #F5F2EB shell, white panels, #DEDAD2 separators, #20272E primary text. Reserve #C64036 for primary actions and confirmed failures, #297A58 for successful observations, #DDA52D for attention fills with dark text. Use #6D7379 secondary text on white; check contrast on its actual background. |
| Type | Target Barlow Condensed headings, Inter body, JetBrains Mono for timestamps, paths and measurements. The prototype bundles Barlow and IBM Plex Mono. Use these until font files and redistribution notices are reviewed. 14–16px body, 12–13px metadata, 18–24px section titles. Pixel lettering belongs on shop signage. |
| Geometry | 4px spacing unit. Target a 48px top bar, 196px collapsible navigation, flexible floor, 320px context dock and compact crew strip. At 1280×720 keep the active car visible when opening evidence. Dock scrolls independently. Collapse navigation before shrinking the floor below 480px. At narrow widths use one pane plus an inspector sheet. |
| Components | Project and playground selectors are independent. A service ticket shows target, revision if known, approved suite, current check, elapsed time and verdict. Findings list owner, path, status and evidence link. Keep selection when switching between floor and task board. |
| Status | Pair icon, text and color. Planned → recorded pass/failure, blocked or inconclusive. Show confirmed only on matching verified evidence. An interrupted run retains its recorded checks. Display unavailable details explicitly. |
| Input | Keyboard equivalents for crew, car and Chief; visible focus ring, Escape closes inspector and restores focus. Label resize handles. At 200% zoom allow wrapping and scrolling inside panes. Honor reduced motion; provide an HTML task list if graphics initialization fails. |
| Floor | Orthographic, north up, with visible south furniture faces. Use nearest-neighbor pixels, floor-contact depth and a transparent foreground. Old Garage uses honey light and enamel teal. Grand Prix uses ivory markings and cool steel. Leave one walkable tile at every working position. |

Review at 1280×720, 1440×900 and 390×844: first launch, a running ticket, a blocked check, a confirmed finding with replay, and a terminal report. Verify readable focus, non-color status, aspect ratio and reachable controls in each.

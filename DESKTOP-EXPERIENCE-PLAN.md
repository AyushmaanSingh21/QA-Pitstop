# PitStop QA desktop experience plan

## What shipped in 0.2.2

The visible addition starts **inside an inspection**. Open a run, choose **Crew tasks** beside **Floor**, expand a check and select **Open evidence** on a finding. The board joins each specialist's approved assignments to recorded outcomes. The first window still opens on Service intake. The desktop installer and CI fixes did not introduce a new onboarding flow, persistent sidebar or agent configuration screen.

## First deliverable

Launch directly into an identifiable garage workspace. A first-time user should see the crew and be able to run a bundled sample without already having a website running. A returning user should be able to open yesterday's report without setting up another target. The primary walkthrough is **open garage → choose sample or local site → review crew and expectations → run → select the mechanic who found a defect → inspect both observations → replay**.

## Screen-by-screen design

The identifiers below are the times in the 14 filenames under `public/munder difflin inspiration` dated 2026-12-07. Screens 11–13 show different parts of the same form. The middle column describes visible interactions. The last column specifies original PitStop screens using our own garage, crew, terminology and art.

| Screenshot | Reference interaction | PitStop interaction and completion condition |
| --- | --- | --- |
| 17:48:39 | Choose solo or team use, select language, continue | Choose **Try the sample garage** or **Test my local site**. Explain what each needs. Back restores the choice. Team administration and localization need their own product decisions before appearing as options. |
| 17:49:43 | Browser sign-in, copyable link, manual code fallback and waiting state | For local use, continue with the device workspace. For optional hosted Foreman, show connection status, what it receives, retry and **Continue locally**. Browser sign-in and manual pairing are later options if an account service is introduced. |
| 17:50:36 | Name workspace, see storage location, select technical detail level | Save garage name and report detail preference locally. Preview the data location. Plain and technical views use the same verdict and evidence. A relaunch restores the selection. |
| 17:52:20 | Choose a simulation from illustrated cards with a selected state | Present playable QA scenarios with original garage previews. Start with a seeded storefront and its repaired variant. Show what the selected scenario covers. Launch the fixture on loopback and use the real packaged runner. |
| 17:52:56 | Meet the orchestrator, edit its name and choose an engine | Introduce Foreman and preview the crew's proposed assignments. Choose deterministic or configured hosted prioritization. Show the checks and expectations for approval before starting. |
| 17:53:19 | Grant optional notifications, skip or continue | Offer a completion notification with a local preference. Continue when declined. A terminal job event produces at most one notification, including after reconnect. |
| 17:54:18 | Land in the office, start or skip a guided tour | Open the garage floor with navigation to inspections, crew and history. Introduce the car, crew and findings. Skipping or closing the tour leaves the floor usable immediately. |
| 17:55:19 | Tour points to Capabilities, with Back, Next and skip | Walk through one concrete task: select Wrench, inspect a check, then locate its evidence. Support keyboard navigation, restored focus and replaying the tour from Help. |
| 17:55:41 | Browse built-in and featured capabilities, switch between catalog views | Add a check library organized by functional, visual and journey checks. Each entry states required inputs, what it measures and its evidence. Show which checks the selected suite uses. |
| 17:56:14 | Search agent templates, inspect cards, make an agent or download its configuration | Offer reusable QA presets backed by actual suite contracts. Search by task, preview its assertions, create a draft or export its configuration. Show a useful empty result when search has no matches. |
| 17:56:52 | Open a template, select capabilities and review the resulting agent | Configure a specialist assignment. Show selected checks, screenshots, prerequisites and a live summary. **Add to plan** edits the draft. Removing a check updates the summary immediately. |
| 18:00:10 | Set provider and model, working folder, isolation and prior session | Put execution settings in an advanced section. Show runner mode, approved local origin, browser isolation and prior run selection. Offer project-folder context when a read-only, user-approved extraction path exists. |
| 18:00:30 | Enter role and success criterion, validate required input, add agent | Capture goal, expected result and relevant locator or route. Validate through the runner's suite contract. Show the invalid field inline. Saving an assignment returns to plan review with its owner visible. |
| 18:02:04 | Select an agent on the floor, inspect its session, history and queue, or address a message to it | Open a docked specialist inspector beside the floor. Show its current check, ordered events, expected and observed values, screenshots and independent replay. Connect cancel and rerun to the existing runner. Missing prerequisites show the specific blocker and a recovery action. |

## Implementation order and release gates

| Milestone | Work and reuse | Ship when |
| --- | --- | --- |
| 1. Desktop home and sample | Move the entry decision into the Electron workspace. Reuse the garage assets, fixture server, target authorization and runner lifecycle. Give the sample its own ephemeral port and close it with the app. Make local history accessible at launch. | On a fresh Windows install, a user can reach the garage, run the seeded sample, see a verified defect and reopen the report after restart. The repaired sample produces zero findings for the same suite. The existing local URL flow also passes. |
| 2. Guided setup | Implement the choices in screens 1–6 and the optional tour in 7–8. Store preferences in application data. Keep drafts when the user goes Back or the provider is unavailable. | Test first launch, returning user, skipped tour, denied notifications, unavailable hosted model and keyboard-only completion. Each path reaches a usable garage. |
| 3. Check library and crew setup | Implement screens 9–13 over the existing suite, plan and typed oracle contracts. Reuse the crew board and replay-suite export. Validate drafts before execution. | A user can start from a preset, edit an expectation, review exactly what will run, cancel without changing the saved preset, and reproduce the approved suite after export. |
| 4. Live floor and investigation | Implement the docked inspector from screen 14. Keep the selected run and crew member in shared navigation state. Use the SQLite event ledger and ordered WebSocket events for task state. | Selecting a sprite, crew card or board row opens the same check. A blocked prerequisite, confirmed defect and repaired retest each display the correct status. Reconnect introduces zero duplicate findings. |
| 5. Desktop qualification | Exercise the first-launch-to-retest walkthrough through the packaged Electron app. Keep backend fixture benchmarks independent of UI timing. Verify small laptop layout, focus and reduced motion. | CI installs the Windows candidate, inspects the sample and a separate local site, exports and replays the suite, reopens history and uninstalls. Record measured results in PROGRESS.md and provide a working installer link. |

## Review checkpoints

After each milestone, capture the **actual installed application** at first launch and at the changed interaction. Compare against the relevant screenshot steps above. Record the build version, exact click path, fixture, expected result and observed result. Keep each working milestone in a focused commit. Use the existing PLAN.md for QA-engine work and PROGRESS.md for verified results.

The reference sidebar also shows Inbox, Automations, Memory and Integrations. These screenshots show their entry points only. Their internal workflows need additional evidence or a separate PitStop specification before implementation.

# Windows x64 desktop candidate

## Preview the PixiJS playground in Electron

From the repository root on Windows, install dependencies once and launch the preview:

```powershell
npm.cmd ci
npm.cmd ci --prefix desktop
npm.cmd run desktop:preview
```

The last command builds the current frontend and opens a desktop window on the paused example job. Use **Playground** to switch between Old Garage and Grand Prix Pit Lane. Select the car or Wrench, or choose **Resume**. The example runs locally without Python, credentials or a target website. For subsequent launches of the same build, use `npm.cmd run preview --prefix desktop`.

## Run an inspection on a local website

Build on Windows with Node 24, Python 3.12 and uv. Run from the repository root:

```powershell
./desktop/build-runtime.ps1
npm ci --prefix desktop
npm run make --prefix desktop
node desktop/smoke.mjs "desktop/out/PitStop QA-win32-x64/PitStop QA.exe"
```

The manual **Windows desktop candidate** workflow produces Squirrel installer artifacts. The installer includes a PyInstaller one-directory backend, the garage build, axe-core and a version-matched Chromium headless shell. The smoke test starts a disposable HTTP fixture and drives the packaged desktop application through inspection and report generation.

The desktop opens on the labeled example garage. Select **Service intake**, then enter the authorized HTTP loopback URL of your running site. The backend selects and retains its socket, and the main process checks authenticated readiness. The renderer receives its session token only on the bundled garage origin. Closing the shell closes its pipe to the backend. SQLite and evidence are stored in the Electron application-data directory.

From a completed report, **Export replay suite** saves the exact suite as JSON. To reproduce the inspection, run the following from a source checkout with the local target running at the original address. Substitute the exported filename and the target's origin.

```powershell
uv run python -m pitstop inspect --suite .\exported-suite.json --authorize-origin http://localhost:5173
```

Each replay uses fresh browser contexts. Recreate any required fixture data before running it.

The setup screen offers the **full check-up** (on by default), an optional **project folder** (read-only, chosen with the Windows folder picker) and the **AI crew**. Open **AI crew settings** to choose a provider (Gemini, OpenAI, Anthropic, OpenRouter, Ollama or any OpenAI-compatible server), a model and your API key, then use **Test connection**. It runs `pitstop-runner crew-check`, a single tool-calling request. Electron main encrypts each key with Windows-backed safeStorage under `keys/<provider>.bin` in the application-data directory and passes it to the runner only through its environment. The renderer never reads it back. **Forget key** deletes the file. Deterministic inspections require neither a key nor an account.

The workshop's **Service intake** button opens this screen with the selected project's address. A project folder chosen during workshop onboarding is offered here, and it is granted to the runner only when it is still chosen at **Connect local runner**. The optional OpenAI planner for the Crew Chief (**Use hosted planning**) is a separate, older option and keeps its own key.

Candidates are unsigned. Windows may show an unknown-publisher or SmartScreen prompt. Production distribution requires Authenticode signing and timestamping, a third-party notice review, and install/inspect/export/uninstall verification on a clean Windows machine. Bundled dependency notices live in the runtime resources. Retain Electron's license and Chromium notices beside the executable.

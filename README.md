<p align="center">
  <img src=".github/readme/banner.png" alt="PitStop QA: everybody is building, nobody is testing" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows_x64-D71F2B?style=for-the-badge&labelColor=16161A" alt="Windows x64">
  <img src="https://img.shields.io/badge/runs-local--first-FFFFFF?style=for-the-badge&labelColor=16161A" alt="Local-first">
  <img src="https://img.shields.io/badge/version-0.3.0-1F7A46?style=for-the-badge&labelColor=16161A" alt="Version 0.3.0">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/React_19-20232A?style=flat-square&logo=react&logoColor=61DAFB" alt="React 19">
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white" alt="Vite">
  <img src="https://img.shields.io/badge/PixiJS-E72264?style=flat-square&logo=pixijs&logoColor=white" alt="PixiJS">
  <img src="https://img.shields.io/badge/Electron-47848F?style=flat-square&logo=electron&logoColor=white" alt="Electron">
  <img src="https://img.shields.io/badge/Python_3.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Playwright-2EAD33?style=flat-square&logo=playwright&logoColor=white" alt="Playwright">
  <img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite">
</p>

<h3 align="center">
  Everybody is building. Nobody is testing.<br/>
  <b>PitStop QA rolls your vibe-coded app into a pixel-art garage, where a crew of AI mechanics tests it in a real browser before you ship.</b>
</h3>

<p align="center">
  <a href="#getting-started">Getting started</a> ·
  <a href="#what-you-get">Features</a> ·
  <a href="#the-crew">The crew</a> ·
  <a href="#benchmarks">Benchmarks</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture</a> ·
  <a href="#built-with-codex">Built with Codex</a>
</p>

<br/>

## ▶ Watch the launch video

<p align="center">
  <a href=".github/readme/launch.mp4">
    <img src=".github/readme/launch-preview.gif" alt="PitStop QA launch video preview" width="760">
  </a>
  <br/>
  <sub>Silent preview. <b><a href=".github/readme/launch.mp4">Watch the full 24-second video with sound</a></b>. The footage is the real app: a recorded service run, then real reports from the seeded Vibe Shop.</sub>
</p>

<br/>

## Why

Vibe-coded apps go live with **leaked API keys, open admin pages and checkouts that don't check out**. Builders move fast and rarely have a QA team. PitStop QA is that team: a local workshop that checks your app the way an attacker or a frustrated shopper would, then tells you exactly what to fix.

Your website becomes the car. Each mechanic owns a set of checks, and every service ticket ties a result to the expectation and observation behind it.

## What you get

<table>
  <tr>
    <td width="50%"><img src=".github/readme/classic-floor.jpg" alt="Classic Garage during a live service"></td>
    <td width="50%"><img src=".github/readme/report-not-yet.png" alt="Report showing a damaged car and findings"></td>
  </tr>
  <tr>
    <td><b>🔧 Watch the crew work.</b> Mechanics walk out, test your app in Chromium and report back in speech bubbles, all driven by recorded browser events.</td>
    <td><b>🚗 See the damage.</b> Every system on the car (locks, engine, lights, steering, tyres) lights up with what failed and why.</td>
  </tr>
  <tr>
    <td width="50%"><img src=".github/readme/report-ready.png" alt="Report showing Ready to ship after a retest"></td>
    <td width="50%"><img src=".github/readme/grand-prix.png" alt="Grand Prix Pit Lane playground"></td>
  </tr>
  <tr>
    <td><b>🏁 Fix, retest, ship.</b> Copy the repair prompt into your coding assistant, rerun the same ticket, and get a straight answer: ready or not.</td>
    <td><b>🏎️ Two playgrounds.</b> Classic Garage and Grand Prix Pit Lane run the same inspection. Switch any time.</td>
  </tr>
</table>

**Also in the box:**

- **Evidence before verdict.** Eligible failures repeat in a fresh browser context before they count. Results are split into confirmed, seen once, needs review and couldn't test.
- **Full check-up.** 18 browser checks and 11 read-only project checks for leaked secrets, auth, CORS, headers, mobile layout, accessibility and more.
- **Bring your own key, or none.** Deterministic inspection needs no API key. The optional AI crew supports Gemini, OpenAI, Anthropic, OpenRouter, Ollama and OpenAI-compatible servers. Keys are encrypted with Windows credential storage.
- **Stays on your machine.** It tests loopback sites only. SQLite, screenshots and reports live in the app-data folder.

<p align="center">
  <img src=".github/readme/onboarding.png" alt="Onboarding: pick a playground" width="49%">
  <img src=".github/readme/crew.png" alt="Crew roster" width="49%">
</p>

## The crew

| Mechanic | Role | Checks |
| --- | --- | --- |
| **Crew Chief** | Service lead | Plans the ticket, routes checks, replays failures and files the report |
| **Wrench** | Functional QA | Pages load, buttons work, declared business rules hold |
| **Polish** | Visual QA | Mobile overflow, image text, accessibility |
| **Scout** | User journeys | Approved links reach the right page and heading |
| **Locksmith** | Security | Keys shipped to the browser, private files, sign-in walls, CORS, cookies, headers |

## Getting started

From the repository root on Windows, install Node.js 24, npm, Python 3.12 and uv. Start the bundled sample website in one terminal:

```powershell
uv sync --locked --extra ai
uv run python -m pitstop fixture
```

In a second terminal, launch the desktop app:

```powershell
npm.cmd ci
npm.cmd ci --prefix desktop
uv run python -m playwright install chromium --only-shell
npm.cmd run desktop:preview
```

Choose **Try sample** for a recorded walkthrough. For a real inspection, open **Service intake**, enter `http://127.0.0.1:8766/broken/`, review the planned checks and authorize the run. For a repeatable comparison using the fixture's declared button and journey expectations, use the supplied suite:

```powershell
uv run python -m pitstop inspect --suite fixtures/storefront.json --authorize-origin http://127.0.0.1:8766
```

The prepared installer bundles the runtime and Chromium. The fixture server is a development convenience; you can also start your own local site. [Development, provider setup and replay commands](RUNBOOK.md)

<details>
<summary><b>Download</b></summary>

Windows x64 candidate **0.3.0**. Public installer publication is pending. The source quick start above works independently of GitHub artifact access. [Windows distribution notes](desktop/README.md) · [Release preparation](docs/RELEASE-NOTES.md)

</details>

## Benchmarks

At submission HEAD, the Vibe Shop broken fixture produced 25 failed checks, two inconclusive and three passing. The corrected fixture passed all 30. Sixteen of the failures were independently reproduced in Chromium and nine came from source inspection. This measures coverage on a known fixture. [Timing, methodology and limitations](docs/BENCHMARKS.md)

## Built with Codex

A product built with Codex that helps developers test the products they build with Codex. The owner used ChatGPT for research, planning and original artwork; Codex helped turn the plans into executable checks, integrate raster sprites, revise the UI from screenshot feedback and drive the packaged application through a regression test. Start with the [eight-stage evidence index](docs/CODEX-EVIDENCE/README.md).

Built for the GeeksforGeeks × OpenAI Build with Codex Challenge. [Credits and licensing](docs/ASSET-ATTRIBUTION.md) · [Design evolution](docs/DESIGN-JOURNEY.md) · [Limitations and roadmap](PLAN.md)

<br/>

<p align="center"><sub>Every great product deserves a pit stop. Test. Tune. Ship. 🏁</sub></p>

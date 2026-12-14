<p align="center">
  <img src=".github/readme/banner.webp" alt="PitStop QA: everybody is building, nobody is testing" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows_x64-D71F2B?style=for-the-badge&labelColor=16161A" alt="Windows x64">
  <img src="https://img.shields.io/badge/runs-local--first-FFFFFF?style=for-the-badge&labelColor=16161A" alt="Local-first">
  <img src="https://img.shields.io/badge/version-0.3.0-1F7A46?style=for-the-badge&labelColor=16161A" alt="Version 0.3.0">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/React_19-20232A?style=flat-square&logo=react&logoColor=61DAFB" alt="React 19">
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/PixiJS-E72264?style=flat-square" alt="PixiJS">
  <img src="https://img.shields.io/badge/Electron-47848F?style=flat-square&logo=electron&logoColor=white" alt="Electron">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Playwright-2EAD33?style=flat-square&logo=playwright&logoColor=white" alt="Playwright">
</p>

<h3 align="center">
  Everybody is building. Nobody is testing.<br/>
  <b>A pit crew of AI mechanics that tests your vibe-coded app before you ship.</b>
</h3>

<br/>

## ▶ Watch the launch video

<p align="center">
  <a href="site/assets/launch.mp4"><img src=".github/readme/launch-preview.gif" alt="PitStop QA launch video" width="760"></a>
  <br/><sub><b><a href="site/assets/launch.mp4">Full video with sound (24 s)</a></b></sub>
</p>

## What you get

<table>
  <tr>
    <td width="50%"><img src="site/assets/classic.webp" alt="Crew testing in the Classic Garage"></td>
    <td width="50%"><img src="site/assets/report-not-yet.webp" alt="Damaged car report"></td>
  </tr>
  <tr>
    <td align="center"><b>🔧 Watch the crew test it</b></td>
    <td align="center"><b>🚗 See what's broken</b></td>
  </tr>
  <tr>
    <td><img src="site/assets/report-ready.webp" alt="Ready to ship after retest"></td>
    <td><img src="site/assets/grand-prix.webp" alt="Grand Prix Pit Lane"></td>
  </tr>
  <tr>
    <td align="center"><b>🏁 Fix, retest, ship</b></td>
    <td align="center"><b>🏎️ Two playgrounds</b></td>
  </tr>
</table>

- **Real browser, real evidence.** Failures are confirmed twice before they count.
- **Catches what vibe coders miss.** Leaked keys, open pages, CORS, headers, mobile layout, accessibility.
- **Local-first.** Runs on your machine. No API key needed; the AI crew is optional.

**Website:** the source is in [`site/`](site/).

## Quick start

```powershell
uv sync --locked --extra ai
uv run python -m pitstop fixture        # sample site, terminal 1
npm.cmd ci; npm.cmd ci --prefix desktop
uv run python -m playwright install chromium --only-shell
npm.cmd run desktop:preview             # desktop app, terminal 2
```

Choose **Try sample**, or open **Service intake** and enter `http://127.0.0.1:8766/broken/`. More in the [runbook](RUNBOOK.md).

## Benchmarks

Broken Vibe Shop: **25 failures found**. Corrected twin: **30 of 30 passed**. [Details](docs/BENCHMARKS.md)

## Built with Codex

Built for the GeeksforGeeks × OpenAI Build with Codex Challenge. [Evidence](docs/CODEX-EVIDENCE/README.md) · [Architecture](docs/ARCHITECTURE.md) · [Credits](docs/ASSET-ATTRIBUTION.md)

<p align="center"><sub>Every great product deserves a pit stop. 🏁</sub></p>

# PitStop QA 0.3.0 · Windows x64 submission candidate

The candidate adds the two-bay workshop, configurable crew, local Chromium execution, optional hosted planning, independent failure verification, report dashboard and repair handoff. Release source under review is `fc9b95d`.

Run the Windows Setup executable from a trusted release location, open PitStop QA, and choose the recorded sample or authorize a local test site. Windows may show an unknown-publisher warning for an unsigned binary. Check the published digest before installation. No hosted key is required for baseline checks.

Publication awaits owner approval. The repository had no GitHub Releases at audit time. The [current workflow](https://github.com/AyushmaanSingh21/QA-Pitstop/actions/runs/49235621491) reached the artifact upload step and failed. Clean-install qualification for an earlier version does not qualify this binary. See [submission checklist](../SUBMISSION-CHECKLIST.md).

Built locally from a detached checkout using the pinned Electron archive and cached Chromium. Installer: `PitStop QA-0.3.0 Setup.exe`, 328,516,608 bytes. SHA-256: `a10c257f2d11c04160b2e639f9fbf7634d55be0eddeac0213a06a886db5aa192`. The candidate and SHA256SUMS.txt are staged under the ignored desktop/out/submission-fc9b95d directory.

The locally packaged executable passed desktop/smoke.mjs: it connected to an authorized loopback fixture, exported the Markdown report and replay suite, reproduced the confirmed 375px overflow, and displayed fresh-context evidence. The unsigned installer was generated and hashed. Installation and uninstall on a fresh machine remain unverified for this exact binary.

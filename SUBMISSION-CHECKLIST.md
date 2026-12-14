# Submission handoff

**Review target:** `fc9b95d`, Windows x64, version 0.3.0. The submission documents are local changes. No external publication has been authorized.

| Gate | Evidence and status |
|---|---|
| Public repository and meaningful history | GitHub API reports private; 132 commits reachable from HEAD. History preserved. |
| Repository instructions | [AGENTS.md](AGENTS.md) added during submission preparation. |
| Lifecycle and capability fit (30 + 25) | [Lifecycle matrix](docs/CODEX-EVIDENCE/LIFECYCLE.md), [prompt log](docs/CODEX-EVIDENCE/PROMPT-LOG.md), [design journey](docs/DESIGN-JOURNEY.md). |
| Model discipline (20) | [Observed task/model/effort associations](docs/CODEX-EVIDENCE/MODEL-STRATEGY.md). Historical selection rationale, cost comparisons and official lifecycle wording remain unverified. |
| Engineering craft (15) | [Validation results](docs/CODEX-EVIDENCE/test-results/README.md), [seeded fixture results](docs/BENCHMARKS.md), [local inspection screenshots](docs/CODEX-EVIDENCE/screenshots/README.md). |
| Originality (10) | [Product overview](README.md), [asset provenance](docs/ASSET-ATTRIBUTION.md). |
| Runnable release | Local 0.3.0 installer built and hashed; packaged executable inspection, export and replay passed. [Release notes and checksum](docs/RELEASE-NOTES.md). GitHub has zero published Releases. The current CI candidate passed its unpacked smoke test and failed at artifact upload due to Actions storage quota. Installed-smoke could not run on that artifact. |
| Privacy and licensing | No matching key signatures in 437 unique historical text objects examined. Pattern checks cannot exclude other secrets. Product screenshots use a disposable fixture; session evidence excludes transcripts and identifiers. No top-level software license found. |

## Owner actions before submission

1. Confirm the workshop’s official eight stage labels. If contemporaneous records explain model selections, add them; the evidence pack marks unknown reasons explicitly.
2. Confirm redistribution rights for the pack, generated assets and third-party inspiration screenshots, and choose a repository license. Review public history and thumbnails before changing visibility.
3. Approve the prepared changes for commit and push, making the repository public, and publishing the Windows release. Restore Actions artifact capacity or distribute the locally verified candidate and verify installation on a clean Windows profile.
4. After publication insert the actual installer link in README and the launch post, test anonymous access, and submit the repository, evidence-pack and download links. Publish the post only if desired.

**Suggested description:** Local-first Windows QA workshop that tests authorized websites in Chromium and turns reproducible defects into service reports.

**Suggested topics:** `local-first`, `website-testing`, `playwright`, `electron`, `pixijs`, `fastapi`, `openai-codex`, `pixel-art`.

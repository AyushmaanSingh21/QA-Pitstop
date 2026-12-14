# Security scope

Run PitStop only against a local application you control. Review the origin, allowed actions and expected outcomes before starting a ticket. Optional source scanning and hosted crew tools require separate attention to project scope and provider disclosure. Avoid granting private source or using production accounts for a public demonstration.

[Electron main](desktop/main.cjs) owns runner lifecycle, credential storage and IPC sender checks. [The local service](pitstop/service.py) authenticates requests and event subscriptions. [The browser runner](pitstop/browser.py) bounds navigation. Console, screenshots, source snippets and repair prompts may contain private application data. Review every export before sharing it. Keep raw session transcripts, keys and tokens outside the repository.

Report a vulnerability privately to the repository owner with version, affected component and sanitized observations. Keep credentials, personal information and private target screenshots out of public issues. Findings from this submission review are tracked in [the checklist](SUBMISSION-CHECKLIST.md).

## Submission review

An offline signature scan covered 437 unique text objects reachable through Git refs, including source, Markdown, JSON and workflow files. It matched no long OpenAI key signatures, fine-grained GitHub tokens or PEM private-key headers. This was a targeted review, not exhaustive secret detection. It did not inspect binary contents or prove third-party licence clearance. The deliberately broken fixture contains synthetic examples; keep the fixture on loopback. No history was rewritten.

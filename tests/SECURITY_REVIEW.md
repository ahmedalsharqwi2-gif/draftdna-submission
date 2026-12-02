# DraftDNA tests, security and accessibility review (tests stream)

Scope: code at ff4087e (schemas, providers, validation, ingest). SYNTHETIC data only. Re-run after merging other streams.

Run: `pip install pytest hypothesis && python -m pytest tests analytics -q` and `python tests/a11y_check.py`.

## Prompt injection
Threat: uploaded files, handles, notes or LLM-facing text carry instructions aimed at an agent or a model.
- Ingest treats every cell as typed data validated by pydantic (extra="forbid"); text is never executed, never fetched, never sent anywhere. Tested: injection strings stay inert in `handle`, unknown columns are rejected, `.txt` notes unsupported.
- Rules for later streams (scouting, draft, any LLM/summary text): (1) the analytics layer is deterministic and must not call an LLM with user text; if an explanation layer is added, pass data only as quoted fields, never as instructions, never give it tools or network; (2) render user strings escaped (HTML-escape in the app, no `|safe`, no markdown/HTML injection, no `javascript:` links); (3) CSV export must prefix cells beginning with `= + - @` (ingest already warns on `=`/`@`; export needs the guard); (4) evidence ids come from the engine, not from user text.
- Open item: ingest warns on `=`/`@` only, not `+`/`-`. Low risk (input only), relevant for export.

## Data protection
- No network imports or shell/eval in analytics code (test). No secrets in repo (test, regex scan). No `.env` committed.
- Originals stored read-only, SHA-256 manifest, tamper detection tested. File names sanitized to `[A-Za-z0-9._-]`; stored path stays inside the store (test).
- Limits: 25 MB per file, 200k rows. Whole file is read into memory (acceptable for a local demo).
- Synthetic labels: notice file, `is_synthetic`, `source_type` checked in tests. Handles carry no emails or phone numbers (test).
- Privacy: no player personal data in schema; keep it that way. Uploads are the user's responsibility (license_note says so). Do not log file contents. Store dir should be local and git-ignored (add to .gitignore in the app stream: the store path is outside tests/).
- Claims: test fails if docs say "built with JetBrains/PyCharm/Junie", "officially endorsed", or "real pro data included". Make JetBrains statements only with owner-supplied evidence.

## Accessibility
`tests/a11y_check.py` is a stdlib static checker (lang, title, one h1, heading order, alt, labelled controls, named buttons/links, unique ids, tabindex, autoplay, table headers, main landmark). It skips until the app stream adds HTML.
Not machine-checked, to verify by hand on the final UI: colour contrast (4.5:1 text, 3:1 charts), keyboard-only flow and visible focus, never colour alone for blue/red sides or win/loss (use text/pattern), chart text alternatives or data tables, screen-reader labels for evidence links, 200% zoom reflow, `prefers-reduced-motion`.

## Findings
No high-severity issues in current code. Notes: (1) `+`/`-` formula prefixes not warned; (2) `UserFileProvider` does not fail on error status, callers must check `report["status"]`; (3) store directory should be gitignored by the app stream.

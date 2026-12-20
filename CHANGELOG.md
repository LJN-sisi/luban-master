# Changelog

## Unreleased

- DeepSeek Harness AI plugin under `dsh-plugin/`: bundle `auditpipe-dsh` registering the model tools `auditpipe_check`, `auditpipe_report`, `auditpipe_freshness`, `auditpipe_freeze_verify`, plus the agent skill `auditpipe-audit`.
- `dsh-plugin`: right-sidebar page tab **Audit passport (paper)** (client.js) that shows `REPORT.html` from `/auditpipe/api/passport`; the palette follows the host theme.
- HTML passport restyled in a Chinese classical look (rice paper, cinnabar seal, vertical title strip, corner ornaments); a failing check tile now lists its findings (message and `where`) in place; palette vars for the sidebar host theme were updated to match.
- HTML passport: trimmed explanatory copy — per-check rule sentences, redundant count/ident/brand labels, command comments, the duplicate stability/freeze badges, and the long footer are gone; the summary and limits are shorter.
- README: added the Audit Passport preview image (`docs/preview.png`).
- Documentation: rewrote README and `docs/*.md` for clarity (task-oriented README; accurate reference in `checks.md`; corrected rules for `empties` / `provenance` / `declarations`, exit codes, and plugin install notes).
- `report`: artifacts or papers referenced by absolute path outside the project root no longer fail path computation.

## v0.1.0 — 2026-12-20

First public release of **luban-master** (command: `auditpipe`), a paper-consistency auditor.

- `auditpipe check` — nine checks: `links`, `numbers`, `stale`, `parity`, `numbering`, `provenance`, `typography`, `declarations`, `empties`
- `auditpipe coldstart` / `stability` / `freshness` / `freeze [--verify]` — rebuild, three byte-identical cold starts, freshness, freeze record
- `auditpipe report [--out DIR]` — the Audit Passport: single-file `REPORT.html`, `REPORT.md`, `report.json`
- `auditpipe drill` — breaks a copy nine ways and asserts the right check fires (9 / 9)
- runnable two-language example under `examples/mini_vault/`, 9 tests, GitHub Actions CI

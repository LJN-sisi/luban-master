---
name: auditpipe-audit
description: Audit whether a paper or document agrees with itself — the paper-consistency auditor auditpipe. Use the tools auditpipe_check, auditpipe_report, auditpipe_freshness and auditpipe_freeze_verify to check cross-references, numbers, parity, provenance, typography, declarations, rebuild stability and freeze records.
---

# Auditpipe — paper-consistency audit

## When to use

- The user asks whether a paper/document is internally consistent: numbers match the locked ledger, two language versions carry the same numbers, links resolve, headings/captions number cleanly, figures have sources, no empty sections.
- The user asks whether the build is reproducible (three byte-identical cold starts) or whether the frozen deliverables are still the ones on disk.
- The user wants an audit passport for a project that has an `audit.toml` (with `vault/`, `build/`, `papers`, `locks`, `artifacts`).

Not for: whether a number came from a real run (that is `babata` / `babata-audit`); not for statistics.

## Tools

- `auditpipe_check({"config": "<abs path to audit.toml>"})` — nine checks; returns
  `{ok, total, passed, failed, checks: [{name, ok, findings}], findings}`. Read-only.
  The project must have a current build (`build/`); if artifacts are missing, tell the user to run
  the build script or `auditpipe coldstart` in the shell.
- `auditpipe_report({"config": "<abs path to audit.toml>"})` — writes the Audit Passport; returns
  `{ok, verdict, report_sha256, dir, files, summary}`. `dir/REPORT.html` is the reader-facing passport.
- `auditpipe_freshness({"config": "..."})` — `{ok, findings}`: artifacts still match the stability record.
- `auditpipe_freeze_verify({"config": "..."})` — `{ok, findings}`: deliverables still match the freeze record.

`config` may be omitted only when the plugin has a configured default path. If the tools are not
available, run `auditpipe -c <audit.toml> check|report|freshness|freeze --verify` in the shell.

## Reading the result

| check | what a failure means |
|---|---|
| `links` | a `[[wikilink]]` or relative link does not resolve |
| `numbers` | a 3-decimal number is not in the locked-numbers table / ledger |
| `stale` | a superseded value appears without a history marker |
| `parity` | two language versions differ in the numbers of some section |
| `numbering` | H2 numbers or figure/table captions are not sequential/unique |
| `provenance` | a declared source file is missing or never referenced |
| `typography` | double separator, CJK spaces, ASCII punctuation next to CJK |
| `declarations` | the counts the document states about itself are wrong |
| `empties` | a section is empty or a stub |

Plus `freshness` and `freeze` in reports. A verdict needs all of them green.

## Boundaries

- It checks the document against itself — **not** whether numbers came from a real run.
- tamper-evident, not tamper-proof.
- It never re-derives a statistic and cannot replace pre-registration.

## Reporting back

State the verdict, every failing check with its finding messages, and the report path. Do not invent a pass.

# paper-audit-pipeline

**A small pipeline that checks a paper's claims against its own numbers, tables, figures and builds.**

Most "reproducibility" tooling checks whether code runs. This one checks whether the *document* still agrees with itself after every edit: every number can be traced to a data file, the two language versions carry the same numbers, the figures still come from the same source, and the build is byte-identical three times in a row.

Eighteen months of a real research project produced ~100 such checks, each added after a specific embarrassment (a number that silently changed, a stale claim left behind, a figure that drifted from its table). This repository packages the **five mechanisms** that carried the weight, plus nine generic checks and a runnable example.

> Design notes and the full rule list are in Chinese: [`docs/architecture.md`](docs/architecture.md), [`docs/checks.md`](docs/checks.md).

## The five mechanisms

| mechanism | command | what it guarantees |
|---|---|---|
| checks | `auditpipe check` | nine invariants hold on the current build |
| cold start | `auditpipe coldstart` | the build is reproducible from version-controlled sources |
| stability | `auditpipe stability` | three cold starts produce **byte-identical** artifacts |
| freshness | `auditpipe freshness` | the shipped artifacts are still the ones the stability run certified |
| freeze | `auditpipe freeze [--verify]` | deliverable hashes are recorded and still match |
| report | `auditpipe report` | one page: what passes, what fails, and where to look |

Plus `auditpipe drill`: it breaks a throw-away copy of the project on purpose and asserts that the right check fires. A check that never fires cannot be trusted, so the drills run in CI next to the checks.

## Quick start

```bash
python -m pip install -e .            # Python >= 3.11, no runtime dependencies beyond the standard library

cd examples/mini_vault
python vault/build.py                 # build the tiny example paper + figure
auditpipe check                       # nine checks
auditpipe coldstart                   # rebuild in a clean copy and check again
auditpipe stability                   # 3 cold starts, byte-identical?
auditpipe freshness                   # still the same artifacts?
auditpipe freeze --note "v0.1"        # record deliverable hashes
auditpipe freeze --verify
auditpipe report                      # -> reports/REPORT.md
auditpipe drill                       # 9 / 9 checks fire when provoked
```

Expected `check` output:

```
[PASS] evidence  (0 finding(s))
[PASS] recompute  (0 finding(s))
[PASS] spec  (0 finding(s))
[PASS] conservation  (0 finding(s))
[PASS] kinds  (0 finding(s))
[PASS] links  (0 finding(s))
[PASS] numbers  (0 finding(s))
[PASS] stale  (0 finding(s))
[PASS] parity  (0 finding(s))
[PASS] numbering  (0 finding(s))
[PASS] provenance  (0 finding(s))
[PASS] typography  (0 finding(s))
[PASS] declarations  (0 finding(s))
[PASS] empties  (0 finding(s))
```

Expected `drill` output:

```
[ok] drill evidence: output changed after the run: expected `evidence` to fire
...
drills caught: 14 / 14
```

## The fourteen checks

**Layer 1 — was the number produced by a real run?** (`runs/<id>/manifest.json` + hash-chained `runs/index.jsonl`)

| check | rule | what it catches |
|---|---|---|
| `evidence` | the chain verifies; every claim's run exists, succeeded, and its output still hashes to what the run recorded | a number with no run behind it, an output edited afterwards |
| `recompute` | the value in the paper equals the value extracted from the run's output (`json_path`) | a number that changed after the run |
| `spec` | the claim was measured under the same definition as its run (`spec_hash` = fingerprint of judge / anchor / seed / prompt set) | same name, different instrument |
| `conservation` | every run: `total == used + sum(excluded)` | silently dropped failures / selective reporting |
| `kinds` | every claim is `measured` / `derived` / `assumed`; an `assumed` value never enters a paper | invented numbers |

**Layer 2 — does the document agree with itself?**

| check | rule | what it catches |
|---|---|---|
| `links` | every `[[wikilink]]` and relative markdown link resolves inside the vault | broken cross-references |
| `numbers` | every three-decimal number in the paper is listed in the **locked-numbers** table, the ledger, or the claims file | a number typed by hand into prose |
| `stale` | a superseded value may appear only on a line carrying a history marker | last week's number left in the text |
| `parity` | two language versions carry the same numbers in every `<!-- sec:name -->` section | EN/CN drift |
| `numbering` | H2 numbers and figure/table captions are sequential and unique | duplicated or skipped numbering |
| `provenance` | each declared source file exists and its id is referenced in the paper | a figure with no data behind it |
| `typography` | no double `---`, no spaces between CJK characters, no ASCII punctuation next to CJK | editing noise |
| `declarations` | counts the paper states about itself match reality | "we ran 9 checks" when there are 8 |
| `empties` | no section is empty or a stub | a placeholder left in the trimmed version |

## Recording a run

Layer 1 only works if runs are recorded when they happen. `auditpipe.evidence.record_run` is the single writer:

```python
from auditpipe.evidence import record_run

# ... your analysis writes runs/r_auc/out.json ...
record_run(".", "r_auc", spec={"judge": "rule-v1", "seed": 0},
           inputs=["vault/data/results.csv"],
           outputs=["runs/r_auc/out.json"],
           counts={"total": 40, "used": 36, "excluded": {"truncated": 4}})
```

It writes `runs/r_auc/manifest.json`, appends a record to `runs/index.jsonl` (each record links to the previous one by hash) and moves `runs/HEAD` to the new head. Then a `vault/meta/claims.json` binds each number to its run:

```json
{"claims": [{"id": "slope", "value": "0.042", "kind": "derived", "run": "r_auc",
             "output": "runs/r_auc/out.json", "json_path": "slope",
             "spec_hash": "…"}]}
```

What this buys is **tamper evidence**, not tamper proof: a changed file or a broken chain is caught, but anyone who can rewrite the whole folder can rewrite the chain too. Commit `runs/HEAD` (or the whole `runs/` folder) to a remote, or timestamp it, if you need more than that.

## Adapting it to your paper

An *audit project* is just a directory with an `audit.toml`:

```toml
[paths]
vault   = "vault"                       # sources, notes, metadata
build   = "build"                       # generated artifacts
papers  = ["build/paper_en.md", "build/paper_cn.md"]
locks   = "vault/meta/locked_numbers.md"
ledger  = "vault/meta/ledger.json"      # locked + superseded numbers
sources = "vault/meta/sources.json"     # figure/table id -> data + script
declarations = "vault/meta/declarations.json"
runs = "runs"                        # run manifests + hash-chained index
claims = "vault/meta/claims.json"   # number -> run binding

[build]
script = "vault/build.py"               # assembles the papers (and the figure)

[stability]
artifacts = ["build/paper_en.md", "build/paper_cn.md", "build/figures/fig1.png"]

[state]
stability = "state/stability.json"
freeze    = "state/freeze.json"
reports   = "reports"
```

The example under [`examples/mini_vault/`](examples/mini_vault/) shows everything an audit project needs: section parts per language, one `build.py` that assembles the papers from those parts, a locked-numbers table, a ledger, sources, declarations, and one deterministic figure.

Paths are resolved against the directory holding `audit.toml`, so the whole project is relocatable.

## What this is, and is not

- **Is**: a regression harness for the *text* of a paper. It assumes the words are already written and the numbers already computed; it stops you from breaking the record while polishing.
- **Is not**: a statistics checker (it never re-derives a p-value), a plagiarism detector, or a reviewer. It cannot tell you whether a conclusion is *true* — only whether the paper says the same thing everywhere, on every run.
- The single most valuable check in the original project was not in this list: **each number in the abstract was re-derived from the per-item data**. That one needs domain code, which is why it stays out of the core and is shown in [`docs/checks.md`](docs/checks.md) as a recipe.

## Repository layout

```
src/auditpipe/
  config.py     audit.toml loader (all paths come from here)
  util.py       small helpers (regexes, hashes, section splitter)
  checks.py     the nine checks; CHECKS is the registry
  core.py       coldstart / stability / freshness / freeze / report
  drill.py      mutations + expected failing check
  cli.py        the `auditpipe` command
examples/mini_vault/   runnable two-language example
tests/          end-to-end tests (stdlib unittest)
docs/           design notes (Chinese)
```

## License

Apache-2.0 — see [`LICENSE`](LICENSE).

## Why the name changed

The working title was "auditpipe"; this repository is called **paper-audit-pipeline** because it is not a generic linter, it is a specific claim: *a paper you can audit*. The package and the CLI keep the short name `auditpipe`.

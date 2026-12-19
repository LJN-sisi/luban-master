# luban-master

**A paper-consistency auditor: a small pipeline that checks a paper's claims against its own numbers, tables, figures and builds.**

Most "reproducibility" tooling checks whether code runs. This one checks whether the *document* still agrees with itself after every edit: every number can be traced to a data file, the two language versions carry the same numbers, the figures still come from the same source, and the build is byte-identical three times in a row.

Eighteen months of a real research project produced ~100 such checks, each added after a specific embarrassment (a number that silently changed, a stale claim left behind, a figure that drifted from its table). This repository packages the **five mechanisms** that carried the weight, plus nine generic checks and a runnable example.

> Companion project: [`devil-babata`](https://github.com/LJN-sisi/devil-babata) checks whether each number was produced by a real run. This repository checks whether the document agrees with itself.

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
auditpipe report                      # -> reports/REPORT.html (+ .md, report.json)
auditpipe drill                       # 9 / 9 checks fire when provoked
```

Expected `check` output:

```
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
[ok] drill numbers: unregistered value: expected `numbers` to fire
...
drills caught: 9 / 9
```

## The nine checks

| check | rule | what it catches |
|---|---|---|
| `links` | every `[[wikilink]]` and relative markdown link resolves inside the vault | broken cross-references |
| `numbers` | every three-decimal number in the paper is listed in the **locked-numbers** table or the ledger | a number typed by hand into prose |
| `stale` | a superseded value may appear only on a line carrying a history marker | last week's number left in the text |
| `parity` | two language versions carry the same numbers in every `<!-- sec:name -->` section | EN/CN drift |
| `numbering` | H2 numbers and figure/table captions are sequential and unique | duplicated or skipped numbering |
| `provenance` | each declared source file exists and its id is referenced in the paper | a figure with no data behind it |
| `typography` | no double `---`, no spaces between CJK characters, no ASCII punctuation next to CJK | editing noise |
| `declarations` | counts the paper states about itself match reality | "we ran 9 checks" when there are 8 |
| `empties` | no section is empty or a stub | a placeholder left in the trimmed version |

**Was the number produced by a real run?** That is a different question, checked by
[`devil-babata`](https://github.com/LJN-sisi/devil-babata) — recorded runs, claim→run
binding, measurement-definition fingerprints, sample conservation.

## What you get: the Audit Passport

`auditpipe report [--out DIR]` writes three files to `reports/` (or `--out DIR`):

| file | for | content |
|---|---|---|
| `REPORT.html` | the reader | a single-file **Audit Passport**: verdict, 中文摘要, all 11 checks, artifact digests, the three cold starts, freeze state, verify-it-yourself commands, and what the audit does *not* establish |
| `REPORT.md` | terminal / GitHub | the same content as plain Markdown |
| `report.json` | machines | `schema: audit-report/1` — verdict, checks, artifacts, stability, freeze, findings, `report_sha256` |

Open [`docs/sample/REPORT.html`](docs/sample/REPORT.html) to see one (generated from `examples/mini_vault`).
The report's own sha256 is computed over the canonical JSON without `generated`, so the same project state always yields the same fingerprint.

## AI plugin (DeepSeek Harness)

`dsh-plugin/` ships a DeepSeek Harness bundle, **auditpipe-dsh**, that registers four model tools —
`auditpipe_check`, `auditpipe_report`, `auditpipe_freshness`, `auditpipe_freeze_verify` — plus a
matching skill, `auditpipe-audit`:

```
dsh-plugin/
  package.json  cordis.patch.yml  index.js  client.js  icon.svg  locale/{en,zh}.json  README.md
  skills/auditpipe-audit/SKILL.md
```

Install: `dsh plugin --profile <profile> add ./dsh-plugin` (or **Plugins → Add plugin** → this
directory), then copy `dsh-plugin/skills/auditpipe-audit/` to `~/.dsh/skills/`.
Configure `config` (path to `audit.toml`) in the plugin settings, or pass `{"config": "..."}` on
each call. The plugin needs the `auditpipe` CLI installed (`pip install -e .`).

In the Web GUI the bundle also adds a right-sidebar tab, **Audit passport (paper)** (guide page
entry): it shows `REPORT.html` from the most recent `auditpipe_report`, with a small bar to enter
the `audit.toml` path and refresh. Light/dark follows the host theme.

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
  core.py       coldstart / stability / freshness / freeze
  report.py     collect() -> report.json / REPORT.md / REPORT.html
  html_report.py  the Audit Passport HTML (inline CSS, SVG, no assets)
  drill.py      mutations + expected failing check
  cli.py        the `auditpipe` command
examples/mini_vault/   runnable two-language example
tests/         9 end-to-end tests (stdlib unittest)
docs/           design notes (Chinese), report guide, sample passport
```

## License

Apache-2.0 — see [`LICENSE`](LICENSE).

## About the name

The repository is **luban-master** (after 鲁班, the master craftsman): it checks the
build, and it is not a generic linter but a specific claim — *a paper you can audit*.
The package and the CLI keep the short name `auditpipe`.

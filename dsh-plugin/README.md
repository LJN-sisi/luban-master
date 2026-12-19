# auditpipe-dsh

DeepSeek Harness plugin for [luban-master](../../README.md) — a **paper-consistency auditor**.

Registers four model tools that shell out to the `auditpipe` CLI:

| tool | parameters | what it does |
|---|---|---|
| `auditpipe_check` | `config?` | runs `auditpipe -c <config> check` and returns each of the nine checks plus findings (read-only; requires an existing build) |
| `auditpipe_report` | `config?` | runs `auditpipe -c <config> report` and returns the verdict, report fingerprint, output directory and files |
| `auditpipe_freshness` | `config?` | compares the built artifacts against the stability record (read-only) |
| `auditpipe_freeze_verify` | `config?` | compares the deliverables against the freeze record (read-only) |

It also ships a matching agent skill: [`skills/auditpipe-audit/SKILL.md`](skills/auditpipe-audit/SKILL.md).

## Configuration

The plugin reads these fields from the row's `config` object (edit the row in the profile's `cordis.patch.yml`, or pass `config` on each call); it exports no settings schema.

| field | default | meaning |
|---|---|---|
| `config` | empty | default path to the project's `audit.toml` |
| `command` | `auditpipe` | the CLI executable (set `python` with `args: ["-m", "auditpipe.cli"]` if the console script is not on PATH) |
| `args` | `[]` | arguments prepended before `-c <config> <verb>` |
| `timeoutMs` | `60000` | per-call subprocess timeout |

## Install

1. Install the CLI: `python -m pip install -e <luban-master checkout>`.
2. Add this directory as a plugin: **Plugins → Add plugin** (or `dsh plugin --profile <profile> add ./dsh-plugin`).
3. Copy `skills/auditpipe-audit/` to `~/.dsh/skills/` so the skill enters the agent skill catalog.

## Limits

- The tools are a thin wrapper: every judgement comes from the `auditpipe` CLI and its checks.
- It audits the document against itself, not whether the numbers came from a real run (that is `devil-babata` / `babata`).
- `auditpipe_report` writes three files into the project's reports directory.
- MCP is not part of this plugin; it registers native DSH tools.

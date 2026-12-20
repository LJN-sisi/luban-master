/**
 * auditpipe-dsh — DeepSeek Harness plugin for luban-master (paper-consistency auditor).
 *
 * Registers four model tools:
 *   auditpipe_check          — run the nine consistency checks against the current build (read-only)
 *   auditpipe_report         — write the Audit Passport (REPORT.html, REPORT.md, report.json)
 *   auditpipe_freshness      — artifacts vs the stability record (read-only)
 *   auditpipe_freeze_verify  — deliverables vs the freeze record (read-only)
 *
 * The tools shell out to the `auditpipe` CLI, so install the Python package first:
 *   python -m pip install -e <luban-master checkout>
 */
import { execFile } from 'node:child_process'
import { existsSync } from 'node:fs'
import { access, mkdir, readFile, writeFile } from 'node:fs/promises'
import { homedir } from 'node:os'
import path from 'node:path'
import { promisify } from 'node:util'

const execFileAsync = promisify(execFile)

export const name = 'auditpipe-dsh'
export const inject = ['tools', 'webServer']

const API_PREFIX = '/auditpipe/api'
const PASSPORT_PATH = '/auditpipe/api/passport'
/** The most recent report directory produced by auditpipe_report in this process. */
let lastReportDir = ''
const THEME_VARS = {
  light: '--paper:#f1e7d3;--paper-deep:#e7dcc4;--panel:#fbf4e3;--ink:#221c14;--muted:#756855;--rule:#c8b68f;--rule-soft:#ded2b7;--seal:#a32a20;--seal-ink:#f7efdd;--gold:#9b7c45;--ok:#3e6b54;--bad:#a32a20;--accent:#2f4a5b',
  dark: '--paper:#14100b;--paper-deep:#1b1610;--panel:#1f1a13;--ink:#eadfc6;--muted:#a6967d;--rule:#3d3424;--rule-soft:#2b2419;--seal:#c2473a;--seal-ink:#f7efdd;--gold:#b89a63;--ok:#7fbf9b;--bad:#e07a6b;--accent:#8ea8ba',
}


const objectSchema = { type: 'object', additionalProperties: true }

/** Render a tool result. render(arguments, value): serialize the value, not the arguments. */
function textResult(_arguments, value) {
  return [{ type: 'text', text: JSON.stringify(value) }]
}

function stringArg(args, key) {
  const value = args && typeof args === 'object' ? args[key] : undefined
  return typeof value === 'string' ? value.trim() : ''
}

function settingsOf(config) {
  const timeout = Number(config?.timeoutMs)
  return {
    config: typeof config?.config === 'string' ? config.config.trim() : '',
    command: typeof config?.command === 'string' && config.command.trim() !== ''
      ? config.command.trim()
      : 'auditpipe',
    args: Array.isArray(config?.args) ? config.args.map((x) => String(x)) : [],
    timeoutMs: Number.isFinite(timeout) && timeout > 0 ? timeout : 60000,
  }
}

function resolveConfig(settings, args) {
  const raw = stringArg(args, 'config') || settings.config
  if (raw === '') {
    throw new Error('No audit.toml configured. Pass {"config": "/abs/path/audit.toml"} or set the plugin config field.')
  }
  const cfg = path.resolve(raw)
  if (!existsSync(cfg)) {
    throw new Error(`audit.toml not found: ${cfg}`)
  }
  return cfg
}

async function runCli(settings, tail, cwd) {
  const argv = [...settings.args, ...tail]
  try {
    const { stdout, stderr } = await execFileAsync(settings.command, argv, {
      cwd,
      windowsHide: true,
      timeout: settings.timeoutMs,
      maxBuffer: 4 * 1024 * 1024,
      encoding: 'utf8',
    })
    return { code: 0, stdout: String(stdout ?? ''), stderr: String(stderr ?? '') }
  } catch (err) {
    if (err && typeof err.code === 'number') {
      return { code: err.code, stdout: String(err.stdout ?? ''), stderr: String(err.stderr ?? '') }
    }
    if (err && err.killed) {
      throw new Error(`auditpipe timed out after ${settings.timeoutMs} ms`)
    }
    if (err && err.code === 'ENOENT') {
      throw new Error(
        `auditpipe CLI not found (${settings.command}). Install it (python -m pip install -e luban-master) `
        + 'or set the plugin command/args (for example command "python", args ["-m", "auditpipe.cli"]).',
      )
    }
    throw new Error(`auditpipe failed to start: ${err instanceof Error ? err.message : String(err)}`)
  }
}

/** Parse the check output lines: [PASS] name  (N finding(s)) plus "  - message" detail lines. */
function parseCheckLines(stdout) {
  const checks = []
  const findings = []
  for (const raw of String(stdout).split(/\r?\n/)) {
    const line = raw.trimEnd()
    const m = /^\[(PASS|FAIL)\]\s+(\S+)\s+\((\d+) finding/.exec(line)
    if (m) {
      checks.push({ name: m[2], ok: m[1] === 'PASS', findings: Number(m[3]) })
      continue
    }
    if (/^\s+-\s/.test(raw) && findings.length < 40) findings.push(line.trim())
  }
  return { checks, findings }
}

function summarizeCheck(result, label) {
  const { checks, findings } = parseCheckLines(result.stdout)
  if (checks.length === 0) {
    const tail = ((result.stderr || '') + '\n' + (result.stdout || '')).trim().split(/\r?\n/).slice(-3).join(' | ')
    throw new Error(`${label} reported no checks (exit ${result.code}): ${tail}`)
  }
  const passed = checks.filter((c) => c.ok).length
  return {
    ok: result.code === 0 && passed === checks.length,
    total: checks.length,
    passed,
    failed: checks.length - passed,
    checks,
    findings,
  }
}

function parseVerdictLine(stdout, keyword) {
  const lines = String(stdout).split(/\r?\n/)
  const findings = []
  let ok = null
  for (const raw of lines) {
    const line = raw.trim()
    if (/^- /.test(line) && findings.length < 40) findings.push(line.slice(2).trim())
    const m = new RegExp(`^${keyword}:\\s*(PASS|FAIL)`).exec(line)
    if (m) ok = m[1] === 'PASS'
  }
  return { ok, findings }
}

function reportFromStdout(stdout) {
  const lines = String(stdout).split(/\r?\n/)
  const verdict = lines.find((l) => /^(PASS|FAIL)\s*\|\s*report sha256/.test(l.trim()))
  const wrote = lines.find((l) => /^wrote\s+.+\(REPORT\.html/.test(l.trim()))
  const out = { verdict: null, report_sha256: null, dir: null }
  if (verdict) {
    const m = /^(PASS|FAIL)\s*\|\s*report sha256\s+([0-9a-f]+)/.exec(verdict.trim())
    if (m) {
      out.verdict = m[1] === 'PASS' ? 'pass' : 'fail'
      out.report_sha256 = m[2]
    }
  }
  if (wrote) {
    const m = /^wrote\s+(.+?)\s+\(REPORT\.html/.exec(wrote.trim())
    if (m) out.dir = m[1]
  }
  return out
}

async function exists(file) {
  try {
    await access(file)
    return true
  } catch {
    return false
  }
}

async function doCheck(settings, args) {
  const cfg = resolveConfig(settings, args)
  const result = await runCli(settings, ['-c', cfg, 'check'], path.dirname(cfg))
  if (result.code !== 0 && result.code !== 1) {
    const tail = (result.stderr || result.stdout || '').trim().split(/\r?\n/).slice(-3).join(' | ')
    throw new Error(`auditpipe check failed (exit ${result.code}): ${tail}`)
  }
  return summarizeCheck(result, 'auditpipe check')
}

async function doReport(settings, args) {
  const cfg = resolveConfig(settings, args)
  const result = await runCli(settings, ['-c', cfg, 'report'], path.dirname(cfg))
  if (result.code !== 0 && result.code !== 1) {
    const tail = (result.stderr || result.stdout || '').trim().split(/\r?\n/).slice(-3).join(' | ')
    throw new Error(`auditpipe report failed (exit ${result.code}): ${tail}`)
  }
  const parsed = reportFromStdout(result.stdout)
  let data = null
  if (parsed.dir) {
    try {
      data = JSON.parse(await readFile(path.join(parsed.dir, 'report.json'), 'utf8'))
    } catch {
      data = null
    }
  }
  const verdict = data?.verdict ?? parsed.verdict
  if (verdict === null) {
    const tail = ((result.stderr || '') + '\n' + (result.stdout || '')).trim().split(/\r?\n/).slice(-4).join(' | ')
    throw new Error(`auditpipe report did not produce a verdict (exit ${result.code}): ${tail}`)
  }
  const sha = data?.report_sha256 ?? parsed.report_sha256
  const dir = parsed.dir ?? null
  if (dir) await rememberReport(dir, stringArg(args, 'config') || settings.config)
  const files = dir
    ? (await Promise.all(['REPORT.html', 'REPORT.md', 'report.json'].map(async (f) => (await exists(path.join(dir, f))) ? f : null))).filter(Boolean)
    : []
  return {
    ok: (result.code === 0) && verdict === 'pass',
    verdict: verdict ?? null,
    report_sha256: sha ?? null,
    dir,
    files,
    summary: data?.summary ?? null,
  }
}

async function doFreshness(settings, args) {
  const cfg = resolveConfig(settings, args)
  const result = await runCli(settings, ['-c', cfg, 'freshness'], path.dirname(cfg))
  if (result.code !== 0 && result.code !== 1) {
    const tail = (result.stderr || result.stdout || '').trim().split(/\r?\n/).slice(-3).join(' | ')
    throw new Error(`auditpipe freshness failed (exit ${result.code}): ${tail}`)
  }
  const { ok, findings } = parseVerdictLine(result.stdout, 'freshness')
  if (ok === null) {
    const tail = (result.stderr || result.stdout || '').trim().split(/\r?\n/).slice(-3).join(' | ')
    throw new Error(`auditpipe freshness printed no verdict (exit ${result.code}): ${tail}`)
  }
  return { ok, findings }
}

async function doFreezeVerify(settings, args) {
  const cfg = resolveConfig(settings, args)
  const result = await runCli(settings, ['-c', cfg, 'freeze', '--verify'], path.dirname(cfg))
  if (result.code !== 0 && result.code !== 1) {
    const tail = (result.stderr || result.stdout || '').trim().split(/\r?\n/).slice(-3).join(' | ')
    throw new Error(`auditpipe freeze --verify failed (exit ${result.code}): ${tail}`)
  }
  const { ok, findings } = parseVerdictLine(result.stdout, 'freeze')
  if (ok === null) {
    const tail = (result.stderr || result.stdout || '').trim().split(/\r?\n/).slice(-3).join(' | ')
    throw new Error(`auditpipe freeze --verify printed no verdict (exit ${result.code}): ${tail}`)
  }
  return { ok, findings }
}

// --------------------------------------------------------------------------- #
// The right-sidebar tab reads the passport through a small same-origin route.
// --------------------------------------------------------------------------- #
function sendJson(res, status, payload) {
  res.statusCode = status
  res.setHeader('content-type', 'application/json; charset=utf-8')
  res.setHeader('cache-control', 'no-store')
  res.end(JSON.stringify(payload))
}

function sendHtml(res, html) {
  res.statusCode = 200
  res.setHeader('content-type', 'text/html; charset=utf-8')
  res.setHeader('cache-control', 'no-store')
  res.end(html)
}

/** Pin the report's own palette to the host's light/dark choice. */
function withTheme(html, theme) {
  const vars = THEME_VARS[theme === 'dark' ? 'dark' : theme === 'light' ? 'light' : '']
  if (!vars) return html
  const style = `<style id="dsh-audit-theme">:root{${vars}}</style>`
  return html.includes('</head>') ? html.replace('</head>', `${style}</head>`) : style + html
}

const NO_REPORT = '还没有生成过审计凭证：在上方填入 audit.toml 路径，或先在对话里运行 auditpipe_report。'

const POINTER_FILE = path.join(homedir(), '.dsh', 'audit-passport', 'auditpipe-dsh.json')

/** Remember which report the sidebar should show, also across process restarts. */
async function rememberReport(dir, config) {
  lastReportDir = dir
  try {
    await mkdir(path.dirname(POINTER_FILE), { recursive: true })
    await writeFile(POINTER_FILE, JSON.stringify({ dir, config, at: new Date().toISOString() }), 'utf8')
  } catch {
    // Remembering is best-effort; the in-memory path still works.
  }
}

/** The most recent report directory known in memory or from the pointer file. */
async function lastKnownDir() {
  if (lastReportDir !== '') return lastReportDir
  try {
    const data = JSON.parse(await readFile(POINTER_FILE, 'utf8'))
    if (data && typeof data.dir === 'string' && existsSync(path.join(data.dir, 'REPORT.html'))) {
      lastReportDir = data.dir
      return data.dir
    }
  } catch {
    // No pointer file yet.
  }
  return ''
}

async function handlePassport(settings, req, res) {
  let url
  try {
    url = new URL(req.url ?? '/', 'http://127.0.0.1')
  } catch {
    sendJson(res, 400, { error: 'bad request' })
    return
  }
  const config = (url.searchParams.get('config') ?? '').trim()
  const theme = url.searchParams.get('theme') ?? ''
  let dir = ''
  if (config !== '') {
    try {
      const out = await doReport(settings, { config })
      dir = out.dir ?? ''
    } catch (err) {
      sendJson(res, 409, {
        error: err instanceof Error ? err.message : String(err),
        hint: 'Check the audit.toml path; auditpipe_report failed.',
      })
      return
    }
  } else {
    dir = await lastKnownDir()
    if (dir === '' && settings.config !== '') {
      try {
        const out = await doReport(settings, {})
        dir = out.dir ?? ''
      } catch (err) {
        sendJson(res, 409, { error: err instanceof Error ? err.message : String(err) })
        return
      }
    }
  }
  if (dir === '') {
    sendJson(res, 409, { error: 'no-report', hint: NO_REPORT })
    return
  }
  try {
    const html = await readFile(path.join(dir, 'REPORT.html'), 'utf8')
    sendHtml(res, withTheme(html, theme))
  } catch {
    sendJson(res, 409, { error: 'no-report', hint: NO_REPORT })
  }
}

async function handleApi(settings, req, res) {
  let pathname = ''
  try {
    pathname = new URL(req.url ?? '/', 'http://127.0.0.1').pathname
  } catch {
    pathname = ''
  }
  if (req.method === 'GET' && pathname === PASSPORT_PATH) {
    await handlePassport(settings, req, res)
    return
  }
  sendJson(res, 404, { error: 'not found' })
}

export function apply(ctx, config) {
  const settings = settingsOf(config)
  const tools = ctx.tools
  ctx.effect(() => {
    const dispose = []
    dispose.push(tools.register({
      name: 'auditpipe_check',
      description: 'Run the nine paper-consistency checks on an audit project (links, numbers, stale, parity, numbering, provenance, typography, declarations, empties) against the current build and return each check\'s status plus findings. Read-only; requires the project to have been built first.',
      parameters: {
        type: 'object',
        additionalProperties: false,
        properties: {
          config: { type: 'string', description: 'Path to the project\'s audit.toml. Defaults to the plugin\'s configured path.' },
        },
      },
      output: { schema: { ...objectSchema }, render: textResult },
      async execute(args) {
        return doCheck(settings, args)
      },
    }))
    dispose.push(tools.register({
      name: 'auditpipe_report',
      description: 'Write the Audit Passport for a paper-consistency project (REPORT.html, REPORT.md, report.json): verdict, checks, artifact digests, stability and freeze state. Returns the verdict, report fingerprint, output directory and files.',
      parameters: {
        type: 'object',
        additionalProperties: false,
        properties: {
          config: { type: 'string', description: 'Path to the project\'s audit.toml. Defaults to the plugin\'s configured path.' },
        },
      },
      output: { schema: { ...objectSchema }, render: textResult },
      async execute(args) {
        return doReport(settings, args)
      },
    }))
    dispose.push(tools.register({
      name: 'auditpipe_freshness',
      description: 'Check that the built artifacts still match the stability record (no rebuild). Returns whether they are unchanged and lists any changed artifact.',
      parameters: {
        type: 'object',
        additionalProperties: false,
        properties: {
          config: { type: 'string', description: 'Path to the project\'s audit.toml. Defaults to the plugin\'s configured path.' },
        },
      },
      output: { schema: { ...objectSchema }, render: textResult },
      async execute(args) {
        return doFreshness(settings, args)
      },
    }))
    dispose.push(tools.register({
      name: 'auditpipe_freeze_verify',
      description: 'Check that the deliverables still match the freeze record (hashes). Returns whether everything is unchanged and lists any changed file.',
      parameters: {
        type: 'object',
        additionalProperties: false,
        properties: {
          config: { type: 'string', description: 'Path to the project\'s audit.toml. Defaults to the plugin\'s configured path.' },
        },
      },
      output: { schema: { ...objectSchema }, render: textResult },
      async execute(args) {
        return doFreezeVerify(settings, args)
      },
    }))
    return () => {
      for (const off of dispose) {
        try {
          off()
        } catch {
          // The registration is already gone.
        }
      }
    }
  })
  ctx.effect(() => {
    const off = ctx.webServer.register({
      kind: 'prefix',
      path: API_PREFIX,
      handler: (req, res) => {
        handleApi(settings, req, res).catch((err) => {
          if (!res.headersSent) {
            sendJson(res, 500, { error: err instanceof Error ? err.message : String(err) })
          }
        })
      },
    })
    return () => {
      if (typeof off === 'function') off()
    }
  })
}

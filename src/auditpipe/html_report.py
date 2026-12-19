# -*- coding: utf-8 -*-
"""Single-file HTML renderer for the Audit Passport (luban-master theme: blueprint + ivory)."""
from __future__ import annotations

import hashlib
import html

CSS = """
:root{
 --ink:#1a2740; --paper:#f5f2e9; --panel:#fffdf8; --muted:#6b6f7a; --rule:#d9d2bf;
 --accent:#1f4e8c; --ok:#2a7a5a; --bad:#b3372b;
 --mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Cascadia Mono", monospace;
 --sans: ui-sans-serif, system-ui, -apple-system, "Segoe UI", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif;
 --serif: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, "Songti SC", "SimSun", serif;
}
@media (prefers-color-scheme: dark){
 :root{--ink:#dde5f2; --paper:#0d1524; --panel:#131d31; --muted:#8a94a8; --rule:#24324d;
       --accent:#7aa9ef; --ok:#5fd0a0; --bad:#ff8574;}
}
*{box-sizing:border-box}
html,body{margin:0}
body{background:var(--paper); color:var(--ink); font-family:var(--sans); line-height:1.5; font-size:15px}
.sheet{max-width:1000px; margin:0 auto; padding:36px 42px 56px;
 background:linear-gradient(var(--rule) 1px, transparent 1px) 0 0/100% 32px,
            linear-gradient(90deg, var(--rule) 1px, transparent 1px) 0 0/32px 100%;
 background-blend-mode: multiply}
.sheet>*{background:var(--panel); padding-left:14px; padding-right:14px}
.masthead{display:flex; justify-content:space-between; align-items:baseline; border-bottom:1px solid var(--rule); padding-top:6px; padding-bottom:10px}
.brand{font-family:var(--mono); font-size:14px; letter-spacing:.06em}
.brand b{font-weight:700}
.brand .mark{display:inline-block; width:10px; height:10px; border:2px solid var(--accent); margin-right:8px; vertical-align:-1px}
.meta{font-family:var(--mono); font-size:12px; color:var(--muted)}
.hero{display:flex; gap:28px; align-items:flex-start; padding:30px 14px 16px}
.hero-main{flex:1}
.status{font-family:var(--serif); font-size:clamp(44px,7vw,72px); line-height:1.0; margin:0; letter-spacing:.01em}
.status.fail{color:var(--bad)}
.oneline{font-size:17px; margin:12px 0 16px; max-width:640px}
.counts{display:flex; gap:26px; flex-wrap:wrap}
.counts div{min-width:84px}
.counts b{display:block; font-family:var(--mono); font-size:26px; line-height:1.1}
.counts span{font-size:10px; text-transform:uppercase; letter-spacing:.14em; color:var(--muted)}
.ident{text-align:right; min-width:150px}
.ident svg{width:120px; height:120px; border:1px solid var(--rule); background:var(--panel); border-radius:4px; color:var(--accent)}
.ident .sha{font-family:var(--mono); font-size:10px; color:var(--muted); margin-top:5px; word-break:break-all}
.zh{border:1px solid var(--rule); border-left:4px solid var(--accent); margin-top:6px; padding:10px 16px; font-size:14px}
.zh h2{font-size:11px; text-transform:uppercase; letter-spacing:.14em; color:var(--muted); margin:0 0 5px}
.zh ul{margin:0; padding-left:18px}
h2.sec{font-family:var(--serif); font-size:22px; margin:30px 0 10px; padding-bottom:5px; border-bottom:1px solid var(--rule)}
.tiles{display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:10px}
.tile{border:1px solid var(--rule); background:var(--panel); padding:9px 12px; border-radius:3px}
.tile .row{display:flex; justify-content:space-between; align-items:center}
.tile .nm{font-family:var(--mono); font-size:12px}
.tile .ok{color:var(--ok); font-weight:700; font-size:12px}
.tile .bad{color:var(--bad); font-weight:700; font-size:12px}
.tile p{font-size:11.5px; color:var(--muted); margin:5px 0 0}
table{width:100%; border-collapse:collapse; font-size:13px}
th{text-align:left; font-size:10px; text-transform:uppercase; letter-spacing:.12em; color:var(--muted); border-bottom:1px solid var(--rule); padding:6px 8px}
td{padding:7px 8px; border-bottom:1px solid var(--rule); vertical-align:top}
code{font-family:var(--mono); font-size:12px}
.passes{display:flex; gap:10px; flex-wrap:wrap}
.pass{border:1px solid var(--rule); padding:8px 12px; border-radius:3px; font-family:var(--mono); font-size:12px; background:var(--panel)}
.pass b{display:block; font-size:11px; text-transform:uppercase; letter-spacing:.12em; color:var(--muted)}
.badge{display:inline-block; font-size:11px; padding:2px 9px; border:1px solid var(--ok); color:var(--ok); border-radius:99px; font-family:var(--mono)}
.badge.bad{border-color:var(--bad); color:var(--bad)}
pre{background:var(--panel); border:1px solid var(--rule); padding:12px 14px; overflow:auto; font-family:var(--mono); font-size:12px; border-radius:3px}
.finding{border-left:4px solid var(--bad); background:var(--panel); padding:10px 14px; margin:8px 0}
.finding .ck{font-family:var(--mono); font-size:12px; color:var(--bad)}
.limits ul{margin:0; padding-left:18px; font-size:13px}
.limits li{margin:4px 0}
footer{margin-top:36px; border-top:1px solid var(--rule); padding-top:10px; font-family:var(--mono); font-size:11px; color:var(--muted)}
a{color:var(--accent)}
@media print{
 :root{--ink:#000; --paper:#fff; --panel:#fff; --muted:#555; --rule:#bbb; --accent:#000; --ok:#065; --bad:#900}
 body{font-size:11px}
 .sheet{background:none; padding:0}
 .sheet>*{padding-left:0; padding-right:0}
 h2.sec{page-break-after:avoid}
 .tile,tr,.finding,pre,.pass{page-break-inside:avoid}
}
"""


def _e(s) -> str:
    return html.escape(str(s), quote=True)


def identicon(seed: str, size: int = 9, cell: int = 8) -> str:
    h = hashlib.sha256(seed.encode()).digest()
    half = (size + 1) // 2
    rects = []
    for y in range(size):
        for x in range(half):
            if h[(y * half + x) % len(h)] % 3 == 0:
                for mx in {x, size - 1 - x}:
                    rects.append('<rect x="%d" y="%d" width="%d" height="%d" rx="1.2"/>'
                                 % (mx * cell, y * cell, cell - 1, cell - 1))
    return ('<svg viewBox="0 0 %d %d" role="img" aria-label="report fingerprint" fill="currentColor">'
            % (size * cell, size * cell) + "".join(rects) + "</svg>")


def render_html(d: dict) -> str:
    s = d["summary"]
    ok = d["verdict"] == "pass"
    tiles = []
    for ck in d["checks"]:
        mark = "<span class='ok'>✓ PASS</span>" if ck["ok"] else "<span class='bad'>✗ FAIL</span>"
        tiles.append("<div class='tile'><div class='row'><span class='nm'>%s</span>%s</div><p>%s</p></div>"
                     % (_e(ck["name"]), mark, _e(ck["rule"])))
    art_rows = []
    for a in d["artifacts"]:
        chip = a["frozen"]
        cls = "" if chip == "match" else " class='bad'"
        art_rows.append("<tr><td class='mono'>%s</td><td class='mono'><code>%s</code></td>"
                        "<td><span class='badge%s'>%s</span></td></tr>"
                        % (_e(a["path"]), _e(a["sha256"][:16]), cls, _e(chip)))
    passes = []
    for i in range(max(1, int(d["stability"]["passes"] or 0))):
        sec = (d["stability"]["seconds"] or [])
        t = ("%.1fs" % sec[i]) if i < len(sec) else "—"
        passes.append("<div class='pass'><b>pass %d</b>%s</div>" % (i + 1, _e(t)))
    if not d["stability"]["passes"]:
        passes = ["<div class='pass'><b>stability</b>not recorded</div>"]
    ident_badge = ("<span class='badge'>3 passes · byte-identical</span>"
                   if d["stability"]["identical"] else
                   "<span class='badge bad'>stability not confirmed</span>")
    fz = d["freeze"]
    fz_state = "frozen" if (fz["present"] and s["freeze"] == "match") else (
        "changed" if fz["present"] else "not frozen")
    fz_line = ("note: %s" % _e(fz["note"])) if fz.get("note") else "note: —"

    finding_html = ""
    if d["findings"]:
        cards = "".join(
            "<div class='finding'><span class='ck'>%s</span> — %s %s</div>"
            % (_e(f["check"]), _e(f["message"]),
               ("<code>%s</code>" % _e(f["where"])) if f.get("where") else "")
            for f in d["findings"])
        finding_html = "<h2 class='sec'>Findings</h2>" + cards

    if ok:
        zh = ["%d 条检查全部通过：%d 条内容检查 + freshness + freeze；%d 个产物。" % (s["checks"], s["checks"] - 2, s["artifacts"]),
              "3 次冷启动产物逐字节一致；冻结记录与磁盘一致。" if s["stability_identical"] else "稳定态记录：%s。" % s["stability_identical"],
              "数字是否真的来自一次运行，由配套审计 <code>devil-babata</code> 负责（本凭证不覆盖）。"]
    else:
        zh = ["<b>%d 条检查报告了问题</b>，见 Findings。" % s["failed"],
              "冻结状态：%s；稳定态：%s。" % (s["freeze"], s["stability_identical"])]

    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Audit Passport — %(project)s — %(verdict)s</title>
<style>%(css)s</style>
</head>
<body>
<main class="sheet">
<header class="masthead">
  <div class="brand"><span class="mark"></span><b>auditpipe</b> · paper-consistency audit</div>
  <div class="meta">luban-master %(ver)s</div>
</header>

<section class="hero">
  <div class="hero-main">
    <p class="status%(badcls)s">%(status)s</p>
    <p class="oneline">%(oneline)s</p>
    <div class="counts">
      <div><b>%(passed)d/%(checks)d</b><span>checks pass</span></div>
      <div><b>%(nart)d</b><span>artifacts</span></div>
      <div><b>%(passes)d×</b><span>cold starts</span></div>
      <div><b>%(fz)s</b><span>freeze</span></div>
    </div>
  </div>
  <div class="ident">%(ident)s<div class="sha">report sha256<br>%(rsha)s</div></div>
</section>

<div class="zh"><h2>中文摘要</h2><ul>%(zh)s</ul></div>

<h2 class="sec">Checks</h2>
<div class="tiles">%(tiles)s</div>

<h2 class="sec">Artifacts → digests</h2>
<table>
<thead><tr><th>artifact</th><th>sha256</th><th>freeze</th></tr></thead>
<tbody>%(art)s</tbody>
</table>

<h2 class="sec">Three cold starts</h2>
<div class="passes">%(passes_html)s</div>
<p style="font-size:13px;margin-top:8px">%(ident_badge)s &nbsp; <span class="badge%(fzcls)s">freeze: %(fz_state)s</span> &nbsp; <span style="font-family:var(--mono);font-size:12px;color:var(--muted)">%(fz_line)s</span></p>

<h2 class="sec">Verify it yourself</h2>
<pre>auditpipe check            # %(checks)d checks
auditpipe coldstart        # rebuild from sources, then check again
auditpipe stability        # 3 cold starts, byte-identical?
auditpipe freeze --verify  # deliverables vs freeze record</pre>

%(findings)s

<h2 class="sec">What this does not establish</h2>
<div class="limits"><ul>
<li>it checks the document against itself — <b>not</b> whether the numbers came from a real run (that is the job of <a href="https://github.com/&lt;org&gt;/devil-babata">devil-babata</a>).</li>
<li><b>tamper-evident, not tamper-proof.</b></li>
<li>it never re-derives a statistic.</li>
<li>it cannot replace pre-registration.</li>
</ul></div>

<footer>Generated by %(tool)s %(ver)s on %(gen)s · config: audit.toml · report sha256 %(rsha16)s</footer>
</main>
</body>
</html>
""" % {
        "project": _e(d["project"]),
        "verdict": "PASS" if ok else "FAIL",
        "css": CSS,
        "tool": _e(d["tool"]["name"]),
        "ver": _e(d["tool"]["version"]),
        "badcls": "" if ok else " fail",
        "status": "AUDITED" if ok else "FAILED",
        "oneline": _e(
            ("All %d checks passed on %d artifacts; 3 cold starts byte-identical; freeze match."
             % (s["checks"], s["artifacts"])) if ok else
            ("%d of %d checks reported findings; see Findings below." % (s["failed"], s["checks"]))),
        "passed": s["passed"], "checks": s["checks"], "nart": s["artifacts"],
        "passes": s["stability_passes"] if s["stability_passes"] else 0,
        "fz": _e(s["freeze"]),
        "ident": identicon(d["report_sha256"]),
        "rsha": _e(d["report_sha256"]),
        "rsha16": _e(d["report_sha256"][:16]),
        "zh": "".join("<li>%s</li>" % z for z in zh),
        "tiles": "".join(tiles),
        "art": "".join(art_rows),
        "passes_html": "".join(passes),
        "ident_badge": ident_badge,
        "fzcls": "" if fz_state == "frozen" else " bad",
        "fz_state": _e(fz_state),
        "fz_line": fz_line,
        "findings": finding_html,
        "gen": _e(d["generated"]),
    }

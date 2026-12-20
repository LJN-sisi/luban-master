# -*- coding: utf-8 -*-
"""Single-file HTML renderer for the Audit Passport (auditpipe theme: rice paper + azurite)."""
from __future__ import annotations

import hashlib
import html

CSS = """
:root{
 --paper:#f1e7d3; --paper-deep:#e7dcc4; --panel:#fbf4e3;
 --ink:#221c14; --muted:#756855; --rule:#c8b68f; --rule-soft:#ded2b7;
 --seal:#a32a20; --seal-ink:#f7efdd; --gold:#9b7c45;
 --ok:#3e6b54; --bad:#a32a20; --accent:#2f4a5b;
 --mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Cascadia Mono", monospace;
 --song: "Iowan Old Style", "Palatino Linotype", Palatino, "STSong", "Songti SC", "SimSun", "宋体", Georgia, serif;
 --kai: "STKaiti", "KaiTi", "Kaiti SC", "楷体", "Songti SC", "SimSun", serif;
 --xing: "STXingkai", "华文行楷", "STKaiti", "KaiTi", "楷体", serif;
 --fang: "FangSong", "STFangsong", "仿宋", "STSong", "SimSun", serif;
}
@media (prefers-color-scheme: dark){
 :root{--paper:#14100b; --paper-deep:#1b1610; --panel:#1f1a13;
       --ink:#eadfc6; --muted:#a6967d; --rule:#3d3424; --rule-soft:#2b2419;
       --seal:#c2473a; --seal-ink:#f7efdd; --gold:#b89a63;
       --ok:#7fbf9b; --bad:#e07a6b; --accent:#8ea8ba;}
}
*{box-sizing:border-box}
html,body{margin:0}
body{background-color:var(--paper); color:var(--ink); font-family:var(--song); font-size:15px; line-height:1.7; letter-spacing:.01em;
 background-image:radial-gradient(rgba(110,88,54,.055) 1px, transparent 1.2px), radial-gradient(rgba(110,88,54,.035) 1px, transparent 1.2px);
 background-size:7px 7px, 13px 13px; background-position:0 0, 4px 5px}
a{color:var(--accent); text-underline-offset:2px}
code{font-family:var(--mono); font-size:.82em; letter-spacing:0; background:var(--paper-deep); padding:1px 4px; border-radius:2px}
.sheet{position:relative; max-width:980px; margin:0 auto; padding:52px 60px 64px}
.frame{position:relative; border:2px solid var(--gold); padding:36px 86px 30px 46px; box-shadow:inset 0 0 0 1px var(--rule)}
.corner{position:absolute; width:26px; height:26px; color:var(--gold); opacity:.9; line-height:0}
.corner.tl{top:7px; left:7px}
.corner.tr{top:7px; right:7px; transform:rotate(90deg)}
.corner.br{bottom:7px; right:7px; transform:rotate(180deg)}
.corner.bl{bottom:7px; left:7px; transform:rotate(270deg)}
.tick{position:absolute; top:44px; right:22px; width:38px; padding:12px 0; border-left:1px solid var(--rule); border-right:1px solid var(--rule);
 text-align:center; display:flex; flex-direction:column; align-items:center; gap:12px}
.tick-zh{writing-mode:vertical-rl; font-family:var(--xing); font-size:21px; letter-spacing:.3em; color:var(--ink); line-height:1.2}
.tick-en{writing-mode:vertical-rl; font-family:var(--song); font-size:7.5px; letter-spacing:.34em; text-transform:uppercase; color:var(--muted); line-height:1}
.masthead{display:flex; justify-content:space-between; align-items:baseline; gap:16px; flex-wrap:wrap; padding-bottom:14px; border-bottom:1px solid var(--rule)}
.brand{display:flex; align-items:baseline; gap:10px; flex-wrap:wrap; font-family:var(--kai)}
.brand .dot{display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--seal); transform:translateY(-2px)}
.brand b{font-size:18px; letter-spacing:.06em; font-weight:600}
.brand .br-zh{font-size:16px; letter-spacing:.1em}
.brand .br-en{font-family:var(--song); font-size:10px; letter-spacing:.18em; text-transform:uppercase; color:var(--muted)}
.meta{font-family:var(--mono); font-size:11.5px; letter-spacing:.02em; color:var(--muted)}
.hero{display:flex; gap:32px; align-items:flex-start; padding:38px 0 26px}
.hero-main{flex:1 1 auto; min-width:0}
.verdict{display:flex; gap:24px; align-items:center}
.seal{flex:0 0 auto; width:120px; height:120px; display:block; transform:rotate(-3deg)}
.seal-t{font-family:var(--xing); font-size:40px; fill:var(--seal-ink)}
.seal.open .seal-t{fill:var(--seal)}
.verdict-text{min-width:0; flex:1 1 auto}
.status{font-family:var(--song); font-size:clamp(38px,5vw,52px); line-height:1.05; letter-spacing:.14em; margin:0; font-weight:700}
.status.fail{color:var(--bad)}
.oneline{font-size:17px; line-height:1.55; margin:12px 0 0; max-width:560px}
.counts{display:grid; grid-template-columns:repeat(auto-fit, minmax(110px, 1fr)); max-width:620px; margin-top:24px;
 border-top:1px solid var(--rule); border-bottom:1px solid var(--rule)}
.count{padding:9px 14px 11px; border-left:1px solid var(--rule-soft); min-width:0}
.count:first-child{border-left:0; padding-left:2px}
.count b{display:block; font-family:var(--kai); font-size:30px; line-height:1.05; font-weight:600; font-variant-numeric:tabular-nums; letter-spacing:.01em}
.count .lab{display:block; font-family:var(--kai); font-size:12.5px; letter-spacing:.06em; margin-top:2px}
.count .en{display:block; margin-top:1px}
.en{font-family:var(--song); font-size:9.5px; letter-spacing:.16em; text-transform:uppercase; color:var(--muted)}
.ident{flex:0 0 150px; width:150px; display:flex; flex-direction:column; align-items:flex-end; gap:10px; text-align:right}
.ident-meta{display:flex; flex-direction:column; align-items:flex-end; gap:8px; min-width:0}
.print{width:132px; height:132px; padding:9px; background:var(--seal); border-radius:4px; transform:rotate(1.5deg); color:var(--seal-ink); line-height:0}
.print svg{width:114px; height:114px; display:block; border:1px solid var(--seal-ink); box-sizing:border-box}
.ident .cap{font-family:var(--kai); font-size:11.5px; letter-spacing:.1em; color:var(--muted)}
.ident .sha{font-family:var(--mono); font-size:10px; line-height:1.5; color:var(--muted); word-break:break-all; max-width:150px; letter-spacing:0}
.zh{margin:6px 0 0; padding:16px 22px 16px 24px; background:var(--panel); border:1px solid var(--rule-soft); border-left:4px solid var(--accent)}
.zh h2{font-family:var(--kai); font-size:14px; font-weight:600; letter-spacing:.1em; color:var(--muted); margin:0 0 8px}
.zh ul{list-style:none; margin:0; padding:0}
.zh li{position:relative; padding-left:16px; font-family:var(--fang); font-size:14.5px; line-height:1.85}
.zh li:before{content:""; position:absolute; left:2px; top:.78em; width:6px; height:6px; background:var(--accent); opacity:.75}
h2.sec{position:relative; display:flex; align-items:baseline; gap:12px; flex-wrap:wrap; margin:44px 0 16px; padding-bottom:10px;
 font-family:var(--kai); font-size:26px; font-weight:600; letter-spacing:.1em; line-height:1.25; border-bottom:1px solid var(--rule)}
h2.sec:after{content:""; position:absolute; left:0; bottom:-1px; width:62px; height:3px; background:var(--accent)}
h2.sec .num{font-family:var(--kai); font-size:14px; letter-spacing:.06em; color:var(--accent); border:1px solid var(--accent); padding:1px 5px; line-height:1.25; font-weight:400}
h2.sec .zh-h{font-family:var(--kai)}
h2.sec .en{font-size:11.5px; letter-spacing:.2em; font-weight:400}
.tiles{display:grid; grid-template-columns:repeat(auto-fill, minmax(210px, 1fr)); gap:0; border-top:1px solid var(--rule); border-left:1px solid var(--rule)}
.tile{position:relative; padding:14px 16px 12px; border-right:1px solid var(--rule); border-bottom:1px solid var(--rule);
 min-height:86px; background:var(--panel)}
.tile.is-bad{background:var(--panel); background:color-mix(in srgb, var(--bad) 5%, var(--panel)); box-shadow:inset 3px 0 0 var(--bad)}
.tile .row{display:flex; justify-content:space-between; align-items:baseline; gap:10px}
.tile .nm{font-family:var(--mono); font-size:13px; letter-spacing:.01em; min-width:0; overflow-wrap:anywhere}
.tile .nm em{font-style:normal; font-family:var(--kai); font-size:12px; letter-spacing:.06em; color:var(--muted); margin-left:8px}
.tile .ok{color:var(--ok); font-family:var(--song); font-size:11.5px; letter-spacing:.12em; white-space:nowrap}
.tile .bad{color:var(--bad); font-family:var(--song); font-size:11.5px; letter-spacing:.12em; white-space:nowrap}
.tile .rule{font-size:11.8px; line-height:1.55; color:var(--muted); margin:8px 0 0}
.issues{list-style:none; margin:10px 0 0; padding:0; display:grid; gap:8px}
.issues li{padding-top:8px; border-top:1px dashed var(--rule-soft); font-size:13px; line-height:1.6; overflow-wrap:anywhere}
.issues .why{display:inline-block; font-family:var(--kai); font-size:9.5px; letter-spacing:.14em; color:var(--bad); border:1px solid var(--bad); padding:0 4px; margin-right:6px; vertical-align:1px; white-space:nowrap; line-height:1.5}
.issues .msg{font-family:var(--song); color:var(--ink)}
.issues .at{display:block; margin-top:4px; font-family:var(--mono); font-size:11.5px; color:var(--muted); overflow-wrap:anywhere}
.issues .at code{background:none; padding:0; font-size:11.5px}
.tw{overflow-x:auto}
table{width:100%; border-collapse:collapse; font-size:13px; line-height:1.55}
thead th{font-family:var(--kai); font-weight:600; font-size:11.5px; letter-spacing:.06em; text-align:left; padding:8px 10px; border-bottom:3px double var(--ink)}
thead th small{display:block; font-family:var(--song); font-weight:400; font-size:9.5px; letter-spacing:.14em; color:var(--muted); margin-top:2px}
tbody td{padding:9px 10px; border-bottom:1px solid var(--rule-soft); vertical-align:top}
tbody tr:nth-child(even) td{background:var(--panel)}
tbody tr.is-bad td{background:var(--panel); background:color-mix(in srgb, var(--bad) 5%, transparent)}
tbody tr.is-bad td:first-child{box-shadow:inset 3px 0 0 var(--bad)}
td.mono, .mono{font-family:var(--mono); font-size:12px; letter-spacing:0}
td.st{text-align:center}
td code{font-size:11.5px}
.pill{display:inline-block; font-family:var(--kai); font-size:11px; padding:1px 7px; border:1px solid var(--rule); letter-spacing:.04em; color:var(--muted)}
.passes{display:flex; flex-wrap:wrap; gap:0; border-top:1px solid var(--rule); border-left:1px solid var(--rule); max-width:520px}
.pass{padding:10px 16px; border-right:1px solid var(--rule); border-bottom:1px solid var(--rule); font-family:var(--mono); font-size:12px; background:var(--panel); min-width:120px}
.pass b{display:block; font-family:var(--kai); font-size:11px; letter-spacing:.1em; color:var(--muted); margin-bottom:3px; font-weight:400}
.badge{display:inline-block; font-family:var(--kai); font-size:11.5px; letter-spacing:.04em; padding:2px 9px; border:1px solid var(--ok); color:var(--ok); margin-right:6px}
.badge.bad{border-color:var(--bad); color:var(--bad)}
.note{font-family:var(--mono); font-size:11.5px; color:var(--muted); margin-left:6px; letter-spacing:0}
.head-note{font-size:13px; margin:12px 0 0; line-height:1.9}
pre{font-family:var(--mono); font-size:12px; line-height:1.75; letter-spacing:0; background:var(--panel); border:1px solid var(--rule); border-left:3px solid var(--accent); padding:14px 18px; overflow:auto; margin:0}
.finding{border-left:4px solid var(--bad); background:var(--panel); padding:10px 16px; margin:10px 0; font-size:13.5px; line-height:1.7; overflow-wrap:anywhere}
.finding .ck{font-family:var(--mono); font-size:12px; color:var(--bad); margin-right:6px}
.finding code{background:none; padding:0}
.limits ul{list-style:none; margin:0; padding:0}
.limits li{position:relative; padding-left:18px; margin:7px 0; font-size:13.5px; line-height:1.7}
.limits li:before{content:""; position:absolute; left:2px; top:.62em; width:6px; height:6px; border:1px solid var(--muted)}
footer{margin-top:56px; border-top:1px solid var(--rule); padding-top:14px; text-align:center; font-family:var(--kai);
 font-size:11.5px; letter-spacing:.04em; color:var(--muted); line-height:1.8}
@media (max-width:760px){
 .sheet{padding:0 12px 28px}
 .frame{padding:22px 18px 20px}
 .tick{display:none}
 .hero{flex-direction:column; gap:20px; padding:26px 0 18px}
 .verdict{gap:16px}
 .seal{width:96px; height:96px}
 .status{letter-spacing:.1em}
 .oneline{max-width:none}
 .counts{max-width:none}
 .ident{flex-direction:row; align-items:center; align-self:flex-start; width:auto; text-align:left; gap:14px}
 .ident-meta{align-items:flex-start}
 .print{width:96px; height:96px; padding:7px; flex:0 0 auto}
 .print svg{width:82px; height:82px}
 .ident .sha{text-align:left; max-width:210px}
 h2.sec{font-size:22px; margin:34px 0 14px}
 .tiles{grid-template-columns:1fr}
}
@media (max-width:500px){
 .corner{display:none}
 .counts{grid-template-columns:1fr 1fr}
 .count{padding-left:12px}
 .count:nth-child(odd){border-left:0; padding-left:0}
}
@media print{
 :root{--paper:#fff; --paper-deep:#fff; --panel:#fff; --ink:#000; --muted:#444; --rule:#999; --rule-soft:#bbb;
       --accent:#000; --ok:#000; --bad:#000; --seal:#000; --seal-ink:#fff; --gold:#666}
 body{background:#fff; background-image:none; font-size:11px}
 .sheet{padding:0; max-width:none}
 .frame{border:0; padding:0; box-shadow:none}
 .corner, .tick{display:none}
 .zh{background:none}
 .tiles{grid-template-columns:repeat(2, 1fr)}
 .tile, .finding, pre, .zh, .pass, tr{page-break-inside:avoid}
 h2.sec{page-break-after:avoid}
 a{color:#000}
}
"""

CHECK_ZH = {
    "links": "链接",
    "numbers": "数字",
    "stale": "过期",
    "parity": "对齐",
    "numbering": "编号",
    "provenance": "来源",
    "typography": "排版",
    "declarations": "声明",
    "empties": "空项",
}

CN_NUM = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五"}
CHIP_ZH = {"match": "一致", "CHANGED": "已变", "missing": "缺失", "not frozen": "未冻结"}


def _e(s) -> str:
    return html.escape(str(s), quote=True)


def identicon(seed: str, size: int = 9, cell: int = 8) -> str:
    """Deterministic 9x9 mirrored grid from a hex digest (no external assets)."""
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


def _seal(text: str, ok: bool) -> str:
    """A square seal: filled for pass, an open frame for fail."""
    if ok:
        cls = "seal pass"
        frame = ("<rect x='2' y='2' width='116' height='116' rx='7' fill='var(--seal)'/>"
                 "<rect x='8.5' y='8.5' width='103' height='103' rx='3' fill='none' "
                 "stroke='var(--seal-ink)' stroke-width='2'/>")
    else:
        cls = "seal open"
        frame = ("<rect x='5' y='5' width='110' height='110' rx='6' fill='none' "
                 "stroke='var(--seal)' stroke-width='6'/>"
                 "<rect x='13' y='13' width='94' height='94' rx='2' fill='none' "
                 "stroke='var(--seal)' stroke-width='1.5'/>")
    right = text[0] if len(text) > 0 else ""
    left = text[1] if len(text) > 1 else ""
    return ("<svg class='%s' viewBox='0 0 120 120' role='img' aria-label='%s'>%s"
            "<text class='seal-t' x='60' y='52' text-anchor='middle'>%s</text>"
            "<text class='seal-t' x='60' y='98' text-anchor='middle'>%s</text></svg>"
            % (cls, _e(text + "印"), frame, _e(right), _e(left)))


def _corners() -> str:
    svg = ("<svg viewBox='0 0 26 26' width='26' height='26' fill='none' stroke='currentColor' "
           "stroke-width='1.4' aria-hidden='true'><path d='M2 25V2h23'/>"
           "<path d='M7 20V7h13'/><path d='M12 15v-3h3'/></svg>")
    return "".join("<span class='corner %s'>%s</span>" % (c, svg) for c in ("tl", "tr", "br", "bl"))


def _tick(latin: str) -> str:
    return ("<aside class='tick' aria-hidden='true'><span class='tick-zh'>审计凭证</span>"
            "<span class='tick-en'>%s</span></aside>" % _e(latin))


def _h2(num: str, zh: str, en: str) -> str:
    return ("<h2 class='sec'><span class='num'>%s</span><span class='zh-h'>%s</span>"
            "<span class='en'>%s</span></h2>" % (num, _e(zh), _e(en)))


def _tile(ck: dict, findings: list, gloss: dict) -> str:
    bad = not ck.get("ok")
    mark = ("<span class='bad'>✗ FAIL</span>" if bad else "<span class='ok'>✓ PASS</span>")
    if bad and findings:
        mark = "<span class='bad'>✗ FAIL · %d</span>" % len(findings)
    zh = gloss.get(ck["name"], "")
    name = _e(ck["name"]) + ("<em>%s</em>" % _e(zh) if zh else "")
    issues = ""
    if bad:
        if findings:
            items = "".join(
                "<li><span class='why'>问题</span><span class='msg'>%s</span>%s</li>"
                % (_e(f.get("message", "")),
                   ("<span class='at'>↳ <code>%s</code></span>" % _e(f["where"])) if f.get("where") else "")
                for f in findings)
        else:
            items = ("<li><span class='why'>问题</span><span class='msg'>"
                     "该检查未通过，未返回详情（见下方问题清单）。</span></li>")
        issues = "<ul class='issues'>" + items + "</ul>"
    return ("<div class='tile%s'><div class='row'><span class='nm'>%s</span>%s</div>"
            "<p class='rule'>%s</p>%s</div>"
            % (" is-bad" if bad else "", name, mark, _e(ck.get("rule", "")), issues))


def render_html(d: dict) -> str:
    s = d["summary"]
    ok = d["verdict"] == "pass"

    by_check: dict = {}
    for f in d["findings"]:
        by_check.setdefault(f.get("check"), []).append(f)

    tiles = "".join(_tile(ck, by_check.get(ck["name"], []), CHECK_ZH) for ck in d["checks"])

    art_rows = []
    for a in d["artifacts"]:
        chip = a["frozen"]
        cls = "" if chip == "match" else " bad"
        badcls = "" if chip == "match" else " is-bad"
        art_rows.append("<tr%s><td class='mono'>%s</td><td class='mono'><code>%s</code></td>"
                        "<td><span class='badge%s'>%s</span></td></tr>"
                        % (badcls, _e(a["path"]), _e(a["sha256"][:16]), cls, _e(CHIP_ZH.get(chip, chip))))
    passes = []
    for i in range(max(1, int(d["stability"]["passes"] or 0))):
        sec = (d["stability"]["seconds"] or [])
        t = ("%.1fs" % sec[i]) if i < len(sec) else "—"
        passes.append("<div class='pass'><b>第 %s 次</b>%s</div>"
                      % (CN_NUM.get(i + 1, str(i + 1)), _e(t)))
    if not d["stability"]["passes"]:
        passes = ["<div class='pass'><b>稳定态</b>未记录</div>"]
    ident_badge = ("<span class='badge'>三次冷启动 · 逐字节一致</span>"
                   if d["stability"]["identical"] else
                   "<span class='badge bad'>稳定态未确认</span>")
    fz = d["freeze"]
    fz_state = "frozen" if (fz["present"] and s["freeze"] == "match") else (
        "changed" if fz["present"] else "not frozen")
    fz_zh = {"frozen": "已冻结", "changed": "已变更", "not frozen": "未冻结"}.get(fz_state, fz_state)
    fz_line = ("冻结备注：%s" % _e(fz["note"])) if fz.get("note") else "冻结备注：—"

    finding_html = ""
    nums = iter(["壹", "贰", "叁", "肆", "伍", "陆", "柒"])
    n_checks = next(nums)
    n_art = next(nums)
    n_passes = next(nums)
    n_verify = next(nums)
    if d["findings"]:
        cards = "".join(
            "<div class='finding'><span class='ck'>%s</span>%s%s</div>"
            % (_e(f["check"]), _e(f["message"]),
               ("<br><code>%s</code>" % _e(f["where"])) if f.get("where") else "")
            for f in d["findings"])
        finding_html = _h2(next(nums), "问题清单", "Findings") + cards
    n_limits = next(nums)

    if ok:
        zh = ["%d 条检查全部通过：%d 条内容检查 + freshness + freeze；%d 个产物。" % (s["checks"], s["checks"] - 2, s["artifacts"]),
              "3 次冷启动产物逐字节一致；冻结记录与磁盘一致。" if s["stability_identical"] else "稳定态记录：%s。" % s["stability_identical"],
              "数字是否真的来自一次运行，由配套审计 <code>devil-babata</code> 负责（本凭证不覆盖）。"]
    else:
        zh = ["<b>%d 条检查报告了问题</b>，见下方标 ✗ 的检查框与问题清单。" % s["failed"],
              "冻结状态：%s；稳定态：%s。" % (
                  fz_zh, "逐字节一致" if s["stability_identical"] else "未确认")]
    zh_html = "<div class='zh'><h2>中文摘要</h2><ul>" + "".join("<li>%s</li>" % z for z in zh) + "</ul></div>"

    counts = "".join(
        "<div class='count'><b>%s</b><span class='lab'>%s</span><span class='en'>%s</span></div>" % (v, zh_label, en)
        for v, zh_label, en in (
            ("%d/%d" % (s["passed"], s["checks"]), "通过", "checks pass"),
            (s["artifacts"], "产物", "artifacts"),
            ("%d×" % (s["stability_passes"] if s["stability_passes"] else 0), "冷启动", "cold starts"),
            (fz_zh, "冻结", "freeze"),
        ))

    ident = ("<div class='ident'><div class='print'>%s</div>"
             "<div class='ident-meta'><div class='cap'>凭证纹 · report seal</div>"
             "<div class='sha'>report sha256<br>%s</div></div></div>"
             % (identicon(d["report_sha256"]), _e(d["report_sha256"])))
    brand = ("<div class='brand'><span class='dot'></span><b>auditpipe</b>"
             "<span class='br-zh'>论文自洽</span><span class='br-en'>paper-consistency audit</span></div>")

    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>审计凭证 · Audit Passport — %(project)s — %(verdict)s</title>
<style>%(css)s</style>
</head>
<body>
<main class="sheet">
<div class="frame">
%(corners)s%(tick)s
<header class="masthead">
  %(brand)s
  <div class="meta">luban-master %(ver)s · %(gen)s</div>
</header>

<section class="hero">
  <div class="hero-main">
    <div class="verdict">
      %(seal)s
      <div class="verdict-text">
        <p class="status%(badcls)s">%(status)s</p>
        <p class="oneline">%(oneline)s</p>
      </div>
    </div>
    <div class="counts">%(counts)s</div>
  </div>
  %(ident)s
</section>

%(zh)s

%(h_checks)s
<div class="tiles">%(tiles)s</div>

%(h_art)s
<div class="tw"><table>
<thead><tr><th>产物<small>artifact</small></th><th>sha256<small>digest</small></th><th>冻结<small>freeze</small></th></tr></thead>
<tbody>%(art)s</tbody>
</table></div>

%(h_passes)s
<div class="passes">%(passes_html)s</div>
<p class="head-note">%(ident_badge)s &nbsp; <span class="badge%(fzcls)s">冻结：%(fz_zh)s</span> &nbsp; <span class="note">%(fz_line)s</span></p>

%(h_verify)s
<pre>auditpipe check            # %(checks)d checks
auditpipe coldstart        # rebuild from sources, then check again
auditpipe stability        # 3 cold starts, byte-identical?
auditpipe freeze --verify  # deliverables vs freeze record</pre>

%(findings)s

%(h_limits)s
<div class="limits"><ul>
<li>it checks the document against itself — <b>not</b> whether the numbers came from a real run (that is the job of <a href="https://github.com/&lt;org&gt;/devil-babata">devil-babata</a>).</li>
<li><b>tamper-evident, not tamper-proof.</b></li>
<li>it never re-derives a statistic.</li>
<li>it cannot replace pre-registration.</li>
</ul></div>

<footer>Generated by %(tool)s %(ver)s on %(gen)s · config: audit.toml · report sha256 %(rsha16)s</footer>
</div>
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
            ("%d of %d checks reported findings; see the checks marked ✗ below." % (s["failed"], s["checks"]))),
        "counts": counts,
        "ident": ident,
        "brand": brand,
        "seal": _seal("校讫" if ok else "存疑", ok),
        "corners": _corners(),
        "tick": _tick("auditpipe"),
        "rsha": _e(d["report_sha256"]),
        "rsha16": _e(d["report_sha256"][:16]),
        "zh": zh_html,
        "h_checks": _h2(n_checks, "核查", "Checks"),
        "h_art": _h2(n_art, "产物指纹", "Artifacts → digests"),
        "h_passes": _h2(n_passes, "三次冷启动", "Three cold starts"),
        "h_verify": _h2(n_verify, "自行复核", "Verify it yourself"),
        "h_limits": _h2(n_limits, "此证不足", "What this does not establish"),
        "tiles": tiles,
        "art": "".join(art_rows),
        "passes_html": "".join(passes),
        "ident_badge": ident_badge,
        "fzcls": "" if fz_state == "frozen" else " bad",
        "fz_zh": fz_zh,
        "fz_line": fz_line,
        "findings": finding_html,
        "gen": _e(d["generated"]),
        "checks": s["checks"],
    }

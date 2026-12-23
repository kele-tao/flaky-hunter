"""Self-contained HTML report: one file, no network, inline SVG sparklines.

Styles, sparklines, the evidence panel behind each row and the small script that
sorts, filters and expands rows all live in the single document. No CDN request,
no build step and no framework: it opens offline from an artifact zip.
"""

from __future__ import annotations

import html
import json

from .analysis import Analysis
from .formatting import (
    human_count,
    human_duration,
    human_duration_or_na,
    pct,
    svg_sparkline,
)
from .model import FAILED_OUTCOMES
from .stats import TestStats

CSS = """
:root{--bg:#070a11;--bg2:#0b101a;--panel:#101725;--panel2:#0c121d;--line:#1c2637;--line2:#26344c;
--text:#e3e9f4;--muted:#8b9cb5;--dim:#5d6d85;--track:#1b2537;--msg:#cbd5e1;
--green:#34d399;--red:#f87171;--amber:#fbbf24;--blue:#60a5fa;--violet:#a78bfa;--cyan:#22d3ee;
--bar:linear-gradient(90deg,#fbbf24,#f87171);--on:rgba(251,191,36,.12);--on-line:rgba(251,191,36,.45);
--shadow:0 18px 48px -32px rgba(0,0,0,.9);--radius:14px;
--mono:ui-monospace,SFMono-Regular,"Cascadia Mono",Consolas,monospace}
:root[data-theme="light"]{--bg:#f3f6fb;--bg2:#eaeff7;--panel:#ffffff;--panel2:#f5f8fc;--line:#e1e8f2;
--line2:#cfd9e8;--text:#0e1729;--muted:#5c6c85;--dim:#8896ab;--track:#e2e9f3;--msg:#334155;
--green:#047857;--red:#dc2626;--amber:#b45309;--blue:#2563eb;--violet:#6d28d9;--cyan:#0e7490;
--bar:linear-gradient(90deg,#f59e0b,#ef4444);--on:rgba(245,158,11,.12);--on-line:rgba(245,158,11,.5);
--shadow:0 18px 40px -32px rgba(15,23,42,.55)}
*{box-sizing:border-box}
[hidden]{display:none !important}
body{margin:0;color:var(--text);background:
radial-gradient(1100px 460px at 10% -10%,rgba(251,191,36,.08),transparent 62%),
radial-gradient(900px 420px at 92% -14%,rgba(96,165,250,.07),transparent 62%),var(--bg);
font:14px/1.55 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
-webkit-font-smoothing:antialiased;min-height:100vh}
.wrap{max-width:1260px;margin:0 auto;padding:32px 24px 64px}
.top{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:10px}
.mark{display:inline-flex;align-items:center;justify-content:center;width:30px;height:30px;
border-radius:9px;background:var(--bar);color:#1b1200;font-size:14px;font-weight:800;line-height:1}
h1{font-size:25px;margin:0;letter-spacing:-.4px}
.ghost{margin-left:auto;background:var(--panel);color:var(--muted);border:1px solid var(--line);
border-radius:999px;padding:6px 13px;font:inherit;font-size:12px;cursor:pointer}
.ghost:hover{color:var(--text);border-color:var(--line2)}
.sub{flex-basis:100%;color:var(--muted);font-size:13px;margin-top:2px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;
margin:22px 0}
.card{position:relative;background:linear-gradient(180deg,var(--panel),var(--panel2));
border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px;box-shadow:var(--shadow);
overflow:hidden}
.card::after{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--line2);
opacity:.7}
.card.warn::after{background:var(--amber)}
.card.bad::after{background:var(--red)}
.card.good::after{background:var(--green)}
.card .k{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.09em}
.card .v{font-size:24px;font-weight:650;margin-top:4px;font-variant-numeric:tabular-nums}
.card.warn .v{color:var(--amber)}.card.bad .v{color:var(--red)}.card.good .v{color:var(--green)}
h2{display:flex;align-items:center;gap:9px;font-size:15px;letter-spacing:.02em;
text-transform:uppercase;color:var(--muted);margin:34px 0 10px;font-weight:600}
h2::before{content:"";width:3px;height:14px;border-radius:2px;background:var(--bar)}
.toolbar{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:0 0 12px}
.search{flex:1 1 260px;min-width:200px;background:var(--panel);border:1px solid var(--line);
border-radius:10px;color:var(--text);padding:9px 12px;font:inherit;outline:none}
.search::placeholder{color:var(--dim)}
.search:focus{border-color:var(--blue);box-shadow:0 0 0 3px rgba(96,165,250,.18)}
.chips{display:flex;gap:6px;flex-wrap:wrap}
.chip{border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:5px 11px;
font:inherit;font-size:12px;color:var(--muted);cursor:pointer}
.chip b{color:var(--text);font-variant-numeric:tabular-nums}
button.chip:hover{border-color:var(--line2);color:var(--text)}
.chip.on{background:var(--on);border-color:var(--on-line);color:var(--amber)}
.chip.on b{color:var(--amber)}
.chip.static{cursor:default}
.tablewrap{overflow-x:auto;border:1px solid var(--line);border-radius:var(--radius);
background:var(--panel);box-shadow:var(--shadow)}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th{text-align:left;font-size:11px;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);
padding:10px 10px;background:var(--panel2);border-bottom:1px solid var(--line);white-space:nowrap;
position:sticky;top:0;z-index:2}
th[data-key]{cursor:pointer;user-select:none}
th[data-key]:hover{color:var(--text)}
th[data-key]::after{content:" \\2195";opacity:.35}
th.sorted{color:var(--text)}
th.sorted::after{opacity:1;color:var(--amber)}
th.sorted[data-dir="asc"]::after{content:" \\2191"}
th.sorted[data-dir="desc"]::after{content:" \\2193"}
td{padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:middle}
tr.row{cursor:pointer}
tr.row:hover td{background:var(--panel2)}
tr.row:focus-visible{outline:2px solid var(--blue);outline-offset:-2px}
tr.row.open td{background:var(--panel2)}
tbody.grp:last-child tr.row td{border-bottom:1px solid var(--line)}
td.num,th.num{text-align:right}
.id{font-family:var(--mono);font-size:12px;color:var(--msg)}
.caret{display:inline-block;width:14px;color:var(--dim);font-size:10px;transition:transform .12s}
tr.row.open .caret{transform:rotate(90deg);color:var(--amber)}
.badge{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:600;
letter-spacing:.03em;border:1px solid transparent;white-space:nowrap}
.b-flaky{color:#111;background:var(--amber)}
.b-broken,.b-regressed{color:#fecaca;background:#7f1d1d;border-color:#b91c1c}
.b-fixed{color:#052e16;background:var(--green)}
.b-stable{color:#bbf7d0;background:#14532d}
.b-single-failure,.b-unstable{color:#fde68a;background:#422006;border-color:#a16207}
.b-skipped,.b-no-data{color:#cbd5e1;background:#1e293b}
.spark{display:block}
td.score{white-space:nowrap;min-width:78px}
.bar{height:5px;background:var(--track);border-radius:4px;overflow:hidden;width:64px;
margin:3px 0 0 auto}
.bar>span{display:block;height:100%;background:var(--bar)}
.mono{font-family:var(--mono);font-size:12px}
.sig{color:var(--red)}
pre{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px;
overflow:auto;font:12.5px/1.6 var(--mono);color:var(--msg)}
.note{color:var(--muted);font-size:12.5px;margin:8px 0 0}
tr.detail td{background:var(--panel2);padding:2px 12px 14px;border-bottom:1px solid var(--line)}
.ev{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:6px 24px}
.ev h4{margin:12px 0 8px;font-size:11px;letter-spacing:.09em;text-transform:uppercase;
color:var(--muted);font-weight:600}
.kv{display:grid;grid-template-columns:auto 1fr;gap:5px 16px;margin:0;font-size:12.5px}
.kv dt{color:var(--cyan);font-family:var(--mono);white-space:nowrap}
.kv dd{margin:0;color:var(--text)}
.meter{display:inline-block;vertical-align:middle;width:110px;height:5px;border-radius:4px;
background:var(--track);overflow:hidden;margin-left:6px}
.meter>span{display:block;height:100%;background:var(--bar)}
ul.msgs{list-style:none;margin:0;padding:0;font:12px/1.55 var(--mono);color:var(--msg)}
ul.msgs li{padding:5px 0;border-bottom:1px dashed var(--line);word-break:break-word}
ul.msgs li:last-child{border-bottom:none}
ul.msgs code{color:var(--amber);margin-right:8px}
ul.peers{list-style:none;margin:0;padding:0;font-size:12.5px}
ul.peers li{padding:4px 0;font-family:var(--mono);color:var(--msg)}
ul.peers b{color:var(--amber);margin-right:8px}
a{color:var(--blue)}
footer{margin-top:44px;color:var(--muted);font-size:12px;border-top:1px solid var(--line);
padding-top:14px}
@media (max-width:860px){.ev{grid-template-columns:1fr}.wrap{padding:24px 16px 48px}}
@media print{.ghost,.toolbar{display:none}body{background:#fff}}
"""

JS = """
(function(){
  var doc=document, root=doc.documentElement;
  var themeBtn=doc.getElementById('theme');
  function applyTheme(name){
    root.setAttribute('data-theme',name);
    if(themeBtn){themeBtn.textContent=name==='light' ? '\\u263e dark' : '\\u25d0 light';}
  }
  applyTheme(root.getAttribute('data-theme')||'dark');
  if(themeBtn){themeBtn.addEventListener('click',function(){
    var next=root.getAttribute('data-theme')==='light' ? 'dark' : 'light';
    applyTheme(next);
    try{localStorage.setItem('flaky-hunter-theme',next);}catch(err){}
  });}
  var board=doc.getElementById('board');
  if(!board){return;}
  var groups=Array.prototype.slice.call(board.tBodies);
  var numeric={rank:1,score:1,fail:1,pfail:1,p2f:1,impact:1,avg:1};
  var state={key:'rank',dir:1};
  function val(node,key){
    var raw=node.getAttribute('data-'+key)||'';
    return numeric[key] ? (parseFloat(raw)||0) : raw;
  }
  function sortBy(key){
    state.dir=state.key===key ? -state.dir : (numeric[key] ? -1 : 1);
    state.key=key;
    groups.sort(function(a,b){
      var x=val(a,key), y=val(b,key);
      if(x<y){return -state.dir;}
      if(x>y){return state.dir;}
      return 0;
    });
    groups.forEach(function(g){board.appendChild(g);});
    Array.prototype.forEach.call(board.querySelectorAll('th[data-key]'),function(th){
      var on=th.getAttribute('data-key')===key;
      th.classList.toggle('sorted',on);
      th.setAttribute('data-dir',on ? (state.dir>0 ? 'asc' : 'desc') : '');
    });
  }
  function toggle(row){
    var detail=row.nextElementSibling;
    if(!detail || detail.className!=='detail'){return;}
    var open=detail.hidden;
    detail.hidden=!open;
    row.classList.toggle('open',open);
    row.setAttribute('aria-expanded',open ? 'true' : 'false');
  }
  function closest(node,selector){
    while(node && node.nodeType===1){
      if(node.matches && node.matches(selector)){return node;}
      node=node.parentElement;
    }
    return null;
  }
  board.addEventListener('click',function(event){
    var th=closest(event.target,'th[data-key]');
    if(th){sortBy(th.getAttribute('data-key'));return;}
    var row=closest(event.target,'tr.row');
    if(row){toggle(row);}
  });
  board.addEventListener('keydown',function(event){
    if(event.key!=='Enter' && event.key!==' '){return;}
    var row=closest(event.target,'tr.row');
    if(row){event.preventDefault();toggle(row);}
  });
  var input=doc.getElementById('q'), empty=doc.getElementById('empty');
  var chips=doc.querySelectorAll('#filters .chip[data-filter]');
  var active='all';
  function apply(){
    var needle=(input && input.value ? input.value : '').trim().toLowerCase();
    var shown=0;
    groups.forEach(function(g){
      var ok=(active==='all' || g.getAttribute('data-verdict')===active) &&
        (!needle || (g.getAttribute('data-name')||'').indexOf(needle)>=0);
      g.hidden=!ok;
      if(ok){shown+=1;return;}
      var detail=g.querySelector('tr.detail'), row=g.querySelector('tr.row');
      if(detail){detail.hidden=true;}
      if(row){row.classList.remove('open');row.setAttribute('aria-expanded','false');}
    });
    if(empty){empty.hidden=shown>0;}
  }
  if(input){input.addEventListener('input',apply);}
  Array.prototype.forEach.call(chips,function(btn){
    btn.addEventListener('click',function(){
      active=btn.getAttribute('data-filter');
      Array.prototype.forEach.call(chips,function(other){
        other.classList.toggle('on',other===btn);
      });
      apply();
    });
  });
})();
"""


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _script_json(payload: dict) -> str:
    """JSON that is safe to inline inside a <script> element.

    HTML-escaping the quotes would produce ``&quot;`` and a syntax error, so the
    characters that can end the element early are escaped as JSON unicode
    escapes instead.
    """
    text = json.dumps(payload)
    return text.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def _badge(verdict: str) -> str:
    cls = "b-" + verdict.replace(" ", "-")
    return f'<span class="badge {cls}">{_esc(verdict)}</span>'


def _duration_cell(seconds: float) -> str:
    return f'<td class="mono">{_esc(human_duration_or_na(seconds))}</td>'


def _score_bar(score: float) -> str:
    width = min(max(score, 0.0), 1.0) * 100
    return (
        f'<div class="bar" title="score {score:.3f}"><span style="width:{width:.0f}%"></span></div>'
    )


def _summary_cards(analysis: Analysis) -> str:
    flaky = analysis.flaky
    wasted = sum(item.total_duration * item.failure_rate for item in flaky)
    cards = [
        ("runs", human_count(len(analysis.runs)), "", ""),
        ("test results", human_count(analysis.cases), "", ""),
        ("distinct tests", human_count(len(analysis.stats)), "", ""),
        ("flaky tests", str(len(flaky)), "warn" if flaky else "good", ""),
        ("failing observations", human_count(sum(i.failures for i in analysis.stats)), "bad", ""),
        (
            "wasted CI time",
            human_duration(wasted),
            "warn" if wasted else "",
            "average duration x failure rate, summed over the flaky tests",
        ),
    ]
    out = ['<section class="cards">']
    for label, value, kind, hint in cards:
        title = f' title="{_esc(hint)}"' if hint else ""
        out.append(
            f'<div class="card {kind}"{title}><div class="k">{_esc(label)}</div>'
            f'<div class="v">{_esc(value)}</div></div>'
        )
    out.append("</section>")
    if analysis.warnings:
        out.append(
            '<p class="note">' + _esc("warnings: " + "; ".join(analysis.warnings[:3])) + "</p>"
        )
    return "".join(out)


def _failure_messages(item: TestStats, limit: int = 3) -> list[tuple[str, str]]:
    """Most recent failure messages, paired with the run id they came from."""
    paired = zip(item.history, item.messages, item.run_ids, strict=False)
    fails = [
        (run_id, message)
        for outcome, message, run_id in paired
        if outcome in FAILED_OUTCOMES and message
    ]
    return list(reversed(fails[-limit:]))


def _peers(analysis: Analysis, item: TestStats) -> list[tuple[str, float, list[str]]]:
    peers: list[tuple[str, float, list[str]]] = []
    for pair in analysis.correlations.pairs:
        if pair.left == item.test_id:
            peers.append((pair.right, pair.jaccard, list(pair.shared_runs)))
        elif pair.right == item.test_id:
            peers.append((pair.left, pair.jaccard, list(pair.shared_runs)))
    return peers


def _evidence(analysis: Analysis, item: TestStats) -> str:
    """The arithmetic and the failure text behind one row, shown when expanded."""
    decided = item.passes + item.failures
    shrink = min(1.0, item.runs / analysis.min_runs) if analysis.min_runs else 1.0
    meter = (
        f'<span class="meter" title="wilson lower bound {item.failure_lower:.3f}">'
        f'<span style="width:{min(max(item.failure_lower, 0.0), 1.0) * 100:.0f}%"></span></span>'
    )
    facts = [
        ("failure rate", _esc(f"{pct(item.failure_rate, 1)} ({item.failures}/{decided} decided)")),
        ("wilson 95% bound", _esc(f"{item.failure_lower:.3f}") + meter),
        ("P(pass to fail)", _esc(f"{item.chain.pass_to_fail:.3f}")),
        ("P(fail to pass)", _esc(f"{item.chain.fail_to_pass:.3f}")),
        (
            "flip ratio",
            _esc(
                f"{item.chain.flip_ratio:.3f} ({item.chain.flips} flips / {item.chain.pairs} "
                "transitions)"
            ),
        ),
        (
            "score",
            _esc(
                f"{item.score:.3f} = sqrt({item.failure_lower:.3f} x "
                f"{item.chain.flip_ratio:.3f}) x {shrink:.2f}"
            ),
        ),
        ("avg duration", _esc(human_duration_or_na(item.avg_duration))),
        ("impact", _esc(f"{item.impact:.3f} = score x duration x failures")),
    ]
    left = ['<div><h4>evidence</h4><dl class="kv">']
    for label, value in facts:
        left.append(f"<dt>{label}</dt><dd>{value}</dd>")
    left.append("</dl>")
    if item.low_confidence:
        left.append(
            '<p class="note">'
            + _esc(f"only {item.runs} runs observed; below 10 runs the error bars stay wide.")
            + "</p>"
        )
    left.append("</div>")

    right = ["<div>"]
    messages = _failure_messages(item)
    if messages:
        right.append('<h4>recent failures</h4><ul class="msgs">')
        for run_id, message in messages:
            right.append(f"<li><code>{_esc(run_id)}</code>{_esc(message[:220])}</li>")
        right.append("</ul>")
    peers = _peers(analysis, item)
    if peers:
        right.append('<h4>correlated failures</h4><ul class="peers">')
        for other, jaccard, shared in peers[:4]:
            right.append(
                f"<li><b>{jaccard:.2f}</b>{_esc(other)}"
                f'<span class="note"> shared runs: {_esc(", ".join(shared[:5]))}</span></li>'
            )
        right.append("</ul>")
    right.append("</div>")
    return '<div class="ev">' + "".join(left) + "".join(right) + "</div>"


def _filter_chips(rows: list[TestStats]) -> str:
    counts: dict[str, int] = {}
    for item in rows:
        counts[item.verdict] = counts.get(item.verdict, 0) + 1
    chips = [
        f'<button class="chip on" type="button" data-filter="all">all <b>{len(rows)}</b></button>'
    ]
    for name in sorted(counts):
        chips.append(
            f'<button class="chip" type="button" data-filter="{_esc(name)}">'
            f"{_esc(name)} <b>{counts[name]}</b></button>"
        )
    return (
        '<div class="toolbar">'
        '<input id="q" class="search" type="search" autocomplete="off" '
        'placeholder="Filter tests by name or path" aria-label="Filter tests by name">'
        '<div class="chips" id="filters" role="group" aria-label="Filter by verdict">'
        + "".join(chips)
        + "</div></div>"
    )


def _leaderboard(analysis: Analysis, limit: int) -> str:
    failing = [s for s in analysis.stats if s.failures]
    rows = failing[:limit]
    if not rows:
        return '<p class="note">No failing runs were observed in this results set.</p>'
    out = [_filter_chips(rows)]
    out.append('<div class="tablewrap"><table id="board"><thead><tr>')
    heads = [
        ("rank", "num", "#", ' title="rank by impact"'),
        ("test", "", "test", ""),
        ("verdict", "", "verdict", ""),
        ("", "", "history", ""),
        ("score", "num", "score", ""),
        ("fail", "num", "fail", ""),
        ("pfail", "num", "P(fail)", ""),
        ("p2f", "num", "P-&gt;F", ""),
        ("impact", "num", "impact", ""),
        ("avg", "num", "avg", ""),
    ]
    for key, cls, label, extra in heads:
        klass = f' class="{cls}"' if cls else ""
        sortable = f' data-key="{key}"' if key else ""
        out.append(f"<th{klass}{sortable}{extra}>{label}</th>")
    out.append("</tr></thead>")
    for rank, item in enumerate(rows, 1):
        runs_seen = max(len(item.history), 1)
        spark_width = min(26 * runs_seen, 232)
        labels = [
            f"{run_id} - {outcome}"
            for run_id, outcome in zip(item.run_ids, item.history, strict=False)
        ]
        spark = svg_sparkline(
            item.history,
            width=spark_width,
            gap=1 if runs_seen > 24 else 2,
            labels=labels,
        )
        out.append(
            f'<tbody class="grp" data-rank="{rank}" data-test="{_esc(item.test_id)}" '
            f'data-name="{_esc(item.test_id.lower())}" data-verdict="{_esc(item.verdict)}" '
            f'data-score="{item.score:.4f}" data-fail="{item.failures}" '
            f'data-pfail="{item.failure_rate:.4f}" data-p2f="{item.chain.pass_to_fail:.4f}" '
            f'data-impact="{item.impact:.4f}" data-avg="{item.avg_duration:.4f}">'
            '<tr class="row" tabindex="0" aria-expanded="false">'
            f'<td class="num mono">{rank}</td>'
            f'<td class="id"><span class="caret" aria-hidden="true">&#9656;</span>'
            f"{_esc(item.test_id)}</td>"
            f"<td>{_badge(item.verdict)}</td>"
            f"<td>{spark}</td>"
            f'<td class="num mono score">{item.score:.2f}{_score_bar(item.score)}</td>'
            f'<td class="num mono">{item.failures}/{item.runs}</td>'
            f'<td class="num mono">{pct(item.failure_rate, 0)}</td>'
            f'<td class="num mono">{item.chain.pass_to_fail:.2f}</td>'
            f'<td class="num mono">{item.impact:.3f}</td>'
            f"{_duration_cell(item.avg_duration)}"
            "</tr>"
            f'<tr class="detail" hidden><td colspan="10">{_evidence(analysis, item)}</td></tr>'
            "</tbody>"
        )
    out.append("</table></div>")
    out.append('<p id="empty" class="note" hidden>No test matches this filter.</p>')
    if len(failing) > limit:
        out.append(
            f'<p class="note">Showing the top {limit} of {len(failing)} tests that failed at '
            "least once. Click a row for its evidence; click a column header to sort.</p>"
        )
    else:
        out.append(
            '<p class="note">Click a row for its evidence; click a column header to sort.</p>'
        )
    return "".join(out)


def _signatures(analysis: Analysis) -> str:
    clusters = analysis.correlations.clusters
    if not clusters:
        return '<p class="note">Every failing test reported a distinct error signature.</p>'
    out = [
        '<div class="tablewrap"><table><thead><tr><th class="num">tests</th>'
        '<th class="num">failures</th><th>signature</th><th>example</th>'
        "</tr></thead><tbody>"
    ]
    for cluster in clusters[:10]:
        out.append(
            "<tr>"
            f'<td class="num mono">{cluster.size}</td>'
            f'<td class="num mono">{cluster.failures}</td>'
            f'<td class="mono sig">{_esc(cluster.signature[:110])}</td>'
            f'<td class="mono">{_esc(", ".join(cluster.tests[:3]))}</td>'
            "</tr>"
        )
    out.append("</tbody></table></div>")
    return "".join(out)


def _correlated(analysis: Analysis) -> str:
    pairs = analysis.correlations.pairs
    if not pairs:
        return (
            '<p class="note">No pair of tests failed in the same runs often enough '
            "to suggest a shared fixture.</p>"
        )
    out = [
        '<div class="tablewrap"><table><thead><tr><th class="num">jaccard</th><th>test A</th>'
        "<th>test B</th><th>shared runs</th></tr></thead><tbody>"
    ]
    for pair in pairs[:10]:
        out.append(
            "<tr>"
            f'<td class="num mono">{pair.jaccard:.2f}</td>'
            f'<td class="id">{_esc(pair.left)}</td>'
            f'<td class="id">{_esc(pair.right)}</td>'
            f'<td class="mono">{_esc(", ".join(pair.shared_runs[:6]))}</td>'
            "</tr>"
        )
    out.append("</tbody></table></div>")
    return "".join(out)


def _baseline(analysis: Analysis) -> str:
    diff = analysis.baseline_diff
    if not diff:
        return ""
    chips = [
        f'<span class="chip static">newly flaky <b>{len(diff["newly_flaky"])}</b></span>',
        f'<span class="chip static">worsened <b>{len(diff["worsened"])}</b></span>',
        f'<span class="chip static">fixed <b>{len(diff["fixed"])}</b></span>',
        f'<span class="chip static">new tests <b>{len(diff["new_tests"])}</b></span>',
        f'<span class="chip static">removed <b>{len(diff["removed"])}</b></span>',
    ]
    rows = []
    for label, key in (
        ("newly flaky", "newly_flaky"),
        ("worsened", "worsened"),
        ("fixed", "fixed"),
    ):
        for test_id in diff[key]:
            rows.append(f'<tr><td>{_esc(label)}</td><td class="id">{_esc(test_id)}</td></tr>')
    body = ""
    if rows:
        body = (
            '<div class="tablewrap"><table><thead><tr><th>change</th><th>test</th></tr></thead>'
            "<tbody>" + "".join(rows) + "</tbody></table></div>"
        )
    return '<div class="chips">' + "".join(chips) + "</div>" + body


def _quarantine(analysis: Analysis) -> str:
    flaky = analysis.flaky
    if not flaky:
        return '<p class="note">No test clears the flakiness threshold. Nothing to quarantine.</p>'
    lines = [
        "[pytest]",
        "markers =",
        "    quarantine: flaky test excluded from CI until fixed",
        "",
        'addopts = -m "not quarantine"',
    ]
    snippet = "\n".join(lines)
    marks = "\n".join("# score " + f"{item.score:.2f}" + "  " + item.test_id for item in flaky[:10])
    return (
        "<pre>" + _esc(snippet) + "</pre>"
        '<p class="note">Annotate these tests with @pytest.mark.quarantine:</p>'
        "<pre>" + _esc(marks) + "</pre>"
    )


def _verdict_chips(analysis: Analysis) -> str:
    chips = [
        f'<span class="chip static">{_esc(name)} <b>{count}</b></span>'
        for name, count in analysis.verdict_counts().items()
    ]
    return (
        '<div class="chips">'
        + "".join(chips)
        + "</div>"
        + f'<p class="note">across all {len(analysis.stats)} tracked tests</p>'
    )


def render_html(analysis: Analysis, *, limit: int = 25, title: str = "flaky-hunter report") -> str:
    """Render the entire report as one standalone HTML document."""
    generated_from = _esc(
        f"{len(analysis.runs)} runs / {analysis.files} files / "
        f"{human_count(analysis.cases)} results"
    )
    window = ""
    if analysis.first_ts:
        window = _esc(f"window {analysis.first_ts} .. {analysis.last_ts}")
    payload = {
        "runs": len(analysis.runs),
        "tests": len(analysis.stats),
        "flaky": len(analysis.flaky),
        "threshold": analysis.threshold,
    }
    head_script = (
        "<script>(function(){var t='dark';try{t=localStorage.getItem('flaky-hunter-theme')||'';}"
        "catch(e){}if(!t){try{t=window.matchMedia&&window.matchMedia("
        "'(prefers-color-scheme: light)').matches?'light':'dark';}catch(e){t='dark';}}"
        "if(t!=='light'){t='dark';}document.documentElement.setAttribute('data-theme',t);})();"
        "</script>"
    )
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>" + _esc(title) + "</title><style>" + CSS + "</style>" + head_script + "</head>"
        "<body><div class='wrap'>"
        "<header class='top'><div class='brand'>"
        "<span class='mark' aria-hidden='true'>&#9670;</span>"
        "<h1>" + _esc(title) + "</h1></div>"
        "<button id='theme' class='ghost' type='button' aria-label='Toggle colour theme'>"
        "&#9680; light</button>"
        "<div class='sub'>"
        + generated_from
        + (" - " + window if window else "")
        + "</div></header>"
        + _summary_cards(analysis)
        + "<h2>Leaderboard</h2>"
        + _leaderboard(analysis, limit)
        + "<h2>Failure signatures</h2>"
        + _signatures(analysis)
        + "<h2>Correlated failures</h2>"
        + _correlated(analysis)
        + ("<h2>Baseline diff</h2>" + _baseline(analysis) if analysis.baseline_diff else "")
        + "<h2>Verdicts</h2>"
        + _verdict_chips(analysis)
        + "<h2>Suggested quarantine</h2>"
        + _quarantine(analysis)
        + "<footer>Generated by flaky-hunter from real CI result files. "
        "Scores combine a 95% Wilson lower bound on the failure rate with the "
        "empirical Markov flip rate, shrunk on small samples. "
        "This page is static: no network requests, no external assets.</footer>"
        "<script>window.__FLAKY_HUNTER__=" + _script_json(payload) + ";</script>"
        "<script>" + JS + "</script>"
        "</div></body></html>\n"
    )

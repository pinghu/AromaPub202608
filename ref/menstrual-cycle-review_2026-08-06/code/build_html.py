"""
================================================================================
build_html.py  --  Render the review as ONE self-contained, interactive HTML file.

Why this design
    * FULLY OFFLINE: Chart.js is inlined from ./chart.umd.min.js and the dataset is
      embedded as JSON -- the file works with no network and no sibling assets.
    * PROGRESSIVE ENHANCEMENT: all prose/tables are generated server-side (here in
      Python) so the review is fully readable even with JavaScript disabled or when
      printed; JS only *adds* interactivity (scrollspy nav, live search, theme
      toggle, and the six interactive charts).
    * SINGLE SOURCE OF TRUTH: every fact comes from data.py, so the HTML and the
      Word document can never disagree.

Interactive features
    sticky sidebar + scrollspy | live text search with highlight & result count |
    light/dark theme toggle (persisted) | interactive Chart.js charts with shaded
    cycle phases | clickable [n] citation superscripts | back-to-top | print button.

Run:  python build_html.py   ->   ../output/index.html
================================================================================
"""

import os
import re
import json
import html

import data

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "..", "output")
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, "index.html")
CHARTJS_PATH = os.path.join(HERE, "chart.umd.min.js")

REF_INDEX = {r[0]: i + 1 for i, r in enumerate(data.REFERENCES)}
REF_URL = {r[0]: r[2] for r in data.REFERENCES}
TAG_RE = re.compile(r"\[(R\d+)\]")


# ---------------------------------------------------------------------------
# Small HTML helpers
# ---------------------------------------------------------------------------
def esc(text):
    """HTML-escape plain text."""
    return html.escape(str(text), quote=True)


def cite(text):
    """Escape text and convert [Rn] tags into clickable citation superscripts."""
    out, pos = [], 0
    for m in TAG_RE.finditer(text):
        out.append(esc(text[pos:m.start()]))
        rid = m.group(1)
        num = REF_INDEX.get(rid)
        if num:
            out.append(
                f'<sup class="cite"><a href="#ref-{rid}" '
                f'title="{esc(REF_URL.get(rid, ""))}">[{num}]</a></sup>'
            )
        pos = m.end()
    out.append(esc(text[pos:]))
    return "".join(out)


def card(title, text, tag=None):
    """A titled content card (the main building block for finding-lists)."""
    tag_html = f'<span class="pill">{esc(tag)}</span>' if tag else ""
    return (f'<article class="card">'
            f'<h3>{esc(title)}{tag_html}</h3><p>{cite(text)}</p></article>')


def table(headers, rows):
    """A responsive table; cell text may contain [Rn] citation tags."""
    thead = "".join(f"<th>{esc(h)}</th>" for h in headers)
    trows = []
    for row in rows:
        tds = "".join(f"<td>{cite(str(c))}</td>" for c in row)
        trows.append(f"<tr>{tds}</tr>")
    return (f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead>'
            f'<tbody>{"".join(trows)}</tbody></table></div>')


def section(sid, number, title, inner, subtitle=None):
    sub = f'<p class="section-sub">{cite(subtitle)}</p>' if subtitle else ""
    return (f'<section id="{sid}" class="section">'
            f'<h2><span class="secnum">{number}</span>{esc(title)}</h2>{sub}{inner}</section>')


# ---------------------------------------------------------------------------
# Build the navigation + body from the dataset
# ---------------------------------------------------------------------------
# (id, nav-label, section-number, heading)
SECTIONS = [
    ("overview", "Overview", "1", "Overview &amp; the cycle as a vital sign"),
    ("physiology", "Physiology", "2", "Physiology of the menstrual cycle"),
    ("body", "Body &amp; health", "3", "Whole-body &amp; health changes"),
    ("vmb", "Vaginal microbiome", "4", "The vaginal microbiome (CSTs)"),
    ("vmb-cycle", "Microbiome across cycle", "5", "How the microbiome changes across the cycle"),
    ("gut", "Gut &amp; estrobolome", "6", "The gut microbiome &amp; estrobolome"),
    ("products", "Care &amp; products", "7", "Menstrual care &amp; products"),
    ("safety", "Product safety", "8", "Product &amp; care safety"),
    ("equity", "Equity &amp; sustainability", "9", "Equity, access &amp; sustainability"),
    ("care-tips", "Care points", "10", "Practical care points"),
    ("publications", "Key publications", "11", "Landmark publications"),
    ("gaps", "Research gaps", "12", "Research gaps &amp; future directions"),
    ("references", "References", "13", "References"),
]


def build_nav():
    items = "".join(
        f'<li><a href="#{sid}" data-target="{sid}">'
        f'<span class="nav-num">{num}</span>{label}</a></li>'
        for sid, label, num, _ in SECTIONS
    )
    return f"<ul>{items}</ul>"


def chart_block(canvas_id, note):
    return (f'<div class="chart-box"><canvas id="{canvas_id}" '
            f'height="150" role="img"></canvas>'
            f'<p class="chart-note">{cite(note)}</p></div>')


def build_body():
    parts = []

    # -- 1. Overview --
    rows = [[p, n, x] for p, n, x in data.CYCLE_PARAMETERS]
    inner = (
        f'<p class="lead">{cite(data.META["scope"])}</p>'
        f'<p>Contemporary guidance treats the cycle as a <strong>fifth vital sign</strong>: '
        f'frequency, regularity, duration and volume all carry health information, and clear '
        f'deviations deserve evaluation. {cite("[R33][R34]")}</p>'
        + table(["Parameter", "Normal range", "Notes"], rows)
        + f'<p class="muted">{cite(data.CYCLE_PARAMETERS_NOTE)}</p>'
    )
    parts.append(section("overview", "1", "Overview & the cycle as a vital sign", inner,
                         subtitle=data.META["how_to_read"]))

    # -- 2. Physiology: phase cards + hormone/BBT charts --
    phase_cards = '<div class="grid">' + "".join(
        f'<article class="card phase"><h3>{esc(p["name"])}'
        f'<span class="pill">{esc(p["days"])}</span></h3>'
        f'<p><strong>Ovarian:</strong> {esc(p["ovarian"])}<br>'
        f'<strong>Uterine:</strong> {esc(p["uterine"])}<br>'
        f'<strong>Hormones:</strong> {esc(p["hormones"])}</p>'
        f'<p>{cite(p["hallmarks"])}</p>'
        f'<p class="muted">Body: {cite(p["body"])}</p></article>'
        for p in data.PHASES
    ) + '</div>'
    inner = (
        '<p class="lead">The hypothalamic-pituitary-ovarian (HPO) axis couples an ovarian '
        'cycle to a uterine cycle. Pulsatile GnRH drives FSH and LH; ovarian estradiol and '
        'progesterone feed back to shape each step. ' + cite("[R32][R35]") + '</p>'
        + phase_cards
        + chart_block("hormonesChart", data.HORMONE_CURVES_NOTE)
        + chart_block("bbtChart", data.BBT_NOTE)
    )
    parts.append(section("physiology", "2", "Physiology of the menstrual cycle", inner))

    # -- 3. Whole-body changes --
    inner = '<div class="grid">' + "".join(
        card(s, t) for s, t in data.BODY_SYSTEMS
    ) + '</div>'
    parts.append(section("body", "3", "Whole-body & health changes across the cycle", inner))

    # -- 4. Vaginal microbiome CSTs --
    cst_rows = [[c["cst"], c["dominant"], c["ph"], c["diversity"], c["risk"],
                 f'{c["prevalence_pct"]}%', c["note"]] for c in data.CSTS]
    inner = (
        '<p class="lead">Unlike the gut, a <strong>healthy vaginal community is usually '
        'LOW-diversity</strong> and dominated by a single <em>Lactobacillus</em> species that '
        'acidifies the niche (pH &lt; 4.5). Ravel&rsquo;s five Community State Types (CSTs) are '
        'the field&rsquo;s shared vocabulary. ' + cite("[R1]") + '</p>'
        + table(["CST", "Dominant taxon", "pH", "Diversity", "Risk", "Prev.", "Note"], cst_rows)
        + f'<p class="muted">{cite(data.CST_NOTE)}</p>'
        + chart_block("cstChart", data.CST_NOTE)
    )
    parts.append(section("vmb", "4", "The vaginal microbiome: Community State Types", inner))

    # -- 5. Microbiome across the cycle --
    inner = ('<div class="grid">' + "".join(card(t, x) for t, x in data.MICROBIOME_CYCLE)
             + '</div>' + chart_block("vmbChart", data.VMB_STABILITY_NOTE))
    parts.append(section("vmb-cycle", "5", "How the microbiome changes across the cycle", inner))

    # -- 6. Gut / estrobolome --
    inner = '<div class="grid">' + "".join(card(t, x) for t, x in data.GUT_ESTROBOLOME) + '</div>'
    parts.append(section("gut", "6", "The gut microbiome & the estrobolome", inner))

    # -- 7. Products --
    prod_rows = [[p["product"], p["reusable"], p["internal"], p["wear_h"], p["lifespan"],
                  p["pros"], p["cons"]] for p in data.PRODUCTS]
    inner = (
        f'<p class="lead">{cite(data.PRODUCTS_NOTE)}</p>'
        + table(["Product", "Reusable", "Internal", "Wear (h)", "Lifespan", "Pros", "Cons"],
                prod_rows)
        + chart_block("footprintChart",
                      "Illustrative single-use burden vs a reusable cup over ~10 years. " +
                      data.PRODUCTS[2]["pros"])
    )
    parts.append(section("products", "7", "Menstrual care & products", inner))

    # -- 8. Safety --
    inner = ('<div class="grid">' + "".join(card(t, x) for t, x in data.CARE_SAFETY) + '</div>'
             + chart_block("metalsChart",
                           "Geometric-mean concentrations of three toxic metals in tampons; "
                           "all 16 assayed metals were detectable. [R43]"))
    parts.append(section("safety", "8", "Product & care safety", inner))

    # -- 9. Equity --
    inner = '<div class="grid">' + "".join(card(t, x) for t, x in data.EQUITY_SUSTAINABILITY) + '</div>'
    parts.append(section("equity", "9", "Equity, access & sustainability", inner))

    # -- 10. Care tips --
    inner = '<ul class="tips">' + "".join(f'<li>{cite(t)}</li>' for t in data.CARE_TIPS) + '</ul>'
    parts.append(section("care-tips", "10", "Practical, evidence-informed care points", inner))

    # -- 11. Key publications --
    inner = '<div class="grid">' + "".join(
        card(t, x, tag="landmark") for t, x in data.KEY_PUBLICATIONS
    ) + '</div>'
    parts.append(section("publications", "11", "Landmark publications at a glance", inner))

    # -- 12. Gaps --
    inner = '<div class="grid">' + "".join(
        card(t, x, tag="gap") for t, x in data.GAPS
    ) + '</div>'
    parts.append(section("gaps", "12", "Research gaps & future directions", inner))

    # -- 13. References --
    ref_items = "".join(
        f'<li id="ref-{rid}"><span class="refnum">{i}</span>'
        f'<span class="reftext">{esc(citation)} '
        f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(url)}</a></span></li>'
        for i, (rid, citation, url) in enumerate(data.REFERENCES, start=1)
    )
    inner = f'<ol class="refs">{ref_items}</ol>'
    parts.append(section("references", "13", "References", inner))

    return "\n".join(parts)


# ---------------------------------------------------------------------------
# CSS (theme variables enable the dark-mode toggle)
# ---------------------------------------------------------------------------
CSS = """
:root{
  --berry:#b5157f; --berry-2:#8f1065; --teal:#0e7c86; --amber:#e8871e; --violet:#6c5ce7;
  --bg:#f6f4f8; --panel:#ffffff; --ink:#20222b; --muted:#5a6b7b; --line:#e6e2ec;
  --shadow:0 6px 22px rgba(30,20,50,.08); --radius:14px;
}
[data-theme="dark"]{
  --bg:#14131a; --panel:#1e1c26; --ink:#eceaf2; --muted:#a6a2b5; --line:#2f2b3a;
  --shadow:0 6px 22px rgba(0,0,0,.45);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth; scroll-padding-top:84px}
body{margin:0; background:var(--bg); color:var(--ink);
  font:16px/1.6 "Segoe UI",system-ui,-apple-system,Roboto,Helvetica,Arial,sans-serif;}
a{color:var(--berry)}
.topbar{position:sticky; top:0; z-index:50; display:flex; gap:14px; align-items:center;
  padding:10px 20px; background:color-mix(in srgb,var(--panel) 88%,transparent);
  backdrop-filter:blur(8px); border-bottom:1px solid var(--line);}
.topbar .brand{font-weight:800; color:var(--berry); letter-spacing:.2px; white-space:nowrap}
.topbar .brand small{display:block; font-weight:600; color:var(--muted); font-size:11px}
.search{flex:1; max-width:520px; margin:0 auto; position:relative}
.search input{width:100%; padding:9px 36px 9px 14px; border:1px solid var(--line);
  border-radius:999px; background:var(--panel); color:var(--ink); font-size:14px}
.search .count{position:absolute; right:12px; top:50%; transform:translateY(-50%);
  font-size:12px; color:var(--muted)}
.btn{border:1px solid var(--line); background:var(--panel); color:var(--ink);
  padding:8px 12px; border-radius:10px; cursor:pointer; font-size:13px}
.btn:hover{border-color:var(--berry); color:var(--berry)}
.layout{display:grid; grid-template-columns:260px 1fr; gap:28px; max-width:1180px;
  margin:0 auto; padding:24px 20px 80px}
nav.side{position:sticky; top:76px; align-self:start; max-height:calc(100vh - 96px);
  overflow:auto; background:var(--panel); border:1px solid var(--line);
  border-radius:var(--radius); box-shadow:var(--shadow); padding:10px}
nav.side ul{list-style:none; margin:0; padding:0}
nav.side a{display:flex; gap:10px; align-items:center; padding:9px 10px; border-radius:10px;
  color:var(--ink); text-decoration:none; font-size:14px}
nav.side a .nav-num{width:22px; height:22px; flex:none; display:grid; place-items:center;
  border-radius:6px; background:var(--bg); color:var(--muted); font-size:12px; font-weight:700}
nav.side a:hover{background:var(--bg)}
nav.side a.active{background:color-mix(in srgb,var(--berry) 12%,transparent); color:var(--berry); font-weight:600}
nav.side a.active .nav-num{background:var(--berry); color:#fff}
.hero{background:linear-gradient(135deg,var(--berry),var(--violet)); color:#fff;
  border-radius:18px; padding:30px 32px; box-shadow:var(--shadow); margin-bottom:22px}
.hero h1{margin:.1em 0 .2em; font-size:30px; line-height:1.15}
.hero p{margin:.2em 0; opacity:.96}
.hero .meta{font-size:13px; opacity:.9; margin-top:10px}
.hero .disclaimer{margin-top:14px; font-size:12.5px; background:rgba(255,255,255,.16);
  padding:10px 12px; border-radius:10px}
.section{background:var(--panel); border:1px solid var(--line); border-radius:var(--radius);
  box-shadow:var(--shadow); padding:22px 24px; margin:0 0 22px; scroll-margin-top:84px}
.section h2{margin:.1em 0 .5em; font-size:22px; display:flex; align-items:center; gap:12px}
.section h2 .secnum{background:var(--berry); color:#fff; width:30px; height:30px; flex:none;
  border-radius:9px; display:grid; place-items:center; font-size:15px}
.section-sub{color:var(--muted); margin-top:-4px; font-style:italic}
.lead{font-size:16.5px}
.grid{display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:14px}
.card{background:var(--bg); border:1px solid var(--line); border-radius:12px; padding:14px 16px}
.card h3{margin:.1em 0 .4em; font-size:16px; color:var(--berry); display:flex;
  align-items:center; gap:8px; flex-wrap:wrap}
.card.phase h3{color:var(--teal)}
.card p{margin:.35em 0}
.pill{font-size:11px; font-weight:700; letter-spacing:.3px; text-transform:uppercase;
  background:color-mix(in srgb,var(--teal) 16%,transparent); color:var(--teal);
  padding:2px 8px; border-radius:999px}
.card h3 .pill{margin-left:auto}
.muted{color:var(--muted); font-size:14px}
.table-wrap{overflow:auto; border:1px solid var(--line); border-radius:12px; margin:12px 0}
table{border-collapse:collapse; width:100%; font-size:14px; min-width:520px}
th,td{padding:9px 12px; text-align:left; border-bottom:1px solid var(--line); vertical-align:top}
thead th{background:color-mix(in srgb,var(--berry) 10%,transparent); color:var(--berry);
  position:sticky; top:0}
tbody tr:nth-child(even){background:color-mix(in srgb,var(--berry) 4%,transparent)}
.chart-box{background:var(--bg); border:1px solid var(--line); border-radius:12px;
  padding:16px; margin:16px 0}
.chart-note{font-size:12.5px; color:var(--muted); margin:.6em 0 0}
sup.cite a{color:var(--teal); text-decoration:none; font-weight:700}
sup.cite a:hover{text-decoration:underline}
ul.tips{padding-left:20px} ul.tips li{margin:.4em 0}
ol.refs{list-style:none; counter-reset:none; margin:0; padding:0}
ol.refs li{display:flex; gap:12px; padding:8px 0; border-bottom:1px dashed var(--line)}
ol.refs .refnum{flex:none; width:26px; height:26px; border-radius:7px; background:var(--berry);
  color:#fff; display:grid; place-items:center; font-weight:700; font-size:13px}
ol.refs .reftext{font-size:14px}
ol.refs li:target{background:color-mix(in srgb,var(--amber) 18%,transparent); border-radius:8px;
  padding:8px; transition:background .5s}
mark{background:var(--amber); color:#20222b; padding:0 2px; border-radius:3px}
.hidden{display:none !important}
#toTop{position:fixed; right:22px; bottom:22px; z-index:60; display:none}
footer{max-width:1180px; margin:0 auto; padding:10px 20px 60px; color:var(--muted); font-size:13px}
@media (max-width:900px){
  .layout{grid-template-columns:1fr} nav.side{position:static; max-height:none; order:-1}
}
@media print{
  .topbar,nav.side,#toTop,.chart-note{display:none !important}
  .layout{display:block; max-width:none; padding:0}
  .section,.hero{box-shadow:none; break-inside:avoid}
  a{color:inherit; text-decoration:none}
}
"""

# ---------------------------------------------------------------------------
# JavaScript (interactivity + Chart.js chart definitions)
# ---------------------------------------------------------------------------
# NOTE: __DATA__ is replaced with the JSON dataset before writing the file.
JS = r"""
const DATA = __DATA__;

/* ---------- theme toggle (persisted) ---------- */
const root = document.documentElement;
const saved = localStorage.getItem('mc-theme');
if (saved) root.setAttribute('data-theme', saved);
document.getElementById('themeBtn').addEventListener('click', () => {
  const dark = root.getAttribute('data-theme') === 'dark';
  root.setAttribute('data-theme', dark ? 'light' : 'dark');
  localStorage.setItem('mc-theme', dark ? 'light' : 'dark');
  rebuildCharts();
});
document.getElementById('printBtn').addEventListener('click', () => window.print());

/* ---------- scrollspy: highlight the active nav item ---------- */
const navLinks = [...document.querySelectorAll('nav.side a')];
const sections = navLinks.map(a => document.getElementById(a.dataset.target));
const spy = new IntersectionObserver((entries) => {
  entries.forEach(e => {
    if (e.isIntersecting) {
      navLinks.forEach(a => a.classList.toggle('active', a.dataset.target === e.target.id));
    }
  });
}, { rootMargin: '-45% 0px -50% 0px' });
sections.forEach(s => s && spy.observe(s));

/* ---------- live search: filter cards/rows + highlight ---------- */
const search = document.getElementById('search');
const countEl = document.getElementById('count');
const searchable = [...document.querySelectorAll('.card, tbody tr, ul.tips li, ol.refs li')];
const originals = new WeakMap();
searchable.forEach(el => originals.set(el, el.innerHTML));

function clearMarks(){ searchable.forEach(el => { el.innerHTML = originals.get(el); }); }
function highlight(el, q){
  const rx = new RegExp('(' + q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&') + ')','ig');
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const nodes = []; while (walk.nextNode()) nodes.push(walk.currentNode);
  nodes.forEach(n => {
    if (rx.test(n.nodeValue)) {
      const span = document.createElement('span');
      span.innerHTML = n.nodeValue.replace(rx, '<mark>$1</mark>');
      n.replaceWith(span);
    }
  });
}
search.addEventListener('input', () => {
  const q = search.value.trim();
  clearMarks();
  if (!q) { searchable.forEach(el => el.classList.remove('hidden')); countEl.textContent=''; return; }
  let hits = 0;
  searchable.forEach(el => {
    const match = el.textContent.toLowerCase().includes(q.toLowerCase());
    el.classList.toggle('hidden', !match);
    if (match) { highlight(el, q); hits++; }
  });
  countEl.textContent = hits + ' match' + (hits === 1 ? '' : 'es');
});

/* ---------- back-to-top ---------- */
const toTop = document.getElementById('toTop');
addEventListener('scroll', () => { toTop.style.display = scrollY > 600 ? 'block' : 'none'; });
toTop.addEventListener('click', () => scrollTo({ top: 0, behavior: 'smooth' }));

/* ---------- charts ---------- */
let charts = [];
function css(v){ return getComputedStyle(root).getPropertyValue(v).trim(); }

/* custom plugin: shade the four cycle phases behind day-indexed charts */
const phaseBands = {
  id: 'phaseBands',
  beforeDraw(chart, args, opts){
    if (!opts || !opts.on) return;
    const {ctx, chartArea:{top,bottom,left,right}, scales:{x}} = chart;
    const bands = [[1,5,'rgba(181,21,127,.08)'],[5,13,'rgba(232,135,30,.10)'],
                   [13,15,'rgba(14,124,134,.12)'],[15,28,'rgba(108,92,231,.10)']];
    ctx.save();
    bands.forEach(([a,b,c]) => {
      const xa = x.getPixelForValue(a), xb = x.getPixelForValue(b);
      ctx.fillStyle = c; ctx.fillRect(xa, top, xb-xa, bottom-top);
    });
    ctx.restore();
  }
};
Chart.register(phaseBands);

const DAYS = DATA.cycle_days;
function baseOpts(yLabel, bands=true){
  return {
    responsive:true, maintainAspectRatio:false,
    interaction:{mode:'index', intersect:false},
    plugins:{ legend:{labels:{color:css('--ink')}}, phaseBands:{on:bands},
      tooltip:{callbacks:{title:(it)=> 'Day ' + it[0].label }} },
    scales:{
      x:{title:{display:true,text:'Day of an idealised 28-day cycle',color:css('--muted')},
         ticks:{color:css('--muted')}, grid:{color:css('--line')}},
      y:{title:{display:true,text:yLabel,color:css('--muted')},
         ticks:{color:css('--muted')}, grid:{color:css('--line')}}
    }
  };
}

function buildCharts(){
  const berry=css('--berry'), teal=css('--teal'), amber=css('--amber'), violet=css('--violet');
  const colors={'Estradiol (E2)':berry,'Progesterone':teal,'LH':amber,'FSH':violet};

  // 2a. hormones
  charts.push(new Chart('hormonesChart', {
    type:'line',
    data:{ labels:DAYS, datasets:Object.entries(DATA.hormone_curves).map(([k,v])=>(
      {label:k, data:v, borderColor:colors[k], backgroundColor:colors[k],
       tension:.35, pointRadius:0, borderWidth:2.4})) },
    options:{...baseOpts('Relative level (normalised 0-100)'), plugins:{
      ...baseOpts('').plugins, title:{display:true,text:'Hormone dynamics across the cycle',
      color:css('--ink'), font:{size:15,weight:'bold'}}}}
  }));

  // 2b. basal body temperature
  charts.push(new Chart('bbtChart', {
    type:'line',
    data:{ labels:DAYS, datasets:[{label:'Basal body temp (°C)', data:DATA.bbt_curve_c,
      borderColor:berry, backgroundColor:berry, tension:.35, pointRadius:2, borderWidth:2.4}] },
    options:{...baseOpts('°C'), plugins:{...baseOpts('').plugins,
      title:{display:true,text:'Post-ovulatory temperature shift',color:css('--ink'),
      font:{size:15,weight:'bold'}}}}
  }));

  // 4. CST prevalence
  const cst=DATA.csts;
  charts.push(new Chart('cstChart', {
    type:'bar',
    data:{ labels:cst.map(c=>c.cst),
      datasets:[{label:'Illustrative prevalence (%)', data:cst.map(c=>c.prevalence_pct),
      backgroundColor:[teal,'#3a9aa2',amber,berry,'#5fbcb3']}] },
    options:{responsive:true,maintainAspectRatio:false,
      plugins:{legend:{display:false}, tooltip:{callbacks:{label:(it)=>{
        const c=cst[it.dataIndex]; return [it.raw+'%  ('+c.dominant.split('(')[0]+')',
        'pH '+c.ph+' · risk: '+c.risk];}}},
        title:{display:true,text:'Vaginal Community State Types (illustrative prevalence)',
        color:css('--ink'),font:{size:15,weight:'bold'}}},
      scales:{x:{ticks:{color:css('--muted')},grid:{display:false}},
        y:{ticks:{color:css('--muted')},grid:{color:css('--line')},title:{display:true,
        text:'Prevalence (%)',color:css('--muted')}}}}
  }));

  // 5. vaginal microbiome stability
  charts.push(new Chart('vmbChart', {
    type:'line',
    data:{ labels:DAYS, datasets:[{label:'Community constancy (schematic)',
      data:DATA.vmb_stability_index, borderColor:teal, backgroundColor:'rgba(14,124,134,.18)',
      fill:true, tension:.4, pointRadius:0, borderWidth:2.6}] },
    options:{...baseOpts('Constancy (schematic 0-100)'), plugins:{...baseOpts('').plugins,
      legend:{display:false}, title:{display:true,
      text:'Vaginal microbiome is least stable during menstruation',color:css('--ink'),
      font:{size:15,weight:'bold'}}}}
  }));

  // 8. tampon metals
  charts.push(new Chart('metalsChart', {
    type:'bar',
    data:{ labels:['Lead (Pb)','Cadmium (Cd)','Arsenic (As)'],
      datasets:[{label:'Geometric mean (ng/g)', data:[120,6.74,2.56],
      backgroundColor:[berry,amber,violet]}] },
    options:{responsive:true,maintainAspectRatio:false,
      plugins:{legend:{display:false},title:{display:true,
      text:'Toxic metals measured in tampons (ng/g)',color:css('--ink'),
      font:{size:15,weight:'bold'}}},
      scales:{x:{ticks:{color:css('--muted')},grid:{display:false}},
        y:{type:'logarithmic',ticks:{color:css('--muted')},grid:{color:css('--line')},
        title:{display:true,text:'ng/g (log scale)',color:css('--muted')}}}}
  }));

  // 7. product footprint
  charts.push(new Chart('footprintChart', {
    type:'bar',
    data:{ labels:['Disposables (10 yr)','Menstrual cups (10 yr)'],
      datasets:[{label:'Approx. units consumed', data:[3250,2],
      backgroundColor:[css('--muted'),teal]}] },
    options:{responsive:true,maintainAspectRatio:false,indexAxis:'y',
      plugins:{legend:{display:false},title:{display:true,
      text:'Single-use burden vs a reusable cup (~10 years)',color:css('--ink'),
      font:{size:15,weight:'bold'}}},
      scales:{x:{type:'logarithmic',ticks:{color:css('--muted')},grid:{color:css('--line')},
        title:{display:true,text:'Units (log scale)',color:css('--muted')}},
        y:{ticks:{color:css('--muted')},grid:{display:false}}}}
  }));
}
function rebuildCharts(){ charts.forEach(c=>c.destroy()); charts=[]; buildCharts(); }
buildCharts();
"""


# ---------------------------------------------------------------------------
# Assemble and write the single HTML file
# ---------------------------------------------------------------------------
def build():
    with open(CHARTJS_PATH, encoding="utf-8") as fh:
        chartjs = fh.read()

    data_json = json.dumps(data.as_dict(), ensure_ascii=False)
    js = JS.replace("__DATA__", data_json)

    m = data.META
    hero = (
        f'<header class="hero">'
        f'<h1>{esc(m["title"])}</h1>'
        f'<p>{esc(m["subtitle"])}</p>'
        f'<p class="meta">{esc(m["byline"])} &nbsp;|&nbsp; {esc(m["date"])}</p>'
        f'<div class="disclaimer"><strong>Disclaimer.</strong> {esc(m["disclaimer"])}</div>'
        f'</header>'
    )

    doc = f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(m["title"])}</title>
<meta name="description" content="{esc(m["subtitle"])}">
<style>{CSS}</style>
</head>
<body>
<div class="topbar">
  <div class="brand">Menstrual Cycle Review<small>Physiology · Microbiome · Care</small></div>
  <div class="search">
    <input id="search" type="search" placeholder="Search this review (e.g. lactobacillus, tampon, luteal)…"
           aria-label="Search the review">
    <span class="count" id="count"></span>
  </div>
  <button class="btn" id="themeBtn" title="Toggle light/dark">◐ Theme</button>
  <button class="btn" id="printBtn" title="Print / save as PDF">⎙ Print</button>
</div>

<div class="layout">
  <nav class="side" aria-label="Contents">{build_nav()}</nav>
  <main>
    {hero}
    {build_body()}
  </main>
</div>

<button class="btn" id="toTop" title="Back to top">↑ Top</button>
<footer>
  Generated from <code>data.py</code> (single source of truth). Charts are interactive
  (hover for values); citation numbers link to the reference list. Fully self-contained —
  works offline. &copy; {esc(m["date"][:4])} · educational synthesis, not medical advice.
</footer>

<script>{chartjs}</script>
<script>{js}</script>
</body>
</html>"""

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(doc)
    print("wrote", os.path.relpath(OUT, HERE),
          f"({len(doc) // 1024} KB, self-contained)")
    return OUT


if __name__ == "__main__":
    build()

# -*- coding: utf-8 -*-
"""Build a self-contained, interactive HTML report from content.py.

Features (all vanilla JS, no external network needed):
  - Sticky table-of-contents with scroll-spy
  - Live full-text search that filters/highlights sections
  - Hover pop-overs on every [n] citation, linked to the reference list
  - Tabbed "method explorer"
  - Interactive SVG bar charts (hover tooltips) for key data
  - Light/dark theme toggle, reading-progress bar, print button
  - Figures embedded as base64 so the file works fully offline
"""
import os
import re
import base64
import html
import json

import content as C

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
ASSETS = os.path.join(ROOT, "assets")
OUT = os.path.join(ROOT, "report", "intimate-skin-review.html")

REF = C.reference_lookup()

# figure placement: after which section id do we show which figures
FIG_AFTER = {
    "biology": ["fig3_barrier_bars.png"],
    "approaches": ["fig2_methods_radar.png"],
    "progress": ["fig1_timeline.png", "fig4_lactinv.png"],
    "limitations": ["fig5_funding.png"],
}
FIG_CAPTION = {f["file"]: f["caption"] for f in C.FIGURES}


def b64_img(fname):
    path = os.path.join(ASSETS, fname)
    with open(path, "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode()


CIT_RE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


def linkify_citations(text):
    """Turn [5] / [1,8,11] into hoverable, linked superscripts."""
    def repl(m):
        nums = [x.strip() for x in m.group(1).split(",")]
        parts = []
        for nnum in nums:
            r = REF.get(int(nnum))
            title = ""
            if r:
                title = html.escape(f"{r['authors']} ({r['year']}). "
                                    f"{r['title']}. {r['venue']}.",
                                    quote=True)
            parts.append(
                f'<a class="cite" href="#ref-{nnum}" data-ref="{nnum}" '
                f'title="{title}">{nnum}</a>')
        return "<sup>[" + ", ".join(parts) + "]</sup>"
    return CIT_RE.sub(repl, text)


def esc(t):
    return html.escape(t)


def render_blocks(blocks):
    out = []
    for b in blocks:
        t = b["t"]
        v = b["v"]
        if t == "p":
            out.append(f"<p>{linkify_citations(esc(v))}</p>")
        elif t == "h":
            out.append(f'<h3 class="sub">{linkify_citations(esc(v))}</h3>')
        elif t == "ul":
            items = "".join(
                f"<li>{linkify_citations(esc(x))}</li>" for x in v)
            out.append(f"<ul class='bullets'>{items}</ul>")
        elif t == "ol":
            items = "".join(
                f"<li>{linkify_citations(esc(x))}</li>" for x in v)
            out.append(f"<ol class='numbered'>{items}</ol>")
        elif t == "callout":
            kind = v.get("kind", "info")
            icon = {"info": "\u2139", "success": "\u2714",
                    "warn": "\u26a0", "danger": "\u2716"}.get(kind, "\u2139")
            out.append(
                f'<div class="callout {kind}"><span class="ic">{icon}</span>'
                f'<div>{linkify_citations(esc(v["text"]))}</div></div>')
        elif t == "table":
            cap = esc(v.get("caption", ""))
            heads = "".join(f"<th>{esc(h)}</th>" for h in v["headers"])
            rows = ""
            for r in v["rows"]:
                cells = "".join(
                    f"<td>{linkify_citations(esc(c))}</td>" for c in r)
                rows += f"<tr>{cells}</tr>"
            out.append(
                f'<figure class="tablewrap"><table><thead><tr>{heads}'
                f'</tr></thead><tbody>{rows}</tbody></table>'
                f'<figcaption>{linkify_citations(cap)}</figcaption></figure>')
    return "\n".join(out)


def render_figures_after(section_id):
    files = FIG_AFTER.get(section_id, [])
    out = []
    for f in files:
        cap = linkify_citations(esc(FIG_CAPTION.get(f, "")))
        out.append(
            f'<figure class="figure"><img loading="lazy" src="{b64_img(f)}" '
            f'alt="{esc(FIG_CAPTION.get(f, ""))}"/>'
            f'<figcaption>{cap}</figcaption></figure>')
    return "\n".join(out)


def render_toc():
    items = ['<a href="#abstract" class="toc-link" data-target="abstract">'
             'Abstract</a>']
    for s in C.SECTIONS:
        items.append(
            f'<a href="#{s["id"]}" class="toc-link" '
            f'data-target="{s["id"]}">{esc(s["title"])}</a>')
    items.append('<a href="#references" class="toc-link" '
                 'data-target="references">References</a>')
    return "\n".join(items)


def render_sections():
    out = []
    for s in C.SECTIONS:
        body = render_blocks(s["blocks"])
        figs = render_figures_after(s["id"])
        out.append(
            f'<section id="{s["id"]}" class="section card">'
            f'<h2>{esc(s["title"])}</h2>{body}{figs}</section>')
    return "\n".join(out)


def render_references():
    rows = []
    for r in C.REFERENCES:
        rows.append(
            f'<li id="ref-{r["n"]}" class="refitem"><span class="refn">'
            f'{r["n"]}</span><span class="reftext">'
            f'<strong>{esc(r["authors"])}</strong> ({r["year"]}). '
            f'{esc(r["title"])}. <em>{esc(r["venue"])}</em>. '
            f'<a href="{esc(r["url"])}" target="_blank" rel="noopener">'
            f'{esc(r["url"])}</a></span></li>')
    return "<ol class='reflist'>" + "".join(rows) + "</ol>"


def refs_json():
    d = {}
    for r in C.REFERENCES:
        d[r["n"]] = {
            "a": r["authors"], "y": r["year"], "t": r["title"],
            "v": r["venue"], "u": r["url"]}
    return json.dumps(d, ensure_ascii=False)


# ---- interactive method-explorer data ----------------------------------
METHOD_TABS = [
    ("Biophysics", "TEWL \u00b7 corneometry \u00b7 pH \u00b7 impedance",
     "Quantifies barrier integrity, hydration and surface chemistry without a "
     "biopsy. Workhorse of product testing, but on intimate sites it is "
     "heavily confounded by occlusion, fluids and cycle phase, and lacks an "
     "agreed site-specific standard. [12,13]"),
    ("Imaging", "RCM \u00b7 OCT / LC-OCT \u00b7 HFUS",
     "In-vivo 'virtual biopsy'. RCM gives cellular detail (~200\u2013250 \u00b5m); "
     "OCT adds depth; LC-OCT fuses both and, with RCM, improves non-invasive "
     "assessment of vulvar/penile intraepithelial neoplasia against histology. "
     "[14,15,16,17]"),
    ("Omics", "16S \u2192 shotgun \u00b7 VIRGO \u00b7 metabolomics",
     "Moved from genus-level 16S to strain- and function-resolved shotgun "
     "metagenomics with curated catalogues (VIRGO) and classifiers (VALENCIA), "
     "plus metagenomic CSTs. The biggest methodological upgrade of the decade. "
     "[1,2,3,4]"),
    ("Organ-chip / in vitro", "vagina-chip \u00b7 organoids \u00b7 explants",
     "Microphysiological systems co-culture living epithelium, stroma and "
     "microbiome under flow, making host\u2013microbe causality testable \u2014 "
     "but they still omit immune, hormonal and neural axes. [5,36]"),
    ("Clinical / PRO", "patch test \u00b7 QST \u00b7 PROMs \u00b7 surveys",
     "Anchors the toolkit to lived experience: sensitisation, sensory function "
     "(vulvodynia), symptoms and epidemiology \u2014 vulnerable to recall and "
     "stigma bias and instrument heterogeneity. [24,25,38]"),
]


def render_method_tabs():
    btns = []
    panels = []
    for i, (name, sub, body) in enumerate(METHOD_TABS):
        active = " active" if i == 0 else ""
        btns.append(
            f'<button class="tabbtn{active}" data-tab="tab{i}">{esc(name)}'
            f'</button>')
        panels.append(
            f'<div class="tabpanel{active}" id="tab{i}">'
            f'<div class="tabsub">{esc(sub)}</div>'
            f'<p>{linkify_citations(esc(body))}</p></div>')
    return ('<div class="tabs"><div class="tabbar">' + "".join(btns) +
            '</div><div class="tabbody">' + "".join(panels) + "</div></div>")


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>__TITLE__</title>
<meta name="description" content="__SUBTITLE__"/>
<style>
:root{
  --bg:#faf7fb; --panel:#ffffff; --ink:#23202a; --muted:#6b6472;
  --plum:#7b2d5e; --plum2:#a23c78; --teal:#2a7f8e; --coral:#d1495b;
  --gold:#e0a458; --line:#e7dfe9; --shadow:0 8px 30px rgba(60,20,50,.08);
  --maxw:1180px;
}
html[data-theme="dark"]{
  --bg:#17141b; --panel:#211c28; --ink:#efe9f2; --muted:#b6acc0;
  --line:#332b3c; --shadow:0 8px 30px rgba(0,0,0,.45);
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,
  Helvetica,Arial,"DejaVu Sans",sans-serif;background:var(--bg);color:var(--ink);
  line-height:1.62;font-size:16.5px}
a{color:var(--plum2)}
#readingbar{position:fixed;top:0;left:0;height:4px;width:0;background:
  linear-gradient(90deg,var(--plum),var(--teal));z-index:100;transition:width .1s}
header.hero{background:linear-gradient(135deg,var(--plum),#5a1f47 60%,#3d1530);
  color:#fff;padding:54px 22px 46px}
.hero .wrap{max-width:var(--maxw);margin:0 auto}
.hero .eyebrow{letter-spacing:.18em;text-transform:uppercase;font-size:12.5px;
  opacity:.85;margin:0 0 12px}
.hero h1{font-size:clamp(28px,4.4vw,46px);line-height:1.08;margin:0 0 10px;
  font-weight:800}
.hero .sub{font-size:clamp(16px,2vw,21px);opacity:.94;margin:0 0 18px;
  max-width:900px}
.hero .meta{display:flex;flex-wrap:wrap;gap:10px 22px;font-size:14px;
  opacity:.9;margin-top:6px}
.tags{margin-top:18px;display:flex;flex-wrap:wrap;gap:8px}
.tag{background:rgba(255,255,255,.15);border:1px solid rgba(255,255,255,.25);
  padding:5px 11px;border-radius:999px;font-size:12.5px}
.toolbar{position:sticky;top:0;z-index:60;background:var(--panel);
  border-bottom:1px solid var(--line);box-shadow:var(--shadow)}
.toolbar .wrap{max-width:var(--maxw);margin:0 auto;display:flex;gap:12px;
  align-items:center;padding:10px 22px}
#search{flex:1;max-width:420px;padding:9px 13px;border:1px solid var(--line);
  border-radius:10px;background:var(--bg);color:var(--ink);font-size:14.5px}
.btn{border:1px solid var(--line);background:var(--bg);color:var(--ink);
  padding:8px 13px;border-radius:10px;cursor:pointer;font-size:14px}
.btn:hover{border-color:var(--plum2)}
.searchinfo{font-size:13px;color:var(--muted)}
.layout{max-width:var(--maxw);margin:0 auto;display:grid;
  grid-template-columns:270px 1fr;gap:28px;padding:26px 22px 60px}
nav.toc{position:sticky;top:70px;align-self:start;max-height:calc(100vh - 90px);
  overflow:auto;background:var(--panel);border:1px solid var(--line);
  border-radius:14px;padding:14px}
nav.toc h4{margin:4px 6px 10px;font-size:12.5px;letter-spacing:.12em;
  text-transform:uppercase;color:var(--muted)}
.toc-link{display:block;padding:7px 10px;border-radius:8px;color:var(--ink);
  text-decoration:none;font-size:14px;border-left:3px solid transparent}
.toc-link:hover{background:var(--bg)}
.toc-link.active{background:linear-gradient(90deg,rgba(123,45,94,.12),
  transparent);border-left-color:var(--plum);color:var(--plum2);font-weight:600}
main{min-width:0}
.card{background:var(--panel);border:1px solid var(--line);border-radius:16px;
  padding:26px 28px;margin:0 0 22px;box-shadow:var(--shadow)}
.section h2{color:var(--plum);font-size:clamp(21px,2.6vw,27px);margin:0 0 14px;
  line-height:1.15}
.section h3.sub{color:var(--teal);font-size:18px;margin:22px 0 8px}
.section p{margin:0 0 14px}
.abstract{border-left:5px solid var(--plum)}
.abstract h2{color:var(--plum)}
.bullets,.numbered{margin:0 0 14px;padding-left:22px}
.bullets li,.numbered li{margin:0 0 9px}
sup .cite{color:var(--teal);text-decoration:none;font-weight:700;
  padding:0 1px;cursor:pointer}
sup .cite:hover{text-decoration:underline}
.callout{display:flex;gap:12px;border-radius:12px;padding:14px 16px;
  margin:16px 0;border:1px solid var(--line)}
.callout .ic{font-size:20px;line-height:1.2}
.callout.info{background:rgba(42,127,142,.08);border-color:rgba(42,127,142,.3)}
.callout.success{background:rgba(46,160,90,.08);border-color:rgba(46,160,90,.3)}
.callout.warn{background:rgba(224,164,88,.12);border-color:rgba(224,164,88,.45)}
.callout.danger{background:rgba(209,73,91,.10);border-color:rgba(209,73,91,.4)}
.tablewrap{margin:18px 0;overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14.5px;min-width:560px}
th,td{border:1px solid var(--line);padding:9px 11px;text-align:left;
  vertical-align:top}
thead th{background:linear-gradient(180deg,rgba(123,45,94,.14),
  rgba(123,45,94,.06));color:var(--plum);position:sticky;top:0}
tbody tr:nth-child(even){background:rgba(123,45,94,.03)}
figcaption{font-size:13px;color:var(--muted);margin-top:8px}
.figure{margin:20px 0;text-align:center}
.figure img{max-width:100%;height:auto;border:1px solid var(--line);
  border-radius:12px;background:#fff}
.reflist{padding-left:0;list-style:none;counter-reset:none}
.refitem{display:flex;gap:12px;padding:10px 8px;border-bottom:1px dashed var(--line);
  font-size:14px;scroll-margin-top:80px}
.refitem:target{background:rgba(224,164,88,.18);border-radius:8px}
.refn{flex:0 0 34px;height:26px;min-width:26px;display:inline-flex;
  align-items:center;justify-content:center;background:var(--plum);color:#fff;
  border-radius:8px;font-weight:700;font-size:12.5px}
.reftext a{word-break:break-all}
.tabs{border:1px solid var(--line);border-radius:14px;overflow:hidden;margin:18px 0}
.tabbar{display:flex;flex-wrap:wrap;background:var(--bg);border-bottom:1px solid var(--line)}
.tabbtn{border:0;background:transparent;padding:12px 15px;cursor:pointer;
  color:var(--muted);font-size:14px;font-weight:600;border-bottom:3px solid transparent}
.tabbtn.active{color:var(--plum);border-bottom-color:var(--plum);background:var(--panel)}
.tabbody{padding:16px 18px}
.tabpanel{display:none}
.tabpanel.active{display:block}
.tabsub{font-size:13px;color:var(--teal);text-transform:uppercase;
  letter-spacing:.08em;margin-bottom:8px}
.chartcard{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:6px 0 2px}
.svgwrap{background:var(--bg);border:1px solid var(--line);border-radius:12px;
  padding:12px}
.svgwrap h4{margin:2px 6px 6px;font-size:14px;color:var(--plum)}
.tip{position:fixed;pointer-events:none;background:#000;color:#fff;font-size:12px;
  padding:6px 9px;border-radius:8px;opacity:0;transform:translateY(4px);
  transition:opacity .12s;z-index:120;max-width:240px}
.popover{position:fixed;max-width:340px;background:var(--panel);color:var(--ink);
  border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow);
  padding:12px 14px;font-size:13px;z-index:130;opacity:0;pointer-events:none;
  transition:opacity .12s}
.popover.show{opacity:1;pointer-events:auto}
.popover .pv{color:var(--teal);font-style:italic}
.popover a{word-break:break-all}
mark{background:var(--gold);color:#20140a;border-radius:3px;padding:0 2px}
.dim{opacity:.35}
footer{max-width:var(--maxw);margin:0 auto;padding:26px 22px 60px;
  color:var(--muted);font-size:13.5px}
.backtop{position:fixed;right:20px;bottom:20px;background:var(--plum);color:#fff;
  border:0;border-radius:50%;width:46px;height:46px;font-size:20px;cursor:pointer;
  box-shadow:var(--shadow);opacity:0;pointer-events:none;transition:opacity .2s}
.backtop.show{opacity:1;pointer-events:auto}
@media(max-width:900px){.layout{grid-template-columns:1fr}nav.toc{display:none}
  .chartcard{grid-template-columns:1fr}}
@media print{.toolbar,nav.toc,.backtop,#readingbar{display:none}
  .card{box-shadow:none;break-inside:avoid}body{font-size:12px}
  header.hero{background:#7b2d5e !important;-webkit-print-color-adjust:exact;
  print-color-adjust:exact}}
</style>
</head>
<body>
<div id="readingbar"></div>
<header class="hero">
  <div class="wrap">
    <p class="eyebrow">Critical Field Review &middot; Intimate (Ano-genital) Skin</p>
    <h1>__TITLE__</h1>
    <p class="sub">__SUBTITLE__</p>
    <div class="meta">
      <span>&#128197; __DATE__</span>
      <span>&#128100; __AUTHOR__</span>
      <span>&#128218; __NREF__ references</span>
      <span>&#128202; __NFIG__ figures</span>
    </div>
    <div class="tags">__TAGS__</div>
  </div>
</header>

<div class="toolbar">
  <div class="wrap">
    <input id="search" type="search"
      placeholder="&#128269;  Search the review (e.g. microbiome, TEWL, laser)&hellip;"/>
    <span class="searchinfo" id="searchinfo"></span>
    <span style="flex:1"></span>
    <button class="btn" id="themeBtn" title="Toggle theme">&#9681; Theme</button>
    <button class="btn" onclick="window.print()" title="Print / Save PDF">
      &#128424; Print</button>
  </div>
</div>

<div class="layout">
  <nav class="toc">
    <h4>Contents</h4>
    __TOC__
  </nav>
  <main>
    <section id="abstract" class="card abstract section">
      <h2>Abstract</h2>
      <p>__ABSTRACT__</p>
      <div class="callout info"><span class="ic">&#9432;</span>
        <div>__SCOPE__</div></div>
    </section>

    <section class="card section" id="explorer">
      <h2>Interactive: Method Explorer</h2>
      <p>Select a method family to see what it measures and its chief
         limitation on intimate sites. Hover any <sup><a class="cite"
         href="#references">n</a></sup> citation anywhere in this report for a
         source pop-over.</p>
      __METHODTABS__
      <div class="chartcard">
        <div class="svgwrap"><h4>BV recurrence &mdash; LACTIN-V trial [6]</h4>
          <div id="chartLactin"></div></div>
        <div class="svgwrap"><h4>R&amp;D share on female-specific conditions [31]</h4>
          <div id="chartFund"></div></div>
      </div>
    </section>

    __SECTIONS__

    <section id="references" class="card section">
      <h2>References</h2>
      <p style="color:var(--muted);font-size:14px">Compiled 6 Aug 2026 via
         structured literature search; anchor primary sources individually
         verified. Every entry carries a resolvable link.</p>
      __REFERENCES__
    </section>
  </main>
</div>

<footer>
  <strong>Transparency &amp; disclaimer.</strong> This is an interpretive,
  deliberately critical scholarly synthesis, not systematic-review-grade
  evidence, and not clinical advice. Figures are illustrative syntheses of the
  cited literature, not primary data. Generated as a self-contained HTML
  artifact; all figures are embedded (offline-ready).
</footer>

<button class="backtop" id="backtop" title="Back to top">&#8593;</button>
<div class="tip" id="tip"></div>
<div class="popover" id="popover"></div>

<script>
const REFS = __REFSJSON__;

// ---- reading progress + back-to-top ----
const prog=document.getElementById('readingbar');
const backtop=document.getElementById('backtop');
window.addEventListener('scroll',()=>{
  const h=document.documentElement;
  const p=(h.scrollTop)/(h.scrollHeight-h.clientHeight)*100;
  prog.style.width=p+'%';
  backtop.classList.toggle('show',h.scrollTop>500);
});
backtop.onclick=()=>window.scrollTo({top:0,behavior:'smooth'});

// ---- theme toggle ----
const themeBtn=document.getElementById('themeBtn');
themeBtn.onclick=()=>{
  const cur=document.documentElement.getAttribute('data-theme')==='dark'?'':'dark';
  document.documentElement.setAttribute('data-theme',cur);
};

// ---- scroll-spy TOC ----
const links=[...document.querySelectorAll('.toc-link')];
const map={};links.forEach(l=>map[l.dataset.target]=l);
const obs=new IntersectionObserver(es=>{
  es.forEach(e=>{if(e.isIntersecting){
    links.forEach(l=>l.classList.remove('active'));
    if(map[e.target.id])map[e.target.id].classList.add('active');
  }});
},{rootMargin:'-45% 0px -50% 0px'});
document.querySelectorAll('main section[id]').forEach(s=>obs.observe(s));

// ---- tabs ----
document.querySelectorAll('.tabbtn').forEach(b=>{
  b.onclick=()=>{
    document.querySelectorAll('.tabbtn').forEach(x=>x.classList.remove('active'));
    document.querySelectorAll('.tabpanel').forEach(x=>x.classList.remove('active'));
    b.classList.add('active');
    document.getElementById(b.dataset.tab).classList.add('active');
  };
});

// ---- citation pop-overs ----
const pop=document.getElementById('popover');
function showPop(a){
  const n=a.dataset.ref; const r=REFS[n]; if(!r)return;
  pop.innerHTML='<strong>['+n+'] '+r.a+'</strong> ('+r.y+'). '+r.t+
    '. <span class="pv">'+r.v+'</span>.<br><a href="'+r.u+
    '" target="_blank" rel="noopener">'+r.u+'</a>';
  const rc=a.getBoundingClientRect();
  let top=rc.bottom+8, left=Math.min(rc.left, window.innerWidth-360);
  pop.style.top=top+'px'; pop.style.left=Math.max(10,left)+'px';
  pop.classList.add('show');
}
let popTimer;
document.addEventListener('mouseover',e=>{
  const a=e.target.closest('a.cite[data-ref]');
  if(a){clearTimeout(popTimer);showPop(a);}
});
document.addEventListener('mouseout',e=>{
  if(e.target.closest('a.cite[data-ref]')){
    popTimer=setTimeout(()=>pop.classList.remove('show'),250);
  }
});
pop.addEventListener('mouseover',()=>clearTimeout(popTimer));
pop.addEventListener('mouseout',()=>pop.classList.remove('show'));

// ---- live search ----
const search=document.getElementById('search');
const info=document.getElementById('searchinfo');
const sections=[...document.querySelectorAll('main .section')];
const originals=sections.map(s=>s.innerHTML);
function clearMarks(){sections.forEach((s,i)=>{if(s.innerHTML!==originals[i])
  s.innerHTML=originals[i];s.classList.remove('dim');});}
search.addEventListener('input',()=>{
  const q=search.value.trim();
  clearMarks();
  if(!q){info.textContent='';return;}
  const re=new RegExp('('+q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+')','gi');
  let hits=0,secHits=0;
  sections.forEach((s,i)=>{
    const txt=s.textContent;
    if(re.test(txt)){
      secHits++;
      // highlight in text nodes only
      const walk=document.createTreeWalker(s,NodeFilter.SHOW_TEXT,null);
      const nodes=[];while(walk.nextNode())nodes.push(walk.currentNode);
      nodes.forEach(nd=>{
        if(nd.parentNode.closest('script,style'))return;
        const m=nd.nodeValue.match(re);
        if(m){hits+=m.length;
          const span=document.createElement('span');
          span.innerHTML=nd.nodeValue.replace(re,'<mark>$1</mark>');
          nd.parentNode.replaceChild(span,nd);
        }
      });
      s.classList.remove('dim');
    }else{s.classList.add('dim');}
  });
  info.textContent=hits+' match'+(hits===1?'':'es')+' in '+secHits+' section'+
    (secHits===1?'':'s');
});

// ---- tiny SVG bar chart helper (interactive tooltips) ----
const tip=document.getElementById('tip');
function bars(el,data,opts){
  const W=opts.w||360,H=opts.h||200,pad=40,gap=opts.gap||40;
  const max=opts.max||Math.max(...data.map(d=>d.v))*1.15;
  const bw=(W-pad*2-gap*(data.length-1))/data.length;
  let svg='<svg viewBox="0 0 '+W+' '+H+'" width="100%" role="img">';
  svg+='<line x1="'+pad+'" y1="'+(H-pad)+'" x2="'+(W-8)+'" y2="'+(H-pad)+
    '" stroke="#bbb"/>';
  data.forEach((d,i)=>{
    const x=pad+i*(bw+gap);
    const h=(d.v/max)*(H-pad*2);
    const y=H-pad-h;
    svg+='<rect class="bar" x="'+x+'" y="'+y+'" width="'+bw+'" height="'+h+
      '" rx="6" fill="'+d.c+'" data-lab="'+d.lab+'" data-val="'+d.disp+'"/>';
    svg+='<text x="'+(x+bw/2)+'" y="'+(y-7)+'" text-anchor="middle" '+
      'font-size="13" font-weight="700" fill="'+d.c+'">'+d.disp+'</text>';
    svg+='<text x="'+(x+bw/2)+'" y="'+(H-pad+16)+'" text-anchor="middle" '+
      'font-size="11" fill="#888">'+d.lab+'</text>';
  });
  svg+='</svg>';
  el.innerHTML=svg;
  el.querySelectorAll('.bar').forEach(b=>{
    b.style.cursor='pointer';
    b.addEventListener('mousemove',ev=>{
      tip.textContent=b.dataset.lab+': '+b.dataset.val;
      tip.style.left=(ev.clientX+12)+'px';tip.style.top=(ev.clientY+12)+'px';
      tip.style.opacity=1;b.setAttribute('opacity','0.8');
    });
    b.addEventListener('mouseleave',()=>{tip.style.opacity=0;
      b.removeAttribute('opacity');});
  });
}
bars(document.getElementById('chartLactin'),[
  {lab:'LACTIN-V',v:30,disp:'30%',c:'#2a7f8e'},
  {lab:'Placebo',v:45,disp:'45%',c:'#9aa0a6'}],
  {max:55});
bars(document.getElementById('chartFund'),[
  {lab:'Female-specific',v:4,disp:'~4%',c:'#7b2d5e'},
  {lab:'Other R&D',v:96,disp:'~96%',c:'#d9c9d5'}],
  {max:110});
</script>
</body>
</html>"""


def build():
    tags = "".join(f'<span class="tag">{esc(k)}</span>'
                   for k in C.META["keywords"])
    html_out = (HTML_TEMPLATE
                .replace("__TITLE__", esc(C.META["title"]))
                .replace("__SUBTITLE__", esc(C.META["subtitle"]))
                .replace("__DATE__", esc(C.META["date"]))
                .replace("__AUTHOR__", esc(C.META["author"]))
                .replace("__NREF__", str(len(C.REFERENCES)))
                .replace("__NFIG__", str(len(C.FIGURES)))
                .replace("__TAGS__", tags)
                .replace("__TOC__", render_toc())
                .replace("__ABSTRACT__", linkify_citations(esc(C.ABSTRACT)))
                .replace("__SCOPE__", linkify_citations(esc(C.META["scope_note"])))
                .replace("__METHODTABS__", render_method_tabs())
                .replace("__SECTIONS__", render_sections())
                .replace("__REFERENCES__", render_references())
                .replace("__REFSJSON__", refs_json()))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(html_out)
    print("wrote", OUT, f"({len(html_out)//1024} KB)")


if __name__ == "__main__":
    build()

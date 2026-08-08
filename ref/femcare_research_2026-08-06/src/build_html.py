"""
build_html.py
=============
Builds a single self-contained, interactive HTML report from ``data.py``.

Interactivity is client-side:
  * Plotly.js (via CDN) renders zoomable/hoverable charts.
  * A sticky tab bar switches between thematic sections without reloading.
  * A live text filter highlights/collapses reference rows.
  * Every in-text citation is a superscript link that jumps to the reference list.

The whole thing is written to ``femcare_report.html`` in the project root. Data
is embedded as JSON so the charts and the DOM stay perfectly in sync with data.py.
"""

import os
import json
import html
import data as D

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "femcare_report.html"))


# --- small helpers ---------------------------------------------------------
def esc(text):
    """HTML-escape a string for safe insertion into markup."""
    return html.escape(str(text))


def cite_links(keys):
    """Render a list of citation keys as superscript anchor links -> reference list."""
    spans = []
    for k in keys:
        num = REF_INDEX[k]
        spans.append(f'<a class="cite" href="#ref-{k}" title="{esc(D.REFERENCES[k]["source"])}">[{num}]</a>')
    return "<sup>" + "".join(spans) + "</sup>"


# Build a stable 1-based numbering for references in the order first defined.
REF_INDEX = {k: i + 1 for i, k in enumerate(D.REFERENCES.keys())}


# --- section renderers -----------------------------------------------------
def render_overview():
    kpis = [
        ("Market size (2024)", f"${D.MARKET_SIZE['low'][0]:.0f}-{D.MARKET_SIZE['high'][0]:.0f}B", "GVR"),
        ("Forecast CAGR", f"~{D.MARKET_SIZE['cagr_pct_range'][0]}-{D.MARKET_SIZE['cagr_pct_range'][1]}%", "FBI"),
        ("Largest region", "Asia-Pacific (~33%)", "SMR"),
        ("Largest category", "Sanitary pads (~42%)", "GVR"),
        ("Lack product access", "~500M women/girls", "WORLDMETRICS_PP"),
        ("BV gap (Black vs White)", "~51% vs ~23%", "EVVY_RACE"),
    ]
    cards = "".join(
        f'<div class="kpi"><div class="kpi-val">{esc(v)}</div>'
        f'<div class="kpi-label">{esc(label)} {cite_links([c])}</div></div>'
        for label, v, c in kpis
    )
    return f"""
    <p class="lead">Feminine (&ldquo;fem&rdquo;) care spans menstrual products, external intimate
    cleansing, and vaginal-health therapeutics. It is a large, fast-evolving market being reshaped by
    sustainability, transparency and femtech &mdash; while researchers increasingly link intimate-care
    <em>practices</em> (especially douching) to vaginal disease, and highlight how a &ldquo;healthy&rdquo;
    baseline differs by ethnicity and life stage.</p>
    <div class="kpi-grid">{cards}</div>
    <div class="chart-row">
      <div class="chart-box"><div id="chart-market"></div></div>
      <div class="chart-box"><div id="chart-region"></div></div>
    </div>
    """


def render_categories():
    rows = "".join(
        f"""<tr>
          <td><strong>{esc(c['name'])}</strong><div class="muted">{esc(c['group'])}</div></td>
          <td>{c['share']}%</td>
          <td>{esc(c['usage'])}</td>
          <td>{esc(c['problem'])}</td>
          <td>{esc(c['notes'])} {cite_links(c['cites'])}</td>
        </tr>""" for c in D.CATEGORIES
    )
    return f"""
    <p>Menstrual care dominates revenue, with sanitary pads the anchor category; reusables
    (cups, period underwear) are the fastest growers. Intimate washes and deodorants sell on
    &ldquo;freshness&rdquo; but face clinical scepticism.</p>
    <div class="chart-box wide"><div id="chart-cats"></div></div>
    <table class="grid">
      <thead><tr><th>Category</th><th>Approx. share</th><th>Usage</th><th>Problem addressed</th><th>Notes</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
    """


def render_claims():
    rows = "".join(
        f"""<tr>
          <td><strong>{esc(c['claim'])}</strong></td>
          <td>{esc(c['meaning'])}</td>
          <td>{esc(c['evidence'])} {cite_links(c['cites'])}</td>
          <td><span class="badge badge-{_verdict_class(c['verdict'])}">{esc(c['verdict'])}</span></td>
        </tr>""" for c in D.CLAIMS
    )
    return f"""
    <p>Common on-pack claims and how well the evidence supports them. The recurring clinical
    message (e.g. ACOG): the vagina is self-cleaning; if a product is used it should be
    <strong>external, unscented and pH-appropriate</strong>.</p>
    <table class="grid">
      <thead><tr><th>Claim</th><th>What it implies</th><th>Evidence</th><th>Verdict</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
    """


def _verdict_class(v):
    v = v.lower()
    if "reasonable" in v or "helpful" in v:
        return "ok"
    if "weak" in v or "often" in v or "unsub" in v:
        return "warn"
    if "discouraged" in v:
        return "bad"
    return "neutral"


def render_safety():
    cards = ""
    for s in sorted(D.SAFETY, key=lambda x: -x["severity"]):
        cards += f"""
        <div class="safety-card sev-{s['severity']}">
          <div class="safety-head">
            <span class="safety-topic">{esc(s['topic'])}</span>
            <span class="safety-level">{esc(s['level'])}</span>
          </div>
          <p>{esc(s['finding'])} {cite_links(s['cites'])}</p>
          <p class="muted"><strong>Status:</strong> {esc(s['status'])}</p>
        </div>"""
    reg = "".join(
        f"<li><strong>{esc(name)}:</strong> {esc(text)} {cite_links(c)}</li>"
        for name, text, c in D.REGULATION
    )
    return f"""
    <p>Safety debate centres on chemical exposure (PFAS, fragrance, talc), device risks (TSS) and
    practices (douching). Notably, a 2026 FDA study found heavy-metal <em>release</em> from tampons
    to be negligible, tempering 2024 headlines.</p>
    <div class="chart-box wide"><div id="chart-safety"></div></div>
    <div class="safety-grid">{cards}</div>
    <h3>Regulatory snapshot</h3>
    <ul class="clean">{reg}</ul>
    """


def render_disease():
    rows = "".join(
        f"""<tr>
          <td><strong>{esc(d['disease'])}</strong></td>
          <td>{esc(d['link'])} {cite_links(d['cites'])}</td>
          <td>{esc(d['downstream'])}</td>
        </tr>""" for d in D.DISEASE_LINKS
    )
    return f"""
    <p>Feminine-care products and practices intersect with several conditions. The strongest,
    most consistent evidence is for <strong>douching &rarr; bacterial vaginosis</strong> and its
    downstream harms; talc&ndash;ovarian-cancer remains contested.</p>
    <table class="grid">
      <thead><tr><th>Condition</th><th>Link to products / practices</th><th>Downstream impact</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
    """


def render_populations():
    # Ethnicity block
    e = D.ETHNICITY_BV
    eth_rows = "".join(
        f"<tr><td><strong>{esc(g)}</strong></td><td>{p}%</td><td>{esc(m)}</td></tr>"
        for g, p, m in zip(e["groups"], e["bv_prevalence_pct"], e["dominant_microbiome"])
    )
    pop_cards = "".join(
        f"""<div class="pop-card">
              <div class="pop-title">{esc(p['group'])}</div>
              <p>{esc(p['finding'])} {cite_links(p['cites'])}</p>
            </div>""" for p in D.SPECIAL_POPULATIONS
    )
    return f"""
    <h3>Ethnicity &amp; the vaginal microbiome</h3>
    <p>{esc(D.ETHNICITY_NOTES)} {cite_links(e['cites'])}</p>
    <div class="chart-row">
      <div class="chart-box"><div id="chart-eth"></div></div>
      <div class="chart-box">
        <table class="grid small">
          <thead><tr><th>Group</th><th>BV*</th><th>Typical microbiome</th></tr></thead>
          <tbody>{eth_rows}</tbody>
        </table>
        <div class="muted">*Illustrative US prevalence; varies by diagnostic definition and geography.</div>
      </div>
    </div>
    <h3>Special populations (incl. overweight / obesity)</h3>
    <div class="pop-grid">{pop_cards}</div>
    """


def render_market():
    brand_rows = "".join(
        f"""<tr><td><strong>{esc(name)}</strong></td><td>{esc(brands)}</td>
             <td>{esc(note)} {cite_links(c)}</td></tr>"""
        for name, brands, note, c in D.BRANDS
    )
    needs = "".join(
        f"<li><strong>{esc(n)}:</strong> {esc(desc)} {cite_links(c)}</li>"
        for n, desc, c in D.CONSUMER_NEEDS
    )
    trends = "".join(
        f"""<div class="trend-card"><div class="trend-title">{esc(t)}</div>
             <p>{esc(desc)} {cite_links(c)}</p></div>"""
        for t, desc, c in D.TRENDS
    )
    pp = "".join(
        f"""<div class="kpi"><div class="kpi-val">{esc(stat)}</div>
             <div class="kpi-label">{esc(desc)} {cite_links(c)}</div></div>"""
        for stat, desc, c in D.PERIOD_POVERTY
    )
    return f"""
    <h3>Major brands &amp; companies</h3>
    <table class="grid">
      <thead><tr><th>Company</th><th>Key brands</th><th>Position</th></tr></thead>
      <tbody>{brand_rows}</tbody>
    </table>
    <div class="two-col">
      <div>
        <h3>Main consumer needs</h3>
        <ul class="clean">{needs}</ul>
      </div>
      <div>
        <h3>Where the market is heading</h3>
        <div class="trend-grid">{trends}</div>
      </div>
    </div>
    <h3>Global equity &amp; period poverty</h3>
    <div class="kpi-grid">{pp}</div>
    """


def render_gaps():
    cards = "".join(
        f"""<div class="gap-card"><div class="gap-title">{esc(t)}</div>
             <p>{esc(desc)} {cite_links(c)}</p></div>"""
        for t, desc, c in D.GAPS
    )
    return f"""
    <p>Despite the market's size, the underlying science is under-resourced. The biggest opportunities
    sit at the intersection of <strong>funding, diagnostics, diversity and transparency</strong>.</p>
    <div class="gap-grid">{cards}</div>
    """


def render_references():
    rows = ""
    for k, meta in D.REFERENCES.items():
        n = REF_INDEX[k]
        rows += f"""<li id="ref-{k}" class="ref-item">
          <span class="ref-num">[{n}]</span>
          <span class="ref-body"><strong>{esc(meta['title'])}</strong>.
          <em>{esc(meta['source'])}</em>, {esc(meta['year'])}.
          <a href="{esc(meta['url'])}" target="_blank" rel="noopener">{esc(meta['url'])}</a></span>
        </li>"""
    return f"""
    <p>{len(D.REFERENCES)} sources. Type to filter by title, source or year.</p>
    <input id="ref-filter" class="filter" type="text" placeholder="Filter references..." oninput="filterRefs(this.value)">
    <ol class="refs" id="ref-list">{rows}</ol>
    """


# --- charts payload (consumed by Plotly on the client) ---------------------
def charts_payload():
    cats = sorted(D.CATEGORIES, key=lambda c: c["share"])
    return {
        "market": {
            "years": D.MARKET_SIZE["years"],
            "low": D.MARKET_SIZE["low"], "high": D.MARKET_SIZE["high"],
            "mid": D.MARKET_SIZE["mid"],
        },
        "region": {
            "labels": [k for k in D.REGIONAL_SHARE if k != "cites"],
            "values": [D.REGIONAL_SHARE[k] for k in D.REGIONAL_SHARE if k != "cites"],
        },
        "cats": {
            "names": [c["name"] for c in cats],
            "shares": [c["share"] for c in cats],
        },
        "eth": {
            "groups": D.ETHNICITY_BV["groups"],
            "bv": D.ETHNICITY_BV["bv_prevalence_pct"],
        },
        "safety": {
            "topics": [s["topic"] for s in sorted(D.SAFETY, key=lambda x: x["severity"])],
            "sev": [s["severity"] for s in sorted(D.SAFETY, key=lambda x: x["severity"])],
        },
    }


# --- page assembly ---------------------------------------------------------
TABS = [
    ("overview", "Overview", render_overview),
    ("categories", "Categories &amp; usage", render_categories),
    ("claims", "Claims vs evidence", render_claims),
    ("safety", "Safety", render_safety),
    ("disease", "Disease links", render_disease),
    ("populations", "Ethnicity &amp; populations", render_populations),
    ("market", "Market &amp; consumers", render_market),
    ("gaps", "Research gaps", render_gaps),
    ("references", "References", render_references),
]


def build():
    D.validate()  # fail fast on any orphan citation

    tab_buttons = "".join(
        f'<button class="tab-btn{" active" if i == 0 else ""}" data-tab="{tid}" '
        f'onclick="showTab(\'{tid}\')">{label}</button>'
        for i, (tid, label, _fn) in enumerate(TABS)
    )
    sections = "".join(
        f'<section id="tab-{tid}" class="tab-panel{" active" if i == 0 else ""}">'
        f'<h2>{label}</h2>{fn()}</section>'
        for i, (tid, label, fn) in enumerate(TABS)
    )

    payload = json.dumps(charts_payload())

    html_doc = TEMPLATE.format(
        title=esc(D.REPORT_TITLE),
        subtitle=esc(D.REPORT_SUBTITLE),
        date=D.REPORT_DATE.strftime("%B %d, %Y"),
        disclaimer=esc(D.DISCLAIMER),
        tabs=tab_buttons,
        sections=sections,
        payload=payload,
    )
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html_doc)
    return OUT


# --- the HTML/CSS/JS template ----------------------------------------------
# NOTE: literal CSS braces are doubled ({{ }}) because this is a str.format template.
TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<script src="https://cdn.plot.ly/plotly-2.30.0.min.js" charset="utf-8"></script>
<style>
  :root {{
    --plum:#7A4988; --rose:#C05780; --coral:#FF828B; --sand:#E7A977;
    --teal:#4C9F9C; --ink:#22202a; --muted:#6b6675; --line:#e7e3ee; --bg:#faf8fc;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
         color:var(--ink); background:var(--bg); line-height:1.55; }}
  header.hero {{ background:linear-gradient(135deg,var(--plum),var(--rose)); color:#fff; padding:34px 22px 26px; }}
  header.hero h1 {{ margin:0 0 6px; font-size:26px; }}
  header.hero p {{ margin:0; opacity:.95; max-width:900px; font-size:14px; }}
  .meta {{ margin-top:12px; font-size:12px; opacity:.9; }}
  .wrap {{ max-width:1080px; margin:0 auto; padding:0 18px 60px; }}
  .tabs {{ position:sticky; top:0; z-index:20; background:var(--bg); border-bottom:1px solid var(--line);
           display:flex; flex-wrap:wrap; gap:4px; padding:8px 0; }}
  .tab-btn {{ border:1px solid var(--line); background:#fff; color:var(--muted); padding:7px 12px;
              border-radius:20px; cursor:pointer; font-size:13px; transition:.15s; }}
  .tab-btn:hover {{ color:var(--plum); border-color:var(--plum); }}
  .tab-btn.active {{ background:var(--plum); color:#fff; border-color:var(--plum); }}
  .tab-panel {{ display:none; animation:fade .25s ease; }}
  .tab-panel.active {{ display:block; }}
  @keyframes fade {{ from {{ opacity:0; transform:translateY(4px);}} to {{opacity:1;transform:none;}} }}
  h2 {{ font-size:20px; margin:22px 0 10px; color:var(--plum); }}
  h3 {{ font-size:16px; margin:22px 0 8px; color:var(--rose); }}
  p.lead {{ font-size:15px; }}
  .muted {{ color:var(--muted); font-size:12.5px; }}
  a.cite {{ color:var(--rose); text-decoration:none; font-weight:600; padding:0 1px; }}
  a.cite:hover {{ text-decoration:underline; }}
  table.grid {{ width:100%; border-collapse:collapse; margin:12px 0; font-size:13px; background:#fff;
                border:1px solid var(--line); border-radius:8px; overflow:hidden; }}
  table.grid th {{ background:#f3eef8; text-align:left; padding:9px 10px; font-size:12px;
                   text-transform:uppercase; letter-spacing:.03em; color:var(--muted); }}
  table.grid td {{ padding:9px 10px; border-top:1px solid var(--line); vertical-align:top; }}
  table.grid.small {{ font-size:12px; }}
  .kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; margin:16px 0; }}
  .kpi {{ background:#fff; border:1px solid var(--line); border-left:4px solid var(--plum);
          border-radius:8px; padding:12px 14px; }}
  .kpi-val {{ font-size:20px; font-weight:700; color:var(--plum); }}
  .kpi-label {{ font-size:12px; color:var(--muted); margin-top:2px; }}
  .chart-row {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
  @media(max-width:760px) {{ .chart-row {{ grid-template-columns:1fr; }} }}
  .chart-box {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:8px; margin:10px 0; }}
  .chart-box.wide {{ width:100%; }}
  .badge {{ display:inline-block; padding:3px 9px; border-radius:20px; font-size:11.5px; font-weight:600; }}
  .badge-ok {{ background:#e3f4ec; color:#1f7a4d; }}
  .badge-warn {{ background:#fdf1dd; color:#9a6a13; }}
  .badge-bad {{ background:#fbe4e6; color:#a3283a; }}
  .badge-neutral {{ background:#eee; color:#555; }}
  .safety-grid,.pop-grid,.gap-grid,.trend-grid {{ display:grid; gap:12px;
      grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); margin:12px 0; }}
  .safety-card,.pop-card,.gap-card,.trend-card {{ background:#fff; border:1px solid var(--line);
      border-radius:8px; padding:12px 14px; }}
  .safety-card {{ border-top:4px solid var(--teal); }}
  .safety-card.sev-3 {{ border-top-color:var(--sand); }}
  .safety-card.sev-4 {{ border-top-color:var(--rose); }}
  .safety-card.sev-5 {{ border-top-color:#B23A48; }}
  .safety-head {{ display:flex; justify-content:space-between; align-items:baseline; gap:8px; }}
  .safety-topic {{ font-weight:700; }}
  .safety-level {{ font-size:11px; color:var(--muted); white-space:nowrap; }}
  .pop-title,.gap-title,.trend-title {{ font-weight:700; color:var(--plum); margin-bottom:4px; }}
  ul.clean {{ list-style:none; padding-left:0; }}
  ul.clean li {{ padding:6px 0; border-bottom:1px dashed var(--line); font-size:13.5px; }}
  .two-col {{ display:grid; grid-template-columns:1fr 1fr; gap:22px; }}
  @media(max-width:760px) {{ .two-col {{ grid-template-columns:1fr; }} }}
  .filter {{ width:100%; padding:9px 12px; border:1px solid var(--line); border-radius:8px; font-size:14px; margin:8px 0 14px; }}
  ol.refs {{ padding-left:0; list-style:none; counter-reset:none; }}
  li.ref-item {{ display:flex; gap:10px; padding:8px 0; border-bottom:1px solid var(--line); font-size:13px; }}
  .ref-num {{ color:var(--rose); font-weight:700; min-width:34px; }}
  li.ref-item a {{ color:var(--teal); word-break:break-all; }}
  li.ref-item:target {{ background:#fbeef4; border-radius:6px; }}
  footer {{ text-align:center; color:var(--muted); font-size:12px; padding:26px 12px; }}
  .disc {{ background:#fff7ea; border:1px solid #f0dfc0; color:#7a5a17; border-radius:8px;
           padding:10px 14px; font-size:12.5px; margin:14px 0; }}
</style>
</head>
<body>
<header class="hero">
  <h1>{title}</h1>
  <p>{subtitle}</p>
  <div class="meta">Compiled {date} &middot; interactive edition</div>
</header>
<div class="wrap">
  <div class="disc">{disclaimer}</div>
  <nav class="tabs">{tabs}</nav>
  {sections}
  <footer>Generated programmatically from a single validated dataset (data.py) &middot; {date}</footer>
</div>

<script>
  // Embedded, validated data payload used to draw all Plotly charts.
  const DATA = {payload};

  // --- tab switching -------------------------------------------------------
  function showTab(id) {{
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.getElementById('tab-' + id).classList.add('active');
    document.querySelector('.tab-btn[data-tab="' + id + '"]').classList.add('active');
    // Plotly needs a resize nudge when a hidden chart becomes visible.
    window.dispatchEvent(new Event('resize'));
    window.scrollTo({{top:0, behavior:'smooth'}});
  }}

  // --- reference live filter ----------------------------------------------
  function filterRefs(q) {{
    q = q.toLowerCase();
    document.querySelectorAll('#ref-list li').forEach(li => {{
      li.style.display = li.textContent.toLowerCase().includes(q) ? 'flex' : 'none';
    }});
  }}

  // --- Plotly theme helpers -----------------------------------------------
  const FONT = {{family:'Segoe UI, Helvetica, Arial, sans-serif', color:'#22202a'}};
  const COLORWAY = ['#7A4988','#C05780','#FF828B','#E7A977','#4C9F9C','#3D6A8A'];
  const baseLayout = extra => Object.assign({{
    font:FONT, colorway:COLORWAY, margin:{{t:46,r:16,b:44,l:56}},
    paper_bgcolor:'#fff', plot_bgcolor:'#fff', showlegend:false
  }}, extra || {{}});
  const CONFIG = {{responsive:true, displayModeBar:false}};

  // Market size: shaded band (high/low) + mid line.
  Plotly.newPlot('chart-market', [
    {{x:DATA.market.years, y:DATA.market.high, mode:'lines', line:{{width:0}}, hoverinfo:'skip', showlegend:false}},
    {{x:DATA.market.years, y:DATA.market.low, mode:'lines', fill:'tonexty',
      fillcolor:'rgba(122,73,136,0.15)', line:{{width:0}}, name:'Estimate range', hoverinfo:'skip'}},
    {{x:DATA.market.years, y:DATA.market.mid, mode:'lines+markers+text',
      text:DATA.market.mid.map(v => '$'+v+'B'), textposition:'top center',
      line:{{color:'#7A4988', width:3}}, marker:{{size:8}}, name:'Mid-point'}}
  ], baseLayout({{title:'Global market size (USD B)',
      xaxis:{{title:'Year', dtick:1}}, yaxis:{{title:'USD billion'}}}}), CONFIG);

  // Regional donut.
  Plotly.newPlot('chart-region', [{{
    type:'pie', hole:0.45, labels:DATA.region.labels, values:DATA.region.values,
    textinfo:'label+percent', textposition:'inside', insidetextorientation:'radial'
  }}], baseLayout({{title:'Regional value share (2024)'}}), CONFIG);

  // Category horizontal bars.
  Plotly.newPlot('chart-cats', [{{
    type:'bar', orientation:'h', x:DATA.cats.shares, y:DATA.cats.names,
    marker:{{color:DATA.cats.shares.map((_,i)=>COLORWAY[i%COLORWAY.length])}},
    text:DATA.cats.shares.map(v=>v+'%'), textposition:'auto'
  }}], baseLayout({{title:'Approx. revenue share by category',
      xaxis:{{title:'Share (%)'}}, margin:{{t:46,r:16,b:44,l:200}}}}), CONFIG);

  // Ethnicity BV bars.
  Plotly.newPlot('chart-eth', [{{
    type:'bar', x:DATA.eth.groups, y:DATA.eth.bv,
    marker:{{color:['#C05780','#E7A977','#7A4988']}},
    text:DATA.eth.bv.map(v=>v+'%'), textposition:'outside'
  }}], baseLayout({{title:'Illustrative BV prevalence by ethnicity (US)',
      yaxis:{{title:'BV prevalence (%)', range:[0, Math.max.apply(null,DATA.eth.bv)+12]}}}}), CONFIG);

  // Safety severity bars.
  const sevColors = {{1:'#4C9F9C',2:'#7FB27E',3:'#E7A977',4:'#C05780',5:'#B23A48'}};
  Plotly.newPlot('chart-safety', [{{
    type:'bar', orientation:'h', x:DATA.safety.sev, y:DATA.safety.topics,
    marker:{{color:DATA.safety.sev.map(s=>sevColors[s])}},
    text:DATA.safety.sev.map(v=>'level '+v), textposition:'auto'
  }}], baseLayout({{title:'Safety topics by heuristic concern level (1-5)',
      xaxis:{{title:'Concern level', range:[0,6]}}, margin:{{t:46,r:16,b:44,l:180}}}}), CONFIG);
</script>
</body>
</html>
"""


if __name__ == "__main__":
    path = build()
    size = os.path.getsize(path)
    print(f"Wrote interactive HTML report: {path} ({size/1024:.1f} KB)")

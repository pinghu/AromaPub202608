"""
build_html.py
Generates a self-contained interactive index.html (data embedded inline, so it
works offline via file://). Charts use Chart.js (CDN) with graceful degradation
to the always-present data tables.

Run:  python3 build_html.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "index.html")

DATA_JSON = json.dumps(data.as_dict(), ensure_ascii=False)

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>The Microbiome of the Female Intimate Area — Research Synthesis</title>
<!-- Local bundle first (works fully offline); CDN fallback if the asset is missing. -->
<script src="assets/chart.umd.min.js"></script>
<script>window.Chart||document.write('<scr'+'ipt src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"><\/scr'+'ipt>');</script>
<style>
  :root{
    --plum:#7b2d5e; --berry:#b23a72; --rose:#e07a9c; --blush:#f7e5ec;
    --teal:#2a9d8f; --amber:#e9a13b; --slate:#3d3a4b; --grey:#8a8594;
    --bg:#fbf7f9; --card:#ffffff; --ink:#2b2733; --line:#ecdfe6;
    --shadow:0 6px 24px rgba(123,45,94,.08);
  }
  *{box-sizing:border-box}
  html{scroll-behavior:smooth}
  body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
       color:var(--ink);background:var(--bg);line-height:1.55;font-size:15px}
  a{color:var(--berry)}
  header.hero{background:linear-gradient(135deg,var(--plum),var(--berry) 60%,var(--rose));
       color:#fff;padding:38px 22px 26px;box-shadow:var(--shadow)}
  .hero-wrap{max-width:1120px;margin:0 auto}
  .hero h1{margin:0 0 6px;font-size:30px;letter-spacing:.2px}
  .hero .sub{font-size:16px;opacity:.95;font-weight:400;max-width:820px}
  .hero .meta{margin-top:12px;font-size:13px;opacity:.9}
  .badges{margin-top:16px;display:flex;flex-wrap:wrap;gap:10px}
  .badge{background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.35);
       padding:8px 12px;border-radius:999px;font-size:13px;backdrop-filter:blur(3px)}
  .badge b{font-size:15px}
  nav.tabs{position:sticky;top:0;z-index:20;background:rgba(255,255,255,.96);
       backdrop-filter:blur(8px);border-bottom:1px solid var(--line);box-shadow:0 2px 10px rgba(0,0,0,.03)}
  .tabs-wrap{max-width:1120px;margin:0 auto;display:flex;gap:4px;overflow-x:auto;padding:6px 10px}
  .tabs button{border:0;background:transparent;color:var(--slate);font-weight:600;font-size:13.5px;
       padding:10px 12px;border-radius:8px;cursor:pointer;white-space:nowrap}
  .tabs button:hover{background:var(--blush)}
  .tabs button.active{background:var(--plum);color:#fff}
  main{max-width:1120px;margin:0 auto;padding:22px}
  section.panel{display:none;animation:fade .35s ease}
  section.panel.active{display:block}
  @keyframes fade{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
  h2.sec{font-size:23px;color:var(--plum);margin:6px 0 4px;border-left:5px solid var(--berry);padding-left:12px}
  p.lead{color:#5a5566;margin:6px 0 18px;max-width:900px}
  .grid{display:grid;gap:16px}
  .g2{grid-template-columns:repeat(2,1fr)}
  .g3{grid-template-columns:repeat(3,1fr)}
  .g4{grid-template-columns:repeat(4,1fr)}
  @media(max-width:860px){.g2,.g3,.g4{grid-template-columns:1fr}}
  .card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px;box-shadow:var(--shadow)}
  .card h3{margin:0 0 6px;color:var(--berry);font-size:16px}
  .card .sm{font-size:13.5px;color:#544f60}
  .stat{background:linear-gradient(135deg,#fff,#fdeef4);border:1px solid var(--line);border-radius:14px;padding:16px;text-align:center;box-shadow:var(--shadow)}
  .stat .n{font-size:30px;font-weight:800;color:var(--plum);line-height:1.1}
  .stat .l{font-size:12.5px;color:#5a5566;margin-top:6px}
  table{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;box-shadow:var(--shadow);font-size:13.5px}
  th{background:var(--plum);color:#fff;text-align:left;padding:10px 12px;font-size:13px}
  td{padding:9px 12px;border-top:1px solid var(--line);vertical-align:top}
  tr:nth-child(even) td{background:#fdf7fa}
  .pill{display:inline-block;padding:2px 9px;border-radius:999px;font-size:11.5px;font-weight:700;color:#fff}
  .chart-box{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px;box-shadow:var(--shadow)}
  .chart-box canvas{max-height:340px}
  .two{display:grid;grid-template-columns:1fr 1fr;gap:16px}
  @media(max-width:860px){.two{grid-template-columns:1fr}}
  .acc{background:#fff;border:1px solid var(--line);border-radius:12px;margin-bottom:10px;box-shadow:var(--shadow);overflow:hidden}
  .acc summary{cursor:pointer;padding:13px 16px;font-weight:700;color:var(--plum);list-style:none;display:flex;justify-content:space-between;align-items:center}
  .acc summary::-webkit-details-marker{display:none}
  .acc summary:after{content:"+";font-size:20px;color:var(--berry)}
  .acc[open] summary:after{content:"\2013"}
  .acc .body{padding:0 16px 14px;color:#4c4757}
  .chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:4px}
  .chip{background:var(--blush);color:var(--plum);border:1px solid var(--line);border-radius:999px;padding:2px 9px;font-size:11.5px;font-weight:700;text-decoration:none}
  .refsearch{width:100%;padding:11px 14px;border:1px solid var(--line);border-radius:10px;font-size:14px;margin-bottom:14px}
  .ref{background:#fff;border:1px solid var(--line);border-left:4px solid var(--berry);border-radius:10px;padding:10px 14px;margin-bottom:8px;box-shadow:var(--shadow)}
  .ref .id{font-weight:800;color:var(--plum);margin-right:6px}
  .ref a{word-break:break-all;font-size:12.5px}
  .note{font-size:12px;color:var(--grey);margin-top:8px}
  footer{max-width:1120px;margin:10px auto 40px;padding:18px 22px;color:var(--grey);font-size:12.5px;border-top:1px solid var(--line)}
  .li{background:#fff;border:1px solid var(--line);border-radius:10px;padding:11px 14px;margin-bottom:9px;box-shadow:var(--shadow)}
  .li b{color:var(--plum)}
  .tag{display:inline-block;background:var(--slate);color:#fff;border-radius:6px;font-size:11px;padding:2px 8px;margin-left:6px}
  .disclaimer{background:#fff5f8;border:1px solid var(--rose);border-radius:10px;padding:10px 14px;font-size:12.5px;color:#7a3350;margin-top:14px}
</style>
</head>
<body>
<header class="hero">
  <div class="hero-wrap">
    <h1 id="h-title"></h1>
    <div class="sub" id="h-sub"></div>
    <div class="meta" id="h-meta"></div>
    <div class="badges" id="h-badges"></div>
  </div>
</header>

<nav class="tabs"><div class="tabs-wrap" id="tabbar"></div></nav>

<main>
  <section class="panel active" id="tab-overview">
    <h2 class="sec">Executive overview</h2>
    <p class="lead" id="ov-scope"></p>
    <div class="grid g4" id="ov-stats"></div>
    <h3 style="color:var(--berry);margin-top:22px">The intimate area is several microbiomes, not one</h3>
    <p class="lead">Each niche has its own environment, characteristic community and clinical stakes.</p>
    <div class="grid g2" id="ov-niches"></div>
    <div class="disclaimer" id="ov-disc"></div>
  </section>

  <section class="panel" id="tab-cst">
    <h2 class="sec">Community State Types (CSTs)</h2>
    <p class="lead">Ravel's 2011 framework groups vaginal communities into five types. Four are dominated by a single protective <i>Lactobacillus</i>; CST&nbsp;IV is a diverse, low-<i>Lactobacillus</i> "molecular BV" state. Explore the distribution, the pH gradient, and full detail below.</p>
    <div class="two">
      <div class="chart-box"><canvas id="cstPie"></canvas></div>
      <div class="chart-box"><canvas id="cstPh"></canvas></div>
    </div>
    <p class="note" id="cst-note"></p>
    <div style="margin-top:16px" id="cst-table"></div>
  </section>

  <section class="panel" id="tab-learn">
    <h2 class="sec">Key learnings</h2>
    <p class="lead">Ten evidence-based takeaways that define the modern understanding of the female genital microbiome.</p>
    <div id="learn-list"></div>
  </section>

  <section class="panel" id="tab-cond">
    <h2 class="sec">Clinical conditions &amp; associations</h2>
    <p class="lead">Dysbiosis (low-<i>Lactobacillus</i>, CST&nbsp;IV) is a shared upstream risk factor across gynaecological, obstetric and infectious outcomes.</p>
    <div class="chart-box"><canvas id="condChart" style="max-height:420px"></canvas></div>
    <div style="margin-top:16px" id="cond-table"></div>
  </section>

  <section class="panel" id="tab-pop">
    <h2 class="sec">Populations specifically studied</h2>
    <p class="lead">Who the research has focused on — and why "normal" must be defined per population.</p>
    <div class="grid g2" id="pop-list"></div>
  </section>

  <section class="panel" id="tab-thx">
    <h2 class="sec">Therapeutics &amp; interventions</h2>
    <p class="lead">From standard antibiotics to live biotherapeutics and vaginal microbiota transplantation.</p>
    <div id="thx-table"></div>
  </section>

  <section class="panel" id="tab-people">
    <h2 class="sec">Key researchers &amp; groups</h2>
    <p class="lead">Leading investigators shaping the field.</p>
    <div class="grid g3" id="people-list"></div>
    <h3 style="color:var(--berry);margin-top:24px">Tools &amp; public resources</h3>
    <div class="grid g2" id="res-list"></div>
  </section>

  <section class="panel" id="tab-gaps">
    <h2 class="sec">Limitations, needs &amp; impact</h2>
    <div class="two">
      <div>
        <h3 style="color:var(--berry)">Limitations</h3>
        <div id="lim-list"></div>
      </div>
      <div>
        <h3 style="color:var(--berry)">Research needs / future directions</h3>
        <div id="need-list"></div>
      </div>
    </div>
    <h3 style="color:var(--berry);margin-top:20px">How this helps women's care</h3>
    <div class="grid g2" id="impact-list"></div>
  </section>

  <section class="panel" id="tab-refs">
    <h2 class="sec">References</h2>
    <p class="lead">Every claim is anchored to primary literature or a public resource. Type to filter by author, topic, journal or ID.</p>
    <input class="refsearch" id="refsearch" placeholder="Filter references (e.g. 'preterm', 'Ravel', 'HIV', 'R25')…"/>
    <div id="ref-list"></div>
  </section>
</main>

<footer id="foot"></footer>

<script id="payload" type="application/json">__DATA__</script>
<script>
const DATA = JSON.parse(document.getElementById('payload').textContent);
const $ = (s,el=document)=>el.querySelector(s);
const cE=(t,c,h)=>{const e=document.createElement(t);if(c)e.className=c;if(h!=null)e.innerHTML=h;return e;};
const riskColor=r=>({'Lowest':'#2a9d8f','Low':'#5bb37f','Intermediate / unstable':'#e9a13b',
  'Highest':'#b23a72'}[r]||'#8a8594');

/* ---- header ---- */
$('#h-title').textContent = DATA.meta.title;
$('#h-sub').textContent = DATA.meta.subtitle;
$('#h-meta').textContent = 'Compiled '+DATA.meta.date+'  •  research synthesis 2011–2026';
const badges=[['5','Community State Types'],['31','key references'],
  [DATA.researchers.length,'researchers profiled'],[DATA.conditions.length,'linked conditions']];
badges.forEach(b=>$('#h-badges').append(cE('div','badge','<b>'+b[0]+'</b> '+b[1])));

/* ---- tabs ---- */
const TABS=[['tab-overview','Overview'],['tab-cst','Community State Types'],['tab-learn','Key learnings'],
  ['tab-cond','Conditions'],['tab-pop','Populations'],['tab-thx','Therapeutics'],
  ['tab-people','Researchers & tools'],['tab-gaps','Limitations & needs'],['tab-refs','References']];
let charted={};
TABS.forEach((t,i)=>{
  const b=cE('button',i===0?'active':'',t[1]);
  b.onclick=()=>{
    document.querySelectorAll('.tabs button').forEach(x=>x.classList.remove('active'));
    document.querySelectorAll('.panel').forEach(x=>x.classList.remove('active'));
    b.classList.add('active');$('#'+t[0]).classList.add('active');
    window.scrollTo({top:0,behavior:'smooth'});
    if(t[0]==='tab-cst')drawCST();if(t[0]==='tab-cond')drawCond();
  };
  $('#tabbar').append(b);
});

/* ---- overview ---- */
$('#ov-scope').textContent=DATA.meta.scope;
$('#ov-disc').innerHTML='<b>Disclaimer.</b> '+DATA.meta.disclaimer;
const stats=[['~50%+','of BV recurs within 6–12 months after antibiotics'],
  ['~4×','higher HIV risk with dysbiotic communities (young African women)'],
  ['>3,000','women self-sampled in the Isala citizen-science catalogue'],
  ['pH<4.5','the protective acidity a healthy vagina maintains']];
stats.forEach(s=>$('#ov-stats').append(cE('div','stat','<div class="n">'+s[0]+'</div><div class="l">'+s[1]+'</div>')));
DATA.niches.forEach(n=>{
  const c=cE('div','card','<h3>'+n.niche+'</h3>'+
    '<div class="sm"><b>Environment:</b> '+n.environment+'</div>'+
    '<div class="sm"><b>Typical microbes:</b> '+n.typical_dominants+'</div>'+
    '<div class="sm" style="margin-top:6px">'+n.signature+' '+n.notes+'</div>');
  $('#ov-niches').append(c);
});

/* ---- CST table ---- */
function cstTable(){
  let h='<table><tr><th>CST</th><th>Dominant taxon</th><th>pH</th><th>Diversity</th><th>Risk</th><th>Implication</th></tr>';
  DATA.csts.forEach(c=>{h+='<tr><td><b>'+c.cst+'</b></td><td><i>'+c.dominant+'</i></td><td>'+c.ph+
    '</td><td>'+c.diversity+'</td><td><span class="pill" style="background:'+riskColor(c.risk)+'">'+c.risk+
    '</span></td><td>'+c.implication+'</td></tr>';});
  return h+'</table>';
}
$('#cst-table').innerHTML=cstTable();
$('#cst-note').textContent='Note: '+DATA.cst_prevalence_note;

function drawCST(){
  if(charted.cst||!window.Chart)return;charted.cst=true;
  const c=DATA.csts;
  new Chart($('#cstPie'),{type:'doughnut',
    data:{labels:c.map(x=>x.cst+' – '+x.dominant.replace('Lactobacillus','L.').split('(')[0].trim()),
      datasets:[{data:c.map(x=>x.prevalence_pct),
        backgroundColor:['#7b2d5e','#b23a72','#e9a13b','#8a8594','#e07a9c'],borderColor:'#fff',borderWidth:2}]},
    options:{plugins:{legend:{position:'bottom',labels:{boxWidth:12,font:{size:11}}},
      title:{display:true,text:'Illustrative CST distribution (reproductive age)',font:{size:13}}}}});
  const mid=s=>{s=s.replace('+','');const[a,b]=s.split('-').map(Number);return[(a+b)/2,a,b];};
  const m=c.map(x=>mid(x.ph));
  new Chart($('#cstPh'),{type:'bar',
    data:{labels:c.map(x=>x.cst),datasets:[{label:'Vaginal pH (range)',data:m.map(x=>x[0]),
      backgroundColor:['#7b2d5e','#b23a72','#e9a13b','#8a8594','#e07a9c'],
      borderColor:'#fff',borderWidth:1}]},
    options:{scales:{y:{min:3,max:6.2,title:{display:true,text:'pH'}}},
      plugins:{legend:{display:false},title:{display:true,text:'pH rises as Lactobacillus is lost (I→IV)',font:{size:13}}}}});
}

/* ---- key learnings ---- */
DATA.key_learnings.forEach(k=>{
  const d=cE('details','acc');
  d.innerHTML='<summary>'+k.title+'</summary><div class="body">'+linkRefs(k.text)+'</div>';
  $('#learn-list').append(d);
});

/* ---- conditions ---- */
function condTable(){
  let h='<table><tr><th>Condition</th><th>Microbiome driver</th><th>Key point</th><th>Refs</th></tr>';
  DATA.conditions.forEach(c=>{h+='<tr><td><b>'+c.condition+'</b></td><td>'+c.driver+'</td><td>'+c.metric+
    '</td><td>'+chipRefs(c.refs)+'</td></tr>';});
  return h+'</table>';
}
$('#cond-table').innerHTML=condTable();
function drawCond(){
  if(charted.cond||!window.Chart)return;charted.cond=true;
  const c=[...DATA.conditions].sort((a,b)=>a.signal-b.signal);
  const col=v=>({5:'#7b2d5e',4:'#b23a72',3:'#e07a9c',2:'#f2c4d6'}[v]);
  new Chart($('#condChart'),{type:'bar',
    data:{labels:c.map(x=>x.condition),datasets:[{label:'Association strength (illustrative)',
      data:c.map(x=>x.signal),backgroundColor:c.map(x=>col(x.signal)),borderColor:'#fff',borderWidth:1}]},
    options:{indexAxis:'y',scales:{x:{max:5.5,title:{display:true,text:'Relative strength / consistency of association'}}},
      plugins:{legend:{display:false},title:{display:true,text:'Conditions linked to vaginal dysbiosis',font:{size:14}}}}});
}

/* ---- populations ---- */
DATA.populations.forEach(p=>{
  const c=cE('div','card','<h3>'+p.group+'</h3>'+
    '<div class="sm"><b>Why it matters:</b> '+p.why+'</div>'+
    '<div class="sm" style="margin-top:6px"><b>Findings:</b> '+linkRefs(p.finding)+' '+chipRefs(p.refs)+'</div>');
  $('#pop-list').append(c);
});

/* ---- therapeutics ---- */
(function(){
  let h='<table><tr><th>Intervention</th><th>Status</th><th>Evidence</th><th>Refs</th></tr>';
  DATA.therapeutics.forEach(t=>{h+='<tr><td><b>'+t.intervention+'</b></td><td>'+t.status+'</td><td>'+t.evidence+
    '</td><td>'+chipRefs(t.refs)+'</td></tr>';});
  $('#thx-table').innerHTML=h+'</table>';
})();

/* ---- researchers + resources ---- */
DATA.researchers.forEach(r=>{
  const c=cE('div','card','<h3>'+r.name+'</h3>'+
    '<div class="sm" style="color:var(--grey)">'+r.affil+'</div>'+
    '<div class="sm" style="margin-top:6px">'+r.contrib+'</div>'+
    '<div class="chips">'+chipRefs(r.refs)+'</div>');
  $('#people-list').append(c);
});
DATA.resources.forEach(r=>{
  const c=cE('div','card','<h3>'+r.name+'</h3><div class="sm">'+r.what+'</div>'+
    '<div style="margin-top:8px"><a href="'+r.link+'" target="_blank" rel="noopener">'+r.link+'</a></div>');
  $('#res-list').append(c);
});

/* ---- limitations / needs / impact ---- */
DATA.limitations.forEach(l=>$('#lim-list').append(cE('div','li','<b>'+l.title+'.</b> '+linkRefs(l.text))));
DATA.needs.forEach(n=>$('#need-list').append(cE('div','li',linkRefs(n))));
DATA.impact.forEach(i=>$('#impact-list').append(cE('div','card','<h3>'+i.title+'</h3><div class="sm">'+linkRefs(i.text)+'</div>')));

/* ---- references + linking helpers ---- */
const REFMAP={};DATA.references.forEach(r=>REFMAP[r.id]=r);
function chipRefs(str){if(!str)return'';return (str.match(/R\d+/g)||[]).map(id=>
  '<a class="chip" href="#'+id+'" onclick="gotoRef(\''+id+'\')">'+id+'</a>').join(' ');}
function linkRefs(txt){return txt.replace(/\[(R\d+)\]/g,(m,id)=>
  '<a class="chip" href="#'+id+'" onclick="gotoRef(\''+id+'\')">'+id+'</a>');}
window.gotoRef=function(id){
  document.querySelectorAll('.tabs button').forEach(x=>x.classList.remove('active'));
  document.querySelectorAll('.panel').forEach(x=>x.classList.remove('active'));
  document.querySelectorAll('.tabs button')[8].classList.add('active');
  $('#tab-refs').classList.add('active');
  const el=document.getElementById(id);
  if(el){el.scrollIntoView({behavior:'smooth',block:'center'});
    el.style.transition='background .3s';el.style.background='#fdeef4';
    setTimeout(()=>el.style.background='#fff',1400);}
  return false;
};
function renderRefs(filter=''){
  const box=$('#ref-list');box.innerHTML='';const f=filter.toLowerCase();
  DATA.references.filter(r=>!f||(r.id+' '+r.citation).toLowerCase().includes(f)).forEach(r=>{
    const d=cE('div','ref');d.id=r.id;
    d.innerHTML='<span class="id">['+r.id+']</span>'+r.citation+'<br><a href="'+r.url+
      '" target="_blank" rel="noopener">'+r.url+'</a>';
    box.append(d);
  });
}
renderRefs();
$('#refsearch').addEventListener('input',e=>renderRefs(e.target.value));

$('#foot').innerHTML=DATA.meta.compiled+' · Interactive synthesis generated from <code>code/data.py</code>. '+
  'Educational use only; not medical advice. Charts: Chart.js. '+DATA.references.length+' references.';
</script>
</body>
</html>
"""

html = HTML.replace("__DATA__", DATA_JSON)
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write(html)
print("Wrote", os.path.realpath(OUT), f"({len(html)} bytes)")

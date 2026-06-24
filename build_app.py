"""
Build the offline ERG demo: a single self-contained HTML file.

Merges the parsed indexes (name/ID -> guide) and the parsed guide content into one
inline dataset, then emits erg.html with a fast plain-English + ID search UI.
Self-contained so it runs from file:// with no server (works offline on a phone too).
"""

import json, re
from pathlib import Path

blue   = json.loads(Path("erg_blue.json").read_text(encoding="utf-8"))
yellow = json.loads(Path("erg_yellow.json").read_text(encoding="utf-8"))
guides = json.loads(Path("erg_guides.json").read_text(encoding="utf-8"))
table1 = json.loads(Path("erg_table1.json").read_text(encoding="utf-8"))
firstaid = json.loads(Path("erg_firstaid.json").read_text(encoding="utf-8"))


def norm(s):
    return re.sub(r"\s+", " ", (s or "").casefold()).strip()

# Merge into materials keyed by (normalized name, guide). Collect the set of IDs,
# and keep the nicest original-cased name (prefer blue, the name-sorted index).
merged = {}
for src in (blue, yellow):
    for e in src:
        name, guide, idn = e.get("name"), e.get("guide_number"), e.get("id_number")
        if not name or not guide:
            continue
        key = (norm(name), guide)
        rec = merged.setdefault(key, {"name": name, "guide": guide, "ids": []})
        if idn and idn not in rec["ids"]:
            rec["ids"].append(idn)

materials = sorted(merged.values(), key=lambda r: norm(r["name"]))
for r in materials:
    r["ids"].sort()

guides_by_num = {g["guide_number"]: g for g in guides}

print(f"materials: {len(materials)}  guides: {len(guides)}")

# Hazard-class placard -> initial-response guide. Transcribed from the ERG 2024
# "Table of Markings, Labels and Placards and Initial Response Guide to Use On-Scene"
# (book pp. 8-9) by reading the rendered table, and cross-validated: each guide's
# parsed content matches its class theme. Use only when name/ID is unavailable.
PLACARDS = [
    {"cls": "1", "name": "Explosives", "color": "#e8820c", "items": [
        {"label": "Divisions 1.1, 1.2, 1.3, 1.5", "guide": "112"},
        {"label": "Divisions 1.4, 1.6", "guide": "114"},
    ]},
    {"cls": "2", "name": "Gases", "color": "#cf2a2a", "items": [
        {"label": "Flammable gas (2.1)", "guide": "118", "color": "#cf2a2a"},
        {"label": "Non-flammable gas (2.2)", "guide": "120", "color": "#2e9e6b"},
        {"label": "Oxygen", "guide": "122", "color": "#e0a800"},
        {"label": "Toxic / Inhalation hazard gas (2.3)", "guide": "123", "color": "#dddddd"},
    ]},
    {"cls": "3", "name": "Flammable liquids", "color": "#cf2a2a", "items": [
        {"label": "Flammable / Combustible liquid", "guide": "127"},
        {"label": "Gasoline / Fuel oil", "guide": "128"},
    ]},
    {"cls": "4", "name": "Flammable solids", "color": "#cf2a2a", "items": [
        {"label": "Flammable solid (4.1)", "guide": "134", "color": "#cf2a2a"},
        {"label": "Spontaneously combustible (4.2)", "guide": "136", "color": "#cf2a2a"},
        {"label": "Dangerous when wet (4.3)", "guide": "139", "color": "#1366c4"},
    ]},
    {"cls": "5", "name": "Oxidizers", "color": "#e0a800", "items": [
        {"label": "Oxidizer (5.1)", "guide": "143"},
        {"label": "Organic peroxide (5.2)", "guide": "148"},
    ]},
    {"cls": "6", "name": "Toxic & infectious", "color": "#dddddd", "items": [
        {"label": "Toxic / Poison (6.1)", "guide": "153"},
        {"label": "Infectious substance (6.2)", "guide": "158"},
    ]},
    {"cls": "7", "name": "Radioactive", "color": "#e0a800", "items": [
        {"label": "Radioactive", "guide": "163"},
    ]},
    {"cls": "8", "name": "Corrosive", "color": "#222222", "items": [
        {"label": "Corrosive", "guide": "153"},
    ]},
    {"cls": "9", "name": "Miscellaneous", "color": "#555555", "items": [
        {"label": "Miscellaneous dangerous goods", "guide": "171"},
        {"label": "Lithium metal batteries (UN3090, UN3091)", "guide": "138"},
        {"label": "Lithium ion batteries (UN3480, UN3481)", "guide": "147"},
    ]},
    {"cls": "?", "name": "Unidentified", "color": "#cf2a2a", "items": [
        {"label": "DANGER / DANGEROUS / mixed load", "guide": "111"},
    ]},
]

DATA = {"materials": materials, "guides": guides_by_num, "table1": table1,
        "placards": PLACARDS, "firstaid": firstaid}
data_json = json.dumps(DATA, separators=(",", ":"), ensure_ascii=False)

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
<title>ERG 2024 Quick Lookup</title>
<link rel="manifest" href="manifest.json">
<meta name="theme-color" content="#13151a">
<link rel="icon" href="icon-192.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<meta name="apple-mobile-web-app-title" content="ERG 2024">
<style>
  :root { --bg:#13151a; --panel:#1c1f26; --line:#2b2f38; --txt:#e8eaed;
          --muted:#9aa0aa; --org:#ff7a18; --orgdim:#3a2410; --blue:#5aa9ff;
          --grn:#39d353; --grndim:#0f2417; }
  /* High-VIS: high-contrast light theme + larger, bolder text for field/daylight readability */
  body.hivis { --bg:#ffffff; --panel:#ffffff; --line:#000000; --txt:#000000;
               --muted:#1c1c1c; --org:#c43c00; --orgdim:#ffe0cc; --blue:#003a99;
               --grn:#0a6d27; --grndim:#d2f5d9; font-size:19px; }
  body.hivis #q { border-width:2px; font-weight:600; }
  body.hivis .gpill, body.hivis .tih, body.hivis .ref, body.hivis .green,
  body.hivis .seg, body.hivis .modalcard, body.hivis .hbtn { border-width:2px; }
  body.hivis .row { border-bottom-width:2px; }
  body.hivis .nm { font-weight:800; }
  body.hivis .sec { font-size:17px; }
  body.hivis .txt, body.hivis .hint, body.hivis .t1note, body.hivis .fine,
  body.hivis .meta, body.hivis .ref .sub2 { color:#1c1c1c; }
  body.hivis table.t1 th { background:rgba(10,109,39,.14); }
  * { box-sizing:border-box; }
  html,body { margin:0; height:100%; background:var(--bg); color:var(--txt);
              font:16px/1.5 system-ui,Segoe UI,Roboto,sans-serif; }
  header { position:sticky; top:0; z-index:5; background:var(--bg);
           padding:12px 14px 8px; border-bottom:1px solid var(--line); }
  .hrow { display:flex; align-items:center; justify-content:space-between; gap:10px; }
  .hbtns { position:relative; flex:none; }
  .hbtn { background:transparent; color:var(--muted); border:1px solid var(--line);
          border-radius:8px; padding:4px 10px; font-size:12px; cursor:pointer; white-space:nowrap; }
  .menubtn { font-size:18px; line-height:1; padding:5px 11px; }
  .menu { position:absolute; right:0; top:calc(100% + 6px); display:flex; flex-direction:column;
          min-width:170px; background:var(--panel); border:1px solid var(--line); border-radius:10px;
          overflow:hidden; z-index:30; box-shadow:0 8px 24px rgba(0,0,0,.45); }
  .menu[hidden] { display:none; }
  .mi { background:transparent; color:var(--txt); border:none; border-top:1px solid var(--line);
        padding:13px 16px; text-align:left; font-size:15px; cursor:pointer; white-space:nowrap; }
  .mi:first-child { border-top:none; }
  .mi:hover { background:var(--orgdim); color:var(--org); }
  .hbtn:hover { color:var(--org); border-color:var(--org); }
  .modal { position:fixed; inset:0; z-index:20; background:rgba(0,0,0,.6);
           display:none; align-items:center; justify-content:center; padding:18px; }
  .modal:not([hidden]) { display:flex; }
  .modalcard { position:relative; max-width:460px; width:100%; max-height:85vh; overflow:auto;
               background:var(--panel); border:1px solid var(--line); border-top:3px solid var(--org);
               border-radius:14px; padding:22px 24px; }
  #faBody h2 { margin:0 0 4px; color:var(--org); font-size:18px; }
  #faBody .faref { color:var(--muted); font-size:12.5px; margin-bottom:8px; }
  #faBody ul { margin:6px 0; padding-left:20px; }
  #faBody ul.sub { margin:2px 0 8px; }
  #faBody li { margin:4px 0; }
  #faBody li.sub { color:var(--blue); list-style:none; position:relative; padding-left:14px; }
  #faBody li.sub::before { content:"\\2013"; position:absolute; left:0; }
  #faBody .fa-src { background:transparent; border:1px solid var(--org); color:var(--org);
                    border-radius:8px; padding:5px 11px; font-size:13px; cursor:pointer; margin-top:6px; }
  .modalcard h2 { margin:0 0 10px; color:var(--org); font-size:18px; }
  .modalcard p { margin:0 0 12px; }
  .modalcard .fine { color:var(--muted); font-size:13px; }
  .modalclose { position:absolute; top:8px; right:12px; background:none; border:none;
                color:var(--muted); font-size:24px; line-height:1; cursor:pointer; }
  .modalclose:hover { color:var(--txt); }
  .setrow { margin:14px 0; }
  .setlbl { font-weight:700; margin-bottom:4px; }
  .seg { display:flex; border:1px solid var(--line); border-radius:10px; overflow:hidden; }
  .seg button { flex:1; background:transparent; color:var(--txt); border:none;
                border-left:1px solid var(--line); padding:11px 8px; cursor:pointer; font-size:14px; }
  .seg button:first-child { border-left:none; }
  .seg button.on { background:var(--org); color:#000; font-weight:800; }
  .title { font-size:14px; color:var(--muted); letter-spacing:.5px; flex:1; min-width:0; padding-top:5px; }
  .title b { color:var(--org); }
  #q { width:100%; margin-top:8px; padding:14px 16px; font-size:18px;
       background:var(--panel); color:var(--txt); border:1px solid var(--line);
       border-radius:12px; outline:none; }
  #q:focus { border-color:var(--org); }
  .hint { color:var(--muted); font-size:12px; margin-top:6px; }
  main { display:flex; gap:0; height:calc(100% - 96px); }
  #leftcol { width:42%; max-width:460px; display:flex; flex-direction:column;
             border-right:1px solid var(--line); min-height:0; }
  #tabs { display:flex; border-bottom:1px solid var(--line); }
  #tabs .tab { flex:1; background:transparent; color:var(--muted); border:none;
               border-bottom:2px solid transparent; padding:10px 6px; font-size:13px;
               cursor:pointer; }
  #tabs .tab.active { color:var(--org); border-bottom-color:var(--org); }
  #results { flex:1; overflow:auto; min-height:0; }
  #guidewrap { flex:1; display:flex; flex-direction:column; min-height:0; }
  #guide { flex:1; overflow:auto; padding:18px 22px; }
  .backbtn { display:none; position:sticky; top:0; z-index:2; width:100%; text-align:left;
             background:var(--panel); color:var(--org); border:none;
             border-bottom:1px solid var(--line); padding:11px 16px; font-size:15px;
             font-weight:700; cursor:pointer; }
  .falink { background:var(--orgdim); color:var(--org); border:1px solid var(--org);
            border-radius:6px; padding:0 7px; font-size:12px; cursor:pointer; }
  .row { padding:11px 14px; border-bottom:1px solid var(--line); cursor:pointer; }
  .row:hover, .row.sel { background:var(--panel); }
  .row .nm { font-weight:600; }
  .row .meta { font-size:13px; color:var(--muted); margin-top:2px; }
  .gpill { display:inline-block; background:var(--orgdim); color:var(--org);
           border:1px solid var(--org); border-radius:6px; padding:0 7px;
           font-weight:700; font-size:12px; }
  .idpill { color:var(--blue); font-variant-numeric:tabular-nums; }
  .ghead { display:flex; align-items:baseline; gap:12px; flex-wrap:wrap;
           border-bottom:2px solid var(--org); padding-bottom:10px; margin-bottom:6px; }
  .ghead .num { font-size:30px; font-weight:800; color:var(--org); }
  .ghead .for { color:var(--muted); }
  .ref { display:flex; align-items:center; gap:8px; flex-wrap:wrap;
         background:var(--orgdim); border:1px solid var(--org); border-radius:10px;
         padding:9px 13px; margin:10px 0 4px; font-size:14px; }
  .ref .pg { font-size:17px; font-weight:800; color:var(--org); }
  .ref .sub2 { color:var(--muted); font-size:12.5px; }
  /* green Table 1 panel */
  .green { background:var(--grndim); border:1px solid var(--grn); border-radius:12px;
           padding:12px 14px; margin:12px 0 6px; }
  .green .ghd { color:var(--grn); font-weight:800; font-size:15px; margin-bottom:8px; }
  .t1entry { margin:8px 0; }
  .t1lbl { color:var(--grn); font-weight:700; font-size:13px; margin:6px 0 4px; }
  table.t1 { width:100%; border-collapse:collapse; font-size:13.5px; }
  table.t1 th, table.t1 td { border:1px solid var(--line); padding:6px 8px; text-align:left; vertical-align:top; }
  table.t1 th { color:var(--muted); font-weight:700; background:rgba(57,211,83,.08); }
  table.t1 td.lab { color:var(--muted); white-space:nowrap; }
  table.t1 td .v { font-weight:700; color:var(--txt); }
  .t1note { color:var(--muted); font-size:12px; margin-top:8px; }
  /* placard / hazard-class picker */
  .placards { max-width:620px; }
  .pcls { margin:14px 0 6px; }
  .pcls .ph { display:flex; align-items:center; gap:10px; margin-bottom:6px; }
  .pswatch { width:22px; height:22px; border:1px solid var(--line); transform:rotate(45deg); flex:none; }
  .pcls .pname { font-weight:800; }
  .pcls .pno { color:var(--muted); font-size:13px; }
  .pbtn { display:flex; justify-content:space-between; align-items:center; gap:10px;
          width:100%; text-align:left; background:var(--panel); color:var(--txt);
          border:1px solid var(--line); border-radius:9px; padding:9px 12px; margin:5px 0;
          cursor:pointer; font-size:14px; }
  .pbtn:hover { border-color:var(--org); }
  .pbtn .pg2 { background:var(--orgdim); color:var(--org); border:1px solid var(--org);
               border-radius:6px; padding:1px 8px; font-weight:800; font-size:13px; white-space:nowrap; }
  .tih { display:inline-block; background:var(--grndim); color:var(--grn);
         border:1px solid var(--grn); border-radius:5px; padding:0 5px; font-size:11px;
         font-weight:700; vertical-align:middle; }
  .sec { color:var(--org); font-weight:800; letter-spacing:.5px; margin:18px 0 4px;
         border-top:1px solid var(--line); padding-top:12px; }
  .sub { font-weight:700; color:var(--blue); margin:10px 0 2px; }
  ul.b { margin:4px 0 4px 0; padding-left:20px; }
  ul.b li { margin:3px 0; }
  .txt { margin:6px 0; color:#d6d9de; }
  .empty,.placeholder { color:var(--muted); padding:30px 14px; text-align:center; }
  mark { background:var(--org); color:#000; border-radius:3px; padding:0 1px; }
  footer { color:var(--muted); font-size:11px; padding:14px 22px; border-top:1px solid var(--line); }
  /* welcome backdrop */
  .welcome { position:relative; max-width:560px; margin:6px auto; }
  .welcome .wclose { position:absolute; top:-4px; right:-4px; background:transparent;
                     border:1px solid var(--line); border-radius:8px; color:var(--muted);
                     font-size:20px; line-height:1; padding:4px 10px; cursor:pointer; }
  .welcome .wclose:hover { color:var(--org); border-color:var(--org); }
  .welcome h1 { font-size:22px; margin:6px 0 2px; }
  .welcome h1 b { color:var(--org); }
  .welcome .lede { color:var(--muted); margin:0 0 16px; }
  .welcome ul.feat { list-style:none; padding:0; margin:0 0 18px; }
  .welcome ul.feat li { padding:7px 0 7px 26px; position:relative; }
  .welcome ul.feat li::before { content:"\\2713"; position:absolute; left:0; color:var(--org); font-weight:800; }
  .welcome .try { color:var(--muted); font-size:13px; margin-bottom:6px; }
  .chips { display:flex; flex-wrap:wrap; gap:8px; }
  .chip { background:var(--panel); border:1px solid var(--line); color:var(--txt);
          border-radius:18px; padding:7px 14px; font-size:14px; cursor:pointer; }
  .chip:hover { border-color:var(--org); color:var(--org); }
  /* star + source buttons */
  .ghead .grow { flex:1; }
  .favbtn { background:transparent; border:1px solid var(--line); border-radius:8px;
            color:var(--muted); font-size:18px; line-height:1; padding:5px 9px; cursor:pointer; }
  .favbtn.on { color:var(--org); border-color:var(--org); }
  .srcbtn { background:transparent; border:1px solid var(--org); color:var(--org);
            border-radius:8px; padding:5px 11px; font-size:13px; cursor:pointer; margin-left:auto; }
  .srcbtn:hover { background:var(--orgdim); }
  .star { color:var(--muted); margin-left:6px; }
  .star.on { color:var(--org); }
  @media (max-width:680px){
    .tagline{display:none;}
    main{flex-direction:column; height:auto;}
    #leftcol{width:100%; max-width:none; border-right:none; border-bottom:1px solid var(--line);}
    #guidewrap{min-height:70vh;}
    .backbtn{display:block;}
    /* show one screen at a time: list, or the open guide */
    main.view-guide #leftcol{display:none;}
    main:not(.view-guide) #guidewrap{display:none;}
  }
</style>
</head>
<body>
<header>
  <div class="hrow">
    <div class="title"><b>ERG 2024</b> Quick Lookup<span class="tagline"> &mdash; reference only, verify against the book</span></div>
    <div class="hbtns">
      <button class="hbtn menubtn" id="menuBtn" aria-label="Menu" title="Menu">&#9776;</button>
      <div id="menu" class="menu" hidden>
        <button class="mi" id="faBtn">First Aid</button>
        <button class="mi" id="placardBtn">Placard ID</button>
        <button class="mi" id="setBtn">Settings</button>
        <button class="mi" id="aboutBtn">About</button>
      </div>
    </div>
  </div>
  <input id="q" type="search" autocomplete="off" autocapitalize="off" spellcheck="false"
         placeholder="Type a material name or 4-digit UN/NA ID&hellip;" autofocus>
  <div class="hint">e.g. <i>chlorine</i>, <i>gasolne</i> (typos ok), <i>1075</i>, <i>propane</i></div>
</header>
<main>
  <div id="leftcol">
    <div id="tabs">
      <button class="tab active" data-tab="recent">Recent</button>
      <button class="tab" data-tab="fav">&#9733; Favorites</button>
    </div>
    <div id="results"></div>
  </div>
  <div id="guidewrap">
    <button id="backBtn" class="backbtn">&larr; Back to results</button>
    <div id="guide"></div>
  </div>
</main>

<div id="aboutOverlay" class="modal" hidden>
  <div class="modalcard" role="dialog" aria-label="About this tool">
    <button class="modalclose" aria-label="Close">&times;</button>
    <h2>About</h2>
    <p>Built by a part-time firefighter &amp; EMT as a side project &mdash; to give
       first responders more accessible ways to interact with the resources provided
       to us, with the goal of providing better care.</p>
    <p class="fine">This is a reference finder for the PHMSA 2024 Emergency Response
       Guidebook, not a source of response or medical advice. Always verify against
       the official ERG.</p>
  </div>
</div>

<div id="setOverlay" class="modal" hidden>
  <div class="modalcard" role="dialog" aria-label="Settings">
    <button class="modalclose" aria-label="Close">&times;</button>
    <h2>Settings</h2>
    <div class="setrow">
      <div class="setlbl">Distance units</div>
      <div class="seg" id="unitSeg">
        <button data-u="us">US (feet, miles)</button>
        <button data-u="metric">Metric (m, km)</button>
      </div>
      <div class="fine">Used for the Green Table 1 isolation &amp; protective-action distances.</div>
    </div>
    <div class="setrow">
      <div class="setlbl">Display</div>
      <div class="seg" id="themeSeg">
        <button data-t="normal">Normal</button>
        <button data-t="hivis">High&#8209;VIS</button>
      </div>
      <div class="fine">High&#8209;VIS uses a high&#8209;contrast, larger&#8209;text theme for daylight and accessibility.</div>
    </div>
  </div>
</div>

<div id="faOverlay" class="modal" hidden>
  <div class="modalcard" role="dialog" aria-label="General First Aid">
    <button class="modalclose" aria-label="Close">&times;</button>
    <div id="faBody"></div>
  </div>
</div>

<script>
const DATA = __DATA__;
const MAT = DATA.materials, GUIDES = DATA.guides;
const T1 = DATA.table1 || {};
const TIH = new Set(Object.keys(T1));   // IDs present in Green Table 1 == TIH materials
const PLACARDS = DATA.placards || [];
const FA = DATA.firstaid || {items:[]};
const mainEl = document.querySelector('main');
// On phones the list and guide stack; show one "screen" at a time.
function setMobileView(showGuide){ mainEl.classList.toggle('view-guide', showGuide); }
const qEl = document.getElementById('q');
const resEl = document.getElementById('results');
const gEl = document.getElementById('guide');
let curResults = [], selIdx = -1, lastQ = '';

const norm = s => (s||'').toLowerCase().replace(/\\s+/g,' ').trim();

// Lightweight fuzzy: is `q` a subsequence of `s`, and how tight?
function subseqScore(q, s){
  let i=0, gaps=0, last=-1;
  for(let j=0;j<s.length && i<q.length;j++){
    if(s[j]===q[i]){ if(last>=0) gaps += j-last-1; last=j; i++; }
  }
  if(i<q.length) return 0;
  return 1/(1+gaps);              // tighter run = higher
}

function scoreName(qn, name){
  const s = norm(name);
  if(s===qn) return 1000;
  if(s.startsWith(qn)) return 900 - s.length;
  if(new RegExp('\\\\b'+qn.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&')).test(s)) return 800 - s.length;
  if(s.includes(qn)) return 650 - s.indexOf(qn);
  const toks = qn.split(' ').filter(Boolean);
  if(toks.length>1 && toks.every(t=>s.includes(t))) return 500;
  const ss = subseqScore(qn.replace(/ /g,''), s.replace(/ /g,''));
  return ss>0 ? Math.round(300*ss) : 0;
}

function search(raw){
  const q = raw.trim();
  if(!q) return [];
  const out = [];
  if(/^\\d{2,4}$/.test(q)){            // ID search
    for(const m of MAT){
      let best=0;
      for(const id of m.ids){
        if(id===q) best=Math.max(best,1000);
        else if(id.startsWith(q)) best=Math.max(best,880);
        else if(id.includes(q)) best=Math.max(best,600);
      }
      if(best) out.push([best,m]);
    }
  } else {                              // name search
    const qn = norm(q);
    for(const m of MAT){
      const sc = scoreName(qn, m.name);
      if(sc>0) out.push([sc,m]);
    }
  }
  out.sort((a,b)=> b[0]-a[0] || a[1].name.localeCompare(b[1].name));
  const res = out.slice(0,40).map(x=>x[1]);
  // A 3-digit guide number (110-175) opens that guide directly.
  if(/^\\d{3}$/.test(q) && GUIDES[q]) res.unshift({name:'Guide '+q, guide:q, ids:[]});
  return res;
}

function hl(text, q){
  if(!q) return esc(text);
  const qn = q.trim().toLowerCase();
  const i = text.toLowerCase().indexOf(qn);
  if(i<0 || /^\\d+$/.test(qn) && !/^\\d/.test(text)) return esc(text);
  if(i<0) return esc(text);
  return esc(text.slice(0,i))+'<mark>'+esc(text.slice(i,i+qn.length))+'</mark>'+esc(text.slice(i+qn.length));
}
function esc(s){ return (s+'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])); }

const PDF_FILE = "ERG2024-Eng-Web-a.pdf";
const tabsEl = document.getElementById('tabs');
let activeTab = 'recent';
let listItems = [];   // items currently shown in the left list
let curMat = null;    // material currently open in the guide pane

// ---- storage: recents / favorites (degrades to in-memory if blocked) --------
const mem = {};
function lsGet(k){ try{ return JSON.parse(localStorage.getItem(k))||[]; }catch(e){ return mem[k]||[]; } }
function lsSet(k,v){ try{ localStorage.setItem(k, JSON.stringify(v)); }catch(e){ mem[k]=v; } }
function setFlag(k){ try{ localStorage.setItem(k,'1'); }catch(e){ mem[k]='1'; } }
function getFlag(k){ try{ return localStorage.getItem(k)==='1'; }catch(e){ return mem[k]==='1'; } }
function getStr(k){ try{ return localStorage.getItem(k); }catch(e){ return mem[k]||null; } }
function setStr(k,v){ try{ localStorage.setItem(k,v); }catch(e){ mem[k]=v; } }
let UNITS = getStr('erg_units') || 'us';      // 'us' (feet/miles) default, or 'metric'
let THEME = getStr('erg_theme') || 'normal';  // 'normal' or 'hivis'
const matKey = m => m.name+'|||'+m.guide;
const slim   = m => ({name:m.name, guide:m.guide, ids:m.ids||[]});
const getRecent = () => lsGet('erg_recent');
const getFav    = () => lsGet('erg_fav');
function addRecent(m){
  let r = getRecent().filter(x=>matKey(x)!==matKey(m));
  r.unshift(slim(m)); lsSet('erg_recent', r.slice(0,15));
}
const isFav = m => getFav().some(x=>matKey(x)===matKey(m));
function toggleFav(m){
  let f = getFav();
  f = isFav(m) ? f.filter(x=>matKey(x)!==matKey(m)) : [slim(m), ...f];
  lsSet('erg_fav', f);
}

// ---- left-list rendering ----------------------------------------------------
const isTIH = m => m.ids && m.ids.some(id=>TIH.has(id));
function rowHTML(m,i,sel){
  return `<div class="row${sel?' sel':''}" data-i="${i}">
    <div class="nm">${hl(m.name,lastQ)}${isFav(m)?' <span class="star on">\\u2605</span>':''}${isTIH(m)?' <span class="tih">TIH</span>':''}</div>
    <div class="meta"><span class="gpill">GUIDE ${esc(m.guide)}</span>
      ${m.ids&&m.ids.length?'&nbsp; <span class="idpill">ID '+m.ids.map(esc).join(', ')+'</span>':''}</div>
  </div>`;
}

// Green Table 1 panel for a material's IDs (initial isolation + protective action).
// Distances are stored as "30 m (100 ft)"; show the selected unit system only.
function fmtDist(v){
  if(v==null) return '\\u2014';
  const m = String(v).match(/^(.*?)\\s*\\(([^)]*)\\)\\s*$/);
  if(!m) return esc(v);                       // e.g. "Refer to Table 3"
  return esc((UNITS==='metric' ? m[1] : m[2]).trim());
}
function spillCol(v){ return '<span class="v">'+fmtDist(v)+'</span>'; }
function t1Table(e){
  const lg = e.large;
  const refer = (typeof lg === 'string');
  const cell = (sm, key) => `<tr><td class="lab">${sm}</td>`+
      `<td>${spillCol(e.small[key])}</td>`+
      `<td>${refer?(key==='isolate'?'<span class="v">'+esc(lg)+'</span>':''):spillCol(lg?lg[key]:null)}</td></tr>`;
  return `<table class="t1">
    <tr><th></th><th>Small spill</th><th>Large spill</th></tr>
    ${cell('First ISOLATE<br>(all directions)','isolate')}
    ${cell('Then PROTECT<br>downwind &mdash; DAY','protect_day')}
    ${cell('Then PROTECT<br>downwind &mdash; NIGHT','protect_night')}
  </table>`;
}
function renderT1(ids){
  if(!ids) return '';
  const entries = [];
  const seen = new Set();
  for(const id of ids){
    for(const e of (T1[id]||[])){
      const k = JSON.stringify(e);
      if(!seen.has(k)){ seen.add(k); entries.push(e); }
    }
  }
  if(!entries.length) return '';
  let h = '<div class="green"><div class="ghd">\\uD83D\\uDFE2 Initial Isolation &amp; Protective Action Distances &mdash; Green Table 1</div>';
  for(const e of entries){
    h += '<div class="t1entry">';
    if(e.label) h += '<div class="t1lbl">'+esc(e.label)+'</div>';
    h += t1Table(e);
    h += '</div>';
  }
  h += '<div class="t1note">Small spill = small package or small leak. Large spill = large package or many packages. '+
       '&ldquo;Refer to Table 3&rdquo; applies to large quantities of certain gases (see the green pages). '+
       'Distances are first-response guidance &mdash; verify on the ERG green pages.</div></div>';
  return h;
}
function renderResults(){
  if(!curResults.length){ resEl.innerHTML='<div class="empty">No match. Check spelling or try the UN/NA ID.</div>'; return; }
  listItems = curResults;
  resEl.innerHTML = curResults.map((m,i)=>rowHTML(m,i,i===selIdx)).join('');
}
function renderTabList(){
  const items = activeTab==='fav' ? getFav() : getRecent();
  listItems = items;
  if(!items.length){
    resEl.innerHTML = '<div class="empty">'+(activeTab==='fav'
      ? 'No favorites yet. Open a material and tap \\u2606 to save it here.'
      : 'Nothing here yet. Materials you open appear here for quick recall.')+'</div>';
    return;
  }
  resEl.innerHTML = items.map((m,i)=>rowHTML(m,i,false)).join('');
}
function renderLeft(){
  if(lastQ.trim()){ tabsEl.style.display='none'; renderResults(); }
  else { tabsEl.style.display='flex'; renderTabList(); }
}

// ---- welcome backdrop (default guide-pane state) ----------------------------
const PLACEHOLDER = '<div class="placeholder">Search a material above, or pick one from Recent / Favorites.</div>';
function showWelcome(){
  gEl.innerHTML = `
   <div class="welcome">
     <button class="wclose" id="welcomeClose" aria-label="Close" title="Close">&times;</button>
     <h1><b>ERG 2024</b> Quick Lookup</h1>
     <p class="lede">Find the right Emergency Response guide in seconds &mdash; faster than flipping the book.</p>
     <ul class="feat">
       <li>Search in plain English by material name &mdash; typos are OK.</li>
       <li>Or enter a 4-digit UN/NA ID straight off the placard.</li>
       <li>See the full official guide, with the exact book page to verify.</li>
       <li>Works fully offline. Star materials and revisit recents anytime.</li>
     </ul>
     <div class="try">Try one:</div>
     <div class="chips">
       <button class="chip" data-q="chlorine">chlorine</button>
       <button class="chip" data-q="1075">1075</button>
       <button class="chip" data-q="gasoline">gasoline</button>
       <button class="chip" data-q="ammonia">ammonia</button>
       <button class="chip" data-act="placard">Identify by placard</button>
     </div>
   </div>`;
}

function openMaterial(m){
  curMat = m;
  setFlag('erg_welcome_seen');
  renderGuide(m);
  addRecent(m);
  if(!lastQ.trim() && activeTab==='recent') renderTabList();
  setMobileView(true);
}
function openGuideFor(label, gn){ openMaterial({name:label, guide:gn, ids:[]}); }

// General First Aid (modal)
function renderFA(){
  const f = FA, items = f.items || [];
  let h = '<h2>'+esc(f.title||'General First Aid')+'</h2>'+
    '<div class="faref">Baseline guidance for hazmat incidents \\u2014 in addition to a guide\\u2019s own '+
    'First Aid. ERG 2024, book page '+esc(String(f.book_page||''))+'. Verify against the ERG; not a substitute for training.</div><ul>';
  let i=0;
  while(i<items.length){
    if(items[i].t==='bullet'){
      h += '<li>'+esc(items[i].x); i++;
      if(i<items.length && items[i].t==='sub'){
        h += '<ul class="sub">';
        while(i<items.length && items[i].t==='sub'){ h += '<li class="sub">'+esc(items[i].x)+'</li>'; i++; }
        h += '</ul>';
      }
      h += '</li>';
    } else { h += '<li class="sub">'+esc(items[i].x)+'</li>'; i++; }
  }
  h += '</ul>';
  if(f.pdf_page) h += '<button class="fa-src" data-page="'+esc(String(f.pdf_page))+'">View source page</button>';
  document.getElementById('faBody').innerHTML = h;
}

// Placard / hazard-class picker (renders into the guide pane).
function showPlacards(){
  setFlag('erg_welcome_seen');
  let h = '<div class="placards"><h1 style="font-size:20px;margin:4px 0">Identify by placard</h1>'+
    '<p class="lede">Use when the material can\\u2019t be identified by name or 4-digit ID. '+
    'Match the placard you see on scene, then open its guide. Based on the ERG Table of Placards '+
    '(book pp. 8\\u20139) \\u2014 verify there.</p>';
  for(const c of PLACARDS){
    h += '<div class="pcls"><div class="ph"><span class="pswatch" style="background:'+esc(c.color)+'"></span>'+
         '<span class="pname">'+esc(c.name)+'</span>'+
         (c.cls && c.cls!=='?' ? '<span class="pno">Class '+esc(c.cls)+'</span>' : '')+'</div>';
    for(const it of c.items){
      const col = it.color ? ' style="border-left:5px solid '+esc(it.color)+'"' : '';
      h += '<button class="pbtn"'+col+' data-guide="'+esc(it.guide)+'" data-label="'+esc(it.label)+'">'+
           '<span>'+esc(it.label)+'</span><span class="pg2">GUIDE '+esc(it.guide)+'</span></button>';
    }
    h += '</div>';
  }
  h += '<div class="t1note">Numbered placard or orange panel? Type the 4-digit ID in the search box \\u2014 that\\u2019s more specific.</div></div>';
  gEl.innerHTML = h; gEl.scrollTop = 0; curMat = null;
  setMobileView(true);
}

function renderGuide(m){
  const g = GUIDES[m.guide];
  if(!g){ gEl.innerHTML='<div class="placeholder">Guide '+esc(m.guide)+' not found.</div>'; return; }
  const fav = isFav(m);
  let html = `<div class="ghead"><span class="num">GUIDE ${esc(g.guide_number)}</span>`+
             `<span class="for">for <b>${esc(m.name)}</b>${m.ids&&m.ids.length?' &middot; ID '+m.ids.map(esc).join(', '):''}</span>`+
             `<span class="grow"></span>`+
             `<button class="favbtn${fav?' on':''}" id="favBtn" title="Save to favorites">${fav?'\\u2605':'\\u2606'}</button></div>`;
  const bp = (g.book_pages||[]), pp = (g.pdf_pages||[]);
  const bprange = bp.length? bp.join('\\u2013') : '?';
  html += `<div class="ref">\\uD83D\\uDCD6 <span>To verify in the book:</span> `+
          `<span class="pg">ERG 2024, ${bp.length>1?'pages':'page'} ${bprange}</span>`+
          `<span class="sub2">(orange Guides section${pp.length?` &middot; digital PDF p. ${pp.join('\\u2013')}`:''})</span>`+
          (pp.length?`<button class="srcbtn" id="srcBtn" data-page="${pp[0]}">View source page</button>`:'')+`</div>`;
  html += renderT1(m.ids);
  const faTag = s => /General First Aid/i.test(s) ? ' <button class="falink">View</button>' : '';
  let open=false;
  for(const it of g.items){
    if(it.t==='section'){ if(open){html+='</ul>';open=false;} html+='<div class="sec">'+esc(it.x)+'</div>'; }
    else if(it.t==='subhead'){ if(open){html+='</ul>';open=false;} html+='<div class="sub">'+esc(it.x)+'</div>'; }
    else if(it.t==='bullet'){ if(!open){html+='<ul class="b">';open=true;} html+='<li>'+esc(it.x)+faTag(it.x)+'</li>'; }
    else { if(open){html+='</ul>';open=false;} html+='<div class="txt">'+esc(it.x)+faTag(it.x)+'</div>'; }
  }
  if(open) html+='</ul>';
  html += '<footer>Source: PHMSA Emergency Response Guidebook 2024, Guide '+esc(g.guide_number)+
          '. Reference finder only &mdash; verify against the ERG. Not response or medical advice.</footer>';
  gEl.innerHTML = html;
  gEl.scrollTop = 0;
}

function select(i){
  if(i<0||i>=curResults.length) return;
  selIdx=i; renderResults();
  const sel=resEl.querySelector('.row.sel'); if(sel) sel.scrollIntoView({block:'nearest'});
  openMaterial(curResults[i]);
}

let t;
qEl.addEventListener('input', ()=>{
  setMobileView(false);              // typing returns to the results list on phones
  clearTimeout(t);
  t=setTimeout(()=>{
    lastQ=qEl.value; curResults=search(lastQ); selIdx=-1; renderLeft();
    if(lastQ.trim() && curResults.length===1) select(0);
  },60);
});
qEl.addEventListener('keydown', e=>{
  if(!lastQ.trim()) return;
  if(e.key==='ArrowDown'){ e.preventDefault(); select(Math.min(selIdx+1,curResults.length-1)); }
  else if(e.key==='ArrowUp'){ e.preventDefault(); select(Math.max(selIdx-1,0)); }
  else if(e.key==='Enter'){ e.preventDefault(); select(selIdx<0?0:selIdx); }
});

// left list clicks (search results OR recent/favorite items)
resEl.addEventListener('click', e=>{
  const r=e.target.closest('.row'); if(!r) return;
  const m=listItems[+r.dataset.i]; if(!m) return;
  if(lastQ.trim()) select(+r.dataset.i); else openMaterial(m);
});

// tab switching
tabsEl.addEventListener('click', e=>{
  const b=e.target.closest('.tab'); if(!b) return;
  activeTab=b.dataset.tab;
  tabsEl.querySelectorAll('.tab').forEach(x=>x.classList.toggle('active', x===b));
  renderTabList();
});

// guide-pane clicks: example chips, favorite toggle, view source page
gEl.addEventListener('click', e=>{
  if(e.target.closest('#welcomeClose')){ setFlag('erg_welcome_seen'); gEl.innerHTML=PLACEHOLDER; return; }
  if(e.target.closest('.falink')){ renderFA(); openModal('faOverlay'); return; }
  const pb=e.target.closest('.pbtn');
  if(pb){ openGuideFor(pb.dataset.label, pb.dataset.guide); return; }
  const chip=e.target.closest('.chip');
  if(chip){
    if(chip.dataset.act==='placard'){ showPlacards(); return; }
    setFlag('erg_welcome_seen'); qEl.value=chip.dataset.q; lastQ=qEl.value; curResults=search(lastQ); selIdx=-1; renderLeft(); if(curResults.length) select(0); return;
  }
  if(e.target.closest('#favBtn')){ if(curMat){ toggleFav(curMat); renderGuide(curMat); if(!lastQ.trim()) renderTabList(); } return; }
  const sb=e.target.closest('#srcBtn');
  if(sb){ window.open(PDF_FILE+'#page='+sb.dataset.page,'_blank'); }
});

// Modals (About / Settings) — shared open/close
function openModal(id){ document.getElementById(id).hidden=false; }
function closeModals(){ document.querySelectorAll('.modal').forEach(m=>m.hidden=true); }
document.getElementById('aboutBtn').addEventListener('click',()=>openModal('aboutOverlay'));
document.getElementById('setBtn').addEventListener('click',()=>{ syncSeg(); openModal('setOverlay'); });
// Header overflow menu
const menuEl = document.getElementById('menu');
const menuBtn = document.getElementById('menuBtn');
menuBtn.addEventListener('click', e => { e.stopPropagation(); menuEl.hidden = !menuEl.hidden; });
menuEl.addEventListener('click', e => { if(e.target.closest('.mi')) menuEl.hidden = true; });
document.addEventListener('click', e => {
  if(!menuEl.hidden && !e.target.closest('#menu') && !e.target.closest('#menuBtn')) menuEl.hidden = true;
});

document.getElementById('placardBtn').addEventListener('click',()=>{ qEl.value=''; lastQ=''; renderLeft(); showPlacards(); });
document.getElementById('faBtn').addEventListener('click',()=>{ renderFA(); openModal('faOverlay'); });
document.getElementById('faBody').addEventListener('click',e=>{ const b=e.target.closest('.fa-src'); if(b) window.open(PDF_FILE+'#page='+b.dataset.page,'_blank'); });
document.getElementById('backBtn').addEventListener('click',()=>{ setMobileView(false); window.scrollTo(0,0); });
document.querySelectorAll('.modal').forEach(ov=>{
  ov.addEventListener('click',e=>{ if(e.target===ov) ov.hidden=true; });
  const c=ov.querySelector('.modalclose'); if(c) c.addEventListener('click',()=>ov.hidden=true);
});
document.addEventListener('keydown',e=>{ if(e.key==='Escape'){ closeModals(); menuEl.hidden=true; } });

// Settings: distance units + display theme
function syncSeg(){
  document.querySelectorAll('#unitSeg button').forEach(b=>b.classList.toggle('on', b.dataset.u===UNITS));
  document.querySelectorAll('#themeSeg button').forEach(b=>b.classList.toggle('on', b.dataset.t===THEME));
}
function applyTheme(){ document.body.classList.toggle('hivis', THEME==='hivis'); }
document.getElementById('unitSeg').addEventListener('click',e=>{
  const b=e.target.closest('button'); if(!b) return;
  UNITS=b.dataset.u; setStr('erg_units',UNITS); syncSeg();
  if(curMat) renderGuide(curMat);              // refresh distances in place
});
document.getElementById('themeSeg').addEventListener('click',e=>{
  const b=e.target.closest('button'); if(!b) return;
  THEME=b.dataset.t; setStr('erg_theme',THEME); syncSeg(); applyTheme();
});

// initial state
applyTheme();
renderLeft();
if(getFlag('erg_welcome_seen')) gEl.innerHTML = PLACEHOLDER; else showWelcome();

// PWA: register service worker (HTTPS/localhost only; ignored on file://)
if('serviceWorker' in navigator){
  window.addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{}));
}
</script>
</body>
</html>
"""

Path("index.html").write_text(HTML.replace("__DATA__", data_json), encoding="utf-8")
print(f"Wrote index.html ({Path('index.html').stat().st_size/1024:.0f} KB)")

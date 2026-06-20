"""Web UI server for Vimi search."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse

_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Vimi Search</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github-dark.min.css"/>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#1a1a1a;color:#d4d4d4;font-family:'Segoe UI',system-ui,sans-serif;display:flex;height:100vh;overflow:hidden}
#sidebar{background:#252525;width:220px;min-width:180px;display:flex;flex-direction:column;border-right:1px solid #333;padding:16px 0}
#sidebar h1{color:#7c5cbf;font-size:1.2rem;padding:0 16px 16px;border-bottom:1px solid #333;margin-bottom:12px}
.tab-btn{background:none;border:none;color:#aaa;padding:10px 16px;text-align:left;cursor:pointer;font-size:.9rem;width:100%}
.tab-btn:hover{background:#2e2e2e;color:#fff}
.tab-btn.active{color:#7c5cbf;background:#2a2a3a;border-left:3px solid #7c5cbf}
#main{flex:1;display:flex;flex-direction:column;overflow:hidden}
#tab-search,#tab-graph{display:none;flex:1;flex-direction:column;overflow:hidden}
#tab-search.active,#tab-graph.active{display:flex}

/* ── Search tab ── */
#search-bar{padding:16px;border-bottom:1px solid #333;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
#search-bar select,#search-bar input{background:#2a2a2a;border:1px solid #444;color:#d4d4d4;border-radius:4px;padding:6px 10px;font-size:.9rem}
#search-bar input{flex:1;min-width:200px}
#search-bar button{background:#7c5cbf;border:none;color:#fff;padding:6px 14px;border-radius:4px;cursor:pointer;font-size:.9rem}
#search-bar button:hover{background:#9370db}
.mode-toggle{display:flex;gap:4px}
.mode-btn{background:#2a2a2a;border:1px solid #444;color:#aaa;padding:5px 10px;border-radius:4px;cursor:pointer;font-size:.8rem}
.mode-btn.active{background:#7c5cbf;color:#fff;border-color:#7c5cbf}
#results{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px}
.result-card{background:#252525;border:1px solid #333;border-radius:6px;transition:border-color .15s}
.result-card.open{border-color:#7c5cbf}
.card-top{padding:12px;cursor:pointer;border-radius:6px}
.card-top:hover{background:#2a2a2a}
.result-card.open .card-top{border-radius:6px 6px 0 0}
.result-header{display:flex;align-items:center;gap:8px;margin-bottom:6px}
.score-badge{background:#7c5cbf22;color:#7c5cbf;border:1px solid #7c5cbf44;border-radius:3px;padding:2px 6px;font-size:.75rem;font-weight:600}
.file-name{color:#e0e0e0;font-weight:600;font-size:.9rem}
.expand-icon{margin-left:auto;color:#555;font-size:1.2rem;transition:transform .2s;line-height:1;user-select:none;flex-shrink:0}
.result-card.open .expand-icon{transform:rotate(90deg);color:#7c5cbf}
.file-path{color:#777;font-size:.75rem;margin-bottom:6px}
.excerpt{font-size:.8rem;color:#aaa;white-space:pre-wrap;word-break:break-word;max-height:80px;overflow:hidden;border-top:1px solid #333;padding-top:6px}
.file-content{display:none;border-top:1px solid #333;padding:16px;max-height:65vh;overflow-y:auto;font-size:.85rem;line-height:1.7;color:#ccc}
.result-card.open .file-content{display:block}
mark.hit{background:#7c5cbf33;color:#c9b1ff;border-radius:2px;padding:0 2px;font-style:normal}
mark.first-hit{background:#7c5cbf88;color:#e8d8ff;outline:1px solid #9370db}
.file-content h1,.file-content h2,.file-content h3,.file-content h4{color:#e8e8e8;margin:1.2em 0 .4em;line-height:1.3}
.file-content h1{font-size:1.3rem;border-bottom:1px solid #333;padding-bottom:.3em}
.file-content h2{font-size:1.1rem;border-bottom:1px solid #2a2a2a;padding-bottom:.2em}
.file-content h3{font-size:1rem}
.file-content p{margin:.6em 0}
.file-content a{color:#9370db;text-decoration:none}
.file-content a:hover{text-decoration:underline}
.file-content code{background:#2a2a3a;color:#c9b1ff;padding:2px 6px;border-radius:3px;font-size:.82em;font-family:'Fira Code',monospace}
.file-content pre{background:#161622;border:1px solid #333;border-radius:6px;padding:14px;overflow-x:auto;margin:.8em 0}
.file-content pre code{background:none;padding:0;color:inherit;font-size:.82em}
.file-content blockquote{border-left:3px solid #7c5cbf;padding:.4em 0 .4em 14px;margin:.8em 0;color:#999;background:#1e1e2e}
.file-content ul,.file-content ol{padding-left:1.4em;margin:.5em 0}
.file-content li{margin:.2em 0}
.file-content strong{color:#e8e8e8}
.file-content hr{border:none;border-top:1px solid #333;margin:1.2em 0}
.file-content table{border-collapse:collapse;width:100%;margin:.8em 0;font-size:.82em}
.file-content th,.file-content td{border:1px solid #333;padding:6px 12px;text-align:left}
.file-content th{background:#252535;color:#e0e0e0}
.file-content tr:nth-child(even) td{background:#1e1e28}



/* ── Graph tab ── */
#graph-controls{padding:10px 16px;border-bottom:1px solid #333;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
#graph-project-sel{background:#2a2a2a;border:1px solid #444;color:#d4d4d4;border-radius:4px;padding:6px 10px;font-size:.9rem}
.graph-btn{background:#2a2a2a;border:1px solid #444;color:#d4d4d4;padding:5px 12px;border-radius:4px;cursor:pointer;font-size:.85rem}
.graph-btn:hover{background:#333;color:#fff}
.graph-btn.primary{background:#7c5cbf;border-color:#7c5cbf;color:#fff}
.graph-btn.primary:hover{background:#9370db}
#zoom-slider{width:120px;accent-color:#7c5cbf;cursor:pointer}
#zoom-label{font-size:.75rem;color:#777;min-width:36px}
#graph-container{flex:1;position:relative;overflow:hidden}
#graph-canvas{width:100%;height:100%;background:#141414}
#graph-panel{position:absolute;top:0;right:0;width:270px;height:100%;background:#1e1e2e;border-left:1px solid #333;padding:16px;overflow-y:auto;display:none}
#graph-panel.open{display:block}
#graph-panel h3{color:#7c5cbf;margin-bottom:10px;font-size:.95rem}
#graph-panel .node-path{font-size:.75rem;color:#777;word-break:break-all;margin-bottom:12px}
.bl-section{margin-top:10px}
.bl-label{font-size:.72rem;color:#777;text-transform:uppercase;letter-spacing:.05em;margin-bottom:6px}
#graph-panel ul{list-style:none}
#graph-panel li{padding:4px 0;color:#aaa;border-bottom:1px solid #222;font-size:.78rem;word-break:break-all;cursor:pointer}
#graph-panel li:hover{color:#7c5cbf}
.panel-close{margin-top:14px;background:none;border:1px solid #444;color:#aaa;padding:4px 12px;border-radius:4px;cursor:pointer;font-size:.8rem;width:100%}
.panel-close:hover{background:#333}
.link-dir{list-style:none;font-size:.68rem;color:#7c5cbf;letter-spacing:.05em;padding:8px 0 3px;margin-top:2px;border-top:1px solid #222;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;cursor:default}
.link-dir:first-child{border-top:none;padding-top:0}

.empty{color:#666;text-align:center;padding:40px;font-size:.9rem}

/* ── Modal (graph panel file viewer) ── */
#modal-overlay{display:none;position:fixed;inset:0;background:#0008;z-index:100;align-items:center;justify-content:center}
#modal-overlay.open{display:flex}
#modal{background:#1e1e2e;border:1px solid #444;border-radius:8px;width:80vw;max-width:960px;max-height:88vh;display:flex;flex-direction:column}
#modal-header{padding:12px 16px;border-bottom:1px solid #333;display:flex;justify-content:space-between;align-items:center;gap:8px}
#modal-title{color:#7c5cbf;font-size:.9rem;font-weight:600;word-break:break-all}
#modal-close{background:none;border:none;color:#aaa;font-size:1.2rem;cursor:pointer;flex-shrink:0}
#modal-body{flex:1;overflow-y:auto}
</style>
</head>
<body>
<div id="sidebar">
  <h1>Vimi</h1>
  <button class="tab-btn active" onclick="switchTab('search')">Search</button>
  <button class="tab-btn" onclick="switchTab('graph')">Graph</button>
</div>
<div id="main">

  <!-- Search tab -->
  <div id="tab-search" class="active">
    <div id="search-bar">
      <select id="project-sel"></select>
      <input id="q" type="text" placeholder="Search…" autocomplete="off"/>
      <div class="mode-toggle">
        <button class="mode-btn active" id="btn-semantic" onclick="setMode('semantic')">Semantic</button>
        <button class="mode-btn" id="btn-hybrid" onclick="setMode('hybrid')">Hybrid</button>
      </div>
      <button onclick="doSearch()">Search</button>
    </div>
    <div id="results"><div class="empty">Enter a query to search.</div></div>
  </div>

  <!-- Graph tab -->
  <div id="tab-graph">
    <div id="graph-controls">
      <select id="graph-project-sel"></select>
      <button class="graph-btn primary" onclick="loadGraph()">Load Graph</button>
      <div style="width:1px;height:20px;background:#333;margin:0 4px"></div>
      <button class="graph-btn" onclick="zoomOut()" title="Zoom out">−</button>
      <input type="range" id="zoom-slider" min="5" max="300" value="100"
             oninput="zoomToSlider(this.value)" title="Zoom"/>
      <button class="graph-btn" onclick="zoomIn()" title="Zoom in">+</button>
      <span id="zoom-label">100%</span>
      <button class="graph-btn" onclick="fitGraph()" title="Fit all nodes">Fit</button>
    </div>
    <div id="graph-container">
      <div id="graph-canvas"></div>
      <div id="graph-panel">
        <h3>File Info</h3>
        <div id="panel-name" style="font-weight:600;color:#e0e0e0;margin-bottom:4px;word-break:break-all"></div>
        <div id="panel-path" class="node-path"></div>
        <div class="bl-section">
          <div class="bl-label">Linked from (backlinks)</div>
          <ul id="panel-backlinks"></ul>
        </div>
        <div class="bl-section">
          <div class="bl-label">Links to</div>
          <ul id="panel-outlinks"></ul>
        </div>
        <button class="panel-close" onclick="document.getElementById('graph-panel').classList.remove('open')">Close</button>
      </div>
    </div>
  </div>
</div>

<!-- File viewer modal (used from graph panel) -->
<div id="modal-overlay" onclick="if(event.target===this)closeModal()">
  <div id="modal">
    <div id="modal-header">
      <span id="modal-title"></span>
      <button id="modal-close" onclick="closeModal()">✕</button>
    </div>
    <div id="modal-body" class="file-content" style="max-height:none;display:block;border:none;padding:20px"></div>
  </div>
</div>

<script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
<script>
let _mode = 'semantic';
let _debounce = null;
let _network = null;
let _graphData = null;
let _currentProject = '';

// ── Tab switching ──────────────────────────────────────────────────────────
function switchTab(tab) {
  document.querySelectorAll('.tab-btn').forEach((b,i) =>
    b.classList.toggle('active', ['search','graph'][i] === tab));
  document.getElementById('tab-search').classList.toggle('active', tab==='search');
  document.getElementById('tab-graph').classList.toggle('active', tab==='graph');
}

// ── Search ─────────────────────────────────────────────────────────────────
function setMode(m) {
  _mode = m;
  document.getElementById('btn-semantic').classList.toggle('active', m==='semantic');
  document.getElementById('btn-hybrid').classList.toggle('active', m==='hybrid');
  doSearch();
}

document.getElementById('q').addEventListener('keydown', e => { if(e.key==='Enter') doSearch(); });
document.getElementById('q').addEventListener('input', () => {
  clearTimeout(_debounce);
  _debounce = setTimeout(doSearch, 300);
});

async function doSearch() {
  const q = document.getElementById('q').value.trim();
  const project = document.getElementById('project-sel').value;
  const res = document.getElementById('results');
  if(!q) { res.innerHTML='<div class="empty">Enter a query to search.</div>'; return; }
  // Clear cached file content so new search gets fresh cards
  Object.keys(_loadedCards).forEach(k => delete _loadedCards[k]);
  res.innerHTML='<div class="empty">Searching…</div>';
  try {
    const r = await fetch(`/api/search?q=${encodeURIComponent(q)}&project=${encodeURIComponent(project)}&top=10&mode=${_mode}`);
    const d = await r.json();
    if(!d.hits||d.hits.length===0){res.innerHTML='<div class="empty">No results found.</div>';return;}
    res.innerHTML = d.hits.map((h,i) => {
      const pct = Math.round((h.score||0)*100);
      const fname = h.file.split('/').pop();
      const excerpt = h.text.substring(0,300).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
      const safeFile    = h.file.replace(/"/g,'&quot;');
      const safeProject = project.replace(/"/g,'&quot;');
      const safeQuery   = q.replace(/"/g,'&quot;');
      return `<div class="result-card" id="card-${i}">
        <div class="card-top" onclick="toggleCard(this)"
             data-idx="${i}" data-file="${safeFile}" data-project="${safeProject}" data-query="${safeQuery}">
          <div class="result-header">
            <span class="score-badge">${pct}%</span>
            <span class="file-name">${fname}</span>
            <span class="expand-icon">›</span>
          </div>
          <div class="file-path">${h.file}</div>
          <div class="excerpt">${excerpt}</div>
        </div>
        <div class="file-content" id="content-${i}"></div>
      </div>`;
    }).join('');
  } catch(e) { res.innerHTML=`<div class="empty">Error: ${e.message}</div>`; }
}

// ── Inline card expand/collapse ────────────────────────────────────────────
const _loadedCards = {};

async function toggleCard(el) {
  const top       = el.closest('.card-top');
  const idx       = top.dataset.idx;
  const rel       = top.dataset.file;
  const project   = top.dataset.project;
  const query     = top.dataset.query;
  const card      = document.getElementById(`card-${idx}`);
  const contentEl = document.getElementById(`content-${idx}`);
  const isOpen = card.classList.contains('open');

  if(isOpen) {
    card.classList.remove('open');
    return;
  }

  card.classList.add('open');

  // Already loaded – just scroll first hit into view
  if(_loadedCards[idx]) {
    scrollToFirstHit(contentEl);
    return;
  }

  try {
    const r = await fetch(`/api/file?path=${encodeURIComponent(rel)}&project=${encodeURIComponent(project)}`);
    if(!r.ok){ contentEl.innerHTML='<div class="empty" style="padding:20px">Could not load file.</div>'; return; }
    const d = await r.json();
    const ext = rel.split('.').pop().toLowerCase();

    if(ext === 'md') {
      contentEl.innerHTML = marked.parse(d.content);
      contentEl.querySelectorAll('pre code').forEach(el => hljs.highlightElement(el));
      highlightQuery(contentEl, query);
    } else {
      const pre = document.createElement('pre');
      const code = document.createElement('code');
      const langMap = {py:'python',ts:'typescript',tsx:'typescript',js:'javascript',
                       jsx:'javascript',sql:'sql',yaml:'yaml',yml:'yaml',
                       toml:'toml',json:'json',html:'html',css:'css',md:'markdown'};
      code.className = `language-${langMap[ext]||ext}`;
      code.textContent = d.content;
      pre.appendChild(code);
      contentEl.innerHTML = '';
      contentEl.appendChild(pre);
      hljs.highlightElement(code);
      highlightQuery(contentEl, query);
    }

    _loadedCards[idx] = true;
    scrollToFirstHit(contentEl);
  } catch(e) {
    contentEl.innerHTML = `<div class="empty" style="padding:20px">Error: ${e.message}</div>`;
  }
}

// ── Query highlight ────────────────────────────────────────────────────────
function highlightQuery(container, query) {
  if(!query) return;
  // Build terms: split on whitespace, filter short words
  const terms = [...new Set(
    query.toLowerCase().split(/\s+/).filter(t => t.length > 2)
  )];
  if(!terms.length) return;

  const pattern = new RegExp(`(${terms.map(escRe).join('|')})`, 'gi');

  // Walk only text nodes so we don't break HTML/code structure
  const walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT, {
    acceptNode(node) {
      const tag = node.parentElement?.tagName?.toUpperCase();
      // Skip script/style, but include code blocks
      if(tag === 'SCRIPT' || tag === 'STYLE') return NodeFilter.FILTER_REJECT;
      return NodeFilter.FILTER_ACCEPT;
    }
  });

  const hits = [];
  let node;
  while((node = walker.nextNode())) {
    if(pattern.test(node.textContent)) hits.push(node);
    pattern.lastIndex = 0;
  }

  hits.forEach(node => {
    const frag = document.createDocumentFragment();
    node.textContent.split(pattern).forEach((part, i) => {
      if(i % 2 === 1) {
        const m = document.createElement('mark');
        m.className = 'hit';
        m.textContent = part;
        frag.appendChild(m);
      } else if(part) {
        frag.appendChild(document.createTextNode(part));
      }
    });
    node.parentNode.replaceChild(frag, node);
  });

  // Mark the very first hit differently
  const first = container.querySelector('mark.hit');
  if(first) first.classList.add('first-hit');
}

function scrollToFirstHit(container) {
  requestAnimationFrame(() => {
    const first = container.querySelector('mark.first-hit');
    if(first) first.scrollIntoView({block:'center', behavior:'smooth'});
  });
}

function escRe(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// ── File viewer modal (used from graph panel) ──────────────────────────────
async function openFile(rel, project) {
  document.getElementById('modal-title').textContent = rel;
  document.getElementById('modal-body').innerHTML = '<div class="empty" style="padding:20px">Loading…</div>';
  document.getElementById('modal-overlay').classList.add('open');
  try {
    const r = await fetch(`/api/file?path=${encodeURIComponent(rel)}&project=${encodeURIComponent(project)}`);
    if(!r.ok){ document.getElementById('modal-body').innerHTML='<div class="empty" style="padding:20px">Could not load file.</div>'; return; }
    const d = await r.json();
    const ext = rel.split('.').pop().toLowerCase();
    const body = document.getElementById('modal-body');
    if(ext === 'md') {
      body.innerHTML = marked.parse(d.content);
      body.querySelectorAll('pre code').forEach(el => hljs.highlightElement(el));
    } else {
      const pre = document.createElement('pre');
      const code = document.createElement('code');
      const langMap = {py:'python',ts:'typescript',tsx:'typescript',js:'javascript',
                       jsx:'javascript',sql:'sql',yaml:'yaml',yml:'yaml',
                       toml:'toml',json:'json',html:'html',css:'css',md:'markdown'};
      code.className = `language-${langMap[ext]||ext}`;
      code.textContent = d.content;
      pre.appendChild(code);
      body.innerHTML = '';
      body.appendChild(pre);
      hljs.highlightElement(code);
    }
  } catch(e) {
    document.getElementById('modal-body').innerHTML = `<div class="empty" style="padding:20px">Error: ${e.message}</div>`;
  }
}

function closeModal() {
  document.getElementById('modal-overlay').classList.remove('open');
}
document.addEventListener('keydown', e => { if(e.key==='Escape') closeModal(); });

// ── Graph ──────────────────────────────────────────────────────────────────
async function loadProjects() {
  const r = await fetch('/api/projects');
  const d = await r.json();
  ['project-sel','graph-project-sel'].forEach(id => {
    const sel = document.getElementById(id);
    sel.innerHTML = d.projects.map(p=>`<option value="${p}">${p}</option>`).join('');
  });
  _currentProject = d.projects[0] || '';
}

async function loadGraph() {
  const project = document.getElementById('graph-project-sel').value;
  _currentProject = project;
  const container = document.getElementById('graph-canvas');
  container.innerHTML = '<div class="empty">Loading graph…</div>';
  document.getElementById('graph-panel').classList.remove('open');

  const r = await fetch(`/api/graph/${encodeURIComponent(project)}`);
  if(!r.ok){
    container.innerHTML = `<div class="empty">Graph not found.<br>Run: vimi graph &lt;path&gt; --name ${project}</div>`;
    return;
  }
  _graphData = await r.json();
  container.innerHTML = '';
  renderGraph(_graphData);
}

function nodeColor(ext) {
  const map = {
    '.md':   {background:'#4a2d7a', border:'#7c5cbf'},
    '.py':   {background:'#1e4a7a', border:'#3b82c4'},
    '.ts':   {background:'#1a4d3e', border:'#2e9e75'},
    '.tsx':  {background:'#1a4d3e', border:'#2e9e75'},
    '.js':   {background:'#4a3d1a', border:'#c49a1e'},
    '.jsx':  {background:'#4a3d1a', border:'#c49a1e'},
    '.sql':  {background:'#4a1a1a', border:'#c43b3b'},
    '.yaml': {background:'#2a2a4a', border:'#5a5ac4'},
    '.yml':  {background:'#2a2a4a', border:'#5a5ac4'},
  };
  return map[ext] || {background:'#333', border:'#666'};
}

function renderGraph(data) {
  const container = document.getElementById('graph-canvas');
  const nodes = new vis.DataSet(data.nodes.map(n => ({
    id: n.id,
    label: n.label,
    title: n.id,
    size: Math.max(8, Math.min(32, 8 + (n.size||0)/300)),
    color: nodeColor(n.ext||('.'+n.label.split('.').pop())),
    font: {color:'#ccc', size:10},
    borderWidth: 1,
  })));
  const edges = new vis.DataSet(data.edges.map(e => ({
    from: e.from, to: e.to,
    arrows: 'to',
    color: {color:'#444', highlight:'#7c5cbf'},
    width: 1,
    smooth: {type:'curvedCW', roundness:0.1},
  })));

  if(_network) _network.destroy();
  _network = new vis.Network(container, {nodes, edges}, {
    physics: {
      solver: 'forceAtlas2Based',
      forceAtlas2Based: {
        gravitationalConstant: -40,
        centralGravity: 0.015,  // pulls isolated nodes toward centre
        springLength: 120,
        springConstant: 0.08,
        damping: 0.4,
        avoidOverlap: 0.8,      // keeps nodes from stacking on top of each other
      },
      stabilization: {iterations: 250, fit: true},
    },
    interaction: {
      hover: true,
      tooltipDelay: 300,
      zoomView: false,   // disable default scroll zoom; we handle it ourselves
    },
  });

  // Gentle trackpad zoom — vis default is far too sensitive
  container.addEventListener('wheel', e => {
    e.preventDefault();
    e.stopPropagation();
    const factor = e.deltaY < 0 ? 1.12 : 0.89;
    const scale = Math.max(0.05, Math.min(8, _network.getScale() * factor));
    _network.moveTo({scale, animation: false});
    _syncSlider();
  }, {passive: false});

  _network.on('stabilizationFinished', () => {
    _network.fit({animation:{duration:400}});
    _syncSlider();
  });

  // Fallback fit in case stabilizationFinished doesn't fire (e.g. no physics needed)
  setTimeout(() => { if(_network) { _network.fit(); _syncSlider(); } }, 1500);

  _network.on('click', params => {
    if(!params.nodes.length) { document.getElementById('graph-panel').classList.remove('open'); return; }
    const id = params.nodes[0];
    const node = data.nodes.find(n => n.id === id);

    document.getElementById('panel-name').textContent = node ? node.label : id;
    document.getElementById('panel-path').textContent = id;

    renderLinkList([...(data.backlinks||{})[id]||[]].sort(), 'panel-backlinks');
    renderLinkList([...(data.edges||[]).filter(e=>e.from===id).map(e=>e.to)].sort(), 'panel-outlinks');
    document.getElementById('graph-panel').classList.add('open');
  });
}

// ── Link list renderer (grouped by directory) ─────────────────────────────
function renderLinkList(paths, ulId) {
  const ul = document.getElementById(ulId);
  if (!paths.length) {
    ul.innerHTML = '<li style="color:#555;cursor:default">None</li>';
    return;
  }
  // Group by parent directory, preserving sorted order
  const groups = {};
  for (const p of paths) {
    const slash = p.lastIndexOf('/');
    const dir   = slash >= 0 ? p.slice(0, slash) : '';
    const name  = slash >= 0 ? p.slice(slash + 1) : p;
    if (!groups[dir]) groups[dir] = [];
    groups[dir].push({full: p, name});
  }
  ul.innerHTML = Object.entries(groups).map(([dir, files]) =>
    `<li class="link-dir">${dir || '/'}</li>` +
    files.map(f =>
      `<li onclick="openFile(${JSON.stringify(f.full)},${JSON.stringify(_currentProject)})">${f.name}</li>`
    ).join('')
  ).join('');
}

// ── Zoom controls ──────────────────────────────────────────────────────────
function zoomIn()  { if(!_network) return; _network.moveTo({scale: _network.getScale()*1.25, animation:{duration:150}}); setTimeout(_syncSlider,160); }
function zoomOut() { if(!_network) return; _network.moveTo({scale: _network.getScale()*0.8,  animation:{duration:150}}); setTimeout(_syncSlider,160); }
function fitGraph(){ if(!_network) return; _network.fit({animation:{duration:300}}); setTimeout(_syncSlider,320); }
function zoomToSlider(v) {
  if(!_network) return;
  _network.moveTo({scale: v/100, animation: false});
  document.getElementById('zoom-label').textContent = v+'%';
}
function _syncSlider() {
  if(!_network) return;
  const v = Math.round(_network.getScale()*100);
  document.getElementById('zoom-slider').value = v;
  document.getElementById('zoom-label').textContent = v+'%';
}

// ── Boot ───────────────────────────────────────────────────────────────────
loadProjects();
</script>
</body>
</html>
"""

app = FastAPI(title="Vimi Search")


@app.get("/", response_class=HTMLResponse)
async def root():
    return _HTML


@app.get("/api/projects")
async def api_projects():
    from vimi_search.query import list_projects
    return {"projects": list_projects()}


@app.get("/api/search")
async def api_search(
    q: str = Query(...),
    project: str = Query(...),
    top: int = Query(5),
    mode: str = Query("semantic"),
):
    from vimi_search.query import search, search_hybrid
    try:
        hits = search_hybrid(q, project=project, top_k=top) if mode == "hybrid" \
               else search(q, project=project, top_k=top)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"hits": hits, "count": len(hits), "mode": mode}


@app.get("/api/graph/{project}")
async def api_graph(project: str):
    from vimi_search.graph import load_graph
    g = load_graph(project)
    if g is None:
        raise HTTPException(status_code=404, detail="Graph not found")
    return JSONResponse(g)


@app.get("/api/file")
async def api_file(path: str = Query(...), project: str = Query(...)):
    from pathlib import Path
    from vimi_search.graph import load_graph
    g = load_graph(project)
    if g is None:
        raise HTTPException(status_code=404, detail="Graph not found; run: vimi graph <path>")
    project_dir = Path(g["project_dir"])
    full = (project_dir / path).resolve()
    try:
        full.relative_to(project_dir)
    except ValueError:
        raise HTTPException(status_code=403, detail="Forbidden")
    if not full.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return {"content": full.read_text(errors="replace"), "path": path}


def serve(host: str = "127.0.0.1", port: int = 7070) -> None:
    import uvicorn
    print(f"Vimi UI → http://{host}:{port}")
    uvicorn.run(app, host=host, port=port)

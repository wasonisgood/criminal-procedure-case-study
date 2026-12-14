# -*- coding: utf-8 -*-
# Builds a single self-contained, mobile-first index.html from data/cases.json
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "cases.json")
OUT = os.path.join(HERE, "index.html")

TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>刑事訴訟法 實例題與概念解說</title>
<meta name="claude:search" content="刑事訴訟法期末複習網站，依林鈺雄《刑事訴訟法》上下冊整理，收錄48題實例題（上冊第1–7章、下冊第14–17章與第19章）。每題含題目、完整擬答、得分要點提醒與寫作 guide，並附各章概念解說，手機可直接練習。近似法律考題題庫或讀書筆記。">
<style>
  :root { --bg:#f5f4ef; --card:#ffffff; --ink:#1d2129; --muted:#6b7280; --line:#e4e4e7;
          --accent:#2b5797; --accent2:#7a3e9d; --ok:#17794a; --warn:#b26a00; --low:#8a1f1f; }
  * { box-sizing:border-box; }
  html { -webkit-text-size-adjust:100%; }
  body { margin:0; font-family:"PingFang TC","Microsoft JhengHei","Noto Sans TC",system-ui,sans-serif;
         background:var(--bg); color:var(--ink); font-size:16px; line-height:1.75; }
  a { color:var(--accent); }
  .top { position:sticky; top:0; z-index:10; background:#fff; border-bottom:1px solid var(--line); padding:12px 14px 10px; }
  .brand { font-size:18px; font-weight:700; margin:0; line-height:1.3; }
  .sub { font-size:12.5px; color:var(--muted); margin-top:2px; }
  .seg { display:flex; gap:8px; margin-top:10px; }
  .seg button { flex:1; border:1px solid var(--line); background:#fff; border-radius:10px; padding:10px 6px; font:inherit; font-size:15px; color:var(--ink); cursor:pointer; }
  .seg button.on { background:var(--accent); border-color:var(--accent); color:#fff; font-weight:600; }
  .ctrl { display:flex; gap:8px; margin-top:8px; }
  .ctrl select, .ctrl input { font:inherit; font-size:15px; padding:9px 10px; border:1px solid var(--line); border-radius:10px; background:#fff; min-width:0; }
  .ctrl select { flex:1.1; } .ctrl input { flex:1; }
  body[data-view="study"] .top { display:none; }
  main { max-width:720px; margin:0 auto; padding:14px 14px 96px; }
  h2 { font-size:17px; margin:22px 0 10px; border-left:4px solid var(--accent); padding-left:10px; line-height:1.4; }
  .count { font-size:13px; color:var(--muted); margin:2px 0 6px; }
  .notice { background:#fff8e6; border:1px solid #f1dca3; border-radius:10px; padding:10px 14px; font-size:14px; margin:8px 0 12px; }

  /* list cards */
  .item { display:block; background:var(--card); border:1px solid var(--line); border-radius:14px; padding:14px 15px; margin-bottom:10px; text-decoration:none; color:inherit; }
  .item:active { background:#eef3fb; }
  .it-top { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
  .it-title { font-size:17px; font-weight:700; margin-top:4px; line-height:1.45; }
  .it-issues { margin-top:4px; }
  .it-go { font-size:13px; color:var(--accent); margin-top:6px; font-weight:600; }
  .cid { color:var(--accent2); font-weight:700; font-size:14px; }
  .badge { display:inline-block; font-size:12px; border-radius:6px; padding:1px 8px; color:#fff; line-height:1.6; }
  .b-ok { background:var(--ok); } .b-part { background:var(--warn); } .b-low { background:var(--low); }
  .kw { display:inline-block; font-size:13px; background:#f0f2f5; color:#374151; border-radius:8px; padding:2px 9px; margin:3px 4px 3px 0; }
  .foot { font-size:12.5px; color:var(--muted); margin:24px 4px 0; }

  /* concepts */
  .concept { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px 14px; margin-bottom:10px; }
  .concept .hd { font-weight:700; }
  .concept .pgl { font-size:12px; color:var(--muted); margin-bottom:4px; }
  .concept p { margin:4px 0 6px; }

  /* study view */
  body[data-view="study"] .seg, body[data-view="study"] .ctrl { display:none; }
  .shead { position:sticky; top:0; z-index:10; background:#fff; border-bottom:1px solid var(--line); margin:-14px -14px 14px; padding:10px 14px 0; }
  .back { font-size:15px; text-decoration:none; font-weight:600; }
  .stitle { font-size:17px; font-weight:700; margin:4px 0 8px; line-height:1.45; }
  .ptabs { display:grid; grid-template-columns:repeat(3,1fr); }
  .ptab { text-align:center; text-decoration:none; color:var(--muted); font-size:15px; padding:10px 4px 9px; border-bottom:3px solid transparent; }
  .ptab.on { color:var(--accent); border-bottom-color:var(--accent); font-weight:700; }
  .label { font-size:13px; font-weight:700; color:var(--muted); margin:16px 0 6px; letter-spacing:.02em; }
  .label:first-child { margin-top:4px; }
  .facts { background:#fafafa; border:1px dashed #cfd4da; border-radius:10px; padding:12px 14px; }
  .qs { margin:4px 0 0; padding-left:22px; }
  .qs li { margin:6px 0; }
  .muted { color:var(--muted); font-size:14px; }
  .answer { background:#fff; border:1px solid var(--line); border-radius:14px; padding:16px 16px 4px; }
  .answer p { margin:0 0 14px; font-size:16.5px; }
  .notice-s { font-size:13.5px; color:#7a5200; background:#fff8e6; border-radius:10px; padding:8px 12px; margin-bottom:12px; }
  .box { border-radius:14px; padding:14px 16px; margin:0 0 14px; }
  .box h3 { margin:0 0 8px; font-size:16px; }
  .box p { margin:0; }
  .keyb { background:#fff8e6; border:1px solid #f1dca3; }
  .keyb ul { margin:0; padding-left:20px; }
  .keyb li { margin:6px 0; }
  .guide { background:#eef4ff; border:1px solid #d6e4ff; white-space:pre-line; }
  .tipb { background:#eefbf3; border:1px solid #bfe8d0; }
  .refs { margin:4px 0 0; padding-left:20px; font-size:14.5px; }

  .bnav { position:fixed; left:0; right:0; bottom:0; z-index:10; background:#fff; border-top:1px solid var(--line);
          display:flex; align-items:center; justify-content:space-between; padding:8px 12px calc(8px + env(safe-area-inset-bottom)); }
  .bnav a, .bnav .dis { font-size:15px; font-weight:600; text-decoration:none; padding:10px 12px; border-radius:10px; }
  .bnav a { background:var(--accent); color:#fff; }
  .bnav .dis { background:#eceef1; color:#9aa1ab; }
  .bnav .pos { font-size:14px; color:var(--muted); }
  @media (min-width:720px) { .stitle { font-size:19px; } .answer p { font-size:17px; } }
</style>
</head>
<body data-view="list">

<header class="top">
  <h1 class="brand">刑事訴訟法 實例題與概念解說</h1>
  <div class="sub">林鈺雄《刑事訴訟法》（第12版）｜期末範圍：上冊第1–7章、下冊第14–17章與第19章</div>
  <div class="seg">
    <button type="button" data-tab="cases" class="on" onclick="setTab('cases')">實例題</button>
    <button type="button" data-tab="concepts" onclick="setTab('concepts')">概念解說</button>
  </div>
  <div class="ctrl">
    <select id="chSel" onchange="S.ch=this.value; route();" aria-label="章節篩選"></select>
    <input id="q" type="search" placeholder="搜尋題目、爭點…" oninput="S.q=this.value; route();" aria-label="搜尋">
  </div>
</header>

<main id="content"></main>

<script>
const DATA = __DATA__;
const CH = DATA.chapters;
const CH_BY_ID = Object.fromEntries(CH.map(c => [c.id, c]));
const PANES = ["題目", "完整擬答", "要點・寫作"];
const S = { tab: "cases", ch: "all", q: "" };
const $ = id => document.getElementById(id);

function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, m => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[m])); }
function conf(c) {
  if (c === "書中段落可對應") return ["b-ok", "書中段落可對應"];
  if (c === "部分對應") return ["b-part", "部分對應"];
  return ["b-low", "補充・待對照"];
}
function notice(t) { return `<div class="notice">${esc(t)}</div>`; }
function caseText(c) {
  return [c.id, c.title, c.facts, ...(c.issues || []), ...(c.questions || []),
          ...(c.model_answer || []), ...(c.key_points || [])].join(" ").toLowerCase();
}

function buildChSelect() {
  const opt = c => `<option value="${c.id}">第${c.chapter}章 ${esc(c.title)}</option>`;
  $("chSel").innerHTML = `<option value="all">全部章節</option>` +
    `<optgroup label="上冊">${CH.filter(c => c.part === "上冊").map(opt).join("")}</optgroup>` +
    `<optgroup label="下冊">${CH.filter(c => c.part === "下冊").map(opt).join("")}</optgroup>`;
  $("chSel").value = S.ch;
}

function setTab(t) {
  S.tab = t;
  location.hash = "#/";
  route();
}

function caseItem(c) {
  const [cls, txt] = conf(c.confidence);
  return `<a class="item" href="#/case/${encodeURIComponent(c.id)}/0">
    <div class="it-top"><span class="cid">${esc(c.id)}</span><span class="badge ${cls}">${txt}</span></div>
    <div class="it-title">${esc(c.title)}</div>
    <div class="it-issues">${(c.issues || []).slice(0, 4).map(i => `<span class="kw">${esc(i)}</span>`).join("")}</div>
    <div class="it-go">題目 · 完整擬答 · 要點與寫作 →</div>
  </a>`;
}

function renderList() {
  document.body.dataset.view = "list";
  document.querySelectorAll(".seg button").forEach(b => b.classList.toggle("on", b.dataset.tab === S.tab));
  const q = S.q.trim().toLowerCase();
  let html = "";
  if (S.tab === "concepts") {
    CH.filter(ch => S.ch === "all" || ch.id === S.ch).forEach(ch => {
      const items = (ch.concepts || []).filter(k => !q || (k.heading + k.summary + (k.keywords || []).join(" ")).toLowerCase().includes(q));
      if (!items.length) return;
      html += `<h2>${esc(ch.part)} 第${ch.chapter}章　${esc(ch.title)}</h2>`;
      html += items.map(k => `<div class="concept">
        <div class="hd">${esc(k.heading)}</div>
        <div class="pgl">PDF 第 ${k.pdf_page} 頁</div>
        <p>${esc(k.summary)}</p>
        <div>${(k.keywords || []).map(w => `<span class="kw">${esc(w)}</span>`).join("")}</div>
      </div>`).join("");
    });
    if (!html) html = notice("沒有符合條件的內容。");
  } else {
    const list = DATA.cases.filter(c => (S.ch === "all" || c.chapter_id === S.ch) && (!q || caseText(c).includes(q)));
    html += `<div class="count">共 ${list.length} 題</div>`;
    CH.forEach(ch => {
      const items = list.filter(c => c.chapter_id === ch.id);
      if (!items.length) return;
      html += `<h2>${esc(ch.part)} 第${ch.chapter}章　${esc(ch.title)}</h2>` + items.map(caseItem).join("");
    });
    if (!list.length) html += notice("沒有符合條件的題目。");
  }
  html += `<p class="foot">題目與擬答為作者改寫的摘要，附 PDF 頁碼，請對照原書與《刑事訴訟法實例解析》。</p>`;
  $("content").innerHTML = html;
}

function renderStudy(id, pane) {
  document.body.dataset.view = "study";
  const idx = DATA.cases.findIndex(x => x.id === id);
  if (idx < 0) {
    $("content").innerHTML = notice("找不到此題。") + `<p><a href="#/">回題目列表</a></p>`;
    return;
  }
  const c = DATA.cases[idx];
  const ch = CH_BY_ID[c.chapter_id];
  const [cls, txt] = conf(c.confidence);
  const base = `#/case/${encodeURIComponent(c.id)}/`;
  const prev = DATA.cases[idx - 1], next = DATA.cases[idx + 1];

  const tabs = PANES.map((t, i) => `<a class="ptab${i === pane ? " on" : ""}" href="${base}${i}">${i + 1}. ${t}</a>`).join("");

  let body = "";
  if (pane === 0) {
    body = `<div class="label">案例題目（改寫摘要）</div>
      <div class="facts">${esc(c.facts)}</div>
      <div class="label">題目問題</div>
      <ol class="qs">${(c.questions || []).map(q => `<li>${esc(q)}</li>`).join("")}</ol>
      <div class="label">爭點</div>
      <div>${(c.issues || []).map(i => `<span class="kw">${esc(i)}</span>`).join("")}</div>
      <div class="label">原書位置</div>
      <div class="muted">PDF 第 ${c.pdf_page} 頁｜${esc(ch.part)} 第${ch.chapter}章　<span class="badge ${cls}">${txt}</span></div>`;
  } else if (pane === 1) {
    body = `<div class="notice-s">完整擬答為作者依書中段落與通說改寫的範例，並非官方解答，請對照原書。</div>
      <article class="answer">${(c.model_answer || []).map(p => `<p>${esc(p)}</p>`).join("")}</article>`;
  } else {
    body = `<section class="box keyb"><h3>得分要點提醒</h3><ul>${(c.key_points || []).map(p => `<li>${esc(p)}</li>`).join("")}</ul></section>
      <section class="box guide"><h3>寫作 Guide</h3><p>${esc(c.writing_guide || "")}</p></section>
      ${c.exam_tips ? `<section class="box tipb"><h3>應考提示</h3><p>${esc(c.exam_tips)}</p></section>` : ""}
      <div class="label">書中對應頁碼</div>
      <ul class="refs">${(c.book_refs || []).map(r => `<li>PDF 第 ${r.pdf_page} 頁：${esc(r.note)}</li>`).join("") || "<li>（未抽到對應段落）</li>"}</ul>`;
  }

  const link = (x, label) => x
    ? `<a href="#/case/${encodeURIComponent(x.id)}/${pane}">${label}</a>`
    : `<span class="dis">${label}</span>`;
  const nav = `<nav class="bnav">${link(prev, "← 上一題")}<span class="pos">${idx + 1} / ${DATA.cases.length}</span>${link(next, "下一題 →")}</nav>`;

  $("content").innerHTML = `<div class="shead">
      <a class="back" href="#/">← 題目列表</a>
      <div class="stitle"><span class="cid">${esc(c.id)}</span>　${esc(c.title)}</div>
      <div class="ptabs">${tabs}</div>
    </div>` + body + nav;
  window.scrollTo(0, 0);
}

function route() {
  const m = (location.hash || "#/").match(/^#\/case\/([^/]+)\/(\d)$/);
  if (m) renderStudy(decodeURIComponent(m[1]), Number(m[2]));
  else renderList();
}

// swipe left/right to move between the three panes of one case
let tx = 0, ty = 0;
document.addEventListener("touchstart", e => { tx = e.touches[0].clientX; ty = e.touches[0].clientY; }, { passive: true });
document.addEventListener("touchend", e => {
  if (document.body.dataset.view !== "study") return;
  const dx = e.changedTouches[0].clientX - tx, dy = e.changedTouches[0].clientY - ty;
  if (Math.abs(dx) < 60 || Math.abs(dy) > 40) return;
  const m = (location.hash || "").match(/^#\/case\/([^/]+)\/(\d)$/);
  if (!m) return;
  const np = Number(m[2]) + (dx < 0 ? 1 : -1);
  if (np < 0 || np > 2) return;
  location.hash = `#/case/${m[1]}/${np}`;
}, { passive: true });

window.addEventListener("hashchange", route);
buildChSelect();
route();
</script>
</body>
</html>
"""

def main():
    with open(DATA, encoding="utf-8") as f:
        data = json.load(f)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.replace("__DATA__", payload)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", OUT, len(html), "bytes;", len(data["cases"]), "cases;", len(data["chapters"]), "chapters")

if __name__ == "__main__":
    main()

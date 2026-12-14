# -*- coding: utf-8 -*-
# Builds a single self-contained index.html from data/cases.json
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "cases.json")
OUT = os.path.join(HERE, "index.html")

TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>刑事訴訟法 實例題與概念解說</title>
<meta name="claude:search" content="刑事訴訟法期末複習網站，依林鈺雄《刑事訴訟法》上下冊整理，收錄48題實例題（上冊第1–7章、下冊第14–17章與第19章）。每題含題目摘要、爭點、解答要點與書中頁碼，並附各章概念解說，可搜尋與逐題練習。近似法律考題題庫或讀書筆記。">
<style>
  :root { --bg:#f6f5f1; --card:#ffffff; --ink:#1f2328; --muted:#6b7280; --line:#e5e7eb;
          --accent:#2b5797; --accent2:#7a3e9d; --ok:#17794a; --warn:#b26a00; --low:#8a1f1f; }
  * { box-sizing: border-box; }
  body { margin:0; font-family: "Microsoft JhengHei","PingFang TC","Noto Sans TC",system-ui,sans-serif;
         background:var(--bg); color:var(--ink); line-height:1.65; }
  header { background:#fff; border-bottom:1px solid var(--line); padding:18px 22px 12px; position:sticky; top:0; z-index:5; }
  h1 { margin:0 0 4px; font-size:22px; }
  .sub { color:var(--muted); font-size:14px; }
  .exam { margin-top:10px; font-size:14px; background:#eef4ff; border:1px solid #d6e4ff; border-radius:8px; padding:8px 12px; }
  .exam b { color:var(--accent); }
  nav { margin-top:12px; display:flex; flex-wrap:wrap; gap:6px; align-items:center; }
  .tab { border:1px solid var(--line); background:#fff; border-radius:999px; padding:5px 12px; cursor:pointer; font-size:14px; color:var(--ink); }
  .tab.on { background:var(--accent); border-color:var(--accent); color:#fff; }
  .tab.grp { border-style:dashed; }
  .search { margin-left:auto; padding:6px 10px; border:1px solid var(--line); border-radius:8px; min-width:220px; font-size:14px; }
  main { max-width:1040px; margin:0 auto; padding:18px 18px 60px; }
  .notice { background:#fff8e6; border:1px solid #f1dca3; border-radius:10px; padding:10px 14px; font-size:14px; margin-bottom:16px; }
  h2 { font-size:18px; margin:22px 0 10px; border-left:4px solid var(--accent); padding-left:10px; }
  .concept { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px 14px; margin-bottom:10px; }
  .concept .hd { font-weight:600; }
  .pg { color:var(--muted); font-size:12px; margin-left:6px; }
  .kw { display:inline-block; font-size:12px; background:#f1f3f5; color:#374151; border-radius:6px; padding:1px 7px; margin:4px 4px 0 0; }
  .case { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px 16px; margin-bottom:14px; }
  .case h3 { margin:0 0 4px; font-size:17px; }
  .cid { color:var(--accent2); font-weight:600; margin-right:6px; }
  .badge { display:inline-block; font-size:12px; border-radius:6px; padding:1px 8px; margin-left:6px; color:#fff; vertical-align:middle; }
  .b-ok { background:var(--ok); } .b-part { background:var(--warn); } .b-low { background:var(--low); }
  .label { font-size:13px; font-weight:600; color:var(--muted); margin:10px 0 3px; }
  ul { margin:4px 0 0 20px; padding:0; }
  li { margin:3px 0; }
  .facts { background:#fafafa; border:1px dashed #d1d5db; border-radius:8px; padding:8px 10px; font-size:14.5px; }
  .tip { background:#eefbf3; border-left:4px solid var(--ok); padding:6px 10px; border-radius:6px; font-size:14px; margin-top:10px; }
  .refs li { font-size:14px; }
  .hidden { display:none !important; }
  footer { color:var(--muted); font-size:13px; padding:20px; text-align:center; }
  .dl { font-size:13px; color:var(--accent); cursor:pointer; text-decoration:underline; background:none; border:none; padding:0; }
  @media (max-width:640px){ .search{ margin-left:0; width:100%; } }
</style>
</head>
<body>
<header>
  <h1>刑事訴訟法 實例題與概念解說</h1>
  <div class="sub">依林鈺雄《刑事訴訟法》上下冊（第12版）整理｜期末考範圍：上冊第1–7章、下冊第14–17章與第19章</div>
  <div class="exam"><b>考試資訊</b>：2026/12/21（週一）申論題，以實例題為主，考場發法條。時段與地點依課綱推定為 13:20–15:10、台積館 121（公告未載明時段）。</div>
  <nav><div id="nav" style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;flex:1"></div>
    <input id="q" class="search" placeholder="搜尋案例名稱、爭點、關鍵字…" oninput="render()"></nav>
</header>
<main id="main"></main>
<footer>
  <div>題目與解答要點為作者改寫摘要，附原書頁碼（PDF 頁碼），請對照原書；未照錄原文。</div>
  <div style="margin-top:6px">完整結構化資料（JSON）已存於本機專案的 data\cases.json。</div>
</footer>

<script>
const DATA = __DATA__;

const CH_ORDER = DATA.chapters.map(c => c.id);
const navEl = document.getElementById("nav");
const mainEl = document.getElementById("main");
let current = "all";

function conf(c) {
  if (c === "書中段落可對應") return ["b-ok", "書中段落可對應"];
  if (c === "部分對應") return ["b-part", "部分對應"];
  return ["b-low", "補充・待對照"];
}

function esc(s){ return String(s).replace(/[&<>"]/g, m => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[m])); }

function buildNav() {
  const parts = [{key:"all", label:"全部"}];
  parts.push({key:"上冊", label:"上冊（1–7章）", grp:true});
  DATA.chapters.filter(c => c.part === "上冊").forEach(c => parts.push({key:c.id, label:`第${c.chapter}章 ${c.title}`}));
  parts.push({key:"下冊", label:"下冊（14–19章）", grp:true});
  DATA.chapters.filter(c => c.part === "下冊").forEach(c => parts.push({key:c.id, label:`第${c.chapter}章 ${c.title}`}));
  navEl.innerHTML = "";
  parts.forEach(p => {
    const b = document.createElement("button");
    b.className = "tab" + (p.grp ? " grp" : "") + (current === p.key ? " on" : "");
    b.textContent = p.grp ? p.label : (p.key === "all" ? "全部" : p.label.replace(/^第(\d+)章 /, "第$1章 "));
    b.disabled = !!p.grp;
    if (!p.grp) b.onclick = () => { current = p.key; render(); };
    navEl.appendChild(b);
  });
}

function caseCard(c) {
  const [cls, txt] = conf(c.confidence);
  const refs = (c.book_refs || []).map(r => `<li>第 ${r.pdf_page} 頁：${esc(r.note)}</li>`).join("");
  const qs = (c.questions || []).map(q => `<li>${esc(q)}</li>`).join("");
  const ans = (c.answer_outline || []).map(a => `<li>${esc(a)}</li>`).join("");
  const iss = (c.issues || []).map(i => `<span class="kw">${esc(i)}</span>`).join("");
  const tip = c.exam_tips ? `<div class="tip"><b>應考提示</b>：${esc(c.exam_tips)}</div>` : "";
  return `<div class="case" data-search="${esc([c.title, c.id, ...(c.issues||[])].join(' '))}">
    <h3><span class="cid">${esc(c.id)}</span>${esc(c.title)}<span class="badge ${cls}">${txt}</span></h3>
    <div class="sub">原書位置：PDF 第 ${c.pdf_page} 頁（${esc(c.chapter_id)}）</div>
    <div class="label">案例題目（改寫摘要）</div>
    <div class="facts">${esc(c.facts)}</div>
    <div class="label">問題</div><ul>${qs}</ul>
    <div class="label">爭點</div><div>${iss}</div>
    <div class="label">解答要點</div><ul>${ans}</ul>
    <div class="label">書中對應頁碼</div><ul class="refs">${refs || "<li>（未抽到對應段落）</li>"}</ul>
    ${tip}
  </div>`;
}

function chapterBlock(ch) {
  const concepts = (ch.concepts || []).map(k => `<div class="concept">
      <div class="hd">${esc(k.heading)}<span class="pg">PDF 第 ${k.pdf_page} 頁</span></div>
      <div>${esc(k.summary)}</div>
      <div>${(k.keywords||[]).map(w => `<span class="kw">${esc(w)}</span>`).join("")}</div>
    </div>`).join("");
  return `<section data-chapter="${ch.id}">
    <h2>${esc(ch.part)} 第${ch.chapter}章　${esc(ch.title)}</h2>
    <div class="label">概念解說（章節重點）</div>
    ${concepts}
  </section>`;
}

function render() {
  buildNav();
  const q = (document.getElementById("q") || {value:""}).value.trim().toLowerCase();
  let html = "";
  if (current === "all") {
    html += `<div class="notice">
      <b>使用說明</b>：先看「概念解說」掌握章節重點，再逐題練習。每題標註「書中對應頁碼」，請在 PDF 中跳頁核對。<br>
      標籤：<span class="badge b-ok">書中段落可對應</span> 有書中原段落可核對；
      <span class="badge b-part">部分對應</span> 只對應到部分論述；
      <span class="badge b-low">補充・待對照</span> 解答為補充，請務必對照原書或《刑事訴訟法實例解析》。</div>`;
  }
  const chapters = DATA.chapters.filter(ch => {
    if (current === "all") return true;
    if (current === "上冊" || current === "下冊") return ch.part === current;
    return ch.id === current;
  });
  chapters.forEach(ch => {
    const cases = DATA.cases.filter(c => c.chapter_id === ch.id)
      .filter(c => !q || (c.title + c.id + (c.issues||[]).join(" ") + c.facts).toLowerCase().includes(q));
    const showConcepts = !q || (ch.concepts||[]).some(k => (k.heading+k.summary+(k.keywords||[]).join(" ")).toLowerCase().includes(q));
    if (!cases.length && !showConcepts) return;
    if (current === "all" || current === "上冊" || current === "下冊") {
      html += `<h2>${esc(ch.part)} 第${ch.chapter}章　${esc(ch.title)}</h2>`;
      if (showConcepts) {
        html += (ch.concepts || []).map(k => `<div class="concept"><div class="hd">${esc(k.heading)}<span class="pg">PDF 第 ${k.pdf_page} 頁</span></div><div>${esc(k.summary)}</div><div>${(k.keywords||[]).map(w => `<span class="kw">${esc(w)}</span>`).join("")}</div></div>`).join("");
      }
      html += cases.map(caseCard).join("");
    } else {
      html += chapterBlock(ch);
      html += `<h2>實例題（${cases.length} 題）</h2>` + cases.map(caseCard).join("");
    }
  });
  if (!html) html = `<div class="notice">沒有符合條件的內容。</div>`;
  mainEl.innerHTML = html;
}

render();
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

# -*- coding: utf-8 -*-
# Builds a single self-contained index.html from:
#   data/cases.json                       實例題、原書概念摘要
#   data/criminal_procedure_articles.json 刑事訴訟法條文（全國法規資料庫）
#   data/study.json                       寫作架構、速查表、章節規則與學說對立
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
P_CASES = os.path.join(HERE, "data", "cases.json")
P_ARTS = os.path.join(HERE, "data", "criminal_procedure_articles.json")
P_STUDY = os.path.join(HERE, "data", "study.json")
OUT = os.path.join(HERE, "index.html")

cases_doc = json.load(open(P_CASES, encoding="utf-8"))
arts_doc = json.load(open(P_ARTS, encoding="utf-8"))
study = json.load(open(P_STUDY, encoding="utf-8"))

# ---------- articles ----------
ARTICLES = []
for a in arts_doc["articles"]:
    label = re.sub(r"\s+", "", a.get("chapter") or "")
    label = re.sub(r"章(?=\S)", "章 ", label)
    ARTICLES.append({"no": a["no"], "chapter": label, "text": a["text"]})
ART = {a["no"]: a for a in ARTICLES}

def need(n, where):
    if n not in ART:
        sys.exit(f"[build] 條號不存在：{n}（{where}）")

# validate every article reference in study.json
for s in study["speed_stages"]:
    for n in s["arts"]:
        need(n, "speed_stages/" + s["stage"])
for t in study["topics"]:
    for n in t["arts"]:
        need(n, "topics/" + t["q"])
for cid, ch in study["chapters"].items():
    for r in ch["rules"]:
        for n in r["arts"]:
            need(n, "chapters/" + cid)

# ---------- case -> article references ----------
REF = re.compile(r"§§?\s*(\d[\d\-、，,及和 ]*\d|\d)")

def case_articles(c):
    text = " ".join(
        [c.get("facts", ""), *c.get("questions", []), *c.get("issues", []),
         *c.get("answer_outline", []), *c.get("model_answer", []),
         *c.get("key_points", []), c.get("exam_tips", ""), c.get("writing_guide", "")]
    )
    found = []
    for m in REF.finditer(text):
        before = text[max(0, m.start() - 3):m.start()]
        if re.search(r"刑\s*$", before):  # 刑 §3 等為刑法條文，排除
            continue
        for tok in re.split(r"[、，,及和\s]+", m.group(1)):
            if re.fullmatch(r"\d+(?:-\d+)?", tok) and tok in ART and tok not in found:
                found.append(tok)
    return found

CASES = []
ARTICLE_CASES = {}
for c in cases_doc["cases"]:
    c = dict(c)
    c["arts"] = case_articles(c)
    for n in c["arts"]:
        ARTICLE_CASES.setdefault(n, []).append(c["id"])
    CASES.append(c)

CHAPTERS = cases_doc["chapters"]

DATA = {
    "meta": cases_doc["meta"],
    "source": arts_doc.get("url", ""),
    "chapters": CHAPTERS,
    "cases": CASES,
    "articles": ARTICLES,
    "article_cases": ARTICLE_CASES,
    "study": study,
}

payload = json.dumps(DATA, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028")

TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>刑事訴訟法 考前速查</title>
<meta name="description" content="刑事訴訟法期末考前速查：全部條文可搜尋、問題反查條號、章節規則與學說對立、申論寫作架構、48 題實例題與答題骨架。">
<style>
:root{
  --paper:#f4f2ec; --surface:#fffefb; --ink:#171614; --ink2:#3b3935; --mute:#7a766d;
  --rule:#d9d4c8; --rule2:#ece8de; --accent:#9b3a24; --accent-soft:#f5e9e4; --ok:#2f5d4e; --warn:#8a5a00;
  --serif:"Noto Serif TC","Source Han Serif TC","Songti TC","PMingLiU",Georgia,serif;
  --sans:"Noto Sans TC","PingFang TC","Microsoft JhengHei",system-ui,-apple-system,sans-serif;
  --mono:ui-monospace,"Cascadia Mono",Consolas,monospace;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.75}
a{color:inherit}
button,input,select{font:inherit;color:inherit}
.shell{display:grid;grid-template-columns:232px minmax(0,1fr);min-height:100vh}
/* sidebar */
.side{position:sticky;top:0;height:100vh;padding:28px 22px;border-right:1px solid var(--rule);display:flex;flex-direction:column;gap:26px;background:var(--paper)}
.brand{font-family:var(--serif);font-weight:700;font-size:20px;line-height:1.3;text-decoration:none}
.brand small{display:block;font-family:var(--sans);font-weight:400;font-size:12px;color:var(--mute);margin-top:4px;letter-spacing:.04em}
.nav{display:flex;flex-direction:column;gap:2px}
.nav a{text-decoration:none;padding:7px 10px;margin:0 -10px;color:var(--ink2);border-left:2px solid transparent}
.nav a:hover{color:var(--ink)}
.nav a.on{color:var(--ink);border-left-color:var(--accent);font-weight:700}
.side .cd-box{margin-top:auto;font-size:12.5px;color:var(--mute);border-top:1px solid var(--rule);padding-top:14px}
.side .cd-box b{display:block;font-family:var(--mono);font-size:19px;color:var(--ink);font-weight:600;margin-top:2px}
/* main */
main{padding:40px 52px 120px;min-width:0}
.wrap{max-width:820px}
.kicker{font-size:12px;letter-spacing:.08em;color:var(--accent);margin:0 0 10px;font-weight:700}
h1{font-family:var(--serif);font-size:34px;line-height:1.25;margin:0 0 12px;font-weight:700;letter-spacing:.01em}
h2{font-family:var(--serif);font-size:21px;margin:48px 0 14px;padding-top:14px;border-top:1px solid var(--ink);line-height:1.35}
h3{font-size:15.5px;margin:20px 0 8px;font-weight:700;line-height:1.5}
.lede{font-size:16px;color:var(--ink2);max-width:640px;margin:0 0 22px}
p{margin:0 0 12px}
.muted{color:var(--mute)}
.small{font-size:12.5px;color:var(--mute)}
.bar{display:flex;gap:10px;align-items:center;margin:18px 0 6px;flex-wrap:wrap}
.field{flex:1;min-width:200px;border:1px solid var(--rule);background:var(--surface);padding:10px 12px;border-radius:2px;font-size:15px;outline:none}
.field:focus{border-color:var(--ink)}
.sel{border:1px solid var(--rule);background:var(--surface);padding:9px 10px;border-radius:2px;font-size:14.5px;min-width:160px}
/* facts table */
.facts{width:100%;border-collapse:collapse;margin:8px 0 4px;font-size:14.5px}
.facts th,.facts td{text-align:left;padding:9px 10px 9px 0;border-bottom:1px solid var(--rule2);vertical-align:top}
.facts th{width:88px;color:var(--mute);font-weight:400;white-space:nowrap}
/* countdown */
.cd-big{font-family:var(--mono);font-size:28px;font-weight:600;letter-spacing:-.01em;margin:6px 0 2px}
/* steps */
.steps{list-style:none;counter-reset:s;padding:0;margin:0}
.steps>li{counter-increment:s;display:grid;grid-template-columns:44px 1fr;gap:6px 6px;padding:16px 0;border-bottom:1px solid var(--rule2)}
.steps>li::before{content:counter(s,decimal-leading-zero);font-family:var(--mono);color:var(--accent);font-size:14px;padding-top:3px}
.steps .nm{font-weight:700;font-size:16px;grid-column:2}
.steps .bd{grid-column:2;color:var(--ink2);margin:0}
/* article chips */
.art{display:inline-block;font-family:var(--mono);font-size:12.5px;line-height:1;padding:5px 7px;margin:3px 4px 3px 0;border:1px solid var(--ink2);color:var(--ink);text-decoration:none;border-radius:2px;background:var(--surface);white-space:nowrap}
.art:hover{border-color:var(--accent);color:var(--accent)}
.art.miss{border-style:dashed;color:var(--mute)}
.arts{margin:6px 0 2px}
/* tables */
table.grid{width:100%;border-collapse:collapse;font-size:14.5px}
table.grid th,table.grid td{text-align:left;padding:10px 10px 10px 0;border-bottom:1px solid var(--rule2);vertical-align:top}
table.grid th{font-weight:700;color:var(--ink2);font-size:13px;border-bottom:1px solid var(--ink)}
/* topic list */
.topics{border-top:1px solid var(--rule2)}
.topic{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 16px;padding:12px 0;border-bottom:1px solid var(--rule2);align-items:center}
.topic .qq{font-size:15px}
.topic .arts{margin:0}
/* chapter grid */
.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 28px}
.chap{display:block;text-decoration:none;padding:16px 0;border-bottom:1px solid var(--rule2)}
.chap:hover .ct{color:var(--accent)}
.chap .cid{font-family:var(--mono);font-size:12px;color:var(--accent)}
.chap .ct{font-family:var(--serif);font-size:18px;font-weight:700;line-height:1.4;margin:2px 0 4px}
.chap .cs{font-size:13.5px;color:var(--mute);margin:0}
.group-h{font-size:12px;letter-spacing:.08em;color:var(--mute);margin:30px 0 4px;font-weight:700}
/* rules */
.rule{display:grid;grid-template-columns:150px minmax(0,1fr);gap:10px 22px;padding:14px 0;border-bottom:1px solid var(--rule2)}
.rule .arts{margin:0}
.rule p{margin:0;font-size:15.5px}
.concepts{margin:0;padding-left:20px}
.concepts li{margin:6px 0;color:var(--ink2)}
/* disputes */
.dispute{padding:16px 0 18px;border-bottom:1px solid var(--rule2)}
.dispute .issue{font-family:var(--serif);font-size:17px;font-weight:700;margin:0 0 10px;line-height:1.5}
.view{display:grid;grid-template-columns:54px minmax(0,1fr);gap:4px 10px;margin:0 0 8px;font-size:15px}
.view b{font-family:var(--mono);font-weight:500;color:var(--mute);font-size:12.5px;padding-top:3px}
.note{background:var(--accent-soft);padding:11px 14px;margin:12px 0 0;font-size:14.5px;color:var(--ink2);border-left:2px solid var(--accent)}
.note b{color:var(--accent)}
/* case list */
.clist{border-top:1px solid var(--rule2)}
.citem{display:block;text-decoration:none;padding:16px 0;border-bottom:1px solid var(--rule2)}
.citem:hover .ct{color:var(--accent)}
.citem .row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;font-size:12.5px;color:var(--mute)}
.citem .ct{font-family:var(--serif);font-size:18px;font-weight:700;margin:4px 0 4px;line-height:1.4}
.citem .is{font-size:13.5px;color:var(--ink2);margin:0}
.tag{font-size:12px;padding:1px 7px;border:1px solid currentColor;border-radius:2px;line-height:1.6}
.t-ok{color:var(--ok)} .t-part{color:var(--warn)} .t-low{color:var(--accent)}
/* case page */
.crumb{font-size:13px;color:var(--mute);margin-bottom:12px}
.crumb a{color:var(--mute)}
.block{margin:30px 0 0}
.block>h3{font-family:var(--serif);font-size:17px;border-bottom:1px solid var(--rule);padding-bottom:6px;margin:0 0 12px}
.facts-box{background:var(--surface);border:1px solid var(--rule);padding:16px 18px;font-family:var(--serif);font-size:16px;line-height:1.85}
.facts-box ol{margin:10px 0 0;padding-left:22px}
.skel{list-style:none;counter-reset:k;padding:0;margin:0}
.skel li{counter-increment:k;position:relative;padding:10px 0 10px 38px;border-bottom:1px dashed var(--rule);font-size:15.5px}
.skel li::before{content:counter(k);position:absolute;left:0;top:10px;font-family:var(--mono);font-size:13px;width:26px;height:26px;border:1px solid var(--ink);display:grid;place-items:center}
.orig{font-family:var(--serif);font-size:16px;line-height:1.9;color:var(--ink2)}
.orig p{margin:0 0 14px}
.pts{margin:0;padding-left:20px}
.pts li{margin:7px 0}
.guide{border-left:2px solid var(--ink);padding:4px 0 4px 16px;font-size:15.5px;white-space:pre-line}
.pager{display:flex;justify-content:space-between;gap:16px;margin-top:44px;border-top:1px solid var(--rule);padding-top:16px;font-size:14.5px}
.pager a{text-decoration:none;max-width:48%}
.pager a:hover{color:var(--accent)}
details.ref{margin-top:18px;border-top:1px solid var(--rule2);padding-top:12px}
details.ref summary{cursor:pointer;color:var(--ink2);font-weight:700;font-size:14.5px}
/* method */
.tpl{background:var(--surface);border:1px solid var(--rule);padding:16px 18px;font-family:var(--mono);font-size:13.5px;line-height:1.8;white-space:pre-wrap;margin:10px 0 0}
.copy{margin-top:8px;border:1px solid var(--ink);background:transparent;padding:6px 12px;font-size:13px;cursor:pointer;border-radius:2px}
.copy:hover{background:var(--ink);color:var(--paper)}
.checklist{padding-left:0;list-style:none;margin:0}
.checklist li{padding:8px 0 8px 24px;position:relative;border-bottom:1px solid var(--rule2)}
.checklist li::before{content:"";position:absolute;left:0;top:14px;width:12px;height:12px;border:1px solid var(--ink)}
/* law */
.lawlist{margin-top:10px}
.lawart{display:grid;grid-template-columns:92px minmax(0,1fr);gap:0 18px;padding:14px 0;border-bottom:1px solid var(--rule2);scroll-margin-top:24px}
.lawart .no{font-family:var(--mono);font-size:14px;font-weight:600;padding-top:3px}
.lawart .tx{font-family:var(--serif);font-size:16px;line-height:1.85}
.lawart .tx p{margin:0 0 4px}
.lawart .refs{margin-top:6px;font-size:12.5px;color:var(--mute)}
.lawart .refs a{color:var(--ink2);text-decoration:none;border-bottom:1px solid var(--rule)}
.lawart .refs a:hover{color:var(--accent);border-color:var(--accent)}
.lawart.hit{background:var(--accent-soft);margin:0 -14px;padding-left:14px;padding-right:14px}
.lawhead{font-family:var(--serif);font-size:14.5px;font-weight:700;color:var(--mute);margin:30px 0 0;padding-bottom:6px;border-bottom:1px solid var(--ink)}
.chipbar{display:flex;flex-wrap:wrap;gap:4px 0;margin-top:6px}
.chipbar a{font-size:12.5px;color:var(--ink2);text-decoration:none;padding:4px 9px;border:1px solid var(--rule);margin:0 6px 6px 0}
.chipbar a:hover{border-color:var(--ink);color:var(--ink)}
.empty{color:var(--mute);padding:20px 0}
.search-hd{font-size:13px;color:var(--mute);margin:24px 0 4px;font-weight:700}
/* mobile */
@media (max-width:900px){
  .shell{grid-template-columns:1fr}
  .side{position:sticky;top:0;height:auto;z-index:20;flex-direction:row;align-items:center;gap:14px;padding:12px 14px;border-right:0;border-bottom:1px solid var(--rule);overflow-x:auto}
  .brand{font-size:16px;white-space:nowrap}
  .brand small{display:none}
  .nav{flex-direction:row;gap:14px;white-space:nowrap}
  .nav a{margin:0;padding:4px 0;border-left:0;border-bottom:2px solid transparent}
  .nav a.on{border-bottom-color:var(--accent)}
  .side .cd-box{display:none}
  main{padding:26px 18px 90px}
  h1{font-size:27px}
  .grid2{grid-template-columns:1fr}
  .rule{grid-template-columns:1fr}
  .lawart{grid-template-columns:1fr;gap:4px}
  .topic{grid-template-columns:1fr}
  .facts th{width:70px}
}
</style>
</head>
<body>
<div class="shell">
  <aside class="side">
    <a class="brand" href="#/">刑事訴訟法<small>期末考前速查</small></a>
    <nav class="nav" id="nav">
      <a href="#/" data-nav="home">總覽</a>
      <a href="#/law" data-nav="law">法條</a>
      <a href="#/chapters" data-nav="chapters">章節規則</a>
      <a href="#/cases" data-nav="cases">實例題</a>
      <a href="#/method" data-nav="method">寫作架構</a>
    </nav>
    <div class="cd-box" id="cdbox"></div>
  </aside>
  <main><div class="wrap" id="main"></div></main>
</div>

<script>
const D = __DATA__;
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, m => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[m]));
const ART = Object.fromEntries(D.articles.map(a => [a.no, a]));
const CASE = Object.fromEntries(D.cases.map(c => [c.id, c]));
const CH = Object.fromEntries(D.chapters.map(c => [c.id, c]));
const ST = D.study;
const EXAM = new Date("2026-12-21T13:20:00+08:00");

const chip = n => ART[n]
  ? `<a class="art" href="#/law/${encodeURIComponent(n)}">§${esc(n)}</a>`
  : `<span class="art miss">§${esc(n)}</span>`;
const chips = arr => `<div class="arts">${(arr || []).map(chip).join("")}</div>`;
const conf = c => c === "書中段落可對應" ? ["t-ok", "書中段落可對應"]
  : c === "部分對應" ? ["t-part", "部分對應"] : ["t-low", "補充・待對照"];
const paras = t => String(t || "").split("\n").filter(Boolean).map(x => `<p>${esc(x)}</p>`).join("");

/* ---------- countdown ---------- */
function tickCountdown() {
  const ms = EXAM - new Date();
  let txt;
  if (ms <= 0) txt = "考試時間已到";
  else {
    const d = Math.floor(ms / 86400000), h = Math.floor(ms % 86400000 / 3600000), m = Math.floor(ms % 3600000 / 60000);
    txt = `${d} 天 ${h} 時 ${m} 分`;
  }
  const box = $("#cdbox");
  if (box) box.innerHTML = `距離考試<b>${txt}</b>`;
}

/* ---------- routing ---------- */
function setNav(key) {
  document.querySelectorAll("#nav a").forEach(a => a.classList.toggle("on", a.dataset.nav === key));
}
function route() {
  const raw = location.hash.replace(/^#\/?/, "");
  const [path, qs] = raw.split("?");
  const parts = path.split("/").map(p => { try { return decodeURIComponent(p); } catch (e) { return p; } });
  const q = new URLSearchParams(qs || "");
  const head = parts[0] || "";
  setNav(head === "case" ? "cases" : head === "chapter" ? "chapters" : head || "home");
  const m = $("#main");
  switch (head) {
    case "law": viewLaw(parts[1] || "", q); break;
    case "chapters": viewChapters(); break;
    case "chapter": viewChapter(parts[1]); break;
    case "cases": viewCases(q); break;
    case "case": viewCase(parts[1]); break;
    case "method": viewMethod(); break;
    case "search": viewSearch(q.get("q") || ""); break;
    default: viewHome();
  }
  if (head !== "law" || !parts[1]) window.scrollTo(0, 0);
}
window.addEventListener("hashchange", route);

function go(h) { location.hash = h; }
function searchBox(v = "") {
  return `<div class="bar"><input class="field" id="gq" type="search" placeholder="搜尋條號（如 156）、關鍵字（如 自白、羈押）或案例" value="${esc(v)}"
    onkeydown="if(event.key==='Enter'){go('#/search?q='+encodeURIComponent(this.value.trim()))}"></div>`;
}

/* ---------- home ---------- */
function viewHome() {
  const stages = ST.speed_stages.map(s => `<tr>
    <td>${esc(s.stage)}</td>
    <td>${s.arts.map(chip).join("")}</td>
    <td class="small">${esc(s.note)}</td></tr>`).join("");
  const topics = ST.topics.map(t => `<div class="topic" data-q="${esc(t.q)}">
    <div class="qq">${esc(t.q)}</div>${chips(t.arts)}</div>`).join("");
  const chs = D.chapters.map(c => `<a class="chap" href="#/chapter/${encodeURIComponent(c.id)}">
    <div class="cid">${esc(c.id)}・${esc(c.part)}</div>
    <div class="ct">${esc(c.title)}</div>
    <p class="cs">${esc((ST.chapters[c.id] || {}).summary || "")}</p></a>`).join("");
  $("#main").innerHTML = `
  <p class="kicker">期末考前速查</p>
  <h1>刑事訴訟法</h1>
  <p class="lede">林鈺雄《刑事訴訟法》範圍。考場只提供法條，所以這裡的重點是三件事：快速找到條文、知道條文怎麼用、會寫出結構完整的答案。</p>

  <table class="facts">
    <tr><th>日期</th><td>2026-12-21（週一）</td></tr>
    <tr><th>時間</th><td>13:20–15:10（依課綱推定，公告未載明時段）</td></tr>
    <tr><th>地點</th><td>台積館 121（依課綱推定）</td></tr>
    <tr><th>形式</th><td>申論題，以實例題為主；考場提供刑事訴訟法條文</td></tr>
    <tr><th>範圍</th><td>上冊第 1–7 章；下冊第 14–17 章、第 19 章</td></tr>
  </table>
  <div class="cd-big" id="cdbig"></div>
  <p class="small">倒數依台北時間計算。時段與地點為推定，請以課程公告為準。</p>

  <h2>先做這三件事</h2>
  <ol class="steps">
    <li><div class="nm"><a href="#/method">讀寫作架構</a></div><p class="bd">二十分鐘內看完七個步驟與答題模板。之後每一題都用同一個骨架寫。</p></li>
    <li><div class="nm">用問題反查條號</div><p class="bd">下方問題速查是最重要的一張表。每條問題列出要翻的條號，把它們在法條中找一遍，直到翻得比目錄還快。</p></li>
    <li><div class="nm"><a href="#/cases">寫三題骨架</a></div><p class="bd">挑實例題，只寫「爭點 → 條文 → 涵攝 → 反面 → 結論」，不寫全文。時間到就停。</p></li>
  </ol>

  <h2 id="q">問題速查</h2>
  <p class="small">輸入題目關鍵字可以篩選。點條號進入法條全文。</p>
  <div class="bar"><input class="field" id="tq" type="search" placeholder="例如：自白、搜索、告訴、不起訴"
    oninput="filterTopics(this.value)"></div>
  <div class="topics" id="topics">${topics}</div>

  <h2>偵查到判決：條號速查表</h2>
  <p class="small">依程序階段找條號範圍。翻法條時先看這張表，再進入該段。</p>
  <table class="grid">
    <tr><th>階段</th><th>條號</th><th>用途</th></tr>
    ${stages}
  </table>

  <h2>章節</h2>
  <div class="grid2">${chs}</div>
  `;
  tickBig();
}
function filterTopics(v) {
  const k = v.trim();
  document.querySelectorAll("#topics .topic").forEach(el => {
    el.style.display = !k || el.dataset.q.includes(k) || el.innerText.includes(k) ? "" : "none";
  });
}
function tickBig() {
  const ms = EXAM - new Date();
  const el = $("#cdbig");
  if (!el) return;
  if (ms <= 0) { el.textContent = "考試時間已到"; return; }
  const d = Math.floor(ms / 86400000), h = Math.floor(ms % 86400000 / 3600000), m = Math.floor(ms % 3600000 / 60000);
  el.textContent = `${d} 天 ${h} 時 ${m} 分`;
}

/* ---------- law ---------- */
function lawItem(a) {
  const refs = (D.article_cases[a.no] || []).map(id => {
    const c = CASE[id]; return c ? `<a href="#/case/${encodeURIComponent(id)}">${esc(id)} ${esc(c.title)}</a>` : "";
  }).filter(Boolean).join("　");
  return `<section class="lawart" id="a-${esc(a.no)}">
    <div class="no">第 ${esc(a.no)} 條</div>
    <div class="tx">${paras(a.text)}${refs ? `<div class="refs">出現在：${refs}</div>` : ""}</div>
  </section>`;
}
function viewLaw(target, q) {
  const k = (q.get("q") || "").trim();
  const isNo = /^\d+(-\d+)?$/.test(k);
  let list = ARTICLES_ALL();
  if (isNo) list = list.filter(a => a.no === k || a.no.startsWith(k + "-"));
  else if (k) list = list.filter(a => a.text.includes(k) || a.no === k);
  // group by chapter label
  let body = "", cur = null;
  for (const a of list) {
    if (a.chapter !== cur) { cur = a.chapter; body += `<div class="lawhead">${esc(cur)}</div>`; }
    body += lawItem(a);
  }
  const jump = D.articles.length;
  const idx = ARTICLES_ALL().reduce((acc, a) => { if (!acc.some(x => x.chapter === a.chapter)) acc.push({chapter: a.chapter, no: a.no}); return acc; }, []);
  const toc = idx.map(x => `<a href="#/law/${encodeURIComponent(x.no)}">${esc(x.chapter.replace(/^第[一二三四五六七八九十之\s]*章\s*/, ""))}</a>`).join("");
  $("#main").innerHTML = `
    <p class="kicker">刑事訴訟法（${jump} 條）</p>
    <h1>法條</h1>
    <p class="lede">考試時照著這裡找。輸入條號（如 156）可直接跳到該條，輸入文字可搜尋全文。每條下方列出本站哪些案例引用了它。</p>
    <div class="bar">
      <input class="field" id="lq" type="search" value="${esc(k)}" placeholder="條號（156）或關鍵字（自白）"
        onkeydown="if(event.key==='Enter'){const v=this.value.trim();go('#/law?q='+encodeURIComponent(v));}">
      <button class="copy" onclick="go('#/law?q='+encodeURIComponent($('#lq').value.trim()))">搜尋</button>
    </div>
    ${k ? "" : `<div class="chipbar">${toc}</div>`}
    <div class="lawlist">${body || '<p class="empty">找不到符合的條文。</p>'}</div>`;
  if (target) {
    const el = document.getElementById("a-" + target);
    if (el) { el.classList.add("hit"); setTimeout(() => el.scrollIntoView({block: "start"}), 0); }
  }
}
function ARTICLES_ALL() { return D.articles; }

/* ---------- chapters ---------- */
function viewChapters() {
  const parts = ["上冊", "下冊"];
  const block = p => `<div class="group-h">${p}</div><div class="grid2">` + D.chapters.filter(c => c.part === p).map(c => `
    <a class="chap" href="#/chapter/${encodeURIComponent(c.id)}">
      <div class="cid">${esc(c.id)} ・ 第${c.chapter}章</div>
      <div class="ct">${esc(c.title)}</div>
      <p class="cs">${esc((ST.chapters[c.id] || {}).summary || "")}</p>
      <p class="cs">${CASES_IN(c.id).length} 題實例題</p>
    </a>`).join("") + `</div>`;
  $("#main").innerHTML = `
    <p class="kicker">章節</p>
    <h1>章節規則與學說</h1>
    <p class="lede">每章列出核心規則、各章的基本概念、有爭議的問題與兩種以上的見解。寫作時兩方都要交代。</p>
    ${parts.map(block).join("")}`;
}
function CASES_IN(id) { return D.cases.filter(c => c.chapter_id === id); }

function viewChapter(id) {
  const c = CH[id];
  if (!c) return ($("#main").innerHTML = `<p class="empty">找不到此章。</p>`);
  const s = ST.chapters[id] || {summary: "", rules: [], concepts: [], disputes: []};
  const rules = (s.rules || []).map(r => `<div class="rule">
      <div class="arts">${r.arts.map(chip).join("")}</div>
      <p>${esc(r.rule)}</p></div>`).join("");
  const concepts = (s.concepts || []).length ? `<ul class="concepts">${s.concepts.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : "";
  const disputes = (s.disputes || []).map(d => `<div class="dispute">
      <p class="issue">${esc(d.issue)}</p>
      ${d.views.map((v, i) => `<div class="view"><b>見解${"一二三四五六".charAt(i)}</b><span>${esc(v)}</span></div>`).join("")}
      <div class="note"><b>寫作提醒</b>　${esc(d.note)}</div></div>`).join("");
  const cs = CASES_IN(id).map(x => {
    const [cls, txt] = conf(x.confidence);
    return `<a class="citem" href="#/case/${encodeURIComponent(x.id)}">
      <div class="row"><span>${esc(x.id)}</span><span class="tag ${cls}">${txt}</span></div>
      <div class="ct">${esc(x.title)}</div>
      <p class="is">${esc((x.issues || []).join("、"))}</p></a>`;
  }).join("");
  const orig = (c.concepts || []).map(k => `<div style="margin:0 0 14px">
      <h3>${esc(k.heading)} <span class="small">（pdf ${esc(k.pdf_page)}）</span></h3>
      <p class="muted" style="margin:0">${esc(k.summary)}</p></div>`).join("");
  $("#main").innerHTML = `
    <div class="crumb"><a href="#/chapters">章節</a> ／ ${esc(c.part)}</div>
    <p class="kicker">${esc(c.id)} ・ 第${c.chapter}章</p>
    <h1>${esc(c.title)}</h1>
    <p class="lede">${esc(s.summary)}</p>
    <h2>核心規則</h2>
    ${rules || '<p class="muted">本章規則尚待整理。</p>'}
    ${concepts ? `<h2>基本概念</h2>${concepts}` : ""}
    ${disputes ? `<h2>學說與實務的對立</h2>${disputes}` : ""}
    <h2>相關實例題</h2>
    <div class="clist">${cs || '<p class="empty">本章無實例題。</p>'}</div>
    <details class="ref"><summary>原書概念摘要（展開）</summary><div style="margin-top:12px">${orig}</div></details>`;
}

/* ---------- cases ---------- */
function viewCases(q) {
  const ch = q.get("ch") || "all";
  const k = (q.get("q") || "").trim();
  let list = D.cases;
  if (ch !== "all") list = list.filter(c => c.chapter_id === ch);
  if (k) list = list.filter(c => JSON.stringify(c).includes(k));
  const opts = D.chapters.map(c => `<option value="${esc(c.id)}" ${c.id === ch ? "selected" : ""}>${esc(c.id)} ${esc(c.title)}</option>`).join("");
  const items = list.map(c => {
    const [cls, txt] = conf(c.confidence);
    return `<a class="citem" href="#/case/${encodeURIComponent(c.id)}">
      <div class="row"><span>${esc(c.id)}</span><span class="tag ${cls}">${txt}</span></div>
      <div class="ct">${esc(c.title)}</div>
      <p class="is">${esc((c.issues || []).slice(0, 4).join("、"))}</p></a>`;
  }).join("");
  $("#main").innerHTML = `
    <p class="kicker">實例題</p>
    <h1>實例題</h1>
    <p class="lede">每題含題目、爭點、相關條文、答題骨架與原稿擬答。「補充・待對照」的題目，請回原書核對。</p>
    <div class="bar">
      <select class="sel" onchange="go('#/cases?ch='+encodeURIComponent(this.value)+(${JSON.stringify(k)}?'&q='+encodeURIComponent(${JSON.stringify(k)}):''))">
        <option value="all">全部章節</option>${opts}</select>
      <input class="field" type="search" value="${esc(k)}" placeholder="搜尋題目、爭點"
        onkeydown="if(event.key==='Enter'){go('#/cases?ch=${encodeURIComponent(ch)}&q='+encodeURIComponent(this.value.trim()))}">
    </div>
    <p class="small">共 ${list.length} 題</p>
    <div class="clist">${items || '<p class="empty">沒有符合的實例題。</p>'}</div>`;
}

function viewCase(id) {
  const c = CASE[id];
  if (!c) return ($("#main").innerHTML = `<p class="empty">找不到此題。</p>`);
  const i = D.cases.indexOf(c);
  const prev = D.cases[i - 1], next = D.cases[i + 1];
  const [cls, txt] = conf(c.confidence);
  const bref = (c.book_refs || []).map(b => `<li>pdf ${esc(b.pdf_page)}：${esc(b.note)}</li>`).join("");
  $("#main").innerHTML = `
    <div class="crumb"><a href="#/cases">實例題</a> ／ <a href="#/chapter/${encodeURIComponent(c.chapter_id)}">${esc(c.chapter_id)}</a></div>
    <p class="kicker">${esc(c.id)} ・ <span class="tag ${cls}">${txt}</span></p>
    <h1>${esc(c.title)}</h1>

    <div class="block"><h3>題目</h3>
      <div class="facts-box">${esc(c.facts)}
        ${(c.questions || []).length ? `<ol>${c.questions.map(q => `<li>${esc(q)}</li>`).join("")}</ol>` : ""}</div></div>

    <div class="block"><h3>爭點</h3>
      <ul class="pts">${(c.issues || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>

    <div class="block"><h3>相關條文</h3>
      ${c.arts && c.arts.length ? chips(c.arts) : '<p class="muted">本題未標註條號。</p>'}</div>

    <div class="block"><h3>答題骨架</h3>
      <ol class="skel">${(c.answer_outline || []).map(x => `<li>${esc(x)}</li>`).join("")}</ol></div>

    <div class="block"><h3>寫作架構</h3>
      <div class="guide">${esc(c.writing_guide || "")}</div>
      <p class="small" style="margin-top:10px">完整寫作步驟見 <a href="#/method">寫作架構</a>。</p></div>

    <div class="block"><h3>得分要點</h3>
      <ul class="pts">${(c.key_points || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul></div>

    ${c.exam_tips ? `<div class="block"><h3>考試提醒</h3><p>${esc(c.exam_tips)}</p></div>` : ""}

    <details class="ref"><summary>原稿擬答（展開）</summary>
      <div class="orig" style="margin-top:12px">${(c.model_answer || []).map(p => `<p>${esc(p)}</p>`).join("")}</div>
      ${bref ? `<p class="small" style="margin-top:14px">對照原書：</p><ul class="pts small">${bref}</ul>` : ""}
    </details>

    <div class="pager">
      ${prev ? `<a href="#/case/${encodeURIComponent(prev.id)}">← ${esc(prev.id)} ${esc(prev.title)}</a>` : "<span></span>"}
      ${next ? `<a href="#/case/${encodeURIComponent(next.id)}" style="text-align:right">${esc(next.id)} ${esc(next.title)} →</a>` : "<span></span>"}
    </div>`;
}

/* ---------- method ---------- */
function viewMethod() {
  const M = ST.method;
  const steps = M.steps.map(s => `<li><div class="nm">${esc(s.name)}</div><p class="bd">${esc(s.body)}</p></li>`).join("");
  $("#main").innerHTML = `
    <p class="kicker">寫作架構</p>
    <h1>${esc(M.title)}</h1>
    <p class="lede">${esc(M.intro)}</p>
    <h2>七個步驟</h2>
    <ol class="steps">${steps}</ol>

    <h2>答題模板</h2>
    <p class="small">每題照這個段落順序寫。標題可以省，順序不要換。</p>
    <pre class="tpl" id="tpl">${esc(M.template)}</pre>
    <button class="copy" onclick="copyTpl(this)">複製模板</button>

    <h2>時間分配</h2>
    <ul class="checklist">${M.time.map(x => `<li>${esc(x)}</li>`).join("")}</ul>

    <h2>常見失分</h2>
    <ul class="checklist">${M.mistakes.map(x => `<li>${esc(x)}</li>`).join("")}</ul>

    <h2>考試前一晚</h2>
    <ul class="checklist">
      <li>背下「速查表」的階段與條號範圍，不是背條文內容。</li>
      <li>用「問題速查」自測：蓋住右邊的條號，能說出幾題？</li>
      <li>挑三題實例題，只寫骨架，計時。</li>
      <li>確認考卷附的條文版本與本站條文是否一致；若不同，以考卷為準。</li>
    </ul>`;
}
function copyTpl(btn) {
  const t = $("#tpl").innerText;
  if (navigator.clipboard) navigator.clipboard.writeText(t).then(() => { btn.textContent = "已複製"; });
}

/* ---------- search ---------- */
function viewSearch(q) {
  const k = q.trim();
  if (!k) return viewHome();
  const arts = k ? D.articles.filter(a => a.no === k || a.text.includes(k)).slice(0, 60) : [];
  const cases = D.cases.filter(c => JSON.stringify(c).includes(k));
  const rules = [];
  for (const [cid, ch] of Object.entries(ST.chapters)) {
    for (const r of ch.rules || []) if (r.rule.includes(k)) rules.push({cid, r});
  }
  const topics = ST.topics.filter(t => t.q.includes(k));
  $("#main").innerHTML = `
    <p class="kicker">搜尋</p>
    <h1>「${esc(k)}」</h1>
    ${searchBox(k)}
    <div class="search-hd">問題速查（${topics.length}）</div>
    ${topics.map(t => `<div class="topic"><div class="qq">${esc(t.q)}</div>${chips(t.arts)}</div>`).join("") || '<p class="empty">無</p>'}
    <div class="search-hd">規則（${rules.length}）</div>
    ${rules.map(x => `<div class="rule"><div class="arts">${x.r.arts.map(chip).join("")}</div><p>${esc(x.r.rule)}<br><a class="small" href="#/chapter/${encodeURIComponent(x.cid)}">${esc(x.cid)}</a></p></div>`).join("") || '<p class="empty">無</p>'}
    <div class="search-hd">條文（${arts.length}${arts.length === 60 ? "，僅列前 60" : ""}）</div>
    ${arts.map(a => `<div class="lawart" style="grid-template-columns:92px 1fr"><div class="no"><a href="#/law/${encodeURIComponent(a.no)}">第 ${esc(a.no)} 條</a></div><div class="tx">${esc(a.text.split("\n")[0]).slice(0, 140)}</div></div>`).join("") || '<p class="empty">無</p>'}
    <div class="search-hd">實例題（${cases.length}）</div>
    ${cases.map(c => `<a class="citem" href="#/case/${encodeURIComponent(c.id)}"><div class="row"><span>${esc(c.id)}</span></div><div class="ct">${esc(c.title)}</div></a>`).join("") || '<p class="empty">無</p>'}`;
}

route();
tickCountdown();
setInterval(() => { tickCountdown(); tickBig(); }, 30000);
</script>
</body>
</html>
"""

html = TEMPLATE.replace("__DATA__", payload)
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(html)
print(f"wrote {OUT} ({len(html)//1024} KB); articles={len(ARTICLES)} cases={len(CASES)}; "
      f"cases with article refs={sum(1 for c in CASES if c['arts'])}")

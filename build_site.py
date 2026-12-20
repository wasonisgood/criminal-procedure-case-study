# -*- coding: utf-8 -*-
# Builds a single self-contained index.html from:
#   data/cases.json                       題目、爭點、原稿擬答、原書概念摘要
#   data/cases_full/part*.json            完整擬答（結論、爭點、要件、涵攝、反面見解、結論）
#   data/criminal_procedure_articles.json 刑事訴訟法條文（全國法規資料庫）
#   data/study.json                       寫作架構、速查表、章節規則與學說對立
import json, os, re, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
P_CASES = os.path.join(HERE, "data", "cases.json")
P_ARTS = os.path.join(HERE, "data", "criminal_procedure_articles.json")
P_STUDY = os.path.join(HERE, "data", "study.json")
P_FULL = sorted(glob.glob(os.path.join(HERE, "data", "cases_full", "part*.json")))
OUT = os.path.join(HERE, "index.html")

cases_doc = json.load(open(P_CASES, encoding="utf-8"))
arts_doc = json.load(open(P_ARTS, encoding="utf-8"))
study = json.load(open(P_STUDY, encoding="utf-8"))
full = {}
for p in P_FULL:
    full.update(json.load(open(p, encoding="utf-8")))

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

# ---------- cases ----------
REF = re.compile(r"§§?\s*(\d[\d\-、，,及和 ]*\d|\d)")

def case_articles(c):
    text = " ".join(
        [c.get("facts", ""), *c.get("questions", []), *c.get("issues", []),
         *c.get("answer_outline", []), *c.get("model_answer", []),
         *c.get("key_points", []), c.get("exam_tips", ""), c.get("writing_guide", ""),
         *[p for s in full.get(c["id"], {}).get("sections", []) for p in s["p"]],
         full.get(c["id"], {}).get("conclusion", "")]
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
    if c["id"] not in full:
        sys.exit(f"[build] 缺少完整擬答：{c['id']}")
    c = dict(c)
    c["full"] = full[c["id"]]
    c["arts"] = case_articles(c)
    for n in c["arts"]:
        ARTICLE_CASES.setdefault(n, []).append(c["id"])
    CASES.append(c)

DATA = {
    "meta": cases_doc["meta"],
    "source": arts_doc.get("url", ""),
    "chapters": cases_doc["chapters"],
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
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>刑事訴訟法考前查詢</title>
<meta name="description" content="刑事訴訟法考前查詢：條文全文可搜尋，問題反查條號，章節規則與學說對立，寫作步驟，48 題實例題完整擬答與相關條文。">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Noto+Sans+TC:wght@400;500;700&display=swap" rel="stylesheet">
<style>
/* Plan: a reference index. Warm-neutral off-white paper, near-black ink,
   one blue accent used only for links, the current item and key rules.
   Left index column for navigation, one reading column for content.
   Single theme by choice. Type: Noto Sans TC for everything, IBM Plex Mono
   only for article numbers. */
:root{
  --bg:#f5f5f2; --panel:#ffffff; --ink:#1c1c1a; --ink2:#44443f; --mute:#66665f;
  --rule:#d4d4ce; --rule2:#e6e6e0; --acc:#1d4ed8; --accbg:#e8edfb;
  --ok:#2b6b3f; --warn:#8a5a00;
  color-scheme:light;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"Noto Sans TC","PingFang TC","Microsoft JhengHei",system-ui,sans-serif;font-size:16px;line-height:1.85}
a{color:var(--acc);text-decoration:none}
a:hover{text-decoration:underline}
button,input,select{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
h1,h2,h3{font-weight:700;line-height:1.35;text-wrap:balance}
h1{font-size:30px;margin:0 0 12px}
h2{font-size:18px;margin:44px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--rule)}
h3{font-size:16px;margin:24px 0 8px}
p{margin:0 0 12px}
.mute{color:var(--mute)}
.small{font-size:13.5px;color:var(--mute)}
.mono{font-family:"IBM Plex Mono",ui-monospace,Consolas,monospace;font-variant-numeric:tabular-nums}
.lede{color:var(--ink2);max-width:62ch;margin:0 0 28px}

/* frame */
.frame{display:grid;grid-template-columns:248px minmax(0,1fr);min-height:100vh}
.index{position:sticky;top:0;align-self:start;height:100vh;overflow:auto;border-right:1px solid var(--rule);padding:22px 0 40px;background:var(--bg)}
.index .brand{display:block;padding:0 20px 18px;font-weight:700;font-size:17px;color:var(--ink);text-decoration:none}
.index .brand:hover{text-decoration:none}
.index .sgl{font-size:12.5px;color:var(--mute);font-weight:400;display:block;margin-top:2px}
.index .find{margin:0 20px 18px}
.index input{width:100%;border:1px solid var(--rule);background:var(--panel);padding:8px 10px;font-size:14.5px;border-radius:0}
.index input:focus{outline:none;border-color:var(--ink)}
.index .grp{font-size:12.5px;color:var(--mute);padding:14px 20px 4px;font-weight:500}
.index a.it{display:block;padding:5px 20px 5px 17px;color:var(--ink2);font-size:14.5px;border-left:3px solid transparent;text-decoration:none;line-height:1.5}
.index a.it:hover{color:var(--ink);background:#ebebe6}
.index a.it.on{color:var(--ink);font-weight:700;border-left-color:var(--acc);background:var(--panel)}
.index a.it small{display:block;color:var(--mute);font-size:12px}
main{min-width:0;padding:44px 56px 120px}
.page{max-width:760px}
.page.wide{max-width:900px}

/* home */
.next{display:flex;gap:10px;flex-wrap:wrap;align-items:baseline;margin:0 0 26px;font-size:15px}
.next b{font-weight:500}
.big-input{width:100%;border:1px solid var(--ink);background:var(--panel);padding:13px 15px;font-size:17px;border-radius:0}
.big-input:focus{outline:2px solid var(--acc);outline-offset:-1px}
.qtable{width:100%;border-collapse:collapse;margin-top:20px;font-size:15px}
.qtable td{padding:11px 0;border-bottom:1px solid var(--rule2);vertical-align:top}
.qtable td.q{width:58%;padding-right:16px}
.qtable tr:first-child td{border-top:1px solid var(--rule)}
.qtable .arts{display:flex;flex-wrap:wrap;gap:4px 10px}
ol.steps{margin:0;padding-left:0;list-style:none;counter-reset:s}
ol.steps li{counter-increment:s;padding:12px 0 12px 34px;position:relative;border-bottom:1px solid var(--rule2)}
ol.steps li::before{content:counter(s);position:absolute;left:0;top:12px;font-family:"IBM Plex Mono",monospace;color:var(--mute);font-size:14px}
ol.steps .nm{font-weight:700}
ol.steps .bd{margin:2px 0 0;color:var(--ink2);font-size:15px}
.fact{width:100%;border-collapse:collapse;font-size:15px;margin:0 0 4px}
.fact th,.fact td{text-align:left;padding:7px 0;border-bottom:1px solid var(--rule2);vertical-align:top;font-weight:400}
.fact th{width:64px;color:var(--mute)}

/* article chips and links */
.art{display:inline-block;font-family:"IBM Plex Mono",ui-monospace,Consolas,monospace;font-size:13px;line-height:1.4;padding:1px 7px;border:1px solid var(--rule);color:var(--ink);background:var(--panel);white-space:nowrap}
a.art:hover{border-color:var(--acc);color:var(--acc);text-decoration:none}
.art.miss{color:var(--mute);border-style:dashed}
.tag{font-size:12.5px;color:var(--mute)}
.tag.ok{color:var(--ok)} .tag.part{color:var(--warn)} .tag.low{color:#9b2c2c}

/* list rows for cases */
.rows{border-top:1px solid var(--rule)}
.row{display:grid;grid-template-columns:84px minmax(0,1fr) auto;gap:2px 16px;align-items:baseline;padding:14px 0;border-bottom:1px solid var(--rule2);color:var(--ink);text-decoration:none}
.row:hover{text-decoration:none}
.row:hover .rt{color:var(--acc)}
.row .rid{font-family:"IBM Plex Mono",monospace;font-size:13px;color:var(--mute)}
.row .rt{font-weight:700}
.row .rs{grid-column:2;color:var(--ink2);font-size:14.5px;margin:0}

/* case page */
.crumb{font-size:14px;color:var(--mute);margin:0 0 10px}
.meta{font-size:14px;color:var(--mute);margin:0 0 4px}
.qtext{border-left:2px solid var(--rule);padding:2px 0 2px 16px;margin:6px 0 0}
.qtext ol{padding-left:20px;margin:10px 0 0}
.qtext li{margin:4px 0}
.concl{border:1px solid var(--ink);padding:14px 18px;margin:18px 0 0}
.concl .lb{font-size:13px;color:var(--mute);margin:0 0 4px}
.concl p{margin:0}
.sec{margin:0 0 6px}
.sec h3{margin:26px 0 6px;color:var(--ink)}
.sec p{margin:0 0 10px;color:var(--ink)}
table.law{width:100%;border-collapse:collapse;font-size:15px}
table.law td{padding:12px 0;border-bottom:1px solid var(--rule2);vertical-align:top}
table.law td.no{width:96px;padding-right:14px}
table.law td.no a{font-family:"IBM Plex Mono",monospace;font-size:14px}
table.law p{margin:0;font-size:15px;line-height:1.85}
ul.plain,ol.plain{padding-left:22px;margin:8px 0}
ul.plain li,ol.plain li{margin:6px 0}
ol.skel{padding-left:26px;margin:8px 0}
ol.skel li{margin:6px 0}
.guide{white-space:pre-line;font-size:15px;color:var(--ink);border-left:2px solid var(--rule);padding:2px 0 2px 16px}
.pager{display:flex;justify-content:space-between;gap:16px;margin-top:44px;padding-top:14px;border-top:1px solid var(--rule);font-size:15px}
.pager a{max-width:48%}
details{margin-top:24px;border-top:1px solid var(--rule);padding-top:12px}
details>summary{cursor:pointer;font-weight:500;color:var(--ink2);padding:4px 0}
details[open]>summary{margin-bottom:10px}

/* chapter page */
table.disp{width:100%;border-collapse:collapse;font-size:15px;margin:8px 0 0}
table.disp th,table.disp td{text-align:left;vertical-align:top;padding:10px 14px 10px 0;border-bottom:1px solid var(--rule2)}
table.disp th{font-weight:500;color:var(--mute);font-size:13.5px;border-bottom:1px solid var(--rule)}
table.disp td{color:var(--ink)}
.issue{font-weight:700;margin:26px 0 0}
.note{font-size:14.5px;color:var(--ink2);margin:6px 0 0}
.concepts{padding-left:20px;margin:8px 0}
.concepts li{margin:6px 0}
.ch-rule{display:grid;grid-template-columns:150px minmax(0,1fr);gap:4px 20px;padding:14px 0;border-bottom:1px solid var(--rule2)}
.ch-rule p{margin:0;font-size:15.5px}
.toc-part{font-size:13px;color:var(--mute);margin:26px 0 0}

/* law page */
.law-jump{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:0 0 20px}
.law-jump input{flex:1;min-width:220px;border:1px solid var(--rule);background:var(--panel);padding:9px 11px;font-size:15px;border-radius:0}
.law-jump input:focus{outline:2px solid var(--acc);outline-offset:-1px}
.lchap{font-size:15px;font-weight:700;margin:34px 0 0;padding:0 0 6px;border-bottom:1px solid var(--ink)}
.lchap .r{font-weight:400;color:var(--mute);font-size:13px;margin-left:10px;font-family:"IBM Plex Mono",monospace}
.la{display:grid;grid-template-columns:84px minmax(0,1fr);gap:0 16px;padding:14px 0;border-bottom:1px solid var(--rule2);scroll-margin-top:24px}
.la .n{font-family:"IBM Plex Mono",monospace;font-size:14px;padding-top:2px}
.la .t p{margin:0 0 4px;line-height:1.9;font-size:15.5px}
.la .xr{font-size:13px;color:var(--mute);margin-top:6px}
.la .xr a{color:var(--ink2)}
.la.hit{background:var(--accbg);margin:0 -14px;padding:14px;border-bottom-color:transparent}

/* method page */
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:40px}
pre.tpl{background:var(--panel);border:1px solid var(--rule);padding:16px 18px;font-family:"Noto Sans TC",sans-serif;font-size:14.5px;line-height:1.9;white-space:pre-wrap;margin:0}
ul.check{list-style:none;padding:0;margin:8px 0}
ul.check li{padding:8px 0 8px 26px;position:relative;border-bottom:1px solid var(--rule2);font-size:15px}
ul.check li::before{content:"";position:absolute;left:0;top:14px;width:11px;height:11px;border:1px solid var(--ink)}
.empty{color:var(--mute);padding:18px 0}
.sh{font-size:13.5px;color:var(--mute);margin:28px 0 4px;font-weight:500}

/* motion: each motion answers a question. Page rise: "a new page arrived".
   Staggered rows: "these are the items in this list". Flash on jump: "this is
   where you landed". Everything under 320ms, and off under reduced motion. */
@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@keyframes flash{0%{background:var(--accbg)}100%{background:transparent}}
main .page{animation:rise .32s cubic-bezier(.2,.7,.2,1) both}
.index a.it{transition:background-color .18s ease,border-color .18s ease,color .18s ease}
a{transition:color .15s ease}
button{transition:background-color .15s ease,transform .1s ease}
button:active{transform:scale(.98)}
.big-input,.index input,.law-jump input{transition:border-color .18s ease,box-shadow .18s ease}
.big-input:focus{box-shadow:0 0 0 3px var(--accbg)}
.qtable tbody tr,.rows>.row,.la{animation:rise .28s cubic-bezier(.2,.7,.2,1) both}
.qtable tbody tr:nth-child(1){animation-delay:0ms}
.qtable tbody tr:nth-child(2){animation-delay:16ms}
.qtable tbody tr:nth-child(3){animation-delay:32ms}
.qtable tbody tr:nth-child(4){animation-delay:48ms}
.qtable tbody tr:nth-child(5){animation-delay:64ms}
.qtable tbody tr:nth-child(6){animation-delay:80ms}
.qtable tbody tr:nth-child(7){animation-delay:96ms}
.qtable tbody tr:nth-child(8){animation-delay:112ms}
.qtable tbody tr:nth-child(9){animation-delay:128ms}
.qtable tbody tr:nth-child(10){animation-delay:144ms}
.rows>.row:nth-child(1){animation-delay:0ms}
.rows>.row:nth-child(2){animation-delay:16ms}
.rows>.row:nth-child(3){animation-delay:32ms}
.rows>.row:nth-child(4){animation-delay:48ms}
.rows>.row:nth-child(5){animation-delay:64ms}
.rows>.row:nth-child(6){animation-delay:80ms}
.rows>.row:nth-child(7){animation-delay:96ms}
.rows>.row:nth-child(8){animation-delay:112ms}
.rows>.row:nth-child(9){animation-delay:128ms}
.rows>.row:nth-child(10){animation-delay:144ms}
details[open]>:not(summary){animation:rise .25s cubic-bezier(.2,.7,.2,1) both}
.la.hit{animation:flash 2.2s ease-out both;margin:0 -14px;padding:14px;border-bottom-color:transparent}
.qtable tbody tr:hover td{color:var(--acc)}
.qtable tbody tr td{transition:color .15s ease}
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{animation:none!important;transition:none!important}
}

/* responsive */
@media (max-width:980px){
  .frame{grid-template-columns:1fr}
  .index{position:static;height:auto;border-right:0;border-bottom:1px solid var(--rule);padding:14px 0 12px;display:flex;flex-wrap:wrap;align-items:center;gap:2px 4px}
  .index .brand{padding:0 12px 0 16px;width:auto}
  .index .sgl{display:none}
  .index .find{display:none}
  .index .grp{display:none}
  .index a.it{padding:6px 10px;border-left:0;border-bottom:2px solid transparent;font-size:14px}
  .index a.it.on{border-bottom-color:var(--acc);background:transparent}
  .index a.it small{display:none}
  main{padding:28px 18px 90px}
  .two{grid-template-columns:1fr;gap:24px}
}
@media (max-width:620px){
  h1{font-size:25px}
  .row{grid-template-columns:1fr;gap:2px}
  .row .rs{grid-column:1}
  .qtable td.q{width:auto;display:block;border:0;padding-bottom:0}
  .qtable tr{display:block;border-bottom:1px solid var(--rule2);padding:8px 0}
  .qtable td{display:block;border:0;padding:4px 0}
  .la{grid-template-columns:1fr;gap:2px}
  .la.hit{margin:0 -8px;padding:14px 8px}
  table.law td.no{display:block;width:auto;padding:12px 0 0}
  table.law td:not(.no){display:block;padding-top:4px}
  table.law tr{display:block;border-bottom:1px solid var(--rule2)}
  table.law td{border:0;padding-bottom:10px}
  .ch-rule{grid-template-columns:1fr}
  table.disp,table.disp tbody,table.disp tr,table.disp td{display:block}
  table.disp thead{display:none}
  table.disp td{padding:4px 0}
  table.disp tr{border-bottom:1px solid var(--rule2);padding:8px 0}
  .pager{flex-direction:column}
  .pager a{max-width:none}
}
</style>
</head>
<body>
<div class="frame">
  <aside class="index" aria-label="站內導覽">
    <a class="brand" href="#/">刑事訴訟法<span class="sgl">考前查詢</span></a>
    <div class="find"><input id="gsearch" type="search" aria-label="搜尋全站" placeholder="搜尋條號或關鍵字"
      onkeydown="if(event.key==='Enter'){location.hash='#/search?q='+encodeURIComponent(this.value.trim());this.blur();}"></div>
    <nav id="nav">
      <a class="it" href="#/" data-nav="home">首頁</a>
      <a class="it" href="#/law" data-nav="law">法條</a>
      <a class="it" href="#/chapters" data-nav="chapters">章節規則</a>
      <a class="it" href="#/cases" data-nav="cases">實例題</a>
      <a class="it" href="#/method" data-nav="method">寫作步驟</a>
    </nav>
    <div id="ix"></div>
  </aside>
  <main><div class="page" id="main"></div></main>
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
const conf = c => c === "書中段落可對應" ? ["ok", "書中段落可對應"]
  : c === "部分對應" ? ["part", "部分對應"] : ["low", "待對照"];
const paras = t => String(t || "").split("\n").filter(Boolean).map(x => `<p>${esc(x)}</p>`).join("");
const CASES_IN = id => D.cases.filter(c => c.chapter_id === id);
const short = s => String(s || "").replace(/^第[一二三四五六七八九十之\s]*章\s*/, "");

/* ---------- index column ---------- */
function renderIndex(active) {
  const chapters = ["上冊", "下冊"].map(part => {
    const items = D.chapters.filter(c => c.part === part).map(c =>
      `<a class="it${active === "chapter/" + c.id ? " on" : ""}" href="#/chapter/${encodeURIComponent(c.id)}">${esc(c.id)}　${esc(c.title)}</a>`).join("");
    return `<div class="grp">${part}</div>${items}`;
  }).join("");
  const cs = D.cases.map(c => `<a class="it${active === "case/" + c.id ? " on" : ""}" href="#/case/${encodeURIComponent(c.id)}">${esc(c.id)}　${esc(c.title)}</a>`).join("");
  $("#ix").innerHTML = `<div class="grp">章節</div>${chapters}<div class="grp">實例題（${D.cases.length}）</div>
    <details style="border:0;margin:0;padding:0"><summary style="padding:5px 20px;font-size:14.5px;color:var(--ink2);cursor:pointer">展開 48 題</summary>${cs}</details>`;
}

/* ---------- routing ---------- */
function setNav(key) { document.querySelectorAll("#nav a").forEach(a => a.classList.toggle("on", a.dataset.nav === key)); }
function route() {
  const raw = location.hash.replace(/^#\/?/, "");
  const [path, qs] = raw.split("?");
  const parts = path.split("/").map(p => { try { return decodeURIComponent(p); } catch (e) { return p; } });
  const q = new URLSearchParams(qs || "");
  const head = parts[0] || "";
  setNav(head === "case" ? "cases" : head === "chapter" ? "chapters" : head || "home");
  renderIndex(head === "case" ? "case/" + parts[1] : head === "chapter" ? "chapter/" + parts[1] : "");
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
  if (!(head === "law" && parts[1])) window.scrollTo(0, 0);
}
window.addEventListener("hashchange", route);
document.addEventListener("keydown", e => {
  if (e.key === "/" && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) {
    e.preventDefault(); $("#gsearch").focus();
  }
});

/* ---------- home ---------- */
function viewHome() {
  const rows = ST.topics.map(t => `<tr data-q="${esc(t.q)}"><td class="q">${esc(t.q)}</td><td>${chips(t.arts)}</td></tr>`).join("");
  $("#main").innerHTML = `
    <h1>刑事訴訟法</h1>
    <p class="lede">條文全文可以搜尋，每一題都標了要翻的條號，每一章都整理了規則與學說的分歧。</p>
    <div class="next"><span>距離考試</span><b id="cd">—</b><span class="small">2026-12-21 13:20，時段依課綱推定</span></div>
    <input class="big-input" id="tq" type="search" placeholder="輸入問題，例如：自白、搜索、告訴" oninput="filterTopics(this.value)" aria-label="篩選問題">
    <table class="qtable" id="topics"><tbody>${rows}</tbody></table>

    <h2>考試時怎麼用</h2>
    <ol class="steps">
      <li><div class="nm"><a href="#/method">先讀寫作步驟</a></div><p class="bd">七個步驟，每一題都照同一個順序寫。</p></li>
      <li><div class="nm">用問題找條號</div><p class="bd">上面的表列出每個問題要翻的條號。蓋住右邊，自己能說出幾題？</p></li>
      <li><div class="nm"><a href="#/cases">讀完整擬答</a></div><p class="bd">每題有結論、爭點、要件、涵攝與反面見解，並附相關條文原文。</p></li>
    </ol>

    <h2>考前的時間表</h2>
    <table class="fact">
      <tr><th>日期</th><td>2026-12-21（週一）</td></tr>
      <tr><th>時間</th><td>13:20–15:10（依課綱推定，公告未載明時段）</td></tr>
      <tr><th>地點</th><td>台積館 121（依課綱推定）</td></tr>
      <tr><th>形式</th><td>申論題，以實例題為主。考場提供刑事訴訟法條文，不得攜帶書籍。</td></tr>
      <tr><th>範圍</th><td>上冊第 1–7 章；下冊第 14–17 章、第 19 章</td></tr>
    </table>`;
  tickCountdown();
}
function filterTopics(v) {
  const k = v.trim();
  document.querySelectorAll("#topics tr").forEach(el => {
    el.style.display = !k || el.dataset.q.includes(k) ? "" : "none";
  });
}
function tickCountdown() {
  const el = $("#cd");
  if (!el) return;
  const ms = EXAM - new Date();
  if (ms <= 0) { el.textContent = "考試時間已到"; return; }
  const d = Math.floor(ms / 86400000), h = Math.floor(ms % 86400000 / 3600000), m = Math.floor(ms % 3600000 / 60000);
  el.textContent = `${d} 天 ${h} 小時 ${m} 分`;
}

/* ---------- law ---------- */
function lawRow(a) {
  const refs = (D.article_cases[a.no] || []).map(id => {
    const c = CASE[id]; return c ? `<a href="#/case/${encodeURIComponent(id)}">${esc(id)} ${esc(c.title)}</a>` : "";
  }).filter(Boolean).join("、");
  return `<div class="la" id="a-${esc(a.no)}">
    <div class="n">第${esc(a.no)}條</div>
    <div class="t">${paras(a.text)}${refs ? `<div class="xr">本站案例引用：${refs}</div>` : ""}</div>
  </div>`;
}
function viewLaw(target, q) {
  const k = (q.get("q") || "").trim();
  const isNo = /^\d+(-\d+)?$/.test(k);
  let list = D.articles;
  if (isNo) list = list.filter(a => a.no === k || a.no.startsWith(k + "-"));
  else if (k) list = list.filter(a => a.text.includes(k) || a.no === k);
  let body = "", cur = null;
  for (const a of list) {
    if (a.chapter !== cur) {
      cur = a.chapter;
      const range = D.articles.filter(x => x.chapter === cur);
      body += `<div class="lchap">${esc(cur)}<span class="r">§${esc(range[0].no)}–${esc(range[range.length - 1].no)}</span></div>`;
    }
    body += lawRow(a);
  }
  $("#main").innerHTML = `
    <div class="page wide" style="max-width:900px">
    <h1>法條</h1>
    <p class="lede">輸入條號（如 156）直接跳到該條，輸入文字搜尋全文。每條下方列出本站哪些案例引用了它。</p>
    <div class="law-jump">
      <input id="lq" type="search" value="${esc(k)}" aria-label="條號或關鍵字" placeholder="條號（156）或關鍵字（自白）"
        onkeydown="if(event.key==='Enter'){location.hash='#/law?q='+encodeURIComponent(this.value.trim());}">
      <span class="small">共 ${D.articles.length} 條</span>
    </div>
    ${body || '<p class="empty">找不到符合的條文。</p>'}
    </div>`;
  if (target) {
    const el = document.getElementById("a-" + target);
    if (el) { el.classList.add("hit"); setTimeout(() => el.scrollIntoView({block: "start"}), 0); }
  }
}

/* ---------- chapters ---------- */
function viewChapters() {
  const part = p => `<p class="toc-part">${p}</p>` + D.chapters.filter(c => c.part === p).map(c => {
    const s = ST.chapters[c.id] || {};
    return `<div class="row" style="grid-template-columns:84px minmax(0,1fr) auto">
      <a class="rid" href="#/chapter/${encodeURIComponent(c.id)}" style="font-family:'IBM Plex Mono',monospace;font-size:13px;color:var(--mute)">${esc(c.id)}</a>
      <a class="rt" href="#/chapter/${encodeURIComponent(c.id)}" style="color:var(--ink)">${esc(c.title)}</a>
      <span class="tag">${CASES_IN(c.id).length} 題</span>
      <p class="rs" style="grid-column:2">${esc(s.summary || "")}</p></div>`;
  }).join("");
  $("#main").innerHTML = `<div class="page">
    <h1>章節規則</h1>
    <p class="lede">每章列出核心規則、基本概念，以及有爭議的問題。有爭議的地方兩種見解都要寫，再說明本文採哪一說。</p>
    ${part("上冊")}${part("下冊")}</div>`;
}

function viewChapter(id) {
  const c = CH[id];
  if (!c) return ($("#main").innerHTML = `<div class="page"><p class="empty">找不到此章。</p></div>`);
  const s = ST.chapters[id] || {summary: "", rules: [], concepts: [], disputes: []};
  const rules = (s.rules || []).map(r => `<div class="ch-rule"><div>${r.arts.map(chip).join(" ")}</div><p>${esc(r.rule)}</p></div>`).join("");
  const concepts = (s.concepts || []).length ? `<ul class="concepts">${s.concepts.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : "";
  const disputes = (s.disputes || []).map(d => `<p class="issue">${esc(d.issue)}</p>
      <table class="disp"><thead><tr><th>見解</th><th>內容</th></tr></thead><tbody>
      ${d.views.map((v, i) => `<tr><td style="width:84px;color:var(--mute)">見解${"一二三四五六".charAt(i)}</td><td>${esc(v)}</td></tr>`).join("")}
      </tbody></table>
      <p class="note">寫作提醒：${esc(d.note)}</p>`).join("");
  const cs = CASES_IN(id).map(x => {
    const [cls, txt] = conf(x.confidence);
    return `<a class="row" href="#/case/${encodeURIComponent(x.id)}">
      <div class="rid">${esc(x.id)}</div><div class="rt">${esc(x.title)}</div><span class="tag ${cls}">${txt}</span>
      <p class="rs">${esc((x.issues || []).join("、"))}</p></a>`;
  }).join("");
  const orig = (c.concepts || []).map(k => `<h3>${esc(k.heading)}　<span class="small">pdf ${esc(k.pdf_page)}</span></h3><p class="mute">${esc(k.summary)}</p>`).join("");
  $("#main").innerHTML = `<div class="page">
    <p class="crumb"><a href="#/chapters">章節規則</a> ／ ${esc(c.part)}</p>
    <h1>${esc(c.id)}　${esc(c.title)}</h1>
    <p class="lede">${esc(s.summary)}</p>

    <h2>核心規則</h2>
    ${rules || '<p class="mute">本章規則尚待整理。</p>'}
    ${concepts ? `<h2>基本概念</h2>${concepts}` : ""}
    ${disputes ? `<h2>學說與實務的分歧</h2>${disputes}` : ""}
    <h2>本章實例題（${CASES_IN(id).length}）</h2>
    <div class="rows">${cs || '<p class="empty">本章無實例題。</p>'}</div>
    <details><summary>原書概念摘要</summary>${orig}</details>
  </div>`;
}

/* ---------- cases ---------- */
function viewCases(q) {
  const ch = q.get("ch") || "all";
  const k = (q.get("q") || "").trim();
  let list = D.cases;
  if (ch !== "all") list = list.filter(c => c.chapter_id === ch);
  if (k) list = list.filter(c => JSON.stringify(c).includes(k));
  const opts = D.chapters.map(c => `<option value="${esc(c.id)}">${esc(c.id)}　${esc(c.title)}</option>`).join("");
  const items = list.map(c => {
    const [cls, txt] = conf(c.confidence);
    return `<a class="row" href="#/case/${encodeURIComponent(c.id)}">
      <div class="rid">${esc(c.id)}</div><div class="rt">${esc(c.title)}</div><span class="tag ${cls}">${txt}</span>
      <p class="rs">${esc((c.issues || []).slice(0, 4).join("、"))}</p></a>`;
  }).join("");
  $("#main").innerHTML = `<div class="page">
    <h1>實例題</h1>
    <p class="lede">每題有題目、結論、完整擬答、相關條文原文，以及答題骨架與得分要點。</p>
    <div class="law-jump">
      <select id="chsel" aria-label="章節" style="border:1px solid var(--rule);background:var(--panel);padding:8px 10px;font-size:14.5px;border-radius:0;min-width:200px">
        <option value="all">全部章節</option>${opts}</select>
      <input id="cq" type="search" value="${esc(k)}" aria-label="搜尋實例題" placeholder="搜尋題目或爭點">
      <button class="tag" style="border:1px solid var(--ink);background:var(--ink);color:#fff;padding:8px 14px;cursor:pointer" onclick="applyCaseFilter()">篩選</button>
    </div>
    <p class="small">${list.length} 題</p>
    <div class="rows">${items || '<p class="empty">沒有符合的實例題。</p>'}</div>
  </div>`;
  document.getElementById("cq").addEventListener("keydown", e => { if (e.key === "Enter") applyCaseFilter(); });
  document.getElementById("chsel").value = ch;
}
function applyCaseFilter() {
  const ch = document.getElementById("chsel").value;
  const k = document.getElementById("cq").value.trim();
  location.hash = "#/cases?ch=" + encodeURIComponent(ch) + (k ? "&q=" + encodeURIComponent(k) : "");
}

function viewCase(id) {
  const c = CASE[id];
  if (!c) return ($("#main").innerHTML = `<div class="page"><p class="empty">找不到此題。</p></div>`);
  const i = D.cases.indexOf(c);
  const prev = D.cases[i - 1], next = D.cases[i + 1];
  const [cls, txt] = conf(c.confidence);
  const f = c.full || {conclusion: "", sections: []};
  const law = (c.arts || []).map(n => ART[n]).filter(Boolean).map(a => `<tr>
      <td class="no"><a href="#/law/${encodeURIComponent(a.no)}">第${esc(a.no)}條</a></td>
      <td><p>${paras(a.text).replace(/<\/?p>/g, m => m === "<p>" ? "" : "<br>").replace(/<br>$/, "")}</p></td></tr>`).join("");
  const secs = f.sections.map(s => `<div class="sec"><h3>${esc(s.h)}</h3>${s.p.map(x => `<p>${esc(x)}</p>`).join("")}</div>`).join("");
  const bref = (c.book_refs || []).map(b => `<li>pdf ${esc(b.pdf_page)}：${esc(b.note)}</li>`).join("");
  $("#main").innerHTML = `<div class="page">
    <p class="crumb"><a href="#/cases">實例題</a> ／ <a href="#/chapter/${encodeURIComponent(c.chapter_id)}">${esc(c.chapter_id)}</a></p>
    <h1>${esc(c.id)}　${esc(c.title)}</h1>
    <p class="meta"><span class="tag ${cls}">${txt}</span></p>

    <h2>題目</h2>
    <div class="qtext"><p>${esc(c.facts)}</p>
      ${(c.questions || []).length ? `<ol>${c.questions.map(q => `<li>${esc(q)}</li>`).join("")}</ol>` : ""}</div>

    <h2>結論</h2>
    <div class="concl"><p class="lb">本文結論</p><p>${esc(f.conclusion)}</p></div>

    <h2>完整擬答</h2>
    ${secs}

    <h2>相關條文原文</h2>
    ${law ? `<table class="law">${law}</table>` : '<p class="mute">本題未標註條號。</p>'}
    <p class="small" style="margin-top:8px">條號由擬答中的 § 標記自動抽取。標示為刑法的條文（如「刑 §3」）不納入。</p>

    <h2>爭點</h2>
    <ul class="plain">${(c.issues || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul>
    <h2>答題骨架</h2>
    <ol class="skel">${(c.answer_outline || []).map(x => `<li>${esc(x)}</li>`).join("")}</ol>

    <h2>寫作架構</h2>
    <div class="guide">${esc(c.writing_guide || "")}</div>
    <h2>得分要點</h2>
    <ul class="plain">${(c.key_points || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul>
    ${c.exam_tips ? `<h2>考試提醒</h2><p>${esc(c.exam_tips)}</p>` : ""}
    <p class="small">寫作步驟見<a href="#/method">寫作步驟</a>。</p>

    <details><summary>原稿擬答（舊版摘要，供對照）</summary>
      ${(c.model_answer || []).map(p => `<p>${esc(p)}</p>`).join("")}
      ${bref ? `<p class="small" style="margin-top:12px">原書對照</p><ul class="plain small">${bref}</ul>` : ""}
    </details>

    <div class="pager">
      ${prev ? `<a href="#/case/${encodeURIComponent(prev.id)}">← ${esc(prev.id)}　${esc(prev.title)}</a>` : "<span></span>"}
      ${next ? `<a href="#/case/${encodeURIComponent(next.id)}" style="text-align:right">${esc(next.id)}　${esc(next.title)} →</a>` : "<span></span>"}
    </div>
  </div>`;
}

/* ---------- method ---------- */
function viewMethod() {
  const M = ST.method;
  const steps = M.steps.map(s => `<li><div class="nm">${esc(s.name)}</div><p class="bd">${esc(s.body)}</p></li>`).join("");
  $("#main").innerHTML = `<div class="page wide">
    <h1>${esc(M.title)}</h1>
    <p class="lede">${esc(M.intro)}</p>
    <div class="two">
      <div>
        <h2>七個步驟</h2>
        <ol class="steps">${steps}</ol>
      </div>
      <div>
        <h2>答題模板</h2>
        <pre class="tpl" id="tpl">${esc(M.template)}</pre>
        <p style="margin-top:10px"><button class="tag" style="border:1px solid var(--ink);background:transparent;padding:6px 12px;cursor:pointer" onclick="copyTpl(this)">複製模板</button></p>
        <h2>時間分配</h2>
        <ul class="check">${M.time.map(x => `<li>${esc(x)}</li>`).join("")}</ul>
      </div>
    </div>
    <h2>常見失分</h2>
    <ul class="check">${M.mistakes.map(x => `<li>${esc(x)}</li>`).join("")}</ul>
    <h2>考試前一晚</h2>
    <ul class="check">
      <li>背的是條號地圖上的階段與條號範圍，不是條文本身。</li>
      <li>用問題表自測：蓋住條號，能說出幾題？</li>
      <li>挑三題實例題，只寫結論與爭點，計時 10 分鐘。</li>
      <li>比對考卷附的條文與本站條文。兩者不同時，以考卷為準。</li>
    </ul>
  </div>`;
}
function copyTpl(btn) {
  const t = $("#tpl").innerText;
  if (navigator.clipboard) navigator.clipboard.writeText(t).then(() => { btn.textContent = "已複製"; });
}

/* ---------- search ---------- */
function viewSearch(q) {
  const k = q.trim();
  if (!k) return viewHome();
  const arts = D.articles.filter(a => a.no === k || a.text.includes(k)).slice(0, 60);
  const cases = D.cases.filter(c => JSON.stringify(c).includes(k));
  const rules = [];
  for (const [cid, ch] of Object.entries(ST.chapters)) for (const r of ch.rules || []) if (r.rule.includes(k)) rules.push({cid, r});
  const topics = ST.topics.filter(t => t.q.includes(k));
  $("#main").innerHTML = `<div class="page">
    <h1>搜尋：${esc(k)}</h1>
    <h2>問題（${topics.length}）</h2>
    <table class="qtable"><tbody>${topics.map(t => `<tr><td class="q">${esc(t.q)}</td><td>${chips(t.arts)}</td></tr>`).join("") || '<tr><td class="empty">沒有符合的問題。</td></tr>'}</tbody></table>
    <h2>規則（${rules.length}）</h2>
    ${rules.map(x => `<div class="ch-rule"><div>${x.r.arts.map(chip).join(" ")}</div><p>${esc(x.r.rule)}　<a class="small" href="#/chapter/${encodeURIComponent(x.cid)}">${esc(x.cid)}</a></p></div>`).join("") || '<p class="empty">沒有符合的規則。</p>'}
    <h2>條文（${arts.length}${arts.length === 60 ? "，僅列前 60" : ""}）</h2>
    <table class="law">${arts.map(a => `<tr><td class="no"><a href="#/law/${encodeURIComponent(a.no)}">第${esc(a.no)}條</a></td><td><p>${esc(a.text.split("\n")[0]).slice(0, 160)}</p></td></tr>`).join("") || '<tr><td class="empty">沒有符合的條文。</td></tr>'}</table>
    <h2>實例題（${cases.length}）</h2>
    <div class="rows">${cases.map(c => `<a class="row" href="#/case/${encodeURIComponent(c.id)}"><div class="rid">${esc(c.id)}</div><div class="rt">${esc(c.title)}</div><span></span></a>`).join("") || '<p class="empty">沒有符合的實例題。</p>'}</div>
  </div>`;
}

route();
tickCountdown();
setInterval(tickCountdown, 30000);
</script>
</body>
</html>
"""

html = TEMPLATE.replace("__DATA__", payload)
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(html)
print(f"wrote {OUT} ({len(html)//1024} KB); articles={len(ARTICLES)} cases={len(CASES)}; "
      f"cases with article refs={sum(1 for c in CASES if c['arts'])}")

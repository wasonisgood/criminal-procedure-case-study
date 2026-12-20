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
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>刑事訴訟法 考前速查</title>
<meta name="description" content="刑事訴訟法期末考前速查：條文全文可搜尋，問題反查條號，章節規則與學說對立，申論寫作架構，48 題實例題完整擬答與相關條文原文。">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Noto+Sans+TC:wght@400;500;700;900&display=swap" rel="stylesheet">
<style>
/* 色彩：冷灰紙面、墨黑文字、群青為唯一強調色；三色標示條文所屬編章 */
:root{
  --paper:#eef1f5; --panel:#ffffff; --ink:#0d1726; --ink2:#3a4558; --mute:#6b7689;
  --line:#c9d1dd; --line2:#e1e6ee; --accent:#1f3fae;
  --g1:#1f3fae; --g2:#a33b2c; --g3:#2f6b4f;
  --ok:#2f6b4f; --warn:#8a6100;
  --sans:"Noto Sans TC","PingFang TC","Microsoft JhengHei",system-ui,-apple-system,sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,"Cascadia Mono",Consolas,monospace;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.8}
a{color:inherit}
button,input,select{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

/* 頂列 */
.top{position:sticky;top:0;z-index:30;background:var(--ink);color:#fff}
.top-in{max-width:1180px;margin:0 auto;display:flex;align-items:center;gap:22px;padding:0 24px;height:56px}
.wm{font-weight:900;font-size:16px;letter-spacing:.02em;text-decoration:none;white-space:nowrap}
.wm span{font-family:var(--mono);font-weight:500;font-size:12px;color:#9fb0cf;margin-left:8px;letter-spacing:0}
.nav{display:flex;gap:4px;height:100%}
.nav a{display:flex;align-items:center;padding:0 12px;text-decoration:none;color:#c3cde0;font-size:14px;border-bottom:2px solid transparent;white-space:nowrap}
.nav a:hover{color:#fff}
.nav a.on{color:#fff;border-bottom-color:#7f97f0}
.sbox{margin-left:auto;display:flex;align-items:center;gap:8px;background:#222e42;border:1px solid #33425a;padding:0 10px;height:34px;min-width:260px}
.sbox input{flex:1;background:transparent;border:0;color:#fff;font-size:14px;outline:none;min-width:0}
.sbox input::placeholder{color:#8c9bb5}
.sbox kbd{font-family:var(--mono);font-size:11px;color:#8c9bb5;border:1px solid #475673;padding:0 5px;line-height:18px}

/* 版面 */
main{max-width:1180px;margin:0 auto;padding:44px 24px 120px}
.doc{max-width:860px}
.eyebrow{font-family:var(--mono);font-size:12px;color:var(--accent);letter-spacing:.04em;margin:0 0 12px;text-transform:uppercase}
h1{font-size:40px;line-height:1.2;margin:0 0 14px;font-weight:900;letter-spacing:-.01em;text-wrap:balance}
h2{font-size:18px;margin:52px 0 16px;padding-bottom:10px;border-bottom:2px solid var(--ink);font-weight:900;display:flex;align-items:baseline;gap:12px}
h2 .n{font-family:var(--mono);font-size:13px;color:var(--accent);font-weight:500}
h3{font-size:15px;margin:22px 0 8px;font-weight:700}
.lede{font-size:16px;color:var(--ink2);max-width:700px;margin:0 0 26px}
p{margin:0 0 10px}
.mute{color:var(--mute)}
.sm{font-size:12.5px;color:var(--mute)}
.tabular{font-variant-numeric:tabular-nums}
.field{width:100%;border:1px solid var(--line);background:var(--panel);padding:12px 14px;font-size:15px;outline:none}
.field:focus{border-color:var(--ink)}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.btn{border:1px solid var(--ink);background:var(--ink);color:#fff;padding:9px 16px;font-size:14px;cursor:pointer}
.btn.ghost{background:transparent;color:var(--ink)}
.btn:hover{background:var(--accent);border-color:var(--accent)}
.sel{border:1px solid var(--line);background:var(--panel);padding:9px 10px;font-size:14px;min-width:200px}

/* 首頁：考試資訊 */
.hero{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:40px;align-items:end;margin-bottom:36px}
.clock{background:var(--ink);color:#fff;padding:22px 22px 20px}
.clock .k{font-size:12px;color:#9fb0cf}
.clock .v{font-family:var(--mono);font-size:30px;font-weight:600;letter-spacing:-.02em;margin:6px 0 4px;font-variant-numeric:tabular-nums}
.clock .s{font-size:12.5px;color:#9fb0cf}
.facts{width:100%;border-collapse:collapse;font-size:14.5px}
.facts th,.facts td{padding:10px 0;border-bottom:1px solid var(--line2);text-align:left;vertical-align:top}
.facts th{width:84px;font-weight:500;color:var(--mute)}
.steps{list-style:none;counter-reset:s;padding:0;margin:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0;border-top:1px solid var(--line)}
.steps li{counter-increment:s;padding:18px 18px 18px 0;border-bottom:1px solid var(--line2)}
.steps li+li{padding-left:18px;border-left:1px solid var(--line2)}
.steps li::before{content:counter(s,decimal-leading-zero);font-family:var(--mono);color:var(--accent);font-size:13px;display:block;margin-bottom:6px}
.steps .nm{font-weight:700;font-size:15px;margin-bottom:4px}
.steps .bd{color:var(--ink2);font-size:14px;margin:0}

/* 條文 chip */
.arts{display:flex;flex-wrap:wrap;gap:6px}
.art{display:inline-block;font-family:var(--mono);font-size:12.5px;line-height:1;padding:6px 8px;border:1px solid var(--ink);color:var(--ink);text-decoration:none;background:var(--panel);white-space:nowrap}
.art:hover{background:var(--accent);border-color:var(--accent);color:#fff}
.art.miss{border-style:dashed;color:var(--mute);border-color:var(--mute)}
.art.g1{border-color:var(--g1)} .art.g2{border-color:var(--g2)} .art.g3{border-color:var(--g3)}

/* 問題速查 */
.qlist{border-top:1px solid var(--line)}
.qrow{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px 24px;align-items:center;padding:14px 0;border-bottom:1px solid var(--line2)}
.qrow .q{font-size:15px;font-weight:500}

/* 階段表 */
.stg{width:100%;border-collapse:collapse;font-size:14px}
.stg th{text-align:left;font-weight:500;color:var(--mute);font-size:12.5px;padding:8px 12px 8px 0;border-bottom:1px solid var(--ink)}
.stg td{padding:14px 12px 14px 0;border-bottom:1px solid var(--line2);vertical-align:top}
.stg td.st{width:190px;font-weight:700}
.stg td.nt{color:var(--ink2);font-size:13.5px}
.bar{width:4px;display:inline-block;height:14px;vertical-align:-2px;margin-right:8px}

/* 章節卡 */
.chgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0 0;border-top:1px solid var(--line)}
.chc{display:block;text-decoration:none;padding:18px 18px 18px 0;border-bottom:1px solid var(--line2)}
.chc:nth-child(3n+2),.chc:nth-child(3n){padding-left:18px;border-left:1px solid var(--line2)}
.chc:hover .ct{color:var(--accent)}
.chc .id{font-family:var(--mono);font-size:12px;color:var(--mute)}
.chc .ct{font-weight:900;font-size:16px;margin:4px 0 6px;line-height:1.4}
.chc .cs{font-size:13px;color:var(--ink2);margin:0}
.group{font-size:13px;color:var(--mute);margin:34px 0 0;font-weight:500;display:flex;align-items:center;gap:10px}
.group::after{content:"";flex:1;height:1px;background:var(--line)}

/* 規則表 */
.rules{border-top:1px solid var(--line)}
.rule{display:grid;grid-template-columns:150px minmax(0,1fr);gap:8px 28px;padding:16px 0;border-bottom:1px solid var(--line2)}
.rule p{margin:0;font-size:15px}
.concepts{margin:0;padding-left:20px}
.concepts li{margin:6px 0;color:var(--ink2)}

/* 學說對立 */
.dispute{border:1px solid var(--line);background:var(--panel);margin:0 0 18px}
.dispute .issue{padding:14px 18px;border-bottom:1px solid var(--line2);font-weight:700;margin:0}
.views{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}
.view{padding:14px 18px;border-right:1px solid var(--line2);font-size:14.5px}
.view:last-child{border-right:0}
.view b{display:block;font-family:var(--mono);font-size:12px;color:var(--mute);font-weight:500;margin-bottom:4px}
.note{padding:12px 18px;background:#f5f7fb;border-top:1px solid var(--line2);font-size:14px;color:var(--ink2)}
.note b{color:var(--accent)}

/* 法條 */
.lawwrap{display:grid;grid-template-columns:200px minmax(0,1fr);gap:40px}
.toc{position:sticky;top:76px;align-self:start;max-height:calc(100vh - 100px);overflow:auto;padding-right:6px}
.toc .gh{font-size:12px;color:var(--mute);margin:14px 0 6px;font-weight:700;letter-spacing:.02em}
.toc .gh:first-child{margin-top:0}
.toc a{display:flex;gap:8px;align-items:center;text-decoration:none;padding:5px 0 5px 10px;font-size:13.5px;color:var(--ink2);border-left:3px solid transparent}
.toc a:hover{color:var(--ink);background:#e4e9f2}
.toc a .dot{width:8px;height:8px;flex:none}
.lawart{display:grid;grid-template-columns:104px minmax(0,1fr);gap:0 22px;padding:18px 0;border-bottom:1px solid var(--line2);scroll-margin-top:80px}
.lawart .no{font-family:var(--mono);font-size:15px;font-weight:600;padding-top:1px}
.lawart .tx p{margin:0 0 4px;font-size:15.5px;line-height:1.9}
.lawart .refs{margin-top:8px;font-size:12.5px;color:var(--mute)}
.lawart .refs a{color:var(--ink2);text-decoration:none;border-bottom:1px solid var(--line)}
.lawart .refs a:hover{color:var(--accent);border-color:var(--accent)}
.lawart.hit{background:#dfe6f8;margin:0 -16px;padding:18px 16px}
.band{display:flex;align-items:center;gap:10px;margin:34px 0 0;padding:10px 0;border-bottom:2px solid var(--ink);font-weight:900;font-size:14px}
.band i{width:10px;height:10px;display:inline-block}
.band span{font-weight:500;color:var(--mute);font-size:12.5px;margin-left:auto;font-family:var(--mono)}

/* 實例題列表 */
.clist{border-top:1px solid var(--line)}
.citem{display:grid;grid-template-columns:86px minmax(0,1fr) auto;gap:4px 18px;align-items:baseline;padding:16px 0;border-bottom:1px solid var(--line2);text-decoration:none}
.citem:hover .ct{color:var(--accent)}
.citem .id{font-family:var(--mono);font-size:13px;color:var(--mute)}
.citem .ct{font-weight:700;font-size:16px}
.citem .is{grid-column:2;font-size:13.5px;color:var(--ink2);margin:0}
.tag{font-size:12px;padding:2px 8px;border:1px solid currentColor;white-space:nowrap}
.t-ok{color:var(--ok)} .t-part{color:var(--warn)} .t-low{color:var(--g2)}

/* 單題 */
.crumb{font-size:13px;color:var(--mute);margin-bottom:14px}
.crumb a{color:var(--mute)}
.meta{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:6px;font-family:var(--mono);font-size:13px;color:var(--mute)}
.qbox{background:var(--panel);border:1px solid var(--line);padding:20px 22px;font-size:16px;line-height:1.95}
.qbox ol{margin:12px 0 0;padding-left:22px}
.concl{background:var(--ink);color:#fff;padding:18px 22px;margin:22px 0 0}
.concl .k{font-family:var(--mono);font-size:12px;color:#9fb0cf;margin-bottom:6px}
.concl .v{font-size:16px;line-height:1.85;font-weight:500}
.sec{margin-top:26px;border-left:3px solid var(--accent);padding:2px 0 2px 18px}
.sec h3{margin:0 0 6px;font-size:15px;color:var(--accent)}
.sec p{font-size:15.5px;line-height:1.95;margin:0 0 10px;color:var(--ink)}
.sec p:last-child{margin-bottom:0}
.skel{list-style:none;counter-reset:k;padding:0;margin:0}
.skel li{counter-increment:k;position:relative;padding:10px 0 10px 42px;border-bottom:1px solid var(--line2);font-size:15px}
.skel li::before{content:counter(k);position:absolute;left:0;top:11px;font-family:var(--mono);font-size:12.5px;width:28px;height:28px;border:1px solid var(--ink);display:grid;place-items:center}
.lawbox{border:1px solid var(--line);background:var(--panel)}
.lawbox .lb{display:grid;grid-template-columns:100px minmax(0,1fr);gap:0 18px;padding:14px 18px;border-bottom:1px solid var(--line2)}
.lawbox .lb:last-child{border-bottom:0}
.lawbox .no{font-family:var(--mono);font-weight:600;font-size:14px}
.lawbox .tx p{margin:0 0 4px;font-size:14.8px;line-height:1.9}
.pts{margin:0;padding-left:20px}
.pts li{margin:7px 0}
.guide{border:1px solid var(--line);background:var(--panel);padding:16px 18px;white-space:pre-line;font-size:15px}
.pager{display:flex;justify-content:space-between;gap:16px;margin-top:48px;border-top:1px solid var(--line);padding-top:16px;font-size:14px}
.pager a{text-decoration:none;max-width:48%}
.pager a:hover{color:var(--accent)}
details{margin-top:14px}
details>summary{cursor:pointer;font-weight:700;font-size:14.5px;padding:10px 0;border-bottom:1px solid var(--line);list-style:none}
details>summary::-webkit-details-marker{display:none}
details>summary::after{content:"＋";float:right;font-family:var(--mono);color:var(--mute)}
details[open]>summary::after{content:"－"}

/* 寫作架構 */
.method{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:40px;align-items:start}
.procs{list-style:none;counter-reset:s;padding:0;margin:0;border-top:1px solid var(--line)}
.procs li{counter-increment:s;display:grid;grid-template-columns:52px minmax(0,1fr);gap:0 14px;padding:16px 0;border-bottom:1px solid var(--line2)}
.procs li::before{content:counter(s,decimal-leading-zero);font-family:var(--mono);color:var(--accent);font-size:14px;padding-top:3px}
.procs .nm{font-weight:700;font-size:15.5px}
.procs .bd{margin:2px 0 0;color:var(--ink2);font-size:14.5px}
.tpl{background:var(--ink);color:#e6ecf7;padding:20px 22px;font-family:var(--mono);font-size:13.5px;line-height:1.85;white-space:pre-wrap;margin:0}
.check{list-style:none;padding:0;margin:0}
.check li{padding:10px 0 10px 28px;position:relative;border-bottom:1px solid var(--line2);font-size:14.5px}
.check li::before{content:"";position:absolute;left:0;top:15px;width:11px;height:11px;border:1px solid var(--ink)}
.empty{color:var(--mute);padding:22px 0}
.search-hd{font-size:13px;color:var(--mute);margin:30px 0 6px;font-weight:700;border-bottom:1px solid var(--line);padding-bottom:6px}

@media (max-width:980px){
  .hero{grid-template-columns:1fr;gap:24px}
  .steps{grid-template-columns:1fr}
  .steps li+li{padding-left:0;border-left:0}
  .chgrid{grid-template-columns:1fr 1fr}
  .chc:nth-child(3n+2),.chc:nth-child(3n){padding-left:0;border-left:0}
  .chc:nth-child(2n){padding-left:18px;border-left:1px solid var(--line2)}
  .lawwrap{grid-template-columns:1fr}
  .toc{position:static;max-height:none;display:flex;flex-wrap:wrap;gap:4px 14px}
  .toc .gh{width:100%}
  .method{grid-template-columns:1fr}
  .sbox{min-width:0;flex:1}
}
@media (max-width:720px){
  .top-in{flex-wrap:wrap;height:auto;padding:10px 16px;gap:8px 14px}
  .nav{order:3;width:100%;overflow-x:auto;height:auto}
  .nav a{padding:8px 10px}
  .sbox{order:2;margin-left:0;width:100%;min-width:0}
  main{padding:30px 16px 90px}
  h1{font-size:30px}
  .chgrid{grid-template-columns:1fr}
  .chc:nth-child(2n){padding-left:0;border-left:0}
  .rule{grid-template-columns:1fr}
  .qrow{grid-template-columns:1fr}
  .lawart{grid-template-columns:1fr;gap:4px}
  .lawbox .lb{grid-template-columns:1fr;gap:4px}
  .citem{grid-template-columns:1fr}
  .citem .is{grid-column:1}
  .stg td.st{width:auto}
  .stg thead{display:none}
  .stg td{display:block;padding:10px 0;border:0}
  .stg tr{display:block;border-bottom:1px solid var(--line2);padding:8px 0}
}
</style>
</head>
<body>
<header class="top">
  <div class="top-in">
    <a class="wm" href="#/">刑事訴訟法<span>考前速查</span></a>
    <nav class="nav" id="nav">
      <a href="#/" data-nav="home">總覽</a>
      <a href="#/law" data-nav="law">法條</a>
      <a href="#/chapters" data-nav="chapters">章節規則</a>
      <a href="#/cases" data-nav="cases">實例題</a>
      <a href="#/method" data-nav="method">寫作架構</a>
    </nav>
    <div class="sbox">
      <input id="gsearch" type="search" placeholder="條號或關鍵字，例如 156、自白、告訴" aria-label="搜尋"
        onkeydown="if(event.key==='Enter'){location.hash='#/search?q='+encodeURIComponent(this.value.trim());this.blur();}">
      <kbd>/</kbd>
    </div>
  </div>
</header>
<main><div class="doc" id="main"></div></main>

<script>
const D = __DATA__;
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, m => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[m]));
const ART = Object.fromEntries(D.articles.map(a => [a.no, a]));
const CASE = Object.fromEntries(D.cases.map(c => [c.id, c]));
const CH = Object.fromEntries(D.chapters.map(c => [c.id, c]));
const ST = D.study;
const EXAM = new Date("2026-12-21T13:20:00+08:00");

/* 三編顏色：依條號所屬編章 */
function grpOf(no) {
  const n = parseFloat(no);
  if (n <= 227.9) return 1;
  if (n <= 343.9) return 2;
  return 3;
}
const GNAME = {1: "總則", 2: "第一審", 3: "救濟程序"};
const GCOL = {1: "var(--g1)", 2: "var(--g2)", 3: "var(--g3)"};

const chip = n => ART[n]
  ? `<a class="art g${grpOf(n)}" href="#/law/${encodeURIComponent(n)}">§${esc(n)}</a>`
  : `<span class="art miss">§${esc(n)}</span>`;
const chips = arr => `<div class="arts">${(arr || []).map(chip).join("")}</div>`;
const conf = c => c === "書中段落可對應" ? ["t-ok", "書中段落可對應"]
  : c === "部分對應" ? ["t-part", "部分對應"] : ["t-low", "補充・待對照"];
const lines = t => String(t || "").split("\n").filter(Boolean).map(x => `<p>${esc(x)}</p>`).join("");
const CASES_IN = id => D.cases.filter(c => c.chapter_id === id);

/* ---------- routing ---------- */
function setNav(key) { document.querySelectorAll("#nav a").forEach(a => a.classList.toggle("on", a.dataset.nav === key)); }
function route() {
  const raw = location.hash.replace(/^#\/?/, "");
  const [path, qs] = raw.split("?");
  const parts = path.split("/").map(p => { try { return decodeURIComponent(p); } catch (e) { return p; } });
  const q = new URLSearchParams(qs || "");
  const head = parts[0] || "";
  setNav(head === "case" ? "cases" : head === "chapter" ? "chapters" : head || "home");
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
document.addEventListener("keydown", e => {
  if (e.key === "/" && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) {
    e.preventDefault(); $("#gsearch").focus();
  }
});

/* ---------- home ---------- */
function viewHome() {
  const topics = ST.topics.map(t => `<div class="qrow" data-q="${esc(t.q)}"><div class="q">${esc(t.q)}</div>${chips(t.arts)}</div>`).join("");
  const stages = ST.speed_stages.map(s => `<tr>
    <td class="st">${esc(s.stage)}</td>
    <td>${s.arts.map(chip).join("")}</td>
    <td class="nt">${esc(s.note)}</td></tr>`).join("");
  const chs = D.chapters.map(c => `<a class="chc" href="#/chapter/${encodeURIComponent(c.id)}">
    <div class="id">${esc(c.id)} ／ ${esc(c.part)}</div>
    <div class="ct">${esc(c.title)}</div>
    <p class="cs">${esc((ST.chapters[c.id] || {}).summary || "")}</p></a>`).join("");
  $("#main").innerHTML = `
  <div class="hero">
    <div>
      <p class="eyebrow">期末考前速查 ／ 條文可查</p>
      <h1>刑事訴訟法</h1>
      <p class="lede">考場只附法條，所以本站的用途是三件事：翻到條文、知道條文怎麼套、把答案寫成結構。下面的問題速查是最常用的一張表。</p>
    </div>
    <div class="clock">
      <div class="k">距離考試</div>
      <div class="v" id="cdbig">—</div>
      <div class="s">2026-12-21 13:20 開始（時段與地點依課綱推定）</div>
    </div>
  </div>
  <table class="facts">
    <tr><th>日期</th><td>2026-12-21（週一）</td></tr>
    <tr><th>時間</th><td>13:20–15:10（依課綱推定，公告未載明時段）</td></tr>
    <tr><th>地點</th><td>台積館 121（依課綱推定）</td></tr>
    <tr><th>形式</th><td>申論題，以實例題為主；考場提供刑事訴訟法條文</td></tr>
    <tr><th>範圍</th><td>上冊第 1–7 章；下冊第 14–17 章、第 19 章</td></tr>
  </table>

  <h2><span class="n">01</span>先做的三件事</h2>
  <ol class="steps">
    <li><div class="nm"><a href="#/method">讀寫作架構</a></div><p class="bd">七個步驟與答題模板。之後每一題都照同一個順序寫。</p></li>
    <li><div class="nm">用問題反查條號</div><p class="bd">下方問題速查，每題列出要翻的條號。蓋住右邊練習，能答出幾題？</p></li>
    <li><div class="nm"><a href="#/cases">寫完整擬答</a></div><p class="bd">每題都有結論、爭點、要件、涵攝、反面見解與結論，並附相關條文原文。</p></li>
  </ol>

  <h2 id="q"><span class="n">02</span>問題速查</h2>
  <p class="sm">輸入關鍵字篩選，點條號進入條文。顏色表示條文所屬編章：<span style="color:var(--g1)">■ 總則</span>　<span style="color:var(--g2)">■ 第一審</span>　<span style="color:var(--g3)">■ 救濟程序</span></p>
  <div class="row" style="margin:12px 0 4px"><input class="field" id="tq" type="search" placeholder="例如：自白、搜索、告訴、不起訴" oninput="filterTopics(this.value)"></div>
  <div class="qlist" id="topics">${topics}</div>

  <h2><span class="n">03</span>偵查到判決：條號地圖</h2>
  <p class="sm">先找階段，再進入該段條文。</p>
  <table class="stg">
    <thead><tr><th>階段</th><th>條號</th><th>用途</th></tr></thead>
    <tbody>${stages}</tbody>
  </table>

  <h2><span class="n">04</span>章節</h2>
  <div class="chgrid">${chs}</div>`;
  tickBig();
}
function filterTopics(v) {
  const k = v.trim();
  document.querySelectorAll("#topics .qrow").forEach(el => {
    el.style.display = !k || el.dataset.q.includes(k) || el.innerText.includes(k) ? "" : "none";
  });
}
function tickBig() {
  const el = $("#cdbig");
  if (!el) return;
  const ms = EXAM - new Date();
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
    <div class="tx">${lines(a.text)}${refs ? `<div class="refs">本站案例引用：${refs}</div>` : ""}</div>
  </section>`;
}
function viewLaw(target, q) {
  const k = (q.get("q") || "").trim();
  const isNo = /^\d+(-\d+)?$/.test(k);
  let list = D.articles;
  if (isNo) list = list.filter(a => a.no === k || a.no.startsWith(k + "-"));
  else if (k) list = list.filter(a => a.text.includes(k) || a.no === k);
  let body = "", cur = null, grp = null;
  for (const a of list) {
    const g = grpOf(a.no);
    if (g !== grp) { grp = g; body += `<div class="band" style="color:${GCOL[g]}"><i style="background:${GCOL[g]}"></i>${GNAME[g]}</div>`; }
    if (a.chapter !== cur) { cur = a.chapter; body += `<div class="sm" style="margin:18px 0 0;font-weight:700">${esc(cur)}</div>`; }
    body += lawItem(a);
  }
  // 目錄：每章第一條
  const idx = [];
  let lastCh = null;
  for (const a of D.articles) if (a.chapter !== lastCh) { lastCh = a.chapter; idx.push({chapter: a.chapter, no: a.no, g: grpOf(a.no)}); }
  const toc = [1, 2, 3].map(g => `<div class="gh" style="color:${GCOL[g]}">${GNAME[g]}</div>` +
      idx.filter(x => x.g === g).map(x => `<a href="#/law/${encodeURIComponent(x.no)}"><span class="dot" style="background:${GCOL[g]}"></span>${esc(x.chapter.replace(/^第[一二三四五六七八九十之\s]*章\s*/, "") || x.chapter)}</a>`).join("")).join("");
  $("#main").innerHTML = `
    <p class="eyebrow">刑事訴訟法 ／ 共 ${D.articles.length} 條</p>
    <h1>法條</h1>
    <p class="lede">輸入條號（如 156）直接跳到該條，輸入文字搜尋全文。每條下方列出本站哪些案例引用了它。</p>
    <div class="row" style="margin-bottom:24px">
      <input class="field" id="lq" type="search" value="${esc(k)}" placeholder="條號（156）或關鍵字（自白）"
        onkeydown="if(event.key==='Enter'){location.hash='#/law?q='+encodeURIComponent(this.value.trim());}">
    </div>
    <div class="lawwrap">
      <nav class="toc">${k ? "" : toc}</nav>
      <div>${body || '<p class="empty">找不到符合的條文。</p>'}</div>
    </div>`;
  if (target) {
    const el = document.getElementById("a-" + target);
    if (el) { el.classList.add("hit"); setTimeout(() => el.scrollIntoView({block: "start"}), 0); }
  }
}

/* ---------- chapters ---------- */
function viewChapters() {
  const block = p => `<div class="group">${p}</div><div class="chgrid">` + D.chapters.filter(c => c.part === p).map(c => `
    <a class="chc" href="#/chapter/${encodeURIComponent(c.id)}">
      <div class="id">${esc(c.id)} ／ 第${c.chapter}章</div>
      <div class="ct">${esc(c.title)}</div>
      <p class="cs">${esc((ST.chapters[c.id] || {}).summary || "")}</p>
      <p class="cs" style="margin-top:6px;font-family:var(--mono);font-size:12px">${CASES_IN(c.id).length} 題實例題</p>
    </a>`).join("") + `</div>`;
  $("#main").innerHTML = `
    <p class="eyebrow">章節</p>
    <h1>章節規則與學說</h1>
    <p class="lede">每章列出核心規則、基本概念、有爭議的問題，以及兩種以上的見解。寫作時兩方都要交代，並說明本文採哪一說。</p>
    ${block("上冊")}${block("下冊")}`;
}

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
      <div class="views">${d.views.map((v, i) => `<div class="view"><b>見解${"一二三四五六".charAt(i)}</b>${esc(v)}</div>`).join("")}</div>
      <div class="note"><b>寫作提醒</b>　${esc(d.note)}</div></div>`).join("");
  const cs = CASES_IN(id).map(x => {
    const [cls, txt] = conf(x.confidence);
    return `<a class="citem" href="#/case/${encodeURIComponent(x.id)}">
      <div class="id">${esc(x.id)}</div><div class="ct">${esc(x.title)}</div><span class="tag ${cls}">${txt}</span>
      <p class="is">${esc((x.issues || []).join("、"))}</p></a>`;
  }).join("");
  const orig = (c.concepts || []).map(k => `<div style="margin:0 0 14px">
      <h3>${esc(k.heading)} <span class="sm">（pdf ${esc(k.pdf_page)}）</span></h3>
      <p class="mute" style="margin:0">${esc(k.summary)}</p></div>`).join("");
  $("#main").innerHTML = `
    <div class="crumb"><a href="#/chapters">章節</a> ／ ${esc(c.part)}</div>
    <p class="eyebrow">${esc(c.id)} ／ 第${c.chapter}章</p>
    <h1>${esc(c.title)}</h1>
    <p class="lede">${esc(s.summary)}</p>
    <h2><span class="n">A</span>核心規則</h2>
    <div class="rules">${rules || '<p class="mute">本章規則尚待整理。</p>'}</div>
    ${concepts ? `<h2><span class="n">B</span>基本概念</h2>${concepts}` : ""}
    ${disputes ? `<h2><span class="n">C</span>學說與實務的對立</h2>${disputes}` : ""}
    <h2><span class="n">D</span>相關實例題</h2>
    <div class="clist">${cs || '<p class="empty">本章無實例題。</p>'}</div>
    <details><summary>原書概念摘要</summary><div style="padding-top:14px">${orig}</div></details>`;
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
      <div class="id">${esc(c.id)}</div><div class="ct">${esc(c.title)}</div><span class="tag ${cls}">${txt}</span>
      <p class="is">${esc((c.issues || []).slice(0, 4).join("、"))}</p></a>`;
  }).join("");
  $("#main").innerHTML = `
    <p class="eyebrow">實例題 ／ 共 ${D.cases.length} 題</p>
    <h1>實例題</h1>
    <p class="lede">每題包含題目、結論、完整擬答（要件、涵攝、反面見解與本文立場）、相關條文原文、答題骨架與得分要點。</p>
    <div class="row" style="margin-bottom:8px">
      <select class="sel" id="chsel">
        <option value="all">全部章節</option>${opts}</select>
      <input class="field" id="cq" type="search" value="${esc(k)}" placeholder="搜尋題目、爭點" style="flex:1;min-width:200px">
      <button class="btn" onclick="applyCaseFilter()">篩選</button>
    </div>
    <p class="sm">${list.length} 題</p>
    <div class="clist">${items || '<p class="empty">沒有符合的實例題。</p>'}</div>`;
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
  if (!c) return ($("#main").innerHTML = `<p class="empty">找不到此題。</p>`);
  const i = D.cases.indexOf(c);
  const prev = D.cases[i - 1], next = D.cases[i + 1];
  const [cls, txt] = conf(c.confidence);
  const f = c.full || {conclusion: "", sections: []};
  const law = (c.arts || []).map(n => ART[n]).filter(Boolean).map(a => `<div class="lb">
      <div class="no"><a href="#/law/${encodeURIComponent(a.no)}" style="text-decoration:none;border-bottom:1px solid var(--line)">第 ${esc(a.no)} 條</a></div>
      <div class="tx">${lines(a.text)}</div></div>`).join("");
  const secs = f.sections.map((s, j) => `<div class="sec">
      <h3>${esc(s.h)}</h3>${s.p.map(x => `<p>${esc(x)}</p>`).join("")}</div>`).join("");
  const bref = (c.book_refs || []).map(b => `<li>pdf ${esc(b.pdf_page)}：${esc(b.note)}</li>`).join("");
  $("#main").innerHTML = `
    <div class="crumb"><a href="#/cases">實例題</a> ／ <a href="#/chapter/${encodeURIComponent(c.chapter_id)}">${esc(c.chapter_id)}</a></div>
    <div class="meta"><span>${esc(c.id)}</span><span class="tag ${cls}">${txt}</span></div>
    <h1>${esc(c.title)}</h1>

    <h2><span class="n">01</span>題目</h2>
    <div class="qbox">${esc(c.facts)}
      ${(c.questions || []).length ? `<ol>${c.questions.map(q => `<li>${esc(q)}</li>`).join("")}</ol>` : ""}</div>

    <h2><span class="n">02</span>結論</h2>
    <div class="concl"><div class="k">CONCLUSION</div><div class="v">${esc(f.conclusion)}</div></div>

    <h2><span class="n">03</span>完整擬答</h2>
    ${secs}

    <h2><span class="n">04</span>相關條文原文</h2>
    ${law ? `<div class="lawbox">${law}</div>` : '<p class="mute">本題未標註條號。</p>'}
    <p class="sm" style="margin-top:8px">條號由擬答中的 § 標記自動抽取；標示為刑法的條文（如「刑 §3」）不納入。</p>

    <h2><span class="n">05</span>爭點與答題骨架</h2>
    <ul class="pts">${(c.issues || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul>
    <h3>答題骨架</h3>
    <ol class="skel">${(c.answer_outline || []).map(x => `<li>${esc(x)}</li>`).join("")}</ol>

    <h2><span class="n">06</span>寫作架構與得分要點</h2>
    <div class="guide">${esc(c.writing_guide || "")}</div>
    <h3>得分要點</h3>
    <ul class="pts">${(c.key_points || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul>
    ${c.exam_tips ? `<h3>考試提醒</h3><p>${esc(c.exam_tips)}</p>` : ""}
    <p class="sm">完整寫作步驟見 <a href="#/method">寫作架構</a>。</p>

    <details><summary>原稿擬答（舊版摘要，供對照）</summary>
      <div style="padding-top:12px">${(c.model_answer || []).map(p => `<p>${esc(p)}</p>`).join("")}
      ${bref ? `<p class="sm" style="margin-top:14px">原書對照：</p><ul class="pts sm">${bref}</ul>` : ""}</div>
    </details>

    <div class="pager">
      ${prev ? `<a href="#/case/${encodeURIComponent(prev.id)}">← ${esc(prev.id)} ${esc(prev.title)}</a>` : "<span></span>"}
      ${next ? `<a href="#/case/${encodeURIComponent(next.id)}" style="text-align:right">${esc(next.id)} ${esc(next.title)} →</a>` : "<span></span>"}
    </div>`;
}

/* ---------- method ---------- */
function viewMethod() {
  const M = ST.method;
  const steps = M.steps.map(s => `<li><div><div class="nm">${esc(s.name)}</div><p class="bd">${esc(s.body)}</p></div></li>`).join("");
  $("#main").innerHTML = `
    <p class="eyebrow">寫作架構</p>
    <h1>${esc(M.title)}</h1>
    <p class="lede">${esc(M.intro)}</p>
    <div class="method">
      <div>
        <h2><span class="n">A</span>七個步驟</h2>
        <ol class="procs">${steps}</ol>
      </div>
      <div>
        <h2><span class="n">B</span>答題模板</h2>
        <pre class="tpl" id="tpl">${esc(M.template)}</pre>
        <div class="row" style="margin-top:10px"><button class="btn ghost" onclick="copyTpl(this)">複製模板</button></div>
        <h2><span class="n">C</span>時間分配</h2>
        <ul class="check">${M.time.map(x => `<li>${esc(x)}</li>`).join("")}</ul>
      </div>
    </div>
    <h2><span class="n">D</span>常見失分</h2>
    <ul class="check">${M.mistakes.map(x => `<li>${esc(x)}</li>`).join("")}</ul>
    <h2><span class="n">E</span>考試前一晚</h2>
    <ul class="check">
      <li>背下「條號地圖」的階段與條號範圍，不是背條文內容。</li>
      <li>用「問題速查」自測：蓋住條號，能說出幾題？</li>
      <li>挑三題實例題，只寫結論與爭點，計時 10 分鐘。</li>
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
  const arts = D.articles.filter(a => a.no === k || a.text.includes(k)).slice(0, 60);
  const cases = D.cases.filter(c => JSON.stringify(c).includes(k));
  const rules = [];
  for (const [cid, ch] of Object.entries(ST.chapters)) for (const r of ch.rules || []) if (r.rule.includes(k)) rules.push({cid, r});
  const topics = ST.topics.filter(t => t.q.includes(k));
  $("#main").innerHTML = `
    <p class="eyebrow">搜尋</p>
    <h1>「${esc(k)}」</h1>
    <div class="search-hd">問題速查（${topics.length}）</div>
    ${topics.map(t => `<div class="qrow"><div class="q">${esc(t.q)}</div>${chips(t.arts)}</div>`).join("") || '<p class="empty">無</p>'}
    <div class="search-hd">規則（${rules.length}）</div>
    ${rules.map(x => `<div class="rule"><div class="arts">${x.r.arts.map(chip).join("")}</div><p>${esc(x.r.rule)} <a class="sm" href="#/chapter/${encodeURIComponent(x.cid)}">${esc(x.cid)}</a></p></div>`).join("") || '<p class="empty">無</p>'}
    <div class="search-hd">條文（${arts.length}${arts.length === 60 ? "，僅列前 60" : ""}）</div>
    ${arts.map(a => `<div class="lawart" style="grid-template-columns:104px 1fr"><div class="no"><a href="#/law/${encodeURIComponent(a.no)}">第 ${esc(a.no)} 條</a></div><div class="tx">${esc(a.text.split("\n")[0]).slice(0, 160)}</div></div>`).join("") || '<p class="empty">無</p>'}
    <div class="search-hd">實例題（${cases.length}）</div>
    ${cases.map(c => `<a class="citem" href="#/case/${encodeURIComponent(c.id)}"><div class="id">${esc(c.id)}</div><div class="ct">${esc(c.title)}</div><span></span></a>`).join("") || '<p class="empty">無</p>'}`;
}

route();
tickBig();
setInterval(tickBig, 30000);
</script>
</body>
</html>
"""

html = TEMPLATE.replace("__DATA__", payload)
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(html)
print(f"wrote {OUT} ({len(html)//1024} KB); articles={len(ARTICLES)} cases={len(CASES)}; "
      f"cases with article refs={sum(1 for c in CASES if c['arts'])}")

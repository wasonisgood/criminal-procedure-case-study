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
P_LIN = os.path.join(HERE, "data", "lin_examples.json")
P_FULL = sorted(glob.glob(os.path.join(HERE, "data", "cases_full", "part*.json")))
OUT = os.path.join(HERE, "index.html")

cases_doc = json.load(open(P_CASES, encoding="utf-8"))
arts_doc = json.load(open(P_ARTS, encoding="utf-8"))
study = json.load(open(P_STUDY, encoding="utf-8"))
lin_doc = json.load(open(P_LIN, encoding="utf-8"))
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

CASE_IDS = {c["id"] for c in cases_doc["cases"]}
for e in lin_doc["examples"]:
    for n in e["statutes"]:
        need(n, "lin/例" + e["id"])
    for cid in e["mapped_cases"]:
        if cid not in CASE_IDS:
            sys.exit(f"[build] 實例題不存在：{cid}（lin/例{e['id']}）")

DATA = {
    "lin": lin_doc["examples"],
    "lin_source": lin_doc["source"],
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
<title>刑事訴訟法 考前批注本</title>
<meta name="description" content="刑事訴訟法考前批注本：條文原文旁附章節規則與筆記，可用條號或關鍵字查詢；48 題實例題的完整擬答與相關條文。">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+TC:wght@400;600;700&family=Noto+Sans+TC:wght@400;500;700&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
/* Concept: an annotated study copy of the code.
   Printed text is black serif (the statute as it prints). The student's own
   notes are blue ballpoint in kai-style hand, placed in a margin beside the
   article they belong to. Key phrases carry a yellow highlighter stroke that
   draws itself in. Red is reserved for the exam-point ring. Nothing is a card.
   Single theme by choice. */
:root{
  --paper:#fcfcfa;
  --ink:#1b1b1b;
  --ink2:#4a4a46;
  --mute:#6a6a64;
  --pen:#1f4fa3;
  --pen-bg:#eef3fb;
  --hl:#fde98a;
  --exam:#b3261e;
  --rule:#d6d6cf;
  --rule2:#ebebe5;
  color-scheme:light;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font-family:"Noto Serif TC","Songti TC","PMingLiU",serif;font-size:17px;line-height:1.95;font-feature-settings:"palt" 0}
a{color:var(--pen);text-decoration:none;border-bottom:1px solid transparent;transition:border-color .15s ease,color .15s ease}
a:hover{border-bottom-color:currentColor}
button,input,select{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--pen);outline-offset:3px}
.sans{font-family:"Noto Sans TC","PingFang TC","Microsoft JhengHei",sans-serif}
.kai{font-family:"Kaiti TC","DFKai-SB","BiauKai","STKaiti","Kaiti SC",serif;color:var(--pen)}
.mono{font-family:"IBM Plex Mono",ui-monospace,Consolas,monospace;font-variant-numeric:tabular-nums}
h1,h2,h3{font-weight:700;line-height:1.4;text-wrap:balance;margin:0}
h1{font-size:34px;letter-spacing:.01em}
h2{font-size:19px;margin:54px 0 16px;padding-bottom:6px;border-bottom:1px solid var(--ink)}
h3{font-size:16.5px;margin:26px 0 8px}
p{margin:0 0 14px}
.mute{color:var(--mute)}
.small{font-size:14px;color:var(--mute)}
.lede{color:var(--ink2);max-width:36em;margin:10px 0 30px;font-size:17px}

/* the study copy: index on the left, the text on the right */
.frame{display:grid;grid-template-columns:232px minmax(0,1fr);min-height:100vh}
.toc{position:sticky;top:0;align-self:start;height:100vh;overflow:auto;padding:30px 22px 40px 26px;border-right:1px solid var(--rule)}
.toc .title{font-size:17px;font-weight:700;display:block;color:var(--ink);border:0}
.toc .sub{display:block;font-size:13px;color:var(--mute);margin:3px 0 18px;font-family:"Noto Sans TC",sans-serif}
.toc input{width:100%;border:0;border-bottom:1px solid var(--rule);background:transparent;padding:7px 0;font-size:15px;font-family:"Noto Sans TC",sans-serif;border-radius:0}
.toc input:focus{outline:none;border-bottom-color:var(--pen)}
.toc nav a{display:block;padding:5px 0;color:var(--ink2);border:0;font-family:"Noto Sans TC",sans-serif;font-size:15px}
.toc nav a:hover{color:var(--pen)}
.toc nav a.on{color:var(--pen);font-weight:500;background:linear-gradient(var(--pen),var(--pen)) no-repeat 0 100%/100% 1px}
.toc .h{font-size:13px;color:var(--mute);margin:20px 0 4px;font-family:"Noto Sans TC",sans-serif}
.toc .ch{display:block;padding:4px 0;font-size:14px;color:var(--ink2);border:0;font-family:"Noto Sans TC",sans-serif;line-height:1.5}
.toc .ch b{font-family:"Kaiti TC","DFKai-SB",serif;color:var(--pen);font-weight:400;margin-right:6px}
.toc .ch.on{color:var(--pen)}
main{min-width:0;padding:56px 64px 130px}
.page{max-width:820px}
.page.wide{max-width:1000px}

/* highlighter: the stroke draws itself in */
.hl{background:linear-gradient(transparent 58%,var(--hl) 58%,var(--hl) 92%,transparent 92%) no-repeat 0 0/0 100%;transition:background-size .7s cubic-bezier(.3,.6,.2,1);padding:0 2px;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.hl.on{background-size:100% 100%}
.exam-ring{display:inline-block;border:1.5px solid var(--exam);border-radius:50% 46% 52% 48%/60% 56% 44% 40%;padding:0 6px;color:var(--exam);font-family:"Noto Sans TC",sans-serif;font-size:13px;line-height:1.6;vertical-align:2px;margin-left:6px}

/* home */
.cover{display:grid;grid-template-columns:minmax(0,1fr) 220px;gap:40px;align-items:end;border-bottom:3px double var(--ink);padding-bottom:24px}
.cover .kai{font-size:18px;margin:0 0 6px;display:block}
.countdown{font-family:"Noto Sans TC",sans-serif;font-size:14px;color:var(--ink2);border-left:1px solid var(--rule);padding-left:20px}
.countdown b{display:block;font-size:24px;color:var(--ink);font-weight:500;margin-top:4px;font-variant-numeric:tabular-nums}
.finder{margin:30px 0 0}
.finder input{width:100%;border:0;border-bottom:1.5px solid var(--ink);background:transparent;padding:10px 2px;font-size:20px;font-family:"Noto Serif TC",serif;border-radius:0}
.finder input:focus{outline:none;border-bottom-color:var(--pen)}
.finder .hint{font-family:"Noto Sans TC",sans-serif;font-size:13.5px;color:var(--mute);margin-top:8px}
table.idx{width:100%;border-collapse:collapse;margin-top:14px;font-size:16px}
table.idx td{padding:12px 0;border-bottom:1px dotted var(--rule);vertical-align:baseline}
table.idx td.q{padding-right:20px;width:60%}
table.idx td.pg{text-align:right;font-family:"Noto Sans TC",sans-serif;font-size:14px;color:var(--mute);white-space:nowrap}
.arts{display:flex;flex-wrap:wrap;gap:4px 14px}
.ref{font-family:"IBM Plex Mono",monospace;font-size:14px;color:var(--pen);border:0;white-space:nowrap}
.ref.miss{color:var(--mute);text-decoration:line-through}
.plan{counter-reset:s;list-style:none;padding:0;margin:0}
.plan li{counter-increment:s;padding:14px 0 14px 46px;position:relative;border-bottom:1px dotted var(--rule)}
.plan li::before{content:counter(s) "．";position:absolute;left:0;top:13px;font-family:"Kaiti TC","DFKai-SB",serif;font-size:19px;color:var(--pen)}
.plan .nm{font-weight:700}
.plan .bd{font-family:"Noto Sans TC",sans-serif;font-size:15px;color:var(--ink2);margin:2px 0 0}
table.facts{width:100%;border-collapse:collapse;font-family:"Noto Sans TC",sans-serif;font-size:15px}
table.facts th,table.facts td{text-align:left;padding:8px 0;border-bottom:1px solid var(--rule2);vertical-align:top;font-weight:400}
table.facts th{width:70px;color:var(--mute)}

/* law: text with a margin of notes */
.law-row{display:grid;grid-template-columns:minmax(0,1fr) 250px;gap:0 34px;padding:18px 0 20px;border-bottom:1px solid var(--rule2);scroll-margin-top:30px}
.law-row .no{display:block;font-family:"Noto Sans TC",sans-serif;font-size:14px;color:var(--mute);margin-bottom:2px}
.law-row .no a{color:var(--ink2);border:0}
.law-row .tx p{margin:0 0 6px;font-size:17px;line-height:1.95}
.law-row .side{border-left:1px solid var(--pen);padding:2px 0 2px 14px;font-family:"Kaiti TC","DFKai-SB",serif;color:var(--pen);font-size:15px;line-height:1.75}
.law-row .side p{margin:0 0 8px}
.law-row .side .tag{font-family:"Noto Sans TC",sans-serif;font-size:12.5px;color:var(--mute);display:block;margin-bottom:2px}
.law-row .xr{font-family:"Noto Sans TC",sans-serif;font-size:13px;color:var(--mute);margin-top:4px}
.law-row .xr a{color:var(--ink2)}
.law-row.hit{animation:pen 2.4s ease-out both}
@keyframes pen{0%{background:var(--pen-bg)}100%{background:transparent}}
.chap-band{margin:46px 0 0;font-size:18px;font-weight:700;padding-bottom:6px;border-bottom:1px solid var(--ink);display:flex;align-items:baseline;gap:12px}
.chap-band .r{font-family:"IBM Plex Mono",monospace;font-size:13px;font-weight:400;color:var(--mute)}

/* chapter */
.rule-row{display:grid;grid-template-columns:150px minmax(0,1fr);gap:4px 26px;padding:16px 0;border-bottom:1px dotted var(--rule)}
.rule-row p{margin:0}
.dispute{margin:28px 0 0;padding:0 0 0 18px;border-left:2px solid var(--pen)}
.dispute .q{font-weight:700;margin:0 0 10px}
.dispute .v{margin:0 0 8px;font-size:16px}
.dispute .v b{font-family:"Kaiti TC","DFKai-SB",serif;font-weight:400;color:var(--pen);margin-right:6px}
.dispute .note{font-family:"Kaiti TC","DFKai-SB",serif;color:var(--pen);font-size:16px;margin-top:10px}
ul.concepts{padding-left:22px;margin:8px 0}
ul.concepts li{margin:6px 0}
.crow{display:grid;grid-template-columns:84px minmax(0,1fr) auto;gap:2px 16px;align-items:baseline;padding:14px 0;border-bottom:1px dotted var(--rule);color:var(--ink);border-bottom-style:dotted}
.crow:hover .rt{color:var(--pen)}
.crow .rid{font-family:"IBM Plex Mono",monospace;font-size:14px;color:var(--mute)}
.crow .rt{font-weight:700}
.crow .rs{grid-column:2;font-size:15px;color:var(--ink2);margin:0;font-family:"Noto Sans TC",sans-serif}
.tag{font-family:"Noto Sans TC",sans-serif;font-size:13px;color:var(--mute);white-space:nowrap}
.tag.ok{color:#2b6b3f} .tag.part{color:#8a5a00} .tag.low{color:var(--exam)}

/* case: the answer as worked notes */
.crumb{font-family:"Noto Sans TC",sans-serif;font-size:14px;color:var(--mute);margin:0 0 12px}
.case-meta{font-family:"Noto Sans TC",sans-serif;font-size:14px;color:var(--mute);margin:0 0 6px}
.question{border:1px solid var(--rule);padding:18px 22px;background:#fff}
.question ol{margin:12px 0 0;padding-left:24px}
.question li{margin:6px 0}
.conclusion{margin:24px 0 0;padding:4px 0 4px 18px;border-left:3px solid var(--pen)}
.conclusion .k{font-family:"Kaiti TC","DFKai-SB",serif;color:var(--pen);font-size:17px;margin:0 0 4px}
.conclusion p{margin:0;font-size:18px;line-height:1.9}
.sec{display:grid;grid-template-columns:110px minmax(0,1fr);gap:0 24px;padding:18px 0;border-bottom:1px dotted var(--rule)}
.sec .h{font-family:"Kaiti TC","DFKai-SB",serif;color:var(--pen);font-size:17px;line-height:1.5;padding-top:2px}
.sec p{margin:0 0 10px}
.sec p:last-child{margin-bottom:0}
table.law{width:100%;border-collapse:collapse}
table.law td{padding:12px 0;border-bottom:1px dotted var(--rule);vertical-align:top}
table.law td.no{width:100px;padding-right:14px}
table.law td.no a{font-family:"Noto Sans TC",sans-serif;font-size:14px;color:var(--ink2);border:0}
table.law p{margin:0;font-size:16px;line-height:1.9}
ol.skel{padding-left:28px;margin:8px 0}
ol.skel li{margin:6px 0}
ul.plain{padding-left:22px;margin:8px 0}
ul.plain li{margin:6px 0}
.guide{font-size:16px;white-space:pre-line;padding:4px 0 4px 18px;border-left:1px solid var(--rule)}
.pager{display:flex;justify-content:space-between;gap:16px;margin-top:50px;padding-top:14px;border-top:1px solid var(--ink);font-family:"Noto Sans TC",sans-serif;font-size:15px}
.pager a{max-width:48%}
details{margin-top:28px;border-top:1px dotted var(--rule);padding-top:12px}
details>summary{cursor:pointer;color:var(--ink2);font-family:"Noto Sans TC",sans-serif;font-size:15px;padding:4px 0;list-style:none}
details>summary::before{content:"＋ ";color:var(--pen)}
details[open]>summary::before{content:"－ "}

/* method */
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:44px}
pre.tpl{background:#fff;border:1px solid var(--rule);padding:18px 20px;font-family:"Kaiti TC","DFKai-SB",serif;font-size:16px;line-height:2;white-space:pre-wrap;margin:0;color:var(--pen)}
ul.check{list-style:none;padding:0;margin:8px 0}
ul.check li{padding:10px 0 10px 30px;position:relative;border-bottom:1px dotted var(--rule);font-size:16px}
ul.check li::before{content:"";position:absolute;left:2px;top:17px;width:12px;height:12px;border:1.5px solid var(--ink);border-radius:2px}
.copy{font-family:"Noto Sans TC",sans-serif;font-size:14px;border:1px solid var(--ink);background:transparent;padding:6px 14px;cursor:pointer;margin-top:12px}
.copy:hover{background:var(--ink);color:#fff}
.empty{color:var(--mute);padding:18px 0;font-family:"Noto Sans TC",sans-serif}
.sh{font-family:"Noto Sans TC",sans-serif;font-size:14px;color:var(--mute);margin:28px 0 4px}

/* motion: a page settles in; rows enter in order; the ink arrives */
@keyframes settle{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}
main .page{animation:settle .42s cubic-bezier(.2,.7,.2,1) both}
.crow,table.idx tr,.law-row{animation:settle .36s cubic-bezier(.2,.7,.2,1) both}
.crow:nth-child(1),table.idx tr:nth-child(1),.law-row:nth-child(1){animation-delay:0ms}
.crow:nth-child(2),table.idx tr:nth-child(2){animation-delay:30ms}
.crow:nth-child(3),table.idx tr:nth-child(3){animation-delay:60ms}
.crow:nth-child(4),table.idx tr:nth-child(4){animation-delay:90ms}
.crow:nth-child(5),table.idx tr:nth-child(5){animation-delay:120ms}
.crow:nth-child(6),table.idx tr:nth-child(6){animation-delay:150ms}
.crow:nth-child(7),table.idx tr:nth-child(7){animation-delay:180ms}
.crow:nth-child(8),table.idx tr:nth-child(8){animation-delay:210ms}
.crow:nth-child(9),table.idx tr:nth-child(9){animation-delay:240ms}
.crow:nth-child(10),table.idx tr:nth-child(10){animation-delay:270ms}
details[open]>:not(summary){animation:settle .3s cubic-bezier(.2,.7,.2,1) both}
.toc nav a,.toc .ch,a{transition:color .15s ease,border-color .15s ease,background-color .15s ease}
.copy{transition:background-color .15s ease,color .15s ease}
@media (prefers-reduced-motion:reduce){
  *,*::before,*::after{animation:none!important;transition:none!important}
  .hl{background-size:100% 100%!important}
}

/* responsive */
@media (max-width:1040px){
  .frame{grid-template-columns:1fr}
  .toc{position:static;height:auto;border-right:0;border-bottom:1px solid var(--rule);padding:16px 18px 12px;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 16px}
  .toc .sub,.toc .h,.toc input{display:none}
  .toc nav{display:flex;gap:14px;flex-wrap:wrap}
  .toc nav a{padding:4px 0;border-bottom:1px solid transparent}
  .toc nav a.on{background:none;border-bottom-color:var(--pen)}
  .toc .chlist{display:none}
  main{padding:30px 22px 90px}
  .law-row{grid-template-columns:1fr;gap:12px}
  .two{grid-template-columns:1fr;gap:30px}
}
@media (max-width:640px){
  body{font-size:16px}
  h1{font-size:27px}
  .cover{grid-template-columns:1fr;gap:18px}
  .countdown{border-left:0;padding-left:0}
  .crow{grid-template-columns:1fr;gap:2px}
  .crow .rs{grid-column:1}
  .sec{grid-template-columns:1fr;gap:4px}
  .rule-row{grid-template-columns:1fr}
  table.law td.no{display:block;width:auto;padding-bottom:0}
  table.law td:not(.no){display:block;padding-top:2px}
  table.law tr{display:block;border-bottom:1px dotted var(--rule)}
  table.law td{border:0;padding-bottom:8px}
  table.idx td.q{display:block;width:auto;padding-bottom:0;border:0}
  table.idx tr{display:block;padding:8px 0;border-bottom:1px dotted var(--rule)}
  table.idx td.pg{display:none}
  .pager{flex-direction:column}
  .pager a{max-width:none}
}
</style>
</head>
<body>
<div class="frame">
  <aside class="toc" aria-label="站內導覽">
    <div>
      <span class="title">刑事訴訟法</span>
      <span class="sub">考前批注本</span>
    </div>
    <input id="gsearch" type="search" aria-label="搜尋條號或關鍵字" placeholder="條號或關鍵字"
      onkeydown="if(event.key==='Enter'){location.hash='#/search?q='+encodeURIComponent(this.value.trim());this.blur();}">
    <nav id="nav">
      <a href="#/" data-nav="home">目錄</a>
      <a href="#/law" data-nav="law">法條</a>
      <a href="#/chapters" data-nav="chapters">章節</a>
      <a href="#/cases" data-nav="cases">實例題</a>
      <a href="#/examples" data-nav="examples">例題</a>
      <a href="#/method" data-nav="method">寫法</a>
    </nav>
    <div class="chlist" id="chlist"></div>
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
const QUICK_ARTS = new Set(ST.topics.flatMap(t => t.arts));

/* notes attached to an article: the study rules that cite it */
const NOTES = {};
for (const [cid, ch] of Object.entries(ST.chapters)) for (const r of ch.rules || []) for (const n of r.arts) (NOTES[n] = NOTES[n] || []).push({cid, rule: r.rule});

const ref = n => ART[n]
  ? `<a class="ref" href="#/law/${encodeURIComponent(n)}">§${esc(n)}</a>`
  : `<span class="ref miss">§${esc(n)}</span>`;
const refs = arr => `<span class="arts">${(arr || []).map(ref).join("")}</span>`;
const conf = c => c === "書中段落可對應" ? ["ok", "書中段落可對應"]
  : c === "部分對應" ? ["part", "部分對應"] : ["low", "待對照"];
const CASES_IN = id => D.cases.filter(c => c.chapter_id === id);
const paras = t => String(t || "").split("\n").filter(Boolean).map(x => `<p>${esc(x)}</p>`).join("");

/* highlighter strokes: marked up with .hl, drawn after the page settles */
function drawInk() {
  requestAnimationFrame(() => setTimeout(() => {
    document.querySelectorAll(".hl:not(.on)").forEach((el, i) => setTimeout(() => el.classList.add("on"), 120 + i * 140));
  }, 180));
}

/* ---------- index ---------- */
function renderIndex(active) {
  const chs = D.chapters.map(c => `<a class="ch${active === "chapter/" + c.id ? " on" : ""}" href="#/chapter/${encodeURIComponent(c.id)}"><b>${esc(c.id)}</b>${esc(c.title)}</a>`).join("");
  $("#chlist").innerHTML = `<div class="h">章節</div>${chs}`;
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
  renderIndex(head === "case" ? "" : head === "chapter" ? "chapter/" + parts[1] : "");
  switch (head) {
    case "law": viewLaw(parts[1] || "", q); break;
    case "chapters": viewChapters(); break;
    case "chapter": viewChapter(parts[1]); break;
    case "cases": viewCases(q); break;
    case "case": viewCase(parts[1]); break;
    case "method": viewMethod(); break;
    case "examples": viewExamples(); break;
    case "search": viewSearch(q.get("q") || ""); break;
    default: viewHome();
  }
  if (!(head === "law" && parts[1])) window.scrollTo(0, 0);
  drawInk();
}
window.addEventListener("hashchange", route);
document.addEventListener("keydown", e => {
  if (e.key === "/" && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) {
    e.preventDefault(); $("#gsearch").focus();
  }
});

/* ---------- home: the contents page ---------- */
function viewHome() {
  const rows = ST.topics.map((t, i) => `<tr data-q="${esc(t.q)}"><td class="q">${esc(t.q)}</td><td>${refs(t.arts)}</td></tr>`).join("");
  $("#main").innerHTML = `
    <div class="page">
    <div class="cover">
      <div>
        <span class="kai">國立清華大學科技法律研究所　彭威翔</span>
        <h1>刑事訴訟法考前批注本</h1>
        <p class="lede">條文原文，旁邊附上章節規則與筆記。考場只附法條，所以這裡的重點是：翻得到、看得懂、寫得出來。</p>
      </div>
      <div class="countdown">距離考試<b id="cd">—</b><span style="display:block;margin-top:8px">2026 年 12 月 21 日 13:20<br>時段依課綱推定</span></div>
    </div>

    <div class="finder">
      <input id="tq" type="search" placeholder="寫下一個問題，例如：自白、搜索、告訴" oninput="filterTopics(this.value)" aria-label="篩選問題">
      <div class="hint">輸入後會列出要翻的條號。點條號即可閱讀條文。</div>
    </div>
    <table class="idx" id="topics"><tbody>${rows}</tbody></table>

    <h2>寫法的順序</h2>
    <ol class="plan">
      <li><div class="nm"><a href="#/method">先讀寫法</a></div><p class="bd">七個步驟。每一題都照同一個順序寫。</p></li>
      <li><div class="nm">用問題找條號</div><p class="bd">蓋住條號，自己能說出幾題要翻哪一條？</p></li>
      <li><div class="nm"><a href="#/cases">讀完整擬答</a></div><p class="bd">結論、爭點、要件、涵攝、反面見解，附相關條文原文。</p></li>
    </ol>

    <h2>考試資訊</h2>
    <table class="facts">
      <tr><th>日期</th><td>2026 年 12 月 21 日（週一）</td></tr>
      <tr><th>時間</th><td>13:20–15:10（依課綱推定，公告未載明時段）</td></tr>
      <tr><th>地點</th><td>台積館 121（依課綱推定）</td></tr>
      <tr><th>形式</th><td>申論題，以實例題為主。考場提供條文，不得攜帶書籍。</td></tr>
      <tr><th>範圍</th><td>上冊第 1–7 章；下冊第 14–17 章、第 19 章</td></tr>
    </table>
    </div>`;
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

/* ---------- law: text with notes in the margin ---------- */
function lawRow(a) {
  const notes = NOTES[a.no] || [];
  const cases = (D.article_cases[a.no] || []).map(id => {
    const c = CASE[id]; return c ? `<a href="#/case/${encodeURIComponent(id)}">${esc(id)}　${esc(c.title)}</a>` : "";
  }).filter(Boolean).join("　");
  const side = (notes.length || cases) ? `<div class="side">
      ${notes.map(n => `<p>${esc(n.rule)}</p>`).join("")}
      ${cases ? `<div class="xr" style="font-family:'Noto Sans TC',sans-serif;font-size:13px;color:var(--mute);margin-top:6px">案例：${cases}</div>` : ""}
      ${QUICK_ARTS.has(a.no) ? `<span class="exam-ring">速查</span>` : ""}
    </div>` : "";
  return `<div class="law-row" id="a-${esc(a.no)}">
    <div class="tx"><span class="no"><a href="#/law/${encodeURIComponent(a.no)}">第 ${esc(a.no)} 條</a></span>${paras(a.text)}</div>
    ${side}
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
      body += `<div class="chap-band">${esc(cur)}<span class="r">§${esc(range[0].no)}–${esc(range[range.length - 1].no)}</span></div>`;
    }
    body += lawRow(a);
  }
  $("#main").innerHTML = `<div class="page wide">
    <h1>法條</h1>
    <p class="lede">條文是印刷原文。藍字是章節的規則與筆記，放在它所屬的條文旁邊。輸入條號跳到該條，輸入文字搜尋全文。</p>
    <input id="lq" type="search" value="${esc(k)}" aria-label="條號或關鍵字" placeholder="條號（156）或關鍵字（自白）"
      style="width:100%;border:0;border-bottom:1px solid var(--ink);background:transparent;padding:8px 2px;font-size:17px;font-family:'Noto Serif TC',serif;border-radius:0;margin-bottom:6px"
      onkeydown="if(event.key==='Enter'){location.hash='#/law?q='+encodeURIComponent(this.value.trim());}">
    <p class="small" style="font-family:'Noto Sans TC',sans-serif">共 ${D.articles.length} 條，本頁顯示 ${list.length} 條</p>
    ${body || '<p class="empty">找不到符合的條文。</p>'}
  </div>`;
  if (target) {
    const el = document.getElementById("a-" + target);
    if (el) { el.classList.add("hit"); setTimeout(() => el.scrollIntoView({block: "start"}), 0); }
  }
}

/* ---------- chapters ---------- */
function viewChapters() {
  const part = p => `<h2>${p}</h2>` + D.chapters.filter(c => c.part === p).map(c => {
    const s = ST.chapters[c.id] || {};
    return `<a class="crow" href="#/chapter/${encodeURIComponent(c.id)}" style="grid-template-columns:84px minmax(0,1fr) auto">
      <span class="rid">${esc(c.id)}</span><span class="rt">${esc(c.title)}</span><span class="tag">${CASES_IN(c.id).length} 題</span>
      <p class="rs">${esc(s.summary || "")}</p></a>`;
  }).join("");
  $("#main").innerHTML = `<div class="page">
    <h1>章節</h1>
    <p class="lede">每章有核心規則、基本概念與有爭議的問題。有爭議的地方兩種見解都要寫，再說明本文採哪一說。</p>
    ${part("上冊")}${part("下冊")}</div>`;
}

function viewChapter(id) {
  const c = CH[id];
  if (!c) return ($("#main").innerHTML = `<div class="page"><p class="empty">找不到此章。</p></div>`);
  const s = ST.chapters[id] || {summary: "", rules: [], concepts: [], disputes: []};
  const rules = (s.rules || []).map(r => `<div class="rule-row"><div>${refs(r.arts)}</div><p>${esc(r.rule)}</p></div>`).join("");
  const concepts = (s.concepts || []).length ? `<ul class="concepts">${s.concepts.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : "";
  const disputes = (s.disputes || []).map(d => `<div class="dispute">
      <p class="q">${esc(d.issue)}</p>
      ${d.views.map((v, i) => `<p class="v"><b>${"一二三四五六".charAt(i)}、</b>${esc(v)}</p>`).join("")}
      <p class="note">寫法提醒：${esc(d.note)}</p></div>`).join("");
  const cs = CASES_IN(id).map(x => {
    const [cls, txt] = conf(x.confidence);
    return `<a class="crow" href="#/case/${encodeURIComponent(x.id)}">
      <span class="rid">${esc(x.id)}</span><span class="rt">${esc(x.title)}</span><span class="tag ${cls}">${txt}</span>
      <p class="rs">${esc((x.issues || []).join("、"))}</p></a>`;
  }).join("");
  const orig = (c.concepts || []).map(k => `<h3>${esc(k.heading)}　<span class="small">pdf ${esc(k.pdf_page)}</span></h3><p class="mute">${esc(k.summary)}</p>`).join("");
  $("#main").innerHTML = `<div class="page">
    <p class="crumb"><a href="#/chapters">章節</a> ／ ${esc(c.part)}</p>
    <h1>${esc(c.id)}　${esc(c.title)}</h1>
    <p class="lede">${esc(s.summary)}</p>

    <h2>核心規則</h2>
    ${rules || '<p class="mute">本章規則尚待整理。</p>'}
    ${concepts ? `<h2>基本概念</h2>${concepts}` : ""}
    ${disputes ? `<h2>學說與實務的分歧</h2>${disputes}` : ""}
    <h2>本章實例題（${CASES_IN(id).length}）</h2>
    ${cs || '<p class="empty">本章無實例題。</p>'}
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
    return `<a class="crow" href="#/case/${encodeURIComponent(c.id)}">
      <span class="rid">${esc(c.id)}</span><span class="rt">${esc(c.title)}</span><span class="tag ${cls}">${txt}</span>
      <p class="rs">${esc((c.issues || []).slice(0, 4).join("、"))}</p></a>`;
  }).join("");
  $("#main").innerHTML = `<div class="page">
    <h1>實例題</h1>
    <p class="lede">每題有題目、結論、完整擬答、相關條文原文，以及答題骨架與得分要點。</p>
    <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-bottom:10px;font-family:'Noto Sans TC',sans-serif">
      <select id="chsel" aria-label="章節" style="border:0;border-bottom:1px solid var(--ink);background:transparent;padding:7px 4px;font-size:15px;min-width:220px">
        <option value="all">全部章節</option>${opts}</select>
      <input id="cq" type="search" value="${esc(k)}" aria-label="搜尋實例題" placeholder="搜尋題目或爭點"
        style="flex:1;min-width:200px;border:0;border-bottom:1px solid var(--ink);background:transparent;padding:7px 4px;font-size:15px">
      <button class="copy" style="margin:0" onclick="applyCaseFilter()">篩選</button>
    </div>
    <p class="small" style="font-family:'Noto Sans TC',sans-serif">${list.length} 題</p>
    ${items || '<p class="empty">沒有符合的實例題。</p>'}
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
      <td class="no"><a href="#/law/${encodeURIComponent(a.no)}">第 ${esc(a.no)} 條</a></td>
      <td>${paras(a.text)}</td></tr>`).join("");
  const secs = f.sections.map(s => `<div class="sec"><div class="h">${esc(s.h)}</div><div>${s.p.map(x => `<p>${esc(x)}</p>`).join("")}</div></div>`).join("");
  const bref = (c.book_refs || []).map(b => `<li>pdf ${esc(b.pdf_page)}：${esc(b.note)}</li>`).join("");
  $("#main").innerHTML = `<div class="page">
    <p class="crumb"><a href="#/cases">實例題</a> ／ <a href="#/chapter/${encodeURIComponent(c.chapter_id)}">${esc(c.chapter_id)}</a></p>
    <h1>${esc(c.id)}　${esc(c.title)}</h1>
    <p class="case-meta"><span class="tag ${cls}">${txt}</span></p>

    <h2>題目</h2>
    <div class="question"><p>${esc(c.facts)}</p>
      ${(c.questions || []).length ? `<ol>${c.questions.map(q => `<li>${esc(q)}</li>`).join("")}</ol>` : ""}</div>

    <div class="conclusion"><p class="k">結論</p><p><span class="hl">${esc(f.conclusion)}</span></p></div>

    ${(D.lin || []).filter(e => (e.mapped_cases || []).includes(c.id)).map(e => `<p class="small">本題依林鈺雄《刑事訴訟法實例解析》例${esc(e.id)}（${esc(e.title)}）。<a href="#/examples">查看例題</a></p>`).join("")}
    <h2>完整擬答</h2>
    ${secs}

    <h2>相關條文原文</h2>
    ${law ? `<table class="law">${law}</table>` : '<p class="mute">本題未標註條號。</p>'}
    <p class="small" style="margin-top:8px">條號由擬答中的 § 標記自動抽取。標示為刑法的條文（如「刑 §3」）不納入。</p>

    <h2>爭點</h2>
    <ul class="plain">${(c.issues || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul>
    <h2>答題骨架</h2>
    <ol class="skel">${(c.answer_outline || []).map(x => `<li>${esc(x)}</li>`).join("")}</ol>

    <h2>寫法</h2>
    <div class="guide">${esc(c.writing_guide || "")}</div>
    <h2>得分要點</h2>
    <ul class="plain">${(c.key_points || []).map(x => `<li>${esc(x)}</li>`).join("")}</ul>
    ${c.exam_tips ? `<h2>考試提醒</h2><p>${esc(c.exam_tips)}</p>` : ""}
    <p class="small">完整寫法見<a href="#/method">寫法</a>。</p>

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
function viewExamples() {
  const src = D.lin_source || {};
  const list = D.lin || [];
  $("#main").innerHTML = `<div class="page">
    <p class="crumb"><a href="#/">目錄</a> ／ 例題</p>
    <h1>書中例題</h1>
    <p class="small">${esc(src.book || "")}。${esc(src.note || "")}</p>
    ${list.map(e => `<section class="lin-ex" id="lin-${esc(e.id)}">
      <h2>例${esc(e.id)}　${esc(e.title)}</h2>
      <p class="small">${(e.statutes || []).map(n => `<a href="#/law/${encodeURIComponent(n)}">§${esc(n)}</a>`).join("、")}　${(e.keywords || []).map(esc).join("・")}</p>
      <ol class="plain">${(e.issues || []).map(x => `<li>${esc(x)}</li>`).join("")}</ol>
      ${(e.mapped_cases || []).length ? `<p class="small">本站對應實例題：${e.mapped_cases.map(id => `<a href="#/case/${encodeURIComponent(id)}">${esc(id)}</a>`).join("、")}</p>` : ""}
    </section>`).join("")}
  </div>`;
}

function viewMethod() {
  const M = ST.method;
  const steps = M.steps.map(s => `<li><div class="nm">${esc(s.name)}</div><p class="bd">${esc(s.body)}</p></li>`).join("");
  $("#main").innerHTML = `<div class="page wide">
    <h1>${esc(M.title)}</h1>
    <p class="lede">${esc(M.intro)}</p>
    <div class="two">
      <div>
        <h2>七個步驟</h2>
        <ol class="plan">${steps}</ol>
      </div>
      <div>
        <h2>答題模板</h2>
        <pre class="tpl" id="tpl">${esc(M.template)}</pre>
        <button class="copy" onclick="copyTpl(this)">複製模板</button>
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
    <h1>「${esc(k)}」</h1>
    <h2>問題（${topics.length}）</h2>
    <table class="idx"><tbody>${topics.map(t => `<tr><td class="q">${esc(t.q)}</td><td>${refs(t.arts)}</td></tr>`).join("") || '<tr><td class="empty">沒有符合的問題。</td></tr>'}</tbody></table>
    <h2>規則（${rules.length}）</h2>
    ${rules.map(x => `<div class="rule-row"><div>${refs(x.r.arts)}</div><p>${esc(x.r.rule)}　<a class="small" href="#/chapter/${encodeURIComponent(x.cid)}">${esc(x.cid)}</a></p></div>`).join("") || '<p class="empty">沒有符合的規則。</p>'}
    <h2>條文（${arts.length}${arts.length === 60 ? "，僅列前 60" : ""}）</h2>
    <table class="law">${arts.map(a => `<tr><td class="no"><a href="#/law/${encodeURIComponent(a.no)}">第 ${esc(a.no)} 條</a></td><td><p>${esc(a.text.split("\n")[0]).slice(0, 160)}</p></td></tr>`).join("") || '<tr><td class="empty">沒有符合的條文。</td></tr>'}</table>
    <h2>實例題（${cases.length}）</h2>
    ${cases.map(c => `<a class="crow" href="#/case/${encodeURIComponent(c.id)}"><span class="rid">${esc(c.id)}</span><span class="rt">${esc(c.title)}</span><span></span></a>`).join("") || '<p class="empty">沒有符合的實例題。</p>'}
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

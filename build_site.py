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


TEMPLATE = open(os.path.join(HERE, "site", "template.html"), encoding="utf-8").read()

html = TEMPLATE.replace("__DATA__", payload)
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(html)
print(f"wrote {OUT} ({len(html)//1024} KB); articles={len(ARTICLES)} cases={len(CASES)}; "
      f"cases with article refs={sum(1 for c in CASES if c['arts'])}")

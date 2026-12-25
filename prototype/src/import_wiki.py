"""AI가 MLGraph 도구로 쓴 Wiki(shared.db)를 시안용 wiki.json으로 옮긴다. 글은 고치지 않고 실험 번호만 시안의 번호로 바꾼다.

    python import_wiki.py <MLGRAPH_HOME 폴더>
"""
import json, re, sqlite3, sys
from pathlib import Path
DS = {"breast-cancer": "bc", "diabetes": "db"}
db = sqlite3.connect(Path(sys.argv[1]) / "shared.db"); db.row_factory = sqlite3.Row
home = {r["id"]: DS[r["project"]] for r in db.execute("SELECT id, project FROM knowledge")}
mine = lambda text, p: re.sub(r"\bexp-0(\d\d)\b", rf"{p}-\1", text)
ids = lambda ev, p: [mine(e["id"], p) for e in json.loads(ev)]
know = [{"id": f"K-{r['id']}", "k": r["kind"], "t": r["title"], "b": mine(r["body"], home[r["id"]]), "w": r["applies"], "from": home[r["id"]], "ev": ids(r["evidence"], home[r["id"]]),
         "ck": [{"p": DS[c["project"]], "ok": None if c["holds"] is None else bool(c["holds"]), "ev": ids(c["evidence"], DS[c["project"]]), "n": mine(c["note"], DS[c["project"]])}
                for c in db.execute("SELECT * FROM checks WHERE knowledge = ?", (r["id"],))]}
        for r in db.execute("SELECT * FROM knowledge WHERE replaced_by IS NULL ORDER BY id")]
docs = {}
for r in db.execute("SELECT * FROM pages ORDER BY title, version"):
    d = docs.setdefault(r["title"], {"t": r["title"], "v": []})
    d["v"].append({"p": DS[r["project"]], "n": mine(r["note"], DS[r["project"]]), "s": r["summary"], "b": r["body"]})
order = ["표준화", "모델 고르기", "규제와 과적합", "차원 축소", "실험 비교"]
slug = dict(zip(order, ["scale", "model", "reg", "dim", "compare"]))
out = {"know": know, "docs": [{"id": slug.get(t, t), **docs[t]} for t in sorted(docs, key=lambda t: order.index(t) if t in order else 99)]}
left = [m for m in re.findall(r"exp-\d+", json.dumps(out, ensure_ascii=False))]
Path(__file__).with_name("wiki.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
print(f"근거 {len(know)}개, 문서 {len(docs)}개, 판 {sum(len(d['v']) for d in docs.values())}개, 못 바꾼 번호 {left}")

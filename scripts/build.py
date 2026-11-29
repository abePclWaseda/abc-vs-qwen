"""data/*.json と template.html から _site/index.html を作る（標準ライブラリのみ）。"""
import json
import pathlib
import re

root = pathlib.Path(__file__).resolve().parent.parent
contests = []
for f in (root / "data").glob("abc*.json"):
    c = json.loads(f.read_text(encoding="utf-8"))
    assert c["id"] == f.stem, f"{f.name}: id が {c['id']}"
    pending = [p["key"] for p in c["probs"] if p["v"] == "PENDING"]
    assert not pending, f"{f.name}: 判定がまだ入っていない問題がある {pending}"
    contests.append(c)
contests.sort(key=lambda c: int(re.sub(r"\D", "", c["id"])))

data = json.dumps(contests, ensure_ascii=False).replace("</", "<\\/")
html = (root / "template.html").read_text(encoding="utf-8")
assert html.count("__DATA__") == 1
out = root / "_site"
out.mkdir(exist_ok=True)
(out / "index.html").write_text(html.replace("__DATA__", data), encoding="utf-8")
(out / ".nojekyll").write_text("")
print("built", [c["id"] for c in contests])

"""g25 が作った記録に、AtCoder に手で提出した結果を書き込んで data/ に置く。

python3 scripts/set_verdicts.py <g25 の abcNNN.json> <判定の表.tsv>

判定の表は 1 行 1 問、タブ区切りで「問題の記号 判定 実行時間 メモリ 提出のURL」:
    A	AC	1 ms	3576 KiB	https://atcoder.jp/contests/abc485/submissions/12345678
    C	WA	12 ms	3600 KiB	https://atcoder.jp/contests/abc485/submissions/12345690
コードを出せなかった問題（v が NG）は書かなくてよい。
提出待ち（PENDING）が 1 問でも残っていれば、data/ には書かずに止まる。
"""
import json
import pathlib
import sys

VERDICTS = {"AC", "WA", "TLE", "MLE", "RE", "CE", "OLE", "IE"}

src, table = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
contest = json.loads(src.read_text(encoding="utf-8"))
rows = {}
for n, line in enumerate(table.read_text(encoding="utf-8").splitlines(), 1):
    if not line.strip() or line.startswith("#"):
        continue
    cols = [c.strip() for c in line.split("\t")]
    if len(cols) != 5 or cols[1] not in VERDICTS or not cols[4].startswith("https://atcoder.jp/"):
        sys.exit(f"{table}:{n}: 「記号 判定 実行時間 メモリ URL」のタブ区切りになっていない: {line!r}")
    rows[cols[0].upper()] = cols

for p in contest["probs"]:
    r = rows.pop(p["letter"], None)
    if r:
        if p["v"] == "NG":
            sys.exit(f"{p['letter']}: コードを出せなかった問題に判定が書かれている")
        p["v"], p["time"], p["mem"], p["sub"] = r[1], r[2], r[3], r[4]
if rows:
    sys.exit(f"記録に無い問題の判定がある: {', '.join(rows)}")
pending = [p["letter"] for p in contest["probs"] if p["v"] == "PENDING"]
if pending:
    sys.exit(f"まだ判定が無い問題がある: {', '.join(pending)}")

out = pathlib.Path(__file__).resolve().parent.parent / "data" / f"{contest['id']}.json"
out.write_text(json.dumps(contest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("書き込み:", out, " ".join(f"{p['letter']}={p['v']}" for p in contest["probs"]))

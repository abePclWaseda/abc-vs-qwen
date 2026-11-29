"""OpenCode の会話ログ（opencode export の JSON）を、ページに載せる 1 問分の記録にする。

python3 to_record.py <export.json> <tasks.json> <key> <解答の .cpp> <作業フォルダの絶対パス>
標準出力に 1 問分の JSON を出す。判定（v・time・mem・sub）は入れない（あとで手で入れる）。
"""
import json
import os
import pathlib
import re
import sys

OUT_MAX = 1500    # ツールの出力はここで切る
BODY_MAX = 3000   # コマンドや書いたファイルの中身はここで切る
# run_contest.sh が最初に置くひな形。これのまま（か空）なら「コードを出せなかった」とみなす
STUB = "#include <iostream>\nusing namespace std;\n\nint main()\n{\n    return 0;\n}\n"


def cut(s, n):
    s = s or ""
    return s if len(s) <= n else s[:n] + f"\n…（以下 {len(s) - n} 文字省略）"


def make_anon(arena):
    home = os.path.expanduser("~")
    user = os.path.basename(home)
    arena_rel = "~/" + os.path.relpath(arena, home) if arena.startswith(home) else arena

    def anon(s):
        if not isinstance(s, str):
            return s
        s = s.replace(arena, "~/arena").replace(arena_rel, "~/arena").replace(home, "~")
        s = re.sub(rf"\b{re.escape(user)}\b", "user", s)
        # ls -l の日時
        s = re.sub(r"\d{1,2}月 +\d{1,2} +(\d{1,2}:\d{2}|\d{4})", "（日時省略）", s)
        s = re.sub(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) +\d{1,2} +(\d{1,2}:\d{2}|\d{4})", "（日時省略）", s)
        return s

    return anon


def tool_event(part, anon):
    st = part.get("state", {})
    inp = st.get("input", {}) or {}
    name = part.get("tool")
    ev = {"kind": "tool", "tool": name, "status": st.get("status")}
    if inp.get("filePath"):
        ev["path"] = anon(inp["filePath"])
    body = None
    if name == "bash":
        body = inp.get("command")
    elif name == "write":
        body = inp.get("content")
    elif name == "edit":
        body = f"- {inp.get('oldString', '')}\n+ {inp.get('newString', '')}"
    elif name in ("glob", "grep"):
        body = inp.get("pattern")
    elif name == "webfetch":
        body = inp.get("url")
    if body is not None:
        ev["body"] = cut(anon(body), BODY_MAX)
    if name != "read" and st.get("output") is not None:
        ev["out"] = cut(anon(st.get("output")), OUT_MAX)
    return ev


def main():
    export, tasks, key, cpp, arena = sys.argv[1:6]
    ex = json.loads(pathlib.Path(export).read_text(encoding="utf-8"))
    task = next(t for t in json.loads(pathlib.Path(tasks).read_text(encoding="utf-8")) if t["key"] == key)
    anon = make_anon(arena)

    events, think, tools, capped, first_user = [], 0, 0, False, True
    for m in ex["messages"]:
        info = m["info"]
        if info.get("role") == "assistant" and info.get("finish") == "length":
            capped = True
        for p in m["parts"]:
            t = p["type"]
            if t == "text" and info.get("role") == "user":
                if first_user:  # 依頼文。問題文の部分は載せない
                    text = p["text"].strip().strip('"').split("\n\n# ", 1)[0]
                    events.append({"kind": "user", "text": anon(text), "statement_omitted": True})
                    first_user = False
            elif t == "reasoning" and p.get("text", "").strip():
                think += len(p["text"].strip())
                events.append({"kind": "think", "text": anon(p["text"].strip())})
            elif t == "text" and p.get("text", "").strip():
                events.append({"kind": "say", "text": anon(p["text"].strip())})
            elif t == "tool":
                tools += 1
                events.append(tool_event(p, anon))
            elif t == "compaction":
                events.append({"kind": "auto", "text": "（会話が長くなったので OpenCode が文脈を要約）"})

    times = [m["info"]["time"] for m in ex["messages"]]
    start = times[0]["created"]
    end = max(t.get("completed", t["created"]) for t in times)
    code = pathlib.Path(cpp).read_text(encoding="utf-8") if pathlib.Path(cpp).exists() else ""
    rec = {
        **task,
        "events": events,
        "code": code,
        "minutes": round((end - start) / 60000, 1),
        "think": think,
        "tools": tools,
        "capped": capped,
        # コードを出せなかったら NG。出せたら提出待ち（判定を手で入れる）
        "v": "NG" if code.split() == STUB.split() or not code.strip() else "PENDING",
    }
    print(json.dumps(rec, ensure_ascii=False))


if __name__ == "__main__":
    main()

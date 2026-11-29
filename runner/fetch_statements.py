"""AtCoder のコンテストの問題文を取ってきて Markdown にする。

uv run --with beautifulsoup4 --with markdownify fetch_statements.py abc485 <出力先>
出力: <出力先>/abc485_a.md ... と <出力先>/tasks.json（問題名・配点）
問題がまだ公開されていなければ終了コード 2 で終わる。
"""
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

from bs4 import BeautifulSoup
from markdownify import markdownify

UA = "abc-vs-qwen (weekly, 1 request per few seconds)"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ja"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def to_md(task_html):
    soup = BeautifulSoup(task_html, "html.parser")
    title = soup.select_one("span.h2").get_text(" ", strip=True)
    title = re.sub(r"\s*(Editorial|解説)\s*$", "", title).strip()
    letter, name = [s.strip() for s in title.split(" - ", 1)]
    limit = soup.find(string=re.compile(r"Time Limit|実行時間制限"))
    m = re.search(r"(?:Time Limit|実行時間制限):\s*(.+?)\s*/\s*(?:Memory Limit|メモリ制限):\s*(.+)", limit or "")
    ja = soup.select_one("#task-statement span.lang-ja")
    for var in ja.find_all("var"):
        var.replace_with(var.get_text())
    body = markdownify(str(ja), heading_style="ATX", bullets="-", escape_underscores=False, escape_asterisks=False, escape_misc=False)
    body = re.sub(r"^### ", "## ", body, flags=re.M)
    body = re.sub(r" +$", "", body, flags=re.M)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    points = re.search(r"配点\s*:\s*(\d+)", body)
    head = f"# {letter} - {name}\n\n"
    if m:
        head += f"実行時間制限: {m.group(1)} / メモリ制限: {m.group(2).strip()}\n\n"
    return letter, name, int(points.group(1)) if points else None, head + body + "\n"


def main():
    contest, out = sys.argv[1], pathlib.Path(sys.argv[2])
    try:
        tasks_html = get(f"https://atcoder.jp/contests/{contest}/tasks")
    except urllib.error.HTTPError as e:
        print(f"{contest}: 問題一覧を取れない（HTTP {e.code}）。まだ公開されていない可能性")
        sys.exit(2)
    keys = sorted(set(re.findall(rf"/contests/{contest}/tasks/({contest}_[a-z])\"", tasks_html)))
    if not keys:
        print(f"{contest}: 問題が見つからない")
        sys.exit(2)
    out.mkdir(parents=True, exist_ok=True)
    tasks = []
    for key in keys:
        time.sleep(3)
        letter, name, points, md = to_md(get(f"https://atcoder.jp/contests/{contest}/tasks/{key}"))
        (out / f"{key}.md").write_text(md, encoding="utf-8")
        tasks.append({"key": key, "contest": contest, "letter": letter, "name": name, "points": points})
        print(key, letter, name, points)
    (out / "tasks.json").write_text(json.dumps(tasks, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

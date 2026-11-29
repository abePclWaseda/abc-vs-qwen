# ABC vs Qwen

AtCoder Beginner Contest の問題を Qwen3.8-27B（OpenCode 経由）に解かせた記録のページです。
公開先: https://abepclwaseda.github.io/abc-vs-qwen/

## 構成

- `data/abcNNN.json`: 1 回のコンテストの記録（問題ごとの会話ログ・コード・判定）
- `template.html`: ページの枠。`__DATA__` の位置に全コンテストのデータが入る
- `scripts/build.py`: `data/*.json` と `template.html` から `_site/index.html` を作る（標準ライブラリのみ）
- `scripts/set_verdicts.py`: g25 が作った記録に、手で提出した判定を書き込んで `data/` に置く
- `.github/workflows/pages.yml`: `main` に push されると、ページを作って GitHub Pages に公開する
- `runner/`: g25 で Qwen に解かせる処理（`~/abc-vs-qwen-runner/` に置いて使う）
  - `run_contest.sh`: 次の回の全問を解かせ、`out/abcNNN/abcNNN.json` を作る
  - `fetch_statements.py`: 問題文を取ってきて Markdown にする
  - `to_record.py`: OpenCode の会話ログを 1 問分の記録にする（パスやユーザー名は伏せる）

## 毎週の流れ

1. **g25 が自動で解く**（cron で毎週日曜 4:00）。まだ解いていない公開済みの ABC を順に、1 問ずつ別のフォルダで Qwen に解かせる。
   1 問 25 分まで、作業フォルダの外と Web は参照禁止。7 問で最大 3 時間ほど。ログは `~/abc-vs-qwen-runner/logs/abcNNN.log`。
2. **人が提出する**。`~/abc-vs-qwen-runner/out/abcNNN/abcNNN_x.cpp` を AtCoder にそのまま提出する（コードを出せなかった問題は提出しない）。
3. **判定を書き込んで push する**。

   ```sh
   scp g25:abc-vs-qwen-runner/out/abc485/abc485.json /tmp/
   python3 scripts/set_verdicts.py /tmp/abc485.json verdicts.tsv   # 書き方はスクリプトの先頭を参照
   git add data/abc485.json && git commit -m "ABC485 の記録を追加" && git push
   ```

   push すると Actions がページを作り直す。判定が入っていない問題が残っていると、ページは作られない。

手元で確かめるときは `python3 scripts/build.py` を実行して `_site/index.html` を開きます。

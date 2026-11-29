# ABC vs Qwen

AtCoder Beginner Contest の問題を Qwen3.8-27B（OpenCode 経由）に解かせた記録のページです。
公開先: https://abepclwaseda.github.io/abc-vs-qwen/

## 構成

- `data/abcNNN.json`: 1 回のコンテストの記録（問題ごとの会話ログ・コード・判定）
- `template.html`: ページの枠。`__DATA__` の位置に全コンテストのデータが入る
- `scripts/build.py`: `data/*.json` と `template.html` から `_site/index.html` を作る（標準ライブラリのみ）
- `.github/workflows/pages.yml`: `main` に push されると、ページを作って GitHub Pages に公開する

## 回を足すとき

`data/abcNNN.json` を追加して `main` に push すれば、ページが作り直されます。
手元で確かめるときは `python3 scripts/build.py` を実行して `_site/index.html` を開きます。

判定（`v`）は今のところ `AC` と `NG`（コードを出せなかった）だけに対応しています。

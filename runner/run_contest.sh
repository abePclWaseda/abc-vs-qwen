#!/usr/bin/env bash
# g25 で、次の ABC の全問を Qwen3.8-27B（OpenCode 経由）に解かせ、ページ用の記録を作る。
#   ./run_contest.sh            … out/ にある最後の回の次から、公開済みの回を順に解く（cron 用）
#   ./run_contest.sh abc485     … 回を指定する
#   ONLY=a OUT_ROOT=test ./run_contest.sh abc484 … 動作確認用（1 問だけ、test/ に出す）
# 結果: out/abcNNN/abcNNN.json（判定は未記入。v は NG か PENDING）と、各問のコード
# 条件は 11/16 の実行と同じ: 全問同じ依頼文、人の介入なし、1 問 25 分まで、
# 作業フォルダの外と Web は参照禁止、1 問ずつ別のフォルダで解かせる。
set -u
RUNNER="$(cd "$(dirname "$0")" && pwd)"
ARENA="$HOME/qwen-arena"
OC="$HOME/.local/opencode/opencode"
UV="$HOME/.local/bin/uv"
LIMIT_SEC=1500
cd "$RUNNER"

if [ $# -eq 0 ]; then
  # 定期実行: 二重に動かさない。公開済みで未処理の回がなくなるまで順に解く
  exec 9> "$RUNNER/.lock"
  flock -n 9 || { echo "別の実行が動いている"; exit 0; }
  while :; do
    last=$(ls -d out/abc* 2>/dev/null | sed 's/.*abc//' | sort -n | tail -1)
    c=abc$(( ${last:-484} + 1 ))
    "$0" "$c" || break
  done
  exit 0
fi
c=$1
OUT="$RUNNER/${OUT_ROOT:-out}/$c"
LOG="$RUNNER/logs/$c.log"
mkdir -p logs
exec >> "$LOG" 2>&1
echo "=== $(date '+%F %T') start $c"

# Qwen のサーバーが動いているか
if ! curl -s -m 10 localhost:8000/v1/models > /dev/null; then
  echo "Qwen のサーバー（localhost:8000）が応答しない。tmux new -s llm で serve.sh を起動してから回し直す"
  exit 1
fi

ST="$RUNNER/statements/$c"
"$UV" run -q --no-project --with beautifulsoup4 --with markdownify fetch_statements.py "$c" "$ST"
rc=$?
if [ $rc -eq 2 ]; then echo "$c はまだ公開されていない。終了"; exit 2; fi
if [ $rc -ne 0 ]; then echo "問題文の取得に失敗（$rc）"; exit 1; fi
mkdir -p "$OUT"

for md in "$ST"/${c}_*.md; do
  key=$(basename "$md" .md); l=${key#*_}
  if [ -n "${ONLY:-}" ] && [ "$l" != "$ONLY" ]; then continue; fi
  if [ -f "$OUT/$key.json" ]; then echo "skip $key"; continue; fi
  dir="$ARENA/$key"
  rm -rf "$dir"; mkdir -p "$dir/$c/work"
  cat > "$dir/opencode.json" <<'EOF'
{
  "$schema": "https://opencode.ai/config.json",
  "permission": { "external_directory": "deny", "webfetch": "deny" }
}
EOF
  printf '#include <iostream>\nusing namespace std;\n\nint main()\n{\n    return 0;\n}\n' > "$dir/$c/$l.cpp"
  msg="${c}/${l}.cpp を、以下の問題を解く C++ プログラムにしてください。
サンプルの入出力で確かめ、できれば小さい入力の愚直解とランダムテストでも確かめてください。
テスト用のファイルは ${c}/work/ に置いてください。

$(cat "$md")"
  echo "--- $(date '+%T') $key"
  ( cd "$dir" && timeout "$LIMIT_SEC" "$OC" run -m g25/qwen3.8-27b --title "$key" "$msg" < /dev/null > "$OUT/$key.opencode.log" 2>&1 )
  echo "    exit $? $(date '+%T')"
  sid=$("$OC" session list --format json 2>/dev/null | python3 -c "
import json, sys
s = [x for x in json.load(sys.stdin) if x.get('title') == '$key' and x.get('directory') == '$dir']
print(max(s, key=lambda x: x['created'])['id'] if s else '')")
  if [ -z "$sid" ]; then echo "    会話ログが見つからない"; continue; fi
  "$OC" export "$sid" > "$OUT/$key.export.json" 2> /dev/null
  cp "$dir/$c/$l.cpp" "$OUT/$key.cpp"
  python3 to_record.py "$OUT/$key.export.json" "$ST/tasks.json" "$key" "$OUT/$key.cpp" "$dir" > "$OUT/$key.json" \
    || { echo "    記録への変換に失敗"; rm -f "$OUT/$key.json"; }
done

python3 - "$c" "$OUT" <<'EOF'
import json, pathlib, sys
c, out = sys.argv[1], pathlib.Path(sys.argv[2])
probs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(out.glob(f"{c}_?.json"))]
(out / f"{c}.json").write_text(json.dumps({"id": c, "probs": probs}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("記録:", ", ".join(f"{p['letter']}={p['v']}" for p in probs))
EOF
echo "=== $(date '+%F %T') done $c"

#!/usr/bin/env bash
set -euo pipefail

DIR="./src/ontology"
OUT="./combined.ttl"
HASH_FILE=".combined.hash"

build() {
  tmp="$(mktemp)"
  newhash_tmp="$(mktemp)"

  shopt -s nullglob dotglob

  for file in "$DIR"/*; do
    [[ -f "$file" ]] || continue

    # Ignore the output file if it is inside the watched dir
    [[ "$(realpath "$file")" == "$(realpath "$OUT" 2>/dev/null || true)" ]] && continue

    # Ignore common editor/temp files
    case "$(basename "$file")" in
      .*~|*~|*.swp|*.swo|*.tmp|*.bak|.DS_Store)
        continue
        ;;
    esac

    cat "$file"
    printf '\n'
  done > "$tmp"

  sha256sum "$tmp" | awk '{print $1}' > "$newhash_tmp"

  if [[ ! -f "$HASH_FILE" ]] || ! cmp -s "$newhash_tmp" "$HASH_FILE"; then
    mv "$tmp" "$OUT"
    mv "$newhash_tmp" "$HASH_FILE"
    echo "Updated $OUT"
  else
    rm -f "$tmp" "$newhash_tmp"
  fi
}

build

fswatch -o \
  --latency 0.5 \
  --event Updated \
  --event Created \
  --event Removed \
  --event Renamed \
  --exclude '/\.git/' \
  --exclude '/\.vscode/' \
  --exclude '~$' \
  --exclude '\.swp$' \
  --exclude '\.swo$' \
  --exclude '\.tmp$' \
  --exclude '\.bak$' \
  "$DIR" |
while read -r _; do
  sleep 0.2
  build
done
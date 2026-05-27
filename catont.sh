#!/usr/bin/env bash
set -euo pipefail

DIR="./src/ontology"
OUT="./combined.ttl"
HASH_FILE=".combined.hash"

build() {
  local -a inputs=()
  local newhash_tmp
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

    inputs+=("$file")
  done

  if [[ ${#inputs[@]} -eq 0 ]]; then
    echo "No ontology files found in $DIR — skipping." >&2
    rm -f "$newhash_tmp"
    return
  fi

  # Hash the sorted list of files + their contents to detect real changes
  printf '%s\0' "${inputs[@]}" | sort -z | xargs -0 sha256sum | sha256sum | awk '{print $1}' > "$newhash_tmp"

  if [[ -f "$HASH_FILE" ]] && cmp -s "$newhash_tmp" "$HASH_FILE"; then
    rm -f "$newhash_tmp"
    return
  fi

  # Build --input flags for robot merge
  local -a robot_args=()
  for file in "${inputs[@]}"; do
    robot_args+=(--input "$file")
  done

  robot merge "${robot_args[@]}" --output "$OUT"

  mv "$newhash_tmp" "$HASH_FILE"
  echo "Updated $OUT"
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
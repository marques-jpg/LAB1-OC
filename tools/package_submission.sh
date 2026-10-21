#!/usr/bin/env bash
# Build the ZIP archives the handout asks for into submission/:
#   submission/e1.zip  L1/ and L2/ with results.csv, cache_table.md, cache_time.png
#   submission/e2.zip  L1/ and L2/ with results.csv, cache_table.md, cache_misses.png,
#                      event_details.txt
# E3 needs no ZIP (answers, tables and screenshot go in the response document).
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
out="$root/submission"
mkdir -p "$out"

pack() {  # pack <zip name> <source dir> <files...>
    local zip=$1 src=$2; shift 2
    local stage
    stage=$(mktemp -d)
    for level in L1 L2; do
        mkdir -p "$stage/$level"
        for f in "$@"; do
            if [[ ! -f "$src/$level/$f" ]]; then
                echo "Missing: ${src#"$root"/}/$level/$f" >&2
                rm -rf "$stage"
                exit 1
            fi
            cp "$src/$level/$f" "$stage/$level/"
        done
    done
    rm -f "$out/$zip"
    (cd "$stage" && python3 -m zipfile -c "$out/$zip" L1 L2)
    rm -rf "$stage"
    echo "Created submission/$zip"
    python3 -m zipfile -l "$out/$zip"
}

pack e1.zip "$root/e1" results.csv cache_table.md cache_time.png
pack e2.zip "$root/e2/programs/cm1" results.csv cache_table.md cache_misses.png event_details.txt

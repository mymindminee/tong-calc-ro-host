#!/usr/bin/env bash
# Verify that reapplying the customizations keeps the approved native palette.
set -euo pipefail
cd "$(dirname "$0")/.."
for run in 1 2; do
  bash patch.sh
  for file in classic.css modern.css classic.js; do
    test -s "docs/ui/$file"
    test "$(grep -oF "ui/$file?v=" docs/index.html | wc -l)" -eq 1
  done
  grep -Fq 'theme/vela-green/theme.css' docs/index.html
  test "$(grep -o 'data-ro-ui' docs/index.html | wc -l)" -eq 5
  if grep -q 'navy.css' docs/index.html || grep -q 'data-ro-ui' docs/new/index.html; then
    exit 1
  fi
  for weight in 400 500 600 700; do
    test -s "docs/ui/sarabun/Sarabun-$weight.woff2"
  done
  current=$(sha256sum docs/index.html docs/new/index.html)
  if [[ $run == 1 ]]; then first=$current; else test "$first" = "$current"; fi
done
printf 'Compact calculator theme is present and idempotent\n'

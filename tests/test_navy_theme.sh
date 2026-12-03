#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for run in 1 2; do
  bash patch.sh
  [ "$(grep -o 'href="navy.css?v=' docs/index.html | wc -l)" -eq 1 ]
  cmp navy.css docs/navy.css
  ! grep -q 'href="navy.css?v=' docs/new/index.html
  grep -Fq '.p-button:not([style*="background"])' docs/navy.css
  grep -Fq '.p-button[style*="background"]{transition:none}' docs/navy.css
done
printf 'Navy theme patch is present and idempotent\n'

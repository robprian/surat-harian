#!/usr/bin/env bash
# Rebuild Surat Harian static site from ~/workspace/daily-letters and push to GitHub Pages.
# Idempotent: exits 0 without committing when nothing changed.
set -euo pipefail
cd "$(dirname "$0")"

python3 build_site.py

if [ -z "$(git status --porcelain)" ]; then
  echo "surat-harian: no changes, nothing to publish"
  exit 0
fi

latest="$(ls edisi/20*.html | tail -n 1 | sed 's|edisi/||; s|\.html||')"
git add -A
git commit -m "Surat Harian: edisi ${latest}"
git push origin main
echo "surat-harian: published edisi ${latest} to https://robprian.github.io/surat-harian/"

#!/usr/bin/env bash
# Build the combined AttackFrame docs site: each tool's MkDocs site into its own
# subpath, with a static landing page at the root. Used both locally (to preview)
# and by .github/workflows/docs.yml (to publish to GitHub Pages).
#
#   ./docs-portal/build.sh            # build into docs-portal/site
#   ./docs-portal/build.sh --serve    # build, then serve it locally
#
# Add a tool by appending a "name|path-to-mkdocs-dir" line to SITES below. The
# name becomes the published subpath (…/attackframeOS-scripts/<name>/), so it
# must match that tool's mkdocs.yml site_url.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/docs-portal/site"

SITES=(
  "warcarrier|warcarrier"
  "afwifi|wifi_wardriving"
  "sdr|attackframe-sdr-testing"
)

rm -rf "$OUT"
mkdir -p "$OUT"

for entry in "${SITES[@]}"; do
  name="${entry%%|*}"
  path="${entry##*|}"
  echo ">> building $name  (from $path)"
  ( cd "$ROOT/$path" && NO_MKDOCS_2_WARNING=1 mkdocs build --strict --site-dir "$OUT/$name" )
done

cp "$ROOT/docs-portal/index.html" "$OUT/index.html"
echo ">> landing page -> $OUT/index.html"
echo "Built combined site: $OUT"

if [[ "${1:-}" == "--serve" ]]; then
  port="${2:-8099}"
  echo ">> serving on http://127.0.0.1:$port/  (Ctrl-C to stop)"
  ( cd "$OUT" && exec python3 -m http.server "$port" --bind 127.0.0.1 )
fi

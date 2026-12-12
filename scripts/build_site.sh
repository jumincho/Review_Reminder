#!/usr/bin/env sh
# Build the demo site into _site, or into the folder given as the first argument.
# Needs uv and Node 22 or later. Serve the result with any static file server.
set -eu
cd "$(dirname "$0")/.."
out="${1:-_site}"

rm -rf dist/site-wheels
uv build --wheel --out-dir dist/site-wheels --quiet
uv export --no-dev --no-emit-project --no-hashes --format requirements-txt \
  --output-file dist/site-requirements.txt --quiet
uvx --from pip pip download --quiet --only-binary=:all: --no-deps \
  --platform any --python-version 3.14 \
  --dest dist/site-wheels --requirement dist/site-requirements.txt

(cd site && npm ci --no-audit --no-fund --silent)
node site/build.mjs --wheels dist/site-wheels --out "$out"

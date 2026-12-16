#!/usr/bin/env bash
# Rebuild vendor/viewer.bundle.js (gpu-host; three + esbuild live in ~/opt/teardown3d/js)
set -euo pipefail
cd "$(dirname "$0")"; J=$HOME/opt/teardown3d/js
NODE_PATH=$J/node_modules $J/node_modules/.bin/esbuild src/app.js --bundle --minify --format=iife --legal-comments=inline --outfile=vendor/viewer.bundle.js

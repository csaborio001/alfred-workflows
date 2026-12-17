#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
plutil -lint info.plist
sed '/^function run(argv)/,$d' scripts/search.js > "$tmp/test.js"
cat tests/check.js >> "$tmp/test.js"
osascript -l JavaScript "$tmp/test.js" "$tmp"
osacompile -o "$tmp/check.scpt" scripts/reveal.applescript
mkdir -p dist
zip -Xq "$tmp/package.zip" info.plist icon.png README.md scripts/search.js scripts/reveal.applescript
mv "$tmp/package.zip" 'dist/Music Playlist Navigator.alfredworkflow'

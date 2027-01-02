#!/usr/bin/env bash
# Usage: build.sh OUT.plugin. Downloads the skill files at fixed versions and packs the plugin.
set -euo pipefail
out=$(realpath -m "$1"); here=$(cd "$(dirname "$0")" && pwd); tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
get() { # owner/repo commit folder
  git init -q "$tmp/$3"
  git -C "$tmp/$3" fetch -q --depth 1 "https://github.com/$1" "$2"
  git -C "$tmp/$3" checkout -q FETCH_HEAD
}
get blader/humanizer 4440bf266fc1958ed52729e830c0c9139f6dbfc3 humanizer
get jtydhr88/screenwriting-skills 81110874ee98d4415f86efb8310e06b0e778e2d9 screenwriting
mkdir "$tmp/plugin"; cp -r "$here/.claude-plugin" "$here/skills" "$here/README.md" "$tmp/plugin/"
lib="$tmp/plugin/skills/story-tools/library"; mkdir -p "$lib/humanizer"
cp "$tmp/humanizer/SKILL.md" "$tmp/humanizer/LICENSE" "$lib/humanizer/"
for s in story-structure premise-theme character-conflict scene-craft dialogue series-structure sitcom-comedy; do
  cp -r "$tmp/screenwriting/plugins/screenwriting/skills/sw-$s" "$lib/"
done
cp "$tmp/screenwriting/LICENSE" "$lib/LICENSE-screenwriting"; cp "$tmp/screenwriting/NOTICE" "$lib/NOTICE-screenwriting"
# One SKILL.md in the plugin, so only the short router loads in each chat.
for f in "$lib"/*/SKILL.md; do mv "$f" "${f%SKILL.md}guide.md"; done
rm -f "$out"
python3 - "$tmp/plugin" "$out" <<'P'
import sys, zipfile
from pathlib import Path
root = Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2], "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(root.rglob("*")):
        if f.is_file():
            z.write(f, f.relative_to(root))
P
echo "built $out"

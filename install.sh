#!/usr/bin/env bash
# Link skills into the agent's skill folder. Usage: install.sh [skill ...]   (default: all)
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd); target=${SKILLS_DIR:-$HOME/.claude/skills}
mkdir -p "$target"; found=0
for file in "$root"/*/*/SKILL.md; do
  dir=$(dirname "$file"); name=$(basename "$dir")
  if [ $# -gt 0 ]; then case " $* " in *" $name "*) ;; *) continue ;; esac; fi
  found=$((found + 1))
  if [ "$(readlink "$target/$name" 2>/dev/null)" = "$dir" ]; then echo "have  $name"
  elif [ -e "$target/$name" ] || [ -L "$target/$name" ]; then echo "SKIP  $name: $target/$name already exists"
  else ln -s "$dir" "$target/$name"; echo "link  $name"; fi
done
[ "$found" -gt 0 ] || { echo "no such skill: $*" >&2; exit 1; }

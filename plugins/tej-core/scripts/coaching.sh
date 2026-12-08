#!/usr/bin/env bash
# coaching.sh match <model-id>: exit 0 when the model is lower-tier, so the session gets
# rules/coaching.md on top of the core rules. Frontier models get no coaching (Freehand,
# arXiv 2612.02442: the same presets that help lower-tier models by 5 to 7 points cost frontier
# models accuracy and money).
# The list: ~/.claude/tej-core/coaching-models when it exists (yours wins), else the plugin's
# rules/coaching-models. One case-insensitive substring of a model id per line; # starts a comment.
here="$(cd "$(dirname "$0")" && pwd)"
[ "$1" = "match" ] && [ -n "$2" ] || exit 1
list="$HOME/.claude/tej-core/coaching-models"
[ -f "$list" ] || list="$here/../rules/coaching-models"
[ -f "$list" ] || exit 1
model="$(printf '%s' "$2" | tr '[:upper:]' '[:lower:]')"
while IFS= read -r pat; do
  pat="$(printf '%s' "${pat%%#*}" | tr -d '[:space:]' | tr '[:upper:]' '[:lower:]')"
  [ -n "$pat" ] || continue
  case "$model" in *"$pat"*) exit 0 ;; esac
done < "$list"
exit 1

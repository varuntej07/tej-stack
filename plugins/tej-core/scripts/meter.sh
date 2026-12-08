#!/usr/bin/env bash
# PostToolUse wrapper: run meter.py with whichever Python 3.8+ this machine has. The choice is
# cached in ~/.claude/tej-core/python so each tool call starts one interpreter, not two. No Python
# means no meter, counted once per session as `meter failed no_python`, never a failed turn.
here="${0%/*}"   # no subshell: this runs on every tool call
cache="$HOME/.claude/tej-core/python"
py="$(cat "$cache" 2>/dev/null)"
if [ -z "$py" ] || ! command -v "$py" >/dev/null 2>&1; then
  py=""
  for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2>/dev/null; then
      py="$c"; mkdir -p "$(dirname "$cache")" 2>/dev/null && printf '%s' "$c" > "$cache"; break
    fi
  done
fi
[ -n "$py" ] && exec "$py" -I "$here/meter.py"
. "$here/config.sh"
input="$(cat 2>/dev/null)"
TEJ_SESSION="$(hook_session "$input")"
flag="$tej_home/state/${TEJ_SESSION:-none}/no_python"
if [ ! -f "$flag" ]; then
  mkdir -p "$(dirname "$flag")" 2>/dev/null && : > "$flag"
  count meter failed no_python
fi
exit 0

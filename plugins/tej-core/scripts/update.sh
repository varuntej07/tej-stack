#!/usr/bin/env bash
# Tells the user when a newer tej-stack release is out and updates on their word (SPEC-update-prompt).
#   update.sh check                    background fetch of the remote VERSION into the shared cache
#   update.sh yes|always|later|never   the user's answer to the session's question
#   update.sh on                       re-enable after "never"
# orient.sh sources this file and calls upd_orient; sourced, it runs nothing.
# State, shared with plugins/tej-stack/bin/check-update.sh, in ~/.tej-stack/:
#   last-update-check   "<epoch> <version>" or "<epoch> failed:<reason>"; a failed fetch is never
#                       cached as a version, so "unknown" never reads as "up to date"
#   update-mode         "never", or "always <epoch>"
#   update-snoozed      "<version> <level> <epoch>"  (level 1: 24 h, 2: 48 h, 3+: 7 d)
#   update-offered      "<version> <epoch>"          (one offer per 12 h across parallel sessions)
#   just-upgraded-from  "<version>"                  (next startup prints what's new)
# The orient path is bash builtins on bash 5 (Git Bash, Linux): no process on 23 of 24 hours, one
# detached bash a day, one mkdir the first time. Bash 3.2 (macOS) adds one `date` per startup
# (no EPOCHSECONDS).

UPD_URL="${TEJ_UPDATE_URL:-https://raw.githubusercontent.com/varuntej07/tej-stack/main/VERSION}"
UPD_DIR="$HOME/.tej-stack"
UPD_SELF="${BASH_SOURCE[0]}"
UPD_ROOT="${UPD_SELF%/*}/.."

upd_now() { UPD_NOW="${EPOCHSECONDS:-$(date +%s)}"; }

# First line of a file into UPD_LINE, builtin; empty when missing.
upd_read() { UPD_LINE=""; [ -f "$1" ] && IFS= read -r UPD_LINE < "$1" 2>/dev/null; UPD_LINE="${UPD_LINE%$'\r'}"; }

# ver_gt A B: A is strictly newer than B (numeric x.y.z).
ver_gt() {
  local IFS=. i a b; local -a x=($1) y=($2)
  for i in 0 1 2; do
    a="${x[i]:-0}"; b="${y[i]:-0}"
    [[ $a =~ ^[0-9]+$ && $b =~ ^[0-9]+$ ]] || return 1
    (( 10#$a > 10#$b )) && return 0
    (( 10#$a < 10#$b )) && return 1
  done
  return 1
}

# This plugin's own version into UPD_CORE (builtin read of its manifest).
upd_core_version() {
  UPD_CORE=""
  local l
  [ -f "$UPD_ROOT/.claude-plugin/plugin.json" ] || return 0
  while IFS= read -r l; do
    [[ $l =~ \"version\"[[:space:]]*:[[:space:]]*\"([0-9.]+)\" ]] && { UPD_CORE="${BASH_REMATCH[1]}"; return; }
  done < "$UPD_ROOT/.claude-plugin/plugin.json" 2>/dev/null
}

# Installed tej-stack plugins, "name version" per line, into UPD_PLUGINS (builtin parse of
# installed_plugins.json). Falls back to tej-core alone when the file is unreadable.
upd_installed() {
  UPD_PLUGINS=""
  local l name="" f="$HOME/.claude/plugins/installed_plugins.json"
  [ -f "$f" ] && while IFS= read -r l; do
    if [[ $l =~ \"([A-Za-z0-9._-]+)@tej-stack\"[[:space:]]*: ]]; then name="${BASH_REMATCH[1]}"
    elif [ -n "$name" ] && [[ $l =~ \"version\"[[:space:]]*:[[:space:]]*\"([0-9.]+)\" ]]; then
      UPD_PLUGINS="${UPD_PLUGINS}${name} ${BASH_REMATCH[1]}"$'\n'; name=""
    elif [[ $l =~ \"[^\"]+@[^\"]+\"[[:space:]]*: ]]; then name=""
    fi
  done < "$f"
  [ -z "$UPD_PLUGINS" ] && [ -n "$UPD_CORE" ] && UPD_PLUGINS="tej-core $UPD_CORE"$'\n'
}

# Called by orient.sh with the hook input in $1. Prints at most one instruction block.
upd_orient() {
  [ -d "$UPD_DIR" ] || mkdir -p "$UPD_DIR" 2>/dev/null || return 0
  upd_read "$UPD_DIR/update-mode"; local mode="$UPD_LINE"
  [ "$mode" = never ] && return 0
  upd_now; local now="$UPD_NOW"

  # 1. Refresh the cache in the background when it is stale: 24 h after a good fetch, 1 h after a
  # failed one. One fetch across parallel sessions: the lock is created with noclobber (O_EXCL).
  upd_read "$UPD_DIR/last-update-check"
  local epoch="${UPD_LINE%% *}" remote="${UPD_LINE#* }"
  [[ $epoch =~ ^[0-9]+$ ]] || epoch=0
  local ttl=86400; [[ $remote == failed:* ]] && ttl=3600
  if (( now - epoch >= ttl )); then
    local lock="$UPD_DIR/check.lock"
    upd_read "$lock"
    [[ $UPD_LINE =~ ^[0-9]+$ ]] && (( now - UPD_LINE > 60 )) && rm -f "$lock" 2>/dev/null
    if ( set -C; printf '%s\n' "$now" > "$lock" ) 2>/dev/null; then
      # Every fd closed: a child holding the hook's stdout would make Claude Code wait for it,
      # and a SessionStart past 10 s loses all of orient's output (orient.sh:7-10).
      bash "$UPD_SELF" check </dev/null >/dev/null 2>&1 &
      disown 2>/dev/null
    fi
  fi

  upd_core_version
  [ -n "$UPD_CORE" ] || return 0

  # 2. Just updated: tell the model to show what's new, once.
  upd_read "$UPD_DIR/just-upgraded-from"
  local old="$UPD_LINE"
  if [ -n "$old" ] && ver_gt "$UPD_CORE" "$old"; then
    rm -f "$UPD_DIR/just-upgraded-from" 2>/dev/null
    count update applied "$UPD_CORE"
    echo
    echo "tej-core: updated from $old to $UPD_CORE. In your first reply, give the user 3 to 5 bullets of"
    echo "  what changed, from the CHANGELOG.md entries above $old in"
    echo "  $HOME/.claude/plugins/marketplaces/tej-stack/CHANGELOG.md. Say it once."
  fi

  # 3. Offer, only on a fresh start, only for a strictly newer version.
  case "$1" in *'"source":"startup"'*|*'"source": "startup"'*) ;; *) return 0 ;; esac
  [[ $remote =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || return 0
  upd_installed
  local behind="" low="" n v
  while read -r n v; do
    [ -n "$n" ] || continue
    if ver_gt "$remote" "$v"; then
      behind="${behind:+$behind, }$n $v"
      { [ -z "$low" ] || ver_gt "$low" "$v"; } && low="$v"
    fi
  done <<< "$UPD_PLUGINS"
  [ -n "$behind" ] || return 0

  local late=""
  if [[ $mode == always* ]]; then
    local since="${mode#always }"; [[ $since =~ ^[0-9]+$ ]] || since=0
    (( now - since < 259200 )) && return 0
    late=1
  fi
  upd_read "$UPD_DIR/update-snoozed"
  local sv sl se; read -r sv sl se <<< "$UPD_LINE"
  if [ "$sv" = "$remote" ] && [[ $sl =~ ^[0-9]+$ && $se =~ ^[0-9]+$ ]]; then
    local dur=604800; [ "$sl" = 1 ] && dur=86400; [ "$sl" = 2 ] && dur=172800
    (( now < se + dur )) && return 0
  fi
  upd_read "$UPD_DIR/update-offered"
  local ov oe; read -r ov oe <<< "$UPD_LINE"
  [ "$ov" = "$remote" ] && [[ $oe =~ ^[0-9]+$ ]] && (( now - oe < 43200 )) && return 0

  # Sessions starting together race here: the noclobber create lets exactly one of them ask.
  [ -n "$UPD_LINE" ] && rm -f "$UPD_DIR/update-offered" 2>/dev/null
  ( set -C; printf '%s %s\n' "$remote" "$now" > "$UPD_DIR/update-offered" ) 2>/dev/null || return 0
  count update offered "$low->$remote"
  echo
  if [ -n "$late" ]; then
    echo "tej-core update: auto-update was turned on 3 or more days ago, but $remote is out and these are still behind: $behind."
    echo "  Tell the user auto-update did not land, then ask as below."
  else
    echo "tej-core update: tej-stack $remote is out; installed: $behind."
  fi
  echo "  In your first reply, before the user's task, ask once with AskUserQuestion:"
  echo "  \"tej-stack $remote is available (you have $low). Update now?\" with the options"
  echo "  \"Yes, update now\", \"Always keep me up to date\", \"Not now\", \"Never ask again\"."
  echo "  Then run: bash \"$UPD_SELF\" yes|always|later|never (the one they picked), with the shell"
  echo "  tool timeout at 600000 ms (yes and always run up to four 120 s claude calls),"
  echo "  report its output in one or two lines, and go on with the user's task. Ask once per session."
}

upd_fetch() {
  upd_now
  local body="" why=""
  if command -v curl >/dev/null 2>&1; then
    body="$(curl -fsS --max-time 3 "$UPD_URL" 2>/dev/null)" || why=offline
  else
    why=no_curl
  fi
  body="${body//[[:space:]]/}"
  if [ -z "$why" ] && ! [[ $body =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then why=bad_body; fi
  mkdir -p "$UPD_DIR" 2>/dev/null
  if [ -n "$why" ]; then
    printf '%s failed:%s\n' "$UPD_NOW" "$why" > "$UPD_DIR/last-update-check" 2>/dev/null
    count update check_failed "$why"
  else
    printf '%s %s\n' "$UPD_NOW" "$body" > "$UPD_DIR/last-update-check" 2>/dev/null
  fi
  rm -f "$UPD_DIR/check.lock" 2>/dev/null
}

upd_manual() {
  echo "  Run these in PowerShell or a terminal, then /reload-plugins:"
  echo "  claude plugin marketplace update tej-stack; $(printf '%s\n' "$UPD_PLUGINS" | while read -r n v; do [ -n "$n" ] && printf 'claude plugin update %s@tej-stack; ' "$n"; done)"
}

# Runs the update for every installed tej-stack plugin. Returns 1 on any failure, with the cause.
upd_apply() {
  upd_core_version; upd_installed
  if ! command -v claude >/dev/null 2>&1; then
    count update failed no_cli
    echo "Update not run: the claude command is not on this shell's PATH."; upd_manual; return 1
  fi
  # 120 s per call; the caller's shell tool gets 600 s for up to four calls (offer text).
  local to=""
  if command -v timeout >/dev/null 2>&1; then to="timeout 120"
  else echo "No timeout command here (stock macOS): each claude call runs without its own deadline; the shell tool's 600 s bounds the run."; fi
  local out
  if ! out="$($to claude plugin marketplace update tej-stack 2>&1)"; then
    count update failed marketplace
    echo "Marketplace update failed: $(printf '%s\n' "$out" | grep -v '^[[:space:]]*$' | tail -1)"; upd_manual; return 1
  fi
  local n v bad=0
  while read -r n v; do
    [ -n "$n" ] || continue
    if out="$($to claude plugin update "$n@tej-stack" 2>&1)"; then
      echo "$n: $(printf '%s\n' "$out" | grep -v '^[[:space:]]*$' | tail -1)"
    else
      bad=1; count update failed plugin
      echo "$n: update failed: $(printf '%s\n' "$out" | grep -v '^[[:space:]]*$' | tail -1)"
    fi
  done <<< "$UPD_PLUGINS"
  [ -n "$UPD_CORE" ] && printf '%s\n' "$UPD_CORE" > "$UPD_DIR/just-upgraded-from"
  rm -f "$UPD_DIR/update-offered" "$UPD_DIR/update-snoozed" 2>/dev/null
  echo "Run /reload-plugins to use it in this session; other open sessions pick it up on /reload-plugins or restart."
  return $bad
}

# Turns on Claude Code's own background auto-update for the tej-stack marketplace.
upd_autoupdate() {
  count update failed autoupdate
  echo "Auto-update not switched on from here: in Claude Code run /plugin, open Marketplaces, select tej-stack, turn on auto-update."
  return 1
}

upd_main() {
  local here="${UPD_SELF%/*}"
  . "$here/config.sh" 2>/dev/null || count() { :; }
  mkdir -p "$UPD_DIR" 2>/dev/null
  upd_read "$UPD_DIR/last-update-check"; local remote="${UPD_LINE#* }"
  case "${1:-}" in
    check) upd_fetch ;;
    yes) count update chosen yes; upd_apply ;;
    always)
      count update chosen always
      # Saved only after an update that worked: a failed one keeps asking instead of going quiet.
      upd_apply; local rc=$?
      if [ "$rc" = 0 ]; then upd_now; printf 'always %s\n' "$UPD_NOW" > "$UPD_DIR/update-mode"
      else echo "Not saved as always: the update did not finish, so you will be asked again."; fi
      upd_autoupdate || rc=1
      return $rc ;;
    later)
      count update chosen later
      upd_read "$UPD_DIR/update-snoozed"; local sv sl se; read -r sv sl se <<< "$UPD_LINE"
      local lvl=1; [ "$sv" = "$remote" ] && [[ $sl =~ ^[0-9]+$ ]] && lvl=$(( sl + 1 )); (( lvl > 3 )) && lvl=3
      upd_now; printf '%s %s %s\n' "$remote" "$lvl" "$UPD_NOW" > "$UPD_DIR/update-snoozed"
      case "$lvl" in 1) echo "Snoozed: next reminder in 24 hours." ;; 2) echo "Snoozed: next reminder in 48 hours." ;; *) echo "Snoozed: next reminder in 1 week." ;; esac ;;
    never)
      count update chosen never
      printf 'never\n' > "$UPD_DIR/update-mode"
      echo "Update checks are off. Turn them back on with: bash \"$UPD_SELF\" on" ;;
    on) rm -f "$UPD_DIR/update-mode" 2>/dev/null; echo "Update checks are on." ;;
    *) echo "usage: update.sh check|yes|always|later|never|on" >&2; return 2 ;;
  esac
}

if [ "${BASH_SOURCE[0]}" = "$0" ]; then upd_main "$@"; exit $?; fi

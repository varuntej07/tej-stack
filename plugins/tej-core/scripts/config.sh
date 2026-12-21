#!/usr/bin/env bash
# Shared by orient.sh and verify.sh. Reads .context/tej-core.json without jq.
# Contract (written by /tej-core:init): flat JSON, every key and its whole value on ONE line.
#   "repos": ["C:/code/app", "C:/code/app-api"]     every repo whose specs this session shows
#   "never_touch": ["old-clone", "decoy-repo"]       folders a session must never read or edit
#   "source_extensions": "py|ts|tsx"                 files verify.sh judges
#   "fastfail_path_regex": "(/voice/|/stt/)"         unused since 0.12.0 (the evaluator judges retries)
#   "forbid_project_memory": true                    durable facts belong in the repo, not memory
#   "outward_commands": ["deploy\\.sh", "lk agent deploy"]  extra commands that ask the user first (outward.sh);
#                                                    a repo can only add to the built-in list, never remove from it

cfg_file=""

# Outcome counters: one tab-separated line per event, closed enum values only, never text.
#   date  session  kind  outcome  [detail]
# Read them with: awk -F'\t' '{print $3, $4}' ~/.claude/tej-core/counters.tsv | sort | uniq -c
tej_home="$HOME/.claude/tej-core"
count() {
  mkdir -p "$tej_home" 2>/dev/null || return 0
  printf '%s\t%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "${TEJ_SESSION:--}" "$1" "$2" "${3:-}" \
    >> "$tej_home/counters.tsv" 2>/dev/null
  return 0
}

# session_id from a hook's JSON input, without jq.
hook_session() {
  printf '%s' "$1" | grep -m1 -oE '"session_id"[[:space:]]*:[[:space:]]*"[^"]*"' | cut -d'"' -f4
}

# One spelling per file path, so a hook's `C:\Users\x\repo\a.rs` and git's `C:/Users/x/Repo/a.rs`
# compare equal: lowercase, backslashes to `/`, Git Bash `/c/` to `c:/`, repeated `/` collapsed.
# Builtins only (track.sh runs on every edit): sets NP. Bash 3.2 (macOS) has no ${p,,}, so it
# lowercases with one tr there.
norm_path_to() {
  local p="$1"
  if [ "${BASH_VERSINFO[0]:-3}" -ge 4 ]; then p="${p,,}"; else p="$(printf '%s' "$p" | tr 'A-Z' 'a-z')"; fi
  p="${p//\\//}"
  while [[ $p == *//* ]]; do p="${p//\/\//\/}"; done
  [[ $p =~ ^/([a-z])/(.*)$ ]] && p="${BASH_REMATCH[1]}:/${BASH_REMATCH[2]}"
  NP="$p"
}
norm_path() { norm_path_to "$1"; printf '%s\n' "$NP"; }

# The per-repo receipt stamp name: one file per repo, so a PASS written in another repo of the
# same session never times this repo's edits. Sets RK from a normalized repo root.
receipt_key_to() { RK="receipt.${1//[^a-z0-9]/_}"; }

# The real path of a file, normalized, in NP: a folder opened through a symlink or junction and the
# same folder as git resolves it must compare equal. `cd -P` is a builtin; hooks are short-lived.
real_path_to() {
  local p="${1//\\//}" d
  d="${p%/*}"
  if [ "$d" != "$p" ] && cd -P "${d:-/}" 2>/dev/null; then p="${PWD%/}/${p##*/}"; fi
  norm_path_to "$p"
}

# The minutes this session expects its evaluator to take, copied out of the shared marker ($1) while
# it still holds them: the next session to start one overwrites the file.
keep_wait() {
  local m=""
  read -r m < "$1" 2>/dev/null; m="${m//[^0-9]/}"
  printf '%s\n' "${m:0:4}" > "$2/evaluator-wait" 2>/dev/null
}

# This session's own state folder (what it wrote and when, start stamp, per-repo receipt times).
sess_dir() { printf '%s/state/%s' "$tej_home" "${TEJ_SESSION:-none}"; }

# Epoch seconds now, in NOW. A builtin on bash 4.2+; one `date` on macOS bash 3.2.
now_to() { printf -v NOW '%(%s)T' -1 2>/dev/null || NOW="$(date +%s)"; }

# A file's mtime in epoch seconds, in MT; 0 when it is missing. GNU stat, then BSD.
mtime_to() {
  MT=0
  [ -e "$1" ] || return 0
  MT="$(stat -c %Y "$1" 2>/dev/null || stat -f %m "$1" 2>/dev/null)"
  case "$MT" in ''|*[!0-9]*) MT=0 ;; esac
}

cfg_find() {
  # $1 = repo root. Sets cfg_file when the repo was initialized.
  cfg_file=""
  [ -f "$1/.context/tej-core.json" ] && cfg_file="$1/.context/tej-core.json"
  [ -n "$cfg_file" ]
}

cfg_str() {
  [ -n "$cfg_file" ] || return 0
  grep -m1 -E "\"$1\"[[:space:]]*:" "$cfg_file" 2>/dev/null \
    | sed -E "s/^[^:]*:[[:space:]]*\"(.*)\"[[:space:]]*,?[[:space:]]*$/\1/" \
    | sed -e 's/\\\\/\x01/g' -e 's/\\"/"/g' -e 's/\x01/\\/g'
}

cfg_list() {
  [ -n "$cfg_file" ] || return 0
  grep -m1 -E "\"$1\"[[:space:]]*:" "$cfg_file" 2>/dev/null \
    | sed -E 's/^[^:]*:[[:space:]]*\[(.*)\].*$/\1/' \
    | grep -oE '"[^"]*"' | sed -E 's/^"(.*)"$/\1/'
}

cfg_true() {
  [ -n "$cfg_file" ] || return 1
  grep -m1 -E "\"$1\"[[:space:]]*:[[:space:]]*true" "$cfg_file" >/dev/null 2>&1
}

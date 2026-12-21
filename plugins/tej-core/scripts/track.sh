#!/usr/bin/env bash
# PostToolUse on Edit|Write|MultiEdit|NotebookEdit|Agent|Task. An evaluator launch stamps
# state/<session>/evaluator-launched (verify.sh's in-flight check). An edit: remember which files THIS session edited, so
# verify.sh can tell its own edits from a parallel session's in the same repo
# (BUG-verify-cross-session-edits). A write to a repo's `.evaluator-passed` also stamps this
# session's receipt time for THAT repo, so another session's PASS, or a PASS in another repo,
# never marks this session's edits as reviewed.
# Runs on every edit, so bash builtins only: one bash process, no child on bash 4+ (one `tr` on
# macOS bash 3.2, one `mkdir` per session). No counter per call. Exit 0 on any failure.
input="$(cat 2>/dev/null)"
. "${BASH_SOURCE%/*}/config.sh" 2>/dev/null || exit 0
[[ $input =~ \"session_id\"[[:space:]]*:[[:space:]]*\"([^\"]*)\" ]] || exit 0
TEJ_SESSION="${BASH_REMATCH[1]}"
# An evaluator launch (Agent/Task): stamp it, so verify.sh knows a review is in flight without
# relying on the model to rewrite .evaluator-running (BUG-verify-blocks-inflight-rerun). The
# subagent_type field is structural; a quoted name inside the prompt is escaped and never matches.
if [[ $input =~ \"subagent_type\"[[:space:]]*:[[:space:]]*\"([^\"]*)\" ]]; then
  case "${BASH_REMATCH[1]}" in
    evaluator|*:evaluator)
      dir="$tej_home/state/$TEJ_SESSION"
      [ -d "$dir" ] || mkdir -p "$dir" 2>/dev/null || exit 0
      : > "$dir/evaluator-launched" 2>/dev/null ;;
  esac
  exit 0
fi
[[ $input =~ \"(file_path|notebook_path)\"[[:space:]]*:[[:space:]]*\"([^\"]*)\" ]] || exit 0
raw="${BASH_REMATCH[2]//\\//}"   # as written: NP is lowercase, no good for opening on Linux
real_path_to "$raw"
dir="$tej_home/state/$TEJ_SESSION"
[ -d "$dir" ] || mkdir -p "$dir" 2>/dev/null || exit 0
# `touched` is what verify.sh reads: when this session last wrote the file. `edited` keeps its
# 0.14.1 format because sessions still running an older tej-core match its lines exactly.
now_to
printf '%s\t%s\n' "$NOW" "$NP" >> "$dir/touched" 2>/dev/null
printf '%s\n' "$NP" >> "$dir/edited" 2>/dev/null
case "$NP" in
  */.context/4-scratchpad/.evaluator-passed)
    receipt_key_to "${NP%/.context/4-scratchpad/.evaluator-passed}"
    : > "$dir/$RK" 2>/dev/null ;;
  */.context/4-scratchpad/.evaluator-running) keep_wait "$raw" "$dir" ;;
esac
exit 0

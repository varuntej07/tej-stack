#!/usr/bin/env bash
# Stop: block the turn (exit 2) when THIS session's source edits break a tej-core rule.
# Read-only and fast: never builds, never runs tests.
# Runs only in repos set up by /tej-core:init, and judges only files modified since orient.sh
# stamped the session, so pre-existing uncommitted work never blocks a session that did not
# touch it, and a repo that never opted in is never blocked at all. Files a parallel session
# edited (track.sh) are left to that session.
input="$(cat 2>/dev/null)"
here="$(cd "$(dirname "$0")" && pwd)"
. "$here/config.sh"
TEJ_SESSION="$(hook_session "$input")"; export TEJ_SESSION

cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || exit 0
root="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0
cd "$root" || exit 0
cfg_find "$root" || exit 0
stamp=".context/4-scratchpad/.session-start"
[ -f "$stamp" ] || exit 0
# This session's own window, edits and receipt time (track.sh, orient.sh). A session started
# before these existed keeps the repo-wide stamp and receipt (BUG-verify-cross-session-edits).
sdir="$(sess_dir)"
[ -n "$TEJ_SESSION" ] && [ -f "$sdir/start" ] && stamp="$sdir/start"

exts="$(cfg_str source_extensions)"
[ -z "$exts" ] && exts='py|rs|ts|tsx|js|jsx|go|java|kt|swift|dart|rb|cs'

problems=""
kinds=""
# $2 is the closed counter kind for the outcome log.
add() { problems="${problems}  - $1"$'\n'; kinds="${kinds} ${2:-other}"; }

changed="$( { git diff --name-only HEAD 2>/dev/null; git ls-files --others --exclude-standard 2>/dev/null; } \
  | grep -E "\.($exts)\$" | sort -u \
  | while IFS= read -r f; do [ -f "$f" ] && [ "$f" -nt "$stamp" ] && printf '%s\n' "$f"; done )"

# A file another session edited with Edit/Write since this one started, and this one did not, is
# that session's to judge. Shell edits leave no record, so anything else still counts here.
others="$(find "$tej_home/state" -mindepth 2 -maxdepth 2 -name edited -newer "$stamp" 2>/dev/null \
  | grep -vF "$sdir/edited")"
if [ -n "$changed" ] && [ -n "$others" ]; then
  nroot="$(norm_path "$root")"
  mine="$( [ -f "$sdir/edited" ] && cat "$sdir/edited" 2>/dev/null )"
  theirs="$(printf '%s\n' "$others" | while IFS= read -r o; do cat "$o" 2>/dev/null; done)"
  kept="$(printf '%s\n' "$changed" | while IFS= read -r f; do
    [ -n "$f" ] || continue
    n="$nroot/$(norm_path "$f")"
    if printf '%s\n' "$theirs" | grep -qxF "$n" && ! printf '%s\n' "$mine" | grep -qxF "$n"; then
      continue
    fi
    printf '%s\n' "$f"
  done)"
  [ "$kept" != "$changed" ] && count verify skipped other_session
  changed="$kept"
fi

while IFS= read -r f; do
  [ -n "$f" ] || continue
  if git ls-files --error-unmatch "$f" >/dev/null 2>&1; then
    added="$(git diff -U0 HEAD -- "$f" 2>/dev/null | grep -E '^\+' | grep -vE '^\+\+\+' | sed 's/^+//')"
  else
    added="$(cat "$f")"
  fi
  [ -z "$added" ] && continue

  hits="$(printf '%s\n' "$added" | awk '
    { line=$0 }
    line ~ /except[^:]*:[ \t]*pass[ \t]*$/ { print "silent_catch|silent except: pass" }
    prev ~ /^[ \t]*except[^:]*:[ \t]*$/ && line ~ /^[ \t]*pass[ \t]*$/ { print "silent_catch|silent except: pass" }
    line ~ /catch[ \t]*(\([^)]*\))?[ \t]*\{[ \t]*\}/ { print "silent_catch|empty catch {}" }
    line ~ /\.catch\([ \t]*\([^)]*\)[ \t]*=>[ \t]*\{[ \t]*\}[ \t]*\)/ { print "silent_catch|empty .catch(() => {})" }
    line ~ /Err\(_\)[ \t]*=>[ \t]*\{[ \t]*\}/ { print "silent_catch|swallowed Err(_) => {}" }
    line ~ /[A-Z][A-Z0-9_]*_ENABLED/ { print "feature_flag|*_ENABLED feature flag" }
    line ~ /Co-Authored-By:|Claude-Session|Generated with \[Claude Code\]/ { print "ai_trailer|AI attribution trailer" }
    { prev = line }' | sort -u)"
  while IFS= read -r h; do [ -n "$h" ] && add "$f: ${h#*|}" "${h%%|*}"; done <<< "$hits"

  # Retries on a FastFail path are judged by the evaluator agent, which reads the code. A grep
  # for the word "retry" here flagged `max_retry_per_stt=0`, `retryable=False` and a string
  # named "retry_meeting_upload", so it is gone.
done <<< "$changed"

# Evaluator gate. Any source edit this session needs a tej-core:evaluator PASSED that came after
# the last edit. The evaluator is read-only, so after a PASSED the session writes the spec path it
# judged against as the first line of the receipt; a later edit makes the receipt stale.
receipt=".context/4-scratchpad/.evaluator-passed"
# An evaluator run in flight: the session writes this marker when it starts the evaluator, and a
# turn that only pauses to wait for the verdict is not blocked. It counts only while it is newer
# than every changed source file (an edit after it needs a new run) and younger than the minutes
# the session wrote on its first line: the model knows how big the diff is, so it sets the wait.
# Missing or unreadable: 30. Capped at 240 so a stale marker cannot hold the gate open for long.
running=".context/4-scratchpad/.evaluator-running"
# The model's marker is easy to forget on a re-run: 40 of 54 stale blocks on 2026-12-09/10 hit while
# the session's own evaluator was running. track.sh stamps this session's evaluator launches from the
# Agent tool call itself, and the newer of the two counts (BUG-verify-blocks-inflight-rerun).
launched="$sdir/evaluator-launched"
since="$running"; via=marker
if [ -n "$TEJ_SESSION" ] && [ -f "$launched" ] && { [ ! -f "$running" ] || [ "$launched" -nt "$running" ]; }; then
  since="$launched"; via=launch
fi
in_flight=""
wait_min=30
if [ -f "$running" ]; then
  declared="$(head -n1 "$running" 2>/dev/null | tr -cd '0-9' | cut -c1-4)"
  if [ -n "$declared" ] && [ "$declared" -gt 0 ]; then
    wait_min="$declared"; [ "$wait_min" -gt 240 ] && wait_min=240
  fi
fi
if [ -n "$changed" ] && [ -f "$since" ] && [ -n "$(find "$since" -mmin -"$wait_min" 2>/dev/null)" ]; then
  in_flight=1
  while IFS= read -r f; do
    [ -n "$f" ] && [ "$f" -nt "$since" ] && in_flight=""
  done <<< "$changed"
fi
if [ -n "$changed" ] && [ -z "$in_flight" ]; then
  if [ ! -f "$receipt" ]; then
    add "source files changed this session ($(printf '%s\n' "$changed" | head -3 | paste -sd, - | sed 's/,/, /g')) but tej-core:evaluator has not PASSED. Write or name the SPEC-/BUG-*.md for this work, run the evaluator until PASSED, then write that spec's path as the first line of $receipt" evaluator_missing
  else
    # Whose PASS is the shared receipt? This session's own stamp for this repo (track.sh) wins.
    # Without one, in a session that has its own state, the shared file counts only when no other
    # session's stamp for this repo is as new as it: if one is, the last PASS here was theirs, and
    # it must not mark this session's edits as reviewed. A session from before 0.14.1 keeps the
    # shared file as before.
    passed_at="$receipt"
    receipt_key_to "$(norm_path "$root")"
    if [ -f "$sdir/$RK" ]; then
      passed_at="$sdir/$RK"
    elif [ "$stamp" = "$sdir/start" ]; then
      for o in "$tej_home"/state/*/"$RK"; do
        [ -f "$o" ] && [ "$o" != "$sdir/$RK" ] && ! [ "$receipt" -nt "$o" ] && passed_at=""
      done
    fi
    if [ -z "$passed_at" ]; then
      add "the last evaluator PASS here ($receipt) was another session's, and this session's source edits ($(printf '%s\n' "$changed" | head -3 | paste -sd, - | sed 's/,/, /g')) have none of their own: run tej-core:evaluator until PASSED, then write the spec path as the first line of $receipt" evaluator_missing
    fi
    stale="$([ -n "$passed_at" ] && while IFS= read -r f; do [ -n "$f" ] && [ "$f" -nt "$passed_at" ] && printf '%s\n' "$f"; done <<< "$changed" | head -3 | paste -sd, - | sed 's/,/, /g')"
    [ -n "$stale" ] && add "edited after the last evaluator PASS ($stale): re-run tej-core:evaluator until PASSED, then rewrite $receipt" evaluator_stale
    spec="$(head -n1 "$receipt" | tr -d '\r')"
    if [ -z "$spec" ]; then
      add "$receipt names no spec: the evaluator must judge against a SPEC-/BUG-*.md, so write one for this work" receipt_no_spec
    elif [ ! -f "$spec" ] && [ ! -f "$root/$spec" ]; then
      add "$receipt names $spec, which does not exist" receipt_missing_spec
    fi
  fi
elif [ -n "$changed" ]; then
  count evaluator waiting "${wait_min}min $via"
fi

# Only specs this session edited: a spec closed in an earlier session is compound's backlog, and
# checking every spec on every Stop blocked sessions that never touched them.
for s in .context/2-specs/SPEC-*.md .context/2-specs/BUG-*.md; do
  [ -f "$s" ] || continue
  [ "$s" -nt "$stamp" ] || continue
  if grep -qE '^status:[[:space:]]*(closing|done)' "$s" && grep -q -- '- \[ \]' "$s"; then
    add "$s: marked closing/done with unchecked acceptance criteria" spec_open_boxes
  fi
done

if cfg_true forbid_project_memory; then
  slug="$(printf '%s' "${CLAUDE_PROJECT_DIR:-$root}" | sed 's/[^A-Za-z0-9]/-/g')"
  memdir="$HOME/.claude/projects/$slug/memory"
  if [ -d "$memdir" ]; then
    for m in "$memdir"/*; do
      [ -f "$m" ] || continue
      [ "$(basename "$m")" = "MEMORY.md" ] && continue
      [ "$m" -nt "$stamp" ] && add "stray memory file created this session: $m (durable facts belong in .context/ or .claude/rules/)" stray_memory
    done
  fi
fi

if [ -z "$problems" ]; then
  [ -n "$changed" ] && [ -z "$in_flight" ] && count verify passed source_edits
  exit 0
fi
msg="tej-core verify blocked completion:"$'\n'"$problems""Fix these (or explain to the user why a rule does not apply) before finishing."
case "$input" in
  *'"stop_hook_active":true'*|*'"stop_hook_active": true'*)
    for k in $(printf '%s\n' $kinds | sort -u); do count verify released "$k"; done
    printf '%s\n(second stop attempt: not blocking again to avoid a loop; report these to the user)\n' "$msg" >&2
    exit 0 ;;
esac
for k in $(printf '%s\n' $kinds | sort -u); do count verify blocked "$k"; done
printf '%s\n' "$msg" >&2
exit 2

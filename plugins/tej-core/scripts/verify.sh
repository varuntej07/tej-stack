#!/usr/bin/env bash
# Stop: block the turn (exit 2) when THIS session's source edits break a tej-core rule.
# Read-only and fast: never builds, never runs tests.
# Runs only in repos set up by /tej-core:init, and judges only files modified since orient.sh
# stamped the session, so pre-existing uncommitted work never blocks a session that did not
# touch it, and a repo that never opted in is never blocked at all. A file is judged only on a
# record that THIS session wrote it (track.sh, outward.sh); without one it is left alone, whoever
# wrote it: a parallel session, the user, another tool (BUG-verify-blames-shell-edits).
input="$(cat 2>/dev/null)"
here="$(cd "$(dirname "$0")" && pwd)"
. "$here/config.sh"
TEJ_SESSION="$(hook_session "$input")"; export TEJ_SESSION

cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || exit 0
root="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0
cd "$root" || exit 0
cfg_find "$root" || exit 0
# The spelling track.sh and outward.sh record: Git Bash calls %TEMP% `/tmp`, git calls it `C:/...`.
real_path_to "$PWD/."; nroot="${NP%/.}"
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

specs="$(for s in .context/2-specs/SPEC-*.md .context/2-specs/BUG-*.md; do
  [ -f "$s" ] && [ "$s" -nt "$stamp" ] && printf '%s\n' "$s"; done)"
mems=""
if cfg_true forbid_project_memory; then
  slug="$(printf '%s' "${CLAUDE_PROJECT_DIR:-$root}" | sed 's/[^A-Za-z0-9]/-/g')"
  mems="$(for m in "$HOME/.claude/projects/$slug/memory"/*; do
    [ -f "$m" ] && [ "${m##*/}" != "MEMORY.md" ] && [ "$m" -nt "$stamp" ] && printf '%s\n' "$m"; done)"
fi
all="$(printf '%s\n' "$changed" "$specs" "$mems" | grep -v '^$')"
[ -n "$all" ] || exit 0

# Whose are they? Mine only when `touched` says this session wrote the file: an Edit/Write
# (track.sh), or a shell command that changed it and names it (outward.sh). `last` is when I last
# wrote it, never its mtime, so a later change by someone else does not make my PASS stale.
set -- kind=file - kind=mine
[ -f "$sdir/touched" ] && set -- "$@" "$sdir/touched"
[ -f "$sdir/edited" ] && set -- "$@" kind=edited "$sdir/edited"
set -- "$@" kind=others
while IFS= read -r o; do
  [ -n "$o" ] && [ "$o" != "$sdir/touched" ] && set -- "$@" "$o"
done <<< "$(find "$tej_home/state" -mindepth 2 -maxdepth 2 -name touched -newer "$stamp" 2>/dev/null)"
owned="$(printf '%s\n' "$all" | awk -F'\t' -v root="$nroot" '
  function norm(p) {
    p = tolower(p); gsub(/\\/, "/", p); gsub(/\/\/+/, "/", p)
    if (p ~ /^\/[a-z]\//) p = substr(p, 2, 1) ":" substr(p, 3)
    return p
  }
  kind == "file" { p = norm($0); if (p !~ /^([a-z]:)?\//) p = root "/" p; file[p] = $0; next }
  kind == "edited" { if ($0 in file) old[$0] = 1; next }
  !($2 in file) { next }
  kind == "mine" { timed[$2] = 1 }
  kind == "mine" && $3 == "" { if ($1 > last[$2] + 0) last[$2] = $1 + 0; next }
  kind == "mine" { n++; cp[n] = $2; ct[n] = $1 + 0; cs[n] = $4 + 0; next }
  kind == "others" && $3 == "" { m++; op[m] = $2; ot[m] = $1 + 0 }
  END {
    # Another session logged an Edit/Write of the file while my command ran: that write was theirs.
    for (i = 1; i <= n; i++) {
      theirs = 0
      for (j = 1; j <= m; j++) if (op[j] == cp[i] && ot[j] >= cs[i] && ot[j] <= ct[i] + 2) theirs = 1
      if (!theirs && ct[i] > last[cp[i]] + 0) last[cp[i]] = ct[i]
    }
    for (p in file) {
      # Only in `edited`: written under a tej-core older than 0.16.1, which kept no times.
      if (last[p] + 0 == 0 && (!(p in old) || (p in timed))) continue
      f = file[p]
      k = f ~ /^\.context\/2-specs\// ? "spec" : f ~ /^(\/|[A-Za-z]:)/ ? "mem" : "src"
      print k "\t" last[p] + 0 "\t" f
    }
    print "done"
  }' "$@")"
case "$owned" in *done) ;; *) count verify failed ownership; exit 0 ;; esac
had="$changed"; changed=""; specs=""; mems=""; newest=0; times=""
while IFS=$'\t' read -r k t f; do
  [ "$k" = "src" ] && [ "$t" = 0 ] && { mtime_to "$f"; t="$MT"; }
  case "$k" in
    src) changed="$changed$f"$'\n'; times="$times$t"$'\t'"$f"$'\n'; [ "$t" -gt "$newest" ] && newest="$t" ;;
    spec) specs="$specs$f"$'\n' ;;
    mem) mems="$mems$f"$'\n' ;;
  esac
done <<< "$owned"
changed="$(printf '%s' "$changed" | sort)"
[ "$changed" != "$had" ] && count verify skipped not_mine
# outward.sh leaves one small stamp per shell call that names a file; a call can run for minutes, never an hour.
find "$sdir" -name 'pre-*' -mmin +60 -delete 2>/dev/null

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
# than this session's last source edit (an edit after it needs a new run) and younger than the minutes
# the session wrote on its first line: the model knows how big the diff is, so it sets the wait.
# Missing or unreadable: 30. Capped at 240 so a stale marker cannot hold the gate open for long.
running=".context/4-scratchpad/.evaluator-running"
# The model's marker is easy to forget on a re-run: 40 of 54 stale blocks on 2026-12-09/10 hit while
# the session's own evaluator was running. track.sh stamps this session's evaluator launches from the
# Agent tool call itself (BUG-verify-blocks-inflight-rerun). Either one holds the gate open. My launch
# waits the minutes I declared (keep_wait), whatever another session writes to the shared marker.
launched="$sdir/evaluator-launched"
in_flight=""; wait_min=30; via=launch
# $1 is the stamp, $2 the file with the declared minutes.
still_running() {
  local declared=""
  [ -f "$1" ] || return 1
  [ -f "$2" ] && declared="$(head -n1 "$2" 2>/dev/null | tr -cd '0-9' | cut -c1-4)"
  wait_min=30
  [ -n "$declared" ] && [ "$declared" -gt 0 ] && wait_min="$declared"
  [ "$wait_min" -gt 240 ] && wait_min=240
  mtime_to "$1"
  [ "$newest" -le "$MT" ] && [ -n "$(find "$1" -mmin -"$wait_min" 2>/dev/null)" ]
}
if [ -n "$changed" ]; then
  if [ -n "$TEJ_SESSION" ] && still_running "$launched" "$sdir/evaluator-wait"; then in_flight=1
  elif via=marker; still_running "$running" "$running"; then in_flight=1
  fi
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
    receipt_key_to "$nroot"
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
    stale=""
    if [ -n "$passed_at" ]; then
      mtime_to "$passed_at"
      stale="$(printf '%s' "$times" | awk -F'\t' -v at="$MT" '$1 > at + 0 { print $2 }' \
        | sort | head -3 | paste -sd, - | sed 's/,/, /g')"
    fi
    [ -n "$stale" ] && add "edited after the last evaluator PASS ($stale): re-run tej-core:evaluator until PASSED, then rewrite $receipt" evaluator_stale
    # The spec line is mine to answer for only while the shared file still holds my own PASS.
    spec="$(head -n1 "$receipt" | tr -d '\r')"
    if [ -z "$passed_at" ] || { [ "$passed_at" != "$receipt" ] && [ "$receipt" -nt "$passed_at" ]; }; then
      :
    elif [ -z "$spec" ]; then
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
while IFS= read -r s; do
  [ -n "$s" ] || continue
  if grep -qE '^status:[[:space:]]*(closing|done)' "$s" && grep -q -- '- \[ \]' "$s"; then
    add "$s: marked closing/done with unchecked acceptance criteria" spec_open_boxes
  fi
done <<< "$specs"

while IFS= read -r m; do
  [ -n "$m" ] && add "stray memory file created this session: $m (durable facts belong in .context/ or .claude/rules/)" stray_memory
done <<< "$mems"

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

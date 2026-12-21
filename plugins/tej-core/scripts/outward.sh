#!/usr/bin/env bash
# outward.sh pre|post|fail, on Bash and PowerShell tool calls.
# pre:  an outward step (commit, push, tag, PR, release, publish, or a deploy command the repo
#       lists in .context/tej-core.json "outward_commands") asks the user before it runs. This is
#       the "never commit, push, deploy or publish without the user asking" rule held by the
#       environment instead of by prose, the way Freehand leaves boundaries to permissions
#       rather than prompt rules. For outward steps it asks and never denies, so a user who asked
#       just confirms.
#       The one deny is the read guard below: a command that only reads or searches code.
# post: the same command ran, so the ask was approved. asked minus ran is the denials.
# all:  when the command text holds a source, spec, script or receipt name, pre stamps the time and
#       post or fail (it exited non-zero) records in state/<session>/touched the files that changed
#       since and that the command names, itself or in a scratch script it ran (claim.awk). It is how
#       verify.sh tells this session's shell edits from everyone else's
#       (BUG-verify-blames-shell-edits). Paths only, never the command.
# A repo's list can only add commands to the built-in ones, never remove them.
# Matching reads the command the agent wrote (a shell command, not user speech); a command that
# only mentions `git push` inside a string also asks, which costs one click.
# Runs on every shell call, so everything happens in one awk process: on Windows each extra
# process costs 50 to 100 ms, and a first version with ~25 of them took 1.5 s per call. A command
# that names a file adds one `git status` and one `find` afterwards, and one awk when a file did change.
mode="$1"
here="${0%/*}"   # no subshell: this runs on every tool call
. "$here/config.sh"
# The repo root, as verify.sh finds it (the session may be open in a subfolder), builtins only.
# Forward slashes: `awk -v` reads `\` as an escape, so a `C:\repo` config never opened.
proj="${CLAUDE_PROJECT_DIR:-$PWD}"; proj="${proj//\\//}"; root="$proj"
while [ -n "$root" ] && [ ! -e "$root/.git" ]; do
  case "$root" in */*) root="${root%/*}" ;; *) root="" ;; esac
done
[ -n "$root" ] || root="$proj"
conf="$root/.context/tej-core.json"
[ -f "$conf" ] || conf=/dev/null

# The files this command wrote go to `touched` as `<epoch>\t<path>\tshell\t<started>`, started being the
# pre stamp: with duration_ms instead, a wait for approval or a slow hook hid another session's Edit.
# Changed means an mtime not older than the stamp, or a newer ctime (`mv` and `cp -p` keep the old
# mtime). Not older, because the clock behind file times ticks every few ms: 145 of 400 writes right
# after the stamp carried its exact time. bash 3.2 compares whole seconds, so there only ctime counts.
claim_files() {
  cd -P "$root" || return
  local top="$PWD" list="" l p slug mine began bad="" all=()
  read -r began < "$dir/pre-$call"
  l="$(GIT_OPTIONAL_LOCKS=0 git -c core.quotepath=false status --porcelain --untracked-files=all --no-renames)" \
    || { count shell_edit failed git; return; }
  slug="${proj//[^A-Za-z0-9]/-}"
  while IFS= read -r p; do
    [ -n "$p" ] && [ -f "$p" ] || continue
    case "$p" in /*|[A-Za-z]:*) ;; *) p="$top/$p" ;; esac
    if [ "${BASH_VERSINFO[0]}" -ge 4 ] && ! [ "$dir/pre-$call" -nt "$p" ]; then list="$list$p"$'\n'
    else all+=("$p"); fi
  done <<< "$(while IFS= read -r p; do p="${p:3}"; p="${p#\"}"; printf '%s\n' "${p%\"}"; done <<< "$l"
    printf '%s\n' .context/2-specs/*.md .context/4-scratchpad/.evaluator-passed \
      .context/4-scratchpad/.evaluator-running "$HOME/.claude/projects/$slug/memory"/*.md)"
  for (( p = 0; p < ${#all[@]}; p += 200 )); do   # in batches: Windows limits a command line
    list="$list$(find "${all[@]:p:200}" -maxdepth 0 -cnewer "$dir/pre-$call")"$'\n' || bad=1
  done
  list="$(printf '%s' "$list" | grep .)"$'\n'
  if [ "$list" = $'\n' ]; then [ -n "$bad" ] && count shell_edit failed find; return; fi
  mine=/dev/null; [ -f "$dir/touched" ] && mine="$dir/touched"
  now_to
  l="$(printf '%s--\n%s\n' "$list" "$input" | awk -v root="$top" -v alias="$root" -f "$here/claim.awk" kind=wrote "$mine" kind=in -)"
  case "$l" in *done) ;; *) count shell_edit failed claim; return ;; esac
  while IFS= read -r p; do
    [ "$p" = "done" ] && continue
    norm_path_to "$p"
    printf '%s\t%s\tshell\t%s\n' "$NOW" "$NP" "${began:-$NOW}" >> "$dir/touched"
    printf '%s\n' "$NP" >> "$dir/edited"
    # A PASS written through the shell is this session's PASS, as one written with Write (track.sh).
    case "$NP" in */.context/4-scratchpad/.evaluator-passed)
      receipt_key_to "${NP%/.context/4-scratchpad/.evaluator-passed}"; : > "$dir/$RK" ;;
    */.context/4-scratchpad/.evaluator-running) keep_wait "$p" "$dir" ;; esac
  done <<< "$l"
}

# Read guard: a shell command that only reads or searches code (every segment starts with a read
# word or a neutral one, nothing is written) is denied with a pointer to Read, Grep and Glob.
# Those floods were 86% of all code reads in 18 sessions before 0.12 and 98% in the session that
# prompted this (BUG-shell-read-flood.md); Claude Code's auto mode invites them, so a rule alone
# loses. Still run: builds, tests, git; edits in place (`sed -i` anywhere in the segment, `awk -i`);
# `find` with -delete/-exec/-ok/-fprint; any pipeline that aggregates (sort, uniq, wc), which
# Read and Grep cannot do, such as the counters command in config.sh; anything redirected to a
# file; `type` and `dir` outside PowerShell; Get-ChildItem on a provider path (Env:, HKLM:).
out="$(awk -v conf="$conf" -v mode="$mode" '
  # Could this command write a file verify.sh judges? raw is the JSON text of the command.
  function names_file(raw,   line, ext, got) {
    ext = "py|rs|ts|tsx|js|jsx|go|java|kt|swift|dart|rb|cs"
    while ((getline line < conf) > 0) {
      got = 1
      if (match(line, /"source_extensions"[ \t]*:[ \t]*"[^"]+"/)) {
        ext = substr(line, RSTART, RLENGTH); sub(/^"source_extensions"[ \t]*:[ \t]*"/, "", ext); sub(/"$/, "", ext)
      }
    }
    close(conf)
    return got && tolower(raw) ~ ("[.]((" ext "|md|py|js|mjs|cjs|ts|mts|sh|ps1|rb|pl|patch|diff)([^[:alnum:]_]|$)|evaluator-(passed|running))")
  }
  function field(k,   v) {
    if (!match(buf, "\"" k "\"[ \t]*:[ \t]*\"?[A-Za-z0-9_-]+")) return ""
    v = substr(buf, RSTART, RLENGTH); sub(/^.*[":  \t]/, "", v)
    return v
  }
  function read_only(cmd, ps,   t, n, seg, parts, i, sg, w, first) {
    t = cmd
    gsub(/"([^"\\]|\\.)*"/, "Q", t); gsub(/\047[^\047]*\047/, "Q", t)
    gsub(/[0-9]?>&[0-9]/, "", t); gsub(/[0-9]?>[[:space:]]*\/dev\/null/, "", t)
    if (t ~ />/) return ""
    n = split(t, seg, /(\|\||&&|[;|\n])/)
    first = ""
    for (i = 1; i <= n; i++) {
      sg = seg[i]; sub(/^[[:space:](]+/, "", sg)
      if (sg == "") continue
      split(sg, parts, /[[:space:]]+/); w = tolower(parts[1])
      if (w == "sed" && sg ~ /[[:space:]](-[[:alpha:]]*i[^[:space:]]*|--in-place(=[^[:space:]]*)?)([[:space:]]|$)/) return ""
      if (w == "awk" && sg ~ /[[:space:]]-i[[:space:]]/) return ""
      if (w == "find" && sg ~ /[[:space:]]-(delete|exec|execdir|ok|okdir|fprint[[:alnum:]]*)([[:space:]]|$)/) return ""
      if ((w == "get-childitem" || w == "gci") && sg ~ /[[:space:]][[:alpha:]][[:alpha:]]+:/) return ""
      if (w ~ /^(sort|uniq|wc)$/) return ""
      if (w ~ /^(cat|head|tail|sed|grep|egrep|fgrep|rg|awk|find|ls|nl|tree|less|more|get-content|gc|select-string|sls|get-childitem|gci)$/ || (ps && w ~ /^(type|dir)$/)) {
        if (first == "") first = w
        continue
      }
      if (w ~ /^(cd|echo|printf|cut|tr|set-location|write-output)$/) continue
      return ""
    }
    return first
  }
  { buf = buf $0 "\n" }
  END {
    if (match(buf, /"session_id"[ \t]*:[ \t]*"[^"]*"/)) {
      s = substr(buf, RSTART, RLENGTH); sub(/^"session_id"[ \t]*:[ \t]*"/, "", s); sub(/"$/, "", s)
    }
    pm = "default"
    if (match(buf, /"permission_mode"[ \t]*:[ \t]*"[A-Za-z]*"/)) {
      pm = substr(buf, RSTART, RLENGTH); sub(/^"permission_mode"[ \t]*:[ \t]*"/, "", pm); sub(/"$/, "", pm)
    }
    if (!match(buf, /"command"[ \t]*:[ \t]*"([^"\\]|\\.)*"/)) exit
    cmd = substr(buf, RSTART, RLENGTH); sub(/^"command"[ \t]*:[ \t]*"/, "", cmd); sub(/"$/, "", cmd)
    raw = cmd
    gsub(/\\"/, "\"", cmd); gsub(/\\\\/, "\\", cmd); gsub(/\\n/, "\n", cmd)
    r = read_only(cmd, buf ~ /"tool_name"[ \t]*:[ \t]*"PowerShell"/)
    if (r != "") { print "shell_read|" pm "|" r "|" s; exit }
    # claim_files needs the whole input again: hand it over after a \002, no second reader of stdin.
    if (names_file(raw)) {
      print "file\t" s "\t" field("tool_use_id")
      if (mode != "pre") tail = "\002" buf
    }
    b = "(^|[^[:alnum:]_./-])"; e = "([^[:alnum:]_-]|$)"
    g = "git([[:space:]]+-[cC][[:space:]]+[^[:space:]]+)*[[:space:]]+"
    k = ""
    if (cmd ~ (b g "commit" e)) k = "commit"
    else if (cmd ~ (b g "push" e)) k = "push"
    else if (cmd ~ (b g "tag[[:space:]]+(-[asfdm]|[^-[:space:]])")) k = "tag"
    else if (cmd ~ (b "gh[[:space:]]+pr[[:space:]]+(create|merge|ready|close|reopen)" e)) k = "pull_request"
    else if (cmd ~ (b "gh[[:space:]]+release[[:space:]]+(create|upload|delete|edit)" e)) k = "release"
    else if (cmd ~ (b "(npm|pnpm|yarn|cargo)[[:space:]]+publish" e)) k = "publish"
    else {
      while ((getline line < conf) > 0) {
        if (line !~ /"outward_commands"[ \t]*:/) continue
        sub(/^[^\[]*\[/, "", line); sub(/\][^\]]*$/, "", line)
        n = split(line, parts, /"[ \t]*,[ \t]*"/)
        for (i = 1; i <= n; i++) {
          p = parts[i]; gsub(/^[ \t]*"|"[ \t]*$/, "", p); gsub(/\\\\/, "\\", p)
          if (p != "" && cmd ~ p) { k = "repo_command"; break }
        }
        break
      }
    }
    if (k != "") print k "|" pm "||" s
    if (tail != "") printf "%s", tail
  }')"
input="${out#*$'\002'}"; out="${out%%$'\002'*}"; out="${out%$'\n'}"
result="$out"
case "$out" in
  file$'\t'*)
    line="${out%%$'\n'*}"; result=""; [ "$line" = "$out" ] || result="${out#*$'\n'}"
    IFS=$'\t' read -r _ TEJ_SESSION call <<< "$line"
    dir="$(sess_dir)"
    if [ -z "$TEJ_SESSION" ] || [ -z "$call" ]; then
      count shell_edit untracked no_id
    elif [ "$mode" = "pre" ]; then
      now_to; { [ -d "$dir" ] || mkdir -p "$dir" 2>/dev/null; } && echo "$NOW" > "$dir/pre-$call" 2>/dev/null
    elif [ ! -f "$dir/pre-$call" ]; then
      count shell_edit untracked no_stamp
    else
      ( claim_files ) 2>/dev/null
    fi ;;
esac
[ "$mode" = "fail" ] && exit 0
[ -n "$result" ] || exit 0
kind="${result%%|*}"
rest="${result#*|}"
perm="${rest%%|*}"
rest="${rest#*|}"
word="${rest%%|*}"
TEJ_SESSION="${rest#*|}"

if [ "$kind" = "shell_read" ]; then
  [ "$mode" = "post" ] && exit 0
  count shell_read denied "$word"
  reason="tej-core: read and search code with the Read, Grep and Glob tools, not the shell ($word). Shell reads flood the user's screen. The shell is for builds, tests, git and running things; send long output to a log file with > and read back only the lines you need. To check a build output exists use Glob; for its size or date, stat runs."
  printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"%s"}}\n' "$reason"
  exit 0
fi

if [ "$mode" = "post" ]; then
  count outward ran "$kind"
  exit 0
fi
# Ask only in the modes where the user still answers prompts. A hook "ask" overrides the mode, so
# in auto it prompted on every commit and push even after the user asked for one, while auto's own
# classifier already blocks an outward step the user did not ask for. bypassPermissions is the
# user saying "never prompt me", and dontAsk turns every prompt into a refusal (Claude Code hooks
# reference), so an ask there would block every commit outright. In those three the step runs and
# is only counted. A mode name this list does not know still asks: the safe side.
case "$perm" in
  auto|bypassPermissions|dontAsk)
    count outward unasked "$kind"
    exit 0 ;;
esac
count outward asked "$kind"
reason="tej-core: this is an outward step ($kind). It runs only when the user asked for it in the current message; approve to run it."
printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"%s"}}\n' "$reason"
exit 0

#!/usr/bin/env bash
# outward.sh pre|post, on Bash and PowerShell tool calls.
# pre:  an outward step (commit, push, tag, PR, release, publish, or a deploy command the repo
#       lists in .context/tej-core.json "outward_commands") asks the user before it runs. This is
#       the "never commit, push, deploy or publish without the user asking" rule held by the
#       environment instead of by prose, the way Freehand leaves boundaries to permissions
#       rather than prompt rules. For outward steps it asks and never denies, so a user who asked
#       just confirms.
#       The one deny is the read guard below: a command that only reads or searches code.
# post: the same command ran, so the ask was approved. asked minus ran is the denials.
# A repo's list can only add commands to the built-in ones, never remove them.
# Matching reads the command the agent wrote (a shell command, not user speech); a command that
# only mentions `git push` inside a string also asks, which costs one click.
# Runs on every shell call, so everything happens in one awk process: on Windows each extra
# process costs 50 to 100 ms, and a first version with ~25 of them took 1.5 s per call.
mode="$1"
here="${0%/*}"   # no subshell: this runs on every tool call
. "$here/config.sh"
conf="${CLAUDE_PROJECT_DIR:-.}/.context/tej-core.json"
[ -f "$conf" ] || conf=/dev/null

# Read guard: a shell command that only reads or searches code (every segment starts with a read
# word or a neutral one, nothing is written) is denied with a pointer to Read, Grep and Glob.
# Those floods were 86% of all code reads in 18 sessions before 0.12 and 98% in the session that
# prompted this (BUG-shell-read-flood.md); Claude Code's auto mode invites them, so a rule alone
# loses. Still run: builds, tests, git; edits in place (`sed -i` anywhere in the segment, `awk -i`);
# `find` with -delete/-exec/-ok/-fprint; any pipeline that aggregates (sort, uniq, wc), which
# Read and Grep cannot do, such as the counters command in config.sh; anything redirected to a
# file; `type` and `dir` outside PowerShell; Get-ChildItem on a provider path (Env:, HKLM:).
result="$(awk -v conf="$conf" '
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
    gsub(/\\"/, "\"", cmd); gsub(/\\\\/, "\\", cmd); gsub(/\\n/, "\n", cmd)
    r = read_only(cmd, buf ~ /"tool_name"[ \t]*:[ \t]*"PowerShell"/)
    if (r != "") { print "shell_read|" pm "|" r "|" s; exit }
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
  }')"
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

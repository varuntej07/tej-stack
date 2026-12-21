# Which of the files that changed during a shell command did that command write?
# stdin: one changed file per line (absolute), a line "--", then the hook's JSON input.
# -v root: the repo as the hooks record it; -v alias: as the session opened it (a link, or another
# spelling of the same folder). Absolute, forward slashes. kind=wrote FILE: this session's `touched` log.
# Prints each file the command names, or that a scratch script it ran names. Called by outward.sh.
function norm(p) {
  p = tolower(p); gsub(/\\/, "/", p); gsub(/\/\/+/, "/", p)
  if (p ~ /^\/[a-z]\//) p = substr(p, 2, 1) ":" substr(p, 3)
  while (sub(/\/[^\/]+\/[.][.]\//, "/", p)) {}
  return p
}
# Does lowercase text t name the file at normalized path p? The file name must stand alone, and the
# folders written in front of it must agree with p, up to the repo folder or the first part that is not a plain name
# (a variable, `$(...)`, `~`, `..`), so `$D/a.ts` counts and `other/a.ts` does not.
function names(t, p,   part, n, b, off, at, i, pos, c, ch, diff) {
  n = split(p, part, "/"); b = part[n]; off = 0
  while ((at = index(substr(t, off + 1), b)) > 0) {
    at += off; off = at
    if (at > 1 && substr(t, at - 1, 1) ~ /[a-z0-9_.-]/) continue
    if (substr(t, at + length(b), 2) ~ /^[.-]?[a-z0-9_]/) continue
    pos = at - 1
    diff = t ~ /(^|\n)(---|[+][+][+]) [ab]\//
    for (i = n - 1; i >= depth && substr(t, pos, 1) == "/"; i--) {
      while (pos > 0 && substr(t, pos, 1) == "/") pos--
      c = ""
      while (pos > 0 && (ch = substr(t, pos, 1)) !~ /[\/[:space:]"\047`;|&<>,=]/) { c = ch c; pos-- }
      if (c == part[i] || (i == depth && c == aliasname)) continue
      if (diff && i == depth && (c == "a" || c == "b")) return 1   # `+++ b/src/a.ts` in a patch
      if (c == "" || ends(c, part[i]) || (ch == " " && ends(part[i], c))) return 1
      if (c ~ /^[.][.]?$/ || (c ~ /[$~*{})]/ && c !~ /^[(].*[)]$/)) return 1
      i = -1
    }
    if (i >= 0) return 1
  }
  return 0
}
function ends(s, e) { return length(s) > length(e) && substr(s, length(s) - length(e) + 1) == e }
# A script (or a patch file) counts only outside the repo's own code: a test that mentions a file is not an edit.
function scratch(s) { return outside(s, root) && outside(s, alias) }
function outside(s, r) { return index(s, r "/") != 1 || index(s, r "/.context/4-scratchpad/") == 1 }
function look_in(s,   line, k, q) {
  q = norm(s)
  if ((q in looked) || !scratch(q)) return
  looked[q] = 1; k = 0
  while (k++ < 20000 && (getline line < s) > 0) {
    line = tolower(line); gsub(/\\/, "/", line)
    for (i = 1; i <= nf; i++) if (!hit[i] && names(line, full[i])) hit[i] = 1
  }
  close(s)
}
BEGIN {
  root = norm(root); alias = norm(alias); depth = split(root, part, "/")
  aliasname = alias; sub(/^.*\//, "", aliasname); script = "[.](py|js|mjs|cjs|ts|mts|sh|ps1|rb|pl|patch|diff)$"
}
kind == "wrote" {
  w = $0; sub(/^[^\t]*\t/, "", w); sub(/\t.*$/, "", w)
  if (w ~ script) wrote[w] = 1
  next
}
!json && $0 == "--" { json = 1; next }
!json { file[++nf] = $0; full[nf] = norm($0); next }
{ buf = buf $0 "\n" }
END {
  if (!match(buf, /"command"[ \t]*:[ \t]*"([^"\\]|\\.)*"/)) exit
  cmd = substr(buf, RSTART, RLENGTH); sub(/^"command"[ \t]*:[ \t]*"/, "", cmd); sub(/"$/, "", cmd)
  # JSON escapes. A doubled backslash is a Windows separator, or a shell escape in front of `$`,
  # a space or a bracket.
  gsub(/\\\\/, "\001", cmd); gsub(/\\[ntr]/, "\n", cmd); gsub(/\\"/, "\"", cmd)
  gsub(/\001[$]/, "$", cmd); gsub(/\001 /, " ", cmd); gsub(/\001"/, "\"", cmd)
  gsub(/\001[(]/, "(", cmd); gsub(/\001[)]/, ")", cmd); gsub(/\001[[]/, "[", cmd); gsub(/\001[]]/, "]", cmd)
  gsub(/\001/, "/", cmd)
  low = tolower(cmd)
  for (i = 1; i <= nf; i++) if (names(low, full[i])) hit[i] = 1
  # Scripts: by the path as written, from each folder the command changed to, from the hook's cwd,
  # and any script this session wrote with Edit/Write that the command names.
  nd = 0; rest = cmd
  while (match(rest, /(cd|pushd|Set-Location)[ \t]+("[^"]*"|\047[^\047]*\047|[^[:space:];&|]+)/)) {
    d = substr(rest, RSTART, RLENGTH); rest = substr(rest, RSTART + RLENGTH)
    sub(/^[^ \t]+[ \t]+/, "", d); gsub(/["\047]/, "", d); dirs[++nd] = d
  }
  if (match(buf, /"cwd"[ \t]*:[ \t]*"([^"\\]|\\.)*"/)) {
    d = substr(buf, RSTART, RLENGTH); sub(/^"cwd"[ \t]*:[ \t]*"/, "", d); sub(/"$/, "", d); gsub(/\\\\/, "/", d); dirs[++nd] = d
  }
  nt = split(cmd, tok, /[[:space:]"\047`;|&<>,=()]+/)
  for (j = 1; j <= nt; j++) {
    s = tok[j]
    if (tolower(s) !~ script || (s in tried)) continue
    tried[s] = 1
    sub(/^~\//, ENVIRON["HOME"] "/", s)
    if (s ~ /^([A-Za-z]:)?\//) look_in(s)
    else if (s !~ /[$]/) for (d = 1; d <= nd; d++) look_in(dirs[d] "/" s)
  }
  for (s in wrote) if (names(low, s)) look_in(s)
  for (i = 1; i <= nf; i++) if (hit[i]) print file[i]
  print "done"
}

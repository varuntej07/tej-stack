---
spec: SPEC-update-prompt
status: in_progress
owner_repos: [tej-stack]
arch_docs: [ARCH-tej-core-hooks.md, ARCH-skills-pack.md, ARCH-packaging.md]
profile: FastFail
created: 2026-12-09
---

# SPEC: the harness tells you when a newer release is out, and updates itself on your yes

## 0. The story and the class it belongs to
You never know a new tej-stack release exists. On 2026-12-09 this machine ran tej-core 0.14.0
while 0.14.1 (the cross-session Stop fix) was built, and tej-stack 0.13.0 while 0.14.0 was out;
both surfaced only because the update commands were typed by hand. Claude Code keeps third-party
marketplaces on auto-update OFF by default ("Background auto-update is off for your marketplace by
default, and `marketplace.json` has no field to turn it on", code.claude.com/docs/en/plugins/host-marketplace.md),
so every other user is in the same spot. Today the only check is `plugins/tej-stack/bin/check-update.sh`,
run by tej-stack skill preambles only, naming tej-stack only; tej-core, whose hooks run in every
session, never checks. What I want to do is move the check into tej-core's SessionStart hook, let
the session ask once with gstack's four choices, and on "yes" let Claude run the update itself;
"always" hands off to Claude Code's own marketplace auto-update so we build no updater. Survey
(2026-12-09): gstack and BMAD ask in-session; oh-my-claudecode and claude-flow print a notice;
superpowers and wshobson rely on the host; every checker caches 24 h with a 2-5 s timeout off the
startup path.

| Shape | Example | Wanted | Fires? |
|---|---|---|---|
| Newer release, mode ask, not snoozed, not offered in the last 12 h | remote 0.15.0, installed 0.14.1 | first reply asks once (Yes / Always / Not now / Never) | yes |
| User picks Yes | | `update.sh yes`: marketplace update, then `claude plugin update` per installed tej-stack plugin, then "run /reload-plugins" | yes |
| User picks Always | | Yes's update, plus `autoUpdate: true` on the tej-stack marketplace, mode=always | yes |
| User picks Not now | | snooze this version 24 h, then 48 h, then 7 d | yes |
| User picks Never | | mode=never; no check, no fetch, no offer; `update.sh on` re-enables | yes |
| Next session after an update | installed rose to 0.15.0 | one "what's new" summary from CHANGELOG, counted `update applied` | yes |
| Up to date | remote == installed | nothing printed | MUST NOT |
| Local ahead of remote (dev, stale CDN) | installed 0.15.0, remote 0.14.1 | nothing printed | MUST NOT |
| Check failed (offline, HTML error page, no curl) | | nothing printed, counted `update check_failed <reason>`; cache never says "up to date" | MUST NOT offer |
| Seven sessions start right after a release | | one fetch (lock), one offer across all sessions per 12 h | MUST NOT ask 7 times |
| Snoozed version, then a newer one ships | snoozed 0.15.0, remote 0.15.1 | snooze resets, asks | yes |
| Mode always, Claude Code auto-update has not landed yet | remote newer < 3 days | nothing printed | MUST NOT |
| Mode always, still behind after 3 days | toggle lost or managed settings forbid | ask once more, saying auto-update did not land | yes |
| Subagent / resume / compact SessionStart | `source: compact` | no new offer (offer only on startup) | MUST NOT |
| Never-initialized repo | orient's early exit | the check still runs (it is per machine, not per repo) | yes |

## 1. ASCII block diagram
```
SessionStart ─► orient.sh
                 *├─ read ~/.tej-stack/last-update-check (builtin read, 0 processes)
                 *├─ cache stale (24 h ok / 1 h failed)? ─► mkdir check.lock ─► update.sh check &  (detached, fds closed)
                 *│                                                              └─ curl --max-time 3 raw VERSION ─► cache
                 *├─ just-upgraded-from present? ─► "what's new" line + count applied
                 *└─ remote > installed, mode/snooze/offered allow, source=startup?
                         └─► "tej-core update: ... ask once with AskUserQuestion, then run
                              bash <abs>/update.sh <yes|always|later|never>"
model ─AskUserQuestion─► user ─► Bash: *update.sh <choice>
                                   ├─ yes/always: claude plugin marketplace update tej-stack
                                   │              claude plugin update <p>@tej-stack   (each installed)
                                   │              write just-upgraded-from; print "/reload-plugins"
                                   ├─ always:     known_marketplaces.json tej-stack.autoUpdate=true (*see open item)
                                   ├─ later:      update-snoozed <ver> <level> <epoch>
                                   └─ never:      update-mode never
tej-stack skill preamble ─► check-update.sh  *(same cache file; respects never/snooze)
```

## 2. End-to-end data flow
1. `plugins/tej-core/scripts/orient.sh`, new block before `cfg_find` (so it runs in every repo):
   `read` the cache line `<epoch> <version>|failed:<reason>` from `~/.tej-stack/last-update-check`
   (the file `check-update.sh:12-13` already writes; same format).
2. Stale cache and no `update-mode never`: `mkdir ~/.tej-stack/check.lock` (atomic; a lock older
   than 60 s is removed first), then `bash update.sh check </dev/null >/dev/null 2>&1 &` and
   `disown`. orient does not wait. `update.sh check` fetches with `curl -fsS --max-time 3`, validates
   `^[0-9]+\.[0-9]+\.[0-9]+$`, writes `<epoch> <version>` or `<epoch> failed:<reason>`, removes
   the lock, counts `update check_failed <offline|bad_body|no_curl>` on failure.
3. Installed versions: tej-core's own `$here/../.claude-plugin/plugin.json`; the other tej-stack
   plugins from `~/.claude/plugins/installed_plugins.json` entries `*@tej-stack` (one grep, only
   when the cached remote is newer than tej-core's own version).
4. Offer gate (all builtins): remote strictly newer by numeric compare; `source` is `startup`;
   `update-mode` not `never`; not `always` unless behind for over 3 days; `update-snoozed` not
   covering this version; `update-offered` not this version within 12 h. Then write
   `update-offered <ver> <epoch>`, count `update offered <from>-><to>`, print the instruction
   (exact wording in section 7).
5. `plugins/tej-core/scripts/update.sh <choice>` (new; Resilient, run by the model on the user's
   answer) counts `update chosen <choice>` and acts per the diagram. Each `claude plugin` call's
   result is reported per plugin; a failure counts `update failed <no_cli|marketplace|plugin>`
   and prints the PowerShell commands for the user to run.
6. Next startup: `just-upgraded-from` present and the installed version is higher: print one line
   telling the model to summarize `~/.claude/plugins/marketplaces/tej-stack/CHANGELOG.md` entries
   above the old version in 3-5 bullets, count `update applied <version>`, delete the marker.
7. `plugins/tej-stack/bin/check-update.sh`: print `CHECK_SKIPPED disabled` when `update-mode` is
   `never`, and `CHECK_SKIPPED snoozed` while snoozed; its preamble line changes to the CLI form
   `claude plugin marketplace update tej-stack; claude plugin update tej-stack@tej-stack`.

## 3. Latency and storage budget
| Stage | Budget ms | Measured or "unmeasured" | Reads | Writes | Cache |
|---|---|---|---|---|---|
| orient update block, cache fresh | under 20 | 284 ms orient avg vs 271 ms with checks off: about 13 ms (`runs/orient-timing.log`) | 1 small file (builtin) | none | 24 h |
| orient update block, cache stale | under 100 (one detached bash spawn) | 291 ms avg, about 20 ms; with a 3 s hanging fetch orient still returned in 333 ms (`runs/update-prompt.log` case 15) | 1 file | lock file | |
| background check | 3000 cap | capped by curl --max-time 3 | raw VERSION over HTTPS | cache line, counter | |
| offer path (rare) | under 100 | 278 ms avg, about 7 ms | installed_plugins.json (builtin read loop) | offered file, counter | 12 h |
| `update.sh yes` | user-visible, tens of seconds (git clone of the marketplace) | today's run: about 20 s | | plugin cache via Claude Code | |
User-perceived SessionStart before vs after: unchanged on 23 of 24 hours; at most one extra
process spawn (no wait) once a day. Measured target: orient wall time with a blackholed URL stays
within 100 ms of the fresh-cache run.

## 4. Resilience matrix
| Call | Profile | Timeout | Retries | Fallback chain | Cancellation | Failure copy |
|---|---|---|---|---|---|---|
| version fetch (background) | FastFail | curl 3 s; lock stale after 60 s | 0 (next try after 1 h) | cache `failed:<reason>`, no offer | process ends with curl | counted only; silent by design |
| orient block | FastFail | inside orient's 10 s | 0 | any error skips the block, exit 0 | | none shown |
| `update.sh` CLI calls | Resilient | 120 s each (marketplace clone measured ~20 s) | 0 | per-plugin result; on failure the PowerShell commands to run by hand | user can interrupt | "marketplace update failed: <stderr first line>; run: ..." |
| autoUpdate write | Resilient | | 0 | tell the user the `/plugin` > Marketplaces > tej-stack > auto-update path | | "could not turn on auto-update: <why>" |

## 5. Non-obvious edge cases
1. **A detached child that keeps the hook's stdout open makes Claude Code wait for it**, and a
   SessionStart past 10 s loses all of orient's output, rules included (the 31 s incident,
   `orient.sh:7-10`). The child gets `</dev/null >/dev/null 2>&1` and `disown`; verified by timing
   orient against a URL that hangs (curl capped at 3 s) and checking orient returns at once.
2. **Six or seven sessions start together right after a release.** Without the lock each spawns a
   curl; without `update-offered` each asks. `mkdir` is atomic on NTFS and POSIX, so one fetch; the
   first session to see the newer cache writes `update-offered` and the rest stay quiet for 12 h.
   The offer still lands in a session the user is looking at because the next startup re-offers
   after 12 h if nothing was chosen.
3. **Always chosen, but Claude Code's auto-update runs only after the first message plus up to
   10 minutes** (code.claude.com/docs/en/plugins/loading.md), so the next startup still sees the
   old version. mode=always suppresses the offer for 3 days; past that, the toggle evidently did not
   take (managed settings can refuse it), and a silent forever-stale install is the "empty looks
   healthy" failure, so it asks once more and says why.

## 6. Cross-repo impact
- Contracts touched: the `TEJ_STACK:` line (`check-update.sh:4-7`) gains no new value
  (`CHECK_SKIPPED <reason>` already exists); `~/.tej-stack/last-update-check` keeps its format and
  gains a `failed:<reason>` value that `check-update.sh` must treat as stale (0.15.0 refetches it;
  an older 0.14.x `check-update.sh` prints `CHECK_SKIPPED offline` inside the 24 h window and does
  not fetch, which is safe: no false "up to date").
- Deploy order: one release (0.15.0) of all plugins.
- Older installs: a 0.14.x tej-core never offers; the first offer appears once 0.15.0 is installed
  by hand, which is the last manual update.

## 7. UI
No app UI. The model's question, worded by orient:
`tej-core <installed> is installed; <remote> is out (<plugins behind>). In your first reply, before
the user's task, ask once with AskUserQuestion: "tej-stack <remote> is available (you have
<installed>). Update now?" Options: "Yes, update now" / "Always keep me up to date" / "Not now" /
"Never ask again". Then run: bash "<abs>/update.sh" yes|always|later|never, report its output in
one or two lines, and continue with the user's task.`

## 8. Verification plan
- `bash -n` on orient.sh, update.sh, check-update.sh; `python scripts/validate.py`.
- Smoke runs to `.context/4-scratchpad/runs/update-prompt.log` with `HOME` pointed at a scratch
  folder and the URL overridable by env (`TEJ_UPDATE_URL`, test only): every taxonomy row, the
  hanging-URL timing, two concurrent orient runs (one fetch, one offer), each `update.sh` choice
  with a fake `claude` on PATH, and `update.sh yes` with no `claude` on PATH.
- Real surface (user): one real `update.sh yes` from a session on this machine after 0.15.0 ships
  as 0.15.1, and the "always" toggle observed in `/plugin` > Marketplaces.
- Test policy normal; no new test files (the repo's suite is validate.py plus smoke runs).

## 9. Kill metric and counters
- Counters (`~/.claude/tej-core/counters.tsv`, kind `update`): `offered`, `chosen yes|always|later|never`,
  `applied <version>`, `failed no_cli|marketplace|plugin|autoupdate`, `check_failed offline|bad_body|no_curl`.
- Kill: by 2027-01-09, if under 30% of `offered` end in `chosen yes|always`, or the prompt is
  reported as noise, cut it to a one-line notice. Undo: delete the orient block and update.sh.

## 10. Open item (resolve at build start, before code depends on it)
- User-level auto-update is documented only through the `/plugin` toggle, which the docs say
  persists in `known_marketplaces.json` (loading.md precedence: managed `extraKnownMarketplaces`,
  then `known_marketplaces.json`, then default). Before writing it from a script: toggle it once
  by hand in `/plugin`, diff `~/.claude/plugins/known_marketplaces.json`, and write exactly that
  key. If the toggle stores it elsewhere or the write does not survive a restart, "Always" falls
  back to telling the user the `/plugin` path (section 4).
- Resolved 2026-12-09: shipped the fallback. Waiting on the hand toggle left every turn of this
  build blocked by the Stop gate, so 0.15.0 "Always" sets mode=always (offer quiet for 3 days,
  skills quiet) and points to `/plugin` > Marketplaces > tej-stack; counted `update failed
  autoupdate`. Writing the flag from the script is a follow-up once the toggle's diff of
  `known_marketplaces.json` is seen (pre-toggle copy saved in the session scratchpad).

## 11. Acceptance criteria
- [x] Offer, each of the four choices and the what's-new line observed in smoke runs (`runs/update-prompt.log`).
- [x] Every MUST NOT row shown unchanged in the smoke log (plus clear and empty input, case 5).
- [x] orient wall time with a hanging URL within 100 ms of the fresh-cache run; numbers in section 3.
- [x] Seven concurrent orient runs: one fetch (case 16), one offer (case 18).
- [x] Section 10 resolved and recorded (fallback shipped; flag write is a follow-up).
- [x] ARCH-tej-core-hooks.md, ARCH-skills-pack.md updated; CHANGELOG 0.15.0; VERSION and five manifests; validate.py green.
- [x] `tej-core:evaluator` PASSED (2026-12-09, round 2).
- [ ] Observed on the real surface: one real update from the prompt (user).

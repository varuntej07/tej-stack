"""PostToolUse: one meter line per model call, the way Freehand's harness reports after each turn.

It tells the model where it stands (calls, context size, tokens, estimated list-price cost,
elapsed minutes) and never what to do about it. It reads only the transcript bytes added since
its last run, keeping running totals in ~/.claude/tej-core/state/<session>/meter.json, so a call
costs about the same at turn 5 as at turn 500.

It also adds rules/coaching.md once, on the first call it sees a lower-tier model (see
coaching.sh), when orient.sh could not tell the model at session start.

Never fails a turn: any error prints nothing, exits 0 and is counted as `meter failed <reason>`.
Standard library only.
"""
import datetime
import glob
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
# HOME first: the bash hooks write under $HOME, and on Windows expanduser reads USERPROFILE.
HOME = os.path.join(os.environ.get("HOME") or os.path.expanduser("~"), ".claude", "tej-core")
USAGE_KEYS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")


def count(session, kind, outcome, detail=""):
    try:
        os.makedirs(HOME, exist_ok=True)
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(os.path.join(HOME, "counters.tsv"), "a", encoding="utf-8") as f:
            f.write(f"{stamp}\t{session or '-'}\t{kind}\t{outcome}\t{detail}\n")
    except OSError:
        pass


def load_prices():
    rows = []
    with open(os.path.join(HERE, "prices.tsv"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            cells = line.split()
            rows.append((cells[0], [float(x) for x in cells[1:6]]))
    return sorted(rows, key=lambda r: -len(r[0]))


def price_for(model, prices):
    for prefix, p in prices:
        if model and model.startswith(prefix):
            return p
    return None


def is_lower_tier(model):
    path = os.path.join(HOME, "coaching-models")
    if not os.path.isfile(path):
        path = os.path.join(HERE, "..", "rules", "coaching-models")
    try:
        with open(path, encoding="utf-8") as f:
            pats = [ln.split("#", 1)[0].strip().lower() for ln in f]
    except OSError:
        return False
    m = (model or "").lower()
    return any(p and p in m for p in pats)


def read_new(path, offsets):
    """Complete lines appended to *path* since the stored offset."""
    start = offsets.get(path, 0)
    try:
        size = os.path.getsize(path)
    except OSError:
        return []
    if size < start:  # rewritten file: start over
        start = 0
    with open(path, "rb") as f:
        f.seek(start)
        chunk = f.read()
    end = chunk.rfind(b"\n")
    if end < 0:
        return []
    offsets[path] = start + end + 1
    return chunk[: end + 1].decode("utf-8", "replace").splitlines()


def add_usage(lines, acc, prices, is_main):
    """Sum each API response once: Claude Code writes one line per content block, same id and usage."""
    for line in lines:
        if '"assistant"' not in line[:300] and '"type":"assistant"' not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") != "assistant":
            continue
        if is_main and acc.get("t0") is None and d.get("timestamp"):
            acc["t0"] = d["timestamp"]
        m = d.get("message") or {}
        mid, u = m.get("id"), m.get("usage") or {}
        if not mid or not u or mid in acc["recent_ids"]:
            continue
        acc["recent_ids"] = (acc["recent_ids"] + [mid])[-64:]
        model = m.get("model") or acc.get("model")
        for k in USAGE_KEYS:
            acc[k] = acc.get(k, 0) + (u.get(k) or 0)
        p = price_for(model, prices)
        if p is None:
            acc["cost_known"] = False
        else:
            cc = u.get("cache_creation") or {}
            w1h = cc.get("ephemeral_1h_input_tokens")
            w5m = cc.get("ephemeral_5m_input_tokens")
            if w1h is None and w5m is None:
                w5m, w1h = u.get("cache_creation_input_tokens") or 0, 0
            acc["cost"] = acc.get("cost", 0.0) + (
                (u.get("input_tokens") or 0) * p[0] + (w5m or 0) * p[1] + (w1h or 0) * p[2]
                + (u.get("cache_read_input_tokens") or 0) * p[3] + (u.get("output_tokens") or 0) * p[4]) / 1e6
        if is_main:
            acc["calls"] = acc.get("calls", 0) + 1
            acc["model"] = model
            acc["last_id"] = mid
            acc["context"] = sum(u.get(k) or 0 for k in USAGE_KEYS[:3])


def human(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else (f"{n / 1e3:.0f}K" if n >= 1e3 else str(n))


def main():
    raw = sys.stdin.read()
    hook = json.loads(raw) if raw.strip() else {}
    session = hook.get("session_id") or ""
    transcript = hook.get("transcript_path") or ""
    if hook.get("agent_id") or not session or not os.path.isfile(transcript):
        return  # subagents and sessions without a transcript get no meter
    state_dir = os.path.join(HOME, "state", session)
    os.makedirs(state_dir, exist_ok=True)
    state_path = os.path.join(state_dir, "meter.json")
    try:
        with open(state_path, encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = {"offsets": {}, "main": {"recent_ids": []}, "agents": {"recent_ids": []}}
    prices = load_prices()
    add_usage(read_new(transcript, st["offsets"]), st["main"], prices, True)
    sub_dir = os.path.join(os.path.splitext(transcript)[0], "subagents")
    for path in glob.glob(os.path.join(sub_dir, "*.jsonl")):
        add_usage(read_new(path, st["offsets"]), st["agents"], prices, False)

    main_acc, agents = st["main"], st["agents"]
    out = []
    if main_acc.get("last_id") and main_acc["last_id"] != st.get("emitted_id"):
        st["emitted_id"] = main_acc["last_id"]
        ctx = main_acc.get("context", 0)
        if st.get("last_ctx") and ctx < 0.7 * st["last_ctx"]:
            count(session, "meter", "context_drop")  # compaction, /clear or a checkpoint
        st["last_ctx"] = ctx
        cached = main_acc.get("cache_read_input_tokens", 0)
        total_in = cached + main_acc.get("input_tokens", 0) + main_acc.get("cache_creation_input_tokens", 0)
        known = main_acc.get("cost_known", True) and agents.get("cost_known", True)
        cost = main_acc.get("cost", 0.0) + agents.get("cost", 0.0)
        money = f"~${cost:,.2f} at list price" if known else "cost unknown for this model"
        if agents.get("cost"):
            money += f" (subagents ~${agents['cost']:,.2f})"
        minutes = ""
        try:
            t0 = datetime.datetime.fromisoformat(main_acc["t0"].replace("Z", "+00:00"))
            minutes = f" | {(time.time() - t0.timestamp()) / 60:.1f} min"
        except (KeyError, TypeError, ValueError):
            pass
        out.append(f"[tej-core meter] call {main_acc.get('calls', 0)} | context {ctx:,} tokens | in {human(total_in)} "
                   f"(cached {human(cached)}) out {human(main_acc.get('output_tokens', 0))} | {money}{minutes}")
        count(session, "meter", "shown")
    coached = os.path.join(state_dir, "coached")
    if main_acc.get("model") and not os.path.exists(coached) and is_lower_tier(main_acc["model"]):
        with open(os.path.join(HERE, "..", "rules", "coaching.md"), encoding="utf-8") as f:
            out.append(f.read())
        open(coached, "w").close()
        count(session, "coaching", "loaded", "lower_tier_midsession")
    with open(state_path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(st, f)
    os.replace(state_path + ".tmp", state_path)
    if out:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "\n\n".join(out)}}))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001 - a meter must never fail the turn; the cause is counted
        count("", "meter", "failed", type(exc).__name__)

#!/usr/bin/env python3
"""Validate an LLD graph JSON and render it into the node-canvas HTML page.

Usage:
  python3 build.py graph.json -o lld-auth.html                     # local file (full HTML document)
  python3 build.py graph.json -o lld-auth.html --target artifact   # fragment for an Artifact publish
  python3 build.py graph.json --check                           # validate only
  python3 build.py graph.json --check --root ../app --root ../api  # also prove every file:line and excerpt

Exit code 0 = built (warnings allowed), 1 = errors in the graph.
Standard library only.
"""
import argparse
import datetime as dt
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "template.html")

# Each kind draws as a shape (see references/schema.md): trigger/entry/route a start pill,
# decision a diamond, loop a ring, datastore a cylinder, queue a stack, file a page, model a
# circle, service a cloud, human a speech bubble, guard a shield, error an octagon, output a
# finish pill, everything else a rounded tile.
KINDS = {
    "trigger", "entry", "route", "function", "method", "class", "module", "component", "hook",
    "action", "step", "middleware", "config", "decision", "loop", "datastore", "cache", "data",
    "queue", "file", "model", "ai", "service", "external", "human", "guard", "error", "concept",
    "formula", "output", "test",
}
EDGE_KINDS = {"call", "data", "async", "return", "conditional", "loop"}
NO_LOCATION_KINDS = {
    "external", "service", "datastore", "cache", "queue", "model", "ai", "data", "concept", "step",
    "output", "decision", "human", "trigger",
}
MODES = {"code", "process", "concept", "hybrid"}


def validate(g):
    errors, warnings = [], []
    if not isinstance(g, dict):
        return ["Top level must be a JSON object."], []
    if not g.get("title"):
        errors.append("Missing 'title'.")
    mode = g.get("mode", "code")
    if mode not in MODES:
        warnings.append(f"Unknown mode '{mode}'. Use one of {sorted(MODES)}.")
    nodes = g.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        errors.append("'nodes' must be a non-empty list.")
        return errors, warnings
    ids = set()
    groups = {x.get("id") for x in g.get("groups", []) if isinstance(x, dict)}
    for i, n in enumerate(nodes):
        where = f"nodes[{i}]"
        if not isinstance(n, dict):
            errors.append(f"{where} must be an object.")
            continue
        nid = n.get("id")
        if not nid or not isinstance(nid, str):
            errors.append(f"{where} needs a string 'id'.")
            continue
        where = f"node '{nid}'"
        if nid in ids:
            errors.append(f"Duplicate node id '{nid}'.")
        ids.add(nid)
        if not n.get("title"):
            warnings.append(f"{where} has no 'title'; the id is shown instead.")
        if n.get("kind") and n["kind"] not in KINDS:
            warnings.append(f"{where} kind '{n['kind']}' is not standard; it renders in slate.")
        if n.get("group") and n["group"] not in groups:
            warnings.append(f"{where} group '{n['group']}' is not in 'groups'.")
        m = n.get("metadata") or {}
        if not isinstance(m, dict):
            errors.append(f"{where} 'metadata' must be an object.")
            continue
        if not m.get("summary"):
            warnings.append(f"{where} has no metadata.summary.")
        if not (n.get("plain") or m.get("plain")):
            warnings.append(f"{where} has no 'plain' line; the Play walk and the details view fall back to the summary.")
        loc = m.get("location")
        if mode == "code" and n.get("kind") not in NO_LOCATION_KINDS:
            if not (isinstance(loc, dict) and loc.get("file")):
                warnings.append(f"{where} is a code block without metadata.location.file.")
        if isinstance(loc, dict) and loc.get("line") is not None and not isinstance(loc.get("line"), int):
            errors.append(f"{where} location.line must be an integer.")
        for s in m.get("sources", []) or []:
            url = s.get("url") if isinstance(s, dict) else s
            if not (isinstance(url, str) and url.startswith(("http://", "https://"))):
                warnings.append(f"{where} has a source without an http(s) URL; it is hidden.")
        if m.get("runtime") and not m.get("runtime_source"):
            warnings.append(f"{where} has runtime values without 'runtime_source' (for example 'app.log 2026-10-10').")
    if not (g.get("plain") or g.get("summary")):
        warnings.append("No top-level 'plain' or 'summary'; the intro card has no story.")
    for i, s in enumerate(g.get("stickies", []) or []):
        if not (isinstance(s, dict) and s.get("text")):
            errors.append(f"stickies[{i}] needs a 'text'.")
        elif s.get("near") and s["near"] not in {n.get("id") for n in nodes if isinstance(n, dict)}:
            warnings.append(f"stickies[{i}] near '{s['near']}' is not a node id; it goes to the first lane.")
    if g.get("root") and g["root"] not in ids:
        errors.append(f"root '{g['root']}' is not a node id.")
    for i, e in enumerate(g.get("edges", []) or []):
        if not isinstance(e, dict):
            errors.append(f"edges[{i}] must be an object.")
            continue
        for end in ("from", "to"):
            if e.get(end) not in ids:
                errors.append(f"edges[{i}] '{end}' = '{e.get(end)}' is not a node id.")
        if e.get("kind") and e["kind"] not in EDGE_KINDS:
            warnings.append(f"edges[{i}] kind '{e['kind']}' is not standard ({sorted(EDGE_KINDS)}).")
    connected = {e.get("from") for e in g.get("edges", []) or []} | {e.get("to") for e in g.get("edges", []) or []}
    lonely = [i for i in ids if i not in connected]
    if len(ids) > 1 and lonely:
        warnings.append(f"Unconnected blocks: {', '.join(sorted(lonely)[:8])}.")
    if len(ids) > 40:
        warnings.append(f"{len(ids)} blocks is a lot for one view. Split into an overview map plus detail maps.")
    return errors, warnings


def first_code_line(code):
    for line in str(code).splitlines():
        if line.strip():
            return line.strip()
    return ""


def verify_sources(g, roots):
    """Prove each location against the real files: the file exists under one of the roots, the
    line is inside it, and a code excerpt's first line is the file's text at its stated line."""
    errors = []
    for n in g.get("nodes", []):
        m = n.get("metadata") or {}
        loc = m.get("location")
        if not (isinstance(loc, dict) and loc.get("file")):
            continue
        where = f"node '{n.get('id')}'"
        path = next((os.path.join(r, loc["file"]) for r in roots if os.path.isfile(os.path.join(r, loc["file"]))), None)
        if path is None:
            errors.append(f"{where}: {loc['file']} is not under any --root.")
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
        for key in ("line", "end_line"):
            if isinstance(loc.get(key), int) and not 1 <= loc[key] <= len(lines):
                errors.append(f"{where}: {key} {loc[key]} is outside {loc['file']} ({len(lines)} lines).")
        first = first_code_line(m.get("code", ""))
        start = m.get("code_line", loc.get("line"))
        if not first or not isinstance(start, int):
            continue
        if 1 <= start <= len(lines) and lines[start - 1].strip() == first:
            continue
        found = [i + 1 for i, text in enumerate(lines) if text.strip() == first]
        lo, hi = loc.get("line") or 1, loc.get("end_line") or loc.get("line") or len(lines)
        found.sort(key=lambda n: (not lo <= n <= hi, abs(n - lo)))
        hint = f" It appears at line {', '.join(map(str, found[:3]))}; set metadata.code_line." if found else " It is not in the file; copy the excerpt from the source."
        errors.append(f"{where}: the code excerpt does not start at {loc['file']}:{start}.{hint}")
    return errors


def render(g, target):
    with open(TEMPLATE, encoding="utf-8") as f:
        tpl = f.read()
    g.setdefault("generated_at", dt.datetime.now().strftime("%Y-%m-%d %H:%M"))
    g.setdefault("generator", "tej-core lld")
    data = json.dumps(g, ensure_ascii=False, indent=None, separators=(",", ":"))
    data = data.replace("</", "<\\/").replace("<!--", "<\\!--")
    title = html.escape(str(g.get("title", "LLD"))[:80])
    out = tpl.replace("__LLD_TITLE__", title, 1).replace("/*__LLD_DATA__*/", data, 1)
    if target == "local":
        out = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
               '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
               '</head>\n<body>\n' + out + '\n</body>\n</html>\n')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("graph", help="path to graph JSON")
    ap.add_argument("-o", "--out", help="output HTML path (default: lld-<graph name>.html)")
    ap.add_argument("--target", choices=["local", "artifact"], default="local",
                    help="local = full HTML document to open in a browser; artifact = fragment for the Artifact tool")
    ap.add_argument("--check", action="store_true", help="validate only")
    ap.add_argument("--root", action="append", default=[],
                    help="repo root to resolve location.file against (repeat for several repos); proves lines and excerpts")
    a = ap.parse_args()
    try:
        with open(a.graph, encoding="utf-8") as f:
            g = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"ERROR: cannot read graph: {e}")
        return 1
    errors, warnings = validate(g)
    if a.root and not errors:
        errors += verify_sources(g, a.root)
    for w in warnings:
        print(f"warn: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    if errors:
        print(f"\n{len(errors)} error(s). Fix the graph and run again.")
        return 1
    n, m = len(g["nodes"]), len(g.get("edges", []))
    if a.check:
        print(f"OK: {n} blocks, {m} links, {len(warnings)} warning(s).")
        return 0
    out = a.out or "lld-" + os.path.splitext(os.path.basename(a.graph))[0] + ".html"
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(g, a.target))
    print(f"OK: wrote {out} ({n} blocks, {m} links, {len(warnings)} warning(s), target={a.target}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

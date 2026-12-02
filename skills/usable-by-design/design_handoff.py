#!/usr/bin/env python3
"""Design hand-off: turn a product spec into a mock-up brief, then check the mock-up against it.

Standard-library Python only. Part of the usable-by-design skill (design hand-off mode).

Commands:
  brief   --spec product-spec.json [--handoff architecture-handoff.json] [--ui-spec 05-ui-spec.md]
          [--out design-brief.json]
          Draft the brief (schema "design-brief/1"): audience, job, the fewest screens, every state each
          screen must show (with exact fallback text), words, trust cues, limits, what not to design.
          Gaps are "TODO"; `lint` reports them.
  lint    design-brief.json [--spec product-spec.json]   Check the brief itself. Exit 1 on blockers.
  render  design-brief.json [--out design-brief.md]      The brief as text to give the design tool.
  check   design-brief.json --mockup DIR [--report design-check.json]
          Check a mock-up against the brief. DIR holds the canvas files (project/canvas.json and the
          .dc.html artboards) or an exported folder of .html files. Exit 0 no blocker, 1 blockers, 2 unreadable.
  hash    FILE

Import: from design_handoff import draft_brief, lint_brief, render_brief, check_mockup
"""
import argparse
import datetime as _dt
import glob
import hashlib
import html
import json
import os
import re
import sys

SCHEMA = "design-brief/1"
TODO = "TODO"
BASE_STATES = [
    ("empty", "No data yet: says what is missing and the one thing to do next"),
    ("loading", "Work in progress: says what is happening; no blank screen"),
    ("normal", "Realistic content from the sample, including a long name and an awkward value"),
    ("error", "Something failed: says what happened, in plain words, and what to do next"),
]
FORM_STATES = [
    ("normal", "The blank form, with each field labelled in the user's words and an example where the format is not obvious"),
    ("error", "A field refused: says which field and how to fix it, keeps everything already typed"),
    ("done", "Saved: says what happens next and offers the next obvious step"),
]
UNSURE_STATE = ("needs-a-person", "The tool is not sure: looks different from a confident result, says why and who it goes to")
PLACEHOLDER = re.compile(r"lorem ipsum|dolor sit amet|\bTODO\b|\bTBD\b|xxx+|placeholder text", re.I)
SEP = r"[\s_\-·:|/.]*"


def _today():
    return _dt.date.today().isoformat()


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _s(v):
    return v if isinstance(v, str) else ("" if v is None else json.dumps(v))


def _norm(t):
    return re.sub(r"\s+", " ", html.unescape(_s(t))).strip().lower()


def _slug(t):
    return re.sub(r"[^a-z0-9]+", "-", _s(t).lower()).strip("-") or "state"


def _state_key(kind, text):
    return _slug(f"{kind} " + " ".join(re.findall(r"[A-Za-z0-9']+", text)[:3]).replace("'", ""))


def _exact_text(state_line):
    """'degraded: banner: showing last saved list, uploads paused' -> ('banner', 'showing last saved list, uploads paused')."""
    m = re.match(r"^\s*(?:degraded\s*:\s*)?(banner|badge|message|notice|label)\s*:\s*(.+)$", state_line, re.I)
    return (m.group(1).lower(), m.group(2).strip()) if m else (None, None)


# ---------- 05-ui-spec parsing (optional) ----------

def parse_ui_spec(path):
    out = {"words": [], "ten_second_moment": None, "user_job": None, "done_tests": []}
    if not path or not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    sec = None
    for line in text.splitlines():
        h = re.match(r"^##\s+(.*)", line)
        if h:
            sec = h.group(1).strip().lower(); continue
        if sec == "words" and line.startswith("|") and "---" not in line:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and cells[0].lower() != "on screen" and cells[0]:
                out["words"].append({"on_screen": cells[0], "replaces": cells[1]})
        elif sec and sec.startswith("the ten-second moment") and line.strip():
            out["ten_second_moment"] = (out["ten_second_moment"] + " " if out["ten_second_moment"] else "") + line.strip()
        elif sec == "user and job" and line.strip():
            out["user_job"] = (out["user_job"] + " " if out["user_job"] else "") + line.strip()
        elif sec == "done-tests" and re.match(r"^\s*\d+\.", line):
            out["done_tests"].append(re.sub(r"^\s*\d+\.\s*", "", line).strip())
    return out


# ---------- brief ----------

def draft_brief(spec, handoff=None, ui=None, spec_path=None, handoff_path=None, ui_path=None):
    ui = ui or {"words": [], "ten_second_moment": None, "user_job": None, "done_tests": []}
    users = spec.get("users") or [{}]
    u = users[0]
    feats = spec.get("features") or []
    rel1 = next((r for r in spec.get("releases") or [] if r.get("number") == 1), {})
    rel1_feats = set(rel1.get("features") or [f.get("id") for f in feats if f.get("release") == 1])
    has_handoff_to_person = any(d.get("done_by") == "model" and _s(d.get("handoff_rule")).strip()
                                and not re.match(r"^\s*(none|no|n/?a)\b", _s(d.get("handoff_rule")), re.I)
                                for d in spec.get("decisions") or [])
    ds = (handoff or {}).get("design_step", {})
    ss = (handoff or {}).get("spec_step", {})
    cap_builders = {c.get("id"): set(c.get("built_by") or []) for c in ss.get("capabilities", [])}

    degraded = []
    for st in ds.get("states", []):
        kind, text = _exact_text(re.sub(r"^\s*degraded\s*:\s*", "", st))
        if text:
            degraded.append({"key": _state_key(kind, text), "what_user_sees": st, "exact_text": text})
    for e in spec.get("failure_cases") or []:
        kind, text = _exact_text(_s(e.get("user_sees")))
        if text and not any(d["exact_text"].lower() == text.lower() for d in degraded):
            degraded.append({"key": _state_key(kind, text), "what_user_sees": _s(e.get("user_sees")),
                             "exact_text": text})

    screens = []
    surfaces = ds.get("surfaces") or []
    for i, sf in enumerate(surfaces, 1):
        serves = sorted({f.get("id") for f in feats
                         if any(sf.get("name") in cap_builders.get(c, set()) for c in f.get("capabilities") or [])
                         and f.get("id") in rel1_feats})
        is_backend_ui = (sf.get("kind") or "").lower() in ("ui",) and serves == []
        is_form = (sf.get("kind") or "").lower() in ("source", "form", "input")
        states = [{"key": k, "what_user_sees": w, "exact_text": None} for k, w in (FORM_STATES if is_form else BASE_STATES)]
        if has_handoff_to_person and (sf.get("kind") or "").lower() in ("output", "ui"):
            states.append({"key": UNSURE_STATE[0], "what_user_sees": UNSURE_STATE[1], "exact_text": None})
        if (sf.get("kind") or "").lower() in ("output", "ui"):
            states += [dict(d) for d in degraded]
        screens.append({"id": f"S{i}", "name": sf.get("name", TODO), "kind": sf.get("kind", TODO),
                        "runs_on": sf.get("runs_on", TODO), "purpose": sf.get("shows") or TODO,
                        "serves": serves or ([TODO] if not is_backend_ui else []),
                        "must_show": [TODO], "actions": [TODO], "states": states,
                        "merge_note": "page shell only: consider merging into the screen it wraps" if is_backend_ui else None})
    for sc in screens:
        mine = set(x for x in sc["serves"] if x != TODO)
        for other in screens:
            if other is not sc and mine and mine <= set(other["serves"]) and (sc["kind"] or "").lower() == "ui" \
                    and (other["kind"] or "").lower() in ("output", "ui") and not sc["merge_note"]:
                sc["merge_note"] = f"serves nothing {other['id']} does not: merge it into {other['id']} unless it is only the page shell"
    if not screens:
        screens = [{"id": "S1", "name": TODO, "kind": "ui", "runs_on": TODO, "purpose": TODO, "serves": sorted(rel1_feats) or [TODO],
                    "must_show": [TODO], "actions": [TODO],
                    "states": [{"key": k, "what_user_sees": w, "exact_text": None} for k, w in BASE_STATES]
                    + ([{"key": UNSURE_STATE[0], "what_user_sees": UNSURE_STATE[1], "exact_text": None}] if has_handoff_to_person else [])
                    + [dict(d) for d in degraded], "merge_note": None}]

    return {
        "schema": SCHEMA, "project": spec.get("project", TODO), "date": _today(), "version": 1,
        "builds_on": {"spec": {"path": spec_path, "sha256": sha256_file(spec_path)} if spec_path else None,
                      "architecture_handoff": {"path": handoff_path, "sha256": sha256_file(handoff_path)} if handoff_path else None,
                      "ui_spec": ui_path},
        "audience": {"who": "; ".join(f"{x.get('role')} ({x.get('how_many')})" for x in users if x.get("role")) or ds.get("users") or TODO, "skill_level": u.get("skill_level") or TODO,
                     "device": u.get("device") or TODO, "how_many": u.get("how_many") or TODO,
                     "setting": u.get("trigger") or TODO},
        "job": u.get("job") or TODO,
        "ten_second_moment": ui.get("ten_second_moment") or TODO,
        "fidelity": "static",
        "design_system": None,
        "words": ui.get("words") or [],
        "screens": screens,
        "flow": [s["id"] for s in screens],
        "sample_content": [TODO],
        "trust_cues": list(ds.get("trust_cues") or ["every number and verdict shows where it came from"]),
        "limits": list(ds.get("limits_to_respect") or []),
        "not_in_scope": list(dict.fromkeys(list(ds.get("not_in_scope") or []) + [n.get("item") for n in spec.get("non_goals") or [] if n.get("item")])),
        "usability_done_tests": ui.get("done_tests") or [],
        "artboard_naming": "<screen id>-<state key>, for example S1-normal; title '<screen id> <screen name>: <state key>'",
    }


def _walk_todos(v, path, out):
    if isinstance(v, dict):
        for k, x in v.items():
            _walk_todos(x, f"{path}.{k}" if path else k, out)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            _walk_todos(x, f"{path}[{i}]", out)
    elif isinstance(v, str) and TODO in v:
        out.append(path)


def lint_brief(brief, spec=None, spec_path=None):
    F = []
    add = lambda sev, rule, where, msg: F.append({"severity": sev, "rule": rule, "where": where, "message": msg})
    if brief.get("schema") != SCHEMA:
        add("blocker", "B0", "schema", f"schema is {brief.get('schema')!r}, expected {SCHEMA!r}")
    todos = []
    _walk_todos(brief, "", todos)
    for t in todos:
        add("blocker", "B1", t, "unfilled TODO")
    screens = brief.get("screens") or []
    if not screens:
        add("blocker", "B2", "screens", "no screens")
    ids = [s.get("id") for s in screens]
    for i in set(x for x in ids if ids.count(x) > 1):
        add("blocker", "B2", i, "screen id used twice")
    feat_ids = {f.get("id") for f in (spec or {}).get("features") or []}
    rel1 = next((r for r in (spec or {}).get("releases") or [] if r.get("number") == 1), {})
    served = set()
    for s in screens:
        sid = s.get("id", "?")
        keys = [st.get("key") for st in s.get("states") or []]
        is_form = (s.get("kind") or "").lower() in ("source", "form", "input")
        for k in (("normal", "error") if is_form else ("empty", "error", "normal")):
            if k not in keys:
                add("major", "B3", sid, f"screen has no '{k}' state")
        if not s.get("serves"):
            add("major", "B4", sid, "screen serves no feature: merge it into another screen or cut it (fewest screens)")
        for fid in s.get("serves") or []:
            served.add(fid)
            if spec is not None and fid != TODO and fid not in feat_ids:
                add("blocker", "B5", sid, f"serves {fid!r}, which is not a feature in the spec")
        if s.get("merge_note"):
            add("minor", "B12", sid, s["merge_note"] + " (clear merge_note once decided)")
        if len(s.get("actions") or []) > 5:
            add("minor", "B6", sid, f"{len(s.get('actions'))} actions on one screen: check each is needed for the job")
        for st in s.get("states") or []:
            if st.get("exact_text") is not None and not _s(st.get("exact_text")).strip():
                add("blocker", "B7", f"{sid}.{st.get('key')}", "exact_text is empty")
    if spec is not None:
        for fid in rel1.get("features") or []:
            if fid not in served:
                add("major", "B8", fid, "release-1 feature appears on no screen")
        rec = (brief.get("builds_on") or {}).get("spec") or {}
        if spec_path and rec.get("sha256") and rec["sha256"] != sha256_file(spec_path):
            add("blocker", "B9", "builds_on.spec", "the spec changed after this brief was drafted: redraft or update the brief")
    banned = [(_s(w.get("replaces")).strip(), _s(w.get("on_screen")).strip()) for w in brief.get("words") or []]
    for s in screens:
        shown = " ".join([_s(s.get("name"))] + [_s(x) for x in (s.get("must_show") or []) + (s.get("actions") or [])]).lower()
        for bad, good in banned:
            if bad and bad.lower() != good.lower() and re.search(r"(?<![a-z0-9])" + re.escape(bad.lower()) + r"(?![a-z0-9])", shown):
                add("major", "B11", s.get("id", "?"), f"uses \"{bad}\" where the audience says \"{good}\"")
    if len(screens) > 6:
        add("minor", "B10", "screens", f"{len(screens)} screens: check whether some can merge")
    order = {"blocker": 0, "major": 1, "minor": 2}
    F.sort(key=lambda x: order[x["severity"]])
    return {"ok": not any(f["severity"] == "blocker" for f in F), "findings": F,
            "screens": len(screens), "required_artboards": sum(len(s.get("states") or []) for s in screens)}


# ---------- render ----------

def render_brief(b):
    a = b.get("audience") or {}
    L = [f"# Design brief: {b.get('project')}",
         f"Brief version {b.get('version')} | {b.get('date')} | from the product spec"
         + (" and the architecture hand-off" if (b.get("builds_on") or {}).get("architecture_handoff") else ""),
         "",
         "Mock up the screens below. Design the simplest thing that lets this audience do the job: the fewest screens "
         "and controls, nothing outside this list. Use only the words and sample content given; where a fact is "
         "missing, write a [PLACEHOLDER] in brackets, never an invented number or name.",
         "",
         "## Who uses it",
         f"{_s(a.get('who'))}. Skill level: {_s(a.get('skill_level'))}. Device: {_s(a.get('device'))}. "
         f"How many: {_s(a.get('how_many'))}. They open it when: {_s(a.get('setting'))}.",
         "",
         f"**Their job:** {_s(b.get('job'))}",
         "",
         f"**The ten-second moment:** {_s(b.get('ten_second_moment'))}",
         "",
         f"**Fidelity:** {b.get('fidelity')}" + (" (clickable between screens in the flow order)" if b.get("fidelity") == "clickable" else
                                                  " (separate artboards; no working controls needed)"),
         f"**Design system:** {_s(b.get('design_system')) or 'none named: a plain, readable look with high contrast'}",
         ""]
    if b.get("words"):
        L += ["## Words to use", "| Say this | Never this |", "|---|---|"]
        L += [f"| {w.get('on_screen')} | {w.get('replaces')} |" for w in b["words"]]
        L.append("")
    L.append("## Screens and states")
    L.append(f"Make one artboard per screen and state. Name each artboard {b.get('artboard_naming')}. "
             "Where a state has exact text, use it word for word.")
    for s in b.get("screens") or []:
        L.append(f"\n### {s.get('id')} {s.get('name')} ({s.get('kind')}, {s.get('runs_on')})")
        L.append(f"Purpose: {_s(s.get('purpose'))}")
        if s.get("must_show"):
            L.append("Must show: " + "; ".join(_s(x) for x in s["must_show"]))
        if s.get("actions"):
            L.append("The only actions: " + "; ".join(_s(x) for x in s["actions"]))
        for st in s.get("states") or []:
            line = f"- `{s.get('id')}-{st.get('key')}`: {_s(st.get('what_user_sees'))}"
            if st.get("exact_text"):
                line += f'. Exact text: "{st.get("exact_text")}"'
            L.append(line)
    if b.get("flow") and len(b["flow"]) > 1:
        L.append("\n**Flow:** " + " -> ".join(b["flow"]))
    if b.get("sample_content"):
        L += ["", "## Sample content (use these, not made-up values)"] + [f"- {_s(x)}" for x in b["sample_content"]]
    if b.get("trust_cues"):
        L += ["", "## Trust cues"] + [f"- {_s(x)}" for x in b["trust_cues"]]
    if b.get("limits"):
        L += ["", "## Limits the design must respect"] + [f"- {_s(x)}" for x in b["limits"]]
    if b.get("not_in_scope"):
        L += ["", "## Do not design"] + [f"- {_s(x)}" for x in b["not_in_scope"]]
    L += ["", "## Every screen",
          "- Readable at the audience's device width; touch targets at least 44 px on phones.",
          "- Real buttons, links and labelled inputs; text contrast at least 4.5:1; never colour alone to tell states apart.",
          "- An uncertain or needs-a-person result looks different from a confident one.",
          "- Put design decisions in a note on the canvas, not on the screens."]
    if b.get("usability_done_tests"):
        L += ["", "## It will be tested against"] + [f"- {_s(x)}" for x in b["usability_done_tests"]]
    return "\n".join(L) + "\n"


# ---------- check a mock-up ----------

def visible_text(src):
    src = re.sub(r"(?is)<(script|style|helmet|template)\b.*?</\1>", " ", src)
    src = re.sub(r"(?is)<!--.*?-->", " ", src)
    alts = " ".join(re.findall(r'(?i)\b(?:alt|aria-label|placeholder|value|title)\s*=\s*"([^"]*)"', src))
    src = re.sub(r"(?s)<[^>]+>", " ", src)
    return _norm(src + " " + alts)


def load_mockup(root):
    """Return [{'path','title','text','raw'}] for every artboard / page under root."""
    boards = []
    canvas = None
    for cand in (os.path.join(root, "project", "canvas.json"), os.path.join(root, "canvas.json")):
        if os.path.exists(cand):
            canvas = cand
            break
    titles = {}
    base = root
    if canvas:
        base = os.path.dirname(canvas)
        try:
            idx = load(canvas)
            for p, meta in (idx.get("boards") or {}).items():
                titles[p] = (meta or {}).get("title") or ""
        except (OSError, ValueError):
            pass
    files = sorted(set(glob.glob(os.path.join(base, "**", "*.html"), recursive=True)))
    for f in files:
        rel = os.path.relpath(f, base).replace(os.sep, "/")
        if rel.startswith("ds/") or "/ds/" in rel:
            continue
        with open(f, encoding="utf-8", errors="replace") as fh:
            raw = fh.read()
        boards.append({"path": rel, "title": titles.get(rel, ""), "text": visible_text(raw), "raw": raw})
    return boards


def _match(board, sid, key):
    label = f"{board['path']} {board['title']}".lower()
    pat = r"(?<![a-z0-9])" + re.escape(sid.lower()) + r"(?![0-9])" + r"[^a-z0-9]*.*?" + re.escape(key.lower()).replace(r"\-", SEP)
    return re.search(pat, label) is not None


def check_mockup(brief, root):
    boards = load_mockup(root)
    F = []
    add = lambda sev, rule, where, msg: F.append({"severity": sev, "rule": rule, "where": where, "message": msg})
    if not boards:
        add("blocker", "K0", root, "no artboards or HTML pages found")
    used = set()
    coverage = []
    screens = brief.get("screens") or []
    first_normal = f"{screens[0]['id']}-normal" if screens else None
    for s in screens:
        sid = s.get("id")
        for st in s.get("states") or []:
            key = st.get("key")
            hits = [b for b in boards if _match(b, sid, key)]
            if not hits and f"{sid}-{key}" == first_normal:
                hits = [b for b in boards if b["path"].lower().endswith("main.dc.html") and not b["title"]]
            coverage.append({"screen": sid, "state": key, "artboards": [b["path"] for b in hits]})
            if not hits:
                add("blocker", "K1", f"{sid}-{key}", f"no artboard for screen {sid} ({s.get('name')}) in state '{key}'")
                continue
            used.update(b["path"] for b in hits)
            text = " ".join(b["text"] for b in hits)
            if st.get("exact_text") and _norm(st["exact_text"]) not in text:
                add("blocker", "K2", f"{sid}-{key}", f"exact text missing: \"{st['exact_text']}\"")
            if key == "normal":
                for m in s.get("must_show") or []:
                    if m and m != TODO and _norm(m) not in text:
                        add("major", "K3", f"{sid}-normal", f"must-show item not found: \"{m}\"")
                for act in s.get("actions") or []:
                    if act and act != TODO and _norm(act) not in text:
                        add("major", "K4", f"{sid}-normal", f"action not found as a visible label: \"{act}\"")
                n_controls = len(re.findall(r"(?i)<(button|select|textarea)\b|<input\b(?![^>]*type=\"hidden\")|<a\b[^>]*href", " ".join(b["raw"] for b in hits)))
                limit = max(4, 2 * len([a for a in s.get("actions") or [] if a != TODO]) + 2)
                if n_controls > limit:
                    add("minor", "K5", f"{sid}-normal", f"{n_controls} controls for {len(s.get('actions') or [])} listed actions: check for extras")
    for b in boards:
        if b["path"] not in used:
            add("major", "K6", b["path"], "artboard not in the brief: an extra screen or state (cut it, or add it to the brief with the need it serves)")
        if PLACEHOLDER.search(b["text"]):
            add("major", "K7", b["path"], "filler or TODO text left on the artboard")
        for w in brief.get("words") or []:
            bad = _s(w.get("replaces")).strip()
            good = _s(w.get("on_screen")).strip()
            if bad and bad.lower() != good.lower() and re.search(r"(?<![a-z0-9])" + re.escape(bad.lower()) + r"(?![a-z0-9])", b["text"]):
                add("major", "K8", b["path"], f"uses \"{bad}\" where the audience says \"{good}\"")
        for cut in brief.get("not_in_scope") or []:
            words = [x for x in re.findall(r"[a-z]{5,}", _s(cut).lower())]
            if len(words) >= 2 and all(re.search(r"\b" + re.escape(x), b["text"]) for x in words[:3]):
                add("minor", "K9", b["path"], f"may show something out of scope: \"{cut}\"")
        for ph in re.findall(r"\[[A-Z][A-Z0-9 '_-]{3,}[^\]]{0,80}\]", html.unescape(re.sub(r"(?s)<[^>]+>", " ", b["raw"]))):
            add("minor", "K11", b["path"], f"placeholder {ph}: a fact the brief's sample content did not give")
        raw = b["raw"]
        if re.search(r"(?i)<img\b(?![^>]*\balt=)", raw):
            add("minor", "K10", b["path"], "image without alt text")
        if re.search(r"(?i)<(div|span)\b[^>]*\bon(click|Click)", raw):
            add("minor", "K10", b["path"], "clickable div or span (keyboard users cannot reach it): use a button or link")
    order = {"blocker": 0, "major": 1, "minor": 2}
    F.sort(key=lambda x: order[x["severity"]])
    req = len(coverage)
    got = sum(1 for c in coverage if c["artboards"])
    return {"ok": not any(f["severity"] == "blocker" for f in F), "artboards": len(boards),
            "required": req, "covered": got, "coverage": coverage, "findings": F,
            "blockers": sum(1 for f in F if f["severity"] == "blocker"),
            "majors": sum(1 for f in F if f["severity"] == "major"),
            "minors": sum(1 for f in F if f["severity"] == "minor"),
            "note": "Text a component draws from its script is not seen by this check; look at those screens."}


# ---------- cli ----------

def _write(path, text):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def _print(rep, title):
    print(title)
    for x in rep["findings"]:
        print(f"  [{x['severity']}] {x['rule']} {x['where']}: {x['message']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("brief"); b.add_argument("--spec", required=True); b.add_argument("--handoff")
    b.add_argument("--ui-spec"); b.add_argument("--out", default="design-brief.json"); b.add_argument("--force", action="store_true")
    l = sub.add_parser("lint"); l.add_argument("brief"); l.add_argument("--spec"); l.add_argument("--report")
    r = sub.add_parser("render"); r.add_argument("brief"); r.add_argument("--out")
    c = sub.add_parser("check"); c.add_argument("brief"); c.add_argument("--mockup", required=True); c.add_argument("--report")
    h = sub.add_parser("hash"); h.add_argument("file")
    a = ap.parse_args(argv)
    if a.cmd == "hash":
        print(sha256_file(a.file)); return 0
    if a.cmd == "brief":
        if os.path.exists(a.out) and not a.force:
            print(f"{a.out} exists; pass --force to replace it", file=sys.stderr); return 2
        spec = load(a.spec)
        ho = load(a.handoff) if a.handoff else None
        br = draft_brief(spec, ho, parse_ui_spec(a.ui_spec), a.spec, a.handoff, a.ui_spec)
        _write(a.out, json.dumps(br, indent=2) + "\n")
        todos = []
        _walk_todos(br, "", todos)
        print(f"Wrote {a.out}: {len(br['screens'])} screens, "
              f"{sum(len(s['states']) for s in br['screens'])} screen states, {len(todos)} TODOs to fill")
        return 0
    try:
        br = load(a.brief)
    except (OSError, ValueError) as e:
        print(f"Cannot read brief: {e}", file=sys.stderr); return 2
    if a.cmd == "lint":
        spec = load(a.spec) if a.spec else None
        rep = lint_brief(br, spec, a.spec)
        if a.report:
            _write(a.report, json.dumps(rep, indent=2) + "\n")
        n = {k: sum(1 for f in rep["findings"] if f["severity"] == k) for k in ("blocker", "major", "minor")}
        _print(rep, f"Brief lint: {n['blocker']} blockers, {n['major']} majors, {n['minor']} minors "
                    f"({rep['screens']} screens, {rep['required_artboards']} artboards required)")
        return 0 if rep["ok"] else 1
    if a.cmd == "render":
        md = render_brief(br)
        if a.out:
            _write(a.out, md); print(f"Wrote {a.out}")
        else:
            sys.stdout.write(md)
        return 0
    if a.cmd == "check":
        if not os.path.isdir(a.mockup):
            print(f"Not a folder: {a.mockup}", file=sys.stderr); return 2
        rep = check_mockup(br, a.mockup)
        if a.report:
            _write(a.report, json.dumps(rep, indent=2) + "\n")
        _print(rep, f"Mock-up check: {rep['covered']}/{rep['required']} screen states drawn, {rep['blockers']} blockers, "
                    f"{rep['majors']} majors, {rep['minors']} minors ({rep['artboards']} artboards)")
        return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Product spec tool: start, check, render and hand off a machine-readable product spec.

The spec lives in one JSON file (schema "product-spec/1"). The readable page is rendered
from it, so the two never disagree. Standard-library Python only.

The spec is the first planning step: it reads only what discovery found (the problem and the
proposed solution, optionally written down as a problem brief). The design mock-up and the system
architecture come after it and read the spec.

Commands:
  init    [--brief problem-brief.json] --project NAME --out product-spec.json
          Prefill a draft from the problem brief (or a blank draft without one).
          Every gap is a "TODO" that `check` reports as a blocker until it is filled.
  check   product-spec.json [--brief problem-brief.json] [--report FILE]
          Rule check. Prints findings, writes a JSON report if asked.
          Exit 0 = no blocker, 1 = blockers, 2 = the file could not be read.
  render  product-spec.json [--out product-spec.md]
          The readable spec sheet, generated from the JSON.
  tickets product-spec.json [--out build/spec-tickets.json]
          Draft build tickets, one per feature, with done-tests from its automated checks
          (the build-conductor plan's ticket shape).
  hash    FILE   Print the sha256 the spec records for a file it builds on.

Import: from spec_check import load, check_spec, render_markdown, draft_tickets
"""
import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import sys

SCHEMA = "product-spec/1"
BRIEF_SCHEMA = "problem-brief/1"
SCREEN_KINDS = ("form", "view", "message")
DONE_BY = ("code", "model", "person")
TEST_KINDS = ("automated", "manual", "review")
PRIORITIES = ("must", "should", "could")
SENSITIVITY = ("public", "internal", "personal", "secret")
TODO = "TODO"

# Words that make a test or requirement unmeasurable unless a number or a named check sits beside them.
VAGUE = ["fast", "quick", "quickly", "slow", "easy", "easily", "simple", "intuitive", "user-friendly",
         "user friendly", "seamless", "seamlessly", "robust", "appropriate", "appropriately", "properly",
         "correctly", "reasonable", "efficient", "efficiently", "scalable", "modern", "clean", "nice",
         "good", "better", "etc", "as needed", "and so on", "should work", "works well", "handles"]
# A model decision that asks for these is arithmetic or date logic: code does it, the model gets the result.
ARITHMETIC = [r"\bcount(s|ing)?\b", r"\bhow many\b", r"\bsum\b", r"\btotal\b", r"\baverage\b", r"\bmean\b",
              r"\bpercent(age)?\b", r"\bratio\b", r"\bcalculat", r"\bcompute", r"\badd up\b", r"\bsubtract",
              r"\bmultipl", r"\bdivid", r"\bdays? (since|between|until|late)\b", r"\bolder than\b",
              r"\bnewer than\b", r"\bmore than \d", r"\bless than \d", r"\bgreater than\b", r"\bround(ed|ing)?\b"]
NUMBER = re.compile(r"\d")
SOURCE_OK = re.compile(r"^(stated_by|said|data|estimate|\[estimate\]|measured)\b", re.I)


# ---------- loading ----------

def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def _today():
    return _dt.date.today().isoformat()


def _s(v):
    return v if isinstance(v, str) else ("" if v is None else json.dumps(v))


def _has_todo(v):
    if isinstance(v, str):
        return TODO in v
    if isinstance(v, list):
        return any(_has_todo(x) for x in v)
    if isinstance(v, dict):
        return any(_has_todo(x) for x in v.values())
    return False


def _norm(text):
    return re.sub(r"\s+", " ", _s(text).strip().lower())


def _contains(hay_items, needle):
    n = _norm(needle)
    return any(n and (n in _norm(h) or _norm(h) in n and _norm(h)) for h in hay_items)


# ---------- init ----------

def blank_spec(project):
    return {
        "schema": SCHEMA, "project": project, "date": _today(), "version": 1, "status": "draft",
        "builds_on": {"problem_brief": None, "discovery": []},
        "problem": {"summary": TODO, "evidence": [{"text": TODO, "source": TODO}]},
        "solution": {"summary": TODO, "source": TODO},
        "goal": TODO,
        "why_this_shape": [],
        "users": [{"id": "U1", "role": TODO, "trigger": TODO, "job": TODO, "done_when": TODO,
                   "skill_level": TODO, "device": TODO, "how_many": TODO}],
        "success_measures": [{"id": "M1", "measure": TODO, "baseline": TODO, "target": TODO,
                              "how_measured": TODO, "source": TODO}],
        "features": [],
        "screens": [],
        "non_goals": [],
        "data": [],
        "decisions": [],
        "requirements": [],
        "failure_cases": [],
        "releases": [{"number": 1, "features": [], "path": [], "acceptance": TODO}],
        "decisions_for_sign_off": [],
        "open_questions": [],
        "assumptions": [],
        "sign_off": {"by": None, "where": None, "at": None},
    }


def init_spec(project, brief=None, brief_path=None):
    """Prefill from a problem brief (schema problem-brief/1): what discovery found, nothing designed yet."""
    spec = blank_spec(project)
    if not brief:
        spec["features"] = [_feature_stub("F1", [], TODO)]
        return spec
    spec["project"] = project or brief.get("project", TODO)
    if brief_path:
        spec["builds_on"]["problem_brief"] = {"path": brief_path, "sha256": sha256_file(brief_path)}
    prob, sol = brief.get("problem", {}), brief.get("solution", {})
    spec["problem"] = {"summary": prob.get("summary") or TODO,
                       "evidence": [dict(e) for e in prob.get("evidence", [])]
                       or [{"text": prob.get("summary") or TODO, "source": prob.get("source") or TODO}]}
    spec["solution"] = {"summary": sol.get("summary") or TODO, "source": sol.get("source") or TODO}
    spec["goal"] = brief.get("goal") or TODO
    spec["why_this_shape"] = [dict(w) for w in brief.get("options_weighed", [])]
    users = brief.get("users") or []
    if users:
        keys = ("role", "trigger", "job", "done_when", "skill_level", "device", "how_many")
        spec["users"] = [dict({"id": u.get("id") or f"U{i}"}, **{k: u.get(k) or TODO for k in keys})
                         for i, u in enumerate(users, 1)]
    needs = brief.get("needs", [])
    spec["features"] = [_feature_stub(f"F{i}", [n.get("id")], n.get("need", TODO)) for i, n in enumerate(needs, 1)]
    for i, c in enumerate(brief.get("constraints", []), 1):
        spec["requirements"].append({"id": f"R{i}", "requirement": c, "from": "constraint", "test": TODO})
    spec["releases"] = [{"number": 1, "features": [f["id"] for f in spec["features"]], "path": [],
                         "acceptance": brief.get("first_release_acceptance") or TODO}]
    spec["non_goals"] = [{"item": n.get("item", TODO), "why": n.get("why", TODO), "revisit_when": n.get("revisit_when", TODO)}
                         for n in brief.get("non_goals", [])]
    spec["decisions_for_sign_off"] = list(brief.get("decisions_for_sign_off", []))
    spec["open_questions"] = [{"question": q, "owner": TODO, "blocks": []} for q in brief.get("open_questions", [])]
    return spec


def _feature_stub(fid, caps, need):
    return {"id": fid, "title": need, "story": f"As {TODO} I want {need} so that {TODO}", "user": "U1",
            "capabilities": [c for c in caps if c], "need": need, "if_cut": TODO, "release": 1, "priority": "must",
            "acceptance": [{"id": f"{fid}-A1", "given": TODO, "when": TODO, "then": TODO, "kind": "automated",
                            "check": TODO, "steps": []}]}


# ---------- check ----------

class Findings:
    def __init__(self):
        self.items = []

    def add(self, severity, rule, where, message):
        self.items.append({"severity": severity, "rule": rule, "where": where, "message": message})

    def count(self, sev):
        return sum(1 for f in self.items if f["severity"] == sev)


def _vague_words(text):
    t = " " + _norm(text) + " "
    hits = [w for w in VAGUE if re.search(r"(?<![a-z-])" + re.escape(w) + r"(?![a-z-])", t)]
    return hits


def _ids(items, key="id"):
    return [x.get(key) for x in items if isinstance(x, dict)]


def check_spec(spec, brief=None, brief_path=None):
    """Return a report dict: {"ok", "blockers", "majors", "minors", "findings", "counts"}."""
    F = Findings()
    if spec.get("schema") != SCHEMA:
        F.add("blocker", "S0", "schema", f"schema is {spec.get('schema')!r}, expected {SCHEMA!r}")

    # S1: required, non-empty sections
    for key in ("problem", "solution", "goal", "users", "features", "non_goals", "decisions", "failure_cases",
                "releases", "data", "success_measures"):
        v = spec.get(key)
        if v in (None, "", [], {}):
            sev = "major" if key in ("non_goals", "data", "success_measures") else "blocker"
            F.add(sev, "S1", key, f"'{key}' is missing or empty")

    # S2: TODOs left anywhere
    def walk(v, path):
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, f"{path}.{k}" if path else k)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{path}[{i}]")
        elif isinstance(v, str) and TODO in v:
            F.add("blocker", "S2", path, "unfilled TODO")
    walk({k: v for k, v in spec.items() if k != "sign_off"}, "")

    # S3: unique ids and references
    users = spec.get("users", []) or []
    feats = spec.get("features", []) or []
    decs = spec.get("decisions", []) or []
    reqs = spec.get("requirements", []) or []
    fails = spec.get("failure_cases", []) or []
    meas = spec.get("success_measures", []) or []
    all_ids = _ids(users) + _ids(feats) + _ids(decs) + _ids(reqs) + _ids(fails) + _ids(meas)
    all_ids += [a.get("id") for f in feats for a in (f.get("acceptance") or [])]
    seen = set()
    for i in all_ids:
        if i is None:
            continue
        if i in seen:
            F.add("blocker", "S3", str(i), "id used more than once")
        seen.add(i)
    user_ids, feat_ids = set(_ids(users)), set(_ids(feats))

    # Users
    for u in users:
        for k in ("role", "job", "skill_level"):
            if not u.get(k):
                F.add("major", "U1", u.get("id", "?"), f"user has no {k}")

    # Features and acceptance tests
    automated_total = 0
    for f in feats:
        fid = f.get("id", "?")
        if f.get("user") and f.get("user") not in user_ids:
            F.add("blocker", "S3", fid, f"user {f.get('user')!r} is not a listed user")
        if f.get("priority") not in PRIORITIES:
            F.add("major", "F1", fid, f"priority must be one of {PRIORITIES}")
        if not isinstance(f.get("release"), int):
            F.add("major", "F1", fid, "release must be a number")
        # Simplest workable solution: every feature traces to a stated need and says what breaks without it
        if not (f.get("capabilities") or _s(f.get("need")).strip()):
            F.add("blocker", "F3", fid, "feature traces to no stated need or capability: cut it or name the need")
        if not _s(f.get("if_cut")).strip():
            F.add("major", "F4", fid, "no 'if_cut' (what breaks for the user without it): if nothing breaks, cut it")
        elif re.match(r"^\s*(nothing|none|n/?a|nice to have|not much)(\s*[.,;!]?\s*$|\s+(breaks|would break|really|much|important))", _s(f.get("if_cut")), re.I):
            F.add("major", "F4", fid, "if_cut says nothing breaks: move it to cut")
        if f.get("release") == 1 and f.get("priority") == "could":
            F.add("major", "F5", fid, "a 'could' feature in release 1: release 1 is the smallest version that does the job")
        story = _s(f.get("story"))
        if not re.search(r"\bas\b.*\b(want|need)\b.*\bso that\b", story, re.I):
            F.add("minor", "F2", fid, "story is not in 'As <user> I want <x> so that <outcome>' form")
        acc = f.get("acceptance") or []
        if not acc:
            F.add("blocker", "A1", fid, "feature has no acceptance test")
        for a in acc:
            aid = a.get("id", fid)
            for k in ("given", "when", "then"):
                if not _s(a.get(k)).strip():
                    F.add("blocker", "A1", aid, f"acceptance test has no '{k}'")
            kind = a.get("kind")
            if kind not in TEST_KINDS:
                F.add("blocker", "A2", aid, f"kind must be one of {TEST_KINDS}")
            elif kind == "automated":
                automated_total += 1
                if not _s(a.get("check")).strip():
                    F.add("blocker", "A2", aid, "automated test has no 'check' command a builder can run")
            elif not a.get("steps"):
                F.add("blocker", "A2", aid, f"{kind} test has no 'steps' a person can follow")
            text = " ".join(_s(a.get(k)) for k in ("when", "then"))
            vague = _vague_words(text)
            if vague and not NUMBER.search(text):
                F.add("major", "A3", aid, f"unmeasurable wording {vague} with no number: say what passes")
        if f.get("priority") == "must" and f.get("release") == 1 and acc and \
                not any(a.get("kind") in ("automated", "manual") for a in acc):
            F.add("major", "A4", fid, "a release-1 must-have needs at least one automated or manual test, not only a review")
    if feats and automated_total == 0:
        F.add("major", "A5", "features", "no automated test anywhere: the build cannot check itself")

    # Decisions: who does what (code, model, person)
    for d in decs:
        did = d.get("id", "?")
        by = d.get("done_by")
        if by not in DONE_BY:
            F.add("blocker", "D1", did, f"done_by must be one of {DONE_BY}")
        if not d.get("why"):
            F.add("major", "D1", did, "no reason given for who does it")
        if d.get("feature") and d.get("feature") not in feat_ids:
            F.add("blocker", "S3", did, f"feature {d.get('feature')!r} does not exist")
        if by == "model":
            for k in ("fallback", "handoff_rule"):
                if not _s(d.get(k)).strip():
                    F.add("blocker", "D2", did, f"model decision has no {k} (what happens when the model is down or unsure)")
            text = _norm(d.get("decision"))
            hits = [p for p in ARITHMETIC if re.search(p, text)]
            if hits:
                F.add("major", "D3", did, "model is asked to count, calculate or compare numbers or dates: compute it in code and pass the result")
        if by == "person" and not _s(d.get("handoff_rule") or d.get("who")).strip():
            F.add("minor", "D4", did, "person decision does not say who decides or how the item reaches them")

    # Requirements and failure cases need a test
    for r in reqs:
        if not _s(r.get("test")).strip():
            F.add("major", "R1", r.get("id", "?"), "requirement has no test")
        else:
            vague = _vague_words(r.get("requirement"))
            if vague and not NUMBER.search(_s(r.get("requirement")) + _s(r.get("test"))):
                F.add("minor", "R2", r.get("id", "?"), f"vague wording {vague} with no number")
    for e in fails:
        for k in ("when", "tool_does", "user_sees"):
            if not _s(e.get(k)).strip():
                F.add("major", "E1", e.get("id", "?"), f"failure case has no '{k}'")
        if not _s(e.get("test")).strip():
            F.add("major", "E2", e.get("id", "?"), "failure case has no test")
    if fails and not any(e.get("kind") == "edge" for e in fails):
        F.add("minor", "E3", "failure_cases", "no edge cases (empty data, one bad row, very long text, duplicates)")

    # Data
    for d in spec.get("data", []) or []:
        item = d.get("item", "?")
        if d.get("direction") not in ("reads", "writes", "both"):
            F.add("major", "DA1", item, "direction must be reads, writes or both")
        if d.get("sensitivity") not in SENSITIVITY:
            F.add("major", "DA1", item, f"sensitivity must be one of {SENSITIVITY}")
        if d.get("sensitivity") in ("personal", "secret") and not _s(d.get("handling")).strip():
            F.add("blocker", "DA2", item, "personal or secret data has no 'handling' (where it lives, who sees it, how long)")

    # Success measures: every target has a source
    for m in meas:
        mid = m.get("id", "?")
        if not _s(m.get("target")).strip():
            F.add("major", "M1", mid, "measure has no target")
        src = _s(m.get("source")).strip()
        if not src or not SOURCE_OK.match(src):
            F.add("major", "M2", mid, "target source must start with stated_by, said, data, measured or [Estimate]")

    # Releases
    rels = spec.get("releases") or []
    r1 = next((r for r in rels if r.get("number") == 1), None)
    if not r1:
        F.add("blocker", "RL1", "releases", "no release 1")
    else:
        if not _s(r1.get("acceptance")).strip():
            F.add("blocker", "RL1", "release 1", "release 1 has no end-to-end acceptance test")
        for fid in r1.get("features", []):
            if fid not in feat_ids:
                F.add("blocker", "S3", "release 1", f"feature {fid!r} does not exist")
        must1 = [f["id"] for f in feats if f.get("priority") == "must" and f.get("release") == 1]
        missing = [x for x in must1 if x not in r1.get("features", [])]
        if missing:
            F.add("major", "RL2", "release 1", f"must-have features not listed in release 1: {missing}")

    # Simplicity: the cut list says why, and release 1 carries only what the job needs
    for n in spec.get("non_goals", []) or []:
        if not _s(n.get("why")).strip():
            F.add("major", "C1", _s(n.get("item"))[:60], "cut item has no reason")
    if r1 and feats:
        n1 = len(r1.get("features", []))
        if n1 > 7:
            F.add("minor", "C2", "release 1", f"release 1 has {n1} features: check each is needed for the first real use")

    cut_items = [_s(n.get("item")) for n in spec.get("non_goals", []) or []]
    for f in feats:
        t = _norm(f.get("title"))
        for c in cut_items:
            cw = set(re.findall(r"[a-z]{4,}", _norm(c)))
            tw = set(re.findall(r"[a-z]{4,}", t))
            if cw and tw and len(cw & tw) >= max(2, (len(cw) + 1) // 2):
                F.add("major", "C3", f.get("id", "?"), f"feature looks like a cut item ('{c[:60]}'): keep it cut or say what changed")

    # Screens: where each person does their job. The design step draws exactly these, no more.
    screens = spec.get("screens") or []
    if not screens and feats:
        F.add("major", "SC1", "screens", "no screens: name where each user does their job (fewest that work), so design draws only those")
    on_screen = set()
    for sc in screens:
        sid = sc.get("id", "?")
        if sid in seen:
            F.add("blocker", "S3", sid, "id used more than once")
        seen.add(sid)
        if sc.get("kind") not in SCREEN_KINDS:
            F.add("major", "SC2", sid, f"kind must be one of {SCREEN_KINDS}")
        for k in ("name", "shows"):
            if not _s(sc.get(k)).strip():
                F.add("major", "SC2", sid, f"screen has no {k}")
        if sc.get("user") and sc.get("user") not in user_ids:
            F.add("blocker", "S3", sid, f"user {sc.get('user')!r} is not a listed user")
        if not sc.get("serves"):
            F.add("major", "SC3", sid, "screen serves no feature: merge it or cut it")
        for fid in sc.get("serves") or []:
            if fid not in feat_ids:
                F.add("blocker", "S3", sid, f"feature {fid!r} does not exist")
            on_screen.add(fid)
    if screens:
        for f in feats:
            if f.get("release") == 1 and f.get("id") not in on_screen and not f.get("no_screen"):
                F.add("major", "SC4", f.get("id", "?"), "release-1 feature is on no screen (set no_screen: true if it has none)")

    # Open questions
    for q in spec.get("open_questions", []) or []:
        if not _s(q.get("owner")).strip():
            F.add("minor", "Q1", _s(q.get("question"))[:60], "open question has no owner")

    # Traceability to the problem brief
    if brief is not None:
        _trace(spec, brief, brief_path, F)
    elif (spec.get("builds_on") or {}).get("problem_brief"):
        F.add("minor", "T0", "builds_on", "spec builds on a problem brief but none was given to check against")

    # Sign-off
    so = spec.get("sign_off") or {}
    if spec.get("status") == "signed" and not (so.get("by") and so.get("where")):
        F.add("blocker", "SO1", "sign_off", "status is signed but sign_off has no person or link")

    order = {"blocker": 0, "major": 1, "minor": 2}
    F.items.sort(key=lambda x: order[x["severity"]])
    counts = {"features": len(feats), "acceptance_tests": sum(len(f.get("acceptance") or []) for f in feats),
              "automated_tests": automated_total, "decisions": len(decs),
              "decisions_by": {k: sum(1 for d in decs if d.get("done_by") == k) for k in DONE_BY},
              "requirements": len(reqs), "failure_cases": len(fails)}
    return {"ok": F.count("blocker") == 0, "blockers": F.count("blocker"), "majors": F.count("major"),
            "minors": F.count("minor"), "counts": counts, "findings": F.items}


def _trace(spec, brief, brief_path, F):
    if brief.get("schema") != BRIEF_SCHEMA:
        F.add("blocker", "T0", "brief", f"brief schema is {brief.get('schema')!r}, expected {BRIEF_SCHEMA!r}")
        return
    rec = (spec.get("builds_on") or {}).get("problem_brief") or {}
    if brief_path and rec.get("sha256") and rec.get("sha256") != sha256_file(brief_path):
        F.add("blocker", "T5", "builds_on", "the problem brief changed after this spec was written: re-read it, update the spec, then `hash` it again")
    feats = spec.get("features", []) or []
    covered = {c for f in feats for c in (f.get("capabilities") or [])}
    cut = " ".join(_s(n.get("item")) for n in spec.get("non_goals", []) or [])
    for n in brief.get("needs", []):
        if n.get("id") not in covered and not _contains([cut], n.get("need", "")):
            F.add("blocker", "T1", n.get("id", "?"), f"need '{n.get('need')}' has no feature (or move it to the cut list)")
    reqs = [r.get("requirement", "") for r in spec.get("requirements", []) or []]
    for c in brief.get("constraints", []):
        if not _contains(reqs, c):
            F.add("major", "T6", "constraints", f"constraint not carried as a requirement: '{c[:70]}'")
    ng = [n.get("item", "") for n in spec.get("non_goals", []) or []]
    for n in brief.get("non_goals", []):
        if not _contains(ng, n.get("item", "")):
            F.add("major", "T2", "non_goals", f"non-goal from discovery dropped: '{n.get('item')}'")
    r1 = next((r for r in spec.get("releases", []) or [] if r.get("number") == 1), {})
    acc = brief.get("first_release_acceptance")
    if acc and not _contains([r1.get("acceptance", "")], acc):
        F.add("major", "T4", "release 1", "release 1 acceptance differs from the brief's first-release test (keep it, add to it)")
    qs = [q.get("question", "") for q in spec.get("open_questions", []) or []]
    resolved = " ".join(_s(a.get("text")) for a in spec.get("assumptions", []) or [])
    for q in brief.get("open_questions", []):
        if not _contains(qs, q) and _norm(q)[:30] not in _norm(resolved):
            F.add("minor", "T7", "open_questions", f"open question from discovery dropped: '{q[:70]}'")
    kept = [_s(w.get("option")) for w in spec.get("why_this_shape", []) or []]
    for w in brief.get("options_weighed", []):
        if not _contains(kept, w.get("option", "")):
            F.add("major", "T9", "why_this_shape", f"simpler option weighed in discovery dropped: '{_s(w.get('option'))[:60]}'")
    signs = spec.get("decisions_for_sign_off", []) or []
    for d in brief.get("decisions_for_sign_off", []):
        if not _contains(signs, d):
            F.add("major", "T8", "decisions_for_sign_off", f"sign-off decision dropped: '{d[:70]}'")


# ---------- render ----------

def _table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for r in rows:
        out.append("| " + " | ".join(_s(c).replace("|", "/").replace("\n", " ") for c in r) + " |")
    return "\n".join(out)


def render_markdown(spec, report=None):
    L = []
    so = spec.get("sign_off") or {}
    b = spec.get("builds_on") or {}
    pb = b.get("problem_brief") or {}
    L.append(f"# Product spec: {spec.get('project')}")
    L.append(f"Version {spec.get('version')} | {spec.get('date')} | Status: {spec.get('status')}"
             + (f" (signed by {so.get('by')}, {so.get('where')})" if so.get("by") else ""))
    L.append(f"Builds on: problem brief {'`' + pb.get('path') + '`' if pb.get('path') else 'none'}"
             + (f"; discovery {', '.join(b.get('discovery') or [])}" if b.get("discovery") else ""))
    L.append("\nGenerated from `product-spec.json`. Change the JSON and re-render; do not edit this page.\n")
    if report is not None:
        L.append(f"**Spec check:** {report['blockers']} blockers, {report['majors']} majors, {report['minors']} minors.\n")
    p = spec.get("problem") or {}
    L.append("## Problem\n" + _s(p.get("summary")))
    for e in p.get("evidence") or []:
        L.append(f"- {_s(e.get('text'))} ({_s(e.get('source'))})")
    sol = spec.get("solution") or {}
    L.append(f"\n## Solution\n{_s(sol.get('summary'))} ({_s(sol.get('source'))})")
    L.append(f"\n## Goal\n{_s(spec.get('goal'))}")
    if spec.get("why_this_shape"):
        L.append("\n## Why this shape (simpler options weighed first)\n" + "\n".join(
            f"- {'CHOSEN' if w.get('chosen') else 'rejected'} ({_s(w.get('rung'))}): {_s(w.get('option'))}: {_s(w.get('reason'))}"
            for w in spec["why_this_shape"]))
    L.append("\n## Who it is for\n" + _table(["Id", "Role", "Opens it when", "Job", "Done when", "Skill level", "Device", "How many"],
             [[u.get("id"), u.get("role"), u.get("trigger"), u.get("job"), u.get("done_when"), u.get("skill_level"),
               u.get("device"), u.get("how_many")] for u in spec.get("users") or []]))
    L.append("\n## Success measures\n" + _table(["Id", "Measure", "Baseline", "Target", "How measured", "Source"],
             [[m.get("id"), m.get("measure"), m.get("baseline"), m.get("target"), m.get("how_measured"), m.get("source")]
              for m in spec.get("success_measures") or []]))
    L.append("\n## Features")
    for f in spec.get("features") or []:
        caps = ", ".join(f.get("capabilities") or [])
        L.append(f"\n### {f.get('id')}: {_s(f.get('title'))}\n{_s(f.get('story'))}  \n"
                 f"Release {f.get('release')}, {f.get('priority')}" + (f"; covers {caps}" if caps else "")
                 + (f"  \nNeed: {_s(f.get('need'))}. Without it: {_s(f.get('if_cut'))}" if f.get("need") or f.get("if_cut") else ""))
        for a in f.get("acceptance") or []:
            how = f"`{a.get('check')}`" if a.get("kind") == "automated" else "; ".join(a.get("steps") or [])
            L.append(f"- **{a.get('id')}** ({a.get('kind')}) Given {_s(a.get('given'))}, when {_s(a.get('when'))}, "
                     f"then {_s(a.get('then'))}. Check: {how}")
    if spec.get("screens"):
        L.append("\n## Screens (the fewest that do the job)\n" + _table(["Id", "Screen", "Kind", "Who", "Shows", "Features"],
                 [[x.get("id"), x.get("name"), x.get("kind"), x.get("user"), x.get("shows"), ", ".join(x.get("serves") or [])]
                  for x in spec["screens"]]))
    L.append("\n## Cut list (non-goals)\n" + _table(["Item", "Why", "Revisit when"],
             [[n.get("item"), n.get("why"), n.get("revisit_when")] for n in spec.get("non_goals") or []]))
    L.append("\n## Who does what: code, model, person\n" + _table(
        ["Id", "Decision", "Done by", "Why", "If it fails or is unsure", "Hand-off rule", "Feature"],
        [[d.get("id"), d.get("decision"), d.get("done_by"), d.get("why"), d.get("fallback", ""), d.get("handoff_rule", ""),
          d.get("feature", "")] for d in spec.get("decisions") or []]))
    L.append("\n## Data it reads and writes\n" + _table(["Item", "Reads/writes", "Source", "Sensitivity", "Handling", "If lost"],
             [[d.get("item"), d.get("direction"), d.get("source"), d.get("sensitivity"), d.get("handling", ""),
               d.get("lost_if")] for d in spec.get("data") or []]))
    L.append("\n## Requirements (non-functional)\n" + _table(["Id", "Requirement", "From", "Test"],
             [[r.get("id"), r.get("requirement"), r.get("from"), r.get("test")] for r in spec.get("requirements") or []]))
    L.append("\n## Failure and edge cases\n" + _table(["Id", "Kind", "When", "Tool does", "User sees", "Test"],
             [[e.get("id"), e.get("kind", "failure"), e.get("when"), e.get("tool_does"), e.get("user_sees"), e.get("test")]
              for e in spec.get("failure_cases") or []]))
    L.append("\n## Releases")
    for r in spec.get("releases") or []:
        L.append(f"- **Release {r.get('number')}:** {', '.join(r.get('features') or [])}"
                 + (f"; path {' -> '.join(r.get('path'))}" if r.get("path") else "")
                 + f". Done when: {_s(r.get('acceptance'))}")
    if spec.get("decisions_for_sign_off"):
        L.append("\n## Decisions for sign-off\n" + "\n".join(f"- {d}" for d in spec["decisions_for_sign_off"]))
    L.append("\n## Open questions\n" + ("\n".join(
        f"- {_s(q.get('question'))} (owner: {_s(q.get('owner')) or 'none'}"
        + (f"; blocks {', '.join(q.get('blocks'))}" if q.get("blocks") else "") + ")"
        for q in spec.get("open_questions") or []) or "None."))
    if spec.get("assumptions"):
        L.append("\n## Assumptions\n" + "\n".join(f"- [Assumption] {_s(a.get('text'))} (confirm with {_s(a.get('confirm_with'))})"
                                                 for a in spec["assumptions"]))
    if report is not None and report["findings"]:
        L.append("\n## Spec check findings\n" + "\n".join(
            f"- [{x['severity']}] {x['rule']} {x['where']}: {x['message']}" for x in report["findings"]))
    return "\n".join(L) + "\n"


# ---------- tickets ----------

def draft_tickets(spec):
    """One draft ticket per feature, in build-conductor's ticket shape. Release order, must first."""
    pr = {"must": 0, "should": 1, "could": 2}
    model_feats = {d.get("feature") for d in spec.get("decisions") or [] if d.get("done_by") == "model"}
    out = []
    for f in sorted(spec.get("features") or [], key=lambda f: (f.get("release", 99), pr.get(f.get("priority"), 3))):
        acc = f.get("acceptance") or []
        auto = [a.get("check") for a in acc if a.get("kind") == "automated" and a.get("check")]
        manual = [f"{a.get('id')}: " + "; ".join(a.get("steps") or []) for a in acc if a.get("kind") != "automated"]
        writes_out = any(d.get("direction") in ("writes", "both") and d.get("sensitivity") in ("personal", "secret")
                         and f.get("id") in (d.get("features") or []) for d in spec.get("data") or [])
        out.append({"id": f"B-{f.get('id')}", "title": _s(f.get("title")), "milestone": f"m{f.get('release', 1)}",
                    "role": "code", "done_test": " && ".join(auto) if auto else None,
                    "risk": "high" if (f.get("id") in model_feats or writes_out) else "low",
                    "outside_effect": False, "spec_feature": f.get("id"), "manual_checks": manual,
                    "note": None if auto else "no automated check yet: write one before the build starts"})
    return {"from_spec": spec.get("project"), "spec_version": spec.get("version"), "tickets": out}


# ---------- cli ----------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("init"); a.add_argument("--brief"); a.add_argument("--project", default="")
    a.add_argument("--out", default="product-spec.json"); a.add_argument("--force", action="store_true")
    c = sub.add_parser("check"); c.add_argument("spec"); c.add_argument("--brief"); c.add_argument("--report")
    c.add_argument("--quiet", action="store_true")
    r = sub.add_parser("render"); r.add_argument("spec"); r.add_argument("--out"); r.add_argument("--brief")
    t = sub.add_parser("tickets"); t.add_argument("spec"); t.add_argument("--out")
    h = sub.add_parser("hash"); h.add_argument("file")
    args = ap.parse_args(argv)

    if args.cmd == "hash":
        print(sha256_file(args.file)); return 0
    if args.cmd == "init":
        if os.path.exists(args.out) and not args.force:
            print(f"{args.out} exists; pass --force to replace it", file=sys.stderr); return 2
        ho = load(args.brief) if args.brief else None
        spec = init_spec(args.project or (ho or {}).get("project", ""), ho, args.brief)
        _write(args.out, json.dumps(spec, indent=2) + "\n")
        todos = len([1 for _ in _iter_todos(spec)])
        print(f"Wrote {args.out}: {len(spec['features'])} feature stubs, {todos} TODOs to fill")
        return 0
    try:
        spec = load(args.spec)
    except (OSError, ValueError) as e:
        print(f"Cannot read spec: {e}", file=sys.stderr); return 2
    if args.cmd == "check":
        ho = load(args.brief) if args.brief else None
        rep = check_spec(spec, ho, args.brief)
        if args.report:
            _write(args.report, json.dumps(rep, indent=2) + "\n")
        if not args.quiet:
            print(f"Spec check: {rep['blockers']} blockers, {rep['majors']} majors, {rep['minors']} minors "
                  f"({rep['counts']['features']} features, {rep['counts']['acceptance_tests']} acceptance tests, "
                  f"{rep['counts']['automated_tests']} automated)")
            for x in rep["findings"]:
                print(f"  [{x['severity']}] {x['rule']} {x['where']}: {x['message']}")
        return 0 if rep["ok"] else 1
    if args.cmd == "render":
        ho = load(args.brief) if args.brief else None
        md = render_markdown(spec, check_spec(spec, ho, args.brief))
        if args.out:
            _write(args.out, md); print(f"Wrote {args.out}")
        else:
            sys.stdout.write(md)
        return 0
    if args.cmd == "tickets":
        tk = json.dumps(draft_tickets(spec), indent=2) + "\n"
        if args.out:
            _write(args.out, tk); print(f"Wrote {args.out}")
        else:
            sys.stdout.write(tk)
        return 0


def _iter_todos(v):
    if isinstance(v, dict):
        for x in v.values():
            yield from _iter_todos(x)
    elif isinstance(v, list):
        for x in v:
            yield from _iter_todos(x)
    elif isinstance(v, str) and TODO in v:
        yield v


def _write(path, text):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    sys.exit(main())

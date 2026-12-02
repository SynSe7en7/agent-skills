#!/usr/bin/env python3
"""Check, render and export a small-project architecture file (architecture.json).

One file is the source of truth. This module checks it has every section and that the
sections agree with each other, renders the one-page summary from it, and turns it into
seed writes for an architecture map, so the page, the check and the drawing never drift.

It is the last planning step: it reads the signed product spec and the approved design brief
(and mock-up), so the system is built for what people will actually see and do.

Standard-library Python only. Import it, or run it:

  python3 arch_check.py new <out.json> [--spec product-spec.json] [--design design-brief.json]
                        [--mockup DIR] [--stack stack.json] [--project NAME]
        # prefilled from the spec and design brief when given; blank otherwise
  python3 arch_check.py check <architecture.json> [--spec product-spec.json] [--design design-brief.json] [--json]
        # errors block, warnings advise; with --spec/--design also checks every feature, screen,
        # data item and fallback in them is carried into the architecture
  python3 arch_check.py render <architecture.json> [-o architecture.md]
  python3 arch_check.py board <architecture.json> [--prefix SYS] [-o seed.json]

Exit codes: 0 pass (warnings allowed), 1 errors found, 2 file unreadable.
"""
import argparse
import hashlib
import json
import re
import sys

SCHEMA = "system-architecture/1"

COMPONENT_KINDS = {"source", "ui", "api", "job", "code", "model", "store", "external", "human", "output"}
FLOW_KINDS = {"data", "control", "feedback"}
# Components that live outside the code we write: each needs a fallback.
OUTSIDE_KINDS = {"model", "store", "external"}
# Where a secret may live. Anything else (browser, repo, client bundle, logs) is refused.
SECRET_HOMES = {"server-env", "host-secret-store", "secret-manager", "local-env-file", "ci-secret"}
CLIENT_PLACES = ("browser", "client", "frontend", "mobile app", "static site", "public")
HOSTING_LIMITS = ("timeout", "cold_start", "disk", "db_connections", "sleep")
FIT_VALUES = {"yes", "no", "unknown"}
REVERSAL = {"low", "medium", "high"}
# Patterns that usually mean scale nobody asked for. A decision must justify each one.
SCALE_WORDS = ("kubernetes", "k8s", "microservice", "message queue", "event bus", "kafka",
               "sharding", "shard", "replica", "load balancer", "multi-region", "service mesh",
               "cache layer", "redis cache", "cqrs", "event sourcing")
MAX_COMPONENTS = 12
# The simplicity ladder, lowest rung first. Climb only when the rung below fails a need.
RUNGS = ("no-new-system", "existing-or-off-the-shelf", "script-or-sheet", "single-app", "multi-part-system")

# Strings that look like real credentials. Only the path is ever reported, never the value.
SECRET_VALUE_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\."),          # JWT
    re.compile(r"\b(ghp|gho|ghs|github_pat)_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[abpr]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b[a-z]+://[^\s:/]+:[^\s@/]{6,}@"),                          # URL with password
]
LONG_TOKEN = re.compile(r"[A-Za-z0-9_+\-]{40,}")


def _looks_secret(s):
    if any(p.search(s) for p in SECRET_VALUE_PATTERNS):
        return True
    # A long unbroken run of mixed letters and digits, like an opaque API key.
    for m in LONG_TOKEN.finditer(s):
        t = m.group(0)
        if sum(ch.isdigit() for ch in t) >= 6 and sum(ch.isalpha() for ch in t) >= 6:
            return True
    return False


def blank(project="my-project"):
    """A file with every section, ready to fill. Placeholders are '' so `check` fails until filled."""
    return {
        "schema": SCHEMA,
        "project": project,
        "inputs": {"problem": {"summary": "", "source": ""}, "solution": {"summary": "", "source": ""},
                   "stack": {"source": "", "choices": {}}},
        "goal": "",
        "users": "",
        "scale": {"users": "", "records": "", "requests": "", "stated_by": "assumed"},
        "needs": [],
        "alternatives": [],
        "components": [],
        "stack_fit": [],
        "flows": [],
        "trust_boundaries": [],
        "secrets": [],
        "state": [],
        "hosting": {"target": "", "checks": [{"limit": k, "value": "", "source": "", "fits": "unknown",
                                              "mitigation": ""} for k in HOSTING_LIMITS]},
        "dependencies": [],
        "decisions": [],
        "thin_path": {"steps": [], "done_test": ""},
        "deferred": [],
        "open_questions": [],
    }


def _walk_strings(obj, path="$"):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk_strings(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_strings(v, f"{path}[{i}]")


def _txt(v):
    return isinstance(v, str) and v.strip() != ""


def _is_client(place):
    p = (place or "").lower()
    return any(w in p for w in CLIENT_PLACES)


def check(arch):
    """Return {"ok": bool, "errors": [...], "warnings": [...], "counts": {...}}. Never raises on bad content."""
    E, W = [], []

    def need_list(key):
        v = arch.get(key)
        if not isinstance(v, list) or not v:
            E.append(f"{key}: missing or empty")
            return []
        return v

    if not isinstance(arch, dict):
        return {"ok": False, "errors": ["file is not a JSON object"], "warnings": [], "counts": {}}
    if arch.get("schema") != SCHEMA:
        W.append(f"schema: expected {SCHEMA!r}")
    for k in ("project", "goal", "users"):
        if not _txt(arch.get(k)):
            E.append(f"{k}: missing")

    # Secrets pasted into the file: report the path only.
    for path, s in _walk_strings(arch):
        if path.endswith(".sha256"):
            continue  # file fingerprints the architecture records for its inputs, not credentials
        if _looks_secret(s):
            E.append(f"{path}: looks like a real credential value; name the variable, never paste the value")

    # Scale (the anti-over-engineering rule needs a stated scale).
    scale = arch.get("scale") if isinstance(arch.get("scale"), dict) else {}
    if not any(_txt(scale.get(k)) for k in ("users", "records", "requests")):
        E.append("scale: state expected users, records or requests (even a rough number)")
    if scale.get("stated_by") not in ("goal", "user", "data", "assumed"):
        E.append("scale.stated_by: one of goal, user, data, assumed")
    elif scale.get("stated_by") == "assumed":
        W.append("scale: assumed, not stated; confirm before designing for it")

    comps = need_list("components")
    ids, by_id = [], {}
    for i, c in enumerate(comps):
        cid = c.get("id") if isinstance(c, dict) else None
        if not _txt(cid):
            E.append(f"components[{i}]: missing id")
            continue
        if cid in by_id:
            E.append(f"components: duplicate id {cid!r}")
        ids.append(cid)
        by_id[cid] = c
        if c.get("kind") not in COMPONENT_KINDS:
            E.append(f"component {cid}: kind must be one of {sorted(COMPONENT_KINDS)}")
        for k in ("name", "runs_on", "does"):
            if not _txt(c.get(k)):
                E.append(f"component {cid}: {k} missing")
        if not _txt(c.get("without_it")):
            E.append(f"component {cid}: without_it missing (what breaks if it is removed; if nothing, remove it)")
    if len(comps) > MAX_COMPONENTS:
        W.append(f"components: {len(comps)} is a lot for a small project (soft cap {MAX_COMPONENTS}); merge or defer")

    flows = need_list("flows")
    linked, pairs = set(), set()
    for i, f in enumerate(flows):
        a, b = f.get("from"), f.get("to")
        for end in (a, b):
            if end not in by_id:
                E.append(f"flows[{i}]: unknown component {end!r}")
        if not _txt(f.get("carries")):
            E.append(f"flows[{i}] {a}->{b}: carries missing")
        if f.get("kind", "data") not in FLOW_KINDS:
            E.append(f"flows[{i}] {a}->{b}: kind must be one of {sorted(FLOW_KINDS)}")
        linked.update([a, b])
        pairs.add((a, b))
    for cid in ids:
        if cid not in linked:
            E.append(f"component {cid}: not in any flow (orphan); link it or remove it")

    # Trust boundaries: every browser-side, outside or human component sits on one.
    tbs = need_list("trust_boundaries")
    on_boundary = set()
    for i, t in enumerate(tbs):
        btw = t.get("between") or []
        if not (isinstance(btw, list) and len(btw) == 2 and all(x in by_id for x in btw)):
            E.append(f"trust_boundaries[{i}]: between must name two known components")
        else:
            on_boundary.update(btw)
        for k in ("crosses", "check"):
            if not _txt(t.get(k)):
                E.append(f"trust_boundaries[{i}]: {k} missing (what crosses, and how it is checked)")
    for cid, c in by_id.items():
        if (c.get("kind") in OUTSIDE_KINDS | {"ui", "human", "source"} or _is_client(c.get("runs_on"))) \
                and cid not in on_boundary:
            E.append(f"component {cid}: crosses a trust line but is in no trust boundary")

    # Secrets: server only, never in browser, repo or logs.
    secrets = arch.get("secrets")
    if not isinstance(secrets, list):
        E.append("secrets: missing (use [] only if the system truly has no keys, and say why in a decision)")
        secrets = []
    elif not secrets and any(c.get("kind") in OUTSIDE_KINDS for c in by_id.values()):
        E.append("secrets: empty, but the system talks to outside services; list each key, or say in a decision why none is needed")
    for i, s in enumerate(secrets):
        name = s.get("name", f"secrets[{i}]")
        if not _txt(s.get("name")):
            E.append(f"secrets[{i}]: name missing (the variable name, never the value)")
        users = s.get("used_by") or []
        users = [users] if isinstance(users, str) else users
        if not users:
            E.append(f"secret {name}: used_by missing")
        for u in users:
            if u not in by_id:
                E.append(f"secret {name}: used_by unknown component {u!r}")
            elif _is_client(by_id[u].get("runs_on")) or by_id[u].get("kind") == "ui":
                E.append(f"secret {name}: used by {u}, which runs in the browser or client; move the call behind a server component")
        if s.get("lives_in") not in SECRET_HOMES:
            E.append(f"secret {name}: lives_in must be one of {sorted(SECRET_HOMES)}")
        never = {x.lower() for x in (s.get("never_in") or [])}
        for place in ("browser", "repo", "logs"):
            if place not in never:
                E.append(f"secret {name}: never_in must include {place!r}")
        if s.get("public_ok") is True:
            W.append(f"secret {name}: marked public_ok; make sure the provider designed it for browsers and row rules guard the data")
        if not _txt(s.get("if_leaked")):
            W.append(f"secret {name}: if_leaked missing (how to rotate it, and what it can reach)")

    # State: one source of truth per item.
    state = need_list("state")
    seen = {}
    for i, st in enumerate(state):
        item = st.get("item")
        if not _txt(item):
            E.append(f"state[{i}]: item missing")
            continue
        key = item.strip().lower()
        if key in seen:
            E.append(f"state {item!r}: listed twice; one row and one source of truth per item")
        seen[key] = st
        sot = st.get("source_of_truth")
        if isinstance(sot, list):
            E.append(f"state {item!r}: source_of_truth is a list; pick one, list the others as copies")
        elif sot not in by_id:
            E.append(f"state {item!r}: source_of_truth {sot!r} is not a component")
        elif by_id[sot].get("kind") not in ("store", "source", "external") and not st.get("ephemeral"):
            W.append(f"state {item!r}: held by {sot} ({by_id[sot].get('kind')}); is that durable on this host?")
        for j, cp in enumerate(st.get("copies") or []):
            if not _txt(cp.get("where")) or not _txt(cp.get("refresh")):
                E.append(f"state {item!r}: copies[{j}] needs where and refresh (how it stays in step)")
        if not _txt(st.get("lost_if")):
            W.append(f"state {item!r}: lost_if missing (what happens when the source goes away)")

    # Hosting fit.
    host = arch.get("hosting") if isinstance(arch.get("hosting"), dict) else {}
    if not _txt(host.get("target")):
        E.append("hosting.target: missing (where it runs; 'local only' is a valid answer)")
    got = {}
    for i, hc in enumerate(host.get("checks") or []):
        lim = hc.get("limit")
        got[lim] = hc
        if hc.get("fits") not in FIT_VALUES:
            E.append(f"hosting {lim}: fits must be yes, no or unknown")
        if not _txt(hc.get("value")):
            E.append(f"hosting {lim}: value missing (the limit on this host)")
        if hc.get("fits") in ("no", "unknown") and not _txt(hc.get("mitigation")):
            E.append(f"hosting {lim}: does not fit or is unknown, and has no mitigation")
        if hc.get("fits") == "unknown":
            W.append(f"hosting {lim}: unverified; check the host's docs before building on it")
        if not _txt(hc.get("source")):
            W.append(f"hosting {lim}: no source (docs link, or 'measured'); figures from memory go stale")
    for lim in HOSTING_LIMITS:
        if lim not in got:
            E.append(f"hosting: no check for {lim}")

    # A fallback for every outside dependency.
    deps = arch.get("dependencies") if isinstance(arch.get("dependencies"), list) else []
    covered = set()
    for i, d in enumerate(deps):
        comp = d.get("component")
        covered.add(comp)
        nm = d.get("name") or comp or f"dependencies[{i}]"
        if comp not in by_id:
            E.append(f"dependency {nm}: component {comp!r} unknown")
        if not _txt(d.get("fallback")) or d.get("fallback", "").strip().lower() in ("none", "n/a", "-"):
            E.append(f"dependency {nm}: fallback missing; say what the tool does when it is down")
        if not _txt(d.get("user_sees")):
            E.append(f"dependency {nm}: user_sees missing (the message or badge shown in fallback)")
        t = d.get("timeout_s")
        if not isinstance(t, (int, float)) or isinstance(t, bool) or t <= 0:
            E.append(f"dependency {nm}: timeout_s missing; every outside call needs a deadline")
        fails = d.get("failures") or []
        if not {"down", "slow"} <= set(fails):
            W.append(f"dependency {nm}: failures should cover at least down and slow")
    for cid, c in by_id.items():
        if c.get("kind") in OUTSIDE_KINDS and cid not in covered:
            E.append(f"component {cid} ({c.get('kind')}): outside dependency with no fallback entry")

    # Decisions: choice, why, what would change it.
    decs = need_list("decisions")
    dec_text = ""
    dec_comps = set()
    for i, d in enumerate(decs):
        did = d.get("id", f"decisions[{i}]")
        for k in ("choice", "why", "would_change_if"):
            if not _txt(d.get(k)):
                E.append(f"decision {did}: {k} missing")
        if d.get("reversal_cost") not in REVERSAL:
            W.append(f"decision {did}: reversal_cost should be low, medium or high")
        dec_comps.update(d.get("components") or [])
        dec_text += " " + " ".join(str(d.get(k, "")) for k in ("choice", "why", "components")).lower()

    # Over-engineering: scale words need a decision that justifies them.
    comp_text = " ".join(f"{c.get('name', '')} {c.get('does', '')} {c.get('runs_on', '')}"
                         for c in by_id.values()).lower()
    for w in SCALE_WORDS:
        if re.search(rf"\b{re.escape(w)}\b", comp_text) and not re.search(rf"\b{re.escape(w)}\b", dec_text):
            E.append(f"over-engineering: {w!r} appears with no decision justifying it against the stated scale")

    # Thinnest end-to-end path.
    tp = arch.get("thin_path") if isinstance(arch.get("thin_path"), dict) else {}
    steps = tp.get("steps") or []
    if len(steps) < 2:
        E.append("thin_path.steps: needs at least two components, input to output")
    for s in steps:
        if s not in by_id:
            E.append(f"thin_path: unknown component {s!r}")
    for a, b in zip(steps, steps[1:]):
        if a in by_id and b in by_id and (a, b) not in pairs:
            E.append(f"thin_path: no flow from {a} to {b}")
    if steps and steps[-1] in by_id and by_id[steps[-1]].get("kind") not in ("output", "ui", "human", "store"):
        W.append("thin_path: should end where a person sees the result")
    if not _txt(tp.get("done_test")):
        E.append("thin_path.done_test: missing (one check that proves the path works end to end)")

    # Inputs: the problem, the proposed solution and the preferred stack this design answers to.
    inp = arch.get("inputs") if isinstance(arch.get("inputs"), dict) else {}
    for k in ("problem", "solution"):
        v = inp.get(k) if isinstance(inp.get(k), dict) else {}
        if not _txt(v.get("summary")):
            E.append(f"inputs.{k}.summary: missing (what discovery found / what is proposed, in one or two lines)")
        if not _txt(v.get("source")):
            W.append(f"inputs.{k}.source: missing (the file or message it came from)")
    stack = inp.get("stack") if isinstance(inp.get("stack"), dict) else {}
    choices = stack.get("choices") if isinstance(stack.get("choices"), dict) else {}
    if not choices:
        W.append("inputs.stack: no preferred stack given; every technology choice must then stand on a decision")

    # Needs: every need from the problem or solution is met by a component; every component serves a need.
    needs = need_list("needs")
    served = set()
    for c in by_id.values():
        for nid in c.get("serves") or []:
            if nid not in {n.get("id") for n in needs if isinstance(n, dict)}:
                E.append(f"component {c.get('id')}: serves unknown need {nid!r}")
            else:
                served.add(c.get("id"))
    for i, n in enumerate(needs):
        nid = n.get("id", f"needs[{i}]")
        if not _txt(n.get("need")):
            E.append(f"need {nid}: text missing")
        if n.get("from") not in ("problem", "solution", "data", "user", "constraint"):
            E.append(f"need {nid}: from must be problem, solution, data, user or constraint")
        met = n.get("met_by") or []
        if not met:
            E.append(f"need {nid}: met_by is empty; the design does not answer it (or move it to deferred)")
        for m in met:
            if m not in by_id:
                E.append(f"need {nid}: met_by unknown component {m!r}")
            served.add(m)
    for cid in by_id:
        if needs and cid not in served:
            E.append(f"component {cid}: serves no listed need; name the need in `serves` or remove the part")

    # First principles: simpler options were weighed before building anything.
    alts = arch.get("alternatives") if isinstance(arch.get("alternatives"), list) else []
    if not isinstance(arch.get("alternatives"), list) or not alts:
        E.append("alternatives: missing; weigh at least no new system and an existing or off-the-shelf tool first")
    rungs = set()
    for i, al in enumerate(alts):
        rung = al.get("rung")
        rungs.add(rung)
        if rung not in RUNGS:
            E.append(f"alternatives[{i}]: rung must be one of {list(RUNGS)}")
        if not _txt(al.get("option")):
            E.append(f"alternatives[{i}]: option missing")
        if not al.get("chosen") and not _txt(al.get("rejected_because")):
            E.append(f"alternatives[{i}] {al.get('option', '')}: rejected_because missing (which need it fails)")
    if alts:
        for r in ("no-new-system", "existing-or-off-the-shelf"):
            if r not in rungs:
                E.append(f"alternatives: the {r!r} option was not weighed")
        chosen = [al for al in alts if al.get("chosen")]
        if len(chosen) != 1:
            E.append("alternatives: mark exactly one option chosen")
    if needs and not any(n.get("user_facing") for n in needs):
        W.append("needs: none marked user_facing; the spec step needs at least one capability a person uses")

    # Stack fit: each built component maps to the preferred stack, or a decision says why not.
    fit_rows = arch.get("stack_fit") if isinstance(arch.get("stack_fit"), list) else []
    if not isinstance(arch.get("stack_fit"), list):
        E.append("stack_fit: missing")
    fit_by = {}
    for i, r in enumerate(fit_rows):
        comp = r.get("component")
        fit_by[comp] = r
        if comp not in by_id:
            E.append(f"stack_fit[{i}]: unknown component {comp!r}")
        if r.get("fits") not in ("yes", "partial", "no", "outside"):
            E.append(f"stack_fit {comp}: fits must be yes, partial, no or outside")
        if not _txt(r.get("uses")):
            E.append(f"stack_fit {comp}: uses missing (the stack item or technology)")
        if choices and r.get("fits") == "yes" and r.get("uses") not in choices.values() \
                and not any(str(r.get("uses", "")).lower() in str(v).lower() for v in choices.values()):
            W.append(f"stack_fit {comp}: says it fits but {r.get('uses')!r} is not in the preferred stack")
        if r.get("fits") in ("partial", "no", "outside"):
            if not _txt(r.get("note")):
                E.append(f"stack_fit {comp}: {r.get('fits')} with no note on the gap")
            if comp not in dec_comps and str(r.get("uses", "")).lower() not in dec_text:
                E.append(f"stack_fit {comp}: {r.get('fits')} fit needs a decision naming {comp!r} or {r.get('uses')!r}")
    for cid, c in by_id.items():
        if c.get("kind") not in ("human", "source") and cid not in fit_by:
            E.append(f"component {cid}: no stack_fit row")

    if not isinstance(arch.get("deferred"), list):
        W.append("deferred: missing; list what was left out on purpose and what would bring it back")

    counts = {"needs": len(arch.get("needs") or []), "components": len(comps), "flows": len(flows), "secrets": len(secrets), "state": len(state),
              "dependencies": len(deps), "decisions": len(decs), "errors": len(E), "warnings": len(W)}
    return {"ok": not E, "errors": E, "warnings": W, "counts": counts}


def _mid(cid):
    # Prefixed so ids like "end" or "graph" never clash with diagram keywords.
    return "c_" + re.sub(r"[^A-Za-z0-9_]", "_", str(cid))


def _mermaid(arch):
    shape = {"store": ("[(", ")]"), "human": ("([", "])"), "model": ("{{", "}}"), "external": ("[/", "/]"),
             "ui": ("[", "]"), "output": ("[[", "]]")}
    lines = ["flowchart LR"]
    for c in arch.get("components", []):
        a, b = shape.get(c.get("kind"), ("[", "]"))
        lab = str(c.get("name", c.get("id"))).replace('"', "'")
        lines.append(f'  {_mid(c["id"])}{a}"{lab}"{b}')
    for f in arch.get("flows", []):
        arrow = "-.->" if f.get("kind") == "feedback" else ("==>" if f.get("kind") == "control" else "-->")
        lab = str(f.get("carries", "")).replace('"', "'").replace("|", "/")
        lines.append(f'  {_mid(f["from"])} {arrow}|"{lab}"| {_mid(f["to"])}')
    return "\n".join(lines)


def _table(rows, cols, heads):
    out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
    for r in rows:
        cells = []
        for c in cols:
            v = r.get(c, "")
            if isinstance(v, list):
                v = ", ".join(x if isinstance(x, str) else json.dumps(x) for x in v)
            cells.append(str(v if v is not None else "").replace("|", "/").replace("\n", " "))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def render(arch, result=None):
    """The one-page summary, built only from the file."""
    result = result or check(arch)
    sc = arch.get("scale", {})
    hp = arch.get("hosting", {})
    tp = arch.get("thin_path", {})
    copies = []
    for st in arch.get("state", []):
        cs = "; ".join(f"{c.get('where')} ({c.get('refresh')})" for c in st.get("copies") or []) or "none"
        copies.append({**st, "copies_txt": cs})
    inp = arch.get("inputs") if isinstance(arch.get("inputs"), dict) else {}
    ch = (inp.get("stack") or {}).get("choices") or {}
    stack_txt = ", ".join(f"{k}: {v}" for k, v in ch.items()) or "none given"
    status = "PASS" if result["ok"] else f"FAIL ({len(result['errors'])} errors)"
    parts = [
        f"# Architecture: {arch.get('project', '')}",
        f"**Goal:** {arch.get('goal', '')}  \n**Users:** {arch.get('users', '')}  \n"
        f"**Scale:** users {sc.get('users') or '?'}, records {sc.get('records') or '?'}, "
        f"requests {sc.get('requests') or '?'} (stated by {sc.get('stated_by', '?')})  \n"
        f"**Check:** {status}, "
        f"{len(result['warnings'])} warnings.",
        "## What this answers",
        f"**Problem:** {inp.get('problem', {}).get('summary', '')} ({inp.get('problem', {}).get('source', 'no source')})  \n"
        f"**Proposed solution:** {inp.get('solution', {}).get('summary', '')} "
        f"({inp.get('solution', {}).get('source', 'no source')})  \n"
        f"**Preferred stack:** {stack_txt} ({inp.get('stack', {}).get('source', 'none given')})",
        _table(arch.get("needs", []), ["id", "need", "from", "user_facing", "met_by"],
               ["Need", "What", "From", "User-facing", "Met by"]),
        "## Simplest workable option (first principles)",
        _table(arch.get("alternatives", []), ["rung", "option", "chosen", "rejected_because"],
               ["Rung", "Option", "Chosen", "Rejected because"]),
        "## Components and data flow", "```mermaid\n" + _mermaid(arch) + "\n```",
        _table(arch.get("components", []), ["id", "kind", "runs_on", "does", "serves", "without_it"],
               ["Id", "Kind", "Runs on", "Does", "Serves", "Without it"]),
        "## Fit with the preferred stack",
        _table(arch.get("stack_fit", []), ["component", "uses", "fits", "note"],
               ["Component", "Uses", "Fits", "Gap or note"]),
        "## Thinnest end-to-end path (build first)",
        " -> ".join(tp.get("steps", [])) + f"  \n**Done when:** {tp.get('done_test', '')}",
        "## Trust boundaries",
        _table(arch.get("trust_boundaries", []), ["name", "between", "crosses", "check"],
               ["Boundary", "Between", "What crosses", "How it is checked"]),
        "## Secrets (names only, never values)",
        _table(arch.get("secrets", []), ["name", "used_by", "lives_in", "never_in", "if_leaked"],
               ["Variable", "Used by", "Lives in", "Never in", "If leaked"]),
        "## State: one source of truth per item",
        _table(copies, ["item", "source_of_truth", "copies_txt", "lost_if"],
               ["Item", "Source of truth", "Copies (refresh)", "Lost if"]),
        f"## Hosting fit: {hp.get('target', '')}",
        _table(hp.get("checks", []), ["limit", "value", "fits", "mitigation", "source"],
               ["Limit", "Value", "Fits", "Mitigation", "Source"]),
        "## Fallbacks for outside dependencies",
        _table(arch.get("dependencies", []), ["name", "failures", "timeout_s", "fallback", "user_sees"],
               ["Dependency", "Failures", "Timeout s", "Fallback", "User sees"]),
        "## Decisions",
        _table(arch.get("decisions", []), ["id", "choice", "why", "would_change_if", "reversal_cost"],
               ["Id", "Choice", "Why", "Would change if", "Reversal"]),
    ]
    if arch.get("deferred"):
        parts += ["## Deferred on purpose",
                  _table(arch["deferred"], ["item", "why_not_now", "bring_back_when"],
                         ["Item", "Why not now", "Bring back when"])]
    if arch.get("open_questions"):
        parts += ["## Open questions", "\n".join(f"- {q}" for q in arch["open_questions"])]
    if result["errors"] or result["warnings"]:
        parts += ["## Check findings", "\n".join([f"- ERROR {e}" for e in result["errors"]] +
                                                 [f"- warning {w}" for w in result["warnings"]])]
    return "\n\n".join(parts) + "\n"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def _slug(t):
    return re.sub(r"[^a-z0-9]+", "-", str(t or "").lower()).strip("-")[:40] or "part"


def _norm(t):
    return re.sub(r"\s+", " ", str(t or "").lower()).strip()


def from_spec(spec, brief=None, stack=None, spec_path=None, brief_path=None, mockup=None, stack_path=None, project=None):
    """Prefill architecture.json from the product spec and the design brief.

    Carries over what is already decided (needs, screens, data, model fallbacks, cut list, options weighed,
    the release-1 test) and leaves the architecture's own choices ('' fields) for the designer to fill.
    """
    a = blank(project or spec.get("project") or "my-project")
    a["builds_on"] = {"spec": {"path": spec_path, "sha256": sha256_file(spec_path)} if spec_path else None,
                      "design_brief": {"path": brief_path, "sha256": sha256_file(brief_path)} if brief_path else None,
                      "mockup": mockup}
    prob, sol = spec.get("problem") or {}, spec.get("solution") or {}
    ev = (prob.get("evidence") or [{}])[0]
    a["inputs"]["problem"] = {"summary": prob.get("summary", ""), "source": ev.get("source") or spec_path or ""}
    a["inputs"]["solution"] = {"summary": sol.get("summary", ""), "source": sol.get("source") or spec_path or ""}
    if stack:
        a["inputs"]["stack"] = {"source": stack_path or "", "choices": {k: v for k, v in stack.items() if k != "note"}}
    a["goal"] = spec.get("goal", "")
    users = spec.get("users") or []
    a["users"] = "; ".join(f"{u.get('role')} ({u.get('how_many')}, {u.get('device')})" for u in users if u.get("role"))
    a["scale"] = {"users": "; ".join(f"{u.get('role')}: {u.get('how_many')}" for u in users if u.get("how_many")),
                  "records": "", "requests": "", "stated_by": "user" if users else "assumed"}
    need_of = {}
    for i, f in enumerate(spec.get("features") or [], 1):
        nid = f"N{i}"
        need_of[f.get("id")] = nid
        a["needs"].append({"id": nid, "need": f.get("need") or f.get("title", ""), "from": "user", "user_facing": True,
                           "feature": f.get("id"), "met_by": []})
    base = len(a["needs"])
    for i, r in enumerate(spec.get("requirements") or [], 1):
        a["needs"].append({"id": f"N{base + i}", "need": r.get("requirement", ""), "from": "constraint",
                           "user_facing": False, "requirement": r.get("id"), "met_by": []})
    screens = (brief or {}).get("screens") or spec.get("screens") or []
    for sc in screens:
        a["components"].append({"id": _slug(sc.get("name")), "name": sc.get("name", ""), "kind": "ui",
                                "runs_on": sc.get("runs_on") or "browser", "does": sc.get("purpose") or sc.get("shows", ""),
                                "serves": [need_of[f] for f in sc.get("serves") or [] if f in need_of],
                                "without_it": "", "screen": sc.get("id")})
    for c in a["components"]:
        for nid in c["serves"]:
            next(n for n in a["needs"] if n["id"] == nid)["met_by"].append(c["id"])
    fails = spec.get("failure_cases") or []
    for d in spec.get("decisions") or []:
        if d.get("done_by") != "model":
            continue
        cid = f"model-{_slug(d.get('id'))}"
        a["components"].append({"id": cid, "name": "", "kind": "model", "runs_on": "", "does": d.get("decision", ""),
                                "serves": [need_of[d["feature"]]] if d.get("feature") in need_of else [],
                                "without_it": "", "decision": d.get("id")})
        sees = next((e.get("user_sees") for e in fails if e.get("kind", "failure") == "failure"
                     and any(w in _norm(e.get("tool_does")) for w in _norm(d.get("fallback")).split()[:3])), "")
        for nid in a["components"][-1]["serves"]:
            next(n for n in a["needs"] if n["id"] == nid)["met_by"].append(cid)
        a["dependencies"].append({"component": cid, "name": "", "failures": ["down", "slow"],
                                  "fallback": d.get("fallback", ""), "user_sees": sees, "timeout_s": None})
    a["state"] = [{"item": x.get("item", ""), "source_of_truth": "", "copies": [], "lost_if": x.get("lost_if", "")}
                  for x in spec.get("data") or []]
    a["alternatives"] = [{"option": w.get("option", ""), "rung": w.get("rung", ""), "chosen": bool(w.get("chosen")),
                          ("why" if w.get("chosen") else "rejected_because"): w.get("reason", "")}
                         for w in spec.get("why_this_shape") or []]
    a["deferred"] = [{"item": n.get("item", ""), "why_not_now": n.get("why", ""), "bring_back_when": n.get("revisit_when", "")}
                     for n in spec.get("non_goals") or []]
    r1 = next((r for r in spec.get("releases") or [] if r.get("number") == 1), {})
    a["thin_path"] = {"steps": [], "done_test": r1.get("acceptance", "")}
    a["open_questions"] = [q.get("question", "") for q in spec.get("open_questions") or [] if q.get("question")]
    return a


def trace(arch, spec=None, brief=None, spec_path=None, brief_path=None):
    """Check the architecture carries everything the spec and design brief decided. Returns (errors, warnings)."""
    E, W = [], []
    comps = {c.get("id"): c for c in arch.get("components") or [] if isinstance(c, dict)}
    rec = arch.get("builds_on") or {}
    for key, path in (("spec", spec_path), ("design_brief", brief_path)):
        r = rec.get(key) or {}
        if path and r.get("sha256") and r["sha256"] != sha256_file(path):
            E.append(f"builds_on.{key}: {path} changed after this architecture was written; re-read it and update")
    if spec:
        needs = arch.get("needs") or []
        rel1 = next((r for r in spec.get("releases") or [] if r.get("number") == 1), {})
        for f in spec.get("features") or []:
            if f.get("id") not in (rel1.get("features") or []):
                continue
            mine = [n for n in needs if n.get("feature") == f.get("id") or _norm(n.get("need")) == _norm(f.get("need"))]
            if not mine:
                E.append(f"spec feature {f.get('id')} ({f.get('title')}): no need in the architecture")
            elif not any(n.get("met_by") for n in mine):
                E.append(f"spec feature {f.get('id')}: its need is met by no component")
        for r in spec.get("requirements") or []:
            if not any(n.get("requirement") == r.get("id") or _norm(n.get("need")) == _norm(r.get("requirement")) for n in needs):
                W.append(f"spec requirement {r.get('id')}: not carried as a need")
        items = {_norm(s.get("item")) for s in arch.get("state") or []}
        for d in spec.get("data") or []:
            if _norm(d.get("item")) not in items:
                E.append(f"spec data '{d.get('item')}': no state row (where it lives, one source of truth)")
        models = [c for c in comps.values() if c.get("kind") == "model"]
        for d in spec.get("decisions") or []:
            if d.get("done_by") == "model" and not models:
                E.append(f"spec decision {d.get('id')} is done by a model, but the architecture has no model component")
        deferred = " ".join(_norm(x.get("item")) for x in arch.get("deferred") or [])
        for n in spec.get("non_goals") or []:
            if _norm(n.get("item")) not in deferred:
                W.append(f"spec non-goal '{n.get('item')}': not in deferred (keep the cut visible)")
        weighed = " ".join(_norm(x.get("option")) for x in arch.get("alternatives") or [])
        for w in spec.get("why_this_shape") or []:
            if _norm(w.get("option")) not in weighed:
                W.append(f"option the spec weighed dropped from alternatives: '{w.get('option')}'")
        acc = rel1.get("acceptance")
        if acc and _norm(acc) not in _norm((arch.get("thin_path") or {}).get("done_test")):
            W.append("thin_path.done_test: does not include the spec's release-1 acceptance test")
    if brief:
        names = {_norm(c.get("name")) for c in comps.values()}
        screens_by = {c.get("screen") for c in comps.values() if c.get("screen")}
        for sc in brief.get("screens") or []:
            if sc.get("id") not in screens_by and _norm(sc.get("name")) not in names:
                E.append(f"design screen {sc.get('id')} ({sc.get('name')}): no component draws it")
        shown = " ".join(_norm(d.get("user_sees")) for d in arch.get("dependencies") or [])
        for sc in brief.get("screens") or []:
            for st in sc.get("states") or []:
                if st.get("exact_text") and _norm(st["exact_text"]) not in shown:
                    E.append(f"design state {sc.get('id')}-{st.get('key')}: no dependency fallback shows "
                             f"\"{st['exact_text']}\" (put the exact text in user_sees)")
    return E, W


# Component kind -> architecture-map node kind (source, agent, code, check, human, output, store).
NODE_KIND = {"source": "source", "ui": "output", "api": "code", "job": "code", "code": "code",
             "model": "agent", "store": "store", "external": "source", "human": "human", "output": "output"}


def board_seed(arch, prefix=None, system_id=None):
    """Seed writes for an architecture map: meta doc, one node per component, one edge per flow.

    Returns {"writes": [...], "codes": {component id: node code}}. Write shape: {op, collection, doc_id, data}.
    Node positions are left out so the map lays itself out. Status stays null: nothing has run yet.
    """
    sid = system_id or re.sub(r"[^a-z0-9-]+", "-", str(arch.get("project", "system")).lower()).strip("-") or "system"
    pre = (prefix or re.sub(r"[^A-Z]", "", str(arch.get("project", "SYS")).upper())[:3] or "SYS")[:4]
    if len(pre) < 2:
        pre = (pre + "SYS")[:3]
    codes, writes = {}, []
    order = []
    for cid in list(arch.get("thin_path", {}).get("steps", [])) + [c.get("id") for c in arch.get("components", [])]:
        if cid and cid not in order:
            order.append(cid)
    comps = {c["id"]: c for c in arch.get("components", []) if c.get("id")}
    handoff = {d.get("component"): d.get("fallback") for d in arch.get("dependencies", [])}
    n = 0
    for cid in order:
        if cid not in comps:
            continue
        n += 1
        codes[cid] = f"{pre}-{n:02d}"
    writes.append({"op": "set", "collection": "meta", "doc_id": "architecture", "data": {
        "enabled": True, "systems": [{"id": sid, "name": arch.get("project", sid), "prefix": pre}],
        "last_n": {sid: n}, "stale_hours": 24}})
    for cid in order:
        if cid not in comps:
            continue
        c, code = comps[cid], codes[cid]
        planned = "" if c.get("built") else " (planned)"
        writes.append({"op": "set", "collection": "nodes", "doc_id": code.lower(), "data": {
            "code": code, "system": sid, "kind": NODE_KIND.get(c.get("kind"), "code"),
            "title": c.get("name", cid), "does": f"{c.get('does', '')}{planned}",
            "where": c.get("where", ""), "spec": {"model": c.get("model", ""), "runs_on": c.get("runs_on", "")},
            "handoff": handoff.get(cid, ""), "status": None, "directions": [], "tickets": [],
            "version": 1, "history": [], "arch_id": cid}})
    for f in arch.get("flows", []):
        a, b = codes.get(f.get("from")), codes.get(f.get("to"))
        if not a or not b:
            continue
        writes.append({"op": "set", "collection": "edges", "doc_id": f"e-{a}-{b}".lower(), "data": {
            "from": a.lower(), "to": b.lower(), "label": f.get("carries", ""),
            "kind": f.get("kind", "data"), "note": f.get("note", ""), "last": None}})
    return {"writes": writes, "codes": codes}


def _load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError) as e:
        print(f"cannot read {path}: {e}", file=sys.stderr)
        sys.exit(2)


def _out(text, path):
    if path:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"wrote {path}")
    else:
        sys.stdout.write(text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new"); p.add_argument("out"); p.add_argument("--project")
    p.add_argument("--spec"); p.add_argument("--design"); p.add_argument("--mockup"); p.add_argument("--stack")
    p = sub.add_parser("check"); p.add_argument("file"); p.add_argument("--json", action="store_true")
    p.add_argument("--spec"); p.add_argument("--design")
    p = sub.add_parser("render"); p.add_argument("file"); p.add_argument("-o", "--out")
    p = sub.add_parser("board"); p.add_argument("file"); p.add_argument("--prefix"); p.add_argument("--system")
    p.add_argument("-o", "--out")
    a = ap.parse_args(argv)

    if a.cmd == "new":
        if a.spec:
            arch = from_spec(_load(a.spec), _load(a.design) if a.design else None, _load(a.stack) if a.stack else None,
                             a.spec, a.design, a.mockup, a.stack, a.project)
        else:
            arch = blank(a.project or "my-project")
        _out(json.dumps(arch, indent=2) + "\n", a.out)
        return 0
    arch = _load(a.file)
    if a.cmd == "check":
        r = check(arch)
        if a.spec or a.design:
            te, tw = trace(arch, _load(a.spec) if a.spec else None, _load(a.design) if a.design else None, a.spec, a.design)
            r["errors"] += te
            r["warnings"] += tw
            r["ok"] = not r["errors"]
        if a.json:
            print(json.dumps(r, indent=2))
        else:
            print(f"Architecture check: {'PASS' if r['ok'] else 'FAIL'}, "
                  f"{len(r['errors'])} errors, {len(r['warnings'])} warnings")
            for e in r["errors"]:
                print(f"  ERROR   {e}")
            for w in r["warnings"]:
                print(f"  warning {w}")
        return 0 if r["ok"] else 1
    if a.cmd == "render":
        r = check(arch)
        _out(render(arch, r), a.out)
        return 0 if r["ok"] else 1
    if a.cmd == "board":
        _out(json.dumps(board_seed(arch, a.prefix, a.system), indent=2) + "\n", a.out)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())

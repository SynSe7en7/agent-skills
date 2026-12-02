#!/usr/bin/env python3
"""wfctl: one workflow config file that the running code reads and the board edits.

Stand-alone, standard library only. Copy this file into any repo.

A workflow file (workflows/<id>.json) is the single source of truth at run time:

  {"workflow": "support-router", "name": "Support ticket router", "prefix": "SUP",
   "version": 4, "updated": "...", "updated_by": "...",
   "nodes": {
     "SUP-02": {"title": "Classify ticket", "enabled": true, "required": false,
                "settings": {
                  "min_confidence": {"type": "number", "value": 0.8, "min": 0.5, "max": 0.99, "label": "..."},
                  "model":          {"type": "choice", "value": "model-a", "options": ["model-a", "model-b"]},
                  "instructions":   {"type": "text",   "value": "...", "max": 4000},
                  "routes":         {"type": "routes", "targets": ["billing", "tech", "person"],
                                     "fields": ["category", "confidence"],
                                     "value": {"rules": [{"if": {"field": "category", "op": "equals", "value": "billing"}, "to": "billing"}],
                                               "default": "person"}}}}}}

Setting types: bool, number (optional integer/min/max), choice (options), text (max), routes.
A node with "required": true can never be switched off. A setting with "locked": true can't be changed here.

Code reads it:            wf = Workflow.load("workflows/support-router.json")
                          if wf.on("SUP-02"): t = wf.get("SUP-02", "min_confidence")
                          target, why = wf.route("SUP-03", record)
                          rep = wf.report(by="pipeline"); rep.node("SUP-02", "ok", out=12); rep.write("runs/latest.json")

Changes, from chat or from the board, go through one door:
  wfctl.py apply  workflows/x.json changes.json   # [{id, node, key, to, from?, by?, note?}]
  wfctl.py set    workflows/x.json SUP-02 min_confidence 0.85 --from 0.7 --by chat
Each change is checked against the setting's type and bounds (NaN and Infinity are refused). If "from" is given and
the file no longer holds that value, the change is refused as a conflict, so nobody overwrites an edit they never saw.
`set` requires --from (the value you saw with `show`) unless --force is given, and reports the value it replaced.
Its output carries `changes_writes`: a `changes` doc for the board, so chat edits show there and the Live rule sees them.

Other commands:
  validate <file>            check a file; exit 1 on problems
  show <file>                print the current values
  board <file>               print board writes ({op, collection, doc_id, data}) that mirror the file
  post-run <run.json>        print board writes for a run summary (runs doc + node statuses + edge counts)
  changes-writes <out.json>  print `changes` updates (applied/rejected) for the output of apply
"""
import argparse, copy, datetime as dt, hashlib, json, math, os, sys, tempfile

OPS = ("equals", "not_equals", "contains", "in", "gte", "lte")
TYPES = ("bool", "number", "choice", "text", "routes")


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def config_hash(doc):
    """Hash of everything that changes behaviour: node switches and setting values (not labels or dates)."""
    core = {c: {"enabled": n.get("enabled", True),
                "settings": {k: s.get("value") for k, s in sorted((n.get("settings") or {}).items())}}
            for c, n in sorted(doc.get("nodes", {}).items())}
    return hashlib.sha256(json.dumps(core, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:12]


# ----------------------------------------------------------------------------- validation
def check_value(spec, v):
    """Return None if v is allowed for this setting, else a plain reason."""
    t = spec.get("type")
    if t == "bool":
        return None if isinstance(v, bool) else "must be true or false"
    if t == "number":
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return "must be a number"
        if not math.isfinite(v):  # NaN passes both bound checks below and breaks every comparison at run time
            return "must be a finite number"
        if spec.get("integer") and int(v) != v:
            return "must be a whole number"
        if "min" in spec and v < spec["min"]:
            return f"must be at least {spec['min']}"
        if "max" in spec and v > spec["max"]:
            return f"must be at most {spec['max']}"
        return None
    if t == "choice":
        return None if v in spec.get("options", []) else "must be one of " + ", ".join(map(str, spec.get("options", [])))
    if t == "text":
        if not isinstance(v, str):
            return "must be text"
        return None if len(v) <= spec.get("max", 4000) else f"is longer than {spec.get('max', 4000)} characters"
    if t == "routes":
        if not isinstance(v, dict) or not isinstance(v.get("rules"), list):
            return "must be {rules: [...], default: target}"
        targets, fields = spec.get("targets", []), spec.get("fields")
        for i, r in enumerate(v["rules"]):
            conds = r.get("if")
            conds = conds if isinstance(conds, list) else [conds]
            for c in conds:
                if not isinstance(c, dict) or c.get("op") not in OPS:
                    return f"rule {i + 1}: op must be one of {', '.join(OPS)}"
                if fields and c.get("field") not in fields:
                    return f"rule {i + 1}: field must be one of {', '.join(fields)}"
                if c["op"] in ("gte", "lte") and (isinstance(c.get("value"), bool) or not isinstance(c.get("value"), (int, float))):
                    return f"rule {i + 1}: {c['op']} needs a number"
                if c["op"] == "in" and not isinstance(c.get("value"), list):
                    return f"rule {i + 1}: in needs a list"
            if r.get("to") not in targets:
                return f"rule {i + 1}: target must be one of {', '.join(targets)}"
        if v.get("default") not in targets:
            return "default target must be one of " + ", ".join(targets)
        return None
    return f"unknown setting type {t!r}"


def validate(doc):
    problems = []
    for k in ("workflow", "version", "nodes"):
        if k not in doc:
            problems.append(f"missing top-level {k!r}")
    for code, n in (doc.get("nodes") or {}).items():
        if not isinstance(n.get("enabled", True), bool):
            problems.append(f"{code}: enabled must be true or false")
        if n.get("required") and n.get("enabled") is False:
            problems.append(f"{code}: required node is switched off")
        for key, s in (n.get("settings") or {}).items():
            if s.get("type") not in TYPES:
                problems.append(f"{code}.{key}: type must be one of {', '.join(TYPES)}"); continue
            why = check_value(s, s.get("value"))
            if why:
                problems.append(f"{code}.{key}: value {why}")
    return problems


# ----------------------------------------------------------------------------- runtime
def _cond(c, rec):
    have, op, want = rec.get(c["field"]), c["op"], c.get("value")
    if op == "equals":
        return str(have).lower() == str(want).lower()
    if op == "not_equals":
        return str(have).lower() != str(want).lower()
    if op == "contains":
        return have is not None and str(want).lower() in str(have).lower()
    if op == "in":
        return str(have).lower() in [str(x).lower() for x in want]
    try:
        h = float(have)
    except (TypeError, ValueError):
        return False
    return h >= want if op == "gte" else h <= want


class Workflow:
    def __init__(self, doc, path=None):
        problems = validate(doc)
        if problems:
            raise ValueError("workflow config is not valid: " + "; ".join(problems))
        self.doc, self.path = doc, path

    @classmethod
    def load(cls, path):
        with open(path) as f:
            return cls(json.load(f), path)

    def _node(self, code):
        if code not in self.doc["nodes"]:
            raise KeyError(f"node {code} is not in workflow {self.doc['workflow']}")
        return self.doc["nodes"][code]

    def on(self, code):
        return self._node(code).get("enabled", True)

    def get(self, code, key):
        s = (self._node(code).get("settings") or {}).get(key)
        if s is None:
            raise KeyError(f"{code} has no setting {key!r}")
        return copy.deepcopy(s["value"])

    def route(self, code, record):
        """Return (target, reason). Rules are tried in order; the first whose conditions all hold wins."""
        v = self.get(code, "routes")
        for i, r in enumerate(v["rules"]):
            conds = r["if"] if isinstance(r["if"], list) else [r["if"]]
            if all(_cond(c, record) for c in conds):
                return r["to"], f"rule {i + 1}"
        return v["default"], "default"

    @property
    def stamp(self):
        return {"workflow": self.doc["workflow"], "version": self.doc["version"], "hash": config_hash(self.doc)}

    def report(self, by, label=""):
        return RunReport(self, by, label)


class RunReport:
    """Run summary keyed by node code, stamped with the config it ran with."""

    def __init__(self, wf, by, label=""):
        self.wf, self.started = wf, dt.datetime.now(dt.timezone.utc)
        self.data = {"system": wf.doc["workflow"], "at": now(), "by": by, "label": label, "ok": True,
                     "config": wf.stamp, "nodes": {}, "edges": {}}
        for code, n in wf.doc["nodes"].items():
            if not n.get("enabled", True):
                self.data["nodes"][code] = {"state": "idle", "note": f"Switched off in config v{wf.doc['version']}"}

    def node(self, code, state, note="", **counts):
        e = {"state": state}
        if note:
            e["note"] = note
        for k, v in counts.items():
            e[k.rstrip("_")] = v  # in_ -> in
        self.data["nodes"][code] = e
        if state == "fail":
            self.data["ok"] = False
        return e

    def edge(self, from_code, to_code, count):
        self.data["edges"][f"e-{from_code}-{to_code}".lower()] = count

    def write(self, path):
        self.data["ms"] = int((dt.datetime.now(dt.timezone.utc) - self.started).total_seconds() * 1000)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w") as f:
            json.dump(self.data, f, indent=1)
        return self.data


# ----------------------------------------------------------------------------- changes
def _save(path, doc):
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    with os.fdopen(fd, "w") as f:
        json.dump(doc, f, indent=1, allow_nan=False); f.write("\n")
    os.replace(tmp, path)  # atomic: a run reads the old file or the new one, never half of one


def apply_changes(path, changes, by_default="agent"):
    with open(path) as f:
        doc = json.load(f)
    work = copy.deepcopy(doc)
    results = []
    for ch in changes:
        cid, code, key = ch.get("id") or f"chg-{len(results) + 1}", ch.get("node"), ch.get("key")
        res = {"id": cid, "node": code, "key": key, "to": ch.get("to")}
        n = work["nodes"].get(code)
        if n is None:
            results.append({**res, "state": "rejected", "reason": f"no node {code} in {work['workflow']}"}); continue
        if key == "enabled":
            cur, spec = n.get("enabled", True), {"type": "bool"}
            if n.get("required") and ch.get("to") is False:
                results.append({**res, "state": "rejected", "reason": f"{code} is required and can't be switched off"}); continue
        else:
            spec = (n.get("settings") or {}).get(key)
            if spec is None:
                results.append({**res, "state": "rejected", "reason": f"{code} has no setting {key!r}"}); continue
            if spec.get("locked"):
                results.append({**res, "state": "rejected", "reason": f"{code}.{key} is locked; change it in code review"}); continue
            cur = spec.get("value")
        if "from" in ch and ch["from"] != cur:
            results.append({**res, "state": "rejected", "reason": "conflict: the value changed since this edit was made",
                            "current": cur}); continue
        why = check_value(spec, ch.get("to"))
        if why:
            results.append({**res, "state": "rejected", "reason": f"value {why}"}); continue
        if ch.get("to") == cur:
            results.append({**res, "state": "rejected", "reason": "no change: already that value"}); continue
        if key == "enabled":
            n["enabled"] = ch["to"]
        else:
            spec["value"] = ch["to"]
        results.append({**res, "state": "applied", "from": cur, "by": ch.get("by") or by_default, "note": ch.get("note", "")})
    applied = [r for r in results if r["state"] == "applied"]
    if applied:
        problems = validate(work)
        if problems:  # belt and braces: never write a file the runtime would refuse
            return {"workflow": doc["workflow"], "version": doc["version"], "hash": config_hash(doc),
                    "results": [{**r, "state": "rejected", "reason": "file would be invalid: " + "; ".join(problems)}
                                if r["state"] == "applied" else r for r in results]}
        work["version"] = doc["version"] + 1
        work["updated"] = now()
        work["updated_by"] = ", ".join(sorted({r["by"] for r in applied}))
        _save(path, work)
        log = os.path.splitext(path)[0] + ".log.jsonl"
        with open(log, "a") as f:
            for r in applied:
                f.write(json.dumps({**r, "at": work["updated"], "version": work["version"]}, allow_nan=False) + "\n")
        doc = work
    for r in results:
        r["version"] = doc["version"] if r["state"] == "applied" else None
    return {"workflow": doc["workflow"], "version": doc["version"], "hash": config_hash(doc), "results": results}


def _no_constants(c):
    raise ValueError(f"{c} is not a value")


def parse_value(s):
    try:
        return json.loads(s, parse_constant=_no_constants)
    except (json.JSONDecodeError, ValueError):
        return s


def changes_writes(out, workflow=None, by=None, at=None):
    """ArtifactData writes for the board's `changes` collection from an apply or set result.

    A board change (its id came from the board) gets an update to applied or rejected. A chat edit (`set`) gets a
    new doc with state applied, so the board's history and its Live rule see chat edits too. Add `if_version`
    to each update from the change doc you read before sending the batch."""
    at = at or now()
    wf = workflow or out.get("workflow")
    w = []
    for r in out.get("results", []):
        if r.get("chat"):
            if r["state"] != "applied":
                continue
            doc = {"workflow": wf, "node": r["node"], "key": r["key"], "from": r.get("from"), "to": r.get("to"),
                   "at": at, "by": r.get("by") or by or "chat", "via": "chat", "state": "applied",
                   "version": r.get("version"), "applied_at": at}
            cid = f"chat-{wf}-{r['node']}-{r['key']}-v{r.get('version')}".lower()
            w.append({"op": "set", "collection": "changes", "doc_id": cid, "data": doc})
            continue
        if r["state"] == "applied":
            data = {"state": "applied", "version": r.get("version"), "applied_at": at, "applied_by": by or r.get("by")}
        else:
            data = {"state": "rejected", "reason": r.get("reason", ""), "rejected_at": at, "applied_by": by}
        w.append({"op": "update", "collection": "changes", "doc_id": r["id"], "data": data})
    return {"writes": w, "note": "Pin each update with if_version from the change doc you read."}


# ----------------------------------------------------------------------------- board mirroring
def board_writes(doc, path=None):
    """Writes that mirror the file onto the board: each node's config, plus the workflow's stamp."""
    w = []
    for code, n in doc["nodes"].items():
        w.append({"op": "update", "collection": "nodes", "doc_id": code.lower(),
                  "data": {"config": {"enabled": n.get("enabled", True), "required": bool(n.get("required")),
                                      "settings": n.get("settings") or {}, "version": doc["version"]}}})
    stamp = {"version": doc["version"], "hash": config_hash(doc), "file": path or "", "synced_at": now()}
    return {"writes": w, "meta_config": {doc["workflow"]: stamp},
            "note": "Merge meta_config into meta/architecture.config (send the whole config map)."}


def run_writes(run):
    rid = "run-" + run["at"].replace(":", "").replace("-", "")
    w = [{"op": "set", "collection": "runs", "doc_id": rid, "data": run}]
    for code, e in run.get("nodes", {}).items():
        w.append({"op": "update", "collection": "nodes", "doc_id": code.lower(),
                  "data": {"status": {**e, "at": run["at"], "by": run["by"], "run": rid,
                                      "config_version": run.get("config", {}).get("version")}}})
    for eid, c in run.get("edges", {}).items():
        w.append({"op": "update", "collection": "edges", "doc_id": eid, "data": {"last": {"count": c, "at": run["at"]}}})
    return {"writes": w}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("validate", "show", "board"):
        sub.add_parser(c).add_argument("file")
    p = sub.add_parser("apply"); p.add_argument("file"); p.add_argument("changes"); p.add_argument("--by", default="agent")
    p = sub.add_parser("set"); p.add_argument("file"); p.add_argument("node"); p.add_argument("key"); p.add_argument("value")
    p.add_argument("--by", default="chat"); p.add_argument("--note", default="")
    p.add_argument("--from", dest="from_", help="the value you saw with `show` (JSON); the edit is refused if it has changed since")
    p.add_argument("--force", action="store_true", help="overwrite without the --from check (the replaced value is still reported)")
    p = sub.add_parser("changes-writes"); p.add_argument("result", help="JSON output of apply or set"); p.add_argument("--by")
    sub.add_parser("post-run").add_argument("run")
    a = ap.parse_args(argv)
    if a.cmd == "post-run":
        print(json.dumps(run_writes(json.load(open(a.run))), indent=1)); return 0
    if a.cmd == "apply":
        ch = json.load(open(a.changes)); ch = ch.get("changes", ch) if isinstance(ch, dict) else ch
        out = apply_changes(a.file, ch, a.by)
        print(json.dumps(out, indent=1)); return 0 if all(r["state"] == "applied" for r in out["results"]) else 2
    if a.cmd == "changes-writes":
        print(json.dumps(changes_writes(json.load(open(a.result)), by=a.by), indent=1)); return 0
    if a.cmd == "set":
        if a.from_ is None and not a.force:
            print("set needs --from <the value you saw with show>, so an edit made since (from the board or another chat) "
                  "is not overwritten unseen. Use --force only when the person asked to overwrite.", file=sys.stderr)
            return 2
        ch = {"id": "cli", "node": a.node, "key": a.key, "to": parse_value(a.value), "by": a.by, "note": a.note}
        if a.from_ is not None:
            ch["from"] = parse_value(a.from_)
        out = apply_changes(a.file, [ch])
        r = out["results"][0]; r["chat"] = True
        if r["state"] == "applied":
            print(f"replaced {a.node}.{a.key}: {json.dumps(r.get('from'))} -> {json.dumps(r.get('to'))} (now v{r['version']})", file=sys.stderr)
        out["changes_writes"] = changes_writes(out, by=a.by)["writes"]
        print(json.dumps(out, indent=1)); return 0 if r["state"] == "applied" else 2
    doc = json.load(open(a.file))
    if a.cmd == "validate":
        pr = validate(doc)
        print("\n".join(pr) if pr else f"ok: {doc['workflow']} v{doc['version']} {config_hash(doc)}"); return 1 if pr else 0
    if a.cmd == "show":
        print(f"{doc['workflow']} v{doc['version']} hash {config_hash(doc)}")
        for code, n in doc["nodes"].items():
            print(f"  {code} {'on ' if n.get('enabled', True) else 'OFF'}{' (required)' if n.get('required') else ''}  {n.get('title', '')}")
            for k, s in (n.get("settings") or {}).items():
                print(f"      {k} = {json.dumps(s.get('value'))[:100]}")
        return 0
    if a.cmd == "board":
        print(json.dumps(board_writes(doc, a.file), indent=1)); return 0


if __name__ == "__main__":
    sys.exit(main())

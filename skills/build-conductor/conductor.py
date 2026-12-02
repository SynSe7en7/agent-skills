#!/usr/bin/env python3
"""Build conductor: a small ledger plus a launcher with hard limits.

Stand-alone, standard library only. Agents build freely; this script only
holds the few lines that must not be crossed, and records what happened:

  Hard limits (in the launcher, so they hold without anyone watching)
    * `call` refuses while Stop is on or recorded spend is at the cap, and
      kills any agent call that runs past its time limit.
  Truth (automatic, no person needed)
    * a ticket is done only when its done-test command passes, run by this script.
    * QA runs the milestone gates and turns every failure into a fix ticket.
  Edges where a person decides
    * tickets with an outside effect, or that can't be undone, need a recorded approval
      (`outside_effect: true` in the plan; older plans' `customer_facing` means the same).
    * scope changes, a done-test failing N times, a QA round failing twice.

Everything else (who works on what, order, choices that can be undone) is the
agent's call, logged with `decide` where the person can see and overturn it.

Usage: python conductor.py <command> [args]   (run with -h for the list)
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_t(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def minutes_since(s):
    t = parse_t(s)
    return None if t is None else (dt.datetime.now(dt.timezone.utc) - t).total_seconds() / 60


class Refused(Exception):
    pass


class Store:
    def __init__(self, root):
        self.root = root
        self.cfg_path = os.path.join(root, "conductor.json")
        self.ledger_path = os.path.join(root, "ledger.json")
        self.control_path = os.path.join(root, "control.json")
        self.events_path = os.path.join(root, "events.jsonl")

    def write(self, path, data):
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".", prefix=".tmp-")
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
        os.replace(tmp, path)

    def read(self, path):
        if not os.path.exists(path):
            raise SystemExit(f"missing {path}; run `conductor.py init` first")
        with open(path) as f:
            return json.load(f)

    def cfg(self):
        return self.read(self.cfg_path)

    def ledger(self):
        return self.read(self.ledger_path)

    def control(self):
        return self.read(self.control_path)

    def log(self, event):
        with open(self.events_path, "a") as f:
            f.write(json.dumps(dict(event, at=now())) + "\n")

    def save(self, led, event):
        led["rev"] = led.get("rev", 0) + 1
        led["updated"] = now()
        self.write(self.ledger_path, led)
        self.log(dict(event, rev=led["rev"], ledger_sha=sha(self.ledger_path)))

    def events(self):
        if not os.path.exists(self.events_path):
            return []
        with open(self.events_path) as f:
            return [json.loads(l) for l in f if l.strip()]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def ticket(led, tid):
    for t in led["tickets"]:
        if t["id"] == tid:
            return t
    raise SystemExit(f"no ticket {tid}")


def cost_basis(led):
    """Telemetry convention: 'actual' only when every priced call was billed as reported; any estimate makes the total an estimate."""
    kinds = {c.get("cost_basis") or ("actual" if c.get("usage_source") == "runner" else "estimated")
             for c in led["calls"] if c.get("cost_usd") is not None}
    if not kinds:
        return None
    return "actual" if kinds == {"actual"} else "estimated"


def spend(led):
    calls = led.get("calls", [])
    known = sum(c["cost_usd"] for c in calls if c.get("cost_usd") is not None)
    unpriced = sum(1 for c in calls if c.get("cost_usd") is None and c.get("billing") != "subscription")
    return round(known, 6), unpriced


def dig(obj, path):
    """Follow a dotted path (a.b.0.c) into parsed JSON; None if any step is missing."""
    for part in path.split("."):
        if isinstance(obj, list) and part.isdigit() and int(part) < len(obj):
            obj = obj[int(part)]
        elif isinstance(obj, dict) and part in obj:
            obj = obj[part]
        else:
            return None
    return obj


def parse_usage(out, spec):
    """Read usage a runner printed, as the role's `usage` spec says. Never guesses.

    spec = {"mode": "json" | "last_json_line" | "jsonl_sum",
            "cost": "<path>", "input_tokens": "<path>", "output_tokens": "<path>",
            "cache_read_tokens": "<path>", "cache_write_tokens": "<path>", "text": "<path to the answer>"}
    """
    if not spec:
        return None, {}, None
    docs = []
    mode = spec.get("mode", "json")
    if mode == "json":
        try:
            docs = [json.loads(out)]
        except Exception:
            docs = []
    else:
        for line in out.splitlines():
            line = line.strip()
            if line.startswith("{"):
                try:
                    docs.append(json.loads(line))
                except Exception:
                    pass
        if mode == "last_json_line":
            docs = docs[-1:]
    keys = ["input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "quota_remaining"]
    cost, tokens, text = None, {}, None
    for d in docs:
        c = dig(d, spec["cost"]) if spec.get("cost") else None
        if isinstance(c, (int, float)):
            cost = (cost or 0) + c
        for k in keys:
            v = dig(d, spec[k]) if spec.get(k) else None
            if isinstance(v, (int, float)):
                tokens[k] = tokens.get(k, 0) + v
        if spec.get("text"):
            tx = dig(d, spec["text"])
            if isinstance(tx, str):
                text = tx
    return cost, tokens, text


def price(tokens, table):
    """Dollars from reported tokens and the user's own price table (per million tokens). None if anything is missing."""
    if not tokens or not table:
        return None
    total = 0.0
    for k, v in tokens.items():
        rate = table.get(k.replace("_tokens", "_per_mtok"))
        if rate is None:
            return None
        total += v * rate / 1_000_000
    return round(total, 6)


def cap_mode(cfg, led, ctl):
    lim = cfg.get("limits") or {}
    measurable = [f"{k}={v}" for k, v in lim.items() if v]
    _, unpriced = spend(led)
    seen = [n for n, r in cfg.get("roles", {}).items()
            if r.get("billing") != "subscription" and ((r.get("usage") or {}).get("cost") or
                                                        (r.get("model") in (cfg.get("prices") or {})))]
    blind = [n for n in cfg.get("roles", {}) if n not in seen and cfg["roles"][n].get("billing") != "subscription"]
    if ctl.get("budget_usd") is None:
        dollars = "no dollar cap"
    elif blind:
        dollars = (f"dollar cap {ctl['budget_usd']} sees only: {', '.join(seen) or 'no role'}; "
                   f"blind to: {', '.join(blind)} (no cost or price)")
    elif unpriced:
        dollars = f"dollar cap {ctl['budget_usd']} counts priced calls only ({unpriced} unpriced so far)"
    else:
        dollars = f"dollar cap {ctl['budget_usd']} on reported or priced usage"
    subs = [n for n, r in cfg.get("roles", {}).items() if r.get("billing") == "subscription"]
    if subs:
        dollars += f"; subscription roles (time, call and quota limits only): {', '.join(subs)}"
    return dollars + ("; always-measurable limits: " + ", ".join(measurable) if measurable else "; no time or call-count limits set")


def limit_breach(cfg, led):
    """Limits that can always be measured, whatever the runner reports."""
    lim = cfg.get("limits") or {}
    calls = led.get("calls", [])
    if lim.get("max_calls") and len(calls) >= lim["max_calls"]:
        return f"{len(calls)} agent calls reached the limit of {lim['max_calls']}"
    secs = sum(c.get("seconds") or 0 for c in calls)
    if lim.get("max_call_minutes") and secs / 60 >= lim["max_call_minutes"]:
        return f"{secs / 60:.1f} minutes of agent calls reached the limit of {lim['max_call_minutes']}"
    started = (led.get("signoff") or {}).get("at")
    run_min = minutes_since(started)
    if lim.get("max_run_hours") and run_min is not None and run_min / 60 >= lim["max_run_hours"]:
        return f"the build has run {run_min / 60:.1f} hours, the limit is {lim['max_run_hours']}"
    return None


def run(cmd, timeout):
    """Run a shell command; return (passed, last lines of output)."""
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        tail = " | ".join((p.stdout + p.stderr).strip().splitlines()[-3:])[:400]
        return p.returncode == 0, tail
    except subprocess.TimeoutExpired:
        return False, f"timed out after {timeout}s"


def hand_over(led, tid, reason, kind):
    if tid:
        ticket(led, tid)["waiting_person"] = reason
    led["handoffs"].append({"ticket": tid, "reason": reason, "kind": kind, "at": now(), "status": "open"})


# ---------------------------------------------------------------- setup and plan
def vendor_of(cfg, model):
    """Vendor for a model id, from the conductor entry or any role that names it. None when nobody said."""
    if not model:
        return None
    c = cfg.get("conductor") or {}
    if c.get("model") == model and c.get("vendor"):
        return c["vendor"]
    for r in (cfg.get("roles") or {}).values():
        if r.get("model") == model and r.get("vendor"):
            return r["vendor"]
    return (cfg.get("vendors") or {}).get(model)


def check_rotation(cfg, reviewer, author, what):
    if reviewer and reviewer == author:
        raise Refused(f"the {what}'s reviewer must be a different model from its author")
    rv, av = vendor_of(cfg, reviewer), vendor_of(cfg, author)
    if rv and av and rv == av:
        raise Refused(f"the {what}'s reviewer ({reviewer}) is from the same vendor as its author ({author}); use another vendor")


def cmd_init(s, a):
    os.makedirs(s.root, exist_ok=True)
    if os.path.exists(s.ledger_path) and not a.force:
        raise SystemExit("ledger exists; use --force to start over")
    if not os.path.exists(s.cfg_path) or a.force:
        s.write(s.cfg_path, {"project": a.project, "roles": {}, "qa_gates": [], "done_test_timeout_s": 600,
                             "max_done_test_failures": 3, "max_qa_rounds": 2, "stale_minutes": 60,
                             "board": {"url": None}, "sweep_schedule": None,
                             "conductor": {"model": None, "vendor": None, "options": [],
                                           "_note": "The model running the conducting session: it plans, hands out tickets, judges results "
                                                    "and decides escalations. Use a top-tier model. Reviewers must come from another vendor."},
                             "limits": {"max_calls": 60, "max_call_minutes": 120, "max_run_hours": 8},
                             "prices": {"_note": "Yours to maintain: dollars per million tokens per model id, "
                                                 "from your provider's price page, with the date you checked."}})
    s.write(s.control_path, {"paused": False, "reason": None, "at": None, "by": None,
                             "budget_usd": a.budget, "cap_ack": None})
    led = {"project": a.project, "rev": 0, "phase": "plan", "signoff": None, "milestones": [],
           "tickets": [], "calls": [], "decisions": [], "handoffs": [], "parked": [], "qa_rounds": []}
    s.save(led, {"type": "init"})
    print(f"initialised {s.root}/")


REQUIRED = ["id", "title", "milestone", "done_test"]


def cmd_plan(s, a):
    """Load the plan: {goal, ux_spec?, boundaries?, milestones:[{id,name,timebox_minutes}], tickets:[...]}."""
    led = s.ledger()
    if led["signoff"]:
        raise Refused("the plan is signed off; changing it is a scope change (use `scope`)")
    plan = json.load(open(a.file))
    errs = [] if plan.get("goal") else ["no goal"]
    ms = {m["id"] for m in plan.get("milestones", [])}
    for m in plan.get("milestones", []):
        if not m.get("timebox_minutes"):
            errs.append(f"milestone {m['id']}: no timebox_minutes")
    for t in plan.get("tickets", []):
        errs += [f"{t.get('id', '?')}: missing {k}" for k in REQUIRED if not t.get(k)]
        if t.get("milestone") not in ms:
            errs.append(f"{t.get('id')}: unknown milestone {t.get('milestone')}")
    if errs:
        print("plan refused:\n  " + "\n  ".join(errs))
        sys.exit(2)
    led["plan_sha"] = sha(a.file)
    led.update(goal=plan["goal"], ux_spec=plan.get("ux_spec"), milestones=plan["milestones"],
               boundaries=plan.get("boundaries", []))
    led["tickets"] = []
    for i, t in enumerate(plan["tickets"], 1):
        t["outside_effect"] = bool(t.get("outside_effect") or t.pop("customer_facing", False))
        t.setdefault("risk", "high" if t["outside_effect"] else "low")
        t.setdefault("parallel", False)
        t.update(state="todo", order=i, fails=0, done_at=None, last_check=None, approval=None)
        led["tickets"].append(t)
    s.save(led, {"type": "plan", "tickets": len(led["tickets"])})
    print(f"plan loaded: {len(led['tickets'])} tickets, {len(led['milestones'])} milestones. "
          f"Show it to the person, then record their yes with `signoff`.")


def cmd_plan_review(s, a):
    """Record one adversarial review round of the plan. Reviewer must not be the plan's author model."""
    led, cfg = s.ledger(), s.cfg()
    rounds = led.setdefault("plan_reviews", [])
    if len(rounds) >= max_plan_reviews(cfg):
        raise Refused(f"{max_plan_reviews(cfg)} review round(s) done; take the open points to the person with the plan")
    a.author_model = a.author_model or (cfg.get("conductor") or {}).get("model")
    if not a.author_model:
        raise Refused("name the plan's author model (--author-model) or set conductor.model in conductor.json")
    check_rotation(cfg, a.reviewer_model, a.author_model, "plan")
    r = json.load(open(a.report)) if a.report.endswith(".json") else None
    blockers = a.blockers if a.blockers is not None else (
        sum(1 for f in (r or {}).get("findings", []) if f.get("severity") in ("blocker", "critical", "Critical") and f.get("status", "open") == "open"))
    rounds.append({"n": len(rounds) + 1, "plan_sha": led.get("plan_sha"), "report": a.report, "reviewer_model": a.reviewer_model,
                   "author_model": a.author_model, "blockers": blockers, "at": now()})
    s.save(led, {"type": "plan-review", "round": len(rounds), "blockers": blockers})
    if blockers == 0:
        print(f"round {len(rounds)}: no blockers; the plan can go to the person for sign-off")
    elif len(rounds) >= max_plan_reviews(cfg):
        print(f"round {len(rounds)}: {blockers} blocker(s) still open after the last round; take them to the person with the plan")
    else:
        print(f"round {len(rounds)}: {blockers} blocker(s); revise the plan (`plan` again) and review again")


def cmd_signoff(s, a):
    led, cfg = s.ledger(), s.cfg()
    rounds = led.get("plan_reviews", [])
    if not rounds:
        raise Refused("the plan needs at least one adversarial review round (`plan-review`) before sign-off")
    if rounds[-1]["blockers"] and len(rounds) < max_plan_reviews(cfg):
        raise Refused(f"the last review left {rounds[-1]['blockers']} blocker(s); revise and review again first")
    unreviewed = rounds[-1].get("plan_sha") != led.get("plan_sha")
    if unreviewed and len(rounds) < max_plan_reviews(cfg):
        raise Refused("the plan changed after its last review; review the revised plan first")
    led.update(signoff={"by": a.person, "where": a.where, "at": now(),
                        "open_blockers_accepted": rounds[-1]["blockers"],
                        "unreviewed_plan_changes": unreviewed}, phase="build")
    if unreviewed or rounds[-1]["blockers"]:
        print(f"note: signed with {rounds[-1]['blockers']} open blocker(s)"
              + (" and plan changes no reviewer has seen" if unreviewed else "") + "; both are in the ledger")
    s.save(led, {"type": "signoff", "by": a.person, "where": a.where})
    print("plan signed off; the build may run unattended inside the limits")


# ---------------------------------------------------------------- build
def cmd_start(s, a):
    led = s.ledger()
    if not led["signoff"]:
        raise Refused("no sign-off on the plan yet")
    t = ticket(led, a.id)
    t.update(state="doing", by=a.agent, started_at=t.get("started_at") or now())
    m = next(m for m in led["milestones"] if m["id"] == t["milestone"])
    m["started_at"] = m.get("started_at") or now()
    s.save(led, {"type": "start", "ticket": a.id, "agent": a.agent})
    print(f"{a.id}: done when `{t['done_test']}` passes")


def cmd_call(s, a):
    """The launcher: Stop, cap and time box checked before the call; hard time limit during it."""
    led, ctl, cfg = s.ledger(), s.control(), s.cfg()
    if ctl.get("paused"):
        s.log({"type": "refused", "why": "stopped", "agent": a.agent})
        raise Refused(f"Stop is on ({ctl.get('reason')}). Nothing launches until a person resumes.")
    cap = ctl.get("budget_usd")
    spent, _ = spend(led)
    if cap is not None and spent >= cap and ctl.get("cap_ack") != cap:
        ctl.update(paused=True, reason="The budget cap was reached.", at=now(), by="launcher")
        s.write(s.control_path, ctl)
        hand_over(led, None, f"budget cap {cap} reached (recorded spend {spent})", "handoff")
        s.save(led, {"type": "stop", "why": "cap"})
        raise Refused(f"recorded spend {spent} reached the cap {cap}; stopped until a person resumes")
    breach = limit_breach(cfg, led)
    if breach and ctl.get("limits_ack") != breach.split(" reached")[0]:
        ctl.update(paused=True, reason=breach, at=now(), by="launcher")
        s.write(s.control_path, ctl)
        hand_over(led, None, breach, "handoff")
        s.save(led, {"type": "stop", "why": "limit", "detail": breach})
        raise Refused(f"{breach}; stopped until a person resumes")
    if a.ticket:
        t = ticket(led, a.ticket)
        m = next(m for m in led["milestones"] if m["id"] == t["milestone"])
        used = minutes_since(m.get("started_at"))
        if used is not None and used > m["timebox_minutes"] and not m.get("box_ack"):
            if not any(h["status"] == "open" and m["id"] in h["reason"] for h in led["handoffs"]):
                hand_over(led, None, f"milestone {m['id']} is past its {m['timebox_minutes']} min box", "handoff")
            s.save(led, {"type": "refused", "why": "timebox", "ticket": a.ticket})
            raise Refused(f"milestone {m['id']} is past its time box; handed to the person")
    role = cfg["roles"].get(a.role) or {}
    if role.get("parallel_only") and a.ticket and not ticket(led, a.ticket).get("parallel"):
        raise Refused(f"role {a.role} is for tickets the plan marks parallel; {a.ticket} isn't")
    fallback_role(cfg, a.role)  # refuse a misconfigured fallback now, not at 3 a.m. when it is needed
    if at_quota_floor(led, a.role, role):
        fb = fallback_role(cfg, a.role)
        if fb and not at_quota_floor(led, fb, cfg["roles"][fb]):
            switch_role(s, led, a, fb, f"role {a.role} is at its quota floor")
            return cmd_call(s, a)
        last_q = at_quota_floor(led, a.role, role)
        hand_over(led, None, f"role {a.role}: quota headroom {last_q} at or below the floor {role.get('quota_floor')}", "handoff")
        s.save(led, {"type": "refused", "why": "quota", "role": a.role})
        raise Refused(f"role {a.role} is at its quota floor ({last_q} left) and has no usable fallback; use another role or wait for the reset")
    limit = role.get("timeout_s")
    if not role.get("command") or not limit:
        raise Refused(f"role {a.role} needs a command and timeout_s in conductor.json")
    prompt = open(a.prompt_file).read() if a.prompt_file else (a.prompt or "")
    cmd = [p.replace("{prompt}", prompt).replace("{model}", role.get("model") or "") for p in role["command"]]
    t0, started, out, outcome = time.time(), now(), "", "ok"
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=limit,
                           stdin=subprocess.DEVNULL, cwd=role.get("cwd") or None)
        out = p.stdout
        outcome = "ok" if p.returncode == 0 else f"exit {p.returncode}"
    except subprocess.TimeoutExpired:
        outcome = f"killed at {limit}s"
    except FileNotFoundError:
        outcome = f"runner not found: {cmd[0]}"
    cost, tokens, text = parse_usage(out, role.get("usage"))
    quota = tokens.pop("quota_remaining", None) if tokens else None
    billing = role.get("billing", "per_use")
    source = "runner" if cost is not None else None
    list_cost = None
    if billing == "subscription":
        list_cost = cost  # some CLIs print a list-price figure even on a flat plan; kept for information only
        cost, source = None, "subscription (no per-call dollars; quota and time limits apply)"
    elif cost is None and tokens:
        cost = price(tokens, (cfg.get("prices") or {}).get(role.get("model") or ""))
        source = "tokens x user price table" if cost is not None else "tokens only, no price"
    rec = {"ticket": a.ticket, "role": a.role, "model": role.get("model"), "agent": a.agent, "started_at": started,
           "seconds": round(time.time() - t0, 1), "outcome": outcome, "cost_usd": cost, "tokens": tokens or None,
           "usage_source": source or "none", "billing": billing, "quota_remaining": quota, "list_price_usd": list_cost,
           "cost_basis": None if cost is None else ("actual" if source == "runner" else "estimated")}
    led = s.ledger()
    led["calls"].append(rec)
    s.save(led, dict(type="call", ticket=a.ticket, role=a.role, outcome=outcome))
    if outcome != "ok":
        fb = fallback_role(cfg, a.role)
        recent = [c for c in led["calls"] if c["role"] == a.role][-2:]
        if fb and not getattr(a, "_fell_back", False) and len(recent) == 2 and all(c["outcome"] != "ok" for c in recent) \
                and not at_quota_floor(led, fb, cfg["roles"][fb]):
            print(json.dumps(rec))
            switch_role(s, led, a, fb, f"role {rec['role']} failed twice in a row ({outcome})")
            return cmd_call(s, a)
    if a.out:
        open(a.out, "w").write(text if text is not None else out)
    print(json.dumps(rec))
    sys.exit(0 if outcome == "ok" else 3)


def fast(cfg):
    """Fast mode: one plan-review round, no per-ticket reviews (the final cross-model review still runs as a QA gate)."""
    return cfg.get("mode") == "fast"


def max_plan_reviews(cfg):
    return cfg.get("max_plan_reviews", 1 if fast(cfg) else 3)


def at_quota_floor(led, name, role):
    """The last reported quota headroom for this role if it is at or below the role's floor, else None."""
    floor = role.get("quota_floor")
    last_q = next((c.get("quota_remaining") for c in reversed(led["calls"])
                   if c["role"] == name and c.get("quota_remaining") is not None), None)
    return last_q if floor is not None and last_q is not None and last_q <= floor else None


def fallback_role(cfg, name):
    """The role's configured fallback, refused if it draws on the same quota pool (it would run dry at the same time)."""
    role = cfg["roles"].get(name) or {}
    fb = role.get("fallback")
    if not fb:
        return None
    if fb not in cfg["roles"]:
        raise Refused(f"role {name} names fallback {fb}, which is not a role in conductor.json")
    pool = role.get("quota_pool")
    if pool and cfg["roles"][fb].get("quota_pool") == pool:
        raise Refused(f"role {name} falls back to {fb}, which shares quota pool '{pool}'; pick a fallback on another pool")
    return fb


def switch_role(s, led, a, fb, why):
    """Switch this call to the fallback role and log it as a reversible decision; never waits for a person."""
    led["decisions"].append({"ticket": a.ticket, "choice": f"call moved from role {a.role} to fallback {fb}",
                             "why": why, "undo": f"set roles.{a.role}.fallback to null", "by": "launcher",
                             "at": now(), "overturned": None})
    s.save(led, {"type": "fallback", "from": a.role, "to": fb, "why": why})
    print(f"fallback: {why}; retrying on role {fb}", file=sys.stderr)
    a.role, a._fell_back = fb, True


def cmd_done(s, a):
    """Run the ticket's done-test. Pass: done. Fail: count it; at the limit, hand to the person."""
    led, cfg = s.ledger(), s.cfg()
    t = ticket(led, a.id)
    if (t.get("outside_effect") or t.get("customer_facing")) and not t.get("approval"):
        t["state"] = "waiting"
        if not t.get("waiting_person"):
            hand_over(led, a.id, "reaches outside the team or can't be undone: needs a person's yes", "handoff")
        s.save(led, {"type": "done-refused", "ticket": a.id, "why": "needs approval"})
        raise Refused(f"{a.id} reaches outside or can't be undone; waiting for a person's yes (`approve`)")
    ok, tail = run(t["done_test"], cfg.get("done_test_timeout_s", 600))
    t["last_check"] = {"ok": ok, "at": now(), "evidence": tail}
    n = cfg.get("max_done_test_failures", 3)
    msg = ""
    if ok and t.get("risk") == "high" and fast(cfg) and not t.get("review"):
        led["decisions"].append({"ticket": a.id, "choice": "fast mode: per-ticket review skipped; the final review covers it",
                                 "why": "mode=fast in conductor.json", "undo": "set mode to standard and run `review`",
                                 "by": "launcher", "at": now(), "overturned": None})
    if ok and t.get("risk") == "high" and not fast(cfg) and not (t.get("review") and t["review"]["blockers"] == 0):
        t.update(state="review", fails=0)
        msg = " -> tests pass; high risk, so one review by a different model is next (`review`)"
    elif ok:
        t.update(state="done", done_at=now(), fails=0)
    else:
        t["fails"] += 1
        if t["fails"] == n:
            t["state"] = "fresh_eyes"
            t["stuck_at"] = now()
            msg = f" -> stuck after {n} tries; hand it to a different model with fresh eyes (role `{cfg.get('fresh_eyes_role', 'review')}`)"
        elif t["fails"] >= 2 * n:
            t["state"] = "waiting"
            fe = cfg.get("fresh_eyes_role", "review")
            second = any(c.get("ticket") == a.id and c["role"] == fe and c["outcome"] == "ok"
                         and c["started_at"] >= (t.get("stuck_at") or "") for c in led["calls"])
            who = "including a second model" if second else "and no second model ran (its call failed or was never made)"
            hand_over(led, a.id, f"done-test still failing after {t['fails']} tries, {who}: {tail or 'no output'}", "check")
            msg = " -> handed to the person"
    s.save(led, {"type": "done" if ok else "done-failed", "ticket": a.id, "fails": t["fails"], "state": t["state"]})
    print(("PASS " if ok else f"FAILED ({t['fails']}) ") + f"{a.id}: {tail}{msg}")
    sys.exit(0 if ok else 1)


def cmd_review(s, a):
    """Record the cross-model review of a high-risk ticket. Blockers send it back to build."""
    led, cfg = s.ledger(), s.cfg()
    t = ticket(led, a.id)
    check_rotation(cfg, a.reviewer_model, a.builder_model, "ticket")
    t["review"] = {"report": a.report, "reviewer_model": a.reviewer_model, "builder_model": a.builder_model,
                   "blockers": a.blockers, "at": now()}
    t["state"] = "done" if a.blockers == 0 and t["state"] == "review" else "doing"
    if t["state"] == "done":
        t["done_at"] = now()
    s.save(led, {"type": "review", "ticket": a.id, "blockers": a.blockers})
    print(f"{a.id}: " + ("done" if t["state"] == "done" else f"{a.blockers} blocker(s); fix, re-run `done`, then review once more"))


def cmd_decide(s, a):
    """Log a reversible choice the agent made so the person can see and overturn it. Never blocks."""
    led = s.ledger()
    led["decisions"].append({"ticket": a.ticket, "choice": a.choice, "why": a.why,
                             "undo": a.undo, "by": a.agent, "at": now(), "overturned": None})
    s.save(led, {"type": "decide", "ticket": a.ticket})
    print("logged; carry on")


def cmd_scope(s, a):
    """A scope change: new goal-level work, a weakened done-test, a parked idea promoted. Goes to the person."""
    led = s.ledger()
    hand_over(led, a.ticket, f"scope change proposed: {a.change}", "question")
    s.save(led, {"type": "scope", "change": a.change})
    print("sent to the person; keep building everything else")


def cmd_blocked(s, a):
    """The agent can't proceed on this ticket at all (a tool or access is missing). Other work continues."""
    led = s.ledger()
    t = ticket(led, a.id)
    t["state"] = "waiting"
    hand_over(led, a.id, f"blocked: {a.reason}", "handoff")
    s.save(led, {"type": "blocked", "ticket": a.id})
    print(f"{a.id} waiting on the person; carry on with other tickets")


def cmd_park(s, a):
    led = s.ledger()
    led["parked"].append({"idea": a.idea, "by": a.by, "at": now()})
    s.save(led, {"type": "park"})
    print("parked")


def cmd_approve(s, a):
    """Record a person's yes, with where they said it. Never run on an agent's own say-so."""
    led = s.ledger()
    t = ticket(led, a.id)
    t["approval"] = {"by": a.person, "where": a.where, "at": now()}
    t.pop("waiting_person", None)
    if t["state"] == "waiting":
        t["state"] = "doing"
    for h in led["handoffs"]:
        if h["ticket"] == a.id and h["status"] == "open":
            h.update(status="answered", answer=a.where)
    s.save(led, {"type": "approve", "ticket": a.id, "by": a.person, "where": a.where})
    print(f"{a.id}: approval recorded")


def cmd_stop(s, a):
    ctl = s.control()
    ctl.update(paused=True, reason=a.reason, at=now(), by=a.by)
    s.write(s.control_path, ctl)
    s.log({"type": "stop", "by": a.by, "why": a.reason})
    print("stopped: the launcher refuses new calls")


def cmd_resume(s, a):
    ctl = s.control()
    ctl["last_reason"] = ctl.get("reason")
    ctl.update(paused=False, reason=None, at=now(), by=a.by)
    if a.ack_cap:
        ctl["cap_ack"] = ctl.get("budget_usd")
    if a.ack_limit:
        ctl["limits_ack"] = (ctl.get("last_reason") or "").split(" reached")[0]
    s.write(s.control_path, ctl)
    s.log({"type": "resume", "by": a.by})
    print("resumed")


# ---------------------------------------------------------------- QA
def cmd_qa(s, a):
    """Run every QA gate and re-run every done-test. Each failure becomes a fix ticket."""
    led, cfg = s.ledger(), s.cfg()
    results = []
    for g in cfg.get("qa_gates", []):
        if not g.get("command"):
            results.append({"name": g["name"], "result": "skipped", "reason": g.get("why_missing", "not installed")})
            continue
        if g.get("needs_report") and not os.path.exists(g["needs_report"]):
            # a review gate whose review hasn't run: the fix is to run the review, not to retry the gate
            results.append({"name": g["name"], "result": "not_run", "evidence": f"no report at {g['needs_report']}",
                            "command": g["command"], "run_with": g.get("run_with")})
            continue
        ok, tail = run(g["command"], g.get("timeout_s", 900))
        results.append({"name": g["name"], "result": "pass" if ok else "fail", "evidence": tail, "command": g["command"]})
    for t in led["tickets"]:
        if t["state"] == "done":
            ok, tail = run(t["done_test"], cfg.get("done_test_timeout_s", 600))
            if not ok:
                results.append({"name": f"regression:{t['id']}", "result": "fail", "evidence": tail, "command": t["done_test"]})
    n = len(led["qa_rounds"]) + 1
    fails = [r for r in results if r["result"] in ("fail", "not_run")]
    ms = a.milestone or led["milestones"][-1]["id"]
    open_tests = {t["done_test"] for t in led["tickets"] if t["state"] != "done"}
    i = 0
    for r in fails:
        if r["command"] in open_tests:
            continue  # an open fix ticket already covers this check
        i += 1
        title = (f"Run {r['name']}" + (f" ({r['run_with']})" if r.get("run_with") else "")) if r["result"] == "not_run" else f"Fix {r['name']}"
        led["tickets"].append({"id": f"FIX-{n}.{i}", "title": title, "milestone": ms,
                               "done_test": r["command"], "state": "todo", "order": len(led["tickets"]) + 1,
                               "fails": 0, "from_qa": r["evidence"], "outside_effect": False,
                               "approval": None, "done_at": None, "last_check": None})
    led["qa_rounds"].append({"n": n, "at": now(), "results": results})
    led["phase"] = "qa"
    prev_failed = n > 1 and any(r["result"] in ("fail", "not_run") for r in led["qa_rounds"][-2]["results"])
    already = {h["reason"].split(": ", 1)[-1] for h in led["handoffs"] if h["status"] == "open"}
    if fails and prev_failed and n >= cfg.get("max_qa_rounds", 2) and not any(r["name"] in str(already) for r in fails):
        hand_over(led, None, f"QA round {n} still failing after a fix round: {', '.join(r['name'] for r in fails)}", "check")
    s.save(led, {"type": "qa", "round": n, "failed": len(fails)})
    for r in results:
        print(f"{r['result']:8} {r['name']}  {r.get('evidence') or r.get('reason', '')}")
    print(f"QA round {n}: {len(fails)} failing or not run -> {i} new fix ticket(s)")
    sys.exit(1 if fails else 0)


# ---------------------------------------------------------------- observe
def cmd_sweep(s, a):
    """Read reality and report. Never blocks, never moves work. Safe to run on a schedule."""
    cfg, led, ctl = s.cfg(), s.ledger(), s.control()
    ev = s.events()
    found = []
    last = next((e for e in reversed(ev) if "ledger_sha" in e), None)
    if last and last["ledger_sha"] != sha(s.ledger_path):
        found.append(("ledger", "edited outside the conductor"))
    for t in led["tickets"]:
        if t["state"] == "done":
            ok, tail = run(t["done_test"], cfg.get("done_test_timeout_s", 600))
            if not ok:
                found.append((t["id"], f"marked done but its done-test now fails: {tail}"))
        if t["state"] == "doing":
            idle = minutes_since(max([e["at"] for e in ev if e.get("ticket") == t["id"]], default=None))
            if idle is not None and idle > cfg.get("stale_minutes", 60):
                found.append((t["id"], f"no activity for {idle:.0f} min"))
    for m in led["milestones"]:
        used = minutes_since(m.get("started_at"))
        open_t = [t for t in led["tickets"] if t["milestone"] == m["id"] and t["state"] != "done"]
        if used and used > m["timebox_minutes"] and open_t:
            found.append((m["id"], f"{used:.0f} of {m['timebox_minutes']} min used, {len(open_t)} tickets open"))
    if ctl.get("paused"):
        late = [e for e in ev if e["type"] == "call" and parse_t(e["at"]) > parse_t(ctl["at"])]
        if late:
            found.append(("control", f"{len(late)} call(s) launched after Stop"))
    for h in led["handoffs"]:
        if h["status"] == "open":
            found.append((h["ticket"] or "-", f"waiting on the person: {h['reason']}"))
    if a.board_export:
        bt = {d["id"]: d for d in json.load(open(a.board_export))}
        lane = {"todo": "backlog", "doing": "progress", "review": "progress", "fresh_eyes": "progress", "waiting": "progress", "done": "released"}
        for t in led["tickets"]:
            b = bt.get(t["id"].lower())
            if not b or b.get("lane") != lane[t["state"]]:
                found.append((t["id"], f"board shows {b and b.get('lane')}, ledger shows {t['state']}"))
    for who, what in found:
        print(f"- {who}: {what}")
    print(f"sweep: {len(found)} finding(s)")
    s.log({"type": "sweep", "findings": len(found)})


def cmd_preflight(s, a):
    cfg, led, ctl = s.cfg(), s.ledger(), s.control()
    rows = []
    for name, r in cfg["roles"].items():
        exe = (r.get("command") or [None])[0]
        found = bool(exe) and any(os.access(os.path.join(d, exe), os.X_OK) for d in os.environ.get("PATH", "").split(os.pathsep))
        rows.append((f"role:{name}", found and bool(r.get("timeout_s")),
                     f"{exe} {'found' if found else 'not on this machine'}, limit {r.get('timeout_s')}s"))
    c = cfg.get("conductor") or {}
    rv = vendor_of(cfg, (cfg["roles"].get("review") or {}).get("model"))
    clash = [w for w, m in (("conductor", c.get("model")), ("builder", (cfg["roles"].get("code") or {}).get("model")))
             if rv and vendor_of(cfg, m) == rv]
    rows.append(("conductor", bool(c.get("model")) and not clash,
                 (f"{c.get('model')} ({c.get('vendor') or 'vendor not set'}), declared, not verified by this script"
                  if c.get("model") else "conductor.model not set (name the top-tier model running this session)")
                 + (f"; review role shares a vendor with the {', '.join(clash)}" if clash else "")))
    unmetered = [n for n, r in cfg["roles"].items() if not r.get("usage") and r.get("billing") != "subscription"]
    lim = cfg.get("limits") or {}
    rows.append(("spend-limits", ctl.get("budget_usd") is not None or any(lim.values()), cap_mode(cfg, led, ctl)))
    rows.append(("usage-readers", not unmetered, "every role reads usage" if not unmetered else
                 f"no usage reader for: {', '.join(unmetered)} (the dollar cap can't see them; time and call limits still apply)"))
    rows.append(("signoff", bool(led["signoff"]), "plan signed off" if led["signoff"] else "plan not signed off"))
    skipped = [g["name"] for g in cfg.get("qa_gates", []) if not g.get("command")]
    rows.append(("qa-gates", not skipped, "all installed" if not skipped else f"will be skipped: {', '.join(skipped)}"))
    rows.append(("sweep", bool(cfg.get("sweep_schedule")), cfg.get("sweep_schedule") or "not scheduled (optional)"))
    for n, ok, note in rows:
        print(f"{'ok ' if ok else '-- '} {n:16} {note}")
    must = [n for n, ok, _ in rows if not ok and n in ("spend-limits", "signoff")]
    print("\nUnattended build: " + ("ready" if not must else f"not yet ({', '.join(must)})"))


def cmd_status(s, a):
    led, ctl = s.ledger(), s.control()
    spent, unknown = spend(led)
    print(f"{led['project']} | phase {led['phase']} | {'STOPPED' if ctl['paused'] else 'running'} | "
          f"spend {spent} recorded, {unknown} calls unpriced\n  limits: {cap_mode(s.cfg(), led, ctl)}")
    for t in led["tickets"]:
        w = f"  <- {t['waiting_person']}" if t.get("waiting_person") else ""
        print(f"  {t['state']:8} {t['id']:8} {t['title']}{w}")
    print(f"  {len(led['decisions'])} decision(s) logged, {len(led['parked'])} parked, "
          f"{sum(h['status'] == 'open' for h in led['handoffs'])} waiting on the person")


def cmd_board_batch(s, a):
    """ArtifactData batch ops mirroring the ledger to a dev board (tickets, module records, Inbox)."""
    led = s.ledger()
    lane = {"todo": "backlog", "doing": "progress", "review": "progress", "fresh_eyes": "progress", "waiting": "progress", "done": "released"}
    ops = []

    def rec(doc_id, module, title, state, summary, ticket_id=None, needs=False, order=0):
        ops.append({"op": "update", "collection": "module_records", "doc_id": doc_id,
                    "data": {"module": module, "title": title, "state": state, "summary": summary, "fields": {},
                             "gates": [], "evidence": [], "needs_person": needs, "ticket": ticket_id,
                             "at": led["updated"], "by": "build-conductor", "run_id": None, "order": order}})
    for t in led["tickets"]:
        tid = t["id"].lower()
        proof = {"text": f"done-test passed: {t['done_test']} ({t['last_check']['at']})"} if t["state"] == "done" else None
        ops.append({"op": "update", "collection": "tickets", "doc_id": tid, "data": {
            "code": t["id"], "title": t["title"], "area": "Build", "lane": lane[t["state"]], "order": t["order"],
            "priority": t.get("priority", "P1"), "owner": t.get("by"), "problem": "", "solution": t["done_test"],
            "done_test": t["done_test"], "role": t.get("role"), "proof": proof,
            "work": [{"text": t["done_test"], "done": t["state"] == "done"}],
            "rec": None, "alts": [], "decision": None, "links": [], "updated": led["updated"]}})
        state = {"done": "ok", "doing": "pending", "review": "pending", "fresh_eyes": "warn", "todo": "info", "waiting": "blocked"}[t["state"]]
        rec(f"conductor-{tid}", "conductor", f"{t['id']} {t['title']}", state,
            t.get("waiting_person") or (t["last_check"] or {}).get("evidence") or "not checked yet", tid,
            bool(t.get("waiting_person")), t["order"])
    for q in led["qa_rounds"]:
        for i, r in enumerate(q["results"]):
            rec(f"quality-r{q['n']}-{i}", "quality", f"QA {q['n']}: {r['name']}",
                {"pass": "ok", "fail": "fail", "skipped": "warn", "not_run": "pending"}[r["result"]], r.get("evidence") or r.get("reason", ""), order=i)
    for i, d in enumerate(led["decisions"]):
        rec(f"decisions-{i + 1}", "decisions", d["choice"][:80], "info", f"{d['why']} (undo: {d['undo']})",
            d["ticket"] and d["ticket"].lower(), order=i)
    for i, p in enumerate(led["parked"]):
        rec(f"parked-{i + 1}", "parked", p["idea"][:80], "info", p["idea"], order=i)
    for i, h in enumerate(led["handoffs"]):
        ops.append({"op": "update", "collection": "inbox", "doc_id": f"conductor-{i + 1}", "data": {
            "kind": h["kind"], "title": h["reason"][:120], "detail": h["reason"], "blocking": 2,
            "ticket": h["ticket"] and h["ticket"].lower(), "source": "build-conductor", "at": h["at"],
            "status": "open" if h["status"] == "open" else "answered"}})
    json.dump(ops, open(a.out, "w"), indent=1)
    print(f"wrote {len(ops)} ops to {a.out}")


def cmd_finish(s, a):
    led, ctl = s.ledger(), s.control()
    ev = s.events()
    done = [t for t in led["tickets"] if t["state"] == "done"]
    open_h = [h for h in led["handoffs"] if h["status"] == "open"]
    last_qa = led["qa_rounds"][-1]["results"] if led["qa_rounds"] else []
    spent, unknown = spend(led)
    by_model = {}
    for c in led["calls"]:
        m = by_model.setdefault(c.get("model") or c["role"], {"calls": 0, "seconds": 0})
        m["calls"] += 1
        m["seconds"] = round(m["seconds"] + (c.get("seconds") or 0), 1)
        for k, v in (c.get("tokens") or {}).items():
            m[k] = m.get(k, 0) + v
    rec = {"skill": "build-conductor", "skill_version": "2026-12-02", "run_id": f"build-conductor-{now()}",
           "started_at": ev[0]["at"] if ev else None, "ended_at": now(), "actor": a.actor,
           "model": a.model or (s.cfg().get("conductor") or {}).get("model"), "session": a.session,
           "tokens": {"by_model": by_model, "source": "runner-reported per call; vendors count cache differently, do not sum across models"} if by_model
                     else {"input": None, "output": None, "cache_read": None, "cache_write": None, "source": "none"},
           "cost_usd": spent if led["calls"] and not unknown else None,
           "cost_basis": cost_basis(led) if led["calls"] and not unknown else None,
           "cost_note": ("mixed total: runner-billed and price-table estimates; treat as an estimate"
                         if len({c.get("cost_basis") for c in led["calls"] if c.get("cost_usd") is not None}) > 1 else None),
           "outcome": "aborted" if ctl["paused"] else "handed_off" if open_h else "ok" if len(done) == len(led["tickets"]) else "blocked",
           "summary": f"{len(done)}/{len(led['tickets'])} tickets done, {len(led['qa_rounds'])} QA rounds, "
                      f"{len(led['decisions'])} decisions logged, {len(open_h)} waiting on a person",
           "gates": [{"name": r["name"], "result": r["result"], "checked": 1, "failed": int(r["result"] == "fail")} for r in last_qa],
           "handoffs": [{"item": h["ticket"], "reason": h["reason"]} for h in led["handoffs"]],
           "outputs": [s.ledger_path, s.events_path]}
    os.makedirs(".skill-runs", exist_ok=True)
    open(".skill-runs/runs.jsonl", "a").write(json.dumps(rec) + "\n")
    print(json.dumps(rec, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=os.environ.get("CONDUCTOR_DIR", "build"))
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("init"); p.add_argument("--project", required=True); p.add_argument("--budget", type=float); p.add_argument("--force", action="store_true")
    p = sp.add_parser("plan"); p.add_argument("file")
    p = sp.add_parser("plan-review"); p.add_argument("--report", required=True); p.add_argument("--reviewer-model", required=True); p.add_argument("--author-model"); p.add_argument("--blockers", type=int)
    p = sp.add_parser("review"); p.add_argument("id"); p.add_argument("--report", required=True); p.add_argument("--reviewer-model", required=True); p.add_argument("--builder-model", required=True); p.add_argument("--blockers", type=int, required=True)
    p = sp.add_parser("signoff"); p.add_argument("--person", required=True); p.add_argument("--where", required=True)
    p = sp.add_parser("start"); p.add_argument("id"); p.add_argument("--agent", default="agent")
    p = sp.add_parser("call"); p.add_argument("role"); p.add_argument("--ticket"); p.add_argument("--agent", default="agent")
    p.add_argument("--prompt"); p.add_argument("--prompt-file"); p.add_argument("--out")
    p = sp.add_parser("done"); p.add_argument("id")
    p = sp.add_parser("decide"); p.add_argument("choice"); p.add_argument("--why", required=True); p.add_argument("--undo", required=True); p.add_argument("--ticket"); p.add_argument("--agent", default="agent")
    p = sp.add_parser("scope"); p.add_argument("change"); p.add_argument("--ticket")
    p = sp.add_parser("blocked"); p.add_argument("id"); p.add_argument("--reason", required=True)
    p = sp.add_parser("park"); p.add_argument("idea"); p.add_argument("--by", default="agent")
    p = sp.add_parser("approve"); p.add_argument("id"); p.add_argument("--person", required=True); p.add_argument("--where", required=True)
    p = sp.add_parser("stop"); p.add_argument("--reason", required=True); p.add_argument("--by", required=True)
    p = sp.add_parser("resume"); p.add_argument("--by", required=True); p.add_argument("--ack-cap", action="store_true"); p.add_argument("--ack-limit", action="store_true")
    p = sp.add_parser("qa"); p.add_argument("--milestone")
    p = sp.add_parser("sweep"); p.add_argument("--board-export")
    sp.add_parser("preflight"); sp.add_parser("status")
    p = sp.add_parser("board-batch"); p.add_argument("--out", required=True)
    p = sp.add_parser("finish"); p.add_argument("--actor", default="agent"); p.add_argument("--model"); p.add_argument("--session")
    a = ap.parse_args()
    try:
        globals()["cmd_" + a.cmd.replace("-", "_")](Store(a.dir), a)
    except Refused as e:
        print(f"REFUSED: {e}")
        sys.exit(7)


if __name__ == "__main__":
    main()

---
name: build-conductor
description: Run an agreed plan to a working, usable result with the person near the loop: heavy planning and plan review to one sign-off, free build toward done-tests inside hard limits, then QA and a fix loop.
---

# Build conductor

Use this once there is something to build: an AI scope, a decision brief, a spec, or a clear goal. It drives the work from plan to a working, usable result. It **calls** the other skills a project has and never copies them. It works on any project and needs no other skill.

## The shape: person near the loop, not in it

Agents do their best work with clear goals and room to reach them. So the person's effort goes into the plan, and after that the build doesn't wait on them.

| Phase | Who leads | What it ends with |
| --- | --- | --- |
| **1. Plan (heavy)** | The person and the conductor together, then 1 to 3 rounds of adversarial review by another model | One sign-off on the goal, the done-tests, risk labels, the boundaries, the UI spec and the time boxes |
| **2. Build (free)** | Agents, unattended | Every ticket's done-test passing, or a short list of things waiting on the person |
| **3. QA and fix** | Agents, with automatic gates | Every gate passing, or a named failure the person decides on |

The person can watch everything live (board, decisions log, telemetry) and step in at any time, but progress never depends on them except at the few edges listed below.

## Why so few guards

Each guard below exists for one reason. If a reason doesn't apply to a project, drop the guard.

| Guard | Why it exists | How it holds |
| --- | --- | --- |
| Hard time limit on every agent call, cap checked before each call | A runaway agent or loop can burn money and time while nobody is watching. Stop buttons on a board only work if agents read them; a launcher that refuses to start a call works regardless. | `conductor.py call` refuses while Stop is on or recorded spend is at the cap, and kills a call at its limit. Cost is often unknown until a call ends, so the cap works between calls, not inside one. |
| Done means the done-test passes | Agents report "done" optimistically. A test that the script runs is the cheapest truth there is, and it needs no person. | `conductor.py done` runs the test; the sweep and QA re-run it later to catch regressions. |
| The output check in QA | Wrong or invented facts shown to people are among the worst failures of a model-backed tool (for a tool that watches for rare events, missed events are the other; the evidence harness measures those). It is automatic and needs no person. | A QA gate (`output-check` skill). |
| A person's yes before anything reaches people or systems outside the build, or can't be undone | These are the only mistakes branches and rollbacks can't fix. | Tickets marked `outside_effect` can't finish without `approve`. |
| Scope changes go to the person | The plan is the person's. Agents may choose how, not what. | `scope` raises it; everything else keeps building. |
| A different model reviews the plan, high-risk work and the final result | A model rarely catches its own blind spots. Limiting this to four points keeps the speed. | `plan-review` and `review` refuse a reviewer that is the same model as the author, or from the same vendor when vendors are set. |
| Repeated failure goes to the person | A done-test that still fails after a second model's try, or QA failing two rounds in a row, means the plan or the approach is wrong, which is a call for the person. | Automatic hand-over. |

Everything else is the agent's call: order of work, who does what, libraries, structure, and any choice that can be undone. **Reversibility replaces approval:** work on a branch or in a sandbox, so anything can be rolled back, then let it run. **Decide and continue:** when a reversible choice comes up, take the recommended option, log it with `decide` (what, why, how to undo it) where the person can see and overturn it, and keep going.

## Two limits to say plainly

1. **A skill is instructions.** The guards above hold because a script enforces them on the path agents use. What keeps work moving is a **live session** working the plan plus, ideally, a **scheduled sweep** that checks reality. The conductor sets these up; it cannot replace them. If no session is running, nothing moves.
2. **It works alone but does less.** With no board it keeps a plain ledger file. With no quality skills it says which gates it skipped, every time, and never calls unchecked work checked.

## Works with what's there

| If the project has | The conductor | Without it |
| --- | --- | --- |
| A dev board (`dev-board` skill) | Mirrors the ledger to tickets, writes `conductor`, `quality`, `decisions` and `parked` module records, raises hand-overs in the Inbox | `build/ledger.json` is the record; `conductor.py status` shows it |
| An architecture map (`dev-board-architecture`) | Updates the nodes a milestone changed and posts a run, at each milestone | Notes changed steps in the decisions log |
| Discovery hand-offs (`03-ai-scope.md`, `04-decision-brief.md`, `05-ui-spec.md` from `usable-by-design`) | Plans from them | Asks the few questions it needs and plans from the answers |
| Quality skills (`output-check`, `evidence-harness`, `usable-by-design` review mode, `adversarial-reviewer`, `security-reviewer`, `data-intake-check`) | Runs them as QA gates | Lists each missing gate as skipped |
| Several models | Conducts on a top-tier model, routes work to the role that fits, reviews from another vendor | Runs every role on the current session's model and says so |

## Fast mode (for a build measured in hours)

Set `"mode": "fast"` in `build/conductor.json` when the whole job has a few hours, not days. What changes:
- **One plan-review round.** The cross-vendor review still runs once; sign-off is allowed with its open points listed (the ledger records them as accepted). Override with `max_plan_reviews`.
- **No per-ticket reviews.** High-risk tickets finish when their done-test passes; the launcher logs each skipped review as a decision, and the final cross-model review in QA covers them.
- **No board.** Leave `board.url` empty; the ledger and `status` are enough. Skip `sweep` and `board-batch`.
- **Unchanged:** sign-off before build, the launcher's hard limits and fallbacks, done-tests, the output check in done-tests for anything that shows facts, waiting for a person on anything with an outside effect or that can't be undone, and one QA round with fixes.
Plan for few, large tickets (one per working slice of the tool), each with a strong done-test.

## Setup (once per build)

1. **The script.** `conductor.py` (Python 3.9+, standard library only) ships beside this file. Copy it into the project at `tools/conductor/conductor.py`. If no copy is beside this file, ask the user for it; never rewrite it from memory. Run `python conductor.py -h` for the commands.
2. `python conductor.py init --project "<name>" --budget <dollars>` creates `build/` with `conductor.json`, `ledger.json`, `control.json` and `events.jsonl`.
3. Fill `build/conductor.json`: `conductor` (below), `roles`, `qa_gates`, `fresh_eyes_role`, `max_done_test_failures` (default 3), `max_plan_reviews` (default 3), `stale_minutes`, `board.url` and `sweep_schedule`.
4. Work on a branch or in a sandbox, so anything the build does can be rolled back.

## Phase 1. Plan (invest here)

Goal: a plan clear enough that agents can build all of it without asking. Spend the person's time here.

1. **Read the inputs fully:** scope, decision brief, UI spec, their open questions and their "No" lists. Anything on a No list or parked list stays out.
2. **Write the goal** in one or two sentences a non-technical reader would recognise, and who it is for. **When people use the result directly, working and usable by a wide, low-skill audience is part of the goal.** For a result no person touches (a batch job, a data feed), usable means another builder can run, read and change it.
3. **Write done-tests.** Each ticket gets one command that exits 0 only when it is done (a test file, a script, a check on an output). A done-test is only as strong as what it checks: "the file exists" lets invented rows through, so any ticket whose output shows facts to a user should run the output check in its done-test, not just at QA. Usability done-tests come from the UI spec (`05-ui-spec.md`), turned into automated checks where they can be and into the `ux-review` QA gate where they need a reviewer.
4. **Cut tickets:** one shippable change each, grouped into milestones in build order: the thinnest end-to-end slice first, then the cases with a person in the loop, then automation of the safest cases last, if any are to be automated at all (some work must keep a person on every case). Each milestone gets a time box marked `[Estimate]` with its basis.
5. **Set boundaries:** what agents may touch, what they never touch, and which tickets are `outside_effect` (send a message, publish a link, write to a system the build doesn't own, act on a device, delete or migrate real data).
6. **Set roles and limits** (below), the budget cap, and the QA gates.
7. **Label risk once.** Each ticket is `risk: "low"` or `"high"`. High means data handling, decision logic, anything with an outside effect or that can't be undone. This decides, up front, where a second model looks, so it is never argued per step.
8. **Adversarial review of the plan: at least 1 round, at most the round limit (3 by default, 1 in fast mode).** A model from a different vendor than the plan's author attacks it, using the `adversarial-reviewer` skill when installed: wrong root problem, vague or untestable done-tests, missing edge cases, assumptions about the data, anything a low-skill user couldn't use, scope too big for the time boxes. Record each round with `plan-review --report <file> --reviewer-model <id> --author-model <id>` (blockers are counted from a JSON report's open blocker or Critical findings, or passed with `--blockers`). Revise the plan (`plan` again) after a round with blockers. Stop as soon as a round finds none. When the last allowed round still has blockers, stop reviewing and take the open points to the person with the plan. Sign-off is refused until at least one round has run and either the last round was clean or the round limit is reached (`max_plan_reviews`: 3 by default, 1 in fast mode); at the limit, open points are recorded as accepted. A plan changed after its last review must be reviewed again while rounds remain; after the last allowed round, sign-off records the unreviewed changes and the open points the person accepted, so they show in the report.
9. **Get one sign-off.** Show the goal, milestones, tickets with done-tests, boundaries, gates (including any that will be skipped) and the parked list. Ask the questions you still have, all at once. Record the yes with `conductor.py signoff --person <name> --where <link to their yes>`.

Plan file, loaded with `conductor.py plan build/plan.json`. Example (the goal and boundaries are made up; the shape is what matters):

```json
{"goal": "Volunteer coordinators see each Monday which sign-up forms are missing required details, and which detail is missing.",
 "ux_spec": "discovery/05-ui-spec.md",
 "boundaries": ["read-only on source data", "never contacts the people who filled in the forms"],
 "milestones": [{"id": "m1", "name": "Thin slice", "timebox_minutes": 60, "basis": "[Estimate] small stub"}],
 "tickets": [{"id": "B-1", "title": "...", "milestone": "m1", "role": "code",
              "done_test": "python -m pytest tests/test_x.py -q", "risk": "low", "outside_effect": false}]}
```

## The conductor model

The conductor is the session running this skill: it writes the plan, hands out tickets, judges results and decides when to escalate. That judgment is where a weak model costs most, so **run the conducting session on a top-tier model**, not the standard builder. Name it in `conductor.json`:

```json
"conductor": {"model": "<top-tier model id>", "vendor": "<vendor>", "options": ["<top-tier model A>", "<top-tier model B>"]}
```

Example (one setup, not a requirement): `"options": ["<top model from vendor A>", "<top model from vendor B>"]`, with the standard builder one tier down and the reviewer from a third vendor.

- **Vendor rotation.** Give every role and the conductor a `vendor`. The plan's reviewer must come from a different vendor than the conductor (who wrote the plan), and a ticket's reviewer from a different vendor than its builder. `plan-review` defaults the author to `conductor.model`; both review commands refuse a same-vendor reviewer. `preflight` flags a review role that shares a vendor with the conductor or the builder.
- **Limit:** the script records the conductor model you declare; it can't check which model the session is actually running. Set it to the truth, and `finish` writes it in the run record.

## Roles and limits

Roles are configuration in `build/conductor.json`, never wired into this skill. Each names a runner, a model, its vendor and a hard time limit:

```json
"roles": {
  "code":   {"command": ["<cli>", "-p", "{prompt}", "--model", "{model}"], "model": "<standard coding model>", "vendor": "<vendor A>", "timeout_s": 900, "quota_pool": "<vendor A plan>", "fallback": "<a role on another plan>"},
  "code_escalate": {"command": ["<cli>", "-p", "{prompt}", "--model", "{model}"], "model": "<stronger model>", "timeout_s": 1200},
  "swarm":  {"command": ["<multi-agent cli>", "{prompt}", "--model", "{model}"], "model": "<standard coding model>", "timeout_s": 1800, "parallel_only": true},
  "review": {"command": ["<other vendor cli>", "exec", "-m", "{model}", "{prompt}"], "model": "<review model>", "vendor": "<vendor B, not the builder's or conductor's>", "timeout_s": 600},
  "plan":   {"command": ["..."], "model": "<planning model>", "timeout_s": 600},
  "decide": {"command": ["..."], "model": "<classifier>", "timeout_s": 60}
}
```

- **The builder ladder.** Standard tickets go to `code`, the fast standard model at medium or high effort. Go up to `code_escalate` only for a reason, and log the reason with `decide`: the ticket spans several modules or needs a design choice the plan didn't settle; the standard model failed the same done-test twice with a different wrong approach each time; the work is subtle logic where a wrong answer still passes shallow tests (matching, units and rounding, dates and time zones, concurrency); or the context is too large for the standard model to hold. Tickets marked `parallel` can go to `swarm`, using the standard model unless the work itself is complex. Drop back to `code` for the next ticket.
- Code to the coding role; review from a different vendor than the builder, so no model passes its own work; typed yes/no or score calls to a decision-only model if there is one.
- The conductor's own session can do any work itself; outside models go through `conductor.py call` so the limits hold.
- A runner that lives on another computer must be run there. `preflight` shows which runners this machine has.
- **Swarm or multi-agent builders** are just another role (for example `"swarm": {"command": ["<multi-agent cli>", "{prompt}", "--model", "{model}", ...], "timeout_s": 1800}`), used only for tickets the plan marks `"parallel": true` (set `"parallel_only": true` on the role and the launcher refuses it elsewhere): work that splits into files that don't overlap. Caveats to plan around:
  - A swarm can be slower than one strong single call on small jobs; give it large, cleanly separable tickets.
  - Set the runner's own timeout a little under the role's `timeout_s`, so the CLI stops its own workers before the launcher kills the call. Cutting a swarm off partway may leave half-written files: run it on a branch and let the done-test judge.
  - Its reported token count may cover only the coordinating agent, not its workers, so token-based spend reads low. Treat a swarm role as unpriced (or `subscription`) and rely on the time, call and quota limits.

**Spend limits: two kinds, and the skill always says which is in force.**

- **Dollar cap, from reported usage.** Give each role a `usage` reader that says where the runner prints its usage: `{"mode": "json" | "last_json_line" | "jsonl_sum", "cost": "<dotted path>", "input_tokens": "<path>", "output_tokens": "<path>", "cache_read_tokens": "<path>", "text": "<path to the answer>"}`. Find the paths by running the CLI once with its machine-readable output flag and reading what it prints. When the runner reports dollars, the ledger uses them as reported. When it reports only tokens, the ledger multiplies them by the `prices` table in `conductor.json` (dollars per million tokens per model id), which is **the user's to maintain** from their provider's price page, with the date they checked; the call is marked "tokens x user price table". With neither, the call is unpriced and the dollar cap can't see it.
- **Subscription runners** (a CLI signed in to a flat plan rather than billed per call): set `"billing": "subscription"` on the role. Its calls carry no dollar figure and don't count as unpriced. What can run out is a usage or rate quota, so if the CLI prints remaining quota, add `"quota_remaining": "<path>"` to its `usage` reader and a `"quota_floor"`; the launcher stops using that role when the last reported headroom is at or below the floor. Many subscription CLIs don't print remaining quota on each call (some print only token counts, some nothing); for those, leave `quota_remaining` out and rely on the fallback rule below: two consecutive failed calls move the role to its fallback. Test that switch once by forcing a failure before leaving a run unattended. Confirm how each CLI is signed in (its own status or auth command) before marking it subscription.
- **Limits that can always be measured:** `limits.max_calls`, `limits.max_call_minutes` (total wall-clock time in agent calls) and `limits.max_run_hours` (since sign-off). They hold whatever a runner reports. Set them on every build.
- `preflight` and `status` print the mode in force, for example "dollar cap 2 counts priced calls only (3 unpriced so far); always-measurable limits: max_calls=25, max_call_minutes=45". Never show a dollar figure for an unpriced call, and never fill one in.
- A run that hits a limit stops; the person resumes with `resume --by <name>` (`--ack-cap` past the dollar cap, `--ack-limit` past the limit that stopped it).
- For a subscription role, a dollar figure the runner prints is a list price, not a charge: the ledger keeps it as `list_price_usd` for information and leaves spend alone. `preflight` names the roles the dollar cap can see and the ones it is blind to.
- **Fallbacks, so an unattended run doesn't stall.** Give a role `"fallback": "<another role>"` and a `"quota_pool": "<name>"` (roles signed in to the same plan share a pool). When the role is at its quota floor, or its last two calls failed (exit code, timeout, runner missing), the launcher moves the call to the fallback role by itself and logs the switch as a decision the person can overturn; nothing waits for a person. The launcher refuses a fallback in the same quota pool, because both would run dry together. The hard limits (calls, minutes, run hours, dollar cap) still stop the run: before leaving it unattended, count the calls the remaining work needs and set the limits to fit, with headroom.
- **Lessons from real runners.** When every runner is on a subscription, the dollar cap sees nothing and the real guards are calls, minutes, run hours and any quota floor, so set those. Make usage-discovery calls through `call` after `init`, so they count. Use a CLI's own per-call budget flag when it has one. Run the reviewer read-only. Set a CLI's own timeout a little under the role's `timeout_s`.

## Phase 2. Build (let it run)

After sign-off, run `conductor.py preflight`; it says the build is ready to run unattended once the plan is signed off and a cap is set. Then work the plan without stopping for the person:

- Pick any ready ticket, `start` it, build it however works best, and run `done <id>`.

**The loops, and where a second model looks.** Tests are the cheap judge; a second model is the expensive one, used only at four points.

| Loop | Who | When it ends |
| --- | --- | --- |
| Inner loop: build, run the done-test, read the failure, fix, repeat | The same model, no reviewer | The done-test passes |
| High-risk review | One review by a different model, once the ticket passes its own tests | `review <id> --reviewer-model <id> --builder-model <id> --blockers <n>`: zero blockers finishes the ticket; blockers send it back to the inner loop, then one more review |
| Fresh eyes when stuck | After 3 failed tries, the ticket goes to a different model (role `fresh_eyes_role`, default `review`) with the failure and the code | Passes, or 3 more failures, then the person, with a note on whether the second model actually ran |
| Final QA | Adversarial review, plus the usability review (`usable-by-design`) when people use the result, both by a model that didn't build the work | See Phase 3 |

The plan review in Phase 1 is the fourth point. Nowhere else does a second model or a person get involved. Low-risk tickets finish the moment their done-test passes. Runners with a high fixed overhead per call should get fewer, larger calls: send a whole ticket or a whole review, not one function at a time.

While building:

- Run outside models through `call <role> --ticket <id> --prompt-file <f> --out <f>`.
- Log reversible choices with `decide "<choice>" --why ... --undo ...`. Don't ask.
- If a ticket can't move at all (a runner, a file or access is missing), mark it `blocked <id> --reason "..."` and carry on with the rest.
- New ideas go to `park "<idea>"`. A change to the goal, a done-test or the boundaries goes to `scope "<change>"`; keep building the rest.
- No claims, heartbeats or per-ticket gates. The ledger records activity from the commands themselves; the sweep reads reality.
- Keep going until every ticket is done or waiting on the person, then move to QA.

## Phase 3. QA and fix

`conductor.py qa` runs every QA gate and re-runs every done-test (catching regressions). Each failure becomes a fix ticket whose done-test is the failing check. Work the fix tickets the same way as the build, then run `qa` again. If a second round still fails, it goes to the person with the evidence.

QA gates in `conductor.json` (a gate with no command is listed as skipped, with the reason):

```json
"qa_gates": [
  {"name": "tests", "command": "python -m pytest -q"},
  {"name": "output-check", "command": "python checks/output_gate.py"},
  {"name": "ux-review", "needs_report": "checks/ux-review.json", "run_with": "usable-by-design review mode, review role", "command": "python3 -c \"import json,sys;r=json.load(open('checks/ux-review.json'));sys.exit(any(f['severity']=='blocker' and f['status']=='open' for f in r['findings']) or any(t['result']=='fail' for t in r['done_tests']))\""},
  {"name": "evidence-harness", "command": null, "why_missing": "no answer key yet"},
  {"name": "security-review", "command": null}
]
```

A gate with `needs_report` whose report doesn't exist yet comes back **not run**, and its fix ticket says to run the review (with `run_with`), not to retry the gate. QA never opens a second fix ticket for a check that already has an open one. Build each gate's command by following its own skill; the conductor doesn't write gates. Reviews done by a model (`usable-by-design` review mode, `adversarial-reviewer`, `security-reviewer`) run through the `review` role before `qa`, and their gate command checks the saved report. Run QA at the end of each milestone if milestones are large, and always before anything is shared.

## When the person is needed

Only these stop a ticket, and nothing else stops the build:

| Trigger | What happens |
| --- | --- |
| Plan ready | One sign-off |
| An `outside_effect` ticket is ready | It waits for `approve <id> --person <name> --where <link>`; other work continues |
| Scope change proposed | `scope` raises it; other work continues |
| Plan review still has blockers after 3 rounds | The open points go to the person with the plan |
| Same done-test still failing after a second model's try (6 tries), or QA failed two rounds running | Automatic hand-over with the evidence; other work continues |
| A ticket is blocked (missing runner, file or access) | `blocked` raises it; other work continues |
| Cap reached or a milestone's time box spent | The launcher stops calls; the person resumes (`resume --by <name>`, with `--ack-cap` to go past the cap) or re-plans |

The ledger can't prove a person typed `approve`, `signoff` or `resume`; it records who and where they said yes. Never run those on your own say-so: only a person's message, a board decision or their Inbox answer counts.

## Keeping the picture true without bookkeeping

- **Ledger and events:** every command writes `build/ledger.json` and appends to `build/events.jsonl`. Nobody edits the ledger by hand; the sweep flags it if someone does, but only until the next script write re-stamps the file, so run the sweep often.
- **Board:** after each work session, `conductor.py board-batch --out build/board_ops.json` and apply it with ArtifactData `batch` (pin `if_version` on existing docs; never overwrite a person's decision or move, read first). Register modules once in `modules`: `conductor`, `quality`, `decisions`, `parked`, with `how_to_run`: "Run the build-conductor skill on this project". Read `meta/control` before launching calls; if the board says Stop, run `conductor.py stop` so the launcher holds it too, and ack on the board.
- **Architecture:** at each milestone, update the nodes it changed and post a run per the architecture skill.
- **Sweep:** `conductor.py sweep` re-runs done-tests on finished work, flags idle work, milestones past their box, calls launched after Stop, a hand-edited ledger, open hand-overs, and (with `--board-export`) board and ledger that disagree. It never blocks or moves work. Schedule it (cron, CI schedule, or the runner's scheduled tasks) and record how in `sweep_schedule`; it is optional but it's what catches drift while no session is running.

## Report and finish

- During the build: no per-ticket messages. The board and `status` are the live view.
- When the build or a QA round ends, or something waits on the person: one short message leading with what works now, then what's waiting on them, then every skipped gate, then the parked list.
- At the end: `conductor.py finish --model <id or omit> --session <id or omit>`.

## Telemetry

At the end of each use, append one run record to `.skill-runs/runs.jsonl` following the skill telemetry convention (`conductor.py finish` does this): skill name, start and end time, outcome, every gate with pass/fail/skip from the last QA round, every item handed to a person with the reason, and output paths. Model, session, tokens and cost appear only when the runner reported them or the user's price table priced them, marked with their source; otherwise `null`. Every non-null cost carries `cost_basis`: `actual` when the runner billed it, `estimated` when it came from the price table; a total with any estimate in it is `estimated` with a `cost_note` saying it is mixed. A subscription runner's printed list price stays in `list_price_usd`, never in cost. Never invent a figure. If a dev board with a `skill_runs` collection exists, write the same record there too. Logging never blocks or changes the work.

## Done when

- Every ticket's done-test passes, QA passes, or each remaining failure is a named item the person has.
- The final report lists every skipped gate; nothing unchecked is called checked.
- Board, architecture map and ledger agree by a clean sweep (only when a board is in use; skipped in fast mode or with no board).
- The decisions log and parked list are handed to the person.

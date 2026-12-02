---
name: "product-spec"
description: "First planning step after discovery. Turn a found problem and a proposed solution into one well-defined, simplest-workable product spec: users and job, features that each trace to a need with a runnable acceptance test, the fewest screens, cut list, data read and written, code vs model vs person split, failure and edge cases, release 1 first. Machine-readable JSON plus a rendered page, checked by code. The design mock-up and then the system architecture are built from it."
---

# Product spec

A spec is worth writing only if a builder can build from it without asking, a tester can tell done from not done, and nothing in it is there without a reason. This skill writes that spec, as one JSON file (`product-spec.json`, the source) and a page rendered from it (`product-spec.md`), and checks it with code (`spec_check.py` in this folder) before anyone signs it.

The bar is **the simplest workable solution** the problem and the proposed solution require, worked out from first principles. Simple is the quality bar, not a shortcut: every feature traces to a stated need, every feature says what breaks for the user without it, the cut list says what is left out and why, and release 1 is the smallest version that does the job for a real user.

Works on its own, on any product. It reads earlier hand-offs when they exist and asks for what is missing when they don't.

**Where it sits.** Planning runs in this order: product spec (this skill) -> design mock-up (`usable-by-design`, design hand-off mode) -> system architecture (`system-architecture`). The spec says what people need and will see; the mock-up shows it; the architecture is then designed to deliver exactly that. So the spec needs no architecture: it never names components, stores or hosts. Where data is kept and how is the architecture's call.

## Inputs

Read whatever exists; ask only for what is missing and changes the spec.

| Input | Where it usually is | Used for |
| --- | --- | --- |
| The problem found in discovery | `01-root-problem.md` (`grill-me-80-20`), `02-constraint-map.md` (`constraint-mapper`), or the person's description | Problem, evidence, goal, success measures |
| The proposed solution and the AI split | `03-ai-scope.md` (`simplify-before-ai`), `04-decision-brief.md` (`bold-bet-brief`) | Solution, which decisions are code, model or person |
| The problem brief, optional | `problem-brief.json` (schema `problem-brief/1`): what discovery found, written down in one small file so the check can trace the spec back to it. Shape below; a filled one is in `examples/` | Users, needs, constraints, simpler options weighed, non-goals, first-release test, sign-off decisions, open questions |
| Usability done-tests | `05-ui-spec.md` (`usable-by-design` plan mode), if it ran first | Extra acceptance tests of kind `review` or `manual` |
| Sample data | the data folder or a data intake report | Edge cases from real rows, realistic acceptance data |

Default folder: `./discovery/` (the same one the other hand-offs use), or where the person says.

**The spec is the source of truth for what gets built.** If the mock-up or the architecture later shows a need is missing or a feature is not needed, change the spec first and re-check it; the brief and the architecture record the spec's hash, so they show as stale until they are updated.

## How to work

1. **Start the draft from code.** Write `problem-brief.json` from the discovery notes (a copy of what was found, not new thinking), then:
   `python3 spec_check.py init --brief discovery/problem-brief.json --project "<name>" --out discovery/product-spec.json`.
   It copies everything discovery already settled (users, each need becomes a feature stub, constraints become requirements, the simpler options weighed, the first-release test, non-goals, sign-off decisions and open questions) and records the brief's hash, so a later change is caught. Without a brief: `init --project "<name>"` gives a blank draft. Every gap is a `TODO`, and the check treats each `TODO` as a blocker.
2. **Fill it from first principles** (next section). Ask the person only what the inputs leave open and that changes the spec, all at once, 3 or 4 questions at most. In relay mode (they are interviewing someone), hand them the questions and take the answers back.
3. **Check it:** `python3 spec_check.py check discovery/product-spec.json --brief discovery/problem-brief.json --report checks/spec-check.json`. Fix every blocker. Fix majors or say why each stays. Re-run until it exits 0.
4. **Render it:** `python3 spec_check.py render discovery/product-spec.json --brief discovery/problem-brief.json --out discovery/product-spec.md`. Never edit the page by hand; edit the JSON and re-render.
5. **Optional outside read.** For a large or high-stakes build, one round with `adversarial-reviewer` (a model from another vendor if available) on the rendered page: missing need, untestable test, over-built release 1. One round by default; another only if that one found blockers.
6. **Sign-off.** Show the person the goal, release 1 (features and its end-to-end test), the cut list, the code/model/person split and the decisions for sign-off. Get one yes. Record it in the JSON (`status: "signed"`, `sign_off.by`, `sign_off.where` as a link to their yes, `sign_off.at`) and re-render.
7. **Hand on.** `python3 spec_check.py tickets discovery/product-spec.json --out build/spec-tickets.json` drafts one build ticket per feature in the `build-conductor` plan's ticket shape, with the feature's automated checks as its done-test. Next, the design step (`usable-by-design`, design hand-off mode) reads `product-spec.json` and mocks up its screens; then `system-architecture` reads the spec and the approved mock-up. Draft the tickets after the architecture is signed, so each one lands on a known part.

## Fill it from first principles

Work in this order. Each step can remove work from the next.

1. **The job, in the user's words.** For each user: role, what makes them open it, the job, when they are done, their skill level (default: busy, not technical, first time, will not read instructions), device, how many of them. One user is normal; more than two is a smell.
2. **The need behind each capability.** Start from the problem and the job, not from the solution's feature list. For each candidate feature ask: which stated need does it serve, and **what breaks for the user if it is not built** (`if_cut`)? If the honest answer is "nothing" or "it would be nice", it goes to the cut list with the reason and when to revisit it.
3. **The smallest version that does the job.** Weigh simpler options first and record them in `why_this_shape`, lowest rung first, each with the need it fails: no new system (a change of process or a template), an existing or off-the-shelf tool, a script or sheet, a single app, a multi-part system. Climb only when the rung below fails a stated need. A feature that brings back what a lower rung or the cut list already ruled out needs a new stated need. Prefer fewer features done fully over more done halfway. Release 1 holds only `must` features: the thinnest path from real input to the user's decision. `should` waits for release 2; `could` never sits in release 1.
4. **Acceptance tests a builder can run.** Each feature gets one or more tests: given (the starting data or state), when (the action), then (the observable result, with a number where a number is meant). Kind:
   - `automated`: a `check` command that exits 0 only when it passes (a test file, a script, an output check). Prefer this.
   - `manual`: numbered `steps` a person who did not build it can follow in a few minutes.
   - `review`: `steps` for a reviewer's judgement (wording, layout), used only when neither of the above can do it.
   Words like fast, easy, intuitive, robust or works well fail the check unless a number or a named check sits beside them. Release 1 also keeps the brief's end-to-end first-release test, word for word, and may add to it.
5. **Who does what: code, model or person.** One row per decision the tool makes. Code does anything that follows from fields: counts, sums, dates, thresholds, lookups, matching on ids. A model only reads text and drafts or classifies meaning, and every model row has a `fallback` (what happens when it is down, slow or over quota) and a `handoff_rule` (what goes to a person, and how they get it). A person keeps anything irreversible, customer-facing with real stakes, or not yet well defined. The check flags a model row that asks for counting, arithmetic or date logic. Use `simplify-before-ai`'s split when it exists rather than redoing it.
6. **The fewest screens.** List where each person does their job (`screens`): one row per screen with its kind (`form` for entering things, `view` for reading them, `message` for an email or text the tool sends), who uses it, what it shows and the features it serves. Fewest that work: a screen that serves no feature is merged or cut, and every release-1 feature sits on a screen (or says `no_screen: true`, for a feature with nothing to see). The design step draws exactly these screens, no more.
7. **Data it reads and writes.** Each item: reads, writes or both, where it comes from, sensitivity (`public`, `internal`, `personal`, `secret`), what is lost if the store is lost. Personal or secret data needs a `handling` line (where it lives, who can see it, how long it is kept). List the `features` that write it, so their build tickets are marked high risk. Collect only what a feature needs.
8. **Requirements that are not features.** Constraints from discovery (they arrive pre-filled from the brief; keep them and add the test), what must hold where people's data or a model's text crosses into the tool, response time where it matters, each with a test.
9. **Failure and edge cases.** What happens when each outside service the job relies on (a model, a data feed) is down or slow, plus edge cases from real data: empty input, one bad row, duplicates, very long text, a value in an unexpected format, the uncertain case. Each with a test. What the user sees here is exactly what the design step must draw: write a badge or banner as `badge: <exact words>` so the brief carries the words.
10. **Success measures.** What changes for the user or the business, the baseline, the target and how it is measured. Every target says where it came from: `stated_by <person>`, `data <source>`, `measured`, or `[Estimate]` with its basis. Never invent a baseline; unknown stays unknown and becomes an open question.
11. **Open questions and assumptions.** Each open question has an owner and says which features it blocks. Each assumption names who can confirm it. Questions from discovery carry over unless answered.

## What the check enforces (`spec_check.py check`)

Blockers: an unfilled `TODO`; a missing problem, solution, goal, user, feature, decision, failure case or release 1; a feature that traces to no need; a feature with no acceptance test; a test without given/when/then, without a `check` command (automated) or without `steps` (manual, review); a model decision without a fallback or hand-off rule; personal or secret data without handling; duplicate or dangling ids; a need from the brief with no feature and not on the cut list; a spec built on a brief that has since changed; `signed` without a person and a link.

Majors: no `if_cut`, or an `if_cut` that says nothing breaks; a `could` feature in release 1; unmeasurable wording with no number; a release-1 must-have tested only by review; no automated test anywhere; a model asked to count or calculate; a requirement, failure case or measure without a test, target or source; a feature that looks like a cut item; no screens, a screen that serves nothing or a release-1 feature on no screen; non-goals, simpler options weighed, constraints, the first-release test or sign-off decisions from the brief dropped.

Minors: story not in "As ... I want ... so that ..." form; no edge cases; open questions without an owner; release 1 with more than seven features.

Exit codes: 0 no blocker, 1 blockers, 2 the file can't be read. The report JSON (`--report`) has `ok`, counts and every finding, so a build pipeline can gate on it.

## The spec file (`product-spec.json`, schema `product-spec/1`)

```json
{"schema": "product-spec/1", "project": "...", "date": "YYYY-MM-DD", "version": 1, "status": "draft|signed",
 "builds_on": {"problem_brief": {"path": "...", "sha256": "..."}, "discovery": ["01-root-problem.md"]},
 "problem": {"summary": "...", "evidence": [{"text": "...", "source": "[Said] ... | [Data] ..."}]},
 "solution": {"summary": "...", "source": "..."}, "goal": "...",
 "why_this_shape": [{"option": "", "rung": "no-new-system|existing-or-off-the-shelf|script-or-sheet|single-app|...", "chosen": false, "reason": "the need it failed"}],
 "users": [{"id": "U1", "role": "", "trigger": "", "job": "", "done_when": "", "skill_level": "", "device": "", "how_many": ""}],
 "success_measures": [{"id": "M1", "measure": "", "baseline": "", "target": "", "how_measured": "", "source": "stated_by ..."}],
 "features": [{"id": "F1", "title": "", "story": "As ... I want ... so that ...", "user": "U1", "capabilities": ["N1"],
   "need": "", "if_cut": "", "release": 1, "priority": "must|should|could",
   "acceptance": [{"id": "F1-A1", "given": "", "when": "", "then": "", "kind": "automated|manual|review",
                   "check": "command (automated)", "steps": ["(manual, review)"]}]}],
 "screens": [{"id": "S1", "name": "", "kind": "form|view|message", "user": "U1", "shows": "", "serves": ["F1"]}],
 "non_goals": [{"item": "", "why": "", "revisit_when": ""}],
 "data": [{"item": "", "direction": "reads|writes|both", "source": "", "sensitivity": "public|internal|personal|secret", "handling": "", "lost_if": "", "features": ["F4"]}],
 "decisions": [{"id": "D1", "decision": "", "done_by": "code|model|person", "why": "", "fallback": "", "handoff_rule": "", "feature": "F1"}],
 "requirements": [{"id": "R1", "requirement": "", "from": "constraint|security|derived from R1|...", "test": ""}],
 "failure_cases": [{"id": "E1", "kind": "failure|edge", "when": "", "tool_does": "", "user_sees": "", "test": ""}],
 "releases": [{"number": 1, "features": ["F1"], "path": ["S1 screen", "S2 screen"], "acceptance": "end-to-end test"}],
 "decisions_for_sign_off": [""], "open_questions": [{"question": "", "owner": "", "blocks": ["F2"]}],
 "assumptions": [{"text": "", "confirm_with": ""}], "sign_off": {"by": null, "where": null, "at": null}}
```

The problem brief (`problem-brief.json`, schema `problem-brief/1`), every field optional except the problem and solution:

```json
{"schema": "problem-brief/1", "project": "...",
 "problem": {"summary": "", "evidence": [{"text": "", "source": "[Said] ..."}]}, "solution": {"summary": "", "source": ""},
 "goal": "", "users": [{"id": "U1", "role": "", "trigger": "", "job": "", "done_when": "", "skill_level": "", "device": "", "how_many": ""}],
 "needs": [{"id": "N1", "need": "", "from": "who said it"}], "constraints": [""],
 "options_weighed": [{"option": "", "rung": "no-new-system|...", "chosen": false, "reason": ""}],
 "non_goals": [{"item": "", "why": "", "revisit_when": ""}], "first_release_acceptance": "",
 "decisions_for_sign_off": [""], "open_questions": [""]}
```

Import it instead of shelling out: `from spec_check import load, init_spec, check_spec, render_markdown, draft_tickets`. Tests: `python3 test_spec_check.py` (no network).

## Fit with other skills (all optional)

- **Discovery suite** (`grill-me-80-20`, `constraint-mapper`, `simplify-before-ai`, `bold-bet-brief`): supplies the problem, the bottleneck, the AI split and the decision. This skill does not re-run discovery; a gap there becomes an open question.
- **`usable-by-design`:** plan mode's done-tests become `manual` or `review` acceptance tests here; design hand-off mode reads this spec (screens, failure cases, words) to brief the mock-up and checks the mock-up against it. It comes next.
- **`system-architecture`:** comes after the mock-up. It reads this spec and the design brief, and its check confirms every feature, screen, data item and fallback text is carried into the system.
- **`build-conductor`:** takes `build/spec-tickets.json` as the start of its plan and the release-1 acceptance as the first milestone's done-test.
- **`output-check`:** any feature that shows facts to a user gets an acceptance test that runs the output check, not only "the page loads".
- **`adversarial-reviewer`:** the one optional outside read of the spec.

## Telemetry

At the end of each use, append one run record to `.skill-runs/runs.jsonl` following the skill telemetry convention: skill name, start and end time, outcome, every gate with pass/fail counts from code (here the spec check: blockers, majors, minors, features, acceptance tests), every item handed to a person with the reason (open questions, sign-off decisions), and output paths. Add model, session, tokens and cost only when the runner reports them, marking where they came from; otherwise leave them `null`. Never estimate them. If a dev board with a `skill_runs` collection exists, write the same record there too. Logging never blocks or changes the work.

## Done when

- `spec_check.py check` exits 0, and each remaining major is fixed or has a stated reason.
- `product-spec.md` is rendered from the final JSON.
- The person said yes to the goal, release 1, the cut list and the code/model/person split, and the JSON records who and where.
- Next: the design mock-up, then the architecture. `build/spec-tickets.json` is drafted once the architecture is signed.

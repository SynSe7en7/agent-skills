---
name: "product-spec"
description: "Turn a found problem, a proposed solution and (if present) a system architecture hand-off into one well-defined, simplest-workable product spec: users and job, features that each trace to a need with a runnable acceptance test, cut list, data read and written, code vs model vs person split, failure and edge cases, release 1 first. Machine-readable JSON plus a rendered page, checked by code, ready for a builder and a design hand-off."
---

# Product spec

A spec is worth writing only if a builder can build from it without asking, a tester can tell done from not done, and nothing in it is there without a reason. This skill writes that spec, as one JSON file (`product-spec.json`, the source) and a page rendered from it (`product-spec.md`), and checks it with code (`spec_check.py` in this folder) before anyone signs it.

The bar is **the simplest workable solution** the problem and the proposed solution require, worked out from first principles. Simple is the quality bar, not a shortcut: every feature traces to a stated need, every feature says what breaks for the user without it, the cut list says what is left out and why, and release 1 is the smallest version that does the job for a real user.

Works on its own, on any product. It reads earlier hand-offs when they exist and asks for what is missing when they don't.

## Inputs

Read whatever exists; ask only for what is missing and changes the spec.

| Input | Where it usually is | Used for |
| --- | --- | --- |
| The problem found in discovery | `01-root-problem.md` (`grill-me-80-20`), `02-constraint-map.md` (`constraint-mapper`), or the person's description | Problem, evidence, goal, success measures |
| The proposed solution and the AI split | `03-ai-scope.md` (`simplify-before-ai`), `04-decision-brief.md` (`bold-bet-brief`) | Solution, which decisions are code, model or person |
| The architecture hand-off | `architecture-handoff.json`, its `spec_step` section (schema `system-architecture-handoff/1`, from the `system-architecture` skill) | Why this shape (simpler options weighed and why each failed), capabilities, system needs, data, constraints, failure behaviour, first release, non-goals, sign-off decisions, open questions |
| Usability done-tests | `05-ui-spec.md` (`usable-by-design` plan mode), if it ran first | Extra acceptance tests of kind `review` or `manual` |
| Sample data | the data folder or a data intake report | Edge cases from real rows, realistic acceptance data |

Default folder: `./discovery/` (the same one the other hand-offs use), or where the person says.

**The architecture file is the source of truth for the system.** If writing the spec shows the system must change (a new component, a different store, a capability that isn't there), change `architecture.json` first and re-run its hand-off command, then pick up the new hand-off. Never patch the system in the spec alone.

## How to work

1. **Start the draft from code.** With an architecture hand-off:
   `python3 spec_check.py init --handoff discovery/architecture-handoff.json --project "<name>" --out discovery/product-spec.json`.
   It copies everything the hand-off already settles (the simpler options weighed and why each failed, capabilities become feature stubs, constraints and system needs become requirements, failure behaviour becomes failure cases, the first release becomes release 1, non-goals, sign-off decisions and open questions carry over) and records the hand-off's hash, so a later change to the architecture is caught. Without one: `init --project "<name>"` gives a blank draft. Every gap is a `TODO`, and the check treats each `TODO` as a blocker.
2. **Fill it from first principles** (next section). Ask the person only what the inputs leave open and that changes the spec, all at once, 3 or 4 questions at most. In relay mode (they are interviewing someone), hand them the questions and take the answers back.
3. **Check it:** `python3 spec_check.py check discovery/product-spec.json --handoff discovery/architecture-handoff.json --report checks/spec-check.json`. Fix every blocker. Fix majors or say why each stays. Re-run until it exits 0.
4. **Render it:** `python3 spec_check.py render discovery/product-spec.json --handoff discovery/architecture-handoff.json --out discovery/product-spec.md`. Never edit the page by hand; edit the JSON and re-render.
5. **Optional outside read.** For a large or high-stakes build, one round with `adversarial-reviewer` (a model from another vendor if available) on the rendered page: missing need, untestable test, over-built release 1. One round by default; another only if that one found blockers.
6. **Sign-off.** Show the person the goal, release 1 (features and its end-to-end test), the cut list, the code/model/person split and the decisions for sign-off. Get one yes. Record it in the JSON (`status: "signed"`, `sign_off.by`, `sign_off.where` as a link to their yes, `sign_off.at`) and re-render.
7. **Hand on.** `python3 spec_check.py tickets discovery/product-spec.json --out build/spec-tickets.json` drafts one build ticket per feature in the `build-conductor` plan's ticket shape, with the feature's automated checks as its done-test. The design step (`usable-by-design`, design hand-off mode) reads `product-spec.json` directly.

## Fill it from first principles

Work in this order. Each step can remove work from the next.

1. **The job, in the user's words.** For each user: role, what makes them open it, the job, when they are done, their skill level (default: busy, not technical, first time, will not read instructions), device, how many of them. One user is normal; more than two is a smell.
2. **The need behind each capability.** Start from the problem and the job, not from the solution's feature list. For each candidate feature ask: which stated need does it serve, and **what breaks for the user if it is not built** (`if_cut`)? If the honest answer is "nothing" or "it would be nice", it goes to the cut list with the reason and when to revisit it.
3. **The smallest version that does the job.** If the architecture weighed simpler options (`why_this_shape`), keep that ladder and its reasons; a feature that brings back what a lower rung or the cut list already ruled out needs a new stated need, and if it changes the system, the architecture changes first. Otherwise prefer, in this order: no software (a change of process or a template), a change in a tool they already use, a report or message, a single page, an app. Prefer fewer features done fully over more done halfway. Release 1 holds only `must` features: the thinnest path from real input to the user's decision. `should` waits for release 2; `could` never sits in release 1.
4. **Acceptance tests a builder can run.** Each feature gets one or more tests: given (the starting data or state), when (the action), then (the observable result, with a number where a number is meant). Kind:
   - `automated`: a `check` command that exits 0 only when it passes (a test file, a script, an output check). Prefer this.
   - `manual`: numbered `steps` a person who did not build it can follow in a few minutes.
   - `review`: `steps` for a reviewer's judgement (wording, layout), used only when neither of the above can do it.
   Words like fast, easy, intuitive, robust or works well fail the check unless a number or a named check sits beside them. Release 1 also keeps the architecture's end-to-end first-release test, word for word, and may add to it.
5. **Who does what: code, model or person.** One row per decision the tool makes. Code does anything that follows from fields: counts, sums, dates, thresholds, lookups, matching on ids. A model only reads text and drafts or classifies meaning, and every model row has a `fallback` (what happens when it is down, slow or over quota) and a `handoff_rule` (what goes to a person, and how they get it). A person keeps anything irreversible, customer-facing with real stakes, or not yet well defined. The check flags a model row that asks for counting, arithmetic or date logic. Use `simplify-before-ai`'s split when it exists rather than redoing it.
6. **Data it reads and writes.** Each item: reads, writes or both, where it comes from, where it is kept, sensitivity (`public`, `internal`, `personal`, `secret`), what is lost if the store is lost. Personal or secret data needs a `handling` line (where it lives, who can see it, how long it is kept). List the `features` that write it, so their build tickets are marked high risk. Collect only what a feature needs.
7. **Requirements that are not features.** Hosting limits, security checks at each trust boundary, response time where it matters, each with a test. From the architecture hand-off these arrive pre-filled; keep them and add the test.
8. **Failure and edge cases.** Every failure behaviour from the architecture (when, what the tool does, what the user sees) plus edge cases from real data: empty input, one bad row, duplicates, very long text, a value in an unexpected format, the uncertain case. Each with a test. What the user sees here is exactly what the design step must draw.
9. **Success measures.** What changes for the user or the business, the baseline, the target and how it is measured. Every target says where it came from: `stated_by <person>`, `data <source>`, `measured`, or `[Estimate]` with its basis. Never invent a baseline; unknown stays unknown and becomes an open question.
10. **Open questions and assumptions.** Each open question has an owner and says which features it blocks. Each assumption names who can confirm it. Questions the architecture raised carry over unless answered.

## What the check enforces (`spec_check.py check`)

Blockers: an unfilled `TODO`; a missing problem, solution, goal, user, feature, decision, failure case or release 1; a feature that traces to no need; a feature with no acceptance test; a test without given/when/then, without a `check` command (automated) or without `steps` (manual, review); a model decision without a fallback or hand-off rule; personal or secret data without handling; duplicate or dangling ids; an architecture capability with no feature; a spec built on an architecture hand-off that has since changed; `signed` without a person and a link.

Majors: no `if_cut`, or an `if_cut` that says nothing breaks; a `could` feature in release 1; unmeasurable wording with no number; a release-1 must-have tested only by review; no automated test anywhere; a model asked to count or calculate; a requirement, failure case or measure without a test, target or source; a feature that looks like a cut item; architecture non-goals, simpler options weighed, constraints, failure behaviour, first-release test or sign-off decisions dropped.

Minors: story not in "As ... I want ... so that ..." form; no edge cases; open questions without an owner; release 1 with more than seven features.

Exit codes: 0 no blocker, 1 blockers, 2 the file can't be read. The report JSON (`--report`) has `ok`, counts and every finding, so a build pipeline can gate on it.

## The spec file (`product-spec.json`, schema `product-spec/1`)

```json
{"schema": "product-spec/1", "project": "...", "date": "YYYY-MM-DD", "version": 1, "status": "draft|signed",
 "builds_on": {"architecture_handoff": {"path": "...", "sha256": "..."}, "discovery": ["01-root-problem.md"]},
 "problem": {"summary": "...", "evidence": [{"text": "...", "source": "[Said] ... | [Data] ..."}]},
 "solution": {"summary": "...", "source": "..."}, "goal": "...",
 "why_this_shape": [{"option": "", "rung": "no-new-system|existing-or-off-the-shelf|script-or-sheet|single-app|...", "chosen": false, "reason": "the need it failed"}],
 "users": [{"id": "U1", "role": "", "trigger": "", "job": "", "done_when": "", "skill_level": "", "device": "", "how_many": ""}],
 "success_measures": [{"id": "M1", "measure": "", "baseline": "", "target": "", "how_measured": "", "source": "stated_by ..."}],
 "features": [{"id": "F1", "title": "", "story": "As ... I want ... so that ...", "user": "U1", "capabilities": ["N1"],
   "need": "", "if_cut": "", "release": 1, "priority": "must|should|could",
   "acceptance": [{"id": "F1-A1", "given": "", "when": "", "then": "", "kind": "automated|manual|review",
                   "check": "command (automated)", "steps": ["(manual, review)"]}]}],
 "non_goals": [{"item": "", "why": "", "revisit_when": ""}],
 "data": [{"item": "", "direction": "reads|writes|both", "source": "", "kept_in": "", "sensitivity": "public|internal|personal|secret", "handling": "", "lost_if": "", "features": ["F4"]}],
 "decisions": [{"id": "D1", "decision": "", "done_by": "code|model|person", "why": "", "fallback": "", "handoff_rule": "", "feature": "F1"}],
 "requirements": [{"id": "R1", "requirement": "", "from": "constraint|system need N5|security|...", "test": ""}],
 "failure_cases": [{"id": "E1", "kind": "failure|edge", "when": "", "tool_does": "", "user_sees": "", "test": ""}],
 "releases": [{"number": 1, "features": ["F1"], "path": ["component", "..."], "acceptance": "end-to-end test"}],
 "decisions_for_sign_off": [""], "open_questions": [{"question": "", "owner": "", "blocks": ["F2"]}],
 "assumptions": [{"text": "", "confirm_with": ""}], "sign_off": {"by": null, "where": null, "at": null}}
```

Import it instead of shelling out: `from spec_check import load, init_spec, check_spec, render_markdown, draft_tickets`. Tests: `python3 test_spec_check.py` (no network).

## Fit with other skills (all optional)

- **Discovery suite** (`grill-me-80-20`, `constraint-mapper`, `simplify-before-ai`, `bold-bet-brief`): supplies the problem, the bottleneck, the AI split and the decision. This skill does not re-run discovery; a gap there becomes an open question.
- **`system-architecture`:** supplies `architecture-handoff.json`. This skill traces every capability to a feature and keeps the architecture's limits as requirements.
- **`usable-by-design`:** plan mode's done-tests become `manual` or `review` acceptance tests here; design hand-off mode reads this spec to brief the mock-up and checks the mock-up against it.
- **`build-conductor`:** takes `build/spec-tickets.json` as the start of its plan and the release-1 acceptance as the first milestone's done-test.
- **`output-check`:** any feature that shows facts to a user gets an acceptance test that runs the output check, not only "the page loads".
- **`adversarial-reviewer`:** the one optional outside read of the spec.

## Telemetry

At the end of each use, append one run record to `.skill-runs/runs.jsonl` following the skill telemetry convention: skill name, start and end time, outcome, every gate with pass/fail counts from code (here the spec check: blockers, majors, minors, features, acceptance tests), every item handed to a person with the reason (open questions, sign-off decisions), and output paths. Add model, session, tokens and cost only when the runner reports them, marking where they came from; otherwise leave them `null`. Never estimate them. If a dev board with a `skill_runs` collection exists, write the same record there too. Logging never blocks or changes the work.

## Done when

- `spec_check.py check` exits 0, and each remaining major is fixed or has a stated reason.
- `product-spec.md` is rendered from the final JSON.
- The person said yes to the goal, release 1, the cut list and the code/model/person split, and the JSON records who and where.
- Optional: `build/spec-tickets.json` is drafted for the build.

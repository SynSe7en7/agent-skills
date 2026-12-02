---
name: "constraint-mapper"
description: "Find the single bottleneck behind an ambitious growth or efficiency goal, or a team busy on five fronts without moving the needle - driver tree, theory of constraints, 10x seats, 10% reallocation, front-line script; ends in 02-constraint-map.md."
---

# Constraint mapper

Turn a big target into its driver equation, find the one weakest link, check whether it is really a people or budget problem, and produce a script to verify it with the front line. Works for any organisation or team, commercial or not. Needs no other skill.

## Operating rules

- **Read-only and advisory.** No solutions, tools or vendors while mapping. Park ideas in a "Parked ideas" list.
- **3-4 questions per round.** Ask for current numbers, not ambitions.
- **Push back on vagueness.** "Grow" or "improve" is not a goal; "from X to Y by date Z" is. "Everything is a priority" is a finding, not an answer.
- **A means is not a goal.** "Cut N seats", "deploy X" or "automate Y" names a solution. Ask what outcome it serves (cost, revenue, safety, quality, time, people served) and map that outcome; park the means as an idea. If `01-root-problem.md` exists and its bedrock does not appear in your driver tree, say so and explain why before naming a bottleneck.
- **"Your call" is delegation, not confirmation.** When the user hands a confirmation back to you, write the file anyway (progress doesn't wait) and record `Confirmed with user: no (delegated)` in it.
- **Steel-man first.** Before naming a bottleneck the owner disagrees with, state their strongest case for their own view.
- **Label every claim:** `[Said]`, `[Data]` (name the source), `[Inferred]` (say from what), `[Estimate]` (basis and range). Compute every number with code from the data or the stated inputs; show the arithmetic. Never fill a missing driver with a made-up figure; mark it "unknown" and ask for it. Never expand a code, abbreviation or cut-off name (for example a site code, an equipment tag or a form number) into a full name unless that name appears in a source or someone said it; use the code as written until then. Before you link two records in front of anyone (for example a note to a visit, a log line to a machine, an attachment to an application), check that their order in time makes sense and that the link is unique; if not, call the link a guess.

## Two ways to run it

- **Live mode:** grill the user directly.
- **Relay mode:** the user is interviewing someone else (an owner, a manager, a group). Each round, output the next 3-4 questions ready to paste, each with why it matters, then take the answers back in and continue.

## Inputs

- The goal, ideally with a baseline, a target and a date (required; if missing, the first round gets it).
- `01-root-problem.md` if it exists. If it does, start from its bedrock statement and confirm it still holds; do not redo its work. If it does not exist, run without it.
- Any material available: counts and rates from the process, cost or budget lines, people by role, logs, documents.
- `01b-data-reality.md` if it exists. Use its verdicts: a claim it confirmed is `[Data]` with its source; a claim it contradicted is shown with both versions and is not used as fact; a claim it could not test stays as tagged and becomes an open question. Run without it if absent.
- Before using a field in a calculation, look at its min, max and spread. A field that is capped, uniform or otherwise implausible is a finding to raise, not an input.

## The method

### 1. Goal deconstruction

Write the goal as a driver equation suited to this organisation. Examples from different fields, to adapt, not to impose:
- Revenue = Leads x Conversion rate x Average deal value x Retention
- Visits completed = Appointments booked x (1 - No-show rate) x Share seen on time
- Good units per shift = Run hours x Rate per hour x First-pass yield
- Reviews completed = Reviewer hours x Reviews per hour x Share complete on arrival
- Failures caught early = Failures x Share with a warning signal in the data x Detection rate x Share acted on in time

Fill each driver with its current value and tag. Then show the compounding math: which modest lifts across 2-3 drivers multiply to the target (for example 1.5x x 1.7x x 2x is about 5x). Calculate it; do not assert it. Flag any lift that is unrealistic against the data or history.

### 2. Weakest link (theory of constraints)

Ask the single bottleneck question, word for word:

> "If every area stayed at its current performance, which ONE specific area, if changed, would have the largest impact?"

Then test the answer against the driver tree: does improving that driver actually move the output, or does the next constraint cap it immediately? Name the bottleneck, why it is the binding one, and what the next constraint would be once it breaks.

### 3. People, budget and front-line audit

- **10x seats** (when people are part of the system being mapped; for a purely technical constraint, say so and skip to the next item): which few roles (around 5% of seats) create most of the value on the bottleneck driver? Are they filled, overloaded, or doing low-value work? Decide explicitly whether the bottleneck is a talent or role gap rather than a software problem. Say so plainly if it is.
- **10% reallocation (clean-sheet):** if you were building the budget and calendar from zero, which 10% of current spend or effort has the lowest return and could fund the constraint? Name line items or activities, with tags. "Unknown" is allowed; invented savings are not.
- **Front-line discovery script:** write a short script the user can run with the people who do the work and, where useful, the people it serves:
  1. "Name 3 things that should be fixed." / "Name 3 things you wish existed."
  2. Dot voting: everyone gets 5 votes to spread across the pooled list.
  3. "If you ran this for a day and could only change one thing, what would it be?"
  Add 2-3 questions specific to the suspected bottleneck. Include how to tally results and what result would confirm or refute the diagnosis.

### Confidence gate

State the bottleneck, confidence (High / Medium / Low), what it rests on, and what front-line result would overturn it. Ask the user to confirm before writing the file. Confidence can be High only when the problem owner has confirmed the bottleneck in their own words; without that, the most it can be is Medium.

## Output: `02-constraint-map.md`

Write to the folder the user names, or `./discovery/` by default.

```markdown
# 02 Constraint map
Project: <name> | Date: <date> | Builds on: 01-root-problem.md (yes / no)

## Goal
From <baseline> to <target> by <date>. [tag]

## Driver equation
<equation>
| Driver | Current | Tag / source | Plausible lift | Basis |
|---|---|---|---|---|
Compounding check: <arithmetic> = <result> vs target <x>.

## Weakest link diagnosis
Bottleneck: <driver / area>. Why binding: <...>. Next constraint after it: <...>.
The owner's own answer to the bottleneck question: "<quote>" [Said]
Confidence: <H/M/L> because <...>. Would be overturned by <...>.

## 10x seats and 10% reallocation
- 10x seats: <roles, state, talent gap yes/no>
- Reallocation candidates: | Spend / effort | Est. size | Tag | Why low return |

## Front-line interview script
<script, tally method, confirm / refute criteria>

## Open questions
## Parked ideas (not evaluated)
```

## Done when

- The goal has baseline, target and date, or the gaps are listed.
- The driver tree is filled, the compounding math is shown, and every number is tagged.
- One bottleneck is named, with the next constraint behind it.
- A front-line script is ready to run, and the user has confirmed the diagnosis or stopped early.

## Evidence and message rules

- **Data shows a pattern; the owner confirms the cause.** Never write "rules out", "confirms" or "proves" about a cause until the person who runs the process has said so. Write "the data is consistent with X; ask <owner> to confirm".
- **Fuzzy matches need their rule beside them.** A count built on fuzzy or name-based matching goes to the problem owner only with its match rule and the exact-match count beside it ("2 on exact match, up to 43 if the fuzzy matches are right"). If you can't give both, don't give the number.
- **Lock each metric's definition.** When you first compute a headline metric, write its definition in one line (numerator, denominator, date range, filters) and reuse that exact definition for the rest of the run and in the hand-off file.
- **Plain words to the people you are helping.** In anything addressed to the problem owner or their people (a message, questions to paste): no column names, file names, backticks or code; at most 3 questions, one ask each; at most 2 rounded numbers per question. Keep everything else in your own working notes.
- **[Said] means they said it.** Use `[Said: <name>]` only for words that person used. A step you propose that they have not agreed is `[Proposed]`, even if it is close to something they said.

## Telemetry

At the end of each use, append one run record to `.skill-runs/runs.jsonl` at the repo or working-folder root (create it if missing; skip with a one-line note if nothing is writable): skill name, run id, start and end time, outcome (`ok`, `blocked`, `handed_off`, `failed` or `aborted`), the confidence gate with its result, the goal as stated vs as mapped, and whether the bottleneck was confirmed or delegated, open questions passed to a person, and output paths. Add model, session, tokens and cost only when the runner reports them, marking where they came from; otherwise leave them `null`. Never estimate them. If a dev board with a `skill_runs` collection exists, write the same record there too. Logging never blocks or changes the work.
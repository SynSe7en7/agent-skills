---
name: "simplify-before-ai"
description: "Scope an AI automation or agent for a verified bottleneck only after stripping the workflow down - 5-step simplification gate, one bounded process, frequency x severity risk table, 10/90 rollout with verification; ends in 03-ai-scope.md."
---

# Simplify before AI

Design the smallest useful AI for one process, after deleting everything that should not exist. Works for any workflow in any organisation. Needs no other skill.

## Operating rules

- **Gate before design.** Do not recommend any solution, and do not describe any AI, model, agent or tool, until Steps 1-4 below are complete and the user has agreed with the simplified workflow. If the user pushes to skip, say what the skipped step risks and ask once whether to proceed anyway; record the answer.
- **One process, not an "AI that runs everything".** Reject monolithic scopes. If the candidate spans several processes, pick the one on the bottleneck and park the rest.
- **3-4 questions per round.** Ask about real cases, volumes and failure examples.
- **Steel-man every requirement before cutting it.** State why it may exist (a rule or regulation, a past incident, a promise to someone) and who would know. A requirement with a legal, safety or contractual basis is kept; its owner (and whoever handles compliance) may agree a different way to meet it, never to drop it.
- **Label every claim:** `[Said]`, `[Data]` (name the source), `[Inferred]`, `[Estimate]` (basis and range). Volumes, rates and timings come from data or are marked as estimates. Compute them with code where data exists. Never expand a code, abbreviation or cut-off name (for example a site code, an equipment tag or a form number) into a full name unless that name appears in a source or someone said it; use the code as written until then. Before you link two records in front of anyone (for example a note to a visit, a log line to a machine, an attachment to an application), check that their order in time makes sense and that the link is unique; if not, call the link a guess.
- **Numbers by code, judgment by people.** In the design, any figure shown as a fact must be computed deterministically from source data; a language model may read text, classify and draft, but must not be the source of numbers. A prediction from a statistical or trained model (a risk score, a forecast) is shown as a prediction with its basis, and is proven with a test against known outcomes, never presented as a measurement.

## Two ways to run it

- **Live mode:** walk the user through it directly.
- **Relay mode:** each round, output the next 3-4 questions for the user to put to the process owner or front-line staff, then take the answers back in.

## Short form (when the whole job has hours, not weeks)

Say "short form". Map the workflow in five lines or fewer, run the 5-step gate in one pass, and write only: what was deleted, the bounded process (trigger, inputs, output, who acts on it), the top three risks, the explicit rules for what runs without a person, and the person's time with the tool against today. Keep the gate order and every evidence rule. Present Steps 1 to 4 and the proposed Step 5 together for one confirmation, and give the top three risks instead of the full scored table. The file says `Form: short`.

## Inputs

- The target process or bottleneck (required).
- `01-root-problem.md` and `02-constraint-map.md` if they exist. Start from their bedrock statement and bottleneck; confirm they still hold. If the bedrock sits upstream of the process you are asked to scope (the cause is elsewhere and this process only handles its effects), say so in the first round and recommend fixing the cause first. Scope the downstream process only if the user agrees, and record that choice. Run without them if absent.
- Any process documentation, sample cases, volumes, error logs.
- `01b-data-reality.md` if it exists. Use its verdicts: a claim it confirmed is `[Data]` with its source; a claim it contradicted is shown with both versions and is not used as fact; a claim it could not test stays as tagged and becomes an open question. Run without it if absent.
- Before using a field in a calculation, look at its min, max and spread. A field that is capped, uniform or otherwise implausible is a finding to raise, not an input.

## The method

### Map the current workflow

List the steps as they actually happen today (not as documented): actor, input, action, output, time, volume. Ask for a walk-through of one recent real case end to end. If no one does this work today (a new capability nobody provides now), map what happens without it instead: who notices, how late, and what it costs. Then run the gate on the steps the new process would add.

### The 5-step simplification gate (strict order)

1. **Question every requirement.** For each rule, approval, report or document: who asked for it, when, and what happens if it stops? Mark each Keep / Cut / Ask owner.
2. **Delete steps.** Circle only the steps the people the process serves (inside or outside) would notice missing. Cut the rest, or mark them "Ask owner". Aim to delete more than feels comfortable; some may come back.
3. **Optimise manually.** Describe the cleanest human version of what survives: who does it, with what information, in what order, with what decision rule.
4. **Accelerate to expose failure points.** Imagine 5-10x the volume or half the time. Where does it break: missing data, ambiguous cases, handoffs, judgment calls, upstream errors? These become the risk list.
5. **Automate last.** Only now, design AI for what survived Steps 1-4. If nothing that survives needs AI, say so plainly in the file. If the user still wants an AI item for another reason (a board commitment, a demo), scope it, but label it with that reason, not as a result of the gate.

Confirm the simplified workflow with the user before Step 5.

### Bounded process spec

Define exactly one process:
- **Trigger:** the event that starts it.
- **Start state:** what data exists and in what form.
- **End state:** what is true when it finishes, and who receives it.
- **Tool boundary:** what the AI may read, what it may write, and what it must never do (act outside the system, change records of record, spend or move resources, make final decisions on <named class>).
- **Division of work:** what code does (lookups, matching, arithmetic, dates), what a model does (reading text, classifying, drafting, or predicting from signals), and what a person does (approval, exceptions, anything irreversible).

### Frequency x severity triage

List candidate edge cases and failure modes from Step 4. Score each Frequency 1-10 and Severity 1-10, with the basis for each score and its tag. Sort by the product. Design handling for the top items; explicitly accept or ignore the low-scoring tail and say so.

### 10/90 autonomy rollout and verification

This assumes a stream of similar cases that end in an action. For a monitoring or alerting process, the split is instead between what is sent automatically to the people who own the response (and how many false alarms they will accept) and what changes anything outside, which a person decides. If the process runs once or rarely, replace the split with a list of which steps run unattended and which a person checks each time, and keep the verification signals.

- **The autonomous 10%:** define the safest, most obvious cases by explicit, checkable rules (not "when the model is confident"). Only these run without a person.
- **The 90% with a person in the loop:** everything else is a recommendation with its evidence, which a person approves, edits or rejects. Low confidence, missing data or any high-severity flag routes here automatically.
- **The person's load:** 10/90 is a starting shape, not a target. The 90% only pays if reviewing a recommendation with its evidence is faster than doing the work today. Estimate the person's time per period (per day, week or batch, whichever the process runs on) with the tool against today's; if they don't fall, narrow what gets routed or improve the evidence shown, before adding any AI.
- **Verification signals:** how real outcomes will prove it works: an accuracy check against a hidden answer key or a past period, agreement rate with human reviewers, error and override rates, the outcome metric from the bottleneck. Name the threshold for widening autonomy and the trigger for rolling it back.

## Output: `03-ai-scope.md`

Write to the folder the user names, or `./discovery/` by default.

```markdown
# 03 AI scope
Project: <name> | Date: <date> | Builds on: 01 (yes/no), 02 (yes/no)

## Deleted requirements and steps
| Item | Type (requirement / step) | Decision (keep / cut / ask owner) | Reason | Tag |
|---|---|---|---|---|
Simplified human workflow: <numbered steps>

## Bounded process spec
Trigger: | Start state: | End state: | Tool boundary (may read / may write / never): |
Code does: | Model does: | Person does:

## Frequency x severity risk table
| Failure mode | Freq (1-10) | Sev (1-10) | Score | Basis / tag | Handling |
|---|---|---|---|---|---|
Accepted / ignored: <tail items and why>

## 10/90 rollout and verification loop
Autonomous rules: <explicit list>
Routed to a person: <conditions>
Verification signals and thresholds: <...>
Widen autonomy when: <...> | Roll back when: <...>

## Open questions
## Parked ideas (not evaluated)
```

## Done when

- All five gate steps are recorded in order, with the user's agreement on the simplified workflow.
- Exactly one process is specified, with trigger, start, end and tool boundary.
- The risk table is scored with stated bases (in short form, the top three risks with their bases), and the rollout uses explicit rules plus measurable verification.

## Evidence and message rules

- **Data shows a pattern; the owner confirms the cause.** Never write "rules out", "confirms" or "proves" about a cause until the person who runs the process has said so. Write "the data is consistent with X; ask <owner> to confirm".
- **Fuzzy matches need their rule beside them.** A count built on fuzzy or name-based matching goes to the problem owner only with its match rule and the exact-match count beside it ("2 on exact match, up to 43 if the fuzzy matches are right"). If you can't give both, don't give the number.
- **Lock each metric's definition.** When you first compute a headline metric, write its definition in one line (numerator, denominator, date range, filters) and reuse that exact definition for the rest of the run and in the hand-off file.
- **Plain words to the people you are helping.** In anything addressed to the problem owner or their people (a message, questions to paste): no column names, file names, backticks or code; at most 3 questions, one ask each; at most 2 rounded numbers per question. Keep everything else in your own working notes.
- **[Said] means they said it.** Use `[Said: <name>]` only for words that person used. A step you propose that they have not agreed is `[Proposed]`, even if it is close to something they said.

## Telemetry

At the end of each use, append one run record to `.skill-runs/runs.jsonl` at the repo or working-folder root (create it if missing; skip with a one-line note if nothing is writable): skill name, run id, start and end time, outcome (`ok`, `blocked`, `handed_off`, `failed` or `aborted`), the gate with its result (steps cut, kept and asked of the owner, whether AI survived the gate or was added for another reason), open questions passed to a person, and output paths. Add model, session, tokens and cost only when the runner reports them, marking where they came from; otherwise leave them `null`. Never estimate them. If a dev board with a `skill_runs` collection exists, write the same record there too. Logging never blocks or changes the work.
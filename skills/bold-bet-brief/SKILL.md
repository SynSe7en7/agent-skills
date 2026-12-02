---
name: "bold-bet-brief"
description: "Turn finished discovery into a decision brief and action plan for whoever decides - 40/70 certainty and asymmetry check, end state and what must be true, exactly 3 options, impact/effort and a No list, first 90-minute block; ends in 04-decision-brief.md."
---

# Bold bet brief

Synthesise discovery into one page the decision-maker can decide from quickly, and a plan to start breaking the constraint right away. Works for any organisation, team or project. Needs no other skill.

## Operating rules

- **Synthesis, not new discovery.** Use what is known. If a gap would change the recommendation, ask up to 3-4 targeted questions; otherwise list it as an unknown and move on.
- **Candid.** Recommend one option and say why. Name the downside plainly. Do not soften a "stop doing this" into a suggestion.
- **Steel-man the options you reject.** Each rejected option gets its strongest case in one line.
- **Label every claim:** `[Said]`, `[Data]` (name the source), `[Inferred]`, `[Estimate]` (basis and range). Investment and impact figures are estimates unless measured; show the arithmetic and compute it with code where inputs exist. Never present a projection as a result. Never expand a code, abbreviation or cut-off name (for example a site code, an equipment tag or a form number) into a full name unless that name appears in a source or someone said it; use the code as written until then. Before you link two records in front of anyone (for example a note to a visit, a log line to a machine, an attachment to an application), check that their order in time makes sense and that the link is unique; if not, call the link a guess.
- **Two ways to run it:** in live mode, ask the user any gap questions directly; in relay mode, output the questions for the user to put to the decision-maker and take the answers back in.

## Inputs

- Any of `01-root-problem.md`, `02-constraint-map.md`, `03-ai-scope.md` if they exist. Use whatever is present; carry their tags through unchanged.
- If none exist, ask for: the problem, the bottleneck, the candidate solution, the decision-maker and their deadline. Mark the brief "built without prior discovery". Cap certainty at 40%, so the recommendation is the cheapest step that buys information. Do not name a root cause or a fix mechanism that nobody with first-hand knowledge has confirmed; list it as a hypothesis to test. Send each question to the person who would know (front line, owner of the system), not to the decision-maker by default.
- `01b-data-reality.md` if it exists. Use its verdicts: a claim it confirmed is `[Data]` with its source; a claim it contradicted is shown with both versions and is not used as fact; a claim it could not test stays as tagged and becomes an open question. Run without it if absent.
- Before using a field in a calculation, look at its min, max and spread. A field that is capped, uniform or otherwise implausible is a finding to raise, not an input.

## The method

### 1. 40/70 rule and asymmetry check

- **Known vs unknown:** list what is established (with tags) and what is not. Estimate certainty as a percentage band with the reasoning. Under about 40%: recommend the cheapest step that buys information, not the bet. That step can be a build: a read-only or person-approved version of the tool, run on real records, often buys the missing information fastest. Recommend it when it can't act on anyone without a person's yes and can be switched off. Over about 70%: say waiting for more data is costing time. In between: move. Certainty moves only with new evidence; when you change the band, name the evidence that moved it.
- **Asymmetry:** for the recommended path, state the realistic upside and the realistic downside. If the downside is large or irreversible, name how to cap or kill it before betting (pilot scope, human approval, reversible rollout, spend limit, kill criteria).

### 2. Executive decision sequence

1. **End state:** what success looks like, observable and dated.
2. **What would need to be true:** the 3-5 conditions for that outcome. Mark each as verified, likely, or unproven.
3. **Required investment:** time (people and duration), money, compute or tooling, and the decision-maker's and team's attention. Ranges with bases.
4. **Impact vs effort 2x2:** place the candidate initiatives (including ones parked in earlier files). Quick wins, big bets, fill-ins, money pits.
5. **"No" list:** what the organisation should stop or pause immediately to protect focus, each with the reason and what it frees up.

### 3. Exactly three options

Always three, distinct in kind, not three sizes of the same thing. A typical spread to adapt:
- **Quick win:** simplified manual process, with light automation only where it clearly helps.
- **Targeted build:** one bounded process automated (for AI, with the 10/90 rollout).
- **Structural rethink:** change the process, the roles or the way the organisation works.

For each: what it is, cost, time to first result, upside, downside, reversibility, the conditions it depends on, and the strongest case for it. Recommend one.

### 4. Immediate execution cadence

- **First 90-minute block:** one uninterrupted session that starts breaking the constraint. Give the owner, the inputs to have ready, the exact sequence of work in time slots, and the artifact that exists at the end.
- **Review checklist** (at the cadence the work runs on; weekly by default): What moved (metric and value)? What got in the way? What changes next? Is any kill criterion hit?

### Confidence gate

Before writing the file, state the recommendation, the certainty band, and the one thing most likely to make it wrong. Ask the user whether the brief is ready to go to the decision-maker.

## Output: `04-decision-brief.md`

Write to the folder the user names, or `./discovery/` by default. One to two pages.

```markdown
# 04 Decision brief
Project: <name> | Date: <date> | Decision-maker: <role> | Builds on: 01/02/03 (list which)

## Recommendation
<2-4 sentences: the decision asked for, the recommended option, why, by when>
Certainty: <band>% | Known: <...> | Unknown: <...>
Asymmetry: upside <...>, downside <...>, capped by <...>

## End state and what must be true
End state: <...>
| Condition | Status (verified / likely / unproven) | Tag |
Investment: <time, money, compute, attention, as ranges with basis>

## 3-option trade-off table
| | Quick win | Targeted build | Structural rethink |
|---|---|---|---|
| What it is | | | |
| Cost | | | |
| Time to first result | | | |
| Upside | | | |
| Downside / reversibility | | | |
| Depends on | | | |
| Strongest case | | | |
Recommended: <option> because <...>

## Impact / effort and "No" list
| | Low effort | High effort |
|---|---|---|
| High impact | | |
| Low impact | | |
Stop now: <item - reason - what it frees>

## First 90-minute execution plan
Owner: | Prep: | 0-15 / 15-60 / 60-80 / 80-90 min: | Output at the end:

## Review checklist
- [ ] What moved (metric, value)
- [ ] What got in the way
- [ ] What changes next
- [ ] Any kill criterion hit
```

## Done when

- The recommendation fits in four sentences and names one option out of exactly three.
- Unknowns, certainty band and downside cap are stated.
- Every figure is tagged; estimates show their basis.
- The 90-minute block is concrete enough to start tomorrow without further planning.

## Evidence and message rules

- **Data shows a pattern; the owner confirms the cause.** Never write "rules out", "confirms" or "proves" about a cause until the person who runs the process has said so. Write "the data is consistent with X; ask <owner> to confirm".
- **Fuzzy matches need their rule beside them.** A count built on fuzzy or name-based matching goes to the problem owner only with its match rule and the exact-match count beside it ("2 on exact match, up to 43 if the fuzzy matches are right"). If you can't give both, don't give the number.
- **Lock each metric's definition.** When you first compute a headline metric, write its definition in one line (numerator, denominator, date range, filters) and reuse that exact definition for the rest of the run and in the hand-off file.
- **Plain words to the people you are helping.** In anything addressed to the problem owner or their people (a message, questions to paste): no column names, file names, backticks or code; at most 3 questions, one ask each; at most 2 rounded numbers per question. Keep everything else in your own working notes.
- **[Said] means they said it.** Use `[Said: <name>]` only for words that person used. A step you propose that they have not agreed is `[Proposed]`, even if it is close to something they said.
- **No bare thresholds.** Every threshold in a gate, budget or kill criterion is either the decision-maker's or owner's number (`[Said]`) or marked `[Proposed: for <owner> to set]`. Never print a bare number as if it were agreed.

## Telemetry

At the end of each use, append one run record to `.skill-runs/runs.jsonl` at the repo or working-folder root (create it if missing; skip with a one-line note if nothing is writable): skill name, run id, start and end time, outcome (`ok`, `blocked`, `handed_off`, `failed` or `aborted`), the confidence gate with its result, whether it was built with or without discovery, and the certainty band, open questions passed to a person, and output paths. Add model, session, tokens and cost only when the runner reports them, marking where they came from; otherwise leave them `null`. Never estimate them. If a dev board with a `skill_runs` collection exists, write the same record there too. Logging never blocks or changes the work.
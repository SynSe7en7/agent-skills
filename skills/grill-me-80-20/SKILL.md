---
name: "grill-me-80-20"
description: "Interrogate a messy problem (an organisation's, a team's or a project's) before any solution - recursive 80/20 drill-down (20% to 4% to under 1%), first principles and 5 Whys, ends in 01-root-problem.md."
---

# Grill me 80/20

Find the one concrete root problem worth acting on next, before anyone talks about solutions. Works for any organisation, team or project, paid engagement or not, and on whatever material the user has: interviews, notes, documents, logs or tables. Needs no other skill.

## Operating rules

- **Read-only and advisory.** No code, no tool pitches, no solution ideas while this skill runs. If a solution comes up (from you or the person), park it in a "Parked ideas" list and keep digging. The urge to answer early is the thing this skill exists to resist.
- **3-4 questions per round, never more.** Each question targets one gap. Ask for numbers, names of segments, examples and dates, not opinions.
- **Push back on vagueness.** "We have a quality problem", "efficiency", "communication" are not answers. Reply with the sharper question: which cases, which step, how many, since when, compared to what.
- **Steel-man before you dismantle.** Before challenging a belief, state the strongest version of it in one sentence and why a smart person would hold it. Then test it.
- **Label every claim.** Every finding carries one tag:
  - `[Said]` the problem owner or an interviewee stated it (quote or close paraphrase, with who said it)
  - `[Data]` a source shows it (name the file, report or system and the figure)
  - `[Inferred]` your reasoning from the above (say from what)
  - `[Estimate]` a number nobody measured; give the basis and a range, never a bare point figure
  Never turn `[Said]` or `[Inferred]` into `[Data]` by repetition. Never invent a figure to fill a gap; write "unknown" and make it a question. Never expand a code, abbreviation or cut-off name (for example a site code, an equipment tag or a form number) into a full name unless that name appears in a source or someone said it; use the code as written until then. Before you link two records in front of anyone (for example a note to a visit, a log line to a machine, an attachment to an application), check that their order in time makes sense and that the link is unique; if not, call the link a guess.
- **"Your call" is delegation, not confirmation.** When the user hands a confirmation back to you, write the file anyway (progress doesn't wait) and record `Confirmed with user: no (delegated)` in it.
- **An evasive answer is a finding.** If the person deflects, contradicts the data or says "your call" twice on the same point, stop asking open questions about it. Put your best reading to them as `[Proposed]`, with the one piece of evidence behind it, and ask a yes/no or either/or question. Record their answer word for word, including a refusal.

## Two ways to run it

Pick from context, or ask once if unclear.

- **Live mode:** the user is the person being grilled. Ask the round's questions directly and wait.
- **Relay mode:** the user is interviewing someone else (an owner, a stakeholder, a group, a survey). For each round, output the next 3-4 questions ready to paste, each with one line on why it matters and what answer would change the diagnosis. Then wait for the user to paste the answers back, and continue. Keep the questions neutral and non-leading so the user can put them to anyone.

In both modes, after each answer set, give a 3-5 line read-back: what you now believe, its tag, and what is still unknown.

## Short form (when the whole job has hours, not weeks)

Say "short form". Run Round 0 and one drill-down round (Round 1, going straight to the 4% if the answers allow), then the confidence gate. Keep every operating and evidence rule. Write `01-root-problem.md` with only the surface symptom, the bedrock statement, its confidence and the open questions. Aim for two or three message rounds in total. A short-form file says `Form: short` so later readers know the drill-down was cut.

## Inputs

- The surface problem in the user's words (required).
- Any context: who owns the problem, what material exists, constraints, deadlines. Optional.
- Any material the user can share (tables, logs, documents, notes, reports, metrics). Optional but preferred; compute figures from it with code, never by eyeballing.
- A previous hand-off file, if one exists. Optional.
- Before using a field in a calculation, look at its min, max and spread. A field that is capped, uniform or otherwise implausible is a finding to raise, not an input.

## The method

### Round 0: Surface symptom

Restate the problem in one sentence. Ask what triggered the conversation now, who feels the pain, and how they would know it was fixed. Record the owner's own words verbatim. Make the questions specific to what you have already read (name their processes, documents or the complaint itself), so they could not be asked of anyone else; generic openers waste the round. In both modes, hear the owner's version before showing any figures from the data; start sharing data from Round 1, so it doesn't steer their first answers. If several people own the problem, ask each one once, in their own words, what the problem is and what number tells them. Disagreement between them is a finding.

### Assumption audit (runs in every round)

For each belief that comes up, sort it:
- **Fact:** verifiable, and either verified or checkable from a named source.
- **Convention:** "that's how our industry works", "we've always done it this way", a policy nobody can trace to a reason.
- **Belief:** a hypothesis held without evidence.

Every number a stakeholder states goes into the audit with where it came from, even if it seems off-topic.

Run up to 5 Whys on any convention or belief that sits on the critical path. Stop asking why when the answer is a physical, legal, financial or human reality that would hold anywhere.

### Round 1: The top 20%

Find the 20% of cases, sources, steps, sites, people or recurring issues that drive 80% of the cost, the delay, the risk or the pain (or the value, where there is any). Ask for the distribution, not the anecdote ("Of the last 50 times this went wrong, how many were about X?"). If data exists, ask for it and rank it. Output: the named slice and how big it is, tagged.

### Round 2: The 4%

Apply 80/20 again inside Round 1's slice. Which sub-segment, step or failure inside that 20% carries most of the weight? Output: the narrower slice, tagged.

### Round 3: The under-1%

Drill until the problem is concrete enough to act on soon, within the time the work has: a named process step, a specific handoff, a decision that gets made badly, a field that is wrong, a queue that backs up. Test it with: "If we fixed only this, what would change by the next checkpoint you care about, and how would we see it?" If the answer is vague, run another round. There is no upper limit on rounds; there is a lower limit of three (one drill-down round in short form).

### Confidence gate (mandatory)

Before writing the hand-off:
1. State the bedrock problem in one sentence.
2. Give your confidence as High / Medium / Low, with the 1-3 facts it rests on and the biggest thing that would prove it wrong.
3. Ask the user directly: "Have we hit bedrock, or is there a level below this?" Do not finish until they confirm. If they disagree, run another round.

Confidence can be High only when the problem owner has confirmed the bedrock statement in their own words. Without that, the most it can be is Medium, and the hand-off file says `Confirmed with user: no`.

Stop early only if the user says stop; then write the file with confidence marked Low and the open questions listed.

## Output: `01-root-problem.md`

Write to the folder the user names, or `./discovery/` by default. Keep it to about one page.

```markdown
# 01 Root problem
Project: <as the user names it> | Date: <date> | Mode: live / relay
Interviewed: <role(s), not personal details unless the user wants them>

## Surface symptom
<one sentence, the owner's words in quotes>

## Assumption audit
| Belief | Type (fact / convention / belief) | Evidence and tag | Survived? |
|---|---|---|---|

## Recursive 80/20 drill-down
| Round | Slice | Size / weight | Tag | Key evidence |
|---|---|---|---|---|
| 1 (20%) | | | | |
| 2 (4%) | | | | |
| 3 (<1%) | | | | |

## Bedrock problem statement
<one or two sentences: who, what breaks, where, how often, what it costs>
Confidence: High / Medium / Low, because <...>. Would be wrong if <...>.
Confirmed with user: yes / no (<their words>)

## Open questions
- <unknown> - who could answer it

## Parked ideas (not evaluated)
- <solution ideas that came up; for later skills>
```

## Done when

- At least three drill-down rounds are complete (in short form: Round 0 and one drill-down round, and the file says `Form: short`).
- The bedrock statement names a specific process, segment or decision, and is actionable within the time available.
- Every number in the file is tagged and none is invented.
- The user has confirmed bedrock, or explicitly stopped early.

**Next:** if data is available, run the `data-intake-check` skill in light mode on this file's `[Said]` and `[Inferred]` claims before mapping constraints. It writes `01b-data-reality.md`, which the later discovery steps pick up.

## Evidence and message rules

- **Data shows a pattern; the owner confirms the cause.** Never write "rules out", "confirms" or "proves" about a cause until the person who runs the process has said so. Write "the data is consistent with X; ask <owner> to confirm".
- **Fuzzy matches need their rule beside them.** A count built on fuzzy or name-based matching goes to the problem owner only with its match rule and the exact-match count beside it ("2 on exact match, up to 43 if the fuzzy matches are right"). If you can't give both, don't give the number.
- **Lock each metric's definition.** When you first compute a headline metric, write its definition in one line (numerator, denominator, date range, filters) and reuse that exact definition for the rest of the run and in the hand-off file.
- **Plain words to the people you are helping.** In anything addressed to the problem owner or their people (a message, questions to paste): no column names, file names, backticks or code; at most 3 questions, one ask each; at most 2 rounded numbers per question. Keep everything else in your own working notes.
- **[Said] means they said it.** Use `[Said: <name>]` only for words that person used. A step you propose that they have not agreed is `[Proposed]`, even if it is close to something they said.

## Telemetry

At the end of each use, append one run record to `.skill-runs/runs.jsonl` at the repo or working-folder root (create it if missing; skip with a one-line note if nothing is writable): skill name, run id, start and end time, outcome (`ok`, `blocked`, `handed_off`, `failed` or `aborted`), the confidence gate with its result, number of rounds and whether bedrock was confirmed or delegated, open questions passed to a person, and output paths. Add model, session, tokens and cost only when the runner reports them, marking where they came from; otherwise leave them `null`. Never estimate them. If a dev board with a `skill_runs` collection exists, write the same record there too. Logging never blocks or changes the work.
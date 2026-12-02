# Client discovery suite

Four stand-alone discovery skills for finding a company's real root problem and scoping a high-return AI solution, in order, plus a light data reality check that runs between steps 1 and 2. Each one runs on its own, and each one picks up the earlier hand-off files when they exist.

## Folder structure

```
.claude/skills/
  grill-me-80-20/SKILL.md        # 1. root problem
  data-intake-check/SKILL.md     # 1b. data reality check (light mode); full mode in the build phase
  constraint-mapper/SKILL.md     # 2. bottleneck
  simplify-before-ai/SKILL.md    # 3. bounded AI scope
  bold-bet-brief/SKILL.md        # 4. executive decision

discovery/                        # hand-off files, one folder per engagement
  01-root-problem.md
  01b-data-reality.md
  02-constraint-map.md
  03-ai-scope.md
  04-decision-brief.md
```

Install per repo under `.claude/skills/`, or once for all projects under `~/.claude/skills/`. The output folder defaults to `./discovery/`; name a different one when you start (for example `discovery/<client>/`).

## Shared conventions (all four skills)

- **Advisory only during discovery.** No code, tools or solutions until the skill's gate is passed. Ideas that come up early go to a "Parked ideas" list.
- **3-4 questions per round.** Vague answers get a sharper follow-up. Beliefs are steel-manned before they are challenged.
- **Evidence tags on every claim:** `[Said]` (someone stated it), `[Data]` (a named source shows it), `[Inferred]` (reasoning, with its basis), `[Estimate]` (unmeasured; basis and range). Numbers are computed with code from data, never invented. Unknowns stay "unknown" and become questions.
- **Two modes.** *Live:* the skill questions you directly. *Relay:* you are interviewing someone else (a client, a stakeholder, an AI persona in chat), so the skill hands you the next 3-4 questions to ask and takes the answers back in.
- **Confidence gate.** Each skill states its conclusion, its confidence and what would overturn it, and asks you to confirm before writing its file.

## Running a discovery sprint end to end

| Step | Say | Typical time | Produces |
|---|---|---|---|
| 1 | "Grill me on this: <problem>. Relay mode, I'm interviewing the <role>." | 30-60 min | `01-root-problem.md` |
| 1b | "Run data-intake-check in light mode on <data folder> against discovery/01." | 20-40 min | `01b-data-reality.md` |
| 2 | "Map the constraint for <goal>. Use discovery/01 and 01b." | 30-45 min, plus front-line interviews | `02-constraint-map.md` |
| 3 | "Simplify before AI for <bottleneck process>. Use discovery/01-02." | 30-60 min | `03-ai-scope.md` |
| 4 | "Write the bold bet brief from discovery/." | 20-30 min | `04-decision-brief.md` |

Orchestrator prompt to paste at the start of a sprint:

```text
Run a client discovery sprint for <client / project>. Save hand-offs to discovery/<name>/.
Mode: <live | relay - I am interviewing <role>>.
1. Use grill-me-80-20 until we confirm bedrock. Write 01-root-problem.md.
1b. If any data is available, use data-intake-check in light mode: test the [Said]
   claims in 01 against the data (does it exist, does it join, do the numbers
   back the claims). Code computes every number. Write 01b-data-reality.md.
2. Use constraint-mapper starting from 01 and 01b. Write 02-constraint-map.md.
   Give me the front-line script; I'll bring results back before you finalise.
3. Use simplify-before-ai on the bottleneck from 02. Do not design any AI before
   I agree the simplified workflow. Write 03-ai-scope.md.
4. Use bold-bet-brief on 01-03 (and 01b). Write 04-decision-brief.md.
Stop at each confidence gate and wait for me. Keep [Said]/[Data]/[Inferred]/[Estimate]
tags on every claim; where 01b confirms a [Said] claim, retag it [Data] with the
source, and where 01b contradicts it, show both. Never fill a gap with an invented number.
```

## The data reality check (step 1b)

What people say and what the data shows often differ, and the difference is usually where the real problem is. Step 1b is `data-intake-check` in **light mode**: it doesn't validate the whole dataset. It takes the claims in `01-root-problem.md` and, for each one, checks with code whether the data exists, whether the files join, and whether the numbers back the claim. Each claim comes out as confirmed (retagged `[Data]` with its source), contradicted (both versions shown), or not testable (no data, which becomes an open question). Steps 2 to 4 use `01b-data-reality.md` when it exists and run without it when it doesn't. With no data at all, skip 1b and say so in 02.

## After the decision: the build phase

Discovery ends at `04-decision-brief.md`. The quality skills run once building starts, in this order:

1. `data-intake-check` in **full mode** on the data the build will use (every file, key, join, total and date).
2. Build the tool, with `output-check` as the gate at its exit, so no fact reaches a user without a source.
3. `evidence-harness` to prove where the tool works and where it fails.
4. `adversarial-reviewer` and `security-reviewer` before anything is shared.

## Skipping steps

Any skill can start cold. When a hand-off file is missing, the skill asks the few questions it needs and marks its own output with lower confidence. Common shortcuts:
- Bottleneck already known: start at `simplify-before-ai`.
- Leadership needs a decision today: run `bold-bet-brief` on what exists, and it will list what remains unknown.
- Only need clarity on a messy complaint: run `grill-me-80-20` alone.

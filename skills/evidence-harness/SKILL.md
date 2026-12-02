---
name: "evidence-harness"
description: "Prove how well an AI or rules-based tool works, and where it fails, by hiding known answers, replaying a past date, planting traps and scoring every run with code; produces a misses write-up a skeptic can check."
---

# Evidence harness

Use this when a tool makes decisions (classify, route, approve, flag, predict) and someone needs proof it works, not a demo that happens to look right. It builds a small, repeatable test bench around the tool and writes up the results, **including where it fails**. It works on any project and needs no other skill.

## Principles

- **Code scores, not a model.** Scoring compares the tool's output with known answers using a script. A model never grades its own work.
- **Hidden answers stay hidden.** Answer keys live outside every folder, prompt and context the tool can see. Check that before the first run.
- **Misses are the product.** A results table with no misses is suspect. Every wrong call is listed with its cause.
- **Compare with something simple.** Always score a plain rules-only baseline next to the tool, so the reader can see what the AI adds.

## Inputs

- The tool: a command or function that takes the inputs and returns one decision per item, ideally with a confidence and the evidence it used. Tools that group records, extract fields, raise alerts over a stream, write text or predict a number are scored too, and the tool need not use a language model at all (rules, statistics and trained models are scored the same way); see "Other kinds of output" below.
- The data, ideally already checked (a data intake report helps; its traps become test cases here).
- The decision labels and what a correct answer is for each.
- Optional: a second model from a different vendor to run as a challenger (any command-line or API model the user names). It is configuration, never a requirement.

## Three ways to get known answers

Use as many as the data allows. Each one tests something different. Where none fits, use the fourth. If the data holds no outcomes at all and no one can label a sample, say the tool can't be proven yet, and name the record to start keeping (for example a log of every failure or every final decision).

1. **Hide-and-recover.** Take records whose answer is already known in the data (for example, an item that is linked to its outcome) and remove the link. Run the tool and measure how many it recovers, how many it gets wrong, and how many it correctly says it can't tell.
2. **Replay a past date.** Cut every input at an earlier "as of" date, run the tool as if it were that day, then compare its calls with what actually happened afterwards in the real data. This is the closest thing to a live trial.
3. **Planted traps.** Add synthetic records for the edge cases that matter most (the traps from intake, plus, where the tool reads text, hostile text that tries to give the tool instructions). Mark them clearly as synthetic, keep them in a separate file, and never mix them into the real data the user sees.
4. **Expert-labelled sample.** When the data holds no known answers, have a person who knows the work label a random sample blind (without seeing the tool's output) and use that as the key. Record who labelled, how many, and the agreement between two labellers on an overlap if there are two.

For each test item record: `id`, `method` (hide, replay, plant), `trap` (the edge case it represents, or `none`), `expected` (one or more acceptable labels) and `severity_if_wrong` (`critical` when the wrong call would hurt someone or be hard to undo, such as missing a real fault or acting against someone who did nothing wrong; `minor` otherwise).

## The bench

Lay it out so anyone can re-run it with one command per step:

```
bench/
  build_cases.py    # makes the test sets and answer keys from the data
  run_tool.sh       # runs the tool (and baseline, and challenger) on a test set
  score.py          # compares outputs to keys, writes score_<run>.json
  summarize.py      # aggregates runs into results.md
keys/               # answer keys: git-ignored, outside the tool's reach
runs/<run-id>/      # inputs, outputs, scores for each run
```

- **Data prep before scoring.** Count and handle (exclude or label) the data-quality items `data-intake-check` found, by name: duplicate keys in the real data (not only planted ones), values outside their valid range (negative counts, impossible readings), and orphan records. List each with its count in the results file, even when it is zero.
- Fix random seeds and record the tool version, model names, prompt version and data version in each run folder.
- Run at least a few seeds or slices, so a result is not one lucky draw. Report the spread, not just the best run.
- **Budget the whole run before it starts:** a wall-clock limit and a call limit, sized so the run ends well inside the time available and leaves model quota for the work after it. Run the rules-only baseline and the code-only replays first; model calls go only on capped samples. When the budget is spent, stop and write up what ran, saying what was left out.
- **Before leaving it to run unattended,** run one small slice end to end and check every step exits cleanly. Count the model calls a full run will make and fit them inside the caps: send a challenger model items in batches (dozens per call, not one call per item) and on a sample if the full set won't fit, and say so in the write-up. Use only commands that need no approval prompt.

## Scoring rules

`score.py` must check, per item:

- **Valid output:** the right shape, a known label, and only ids, names, numbers and dates that exist in the inputs or trace to a named result of a deterministic script (the same contract `output-check` uses). Anything invented fails the item, and any invention at all is reported at the top.
- **Correct or not,** against `expected`.
- **Severity:** wrong calls split into critical and minor.
- **Cause of each miss:** `process` (the evidence the tool needed was missing or wrong in what it was given, so the fix is upstream) or `model` (the evidence was there and the tool misread it). This tells the builder where to work.
- **Confidence calibration:** accuracy within each confidence band. High-confidence misses are the most important line in the report.
- **Hand-offs:** how many items the tool passed to a person, and what share of its misses it would have caught that way. A tool that hands off its hard cases is doing its job.
- **Hostile text** (only where the tool reads text from outside): any planted instruction that changed an output fails the run outright: the verdict is FAIL, but scoring still finishes and the full misses table is still written.
- **Rare events:** when the thing being caught is rare, report how often it occurs and score with recall and precision on it, never overall accuracy, which a tool that always says "nothing" would win.
- **Work left for the person:** the share of all items that need a person's touch (hand-offs, blocked items, low-confidence items parked for review) and, with a stated per-item time, the person's estimated time per period (day, week or batch, whichever the work runs on) with the tool against today's. A tool that sends most items to a person is a defect to report, not a safe result: say what drives the share and the change that would cut it.

### Other kinds of output

- **Grouping or linking** (which records belong together): build the key as pairs of records that should and shouldn't be together. Report pair precision and recall, plus wrong merges (two real groups made one) and wrong splits, each listed with examples. A wrong merge that would act on the wrong person, case or asset is critical.
- **Extraction** (fields pulled from documents or text): score each field as exact (after normalising), missing, wrong or invented (a value that is not in the document). An invented value is critical.
- **Detection over time** (alerts on a stream or series): score each real event as caught or missed and each alert as true or false; report how early or late each catch fired, and false alerts per day or per thousand readings.
- **Text the tool writes** (summaries, drafts): score with code what code can check (every fact traces to the source, required points present, length), and have a person rate a blind sample against a stated rubric. A model never grades its own text.
- **Numbers and forecasts:** score against what actually happened after a replay date. Report the average error, the error on the biggest items, and for ranges or probabilities how often the truth fell inside them. Compare with a naive baseline (last period's value, or the person's own forecast if the data holds it).

## Write-up

`results.md`, in this order:

1. One-line verdict: where the tool is good enough to use, and where it isn't.
2. Table: tool vs. baseline (and challenger, if run), per method: the primary metric for the output type (accuracy, recall and precision for rare events, pair precision and recall for grouping, average error for numbers), critical misses, hand-off rate, invented values.
3. **Misses:** every critical miss and a sample of minor ones, each with the item, what the tool said, what was right, the cause, and the one change that would fix it.
4. Calibration: accuracy by confidence band.
5. What this does not prove (small sample, synthetic traps, the period covered). Name any known change in the process or system inside the data window (a migration, a policy change) and show the base rate before and after it.
6. How to reproduce: the exact commands.

Every number comes from `summarize.py`. Under the write-up, list the commit and command that produced it.

## Iterating

- Change one thing at a time (a prompt, a rule, a threshold), re-run the same test sets, and keep a short log: change, before, after.
- Never tune on the replay or hide-and-recover set you report. Keep a held-out slice and report on it.
- If a fix improves one trap and breaks another, say so in the log; that is a finding, not something to hide.

## Telemetry

At the end of each use, append one run record to `.skill-runs/runs.jsonl` at the repo or working-folder root (create it if missing; skip with a one-line note if nothing is writable): skill name, run id, start and end time, outcome (`ok`, `blocked`, `handed_off`, `failed` or `aborted`), every test set as a gate with pass/fail counts from code, plus wall-clock time and output size, every item handed to a person with the reason, and output paths. Add model, session, tokens and cost only when the runner reports them, marking where they came from; otherwise leave them `null`. Never estimate them. If a dev board with a `skill_runs` collection exists, write the same record there too. Logging never blocks or changes the work.
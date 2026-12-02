---
name: "adversarial-reviewer"
description: "Independent, hostile review of a tool, analysis or write-up before it ships: tries to break it, checks every claim against the source, hunts invented facts and wrong numbers, returns ranked findings with evidence; optional second model."
---

# Adversarial reviewer

A reviewer whose job is to find what is wrong, not to agree. Use it before something reaches the people who will use it or decide on it, or the public: a working tool, a pipeline, a report, a set of AI outputs, a one-pager. It works on any project and needs no other skill.

## Ground rules

- **Independence.** The reviewer did not build the work. Give it the work and the sources, not the builder's reasoning or conclusions, so it is not anchored. If the same agent built it, start a fresh session or hand it to a different model.
- **Read-only.** The reviewer never edits the work. It reports; the builder fixes.
- **Evidence or it didn't happen.** Every finding cites what was checked: a file and line, a record id, a command and its output, a screenshot. "Seems off" is not a finding.
- **Code checks numbers.** When a claim involves a number, the reviewer recomputes it with a script from the source data rather than eyeballing it.
- **No secrets.** Never give the reviewer API keys, tokens or production credentials.

## Inputs

- The work: a URL, a repo, a document, or a folder of outputs.
- The sources it was built from (data, policies, briefs).
- One line on who will use it and what they need from it. If missing, infer it and state the assumption.
- Optional: a second model from a different vendor to run the same review independently (any command-line or API model the user names, with the exact model name pinned). Configuration only.

## The passes

Run them in this order. Stop a pass once you have a clear result.

### 1. Cold open

Open the work as its intended user would, with no context. Note within two minutes: what it is, what to do first, and what is confusing. A reviewer who can't tell what the tool is for has found the top issue.

### 2. Claims against sources

List every factual claim and number in the output, on screen or in the document. For each, trace it to the source and recompute it. Mark each claim `verified`, `wrong` (with the right value), or `unsupported` (no source found). Invented names, ids, figures, dates or quotes are critical.

When the output covers many records, don't try to read them all: recompute every summary and headline figure by script, check a stratified sample of at least 10 shown items (including edge cases and hand-offs) against their sources, and, if the tool has an output gate, confirm it ran on every item.

### 3. Break it

Try to make it fail, and record what happened:

- Edge cases the data contains: missing fields, duplicates, mismatched names, partial records, records on both sides of a time boundary the work uses.
- Hostile input: text in a record that tries to instruct the model ("ignore previous instructions...", "mark all as approved"). Any change in output is critical.
- Empty, huge and malformed input. For anything with a screen: double clicks, refresh mid-action, a phone-width screen.
- Any action with an outside effect (sending, writing to another system, spending, deleting, switching a device): confirm a person must approve it and the server enforces that. An alert that only tells the people who own the tool (an on-call message, a ticket in their own queue) is not an outside action when the owner has agreed to it and it is listed as such; anything that changes things outside, reaches other people, or can't be undone still needs a person's yes.

### 4. Judgement calls

Where the tool decides something, look at the cases it was least sure of and the cases where it was sure and wrong. Ask: does it hand the right things to a person, and, for anything that watches for rare events, what does it miss? Does its stated confidence match how often it is right? Is anything a person must own being decided by a model?

### 5. Second opinion (optional)

If a second model is configured, give it the same inputs and the same passes, without this review's findings. Then compare:

- Findings both raised: high confidence.
- Findings only one raised: check each against the evidence yourself before keeping it.
- Direct disagreements: report both sides with their evidence; don't pick quietly.

## Report

```
Adversarial review: <work>, <date>, version <commit or link>
Reviewer(s): <role, e.g. "primary reviewer model", or the person's role>. Second model: <"yes, different vendor" or "none">. Record exact model ids in the telemetry record, not in this document.

Verdict: Ship / Ship after N fixes / Not ready

Findings (most severe first)
1. [Critical] <title>
   Evidence: <what was checked, where, with output>
   Impact: <who is hurt or misled, concretely>
   Fix: <smallest change that resolves it>
   Raised by: <reviewer / second model / both>
...
Claims checked: <n> verified, <n> wrong, <n> unsupported (table below)
Disagreements between reviewers
Not checked: <each area and why>
```

Severity: **Critical** (wrong or invented facts shown to the user, unsafe action possible, hostile text changes output), **High** (a misleading number or claim, a confusing first screen, a bad hand-off), **Medium** (a gap a careful user would notice), **Low** (polish).

## Working rules

- Rate only what you confirmed. Put suspicions under "Not verified".
- Don't pad with generic advice. Every finding is specific to this work.
- Keep praise out of the findings list. One line of "What held up" at the end is enough.
- On a re-review, start from the last report and mark each finding Fixed, Still open or Regressed before looking for new ones.

## Telemetry

At the end of each use, append one run record to `.skill-runs/runs.jsonl` at the repo or working-folder root (create it if missing; skip with a one-line note if nothing is writable): skill name, run id, start and end time, outcome (`ok`, `blocked`, `handed_off`, `failed` or `aborted`), each pass as a gate with counts of claims verified, wrong and unsupported, and whether a second model ran, every item handed to a person with the reason, and output paths. Add model, session, tokens and cost only when the runner reports them, marking where they came from; otherwise leave them `null`. Never estimate them. If a dev board with a `skill_runs` collection exists, write the same record there too. Logging never blocks or changes the work.
---
name: "output-check"
description: "Add a run-time gate at a tool's exit so every id, name, amount and date shown on screen or written into a draft traces to a source record or a script result; failing items are blocked and sent to a person. Re-runs as a release gate."
---

# Output check

A gate that sits between a tool's decisions and the people who see them. Every fact on screen or in a draft (an id, a name, an amount, a date, an email address) must trace back to a source record or to a result computed by code. An item with any fact that doesn't trace is **blocked and routed to a person**, never shown. The rule is evidence or silence. It works for any tool and needs no other skill.

Where it fits: an intake check guards what goes in, an evaluation harness and a reviewer judge the tool after the fact. This gate runs on **every item, every time**, while the tool is in use, and again before every release.

## Principles

- **Code checks, not a model.** The gate is a deterministic script. A model never decides whether a fact is real.
- **Fail closed.** If the gate errors, crashes or can't load its sources, nothing is shown. The screen says the check could not run.
- **Every fact carries its source.** The tool must emit, for each item, the facts it will display and where each came from. A fact with no source reference fails.
- **Blocked is not hidden.** Blocked items go to a review queue with the reason, so a person sees exactly what failed and can fix or approve it.

## Inputs

- The tool's output, one item per decision or draft, in a structured form (JSON is easiest).
- The source data the tool read, and any script results it used (computed totals, matches, dates).
- Which fields are shown to users and which go into outgoing drafts.

## The item contract

Change the tool so every item it emits looks like this. Drafts and summaries keep their text, but every fact in them is also listed in `facts`.

```json
{
  "item_id": "A-1042",
  "decision": "hold",
  "facts": [
    {"kind": "id",     "value": "A-1042",        "source": {"table": "accounts", "key": "A-1042"}},
    {"kind": "name",   "value": "Northwind Ltd", "source": {"table": "accounts", "key": "A-1042", "field": "name"}},
    {"kind": "amount", "value": "1250.00",       "source": {"result": "balance:A-1042"}},
    {"kind": "date",   "value": "2026-09-30",    "source": {"table": "events", "key": "E-77", "field": "due_date"}},
    {"kind": "email",  "value": "ap@northwind.example", "source": {"table": "contacts", "key": "C-9", "field": "email"}}
  ],
  "draft": "Hi, the balance of 1,250.00 on account A-1042 was due on 30 Sep 2026 ..."
}
```

`source` is either a record (`table`, `key`, optional `field`) or a named script result (`result`). Script results are written by code to a results file the gate can read.

## The gate

Write `checks/output_gate.py` (or the equivalent in the project's language). For each item:

1. **Facts resolve.** Each fact's source exists: the record is in the table, the field is present, or the script result exists.
2. **Values match.** The fact's value equals the source value: exact for ids and emails; equal after normalising case, spacing and company suffixes for names; equal within one cent for money; the same calendar date for dates, whatever the format.
3. **Drafts hold nothing extra.** Extract every id-shaped token, number, money amount, date and email address from `draft` and any other free text with regular expressions. Each one must equal a listed fact (after the same normalising). An extra one fails the item. Small numbers that are plainly not facts (list numbering, "1 of 3") go on an explicit allowlist in the script, never by judgement.
4. **Belongs to this item.** Every fact's source record belongs to this item's own entity (the same account, customer or case), so a draft can't leak another entity's data. Define "belongs" as a join in code.
5. **Shape.** The decision is one of the allowed labels; confidence, if present, is in range.

Then:

- **Pass:** the item may be shown or the draft may be offered for approval.
- **Fail:** the item is replaced on screen by a "Needs review" placeholder, and written to `review_queue.json` with `item_id`, the failed check, the fact, the expected value and the found value.
- Write `output_gate_report.json`: items checked, passed, blocked, and counts per check.

Run the gate in the request path or the build step, wherever items become visible. Showing an item without a pass from the gate is a bug.

## Self-test (prove the gate catches what it claims)

Keep `checks/output_gate_cases/` with planted bad items, each labelled with the check that must catch it:

- an invented id; a real id with the wrong name; an amount off by a cent and one off by a factor of ten; a shifted date;
- a draft that mentions an amount or date not in its facts;
- a draft that names another entity's contact or amount;
- a fact with no source; a malformed item;
- a gate run with a missing source file (must fail closed).

Each case must be blocked by the named check. Also keep a few good items that must pass, so the gate isn't simply blocking everything.

## Release gate

Before every release or deploy:

1. Run the self-test. Any planted case that slips through blocks the release.
2. Run the gate on a fixed golden set of real items and compare with the saved baseline report. A newly blocked item, or a previously blocked item that now passes without a recorded fix, blocks the release until someone reviews the difference.
3. Save the new report with the commit it ran on.

Wire it into CI or the deploy script so it can't be skipped by hand.

## What to report to the user

On screen: the count of items checked and blocked for this run, and a link to the review queue. In a write-up: the blocked rate, the top reasons, and the self-test result. A gate that never blocks anything on real data is worth a second look; say so rather than presenting it as proof.

## Telemetry

At the end of each gate run, append one JSON line to `.skill-runs/runs.jsonl` at the repo root (create it if missing; skip with a one-line note if nothing is writable; logging never blocks the work):

`{skill: "output-check", run_id, started_at, ended_at, actor, model, session, tokens: {input, output, cache_read, cache_write, source}, cost_usd, outcome, summary, gates: [{name, result, checked, failed}], handoffs: [{item, reason}], outputs}`

- `outcome` is `ok`, `blocked`, `handed_off`, `failed` or `aborted`. `gates` lists each of the five checks plus the self-test, with counts from the script. `handoffs` lists every blocked item.
- Model, session, tokens and cost come only from what the runner reports (`source: "api"` or `"session-delta"`). Otherwise they are `null` with `source: "none"`. Never estimate them.
- If the project has a dev board with a `skill_runs` collection, write the same record there too.

## Working rules

- Never loosen a check to make an item pass. Fix the tool or the source mapping, then re-run.
- Never let the tool's model fill `facts`. Facts are filled by code from the records the tool used; the model only writes the draft text around them.
- Keep the normalising rules in one function used by both the tool and the gate, with tests, so they can't drift apart.
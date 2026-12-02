---
name: "output-check"
description: "Add a run-time gate at a tool's exit so every id, name, number, date and quote it shows or writes (on a screen, in a draft, report or alert) traces to a source record, a document or a script result; failing items are blocked and sent to a person. Re-runs as a release gate."
---

# Output check

A gate that sits between a tool's decisions and the people who see them. Every fact the tool puts in front of people, on a screen or in a draft, report, alert or file (an id, a name, a number with its unit, a date or time, a contact detail, a quote from a document), must trace back to a source record, a place in a source document, or a result computed by code. An item with any fact that doesn't trace is **blocked and routed to a person**, never shown. The rule is evidence or silence. It works for any tool and needs no other skill.

Where it fits: an intake check guards what goes in, an evaluation harness and a reviewer judge the tool after the fact. This gate runs on **every item, every time**, while the tool is in use, and again before every release.

## Principles

- **Code checks, not a model.** The gate is a deterministic script. A model never decides whether a fact is real.
- **Fail closed.** If the gate errors, crashes or can't load its sources, nothing is shown. The screen says the check could not run. For an urgent alert, closed never means silent: the people who own it still get "an alert for <id> could not be checked", with the raw readings, so a failed check can't hide a real event.
- **Every fact carries its source.** The tool must emit, for each item, the facts it will display and where each came from. A fact with no source reference fails.
- **Blocked is not hidden.** Blocked items go to a review queue with the reason, so a person sees exactly what failed and can fix or approve it.

## Inputs

- The tool's output, one item per decision or draft, in a structured form (JSON is easiest).
- The source data the tool read, and any script results it used (computed totals, matches, dates).
- Which fields are shown to people and which go into outgoing text (drafts, reports, alerts).

## The item contract

Change the tool so every item it emits looks like this. Drafts and summaries keep their text, but every fact in them is also listed in `facts`.

Example (a maintenance alert built from sensor readings and shift notes; the shape is the same for any domain):

```json
{
  "item_id": "PUMP-07-2026-11-03",
  "decision": "inspect",
  "facts": [
    {"kind": "id",     "value": "PUMP-07",          "source": {"table": "assets", "key": "PUMP-07"}},
    {"kind": "name",   "value": "Line 2 feed pump", "source": {"table": "assets", "key": "PUMP-07", "field": "name"}},
    {"kind": "number", "value": "8.4", "unit": "mm/s", "source": {"result": "vibration_peak:PUMP-07:2026-11-03"}},
    {"kind": "time",   "value": "2026-11-03T02:14", "source": {"table": "readings", "key": "R-55120", "field": "ts"}},
    {"kind": "quote",  "value": "bearing noise on start-up", "source": {"doc": "shift-notes/2026-11-02.pdf", "page": 3}}
  ],
  "draft": "PUMP-07 (Line 2 feed pump) peaked at 8.4 mm/s at 02:14 on 3 Nov 2026. The shift note from the night before mentions \"bearing noise on start-up\"."
}
```

`source` is a record (`table`, `key`, optional `field`), a place in a document (`doc`, `page`, optional `span`), or a named script result (`result`). Script results are written by code to a results file the gate can read.

**Made-up data, when it is allowed.** Sometimes the tool needs data nobody has yet, and the brief or the owner allows making it (a simulated form, a sample log). It lives in its own clearly named source (for example `data/made_up/`, with a README saying why it exists and how it was made), never mixed into real tables. A fact from it carries `"made_up": true` in its source. The gate treats it like any other source for checks 1 to 4, and adds one more: an item showing a made-up fact must show a visible "made-up data" label wherever that fact appears. A made-up fact without the flag, or shown without the label, fails the item.

An item may cover more than one entity (a group of linked records, a forecast across sites). It then declares its scope: `"scope": {"entity_ids": [...], "by": "<the script result that formed the group>"}`. A scope is itself a fact: the script that formed the group must be listed in the results file and checked like any other result.

**A script result is only as good as the script.** Comparing a displayed figure with the results file proves the screen matches the script, not that the script is right. So every result kind (totals, rates, counts, matches, groups) also gets at least one reconciliation assertion against the raw data, written once in `checks/reconcile.py` and run before the gate: the per-entity figures add up to the same total computed straight from the raw rows (within the unit's precision); a join did not multiply rows (row count before and after, or unique keys on the one side); every grouped id exists in the raw data and sits in one group only, unless the item's spec says groups may overlap (then each membership is listed once, and the count of unique ids across groups matches the raw data). If a reconciliation fails, every item that uses that result kind is blocked.

## The gate

Write `checks/output_gate.py` (or the equivalent in the project's language). For each item:

1. **Facts resolve.** Each fact's source exists: the record is in the table, the field is present, or the script result exists.
2. **Values match.** The fact's value equals the source value: exact for ids and contact details; equal after normalising case, spacing and common name prefixes and suffixes for names; for numbers, the same unit and equal within the unit's stated precision (for example an instrument's resolution, or the smallest unit the source records); the same calendar date or time for dates, whatever the format; for quotes, the exact words appear at the cited place in the document.
3. **Drafts hold nothing extra.** First remove the fixed text of the template the draft was built from (approved wording such as a standard heading, a legal notice or a sign-off is checked once when the template is approved, not on every item). Then extract every id-shaped token, number (with its unit), date, time, contact detail and quoted phrase from what remains of `draft` and any other free text with regular expressions. Each one must equal a listed fact (after the same normalising). An extra one fails the item. Small numbers that are plainly not facts (list numbering, "1 of 3") go on an explicit allowlist in the script, never by judgement.
   **Names and claims too.** Every person or organisation name from the sources that appears in the free text must be a listed fact of this item. Any other capitalised word or run of capitalised words, wherever it sits, must be on the script's allowlist (a list of ordinary words, which covers sentence-initial words such as "The" or "Please"; acronyms; the tool's own labels; month and day names) or be found in this item's sources; otherwise it fails the item. Check single words as well as multi-word names, and check the first word of a sentence too, so an invented person ("Sam from the night shift confirmed it") can't slip through. A word that reports someone's action or statement ("confirmed", "agreed", "reported", "said", "approved") in a statement of fact must point to a listed fact whose source records that action (a `quote`, or a record of the action itself, such as a status change); otherwise the item fails. Requests, questions and negations ("please confirm", "can you confirm?", "unconfirmed") are not claims. Test the rule on the self-test cases in both directions: ordinary sentences pass, invented names and unbacked claims fail.
4. **Belongs to this item.** Every fact's source record belongs to this item's scope: its own entity (the same record, case, site or asset), or, for an item that covers several, the entities its declared `scope` lists. A draft can't leak data from outside its scope. Define "belongs" as a join in code.
5. **Shape.** The decision is one of the allowed labels; confidence, if present, is in range.

Then:

- **Pass:** the item may be shown or the draft may be offered for approval.
- **Fail:** the item is replaced by a "Needs review" placeholder (for an urgent alert, by the "could not be checked" alert described under Fail closed), and written to `review_queue.json` with `item_id`, the failed check, the fact, the expected value and the found value.
- Write `output_gate_report.json`: items checked, passed, blocked, and counts per check.

Run the gate in the request path or the build step, wherever items become visible (a screen, a sent report or alert, a file handed on). Showing an item without a pass from the gate is a bug.

## Self-test (prove the gate catches what it claims)

Keep `checks/output_gate_cases/` with planted bad items, each labelled with the check that must catch it:

- an invented id; a real id with the wrong name; a number off by one step of its precision, one off by a factor of ten, and one in the wrong unit; a shifted date;
- a draft that mentions a number or date not in its facts, and a quote that is not at its cited place;
- a draft that names another entity's contact or figure;
- a fact with no source; a malformed item;
- a made-up fact shown without its label, and one whose source is a made-up table but which lacks the flag;
- a draft that names a person who is in no source record, and one that says someone "confirmed" something with no record of it;
- a script result that was double-counted by a join (the reconciliation must catch it, and every item using it must be blocked);
- a gate run with a missing source file (must fail closed).

Each case must be blocked by the named check. Also keep a few good items that must pass, so the gate isn't simply blocking everything.

## Release gate

Before every release or deploy, start from a clean state: clear any saved state, caches and earlier result files, regenerate the script results and `metrics.json` from the raw data, then check that the figures the running tool shows match `metrics.json`. A gate that passes on stale results proves nothing.

1. Run the self-test. Any planted case that slips through blocks the release.
2. Run the gate on a fixed golden set of real items and compare with the saved baseline report. A newly blocked item, or a previously blocked item that now passes without a recorded fix, blocks the release until someone reviews the difference.
3. Save the new report with the commit it ran on.

Wire it into CI or the deploy script so it can't be skipped by hand.

## What to report to the user

On screen: the count of items checked and blocked for this run, and a link to the review queue. In a write-up: the blocked rate, the top reasons, and the self-test result. A gate that never blocks anything on real data is worth a second look; say so rather than presenting it as proof. A gate that blocks a large share is a defect too: the person ends up re-doing the work by hand. Report the blocked share and its top cause, and fix the cause (usually the tool's fact listing or the template), never by loosening a check.

**Numbers outside the tool.** Write-ups, slides, video scripts and one-pagers quote the same figures. Keep one `metrics.json`, written by code, that the tool, the gate and every write-up read from. Before anything is handed over, scan each document's numbers against it the same way as step 3; a figure that isn't in it, or doesn't match, is fixed before release. When made-up data is in use, every figure it touches is stored twice in `metrics.json`, real-only and with made-up data; headline figures use the real-only one, and a blended figure is never presented as real.

## Telemetry

At the end of each gate run, append one JSON line to `.skill-runs/runs.jsonl` at the repo root (create it if missing; skip with a one-line note if nothing is writable; logging never blocks the work):

`{skill: "output-check", run_id, started_at, ended_at, actor, model, session, tokens: {input, output, cache_read, cache_write, source}, cost_usd, outcome, summary, gates: [{name, result, checked, failed}], handoffs: [{item, reason}], outputs}`

- `outcome` is `ok`, `blocked`, `handed_off`, `failed` or `aborted`. `gates` lists each of the five checks plus the self-test, with counts from the script. `handoffs` lists every blocked item.
- Model, session, tokens and cost come only from what the runner reports (`source: "api"` or `"session-delta"`). Otherwise they are `null` with `source: "none"`. Never estimate them.
- If the project has a dev board with a `skill_runs` collection, write the same record there too.

## Working rules

- Never loosen a check to make an item pass. Fix the tool or the source mapping, then re-run.
- Never let the tool's model fill `facts` unchecked. Facts are filled by code from the records the tool used; the model only writes the text around them. Where the only source is a document or free text, a model may extract a fact, but it must cite the exact place (document, page, quoted words), and code checks that the quoted words are there before the fact counts.
- Keep the normalising rules in one function used by both the tool and the gate, with tests, so they can't drift apart.
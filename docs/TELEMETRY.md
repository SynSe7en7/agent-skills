# Skill telemetry convention

One light rule every skill follows on its own. No skill depends on another to log, and logging never blocks the work.

## The rule

At the end of every use of a skill, append **one JSON line** to `.skill-runs/runs.jsonl` at the root of the repo or working folder (create the folder if it is missing, and git-ignore it unless the user wants the log kept). If there is no writable folder, skip logging and say so in one line. Never let a logging failure stop or change the work.

## The record

```json
{"skill": "output-check", "skill_version": "2026-12-02", "run_id": "output-check-2026-12-02T16:30:00Z",
 "started_at": "2026-12-02T16:30:00Z", "ended_at": "2026-12-02T16:34:12Z",
 "actor": "agent", "model": "<exact model id or null>", "session": "<session id or null>",
 "tokens": {"input": null, "output": null, "cache_read": null, "cache_write": null, "source": "none"},
 "cost_usd": null, "cost_basis": null,
 "outcome": "ok", "summary": "212 items checked, 4 blocked",
 "gates": [{"name": "ids-exist", "result": "pass", "checked": 212, "failed": 0}],
 "handoffs": [{"item": "<id>", "reason": "<one line>"}],
 "outputs": ["checks/output_gate_report.json"]}
```

| Field | Rule |
| --- | --- |
| `outcome` | `ok`, `blocked` (a gate stopped something, which is a success for the gate), `handed_off` (work went to a person), `failed` (the skill could not finish) or `aborted` (stopped by a person or a stop control) |
| `gates` | Every pass/fail check the skill ran, with counts from code. Empty list if the skill has none. |
| `handoffs` | Every item passed to a person, with the reason. This is the human/AI collaboration record. |
| `summary` | One line. Any number in it comes from the run's own output. |

## What can be measured for real, and what can't

- **Real every time:** skill name, start and end time, outcome, gate counts, handoffs, output paths. These come from the run itself.
- **Real only when the runner exposes it:** model id, session id, tokens and cost. Most runners report usage per session, not per skill. Where the session's usage can be read (for example a `get_session`-style tool), read it at start and end and record the difference with `"source": "session-delta"`; that difference includes anything else the session did in that window, so say so. Where a model is called through an API or CLI that returns usage, record those numbers with `"source": "api"`.
- **Actual or estimated cost.** Every non-null `cost_usd` carries `cost_basis`: `"actual"` only when it is what was really billed (pay-as-you-go API usage or an invoice), `"estimated"` when it is a list-price figure for usage on a subscription plan, which is what most session usage records show there. Anything that shows costs keeps the label next to the number, and a total that mixes the two says so.
- **Never:** invent, round or fill a token count or cost. A runner-reported list-price figure is allowed when labelled `"estimated"`; a figure you worked out yourself is not. Unknown is `null` with `"source": "none"` and `cost_basis: null`.

## With a dev board

If the project has a dev board (its URL is in the repo's agent instructions file or project memory) and the board has a `skill_runs` collection, also write the same record as one doc there (doc id = `run_id`), in the same batch as the agent's after-work board update. Its Telemetry tab can then list skill runs next to session usage. Without a board, the JSONL file is the whole record and costs nothing extra.

## Block to paste into each skill

> **Telemetry.** At the end of each use, append one run record to `.skill-runs/runs.jsonl` following the skill telemetry convention: skill name, start and end time, outcome, every gate with pass/fail counts from code, every item handed to a person with the reason, and output paths. Add model, session, tokens and cost only when the runner reports them, marking where they came from; otherwise leave them `null`. Never estimate them. If a dev board with a `skill_runs` collection exists, write the same record there too. Logging never blocks or changes the work.

---
name: "dev-board-architecture"
description: "Add an Architecture tab to an existing dev board, a drag-and-drop map of the agent systems a project builds, with node IDs, animated data-flow arrows, reported status and per-node directions. Use to map, monitor or direct those systems."
---

# Dev board: Architecture view (add-on)

An optional add-on for boards made with the `dev-board` skill. **Requires** a board made with that skill (it plugs into the board's page and database); it has no other dependency and works for any project. It adds an **Architecture** tab: a whiteboard-style canvas, in the spirit of a lightweight n8n or Make, that shows each system the project builds as nodes and arrows.

- **Nodes** are the steps: data in, AI agents, code steps, checks, human approvals, outputs and stores. Each has a fixed ID like `ING-03` that never changes and is never reused.
- **Arrows** show which way data moves, with a mid-line arrowhead, an end arrowhead and a label for what passes along. Links that run back up the line (corrections, retries) are dashed and routed under the cards.
- **Flow animation** is quiet on purpose. Each link carries one small dot that glides from sender to receiver at an even, unhurried pace, fades in and out at the ends, and rests briefly before the next pass. Links start at different points in their cycle, so the map never pulses in step. The dot is solid on data links, purple on control links, and hollow and slower on feedback links. A link whose sender last reported a failure shows no dot, so a stalled step stands out. The **Flow** button turns the dots off and remembers the choice, and they never show when the viewer's device asks for reduced motion. Keep it this calm when changing the module: one dot per link, no dashes marching along every line, no glow or pulsing cards.
- **Status** on each node is the last report an agent or a run wrote, with its time and author. A run picker replays any reported run.
- **Directions** on each node are the user's instructions to the agent. The agent reads them at the next board check, acts, and answers on the node.
- **List** mode shows the same system as ordered rows, for phones and screen readers.

The user drags cards, pans, zooms, links nodes by dragging from a card's right-edge dot to another card, adds and removes nodes, and edits labels. Everything saves to the board's own database, so it lasts across republishes and shows for everyone at once.

This skill never changes the `dev-board` skill. It splices one self-contained module into a board's page.

## What is live and what works by convention

Say this plainly to the user whenever the view is set up. Never present a convention as live.

| Feature | How it works | Live? |
| --- | --- | --- |
| Map, drags, links, labels, directions | Saved to the board's database and pushed to every open view | Live |
| Status and run results | Shown the moment an agent writes them, but only as fresh as the last write. Each shows its time and author, and goes amber after `stale_hours`. | Live display of reported data, never a running feed |
| Agent acting on a direction | The agent reads open directions at its next board check (the dev-board working rule) | Convention |
| "Send now" on a direction | The page sends the direction as a page comment to the agent session that published the board or watches it, which wakes that session. If comments can't send, it falls back to messaging a named session through the remote-sessions connector. | Works once set up. Needs the `comments` capability, a viewer who can edit the board, and a one-time Allow when the page first asks to message the session. If no session is watching, or the viewer declines, the direction stays saved for the next check, and the page says so. The connector fallback did not load inside board pages in testing, so treat it as unverified. |
| "Run now" on a system | The page starts a named scheduled task through the same connector | Optional, same conditions |
| Updating an agent | A direction becomes a code or prompt change in the repo, usually a PR. The node's history and `version` record it. | Convention. The board never edits running agents directly. |
| Settings changed on the board | Saved as a pending change. It changes nothing until an agent applies it to the workflow file. | Pending, then Applied, then Live only once a run reports that config version and nothing later superseded it (see Settings) |
| "Send to agent to apply now" | Sends the pending changes the same way as Send now: a page comment first, the connector as fallback | Same conditions as Send now |

## Adding the view to a board

1. **Find the board.** Get its URL from the user, the repo's agent instructions file (for example AGENTS.md, or whichever file the project's agents read), or project memory. Read it with the Artifact tool (`action: "read"`). Note the capabilities the read reports as stored.
2. **Get the module.** Use the module template the user or the project names (an artifact URL, or `tools/dev-board/arch-module.html` in a repo). If none is named, read the default module template https://claude.ai/artifact/B6KWcewEWd6DFQiZfQyoV3 with the Artifact tool. If it can't be read (for example, it belongs to another account), ask the user for a copy; never rebuild the module from memory. Take everything from `<!-- arch-viewer:start` through `<!-- arch-viewer:end -->`, both markers included. A copy may also be kept in the repo at `tools/dev-board/arch-module.html`.
3. **Splice.** In the board's page source (`tools/dev-board/index.html` in a repo, or the saved read), replace any existing block between the two markers. If there is none, append the block after the page's last `</script>`. Change nothing else in the page.
4. **Republish to the same URL.** Pass `capabilities` as the full set the board already had (for example `db`, `user` with `scopes: ["profile"]`, plus `assets` if present), and add `comments: {}`, which Send now needs. A non-empty `capabilities` replaces the stored set, so restate every existing entry. Add `mcp` only if the user wants Run now or the connector fallback for Send now: `{"mcp": {"servers": [{"server": <the module's LIVE_SERVER value>, "tools": ["send_message", "fire_trigger"]}]}}`, listing only the tools that will be used.
   The session that publishes the board, or one that watches it, is the one Send now wakes. Tell the user which session that is, and that the first Send asks them once to allow the page to message it.
5. **Seed** in one ArtifactData `batch`: `meta/architecture`, then one doc per node and per link (shapes below). Fill them from the repo and the conversation. Map what exists and what is planned, and mark planned nodes in `does`.
6. **Verify once.** List `nodes` and `edges` with ArtifactData and check the counts match the seed. Then tell the user what is live and what works by convention, using the table above.
7. **Write the rule down.** Add the architecture working rule (below) next to the dev-board rule in the repo's agent instructions file. In a repo, commit the page source and open a PR.

The board's tab system matters. A board whose `window.boardView` has `register(name, label)` gets the tab through it. On an older board, the module adds its own tab beside the others and handles `#architecture` in the address itself. Either way, the tab stays hidden until `meta/architecture.enabled` is true.

## Data

Avoid these names for anything else: view `architecture`; collections `nodes`, `edges`, `runs`, `changes`; meta doc `architecture`.

**`meta/architecture`**

| Field | Holds |
| --- | --- |
| `enabled` | `true` shows the tab |
| `systems` | `[{id, name, prefix}]` in display order. `prefix` is 2 to 4 capitals for node IDs, like `ING` for an ingest system. |
| `last_n` | `{systemId: n}`, the highest ID number used per system. The page raises it when the user adds a node. Raise it too when you add one. |
| `stale_hours` | Hours before a report shows as old. Default 24. |
| `live` | Optional: `{session_id, session_label, trigger_id, trigger_label}` for Send now and Run now |
| `config` | `{<system id>: {version, hash, file, synced_at}}`, the workflow file each system was last mirrored from (see Settings) |
| `board_url` | The board's own URL, included in sent directions |

**Collection `nodes`.** The doc id is the code in lowercase (`ing-03`).

| Field | Holds |
| --- | --- |
| `code`, `system` | `ING-03`, and the system id |
| `kind` | `source`, `agent`, `code`, `check`, `human`, `output` or `store` |
| `title`, `does` | A short name, and one or two lines on what it does |
| `x`, `y` | Canvas position. Leave them out and the page lays the system out in columns from the links. **Tidy** rewrites them. |
| `where` | The code path that implements it |
| `spec` | `{model, prompt, config, rules}`: the model, prompt file, config file and key rules, as paths or one line each |
| `handoff` | When it hands to a person, such as "confidence under 0.85" |
| `status` | `{state, note, in, out, ms, at, by, run}` or `null`. `state` is `ok`, `warn`, `fail`, `running`, `blocked` or `idle`. |
| `directions` | `[{id, at, uid, text, state, answer, answered_at}]`. `state` is `open`, `ack` (picked up), `done` or `declined`. |
| `agent_session`, `agent_label` | Optional per-node override of `meta.live.session_id` |
| `tickets` | Ids of linked tickets |
| `version`, `history`, `updated` | As on tickets. History lines use `who: "dev"` with a `by` name. |

**Collection `edges`.** The doc id is `e-<from code>-<to code>` in lowercase.

| Field | Holds |
| --- | --- |
| `from`, `to` | Node doc ids. The arrow points from `from` to `to`. |
| `label` | What passes along it, like "parsed records" |
| `kind` | `data`, `control` (a go or stop signal) or `feedback` (runs back up the line) |
| `note`, `last` | A note, and `{count, at}` from the last report |

**Collection `runs`.** The doc id is `run-<ISO time>`. Each doc holds `{system, at, by, label, ok, summary, config: {version, hash, changes}, nodes: {<code>: {state, in, out, ms, note, handoffs, errors, retries, model, cost_usd, tokens}}, edges: {<edge id>: count}}`. `config.changes` lists the change ids that run included. For agent nodes, `model` is the model actually served and `cost_usd` and `tokens` are what the model API reported for that run; leave them `null` when it reported nothing. `handoffs` is how many items the node passed to a person, useful for judging the split between automation and people where a node routes items.

**Collection `changes`.** Settings edits waiting for, or done by, an agent. Doc fields: `workflow` (the system id), `node`, `key` (a setting name, or `enabled`), `from` (the value the editor saw), `to`, `by`, `uid`, `at`, `state` (`pending`, `applied`, `rejected` or `withdrawn`), `version` (the file version it landed in), `reason` (why it was rejected), `applied_at`.

## The working rule, extended

The dev-board rule (check the board before and after every dev effort) also covers the map:

- **Before work:** list `nodes`. Collect every direction with `state: "open"` on the nodes you will touch, or on any node if the user asked you to work the board. Set each one you take on to `ack`.
- **Doing it:** a direction that changes an agent (its prompt, model, rules, thresholds or code) is a code change. Make it in the repo, normally as a PR. A direction too big for the current task becomes a ticket, with the node's id in the ticket's links and the ticket id in the node's `tickets`.
- **After work:** set each direction to `done` or `declined` with a one-line `answer` (including the PR or ticket), and set `answered_at`. Add a history line, bump `version` when behaviour changed, and update `where`, `spec`, `does` and the links if the change altered them. Never edit or delete a direction's `text`.
- **Keep the map true.** Add nodes and links when the code gains steps, and remove them when it loses them. Put the node ID in a comment at the top of the code that implements it (`// Node ING-03: record parsing`), so code and map can be matched both ways. At each board check, look for drift: nodes whose `where` no longer exists, and pipeline steps in the code with no node.
- **A direction or change list that arrives as a page comment** is handled the same way, straight away: act on it, update the node or the change docs on the board, then reply in the comment's thread with a one-line answer and resolve the thread.
- Write with `if_version` pinned, re-read on a refused write, and never overwrite a move, label or direction the user made. `update` merges top-level fields, so send `directions` and `history` as whole arrays.

## Settings: board edits that change the running system

When a system's behaviour is driven by a workflow config file in the repo (one JSON file per system that the running code reads: which steps are on, thresholds, model choices, routing rules), the board can edit it safely. The file is the single source of truth; the board only holds requests and a mirror.

**Rules that make it work:**

- **System id equals workflow id.** The system's `id` in `meta/architecture.systems` must equal the file's `workflow` field, or pending changes and the version stamp never line up. Check this at setup.
- **One door for every change.** Board edits, chat edits and agent edits all go through the same tool, which checks type and bounds, refuses NaN and infinities, refuses switching off a `required` step, and writes the file atomically with a version bump and a log line. The reference implementation is `wfctl.py`, a single standard-library Python file published with the default module template (read it with the Artifact tool, `action: "read"`, `path: "wfctl.py"`; its tests are at `path: "test_wfctl.py"`) or kept in the repo at `tools/dev-board/wfctl.py`. Copy it into the repo.
- **Every change says what it replaces.** Pass the value you saw (`from`). If the file no longer holds it, the change is refused as a conflict. This applies to chat edits too: `wfctl.py show <file>` first, then `wfctl.py set <file> <NODE> <key> <json value> --from <json value you saw> --by chat`. Without `--from` the edit is refused unless `--force`, which is only for when the person asked to overwrite. A successful `set` prints `replaced NODE.key: old -> new (now vN)` and outputs a `changes_writes` entry; write it to the board so chat edits appear in the Changes history like board edits.
- **Steps that act outside the system** (send a message, write to another system, switch a device) are off until a person turns them on; treat turning one on as a change that needs the user's go-ahead in chat or a board decision.

**The loop, at each board check or when sent the pending changes:**

1. List `changes` with `state: "pending"` for the system.
2. Write them to a changes file (`[{id, node, key, to, from, by}]`) and apply it: `wfctl.py apply <file> changes.json > out.json`.
3. Turn the results into board writes: `wfctl.py changes-writes out.json --by <your key>` prints one `update` per change (`applied` with `version`, `applied_at`, `applied_by`, or `rejected` with `reason`, `rejected_at`). Add `if_version` from the change docs you read and write them in one batch.
4. Mirror the file back: `wfctl.py board <file>` prints each node's `config` write and the `meta/architecture.config` stamp (send the whole `config` map, because `update` replaces top-level fields).
5. Run the workflow, or wait for its next scheduled run, and post it with `wfctl.py post-run <summary>`, including `config.version` and `config.changes`.

**What Live means.** A change is Live only when the newest run reports a config version at or above the change's version, no later applied change touched the same node and key, and the mirrored value still equals the change's `to`. Otherwise the page shows Applied (waiting for a run), "Superseded by vN" (a later board or chat change touched the same key) or "Not in force" (the mirrored value no longer matches). Never call a change live because it was applied. The page warns when a mirrored config key matches no system id.

## Status and runs: never fake them

- Write `status` only from something that actually ran or was checked: a pipeline run, a test, a back-test or a review. Always set `at` and `by`. If nothing has run, leave it `null`, and the page shows "No report yet".
- Record what was actually measured per node: items in and out, time, errors and retries, items handed to a person, and for agent nodes the served model and the cost and tokens the API reported. Leave anything not reported `null`; never estimate it.
- Have the pipeline emit a run summary keyed by node code, such as `runs/latest.json` with `{at, ok, nodes: {"ING-03": {state, in, out, ms, note}}, edges: {...}}`. After each run, post it as one `runs` doc. Copy each node's entry to its `status`, and edge counts to `last`, in one `batch`.
- A node that should report but has not done so for a while is a finding, not something to paper over. Leave the old status for the page to show as stale, and say so in `meta/board.checked_note`.
- Status shows as fresh as the last write. When the user wants status without an agent session, set up a scheduled task that runs the pipeline or its checks and posts the run. Tell them how often it runs.

## Changing the module

Edit the module between its markers, then test it in a browser before republishing. Prefix every class the module adds with `xa-`, so it never picks up the board's own styles (a shared `.sw` class once overlapped the "Node is switched on" label). Use a page made of the board template with the module appended, and a mock `window.claude` whose `use()` returns an in-memory `db` (with `collection().onSnapshot`, `doc().set/update/delete`), a `user`, a `comments` stub (`canSendToClaude`, `anchorFor`, `sendToClaude`) and an `mcp` stub, both recording calls. Check:

- the tab shows only when enabled, and `#architecture` opens it;
- other tabs hide the view;
- a node drag saves `x` and `y`, and a link drag creates an edge and opens its sheet;
- saving a direction, with and without Send now, and that Send goes by comment first and falls back to the connector only when comments can't send;
- that saving the same setting value twice leaves one pending change, not two, and that the Send to agent button shows whenever changes are pending;
- add and remove a node, and that IDs don't repeat;
- the run picker, Run now, and a ticket link opening the ticket;
- that the flow dots move along every link, skip links whose sender failed, hide with the Flow button, and hide under reduced motion;
- list mode, a 390px phone (no sideways scroll; it opens in List), and dark mode.

Also open the module on its own: it must show the labelled sample, and save nothing.

Republish the module template at the same URL (with `wfctl.py` and `test_wfctl.py` as its published files), then splice the new block into each board that uses it. The data lives in the database, so nothing is lost.

## Telemetry for this skill

The map is its own record: runs, node statuses, directions with their turnaround (`at` to `answered_at`) and settings changes. In addition, at the end of each setup, board check or applied batch of changes, append one run record to `.skill-runs/runs.jsonl` at the repo root (skip it with a one-line note if nothing is writable; logging never blocks the work): `{skill: "dev-board-architecture", run_id, started_at, ended_at, actor, model, session, tokens, cost_usd, outcome, summary, gates: [{name, result, checked, failed}], handoffs: [{item, reason}], outputs}`. Gates are the drift check and the change checks (applied vs rejected counts); handoffs are directions or changes left for a person. Model, session, tokens and cost come only from what the runner reports (mark the source), otherwise `null`; never estimate them.
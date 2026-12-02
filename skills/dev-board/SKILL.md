---
name: "dev-board"
description: "Set up and run a project dev board (Backlog, On deck, In progress, Released) with decision tickets, priority and owner on every card, a Priorities tab, an Inbox of what waits on the user, stop-all and a budget cap, resume notes, and optional Assets, Scoring, Skills and AI Telemetry views, published as a private artifact. Use to start a board for any project, or to work with an existing one."
---

# Dev board

A private artifact page that holds a project's work and decisions in one place. It has four lanes, left to right:

- **Backlog**: agreed work, in build order.
- **On deck**: next up. Calls here gate the work behind them.
- **In progress**: being built or checked right now.
- **Released**: merged or decided, newest first.

Each ticket holds the problem, the solution, the work as a checklist, a recommended action with alternates, and a decision box where the user picks an option or writes their own direction. Every open card also carries a priority (P0 Now, P1 Next, P2 Later, P3 Maybe) and an owner, each changed right on the card from a small menu, with no need to open it. Cards can be dragged between lanes and reordered within a lane. On a phone the user holds a card first, then drops it on a lane's tab. The header shows when the board was last checked. A ticket in progress with no update for a day shows "No news".

The page keeps its tickets in the artifact's own database, so the user's clicks, drags and decisions are saved there and read back with ArtifactData.

A **Priorities** tab is always on. It lists every open ticket by priority, then rank, with the priority menu, the owner menu and up and down arrows in each row, and a count of open work per owner at the top.

Three controls are always on:

- **Inbox**: one ranked list of everything waiting on the user, most blocking first: models that disagree, checks that failed, calls the tool was not sure of, open questions, and every ticket that needs a call. The user answers in place ("Go with X", or their own words); agents read the answers at their next board check.
- **Stop all agents and a budget cap**: a header button that pauses every agent working on the project, and a hard spending limit in dollars set from the header. A banner shows while agents are stopped or the cap is reached.
- **Resume notes**: each agent leaves a short state note on a ticket it leaves unfinished, so a fresh agent can pick it up. Cards with one show a Resume note tag, and the ticket sheet shows the note.

Four optional views sit beside the tickets, each turned on by a meta doc:

- **Assets**: every planned asset (art, models, audio, UI, video, fonts, documents, datasets) as a tile grouped by area, made or not, with versions, pictures, linked tickets and a request box.
- **Scoring**: how good the project is today, area by area. Each scorer, an agent or a person, gives a score out of 10 with the reason, the biggest gap, the next step and evidence. The biggest gaps become tickets.
- **Skills**: every skill on the account, grouped by plugin, with a switch per skill and All on / All off per group. The switches decide which skills agents use on this project.
- **Telemetry**: real AI usage for each session working on the project: cost, output, input and cache tokens, context in use, and rate-limit status, read from each session's own usage record.

The optional views stay empty until the project fills them. This skill and the template never carry another project's tickets, assets, scores, skill switches or telemetry.

**What is real and what is a convention.** Priority, owner, the Skills switches and the telemetry numbers are all real data in the board's database. Two limits: a board cannot turn a skill on or off on the account (no tool for that exists), so the Skills switches bind agents by this skill's working rule, and the page links to the account's skill settings for the real switch. Telemetry is real per-session usage, but only for the sessions the board lists, and a session that is mid-turn can show no usage until its turn ends. Stop all is partly real: the button calls the remote-sessions connector's `interrupt_session` tool for every session the board counts (the listed sessions plus any seen in snapshots), which ends each session's current turn, and it names any session it couldn't reach. **Keeping agents stopped afterwards is a rule, not a guarantee.** Agents write with the owner's rights, so the board can't refuse their writes; the next wake starts a fresh turn that stays stopped only if the agent reads `meta/control` first. The page makes this visible instead of hiding it: it lists the agents that confirmed they stopped and flags every ticket changed after Stop. **The budget cap is blind while a turn is running:** a session reports no cost until its turn ends, so one long turn can run past the cap. For a hard limit, also cap turn length or tool calls in the agent itself. The page stops agents on its own once when it sees logged cost reach the cap, but only while someone has it open. The card flags (No news, No proof, Open work, All done?) are computed from the data and enforce nothing; the reality sweep below keeps the board true from git, deploys and tests. Inbox answers are real data that agents act on at their next check. Say this plainly to the user when setting up a board.

**Add-on views.** Another skill can add its own tab with `window.boardView.register(name, label)`. It adds a hidden tab button; the add-on keeps its content in a direct child of `.wrap` with the id `<name>-view`, calls `window.boardView.enable(name, true)` to show the tab, and the board shows that section only while its tab is selected. `set(name)`, `current()` and `views()` work for registered names too. Names the board itself uses, and add-ons must avoid: views `tickets`, `inbox`, `priorities`, `assets`, `scoring`, `skills`, `telemetry` and any view starting `m-` (data-only modules, below); collections `tickets`, `inbox`, `assets`, `scores`, `skills`, `telemetry`, `modules`, `module_records`, `skill_runs`, and the `meta` docs of the same names plus `board` and `control`. A skill that only needs to show records should use the data-only module contract below instead of page code.

## Board modules: other skills as tabs

The board is a shell with a tab registry, so any skill can show its work here as its own tab **by writing data only**; the page never needs editing. A skill that finds a board (its URL in the repo's agent instructions file, project memory, or given by the user) registers a module and writes records. A skill that finds no board runs exactly as it would anyway, with its own files; the board is never required.

**What the page can and can't do.** It shows what agents wrote to its database, live, to everyone who has it open. It can't run a skill, read a repo or files, or check that a record is true; every record shows its author and time, and the tab says it is not a live feed. Links open only for `https://` URLs. Records should be short; keep big outputs (reports, data) in the repo and link to them.

**Declare a module:** one doc in `modules`, with a lowercase id (`a-z`, digits, `-`; not `runs`):

| Field | Holds |
| --- | --- |
| `label`, `skill`, `order` | Tab name, the skill that writes it, tab order |
| `about` | One line on what the tab shows |
| `how_to_run` | What to say or run to fill it; shown while the module hasn't run |
| `enabled` | `false` hides the tab without deleting anything |
| `status` | `{state, at, by, summary, run_id}` from the latest run, or `null` before the first run. The tab says "Not run yet" until then. |

**Write records:** docs in `module_records`, each with `module` (the module id), `title`, `state` (`ok`, `warn`, `fail`, `blocked`, `pending` or `info`), `summary`, optional `fields` (up to 12 key/value facts), `gates` (`[{name, result, checked, failed}]`, counts from code), `evidence` (`[{label, url}]`), `needs_person` (true puts a count on the tab), `ticket`, `at`, `by`, `run_id` and `order`. Use stable doc ids (for example `<module>-<item>`) so a re-run updates a record instead of piling up copies.

**Rules for modules:**
- A module writes only its own `modules` doc and records whose `module` is its id. It never edits tickets, `meta` docs or another module's records; it links to tickets by id.
- Anything that needs a person also goes to the Inbox as an item (`kind: "check"`, `confidence` or `question`) with the record id in `evidence`, so the user has one place to answer.
- Write with `if_version` pinned on existing docs, in one batch per run, after the run's own files are written. Never write a number to a record that the run's own output doesn't contain.
- Each run also writes its run record to `skill_runs` (doc id = `run_id`); the page shows those on a **Runs** tab once any exist.

**Suggested modules.** Discovery (`discovery`): one record per hand-off file (root problem, data reality check, constraint map, AI scope, decision brief) with its confidence gate as `state` and the file path as evidence. Quality (`quality`): one record per gate run from the intake check, output check, evidence harness and the two reviewers, with blocked items marked `needs_person`. Decisions (`decisions`): one record per decision made outside a ticket (settings changes approved, scope calls), with who decided and the link. The Architecture tab is a richer add-on with its own page module (see the dev-board-architecture skill); it doesn't use this contract.

## The working rule

The user is near the loop, not in it. They sign off the plan once; after that agents build freely toward each ticket's done test, and the board shows what is happening without anyone stopping to ask. The user steps in when something needs them, and progress never waits on them otherwise. Keep agent bookkeeping to a few writes per ticket; the reality sweep fills in the rest from git, deploys and test results.

- **Hard stops (the only ones).** Get `meta/control` between tickets and before any long step. If `paused` is true, or logged spend has reached `budget_usd` (and `cap_ack` is not equal to it), stop: write `meta/control.acks.<your session id>` as `{label, at}`, leave a resume note if work is unfinished, and end the turn; when the cap is reached also set `paused: true` with `reason: "The budget cap was reached."`. Never clear `paused` or change the cap yourself.
- **Ask first only for what can't be undone.** Anything irreversible (deleting data, production changes that can't be rolled back), outward-facing (a message, email, page or output that people outside the build see or act on), or that spends money or time beyond the cap goes to the Inbox as a `handoff` and waits for the user's answer. Carry on with other work meanwhile.
- **Everything else: decide and continue.** For a reversible choice, take the recommended option, record it (a history line on the ticket, or a record in the `decisions` module when there is one) where the user can see and overturn it, and keep going. When two models disagree or your confidence is low on something reversible, pick, record both sides, and move on; the user can reverse it.
- **At each board check,** pick up the user's decisions, notes and answered Inbox items on tickets you touch and act on them; start from a resume note if there is one.
- **Work the plan.** Take tickets P0 first, then by rank, that are yours or unassigned, and set yourself as owner when you start (one write, which also moves it to In progress). When one is done, go on to the next in the approved plan as long as Stop isn't on and a budget cap is set. With no cap set, finish the ticket and stop, so a runaway can't run forever. Never change a priority or owner the user set without a history line saying so.
- **Done means the done test passes.** Release a ticket when its `done_test` (or, without one, its work list) is met, with a link to the PR, test or run in `proof` when you have one. The sweep adds proof from merged PRs and deploys on its own, so don't spend effort on it.
- **Respect the skill switches:** with the Skills view on, don't use a skill with `in_play: false` on this project. If the work needs it, add a ticket.
- **When you stop mid-ticket,** leave a short resume note (`{done, next, where, watch_out}`, any that apply) so a fresh agent can pick it up.
- **New work and new decisions** go on the board as tickets in the full shape.
- **Update the board when you finish a piece of work,** before you report it done: tick what is done, move the ticket, a one-line history entry. With Telemetry on, log a usage snapshot.

**What is enforced and what is a rule.** Stop interrupts running turns, and the page flags anything changed after Stop; staying stopped, the cap and everything above are rules agents follow, because the board can't block their writes. Flags on cards and the sweep are how the user sees when a rule wasn't followed. Truth checks that cost the user no attention (an output gate, tests in CI) stay automatic and are never skipped.

## The reality sweep

A script that keeps the board true without asking agents to do bookkeeping. Write it once per project as `tools/dev-board/sweep.py` (or the project's language), and run it at every board check or on a schedule. It reads the code host (PRs, branches, commits), the deploy and the test or CI results, and updates the board from what it finds, with a history line for each change:

- **Activity:** sets each In progress ticket's `activity_at` from the latest commit, PR event or board write tied to it (by ticket code in the branch, PR title or commit message).
- **Proof:** adds merged PRs, deploy URLs and passing test runs to `proof`.
- **Released:** moves a ticket to Released when its PR is merged and its done test passes. Moves are reversible and logged; it never moves a ticket backwards on its own, it flags instead.

It flags, as Inbox items (`kind: "check"`, one per problem, not repeated while one is open):

- Released tickets whose PR isn't merged, whose link fails or whose test doesn't exist.
- In progress tickets with no activity for `stale_minutes`.
- Tickets changed after Stop, and sessions that never acknowledged it.
- Use of a switched-off skill (from `skills_used` in history or telemetry).

Report the sweep's counts in `meta/board.checked_note`. The sweep is the only thing that should regularly write to tickets besides the agent doing the work and the user.


## Setting up a board for a new project

1. **Name, prefix and views.** Use the project's name, and a ticket prefix of two or three capital letters taken from it (a project called Field Survey is FS). Work out what is being built and whether it is new or already underway, from the repo and the conversation. Turn on Assets for any project that makes content files: art, models, audio, UI, video, documents or datasets. Turn on Scoring for any product heading to a launch, a release or a review where quality is judged. Turn on Skills and Telemetry for every project. Set the owners: the user, plus one key per kind of agent that will work tickets (for example the coordinator, thread agents, a reviewer). Ask only what the repo and the conversation don't answer, in one short message.
2. **Page source.** Use the template the user or the project names (an artifact URL, or a `template.html` file in a repo). If none is named, use the default template artifact https://claude.ai/artifact/CJMZ5faqhsNQEC99Drc6N8. Read an artifact template with the Artifact tool (`action: "read"`). Keep the page from `<title>` through the last `</script>`, and drop the outer document skeleton around it. Set `<title>` to "<Project> Dev Board", and replace every `{{PROJECT}}` with the project name and `{{PREFIX}}` with the prefix. In a repo, save it as `tools/dev-board/index.html` so it is versioned. Otherwise, save it in the scratchpad. If the template can't be read (for example, it belongs to another account), ask the user for a template they can open, or a repo that holds `tools/dev-board/template.html`, and make the same replacements. Never build a board page from memory.
3. **Publish.** Load the `artifact-capabilities` skill, then publish the file with the Artifact tool. Use `icon: "board"`, a one-sentence description, and `capabilities: {"db": {}, "user": {"scopes": ["profile"]}, "mcp": {"servers": [{"server": REMOTE_SERVER, "tools": ["get_session", "interrupt_session"]}]}}`, where REMOTE_SERVER is the exact name of the remote-sessions connector that provides `get_session` and `interrupt_session`, as the `artifact-capabilities` skill lists it. Leave the `mcp` entry out if the account has no such connector; the board still works, without Refresh live and with Stop all by convention only. The `mcp` entry powers the Telemetry view's Refresh live button and the Stop all agents button. With the Assets view, also add `"assets": {}` for picture uploads and `"comments": {}` for requests sent as comment threads. The board is private until the user shares it.
4. **Seed it.** Write everything in one ArtifactData `batch`:
   - `meta/board`: `{project, prefix, checked_at, checked_note, owners}`.
   - One ticket per piece of known work or open decision, in the shape below, each with a priority, a rank and an owner where they are known.
   - `meta/control` with `paused: false` (see Stop and budget).
   - With Skills: `meta/skills` and one doc per skill (see Skills view).
   - With Telemetry: `meta/telemetry` and a first snapshot per session (see Telemetry view).
   - With Assets: `meta/assets` and the inventory (see Assets view).
   - With Scoring: `meta/scoring` and the metric rows (see Scoring view). Scores come later, from a scorer.

   A batch holds at most 50 writes, so a long skills list takes several. Write each doc to a JSON file and pass `file_path` per entry rather than inline data. New documents need no `if_version`.
5. **Write the rule down.** Add the working rule and the board URL to the repo's agent instructions file (for example AGENTS.md, or whichever file the project's agents read) and to its context or handoff doc if there is one. Save the URL to project memory.
6. **Commit.** In a repo, open a PR with the page source and the rule.

## Ticket shape

Collection `tickets`. The doc id is the lowercase prefix plus a number (`me-12`), and `code` is the same in capitals (`ME-12`). Numbers never repeat.

| Field | Holds |
| --- | --- |
| `code`, `title` | `ME-12`, a short title |
| `area` | One word for the filter chips, like Data, UI, Model, Ops, Docs |
| `lane` | `backlog`, `ondeck`, `progress` or `released` |
| `order` | Position in its lane, 1 at the top. Drag and drop renumbers it. |
| `problem` | What is wrong or missing, and why it matters |
| `solution` | What we will do |
| `work` | `[{text, done}]` |
| `rec` | `{label, why}`, the recommended action. Use `null` when there is no call to make. |
| `alts` | `[{label, why}]`, the alternates |
| `decision` | `null` until the user saves one: `{pick: "rec" \| "alt:N" \| "own", note, at, uid}` |
| `links` | `[{label, url}]` |
| `history` | `[{at, who: "dev" \| "you", uid?, text}]`, oldest first |
| `updated` | ISO time of the last real change |
| `released_at`, `version` | Set when a ticket lands in Released |
| `note` | The user's note on a ticket with no call |
| `priority` | `P0`, `P1`, `P2`, `P3`, or `null` for not set |
| `owner` | A key from `meta/board.owners`, or `null` for unassigned |
| `prank` | Rank within its priority, 1 at the top. The Priorities arrows renumber it; a priority change puts the ticket last in its new priority. |
| `resume` | `{done, next, where, watch_out, at, by}`, the last agent's state note for whoever picks the ticket up next; `by` is an owner key. Older boards may hold `{text, at, by}`. `null` when there is none. |
| `claim` | Optional. `{by, session, at, heartbeat_at}` if an agent wants to mark live work; most boards rely on `activity_at` instead |
| `activity_at` | Set by the sweep from commits, PR events and board writes tied to the ticket |
| `proof` | `[{label, url}]` or `{text}`: what shows the work happened (merged PR, link, test, run id). Mostly filled by the sweep. A Released ticket without it shows a flag; nothing blocks the move. |
| `done_test` | Optional. One line: the test or check that proves the ticket is done. The card shows it as "Done when". |
| `role` | Optional. Which agent or model role builds it |
| `gates` | Optional. `[{name, result, reason, run_id, at}]`, `result` is `pass`, `fail` or `skipped`: the quality gates the work went through. The page doesn't show these on the card yet; the sweep reads them. |
| `assets` | Ids of linked assets, when the Assets view is on |
| `scores` | Ids of the score rows this ticket raises, when the Scoring view is on |

`meta/board` holds `checked_at`, `checked_note`, `project`, `prefix`, `stale_minutes` (minutes without activity before an In progress ticket shows No news; default 30) and `owners`, a list of `{key, label}` (for example `{key: "you", label: "<the user's name>"}`, `{key: "agent", label: "Thread agents (AI)"}`). Without `owners` the page offers You and AI agent.

A ticket "needs your call" when it has a `rec`, no `decision`, and is not Released.

## Inbox

Collection `inbox`, one doc per item, with a kebab-case id. Tickets that need a call appear in the Inbox on their own; do not add items for them.

| Field | Holds |
| --- | --- |
| `kind` | `conflict` (models or reviewers disagree), `check` (a check failed), `confidence` (a call the tool was not sure of), `question`, or `handoff` (work an agent passes to a person on purpose: a gate that failed twice, a cap, scope or an approval for an outside effect) |
| `title`, `detail` | One line, and the facts the user needs to answer |
| `blocking` | 3 blocks work now, 2 blocks soon, 1 can wait |
| `ticket` | The linked ticket id, if any |
| `sides` | `[{by, says}]` for a conflict; each side becomes a "Go with" button |
| `confidence` | 0 to 1, when there is one |
| `evidence`, `source` | What was checked, and which run or agent raised it |
| `at`, `status` | When it was raised; `open` or `answered` |
| `answer` | Set by the page: `{pick, note, at, uid}`. `pick` is a side's `by`, or `null` for a written answer |

The page ranks open items by `blocking` (tickets: P0 is 3, P1 is 2, others 1), then oldest first.

## Stop and budget

`meta/control` holds `paused`, `reason`, `at`, `uid` (who stopped or resumed), `budget_usd` (the cap in dollars, `null` for none) and `cap_ack` (set to the cap when the user resumes past it, so agents go on until the cap changes). `acks` is a map of `{<session id>: {label, at}}` that agents write when they halt; the banner lists who has confirmed. Create it at setup with `paused: false` and no cap unless the user names one. The Stop button needs `interrupt_session` in the page's `mcp` capability.

What the page shows while stopped: who stopped and when, which agents confirmed they halted, and every ticket changed after Stop. It does not claim agents are stopped; it says running turns were interrupted and the rest is up to the rule.

## Reading and writing the board

- Read with ArtifactData `list` on `tickets`, using `out_dir` when there are many. Also get `meta/board`.
- Before touching anything, look for history entries with `who: "you"` and for `decision` fields saved since the last check. The user may have moved cards by drag and drop, so take `lane` and `order` as they stand.
- Write in one `batch`, with `if_version` pinned to the version you read on every existing document. If a write is refused because the user changed the ticket, re-read it and redo the write on top of their change. Never overwrite a decision, a note or a move the user made.
- `update` merges top-level fields, so send `history` and `work` as whole arrays: the old entries plus yours.
- History lines are written by `who: "dev"`. They are short past-tense notes of what changed, with PR numbers or links where they exist.
- When a ticket moves to Released, set `released_at` and, where it applies, `version` (for example `PR 14`).
- Every after-work update also sets `meta/board.checked_at` to now and gives a short `checked_note`.
- With the optional views on, also list `assets` and `scores`, and get `meta/assets` and `meta/scoring`. Look for open asset requests and for scores people added (keys starting `u_`).
- With Skills on, query `skills` where `in_play` is `false` and keep that list for the session. With Telemetry on, get `meta/telemetry` for the sessions to log.

## Assets view (optional)

On when `meta/assets` has `enabled: true`. `meta/assets` holds:

- `areas`: `[{name, glyph, tone}]` in display order. Glyphs: box, tree, house, fence, animal, person, plane, paper, desk, ring, star, spark, music, screen, tag, image, video, code, font, doc, map, chat. Tones: ok, ink, call, warn, plum, kraft.
- `states` (optional): new labels for `made`, `pass`, `placeholder` and `notmade`.

Collection `assets`, one doc per asset, with a kebab-case id.

| Field | Holds |
| --- | --- |
| `area`, `group`, `name` | Where it sits on the page, and what it's called |
| `state` | `made`, `pass` (made, needs another pass), `placeholder` or `notmade` |
| `src` | What made it: a tool, a generator, code, an artist |
| `where` | Its file or code path |
| `count` | How many times it's used, when more than once |
| `pic` | An image url. Upload with the Artifact tool (`asset: true`) and use the url it returns |
| `note`, `facts` | One line on it, and `[{label, value}]` details |
| `versions` | `[{n, label, src, note, at, who, pic}]` |
| `requests` | `[{at, who, uid, text, via, done, answer}]` from the request box |
| `tickets` | Ids of linked tickets |
| `history`, `order`, `updated` | As on tickets |

- **Fill it from the project.** Scan the content folders and the code that builds assets. Then add whatever the design docs plan but nobody has made yet as `notmade`. Use one doc per distinct asset, with repeats counted in `count`.
- **At every board check,** read the assets with an open request (`done: false`). Do the work, or turn it into a ticket, then set `done: true` with a one-line `answer`. A request sent as a comment arrives on the asset, so answer it there too.
- **When an asset changes,** add a version (with a picture when there is one), update `state` and `pic`, and add a history line.

## Scoring view (optional)

On when `meta/scoring` has `enabled: true`. `meta/scoring` holds:

- `groups`: group names in order. The default is `["Product", "Launch quality"]`.
- `scorers`: `{key: label}` for agent scorers, such as `{"reviewer": "Independent review"}`. People score under their user id, and the page shows their name.
- `summary`: `{key: text}`, each scorer's overall read in a few lines.
- `process`: `{by, at, points[], workflow[]}`, a scorer's advice on working faster and on splitting work between agents.

Collection `scores`, one doc per metric, with a kebab-case id.

| Field | Holds |
| --- | --- |
| `group`, `name`, `what` | The group, the metric's name, and one line on what it measures |
| `weight` | 1 to 3, how much it matters to this project |
| `order` | Position in its group |
| `source` | What it is measured against, such as a checklist or the user's own bar |
| `by` | `{<scorer>: {score, note, gap, rec, evidence, at}}`. Each entry holds a score from 0 to 10, the reason, the biggest gap, the next step, the evidence (file paths, frames or test names) and the time. |
| `tickets` | Ids of tickets that raise it |

The page shows:

- each row's mean;
- the weighted overall;
- a "Biggest gaps first" order, by (10 − score) × weight.

A gap becomes a backlog ticket in one click, and any signed-in viewer can add a score.

**Rows.** Pick the starting set closest to what the project makes, then add one row for each of the project's own pillars, features or outcomes, which the user names or the design doc lists. Drop any row that doesn't apply. These are starting points, not a standard.

General starting set (any product or tool):

| Group | Row | Measures |
| --- | --- | --- |
| Product | Core job | The main thing people come for works end to end on real inputs |
| Product | First use | A new user understands it and finishes the core job without help |
| Product | Trust in output | Every number, claim and decision can be traced to its source; uncertain cases look uncertain |
| Product | Edge cases | Messy, missing and hostile inputs are handled, not hidden |
| Product | Design | One clear look and wording on every screen or output |
| Launch quality | Accessibility | Readable, keyboard and phone friendly where the audience needs it, no colour-only cues |
| Launch quality | Performance | Speed and cost per run on the real data size |
| Launch quality | Stability | No crashes, no lost work, and tests that cover real use |
| Launch quality | Ready to hand over | Docs, setup, run instructions and the checks a new owner needs |

Example set for a game (rename the Product group to Game):

| Group | Row | Measures |
| --- | --- | --- |
| Game | Core loop | What the player does minute to minute, and why they come back |
| Game | Game feel | Response and feedback on every action |
| Game | Controls | Every supported input device plays the whole game |
| Game | First hour | A new player understands and enjoys the opening without help |
| Game | Progression and economy | Rewards, costs and pacing across the whole game |
| Game | Content and length | Enough good content for the promised hours and price |
| Game | World and levels | Places worth exploring, with clear routes and landmarks |
| Game | Characters and story | Characters with personality, and a story that lands |
| Game | Art | One finished look on every screen |
| Game | Audio | Music and sound that fit and don't wear thin |
| Launch quality | Accessibility | Options, readability, remapping, and play without colour cues |
| Launch quality | Performance | Frame rate, load times and memory on the target hardware |
| Launch quality | Stability | No crashes, safe saves, and tests that cover real play |
| Launch quality | Store ready | Store page, builds, achievements and platform checks |

For other kinds of work, write the Product rows the same way: a data or AI pipeline might score accuracy on known answers, hand-off rate, cost per run and freshness; a document or report might score correctness, sourcing, clarity and completeness.

**Scoring a project.**

1. Use a scorer that didn't build the work, such as another agent or model. Give it read-only access to a clean checkout of the current main, plus recent screenshots or output samples and test results. Never give it secrets or tokens.
2. Ask it for an honest score on every row, each with a reason, the biggest gap, the next step and the evidence it actually checked. Also ask for a short overall read and advice on working faster. Write these to `by.<key>`, `meta/scoring.summary.<key>` and `meta/scoring.process`.
3. Check its claims before acting on them. Confirm each low score's evidence against the code and the screenshots or samples, then add what held and what didn't to that entry's `note`. A claim becomes a ticket only once it's confirmed.
4. Turn the biggest confirmed gaps into tickets in the full shape. Put the row id in the ticket's `scores`, and the ticket id in the row's `tickets`.
5. Rescore after a milestone under the same scorer key. The new score replaces the old one.

## Skills view (optional)

On when `meta/skills` has `enabled: true`. `meta/skills` holds `synced_at`, `settings_url` (the page where the account's skills are switched on and off; on the default host it is `https://claude.ai/settings/capabilities`) and `groups` (group names in display order).

Collection `skills`, one doc per skill. The doc id is the skill's name (characters outside letters, digits and `_ - . ~ : @ +` become `-`).

| Field | Holds |
| --- | --- |
| `name`, `group` | The skill's name, and its plugin (the part before `:`), or `Account skills` for skills with no plugin |
| `desc` | The first 220 characters of its description |
| `account_enabled` | Whether it is on for the account, as of the last sync |
| `in_play` | `true` unless switched off for this project |
| `why` | One line on why it starts off, when it does |
| `updated`, `by` | When and by whom the switch last changed |
| `built_here`, `status`, `update_pending` | Optional. `built_here: true` for a skill made in this project, `status` `saved` (on the account) or `draft` (not saved yet), and `update_pending: true` while a newer version waits to be saved. The page shows each as a tag. |

- **Sync.** At setup and at each board check, call ListSkills. Add a doc for any new skill (`in_play: true` unless it clearly doesn't fit the project), update `account_enabled` and `desc` on the rest, and set `meta/skills.synced_at`. Then count: if the board holds fewer skill docs than the account lists, or any skill built in this project is missing, add the missing docs in the same turn and say so in the board check note. Never change `in_play` on an existing doc: that switch is the user's.
- **What the user sees.** Groups start collapsed except "Built in this project"; Open all groups and Close all are on the tab. If the user says skills are missing, check the docs count first, then the page, before changing anything.
- **Defaults at setup.** Start the skills the project plainly needs as on and the plainly unrelated ones as off (other organisations' brand kits, unrelated fields, engines or toolkits the project doesn't use), and tell the user which groups you switched off. The user flips any of them on the page.
- **Respect it.** Per the working rule, agents do not use a skill with `in_play: false`. The switch does not change the account: the page says so and links to `settings_url`.
- **Say who keeps it current.** The board cannot read the account by itself; the list is a copy that agents keep in sync. The page says so, shows `synced_at`, and warns when the last sync is more than a day old. A skill built or changed in the project is added or tagged in the same turn it is made or saved.

## Telemetry view (optional)

On when `meta/telemetry` has `enabled: true`. `meta/telemetry` holds `sessions`, a list of `{id, label}` for the sessions working on the project (the coordinator and each thread; a thread's session id is `session_` plus the part after `cse_` in its id). The budget cap lives in `meta/control`.

Collection `telemetry`, one doc per snapshot, with the id `<session id>-<time>`. Fields: `session`, `label`, `model`, `status`, `cost_usd`, `input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_write_tokens`, `context_used`, `context_max`, `rate_status`, `rate_type`, `resets_at` (epoch seconds), `overage`, `at`, `source` (`agent` or `live`), and `cost_basis` (`actual` or `estimated`).

- **Where the numbers come from.** The remote-sessions connector's `get_session` tool returns a session's usage record: `external_metadata.usage` (cost and token counts), `external_metadata.context_usage` (context in use and its size) and `external_metadata.rate_limit_info`. Copy those numbers as they are. Never estimate, round up or fill a missing number; leave it `null` and the page shows a dash.
- **Actual or estimated cost.** `cost_basis: "actual"` only when the figure is what was really billed (pay-as-you-go API usage, or an invoice). On a subscription plan the runner's cost is a list-price estimate of the same usage, not a charge: record it as `"estimated"`. `meta/telemetry.billing` (`subscription` or `pay_as_you_go`) sets the default when a snapshot has no `cost_basis`; with neither, the page treats cost as estimated. The page tags every cost `actual` or `est.`, labels a total that mixes both as mixed, and on a subscription calls the cap a plan limit. Token counts are always as reported.
- **When.** At setup and after every dev effort, snapshot each session in `meta/telemetry.sessions`, and add new threads to that list as they start. A session in the middle of a turn reports no usage at all until the turn ends; record it with `status: "running"` and null numbers (the page shows "mid-turn, no usage yet"), and snapshot it again next time. Never fill the gap with an estimate.
- **What to add to each agent snapshot:** `ticket` (the ticket worked in that stretch) and `skills_used` (skill names), so cost and skill use can be tied to tickets and the sweep can check the Skills switches.
- **Skill runs.** Skills that follow the run-record convention (one record per use: skill, start and end time, outcome, gates with counts, handoffs, model and tokens only when reported) also write that record to the `skill_runs` collection, doc id = the record's `run_id`. The page lists them on a Runs tab, showing a dash, never zero, for anything not reported.
- **Live.** The page's Refresh live button calls `get_session` for each listed session through the viewer's remote-sessions connector, shows the result and saves it as a `live` snapshot. Without that connector, the page shows the agent snapshots only.
- The page totals each session's latest snapshot: cost, output tokens, cache reads, fresh input, the fullest context window, and the newest rate-limit status with its reset time.

## Changing the page

Edit the page source, then test it in a browser against a mock `window.claude` store before republishing. Check a drag between lanes, a reorder, that a click still opens the card, and the phone layout. Also check the priority and owner menus on a card (a change saves without opening the card), the Priorities tab's arrows, the owner filter, and that no view scrolls sideways at phone width. With Assets, Scoring, Skills or Telemetry on, also check each view's tab and its `#assets`, `#scoring`, `#skills` or `#telemetry` link, and that each tab stays hidden when its meta doc is off. For Skills, check a switch and a group's All on. For Telemetry, mock `claude.use("mcp")` and check Refresh live, including a failure. For the controls, seed `meta/control` and two Inbox items: answer one with a "Go with" button, set a cap below the logged spend and check the page stops agents once (calling `interrupt_session` for each session), that Resume holds past the cap, and that a ticket with `resume` shows its tag and note. For the flags, seed a Released ticket with no `proof` and one with an unticked item, an In progress ticket with all work ticked, and one whose `activity_at` is older than `stale_minutes`; each must show its flag. Pause, then update a ticket: the banner must list it under Changed after Stop. Write an `acks` entry: the banner must list it. Seed a snapshot for a session that isn't in `meta/telemetry.sessions`: Stop must interrupt it too. For modules, seed one `modules` doc with a status and one with `status: null`, records in several states (one with `needs_person`, one with a non-https link, one with HTML in its title) and a `skill_runs` doc: each module gets its own tab, the null one says Not run yet, the link is not clickable, the HTML shows as text, and the Runs tab appears. Republish to the same URL. The data lives in the database, so republishing keeps every ticket. Keep the source in the repo in step with the published page.

When a change should reach every future board, apply it to the template artifact too and republish it. It has no `db` capability on purpose, because it is only a source.

## Telemetry for this skill

The board is its own record: history lines, `activity_at`, `acks`, proof and the session snapshots. In addition, at the end of each setup or board check, append one run record to `.skill-runs/runs.jsonl` at the repo root (skip it with a one-line note if nothing is writable; logging never blocks the work): `{skill: "dev-board", run_id, started_at, ended_at, actor, model, session, tokens, cost_usd, cost_basis, outcome, summary, gates: [{name, result, checked, failed}], handoffs: [{item, reason}], outputs}`. The sweep's checks are the gates; Inbox items raised are the handoffs. Model, session, tokens and cost come only from what the runner reports (mark the source), otherwise `null`; never estimate them.

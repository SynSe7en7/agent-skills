---
name: "system-architecture"
description: "Turn a discovered problem and a proposed solution into the simplest workable architecture on the user's preferred tech stack, from first principles, before building: simpler options weighed first, every part justified by a need, needs traced to components, stack fit with gaps named, data flow, trust boundaries and where each key lives, one source of truth per piece of state, a hosting-fit check, a fallback for every outside service, one-line decisions, and the thinnest end-to-end path to build first. Writes one JSON file that a shipped checker validates and renders to a one-page summary, a hand-off for the product spec and UI/UX design steps, and an architecture-map seed."
---

# System architecture

Take the problem that discovery uncovered and the solution being proposed, and design an architecture for it on the user's preferred tech stack that is safe to start building. Aim for a top-tier result, not a fast one; a full run should still take well under an hour, because the design is sized to the stated problem. The output is **one file**, `architecture.json`, which is the source of truth. The shipped checker validates it and builds everything else from it: the one-page summary, the hand-off that the product spec and UI/UX design steps read, and seed data for an architecture map. The page, the checks, the spec inputs and the drawing always agree.

## Inputs

| Input | Where it comes from | If missing |
| --- | --- | --- |
| The problem | Discovery output if present (for example `01-root-problem.md`, `04-decision-brief.md`), otherwise what the user says | Ask once for one or two lines; do not design without it |
| The proposed solution | The decision brief, a spec or the user | Ask once; if the user wants options, propose the smallest one and record it as a decision |
| The preferred tech stack | A stack file the user or project names (default `stack.json` in the project root; shape in `stack.example.json`), project memory, or the user's words | Proceed: every technology choice then stands on its own decision |
| Raw data | Files or a sample, if any | Design from the description; list data checks in `open_questions` |

Nothing else is assumed. The stack is a preference, not a law: use it wherever it fits, and where it is a poor fit for this problem (a host limit it cannot meet, a missing capability, needless weight), say so in `stack_fit` with the gap and the smallest change, and record the call as a decision. Never switch away from the stack silently.

The code is `arch_check.py` in this folder (standard-library Python). Copy it into the project or run it from the skill folder. Tests: `python3 test_arch_check.py`. A filled example for a neutral made-up project is `example-architecture.json`.

Works on its own. Pairs with, and does not repeat:
- the discovery skills (`grill-me-80-20`, `constraint-mapper`, `simplify-before-ai`, `bold-bet-brief`) for the problem and the solution; this skill reads their output when it exists. Run `constraint-mapper` and `simplify-before-ai` first if the scope is still open, to settle what to build at all and which steps need AI;
- `jev-decisions` when a decision step is a classification;
- `security-reviewer` after the build, to test what this file promised about secrets and trust lines;
- `dev-board-architecture` to draw and monitor the map; the `board` command below writes its seed;
- a product spec step and a UI/UX design step (for example `usable-by-design`), which read the hand-off below.

## First principles: the simplest workable solution

This is the leading rule; every other rule serves it. Start from what the problem needs, not from a template of what systems usually have. The goal is the simplest thing that can actually be built and used as the problem and the solution require, and no less: a design too thin to work is not simple, it is broken.

1. **Needs first.** List what the problem and the solution truly require. Each need is something a person must be able to do or rely on. Nothing enters the design that does not serve one.
2. **Climb the ladder only as far as needed.** Weigh the rungs in order and stop at the first that meets every need: `no-new-system` (change a habit, a rule or a process), `existing-or-off-the-shelf` (a tool the users already have, a setting, a view, a product that does it), `script-or-sheet` (a script, a scheduled job, a sheet with formulas), `single-app` (one app, one store), `multi-part-system`. Record each rung weighed in `alternatives`, with the need it fails. The checker requires the lowest two to be weighed. If a lower rung wins, say so plainly: the right architecture may be no build at all.
3. **Every part earns its place.** Each component names the needs it `serves` and what breaks `without_it`. If nothing breaks, remove it. Prefer a part that already exists (the host's scheduler, the database's auth, the stack's built-ins) over a new one.
4. **Fewest moving parts that still work end to end.** Then check the result the other way: is anything missing that the problem needs (a fallback, a way to correct a wrong result, a way for the owner to update data without the builder)? Simple means nothing extra, not something missing.

## Rules that keep it sound and right-sized

1. **Design for the stated scale only.** Write `scale` from the goal, the user or the data, with `stated_by`. If you had to assume it, say `assumed` and ask once. Anything built for load nobody stated (queues, caches, replicas, extra services, multi-region, an orchestration cluster) needs a decision that names the requirement it serves; the checker refuses these words without one. Default to the fewest moving parts: one app, one store, the outside services the goal truly needs.
2. **Code computes, models read.** Any number, count, date or join is a code step. A model step only reads or writes text, or makes a judgement that code cannot. Put that split in the components and the decisions.
3. **Every outside call can fail.** Each model API, database, file store or third-party service gets a timeout, a fallback and the message the user sees in fallback. The tool must still open and say what is degraded when any one of them is down.
4. **Keys stay on the server.** Name each secret by its variable, never its value. A key used by anything that runs in the browser is a design error: put a server step in front.
5. **One source of truth per piece of state.** Everything else is a copy with a stated refresh. Stateless hosts lose local files between requests, so anything that must be remembered lives in a store.
6. **Facts about the host come from its docs.** Limits change. Look them up (or measure) and record the source; mark anything unverified as `unknown` with a mitigation.

## Steps

Each step fills a section of the file. Start with `python3 arch_check.py new architecture.json --project <name>`.

1. **Analyse the inputs.** Fill `inputs` (problem and solution as one or two lines each with their source, and the stack choices you read). Then list `needs`: every thing the problem and the solution require, one per row (`id`, `need`, `from`: problem, solution, data, user or constraint, `user_facing`: true when a person does or sees it, `met_by`: component ids, filled in step 3). Things the solution asks for that do not answer the problem are a finding: say so to the user and move them to `deferred` unless they insist.
   Then weigh the ladder (see First principles) and fill `alternatives`: `rung`, `option`, `rejected_because` (the need it fails), and on exactly one row `chosen: true` with `why`. Design the rest only for the chosen rung.
2. **Frame.** `goal` in one sentence, `users` (who opens it and how skilled they are), `scale`.
3. **Components and flows.** List the parts as `components` (`id`, `name`, `kind`, `runs_on`, `does`, `serves`: need ids, `without_it`: what breaks if it is removed). Kinds: `source` (raw data in), `ui`, `api`, `job` (scheduled or batch), `code` (a pure step), `model` (an AI call), `store`, `external` (any other outside service), `human` (a person who approves or decides), `output`. Then `flows` (`from`, `to`, `carries`, `kind`: data, control or feedback). Draw only what the goal needs. Ask of each component: what breaks if it is removed? If nothing, remove it. Fill each need's `met_by`.
4. **Stack fit.** One `stack_fit` row per built component: `component`, `uses` (the stack item or technology), `fits` (yes, partial, no, or outside when the stack has nothing for it), and a `note` on the gap for anything but yes. Every partial, no or outside row needs a decision that lists the component in its `components` or names the technology.
5. **Thin path.** `thin_path.steps`: the shortest chain of components from raw data to something a person sees, each step joined by a flow, plus `done_test`, one check that proves it works end to end (for example "open the public link in a clean browser and see three results with their sources"). Build this first, with stubs for everything off the path; it flushes out hosting, key and data surprises while they are cheap.
6. **Trust boundaries and secrets.** A `trust_boundaries` row for each line where data or a request crosses from something you do not control into something you do (browser to server, server to model, uploaded file to parser, model output to the page): `between`, `crosses`, `check` (how it is validated: schema check, size cap, auth, escaping, treat model input text as data). Then `secrets`: `name`, `used_by`, `lives_in` (`server-env`, `host-secret-store`, `secret-manager`, `local-env-file`, `ci-secret`), `never_in` (at least browser, repo, logs), `if_leaked` (what it reaches and how to rotate). Keys meant for browsers by design (some databases publish one) get `public_ok: true` and a note on the access rules that make that safe.
7. **State inventory.** One `state` row per thing the system remembers (inputs, results, settings, sessions, saved model replies, logs): `item`, `source_of_truth` (one component), `copies` (`where`, `refresh`), `lost_if`. Mark purely in-memory items `ephemeral: true`.
8. **Hosting fit.** `hosting.target` and one `checks` row for each of: `timeout` (longest request or function run), `cold_start`, `disk` (writable and kept between requests or not), `db_connections` (limit, and whether a pooler is needed from short-lived functions), `sleep` (free tiers that pause idle apps or databases). Add rows for request body size, memory, build size or rate limits when they matter. Each row: `value`, `fits` (yes, no, unknown), `mitigation`, `source`. If the slowest step (often a model call) can outlast the timeout, the fix is a design change: precompute, run it as a job and poll, stream, or cache saved replies.
9. **Fallbacks.** One `dependencies` row per outside component: `failures` (down, slow, wrong, quota), `timeout_s`, `fallback` (saved replies, rules-only mode, read-only mode, queue for later, a person), `user_sees` (the banner or badge text). A fallback that hides the failure is not a fallback.
10. **Decisions.** One row per real choice (host, language, store, each model, auth, what runs live vs precomputed): `id`, `choice`, `why`, `would_change_if`, `reversal_cost` (low, medium, high), and `components` (the ids it affects). One line each. Spend thinking time on the high-reversal ones; decide the low ones fast and move on.
11. **Deferred and open.** `deferred`: what you left out on purpose, `why_not_now`, `bring_back_when`. `open_questions`: what only the user or a test can answer.
12. **Check, render, hand over.**
    ```bash
    python3 arch_check.py check architecture.json          # fix every ERROR; read every warning
    python3 arch_check.py render architecture.json -o architecture.md
    python3 arch_check.py handoff architecture.json        # architecture-handoff.md and .json
    python3 arch_check.py board architecture.json --prefix APP -o arch-seed.json   # optional map seed
    ```
    Show the user `architecture.md` (the one page) and the thin path. Ask for one sign-off on the high-reversal decisions only; everything else is decide-and-continue, logged in the file, which they can overturn.

## Hand-off to the spec and design steps

`handoff` writes `architecture-handoff.md` (for people) and `architecture-handoff.json` (for the next skill), built only from the architecture file. Write them next to the other discovery outputs (default `./discovery/`). Two sections:

- **For the spec** (a product spec step that writes a well-defined spec sheet): problem, proposed solution, goal, users and scale; why this shape (the simpler options weighed and the need each failed, so the spec does not quietly add back what was cut); user-facing capabilities, each with the components that build it; system needs; the data kept and what losing it means; constraints from the hosting checks and trust boundaries; failure behaviour (what the tool does and what the user sees when each outside service fails); the first release (the thin path) with its acceptance test; non-goals with when to revisit them; decisions that need sign-off; open questions. A spec step should turn each capability into user stories with acceptance tests, keep the constraints and failure behaviour as requirements, and keep the non-goals as written.
- **For design** (a UI/UX step, for example `usable-by-design` in plan mode, with mock-ups made in whatever design tool the user prefers): the users, the surfaces to mock up (every browser-side, output or human step), what people must be able to do, the states to draw (empty, loading, normal, error, and each degraded state with its exact banner or badge text from the fallbacks), trust cues, the limits the design must respect (timeouts and cold starts that make loading states real), and what not to design. A design step should read the spec too, when one exists.

If the spec or design step changes the system (a new capability, a new screen that needs new data), change `architecture.json` first, re-run `check` and `handoff`, then continue. The architecture file stays the single source of truth for what the system is.

## What the checker enforces

Errors (block): no simpler options weighed (the no-new-system and existing-or-off-the-shelf rungs must both appear, with the need each fails, and exactly one option chosen); a component that serves no need or does not say what breaks without it; a missing section; no problem or solution summary; a need no component meets; a built component with no stack-fit row; a partial, no or outside stack fit with no gap note or no decision; components not in any flow; flows to unknown components; a browser, outside or human component on no trust boundary; a secret used by browser-side code, stored outside an allowed home, or missing browser, repo or logs from `never_in`; anything in the file that looks like a real key value (it prints the path, never the value); a state item listed twice or with more than one source of truth; a missing hosting check for timeout, cold start, disk, database connections or sleep; a non-fitting limit with no mitigation; an outside component with no fallback, timeout or user message; a decision without its why or what would change it; a scale-pattern word with no decision justifying it; a thin path whose steps are not joined by flows, or with no done test; no stated scale.

Warnings (advise): no preferred stack given, a stack-fit "yes" for something not in the stack, no user-facing need, assumed scale, unverified host limits, missing sources, state held by a non-store component, a thin path that does not end where a person sees the result, more than 12 components.

The checker validates structure and consistency, not judgement. A file can pass and still be wrong about the world, so the done test on the thin path is the real proof.

## Feeding the architecture map

`board` prints `{"writes": [...], "codes": {...}}`: a `meta/architecture` doc, one `nodes` doc per component (numbered `PREFIX-01` upward along the thin path first) and one `edges` doc per flow, in the data shapes the `dev-board-architecture` skill reads. Write them with that skill's database tool in one batch (50 writes at most per batch). Status stays empty because nothing has run yet. Each node keeps `arch_id`, the component id, so the map and this file can be matched both ways. When the design changes, change `architecture.json`, re-run `check`, then update the map from a new seed; never edit the map alone.

Without a board, `architecture.md` contains a Mermaid diagram built from the same file.

## Done when

- `check` passes with zero errors, and every warning is fixed or answered in `open_questions`.
- `architecture.md` and the hand-off are rendered from the current file and the user has seen the page.
- The lowest rung that meets every need was chosen, and the rungs below it were each rejected for a named need.
- Every component serves a need and says what breaks without it; every need is met; every stack gap is named with a decision.
- The thin path and its done test are the first build ticket.
- No secret value appears in the file, the page or the repo.

## Telemetry

At the end of each use, append one line to `.skill-runs/runs.jsonl` at the repo root (skip with a one-line note if nothing is writable; logging never blocks the work): `{skill: "system-architecture", run_id, started_at, ended_at, actor, model, session, tokens, cost_usd, cost_basis, outcome, summary, gates: [{name: "arch-check", result, checked, failed}], handoffs: [{item, reason}], outputs: ["architecture.json", "architecture.md", "architecture-handoff.md"]}`. `checked` and `failed` come from the checker's `counts` (errors and warnings). Handoffs are the decisions left for the user's sign-off and the open questions. Model, session, tokens and cost only from what the runner reports, with their source; otherwise `null`. Never estimate them.

## Working rules

- Fill the file, not a chat message: the file is what the checker, the page and the map read.
- Never paste a key, token, password or connection string with a password into any file; name the variable.
- Prefer boring, well-documented parts the builder already knows. Novelty belongs in the problem, not the plumbing.
- If the user's stack choice fails a hosting check, say so plainly with the source and offer the smallest change that fixes it; do not silently switch.
- Re-run `check` after every edit. Re-render after every passing check.

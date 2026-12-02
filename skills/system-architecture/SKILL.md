---
name: "system-architecture"
description: "Last planning step, after the product spec and the approved design mock-up: design the simplest workable architecture that delivers exactly that spec and those screens on the user's preferred tech stack, from first principles, before building: simpler options weighed first, every part justified by a need, needs traced to components, stack fit with gaps named, data flow, trust boundaries and where each key lives, one source of truth per piece of state, a hosting-fit check, a fallback for every outside service, one-line decisions, and the thinnest end-to-end path to build first. Prefills from the spec and design brief so nothing decided is lost; writes one JSON file that a shipped checker validates against them and renders to a one-page summary and an architecture-map seed."
---

# System architecture

Take the signed product spec and the approved design mock-up, and design the system that delivers exactly those features, screens and states on the user's preferred tech stack, safe to start building. Aim for a top-tier result sized to the stated problem. Planning runs in this order: product spec (`product-spec`) -> design mock-up (`usable-by-design`, design hand-off mode) -> this skill -> build. Coming last means the system is shaped by what people will actually see and do, not the other way round.

The output is **one file**, `architecture.json`, the source of truth for how the system is built. The shipped checker validates it, checks it against the spec and the design brief, and builds the one-page summary and seed data for an architecture map from it.

## Inputs

| Input | Where it comes from | If missing |
| --- | --- | --- |
| The product spec | `product-spec.json` from `product-spec`: problem, solution, users, features, screens, data, code/model/person decisions, failure cases with the exact text users see, requirements, cut list, release-1 test | Without a spec, work from the problem and proposed solution the user gives (ask once for one or two lines each; do not design without them) and fill `needs` by hand |
| The design brief and mock-up | `design-brief.json` from `usable-by-design` and the approved canvas or its HTML export | Proceed from the spec's screens; say the mock-up is not yet approved in `open_questions` |
| The preferred tech stack | A stack file the user or project names (default `stack.json` in the project root; shape in `examples/stack.example.json`), project memory, or the user's words | Proceed: every technology choice then stands on its own decision |
| Raw data | Files or a sample, if any | Design from the description; list data checks in `open_questions` |

Nothing else is assumed. The stack is a preference, not a law: use it wherever it fits, and where it is a poor fit for this problem (a host limit it cannot meet, a missing capability, needless weight), say so in `stack_fit` with the gap and the smallest change, and record the call as a decision. Never switch away from the stack silently.

The code is `arch_check.py` in this folder (standard-library Python). Copy it into the project or run it from the skill folder. Tests: `python3 test_arch_check.py`. A filled example for a neutral made-up project, with the spec and design brief it was built from, is in `examples/`.

Works on its own. Pairs with, and does not repeat:
- `product-spec` and `usable-by-design` (design hand-off mode), which come before it and whose files it reads;
- the discovery skills (`grill-me-80-20`, `constraint-mapper`, `simplify-before-ai`, `bold-bet-brief`), which feed the spec;
- `jev-decisions` when a decision step is a classification;
- `security-reviewer` after the build, to test what this file promised about secrets and trust lines;
- `dev-board-architecture` to draw and monitor the map; the `board` command below writes its seed;
- `build-conductor`, which takes the thin path as the first ticket and the spec's tickets for the rest.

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

Each step fills a section of the file. Start from the spec and the design brief:

```bash
python3 arch_check.py new architecture.json --spec discovery/product-spec.json \
    --design discovery/design-brief.json --mockup <canvas link or export folder> --stack stack.json
```

It carries over everything already decided, so nothing is retyped or lost: one need per spec feature (`feature` links it back) and per requirement (`requirement`), one `ui` component per screen in the brief (`screen` links it back) serving its features' needs, one `model` component per model decision with a `dependencies` row holding the spec's fallback and the exact text the user sees, one `state` row per data item, the simpler options the spec weighed as `alternatives`, the cut list as `deferred`, the release-1 test as the thin path's `done_test`, open questions, and the hashes of the spec and brief. What is left blank is the architecture's own work: the server parts, stores, flows, trust lines, keys, hosting fit and decisions. Without a spec: `python3 arch_check.py new architecture.json --project <name>` gives a blank file.

1. **Analyse the inputs.** Check `inputs` (problem and solution as one or two lines each with their source, and the stack choices you read). Then list `needs`: every thing the problem and the solution require, one per row (`id`, `need`, `from`: problem, solution, data, user or constraint, `user_facing`: true when a person does or sees it, `met_by`: component ids, filled in step 3). Things the solution asks for that do not answer the problem are a finding: say so to the user and move them to `deferred` unless they insist; a change to what is built goes back to the spec first.
   Then weigh the ladder (see First principles) and fill `alternatives` (prefilled with what the spec weighed; add any system-level option, such as an off-the-shelf form tool): `rung`, `option`, `rejected_because` (the need it fails), and on exactly one row `chosen: true` with `why`. Design the rest only for the chosen rung.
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
    python3 arch_check.py check architecture.json --spec discovery/product-spec.json --design discovery/design-brief.json
                                                           # fix every ERROR; read every warning
    python3 arch_check.py render architecture.json -o architecture.md
    python3 arch_check.py board architecture.json --prefix APP -o arch-seed.json   # optional map seed
    ```
    Show the user `architecture.md` (the one page) and the thin path. Ask for one sign-off on the high-reversal decisions only; everything else is decide-and-continue, logged in the file, which they can overturn.

## Built from the spec and the mock-up

With `--spec` and `--design`, `check` also confirms the architecture carries everything they decided:

- every release-1 feature has a need, and that need is met by a component;
- every screen in the design brief has a component that draws it;
- every data item in the spec has a `state` row with one source of truth;
- a model decision in the spec has a model component, and every fallback state the mock-up draws has its exact words in a dependency's `user_sees`, so what the system shows is what was approved;
- neither file changed after the architecture was written (stale hashes are errors);
- warnings when a requirement, a cut item, an option the spec weighed or the release-1 test is dropped.

If designing the system shows the spec or the mock-up is wrong (a feature the stack can't deliver as drawn, a screen that needs data nobody collects), change the spec first, redraft the brief and mock-up for what changed, then update this file. The spec stays the source of truth for what is built; this file for how.

## What the checker enforces

Errors (block): no simpler options weighed (the no-new-system and existing-or-off-the-shelf rungs must both appear, with the need each fails, and exactly one option chosen); a component that serves no need or does not say what breaks without it; a missing section; no problem or solution summary; a need no component meets; a built component with no stack-fit row; a partial, no or outside stack fit with no gap note or no decision; components not in any flow; flows to unknown components; a browser, outside or human component on no trust boundary; a secret used by browser-side code, stored outside an allowed home, or missing browser, repo or logs from `never_in`; anything in the file that looks like a real key value (it prints the path, never the value); a state item listed twice or with more than one source of truth; a missing hosting check for timeout, cold start, disk, database connections or sleep; a non-fitting limit with no mitigation; an outside component with no fallback, timeout or user message; a decision without its why or what would change it; a scale-pattern word with no decision justifying it; a thin path whose steps are not joined by flows, or with no done test; no stated scale.

Warnings (advise): no preferred stack given, a stack-fit "yes" for something not in the stack, no user-facing need, assumed scale, unverified host limits, missing sources, state held by a non-store component, a thin path that does not end where a person sees the result, more than 12 components.

The checker validates structure and consistency, not judgement. A file can pass and still be wrong about the world, so the done test on the thin path is the real proof.

## Feeding the architecture map

`board` prints `{"writes": [...], "codes": {...}}`: a `meta/architecture` doc, one `nodes` doc per component (numbered `PREFIX-01` upward along the thin path first) and one `edges` doc per flow, in the data shapes the `dev-board-architecture` skill reads. Write them with that skill's database tool in one batch (50 writes at most per batch). Status stays empty because nothing has run yet. Each node keeps `arch_id`, the component id, so the map and this file can be matched both ways. When the design changes, change `architecture.json`, re-run `check`, then update the map from a new seed; never edit the map alone.

Without a board, `architecture.md` contains a Mermaid diagram built from the same file.

## Done when

- `check` passes with zero errors, and every warning is fixed or answered in `open_questions`.
- With a spec and design brief, `check --spec --design` passes: every feature, screen, data item and fallback text is carried.
- `architecture.md` is rendered from the current file and the user has seen the page.
- The lowest rung that meets every need was chosen, and the rungs below it were each rejected for a named need.
- Every component serves a need and says what breaks without it; every need is met; every stack gap is named with a decision.
- The thin path and its done test are the first build ticket.
- No secret value appears in the file, the page or the repo.

## Telemetry

At the end of each use, append one line to `.skill-runs/runs.jsonl` at the repo root (skip with a one-line note if nothing is writable; logging never blocks the work): `{skill: "system-architecture", run_id, started_at, ended_at, actor, model, session, tokens, cost_usd, cost_basis, outcome, summary, gates: [{name: "arch-check", result, checked, failed}], handoffs: [{item, reason}], outputs: ["architecture.json", "architecture.md"]}`. `checked` and `failed` come from the checker's `counts` (errors and warnings). Handoffs are the decisions left for the user's sign-off and the open questions. Model, session, tokens and cost only from what the runner reports, with their source; otherwise `null`. Never estimate them.

## Working rules

- Fill the file, not a chat message: the file is what the checker, the page and the map read.
- Never paste a key, token, password or connection string with a password into any file; name the variable.
- Prefer boring, well-documented parts the builder already knows. Novelty belongs in the problem, not the plumbing.
- If the user's stack choice fails a hosting check, say so plainly with the source and offer the smallest change that fixes it; do not silently switch.
- Re-run `check` after every edit. Re-render after every passing check.

# Agent skills

Stand-alone, reusable skills for planning, building and checking AI-assisted tools, plus the scripts and page templates they use. Nothing here belongs to one project: every project-specific fact comes in as an input, a config file or a labelled example.

**Which copy is live.** A skill saved to your account is the live copy, available in every project and session on that account. This repo is the versioned source: change a skill here first, then save the update to the account so the two stay in step.

## The skills, in the order they chain

| Step | Skill | Writes | Needs |
| --- | --- | --- | --- |
| Discovery 1 | `grill-me-80-20` | `01-root-problem.md` | nothing |
| Discovery 1b | `data-intake-check` (light mode) | `01b-data-reality.md` | data, optional |
| Discovery 2 | `constraint-mapper` | `02-constraint-map.md` | nothing (reads 01, 01b if present) |
| Discovery 3 | `simplify-before-ai` | `03-ai-scope.md` | nothing (reads 01 to 02) |
| Discovery 4 | `bold-bet-brief` | `04-decision-brief.md` | nothing (reads 01 to 03) |
| Plan | `usable-by-design` (plan mode) | `05-ui-spec.md` with usability done tests | nothing |
| Plan | `product-spec` | `product-spec.json` and `.md`, first planning step: users and job, features each tracing to a need with a runnable acceptance test, the fewest screens, cut list, data, code vs model vs person, failure cases, release 1; `spec_check.py` checks it and drafts build tickets | the problem and proposed solution (a `problem-brief.json`, or reads discovery files) |
| Plan | `usable-by-design` (design hand-off mode) | `design-brief.json` and `.md` for a Claude Design mock-up, and `checks/design-check.json` from checking the mock-up against it; `design_handoff.py` is its module | a product spec, ideally from `product-spec` |
| Plan | `system-architecture` | `architecture.json` and `architecture.md`, last planning step: designs the system that delivers the spec and the approved mock-up (needs traced to components, preferred-stack fit, trust lines and keys, state, hosting fit, fallbacks, decisions, thinnest path); `arch_check.py` prefills it from the spec and design brief, checks it against them and renders it | `product-spec.json` and `design-brief.json` (or the problem and proposed solution); a preferred stack file, optional |
| Build | `build-conductor` | runs the plan to done tests; `conductor.py` is its launcher | a plan; a dev board optional |
| Build | `data-intake-check` (full) | data intake report | the data |
| Build | `jev-decisions` | Jev as a decision step: closed questions, cutoff and hand-off, saved replay, rules fallback; `jev_decisions.py` is its module | a Jev key for live calls (replay and rules need none) |
| Gate | `output-check` | run-time gate on every fact the tool shows | the tool |
| QA | `evidence-harness` | accuracy bench and misses write-up | known answers |
| QA | `adversarial-reviewer` | ranked findings with evidence | finished work |
| QA | `security-reviewer` | pre-share security report | the app |
| QA | `usable-by-design` (review mode) | `checks/ux-review.md` and `.json` | the built UI |
| Board | `dev-board` | a private project board | an artifact host with a database |
| Board | `dev-board-architecture` | Architecture tab on that board | **requires** `dev-board` |
| Setup | `scaffold` | a new project's agent structure (instructions file, skills, rules, memory) | nothing |

Each skill runs on its own. When a dev board exists, skills show their results on it as tabs by writing data only (the module contract in `skills/dev-board/SKILL.md`); without a board they write their own files. Every skill logs one run record per use (`docs/TELEMETRY.md`). The discovery flow and an orchestrator prompt are in `docs/discovery-suite.md`.

## What else is here

| Path | What it is |
| --- | --- |
| `templates/dev-board/template.html` | Board page source with `{{PROJECT}}` and `{{PREFIX}}` placeholders. The `dev-board` skill also reads a published copy. |
| `templates/dev-board/arch-module.html` | The Architecture tab module, spliced into a board page between its markers |
| `tools/workflow-settings/wfctl.py` | The one tool for changing a workflow config file safely (type and bound checks, conflict check, version bump). Standard-library Python. Tests: `python3 -m pytest tools/workflow-settings` |
| `skills/jev-decisions/jev_decisions.py` | The Jev client module (pinned version, saved answers, cutoff bench). Tests: `python3 skills/jev-decisions/test_jev_decisions.py` |
| `skills/system-architecture/arch_check.py` | Checks an architecture file and builds the one-page summary, the spec and design hand-off, and an architecture-map seed. Tests: `python3 skills/system-architecture/test_arch_check.py` |
| `skills/build-conductor/conductor.py` | The build conductor's launcher (time and call caps, run records) |
| `skills/product-spec/spec_check.py` | Starts, checks, renders and turns a product spec into draft build tickets. Tests: `python3 skills/product-spec/test_spec_check.py` |
| `skills/usable-by-design/design_handoff.py` | Drafts a mock-up brief from the spec and checks a mock-up against it. Tests: `python3 skills/usable-by-design/test_design_handoff.py` |
| `docs/TELEMETRY.md` | The run-record convention every skill follows |

The board's reality sweep (`tools/dev-board/sweep.py`) is written per project, because it reads that project's code host, deploys and tests; the `dev-board` skill says what it must do.

## Installing on any machine or account

**Every repo on this machine** (copies each skill folder, scripts included, into `~/.claude/skills/`):

```bash
git clone https://github.com/SynSe7en7/agent-skills.git
cd agent-skills
bash install.sh            # all skills
bash install.sh dev-board  # one skill
```

Without cloning (fetches each `SKILL.md` only, so skills that ship scripts still need the clone):

```bash
curl -sL https://raw.githubusercontent.com/SynSe7en7/agent-skills/main/install.sh | bash -s -- remote
```

**One repo only:** copy the skill folders into that repo's `.claude/skills/`.

**Your account (every project and session, web and desktop included):** save each skill from its `SKILL.md` to your account's skills. Copy `wfctl.py`, the templates or `conductor.py` into a project only when a skill asks for them.

**Uninstall:** `rm -rf ~/.claude/skills/<name>`.

## Adding a skill

1. Create `skills/<name>/SKILL.md` with `name` and `description` frontmatter, plus any scripts the skill needs in the same folder.
2. Run `bash install.sh <name>` to install it locally, and add it to `REMOTE_SKILLS` in `install.sh`.
3. Commit and push, then save it to your account if you want it there too.

## Rules for changing a skill

- Keep it stand-alone: no project, client, person or data names inside a skill. A dependency on another skill is allowed only by design, stated in a "Requires" line.
- Code computes every number; a model only reads text and drafts. Never estimate tokens or cost.
- Keep the human near the loop, not in it: hard stops only for Stop, a spend or time cap, and steps that can't be undone, reach people or systems outside the build, or spend money. Everything else is decide, log and continue.

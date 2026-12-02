---
name: "usable-by-design"
description: "Plan a tool's UI for busy, untrained first-time users before the build (spec with usability done-tests, Mobbin references), hand a product spec to Claude Design as a mock-up brief and check the mock-up against it by code, then test the build as that user and rank fixes."
---

# Usable by design

The goal of any build is a thing that **works and that a wide, low-skill audience can use** without training. This skill puts the design effort where it pays: heavily into the plan, so the builder can work freely toward clear targets, and then into a hard usability test of what was built. It does not run during the build.

Three modes:

- **Plan** (before the build): decide who uses it, for what, where, and what "usable" means here. Ends in `05-ui-spec.md`, whose core is a short list of usability done-tests.
- **Design hand-off** (after the product spec, before the build): turn the spec into a brief for a mock-up in Claude Design, the fewest screens that let this audience do the job, each in every state it can be in, then check the mock-up against the brief by code. Ends in `design-brief.json` / `.md`, the mock-up, and `checks/design-check.json`.
- **Review** (in QA, after a working build exists): use the thing the way a first-time user would, check it against those done-tests, and list every place a person would get stuck, misread or distrust it, with the fix, most serious first. Ends in `ux-review.md`.

Works on any product, for any audience. Needs no other skill and no connector; design hand-off mode reads a `product-spec.json` (from the `product-spec` skill) when there is one, and works from a plain spec otherwise. The code for design hand-off mode is `design_handoff.py` in this folder (standard-library Python). Tests: `python3 test_design_handoff.py`.

## How to work

Goal-first. The spec states outcomes and tests, not a component list; the builder chooses how. Keep each mode to what changes the result. If a section below doesn't apply, skip it and say so in one line. No invented facts: anything about the users that nobody said and no data shows is marked `[Assumption]` and listed as a question for whoever can answer it.

## Short form (when the whole job is small)

Say "short form". In plan mode, skip the reference-pattern search and write only the user and job line, the ten-second moment, the key states, the second visit and four or five done-tests, into the build plan or a half-page `05-ui-spec.md` (it says `Form: short`). In design hand-off mode, cut the brief to the main screen (its normal state plus each fallback state with exact text) and the form, if there is one, before drawing; the check then covers just those. Keep review mode, cut to 5 to 10 minutes: screenshots of the main screen and the second-visit flow, a cold look by a second model, and the done-tests.

## Plan mode

### Inputs

Read whatever exists; ask only for what's missing and matters.

- Scope or brief: `03-ai-scope.md` and `04-decision-brief.md` from a discovery sprint if present (same folder, default `./discovery/`), otherwise the spec, issue or plain description the person gives.
- Who the users are: from the brief, interviews, or the person. In relay mode (the person is interviewing a stakeholder or persona), hand them the 3-4 questions below and take the answers back.
- Sample data, if any: real or realistic rows let you plan for long names, empty fields and ugly cases instead of tidy ones.

Questions worth asking (pick the ones the inputs don't answer):
1. Who opens this, how often, and what were they doing just before?
2. What do they do today instead, and in what tool? (Their words for things come from here.)
3. What decision or action should they leave with, and what happens if they get it wrong?
4. What device and setting: desk, phone, on the move, shared screen, hands busy?

### Work out

1. **The user and the job, in their words.** One or two sentences: "<role> opens this when <trigger> to <job>, and is done when <outcome>." Note the skill level to assume. Default: busy, not technical, first time, no training, will not read instructions.
2. **Where it should live.** The best interface may not be a new app: an email, a row in a sheet they already use, a message in their chat tool, a printout, a link inside an existing system. Pick the place with the least new habit to form. If a new screen is still right, say why.
3. **The ten-second moment.** The one screen or message that must be understood at a glance: what it is, what needs attention, what to do first. Everything else is secondary.
4. **The words.** A short glossary: the user's term for each thing, and the internal or technical term it replaces. No jargon, codes or internal ids on the primary screen, unless they are the users' own working words (a code the users say out loud every day stays).
5. **The states that matter.** For the main screen: first use / empty, loading, normal, error, partial or stale data, uncertain (the system isn't sure), and needs a person. For each, one line on what the user sees and can do. Uncertain and needs-a-person states are where trust is won or lost; never show a guess as a fact.
6. **Trust.** Every number and verdict on screen can say where it came from in one step (a source, a date, a "why"). Anything the system decided gets a way to disagree or hand it to a person.
7. **Reach.** Who is excluded if this is mouse-only, desktop-only, colour-only, or English-only? Keep what the audience needs (often: keyboard, phone width, readable contrast, plain language); drop what it doesn't.
8. **Reference patterns** (see below): two or three real products that solve the closest problem well, and what to borrow.
9. **The second visit** (if it is used more than once). The tool has to earn its place on the next use, not only today. Say how new data gets in without the builder (who adds it, how, and how often), what is kept from last time (decisions the person made, overrides, links they confirmed, notes) so nothing is re-done, what changed since the last visit, and how results get back into the system the person already works in. If the answer is "the builder re-runs a script", say so plainly as a gap.

### Reference patterns (Mobbin, if connected)

Search for the closest *concrete* screen or flow, not the abstract idea: "alert list with severity", "calendar day view", "document review side by side", "approval queue", "error state with retry". Search 2-4 times with different concrete phrasings, for the platform the user will be on (web or ios). Look at the images, not just the app names; generic or abstract queries return weak matches.

For each pattern kept (two or three, not more): link to it, name what to borrow and why it fits this user, and what not to copy (density, features the user doesn't need). Borrow structure and behaviour, never another product's brand, look or text.

**Without Mobbin:** describe the same two or three patterns from well-known products or published design systems, say they are from memory and unverified, and skip links. You lose current, real screenshots of how others solved it; the plan still works.

### The done-tests (the core of the hand-off)

Write 5-8 tests, each one a pass/fail check that someone who didn't write the code could run. Make them specific to this tool. Typical shapes, adapt or replace:

- A first-time user, given only the job in one sentence, completes the main task with no instructions in under <N> minutes `[Estimate]`.
- Shown the main screen for ten seconds, a new user can say what it is for and what to do first.
- Every number and verdict on screen shows, or opens in one step, where it came from.
- Every uncertain or needs-a-person case looks different from a confident one, and says who to hand it to.
- Empty, error and stale-data states each tell the user what happened and what to do next.
- No screen needs documentation, a tooltip tour or an acronym to understand.
- Works by keyboard alone and at phone width (only if the audience needs it).
- The user's words from the glossary are the words on screen.
- On a second visit, new data is there without the builder (it arrives by itself, or the user loads it in under a minute), sees what changed since last time, and no decision they already made has to be made again.
- For a tool that routes items to people: on real records, the share of items sent to a person stays under a ceiling agreed with the owner (write the number in the spec), so the tool cuts their work rather than moving it.

### Output: `05-ui-spec.md`

Save beside the discovery files (default `./discovery/`), or where the person says. Keep it to about one page.

```markdown
# 05 UI spec
Project: <name> | Date: <date> | Builds on: 03 (yes/no), 04 (yes/no)

## User and job
<role> opens this when <trigger> to <job>; done when <outcome>. Assume: <skill level, device, setting>.

## Where it lives
<choice and the one-line reason; alternatives considered>

## The ten-second moment
<what the main screen or message must make obvious>

## Words
| On screen | Replaces |

## States
| State | What the user sees | What they can do |

## The second visit
- New data in, without the builder: <who, how, under a minute>
- Kept from last time: <decisions, overrides, notes>
- What changed since last time: <how it is shown>
- Hand-off ceiling: <largest share of items sent to a person that the owner accepts>

## Reference patterns
- <app / screen, link> - borrow <x> because <y>; don't copy <z>

## Done-tests
1. ...

## Assumptions and open questions
- [Assumption] ... (who can confirm)
```

Show the person the user/job line, the ten-second moment and the done-tests, and get a yes. That's the only stop in plan mode. Then hand the spec to the builder: it builds toward the done-tests however it sees fit.

## Design hand-off mode

Runs after the product spec is agreed and before the system architecture (order: spec -> mock-up -> architecture -> build), so the architecture is designed for what people will actually see. The point is to see the solution before anyone builds it, cheaply, and to make sure what is drawn is what the spec says: every screen the job needs, every state it can be in, the user's words, and nothing extra. Simple is the bar: the fewest screens and controls that let this audience do the job.

### What Claude Design is and how to reach it

Checked against the product's own pages and the tools in a live session (December 2026); recheck if this section is more than a few months old.

- **Where it lives.** Claude Design works inside Claude: in any Claude conversation (Claude Code included) and from the Artifacts area under Design. The old standalone site at claude.ai/design stays open until 14 December 2026, then closes; design systems kept there move into Claude from a banner on the Design tab. *Confirmed* (product page, and the session's design-sync tool description).
- **What it accepts.** A written brief; images; documents (DOCX, PPTX, XLSX); a codebase to read; a web capture of a live site; and design systems built from a repository, design files or uploads. *Confirmed* (launch post and product page).
- **What it makes.** A canvas of artboards, one per screen or state, static or clickable, with notes on the canvas. Exports: PDF, PPTX, standalone HTML (one artboard, the whole prototype, or a zip), PNG, an internal share link (private by default; view, comment or edit), sends to apps such as Canva, and a hand-off bundle for Claude Code to build from. *Confirmed* (product page and tutorial).
- **Cost.** It counts against the plan's normal usage, and a full design uses more than a chat message. Ask for the states you need, not variations you won't use.
- **In an agent session with the Artifact tool**, the mock-up is made from the core "Design" Artifact type (`quickstart` with intent `design`). Each artboard is one `project/<name>.dc.html` file listed in `project/canvas.json` with a frame and an optional `title`; the first artboard must be named `Main.dc.html`. *Confirmed* by making one. That artboard and title naming is what the check below reads.
- *Inferred, not tested:* that an HTML export from the app keeps the same visible text as the artboards (the check reads either), and that the designer follows the naming asked for (the check also matches on titles, and reports anything it cannot place).

### Steps

1. **Inputs.** `product-spec.json` (from `product-spec`: its screens, users, failure cases with the exact text a user sees, requirements and cut list) and `05-ui-spec.md` from plan mode if it ran (words, ten-second moment, usability done-tests). No `05-ui-spec.md`? Run plan mode's short form first; the brief needs the user's words and the ten-second moment.
2. **Draft the brief from code:**
   `python3 design_handoff.py brief --spec discovery/product-spec.json --ui-spec discovery/05-ui-spec.md --out discovery/design-brief.json`.
   It makes one screen per spec screen with the release-1 features it serves and its user's device, gives forms their states (normal, error, done) and other screens theirs (empty, loading, normal, error), adds a needs-a-person state only when the spec sends work to a person, adds each degraded state with its exact text (from the spec's failure cases, written `badge: <words>` or `banner: <words>`), marks a screen that serves nothing another screen doesn't (`merge_note`: merge it, or clear the note if it must stay apart), and carries words, trust cues, the spec's requirements as limits (keep only those that shape the screen) and the cut list. A spec with no screens gets one placeholder screen and a note to add screens to the spec first.
3. **Fill the gaps** (each `TODO`): for each screen, what it must show (exact labels, in the user's words) and its only actions; the sample content to draw with, taken from the spec's sample data, including one long name and one awkward value. Missing sample facts stay as `[PLACEHOLDER]`, never made up. First principles: merge any screen that serves no feature into the one it wraps; question every action beyond the one the job needs; static unless a flow can't be judged without clicking.
4. **Lint it:** `python3 design_handoff.py lint discovery/design-brief.json --spec discovery/product-spec.json`. Blockers: an unfilled `TODO`, an unknown feature, a spec changed since the brief was drafted. Majors: a screen with no empty, error or normal state; a screen that serves no feature; a release-1 feature on no screen; a screen naming a word the audience doesn't use. Minor: an open `merge_note`.
5. **Render it and make the mock-up:** `python3 design_handoff.py render discovery/design-brief.json --out discovery/design-brief.md`. Give the page to Claude Design as the brief: paste it into a Claude conversation and ask for a design (attach `product-spec.md` and any screenshots of the tools the users already use), or in an agent session start a Design canvas and draw it to the brief. Ask for one artboard per screen and state, named `<screen id>-<state key>`, and the design decisions in a note on the canvas. Use the team's design system if one exists; otherwise a plain, high-contrast look.
6. **Check the mock-up against the brief:** get the files (in an agent session, `read` the canvas's `project/canvas.json` and every `project/*.dc.html` with `paths`; from the app, export the prototype as HTML and unzip it), then
   `python3 design_handoff.py check discovery/design-brief.json --mockup <folder> --report checks/design-check.json`.
   Blockers: a screen state with no artboard; a fallback banner or badge without its exact text. Majors: a must-show label or action missing; an artboard the brief doesn't ask for (an extra screen); filler text; a word the audience doesn't use. Minors: placeholders left for missing facts, more controls than the actions need, an image without alt text, a clickable div. Exit 0 means no blocker.
7. **Look at it too.** The check reads text; it can't judge layout, hierarchy or whether the ten-second moment works. Run review mode's cold look on the mock-up's main screen (a model that hasn't seen the spec, given only a picture and the user's role), and check the usability done-tests that can be judged from a picture. Fix, re-check, then show the person the mock-up link with the check result and any placeholder facts still open.
8. **Hand on.** Once the person approves the mock-up, `system-architecture` reads the spec, this brief and the canvas, and designs the system to deliver exactly these screens and states. If the mock-up shows the spec is wrong (a missing state, a screen nobody needs), change the spec first, then redraft the brief.

### Output: `design-brief.json` (schema `design-brief/1`)

```json
{"schema": "design-brief/1", "project": "", "date": "", "version": 1,
 "builds_on": {"spec": {"path": "", "sha256": ""}, "ui_spec": ""},
 "audience": {"who": "", "skill_level": "", "device": "", "how_many": "", "setting": ""},
 "job": "", "ten_second_moment": "", "fidelity": "static|clickable", "design_system": null,
 "words": [{"on_screen": "", "replaces": ""}],
 "screens": [{"id": "S1", "name": "", "kind": "form|view|message", "runs_on": "", "purpose": "", "serves": ["F1"],
   "must_show": [""], "actions": [""], "states": [{"key": "normal", "what_user_sees": "", "exact_text": null}]}],
 "flow": ["S1", "S2"], "sample_content": [""], "trust_cues": [""], "limits": [""], "not_in_scope": [""],
 "usability_done_tests": [""], "artboard_naming": "<screen id>-<state key>"}
```

`checks/design-check.json` holds `ok`, `required`, `covered`, per-state coverage with the artboards found, and every finding, so a build pipeline can gate on it.

## Review mode

Run on a working build, as late as possible but with time left to fix. Inputs: the running thing (URL, file, app, or the email/sheet/message it produces), `05-ui-spec.md` if it exists, and realistic data. With no spec, write the user/job line and five done-tests from what you can see, mark them as inferred, and continue.

### Test it as the user

1. **Cold look.** Give a model that has not seen the code or the spec (a different model from the builder if one is available) only a screenshot of the main screen and the user's role. Ask: what is this for, what needs attention, what would you do first, what don't you trust? Compare its answers to the ten-second moment.
2. **Do the job.** Play the user (or have that second model play them, given only the persona and the job in one sentence) and complete the main task in the real thing: click, type, wait. Use a real browser where there is one (for example Playwright: screenshots at desktop and phone width, keyboard-only pass). Note every hesitation, wrong turn, misread word, dead end and moment of doubt, with a screenshot.
3. **Break it gently.** Empty data, one bad row, a slow or failed load, a very long name, an uncertain case. Does each state tell the user what happened and what to do?
4. **Run the done-tests.** Each one: pass or fail, with the evidence (screenshot, step, quote).

A persona model is a stand-in, not a user. Say so in the report, and if a real person from the audience can try it for five minutes, that beats everything above.

### Findings

One list, most serious first:

- **Blocker** - the user cannot finish the job, or would act on something wrong.
- **Major** - they finish but get confused, slowed or doubtful; or a done-test fails.
- **Minor** - polish.

Each finding: where (screen and step), what the user experienced, why (one line), and the specific fix. Cap at the 10 that matter most; list the rest as one-liners. Fix ideas change the UI, not the user ("rename X to Y", "show the source under the number"), and don't add features outside the spec; those go to a "Parked" list.

### Output: `ux-review.md` (and `ux-review.json`)

Save beside the build's other check reports (for example `checks/`), or where the person says.

```markdown
# UX review
Build: <version/commit/link> | Date: <date> | Spec: 05-ui-spec.md (yes/inferred)
Tested by: <who/which model played the user; real users: yes/no>

## Done-tests
| # | Test | Result | Evidence |

## Findings
1. [Blocker] <where> - <what happened> - Fix: <...>

## What works (keep it)
## Parked
```

Also write `ux-review.json` as `{"done_tests": [{"id": 1, "result": "pass|fail"}], "findings": [{"severity": "blocker|major|minor", "where": "...", "fix": "...", "status": "open|fixed"}]}` so a build pipeline can gate on it. Gate rule: no open blocker and no failed done-test. A one-line gate command:

```bash
python3 -c "import json,sys;r=json.load(open('checks/ux-review.json'));sys.exit(any(f['severity']=='blocker' and f['status']=='open' for f in r['findings']) or any(t['result']=='fail' for t in r['done_tests']))"
```

After fixes, re-run only the failed tests and the affected findings, and update their status.

## Fit with other skills (all optional)

- **Discovery suite:** plan mode reads `03-ai-scope.md` / `04-decision-brief.md` and writes `05-ui-spec.md` in the same folder.
- **`product-spec`:** design hand-off mode reads its `product-spec.json` (features, failure cases, cut list) and plan mode's done-tests become its `manual` or `review` acceptance tests.
- **`system-architecture`:** comes after the approved mock-up. It reads this brief, and its check confirms every screen has a part that draws it and every fallback state's exact text is what the system shows.
- **Build conductor:** takes `05-ui-spec.md` as an input, turns its done-tests into ticket done-tests, and runs review mode as a gate (`ux-review`) with the command above, through its review role.
- **General design skills**, where available: `ux-copy` for the wording pass, `accessibility-review` for a full accessibility audit, `design-critique` for visual polish, `design-handoff` if a designer's spec is needed, `user-research` for planning real-user sessions. Call them; don't redo their work here.
- **output-check:** owns "every fact on screen has a source" at the data level; review mode checks only that the user can see it.

## Telemetry

At the end of each use, append one run record to `.skill-runs/runs.jsonl` following the skill telemetry convention: skill name, start and end time, outcome, every gate with pass/fail counts from code (in design hand-off mode, the brief lint and the mock-up check: states required and covered, blockers; in review mode, the done-tests and open blockers), every item handed to a person with the reason, and output paths. Add model, session, tokens and cost only when the runner reports them, marking where they came from; otherwise leave them `null`. Never estimate them. If a dev board with a `skill_runs` collection exists, write the same record there too. Logging never blocks or changes the work.

## Done when

- **Plan:** the person agreed the user/job line, the ten-second moment and 5-8 done-tests, and `05-ui-spec.md` is saved.
- **Design hand-off:** the brief lints clean, the mock-up check exits 0 with every required screen state drawn, the cold look is done, and the person has the mock-up link with any open placeholder facts.
- **Review:** every done-test has a result with evidence, findings are ranked with a fix each, `ux-review.md` and `.json` are saved, and the report says who played the user.
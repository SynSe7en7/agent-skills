# /scaffold — Project Scaffolding Skill

## Purpose
Bootstrap a new project with the full agentic development structure: CLAUDE.md, skills, rules, agents, persistent memory. Works for ANY project type — web apps, mobile apps, AI agents, APIs, etc.

## Invocation
```
/scaffold
/scaffold <project-name>
```

## Workflow

### Phase 1: Interview (5–8 questions)
Before creating anything, gather project context. Adapt questions to the project type.

**Always ask:**
1. **Project name and one-sentence purpose** — What is this and who is it for?
2. **Stack** — What languages, frameworks, and infrastructure? (Suggest based on project type if they're unsure)
3. **Modules/features** — What are the major pieces? Will they ship independently?
4. **Team** — Solo dev, small team, or larger? Who reviews/approves?
5. **Deployment** — Where does this run? (Vercel, AWS, App Store, etc.)

**Ask if relevant:**
6. **Data layer** — Database? API integrations? External services?
7. **AI integration** — Any AI/ML features? Which providers?
8. **Design** — Existing design system? Brand guidelines?

**Never ask more than 8 questions.** Infer reasonable defaults for anything not covered.

### Phase 2: Confirm Plan
Present a summary of what will be created:
- Project directory name
- CLAUDE.md content outline
- Which skills to include (from the standard set)
- Which rules to create (based on stack)
- Which agents to define
- Module CLAUDE.md files (one per module)

Wait for approval before creating files.

### Phase 3: Scaffold
Create the full project structure. See templates below.

---

## Standard Directory Structure
Adapt this to the project type. Not every project needs every directory.

```
<project>/
├── CLAUDE.md                    # Root agent instructions
├── .gitignore
├── .claude/
│   ├── rules/                   # Path-scoped convention rules
│   │   └── <tech>.md            # One per technology
│   ├── skills/                  # Invocable workflow skills
│   │   ├── spec/SKILL.md
│   │   ├── test/SKILL.md
│   │   ├── build/SKILL.md
│   │   ├── review/SKILL.md
│   │   ├── status/SKILL.md
│   │   └── deploy/SKILL.md
│   └── agents/                  # Agent personality definitions
│       ├── spec-agent.md
│       ├── test-author.md
│       ├── builder.md
│       ├── reviewer.md
│       └── status-agent.md
├── specs/                       # Source of truth for features
├── tests/                       # All test types
├── docs/                        # PRDs, architecture, ADRs
└── <source directories>/        # Varies by project type
```

## Core Skills (Always Include)

### /spec
Challenges requirements, then formalizes into testable specifications.
- Output format depends on project type:
  - **Web/API**: OpenAPI YAML + behavior criteria + SQL data model
  - **Mobile**: Screen specs + behavior criteria + data model
  - **AI Agent**: Prompt specs + behavior criteria + tool definitions
  - **Library**: API surface spec + behavior criteria + type definitions

### /test
Generates tests from approved specs. Test types depend on stack:
- **API projects**: Contract tests + integration tests
- **Frontend projects**: E2E tests (Playwright/Cypress) + component tests
- **Mobile**: E2E tests (Detox/XCTest) + integration tests
- **AI agents**: Evaluation tests + behavior tests
- **All projects**: NO unit tests unless explicitly requested

### /build
Implements code to pass existing tests.
- Pre-flight: verify spec + tests exist
- Build order varies by project type
- NEVER modifies test files
- Runs tests iteratively

### /review
Audits against spec. Reports Passing / Warnings / Blockers.
- Checks: spec compliance, test coverage, security, conventions
- Does NOT fix anything

### /status
Dashboard of current project state.

### /deploy
Pre-deploy checks + deployment. Manual invocation only.

## Optional Skills (Include When Relevant)

### /migrate
Database migration generation. Include when project has a database.

### /preview
Screenshot running features. Include for projects with UI.

### /prompt
AI prompt engineering and evaluation. Include for AI-heavy projects.

---

## Rules Template
Create one rule file per technology in the stack. Rules auto-load when editing files matching their path globs.

```markdown
---
paths:
  - "<glob pattern for this tech>"
---

# <Technology> Rules

## Conventions
<Stack-specific conventions, patterns, anti-patterns>

## File Organization
<Where things go, naming conventions>

## Common Patterns
<Code patterns to follow, with examples>
```

**Common rule files by stack:**
| Stack | Rule Files |
|-------|-----------|
| React/Next.js | `react.md`, `nextjs.md`, `tailwind.md` |
| Angular | `angular.md`, `design-system.md` |
| Swift/iOS | `swift.md`, `swiftui.md`, `xcode.md` |
| Python/FastAPI | `fastapi.md`, `python.md` |
| Node/Express | `node.md`, `express.md` |
| Supabase | `supabase.md` |
| AI/LLM | `ai-patterns.md`, `prompt-engineering.md` |

## Agent Templates

### Spec Agent
Skeptical product thinker. Challenges before formalizing. Adapt output format to project type.

### Test Author
Rigorous and adversarial. Writes failing tests from specs. Adapt test frameworks to stack.

### Builder
Pragmatic implementer. Simplest code that passes tests. Never modifies tests.

### Reviewer
Meticulous auditor. Reports only, never fixes. Checks spec compliance + security + conventions.

### Status Agent
Concise dashboard. Read-only reporting on project state.

### Database Agent (optional)
Conservative migration author. Include when project has a database.

---

## CLAUDE.md Template

```markdown
# <Project Name>

## Project
<One-sentence description>

## Stack
- **<Layer>**: <Technology> (<deployment target>)
- ...

## Development Philosophy

### Spec-Driven Development
1. Every feature starts with a spec in `specs/`
2. Specs are the source of truth
3. Stakeholders review and approve specs before code
4. When requirements change, update spec FIRST, then tests, then code

### Output-Focused Testing
- <Test types relevant to this project>
- NO unit tests (unless explicitly chosen)

### The Testing Golden Rule
**NEVER change a test to match what was built. Fix the code to pass the test.**

### Agent Workflow
\```
/spec → human approves → /test → /build → human reviews → iterate
\```

## Commands
- <dev server command>
- <test command>
- <lint command>
- <build command>

## Project Structure
\```
<directory tree>
\```

## Module Build Order
1. <Module> — <why first>
2. <Module> — <why second>
...
```

## Module CLAUDE.md Template

```markdown
# <Module Name>

## Purpose
<What this module does and who it serves>

## Phase
<Build order priority and dependencies>

## Stakeholders
- **Primary**: <names>
- **Secondary**: <names>

## Key User Flows
1. <Flow> — <description>
...

## Data Model
<Key entities and relationships>

## Testing Focus
<What specifically needs testing in this module>
```

---

## Persistent Memory Template
If the project will span multiple sessions, also create persistent memory:

**Location**: `~/.claude/projects/<project-path-slug>/memory/`

```markdown
# <Project Name> — Agent Memory

## Owner
<Name, role>

## Project Vision
<2-3 sentences>

## Stack
<Bullet list>

## Development Philosophy
<Key principles>

## Modules
<Module list with status>
```

---

## After Scaffolding
1. Initialize git: `git init && git add -A && git commit -m "feat: scaffold project structure"`
2. Suggest the first skill to invoke: usually `/spec <first-module> <first-feature>`
3. Remind: "You can customize any of these files — they're starting points, not rigid templates"

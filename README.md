# Agent Skills

Reusable [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skills for agentic development. Install globally to use across any project.

## Quick Install (All Skills)

```bash
bash install.sh
```

Or install a single skill:

```bash
bash install.sh scaffold
```

## Available Skills

| Skill | Command | Description |
|-------|---------|-------------|
| [scaffold](skills/scaffold/) | `/scaffold` | Bootstrap any new project with full agentic structure: CLAUDE.md, skills, rules, agents, memory |

## What Are Skills?

Skills are reusable workflow instructions for Claude Code. When you type `/scaffold` in any Claude Code session, the agent reads the `SKILL.md` file and follows its instructions — interviewing you about the project, then generating a complete project structure.

Skills live at `~/.claude/skills/<name>/SKILL.md` (global, available everywhere) or `<project>/.claude/skills/<name>/SKILL.md` (project-scoped).

## How It Works

```
~/.claude/
└── skills/
    └── scaffold/
        └── SKILL.md    ← Claude reads this when you type /scaffold
```

The install script copies skills from this repo into your `~/.claude/skills/` directory. That's it — no dependencies, no build step, just markdown files.

## Adding New Skills

1. Create a directory under `skills/` with your skill name
2. Add a `SKILL.md` file with the skill instructions
3. Run `bash install.sh <skill-name>` to install locally
4. Commit and push so it's available on other machines

### Skill File Format

```markdown
# /skill-name — Short Description

## Purpose
What this skill does.

## Invocation
\`\`\`
/skill-name
/skill-name <args>
\`\`\`

## Workflow
Step-by-step instructions for the agent.
```

## Installing on a New Machine

```bash
git clone https://github.com/SynSe7en7/agent-skills.git
cd agent-skills
bash install.sh
```

Or without cloning:

```bash
curl -sL https://raw.githubusercontent.com/SynSe7en7/agent-skills/main/install.sh | bash -s -- remote
```

## Uninstall

```bash
# Remove a specific skill
rm -rf ~/.claude/skills/scaffold

# Remove all skills installed from this repo
bash uninstall.sh
```

# Skills check

`check_skills.py` compares the skills installed on a machine with the copies in this repo and prints one line per skill: current, out of date, missing, or not in the repo. It never blocks work unless you pass `--strict`.

```bash
python3 tools/check-skills/check_skills.py                       # all repo skills, in ~/.claude/skills
python3 tools/check-skills/check_skills.py --need grill-me-80-20,build-conductor
python3 tools/check-skills/check_skills.py --installed <folder>  # e.g. a cloud session's synced account copies
```

## Run it at the start of every Claude Code session (Mac)

Add this to `~/.claude/settings.json` (merge into any existing `hooks` block). It prints the check at start-up and never stops the session:

```json
{
  "hooks": {
    "SessionStart": [
      {"hooks": [{"type": "command",
                  "command": "python3 ~/Dev/agent-skills/tools/check-skills/check_skills.py || true"}]}
    ]
  }
}
```

## What it can and can't see

- It reads skill folders on disk. On the Mac that is `~/.claude/skills`. In a cloud session the account's saved skills appear as a synced folder, which you pass with `--installed`.
- It cannot read the account's skills settings page or turn skills on or off. An agent with a skills-listing tool can list the account's skills and their on/off state; the dev board's Skills tab shows that list.
- "Out of date" means the text differs from the repo. The repo is the versioned source, so check which side is newer before re-uploading.

#!/usr/bin/env python3
"""Check that the skills a piece of work needs are installed and current.

Compares each installed skill folder with the copy in this repo: SKILL.md by meaning, and every
other file the skill ships (scripts, examples) byte for byte. Prints one plain line per skill: current, out of date, missing, or not in the repo.
Never blocks: exits 0 unless --strict is given and a needed skill is missing or out of date.

Usage:
  python3 check_skills.py                              # check every repo skill in ~/.claude/skills
  python3 check_skills.py --need grill-me-80-20,build-conductor
  python3 check_skills.py --installed <dir>            # another skills folder (e.g. a synced account copy)
  python3 check_skills.py --json                       # machine-readable result
  python3 check_skills.py --skill-md-only              # ignore scripts (a remote install has only some)
"""
import argparse, hashlib, json, os, re, sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

def norm(text):
    # Compare meaning, not formatting: drop blank lines, trailing spaces and frontmatter quotes.
    lines = []
    for line in text.splitlines():
        line = line.rstrip()
        if not line:
            continue
        m = re.match(r'^(name|description):\s*"(.*)"$', line)
        if m:
            line = f"{m.group(1)}: {m.group(2)}"
        lines.append(line)
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()

SKIP_DIRS = {"__pycache__", ".pytest_cache", ".skill-runs"}


def skill_files(folder):
    """Every file a skill ships, as paths relative to its folder (SKILL.md, scripts, examples)."""
    out = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for f in files:
            if f.endswith((".pyc", ".pyo")) or f.startswith("."):
                continue
            out.append(os.path.relpath(os.path.join(root, f), folder).replace(os.sep, "/"))
    return sorted(out)


def file_hash(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installed", default=os.path.expanduser("~/.claude/skills"))
    ap.add_argument("--need", default="", help="comma-separated skill names; default: every skill in the repo")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit 1 if a needed skill is missing or out of date")
    ap.add_argument("--skill-md-only", action="store_true",
                    help="compare SKILL.md only (for a copy that holds no scripts, such as a remote install)")
    a = ap.parse_args()

    repo_skills = sorted(d for d in os.listdir(os.path.join(REPO, "skills"))
                         if os.path.isfile(os.path.join(REPO, "skills", d, "SKILL.md")))
    need = [s.strip() for s in a.need.split(",") if s.strip()] or repo_skills
    rows = []
    for name in need:
        want = read(os.path.join(REPO, "skills", name, "SKILL.md"))
        have = read(os.path.join(a.installed, name, "SKILL.md"))
        if want is None and have is None:
            state = "unknown"      # not in the repo and not installed
        elif want is None:
            state = "not_in_repo"  # installed, but the repo has no copy to compare with
        elif have is None:
            state = "missing"
        elif norm(want) != norm(have):
            state = "out_of_date"
        else:
            state = "current"
        differs = []
        if state == "current" and not a.skill_md_only:
            src = os.path.join(REPO, "skills", name)
            dst = os.path.join(a.installed, name)
            for rel in skill_files(src):
                if rel == "SKILL.md":
                    continue
                d = os.path.join(dst, rel)
                if not os.path.isfile(d) or file_hash(d) != file_hash(os.path.join(src, rel)):
                    differs.append(rel)
            if differs:
                state = "out_of_date"
        row = {"skill": name, "state": state}
        if differs:
            row["files_differ"] = differs
        rows.append(row)

    bad = [r for r in rows if r["state"] in ("missing", "out_of_date", "unknown")]
    if a.json:
        print(json.dumps({"installed": a.installed, "checked": len(rows), "problems": len(bad), "skills": rows}))
    else:
        words = {"current": "current", "out_of_date": "OUT OF DATE (repo has a newer or different version)",
                 "missing": "MISSING", "not_in_repo": "installed, no repo copy to compare",
                 "unknown": "UNKNOWN (not installed and not in the repo)"}
        print(f"Skills check: {len(rows)} checked in {a.installed}, {len(bad)} need attention")
        for r in rows:
            extra = f" (files differ: {', '.join(r['files_differ'][:5])})" if r.get("files_differ") else ""
            print(f"  {r['skill']}: {words[r['state']]}{extra}")
        if bad:
            print("Fix: run install.sh from the repo for this machine; for the account, delete and re-upload the skill's zip.")
    return 1 if (a.strict and bad) else 0

if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Check that the skills a piece of work needs are installed and current.

Compares each installed skill folder with the copy in this repo (skills/<name>/SKILL.md, plus any
scripts or examples the skill ships)
and prints one plain line per skill: current, out of date, missing, or not in the repo.
Never blocks: exits 0 unless --strict is given and a needed skill is missing or out of date.

Usage:
  python3 check_skills.py                              # check every repo skill in ~/.claude/skills
  python3 check_skills.py --need grill-me-80-20,build-conductor
  python3 check_skills.py --installed <dir>            # another skills folder (e.g. a synced account copy)
  python3 check_skills.py --json                       # machine-readable result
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

def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None

def read_bytes(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None

def stale_files(name, installed):
    # Skills that ship scripts or examples: every other file in the repo folder must match too.
    src = os.path.join(REPO, "skills", name)
    out = []
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            if f == "SKILL.md" or f.endswith(".pyc"):
                continue
            rel = os.path.relpath(os.path.join(root, f), src)
            if read_bytes(os.path.join(src, rel)) != read_bytes(os.path.join(installed, name, rel)):
                out.append(rel)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--installed", default=os.path.expanduser("~/.claude/skills"))
    ap.add_argument("--need", default="", help="comma-separated skill names; default: every skill in the repo")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit 1 if a needed skill is missing or out of date")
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
        elif norm(want) == norm(have) and not stale_files(name, a.installed):
            state = "current"
        else:
            state = "out_of_date"
        rows.append({"skill": name, "state": state})

    bad = [r for r in rows if r["state"] in ("missing", "out_of_date", "unknown")]
    if a.json:
        print(json.dumps({"installed": a.installed, "checked": len(rows), "problems": len(bad), "skills": rows}))
    else:
        words = {"current": "current", "out_of_date": "OUT OF DATE (repo has a newer or different version)",
                 "missing": "MISSING", "not_in_repo": "installed, no repo copy to compare",
                 "unknown": "UNKNOWN (not installed and not in the repo)"}
        print(f"Skills check: {len(rows)} checked in {a.installed}, {len(bad)} need attention")
        for r in rows:
            print(f"  {r['skill']}: {words[r['state']]}")
        if bad:
            print("Fix: run install.sh from the repo for this machine; for the account, delete and re-upload the skill's zip.")
    return 1 if (a.strict and bad) else 0

if __name__ == "__main__":
    sys.exit(main())

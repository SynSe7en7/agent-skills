#!/usr/bin/env bash
# ============================================================
# Install agent skills
#
# Usage:
#   bash install.sh              # Install all skills
#   bash install.sh scaffold     # Install a specific skill
#   bash install.sh remote       # Install all from GitHub (no clone needed)
# ============================================================

set -e

REPO_URL="https://raw.githubusercontent.com/SynSe7en7/agent-skills/main"
SKILLS_DIR="$HOME/.claude/skills"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Remote install mode (curl | bash -s -- remote)
if [ "${1}" = "remote" ]; then
  echo "🌐 Remote install mode — downloading from GitHub..."
  TMPDIR=$(mktemp -d)
  trap "rm -rf $TMPDIR" EXIT

  # Skill list (remote mode fetches SKILL.md and each skill's main script; clone the repo for examples and tests)
  REMOTE_SKILLS=("adversarial-reviewer" "bold-bet-brief" "build-conductor" "constraint-mapper" "data-intake-check" "dev-board" "dev-board-architecture" "evidence-harness" "grill-me-80-20" "jev-decisions" "output-check" "product-spec" "scaffold" "security-reviewer" "simplify-before-ai" "system-architecture" "usable-by-design")

  # Scripts a skill imports or runs (worked examples and their tests need the clone)
  remote_extras() {
    case "$1" in
      build-conductor) echo "conductor.py" ;;
      jev-decisions)   echo "jev_decisions.py" ;;
      product-spec)    echo "spec_check.py" ;;
      system-architecture) echo "arch_check.py" ;;
      usable-by-design) echo "design_handoff.py" ;;
    esac
  }

  for skill in "${REMOTE_SKILLS[@]}"; do
    echo "  📥 Downloading $skill..."
    mkdir -p "$SKILLS_DIR/$skill"
    curl -sL "$REPO_URL/skills/$skill/SKILL.md" -o "$SKILLS_DIR/$skill/SKILL.md"
    for extra in $(remote_extras "$skill"); do
      curl -sL "$REPO_URL/skills/$skill/$extra" -o "$SKILLS_DIR/$skill/$extra"
    done
    echo "  ✅ Installed /$(basename $skill)"
  done

  echo ""
  echo "✅ All skills installed to $SKILLS_DIR"
  exit 0
fi

# Local install mode
if [ ! -d "$SCRIPT_DIR/skills" ]; then
  echo "❌ Error: skills/ directory not found. Run this from the agent-skills repo root."
  exit 1
fi

install_skill() {
  local skill_name="$1"
  local source="$SCRIPT_DIR/skills/$skill_name"

  if [ ! -d "$source" ]; then
    echo "❌ Skill not found: $skill_name"
    echo "   Available skills:"
    ls -1 "$SCRIPT_DIR/skills/" 2>/dev/null | sed 's/^/     /'
    exit 1
  fi

  echo "  📦 Installing /$skill_name..."
  mkdir -p "$SKILLS_DIR/$skill_name"
  cp -R "$source/." "$SKILLS_DIR/$skill_name/"
  echo "  ✅ Installed /$skill_name"
}

echo "🔧 Installing agent skills to $SKILLS_DIR"
echo ""

if [ -n "$1" ]; then
  # Install specific skill
  install_skill "$1"
else
  # Install all skills
  for skill_dir in "$SCRIPT_DIR/skills"/*/; do
    skill_name=$(basename "$skill_dir")
    install_skill "$skill_name"
  done
fi

echo ""
echo "✅ Done! Skills are available in every project."
echo "   Open any project and type the skill command (e.g., /scaffold)"
echo ""

# Put the call logger on the path, so any new folder can run `callog init`
if [ -z "$1" ] && [ -f "$SCRIPT_DIR/tools/callog/callog.py" ]; then
  mkdir -p "$HOME/.local/share/callog" "$HOME/.local/bin"
  cp "$SCRIPT_DIR/tools/callog/callog.py" "$SCRIPT_DIR/tools/callog/DECISION-TRAIL.md" "$HOME/.local/share/callog/"
  chmod +x "$HOME/.local/share/callog/callog.py"
  ln -sf "$HOME/.local/share/callog/callog.py" "$HOME/.local/bin/callog"
  echo "  ✅ Installed callog (call logger) to ~/.local/bin/callog"
  case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo "  ⚠️  Add ~/.local/bin to PATH to run callog by name";; esac
  echo ""
fi

# Report what is installed and whether it matches this repo (never blocks)
if [ -f "$SCRIPT_DIR/tools/check-skills/check_skills.py" ]; then
  python3 "$SCRIPT_DIR/tools/check-skills/check_skills.py" || true
fi

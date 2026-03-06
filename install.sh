#!/usr/bin/env bash
# ============================================================
# Install Agent Skills for Claude Code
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

  # Download skill list (just scaffold for now, add more as they're created)
  REMOTE_SKILLS=("scaffold")

  for skill in "${REMOTE_SKILLS[@]}"; do
    echo "  📥 Downloading $skill..."
    mkdir -p "$SKILLS_DIR/$skill"
    curl -sL "$REPO_URL/skills/$skill/SKILL.md" -o "$SKILLS_DIR/$skill/SKILL.md"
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
  cp "$source/SKILL.md" "$SKILLS_DIR/$skill_name/SKILL.md"
  echo "  ✅ Installed /$skill_name"
}

echo "🔧 Installing Claude Code skills to $SKILLS_DIR"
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
echo "✅ Done! Skills are available globally in Claude Code."
echo "   Open any project and type the skill command (e.g., /scaffold)"
echo ""

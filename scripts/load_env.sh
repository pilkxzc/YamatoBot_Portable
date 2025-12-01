#!/usr/bin/env bash
# load_env.sh — copy ~/.yamato_env into project .env safely (Linux / macOS)
# Usage:
#   ./scripts/load_env.sh      # copies $HOME/.yamato_env -> ./ .env
#   ./scripts/load_env.sh -i   # interactively create ~/.yamato_env from .env.example

set -euo pipefail
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HOME_ENV="$HOME/.yamato_env"
TARGET_ENV="$PROJECT_ROOT/.env"
EXAMPLE_ENV="$PROJECT_ROOT/.env.example"

create_interactive() {
  if [ -f "$HOME_ENV" ]; then
    echo "$HOME_ENV already exists. Open it to edit:" && ${EDITOR:-vi} "$HOME_ENV"
    return
  fi
  if [ -f "$EXAMPLE_ENV" ]; then
    echo "Creating $HOME_ENV from $EXAMPLE_ENV (please fill real values)"
    cp "$EXAMPLE_ENV" "$HOME_ENV"
    ${EDITOR:-vi} "$HOME_ENV"
  else
    echo "No $EXAMPLE_ENV found — creating empty $HOME_ENV"
    touch "$HOME_ENV"
    ${EDITOR:-vi} "$HOME_ENV"
  fi
}

if [ "${1:-}" = "-i" ] || [ "${1:-}" = "--init" ]; then
  create_interactive
  exit 0
fi

if [ ! -f "$HOME_ENV" ]; then
  echo "No $HOME_ENV found. Create it interactively with:\n  $0 -i" >&2
  exit 2
fi

# Copy to project .env
cp --preserve=mode,timestamps "$HOME_ENV" "$TARGET_ENV"
chmod 600 "$TARGET_ENV" || true
echo "Copied $HOME_ENV -> $TARGET_ENV"

# Reminder: .env is in .gitignore by default
if git rev-parse --is-inside-work-tree > /dev/null 2>&1; then
  echo ".env is git-ignored by default; it will not be committed."
fi

#!/usr/bin/env bash
# Usage: ./publish_to_github.sh [repo-name]
# Requires git and the GitHub CLI (https://cli.github.com) logged in via `gh auth login`.
set -e
REPO="${1:-student-grade-tracker}"
git init -b main
git add .
git commit -m "Initial commit: Student Grade Tracker"
gh repo create "$REPO" --public --source=. --remote=origin --push
echo "Done! Your repo is live on GitHub."

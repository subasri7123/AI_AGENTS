#!/usr/bin/env bash
# ==============================================================================
# OmniAgent - Automated Git Auto-Sync Engine
# Regularly synchronizes local codebase updates with the remote GitHub repository
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
BRANCH="${GIT_BRANCH:-main}"

cd "$REPO_DIR"

if [ ! -d ".git" ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Error: $REPO_DIR is not a git repository."
    exit 1
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Checking repository status..."
git fetch origin "$BRANCH" 2>/dev/null || true

# Check for uncommitted changes or untracked files
if [ -n "$(git status --porcelain)" ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Local changes detected. Staging modified files..."
    git add -A

    TIMESTAMP=$(date -u '+%Y-%m-%d %H:%M:%S UTC')
    COMMIT_MSG="feat: automated codebase sync [$TIMESTAMP]"
    
    git commit -m "$COMMIT_MSG"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Created commit: $COMMIT_MSG"

    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Pushing commits to origin/$BRANCH..."
    if git push origin "$BRANCH"; then
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] [SUCCESS] Git sync completed successfully."
    else
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] [ERROR] Git push failed. Please verify GitHub SSH key or credentials."
        exit 1
    fi
else
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] No uncommitted changes found. Repository is up-to-date."
fi

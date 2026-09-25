#!/bin/bash
# Pre-commit secret scanning hook
python3 scripts/scan_secrets.py
if [ $? -ne 0 ]; then
    echo "[PRE-COMMIT HOOK BLOCKED] Secrets or credentials detected! Commit aborted."
    exit 1
fi

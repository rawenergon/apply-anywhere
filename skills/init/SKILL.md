---
name: apply-init
description: >-
  Initialize an Apply Anywhere university application workspace (.apply-anywhere/profile.json, targets.csv, applications.db, runs/). Use when the user runs /init or asks to set up Apply Anywhere.
---

# Apply Anywhere — Init (`/init`)

Initialize the student application workspace in the current directory.

## Steps

1. Run `apply-anywhere init` (or if not on PATH, locate `skills/apply-run/scripts/apply_anywhere.py` relative to this skill and run `python <path>/apply_anywhere.py init`).
2. Verify `.apply-anywhere/profile.json`, `.apply-anywhere/targets.csv`, and `.apply-anywhere/applications.db` exist.
3. Tell the user the workspace is ready and offer `/addinfo` next to populate applicant details and documents.

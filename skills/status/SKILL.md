---
name: apply-status
description: >-
  Track application statuses across .apply-anywhere/applications.db and update target states or check verification emails/receipts. Use when the user runs /status or asks about application progress.
---

# Apply Anywhere — Status Tracker (`/status`)

View and update application progress across all tracked universities, including aggregator choice-cap warnings.

## Steps

1. Run `apply-anywhere status` (or `apply-anywhere status --id <target_id> --set <status>`; fallback to `python <plugin_root>/skills/apply-run/scripts/apply_anywhere.py status`). Valid states: `queued`, `in_progress`, `hitl_review`, `submitted`, `admitted`, `rejected`, `withdrawn`.
2. If an email tool (e.g., Gmail CLI) is available and connected, check recent messages for verification PINs, missing-document notices, or admissions decisions.

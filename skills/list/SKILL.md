---
name: apply-list
description: >-
  List, search, and filter global universities and application aggregators by region, language, degree track, fee/waiver eligibility, or status. Use when the user runs /list or asks which universities to apply to.
---

# Apply Anywhere — List Colleges (`/list`)

Browse and filter curated universities and centralized portals from `.apply-anywhere/applications.db`.

## Steps

1. Run `apply-anywhere list --free-only` (or `--region <name>`, `--status <state>`; fallback to `python <plugin_root>/skills/apply-run/scripts/apply_anywhere.py list ...`).
2. Present results in a clear table (`id`, `University`, `Region`, `Portal`, `Fee / Waiver`, `Degree Track`, `Status`).
3. Ask the user to approve specific colleges before drafting or opening any portal.

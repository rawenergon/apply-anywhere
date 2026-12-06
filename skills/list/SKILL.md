---
name: apply-list
description: >-
  List, search, and filter global universities and application aggregators by region, language, degree track, fee/waiver eligibility, or status. Use when the user runs /list or asks which universities to apply to.
---

# Apply Anywhere — List Colleges (`/list`)

Browse, filter, or extend curated universities and centralized portals from `.apply-anywhere/applications.db`.

## Steps

1. Run `apply-anywhere list --free-only` (supports `--region <name>`, `--degree <UG|PG>`, `--aggregator <name>`, `--status <state>`, `--json`; fallback to `python <plugin_root>/skills/apply-run/scripts/apply_anywhere.py list ...`).
2. To add a university outside the 65-entry default catalog, use `apply-anywhere add-target --id <slug> --name "<name>" --country "<country>" --url "<https://...>"`.
3. Present results in a clear table (`id`, `University`, `Region`, `Portal`, `Fee / Waiver`, `Degree`, `Deadline`, `Status`).
4. Ask the user to approve specific colleges before drafting or opening any portal.

---
description: List and filter universities and aggregators to apply to by region, fee/waiver status, degree level, or application status.
argument-hint: "[--free-only] [--region <name>] [--degree <UG|PG>] [--status <state>]"
---

List matching university targets from `.apply-anywhere/applications.db`:

1. Run `apply-anywhere list $ARGUMENTS` (fallback: `python "<PLUGIN_ROOT>/skills/apply-run/scripts/apply_anywhere.py" list $ARGUMENTS`).
2. Format the results as a clean table showing `id`, `University`, `Region`, `Portal`, `Fee / Waiver`, `Degree`, `Deadline`, and `Status`.
3. Ask the user which target(s) they want to draft or apply to before opening any new portal (or use `apply-anywhere add-target` for custom institutions).

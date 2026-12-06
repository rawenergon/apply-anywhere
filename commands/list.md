---
description: List and filter universities and aggregators to apply to by region, fee/waiver status, or application status.
argument-hint: "[--free-only] [--region <name>] [--status <state>]"
---

List matching university targets from `.apply-anywhere/applications.db`:

1. Run `python "<PLUGIN_ROOT>/skills/apply-run/scripts/apply_anywhere.py" list $ARGUMENTS` (default to `--free-only` if the user asks for zero-fee options).
2. Format the results as a clean table showing `id`, `University`, `Region`, `Portal`, `Fee / Waiver`, `Degree Track`, and `Status`.
3. Ask the user which target(s) they want to draft or apply to before opening any new portal.

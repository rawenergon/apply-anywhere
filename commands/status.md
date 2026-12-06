---
description: Show live application status counts across .apply-anywhere/applications.db and check for email PINs/updates if configured.
argument-hint: "[--id <target> --set <status>]"
---

Report or update application progress:

1. Run `apply-anywhere status $ARGUMENTS` (fallback: `python "<PLUGIN_ROOT>/skills/apply-run/scripts/apply_anywhere.py" status $ARGUMENTS`) to show counts by status (`queued`, `in_progress`, `hitl_review`, `submitted`, `admitted`, `rejected`, `withdrawn`), aggregator cap warnings, or update a specific target.
2. If an email tool/CLI (such as Gmail) is connected, optionally search recent messages for verification PINs, missing-document notices, or admission decisions.

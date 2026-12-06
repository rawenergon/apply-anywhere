---
description: Present full college details for approval, then inspect/fill portal drafts while pausing before CAPTCHAs, payments, and final Submit.
argument-hint: "<target-id or portal URL>"
---

Execute an interactive HITL portal run for `$ARGUMENTS`:

1. Present the target college's full details (name, country, portal URL, fee/waiver policy, degree track, and required docs) and confirm user approval first.
2. Run `python "<PLUGIN_ROOT>/skills/apply-run/scripts/apply_anywhere.py" inspect <url> --id <target-id>` (or open in the user's browser) to detect CAPTCHA/payment gates and map fields.
3. Fill ONLY verified deterministic fields into drafts. Stop at CAPTCHA/OTP/payment/certification/Submit gates so the user completes them in the visible browser UI.
4. Update target status via `apply_anywhere.py status --id <target-id> --set hitl_review`.

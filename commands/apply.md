---
description: Present full college details for approval, then inspect/fill portal drafts while pausing before CAPTCHAs, payments, and final Submit.
argument-hint: "<target-id or portal URL>"
---

Execute an interactive HITL portal run for `$ARGUMENTS`:

1. Present the target college's full details (name, country, portal URL, fee/waiver policy, degree track, deadline window, and required tests/docs) and confirm user approval first.
2. Run `apply-anywhere inspect <url> --id <target-id>` (fallback: `python "<PLUGIN_ROOT>/skills/apply-run/scripts/apply_anywhere.py" inspect ...`) to detect CAPTCHA/payment gates across frames and map controls.
3. Run `apply-anywhere fill <url> --id <target-id>` (or fill verified fields in the active browser) with persistent session state. Stop at CAPTCHA/OTP/payment/certification/Submit gates so the user completes them in the visible browser UI.
4. Update target status via `apply-anywhere status --id <target-id> --set hitl_review`.

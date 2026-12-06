---
description: Present full college details for approval, then inspect/fill portal drafts while pausing before CAPTCHAs, payments, and final Submit.
argument-hint: "<target-id or portal URL>"
---

Execute an interactive HITL portal run for `$ARGUMENTS`:

1. Run `apply-anywhere show <target-id>` (when an ID is given) to present the target college's full details (name, country, URLs, fee/waiver policy, degree track, deadline window, and required tests/docs) and confirm user approval first.
2. Run `apply-anywhere inspect $ARGUMENTS` (resolves `register_url` or `portal_url` automatically by ID) to detect CAPTCHA/payment gates, discover landing CTAs, and map controls.
3. Run `apply-anywhere fill $ARGUMENTS` (or fill verified fields in the active browser) with persistent session state. Stop at CAPTCHA/OTP/payment/certification/Submit gates so the user completes them in the visible browser UI.
4. Update target status via `apply-anywhere status --id <target-id> --set hitl_review` (or press `'s'` in the interactive fill loop).

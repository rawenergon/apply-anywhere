---
name: apply-run
description: >-
  Inspect university portals, fill verified applicant drafts with human-in-the-loop checkpoints, and pause before CAPTCHA, OTP, fee payment, or final Submit. Use when the user runs /apply or asks to apply to an approved university.
---

# Apply Anywhere — Portal Execution (`/apply`)

Run human-in-the-loop form inspection and draft filling across approved portals.

## Guardrails

- **Ask first with full college details** (name, country, portal URL, fee/waiver, requirements, deadline window) before starting any new university portal.
- **Never bypass CAPTCHAs or proof-of-work gates** (`reCAPTCHA`, `hCaptcha`, `Turnstile`, `cap_wasm`). Pause and let the user clear them in a visible browser UI.
- **Never click final Submit or sign Certification** without explicit approval.

## Steps

1. Run `apply-anywhere validate` to flag formatting errors or missing prerequisites before opening a portal.
2. Inspect the target URL (reusing any saved aggregator/portal session in `.apply-anywhere/browser_state/`):
   ```bash
   apply-anywhere inspect "<portal_url>" --id "<target_id>"
   ```
3. Run interactive multi-step fill in Firefox (`apply-anywhere fill "<portal_url>" --id "<target_id>"`), or fill only 100%-verified deterministic fields in the connected browser session. Use `[Enter]` between wizard pages after solving login/CAPTCHA/OTP gates manually, and `'q'` when ready to save session state.
4. Update status to `hitl_review` (`apply-anywhere status --id "<target_id>" --set hitl_review`) and list every remaining required field, missing document, or CAPTCHA/OTP step for the user.

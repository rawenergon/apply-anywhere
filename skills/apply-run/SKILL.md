---
name: apply-run
description: >-
  Inspect university portals, fill verified applicant drafts with human-in-the-loop checkpoints, and pause before CAPTCHA, OTP, fee payment, or final Submit. Use when the user runs /apply or asks to apply to an approved university.
---

# Apply Anywhere — Portal Execution (`/apply`)

Run human-in-the-loop form inspection and draft filling across approved portals.

## Guardrails

- **Ask first with full college details** (name, country, portal URL, fee/waiver, requirements) before starting any new university portal.
- **Never bypass CAPTCHAs or proof-of-work gates** (`reCAPTCHA`, `hCaptcha`, `Turnstile`, `cap_wasm`). Pause and let the user clear them in a visible browser UI.
- **Never click final Submit or sign Certification** without explicit approval.

## Steps

1. Inspect the target URL using [apply_anywhere.py](./scripts/apply_anywhere.py):
   ```bash
   python ./scripts/apply_anywhere.py inspect "<portal_url>" --id "<target_id>"
   ```
2. Open the portal in the user's browser (or connected browser session) and fill only 100%-verified deterministic fields from `.apply-anywhere/profile.json`.
3. Update status to `hitl_review` and list every remaining required field, missing document, or CAPTCHA/OTP step for the user.

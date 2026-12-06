---
name: apply-run
description: >-
  Inspect university portals, fill verified applicant drafts with human-in-the-loop checkpoints, and pause before CAPTCHA, OTP, fee payment, or final Submit. Use when the user runs /apply or asks to apply to an approved university.
---

# Apply Anywhere — Portal Execution (`/apply`)

Run human-in-the-loop form inspection and draft filling across approved portals.

## Guardrails

- **Ask first with full college details** (`apply-anywhere show <target_id>` displays name, country, URLs, fee/waiver, requirements, deadline window) before starting any new university portal.
- **Never bypass CAPTCHAs or proof-of-work gates** (`reCAPTCHA`, `hCaptcha`, `Turnstile`, `cap_wasm`). Pause and let the user clear them in a visible browser UI.
- **Never click final Submit or sign Certification** without explicit approval.

## Steps

1. Run `apply-anywhere show <target_id>` and `apply-anywhere validate` to present full college details and confirm readiness before opening a portal.
2. Inspect the target directly by ID or URL (automatically using `register_url` if set and discovering next CTAs on landing pages):
   ```bash
   apply-anywhere inspect <target_id>
   ```
3. Run interactive multi-step fill in Firefox (`apply-anywhere fill <target_id>`), or fill only 100%-verified deterministic fields in the connected browser session. Use `[Enter]` between wizard pages after solving login/CAPTCHA/OTP gates manually, `'s'` to save `hitl_review`, `'d'` after manual submission, or `'q'` to save session cookies.
4. List every remaining required field, missing document, or CAPTCHA/OTP step for the user.

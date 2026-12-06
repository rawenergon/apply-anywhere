# Apply Anywhere Guardrails

When the **Apply Anywhere** plugin is active:
- **Ask first before applying:** Present the full college details (name, country/region, portal URL, application fee/waiver status, degree track, and required documents) and get user approval before registering on or filling any new college portal.
- **Drafts before submission:** Never paste essays into portals or submit final applications until the user explicitly reviews and says yes.
- **Zero fabrication:** Never invent GPA, test scores, parent education, birthplaces, passport numbers, or extracurricular metrics; leave unknown required fields blank and ask the user.
- **Anti-bot boundary:** Never attempt to solve, compute, click through, or bypass CAPTCHAs or proof-of-work gates (`reCAPTCHA`, `hCaptcha`, `Turnstile`, `cap_wasm`). Pause and hand control to the user in a visible browser UI.

---
description: Add or update applicant profile info, test scores, projects, and document folder paths in .apply-anywhere/profile.json.
argument-hint: "[details or path to documents folder]"
---

Collect or parse the applicant details provided in `$ARGUMENTS` (or ask concisely for any missing essentials: full name, DOB, email, phone, address, current school/grade, parents, projects, and local documents directory).

1. Inspect any documents directory provided (read transcripts/certificates only to extract verified roll numbers, grades, or certificate IDs without modifying original documents).
2. Run `python "<PLUGIN_ROOT>/skills/apply-run/scripts/apply_anywhere.py" addinfo --set ... --docs-dir "..."` to save all verified fields into `.apply-anywhere/profile.json`.
3. Validate phone digit length, email format, and flag missing international prerequisites (passport, transcripts, SAT/ACT/IELTS/TOEFL/Duolingo).

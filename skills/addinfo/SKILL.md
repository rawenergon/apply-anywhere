---
name: apply-addinfo
description: >-
  Capture, update, and validate applicant personal details, academic grades, test scores, projects, and local document folder paths in .apply-anywhere/profile.json. Use when the user runs /addinfo or shares student bio/documents.
---

# Apply Anywhere — Add Info (`/addinfo`)

Store verified student profile data and index local supporting documents.

## Steps

1. Collect or parse the user's personal, family, academic, extracurricular, and document folder path details.
2. If a local documents directory is given, inspect transcripts/certificates (read-only) to extract exact verified grades, roll numbers, and certificate IDs without modifying original files.
3. Persist updates via `apply-anywhere addinfo --set "candidate.email=..." --docs-dir "/path/to/docs"` (or fallback to `python <plugin_root>/skills/apply-run/scripts/apply_anywhere.py addinfo ...`).
4. Validate phone format, email format, and list any missing prerequisites (e.g., passport, Class 11/12 transcripts, SAT/ACT/IELTS/TOEFL/Duolingo).

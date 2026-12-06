---
name: apply-addinfo
description: >-
  Capture, update, and validate applicant personal details, academic grades, test scores, projects, and local document folder paths in .apply-anywhere/profile.json. Use when the user runs /addinfo or shares student bio/documents.
---

# Apply Anywhere — Add Info (`/addinfo`)

Store verified student profile data, classify local supporting documents, and validate prerequisites.

## Steps

1. Collect or parse the user's personal, family, academic, extracurricular, and document folder path details (or run `apply-anywhere setup` in interactive terminal sessions).
2. If a local documents directory is given, inspect transcripts/certificates (read-only) to extract exact verified grades, roll numbers, and certificate IDs without modifying original files.
3. Persist updates via `apply-anywhere addinfo --set "email=..." --set "dob=YYYY-MM-DD" --docs-dir "/path/to/docs"` (supports shorthand aliases like `name`, `email`, `phone`, `dob`, `sat`, `ielts`, auto-splits full names, auto-derives DOB formats, and auto-classifies `passport`, `transcript`, `photo`, `signature`, and `cv_resume`).
4. Run `apply-anywhere validate` to verify phone/email/DOB format and flag missing international prerequisites.

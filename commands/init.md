---
description: Initialize an Apply Anywhere workspace and interactively collect the student's personal, academic, family, and document info step-by-step.
---

Initialize Apply Anywhere and run a guided, one-stage-at-a-time onboarding interview:

1. Run `apply-anywhere init` (fallback: `python "<PLUGIN_ROOT>/skills/apply-run/scripts/apply_anywhere.py" init`) to create `.apply-anywhere/profile.json`, `targets.csv`, `applications.db`, and `runs/`.
2. Save any details the user already gave in this turn via `apply-anywhere addinfo --set ...`.
3. Ask for missing details **one stage at a time** (never all at once), saving after each reply:
   - **Stage 1 (Identity & Contact):** Full name, DOB, email, phone (with country code).
   - **Stage 2 (Address & Citizenship):** Street, city, state/region, postal code, country, nationality.
   - **Stage 3 (Academics & Tests):** Current school/board/grade, intended major, taken/planned tests (`SAT`, `ACT`, `IELTS`, `TOEFL`, `Duolingo`).
   - **Stage 4 (Family & Fee Waiver):** Parents' names/occupations, family income, fee-waiver need.
   - **Stage 5 (Projects & Documents):** Extracurriculars/projects and local folder path to transcripts/IDs/photo/signature (`--docs-dir`), reading documents to extract verified grades/IDs.
   - **Stage 6 (Regions & Target List):** Preferred regions, then run `apply-anywhere list` to display matching colleges and ask which one to open first.

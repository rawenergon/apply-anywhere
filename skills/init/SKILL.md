---
name: apply-init
description: >-
  Initialize an Apply Anywhere workspace (.apply-anywhere/) and interactively collect the student's personal, academic, family, project, and document info step-by-step into profile.json. Use when the user runs /init or asks to set up Apply Anywhere.
---

# Apply Anywhere — Guided Onboarding (`/init`)

Initialize `.apply-anywhere/` and walk the user through setting up their profile **step-by-step (one group at a time)** so they never face a wall of fields.

## Steps

1. **Initialize Workspace:**
   Run `apply-anywhere init` (fallback: `python <plugin_root>/skills/apply-run/scripts/apply_anywhere.py init`) to create `.apply-anywhere/profile.json`, `targets.csv`, `applications.db`, and `runs/`.
   - If the user already pasted some info in the same message, extract and save those fields immediately via `apply-anywhere addinfo --set ...` and skip asking for them again.

2. **Interactive One-by-One Collection (Ask One Stage per Turn, Save After Each Reply):**
   - **Stage 1 — Identity & Contact:** Ask for Full Name, Date of Birth, Email, and Mobile Phone (with country code). Save immediately with `apply-anywhere addinfo --set ...`.
   - **Stage 2 — Address & Citizenship:** Ask for Street Address, City, State/Region, Postal Code, Country, and Nationality/Citizenship. Save immediately.
   - **Stage 3 — School & Tests:** Ask for Current School/Board/Grade, Intended Degree/Major, and any taken/planned exams (`SAT`, `ACT`, `IELTS`, `TOEFL`, `Duolingo`). Save immediately.
   - **Stage 4 — Family & Fee Waiver:** Ask for Parents' names/occupations, approximate annual family income, and whether they need `$0` / fee-waiver-eligible universities. Save immediately.
   - **Stage 5 — Extracurriculars & Documents:** Ask for key projects/achievements and the local folder path to supporting documents (transcripts, marksheets, ID/passport, photo, signature). Run `apply-anywhere addinfo --docs-dir "<path>"` and inspect any transcripts/certificates read-only to verify grades/IDs.
   - **Stage 6 — Target Regions & Ready:** Ask which regions/countries they want to target (`USA`, `Europe`, `Russia`, `Japan`, `Canada`, `Central Asia`, `Latin America`, `India`), then automatically run `apply-anywhere list --free-only` (or filtered by region) and ask which university to start first.

## Rules

- **Never dump all stages in one message** — ask one concise stage at a time (or skip straight to the next missing stage if the user answers several at once).
- **Validate as you go** — flag invalid phone digit counts, missing international prerequisites (passport, transcripts, English test), and never invent unknown values.

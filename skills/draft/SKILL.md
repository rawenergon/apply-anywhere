---
name: apply-draft
description: >-
  Draft grounded university application essays and short answers into .apply-anywhere/draft_answers.md and show them to the user first. Never paste or submit essays without explicit approval. Use when the user runs /draft or asks for application essays.
---

# Apply Anywhere — Draft Essays (`/draft`)

Write tailored, honest application essays grounded strictly in `.apply-anywhere/profile.json`.

## Rules

- **Zero fabrication:** Never invent awards, anecdotes, metrics, or experiences not present in `profile.json`. Insert `[ADD ...]` placeholders where user input is needed.
- **Show first, never auto-submit:** Always display drafts and verified word counts to the user and wait for explicit approval before syncing into `profile.json` or pasting into any portal.

## Steps

1. Read `.apply-anywhere/profile.json`.
2. Match prompt limits for the chosen portal (e.g., Common App 250–650 words, MIT <=225 words / 40–50 words, Harvard <=150 words).
3. Save drafts to `.apply-anywhere/draft_answers.md` using structured headings like `## <target_id>:why_us` (or `statement_core`, `why_major`, `bio_short`), count words, and show the drafts to the user for approval.
4. Once approved, run `apply-anywhere draft-sync` (or `draft-set --id "<target_id>" --key why_us --text "..."`) so `/apply` fills them automatically on matching prompts.

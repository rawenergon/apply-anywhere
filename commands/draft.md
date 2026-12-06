---
description: Draft grounded application essays and short answers into .apply-anywhere/draft_answers.md and show them for approval before pasting.
argument-hint: "[portal or target university name]"
---

Generate tailored application essays using ONLY verified facts in `.apply-anywhere/profile.json` for `$ARGUMENTS`:

1. Read `.apply-anywhere/profile.json` and check exact word limits for the target portal (e.g., Common App 250–650 words, MIT <=225 words, Harvard <=150 words).
2. Write the drafts to `.apply-anywhere/draft_answers.md` using headings like `## <target_id>:why_us` (`statement_core`, `why_major`, `bio_short`), marking any unknown personal anecdote with `[ADD ...]`.
3. Display the drafts to the user and verify word counts. Do NOT paste or submit essays into any portal until the user explicitly approves, then sync approved answers via `apply-anywhere draft-sync` or `apply-anywhere draft-set`.

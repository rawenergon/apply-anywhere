# Apply Anywhere

Cross-agent university & scholarship application plugin for **Antigravity**, **Claude Code**, and **OpenAI Codex**.

Turn any folder into a structured application hub with slash commands (`/init`, `/addinfo`, `/list`, `/draft`, `/apply`, `/status`), a curated catalog of `65` global universities, scholarship programs, and centralized portals (USA, Europe, UK & Ireland, Canada, Australia, Asia, Russia, Central Asia, Latin America, India), an interactive terminal setup wizard (`setup`), direct target lookup (`show`, `inspect <id>`, `fill <id>`), and a persistent-session, human-in-the-loop (HITL) Playwright draft filler.

---

## Single-Command Install

### Windows (PowerShell)
Installs into **Antigravity**, **Claude Code**, **Codex**, and adds the `apply-anywhere` CLI to Python PATH:
```powershell
irm https://raw.githubusercontent.com/rawenergon/apply-anywhere/main/install.ps1 | iex
```

### macOS / Linux (Bash)
```bash
curl -fsSL https://raw.githubusercontent.com/rawenergon/apply-anywhere/main/install.sh | bash
```

### Install for a Single Agent Only
Set `APPLY_ANYWHERE_TARGET` to `antigravity`, `claude`, or `codex` before running:
```powershell
$env:APPLY_ANYWHERE_TARGET = "claude"; irm https://raw.githubusercontent.com/rawenergon/apply-anywhere/main/install.ps1 | iex
```
```bash
APPLY_ANYWHERE_TARGET=codex curl -fsSL https://raw.githubusercontent.com/rawenergon/apply-anywhere/main/install.sh | bash
```

Or in **Claude Code** directly from GitHub:
```bash
claude plugin add https://github.com/rawenergon/apply-anywhere
```

### Optional: Enable Live Browser Inspection & Auto-Fill
```bash
pip install "git+https://github.com/rawenergon/apply-anywhere.git#egg=apply-anywhere[browser]"
playwright install firefox
apply-anywhere doctor
```

---

## Slash Commands (Antigravity · Claude Code · Codex)

| Command | Skill ID | What It Does |
| :--- | :--- | :--- |
| `/init` | `apply-init` | Creates `.apply-anywhere/` and walks you through adding your personal, academic, family, and document info step-by-step. |
| `/addinfo` | `apply-addinfo` | Captures personal, family, academic, and project info (supporting shorthand aliases), auto-derives DOB formats, classifies local documents, and validates prerequisites. |
| `/list` | `apply-list` | Lists and filters universities by region, degree level (`UG`/`PG`), aggregator, status, or `$0`/fee-waiver eligibility in clean terminal tables. |
| `/draft` | `apply-draft` | Drafts profile-grounded essays into `.apply-anywhere/draft_answers.md` and syncs approved per-school answers via `draft-sync` / `draft-set`. |
| `/apply` | `apply-run` | Shows full college details (`show <id>`), inspects/fills directly by target ID (`inspect <id>` / `fill <id>`), discovers next CTAs on landing pages, and pauses before CAPTCHA/OTP/Submit. |
| `/status` | `apply-status` | Tracks application counts across `queued`, `in_progress`, `hitl_review`, `submitted`, `admitted`, `rejected`, `withdrawn`, and warns on aggregator caps. |

---

## Standalone CLI Usage

After installing, run `apply-anywhere` directly in any project directory:

```bash
apply-anywhere setup                      # Interactive 6-stage terminal profile wizard
apply-anywhere doctor                     # Verify catalog, workspace, and Playwright Firefox
apply-anywhere addinfo --set "name=Aditya Raj" --set "dob=2007-08-15" --set "email=you@example.com" --docs-dir "./docs"
apply-anywhere validate
apply-anywhere list --free-only --degree UG
apply-anywhere show berea                 # Full requirements, deadlines, and direct URLs
apply-anywhere inspect berea              # Resolves direct form URL automatically
apply-anywhere fill berea                 # Fills verified fields in Firefox & saves session
apply-anywhere draft-sync                 # Imports approved ## <id>:<key> sections from draft_answers.md
apply-anywhere add-target --id my-uni --name "Custom University" --country Canada --url "https://apply.example.edu/" --fee-usd 0
apply-anywhere status --id berea --set hitl_review
```

---

## Built-In Safety Guardrails

- **Ask First:** Always presents full college details (name, country, portal URL, fee/waiver, requirements) before starting any new application.
- **Drafts Before Submit:** Essays are staged in `draft_answers.md` and shown to you first — never pasted or submitted without approval.
- **Zero Fabrication:** Never invents grades, test scores, birthplaces, parent education, or passport numbers.
- **Anti-Bot Boundary:** Never attempts to bypass CAPTCHAs or proof-of-work gates (`reCAPTCHA`, `Turnstile`, `cap_wasm`); pauses for you in a visible browser UI.

---

## Repository Layout

```text
apply-anywhere/
├── plugin.json                     # Antigravity manifest
├── .claude-plugin/plugin.json      # Claude Code manifest
├── .codex-plugin/plugin.json       # Codex manifest
├── commands/                       # Slash command prompts (/init, /addinfo, /list, /draft, /apply, /status)
├── skills/                         # Cross-agent SKILL.md definitions + portable Python engine & catalog
├── rules/AGENTS.md                 # Always-on safety & ask-first guardrails
├── tests/test_apply_anywhere.py    # Automated unit, wizard, CTA & packaging tests
├── .github/workflows/ci.yml        # GitHub Actions CI & wheel smoke test
├── install.ps1 / install.sh        # One-command cross-agent installers
└── pyproject.toml
```

## License
MIT

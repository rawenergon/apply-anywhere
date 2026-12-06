# Apply Anywhere

Cross-agent university & scholarship application plugin for **Antigravity**, **Claude Code**, and **OpenAI Codex**.

Turn any folder into a structured application hub with slash commands (`/init`, `/addinfo`, `/list`, `/draft`, `/apply`, `/status`), a curated catalog of `24` global portals (US, Europe, Russia, Japan, Canada, Central Asia, Latin America, India), and a human-in-the-loop (HITL) Playwright draft filler.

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
```

---

## Slash Commands (Antigravity · Claude Code · Codex)

| Command | Skill ID | What It Does |
| :--- | :--- | :--- |
| `/init` | `apply-init` | Creates `.apply-anywhere/` and walks you through adding your personal, academic, family, and document info step-by-step. |
| `/addinfo` | `apply-addinfo` | Captures personal, family, academic, and project info + indexes your local documents folder. |
| `/list` | `apply-list` | Lists and filters universities by region, degree track, status, or `$0`/fee-waiver eligibility. |
| `/draft` | `apply-draft` | Drafts profile-grounded essays into `.apply-anywhere/draft_answers.md` for review first. |
| `/apply` | `apply-run` | Shows full college details for approval, maps form controls, fills drafts, and pauses before CAPTCHA/OTP/Submit. |
| `/status` | `apply-status` | Tracks application counts across `queued`, `hitl_review`, and `submitted`. |

---

## Standalone CLI Usage

After installing, you can also run `apply-anywhere` directly in any project directory:

```bash
apply-anywhere init
apply-anywhere addinfo --set "candidate.first_name=Aditya" --set "candidate.email=you@example.com" --docs-dir "./docs"
apply-anywhere list --free-only
apply-anywhere list --region Russia
apply-anywhere next
apply-anywhere inspect "https://admissions.berea.edu/account/register" --id berea
apply-anywhere fill "https://admissions.berea.edu/account/register" --id berea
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
├── skills/                         # Cross-agent SKILL.md definitions + portable Python engine
├── rules/AGENTS.md                 # Always-on safety & ask-first guardrails
├── tests/test_apply_anywhere.py    # Automated unit tests
├── install.ps1 / install.sh        # One-command cross-agent installers
└── pyproject.toml
```

## License
MIT

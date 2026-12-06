"""Unit and integration tests for the portable Apply Anywhere engine and plugin manifests."""

from __future__ import annotations

import csv
import functools
import http.server
import io
import json
import sqlite3
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "skills" / "apply-run" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import apply_anywhere  # noqa: E402


def _playwright_firefox_ready() -> bool:
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            exe = Path(p.firefox.executable_path)
            return exe.exists()
    except Exception:
        return False


class ApplyAnywhereTests(unittest.TestCase):
    def test_manifests_and_catalog_valid(self) -> None:
        for rel in (
            "plugin.json",
            ".claude-plugin/plugin.json",
            ".codex-plugin/plugin.json",
            "skills/apply-run/references/profile_template.json",
        ):
            data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict)

        with (ROOT / "skills/apply-run/references/targets_catalog.csv").open("r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            header = next(reader)
            raw_rows = list(reader)
        self.assertGreaterEqual(len(raw_rows), 60)
        self.assertIn("register_url", header)
        seen_ids: set[str] = set()
        for raw_row in raw_rows:
            self.assertEqual(len(raw_row), len(header), msg=f"Column count mismatch: {raw_row}")
            r = dict(zip(header, raw_row))
            tid = r["id"].strip()
            self.assertTrue(tid)
            self.assertNotIn(tid, seen_ids)
            seen_ids.add(tid)
            self.assertTrue(r["portal_url"].startswith("https://"), msg=f"Bad URL for {tid}")
            if r["register_url"]:
                self.assertTrue(r["register_url"].startswith("https://"), msg=f"Bad register_url for {tid}")
            self.assertIn(r["degree_level"], ("UG", "PG", "UG/PG"))
            float(r["fee_usd"])
            int(r["cap_limit"])
            int(r["priority"])

    def test_cli_shorthand_addinfo_show_doctor_draft_sync_and_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / ".apply-anywhere"
            docs = Path(tmp) / "docs"
            docs.mkdir()
            (docs / "class12_transcript.pdf").write_text("dummy", encoding="utf-8")
            (docs / "passport_scan.pdf").write_text("dummy", encoding="utf-8")
            (docs / "applicant_photo.jpg").write_text("dummy", encoding="utf-8")
            (docs / "signature_scan.png").write_text("dummy", encoding="utf-8")

            self.assertEqual(apply_anywhere.main(["--workspace", str(ws), "init"]), 0)
            self.assertEqual(
                apply_anywhere.main(
                    [
                        "--workspace",
                        str(ws),
                        "addinfo",
                        "--set",
                        "name=Alex Jordan Kim",
                        "--set",
                        "dob=2007-08-15",
                        "--set",
                        "email=alex@example.com",
                        "--set",
                        "phone=+14155550199",
                        "--set",
                        "nationality=India",
                        "--set",
                        "sat=1540",
                        "--docs-dir",
                        str(docs),
                    ]
                ),
                0,
            )
            profile = json.loads((ws / "profile.json").read_text(encoding="utf-8"))
            self.assertEqual(profile["candidate"]["first_name"], "Alex")
            self.assertEqual(profile["candidate"]["middle_name"], "Jordan")
            self.assertEqual(profile["candidate"]["last_name"], "Kim")
            self.assertEqual(profile["academics"]["standardized_tests"]["sat"], "1540")
            self.assertEqual(profile["candidate"]["dob"]["year"], "2007")
            self.assertEqual(profile["candidate"]["dob"]["month_name"], "August")
            self.assertEqual(profile["candidate"]["dob"]["day"], "15")
            self.assertTrue(profile["documents"]["transcript"].endswith("class12_transcript.pdf"))
            self.assertTrue(profile["documents"]["passport"].endswith("passport_scan.pdf"))

            self.assertEqual(apply_anywhere.main(["--workspace", str(ws), "validate", "--strict"]), 0)

            drafts_md = ws / "draft_answers.md"
            drafts_md.write_text(
                "## berea:why_us\nCommunity labor program fits my background.\n\n"
                "### [mit:statement_core]\nBuilding open-source robotics tools.\n",
                encoding="utf-8",
            )
            self.assertEqual(apply_anywhere.main(["--workspace", str(ws), "draft-sync"]), 0)
            profile = json.loads((ws / "profile.json").read_text(encoding="utf-8"))
            self.assertEqual(profile["drafts"]["berea"]["why_us"], "Community labor program fits my background.")
            self.assertEqual(profile["drafts"]["mit"]["statement_core"], "Building open-source robotics tools.")

            buf_show = io.StringIO()
            with redirect_stdout(buf_show):
                self.assertEqual(apply_anywhere.main(["--workspace", str(ws), "show", "berea", "--json"]), 0)
            berea_info = json.loads(buf_show.getvalue())
            self.assertEqual(berea_info["register_url"], "https://admissions.berea.edu/account/register")

            buf_doc = io.StringIO()
            with redirect_stdout(buf_doc):
                self.assertEqual(apply_anywhere.main(["--workspace", str(ws), "doctor", "--json"]), 0)
            doc_info = json.loads(buf_doc.getvalue())
            self.assertTrue(doc_info["catalog_ok"])
            self.assertGreaterEqual(doc_info["catalog_count"], 60)

            self.assertEqual(
                apply_anywhere.main([
                    "--workspace", str(ws), "add-target",
                    "--id", "custom-uni", "--name", "Custom Tech", "--country", "Canada",
                    "--url", "https://apply.custom.example/portal",
                    "--register-url", "https://apply.custom.example/register",
                    "--fee-usd", "0", "--fee-waiver",
                ]),
                0,
            )
            tid, resolved = apply_anywhere._resolve_target_and_url(ws, "custom-uni", None)
            self.assertEqual(tid, "custom-uni")
            self.assertEqual(resolved, "https://apply.custom.example/register")

            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(
                    apply_anywhere.main(["--workspace", str(ws), "list", "--region", "Canada", "--json"]),
                    0,
                )
            listed_ids = {item["id"] for item in json.loads(buf.getvalue())}
            self.assertIn("custom-uni", listed_ids)
            self.assertIn("utoronto-ca", listed_ids)

            self.assertEqual(apply_anywhere.main(["--workspace", str(ws), "next"]), 0)
            self.assertEqual(
                apply_anywhere.main(["--workspace", str(ws), "status", "--id", "berea", "--set", "hitl_review"]),
                0,
            )

    def test_interactive_setup_wizard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / ".apply-anywhere"
            docs = Path(tmp) / "docs"
            docs.mkdir()
            (docs / "transcript.pdf").write_text("dummy", encoding="utf-8")

            # Includes an invalid DOB and invalid email to confirm live re-prompt validation
            answers = iter([
                "Riya Sharma",     # Full Name
                "bad-dob",         # Invalid DOB -> re-prompts
                "2007-08-15",      # Valid DOB
                "bad-email",       # Invalid email -> re-prompts
                "riya@example.com",# Valid email
                "+919876543210",   # Phone
                "Female",          # Gender
                "India",           # Nationality
                "12 Main St",      # Street
                "New Delhi",       # City
                "Delhi",           # State
                "110001",          # Postal code
                "India",           # Country
                "DPS",             # School
                "CBSE",            # Board
                "2025",            # Grad year
                "96%",             # GPA
                "UG",              # Degree
                "Computer Science",# Major
                "Fall 2026",       # Intake
                "1530",            # SAT
                "8.0",             # IELTS
                "A Sharma",        # Father
                "M Sharma",        # Mother
                "$12,000",         # Income
                "y",               # Fee waiver
                "P1234567",        # Passport
                str(docs),         # Docs dir
                "y",               # Free/waiver preference
            ])
            with patch("builtins.input", lambda _prompt="": next(answers)):
                self.assertEqual(apply_anywhere.main(["--workspace", str(ws), "setup"]), 0)

            profile = json.loads((ws / "profile.json").read_text(encoding="utf-8"))
            self.assertEqual(profile["candidate"]["first_name"], "Riya")
            self.assertEqual(profile["candidate"]["last_name"], "Sharma")
            self.assertEqual(profile["candidate"]["dob"]["month_name"], "August")
            self.assertEqual(profile["candidate"]["email"], "riya@example.com")
            self.assertTrue(profile["family"]["fee_waiver_eligible"])
            self.assertTrue(profile["documents"]["transcript"].endswith("transcript.pdf"))

    def test_validation_and_status_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / ".apply-anywhere"
            apply_anywhere.main(["--workspace", str(ws), "init"])
            apply_anywhere.main([
                "--workspace", str(ws), "addinfo",
                "--set", "email=bad-email",
                "--set", "phone=123",
                "--set", "dob=15-08-2007",
            ])
            self.assertEqual(apply_anywhere.main(["--workspace", str(ws), "validate", "--strict"]), 1)

            with self.assertRaises(SystemExit):
                apply_anywhere.main(["--workspace", str(ws), "status", "--id", "berea", "--set", "bogus_state"])
            with self.assertRaises(SystemExit):
                apply_anywhere.main(["--workspace", str(ws), "status", "--id", "nonexistent-id", "--set", "submitted"])
            with self.assertRaises(SystemExit):
                apply_anywhere.main(["--workspace", str(ws), "show", "nonexistent-id"])

    def test_legacy_db_migration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / ".apply-anywhere"
            ws.mkdir(parents=True)
            db_path = ws / "applications.db"
            conn = sqlite3.connect(db_path)
            conn.executescript(
                """
                CREATE TABLE targets (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    country TEXT NOT NULL,
                    aggregator TEXT NOT NULL,
                    portal_url TEXT NOT NULL,
                    fee_usd REAL NOT NULL DEFAULT 0,
                    fee_waiver_supported INTEGER NOT NULL DEFAULT 0,
                    cap_limit INTEGER NOT NULL DEFAULT 0,
                    degree_track TEXT NOT NULL DEFAULT '',
                    priority INTEGER NOT NULL DEFAULT 3,
                    status TEXT NOT NULL DEFAULT 'queued',
                    notes TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
                );
                """
            )
            conn.close()
            self.assertEqual(apply_anywhere.main(["--workspace", str(ws), "init"]), 0)
            conn = apply_anywhere.connect_db(db_path)
            cols = {r["name"] for r in conn.execute("PRAGMA table_info(targets)").fetchall()}
            conn.close()
            self.assertTrue({"register_url", "degree_level", "deadline_window", "required_tests", "funding_notes"}.issubset(cols))

    def test_map_controls_disambiguation_uploads_and_per_target_drafts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            transcript = Path(tmp) / "transcript.pdf"
            transcript.write_text("pdf", encoding="utf-8")

            profile = json.loads((ROOT / "skills/apply-run/references/profile_template.json").read_text(encoding="utf-8"))
            profile["candidate"]["first_name"] = "Alex"
            profile["candidate"]["nationality"] = "India"
            profile["candidate"]["address"]["country"] = "United States"
            profile["candidate"]["address"]["state"] = "Delhi"
            profile["candidate"]["dob"]["year"] = "2007"
            profile["academics"]["graduation_year"] = "2025"
            profile["academics"]["standardized_tests"]["sat"] = "1540"
            profile["extracurriculars"]["essays"]["statement_core"] = "Generic statement."
            profile["drafts"]["berea"] = {"why_us": "Berea specific essay."}
            profile["documents"]["transcript"] = str(transcript)

            controls = [
                {"selector": "#fname", "tag": "input", "type": "text", "name": "first_name", "id": "fname", "label": "First Name"},
                {"selector": "#grad_year", "tag": "input", "type": "text", "name": "grad_year", "id": "grad_year", "label": "Graduation Year"},
                {"selector": "#birth_year", "tag": "input", "type": "text", "name": "birth_year", "id": "birth_year", "label": "Year of Birth"},
                {"selector": "#citizenship", "tag": "input", "type": "text", "name": "citizenship", "id": "citizenship", "label": "Country of Citizenship"},
                {"selector": "#mail_country", "tag": "input", "type": "text", "name": "mail_country", "id": "mail_country", "label": "Mailing Country"},
                {"selector": "#sat", "tag": "input", "type": "text", "name": "sat", "id": "sat", "label": "SAT Score"},
                {"selector": "#why_us", "tag": "textarea", "type": "textarea", "name": "why_us", "id": "why_us", "label": "Why This University"},
                {"selector": "#sop", "tag": "textarea", "type": "textarea", "name": "sop", "id": "sop", "label": "Statement of Purpose"},
                {"selector": "#transcript", "tag": "input", "type": "file", "name": "transcript", "id": "transcript", "label": "Upload Transcript"},
                {"selector": "#hidden_field", "tag": "input", "type": "text", "name": "first_name", "id": "hidden_field", "label": "First Name", "visible": False},
                {"selector": "#captcha", "tag": "input", "type": "text", "name": "captcha", "id": "captcha", "label": "Captcha"},
            ]
            mapped = {m["selector"]: m for m in apply_anywhere.map_controls(controls, profile, target_id="berea")}

            self.assertEqual(mapped["#fname"]["value"], "Alex")
            self.assertEqual(mapped["#grad_year"]["profile_key"], "academics.graduation_year")
            self.assertEqual(mapped["#grad_year"]["value"], "2025")
            self.assertEqual(mapped["#birth_year"]["profile_key"], "candidate.dob.year")
            self.assertEqual(mapped["#birth_year"]["value"], "2007")
            self.assertEqual(mapped["#citizenship"]["value"], "India")
            self.assertEqual(mapped["#mail_country"]["value"], "United States")
            self.assertEqual(mapped["#sat"]["value"], "1540")
            self.assertEqual(mapped["#why_us"]["value"], "Berea specific essay.")
            self.assertEqual(mapped["#sop"]["value"], "Generic statement.")
            self.assertEqual(mapped["#transcript"]["action"], "upload")
            self.assertEqual(mapped["#captcha"]["action"], "hitl_review")
            self.assertNotIn("#hidden_field", mapped)

    @unittest.skipUnless(_playwright_firefox_ready(), "Playwright Firefox not installed")
    def test_playwright_inspect_cta_discovery_and_fill_by_target_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "site"
            site.mkdir()
            (site / "landing.html").write_text(
                """<!doctype html><html><body>
                <h1>Welcome Applicant</h1>
                <a href="/register.html">Create Account</a>
                </body></html>""",
                encoding="utf-8",
            )
            (site / "frame.html").write_text(
                """<!doctype html><html><body>
                <label for="last_name">Last Name</label>
                <input id="last_name" name="last_name" type="text" />
                </body></html>""",
                encoding="utf-8",
            )
            (site / "register.html").write_text(
                """<!doctype html><html><body>
                <form>
                  <label for="first_name">First Name</label>
                  <input id="first_name" name="first_name" type="text" />
                  <label for="country_sel">Nationality</label>
                  <select id="country_sel" name="nationality">
                    <option value="">Select</option>
                    <option value="IN">India</option>
                  </select>
                  <label for="otp">Verification Code</label>
                  <input id="otp" name="otp" type="text" />
                  <iframe src="/frame.html" width="300" height="120"></iframe>
                </form>
                </body></html>""",
                encoding="utf-8",
            )

            handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site))
            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                ws = Path(tmp) / ".apply-anywhere"
                apply_anywhere.main(["--workspace", str(ws), "init"])
                apply_anywhere.main([
                    "--workspace", str(ws), "addinfo",
                    "--set", "first_name=Riya",
                    "--set", "last_name=Sharma",
                    "--set", "nationality=India",
                ])
                # 1. Inspect landing page -> zero controls, discovers "Create Account" CTA
                rc_land = apply_anywhere.main([
                    "--workspace", str(ws), "inspect",
                    f"http://127.0.0.1:{port}/landing.html", "--id", "landing-check", "--json",
                ])
                self.assertEqual(rc_land, 0)
                land_runs = sorted((ws / "runs").glob("landing-check_*.json"))
                land_rep = json.loads(land_runs[-1].read_text(encoding="utf-8"))
                self.assertEqual(land_rep["controls"], 0)
                self.assertTrue(any("Create Account" in c["text"] for c in land_rep["next_links"]))

                # 2. Register local custom target and fill by target ID (no URL arg)
                apply_anywhere.main([
                    "--workspace", str(ws), "add-target",
                    "--id", "local-test", "--name", "Local Test Uni", "--country", "Testland",
                    "--url", f"https://example.org/landing",
                ])
                # Override DB URL directly with local http test endpoint for target-ID lookup test
                with apply_anywhere.closing(apply_anywhere.connect_db(ws / "applications.db")) as conn:
                    conn.execute(
                        "UPDATE targets SET register_url = ? WHERE id = ?",
                        (f"http://127.0.0.1:{port}/register.html", "local-test"),
                    )
                    conn.commit()

                rc = apply_anywhere.main([
                    "--workspace", str(ws), "fill", "local-test", "--headless", "--json",
                ])
                self.assertEqual(rc, 0)
                runs = sorted((ws / "runs").glob("local-test_*.json"))
                self.assertTrue(runs)
                report = json.loads(runs[-1].read_text(encoding="utf-8"))
                self.assertGreaterEqual(report["applied_count"], 3)
                self.assertEqual(report["hitl_count"], 1)
                self.assertTrue((ws / "browser_state" / "direct.json").exists())
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()

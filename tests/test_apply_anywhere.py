"""Unit tests for the portable Apply Anywhere engine and plugin manifests."""

from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "skills" / "apply-run" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import apply_anywhere  # noqa: E402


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
            rows = list(csv.DictReader(f))
        self.assertGreaterEqual(len(rows), 20)
        for r in rows:
            self.assertTrue(r["id"])
            self.assertTrue(r["portal_url"].startswith("https://"))

    def test_cli_init_addinfo_list_next_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / ".apply-anywhere"
            docs = Path(tmp) / "docs"
            docs.mkdir()
            (docs / "transcript.pdf").write_text("dummy", encoding="utf-8")

            self.assertEqual(apply_anywhere.main(["--workspace", str(ws), "init"]), 0)
            self.assertEqual(
                apply_anywhere.main(
                    [
                        "--workspace",
                        str(ws),
                        "addinfo",
                        "--set",
                        "candidate.first_name=Alex",
                        "--set",
                        "candidate.last_name=Kim",
                        "--set",
                        "candidate.email=alex@example.com",
                        "--docs-dir",
                        str(docs),
                    ]
                ),
                0,
            )
            profile = json.loads((ws / "profile.json").read_text(encoding="utf-8"))
            self.assertEqual(profile["candidate"]["full_name"], "Alex Kim")
            self.assertEqual(len(profile["documents"]["scanned_files"]), 1)

            self.assertEqual(apply_anywhere.main(["--workspace", str(ws), "list", "--free-only"]), 0)
            self.assertEqual(apply_anywhere.main(["--workspace", str(ws), "next"]), 0)
            self.assertEqual(
                apply_anywhere.main(["--workspace", str(ws), "status", "--id", "berea", "--set", "hitl_review"]),
                0,
            )

    def test_map_controls_word_boundaries(self) -> None:
        profile = json.loads((ROOT / "skills/apply-run/references/profile_template.json").read_text(encoding="utf-8"))
        profile["candidate"]["address"]["state"] = "Delhi"
        profile["extracurriculars"]["essays"]["statement_core"] = "Building minimal tools."
        profile["candidate"]["first_name"] = "Alex"

        controls = [
            {"selector": "#fname", "tag": "input", "type": "text", "name": "first_name", "id": "fname", "label": "First Name"},
            {"selector": "#sop", "tag": "textarea", "type": "textarea", "name": "sop", "id": "sop", "label": "Statement of Purpose"},
            {"selector": "#captcha", "tag": "input", "type": "text", "name": "captcha", "id": "captcha", "label": "Captcha"},
        ]
        mapped = {m["selector"]: m for m in apply_anywhere.map_controls(controls, profile)}
        self.assertEqual(mapped["#fname"]["value"], "Alex")
        self.assertEqual(mapped["#sop"]["value"], "Building minimal tools.")
        self.assertEqual(mapped["#captcha"]["action"], "hitl_review")


if __name__ == "__main__":
    unittest.main()

"""Portable Apply Anywhere CLI engine for profile management, target queue, and HITL form inspection/fill."""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

REFERENCES_DIR = Path(__file__).resolve().parent.parent / "references"
TEMPLATE_PROFILE = REFERENCES_DIR / "profile_template.json"
DEFAULT_CATALOG = REFERENCES_DIR / "targets_catalog.csv"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS targets (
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

FIELD_RULES: tuple[tuple[tuple[str, ...], str], ...] = (
    (("statement of purpose", "personal statement", "essay", "why do you want"), "extracurriculars.essays.statement_core"),
    (("bio", "about yourself", "summary", "activities", "extracurricular"), "extracurriculars.essays.bio_short"),
    (("father", "guardian", "parent 1"), "family.father_name"),
    (("mother", "parent 2"), "family.mother_name"),
    (("birthdate m", "birth month", "dob month", "month"), "candidate.dob.month_name"),
    (("birthdate d", "birth day", "dob day", "day"), "candidate.dob.day"),
    (("birthdate y", "birth year", "dob year", "year"), "candidate.dob.year"),
    (("date of birth", "birth date", "birthdate", "dob", "bday"), "candidate.dob.iso"),
    (("first name", "given name", "fname"), "candidate.first_name"),
    (("last name", "surname", "family name", "lname"), "candidate.last_name"),
    (("full name", "applicant name", "student name", "candidate name"), "candidate.full_name"),
    (("email", "e mail"), "candidate.email"),
    (("phone", "mobile", "telephone", "contact number", "tel"), "candidate.phone"),
    (("postal", "zip", "pincode", "pin code"), "candidate.address.postal_code"),
    (("street", "address line", "address1", "residential address"), "candidate.address.line1"),
    (("city", "town"), "candidate.address.city"),
    (("state", "province", "region"), "candidate.address.state"),
    (("country", "nationality", "citizenship"), "candidate.nationality"),
    (("school", "high school", "institution"), "academics.current_school.name"),
)

HITL_KEYWORDS = (
    "captcha",
    "recaptcha",
    "turnstile",
    "hcaptcha",
    "otp",
    "verification code",
    "password",
    "card number",
    "cvv",
    "payment",
)


def workspace_dir(base: str | None) -> Path:
    return Path(base).resolve() if base else (Path.cwd() / ".apply-anywhere")


def connect_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    return conn


def seed_catalog(conn: sqlite3.Connection, csv_path: Path) -> int:
    count = 0
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            waiver = 1 if row["fee_waiver_supported"].strip().lower() == "true" else 0
            conn.execute(
                """
                INSERT INTO targets (id, name, country, aggregator, portal_url, fee_usd, fee_waiver_supported, cap_limit, degree_track, priority, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name, country=excluded.country, aggregator=excluded.aggregator,
                    portal_url=excluded.portal_url, fee_usd=excluded.fee_usd,
                    fee_waiver_supported=excluded.fee_waiver_supported, cap_limit=excluded.cap_limit,
                    degree_track=excluded.degree_track, priority=excluded.priority, notes=excluded.notes,
                    updated_at=datetime('now')
                """,
                (
                    row["id"].strip(),
                    row["name"].strip(),
                    row["country"].strip(),
                    row["aggregator"].strip(),
                    row["portal_url"].strip(),
                    float(row["fee_usd"]),
                    waiver,
                    int(row["cap_limit"]),
                    row["degree_track"].strip(),
                    int(row["priority"]),
                    row["notes"].strip(),
                ),
            )
            count += 1
    conn.commit()
    return count


def _set_nested(obj: dict[str, Any], dotted: str, value: Any) -> None:
    parts = dotted.split(".")
    cur = obj
    for part in parts[:-1]:
        if part not in cur or not isinstance(cur[part], dict):
            cur[part] = {}
        cur = cur[part]
    cur[parts[-1]] = value


def _get_nested(obj: dict[str, Any], dotted: str) -> Any:
    cur: Any = obj
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _matches_any(blob: str, keywords: tuple[str, ...]) -> bool:
    return any(re.search(rf"\b{re.escape(kw)}\b", blob) is not None for kw in keywords)


def map_controls(controls: list[dict[str, Any]], profile: dict[str, Any]) -> list[dict[str, Any]]:
    """Map extracted DOM controls to profile fields or HITL flags."""
    results: list[dict[str, Any]] = []
    for ctrl in controls:
        if ctrl.get("type") == "hidden":
            continue
        blob_raw = " ".join(
            str(ctrl.get(k, "") or "") for k in ("label", "placeholder", "name", "id", "autocomplete")
        ).lower()
        blob = re.sub(r"[_-]+", " ", blob_raw)

        if _matches_any(blob, HITL_KEYWORDS):
            results.append({"selector": ctrl["selector"], "label": ctrl.get("label", ""), "action": "hitl_review", "profile_key": None, "value": None, "reason": "Sensitive gate"})
            continue

        matched_key = None
        for keywords, key in FIELD_RULES:
            if _matches_any(blob, keywords):
                matched_key = key
                break

        if not matched_key:
            results.append({"selector": ctrl["selector"], "label": ctrl.get("label", ""), "action": "hitl_review", "profile_key": None, "value": None, "reason": "No profile match"})
            continue

        val = _get_nested(profile, matched_key)
        if not val:
            results.append({"selector": ctrl["selector"], "label": ctrl.get("label", ""), "action": "hitl_review", "profile_key": matched_key, "value": None, "reason": "Empty profile field"})
            continue

        action = "select" if ctrl.get("tag") == "select" else "fill"
        results.append({"selector": ctrl["selector"], "label": ctrl.get("label", ""), "action": action, "profile_key": matched_key, "value": str(val), "reason": ""})
    return results


def cmd_init(ws: Path) -> int:
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "runs").mkdir(exist_ok=True)
    profile_path = ws / "profile.json"
    targets_path = ws / "targets.csv"
    db_path = ws / "applications.db"

    if not profile_path.exists():
        shutil.copy2(TEMPLATE_PROFILE, profile_path)
    if not targets_path.exists():
        shutil.copy2(DEFAULT_CATALOG, targets_path)

    conn = connect_db(db_path)
    total = seed_catalog(conn, targets_path)
    conn.close()
    print(f"Initialized Apply Anywhere workspace at {ws} ({total} targets).")
    return 0


def cmd_addinfo(ws: Path, sets: list[str], docs_dir: str | None) -> int:
    profile_path = ws / "profile.json"
    if not profile_path.exists():
        cmd_init(ws)
    profile = json.loads(profile_path.read_text(encoding="utf-8"))

    for kv in sets:
        if "=" not in kv:
            raise SystemExit(f"Expected key=value, got: {kv}")
        k, v = kv.split("=", 1)
        parsed: Any = v
        if v.lower() in {"true", "false"}:
            parsed = v.lower() == "true"
        _set_nested(profile, k.strip(), parsed)

    if docs_dir:
        dpath = Path(docs_dir).expanduser().resolve()
        if not dpath.exists():
            raise SystemExit(f"Documents directory not found: {dpath}")
        _set_nested(profile, "documents.docs_dir", str(dpath))
        found = [str(p) for p in sorted(dpath.iterdir()) if p.is_file()]
        _set_nested(profile, "documents.scanned_files", found)
        print(f"Indexed {len(found)} file(s) from {dpath}")

    first = _get_nested(profile, "candidate.first_name") or ""
    last = _get_nested(profile, "candidate.last_name") or ""
    if first and last and not _get_nested(profile, "candidate.full_name"):
        _set_nested(profile, "candidate.full_name", f"{first} {last}")

    profile_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    print(f"Updated {profile_path}")
    return 0


def cmd_list(ws: Path, free_only: bool, region: str | None, status: str | None) -> int:
    db_path = ws / "applications.db"
    if not db_path.exists():
        cmd_init(ws)
    conn = connect_db(db_path)
    clauses: list[str] = []
    params: list[Any] = []
    if free_only:
        clauses.append("(fee_usd = 0 OR fee_waiver_supported = 1)")
    if region:
        clauses.append("lower(country) LIKE ?")
        params.append(f"%{region.lower()}%")
    if status:
        clauses.append("status = ?")
        params.append(status)

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = conn.execute(
        f"SELECT * FROM targets {where} ORDER BY priority ASC, fee_usd ASC, name ASC",
        params,
    ).fetchall()
    conn.close()

    for r in rows:
        waiver = "waiver" if r["fee_waiver_supported"] else "no-waiver"
        print(f"[P{r['priority']}] {r['id']:12} | {r['country']:25} | ${r['fee_usd']:5.0f} ({waiver:9}) | {r['status']:11} | {r['name']} | {r['portal_url']}")
    print(f"Total shown: {len(rows)}")
    return 0


def cmd_next(ws: Path, free_only: bool) -> int:
    db_path = ws / "applications.db"
    if not db_path.exists():
        cmd_init(ws)
    conn = connect_db(db_path)
    fee_clause = "AND (fee_usd = 0 OR fee_waiver_supported = 1)" if free_only else ""
    row = conn.execute(
        f"SELECT * FROM targets WHERE status = 'queued' {fee_clause} ORDER BY priority ASC, fee_usd ASC, name ASC LIMIT 1"
    ).fetchone()
    conn.close()
    if not row:
        print("No queued targets found.")
        return 0
    print(json.dumps(dict(row), indent=2))
    return 0


def cmd_status(ws: Path, target_id: str | None, new_status: str | None) -> int:
    db_path = ws / "applications.db"
    if not db_path.exists():
        cmd_init(ws)
    conn = connect_db(db_path)
    if target_id and new_status:
        conn.execute(
            "UPDATE targets SET status = ?, updated_at = datetime('now') WHERE id = ?",
            (new_status, target_id),
        )
        conn.commit()
        print(f"Updated {target_id} -> {new_status}")
    rows = conn.execute("SELECT status, COUNT(*) AS cnt FROM targets GROUP BY status ORDER BY status").fetchall()
    conn.close()
    for r in rows:
        print(f"{r['status']:14} : {r['cnt']}")
    return 0


def cmd_portal(ws: Path, url: str, target_id: str, fill_draft: bool, headless: bool) -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise SystemExit("Playwright missing. Run: pip install playwright && playwright install firefox") from exc

    profile_path = ws / "profile.json"
    if not profile_path.exists():
        cmd_init(ws)
    profile = json.loads(profile_path.read_text(encoding="utf-8"))

    extract_js = """() => Array.from(document.querySelectorAll('input, select, textarea')).map((el, idx) => {
        const lbl = el.id ? document.querySelector('label[for="' + CSS.escape(el.id) + '"]') : null;
        return {
            selector: el.id ? '#' + CSS.escape(el.id) : (el.name ? el.tagName.toLowerCase() + '[name="' + el.name + '"]' : el.tagName.toLowerCase() + ':nth-of-type(' + (idx+1) + ')'),
            tag: el.tagName.toLowerCase(),
            type: (el.type || '').toLowerCase(),
            name: el.name || '',
            id: el.id || '',
            placeholder: el.getAttribute('placeholder') || '',
            autocomplete: el.getAttribute('autocomplete') || '',
            label: lbl ? lbl.innerText.trim() : (el.getAttribute('aria-label') || '')
        };
    })"""

    with sync_playwright() as p:
        browser = p.firefox.launch(headless=headless)
        page = browser.new_page()
        page.goto(url, wait_until="load", timeout=45000)
        try:
            page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass
        controls = page.evaluate(extract_js)
        mapped = map_controls(controls, profile)
        html_low = page.content().lower()
        gates = [g for g in ("recaptcha", "hcaptcha", "turnstile", "cap-embed.js") if g in html_low]

        if fill_draft:
            for item in mapped:
                if item["action"] == "fill" and item["value"]:
                    page.locator(item["selector"]).first.fill(item["value"])
                elif item["action"] == "select" and item["value"]:
                    try:
                        page.locator(item["selector"]).first.select_option(label=item["value"])
                    except Exception:
                        pass

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = ws / "runs" / f"{target_id}_{stamp}.json"
        shot_path = ws / "runs" / f"{target_id}_{stamp}.png"
        page.screenshot(path=str(shot_path), full_page=True)
        report = {
            "target_id": target_id,
            "url": page.url,
            "controls": len(mapped),
            "matched_count": sum(1 for m in mapped if m["action"] != "hitl_review"),
            "hitl_count": sum(1 for m in mapped if m["action"] == "hitl_review"),
            "gates": gates,
            "mappings": mapped,
            "screenshot": str(shot_path),
        }
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        if fill_draft and not headless:
            input("Draft filled in Firefox. Review fields, solve any CAPTCHA/OTP, and submit manually. Press Enter to close...")
        browser.close()

    print(json.dumps({
        "target_id": target_id,
        "matched_count": report["matched_count"],
        "hitl_count": report["hitl_count"],
        "gates": gates,
        "report_path": str(out_path),
    }, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="apply-anywhere", description="Apply Anywhere portable engine")
    p.add_argument("--workspace", default=None, help="Override .apply-anywhere workspace path")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="Initialize workspace profile, catalog, and SQLite DB")

    p_add = sub.add_parser("addinfo", help="Set nested profile fields and index a documents folder")
    p_add.add_argument("--set", dest="sets", action="append", default=[], help="key=value (e.g. candidate.email=you@example.com)")
    p_add.add_argument("--docs-dir", default=None, help="Folder containing transcripts, IDs, photo, and signature")

    p_list = sub.add_parser("list", help="List universities and aggregators")
    p_list.add_argument("--free-only", action="store_true")
    p_list.add_argument("--region", default=None)
    p_list.add_argument("--status", default=None)

    p_next = sub.add_parser("next", help="Show the next highest-priority queued target")
    p_next.add_argument("--all-fees", action="store_true")

    p_stat = sub.add_parser("status", help="Show or update target status")
    p_stat.add_argument("--id", dest="target_id", default=None)
    p_stat.add_argument("--set", dest="new_status", default=None)

    p_insp = sub.add_parser("inspect", help="Inspect a portal URL in headless Firefox")
    p_insp.add_argument("url")
    p_insp.add_argument("--id", dest="target_id", default="ad-hoc")

    p_fill = sub.add_parser("fill", help="Fill verified fields in Firefox and pause before submit")
    p_fill.add_argument("url")
    p_fill.add_argument("--id", dest="target_id", default="ad-hoc")
    p_fill.add_argument("--headless", action="store_true")

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    ws = workspace_dir(args.workspace)
    if args.cmd == "init":
        return cmd_init(ws)
    if args.cmd == "addinfo":
        return cmd_addinfo(ws, args.sets, args.docs_dir)
    if args.cmd == "list":
        return cmd_list(ws, args.free_only, args.region, args.status)
    if args.cmd == "next":
        return cmd_next(ws, free_only=not args.all_fees)
    if args.cmd == "status":
        return cmd_status(ws, args.target_id, args.new_status)
    if args.cmd == "inspect":
        return cmd_portal(ws, args.url, args.target_id, fill_draft=False, headless=True)
    if args.cmd == "fill":
        return cmd_portal(ws, args.url, args.target_id, fill_draft=True, headless=args.headless)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

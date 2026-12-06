"""Portable Apply Anywhere CLI engine for profile management, target queue, and HITL form inspection/fill."""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Any

VALID_STATUSES = (
    "queued",
    "in_progress",
    "hitl_review",
    "submitted",
    "admitted",
    "rejected",
    "withdrawn",
)

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")

DOC_CLASSIFIERS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("passport",), "documents.passport"),
    (("transcript", "marksheet", "marks", "grade_sheet", "report_card"), "documents.transcript"),
    (("signature", "sign"), "documents.signature"),
    (("photo", "headshot", "portrait", "passport_photo", "avatar"), "documents.photo"),
    (("resume", "cv"), "documents.cv_resume"),
)

# Each rule: (include_keywords, exclude_keywords, candidate_profile_keys, confidence)
FIELD_RULES: tuple[tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...], str], ...] = (
    (("why us", "why this university", "why college", "why apply here"), (), ("why_us", "extracurriculars.essays.statement_core"), "high"),
    (("why major", "academic interest", "why computer science", "intended study"), (), ("why_major", "extracurriculars.essays.why_major", "extracurriculars.essays.statement_core"), "high"),
    (("statement of purpose", "personal statement", "essay", "motivation letter", "why do you want"), (), ("statement_core", "extracurriculars.essays.statement_core"), "high"),
    (("bio", "about yourself", "summary", "activities", "extracurricular"), (), ("bio_short", "extracurriculars.essays.bio_short"), "medium"),
    (("father occupation", "parent 1 occupation", "father job"), (), ("family.father_occupation",), "high"),
    (("mother occupation", "parent 2 occupation", "mother job"), (), ("family.mother_occupation",), "high"),
    (("father", "guardian", "parent 1"), ("occupation", "job", "email", "phone"), ("family.father_name",), "high"),
    (("mother", "parent 2"), ("occupation", "job", "email", "phone"), ("family.mother_name",), "high"),
    (("family income", "household income", "annual income"), (), ("family.annual_family_income_display",), "high"),
    (("bday month", "birthdate m", "birth month", "dob month", "month of birth"), (), ("candidate.dob.month_name", "candidate.dob.month_num"), "high"),
    (("bday day", "birthdate d", "birth day", "dob day", "day of birth"), (), ("candidate.dob.day",), "high"),
    (("bday year", "birthdate y", "birth year", "dob year", "year of birth"), (), ("candidate.dob.year",), "high"),
    (("date of birth", "birth date", "birthdate", "dob", "bday"), (), ("candidate.dob.iso", "candidate.dob.dd_mm_yyyy"), "high"),
    (("graduation year", "passing year", "expected graduation"), (), ("academics.graduation_year",), "high"),
    (("first name", "given name", "fname", "given-name"), (), ("candidate.first_name",), "high"),
    (("middle name", "mname", "additional-name"), (), ("candidate.middle_name",), "high"),
    (("last name", "surname", "family name", "lname", "family-name"), (), ("candidate.last_name",), "high"),
    (("preferred name", "alias", "nickname"), (), ("candidate.alias",), "high"),
    (("full name", "applicant name", "student name", "candidate name"), (), ("candidate.full_name",), "high"),
    (("gender", "sex"), (), ("candidate.gender",), "high"),
    (("email", "e mail"), ("parent", "guardian", "counselor", "recommender"), ("candidate.email",), "high"),
    (("phone", "mobile", "telephone", "contact number", "tel"), ("parent", "guardian", "emergency", "recommender"), ("candidate.phone",), "high"),
    (("address line 2", "address2", "apartment", "suite", "apt"), (), ("candidate.address.line2",), "high"),
    (("street", "address line", "address1", "residential address", "street address"), ("email",), ("candidate.address.line1",), "high"),
    (("district",), (), ("candidate.address.district",), "high"),
    (("city", "town"), ("birth", "school"), ("candidate.address.city",), "high"),
    (("state", "province", "region"), (), ("candidate.address.state",), "high"),
    (("postal", "zip", "pincode", "pin code"), ("otp", "verification", "security"), ("candidate.address.postal_code",), "high"),
    (("passport number", "passport no", "passport id"), (), ("candidate.passport.number",), "high"),
    (("passport expiry", "passport expiration"), (), ("candidate.passport.expiry_iso",), "high"),
    (("issuing country", "passport country"), (), ("candidate.passport.issuing_country",), "high"),
    (("nationality", "citizenship", "country of citizenship"), (), ("candidate.nationality", "candidate.citizenship_country"), "high"),
    (("school country", "institution country"), (), ("academics.current_school.country",), "high"),
    (("country",), ("citizenship", "nationality", "birth", "issuing", "school"), ("candidate.address.country", "candidate.nationality"), "medium"),
    (("ceeb", "school code", "institution code"), (), ("academics.current_school.school_code",), "high"),
    (("board", "curriculum", "exam board"), (), ("academics.current_school.board",), "high"),
    (("school", "high school", "current school", "institution"), ("intended", "target", "code", "country", "city"), ("academics.current_school.name",), "high"),
    (("intended major", "field of study", "academic interest", "major"), (), ("academics.intended_major",), "high"),
    (("intended degree", "degree level", "program level"), (), ("academics.intended_degree",), "high"),
    (("intake", "start term", "entry term", "semester"), (), ("academics.preferred_intake",), "medium"),
    (("gpa", "cgpa", "grade point", "overall percentage"), (), ("academics.gpa_or_percentage",), "medium"),
    (("sat score", "sat total"), (), ("academics.standardized_tests.sat",), "high"),
    (("act score", "act composite"), (), ("academics.standardized_tests.act",), "high"),
    (("ielts",), (), ("academics.standardized_tests.ielts",), "high"),
    (("toefl",), (), ("academics.standardized_tests.toefl",), "high"),
    (("duolingo", "det score"), (), ("academics.standardized_tests.duolingo",), "high"),
    (("gre score", "gre"), ("degree", "grade", "agree"), ("academics.standardized_tests.gre",), "high"),
)

FILE_RULES: tuple[tuple[tuple[str, ...], str], ...] = (
    (("transcript", "marksheet", "grade", "academic record"), "documents.transcript"),
    (("passport", "national id", "identity"), "documents.passport"),
    (("signature", "sign"), "documents.signature"),
    (("photo", "headshot", "picture", "portrait"), "documents.photo"),
    (("resume", "cv", "curriculum vitae"), "documents.cv_resume"),
)

HITL_KEYWORDS = (
    "captcha",
    "recaptcha",
    "turnstile",
    "hcaptcha",
    "otp",
    "verification code",
    "security pin",
    "one time password",
    "password",
    "passcode",
    "card number",
    "cvv",
    "cvc",
    "payment",
    "credit card",
    "debit card",
    "ssn",
    "social security",
)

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
    degree_level TEXT NOT NULL DEFAULT 'UG',
    deadline_window TEXT NOT NULL DEFAULT '',
    required_tests TEXT NOT NULL DEFAULT '',
    funding_notes TEXT NOT NULL DEFAULT '',
    priority INTEGER NOT NULL DEFAULT 3,
    status TEXT NOT NULL DEFAULT 'queued',
    notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

MIGRATION_COLUMNS: tuple[tuple[str, str], ...] = (
    ("degree_level", "TEXT NOT NULL DEFAULT 'UG'"),
    ("deadline_window", "TEXT NOT NULL DEFAULT ''"),
    ("required_tests", "TEXT NOT NULL DEFAULT ''"),
    ("funding_notes", "TEXT NOT NULL DEFAULT ''"),
)


def _resolve_references_dir() -> Path:
    here = Path(__file__).resolve()
    for candidate in (here.parent / "references", here.parent.parent / "references"):
        if (candidate / "targets_catalog.csv").exists() and (candidate / "profile_template.json").exists():
            return candidate
    try:
        from importlib.resources import files

        pkg_ref = Path(str(files("apply_anywhere").joinpath("references")))
        if (pkg_ref / "targets_catalog.csv").exists():
            return pkg_ref
    except Exception:
        pass
    return here.parent.parent / "references"


REFERENCES_DIR = _resolve_references_dir()
TEMPLATE_PROFILE = REFERENCES_DIR / "profile_template.json"
DEFAULT_CATALOG = REFERENCES_DIR / "targets_catalog.csv"


def workspace_dir(base: str | None) -> Path:
    return Path(base).resolve() if base else (Path.cwd() / ".apply-anywhere")


def connect_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    existing = {row["name"] for row in conn.execute("PRAGMA table_info(targets)").fetchall()}
    for col, col_def in MIGRATION_COLUMNS:
        if col not in existing:
            conn.execute(f"ALTER TABLE targets ADD COLUMN {col} {col_def}")
    conn.commit()
    return conn


def seed_catalog(conn: sqlite3.Connection, csv_path: Path) -> int:
    count = 0
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            waiver = 1 if (row.get("fee_waiver_supported") or "").strip().lower() == "true" else 0
            conn.execute(
                """
                INSERT INTO targets (
                    id, name, country, aggregator, portal_url, fee_usd, fee_waiver_supported,
                    cap_limit, degree_track, degree_level, deadline_window, required_tests,
                    funding_notes, priority, notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name, country=excluded.country, aggregator=excluded.aggregator,
                    portal_url=excluded.portal_url, fee_usd=excluded.fee_usd,
                    fee_waiver_supported=excluded.fee_waiver_supported, cap_limit=excluded.cap_limit,
                    degree_track=excluded.degree_track, degree_level=excluded.degree_level,
                    deadline_window=excluded.deadline_window, required_tests=excluded.required_tests,
                    funding_notes=excluded.funding_notes, priority=excluded.priority, notes=excluded.notes,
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
                    (row.get("degree_track") or "").strip(),
                    (row.get("degree_level") or "UG").strip(),
                    (row.get("deadline_window") or "").strip(),
                    (row.get("required_tests") or "").strip(),
                    (row.get("funding_notes") or "").strip(),
                    int(row["priority"]),
                    (row.get("notes") or "").strip(),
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


def _parse_cli_value(raw: str) -> Any:
    low = raw.strip().lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low == "null":
        return None
    if raw.startswith("[") and raw.endswith("]"):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass
    return raw


def _derive_dob_fields(profile: dict[str, Any]) -> None:
    iso_val = (_get_nested(profile, "candidate.dob.iso") or "").strip()
    if not iso_val:
        return
    try:
        dt = datetime.strptime(iso_val, "%Y-%m-%d")
    except ValueError:
        return
    derived = {
        "candidate.dob.year": dt.strftime("%Y"),
        "candidate.dob.month_num": dt.strftime("%m"),
        "candidate.dob.month_name": dt.strftime("%B"),
        "candidate.dob.day": dt.strftime("%d"),
        "candidate.dob.dd_mm_yyyy": dt.strftime("%d-%m-%Y"),
        "candidate.dob.mm_dd_yyyy": dt.strftime("%m/%d/%Y"),
        "candidate.dob.display": dt.strftime("%d %B %Y"),
    }
    for key, val in derived.items():
        if not _get_nested(profile, key):
            _set_nested(profile, key, val)


def _classify_documents(profile: dict[str, Any], found_paths: list[Path]) -> None:
    certs: list[str] = []
    for fpath in found_paths:
        stem = re.sub(r"[_-]+", " ", fpath.stem.lower())
        matched = False
        for tokens, dest_key in DOC_CLASSIFIERS:
            if any(tok in stem for tok in tokens):
                if not _get_nested(profile, dest_key):
                    _set_nested(profile, dest_key, str(fpath))
                matched = True
                break
        if not matched and ("cert" in stem or "award" in stem or "diploma" in stem):
            certs.append(str(fpath))
    if certs and not _get_nested(profile, "documents.certificates"):
        _set_nested(profile, "documents.certificates", certs)


def validate_profile(profile: dict[str, Any]) -> dict[str, Any]:
    """Validate applicant profile format and international application readiness."""
    errors: list[str] = []
    warnings: list[str] = []
    missing_prereqs: list[str] = []

    email = (_get_nested(profile, "candidate.email") or "").strip()
    if email and not EMAIL_RE.match(email):
        errors.append(f"Invalid email format: {email}")
    elif not email:
        missing_prereqs.append("candidate.email")

    phone = (_get_nested(profile, "candidate.phone") or "").strip()
    if phone:
        digits = re.sub(r"\D", "", phone)
        if not (7 <= len(digits) <= 15):
            errors.append(f"Invalid phone digit count ({len(digits)} digits): {phone}")
        if not phone.startswith("+"):
            warnings.append("Phone is missing country code prefix (e.g. +91... / +1...).")
    else:
        missing_prereqs.append("candidate.phone")

    dob_iso = (_get_nested(profile, "candidate.dob.iso") or "").strip()
    if dob_iso:
        try:
            datetime.strptime(dob_iso, "%Y-%m-%d")
        except ValueError:
            errors.append(f"Invalid candidate.dob.iso (expected YYYY-MM-DD): {dob_iso}")
    else:
        missing_prereqs.append("candidate.dob.iso")

    if not (_get_nested(profile, "candidate.full_name") or _get_nested(profile, "candidate.first_name")):
        missing_prereqs.append("candidate.full_name")
    if not (_get_nested(profile, "candidate.nationality") or _get_nested(profile, "candidate.citizenship_country")):
        missing_prereqs.append("candidate.nationality")

    if not _get_nested(profile, "documents.passport") and not _get_nested(profile, "candidate.passport.number"):
        missing_prereqs.append("passport (document or number)")
    if not _get_nested(profile, "documents.transcript"):
        missing_prereqs.append("documents.transcript")

    tests = _get_nested(profile, "academics.standardized_tests") or {}
    if not any(tests.get(k) for k in ("ielts", "toefl", "duolingo", "sat", "act", "gre")):
        warnings.append("No standardized or English proficiency test scores set in academics.standardized_tests.")

    for doc_key in ("photo", "signature", "transcript", "passport", "cv_resume"):
        doc_path = _get_nested(profile, f"documents.{doc_key}")
        if doc_path and not Path(str(doc_path)).exists():
            warnings.append(f"Indexed document missing on disk ({doc_key}): {doc_path}")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "missing_prereqs": missing_prereqs,
    }


def _matches_any(blob: str, keywords: tuple[str, ...]) -> bool:
    return any(re.search(rf"\b{re.escape(kw)}\b", blob) is not None for kw in keywords)


def _resolve_profile_value(profile: dict[str, Any], candidates: tuple[str, ...], target_id: str | None) -> tuple[str | None, Any]:
    for key in candidates:
        if "." not in key and target_id:
            per_target_key = f"drafts.{target_id}.{key}"
            val = _get_nested(profile, per_target_key)
            if val not in (None, "", []):
                return per_target_key, val
            continue
        if "." in key:
            val = _get_nested(profile, key)
            if val not in (None, "", []):
                return key, val
    fallback = next((k for k in candidates if "." in k), candidates[0])
    return fallback, None


def map_controls(
    controls: list[dict[str, Any]],
    profile: dict[str, Any],
    target_id: str | None = None,
) -> list[dict[str, Any]]:
    """Map extracted DOM controls to profile fields, uploads, or HITL gates."""
    results: list[dict[str, Any]] = []
    for ctrl in controls:
        ctype = (ctrl.get("type") or "").lower()
        if ctype == "hidden" or ctrl.get("visible") is False or ctrl.get("disabled") is True:
            continue

        blob_raw = " ".join(
            str(ctrl.get(k, "") or "")
            for k in ("label", "placeholder", "name", "id", "autocomplete", "role")
        ).lower()
        blob = re.sub(r"[_-]+", " ", blob_raw)
        frame_idx = int(ctrl.get("frame_index", 0) or 0)

        if _matches_any(blob, HITL_KEYWORDS):
            results.append({
                "selector": ctrl["selector"],
                "frame_index": frame_idx,
                "label": ctrl.get("label", ""),
                "action": "hitl_review",
                "profile_key": None,
                "value": None,
                "confidence": "none",
                "reason": "Sensitive gate",
            })
            continue

        if ctype == "file":
            matched_doc_key = None
            for kw, doc_key in FILE_RULES:
                if _matches_any(blob, kw):
                    matched_doc_key = doc_key
                    break
            if not matched_doc_key:
                results.append({
                    "selector": ctrl["selector"],
                    "frame_index": frame_idx,
                    "label": ctrl.get("label", ""),
                    "action": "hitl_review",
                    "profile_key": None,
                    "value": None,
                    "confidence": "none",
                    "reason": "Unmapped file upload",
                })
                continue
            doc_val = _get_nested(profile, matched_doc_key)
            if doc_val and Path(str(doc_val)).exists():
                results.append({
                    "selector": ctrl["selector"],
                    "frame_index": frame_idx,
                    "label": ctrl.get("label", ""),
                    "action": "upload",
                    "profile_key": matched_doc_key,
                    "value": str(doc_val),
                    "confidence": "high",
                    "reason": "",
                })
            else:
                results.append({
                    "selector": ctrl["selector"],
                    "frame_index": frame_idx,
                    "label": ctrl.get("label", ""),
                    "action": "hitl_review",
                    "profile_key": matched_doc_key,
                    "value": None,
                    "confidence": "none",
                    "reason": "Missing or nonexistent local file",
                })
            continue

        matched_candidates: tuple[str, ...] | None = None
        confidence = "none"
        for include_kw, exclude_kw, candidates, conf in FIELD_RULES:
            if _matches_any(blob, include_kw) and (not exclude_kw or not _matches_any(blob, exclude_kw)):
                matched_candidates = candidates
                confidence = conf
                break

        if not matched_candidates:
            results.append({
                "selector": ctrl["selector"],
                "frame_index": frame_idx,
                "label": ctrl.get("label", ""),
                "action": "hitl_review",
                "profile_key": None,
                "value": None,
                "confidence": "none",
                "reason": "No profile match",
            })
            continue

        resolved_key, val = _resolve_profile_value(profile, matched_candidates, target_id)
        if val in (None, "", []):
            results.append({
                "selector": ctrl["selector"],
                "frame_index": frame_idx,
                "label": ctrl.get("label", ""),
                "action": "hitl_review",
                "profile_key": resolved_key,
                "value": None,
                "confidence": confidence,
                "reason": "Empty profile field",
            })
            continue

        tag = (ctrl.get("tag") or "").lower()
        role = (ctrl.get("role") or "").lower()
        if tag == "select":
            action = "select"
        elif role == "combobox":
            action = "combobox"
        elif ctype == "checkbox":
            action = "check"
        elif ctype == "radio":
            action = "radio"
        else:
            action = "fill"

        results.append({
            "selector": ctrl["selector"],
            "frame_index": frame_idx,
            "label": ctrl.get("label", ""),
            "action": action,
            "profile_key": resolved_key,
            "value": str(val),
            "confidence": confidence,
            "reason": "",
        })
    return results


def _ensure_initialized(ws: Path) -> None:
    if not (ws / "profile.json").exists() or not (ws / "applications.db").exists():
        cmd_init(ws)


def cmd_init(ws: Path) -> int:
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "runs").mkdir(exist_ok=True)
    (ws / "browser_state").mkdir(exist_ok=True)
    profile_path = ws / "profile.json"
    targets_path = ws / "targets.csv"
    db_path = ws / "applications.db"

    if not profile_path.exists():
        shutil.copy2(TEMPLATE_PROFILE, profile_path)
    if not targets_path.exists():
        shutil.copy2(DEFAULT_CATALOG, targets_path)

    with closing(connect_db(db_path)) as conn:
        total = seed_catalog(conn, targets_path)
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
        _set_nested(profile, k.strip(), _parse_cli_value(v))

    if docs_dir:
        dpath = Path(docs_dir).expanduser().resolve()
        if not dpath.exists():
            raise SystemExit(f"Documents directory not found: {dpath}")
        _set_nested(profile, "documents.docs_dir", str(dpath))
        found_paths = [p for p in sorted(dpath.iterdir()) if p.is_file()]
        _set_nested(profile, "documents.scanned_files", [str(p) for p in found_paths])
        _classify_documents(profile, found_paths)
        print(f"Indexed {len(found_paths)} file(s) from {dpath}")

    first = (_get_nested(profile, "candidate.first_name") or "").strip()
    middle = (_get_nested(profile, "candidate.middle_name") or "").strip()
    last = (_get_nested(profile, "candidate.last_name") or "").strip()
    if first and last and not _get_nested(profile, "candidate.full_name"):
        parts = [p for p in (first, middle, last) if p]
        _set_nested(profile, "candidate.full_name", " ".join(parts))

    _derive_dob_fields(profile)
    profile_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    print(f"Updated {profile_path}")

    report = validate_profile(profile)
    for err in report["errors"]:
        print(f"[VALIDATION ERROR] {err}", file=sys.stderr)
    for warn in report["warnings"]:
        print(f"[WARNING] {warn}")
    return 0


def cmd_validate(ws: Path, strict: bool) -> int:
    _ensure_initialized(ws)
    profile = json.loads((ws / "profile.json").read_text(encoding="utf-8"))
    report = validate_profile(profile)
    print(json.dumps(report, indent=2))
    if strict and not report["valid"]:
        return 1
    return 0


def cmd_draft_set(ws: Path, target_id: str, key: str, text: str | None, file_path: str | None) -> int:
    _ensure_initialized(ws)
    if file_path:
        content = Path(file_path).expanduser().read_text(encoding="utf-8").strip()
    elif text is not None:
        content = text.strip()
    else:
        raise SystemExit("Provide either --text or --file.")

    profile_path = ws / "profile.json"
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    _set_nested(profile, f"drafts.{target_id}.{key}", content)
    profile_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    words = len(content.split())
    print(f"Saved draft drafts.{target_id}.{key} ({words} words).")
    return 0


def cmd_add_target(
    ws: Path,
    target_id: str,
    name: str,
    country: str,
    url: str,
    aggregator: str,
    fee_usd: float,
    fee_waiver: bool,
    cap_limit: int,
    degree_track: str,
    degree_level: str,
    deadline_window: str,
    required_tests: str,
    funding_notes: str,
    priority: int,
    notes: str,
) -> int:
    _ensure_initialized(ws)
    if not url.startswith("https://"):
        raise SystemExit("Portal URL must start with https://")

    with closing(connect_db(ws / "applications.db")) as conn:
        conn.execute(
            """
            INSERT INTO targets (
                id, name, country, aggregator, portal_url, fee_usd, fee_waiver_supported,
                cap_limit, degree_track, degree_level, deadline_window, required_tests,
                funding_notes, priority, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name=excluded.name, country=excluded.country, aggregator=excluded.aggregator,
                portal_url=excluded.portal_url, fee_usd=excluded.fee_usd,
                fee_waiver_supported=excluded.fee_waiver_supported, cap_limit=excluded.cap_limit,
                degree_track=excluded.degree_track, degree_level=excluded.degree_level,
                deadline_window=excluded.deadline_window, required_tests=excluded.required_tests,
                funding_notes=excluded.funding_notes, priority=excluded.priority, notes=excluded.notes,
                updated_at=datetime('now')
            """,
            (
                target_id.strip(),
                name.strip(),
                country.strip(),
                aggregator.strip(),
                url.strip(),
                fee_usd,
                1 if fee_waiver else 0,
                cap_limit,
                degree_track.strip(),
                degree_level.strip(),
                deadline_window.strip(),
                required_tests.strip(),
                funding_notes.strip(),
                priority,
                notes.strip(),
            ),
        )
        conn.commit()

    targets_csv = ws / "targets.csv"
    if targets_csv.exists():
        with targets_csv.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            fieldnames = list(reader.fieldnames or [])
            rows = [r for r in reader if r.get("id", "").strip() != target_id.strip()]
        required_cols = [
            "id", "name", "country", "aggregator", "portal_url", "fee_usd",
            "fee_waiver_supported", "cap_limit", "degree_track", "degree_level",
            "deadline_window", "required_tests", "funding_notes", "priority", "notes",
        ]
        for col in required_cols:
            if col not in fieldnames:
                fieldnames.append(col)
        rows.append({
            "id": target_id.strip(),
            "name": name.strip(),
            "country": country.strip(),
            "aggregator": aggregator.strip(),
            "portal_url": url.strip(),
            "fee_usd": str(fee_usd),
            "fee_waiver_supported": "true" if fee_waiver else "false",
            "cap_limit": str(cap_limit),
            "degree_track": degree_track.strip(),
            "degree_level": degree_level.strip(),
            "deadline_window": deadline_window.strip(),
            "required_tests": required_tests.strip(),
            "funding_notes": funding_notes.strip(),
            "priority": str(priority),
            "notes": notes.strip(),
        })
        with targets_csv.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    print(f"Saved target '{target_id}' ({name}) -> {url}")
    return 0


def cmd_list(
    ws: Path,
    free_only: bool,
    region: str | None,
    status: str | None,
    degree: str | None = None,
    aggregator: str | None = None,
    as_json: bool = False,
) -> int:
    _ensure_initialized(ws)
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
    if degree:
        clauses.append("lower(degree_level) LIKE ?")
        params.append(f"%{degree.lower()}%")
    if aggregator:
        clauses.append("lower(aggregator) = ?")
        params.append(aggregator.lower())

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with closing(connect_db(ws / "applications.db")) as conn:
        rows = conn.execute(
            f"SELECT * FROM targets {where} ORDER BY priority ASC, fee_usd ASC, name ASC",
            params,
        ).fetchall()

    if as_json:
        print(json.dumps([dict(r) for r in rows], indent=2))
        return 0

    for r in rows:
        waiver = "waiver" if r["fee_waiver_supported"] else "no-waiver"
        dl = r["deadline_window"] or "-"
        print(
            f"[P{r['priority']}] {r['id']:22} | {r['country']:22} | ${r['fee_usd']:5.0f} ({waiver:9}) "
            f"| {r['degree_level']:5} | {r['status']:11} | {r['name']} | {dl} | {r['portal_url']}"
        )
    print(f"Total shown: {len(rows)}")
    return 0


def cmd_next(ws: Path, free_only: bool) -> int:
    _ensure_initialized(ws)
    with closing(connect_db(ws / "applications.db")) as conn:
        fee_clause = "AND (fee_usd = 0 OR fee_waiver_supported = 1)" if free_only else ""
        row = conn.execute(
            f"SELECT * FROM targets WHERE status = 'queued' {fee_clause} ORDER BY priority ASC, fee_usd ASC, name ASC LIMIT 1"
        ).fetchone()
    if not row:
        print("No queued targets found.")
        return 0
    print(json.dumps(dict(row), indent=2))
    return 0


def cmd_status(ws: Path, target_id: str | None, new_status: str | None) -> int:
    _ensure_initialized(ws)
    with closing(connect_db(ws / "applications.db")) as conn:
        if target_id or new_status:
            if not (target_id and new_status):
                raise SystemExit("Both --id and --set are required when updating status.")
            if new_status not in VALID_STATUSES:
                raise SystemExit(f"Invalid status '{new_status}'. Choose from: {', '.join(VALID_STATUSES)}")
            cur = conn.execute(
                "UPDATE targets SET status = ?, updated_at = datetime('now') WHERE id = ?",
                (new_status, target_id),
            )
            if cur.rowcount == 0:
                raise SystemExit(f"Unknown target id: {target_id}")
            conn.commit()
            print(f"Updated {target_id} -> {new_status}")

        rows = conn.execute("SELECT status, COUNT(*) AS cnt FROM targets GROUP BY status ORDER BY status").fetchall()
        cap_warnings = conn.execute(
            """
            SELECT aggregator, MAX(cap_limit) AS cap, COUNT(*) AS active_cnt
            FROM targets
            WHERE cap_limit > 0
              AND status IN ('in_progress', 'hitl_review', 'submitted', 'admitted')
              AND id != aggregator
              AND id != replace(aggregator, '_', '-')
            GROUP BY aggregator
            HAVING active_cnt > cap
            """
        ).fetchall()

    for r in rows:
        print(f"{r['status']:14} : {r['cnt']}")
    for w in cap_warnings:
        print(f"[CAP WARNING] Aggregator '{w['aggregator']}' has {w['active_cnt']} active targets (cap {w['cap']}).")
    return 0


EXTRACT_FRAME_JS = """(frameIndex) => {
    const cssEscape = (v) => (window.CSS && CSS.escape) ? CSS.escape(v) : v.replace(/([^a-zA-Z0-9_-])/g, '\\\\$1');
    const isVisible = (el) => {
        const style = window.getComputedStyle(el);
        if (style.display === 'none' || style.visibility === 'hidden' || parseFloat(style.opacity || '1') === 0) return false;
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
    };
    const getLabel = (el) => {
        if (el.id) {
            const lbl = document.querySelector('label[for="' + cssEscape(el.id) + '"]');
            if (lbl && lbl.innerText) return lbl.innerText.trim();
        }
        const wrap = el.closest('label');
        if (wrap && wrap.innerText) return wrap.innerText.trim();
        const ariaBy = el.getAttribute('aria-labelledby');
        if (ariaBy) {
            const parts = ariaBy.split(/\\s+/).map(id => document.getElementById(id)?.innerText?.trim() || '').filter(Boolean);
            if (parts.length) return parts.join(' ');
        }
        return (el.getAttribute('aria-label') || '').trim();
    };
    const buildSelector = (el) => {
        if (el.id) return '#' + cssEscape(el.id);
        const tag = el.tagName.toLowerCase();
        if (el.name) return tag + '[name="' + cssEscape(el.name) + '"]';
        const parent = el.parentElement;
        if (!parent) return tag;
        const sameTag = Array.from(parent.children).filter(c => c.tagName === el.tagName);
        const idx = sameTag.indexOf(el) + 1;
        return buildSelector(parent) + ' > ' + tag + ':nth-of-type(' + idx + ')';
    };

    const nodes = Array.from(document.querySelectorAll('input, select, textarea, [role="combobox"]'));
    return nodes.map((el) => {
        const tag = el.tagName.toLowerCase();
        const options = tag === 'select'
            ? Array.from(el.options || []).map(o => ({ value: o.value || '', label: (o.textContent || '').trim() }))
            : [];
        return {
            frame_index: frameIndex,
            selector: buildSelector(el),
            tag: tag,
            type: (el.type || '').toLowerCase(),
            role: (el.getAttribute('role') || '').toLowerCase(),
            name: el.name || '',
            id: el.id || '',
            placeholder: el.getAttribute('placeholder') || '',
            autocomplete: el.getAttribute('autocomplete') || '',
            label: getLabel(el),
            visible: isVisible(el),
            disabled: Boolean(el.disabled || el.getAttribute('aria-disabled') === 'true'),
            options: options
        };
    });
}"""


def _select_matching_option(locator: Any, target_val: str) -> bool:
    try:
        locator.select_option(label=target_val, timeout=2500)
        return True
    except Exception:
        pass
    try:
        opts = locator.evaluate("el => Array.from(el.options || []).map(o => ({v: o.value, l: (o.textContent || '').trim()}))")
        low = target_val.strip().lower()
        for opt in opts:
            if opt["l"].lower() == low or opt["v"].lower() == low:
                locator.select_option(value=opt["v"], timeout=2500)
                return True
        for opt in opts:
            if low and (low in opt["l"].lower() or opt["l"].lower() in low):
                locator.select_option(value=opt["v"], timeout=2500)
                return True
    except Exception:
        return False
    return False


def _apply_mappings_to_page(page: Any, mapped: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    frames = page.frames
    for item in mapped:
        action = item["action"]
        val = item["value"]
        if action == "hitl_review" or not val:
            results.append({**item, "applied": False, "error": ""})
            continue
        frame_idx = int(item.get("frame_index", 0) or 0)
        frame = frames[frame_idx] if frame_idx < len(frames) else page.main_frame
        loc = frame.locator(item["selector"]).first
        applied = False
        err_msg = ""
        try:
            if not loc.is_visible(timeout=1500) or not loc.is_enabled(timeout=1500):
                results.append({**item, "applied": False, "error": "Control hidden or disabled"})
                continue
            if action == "fill":
                loc.fill(val, timeout=3000)
                applied = True
            elif action == "select":
                applied = _select_matching_option(loc, val)
                if not applied:
                    err_msg = f"Option '{val}' not matched"
            elif action == "check":
                if val.lower() in ("true", "1", "yes"):
                    loc.check(timeout=2500)
                    applied = True
            elif action == "radio":
                loc.check(timeout=2500)
                applied = True
            elif action == "upload":
                loc.set_input_files(val, timeout=4000)
                applied = True
            elif action == "combobox":
                loc.click(timeout=2500)
                page.keyboard.type(val)
                applied = True
        except Exception as exc:
            err_msg = str(exc)
        results.append({**item, "applied": applied, "error": err_msg})
    return results


def _resolve_session_name(ws: Path, target_id: str, session_override: str | None) -> str:
    if session_override:
        return re.sub(r"[^a-zA-Z0-9._-]", "_", session_override)
    db_path = ws / "applications.db"
    if db_path.exists():
        with closing(connect_db(db_path)) as conn:
            row = conn.execute("SELECT aggregator FROM targets WHERE id = ?", (target_id,)).fetchone()
        if row and row["aggregator"]:
            return re.sub(r"[^a-zA-Z0-9._-]", "_", row["aggregator"])
    return re.sub(r"[^a-zA-Z0-9._-]", "_", target_id)


def cmd_portal(
    ws: Path,
    url: str,
    target_id: str,
    fill_draft: bool,
    headless: bool,
    session_name: str | None = None,
) -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise SystemExit("Playwright missing. Run: pip install playwright && playwright install firefox") from exc

    _ensure_initialized(ws)
    profile = json.loads((ws / "profile.json").read_text(encoding="utf-8"))
    sess = _resolve_session_name(ws, target_id, session_name)
    state_path = ws / "browser_state" / f"{sess}.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.firefox.launch(headless=headless)
        ctx_kwargs: dict[str, Any] = {}
        if state_path.exists():
            ctx_kwargs["storage_state"] = str(state_path)
        context = browser.new_context(**ctx_kwargs)
        page = context.new_page()
        page.goto(url, wait_until="load", timeout=45000)
        try:
            page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass

        step_num = 1
        while True:
            controls: list[dict[str, Any]] = []
            for idx, frame in enumerate(page.frames):
                try:
                    controls.extend(frame.evaluate(EXTRACT_FRAME_JS, idx))
                except Exception:
                    continue

            mapped = map_controls(controls, profile, target_id=target_id)
            html_low = page.content().lower()
            gates = [g for g in ("recaptcha", "hcaptcha", "turnstile", "cap-embed.js") if g in html_low]

            if fill_draft:
                mapped = _apply_mappings_to_page(page, mapped)

            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            out_path = ws / "runs" / f"{target_id}_step{step_num}_{stamp}.json"
            shot_path = ws / "runs" / f"{target_id}_step{step_num}_{stamp}.png"
            page.screenshot(path=str(shot_path), full_page=True)
            report = {
                "target_id": target_id,
                "session": sess,
                "url": page.url,
                "controls": len(mapped),
                "matched_count": sum(1 for m in mapped if m["action"] != "hitl_review"),
                "applied_count": sum(1 for m in mapped if m.get("applied")),
                "hitl_count": sum(1 for m in mapped if m["action"] == "hitl_review"),
                "gates": gates,
                "mappings": mapped,
                "screenshot": str(shot_path),
            }
            out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

            print(json.dumps({
                "step": step_num,
                "target_id": target_id,
                "session": sess,
                "url": page.url,
                "matched_count": report["matched_count"],
                "applied_count": report["applied_count"],
                "hitl_count": report["hitl_count"],
                "gates": gates,
                "report_path": str(out_path),
            }, indent=2))

            if not (fill_draft and not headless):
                break
            choice = input("Review Firefox page, solve CAPTCHA/OTP or advance to next page. [Enter]=scan/fill next page, 'q'=save session & close: ").strip().lower()
            if choice == "q":
                break
            step_num += 1

        context.storage_state(path=str(state_path))
        context.close()
        browser.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="apply-anywhere", description="Apply Anywhere portable engine")
    p.add_argument("--workspace", default=None, help="Override .apply-anywhere workspace path")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="Initialize workspace profile, catalog, and SQLite DB")

    p_add = sub.add_parser("addinfo", help="Set nested profile fields and index a documents folder")
    p_add.add_argument("--set", dest="sets", action="append", default=[], help="key=value (e.g. candidate.email=you@example.com)")
    p_add.add_argument("--docs-dir", default=None, help="Folder containing transcripts, IDs, photo, and signature")

    p_val = sub.add_parser("validate", help="Validate profile formatting and international prerequisites")
    p_val.add_argument("--strict", action="store_true", help="Exit 1 if validation errors are found")

    p_draft = sub.add_parser("draft-set", help="Store a per-university draft answer in profile.json")
    p_draft.add_argument("--id", dest="target_id", required=True)
    p_draft.add_argument("--key", default="statement_core", help="Draft key (e.g. statement_core, why_us, why_major, bio_short)")
    p_draft.add_argument("--text", default=None)
    p_draft.add_argument("--file", dest="file_path", default=None)

    p_tgt = sub.add_parser("add-target", help="Add or update a custom university target")
    p_tgt.add_argument("--id", dest="target_id", required=True)
    p_tgt.add_argument("--name", required=True)
    p_tgt.add_argument("--country", required=True)
    p_tgt.add_argument("--url", required=True)
    p_tgt.add_argument("--aggregator", default="direct")
    p_tgt.add_argument("--fee-usd", type=float, default=0.0)
    p_tgt.add_argument("--fee-waiver", action="store_true")
    p_tgt.add_argument("--cap-limit", type=int, default=0)
    p_tgt.add_argument("--degree-track", default="")
    p_tgt.add_argument("--degree-level", default="UG")
    p_tgt.add_argument("--deadline", dest="deadline_window", default="")
    p_tgt.add_argument("--tests", dest="required_tests", default="")
    p_tgt.add_argument("--funding", dest="funding_notes", default="")
    p_tgt.add_argument("--priority", type=int, default=2)
    p_tgt.add_argument("--notes", default="")

    p_list = sub.add_parser("list", help="List universities and aggregators")
    p_list.add_argument("--free-only", action="store_true")
    p_list.add_argument("--region", default=None)
    p_list.add_argument("--status", default=None)
    p_list.add_argument("--degree", default=None)
    p_list.add_argument("--aggregator", default=None)
    p_list.add_argument("--json", dest="as_json", action="store_true")

    p_next = sub.add_parser("next", help="Show the next highest-priority queued target")
    p_next.add_argument("--all-fees", action="store_true")

    p_stat = sub.add_parser("status", help="Show or update target status")
    p_stat.add_argument("--id", dest="target_id", default=None)
    p_stat.add_argument("--set", dest="new_status", default=None)

    p_insp = sub.add_parser("inspect", help="Inspect a portal URL in headless Firefox")
    p_insp.add_argument("url")
    p_insp.add_argument("--id", dest="target_id", default="ad-hoc")
    p_insp.add_argument("--session", default=None, help="Persist/reuse named browser session state")

    p_fill = sub.add_parser("fill", help="Fill verified fields in Firefox and pause before submit")
    p_fill.add_argument("url")
    p_fill.add_argument("--id", dest="target_id", default="ad-hoc")
    p_fill.add_argument("--session", default=None, help="Persist/reuse named browser session state")
    p_fill.add_argument("--headless", action="store_true")

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    ws = workspace_dir(args.workspace)
    if args.cmd == "init":
        return cmd_init(ws)
    if args.cmd == "addinfo":
        return cmd_addinfo(ws, args.sets, args.docs_dir)
    if args.cmd == "validate":
        return cmd_validate(ws, args.strict)
    if args.cmd == "draft-set":
        return cmd_draft_set(ws, args.target_id, args.key, args.text, args.file_path)
    if args.cmd == "add-target":
        return cmd_add_target(
            ws,
            args.target_id,
            args.name,
            args.country,
            args.url,
            args.aggregator,
            args.fee_usd,
            args.fee_waiver,
            args.cap_limit,
            args.degree_track,
            args.degree_level,
            args.deadline_window,
            args.required_tests,
            args.funding_notes,
            args.priority,
            args.notes,
        )
    if args.cmd == "list":
        return cmd_list(ws, args.free_only, args.region, args.status, args.degree, args.aggregator, args.as_json)
    if args.cmd == "next":
        return cmd_next(ws, free_only=not args.all_fees)
    if args.cmd == "status":
        return cmd_status(ws, args.target_id, args.new_status)
    if args.cmd == "inspect":
        return cmd_portal(ws, args.url, args.target_id, fill_draft=False, headless=True, session_name=args.session)
    if args.cmd == "fill":
        return cmd_portal(ws, args.url, args.target_id, fill_draft=True, headless=args.headless, session_name=args.session)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

"""SQLite database schema, connection management, and demo data seeding."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from backend.auth import hash_password
from backend.config import DB_PATH


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS farmers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    phone_or_id TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    password_salt TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'Karnataka',
    district TEXT NOT NULL DEFAULT 'Bengaluru Rural',
    village_or_taluk TEXT NOT NULL DEFAULT '',
    land_size_acres REAL NOT NULL DEFAULT 2.5,
    primary_crops TEXT NOT NULL DEFAULT '["Tomato","Rice","Sweet Potato"]',
    preferred_language TEXT NOT NULL DEFAULT 'en',
    aadhaar_last4_optional TEXT DEFAULT NULL,
    aadhaar_consent INTEGER NOT NULL DEFAULT 0,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'en',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS disease_scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL,
    crop_name TEXT NOT NULL,
    symptoms_text TEXT NOT NULL DEFAULT '',
    image_filename TEXT NOT NULL DEFAULT '',
    predicted_disease TEXT NOT NULL,
    confidence_pct REAL NOT NULL,
    confidence_level TEXT NOT NULL,
    needs_expert_verification INTEGER NOT NULL DEFAULT 0,
    analysis_mode TEXT NOT NULL,
    result_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS soil_tests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL,
    ph REAL NOT NULL,
    ec_dsm REAL NOT NULL,
    soil_texture TEXT NOT NULL DEFAULT 'loam',
    nitrogen_status TEXT NOT NULL DEFAULT 'medium',
    phosphorus_status TEXT NOT NULL DEFAULT 'medium',
    potassium_status TEXT NOT NULL DEFAULT 'medium',
    salinity_class TEXT NOT NULL,
    ph_class TEXT NOT NULL,
    result_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS crop_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL,
    crop_name TEXT NOT NULL,
    sowing_date TEXT NOT NULL,
    land_area_acres REAL NOT NULL,
    irrigation_type TEXT NOT NULL DEFAULT 'drip',
    completed_stages_json TEXT NOT NULL DEFAULT '[]',
    plan_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS profit_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL,
    crop_name TEXT NOT NULL,
    land_area_acres REAL NOT NULL,
    total_expense REAL NOT NULL,
    gross_revenue REAL NOT NULL,
    net_profit REAL NOT NULL,
    details_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS negotiation_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL,
    crop_name TEXT NOT NULL,
    quantity_label TEXT NOT NULL,
    quality_grade TEXT NOT NULL,
    mode TEXT NOT NULL,
    expected_price REAL NOT NULL,
    buyer_opening_offer REAL NOT NULL,
    current_buyer_offer REAL NOT NULL,
    final_agreed_price REAL DEFAULT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    score INTEGER DEFAULT NULL,
    transcript_json TEXT NOT NULL DEFAULT '[]',
    evaluation_json TEXT DEFAULT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS expert_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL,
    crop_name TEXT NOT NULL,
    kvk_center TEXT NOT NULL,
    issue_summary TEXT NOT NULL,
    urgency TEXT NOT NULL DEFAULT 'normal',
    attached_context_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'Submitted (Local Demo Queue)',
    created_at TEXT NOT NULL,
    FOREIGN KEY (farmer_id) REFERENCES farmers(id) ON DELETE CASCADE
);
"""


def init_db(db_path: Path | None = None) -> None:
    """Create tables if missing and seed one clearly labelled demo farmer account."""
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        existing = conn.execute(
            "SELECT id FROM farmers WHERE phone_or_id = ?",
            ("demo-farmer",),
        ).fetchone()
        if not existing:
            _seed_demo_farmer(conn)
        conn.commit()
    finally:
        conn.close()


def _seed_demo_farmer(conn: sqlite3.Connection) -> None:
    now = utc_now()
    pwd_hash, pwd_salt = hash_password("Krishi@2026")
    cur = conn.execute(
        """
        INSERT INTO farmers (
            full_name, phone_or_id, password_hash, password_salt,
            state, district, village_or_taluk, land_size_acres,
            primary_crops, preferred_language, aadhaar_last4_optional,
            aadhaar_consent, is_demo, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "Ramesh Gowda (Demo Farmer)",
            "demo-farmer",
            pwd_hash,
            pwd_salt,
            "Karnataka",
            "Mandya",
            "Maddur Taluk",
            3.5,
            json.dumps(["Tomato", "Rice", "Sweet Potato"]),
            "en",
            None,
            0,
            1,
            now,
            now,
        ),
    )
    farmer_id = cur.lastrowid

    # Seed one sample conversation so history is immediately visible for demo
    conv_cur = conn.execute(
        "INSERT INTO conversations (farmer_id, title, language, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
        (farmer_id, "Tomato leaf curl & soil salinity check (Sample)", "en", now, now),
    )
    conv_id = conv_cur.lastrowid
    conn.execute(
        "INSERT INTO chat_messages (conversation_id, role, content, metadata_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (
            conv_id,
            "user",
            "My tomato leaves are curling upward and my soil EC is 2.6 dS/m. What should I do?",
            "{}",
            now,
        ),
    )
    conn.execute(
        "INSERT INTO chat_messages (conversation_id, role, content, metadata_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (
            conv_id,
            "assistant",
            (
                "1) Your soil EC of 2.6 dS/m indicates **moderate salinity**, which stresses tomato roots.\n"
                "2) Apply well-decomposed cow dung manure / vermicompost and flush excess salts with clean irrigation water if drainage is good.\n"
                "3) Upward leaf curl in tomato can be caused by whitefly-transmitted Tomato Leaf Curl Virus (ToLCV) or heat/salt stress. Check leaf undersides for tiny whiteflies and use yellow sticky traps + neem oil (3 ml/litre)."
            ),
            json.dumps({"sample": True}),
            now,
        ),
    )

    # Seed one sample soil test
    conn.execute(
        """
        INSERT INTO soil_tests (
            farmer_id, ph, ec_dsm, soil_texture, nitrogen_status, phosphorus_status,
            potassium_status, salinity_class, ph_class, result_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            farmer_id,
            7.8,
            2.6,
            "clay loam",
            "low",
            "medium",
            "medium",
            "Moderately Saline",
            "Slightly Alkaline",
            json.dumps({"summary": "Sample demo soil test (EC 2.6 dS/m, pH 7.8)"}),
            now,
        ),
    )

    # Seed one sample profit calculation
    conn.execute(
        """
        INSERT INTO profit_records (
            farmer_id, crop_name, land_area_acres, total_expense,
            gross_revenue, net_profit, details_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            farmer_id,
            "Tomato",
            2.0,
            62000.0,
            115000.0,
            53000.0,
            json.dumps({"sample": True, "expected_production_qtl": 50, "selling_price_per_qtl": 2300}),
            now,
        ),
    )

"""SQLite. One file, no server. No patient names — clinic reference only, so a
stolen laptop holds no identifying data."""

import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "nirnoy.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
  id          INTEGER PRIMARY KEY,
  clinic_ref  TEXT,
  age         INTEGER,
  sex         TEXT,
  union_name  TEXT,
  created_at  TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS screenings (
  id            INTEGER PRIMARY KEY,
  patient_id    INTEGER REFERENCES patients(id),
  created_at    TEXT DEFAULT (datetime('now')),
  band          TEXT NOT NULL,
  concordance   TEXT,
  next_test     TEXT,
  symptoms      TEXT,
  record        TEXT,
  findings      TEXT,
  differential  TEXT,
  modifiers     TEXT,
  reasoning_en  TEXT,
  reasoning_bn  TEXT
);
"""


def connect():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


def init():
    with connect() as con:
        con.executescript(SCHEMA)


def create_patient(p: dict) -> int:
    with connect() as con:
        cur = con.execute(
            "INSERT INTO patients (clinic_ref, age, sex, union_name) VALUES (?,?,?,?)",
            (p.get("ref") or None, p.get("age") or None, p.get("sex") or None, p.get("union") or None),
        )
        return cur.lastrowid


def save_screening(patient_id: int | None, result: dict, symptoms: dict, record: dict) -> int:
    with connect() as con:
        cur = con.execute(
            """INSERT INTO screenings
               (patient_id, band, concordance, next_test, symptoms, record,
                findings, differential, modifiers, reasoning_en, reasoning_bn)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                patient_id,
                result.get("band", "INSUFFICIENT"),
                result.get("concordance"),
                result.get("next_test"),
                json.dumps(symptoms),
                json.dumps(record),
                json.dumps(result.get("specialist_raw", {})),
                json.dumps(result.get("differential", [])),
                json.dumps(result.get("record_modifiers", [])),
                result.get("reasoning_en"),
                result.get("reasoning_bn"),
            ),
        )
        return cur.lastrowid


def list_patients() -> list[dict]:
    with connect() as con:
        rows = con.execute(
            """SELECT p.*,
                      (SELECT band FROM screenings s WHERE s.patient_id = p.id
                        ORDER BY s.id DESC LIMIT 1) AS last_band,
                      (SELECT COUNT(*) FROM screenings s WHERE s.patient_id = p.id) AS n
                 FROM patients p ORDER BY p.id DESC"""
        ).fetchall()
        return [dict(r) for r in rows]


def stats() -> dict:
    with connect() as con:
        by_band = con.execute(
            "SELECT band, COUNT(*) n FROM screenings GROUP BY band"
        ).fetchall()
        by_union = con.execute(
            """SELECT COALESCE(p.union_name,'—') u, COUNT(*) n
                 FROM screenings s LEFT JOIN patients p ON p.id = s.patient_id
                WHERE s.band = 'REFER_NOW' GROUP BY u ORDER BY n DESC LIMIT 8"""
        ).fetchall()
        total = con.execute("SELECT COUNT(*) n FROM screenings").fetchone()["n"]
    return {
        "total": total,
        "by_band": {r["band"]: r["n"] for r in by_band},
        "by_union": [dict(r) for r in by_union],
    }

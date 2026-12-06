"""Ma’lumotlar bazasi (SQLite). Jadvallar 3.2-banddagi ma’lumotlar modeliga mos."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(
  key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS faculties(
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);

CREATE TABLE IF NOT EXISTS groups_(
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
  faculty_id INTEGER REFERENCES faculties(id),
  direction TEXT, course INTEGER,
  cohort TEXT CHECK(cohort IN ('tajriba','nazorat') OR cohort IS NULL));

-- Talaba faqat psevdonim bilan saqlanadi (T4). Haqiqiy talaba raqami saqlanmaydi:
-- psevdonim = HMAC-SHA256(maxfiy_kalit, talaba_raqami).
CREATE TABLE IF NOT EXISTS students(
  id INTEGER PRIMARY KEY, pseudonym TEXT UNIQUE NOT NULL,
  group_id INTEGER REFERENCES groups_(id), created_at TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, login TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK(role IN ('talaba','oqituvchi','rahbariyat','admin')),
  full_name TEXT, student_id INTEGER REFERENCES students(id),
  faculty_id INTEGER REFERENCES faculties(id),
  active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS teacher_groups(
  user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
  group_id INTEGER REFERENCES groups_(id) ON DELETE CASCADE,
  PRIMARY KEY(user_id, group_id));

CREATE TABLE IF NOT EXISTS sessions(
  token TEXT PRIMARY KEY, user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL);

-- Rozilik tarixi (T2): oxirgi yozuv amaldagi holatni bildiradi
CREATE TABLE IF NOT EXISTS consents(
  id INTEGER PRIMARY KEY, student_id INTEGER REFERENCES students(id) ON DELETE CASCADE,
  given INTEGER NOT NULL, version TEXT NOT NULL, source TEXT NOT NULL,
  created_at TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS periods(
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN ('boshlangich','oraliq','yakuniy')),
  start_date TEXT, created_at TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS indicators(
  code TEXT PRIMARY KEY, k INTEGER NOT NULL, source TEXT NOT NULL,
  vmin REAL NOT NULL, vmax REAL NOT NULL, reverse INTEGER NOT NULL,
  title TEXT NOT NULL, purpose TEXT NOT NULL);

-- Indikator qiymatlari (uzun format): talaba × davr × indikator
CREATE TABLE IF NOT EXISTS measurements(
  id INTEGER PRIMARY KEY, student_id INTEGER REFERENCES students(id) ON DELETE CASCADE,
  period_id INTEGER REFERENCES periods(id) ON DELETE CASCADE,
  indicator TEXT REFERENCES indicators(code), value REAL NOT NULL,
  origin TEXT NOT NULL, created_at TEXT NOT NULL,
  UNIQUE(student_id, period_id, indicator));

-- So‘rovnoma bandlari (Kronbax alfasi uchun)
CREATE TABLE IF NOT EXISTS survey_items(
  student_id INTEGER REFERENCES students(id) ON DELETE CASCADE,
  period_id INTEGER REFERENCES periods(id) ON DELETE CASCADE,
  k INTEGER NOT NULL, item INTEGER NOT NULL, value INTEGER NOT NULL,
  PRIMARY KEY(student_id, period_id, k, item));

CREATE TABLE IF NOT EXISTS signals(
  id INTEGER PRIMARY KEY, period_id INTEGER REFERENCES periods(id) ON DELETE CASCADE,
  group_id INTEGER REFERENCES groups_(id) ON DELETE CASCADE,
  k INTEGER NOT NULL, value REAL NOT NULL, threshold REAL NOT NULL,
  status TEXT NOT NULL DEFAULT 'yangi' CHECK(status IN ('yangi','korib_chiqilmoqda','yopildi')),
  decision TEXT, reviewed_by INTEGER REFERENCES users(id), reviewed_at TEXT,
  created_at TEXT NOT NULL, UNIQUE(period_id, group_id, k));

CREATE TABLE IF NOT EXISTS sus_responses(
  id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
  role TEXT NOT NULL, answers TEXT NOT NULL, score REAL NOT NULL, created_at TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS imports(
  id INTEGER PRIMARY KEY, filename TEXT, period_id INTEGER, rows_total INTEGER,
  rows_ok INTEGER, rows_err INTEGER, user_id INTEGER, created_at TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS api_keys(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, key_hash TEXT UNIQUE NOT NULL,
  created_at TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);

-- Harakatlar jurnali (T8)
CREATE TABLE IF NOT EXISTS audit_log(
  id INTEGER PRIMARY KEY, ts TEXT NOT NULL, user_id INTEGER, login TEXT, role TEXT,
  action TEXT NOT NULL, details TEXT, ip TEXT);

CREATE INDEX IF NOT EXISTS ix_meas_period ON measurements(period_id);
CREATE INDEX IF NOT EXISTS ix_cons_student ON consents(student_id, id);
CREATE INDEX IF NOT EXISTS ix_audit_ts ON audit_log(ts);

-- Fan testlari: savollar banki (rahbariyat yuklaydi), har bir talabaga tasodifiy savollar, avtomatik baholash
CREATE TABLE IF NOT EXISTS test_banks(
  id INTEGER PRIMARY KEY, title TEXT NOT NULL, subject TEXT,
  per_attempt INTEGER NOT NULL DEFAULT 25, time_min INTEGER NOT NULL DEFAULT 30,
  pass_pct INTEGER NOT NULL DEFAULT 56, max_attempts INTEGER NOT NULL DEFAULT 1,
  show_answers INTEGER NOT NULL DEFAULT 1, active INTEGER NOT NULL DEFAULT 0,
  group_ids TEXT, created_by INTEGER REFERENCES users(id) ON DELETE SET NULL, created_at TEXT NOT NULL);

CREATE TABLE IF NOT EXISTS test_questions(
  id INTEGER PRIMARY KEY, bank_id INTEGER NOT NULL REFERENCES test_banks(id) ON DELETE CASCADE,
  text TEXT NOT NULL, options TEXT NOT NULL, correct INTEGER NOT NULL);

CREATE TABLE IF NOT EXISTS test_attempts(
  id INTEGER PRIMARY KEY, bank_id INTEGER NOT NULL REFERENCES test_banks(id) ON DELETE CASCADE,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  items TEXT NOT NULL, answers TEXT NOT NULL DEFAULT '[]',
  correct INTEGER, total INTEGER NOT NULL, score REAL,
  started_at TEXT NOT NULL, deadline TEXT, finished_at TEXT);
CREATE INDEX IF NOT EXISTS ix_attempts_user ON test_attempts(user_id, bank_id);

-- Talabalar ro‘yxati (HEMIS eksportidan). Faqat zarur maydonlar saqlanadi (T3): pasport, tug‘ilgan sana,
-- millat, manzil va h.k. olinmaydi; talaba ID o‘rniga psevdonim (students jadvali) ishlatiladi.
CREATE TABLE IF NOT EXISTS roster(
  student_id INTEGER PRIMARY KEY REFERENCES students(id) ON DELETE CASCADE,
  full_name TEXT NOT NULL, course INTEGER, edu_form TEXT, edu_lang TEXT, imported_at TEXT NOT NULL);
"""

DEFAULT_SETTINGS = {
    "weights": json.dumps([0.2, 0.2, 0.2, 0.2, 0.2]),
    "min_group_n": "10",
    "signal_threshold": "0.50",
    "retention_days": "1095",
    "consent_version": "1.0",
    "institution": "PROFI UNIVERSITY",
    "demo": "0",
    "registration_open": "1",
}


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def connect(path=None) -> sqlite3.Connection:
    p = path or config.DB_PATH
    if str(p) != ":memory:":
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(p, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA journal_mode=WAL") if str(p) != ":memory:" else None
    return con


def init(con: sqlite3.Connection):
    from .rei import INDICATORS
    con.executescript(SCHEMA)
    cols = [r[1] for r in con.execute("PRAGMA table_info(users)")]
    if "self_reg" not in cols:  # ro'yxatdan o'tish: o'zi ro'yxatdan o'tgan, admin tasdig'ini kutayotgan hisoblar
        con.execute("ALTER TABLE users ADD COLUMN self_reg INTEGER NOT NULL DEFAULT 0")
    tcols = [r[1] for r in con.execute("PRAGMA table_info(test_attempts)")]
    if "ip" not in tcols:  # fan testi: qaysi qurilmadan topshirilgani (natijalar qaydnomasi uchun)
        con.execute("ALTER TABLE test_attempts ADD COLUMN ip TEXT")
    bcols = [r[1] for r in con.execute("PRAGMA table_info(test_banks)")]
    if "max_ball" not in bcols:  # qaydnomadagi maksimal ball (masalan, 50)
        con.execute("ALTER TABLE test_banks ADD COLUMN max_ball REAL NOT NULL DEFAULT 50")
    for c in ("examiner", "teacher_name", "deleted_at", "created_by_name"):  # qaydnoma; o‘chirilgan testlar statistika uchun saqlanadi
        if c not in bcols:
            con.execute(f"ALTER TABLE test_banks ADD COLUMN {c} TEXT")
    if "reg_note" not in cols:
        con.execute("ALTER TABLE users ADD COLUMN reg_note TEXT")
    for k, v in DEFAULT_SETTINGS.items():
        con.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k, v))
    # eski standart nom yangi nomga almashtiriladi (foydalanuvchi o'zi kiritgan nom saqlanadi)
    con.execute("UPDATE settings SET value=? WHERE key='institution' AND value=?",
                (DEFAULT_SETTINGS["institution"], "Osiyo Xalqaro Universiteti"))
    for i in INDICATORS:
        con.execute("INSERT OR REPLACE INTO indicators VALUES(?,?,?,?,?,?,?,?)",
                    (i.code, i.k, i.source, i.vmin, i.vmax, int(i.reverse), i.title, i.purpose))
    con.commit()


def get_setting(con, key, default=None):
    r = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return r["value"] if r else default


def set_setting(con, key, value):
    con.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, str(value)))


def weights(con) -> list[float]:
    return json.loads(get_setting(con, "weights", "[0.2,0.2,0.2,0.2,0.2]"))


@contextmanager
def tx(con):
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise

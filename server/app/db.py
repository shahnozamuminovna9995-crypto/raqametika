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

-- 3-qaydnoma (kredit-modul) uchun to‘lov cheklari: rasm yoki PDF
CREATE TABLE IF NOT EXISTS test_payments(
  id INTEGER PRIMARY KEY, bank_id INTEGER NOT NULL REFERENCES test_banks(id) ON DELETE CASCADE,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, qaydnoma INTEGER NOT NULL,
  amount REAL, file TEXT NOT NULL, mime TEXT NOT NULL, fname TEXT, status TEXT NOT NULL DEFAULT 'yuklandi',
  note TEXT, created_at TEXT NOT NULL, reviewed_by INTEGER REFERENCES users(id) ON DELETE SET NULL, reviewed_at TEXT);

-- Talabalar ro‘yxati (HEMIS eksportidan). Faqat zarur maydonlar saqlanadi (T3): pasport, tug‘ilgan sana,
-- millat, manzil va h.k. olinmaydi; talaba ID o‘rniga psevdonim (students jadvali) ishlatiladi.
CREATE TABLE IF NOT EXISTS roster(
  student_id INTEGER PRIMARY KEY REFERENCES students(id) ON DELETE CASCADE,
  full_name TEXT NOT NULL, course INTEGER, edu_form TEXT, edu_lang TEXT, imported_at TEXT NOT NULL);

-- So‘rovnomadagi fayl javoblari (Word, PDF, rasm), 5 MB gacha
CREATE TABLE IF NOT EXISTS survey_files(
  id INTEGER PRIMARY KEY, survey_id INTEGER NOT NULL REFERENCES surveys(id) ON DELETE CASCADE,
  question_id INTEGER NOT NULL, user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
  data TEXT NOT NULL, mime TEXT NOT NULL, fname TEXT, size INTEGER, at TEXT NOT NULL);

-- Yuklab olingan hujjatlarni tekshirish (QR): hujjat chiqarilgan paytdagi ma’lumotlar nusxasi va xeshi
CREATE TABLE IF NOT EXISTS doc_verify(
  code TEXT PRIMARY KEY, kind TEXT NOT NULL, ref TEXT, title TEXT NOT NULL, issuer TEXT, issuer_role TEXT,
  created_at TEXT NOT NULL, payload TEXT NOT NULL, hash TEXT NOT NULL);

-- So‘rovnomalar: maqsadli auditoriya (targets JSON), anonim rejimda javob foydalanuvchiga bog‘lanmaydi
CREATE TABLE IF NOT EXISTS surveys(
  id INTEGER PRIMARY KEY, title TEXT NOT NULL, description TEXT, anonymous INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','open','closed')),
  opens_at TEXT, closes_at TEXT, targets TEXT NOT NULL DEFAULT '{}',
  created_by INTEGER REFERENCES users(id) ON DELETE SET NULL, created_by_name TEXT,
  created_at TEXT NOT NULL, deleted_at TEXT);
CREATE TABLE IF NOT EXISTS survey_questions(
  id INTEGER PRIMARY KEY, survey_id INTEGER NOT NULL REFERENCES surveys(id) ON DELETE CASCADE,
  pos INTEGER NOT NULL DEFAULT 0, type TEXT NOT NULL, text TEXT NOT NULL, options TEXT NOT NULL DEFAULT '[]',
  required INTEGER NOT NULL DEFAULT 1, swot TEXT, section TEXT);
CREATE TABLE IF NOT EXISTS survey_done(
  survey_id INTEGER NOT NULL REFERENCES surveys(id) ON DELETE CASCADE,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, at TEXT NOT NULL,
  PRIMARY KEY(survey_id, user_id));
CREATE TABLE IF NOT EXISTS survey_responses(
  id INTEGER PRIMARY KEY, survey_id INTEGER NOT NULL REFERENCES surveys(id) ON DELETE CASCADE,
  user_id INTEGER REFERENCES users(id) ON DELETE SET NULL, name TEXT, role TEXT, group_name TEXT,
  faculty TEXT, direction TEXT, course INTEGER, kafedra TEXT, answers TEXT NOT NULL,
  source TEXT NOT NULL DEFAULT 'platforma', at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_sresp ON survey_responses(survey_id);

-- Murojaatlar: talaba (yoki xodim) muammosini yozadi, rahbariyat va admin ko‘radi va javob beradi
CREATE TABLE IF NOT EXISTS appeals(
  id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
  category TEXT NOT NULL, subject TEXT NOT NULL, text TEXT NOT NULL, anonymous INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'yangi' CHECK(status IN ('yangi','korilmoqda','hal_qilindi','rad_etildi')),
  priority TEXT NOT NULL DEFAULT 'oddiy', name TEXT, role TEXT, group_name TEXT, faculty TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL, closed_at TEXT);
CREATE TABLE IF NOT EXISTS appeal_msgs(
  id INTEGER PRIMARY KEY, appeal_id INTEGER NOT NULL REFERENCES appeals(id) ON DELETE CASCADE,
  user_id INTEGER REFERENCES users(id) ON DELETE SET NULL, author TEXT, staff INTEGER NOT NULL DEFAULT 0,
  text TEXT NOT NULL, at TEXT NOT NULL);

-- Xodimlar ro‘yxati (HEMIS → Xodimlar → Excel). Faqat zarur maydonlar: pasport, JSHSHIR, tug‘ilgan sana, telefon,
-- e-pochta, manzil saqlanmaydi; Xodim ID psevdonimga aylantiriladi (T2, T3).
CREATE TABLE IF NOT EXISTS staff(
  id INTEGER PRIMARY KEY, pseudonym TEXT UNIQUE NOT NULL, full_name TEXT NOT NULL,
  faculty_id INTEGER REFERENCES faculties(id), kafedra TEXT, position TEXT, positions TEXT,
  degree TEXT, title TEXT, work_form TEXT, rate TEXT, specialty TEXT, teacher INTEGER NOT NULL DEFAULT 0, imported_at TEXT NOT NULL);

-- Ro‘yxatdan chiqarilganlar (o‘chirilgan xodim/talaba): qayta yuklashda olinmaydi va ro‘yxatdan o‘tolmaydi
-- Diagnostika urinishlari (II bob 2.2: 5 × 3 kompetensiya modeli). plan – tasodifiy savollar rejasi,
-- result – Bᵢ, Nᵢ, Mᵢ, Kᵢ. Talaba faqat psevdonim orqali bog‘lanadi (T4).
CREATE TABLE IF NOT EXISTS diag_attempts(
  id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  period_id INTEGER REFERENCES periods(id), plan TEXT NOT NULL, answers TEXT, result TEXT,
  k REAL, started_at TEXT NOT NULL, finished_at TEXT);

CREATE TABLE IF NOT EXISTS removed_people(
  id INTEGER PRIMARY KEY, pseudonym TEXT UNIQUE NOT NULL, kind TEXT NOT NULL, full_name TEXT, info TEXT,
  reason TEXT, by_name TEXT, at TEXT NOT NULL);

-- Dars jadvali (rahbariyat Excel’dan yuklaydi): talaba kabinetida fanlar va jadval
CREATE TABLE IF NOT EXISTS schedule(
  id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES groups_(id) ON DELETE CASCADE,
  weekday INTEGER NOT NULL, pair INTEGER, time TEXT, subject TEXT NOT NULL, teacher TEXT, room TEXT, kind TEXT, week TEXT);
CREATE INDEX IF NOT EXISTS ix_sched_group ON schedule(group_id, weekday, pair);

-- Test natijasiga e’tiroz (apellyatsiya)
CREATE TABLE IF NOT EXISTS test_appeals(
  id INTEGER PRIMARY KEY, attempt_id INTEGER NOT NULL REFERENCES test_attempts(id) ON DELETE CASCADE,
  user_id INTEGER REFERENCES users(id) ON DELETE SET NULL, question_id INTEGER, text TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'yangi', reply TEXT, resolved_by TEXT, created_at TEXT NOT NULL, resolved_at TEXT);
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
    "credit_price": "0",       # 3-qaydnoma: 1 kredit narxi (so‘m)
    "pay_details": "",         # to‘lov rekvizitlari (bank, hisob raqami, maqsad)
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
    if "kafedra" not in cols:  # o‘qituvchi/xodim kafedrasi (so‘rovnoma yuborish kesimi)
        con.execute("ALTER TABLE users ADD COLUMN kafedra TEXT")
    for c in ("staff_id", "position"):  # xodimlar ro‘yxati bilan bog‘lanish va lavozim
        if c not in cols:
            con.execute(f"ALTER TABLE users ADD COLUMN {c} {'INTEGER' if c == 'staff_id' else 'TEXT'}")
    # fan testlari: imtihon oynasi, kirish kodi, mashq rejimi, xona; savol turi, rasm, qiyinlik; halollik hodisalari
    for c, d in (("opens_at", "TEXT"), ("closes_at", "TEXT"), ("access_code", "TEXT"), ("room", "TEXT"),
                 ("mode", "TEXT NOT NULL DEFAULT 'exam'"), ("mix", "TEXT"), ("max_leaves", "INTEGER")):
        if c not in bcols:
            con.execute(f"ALTER TABLE test_banks ADD COLUMN {c} {d}")
    qcols = [r[1] for r in con.execute("PRAGMA table_info(test_questions)")]
    for c, d in (("qtype", "TEXT NOT NULL DEFAULT 'single'"), ("image", "TEXT"), ("difficulty", "INTEGER"), ("answer_text", "TEXT")):
        if c not in qcols:
            con.execute(f"ALTER TABLE test_questions ADD COLUMN {c} {d}")
    mcols = [r[1] for r in con.execute("PRAGMA table_info(appeal_msgs)")]
    if "reaction" not in mcols:  # murojaat egasining javobga munosabati (👍 ❤️ 🙏 👎 …)
        con.execute("ALTER TABLE appeal_msgs ADD COLUMN reaction TEXT")
    acols = [r[1] for r in con.execute("PRAGMA table_info(appeals)")]
    if "rating" not in acols:  # hal qilinishidan qoniqish (1–5)
        con.execute("ALTER TABLE appeals ADD COLUMN rating INTEGER")
    if "credits" not in bcols:  # fan krediti (3-qaydnoma to‘lovi = kredit × narx)
        con.execute("ALTER TABLE test_banks ADD COLUMN credits REAL NOT NULL DEFAULT 0")
    for c, d in (("leaves", "INTEGER NOT NULL DEFAULT 0"), ("events", "TEXT"), ("ua", "TEXT"),
                 ("qaydnoma", "INTEGER"), ("annulled", "INTEGER NOT NULL DEFAULT 0")):
        if c not in tcols:
            con.execute(f"ALTER TABLE test_attempts ADD COLUMN {c} {d}")
    secols = [r[1] for r in con.execute("PRAGMA table_info(sessions)")]
    if "origin" not in secols:  # super adminning «rolni sinab ko‘rish» rejimi: asl hisob
        con.execute("ALTER TABLE sessions ADD COLUMN origin INTEGER")
    ucols = [r[1] for r in con.execute("PRAGMA table_info(users)")]
    if "sandbox_of" not in ucols:  # super adminning sinov hisoblari (talaba/o‘qituvchi/rahbariyat)
        con.execute("ALTER TABLE users ADD COLUMN sandbox_of INTEGER")
    # so‘rovnomalar: maqsad, muallif roli, demografiya; savolning qo‘shimcha sozlamalari (rasm, to‘g‘ri javob, jadval qatorlari)
    scols = [r[1] for r in con.execute("PRAGMA table_info(surveys)")]
    for c, d in (("goal", "TEXT"), ("creator_role", "TEXT"), ("ask_demo", "INTEGER NOT NULL DEFAULT 0"), ("show_votes", "INTEGER NOT NULL DEFAULT 1")):
        if c not in scols:
            con.execute(f"ALTER TABLE surveys ADD COLUMN {c} {d}")
    if "creator_role" not in scols:
        con.execute("UPDATE surveys SET creator_role=(SELECT role FROM users WHERE users.id=surveys.created_by) WHERE creator_role IS NULL")
    sqcols = [r[1] for r in con.execute("PRAGMA table_info(survey_questions)")]
    if "extra" not in sqcols:
        con.execute("ALTER TABLE survey_questions ADD COLUMN extra TEXT NOT NULL DEFAULT '{}'")
    srcols = [r[1] for r in con.execute("PRAGMA table_info(survey_responses)")]
    for c, d in (("gender", "TEXT"), ("age", "INTEGER")):
        if c not in srcols:
            con.execute(f"ALTER TABLE survey_responses ADD COLUMN {c} {d}")
    # bloklash va ro‘yxatdan chiqarish: ishdan ketgan xodimlar, chetlatilgan talabalar
    ucols = [r[1] for r in con.execute("PRAGMA table_info(users)")]
    for c in ("blocked_reason", "blocked_at"):
        if c not in ucols:
            con.execute(f"ALTER TABLE users ADD COLUMN {c} TEXT")
    stcols = [r[1] for r in con.execute("PRAGMA table_info(staff)")]
    for c, d in (("hemis_roles", "TEXT"), ("blocked", "INTEGER NOT NULL DEFAULT 0"), ("block_reason", "TEXT"), ("blocked_at", "TEXT")):
        if c not in stcols:
            con.execute(f"ALTER TABLE staff ADD COLUMN {c} {d}")
    rcols = [r[1] for r in con.execute("PRAGMA table_info(roster)")]
    for c, d in (("gender", "TEXT"), ("birth_year", "INTEGER"), ("blocked", "INTEGER NOT NULL DEFAULT 0"), ("block_reason", "TEXT"), ("blocked_at", "TEXT")):
        if c not in rcols:
            con.execute(f"ALTER TABLE roster ADD COLUMN {c} {d}")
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

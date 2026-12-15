"""Registrator ofisi va akademik qarzdorlik moduli.

1. Ma’lumotnoma buyurtmasi: talaba onlayn so‘raydi → dekanat (registrator ofisi) tayyorlaydi → har bir holat
   o‘zgarishi talabaga Telegram bot orqali boradi. Tayyor hujjat QR kod bilan tasdiqlanadi (doc_verify),
   dekanat imzolangan PDF nusxasini ham yuklashi mumkin. Berilgandan keyin talaba xizmatni 1–5 baholaydi.
2. Akademik qarzdorlar: qayta topshirishlar ro‘yxati va muddatlari (qo‘lda, Excel/CSV yoki imtihon natijalaridan),
   muddat yaqinlashganda Telegram eslatmasi, Excel eksporti. Dekan faqat o‘z fakultetini ko‘radi.
3. Jurnal va qayta o‘zlashtirish: o‘qituvchi dars (amaliy, seminar, laboratoriya, mustaqil ta’lim) davomati va
   bahosini qo‘yadi; baho olinmagan kun talaba uchun qarz bo‘ladi. Talaba shu qarz uchun o‘qituvchiga so‘rov
   yuboradi (mavzu, tayyorlik, muddat), o‘qituvchi topshiriq beradi (savol, test, audio javob), talaba bajaradi,
   o‘qituvchi tinglab baholaydi – baho avtomatik o‘sha kunga o‘tadi.

Rollar: kt_rol jadvali (kontrakt moduli bilan umumiy): rahbariyat foydalanuvchisiga «registrator» yoki
«dekan» (faculty_id bilan) qo‘shimcha roli beriladi.
"""
from __future__ import annotations

import io
import json
import re
from datetime import date, datetime, timedelta, timezone

from fastapi import Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

from . import config, db, importer

KINDS = {"maruza": "Ma’ruza", "amaliy": "Amaliy mashg‘ulot", "seminar": "Seminar", "laboratoriya": "Laboratoriya",
         "mustaqil": "Mustaqil ta’lim"}
DEBT_KINDS = ("amaliy", "seminar", "laboratoriya", "mustaqil")
DAVOMAT = ("bor", "yoq", "sababli", "kech")
PASS = 3  # 5 ballik tizimda o‘tish bahosi

MAL_TURLARI = {
    "oqish": "O‘qish joyidan ma’lumotnoma",
    "harbiy": "Harbiy komissariat uchun ma’lumotnoma",
    "ijtimoiy": "Ijtimoiy himoya / pensiya jamg‘armasi uchun",
    "stipendiya": "Stipendiya miqdori haqida ma’lumotnoma",
    "kontrakt": "Kontrakt to‘lovi haqida ma’lumotnoma",
    "transkript": "Akademik ma’lumotnoma (transkript)",
    "viza": "Viza / xorijga chiqish uchun (ingliz tilida)",
    "boshqa": "Boshqa",
}
MAL_HOLAT = {"yangi": "Yangi", "qabul": "Qabul qilindi", "tayyorlanmoqda": "Tayyorlanmoqda", "tayyor": "Tayyor",
             "berildi": "Berildi", "rad": "Rad etildi", "bekor": "Bekor qilindi"}
QAYTA_HOLAT = {"yangi": "So‘rov yuborildi", "topshiriq": "Topshiriq berildi", "topshirildi": "Tekshirilmoqda",
               "baholandi": "Baholandi", "qaytarildi": "Qayta bajarish", "rad": "Rad etildi", "bekor": "Bekor qilindi"}
QARZ_TURI = {"yakuniy": "Yakuniy nazorat", "oraliq": "Oraliq nazorat", "joriy": "Joriy nazorat", "kurs_ishi": "Kurs ishi",
             "amaliyot": "Malakaviy amaliyot", "boshqa": "Boshqa"}
QARZ_HOLAT = {"ochiq": "Ochiq", "topshirdi": "Topshirdi", "otmadi": "O‘tmadi", "yopildi": "Yopildi"}

DEFAULT_SOZ = {
    "sla_kun": 3,
    "joy": "Registrator ofisi (dekanat), ish vaqti 09:00–17:00",
    "eslatma_kunlar": [7, 3, 1],
    "tg": True,
    "shablon": ("Berildi {fio}ga shu haqdaki, u haqiqatan ham {muassasa} {fakultet} fakulteti {yonalish} "
                "ta’lim yo‘nalishining {kurs}-kurs {shakl} ta’lim shakli {guruh} guruhida tahsil olmoqda ({yil} o‘quv yili).\n\n"
                "Ma’lumotnoma {qayerga} taqdim etish uchun berildi."),
    "imzo": "Dekan",
}

AUDIO_MAX = 8 * 1024 * 1024
FILE_MAX = 6 * 1024 * 1024

SCHEMA = """
CREATE TABLE IF NOT EXISTS kt_rol(
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, rol TEXT NOT NULL, faculty_id INTEGER,
  added_by INTEGER, at TEXT NOT NULL, PRIMARY KEY(user_id, rol));
CREATE TABLE IF NOT EXISTS ak_dars(
  id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES groups_(id) ON DELETE CASCADE,
  subject TEXT NOT NULL, kind TEXT NOT NULL, sana TEXT NOT NULL, para INTEGER, mavzu TEXT, mavzular TEXT, muddat TEXT,
  teacher_id INTEGER REFERENCES users(id) ON DELETE SET NULL, belgilandi INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_akd_g ON ak_dars(group_id, subject, sana);
CREATE TABLE IF NOT EXISTS ak_baho(
  dars_id INTEGER NOT NULL REFERENCES ak_dars(id) ON DELETE CASCADE,
  student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  davomat TEXT, baho INTEGER, izoh TEXT, qayta_id INTEGER, updated_at TEXT, updated_by INTEGER,
  PRIMARY KEY(dars_id, student_id));
CREATE TABLE IF NOT EXISTS ak_qayta(
  id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  user_id INTEGER REFERENCES users(id) ON DELETE SET NULL, dars_id INTEGER NOT NULL REFERENCES ak_dars(id) ON DELETE CASCADE,
  teacher_id INTEGER REFERENCES users(id) ON DELETE SET NULL, mavzu TEXT, tayyorlik TEXT, sorov_muddat TEXT, izoh TEXT,
  holat TEXT NOT NULL DEFAULT 'yangi', topshiriq TEXT, muddat TEXT, vaqt_daq INTEGER, boshlandi TEXT, javob TEXT,
  auto_ball REAL, baho INTEGER, oqituvchi_izoh TEXT, oqib_berilgan INTEGER NOT NULL DEFAULT 0,
  tarix TEXT NOT NULL DEFAULT '[]', created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_akq_s ON ak_qayta(student_id, holat);
CREATE INDEX IF NOT EXISTS ix_akq_t ON ak_qayta(teacher_id, holat);
CREATE TABLE IF NOT EXISTS ak_audio(
  id INTEGER PRIMARY KEY, qayta_id INTEGER NOT NULL REFERENCES ak_qayta(id) ON DELETE CASCADE, idx INTEGER NOT NULL,
  student_id INTEGER, mime TEXT NOT NULL, data BLOB NOT NULL, sekund REAL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ak_mal(
  id INTEGER PRIMARY KEY, no TEXT, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  user_id INTEGER REFERENCES users(id) ON DELETE SET NULL, faculty_id INTEGER, turi TEXT NOT NULL, qayerga TEXT,
  nusxa INTEGER NOT NULL DEFAULT 1, til TEXT NOT NULL DEFAULT 'uz', usul TEXT NOT NULL DEFAULT 'qogoz', izoh TEXT,
  holat TEXT NOT NULL DEFAULT 'yangi', javob TEXT, olish_joyi TEXT, muddat TEXT, fayl BLOB, fayl_nomi TEXT, fayl_mime TEXT,
  verify_code TEXT, ishlovchi TEXT, baho INTEGER, baho_izoh TEXT, tarix TEXT NOT NULL DEFAULT '[]',
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL, berildi_at TEXT);
CREATE INDEX IF NOT EXISTS ix_akm_s ON ak_mal(student_id);
CREATE INDEX IF NOT EXISTS ix_akm_f ON ak_mal(faculty_id, holat);
CREATE TABLE IF NOT EXISTS ak_qarz(
  id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE, faculty_id INTEGER,
  fan TEXT NOT NULL, semestr TEXT, kredit REAL, turi TEXT NOT NULL DEFAULT 'yakuniy', sabab TEXT, muddat TEXT,
  imtihon_sana TEXT, joy TEXT, holat TEXT NOT NULL DEFAULT 'ochiq', baho TEXT, izoh TEXT, manba TEXT NOT NULL DEFAULT 'qolda',
  ref TEXT, esl TEXT NOT NULL DEFAULT '[]', created_by INTEGER, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_akz_s ON ak_qarz(student_id, holat);
CREATE INDEX IF NOT EXISTS ix_akz_f ON ak_qarz(faculty_id, holat);
"""

_READY: set = set()


def ensure(con):
    key = con.execute("PRAGMA database_list").fetchone()[2]
    if key in _READY:
        return
    con.executescript(SCHEMA)
    con.commit()
    _READY.add(key)


def now() -> str:
    return db.now()


def today() -> date:
    return (datetime.now(timezone.utc) + timedelta(hours=config.TZ_HOURS)).date()


def pdate(s) -> str | None:
    """Turli sana yozuvlarini YYYY-MM-DD ga keltiradi (15.03.2027, 2027-03-15, Excel datetime)."""
    if s is None or s == "":
        return None
    if isinstance(s, (datetime, date)):
        return (s.date() if isinstance(s, datetime) else s).isoformat()
    s = str(s).strip()[:19]
    for f in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%d.%m.%y"):
        try:
            return datetime.strptime(s[:len(datetime.now().strftime(f))] if "%H" not in f else s, f).date().isoformat()
        except ValueError:
            continue
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    return f"{m[1]}-{m[2]}-{m[3]}" if m else None


def soz(con) -> dict:
    s = json.loads(json.dumps(DEFAULT_SOZ))
    try:
        s.update(json.loads(db.get_setting(con, "ak_soz", "{}") or "{}"))
    except Exception:
        pass
    return s


def tarix_add(old: str | None, holat: str, who: str | None, izoh: str | None = None) -> str:
    t = json.loads(old or "[]")
    t.append({"holat": holat, "at": now(), "kim": who, "izoh": (izoh or "")[:300] or None})
    return json.dumps(t[-40:], ensure_ascii=False)


def uname(u) -> str:
    return (u["full_name"] or u["login"]) if u else ""


def student_info(con, sid: int) -> dict:
    r = con.execute("""SELECT s.id, s.group_id, g.name guruh, g.faculty_id fid, f.name fakultet, g.direction yonalish, g.course gkurs,
                              ro.full_name rfio, ro.course rkurs, ro.edu_form shakl,
                              (SELECT full_name FROM users WHERE student_id=s.id ORDER BY id LIMIT 1) ufio,
                              (SELECT id FROM users WHERE student_id=s.id ORDER BY id LIMIT 1) uid
                       FROM students s LEFT JOIN groups_ g ON g.id=s.group_id LEFT JOIN faculties f ON f.id=g.faculty_id
                       LEFT JOIN roster ro ON ro.student_id=s.id WHERE s.id=?""", (sid,)).fetchone()
    if not r:
        return {}
    return {"id": r["id"], "group_id": r["group_id"], "guruh": r["guruh"], "fid": r["fid"], "fakultet": r["fakultet"],
            "yonalish": r["yonalish"], "kurs": r["rkurs"] or r["gkurs"], "shakl": r["shakl"], "fio": r["rfio"] or r["ufio"] or "—",
            "uid": r["uid"]}


def group_students(con, gid: int) -> list[dict]:
    rows = con.execute("""SELECT s.id, COALESCE(ro.full_name, (SELECT full_name FROM users WHERE student_id=s.id ORDER BY id LIMIT 1), s.pseudonym) fio
                          FROM students s LEFT JOIN roster ro ON ro.student_id=s.id
                          WHERE s.group_id=? AND COALESCE(ro.blocked,0)=0 ORDER BY fio""", (gid,)).fetchall()
    return [{"id": r["id"], "fio": r["fio"]} for r in rows]


def tg_user(con, user_id, text: str) -> bool:
    if not user_id or not soz(con).get("tg", True):
        return False
    try:
        from . import telegram_bot as TG
        return TG.notify_user(con, user_id, text)
    except Exception:
        return False


def tg_student(con, sid: int, text: str) -> bool:
    r = con.execute("SELECT id FROM users WHERE student_id=? ORDER BY id", (sid,)).fetchall()
    ok = False
    for x in r:
        ok = tg_user(con, x["id"], text) or ok
    return ok


# ------------------------------------------------------------------ jurnal: qarzlar
def dars_debt(d, b, t: date) -> bool:
    """Dars talaba uchun qarzmi: qarz turidagi dars, muddati o‘tgan / belgilangan va baho yo‘q yoki < 3."""
    if d["kind"] not in DEBT_KINDS:
        return False
    if d["kind"] == "mustaqil":
        due = d["muddat"] or d["sana"]
        if due >= t.isoformat():
            return False
    else:
        if not d["belgilandi"] or d["sana"] > t.isoformat():
            return False
    return b is None or b["baho"] is None or b["baho"] < PASS


def student_debts(con, sid: int, gid: int | None) -> list[dict]:
    if not gid:
        return []
    t = today()
    ds = con.execute("SELECT * FROM ak_dars WHERE group_id=? AND kind IN (%s) ORDER BY sana" % ",".join("?" * len(DEBT_KINDS)),
                     (gid, *DEBT_KINDS)).fetchall()
    bs = {r["dars_id"]: r for r in con.execute("SELECT * FROM ak_baho WHERE student_id=?", (sid,))}
    qs = {}
    for q in con.execute("SELECT id, dars_id, holat FROM ak_qayta WHERE student_id=? AND holat NOT IN ('bekor','rad') ORDER BY id", (sid,)):
        qs[q["dars_id"]] = {"id": q["id"], "holat": q["holat"]}
    out = []
    for d in ds:
        b = bs.get(d["id"])
        if dars_debt(d, b, t):
            out.append({"dars_id": d["id"], "subject": d["subject"], "kind": d["kind"], "sana": d["sana"], "mavzu": d["mavzu"],
                        "mavzular": json.loads(d["mavzular"] or "[]"), "muddat": d["muddat"],
                        "davomat": b["davomat"] if b else None, "baho": b["baho"] if b else None, "qayta": qs.get(d["id"])})
    return out


# ------------------------------------------------------------------ eksport
def xlsx(title: str, head: list[str], rows: list[list], widths: list[int] | None = None) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = title[:30]
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1E3A8A")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for r in rows:
        ws.append(["" if v is None else v for v in r])
    for i, w in enumerate(widths or [], start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w
    ws.freeze_panes = "A2"
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


HDR = {"yangi": "🆕", "qabul": "📥", "tayyorlanmoqda": "🛠", "tayyor": "✅", "berildi": "📄", "rad": "❌", "bekor": "↩"}


def mal_msg(m, s: dict) -> str:
    h = m["holat"]
    turi = MAL_TURLARI.get(m["turi"], m["turi"])
    txt = f"{HDR.get(h, '📄')} <b>Ma’lumotnoma {m['no'] or ''}</b>\n{turi}\nHolati: <b>{MAL_HOLAT.get(h, h)}</b>"
    if h == "tayyor":
        if m["usul"] == "elektron" and (m["fayl"] is not None or m["verify_code"]):
            txt += "\nElektron nusxasi platformada: Ma’lumotnoma bo‘limi."
        txt += f"\nOlish joyi: {m['olish_joyi'] or s['joy']}"
    if m["javob"]:
        txt += f"\nDekanat izohi: {m['javob']}"
    return txt


def qarz_msg(q, kun: int) -> str:
    when = "bugun" if kun == 0 else f"{kun} kun qoldi"
    return (f"⏰ <b>Akademik qarz: {q['fan']}</b>\n{QARZ_TURI.get(q['turi'], q['turi'])}"
            + (f", {q['semestr']}-semestr" if q["semestr"] else "")
            + f"\nQayta topshirish muddati: <b>{'.'.join(reversed(q['muddat'].split('-')))}</b> ({when})"
            + (f"\nJoy: {q['joy']}" if q["joy"] else "") + "\nTayyorlaning va o‘z vaqtida topshiring.")


def eslatmalar(con, force=False) -> int:
    """Qarz muddati yaqinlashganda (sozlamadagi kunlar) talabaga bir marta Telegram eslatmasi."""
    key = "ak_esl_last"
    t = today()
    if not force and db.get_setting(con, key, "") == t.isoformat():
        return 0
    db.set_setting(con, key, t.isoformat())
    S = soz(con)
    kunlar = sorted({int(k) for k in S.get("eslatma_kunlar", [7, 3, 1])} | {0})
    sent = 0
    for q in con.execute("SELECT * FROM ak_qarz WHERE holat='ochiq' AND muddat IS NOT NULL AND muddat>=?", (t.isoformat(),)).fetchall():
        kun = (date.fromisoformat(q["muddat"]) - t).days
        if kun not in kunlar:
            continue
        esl = json.loads(q["esl"] or "[]")
        if kun in esl:
            continue
        if tg_student(con, q["student_id"], qarz_msg(q, kun)):
            sent += 1
        esl.append(kun)
        con.execute("UPDATE ak_qarz SET esl=? WHERE id=?", (json.dumps(esl), q["id"]))
    con.commit()
    return sent


# ------------------------------------------------------------------ fayldan qarzlar
QZ_COLS = {
    "id": ("talaba id", "talaba_id", "id", "hemis id", "student id", "talaba raqami", "talaba kodi"),
    "fio": ("fio", "f.i.o", "f.i.sh", "talaba", "familiya ism", "to‘liq ism", "toliq ism", "ism familiya", "talabaning fio"),
    "fan": ("fan", "fan nomi", "fanlar", "subject"),
    "semestr": ("semestr", "semester"),
    "kredit": ("kredit", "credit"),
    "turi": ("turi", "nazorat turi", "qarz turi"),
    "muddat": ("muddat", "qayta topshirish muddati", "topshirish muddati", "oxirgi muddat", "deadline"),
    "imtihon_sana": ("imtihon sanasi", "sana", "qayta topshirish sanasi"),
    "joy": ("joy", "xona", "auditoriya"),
    "sabab": ("sabab", "izoh"),
    "guruh": ("guruh", "group"),
}


def _norm(h) -> str:
    return re.sub(r"\s+", " ", str(h or "").strip().lower().replace("'", "‘").replace("`", "‘").replace("ʻ", "‘").replace("’", "‘"))


def qz_map(headers) -> dict:
    m = {}
    hs = [_norm(h) for h in headers]
    for k, names in QZ_COLS.items():
        ns = [_norm(n) for n in names]
        for i, h in enumerate(hs):
            if h in ns and i not in m.values():
                m[k] = i
                break
    return m


def norm_turi(s: str) -> str:
    s = _norm(s)
    if not s:
        return "yakuniy"
    for k, v in QARZ_TURI.items():
        if s.startswith(k[:4]) or s == _norm(v):
            return k
    if "kurs" in s:
        return "kurs_ishi"
    if "amaliyot" in s:
        return "amaliyot"
    return "yakuniy" if "yakun" in s else "boshqa"


def find_student(con, ext: str, fio: str):
    ext = re.sub(r"\.0$", "", (ext or "").strip())
    if ext:
        r = con.execute("SELECT id FROM students WHERE pseudonym=?", (importer.pseudonym(con, ext),)).fetchone()
        if r:
            return r["id"]
    if fio:
        f = _norm(fio)
        rs = con.execute("SELECT student_id FROM roster WHERE lower(full_name)=?", (f,)).fetchall()
        if len(rs) == 1:
            return rs[0]["student_id"]
    return None


def import_qarz(con, fname: str, data: bytes, u, scope_fid) -> dict:
    headers, rows = importer.read_table(fname, data)
    m = qz_map(headers)
    if "fan" not in m or not ("id" in m or "fio" in m):
        raise ValueError("Faylda «Talaba ID» (yoki «F.I.O») va «Fan» ustunlari bo‘lishi kerak. Shablonni yuklab oling.")
    get = lambda r, f: (str(r[m[f]]).strip() if f in m and m[f] < len(r) and r[m[f]] is not None else "")
    added = dup = 0
    missing, foreign = [], 0
    t = now()
    for n, r in enumerate(rows, start=2):
        fan = get(r, "fan")
        if not fan:
            continue
        sid = find_student(con, get(r, "id"), get(r, "fio"))
        if not sid:
            missing.append({"qator": n, "fio": get(r, "fio")[:60]})
            continue
        info = student_info(con, sid)
        if scope_fid is not None and info.get("fid") != scope_fid:
            foreign += 1
            continue
        turi = norm_turi(get(r, "turi"))
        sem = get(r, "semestr").replace(".0", "")[:10] or None
        if con.execute("SELECT 1 FROM ak_qarz WHERE student_id=? AND fan=? AND turi=? AND COALESCE(semestr,'')=? AND holat='ochiq'",
                       (sid, fan[:200], turi, sem or "")).fetchone():
            dup += 1
            continue
        kr = get(r, "kredit").replace(",", ".")
        con.execute("""INSERT INTO ak_qarz(student_id,faculty_id,fan,semestr,kredit,turi,sabab,muddat,imtihon_sana,joy,manba,created_by,created_at,updated_at)
                       VALUES(?,?,?,?,?,?,?,?,?,?,'excel',?,?,?)""",
                    (sid, info.get("fid"), fan[:200], sem, float(kr) if re.match(r"^\d+(\.\d+)?$", kr) else None, turi,
                     get(r, "sabab")[:300] or None, pdate(get(r, "muddat")), pdate(get(r, "imtihon_sana")), get(r, "joy")[:120] or None,
                     u["id"], t, t))
        added += 1
    con.commit()
    return {"qoshildi": added, "takror": dup, "topilmadi": missing[:50], "topilmadi_soni": len(missing), "boshqa_fakultet": foreign}


# ------------------------------------------------------------------ modellar
class MalIn(BaseModel):
    turi: str
    qayerga: str = ""
    nusxa: int = 1
    til: str = "uz"
    usul: str = "qogoz"
    izoh: str = ""


class MalHolat(BaseModel):
    holat: str
    javob: str = ""
    olish_joyi: str = ""
    muddat: str | None = None


class BahoIn(BaseModel):
    baho: int
    izoh: str = ""


class RolIn(BaseModel):
    user_id: int
    rol: str
    faculty_id: int | None = None


class SozIn(BaseModel):
    sla_kun: int | None = None
    joy: str | None = None
    eslatma_kunlar: list[int] | None = None
    tg: bool | None = None
    shablon: str | None = None
    imzo: str | None = None


class QarzIn(BaseModel):
    student_id: int | None = None
    fan: str | None = None
    semestr: str | None = None
    kredit: float | None = None
    turi: str | None = None
    sabab: str | None = None
    muddat: str | None = None
    imtihon_sana: str | None = None
    joy: str | None = None
    holat: str | None = None
    baho: str | None = None
    izoh: str | None = None


class DarsIn(BaseModel):
    group_id: int
    subject: str
    kind: str
    sana: str
    para: int | None = None
    mavzu: str = ""
    mavzular: list[str] = []
    muddat: str | None = None


class BahoRow(BaseModel):
    student_id: int
    davomat: str | None = None
    baho: int | None = None
    izoh: str | None = None


class BaholarIn(BaseModel):
    rows: list[BahoRow]


class QaytaIn(BaseModel):
    dars_id: int
    mavzu: str = ""
    tayyorlik: str = "tayyor"
    sorov_muddat: str | None = None
    izoh: str = ""


class Savol(BaseModel):
    tur: str = "savol"          # savol (yozma/og‘zaki) | test
    matn: str
    variantlar: list[str] = []
    togri: int | None = None
    audio: bool = True          # og‘zaki (audio) javob talab qilinadi


class TopshiriqIn(BaseModel):
    savollar: list[Savol]
    muddat: str | None = None   # shu sanagacha bajarish (YYYY-MM-DD)
    vaqt_daq: int = 30          # boshlagandan keyin vaqt (daqiqa)
    izoh: str = ""


class IzohIn(BaseModel):
    izoh: str = ""


class Javob(BaseModel):
    matn: str = ""
    tanlov: int | None = None
    audio_id: int | None = None


class JavobIn(BaseModel):
    javoblar: list[Javob]


class BaholashIn(BaseModel):
    baho: int | None = None
    izoh: str = ""
    oqib_berilgan: bool = False
    qaytarish: bool = False


# ------------------------------------------------------------------ marshrutlar
def register(app, M):
    role, get_con, current_user = M.role, M.get_con, M.current_user
    P = "/api/akademik"

    def acon(con=Depends(get_con)):
        ensure(con)
        return con

    def roles_of(con, u) -> dict:
        return {r["rol"]: r["faculty_id"] for r in con.execute("SELECT rol, faculty_id FROM kt_rol WHERE user_id=?", (u["id"],))}

    def reg_info(con, u) -> dict:
        """registrator ofisi huquqlari: view (ko‘rish), ish (ishlash), scope (None – hamma, son – fakultet), rollar (boshqarish)."""
        if u["role"] == "admin":
            return {"view": True, "ish": False, "scope": None, "rollar": True, "nom": "Super admin"}
        if u["role"] != "rahbariyat":
            return {"view": False, "ish": False, "scope": None, "rollar": False}
        rs = roles_of(con, u)
        if "registrator" in rs:
            return {"view": True, "ish": True, "scope": None, "rollar": True, "nom": "Registrator ofisi rahbari"}
        if "dekan" in rs:
            return {"view": True, "ish": True, "scope": rs["dekan"] or -1, "rollar": False, "nom": "Dekan"}
        any_role = con.execute("SELECT 1 FROM kt_rol WHERE rol IN ('registrator','dekan') LIMIT 1").fetchone()
        return {"view": True, "ish": not any_role, "scope": None, "rollar": not any_role, "nom": "Rahbariyat"}

    def reg_view(u=Depends(role("rahbariyat", "admin")), con=Depends(acon)):
        return u

    def reg_ish(u=Depends(role("rahbariyat")), con=Depends(acon)):
        if not reg_info(con, u)["ish"]:
            raise HTTPException(403, "Bu amal registrator ofisi (dekanat) uchun")
        return u

    def scope_of(con, u):
        return reg_info(con, u)["scope"]

    def check_fid(con, u, fid):
        s = scope_of(con, u)
        if s is not None and fid != s:
            raise HTTPException(403, "Bu talaba sizning fakultetingizda emas")

    def my_sid(u):
        if not u["student_id"]:
            raise HTTPException(400, "Hisobingiz talaba ro‘yxatiga bog‘lanmagan. Dekanatga murojaat qiling.")
        return u["student_id"]

    def teacher_gids(con, u) -> set:
        return {r["group_id"] for r in con.execute("SELECT group_id FROM teacher_groups WHERE user_id=?", (u["id"],))}

    def lazy(con):
        try:
            eslatmalar(con)
        except Exception:
            pass

    # ---------------------------------------------------------- umumiy
    @app.get(P + "/rol", tags=["Akademik"])
    def ak_rol(u=Depends(current_user), con=Depends(acon)):
        r = reg_info(con, u)
        f = con.execute("SELECT name FROM faculties WHERE id=?", (r["scope"],)).fetchone() if r.get("scope") else None
        r["fakultet"] = f["name"] if f else None
        r["role"] = u["role"]
        return r

    # ---------------------------------------------------------- talaba: kalendar va fanlar
    @app.get(P + "/talaba", tags=["Akademik"])
    def ak_talaba(oy: str | None = None, u=Depends(role("talaba")), con=Depends(acon)):
        lazy(con)
        sid = my_sid(u)
        info = student_info(con, sid)
        gid = info.get("group_id")
        t = today()
        try:
            y, mo = (int(x) for x in (oy or t.strftime("%Y-%m")).split("-")[:2])
            first = date(y, mo, 1)
        except Exception:
            first = t.replace(day=1)
        nxt = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
        days: dict[str, list] = {}

        def add(d, ev):
            days.setdefault(d, []).append(ev)

        sched = []
        if gid:
            sched = [dict(r) for r in con.execute("SELECT weekday,pair,time,subject,teacher,room,kind,week FROM schedule WHERE group_id=? ORDER BY weekday,pair", (gid,))]
            d = first
            while d < nxt:
                for s in sched:
                    if s["weekday"] == d.isoweekday():
                        add(d.isoformat(), {"t": "dars", "subject": s["subject"], "time": s["time"], "pair": s["pair"], "room": s["room"], "kind": s["kind"]})
                d += timedelta(days=1)
        # jurnal (davomat va baholar)
        bs = {r["dars_id"]: r for r in con.execute("SELECT * FROM ak_baho WHERE student_id=?", (sid,))}
        fan: dict[str, dict] = {}
        if gid:
            for d in con.execute("SELECT * FROM ak_dars WHERE group_id=? ORDER BY sana", (gid,)).fetchall():
                b = bs.get(d["id"])
                debt = dars_debt(d, b, t)
                f = fan.setdefault(d["subject"], {"subject": d["subject"], "darslar": 0, "bor": 0, "yoq": 0, "sababli": 0, "baholar": [], "qarzlar": 0,
                                                  "turlar": {k: {"jami": 0, "qarz": 0} for k in KINDS}})
                f["turlar"][d["kind"]]["jami"] += 1
                if d["kind"] != "mustaqil" and d["belgilandi"]:
                    f["darslar"] += 1
                    dv = b["davomat"] if b else None
                    if dv in ("bor", "kech"):
                        f["bor"] += 1
                    elif dv == "yoq":
                        f["yoq"] += 1
                    elif dv == "sababli":
                        f["sababli"] += 1
                if b and b["baho"] is not None:
                    f["baholar"].append(b["baho"])
                if debt:
                    f["qarzlar"] += 1
                    f["turlar"][d["kind"]]["qarz"] += 1
                if first.isoformat() <= d["sana"] < nxt.isoformat():
                    add(d["sana"], {"t": "jurnal", "dars_id": d["id"], "subject": d["subject"], "kind": d["kind"], "mavzu": d["mavzu"],
                                    "davomat": b["davomat"] if b else None, "baho": b["baho"] if b else None,
                                    "qayta": bool(b and b["qayta_id"]), "qarz": debt})
        for f in fan.values():
            f["ortacha"] = round(sum(f["baholar"]) / len(f["baholar"]), 2) if f["baholar"] else None
            f["davomat_foiz"] = round(100 * f["bor"] / f["darslar"]) if f["darslar"] else None
        # imtihonlar
        try:
            ex = M.tests_calendar(u=u, con=con)["exams"]
        except Exception:
            ex = []
        for e in ex:
            if e.get("opens"):
                dd = "-".join(reversed(e["opens"][:10].split(".")))
                if first.isoformat() <= dd < nxt.isoformat():
                    add(dd, {"t": "imtihon", "subject": e.get("subject") or e.get("title"), "time": e["opens"][11:16], "room": e.get("room")})
        qarz = [dict(r) for r in con.execute("SELECT id,fan,semestr,kredit,turi,sabab,muddat,imtihon_sana,joy,holat,baho FROM ak_qarz WHERE student_id=? ORDER BY holat='ochiq' DESC, muddat", (sid,))]
        for q in qarz:
            for k, lab in (("muddat", "qarz_muddat"), ("imtihon_sana", "qarz_imtihon")):
                if q[k] and first.isoformat() <= q[k] < nxt.isoformat() and q["holat"] == "ochiq":
                    add(q[k], {"t": lab, "subject": q["fan"], "turi": q["turi"]})
        for q in con.execute("SELECT q.id, q.muddat, d.subject FROM ak_qayta q JOIN ak_dars d ON d.id=q.dars_id WHERE q.student_id=? AND q.holat IN ('topshiriq','qaytarildi') AND q.muddat IS NOT NULL", (sid,)):
            if first.isoformat() <= q["muddat"][:10] < nxt.isoformat():
                add(q["muddat"][:10], {"t": "topshiriq", "subject": q["subject"], "qayta_id": q["id"]})
        return {"talaba": {k: info.get(k) for k in ("fio", "guruh", "fakultet", "yonalish", "kurs")}, "oy": first.strftime("%Y-%m"), "bugun": t.isoformat(),
                "kunlar": days, "jadval": sched, "fanlar": sorted(fan.values(), key=lambda x: x["subject"]),
                "qarzlar": student_debts(con, sid, gid), "rasmiy_qarzlar": qarz, "turlar": KINDS}

    # ---------------------------------------------------------- qayta o‘zlashtirish (talaba)
    def qayta_row(con, q, full=False, for_student=False) -> dict:
        d = con.execute("SELECT * FROM ak_dars WHERE id=?", (q["dars_id"],)).fetchone()
        tch = con.execute("SELECT full_name, login FROM users WHERE id=?", (q["teacher_id"],)).fetchone() if q["teacher_id"] else None
        o = {"id": q["id"], "holat": q["holat"], "holat_nomi": QAYTA_HOLAT.get(q["holat"], q["holat"]), "mavzu": q["mavzu"], "tayyorlik": q["tayyorlik"],
             "sorov_muddat": q["sorov_muddat"], "izoh": q["izoh"], "muddat": q["muddat"], "vaqt_daq": q["vaqt_daq"], "boshlandi": q["boshlandi"],
             "baho": q["baho"], "auto_ball": q["auto_ball"], "oqituvchi_izoh": q["oqituvchi_izoh"], "oqib_berilgan": bool(q["oqib_berilgan"]),
             "created_at": q["created_at"], "updated_at": q["updated_at"], "oqituvchi": uname(tch) if tch else None,
             "dars": {"id": d["id"], "subject": d["subject"], "kind": d["kind"], "kind_nomi": KINDS.get(d["kind"]), "sana": d["sana"], "mavzu": d["mavzu"],
                      "group_id": d["group_id"]} if d else None}
        if not for_student or q["holat"] != "yangi":
            pass
        if full:
            top = json.loads(q["topshiriq"] or "null")
            started = bool(q["boshlandi"])
            if top and for_student and not started and q["holat"] in ("topshiriq", "qaytarildi"):
                top = {"soni": len(top.get("savollar", [])), "izoh": top.get("izoh"), "yashirin": True}
            elif top and for_student and q["holat"] in ("topshiriq", "qaytarildi"):
                top = {**top, "savollar": [{k: v for k, v in s.items() if k != "togri"} for s in top.get("savollar", [])]}
            o["topshiriq"] = top
            o["javob"] = json.loads(q["javob"] or "null")
            o["audio"] = [{"id": a["id"], "idx": a["idx"], "sekund": a["sekund"]} for a in
                          con.execute("SELECT id, idx, sekund FROM ak_audio WHERE qayta_id=? ORDER BY idx, id", (q["id"],))]
            o["tarix"] = json.loads(q["tarix"] or "[]")
            if q["boshlandi"] and q["vaqt_daq"]:
                end = datetime.fromisoformat(q["boshlandi"].replace("Z", "+00:00")) + timedelta(minutes=q["vaqt_daq"])
                o["tugash"] = end.isoformat()
            si = student_info(con, q["student_id"])
            o["talaba"] = {"fio": si.get("fio"), "guruh": si.get("guruh")}
        return o

    def own_qayta(con, u, qid):
        q = con.execute("SELECT * FROM ak_qayta WHERE id=?", (qid,)).fetchone()
        if not q or q["student_id"] != u["student_id"]:
            raise HTTPException(404, "So‘rov topilmadi")
        return q

    def teacher_of_dars(con, d):
        if d["teacher_id"]:
            return d["teacher_id"]
        r = con.execute("SELECT u.id FROM teacher_groups tg JOIN users u ON u.id=tg.user_id WHERE tg.group_id=? AND u.role='oqituvchi' ORDER BY u.id LIMIT 1",
                        (d["group_id"],)).fetchone()
        return r["id"] if r else None

    @app.post(P + "/qayta", tags=["Akademik"])
    def ak_qayta_new(b: QaytaIn, u=Depends(role("talaba")), con=Depends(acon)):
        sid = my_sid(u)
        info = student_info(con, sid)
        d = con.execute("SELECT * FROM ak_dars WHERE id=?", (b.dars_id,)).fetchone()
        if not d or d["group_id"] != info.get("group_id"):
            raise HTTPException(404, "Dars topilmadi")
        bh = con.execute("SELECT * FROM ak_baho WHERE dars_id=? AND student_id=?", (d["id"], sid)).fetchone()
        if not dars_debt(d, bh, today()):
            raise HTTPException(400, "Bu dars bo‘yicha qarzingiz yo‘q")
        if con.execute("SELECT 1 FROM ak_qayta WHERE student_id=? AND dars_id=? AND holat IN ('yangi','topshiriq','topshirildi','qaytarildi')", (sid, d["id"])).fetchone():
            raise HTTPException(400, "Bu dars bo‘yicha so‘rovingiz allaqachon bor")
        mavzu = (b.mavzu or d["mavzu"] or "").strip()[:300]
        if not mavzu:
            raise HTTPException(400, "Mavzuni tanlang yoki yozing")
        sm = pdate(b.sorov_muddat) if b.sorov_muddat else None
        if sm and sm < today().isoformat():
            raise HTTPException(400, "Muddat o‘tgan sana bo‘lishi mumkin emas")
        tch = teacher_of_dars(con, d)
        t = now()
        qid = con.execute("""INSERT INTO ak_qayta(student_id,user_id,dars_id,teacher_id,mavzu,tayyorlik,sorov_muddat,izoh,holat,tarix,created_at,updated_at)
                             VALUES(?,?,?,?,?,?,?,?,'yangi',?,?,?)""",
                          (sid, u["id"], d["id"], tch, mavzu, (b.tayyorlik or "tayyor")[:40], sm, b.izoh[:1000] or None,
                           tarix_add(None, "yangi", uname(u)), t, t)).lastrowid
        con.commit()
        tg_user(con, tch, f"📝 <b>Qayta o‘zlashtirish so‘rovi</b>\n{info.get('fio')} ({info.get('guruh')})\n{d['subject']} – {KINDS.get(d['kind'])}, {d['sana']}\nMavzu: {mavzu}"
                + (f"\nSo‘ralgan muddat: {sm}" if sm else "\nTayyor"))
        return {"id": qid}

    @app.get(P + "/qayta/mening", tags=["Akademik"])
    def ak_qayta_my(u=Depends(role("talaba")), con=Depends(acon)):
        sid = my_sid(u)
        return {"items": [qayta_row(con, q) for q in con.execute("SELECT * FROM ak_qayta WHERE student_id=? ORDER BY id DESC", (sid,)).fetchall()]}

    @app.get(P + "/qayta/{qid}", tags=["Akademik"])
    def ak_qayta_get(qid: int, u=Depends(current_user), con=Depends(acon)):
        q = con.execute("SELECT * FROM ak_qayta WHERE id=?", (qid,)).fetchone()
        if not q:
            raise HTTPException(404, "So‘rov topilmadi")
        if u["role"] == "talaba":
            if q["student_id"] != u["student_id"]:
                raise HTTPException(404, "So‘rov topilmadi")
            return qayta_row(con, q, True, True)
        if u["role"] == "oqituvchi":
            d = con.execute("SELECT group_id FROM ak_dars WHERE id=?", (q["dars_id"],)).fetchone()
            if q["teacher_id"] != u["id"] and not (d and d["group_id"] in teacher_gids(con, u)):
                raise HTTPException(403, "Bu so‘rov sizga tegishli emas")
            return qayta_row(con, q, True)
        if u["role"] in ("rahbariyat", "admin"):
            check_fid(con, u, student_info(con, q["student_id"]).get("fid"))
            return qayta_row(con, q, True)
        raise HTTPException(403, "Ruxsat yo‘q")

    @app.delete(P + "/qayta/{qid}", tags=["Akademik"])
    def ak_qayta_cancel(qid: int, u=Depends(role("talaba")), con=Depends(acon)):
        q = own_qayta(con, u, qid)
        if q["holat"] != "yangi":
            raise HTTPException(400, "Faqat ko‘rib chiqilmagan so‘rovni bekor qilish mumkin")
        con.execute("UPDATE ak_qayta SET holat='bekor', tarix=?, updated_at=? WHERE id=?", (tarix_add(q["tarix"], "bekor", uname(u)), now(), qid))
        con.commit()
        return {"ok": True}

    def time_left(q) -> float | None:
        if not q["boshlandi"] or not q["vaqt_daq"]:
            return None
        st = datetime.fromisoformat(q["boshlandi"].replace("Z", "+00:00"))
        if st.tzinfo is None:
            st = st.replace(tzinfo=timezone.utc)
        return (st + timedelta(minutes=q["vaqt_daq"], seconds=90) - datetime.now(timezone.utc)).total_seconds()

    @app.post(P + "/qayta/{qid}/boshlash", tags=["Akademik"])
    def ak_qayta_start(qid: int, u=Depends(role("talaba")), con=Depends(acon)):
        q = own_qayta(con, u, qid)
        if q["holat"] not in ("topshiriq", "qaytarildi"):
            raise HTTPException(400, "Topshiriq hali berilmagan")
        if q["muddat"] and q["muddat"][:10] < today().isoformat():
            raise HTTPException(400, "Topshiriq muddati o‘tgan. O‘qituvchidan yangi muddat so‘rang.")
        if not q["boshlandi"]:
            con.execute("UPDATE ak_qayta SET boshlandi=?, updated_at=? WHERE id=?", (datetime.now(timezone.utc).isoformat(timespec="seconds"), now(), qid))
            con.commit()
            q = own_qayta(con, u, qid)
        return qayta_row(con, q, True, True)

    @app.post(P + "/qayta/{qid}/audio", tags=["Akademik"])
    async def ak_audio_up(qid: int, idx: int = Form(...), sekund: float = Form(0), file: UploadFile = File(...),
                          u=Depends(role("talaba")), con=Depends(acon)):
        q = own_qayta(con, u, qid)
        if q["holat"] not in ("topshiriq", "qaytarildi") or not q["boshlandi"]:
            raise HTTPException(400, "Avval topshiriqni boshlang")
        tl = time_left(q)
        if tl is not None and tl < 0:
            raise HTTPException(400, "Ajratilgan vaqt tugadi")
        data = await file.read(AUDIO_MAX + 1)
        if len(data) > AUDIO_MAX:
            raise HTTPException(400, "Audio juda katta (8 MB gacha, taxminan 5 daqiqa)")
        if len(data) < 200:
            raise HTTPException(400, "Audio bo‘sh – mikrofonni tekshiring")
        mime = (file.content_type or "audio/webm").split(";")[0]
        if not mime.startswith("audio/") and mime != "video/webm":
            raise HTTPException(400, "Faqat audio yozuv qabul qilinadi")
        con.execute("DELETE FROM ak_audio WHERE qayta_id=? AND idx=?", (qid, idx))
        aid = con.execute("INSERT INTO ak_audio(qayta_id,idx,student_id,mime,data,sekund,created_at) VALUES(?,?,?,?,?,?,?)",
                          (qid, idx, q["student_id"], mime if mime.startswith("audio/") else "audio/webm", data, round(sekund, 1), now())).lastrowid
        con.commit()
        return {"id": aid, "sekund": round(sekund, 1)}

    @app.get(P + "/audio/{aid}", tags=["Akademik"])
    def ak_audio_get(aid: int, u=Depends(current_user), con=Depends(acon)):
        a = con.execute("SELECT a.*, q.teacher_id, q.dars_id FROM ak_audio a JOIN ak_qayta q ON q.id=a.qayta_id WHERE a.id=?", (aid,)).fetchone()
        if not a:
            raise HTTPException(404, "Audio topilmadi")
        ok = False
        if u["role"] == "talaba":
            ok = a["student_id"] == u["student_id"]
        elif u["role"] == "oqituvchi":
            d = con.execute("SELECT group_id FROM ak_dars WHERE id=?", (a["dars_id"],)).fetchone()
            ok = a["teacher_id"] == u["id"] or bool(d and d["group_id"] in teacher_gids(con, u))
        elif u["role"] in ("rahbariyat", "admin"):
            s = scope_of(con, u)
            ok = s is None or student_info(con, a["student_id"]).get("fid") == s
        if not ok:
            raise HTTPException(403, "Ruxsat yo‘q")
        return Response(a["data"], media_type=a["mime"], headers={"Cache-Control": "private, max-age=600", "Accept-Ranges": "none"})

    @app.post(P + "/qayta/{qid}/topshirish", tags=["Akademik"])
    def ak_qayta_submit(qid: int, b: JavobIn, u=Depends(role("talaba")), con=Depends(acon)):
        q = own_qayta(con, u, qid)
        if q["holat"] not in ("topshiriq", "qaytarildi") or not q["boshlandi"]:
            raise HTTPException(400, "Topshiriq boshlanmagan")
        top = json.loads(q["topshiriq"] or "{}")
        sv = top.get("savollar", [])
        js = [j.model_dump() for j in b.javoblar][:len(sv)]
        while len(js) < len(sv):
            js.append({"matn": "", "tanlov": None, "audio_id": None})
        auds = {a["idx"]: a["id"] for a in con.execute("SELECT id, idx FROM ak_audio WHERE qayta_id=?", (qid,))}
        tl = time_left(q)
        late = tl is not None and tl < 0
        missing = []
        test_n = test_ok = 0
        for i, (s, j) in enumerate(zip(sv, js)):
            j["matn"] = (j.get("matn") or "")[:4000]
            j["audio_id"] = auds.get(i)
            if s.get("tur") == "test":
                test_n += 1
                if j.get("tanlov") is not None and j["tanlov"] == s.get("togri"):
                    test_ok += 1
                if j.get("tanlov") is None:
                    missing.append(i + 1)
            elif s.get("audio") and not j["audio_id"]:
                missing.append(i + 1)
            elif not s.get("audio") and not j["matn"].strip() and not j["audio_id"]:
                missing.append(i + 1)
        if missing and not late:
            raise HTTPException(400, "Javob berilmagan savollar: " + ", ".join(map(str, missing)))
        ab = round(100 * test_ok / test_n) if test_n else None
        con.execute("UPDATE ak_qayta SET holat='topshirildi', javob=?, auto_ball=?, tarix=?, updated_at=? WHERE id=?",
                    (json.dumps({"javoblar": js, "kech": late, "topshirildi": now()}, ensure_ascii=False), ab,
                     tarix_add(q["tarix"], "topshirildi", uname(u), "vaqt tugagach" if late else None), now(), qid))
        con.commit()
        d = con.execute("SELECT subject FROM ak_dars WHERE id=?", (q["dars_id"],)).fetchone()
        info = student_info(con, q["student_id"])
        tg_user(con, q["teacher_id"], f"🎧 <b>Topshiriq bajarildi</b>\n{info.get('fio')} ({info.get('guruh')}) – {d['subject'] if d else ''}\nTinglab baholang: platforma → Jurnal va qayta topshirish.")
        return {"ok": True, "auto_ball": ab}

    # ---------------------------------------------------------- o‘qituvchi: jurnal
    def can_group(con, u, gid):
        if u["role"] == "oqituvchi" and gid not in teacher_gids(con, u):
            raise HTTPException(403, "Bu guruh sizga biriktirilmagan")

    @app.get(P + "/oqituvchi", tags=["Akademik"])
    def ak_teacher_home(u=Depends(role("oqituvchi", "rahbariyat", "admin")), con=Depends(acon)):
        if u["role"] == "oqituvchi":
            gids = sorted(teacher_gids(con, u))
        else:
            s = scope_of(con, u)
            gids = [r["id"] for r in con.execute("SELECT id FROM groups_" + (" WHERE faculty_id=?" if s is not None else "") + " ORDER BY name", (s,) if s is not None else ())]
        gs = []
        for gid in gids:
            g = con.execute("SELECT id, name, direction, course FROM groups_ WHERE id=?", (gid,)).fetchone()
            if not g:
                continue
            subj = sorted({r["subject"] for r in con.execute("SELECT DISTINCT subject FROM schedule WHERE group_id=?", (gid,))}
                          | {r["subject"] for r in con.execute("SELECT DISTINCT subject FROM ak_dars WHERE group_id=?", (gid,))})
            gs.append({"id": g["id"], "name": g["name"], "direction": g["direction"], "course": g["course"], "fanlar": subj,
                       "talabalar": con.execute("SELECT COUNT(*) FROM students WHERE group_id=?", (gid,)).fetchone()[0]})
        cnt = {}
        if u["role"] == "oqituvchi":
            for r in con.execute("SELECT holat, COUNT(*) n FROM ak_qayta WHERE teacher_id=? GROUP BY holat", (u["id"],)):
                cnt[r["holat"]] = r["n"]
        return {"guruhlar": gs, "turlar": KINDS, "sorovlar": cnt}

    @app.get(P + "/jurnal", tags=["Akademik"])
    def ak_jurnal(group_id: int, subject: str, u=Depends(role("oqituvchi", "rahbariyat", "admin")), con=Depends(acon)):
        can_group(con, u, group_id)
        if u["role"] != "oqituvchi":
            g = con.execute("SELECT faculty_id FROM groups_ WHERE id=?", (group_id,)).fetchone()
            check_fid(con, u, g["faculty_id"] if g else None)
        st = group_students(con, group_id)
        ds = con.execute("SELECT * FROM ak_dars WHERE group_id=? AND subject=? ORDER BY sana, COALESCE(para,0), id", (group_id, subject)).fetchall()
        ids = [d["id"] for d in ds]
        cells = {}
        if ids:
            for b in con.execute("SELECT * FROM ak_baho WHERE dars_id IN (%s)" % ",".join("?" * len(ids)), ids):
                cells[f"{b['dars_id']}:{b['student_id']}"] = {"d": b["davomat"], "b": b["baho"], "q": bool(b["qayta_id"]), "i": b["izoh"]}
        return {"talabalar": st, "darslar": [{"id": d["id"], "kind": d["kind"], "sana": d["sana"], "para": d["para"], "mavzu": d["mavzu"],
                                              "mavzular": json.loads(d["mavzular"] or "[]"), "muddat": d["muddat"], "belgilandi": bool(d["belgilandi"])} for d in ds],
                "katak": cells, "turlar": KINDS}

    @app.post(P + "/dars", tags=["Akademik"])
    def ak_dars_new(b: DarsIn, u=Depends(role("oqituvchi")), con=Depends(acon)):
        can_group(con, u, b.group_id)
        if b.kind not in KINDS:
            raise HTTPException(400, "Mashg‘ulot turi noto‘g‘ri")
        sana = pdate(b.sana)
        if not sana or not b.subject.strip():
            raise HTTPException(400, "Fan va sana kiritilishi shart")
        mv = [x.strip()[:200] for x in b.mavzular if x.strip()][:60]
        muddat = pdate(b.muddat) if b.muddat else None
        if b.kind == "mustaqil" and not muddat:
            raise HTTPException(400, "Mustaqil ta’lim uchun topshirish muddatini kiriting")
        did = con.execute("INSERT INTO ak_dars(group_id,subject,kind,sana,para,mavzu,mavzular,muddat,teacher_id,belgilandi,created_at) VALUES(?,?,?,?,?,?,?,?,?,0,?)",
                          (b.group_id, b.subject.strip()[:200], b.kind, sana, b.para, b.mavzu.strip()[:300] or None,
                           json.dumps(mv, ensure_ascii=False) if mv else None, muddat, u["id"], now())).lastrowid
        con.commit()
        return {"id": did}

    def own_dars(con, u, did):
        d = con.execute("SELECT * FROM ak_dars WHERE id=?", (did,)).fetchone()
        if not d:
            raise HTTPException(404, "Dars topilmadi")
        can_group(con, u, d["group_id"])
        return d

    @app.patch(P + "/dars/{did}", tags=["Akademik"])
    def ak_dars_edit(did: int, b: DarsIn, u=Depends(role("oqituvchi")), con=Depends(acon)):
        own_dars(con, u, did)
        mv = [x.strip()[:200] for x in b.mavzular if x.strip()][:60]
        con.execute("UPDATE ak_dars SET kind=?, sana=?, para=?, mavzu=?, mavzular=?, muddat=? WHERE id=?",
                    (b.kind if b.kind in KINDS else "amaliy", pdate(b.sana), b.para, b.mavzu.strip()[:300] or None,
                     json.dumps(mv, ensure_ascii=False) if mv else None, pdate(b.muddat) if b.muddat else None, did))
        con.commit()
        return {"ok": True}

    @app.delete(P + "/dars/{did}", tags=["Akademik"])
    def ak_dars_del(did: int, u=Depends(role("oqituvchi")), con=Depends(acon)):
        own_dars(con, u, did)
        if con.execute("SELECT 1 FROM ak_qayta WHERE dars_id=? AND holat NOT IN ('bekor','rad')", (did,)).fetchone():
            raise HTTPException(400, "Bu dars bo‘yicha qayta topshirish so‘rovlari bor – o‘chirib bo‘lmaydi")
        con.execute("DELETE FROM ak_dars WHERE id=?", (did,))
        con.commit()
        return {"ok": True}

    @app.put(P + "/dars/{did}/baholar", tags=["Akademik"])
    def ak_baholar(did: int, b: BaholarIn, u=Depends(role("oqituvchi")), con=Depends(acon)):
        d = own_dars(con, u, did)
        valid = {s["id"] for s in group_students(con, d["group_id"])}
        t = now()
        for r in b.rows:
            if r.student_id not in valid:
                continue
            dv = r.davomat if r.davomat in DAVOMAT else None
            bh = r.baho if r.baho in (2, 3, 4, 5) else None
            ex = con.execute("SELECT qayta_id FROM ak_baho WHERE dars_id=? AND student_id=?", (did, r.student_id)).fetchone()
            if ex and ex["qayta_id"]:
                continue  # qayta topshirish orqali qo‘yilgan baho jurnaldan o‘zgartirilmaydi
            con.execute("""INSERT INTO ak_baho(dars_id,student_id,davomat,baho,izoh,updated_at,updated_by) VALUES(?,?,?,?,?,?,?)
                           ON CONFLICT(dars_id,student_id) DO UPDATE SET davomat=excluded.davomat, baho=excluded.baho, izoh=excluded.izoh,
                           updated_at=excluded.updated_at, updated_by=excluded.updated_by""",
                        (did, r.student_id, dv, bh, (r.izoh or "")[:200] or None, t, u["id"]))
        con.execute("UPDATE ak_dars SET belgilandi=1 WHERE id=?", (did,))
        con.commit()
        return {"ok": True}

    # ---------------------------------------------------------- o‘qituvchi: qayta topshirish so‘rovlari
    @app.get(P + "/oqituvchi/sorovlar", tags=["Akademik"])
    def ak_teacher_req(holat: str = "", u=Depends(role("oqituvchi")), con=Depends(acon)):
        gids = teacher_gids(con, u)
        rows = con.execute("SELECT q.* FROM ak_qayta q JOIN ak_dars d ON d.id=q.dars_id WHERE (q.teacher_id=? OR d.group_id IN (%s)) %s ORDER BY q.updated_at DESC LIMIT 500"
                           % (",".join("?" * len(gids)) or "NULL", "AND q.holat=?" if holat else ""),
                           (u["id"], *gids, *([holat] if holat else []))).fetchall()
        out = []
        for q in rows:
            o = qayta_row(con, q)
            si = student_info(con, q["student_id"])
            o["talaba"] = {"fio": si.get("fio"), "guruh": si.get("guruh")}
            out.append(o)
        return {"items": out}

    def teacher_q(con, u, qid):
        q = con.execute("SELECT * FROM ak_qayta WHERE id=?", (qid,)).fetchone()
        if not q:
            raise HTTPException(404, "So‘rov topilmadi")
        d = con.execute("SELECT * FROM ak_dars WHERE id=?", (q["dars_id"],)).fetchone()
        if q["teacher_id"] != u["id"] and not (d and d["group_id"] in teacher_gids(con, u)):
            raise HTTPException(403, "Bu so‘rov sizga tegishli emas")
        return q, d

    @app.post(P + "/qayta/{qid}/topshiriq", tags=["Akademik"])
    def ak_task(qid: int, b: TopshiriqIn, u=Depends(role("oqituvchi")), con=Depends(acon)):
        q, d = teacher_q(con, u, qid)
        if q["holat"] not in ("yangi", "topshiriq", "qaytarildi"):
            raise HTTPException(400, "Bu bosqichda topshiriq berib bo‘lmaydi")
        sv = []
        for s in b.savollar[:30]:
            if not s.matn.strip():
                continue
            if s.tur == "test":
                vs = [v.strip()[:300] for v in s.variantlar if v.strip()][:6]
                if len(vs) < 2 or s.togri is None or not (0 <= s.togri < len(vs)):
                    raise HTTPException(400, "Test savolida kamida 2 ta variant va to‘g‘ri javob bo‘lishi kerak")
                sv.append({"tur": "test", "matn": s.matn.strip()[:1500], "variantlar": vs, "togri": s.togri})
            else:
                sv.append({"tur": "savol", "matn": s.matn.strip()[:1500], "audio": bool(s.audio)})
        if not sv:
            raise HTTPException(400, "Kamida bitta savol kiriting")
        muddat = pdate(b.muddat) if b.muddat else (q["sorov_muddat"] or (today() + timedelta(days=7)).isoformat())
        if muddat < today().isoformat():
            raise HTTPException(400, "Muddat o‘tgan sana bo‘lishi mumkin emas")
        vd = max(5, min(180, b.vaqt_daq or 30))
        con.execute("""UPDATE ak_qayta SET holat='topshiriq', topshiriq=?, muddat=?, vaqt_daq=?, boshlandi=NULL, javob=NULL, auto_ball=NULL,
                       teacher_id=COALESCE(teacher_id, ?), tarix=?, updated_at=? WHERE id=?""",
                    (json.dumps({"savollar": sv, "izoh": b.izoh.strip()[:1000] or None}, ensure_ascii=False), muddat, vd, u["id"],
                     tarix_add(q["tarix"], "topshiriq", uname(u)), now(), qid))
        con.execute("DELETE FROM ak_audio WHERE qayta_id=?", (qid,))
        con.commit()
        tg_student(con, q["student_id"], f"📚 <b>Qayta o‘zlashtirish topshirig‘i berildi</b>\n{d['subject']} – {q['mavzu']}\nSavollar: {len(sv)} ta, vaqt: {vd} daqiqa"
                   f"\nBajarish muddati: {'.'.join(reversed(muddat.split('-')))}\nPlatforma → Mening kalendarim → Qayta topshirish.")
        return {"ok": True}

    @app.post(P + "/qayta/{qid}/rad", tags=["Akademik"])
    def ak_reject(qid: int, b: IzohIn, u=Depends(role("oqituvchi")), con=Depends(acon)):
        q, d = teacher_q(con, u, qid)
        if q["holat"] not in ("yangi", "topshiriq"):
            raise HTTPException(400, "Bu bosqichda rad etib bo‘lmaydi")
        if not b.izoh.strip():
            raise HTTPException(400, "Rad etish sababini yozing")
        con.execute("UPDATE ak_qayta SET holat='rad', oqituvchi_izoh=?, tarix=?, updated_at=? WHERE id=?",
                    (b.izoh.strip()[:1000], tarix_add(q["tarix"], "rad", uname(u), b.izoh), now(), qid))
        con.commit()
        tg_student(con, q["student_id"], f"❌ Qayta o‘zlashtirish so‘rovingiz rad etildi ({d['subject']}).\nSabab: {b.izoh.strip()[:300]}")
        return {"ok": True}

    @app.post(P + "/qayta/{qid}/baholash", tags=["Akademik"])
    def ak_grade(qid: int, b: BaholashIn, u=Depends(role("oqituvchi")), con=Depends(acon)):
        q, d = teacher_q(con, u, qid)
        if q["holat"] != "topshirildi":
            raise HTTPException(400, "Talaba hali topshiriqni bajarmagan")
        if b.oqib_berilgan or b.qaytarish:
            iz = b.izoh.strip() or ("Javob o‘qib berilgan – o‘z so‘zingiz bilan tushuntiring." if b.oqib_berilgan else "")
            if not iz:
                raise HTTPException(400, "Qayta bajarish sababini yozing")
            con.execute("""UPDATE ak_qayta SET holat='qaytarildi', oqib_berilgan=?, oqituvchi_izoh=?, boshlandi=NULL, muddat=MAX(COALESCE(muddat,''), ?),
                           tarix=?, updated_at=? WHERE id=?""",
                        (1 if b.oqib_berilgan else 0, iz[:1000], (today() + timedelta(days=3)).isoformat(),
                         tarix_add(q["tarix"], "qaytarildi", uname(u), iz), now(), qid))
            con.execute("DELETE FROM ak_audio WHERE qayta_id=?", (qid,))
            con.commit()
            tg_student(con, q["student_id"], f"↩ <b>Topshiriq qayta bajarilishi kerak</b> ({d['subject']})\n{iz[:400]}")
            return {"ok": True, "holat": "qaytarildi"}
        if b.baho not in (2, 3, 4, 5):
            raise HTTPException(400, "Baho 2 dan 5 gacha bo‘lishi kerak")
        t = now()
        con.execute("UPDATE ak_qayta SET holat='baholandi', baho=?, oqituvchi_izoh=?, oqib_berilgan=0, tarix=?, updated_at=? WHERE id=?",
                    (b.baho, b.izoh.strip()[:1000] or None, tarix_add(q["tarix"], "baholandi", uname(u), f"baho {b.baho}"), t, qid))
        if b.baho >= PASS:
            con.execute("""INSERT INTO ak_baho(dars_id,student_id,davomat,baho,izoh,qayta_id,updated_at,updated_by) VALUES(?,?,NULL,?,?,?,?,?)
                           ON CONFLICT(dars_id,student_id) DO UPDATE SET baho=excluded.baho, izoh=excluded.izoh, qayta_id=excluded.qayta_id,
                           updated_at=excluded.updated_at, updated_by=excluded.updated_by""",
                        (q["dars_id"], q["student_id"], b.baho, "qayta o‘zlashtirildi", qid, t, u["id"]))
        con.commit()
        tg_student(con, q["student_id"], f"✅ <b>Qayta o‘zlashtirish baholandi</b>\n{d['subject']} – {q['mavzu']}\nBaho: <b>{b.baho}</b>"
                   + (f" ({d['sana']} kuniga qo‘yildi)" if b.baho >= PASS else " – qarz yopilmadi, yana so‘rov yuborishingiz mumkin")
                   + (f"\nIzoh: {b.izoh.strip()[:300]}" if b.izoh.strip() else ""))
        return {"ok": True, "holat": "baholandi"}

    # ---------------------------------------------------------- ma’lumotnoma (talaba)
    def mal_row(con, m, staff=False) -> dict:
        o = {k: m[k] for k in ("id", "no", "turi", "qayerga", "nusxa", "til", "usul", "izoh", "holat", "javob", "olish_joyi", "muddat",
                               "verify_code", "baho", "baho_izoh", "created_at", "updated_at", "berildi_at", "ishlovchi")}
        o["turi_nomi"] = MAL_TURLARI.get(m["turi"], m["turi"])
        o["holat_nomi"] = MAL_HOLAT.get(m["holat"], m["holat"])
        o["fayl"] = bool(m["fayl_nomi"])
        o["tarix"] = json.loads(m["tarix"] or "[]")
        o["kechikdi"] = bool(m["muddat"] and m["holat"] in ("yangi", "qabul", "tayyorlanmoqda") and m["muddat"] < today().isoformat())
        if staff:
            si = student_info(con, m["student_id"])
            o["talaba"] = {k: si.get(k) for k in ("fio", "guruh", "fakultet", "kurs", "yonalish")}
            o["telegram"] = bool(si.get("uid") and con.execute("SELECT name FROM sqlite_master WHERE name='tg_links'").fetchone()
                                 and con.execute("SELECT 1 FROM tg_links l JOIN users u ON u.id=l.user_id WHERE u.student_id=?", (m["student_id"],)).fetchone())
        return o

    def add_workdays(d: date, n: int) -> date:
        while n > 0:
            d += timedelta(days=1)
            if d.isoweekday() < 7:  # yakshanba dam olish (shanba – o‘quv kuni)
                n -= 1
        return d

    @app.get(P + "/malumotnoma", tags=["Akademik"])
    def ak_mal_my(u=Depends(role("talaba")), con=Depends(acon)):
        sid = my_sid(u)
        S = soz(con)
        return {"items": [mal_row(con, m) for m in con.execute("SELECT * FROM ak_mal WHERE student_id=? ORDER BY id DESC", (sid,)).fetchall()],
                "turlar": MAL_TURLARI, "sla_kun": S["sla_kun"], "joy": S["joy"],
                "telegram": bool(con.execute("SELECT name FROM sqlite_master WHERE name='tg_links'").fetchone()
                                 and con.execute("SELECT 1 FROM tg_links WHERE user_id=?", (u["id"],)).fetchone())}

    @app.post(P + "/malumotnoma", tags=["Akademik"])
    def ak_mal_new(b: MalIn, u=Depends(role("talaba")), con=Depends(acon)):
        sid = my_sid(u)
        if b.turi not in MAL_TURLARI:
            raise HTTPException(400, "Ma’lumotnoma turini tanlang")
        if not b.qayerga.strip() and b.turi != "transkript":
            raise HTTPException(400, "Ma’lumotnoma qayerga berilishini yozing")
        if b.turi == "boshqa" and not b.izoh.strip():
            raise HTTPException(400, "Qanday ma’lumotnoma kerakligini izohda yozing")
        open_n = con.execute("SELECT COUNT(*) FROM ak_mal WHERE student_id=? AND holat IN ('yangi','qabul','tayyorlanmoqda')", (sid,)).fetchone()[0]
        if open_n >= 5:
            raise HTTPException(400, "Sizda 5 ta tugallanmagan buyurtma bor. Avval ular tayyor bo‘lishini kuting.")
        info = student_info(con, sid)
        S = soz(con)
        t = now()
        mid = con.execute("""INSERT INTO ak_mal(student_id,user_id,faculty_id,turi,qayerga,nusxa,til,usul,izoh,holat,muddat,tarix,created_at,updated_at)
                             VALUES(?,?,?,?,?,?,?,?,?,'yangi',?,?,?,?)""",
                          (sid, u["id"], info.get("fid"), b.turi, b.qayerga.strip()[:200] or None, max(1, min(5, b.nusxa)),
                           b.til if b.til in ("uz", "ru", "en") else "uz", "elektron" if b.usul == "elektron" else "qogoz",
                           b.izoh.strip()[:1000] or None, add_workdays(today(), int(S["sla_kun"] or 3)).isoformat(),
                           tarix_add(None, "yangi", uname(u)), t, t)).lastrowid
        no = f"M-{today().year}-{mid:05d}"
        con.execute("UPDATE ak_mal SET no=? WHERE id=?", (no, mid))
        con.commit()
        m = con.execute("SELECT * FROM ak_mal WHERE id=?", (mid,)).fetchone()
        tg_user(con, u["id"], mal_msg(m, S) + f"\nTaxminiy tayyor bo‘lish sanasi: {'.'.join(reversed(m['muddat'].split('-')))}")
        # fakultet dekanlari va registratorlarga xabar
        for r in con.execute("SELECT user_id FROM kt_rol WHERE rol='registrator' OR (rol='dekan' AND faculty_id=?)", (info.get("fid"),)):
            tg_user(con, r["user_id"], f"🆕 Yangi ma’lumotnoma buyurtmasi {no}\n{info.get('fio')} ({info.get('guruh')})\n{MAL_TURLARI[b.turi]}")
        return {"id": mid, "no": no}

    @app.delete(P + "/malumotnoma/{mid}", tags=["Akademik"])
    def ak_mal_cancel(mid: int, u=Depends(role("talaba")), con=Depends(acon)):
        m = con.execute("SELECT * FROM ak_mal WHERE id=? AND student_id=?", (mid, u["student_id"])).fetchone()
        if not m:
            raise HTTPException(404, "Buyurtma topilmadi")
        if m["holat"] != "yangi":
            raise HTTPException(400, "Dekanat ishni boshlagan – bekor qilish uchun dekanatga yozing")
        con.execute("UPDATE ak_mal SET holat='bekor', tarix=?, updated_at=? WHERE id=?", (tarix_add(m["tarix"], "bekor", uname(u)), now(), mid))
        con.commit()
        return {"ok": True}

    @app.post(P + "/malumotnoma/{mid}/baho", tags=["Akademik"])
    def ak_mal_rate(mid: int, b: BahoIn, u=Depends(role("talaba")), con=Depends(acon)):
        m = con.execute("SELECT * FROM ak_mal WHERE id=? AND student_id=?", (mid, u["student_id"])).fetchone()
        if not m:
            raise HTTPException(404, "Buyurtma topilmadi")
        if m["holat"] not in ("tayyor", "berildi"):
            raise HTTPException(400, "Ma’lumotnoma hali tayyor emas")
        if not 1 <= b.baho <= 5:
            raise HTTPException(400, "Baho 1 dan 5 gacha")
        con.execute("UPDATE ak_mal SET baho=?, baho_izoh=?, updated_at=? WHERE id=?", (b.baho, b.izoh.strip()[:500] or None, now(), mid))
        con.commit()
        return {"ok": True}

    def mal_access(con, u, mid):
        m = con.execute("SELECT * FROM ak_mal WHERE id=?", (mid,)).fetchone()
        if not m:
            raise HTTPException(404, "Buyurtma topilmadi")
        if u["role"] == "talaba":
            if m["student_id"] != u["student_id"]:
                raise HTTPException(404, "Buyurtma topilmadi")
        elif u["role"] in ("rahbariyat", "admin"):
            check_fid(con, u, m["faculty_id"])
        else:
            raise HTTPException(403, "Ruxsat yo‘q")
        return m

    @app.get(P + "/malumotnoma/{mid}/fayl", tags=["Akademik"])
    def ak_mal_file(mid: int, u=Depends(current_user), con=Depends(acon)):
        m = mal_access(con, u, mid)
        if not m["fayl_nomi"]:
            raise HTTPException(404, "Fayl yuklanmagan")
        if u["role"] == "talaba" and m["holat"] not in ("tayyor", "berildi"):
            raise HTTPException(400, "Ma’lumotnoma hali tayyor emas")
        return Response(m["fayl"], media_type=m["fayl_mime"] or "application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="malumotnoma_{m["no"]}.pdf"'})

    def mal_doc(con, m) -> dict:
        si = student_info(con, m["student_id"])
        S = soz(con)
        y = today().year if today().month >= 9 else today().year - 1
        shakl = {"kunduzgi": "kunduzgi", "sirtqi": "sirtqi", "kechki": "kechki"}.get((si.get("shakl") or "").lower(), si.get("shakl") or "kunduzgi")
        vals = {"fio": si.get("fio") or "—", "muassasa": db.get_setting(con, "institution", "") or "", "fakultet": si.get("fakultet") or "—",
                "yonalish": si.get("yonalish") or "—", "kurs": si.get("kurs") or "—", "shakl": shakl, "guruh": si.get("guruh") or "—",
                "yil": f"{y}-{y + 1}", "qayerga": m["qayerga"] or "talab qilingan joyga", "no": m["no"], "sana": today().strftime("%d.%m.%Y")}
        try:
            matn = S["shablon"].format(**vals)
        except Exception:
            matn = DEFAULT_SOZ["shablon"].format(**vals)
        return {"no": m["no"], "turi": MAL_TURLARI.get(m["turi"], m["turi"]), "matn": matn, "sana": vals["sana"], "imzo": S.get("imzo") or "Dekan",
                "muassasa": vals["muassasa"], "fakultet": vals["fakultet"], "nusxa": m["nusxa"], "til": m["til"]}

    @app.get(P + "/malumotnoma/{mid}/hujjat", tags=["Akademik"])
    def ak_mal_doc(mid: int, request: Request, u=Depends(current_user), con=Depends(acon)):
        """Chop etish uchun ma’lumotnoma matni va QR (talabaga faqat tayyor bo‘lganda)."""
        m = mal_access(con, u, mid)
        if u["role"] == "talaba" and (m["holat"] not in ("tayyor", "berildi") or not m["verify_code"]):
            raise HTTPException(400, "Ma’lumotnoma hali tayyor emas")
        from . import hujjat
        doc = mal_doc(con, m)
        if not m["verify_code"]:
            if u["role"] == "talaba" or not reg_info(con, u)["ish"]:
                raise HTTPException(400, "Dekanat hali hujjatni rasmiylashtirmagan")
            rec = hujjat.issue(con, u, "malumotnoma", m["id"], f"Ma’lumotnoma {m['no']}",
                               [["Raqam", m["no"]], ["Turi", doc["turi"]], ["Talaba", student_info(con, m["student_id"]).get("fio")],
                                ["Qayerga", m["qayerga"] or "—"], ["Sana", doc["sana"]]])
            con.execute("UPDATE ak_mal SET verify_code=? WHERE id=?", (rec["code"], mid))
            con.commit()
        else:
            rec = hujjat.get(con, m["verify_code"])
        base = str(request.base_url).rstrip("/")
        doc["qr"] = hujjat.qr_info(rec, base) if rec else None
        return doc

    # ---------------------------------------------------------- registrator ofisi: ma’lumotnomalar
    @app.get(P + "/reg/malumotnomalar", tags=["Akademik"])
    def ak_reg_mal(holat: str = "", q: str = "", u=Depends(reg_view), con=Depends(acon)):
        lazy(con)
        s = scope_of(con, u)
        sql, args = "SELECT * FROM ak_mal WHERE 1=1", []
        if s is not None:
            sql += " AND faculty_id=?"
            args.append(s)
        if holat == "ochiq":
            sql += " AND holat IN ('yangi','qabul','tayyorlanmoqda')"
        elif holat:
            sql += " AND holat=?"
            args.append(holat)
        rows = [mal_row(con, m, True) for m in con.execute(sql + " ORDER BY CASE holat WHEN 'yangi' THEN 0 WHEN 'qabul' THEN 1 WHEN 'tayyorlanmoqda' THEN 2 WHEN 'tayyor' THEN 3 ELSE 4 END, muddat, id DESC LIMIT 2000", args)]
        if q.strip():
            ql = q.strip().lower()
            rows = [r for r in rows if ql in (r["talaba"]["fio"] or "").lower() or ql in (r["no"] or "").lower() or ql in (r["talaba"]["guruh"] or "").lower()]
        cnt = {}
        for r in con.execute("SELECT holat, COUNT(*) n FROM ak_mal" + (" WHERE faculty_id=?" if s is not None else "") + " GROUP BY holat", [s] if s is not None else []):
            cnt[r["holat"]] = r["n"]
        rt = con.execute("SELECT AVG(baho) a, COUNT(baho) n FROM ak_mal WHERE baho IS NOT NULL" + (" AND faculty_id=?" if s is not None else ""), [s] if s is not None else []).fetchone()
        late = sum(1 for r in rows if r["kechikdi"])
        return {"items": rows, "soni": cnt, "reyting": {"ortacha": round(rt["a"], 2) if rt["a"] else None, "n": rt["n"]}, "kechikkan": late,
                "turlar": MAL_TURLARI, "holatlar": MAL_HOLAT, "ish": reg_info(con, u)["ish"]}

    @app.post(P + "/reg/malumotnoma/{mid}/holat", tags=["Akademik"])
    def ak_reg_mal_status(mid: int, b: MalHolat, u=Depends(reg_ish), con=Depends(acon)):
        m = mal_access(con, u, mid)
        if b.holat not in ("qabul", "tayyorlanmoqda", "tayyor", "berildi", "rad"):
            raise HTTPException(400, "Holat noto‘g‘ri")
        if m["holat"] in ("bekor",):
            raise HTTPException(400, "Talaba buyurtmani bekor qilgan")
        if b.holat == "rad" and not b.javob.strip():
            raise HTTPException(400, "Rad etish sababini yozing")
        S = soz(con)
        t = now()
        con.execute("""UPDATE ak_mal SET holat=?, javob=COALESCE(?, javob), olish_joyi=COALESCE(?, olish_joyi), muddat=COALESCE(?, muddat),
                       ishlovchi=?, tarix=?, updated_at=?, berildi_at=CASE WHEN ?='berildi' THEN ? ELSE berildi_at END WHERE id=?""",
                    (b.holat, b.javob.strip()[:1000] or None, b.olish_joyi.strip()[:200] or (S["joy"] if b.holat == "tayyor" and not m["olish_joyi"] else None),
                     pdate(b.muddat) if b.muddat else None, uname(u), tarix_add(m["tarix"], b.holat, uname(u), b.javob), t, b.holat, t, mid))
        con.commit()
        m = con.execute("SELECT * FROM ak_mal WHERE id=?", (mid,)).fetchone()
        sent = tg_user(con, m["user_id"], mal_msg(m, S) + ("\n\nXizmatni platformada 1–5 baholang 🙏" if b.holat == "berildi" else ""))
        return {"ok": True, "telegram": sent}

    @app.post(P + "/reg/malumotnoma/{mid}/fayl", tags=["Akademik"])
    async def ak_reg_mal_file(mid: int, file: UploadFile = File(...), u=Depends(reg_ish), con=Depends(acon)):
        mal_access(con, u, mid)
        data = await file.read(FILE_MAX + 1)
        if len(data) > FILE_MAX:
            raise HTTPException(400, "Fayl 6 MB dan oshmasin")
        if not data.startswith(b"%PDF"):
            raise HTTPException(400, "Faqat PDF fayl yuklang (imzolangan skaner nusxa)")
        con.execute("UPDATE ak_mal SET fayl=?, fayl_nomi=?, fayl_mime='application/pdf', updated_at=? WHERE id=?",
                    (data, (file.filename or "malumotnoma.pdf")[:120], now(), mid))
        con.commit()
        return {"ok": True}

    @app.get(P + "/reg/malumotnoma/eksport", tags=["Akademik"])
    def ak_reg_mal_xlsx(u=Depends(reg_view), con=Depends(acon)):
        d = ak_reg_mal(u=u, con=con)
        rows = [[r["no"], r["created_at"][:10], r["talaba"]["fio"], r["talaba"]["guruh"], r["talaba"]["fakultet"], r["turi_nomi"], r["qayerga"],
                 r["nusxa"], r["holat_nomi"], r["muddat"], (r["berildi_at"] or "")[:10], r["baho"], r["ishlovchi"]] for r in d["items"]]
        data = xlsx("Ma’lumotnomalar", ["№", "Sana", "Talaba", "Guruh", "Fakultet", "Turi", "Qayerga", "Nusxa", "Holat", "Muddat", "Berildi", "Baho", "Ishlovchi"],
                    rows, [14, 11, 32, 12, 22, 34, 26, 7, 16, 11, 11, 6, 22])
        return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="malumotnomalar.xlsx"'})

    # ---------------------------------------------------------- registrator ofisi: akademik qarzdorlar
    def qarz_rows(con, u, holat="", fid=None, gid=None, q=""):
        s = scope_of(con, u)
        sql = """SELECT z.*, g.name guruh, g.id gid, f.name fakultet,
                        COALESCE(ro.full_name, (SELECT full_name FROM users WHERE student_id=z.student_id ORDER BY id LIMIT 1)) fio, ro.course kurs
                 FROM ak_qarz z JOIN students s ON s.id=z.student_id LEFT JOIN groups_ g ON g.id=s.group_id
                 LEFT JOIN faculties f ON f.id=COALESCE(g.faculty_id, z.faculty_id) LEFT JOIN roster ro ON ro.student_id=z.student_id WHERE 1=1"""
        args = []
        if s is not None:
            sql += " AND COALESCE(g.faculty_id, z.faculty_id)=?"
            args.append(s)
        if fid:
            sql += " AND COALESCE(g.faculty_id, z.faculty_id)=?"
            args.append(fid)
        if gid:
            sql += " AND g.id=?"
            args.append(gid)
        t = today().isoformat()
        if holat == "muddati_otgan":
            sql += " AND z.holat='ochiq' AND z.muddat<?"
            args.append(t)
        elif holat == "yaqin":
            sql += " AND z.holat='ochiq' AND z.muddat>=? AND z.muddat<=?"
            args += [t, (today() + timedelta(days=7)).isoformat()]
        elif holat:
            sql += " AND z.holat=?"
            args.append(holat)
        out = []
        for r in con.execute(sql + " ORDER BY z.holat='ochiq' DESC, COALESCE(z.muddat,'9999'), fio LIMIT 5000", args):
            o = dict(r)
            o["turi_nomi"] = QARZ_TURI.get(r["turi"], r["turi"])
            o["holat_nomi"] = QARZ_HOLAT.get(r["holat"], r["holat"])
            o["qoldi"] = (date.fromisoformat(r["muddat"]) - today()).days if r["muddat"] and r["holat"] == "ochiq" else None
            o.pop("esl", None)
            out.append(o)
        if q.strip():
            ql = q.strip().lower()
            out = [o for o in out if ql in (o["fio"] or "").lower() or ql in (o["fan"] or "").lower() or ql in (o["guruh"] or "").lower()]
        return out

    @app.get(P + "/reg/qarzlar", tags=["Akademik"])
    def ak_reg_qarz(holat: str = "", fakultet: int | None = None, guruh: int | None = None, q: str = "", u=Depends(reg_view), con=Depends(acon)):
        lazy(con)
        rows = qarz_rows(con, u, holat, fakultet, guruh, q)
        allr = qarz_rows(con, u) if (holat or fakultet or guruh or q) else rows
        op = [r for r in allr if r["holat"] == "ochiq"]
        s = scope_of(con, u)
        facs = [dict(r) for r in con.execute("SELECT id, name FROM faculties" + (" WHERE id=?" if s is not None else "") + " ORDER BY name", [s] if s is not None else [])]
        grps = [dict(r) for r in con.execute("SELECT id, name, faculty_id FROM groups_" + (" WHERE faculty_id=?" if s is not None else "") + " ORDER BY name", [s] if s is not None else [])]
        by_f = {}
        for r in op:
            by_f[r["fakultet"] or "—"] = by_f.get(r["fakultet"] or "—", 0) + 1
        by_fan = {}
        for r in op:
            by_fan[r["fan"]] = by_fan.get(r["fan"], 0) + 1
        return {"items": rows, "kpi": {"ochiq": len(op), "talaba": len({r["student_id"] for r in op}),
                                       "muddati_otgan": sum(1 for r in op if r["qoldi"] is not None and r["qoldi"] < 0),
                                       "yaqin": sum(1 for r in op if r["qoldi"] is not None and 0 <= r["qoldi"] <= 7),
                                       "yopildi": sum(1 for r in allr if r["holat"] in ("topshirdi", "yopildi"))},
                "fakultet_kesimi": sorted(by_f.items(), key=lambda x: -x[1]), "fan_kesimi": sorted(by_fan.items(), key=lambda x: -x[1])[:10],
                "fakultetlar": facs, "guruhlar": grps, "turlar": QARZ_TURI, "holatlar": QARZ_HOLAT, "ish": reg_info(con, u)["ish"]}

    @app.get(P + "/reg/talabalar", tags=["Akademik"])
    def ak_reg_students(q: str = "", u=Depends(reg_view), con=Depends(acon)):
        """Qarz qo‘shishda talaba qidirish (F.I.O yoki guruh)."""
        if len(q.strip()) < 2:
            return {"items": []}
        s = scope_of(con, u)
        ql = f"%{q.strip().lower()}%"
        rows = con.execute("""SELECT s.id, COALESCE(ro.full_name, us.full_name) fio, g.name guruh, g.faculty_id fid FROM students s
                              LEFT JOIN roster ro ON ro.student_id=s.id LEFT JOIN users us ON us.student_id=s.id LEFT JOIN groups_ g ON g.id=s.group_id
                              WHERE (lower(COALESCE(ro.full_name, us.full_name,'')) LIKE ? OR lower(COALESCE(g.name,'')) LIKE ?)""" +
                           (" AND g.faculty_id=?" if s is not None else "") + " GROUP BY s.id ORDER BY fio LIMIT 30",
                           [ql, ql] + ([s] if s is not None else [])).fetchall()
        return {"items": [dict(r) for r in rows if r["fio"]]}

    @app.post(P + "/reg/qarz", tags=["Akademik"])
    def ak_reg_qarz_new(b: QarzIn, u=Depends(reg_ish), con=Depends(acon)):
        if not b.student_id or not (b.fan or "").strip():
            raise HTTPException(400, "Talaba va fan tanlanishi shart")
        info = student_info(con, b.student_id)
        if not info:
            raise HTTPException(404, "Talaba topilmadi")
        check_fid(con, u, info.get("fid"))
        t = now()
        qid = con.execute("""INSERT INTO ak_qarz(student_id,faculty_id,fan,semestr,kredit,turi,sabab,muddat,imtihon_sana,joy,izoh,manba,created_by,created_at,updated_at)
                             VALUES(?,?,?,?,?,?,?,?,?,?,?,'qolda',?,?,?)""",
                          (b.student_id, info.get("fid"), b.fan.strip()[:200], (b.semestr or "")[:10] or None, b.kredit,
                           b.turi if b.turi in QARZ_TURI else "yakuniy", (b.sabab or "")[:300] or None, pdate(b.muddat), pdate(b.imtihon_sana),
                           (b.joy or "")[:120] or None, (b.izoh or "")[:500] or None, u["id"], t, t)).lastrowid
        con.commit()
        z = con.execute("SELECT * FROM ak_qarz WHERE id=?", (qid,)).fetchone()
        if z["muddat"]:
            tg_student(con, b.student_id, qarz_msg(z, (date.fromisoformat(z["muddat"]) - today()).days).replace("⏰", "📌", 1))
        return {"id": qid}

    @app.patch(P + "/reg/qarz/{qid}", tags=["Akademik"])
    def ak_reg_qarz_edit(qid: int, b: QarzIn, u=Depends(reg_ish), con=Depends(acon)):
        z = con.execute("SELECT * FROM ak_qarz WHERE id=?", (qid,)).fetchone()
        if not z:
            raise HTTPException(404, "Qarz topilmadi")
        check_fid(con, u, student_info(con, z["student_id"]).get("fid") or z["faculty_id"])
        sets = {}
        for k in ("fan", "semestr", "sabab", "joy", "baho", "izoh"):
            v = getattr(b, k)
            if v is not None:
                sets[k] = v.strip()[:300] or None
        if b.kredit is not None:
            sets["kredit"] = b.kredit
        if b.turi in QARZ_TURI:
            sets["turi"] = b.turi
        if b.holat is not None:
            if b.holat not in QARZ_HOLAT:
                raise HTTPException(400, "Holat noto‘g‘ri")
            sets["holat"] = b.holat
        for k in ("muddat", "imtihon_sana"):
            v = getattr(b, k)
            if v is not None:
                sets[k] = pdate(v)
                if k == "muddat" and sets[k] != z["muddat"]:
                    sets["esl"] = "[]"  # yangi muddat – eslatmalar qaytadan
        if not sets:
            return {"ok": True}
        sets["updated_at"] = now()
        con.execute(f"UPDATE ak_qarz SET {', '.join(k + '=?' for k in sets)} WHERE id=?", (*sets.values(), qid))
        con.commit()
        if b.holat and b.holat != z["holat"]:
            tg_student(con, z["student_id"], f"📘 Akademik qarz: <b>{z['fan']}</b>\nHolati: <b>{QARZ_HOLAT[b.holat]}</b>" + (f", baho: {b.baho}" if b.baho else ""))
        elif "muddat" in sets and sets["muddat"]:
            tg_student(con, z["student_id"], f"📌 <b>{z['fan']}</b> bo‘yicha qayta topshirish muddati o‘zgardi: {'.'.join(reversed(sets['muddat'].split('-')))}")
        return {"ok": True}

    @app.delete(P + "/reg/qarz/{qid}", tags=["Akademik"])
    def ak_reg_qarz_del(qid: int, u=Depends(reg_ish), con=Depends(acon)):
        z = con.execute("SELECT * FROM ak_qarz WHERE id=?", (qid,)).fetchone()
        if not z:
            raise HTTPException(404, "Qarz topilmadi")
        check_fid(con, u, student_info(con, z["student_id"]).get("fid") or z["faculty_id"])
        con.execute("DELETE FROM ak_qarz WHERE id=?", (qid,))
        con.commit()
        return {"ok": True}

    @app.post(P + "/reg/qarz/yuklash", tags=["Akademik"])
    async def ak_reg_qarz_import(file: UploadFile = File(...), u=Depends(reg_ish), con=Depends(acon)):
        data = await file.read(10 * 1024 * 1024 + 1)
        if len(data) > 10 * 1024 * 1024:
            raise HTTPException(400, "Fayl 10 MB dan oshmasin")
        try:
            return import_qarz(con, file.filename or "fayl.xlsx", data, u, scope_of(con, u))
        except ValueError as e:
            raise HTTPException(400, str(e))

    @app.get(P + "/reg/qarz/shablon", tags=["Akademik"])
    def ak_reg_qarz_tpl(u=Depends(reg_view)):
        data = xlsx("Qarzdorlar", ["Talaba ID", "F.I.O", "Guruh", "Fan", "Semestr", "Kredit", "Nazorat turi", "Qayta topshirish muddati", "Imtihon sanasi", "Xona", "Sabab"],
                    [["508231100000", "Familiya Ism Otasining ismi", "IQ-24", "Matematika", "3", "6", "Yakuniy nazorat", "25.01.2027", "20.01.2027", "214", "Yakuniy nazoratda 2 baho"]],
                    [16, 30, 10, 26, 9, 8, 18, 22, 16, 8, 30])
        return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="qarzdorlar_shablon.xlsx"'})

    @app.post(P + "/reg/qarz/testdan", tags=["Akademik"])
    def ak_reg_qarz_from_tests(u=Depends(reg_ish), con=Depends(acon)):
        """Yakuniy imtihon (fan testi) dan o‘ta olmaganlarni qarzdorlar ro‘yxatiga qo‘shadi (keyin o‘tgan bo‘lsa qo‘shilmaydi)."""
        s = scope_of(con, u)
        S = soz(con)
        added = 0
        t = now()
        banks = con.execute("SELECT * FROM test_banks WHERE deleted_at IS NULL AND COALESCE(mode,'exam')='exam'").fetchall()
        for bk in banks:
            best = {}
            for a in con.execute("""SELECT a.user_id, a.correct, a.total, us.student_id FROM test_attempts a JOIN users us ON us.id=a.user_id
                                    WHERE a.bank_id=? AND a.finished_at IS NOT NULL AND COALESCE(a.annulled,0)=0 AND us.student_id IS NOT NULL""", (bk["id"],)):
                p = 100 * (a["correct"] or 0) / (a["total"] or 1)
                best[a["student_id"]] = max(best.get(a["student_id"], 0), p)
            fan = (bk["subject"] or bk["title"])[:200]
            for sid, p in best.items():
                if p >= (bk["pass_pct"] or 56):
                    continue
                info = student_info(con, sid)
                if s is not None and info.get("fid") != s:
                    continue
                ref = f"test:{bk['id']}"
                if con.execute("SELECT 1 FROM ak_qarz WHERE student_id=? AND ref=?", (sid, ref)).fetchone():
                    continue
                con.execute("""INSERT INTO ak_qarz(student_id,faculty_id,fan,turi,sabab,muddat,manba,ref,created_by,created_at,updated_at)
                               VALUES(?,?,?,'yakuniy',?,?,'test',?,?,?,?)""",
                            (sid, info.get("fid"), fan, f"Imtihon natijasi {round(p)}% (o‘tish chegarasi {bk['pass_pct'] or 56}%)",
                             (today() + timedelta(days=int(S.get("qayta_kun", 14) or 14))).isoformat(), ref, u["id"], t, t))
                added += 1
        con.commit()
        return {"qoshildi": added}

    @app.get(P + "/reg/qarz/eksport", tags=["Akademik"])
    def ak_reg_qarz_xlsx(holat: str = "", fakultet: int | None = None, guruh: int | None = None, u=Depends(reg_view), con=Depends(acon)):
        rows = qarz_rows(con, u, holat, fakultet, guruh)
        data = xlsx("Akademik qarzdorlar", ["F.I.O", "Fakultet", "Guruh", "Kurs", "Fan", "Semestr", "Kredit", "Nazorat turi", "Sabab", "Qayta topshirish muddati",
                                            "Imtihon sanasi", "Xona", "Holat", "Qoldi (kun)", "Baho"],
                    [[r["fio"], r["fakultet"], r["guruh"], r["kurs"], r["fan"], r["semestr"], r["kredit"], r["turi_nomi"], r["sabab"],
                      r["muddat"], r["imtihon_sana"], r["joy"], r["holat_nomi"], r["qoldi"], r["baho"]] for r in rows],
                    [30, 22, 10, 6, 26, 9, 7, 18, 28, 14, 14, 8, 12, 10, 7])
        return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="akademik_qarzdorlar.xlsx"'})

    @app.post(P + "/reg/eslatma", tags=["Akademik"])
    def ak_reg_remind(u=Depends(reg_ish), con=Depends(acon)):
        return {"yuborildi": eslatmalar(con, force=True)}

    @app.get(P + "/reg/joriy", tags=["Akademik"])
    def ak_reg_current(u=Depends(reg_view), con=Depends(acon)):
        """Jurnal bo‘yicha joriy qarzlar (baho olinmagan amaliy/seminar/laboratoriya/mustaqil ta’lim): guruh va talaba kesimida."""
        s = scope_of(con, u)
        t = today()
        gs = con.execute("SELECT g.id, g.name, f.name fak FROM groups_ g LEFT JOIN faculties f ON f.id=g.faculty_id" +
                         (" WHERE g.faculty_id=?" if s is not None else "") + " ORDER BY g.name", [s] if s is not None else []).fetchall()
        out = []
        for g in gs:
            ds = con.execute("SELECT * FROM ak_dars WHERE group_id=? AND kind IN ('amaliy','seminar','laboratoriya','mustaqil')", (g["id"],)).fetchall()
            if not ds:
                continue
            st = group_students(con, g["id"])
            ids = [d["id"] for d in ds]
            bs = {}
            for b in con.execute("SELECT * FROM ak_baho WHERE dars_id IN (%s)" % ",".join("?" * len(ids)), ids):
                bs[(b["dars_id"], b["student_id"])] = b
            for s_ in st:
                cnt = {k: 0 for k in DEBT_KINDS}
                fans = set()
                for d in ds:
                    if dars_debt(d, bs.get((d["id"], s_["id"])), t):
                        cnt[d["kind"]] += 1
                        fans.add(d["subject"])
                n = sum(cnt.values())
                if n:
                    act = con.execute("SELECT COUNT(*) FROM ak_qayta WHERE student_id=? AND holat IN ('yangi','topshiriq','topshirildi','qaytarildi')", (s_["id"],)).fetchone()[0]
                    out.append({"student_id": s_["id"], "fio": s_["fio"], "guruh": g["name"], "fakultet": g["fak"], "jami": n, **cnt,
                                "fanlar": sorted(fans), "jarayonda": act})
        out.sort(key=lambda x: -x["jami"])
        return {"items": out}

    # ---------------------------------------------------------- sozlamalar va rollar
    @app.get(P + "/reg/sozlamalar", tags=["Akademik"])
    def ak_reg_soz(u=Depends(reg_view), con=Depends(acon)):
        return soz(con)

    @app.put(P + "/reg/sozlamalar", tags=["Akademik"])
    def ak_reg_soz_put(b: SozIn, u=Depends(role("rahbariyat", "admin")), con=Depends(acon)):
        if not reg_info(con, u)["rollar"]:
            raise HTTPException(403, "Sozlamalarni registrator ofisi rahbari o‘zgartiradi")
        s = soz(con)
        for k, v in b.model_dump().items():
            if v is not None:
                s[k] = v
        s["sla_kun"] = max(1, min(30, int(s["sla_kun"])))
        s["eslatma_kunlar"] = sorted({max(0, min(60, int(x))) for x in s["eslatma_kunlar"]}, reverse=True)[:6]
        s["shablon"] = str(s["shablon"])[:3000]
        db.set_setting(con, "ak_soz", json.dumps(s, ensure_ascii=False))
        return s

    @app.get(P + "/reg/rollar", tags=["Akademik"])
    def ak_roles(u=Depends(reg_view), con=Depends(acon)):
        rows = con.execute("""SELECT r.user_id, r.rol, r.faculty_id, u.full_name, u.login, f.name fakultet FROM kt_rol r JOIN users u ON u.id=r.user_id
                              LEFT JOIN faculties f ON f.id=r.faculty_id WHERE r.rol IN ('registrator','dekan') ORDER BY r.rol DESC, u.full_name""").fetchall()
        users = con.execute("SELECT id, full_name, login FROM users WHERE role='rahbariyat' AND active=1 AND sandbox_of IS NULL ORDER BY full_name").fetchall()
        return {"rollar": [dict(r) for r in rows], "rahbariyat": [dict(r) for r in users],
                "fakultetlar": [dict(r) for r in con.execute("SELECT id, name FROM faculties ORDER BY name")],
                "boshqarish": reg_info(con, u)["rollar"]}

    @app.post(P + "/reg/rollar", tags=["Akademik"])
    def ak_roles_add(b: RolIn, u=Depends(role("rahbariyat", "admin")), con=Depends(acon)):
        if not reg_info(con, u)["rollar"]:
            raise HTTPException(403, "Rollarni super admin yoki registrator ofisi rahbari belgilaydi")
        if b.rol not in ("registrator", "dekan"):
            raise HTTPException(400, "Rol noto‘g‘ri")
        tu = con.execute("SELECT role FROM users WHERE id=?", (b.user_id,)).fetchone()
        if not tu or tu["role"] != "rahbariyat":
            raise HTTPException(400, "Faqat rahbariyat rolidagi xodimga beriladi")
        if b.rol == "dekan" and not b.faculty_id:
            raise HTTPException(400, "Dekan uchun fakultetni tanlang")
        con.execute("INSERT OR REPLACE INTO kt_rol(user_id, rol, faculty_id, added_by, at) VALUES(?,?,?,?,?)",
                    (b.user_id, b.rol, b.faculty_id if b.rol == "dekan" else None, u["id"], now()))
        con.commit()
        return {"ok": True}

    @app.delete(P + "/reg/rollar/{uid}/{rol}", tags=["Akademik"])
    def ak_roles_del(uid: int, rol: str, u=Depends(role("rahbariyat", "admin")), con=Depends(acon)):
        if not reg_info(con, u)["rollar"]:
            raise HTTPException(403, "Rollarni super admin yoki registrator ofisi rahbari belgilaydi")
        if rol not in ("registrator", "dekan"):
            raise HTTPException(400, "Rol noto‘g‘ri")
        con.execute("DELETE FROM kt_rol WHERE user_id=? AND rol=?", (uid, rol))
        con.commit()
        return {"ok": True}

"""Kontrakt (to‘lov-shartnoma) moduli.

- Narxlar jadvali (yo‘nalish × ta’lim shakli) – 2026-2027 o‘quv yili narxlari bilan to‘ldiriladi, rahbariyat o‘zgartira oladi.
- Buxgalteriya (rahbariyat roli) har 2 kunda Excel/CSV yuklaydi: shartnoma summasi, to‘langan summa yoki alohida to‘lovlar.
- Hisob: chegirma (25% / 20% / 10% / 0%), imtiyoz, to‘lov grafigi, qarzdorlik, penya (sozlanadigan qoidalar).
- Talaba faqat o‘z kontraktini ko‘radi. Administrator to‘lov ma’lumotlarini ko‘rmaydi (12-07 qoidasi).
- O‘qituvchi faqat o‘z guruhlaridagi qarzdorlar sonini ko‘radi (summalarsiz).
"""
from __future__ import annotations

import hashlib
import io
import zipfile
from datetime import timezone
import json
import re
from datetime import date, datetime, timedelta

from fastapi import Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

from . import db, importer, security as SEC

YIL = "2026-2027"
SHAKLLAR = ("kunduzgi", "kechki", "sirtqi", "part-time")

# 2026-2027 o‘quv yili uchun kontrakt narxlari (chegirmasiz), PROFI UNIVERSITY buklet jadvali.
# Qiymatlar: kunduzgi, kechki, sirtqi, part-time (None = mavjud emas).
NARX_2026 = [
    ("Davolash ishi", 36_000_000, None, None, None),
    ("Stomatologiya", 36_000_000, None, None, None),
    ("Rus tili va adabiyoti", 25_410_000, 15_000_000, None, None),
    ("Ingliz tili va adabiyoti", 25_410_000, 15_000_000, None, None),
    ("Pedagogika", 22_990_000, 15_000_000, 15_730_000, None),
    ("Psixologiya", 22_990_000, 15_000_000, 15_730_000, None),
    ("Maktabgacha ta’lim", 22_990_000, 15_000_000, 15_730_000, None),
    ("Boshlang‘ich ta’lim", 22_990_000, 15_000_000, 15_730_000, None),
    ("Iqtisodiyot", 26_510_000, 15_000_000, 16_610_000, 15_000_000),
    ("Buxgalteriya hisobi", 26_510_000, 15_000_000, 16_610_000, 15_000_000),
    ("Bank ishi", 26_510_000, 15_000_000, 16_610_000, 15_000_000),
    ("Turizm va mehmondo‘stlik", 26_510_000, 15_000_000, 16_610_000, 15_000_000),
    ("Axborot tizimlari va texnologiyalari", 28_490_000, 15_000_000, 17_710_000, 15_000_000),
    ("O‘zbek tili va adabiyoti", 25_410_000, 15_000_000, None, None),
    ("Marketing", 25_410_000, 15_000_000, 15_730_000, 15_000_000),
]

# Standart qoidalar. Penya va 4 ga bo‘lib to‘lash muddatlari shartnoma namunasi kelgach aniqlanadi (namuna_tasdiq=False).
DEFAULT_RULES = {
    "yil": YIL,
    "chegirmalar": [
        {"kod": "toliq25", "nomi": "100% to‘lov 15-iyungacha", "foiz": 25, "muddat": "2026-06-15", "reja": "toliq"},
        {"kod": "toliq20", "nomi": "100% to‘lov 31-avgustgacha", "foiz": 20, "muddat": "2026-08-31", "reja": "toliq"},
        {"kod": "ikki10", "nomi": "Ikkiga bo‘lib to‘lash", "foiz": 10, "muddat": "2026-08-31", "reja": "2"},
    ],
    "chegirma_shakllar": ["kunduzgi", "sirtqi"],   # buklet jadvalida chegirmali narx faqat shu shakllar uchun berilgan
    "rejalar": {
        "toliq": [{"muddat": "2026-08-31", "ulush": 100}],
        "2": [{"muddat": "2026-08-31", "ulush": 50}, {"muddat": "2027-01-31", "ulush": 50}],
        "4": [{"muddat": "2026-09-15", "ulush": 25}, {"muddat": "2026-12-15", "ulush": 25},
              {"muddat": "2027-02-15", "ulush": 25}, {"muddat": "2027-04-15", "ulush": 25}],
    },
    "penya": {"yoqilgan": True, "kunlik_foiz": 0.1, "max_foiz": 10.0, "imtiyozli_kun": 0, "baza": "qoldiq"},
    "namuna_tasdiq": False,
    "shartlar": "",
    "eslatma_kunlar": [7, 3, 1],
    "tg_eslatma": True,
    # Boshqa chegirmalar/imtiyozlar (buxgalteriya to‘ldiradi): {"nomi", "foiz" yoki "summa"}
    "imtiyozlar": [],
    # Qarzdorlik darajalari: kechikkan kunlar soniga qarab (kun – shu darajaning boshlanishi)
    "qarz_darajalari": [{"nomi": "Yengil", "kun": 1}, {"nomi": "O‘rta", "kun": 31}, {"nomi": "Jiddiy", "kun": 61}, {"nomi": "Kritik", "kun": 91}],
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS kt_narx(
  yil TEXT NOT NULL, yonalish TEXT NOT NULL, shakl TEXT NOT NULL, summa INTEGER NOT NULL,
  PRIMARY KEY(yil, yonalish, shakl));
CREATE TABLE IF NOT EXISTS kt_shartnoma(
  id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE, yil TEXT NOT NULL,
  fio TEXT, shartnoma_no TEXT, sana TEXT, yonalish TEXT, shakl TEXT, kurs INTEGER, guruh TEXT,
  summa INTEGER, reja TEXT, chegirma_foiz REAL, imtiyoz INTEGER NOT NULL DEFAULT 0, izoh TEXT,
  upload_id INTEGER, updated_at TEXT NOT NULL, UNIQUE(student_id, yil));
CREATE TABLE IF NOT EXISTS kt_tolov(
  id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE, yil TEXT NOT NULL,
  sana TEXT NOT NULL, summa INTEGER NOT NULL, hujjat TEXT NOT NULL DEFAULT '', manba TEXT NOT NULL,
  upload_id INTEGER, by_user INTEGER, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS kt_tolov_s ON kt_tolov(student_id, yil);
CREATE TABLE IF NOT EXISTS kt_chek(
  id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE, user_id INTEGER, yil TEXT NOT NULL,
  summa INTEGER, sana TEXT, izoh TEXT, fname TEXT, mime TEXT NOT NULL, data BLOB NOT NULL, size INTEGER,
  holat TEXT NOT NULL DEFAULT 'yangi', javob TEXT, tolov_id INTEGER, ai TEXT, created_at TEXT NOT NULL,
  reviewed_by INTEGER, reviewed_at TEXT, yuklandi INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS kt_chek_h ON kt_chek(holat, created_at);
CREATE TABLE IF NOT EXISTS kt_rol(
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, rol TEXT NOT NULL, faculty_id INTEGER,
  added_by INTEGER, at TEXT NOT NULL, PRIMARY KEY(user_id, rol));
CREATE TABLE IF NOT EXISTS kt_qaytarish(
  id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE, yil TEXT NOT NULL,
  summa INTEGER NOT NULL, izoh TEXT, holat TEXT NOT NULL DEFAULT 'yangi', javob TEXT, tolov_id INTEGER,
  created_at TEXT NOT NULL, by_user INTEGER, reviewed_by INTEGER, reviewed_at TEXT);
CREATE TABLE IF NOT EXISTS kt_haftalik(
  user_id INTEGER NOT NULL, hafta TEXT NOT NULL, tur TEXT NOT NULL, soni INTEGER, summa INTEGER, data TEXT, at TEXT NOT NULL,
  PRIMARY KEY(user_id, hafta, tur));
CREATE TABLE IF NOT EXISTS kt_imtihon_xat(
  bank_id INTEGER NOT NULL, group_id INTEGER NOT NULL, soni INTEGER, guruhga INTEGER, at TEXT NOT NULL, PRIMARY KEY(bank_id, group_id));
CREATE TABLE IF NOT EXISTS kt_hisobot(
  id INTEGER PRIMARY KEY, tur TEXT NOT NULL, davr TEXT NOT NULL, matn TEXT, data TEXT, yuborildi INTEGER, at TEXT NOT NULL, UNIQUE(tur, davr));
CREATE TABLE IF NOT EXISTS kt_esl(
  student_id INTEGER NOT NULL, kalit TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY(student_id, kalit));
CREATE TABLE IF NOT EXISTS kt_yuklash(
  id INTEGER PRIMARY KEY, by_user INTEGER, at TEXT NOT NULL, fname TEXT, turi TEXT, qator INTEGER, topildi INTEGER,
  yangi INTEGER, yangilandi INTEGER, tolovlar INTEGER, topilmadi TEXT);
"""

COLS = {
    "id": ("talabaid", "hemisid", "talabaraqami", "studentid", "id", "idraqam"),
    "fio": ("fish", "toliqismi", "fio", "talaba", "talabafish", "ism", "fullname"),
    "yonalish": ("yonalish", "mutaxassislik", "talimyonalishi", "direction"),
    "shakl": ("talimshakli", "shakl", "form"),
    "kurs": ("kurs", "course"),
    "guruh": ("guruh", "group"),
    "shartnoma_no": ("shartnomaraqami", "shartnomano", "shartnoma", "kontraktraqami"),
    "shartnoma_sana": ("shartnomasanasi",),
    "summa": ("shartnomasummasi", "kontraktsummasi", "kontrakt", "yillikkontrakt", "kontraktnarxi"),
    "chegirma": ("chegirma", "chegirmafoiz", "chegirma%", "chegirmafoizi"),
    "reja": ("tolovturi", "tolovrejasi", "reja", "tolovshakli"),
    "imtiyoz": ("imtiyoz", "imtiyozsumma", "grant", "qoshimchachegirma"),
    "tolangan": ("tolangan", "tolangansumma", "jamitolangan", "tolangansummasi"),
    "sana": ("tolovsanasi", "sana", "date", "oxirgitolovsanasi"),
    "tolov": ("tolovsummasi", "summa", "tolov", "amount"),
    "imtiyoz_turi": ("imtiyozturi", "chegirmaturi", "imtiyoznomi"),
    "kafedra": ("kafedra", "department"),
    "toifa": ("tolovasosi", "tolovasosigrantkontrakt", "oqishasosi", "asos", "grant", "byudjet", "toifa"),
    "stipendiya": ("stipendiya", "stipendiyaturi", "stipendiyat"),
    "fakultet": ("fakultet", "faculty"),
    "hujjat": ("hujjatraqami", "tolovhujjati", "hujjat", "kvitansiya", "chekraqami"),
}


# ------------------------------------------------------------------ yordamchilar
def _n(h) -> str:
    s = str(h or "").lower()
    for ch in "‘’'ʻʼ`":
        s = s.replace(ch, "")
    return re.sub(r"[^a-z0-9а-я%]", "", s)


def _map(headers):
    nh = [_n(h) for h in headers]
    out = {}
    for f, keys in COLS.items():
        for k in keys:
            if k in nh and nh.index(k) not in out.values():
                out[f] = nh.index(k)
                break
    return out


def num(v) -> int | None:
    if v is None:
        return None
    s = str(v).strip().replace(" ", "").replace(" ", "").replace("so‘m", "").replace("som", "").replace("сум", "")
    if not s or s in ("-", "—"):
        return None
    if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", s):
        s = s.replace(",", "")
    s = s.replace(",", ".")
    try:
        return int(round(float(s)))
    except ValueError:
        return None


def pdate(v) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        y, mo, d = map(int, m.groups())
    else:
        m = re.match(r"(\d{1,2})[./-](\d{1,2})[./-](\d{2,4})", s)
        if m:
            d, mo, y = map(int, m.groups())
            y += 2000 if y < 100 else 0
        elif re.fullmatch(r"\d{5}(\.\d+)?", s):  # Excel seriya raqami
            return (date(1899, 12, 30) + timedelta(days=int(float(s)))).isoformat()
        else:
            return None
    try:
        return date(y, mo, d).isoformat()
    except ValueError:
        return None


def norm_shakl(s: str | None) -> str | None:
    x = _n(s)
    if not x:
        return None
    if x.startswith(("kun", "очн", "day")):
        return "kunduzgi"
    if x.startswith(("kech", "веч", "even")):
        return "kechki"
    if x.startswith(("sirt", "заоч", "extra", "masof")):
        return "sirtqi"
    if "part" in x:
        return "part-time"
    return str(s).strip().lower()[:30]


def norm_toifa(s) -> str | None:
    x = _n(s)
    if not x:
        return None
    if "grant" in x or "byudjet" in x or "davlat" in x or x in ("ha", "1", "yes"):
        return "grant"
    return "kontrakt"


def norm_stip(s) -> str | None:
    x = str(s or "").strip()
    if not x or _n(x) in ("yoq", "0", "no", "-", "yo"):
        return None
    return "Stipendiya" if _n(x) in ("ha", "1", "yes", "bor") else x[:80]


def norm_reja(s) -> str | None:
    x = _n(s)
    if not x:
        return None
    if x in ("1", "100", "100%", "toliq", "birvarakay", "yillik") or x.startswith("toliq") or x.startswith("100"):
        return "toliq"
    if x.startswith("2") or "ikki" in x:
        return "2"
    if x.startswith("4") or "tort" in x:
        return "4"
    return None


def _d(s: str) -> date:
    return date.fromisoformat(s[:10])


def rules(con) -> dict:
    raw = db.get_setting(con, "kt_qoidalar", "")
    r = json.loads(json.dumps(DEFAULT_RULES))
    if raw:
        try:
            saved = json.loads(raw)
            for k, v in saved.items():
                if k == "penya" and isinstance(v, dict):
                    r["penya"].update(v)
                else:
                    r[k] = v
        except ValueError:
            pass
    return r


def ensure(con):
    con.executescript(SCHEMA)
    cols = {r[1] for r in con.execute("PRAGMA table_info(kt_shartnoma)")}
    for c in ("imtiyoz_turi", "kafedra", "fakultet", "toifa", "stipendiya"):
        if c not in cols:
            con.execute(f"ALTER TABLE kt_shartnoma ADD COLUMN {c} TEXT")
    ccols = {r[1] for r in con.execute("PRAGMA table_info(kt_chek)")}
    for c in ("hash", "asl_hash"):
        if c not in ccols:
            con.execute(f"ALTER TABLE kt_chek ADD COLUMN {c} TEXT")
    if not con.execute("SELECT 1 FROM kt_narx LIMIT 1").fetchone():
        for row in NARX_2026:
            for sh, v in zip(SHAKLLAR, row[1:]):
                if v:
                    con.execute("INSERT OR IGNORE INTO kt_narx VALUES(?,?,?,?)", (YIL, row[0], sh, v))
        con.commit()


def narx(con, yil, yonalish, shakl) -> int | None:
    if not yonalish or not shakl:
        return None
    for r in con.execute("SELECT yonalish, summa FROM kt_narx WHERE yil=? AND shakl=?", (yil, shakl)):
        if _n(r["yonalish"]) == _n(yonalish):
            return r["summa"]
    return None


# ------------------------------------------------------------------ hisob
def hisob(sh: dict, tolovlar: list[dict], R: dict, bugun: date | None = None, narx_summa: int | None = None) -> dict:
    """Bitta talaba kontrakti: chegirma, grafik, qarz, penya."""
    bugun = bugun or date.today()
    base = 0 if sh.get("toifa") == "grant" else int(sh.get("summa") or narx_summa or 0)
    pays = sorted(({"sana": p["sana"][:10], "summa": int(p["summa"])} for p in tolovlar), key=lambda p: p["sana"])
    paid = sum(p["summa"] for p in pays)
    shakl = sh.get("shakl") or ""
    can_disc = shakl in R.get("chegirma_shakllar", []) or not shakl
    reja = sh.get("reja")

    def paid_by(d):
        return sum(p["summa"] for p in pays if p["sana"] <= d)

    # chegirma: buxgalteriya kiritgan foiz ustun; aks holda to‘lov sanalaridan avtomatik
    cheg_nomi, auto = "", False
    if sh.get("chegirma_foiz") is not None:
        pct = float(sh["chegirma_foiz"])
        cheg_nomi = "Buxgalteriya belgilagan chegirma" if pct else ""
    else:
        pct, auto = 0.0, True
        if base and can_disc:
            for c in sorted(R["chegirmalar"], key=lambda c: -c["foiz"]):
                need = base * (100 - c["foiz"]) / 100
                if c["reja"] == "toliq" and reja in (None, "toliq") and paid_by(c["muddat"]) >= need - 1:
                    pct, cheg_nomi = c["foiz"], c["nomi"]
                    break
                if c["reja"] == "2" and reja == "2" and paid_by(c["muddat"]) >= need / 2 - 1:
                    pct, cheg_nomi = c["foiz"], c["nomi"]
                    break
    disc = int(round(base * pct / 100))
    imt = int(sh.get("imtiyoz") or 0)
    imt_nomi = ""
    if sh.get("imtiyoz_turi"):
        it = next((x for x in R.get("imtiyozlar", []) if _n(x.get("nomi")) == _n(sh["imtiyoz_turi"])), None)
        imt_nomi = sh["imtiyoz_turi"]
        if it:
            imt += int(round((base - disc) * float(it.get("foiz") or 0) / 100)) + int(it.get("summa") or 0)
    due = max(0, base - disc - imt)
    if not reja:
        reja = "toliq" if pct >= 20 else "2" if pct >= 10 else "4"
    plan = R["rejalar"].get(reja) or R["rejalar"]["4"]
    if reja == "toliq" and pct >= 20:  # to‘liq chegirma muddati – shu chegirmaning muddati
        c = next((c for c in R["chegirmalar"] if c["reja"] == "toliq" and float(c["foiz"]) == pct), None)
        if c:
            plan = [{"muddat": c["muddat"], "ulush": 100}]
    # bosqichlar summasi (yaxlitlash farqi oxirgisiga)
    parts, acc = [], 0
    tot_share = sum(float(p["ulush"]) for p in plan) or 100
    for i, p in enumerate(plan):
        amt = due - acc if i == len(plan) - 1 else int(round(due * float(p["ulush"]) / tot_share))
        acc += amt
        parts.append({"n": i + 1, "muddat": p["muddat"], "summa": amt})

    P = R["penya"]
    rate = float(P.get("kunlik_foiz") or 0) / 100 if P.get("yoqilgan") else 0.0
    grace = int(P.get("imtiyozli_kun") or 0)
    cap = float(P.get("max_foiz") or 0) / 100
    # FIFO: har bir to‘lov eng eski bosqichni yopadi
    rem = [p["summa"] for p in parts]
    closed = [None] * len(parts)
    pen = [0.0] * len(parts)
    # har bir bosqich uchun qoldiq vaqt bo‘yicha: hodisalar ketma-ketligi
    cur = {i: rem[i] for i in range(len(parts))}
    timeline = []  # (sana, i, qoldiq_bundan_keyin)
    j = 0
    extra = 0  # barcha bosqichlardan ortgan (ortiqcha) summa
    for p in pays:
        amt = p["summa"]
        if amt < 0:  # qaytarish/tuzatish – avval ortiqchadan, keyin oxirgi yopilgan bosqichdan
            back = min(-amt, extra)
            extra -= back
            amt += back
            if amt >= 0:
                continue
            for i in reversed(range(len(parts))):
                back = min(-amt, parts[i]["summa"] - cur[i])
                if back > 0:
                    cur[i] += back
                    amt += back
                    timeline.append((p["sana"], i, cur[i]))
                    closed[i] = None
                if amt >= 0:
                    break
            j = next((i for i in range(len(parts)) if cur[i] > 0), len(parts))
            continue
        while amt > 0 and j < len(parts):
            take = min(amt, cur[j])
            cur[j] -= take
            amt -= take
            timeline.append((p["sana"], j, cur[j]))
            if cur[j] <= 0:
                closed[j] = p["sana"]
                j += 1
        extra += max(0, amt)
        while j < len(parts) and cur[j] <= 0:
            j += 1
    ortiqcha = max(0, paid - due)
    # penya: har bir bosqich bo‘yicha kunlik qoldiqdan
    end_day = bugun
    for i, part in enumerate(parts):
        start = _d(part["muddat"]) + timedelta(days=grace + 1)
        if start > end_day or rate <= 0:
            continue
        # bosqich qoldig‘i o‘zgargan nuqtalar
        bal = part["summa"]
        pts = []
        for s, k, after in timeline:
            if k == i:
                pts.append((_d(s), after))
        pts.sort()
        day, total = start, 0.0
        # boshlang‘ich qoldiq = start kunidan oldingi oxirgi holat
        # to‘lov kuni ham kechikkan kun hisoblanadi (kechikish = to‘lov sanasi − muddat)
        pts = [(s + timedelta(days=1), after) for s, after in pts]
        for s, after in pts:
            if s <= start:
                bal = after
        for s, after in [x for x in pts if x[0] > start] + [(end_day + timedelta(days=1), None)]:
            seg_end = min(s, end_day + timedelta(days=1))
            if seg_end > day and bal > 0:
                total += bal * rate * (seg_end - day).days
            day = max(day, seg_end)
            if after is not None:
                bal = after
        if cap > 0:
            total = min(total, part["summa"] * cap)
        pen[i] = total
    today_s = bugun.isoformat()
    out_parts = []
    overdue_amt, max_days = 0, 0
    for i, part in enumerate(parts):
        left = max(0, cur[i])
        late = part["muddat"] < today_s and left > 0
        days = (bugun - _d(part["muddat"])).days if late else 0
        if closed[i] and closed[i] > part["muddat"]:
            st = "kech_tolandi"
        elif left <= 0:
            st = "tolandi"
        elif late:
            st = "kechikdi"
        elif part["summa"] - left > 0:
            st = "qisman"
        else:
            st = "kutilmoqda"
        if late:
            overdue_amt += left
            max_days = max(max_days, days)
        out_parts.append({**part, "tolandi": part["summa"] - left, "qoldiq": left, "holat": st, "kechikkan_kun": days,
                          "yopildi": closed[i], "penya": int(round(pen[i]))})
    penya = int(round(sum(pen)))
    penya_tolangan = min(penya, ortiqcha)
    qoldiq = max(0, due - paid)
    penya_qoldiq = penya - penya_tolangan
    nxt = next((p for p in out_parts if p["qoldiq"] > 0 and p["muddat"] >= today_s), None)
    holat = "toladi" if qoldiq == 0 and penya_qoldiq == 0 else "qarzdor" if overdue_amt > 0 or penya_qoldiq > 0 else "muddatida"
    return {"summa": base, "chegirma_foiz": pct, "chegirma_summa": disc, "chegirma_nomi": cheg_nomi, "chegirma_auto": auto,
            "chegirma_mumkin": can_disc, "imtiyoz": imt, "imtiyoz_nomi": imt_nomi, "tolanishi_kerak": due, "tolangan": paid, "qoldiq": qoldiq,
            "muddati_otgan": overdue_amt, "kechikkan_kun": max_days, "penya": penya, "penya_tolangan": penya_tolangan,
            "penya_qoldiq": penya_qoldiq, "jami": qoldiq + penya_qoldiq, "ortiqcha": max(0, ortiqcha - penya_tolangan),
            "reja": reja, "grafik": out_parts, "keyingi": nxt, "holat": holat,
            "foiz_tolangan": round(min(1, paid / due), 4) if due else (1.0 if base else 0)}


def variantlar(base: int, R: dict, shakl: str | None) -> list[dict]:
    """Tejash maslahatchisi: to‘lov usullari bo‘yicha jami summa."""
    can = (shakl in R.get("chegirma_shakllar", [])) if shakl else True
    out = []
    for c in sorted(R["chegirmalar"], key=lambda c: -c["foiz"]):
        f = c["foiz"] if can else 0
        out.append({"nomi": c["nomi"], "foiz": f, "muddat": c["muddat"], "jami": int(round(base * (100 - f) / 100)),
                    "tejash": int(round(base * f / 100))})
    out.append({"nomi": "To‘rtga bo‘lib to‘lash", "foiz": 0, "muddat": R["rejalar"]["4"][0]["muddat"], "jami": base, "tejash": 0})
    return out


# ------------------------------------------------------------------ ma’lumot olish
def _student_info(con, sid):
    r = con.execute("""SELECT r.full_name, r.course, r.edu_form, g.name grp, g.direction, f.name faculty
        FROM students s LEFT JOIN roster r ON r.student_id=s.id LEFT JOIN groups_ g ON g.id=s.group_id
        LEFT JOIN faculties f ON f.id=g.faculty_id WHERE s.id=?""", (sid,)).fetchone()
    return dict(r) if r else {}


def talaba_hisob(con, sid: int, R: dict, bugun: date | None = None) -> dict | None:
    sh = con.execute("SELECT * FROM kt_shartnoma WHERE student_id=? AND yil=?", (sid, R["yil"])).fetchone()
    if not sh:
        return None
    sh = dict(sh)
    pays = [dict(p) for p in con.execute("SELECT id, sana, summa, hujjat, manba FROM kt_tolov WHERE student_id=? AND yil=? ORDER BY sana, id",
                                         (sid, R["yil"]))]
    nx = narx(con, R["yil"], sh.get("yonalish"), sh.get("shakl"))
    h = hisob(sh, pays, R, bugun, nx)
    return {"shartnoma": sh, "tolovlar": pays, "hisob": h, "narx_jadval": nx}


def daraja(h: dict, R: dict) -> str:
    """Qarzdorlik darajasi (kechikkan kunlar bo‘yicha)."""
    if h["holat"] != "qarzdor":
        return ""
    if not h["muddati_otgan"]:
        return "Penya"
    d = ""
    for x in sorted(R.get("qarz_darajalari", []), key=lambda x: x["kun"]):
        if h["kechikkan_kun"] >= int(x["kun"]):
            d = x["nomi"]
    return d or (R.get("qarz_darajalari") or [{"nomi": "Yengil"}])[0]["nomi"]


def xavf(h: dict, bugun: date) -> int:
    """To‘lov xavfi 0–100: kechikish, muddati o‘tgan ulush, kechikib to‘lash tarixi, grafikdan orqada qolish."""
    if not h["tolanishi_kerak"]:
        return 0
    late_hist = sum(1 for p in h["grafik"] if p["holat"] == "kech_tolandi")
    due_now = sum(p["summa"] for p in h["grafik"] if p["muddat"] <= bugun.isoformat())
    behind = max(0.0, (due_now - h["tolangan"]) / h["tolanishi_kerak"]) if due_now else 0.0
    sc = min(40, h["kechikkan_kun"] * 40 / 90) + min(30, 30 * h["muddati_otgan"] / h["tolanishi_kerak"] * 2) \
        + min(20, late_hist * 10) + min(10, behind * 20)
    if h["qoldiq"] == 0 and h["penya_qoldiq"] == 0:
        sc = min(sc, 10)
    return int(round(sc))


def _has_col(con, table, col):
    return col in {r[1] for r in con.execute(f"PRAGMA table_info({table})")}


def all_rows(con, R, bugun=None):
    bugun = bugun or date.today()
    gk = "g.kafedra" if _has_col(con, "groups_", "kafedra") else "NULL"
    out = []
    pays_all = {}
    for p in con.execute("SELECT student_id, sana, summa FROM kt_tolov WHERE yil=?", (R["yil"],)):
        pays_all.setdefault(p["student_id"], []).append({"sana": p["sana"], "summa": p["summa"]})
    prices = {}
    for sh in con.execute(f"""SELECT k.*, COALESCE(r.full_name, k.fio, (SELECT us.full_name FROM users us WHERE us.student_id=k.student_id LIMIT 1)) name, g.name grp, COALESCE(f.name, k.fakultet) faculty,
            COALESCE(k.kurs, r.course, g.course) kurs2, COALESCE(k.yonalish, g.direction) yon2, COALESCE(k.kafedra, {gk}) kaf, g.faculty_id fid
            FROM kt_shartnoma k LEFT JOIN roster r ON r.student_id=k.student_id LEFT JOIN students s ON s.id=k.student_id
            LEFT JOIN groups_ g ON g.id=s.group_id LEFT JOIN faculties f ON f.id=g.faculty_id WHERE k.yil=?""", (R["yil"],)):
        sh = dict(sh)
        key = (sh.get("yonalish"), sh.get("shakl"))
        if key not in prices:
            prices[key] = narx(con, R["yil"], *key)
        h = hisob(sh, pays_all.get(sh["student_id"], []), R, bugun, prices[key])
        out.append({"sid": sh["student_id"], "fio": sh["name"], "guruh": sh["grp"] or sh["guruh"], "fakultet": sh["faculty"],
                    "kafedra": sh["kaf"], "kurs": sh["kurs2"], "yonalish": sh["yon2"], "shakl": sh["shakl"], "shartnoma_no": sh["shartnoma_no"],
                    **{k: h[k] for k in ("summa", "chegirma_foiz", "chegirma_summa", "imtiyoz", "tolanishi_kerak", "tolangan", "qoldiq",
                                         "muddati_otgan", "kechikkan_kun", "penya_qoldiq", "jami", "holat", "reja", "foiz_tolangan")},
                    "daraja": daraja(h, R), "xavf": xavf(h, bugun), "fid": sh["fid"], "toifa": sh.get("toifa") or "kontrakt",
                    "stipendiya": sh.get("stipendiya"), "ortiqcha": h["ortiqcha"], "imtiyoz_turi": sh.get("imtiyoz_turi"),
                    "kech_soni": sum(1 for p in h["grafik"] if p["holat"] in ("kech_tolandi", "kechikdi")),
                    "keyingi": h["keyingi"]["muddat"] if h["keyingi"] else None})
    return out


# ------------------------------------------------------------------ yuklash
def import_file(con, fname: str, data: bytes, user_id: int | None, R: dict, turi: str = "auto") -> dict:
    headers, rows = importer.read_table(fname, data)
    m = _map(headers)
    if "id" not in m:
        raise ValueError("Faylda «Talaba ID» ustuni bo‘lishi kerak (shablonni yuklab oling)")
    has_contract = any(k in m for k in ("summa", "tolangan", "chegirma", "reja", "shartnoma_no"))
    if turi == "auto":
        turi = "shartnoma" if has_contract else "tolov"
    if turi == "tolov" and not ("sana" in m and "tolov" in m):
        raise ValueError("To‘lovlar faylida «Talaba ID», «To‘lov sanasi» va «To‘lov summasi» ustunlari bo‘lishi kerak")
    get = lambda r, f: (str(r[m[f]]).strip() if f in m and m[f] < len(r) and r[m[f]] is not None else "")
    now = db.now()
    uid = con.execute("INSERT INTO kt_yuklash(by_user,at,fname,turi,qator,topildi,yangi,yangilandi,tolovlar,topilmadi) VALUES(?,?,?,?,0,0,0,0,0,'[]')",
                      (user_id, now, fname[:120], turi)).lastrowid
    today = date.today().isoformat()
    n = found = new = upd = npay = 0
    missing = []
    for r in rows:
        ext = get(r, "id")
        if not ext:
            continue
        n += 1
        ext = re.sub(r"\.0$", "", ext)
        ps = importer.pseudonym(con, ext)
        st = con.execute("SELECT id FROM students WHERE pseudonym=?", (ps,)).fetchone()
        if st:
            sid = st["id"]
            found += 1
        elif turi == "shartnoma":
            sid = importer.ensure_student(con, ext, None)  # talaba keyin ro‘yxatdan o‘tsa, kontrakti tayyor turadi
        else:
            missing.append({"qator": n, "fio": get(r, "fio")[:60], "id": ext[:4] + "…" + ext[-2:] if len(ext) > 6 else "…"})
            continue
        if turi == "shartnoma":
            ex = con.execute("SELECT * FROM kt_shartnoma WHERE student_id=? AND yil=?", (sid, R["yil"])).fetchone()
            vals = {
                "fio": get(r, "fio")[:200] or None, "shartnoma_no": get(r, "shartnoma_no")[:60] or None,
                "sana": pdate(get(r, "shartnoma_sana")), "yonalish": get(r, "yonalish")[:120] or None,
                "shakl": norm_shakl(get(r, "shakl")), "kurs": num(get(r, "kurs")), "guruh": get(r, "guruh")[:60] or None,
                "summa": num(get(r, "summa")), "reja": norm_reja(get(r, "reja")),
                "chegirma_foiz": (lambda v: None if v is None else float(v))(num(get(r, "chegirma").replace("%", ""))) if get(r, "chegirma") else None,
                "imtiyoz": num(get(r, "imtiyoz")),
                "imtiyoz_turi": get(r, "imtiyoz_turi")[:80] or None, "kafedra": get(r, "kafedra")[:120] or None,
                "fakultet": get(r, "fakultet")[:120] or None,
                "toifa": norm_toifa(get(r, "toifa")), "stipendiya": norm_stip(get(r, "stipendiya")),
            }
            if ex:
                sets = {k: v for k, v in vals.items() if v is not None}
                if sets:
                    con.execute(f"UPDATE kt_shartnoma SET {', '.join(k + '=?' for k in sets)}, upload_id=?, updated_at=? WHERE id=?",
                                (*sets.values(), uid, now, ex["id"]))
                upd += 1
            else:
                vals["imtiyoz"] = vals["imtiyoz"] or 0
                con.execute(f"INSERT INTO kt_shartnoma(student_id,yil,{','.join(vals)},upload_id,updated_at) VALUES(?,?,{','.join('?' * len(vals))},?,?)",
                            (sid, R["yil"], *vals.values(), uid, now))
                new += 1
            tot = num(get(r, "tolangan"))
            if tot is not None:  # jami to‘langan: farq to‘lov sifatida yoziladi (sana – oxirgi to‘lov sanasi yoki bugun)
                have = con.execute("SELECT COALESCE(SUM(summa),0) s FROM kt_tolov WHERE student_id=? AND yil=?", (sid, R["yil"])).fetchone()["s"]
                diff = tot - have
                if diff:
                    con.execute("INSERT INTO kt_tolov(student_id,yil,sana,summa,hujjat,manba,upload_id,created_at) VALUES(?,?,?,?,?,?,?,?)",
                                (sid, R["yil"], pdate(get(r, "sana")) or today, diff, "", "yuklash-jami", uid, now))
                    npay += 1
        else:
            s = pdate(get(r, "sana"))
            amt = num(get(r, "tolov"))
            if not s or not amt:
                missing.append({"qator": n, "fio": get(r, "fio")[:60], "id": "sana/summa"})
                continue
            doc = get(r, "hujjat")[:60]
            if con.execute("""SELECT 1 FROM kt_tolov WHERE student_id=? AND yil=? AND sana=? AND summa=? AND (hujjat=? OR manba='chek')""",
                           (sid, R["yil"], s, amt, doc)).fetchone():
                continue  # qayta yuklangan to‘lov takrorlanmaydi
            con.execute("INSERT INTO kt_tolov(student_id,yil,sana,summa,hujjat,manba,upload_id,created_at) VALUES(?,?,?,?,?,?,?,?)",
                        (sid, R["yil"], s, amt, doc, "yuklash", uid, now))
            npay += 1
            if not con.execute("SELECT 1 FROM kt_shartnoma WHERE student_id=? AND yil=?", (sid, R["yil"])).fetchone():
                con.execute("INSERT INTO kt_shartnoma(student_id,yil,fio,imtiyoz,upload_id,updated_at) VALUES(?,?,?,0,?,?)",
                            (sid, R["yil"], get(r, "fio")[:200] or None, uid, now))
    con.execute("UPDATE kt_yuklash SET qator=?, topildi=?, yangi=?, yangilandi=?, tolovlar=?, topilmadi=? WHERE id=?",
                (n, found, new, upd, npay, json.dumps(missing[:300], ensure_ascii=False), uid))
    db.set_setting(con, "kt_oxirgi_yuklash", now)
    con.commit()
    return {"id": uid, "turi": turi, "qator": n, "topildi": found, "yangi": new, "yangilandi": upd, "tolovlar": npay,
            "topilmadi": missing[:50], "topilmadi_soni": len(missing),
            "ustunlar": [headers[i] for k, i in sorted(m.items(), key=lambda x: x[1])]}


def shablon_xlsx() -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Kontraktlar"
    h = ["Talaba ID", "F.I.Sh.", "Fakultet", "Kafedra", "Yo‘nalish", "Ta’lim shakli", "Kurs", "Guruh", "Shartnoma raqami", "Shartnoma sanasi",
         "Shartnoma summasi", "To‘lov turi", "Chegirma %", "Imtiyoz turi", "Imtiyoz summa", "To‘langan", "Oxirgi to‘lov sanasi",
         "To‘lov asosi (grant/kontrakt)", "Stipendiya"]
    ws.append(h)
    ws.append(["508231100001", "Namuna Talaba", "Iqtisodiyot", "Iqtisodiyot kafedrasi", "Iqtisodiyot", "Kunduzgi", 2, "IQ-24-01", "K-2026/0001", "01.08.2026",
               26510000, "2 ga bo‘lib", "", "", 0, 11929500, "28.08.2026", "Kontrakt", "Oddiy"])
    ws2 = wb.create_sheet("To‘lovlar (ixtiyoriy)")
    ws2.append(["Talaba ID", "F.I.Sh.", "To‘lov sanasi", "To‘lov summasi", "Hujjat raqami"])
    ws2.append(["508231100001", "Namuna Talaba", "28.08.2026", 11929500, "PP-1234"])
    for w in (ws, ws2):
        for c in w[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1D4ED8")
        for col in "ABCDEFGHIJKLMNOPQRS":
            w.column_dimensions[col].width = 18
    ws3 = wb.create_sheet("Yo‘riqnoma")
    for line in ["Kontraktlar varag‘i: har bir talaba uchun bitta qator. «To‘langan» – shu kungacha jami to‘langan summa.",
                 "Chegirma % bo‘sh qolsa, tizim chegirmani to‘lov sanalaridan o‘zi aniqlaydi (25% / 20% / 10%).",
                 "To‘lov turi: «To‘liq», «2 ga bo‘lib», «4 ga bo‘lib».",
                 "Penya aniq hisoblanishi uchun to‘lovlarni sanasi bilan alohida faylda yuklash tavsiya etiladi",
                 "(To‘lovlar varag‘ini alohida fayl qilib saqlang: Talaba ID, To‘lov sanasi, To‘lov summasi, Hujjat raqami).",
                 "Har 2 kunda yangi faylni yuklash mumkin: takrorlangan to‘lovlar qayta qo‘shilmaydi."]:
        ws3.append([line])
    ws3.column_dimensions["A"].width = 120
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def eksport_xlsx(rows: list[dict]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Kontrakt holati"
    cols = [("fio", "F.I.Sh."), ("fakultet", "Fakultet"), ("kafedra", "Kafedra"), ("guruh", "Guruh"), ("kurs", "Kurs"), ("yonalish", "Yo‘nalish"),
            ("shakl", "Shakl"), ("shartnoma_no", "Shartnoma"), ("summa", "Kontrakt"), ("chegirma_foiz", "Chegirma %"),
            ("chegirma_summa", "Chegirma"), ("imtiyoz", "Imtiyoz"), ("tolanishi_kerak", "To‘lanishi kerak"), ("tolangan", "To‘langan"),
            ("qoldiq", "Qoldiq"), ("muddati_otgan", "Muddati o‘tgan"), ("kechikkan_kun", "Kechikkan kun"), ("penya_qoldiq", "Penya"),
            ("jami", "Jami to‘lanadigan"), ("keyingi", "Keyingi muddat"), ("holat", "Holat"), ("daraja", "Qarz darajasi"), ("xavf", "Xavf (0–100)")]
    ws.append([c[1] for c in cols])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1D4ED8")
    for r in rows:
        ws.append([r.get(k) for k, _ in cols])
    for i in range(1, len(cols) + 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = 16
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def svod(rows):
    def agg(rs):
        due = sum(r["tolanishi_kerak"] for r in rs)
        paid = sum(min(r["tolangan"], r["tolanishi_kerak"]) for r in rs)
        return {"soni": len(rs), "kontrakt": sum(r["summa"] for r in rs), "chegirma": sum(r["chegirma_summa"] for r in rs),
                "tolanishi_kerak": due, "tolangan": paid, "qoldiq": sum(r["qoldiq"] for r in rs),
                "muddati_otgan": sum(r["muddati_otgan"] for r in rs), "penya": sum(r["penya_qoldiq"] for r in rs),
                "qarzdorlar": sum(1 for r in rs if r["holat"] == "qarzdor"), "toladi": sum(1 for r in rs if r["holat"] == "toladi"),
                "yigish_foizi": round(paid / due, 4) if due else 0}
    out = {"jami": agg(rows)}
    for key in ("fakultet", "kafedra", "yonalish", "kurs", "guruh", "shakl", "daraja"):
        g = {}
        for r in rows:
            g.setdefault(str(r.get(key) or "—"), []).append(r)
        out[key] = sorted(({"nomi": k, **agg(v)} for k, v in g.items()), key=lambda x: -x["muddati_otgan"])
    out["xavf"] = {"yuqori": sum(1 for r in rows if r["xavf"] >= 60), "orta": sum(1 for r in rows if 30 <= r["xavf"] < 60),
                   "past": sum(1 for r in rows if r["xavf"] < 30)}
    return out


def prognoz(con, R, bugun=None):
    """Oylar bo‘yicha kutilayotgan tushum: grafikdagi to‘lanmagan qismlar va xavfni hisobga olgan ehtimoliy tushum."""
    bugun = bugun or date.today()
    months = {}
    for sh in con.execute("SELECT student_id FROM kt_shartnoma WHERE yil=?", (R["yil"],)):
        h = talaba_hisob(con, sh["student_id"], R, bugun)["hisob"]
        x = xavf(h, bugun)
        for p in h["grafik"]:
            if p["qoldiq"] > 0:
                k = "muddati o‘tgan" if p["muddat"] < bugun.isoformat() else p["muddat"][:7]
                m = months.setdefault(k, {"summa": 0, "ehtimol": 0.0})
                m["summa"] += p["qoldiq"]
                m["ehtimol"] += p["qoldiq"] * (1 - x / 100)
    return [{"oy": k, "summa": v["summa"], "ehtimol": int(round(v["ehtimol"]))}
            for k, v in sorted(months.items(), key=lambda x: ("0" if x[0][0] == "m" else "1") + x[0])]


def eslatmalar_one(t: dict, bugun: date, R: dict) -> list[dict]:
    """Saytdagi eslatmalar (bitta talaba): yaqin muddat (≤ 14 kun) va kechikish."""
    h = t["hisob"]
    out = []
    nx = h["keyingi"]
    if nx:
        left = (_d(nx["muddat"]) - bugun).days
        if left <= 14:
            out.append({"tur": "muddat", "kun": left, "summa": nx["qoldiq"], "muddat": nx["muddat"]})
    if h["muddati_otgan"] > 0:
        out.append({"tur": "kechikdi", "kun": h["kechikkan_kun"], "summa": h["muddati_otgan"], "penya": h["penya_qoldiq"]})
    return out


def eslatmalar(con, bugun=None) -> list[dict]:
    """Telegram bot / bildirishnomalar uchun: bugun eslatma kerak bo‘lgan talabalar (muddatga N kun qoldi yoki kechikdi)."""
    R = rules(con)
    bugun = bugun or date.today()
    out = []
    for sh in con.execute("SELECT student_id FROM kt_shartnoma WHERE yil=?", (R["yil"],)):
        t = talaba_hisob(con, sh["student_id"], R, bugun)
        h = t["hisob"]
        nx = h["keyingi"]
        if nx:
            left = (_d(nx["muddat"]) - bugun).days
            if left in R.get("eslatma_kunlar", [7, 3, 1]):
                out.append({"sid": sh["student_id"], "tur": "muddat", "kun": left, "summa": nx["qoldiq"], "muddat": nx["muddat"]})
        if h["muddati_otgan"] > 0 and h["kechikkan_kun"] in (1, 7, 15, 30, 60, 90):
            out.append({"sid": sh["student_id"], "tur": "kechikdi", "kun": h["kechikkan_kun"], "summa": h["muddati_otgan"], "penya": h["penya_qoldiq"]})
    return out


# ------------------------------------------------------------------ API
class RulesIn(BaseModel):
    qoidalar: dict


class NarxIn(BaseModel):
    yil: str
    yonalish: str
    shakl: str
    summa: int | None = None


class ShartnomaPatch(BaseModel):
    summa: int | None = None
    reja: str | None = None
    chegirma_foiz: float | None = None
    chegirma_auto: bool = False
    imtiyoz: int | None = None
    shartnoma_no: str | None = None
    yonalish: str | None = None
    shakl: str | None = None
    izoh: str | None = None
    imtiyoz_turi: str | None = None
    toifa: str | None = None
    stipendiya: str | None = None
    kafedra: str | None = None


class TolovIn(BaseModel):
    sana: str
    summa: int
    hujjat: str = ""


class ChekQaror(BaseModel):
    holat: str  # qabul | rad
    summa: int | None = None
    sana: str | None = None
    hujjat: str = ""
    javob: str = ""


class QaytIn(BaseModel):
    summa: int
    izoh: str = ""

class QaytQaror(BaseModel):
    holat: str  # qaytarildi | rad
    sana: str | None = None
    hujjat: str = ""
    javob: str = ""

class OgohIn(BaseModel):
    group_ids: list[int] = []
    matn: str | None = None
    ai: bool = True


class BuxIn(BaseModel):
    rol: str | None = None
    faculty_id: int | None = None
    user_id: int | None = None
    login: str | None = None
    full_name: str | None = None
    password: str | None = None


# ------------------------------------------------------------------ cheklar: PDF va kunlik paket
CHEK_MAX = 8 * 1024 * 1024
CHEK_MIME = ("image/jpeg", "image/png", "image/webp", "image/gif", "image/heic", "image/heif", "application/pdf")


def _jpeg_size(b: bytes):
    i = 2
    while i < len(b) - 9:
        if b[i] != 0xFF:
            i += 1
            continue
        m = b[i + 1]
        if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            h = int.from_bytes(b[i + 5:i + 7], "big")
            w = int.from_bytes(b[i + 7:i + 9], "big")
            return w, h
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        i += 2 + int.from_bytes(b[i + 2:i + 4], "big")
    return None


def _ascii(t: str) -> str:
    t = str(t or "")
    for a, b in (("‘", "'"), ("’", "'"), ("ʻ", "'"), ("ʼ", "'"), ("«", '"'), ("»", '"'), ("—", "-"), ("–", "-"), ("№", "No")):
        t = t.replace(a, b)
    cyr = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяўқғҳ", ["a", "b", "v", "g", "d", "e", "yo", "j", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f", "x", "ts", "ch", "sh", "sh", "", "i", "", "e", "yu", "ya", "o'", "q", "g'", "h"]))
    out = "".join(cyr.get(c.lower(), c).upper() if c.lower() in cyr and c.isupper() else cyr.get(c, c) for c in t)
    return out.encode("latin-1", "replace").decode("latin-1").replace("\\", "/").replace("(", "[").replace(")", "]")


def pdf_pages(pages: list[dict]) -> bytes:
    """Oddiy PDF: har sahifada sarlavha qatorlari va (bo‘lsa) JPEG rasm. pages: [{"lines": [...], "jpeg": bytes|None}]"""
    objs = []

    def add(b: bytes) -> int:
        objs.append(b)
        return len(objs)
    font = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    mono = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>")
    kids = []
    W, H = 595, 842
    page_ids = []
    for pg in pages:
        ops = []
        y = H - 40
        if pg.get("mono"):  # jadval sahifasi: 1-qator sarlavha, qolgani Courier
            for k, ln in enumerate(pg.get("lines", [])[:72]):
                sz, f = (12, "F1") if k == 0 else (7.6, "F2")
                t = _ascii(ln).replace("\\", "/").replace("(", "[").replace(")", "]")
                ops.append(f"BT /{f} {sz} Tf 28 {y} Td ({t}) Tj ET")
                y -= sz + 3
        for k, ln in enumerate([] if pg.get("mono") else pg.get("lines", [])[:12]):
            sz = 13 if k == 0 else 10
            ops.append(f"BT /F1 {sz} Tf 40 {y} Td ({_ascii(ln)}) Tj ET")
            y -= sz + 6
        res = f"/Font << /F1 {font} 0 R /F2 {mono} 0 R >>"
        img = pg.get("jpeg")
        if img and _jpeg_size(img):
            iw, ih = _jpeg_size(img)
            xo = add(f"<< /Type /XObject /Subtype /Image /Width {iw} /Height {ih} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length {len(img)} >>\nstream\n".encode() + img + b"\nendstream")
            avail_w, avail_h = W - 80, y - 40
            sc = min(avail_w / iw, avail_h / ih, 1.5)
            dw, dh = iw * sc, ih * sc
            ops.append(f"q {dw:.1f} 0 0 {dh:.1f} {40 + (avail_w - dw) / 2:.1f} {y - 10 - dh:.1f} cm /Im0 Do Q")
            res += f" /XObject << /Im0 {xo} 0 R >>"
        stream = "\n".join(ops).encode("latin-1", "replace")
        c = add(f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream")
        page_ids.append((c, res))
    pages_id = len(objs) + len(page_ids) + 1
    for c, res in page_ids:
        kids.append(add(f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {W} {H}] /Contents {c} 0 R /Resources << {res} >> >>".encode()))
    add(f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>".encode())
    cat = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode())
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offs = []
    for n, o in enumerate(objs, 1):
        offs.append(out.tell())
        out.write(f"{n} 0 obj\n".encode() + o + b"\nendobj\n")
    x = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for o in offs:
        out.write(f"{o:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objs) + 1} /Root {cat} 0 R >>\nstartxref\n{x}\n%%EOF\n".encode())
    return out.getvalue()


def _chek_lines(c: dict) -> list[str]:
    ai = json.loads(c.get("ai") or "{}") if c.get("ai") else {}
    ln = [f"To'lov cheki No {c['id']} - {c.get('fio') or ''}",
          f"Guruh: {c.get('guruh') or '-'} | Yo'nalish: {c.get('yonalish') or '-'} | Fakultet: {c.get('fakultet') or '-'}",
          f"Talaba kiritgan: {c.get('summa') or '-'} so'm, sana {c.get('sana') or '-'} | Yuklangan: {str(c.get('created_at') or '')[:16].replace('T', ' ')}",
          f"Holat: {c.get('holat')} {('- ' + c['javob']) if c.get('javob') else ''}"]
    if ai:
        ln.append(f"AI: summa {ai.get('summa', '-')}, sana {ai.get('sana', '-')}, hujjat {ai.get('hujjat', '-')}, ishonch {ai.get('ishonch', '-')}")
        if ai.get("ogohlantirish"):
            ln.append("AI ogohlantirish: " + str(ai["ogohlantirish"])[:150])
    return ln


CHEK_SQL = """SELECT c.*, COALESCE(r.full_name, k.fio, u.full_name) fio, g.name guruh, COALESCE(k.yonalish, g.direction) yonalish,
    COALESCE(f.name, k.fakultet) fakultet, k.kafedra, COALESCE(k.kurs, r.course, g.course) kurs, k.shartnoma_no
    FROM kt_chek c LEFT JOIN users u ON u.id=c.user_id LEFT JOIN roster r ON r.student_id=c.student_id
    LEFT JOIN students s ON s.id=c.student_id LEFT JOIN groups_ g ON g.id=s.group_id LEFT JOIN faculties f ON f.id=g.faculty_id
    LEFT JOIN kt_shartnoma k ON k.student_id=c.student_id AND k.yil=c.yil"""


def chek_pdf(c: dict) -> bytes:
    if c["mime"] == "application/pdf":
        return c["data"]
    jpg = c["data"] if c["mime"] == "image/jpeg" else None
    lines = _chek_lines(c)
    if not jpg:
        lines.append("Rasm formati PDFga joylanmadi - asl faylni yuklab oling: " + (c.get("fname") or ""))
    return pdf_pages([{"lines": lines, "jpeg": jpg}])


def cheklar_excel(rows: list[dict]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Cheklar"
    cols = [("id", "№"), ("created_at", "Yuklangan"), ("fio", "F.I.Sh."), ("guruh", "Guruh"), ("kurs", "Kurs"), ("yonalish", "Yo‘nalish"),
            ("fakultet", "Fakultet"), ("kafedra", "Kafedra"), ("shartnoma_no", "Shartnoma"), ("summa", "Summa (talaba)"), ("sana", "To‘lov sanasi"),
            ("ai_summa", "Summa (AI)"), ("ai_sana", "Sana (AI)"), ("ai_hujjat", "Hujjat (AI)"), ("ai_ogoh", "AI ogohlantirish"),
            ("holat", "Holat"), ("javob", "Izoh"), ("fname", "Fayl")]
    ws.append([c[1] for c in cols])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1D4ED8")
    for r in rows:
        ai = json.loads(r.get("ai") or "{}") if r.get("ai") else {}
        d = {**r, "ai_summa": ai.get("summa"), "ai_sana": ai.get("sana"), "ai_hujjat": ai.get("hujjat"), "ai_ogoh": ai.get("ogohlantirish"),
             "created_at": str(r.get("created_at") or "")[:16].replace("T", " ")}
        ws.append([d.get(k) for k, _ in cols])
    for i in range(1, len(cols) + 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = 16
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def _ext(mime, fname):
    m = re.search(r"\.([A-Za-z0-9]{2,5})$", fname or "")
    return m.group(1).lower() if m else {"image/jpeg": "jpg", "image/png": "png", "application/pdf": "pdf"}.get(mime, "bin")


def kunlik_zip(rows: list[dict], kun: str) -> bytes:
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"cheklar_{kun}.xlsx", cheklar_excel(rows))
        pages = []
        for r in rows:
            safe = re.sub(r"[^A-Za-z0-9_-]+", "_", _ascii(r.get("fio") or "talaba"))[:40]
            z.writestr(f"fayllar/{r['id']}_{safe}.{_ext(r['mime'], r.get('fname'))}", r["data"])
            pages.append({"lines": _chek_lines(r), "jpeg": r["data"] if r["mime"] == "image/jpeg" else None})
        if pages:
            z.writestr(f"cheklar_{kun}.pdf", pdf_pages(pages))
    return bio.getvalue()


# ------------------------------------------------------------------ eslatmalar (sayt + Telegram)
def _tz_now():
    return datetime.now(timezone.utc) + timedelta(hours=5)


def eslatma_matn(e: dict) -> str:
    if e["tur"] == "muddat":
        return (f"💳 Kontrakt eslatmasi: {e['muddat'][8:10]}.{e['muddat'][5:7]}.{e['muddat'][:4]} gacha {e['summa']:,} so‘m to‘lashingiz kerak "
                f"({e['kun']} kun qoldi). Muddatida to‘lasangiz penya hisoblanmaydi.").replace(",", " ")
    return (f"⚠️ Kontrakt to‘lovi {e['kun']} kun kechikdi: muddati o‘tgan qarz {e['summa']:,} so‘m, penya {e.get('penya', 0):,} so‘m. "
            f"Iltimos, tezroq to‘lang yoki buxgalteriyaga murojaat qiling.").replace(",", " ")


def tg_eslatma(con, force=False) -> dict:
    """Kuniga bir marta (09:00 dan keyin) Telegramga ulangan talabalarga muddat/qarz eslatmasini yuboradi."""
    R = rules(con)
    if not R.get("tg_eslatma"):
        return {"sent": 0, "off": True}
    t = _tz_now()
    day = t.date().isoformat()
    if not force and (t.hour < 9 or db.get_setting(con, "kt_esl_kun", "") == day):
        return {"sent": 0}
    db.set_setting(con, "kt_esl_kun", day)
    con.commit()
    try:
        from . import telegram_bot as TG
    except Exception:
        return {"sent": 0, "tg": False}
    if not con.execute("SELECT name FROM sqlite_master WHERE name='tg_links'").fetchone():
        return {"sent": 0, "tg": False}
    sent = 0
    for e in eslatmalar(con, t.date()):
        kalit = f"{day}:{e['tur']}"
        if con.execute("SELECT 1 FROM kt_esl WHERE student_id=? AND kalit=?", (e["sid"], kalit)).fetchone():
            continue
        r = con.execute("SELECT l.chat_id FROM tg_links l JOIN users u ON u.id=l.user_id WHERE u.student_id=?", (e["sid"],)).fetchone()
        if not r:
            continue
        try:
            TG.send(con, r["chat_id"], eslatma_matn(e))
            sent += 1
        except Exception:
            pass
        con.execute("INSERT OR IGNORE INTO kt_esl VALUES(?,?,?)", (e["sid"], kalit, db.now()))
    con.commit()
    return {"sent": sent}


# ------------------------------------------------------------------ jadval PDF / Excel yordamchilari
def _fmt(v) -> str:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return f"{int(round(v)):,}".replace(",", " ")
    return str(v if v is not None else "")


def _sana(s) -> str:
    s = str(s or "")
    return f"{s[8:10]}.{s[5:7]}.{s[:4]}" if len(s) >= 10 and s[4] == "-" else s


def pdf_table(title: str, info: list[str], header: list[str], rows: list[list], widths: list[int], footer: list[str] | None = None) -> bytes:
    """Courier shriftli oddiy jadval PDF (bir nechta sahifa)."""
    def line(cells, head=False):
        out = []
        for i, (c, w) in enumerate(zip(cells, widths)):
            if head:
                num_col = any(isinstance(r[i], (int, float)) for r in rows[:50] if len(r) > i)
                out.append(str(c)[:w].rjust(w) if num_col else str(c)[:w].ljust(w))
                continue
            t = _fmt(c) if not isinstance(c, str) else c
            t = t[:w]
            out.append(t.rjust(w) if not isinstance(c, str) or (t and t.replace(" ", "").lstrip("-").isdigit()) else t.ljust(w))
        return " ".join(out)
    sep = "-" * (sum(widths) + len(widths) - 1)
    body = [line(r) for r in rows]
    pages, first = [], True
    per = 62
    while body or first:
        head = [title] + (info if first else []) + [sep, line(header, True), sep]
        take = per - len(head)
        chunk, body = body[:take], body[take:]
        lines = head + chunk
        if not body and footer:
            lines += [sep] + footer
        pages.append({"mono": True, "lines": lines})
        first = False
    return pdf_pages(pages)


def xlsx_sheets(sheets: list[tuple]) -> bytes:
    """sheets: [(nomi, sarlavhalar, qatorlar, [yuqori izoh qatorlari])]"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    wb.remove(wb.active)
    for sh in sheets:
        name, header, rows = sh[0], sh[1], sh[2]
        top = sh[3] if len(sh) > 3 else []
        ws = wb.create_sheet(_ascii(name)[:31] or "List")
        for t in top:
            ws.append([t])
            ws.cell(ws.max_row, 1).font = Font(bold=True)
        if top:
            ws.append([])
        ws.append(header)
        hr = ws.max_row
        for c in ws[hr]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1D4ED8")
        for r in rows:
            ws.append(list(r))
        for i in range(1, len(header) + 1):
            ws.column_dimensions[ws.cell(hr, i).column_letter].width = 15 if i > 1 else 30
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


# ------------------------------------------------------------------ akt sverka (o‘zaro hisob-kitob dalolatnomasi)
MANBA_N = {"qolda": "Buxgalteriya kiritdi", "fayl": "Bank ko‘chirmasi", "yuklash": "Bank ko‘chirmasi", "yuklash-jami": "Buxgalteriya ma’lumoti", "chek": "Talaba cheki", "qaytarish": "Qaytarildi"}


def akt_data(t: dict, info: dict, bugun: date | None = None) -> dict:
    bugun = bugun or date.today()
    sh, h = t["shartnoma"], t["hisob"]
    start = (sh.get("sana") or f"{sh['yil'][:4]}-09-01")[:10]
    rows = [{"sana": start, "amal": f"Shartnoma {sh.get('shartnoma_no') or ''} bo‘yicha kontrakt summasi".replace("  ", " "), "debet": h["summa"], "kredit": 0}]
    if h["chegirma_summa"]:
        rows.append({"sana": start, "amal": f"Chegirma {h['chegirma_foiz']:g}%", "debet": 0, "kredit": h["chegirma_summa"]})
    if h["imtiyoz"]:
        rows.append({"sana": start, "amal": "Imtiyoz" + (f" ({h['imtiyoz_nomi']})" if h["imtiyoz_nomi"] else ""), "debet": 0, "kredit": h["imtiyoz"]})
    for p in t["tolovlar"]:
        nom = ", ".join(x for x in (MANBA_N.get(p.get("manba"), ""), f"hujjat {p['hujjat']}" if p.get("hujjat") else "") if x)
        if p["summa"] >= 0:
            rows.append({"sana": p["sana"][:10], "amal": "To‘lov" + (f" ({nom})" if nom else ""), "debet": 0, "kredit": p["summa"]})
        else:
            rows.append({"sana": p["sana"][:10], "amal": "Ortiqcha to‘lov qaytarildi" + (f", {p['hujjat']}" if p.get("hujjat") else ""),
                         "debet": -p["summa"], "kredit": 0})
    if h["penya"]:
        rows.append({"sana": bugun.isoformat(), "amal": f"Penya ({bugun.strftime('%d.%m.%Y')} holatiga)",
                     "debet": h["penya"], "kredit": 0})
    rows.sort(key=lambda r: (r["sana"], -r["debet"]))
    bal = 0
    for r in rows:
        bal += r["debet"] - r["kredit"]
        r["qoldiq"] = bal
    return {"rows": rows, "debet": sum(r["debet"] for r in rows), "kredit": sum(r["kredit"] for r in rows), "saldo": bal,
            "fio": info.get("full_name") or sh.get("fio") or "", "guruh": info.get("grp") or sh.get("guruh") or "",
            "fakultet": info.get("faculty") or sh.get("fakultet") or "", "yonalish": info.get("direction") or sh.get("yonalish") or "",
            "shartnoma_no": sh.get("shartnoma_no") or "", "yil": sh["yil"], "sana": bugun.isoformat()}


def _saldo_matn(a):
    s = a["saldo"]
    return (f"Saldo: talabaning qarzi {_fmt(s)} so‘m" if s > 0 else f"Saldo: ortiqcha to‘lov {_fmt(-s)} so‘m (talaba foydasiga)" if s < 0
            else "Saldo: 0 so‘m – hisob-kitob to‘liq yopilgan")


def akt_pdf(a: dict, muassasa: str = "") -> bytes:
    info = [f"{muassasa}".strip() or "Oliy ta'lim muassasasi buxgalteriyasi",
            f"Talaba: {a['fio']}   Guruh: {a['guruh']}   Fakultet: {a['fakultet']}",
            f"Yo'nalish: {a['yonalish']}   Shartnoma: {a['shartnoma_no']}   O'quv yili: {a['yil']}   Holat sanasi: {_sana(a['sana'])}"]
    rows = [[_sana(r["sana"]), r["amal"], r["debet"] or "", r["kredit"] or "", r["qoldiq"]] for r in a["rows"]]
    foot = [f"{'JAMI':<{10 + 1 + 52}} {_fmt(a['debet']):>14} {_fmt(a['kredit']):>14}", _saldo_matn(a), "",
            "Buxgalter: ____________________        Talaba: ____________________"]
    return pdf_table("O'ZARO HISOB-KITOBLAR DALOLATNOMASI (AKT SVERKA)", info, ["Sana", "Mazmuni", "Debet", "Kredit", "Qoldiq"],
                     rows, [10, 52, 14, 14, 14], foot)


def akt_xlsx(a: dict) -> bytes:
    top = ["O‘zaro hisob-kitoblar dalolatnomasi (akt sverka)", f"Talaba: {a['fio']} · {a['guruh']} · {a['fakultet']}",
           f"Shartnoma: {a['shartnoma_no']} · O‘quv yili: {a['yil']} · Holat: {_sana(a['sana'])}"]
    rows = [[_sana(r["sana"]), r["amal"], r["debet"], r["kredit"], r["qoldiq"]] for r in a["rows"]]
    rows += [["", "JAMI", a["debet"], a["kredit"], a["saldo"]], ["", _saldo_matn(a), None, None, None]]
    return xlsx_sheets([("Akt sverka", ["Sana", "Mazmuni", "Debet (hisoblangan)", "Kredit (to‘langan)", "Qoldiq"], rows, top)])


# ------------------------------------------------------------------ kunlik kassa
def kassa(con, R, kun: str, fid: int | None = None) -> dict:
    """Kun bo‘yicha tushumlar: manba kesimida, ro‘yxat, oldingi kun va 30 kunlik qator."""
    flt = ""
    args = [R["yil"]]
    if fid is not None:
        flt = " AND t.student_id IN (SELECT s.id FROM students s JOIN groups_ g ON g.id=s.group_id WHERE g.faculty_id=?)"
        args.append(fid)
    q = f"""SELECT t.id, t.student_id sid, t.sana, t.summa, t.hujjat, t.manba, t.created_at, COALESCE(r.full_name, k.fio, (SELECT us.full_name FROM users us WHERE us.student_id=k.student_id LIMIT 1)) fio,
            COALESCE(g.name, k.guruh) guruh, f.name fakultet FROM kt_tolov t LEFT JOIN kt_shartnoma k ON k.student_id=t.student_id AND k.yil=t.yil
            LEFT JOIN roster r ON r.student_id=t.student_id LEFT JOIN students s ON s.id=t.student_id LEFT JOIN groups_ g ON g.id=s.group_id
            LEFT JOIN faculties f ON f.id=g.faculty_id WHERE t.yil=?{flt}"""
    allp = [dict(r) for r in con.execute(q + " ORDER BY t.sana, t.id", args)]
    day = [p for p in allp if p["sana"][:10] == kun]
    kirim = [p for p in day if p["summa"] > 0]
    chiqim = [p for p in day if p["summa"] < 0]
    by = {}
    for p in kirim:
        m = by.setdefault(p["manba"], {"manba": p["manba"], "nomi": MANBA_N.get(p["manba"], p["manba"]), "soni": 0, "summa": 0})
        m["soni"] += 1
        m["summa"] += p["summa"]
    d0 = _d(kun)
    series = []
    for i in range(29, -1, -1):
        dd = (d0 - timedelta(days=i)).isoformat()
        series.append({"kun": dd, "summa": sum(p["summa"] for p in allp if p["sana"][:10] == dd and p["summa"] > 0)})
    prev = series[-2]["summa"] if len(series) > 1 else 0
    oy = kun[:7]
    return {"kun": kun, "kirim": sum(p["summa"] for p in kirim), "soni": len(kirim), "qaytarildi": -sum(p["summa"] for p in chiqim),
            "manbalar": sorted(by.values(), key=lambda x: -x["summa"]), "tolovlar": day, "oldingi_kun": prev, "qator": series,
            "oy_jami": sum(p["summa"] for p in allp if p["sana"][:7] == oy and p["summa"] > 0),
            "yil_jami": sum(p["summa"] for p in allp if p["summa"] > 0)}


def kassa_xlsx(k: dict) -> bytes:
    top = [f"Kunlik kassa hisoboti – {_sana(k['kun'])}", f"Kirim: {_fmt(k['kirim'])} so‘m ({k['soni']} ta to‘lov) · Qaytarildi: {_fmt(k['qaytarildi'])} so‘m",
           f"Oy boshidan: {_fmt(k['oy_jami'])} so‘m · O‘quv yili boshidan: {_fmt(k['yil_jami'])} so‘m"]
    rows = [[p["fio"], p["guruh"], p["fakultet"], p["summa"], MANBA_N.get(p["manba"], p["manba"]), p["hujjat"]] for p in k["tolovlar"]]
    return xlsx_sheets([("Kassa", ["F.I.Sh.", "Guruh", "Fakultet", "Summa", "Manba", "Hujjat"], rows, top),
                        ("Manbalar", ["Manba", "Soni", "Summa"], [[m["nomi"], m["soni"], m["summa"]] for m in k["manbalar"]]),
                        ("30 kun", ["Kun", "Kirim"], [[_sana(s["kun"]), s["summa"]] for s in k["qator"]])])


def kassa_pdf(k: dict) -> bytes:
    info = [f"Kirim: {_fmt(k['kirim'])} so'm ({k['soni']} ta)   Qaytarildi: {_fmt(k['qaytarildi'])} so'm   Oldingi kun: {_fmt(k['oldingi_kun'])} so'm",
            f"Oy boshidan: {_fmt(k['oy_jami'])} so'm   O'quv yili boshidan: {_fmt(k['yil_jami'])} so'm",
            "Manbalar: " + "; ".join(f"{m['nomi']} {m['soni']} ta {_fmt(m['summa'])}" for m in k["manbalar"])]
    rows = [[p["fio"] or "", p["guruh"] or "", p["summa"], MANBA_N.get(p["manba"], p["manba"]), p["hujjat"] or ""] for p in k["tolovlar"]]
    return pdf_table(f"KUNLIK KASSA HISOBOTI - {_sana(k['kun'])}", info, ["F.I.Sh.", "Guruh", "Summa", "Manba", "Hujjat"],
                     rows, [34, 12, 14, 20, 16], [f"Jami kirim: {_fmt(k['kirim'])} so'm"])


# ------------------------------------------------------------------ grant va stipendiya
STIP_N = {"oddiy": "Oddiy (bazaviy)", "oshirilgan": "Oshirilgan", "nomli": "Nomli / Prezident", "ijtimoiy": "Ijtimoiy"}


def grant_hisobot(rows: list[dict]) -> dict:
    g = [r for r in rows if r.get("toifa") == "grant"]
    st = [r for r in rows if r.get("stipendiya")]
    def by(rs, key):
        d = {}
        for r in rs:
            d[str(r.get(key) or "—")] = d.get(str(r.get(key) or "—"), 0) + 1
        return sorted(({"nomi": k, "soni": v} for k, v in d.items()), key=lambda x: -x["soni"])
    return {"grant": g, "stipendiya": st, "grant_soni": len(g), "kontrakt_soni": len(rows) - len(g), "stip_soni": len(st),
            "grant_fakultet": by(g, "fakultet"), "grant_kurs": by(g, "kurs"), "stip_turi": by(st, "stipendiya"),
            "stip_fakultet": by(st, "fakultet"), "stip_qarzdor": sum(1 for r in st if r["holat"] == "qarzdor")}


def grant_xlsx(gh: dict) -> bytes:
    def rr(rs):
        return [[r["fio"], r["fakultet"], r["kafedra"], r["guruh"], r["kurs"], r["yonalish"], r["shakl"],
                 STIP_N.get(r.get("stipendiya"), r.get("stipendiya") or ""), r["toifa"], r["jami"]] for r in rs]
    hd = ["F.I.Sh.", "Fakultet", "Kafedra", "Guruh", "Kurs", "Yo‘nalish", "Shakl", "Stipendiya", "Toifa", "Kontrakt qarzi"]
    return xlsx_sheets([("Grant", hd, rr(gh["grant"]), [f"Davlat granti asosida: {gh['grant_soni']} talaba"]),
                        ("Stipendiya", hd, rr(gh["stipendiya"]), [f"Stipendiya oluvchilar: {gh['stip_soni']} talaba"]),
                        ("Svod", ["Ko‘rsatkich", "Soni"], [["Grant", gh["grant_soni"]], ["Kontrakt", gh["kontrakt_soni"]],
                                                         ["Stipendiyatlar", gh["stip_soni"]]] + [[f"Stipendiya: {STIP_N.get(x['nomi'], x['nomi'])}", x["soni"]] for x in gh["stip_turi"]])])


def statistika_xlsx(rows: list[dict], sv: dict) -> bytes:
    """Admin/rahbariyat: to‘liq statistika (svod, kesimlar, barcha talabalar)."""
    hd = ["Nomi", "Talaba", "Kontrakt", "Chegirma", "To‘lanishi kerak", "To‘langan", "Qoldiq", "Muddati o‘tgan", "Penya", "Qarzdorlar", "Yig‘ish %"]
    def rr(xs):
        return [[x.get("nomi", "Jami"), x["soni"], x["kontrakt"], x["chegirma"], x["tolanishi_kerak"], x["tolangan"], x["qoldiq"],
                 x["muddati_otgan"], x["penya"], x["qarzdorlar"], round(x["yigish_foizi"] * 100, 1)] for x in xs]
    sheets = [("Umumiy", hd, rr([{"nomi": "Jami", **sv["jami"]}]), [f"Kontrakt statistikasi · {date.today().strftime('%d.%m.%Y')}"])]
    for key, nom in (("fakultet", "Fakultetlar"), ("kafedra", "Kafedralar"), ("yonalish", "Yo‘nalishlar"), ("kurs", "Kurslar"),
                     ("guruh", "Guruhlar"), ("shakl", "Ta’lim shakli"), ("daraja", "Qarz darajasi")):
        sheets.append((nom, hd, rr(sv[key])))
    cols = ["fio", "fakultet", "kafedra", "guruh", "kurs", "yonalish", "shakl", "toifa", "summa", "chegirma_summa", "imtiyoz",
            "tolanishi_kerak", "tolangan", "qoldiq", "muddati_otgan", "kechikkan_kun", "penya_qoldiq", "jami", "ortiqcha", "holat", "daraja", "xavf"]
    sheets.append(("Talabalar", cols, [[r.get(c) for c in cols] for r in rows]))
    return xlsx_sheets(sheets)


# ------------------------------------------------------------------ guruh chatlariga xushmuomala ogohlantirish
TAQIQ = ("qarzdor talaba", "jazo", "haydal", "chetlat", "uyat", "ism", "familiya", "beparvo", "mas’uliyatsiz", "masuliyatsiz", "ogohlantiramiz")


def _ogoh_fallback(guruh: str, n: int) -> str:
    return (f"Assalomu alaykum, aziz {guruh} guruhi talabalari! 🌿\n\n"
            "Buxgalteriyadan do‘stona eslatma: guruhingizda kontrakt to‘lovi bo‘yicha hisob-kitobini aniqlashtirish kerak bo‘lgan "
            f"{n} nafar talaba bor. Har kim o‘z holatini platformadagi «Kontrakt» bo‘limida ko‘rishi mumkin.\n\n"
            "Agar savolingiz bo‘lsa yoki to‘lov muddatini kelishib olmoqchi bo‘lsangiz, buxgalteriyaga bemalol tashrif buyuring – "
            "sizga albatta yordam beramiz. Vaqtida to‘lov penyadan asraydi. 🙂\n\nHurmat bilan, buxgalteriya")


def ogoh_matn(con, guruh: str, n: int, ai: bool = True) -> dict:
    """AI yozgan, hech kimni nomlamaydigan, ranjitmaydigan xat (bo‘lmasa – tayyor shablon)."""
    if ai:
        try:
            from . import telegram_bot as TG
            pr = (f"Universitet buxgalteriyasi nomidan {guruh} talabalar guruhi Telegram chatiga qisqa (60–90 so‘z), samimiy va hurmatli xat yoz, "
                  f"o‘zbek tilida (lotin). Mazmuni: guruhda {n} nafar talabaning kontrakt to‘lovi bo‘yicha qarzi bor; har kim o‘z holatini "
                  "platformadagi «Kontrakt» bo‘limida ko‘rishi mumkin; savol bo‘lsa yoki muddatni kelishish uchun buxgalteriyaga kelishlarini so‘ra; "
                  "vaqtida to‘lash penyadan asrashini yumshoq eslat. QAT’IY: hech kimning ismini yozma, ayblama, qo‘rqitma, 'qarzdor talaba', 'jazo', "
                  "'chetlatish' kabi so‘zlar ishlatma, kamsitma. 1–2 ta yumshoq emoji mumkin. Faqat xat matnini qaytar, oxirida 'Hurmat bilan, buxgalteriya'.")
            t = (TG._gem(con, pr) or "").strip()
            low = t.lower()
            if 120 < len(t) < 1200 and not any(w in low for w in TAQIQ):
                return {"matn": t, "ai": True}
        except Exception:
            pass
    return {"matn": _ogoh_fallback(guruh, n), "ai": False}


def guruh_qarz(con, R, rows=None) -> list[dict]:
    """Telegram chatiga ulangan guruhlar va ulardagi qarzdorlar soni."""
    if not con.execute("SELECT name FROM sqlite_master WHERE name='tg_groups'").fetchone():
        return []
    rows = rows if rows is not None else all_rows(con, R)
    out = []
    for g in con.execute("SELECT t.chat_id, t.group_id, g.name FROM tg_groups t JOIN groups_ g ON g.id=t.group_id WHERE t.active=1 ORDER BY g.name"):
        sids = {r["id"] for r in con.execute("SELECT id FROM students WHERE group_id=?", (g["group_id"],))}
        q = [r for r in rows if r["sid"] in sids and r["holat"] == "qarzdor"]
        out.append({"chat_id": g["chat_id"], "group_id": g["group_id"], "guruh": g["name"], "qarzdorlar": len(q), "summa": sum(r["jami"] for r in q)})
    return out


# ------------------------------------------------------------------ haftalik: kuratorlar va dekanlarga
def _qarz_qatorlar(rs: list[dict], limit: int = 40) -> str:
    rs = sorted(rs, key=lambda r: -r["jami"])
    out = [f"{i}. {r['fio'] or '—'} ({r['guruh'] or '—'}) – {_fmt(r['jami'])} so‘m, {r['kechikkan_kun']} kun" for i, r in enumerate(rs[:limit], 1)]
    if len(rs) > limit:
        out.append(f"… yana {len(rs) - limit} nafar (to‘liq ro‘yxat platformada)")
    return "\n".join(out)


def haftalik_data(con, R, rows=None) -> dict:
    rows = rows if rows is not None else all_rows(con, R)
    q = [r for r in rows if r["holat"] == "qarzdor"]
    kur, dek = [], []
    for t in con.execute("SELECT DISTINCT user_id FROM teacher_groups"):
        sids = {r["id"] for r in con.execute("SELECT s.id FROM students s JOIN teacher_groups tg ON tg.group_id=s.group_id WHERE tg.user_id=?", (t["user_id"],))}
        rs = [r for r in q if r["sid"] in sids]
        kur.append({"user_id": t["user_id"], "rows": rs})
    for d in con.execute("SELECT user_id, faculty_id FROM kt_rol WHERE rol='dekan'"):
        rs = [r for r in q if r["fid"] == d["faculty_id"]]
        dek.append({"user_id": d["user_id"], "faculty_id": d["faculty_id"], "rows": rs})
    return {"kurator": kur, "dekan": dek}


def tg_haftalik(con, force=False) -> dict:
    """Har dushanba 09:00 dan keyin: kuratorga – guruhlaridagi, dekanga – fakultetidagi qarzdorlar ro‘yxati va summalari."""
    t = _tz_now()
    hafta = f"{t.isocalendar()[0]}-W{t.isocalendar()[1]:02d}"
    if not force and (t.weekday() != 0 or t.hour < 9 or db.get_setting(con, "kt_haftalik", "") == hafta):
        return {"sent": 0}
    db.set_setting(con, "kt_haftalik", hafta)
    con.commit()
    R = rules(con)
    data = haftalik_data(con, R)
    sent = 0
    try:
        from . import telegram_bot as TG
    except Exception:
        TG = None
    for kind, items in (("kurator", data["kurator"]), ("dekan", data["dekan"])):
        for it in items:
            rs = it["rows"]
            con.execute("INSERT OR REPLACE INTO kt_haftalik(user_id,hafta,tur,soni,summa,data,at) VALUES(?,?,?,?,?,?,?)",
                        (it["user_id"], hafta, kind, len(rs), sum(r["jami"] for r in rs),
                         json.dumps([{k: r[k] for k in ("sid", "fio", "guruh", "jami", "kechikkan_kun")} for r in rs], ensure_ascii=False), db.now()))
            if not TG:
                continue
            sar = "👩‍🏫 Kurator uchun haftalik kontrakt hisoboti" if kind == "kurator" else "🏛 Dekan uchun haftalik kontrakt hisoboti"
            if rs:
                matn = (f"<b>{sar}</b>\n{t.strftime('%d.%m.%Y')} holatiga qarzdorlar: {len(rs)} nafar, jami {_fmt(sum(r['jami'] for r in rs))} so‘m.\n\n"
                        + _qarz_qatorlar(rs) + "\n\nIltimos, talabalar bilan muloyim suhbatlashib, buxgalteriyaga yo‘naltiring.")
            else:
                matn = f"<b>{sar}</b>\nAjoyib! {t.strftime('%d.%m.%Y')} holatiga qarzdor talaba yo‘q. 👏"
            try:
                if TG.notify_user(con, it["user_id"], matn):
                    sent += 1
            except Exception:
                pass
    con.commit()
    return {"sent": sent, "hafta": hafta, "kurator": len(data["kurator"]), "dekan": len(data["dekan"])}


# ------------------------------------------------------------------ to‘lov qabul qilinganda talabaga xabar
def tolov_xabarlar(con) -> int:
    """Yangi kt_tolov yozuvlari (fayl, qo‘lda, jami) bo‘yicha botga ulangan talabaga shaxsiy xabar. Chek – o‘z xabari bor."""
    last = db.get_setting(con, "kt_xabar_id", "")
    mx = con.execute("SELECT COALESCE(MAX(id),0) m FROM kt_tolov").fetchone()["m"]
    if last == "":
        db.set_setting(con, "kt_xabar_id", str(mx))  # birinchi marta: eski to‘lovlar uchun xabar yuborilmaydi
        con.commit()
        return 0
    rows = con.execute("SELECT * FROM kt_tolov WHERE id>? AND id<=? AND summa>0 AND manba!='chek' ORDER BY id", (int(last or 0), mx)).fetchall()
    db.set_setting(con, "kt_xabar_id", str(mx))
    con.commit()
    if not rows:
        return 0
    try:
        from . import telegram_bot as TG
    except Exception:
        return 0
    R, n = rules(con), 0
    for p in rows:
        us = con.execute("SELECT id FROM users WHERE student_id=? AND role='talaba'", (p["student_id"],)).fetchone()
        if not us:
            continue
        t = talaba_hisob(con, p["student_id"], R)
        h = t["hisob"] if t else None
        matn = (f"✅ Kontrakt to‘lovingiz qabul qilindi: <b>{_fmt(p['summa'])} so‘m</b> ({_sana(p['sana'])}).")
        if h:
            matn += f"\nJami to‘langan: {_fmt(h['tolangan'])} so‘m · Qoldiq: {_fmt(h['jami'])} so‘m."
            if h["keyingi"]:
                matn += f"\nKeyingi to‘lov: {_fmt(h['keyingi']['qoldiq'])} so‘m, muddat {_sana(h['keyingi']['muddat'])}."
        try:
            if TG.notify_user(con, us["id"], matn):
                n += 1
        except Exception:
            pass
    return n


# ------------------------------------------------------------------ yakuniy imtihon oldidan qarzdor guruhlarga ogohlantirish
IMTIHON_DEFAULT = {"yoqilgan": True, "kun_oldin": 3, "filtr": "", "shaxsiy": True, "shablon": ""}
IMTIHON_SHABLON = ("Assalomu alaykum, aziz {guruh} guruhi talabalari! 🌿\n\n"
                   "{sana} kuni «{fan}» fanidan yakuniy imtihon bo‘lib o‘tadi. Guruhingizda kontrakt to‘lovi hali yakunlanmagan "
                   "{soni} nafar talaba bor. Hurmatli talabalar, to‘lov yakunlanmasa imtihonga kiritilmaslik ehtimoli bor – "
                   "shuning uchun imtihondan oldin buxgalteriyaga uchrashib, hisob-kitobni aniqlashtirib olishingizni so‘raymiz.\n\n"
                   "O‘z holatingizni platformadagi «Kontrakt» bo‘limida ko‘rishingiz mumkin. Sizga omad tilaymiz! 🙂\n\nHurmat bilan, buxgalteriya")
SHABLON_KALIT = ("{guruh}", "{sana}", "{fan}", "{soni}")


def _imt(R):
    return {**IMTIHON_DEFAULT, **(R.get("imtihon") or {})}


def imtihon_shablon_ai(con) -> dict:
    try:
        from . import telegram_bot as TG
        pr = ("Universitet buxgalteriyasi nomidan talabalar guruhi Telegram chatiga yuboriladigan SHABLON xat yoz (o‘zbek, lotin, 70–110 so‘z). "
              "Matnda aynan quyidagi o‘rinbosarlar bo‘lsin: {guruh} (guruh nomi), {sana} (imtihon sanasi), {fan} (fan nomi), {soni} (to‘lovi yakunlanmagan talabalar soni). "
              "Mazmuni: yaqinda yakuniy imtihon; guruhda kontrakt to‘lovi yakunlanmagan talabalar bor; to‘lov yakunlanmasa imtihonga kiritilmaslik ehtimoli borligini "
              "hurmat bilan, yumshoq tushuntir; imtihondan oldin buxgalteriyaga uchrashishni so‘ra; holatni platformadagi «Kontrakt» bo‘limida ko‘rish mumkin. "
              "QAT’IY: hech kimning ismini yozma, ayblama, qo‘rqitma, kamsitma; 'jazo', 'chetlatish', 'haydash', 'mas’uliyatsiz' so‘zlarini ishlatma. "
              "1–2 yumshoq emoji. Oxirida 'Hurmat bilan, buxgalteriya'. Faqat xat matnini qaytar.")
        t = (TG._gem(con, pr) or "").strip()
        low = t.lower()
        if all(k in t for k in SHABLON_KALIT) and 150 < len(t) < 1500 and not any(w in low for w in TAQIQ):
            return {"shablon": t, "ai": True}
    except Exception:
        pass
    return {"shablon": IMTIHON_SHABLON, "ai": False}


def imtihonlar(con, R, kun_oldin=None) -> list[dict]:
    """Yaqinlashayotgan imtihonlar (rejimi exam, vaqti belgilangan) va ulardagi qarzdor guruhlar."""
    I = _imt(R)
    kun = int(kun_oldin if kun_oldin is not None else I["kun_oldin"])
    if not con.execute("SELECT name FROM sqlite_master WHERE name='test_banks'").fetchone() or not _has_col(con, "test_banks", "opens_at"):
        return []
    now = datetime.now(timezone.utc)
    hi = now + timedelta(days=kun)
    rows = all_rows(con, R)
    qsid = {r["sid"]: r for r in rows if r["holat"] == "qarzdor"}
    tgg = {}
    if con.execute("SELECT name FROM sqlite_master WHERE name='tg_groups'").fetchone():
        for g in con.execute("SELECT chat_id, group_id FROM tg_groups WHERE active=1"):
            tgg.setdefault(g["group_id"], g["chat_id"])
    gn = {g["id"]: g["name"] for g in con.execute("SELECT id, name FROM groups_")}
    dc = "AND deleted_at IS NULL" if _has_col(con, "test_banks", "deleted_at") else ""
    mc = "AND COALESCE(mode,'exam')='exam'" if _has_col(con, "test_banks", "mode") else ""
    out = []
    for b in con.execute(f"SELECT id, title, subject, opens_at, group_ids FROM test_banks WHERE opens_at IS NOT NULL {dc} {mc}"):
        try:
            op = datetime.fromisoformat(b["opens_at"])
            op = op if op.tzinfo else op.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if not (now < op <= hi):
            continue
        f = (I.get("filtr") or "").strip().lower()
        if f and f not in f"{b['title']} {b['subject'] or ''}".lower():
            continue
        try:
            gids = json.loads(b["group_ids"]) if b["group_ids"] else []
        except ValueError:
            gids = []
        for gid in gids:
            sids = {r["id"] for r in con.execute("SELECT id FROM students WHERE group_id=?", (gid,))}
            q = [qsid[s] for s in sids if s in qsid]
            yub = bool(con.execute("SELECT 1 FROM kt_imtihon_xat WHERE bank_id=? AND group_id=?", (b["id"], gid)).fetchone())
            out.append({"bank_id": b["id"], "fan": b["subject"] or b["title"], "test": b["title"], "sana": (op + timedelta(hours=5)).strftime("%d.%m.%Y %H:%M"),
                        "group_id": gid, "guruh": gn.get(gid, "?"), "qarzdorlar": len(q), "summa": sum(r["jami"] for r in q),
                        "chat": tgg.get(gid), "yuborildi": yub, "_rows": q})
    return out


def imtihon_matn(shablon: str, x: dict) -> str:
    return (shablon or IMTIHON_SHABLON).replace("{guruh}", x["guruh"]).replace("{sana}", x["sana"]).replace("{fan}", x["fan"]).replace("{soni}", str(x["qarzdorlar"]))


def imtihon_ogoh(con, force=False) -> dict:
    """Imtihon belgilangach (kun_oldin kun ichida) qarzdori bor guruh chatiga shablon xat va qarzdorlarga shaxsiy eslatma – bir marta."""
    R = rules(con)
    I = _imt(R)
    if not I["yoqilgan"] and not force:
        return {"sent": 0, "off": True}
    t = _tz_now()
    if not force:
        last = db.get_setting(con, "kt_imt_vaqt", "")
        if t.hour < 8 or (last and (t - datetime.fromisoformat(last)).total_seconds() < 1800):
            return {"sent": 0}
        db.set_setting(con, "kt_imt_vaqt", t.isoformat())
        con.commit()
    try:
        from . import telegram_bot as TG
    except Exception:
        TG = None
    sent = dm = 0
    shablon = I.get("shablon") or IMTIHON_SHABLON
    for x in imtihonlar(con, R):
        if x["yuborildi"] or not x["qarzdorlar"]:
            continue
        ok = False
        if TG and x["chat"]:
            try:
                TG.send(con, x["chat"], imtihon_matn(shablon, x))
                ok = True
                sent += 1
            except Exception:
                pass
        if TG and I.get("shaxsiy"):
            for r in x["_rows"]:
                kalit = f"imt:{x['bank_id']}"
                if con.execute("SELECT 1 FROM kt_esl WHERE student_id=? AND kalit=?", (r["sid"], kalit)).fetchone():
                    continue
                con.execute("INSERT OR IGNORE INTO kt_esl VALUES(?,?,?)", (r["sid"], kalit, db.now()))
                us = con.execute("SELECT id FROM users WHERE student_id=? AND role='talaba'", (r["sid"],)).fetchone()
                if us:
                    try:
                        if TG.notify_user(con, us["id"], f"📚 {x['sana']} kuni «{x['fan']}» fanidan yakuniy imtihon. Kontrakt bo‘yicha to‘lanmagan summa: "
                                                          f"<b>{_fmt(r['jami'])} so‘m</b>. Imtihondan oldin buxgalteriyaga uchrashishingizni so‘raymiz."):
                            dm += 1
                    except Exception:
                        pass
        if ok:  # guruh chati keyinroq ulansa ham xat yuboriladi
            con.execute("INSERT OR IGNORE INTO kt_imtihon_xat(bank_id,group_id,soni,guruhga,at) VALUES(?,?,?,?,?)",
                        (x["bank_id"], x["group_id"], x["qarzdorlar"], 1, db.now()))
    con.commit()
    return {"sent": sent, "shaxsiy": dm}


# ------------------------------------------------------------------ rektor va yordamchisiga (super admin) avtomatik hisobot
def _davr(tur: str, t: datetime):
    d = t.date()
    if tur == "kunlik":
        a = d - timedelta(days=1)
        return a, a, a.strftime("%d.%m.%Y")
    if tur == "haftalik":
        b = d - timedelta(days=d.weekday() + 1)
        a = b - timedelta(days=6)
        return a, b, f"{a.strftime('%d.%m')}–{b.strftime('%d.%m.%Y')}"
    b = d.replace(day=1) - timedelta(days=1)
    a = b.replace(day=1)
    return a, b, b.strftime("%m.%Y")


def hisobot_data(con, R, a: date, b: date) -> dict:
    rows = all_rows(con, R)
    sv = svod(rows)["jami"]
    pays = [dict(p) for p in con.execute("SELECT sana, summa, manba FROM kt_tolov WHERE yil=? AND sana>=? AND sana<=?", (R["yil"], a.isoformat(), b.isoformat()))]
    span = (b - a).days + 1
    pa, pb = a - timedelta(days=span), a - timedelta(days=1)
    prev = con.execute("SELECT COALESCE(SUM(summa),0) s FROM kt_tolov WHERE yil=? AND summa>0 AND sana>=? AND sana<=?", (R["yil"], pa.isoformat(), pb.isoformat())).fetchone()["s"]
    fak = sorted(svod(rows)["fakultet"], key=lambda x: x["yigish_foizi"])
    return {"kirim": sum(p["summa"] for p in pays if p["summa"] > 0), "soni": sum(1 for p in pays if p["summa"] > 0), "oldingi": prev,
            "qaytarildi": -sum(p["summa"] for p in pays if p["summa"] < 0), "yigish": sv["yigish_foizi"], "tolangan": sv["tolangan"],
            "tolanishi_kerak": sv["tolanishi_kerak"], "muddati_otgan": sv["muddati_otgan"], "penya": sv["penya"], "qarzdorlar": sv["qarzdorlar"],
            "talabalar": sv["soni"], "past_fakultet": [{"nomi": f["nomi"], "foiz": f["yigish_foizi"]} for f in fak[:3]],
            "cheklar": con.execute("SELECT COUNT(*) c FROM kt_chek WHERE holat='yangi'").fetchone()["c"],
            "qaytarish": con.execute("SELECT COUNT(*) c FROM kt_qaytarish WHERE holat='yangi'").fetchone()["c"]}


def hisobot_matn(tur: str, nom: str, d: dict) -> str:
    T = {"kunlik": "Kunlik", "haftalik": "Haftalik", "oylik": "Oylik"}[tur]
    ch = f" ({'+' if d['kirim'] >= d['oldingi'] else ''}{round((d['kirim'] - d['oldingi']) / d['oldingi'] * 100)}% oldingi davrga nisbatan)" if d["oldingi"] else ""
    s = [f"📊 <b>{T} kontrakt hisoboti · {nom}</b>",
         f"💵 Tushum: <b>{_fmt(d['kirim'])} so‘m</b> ({d['soni']} ta to‘lov){ch}",
         f"📈 Yig‘ilgan: {round(d['yigish'] * 100, 1)}% ({_fmt(d['tolangan'])} / {_fmt(d['tolanishi_kerak'])} so‘m)",
         f"⚠️ Qarzdorlar: {d['qarzdorlar']} / {d['talabalar']} talaba · muddati o‘tgan {_fmt(d['muddati_otgan'])} so‘m · penya {_fmt(d['penya'])} so‘m"]
    if d["qaytarildi"]:
        s.append(f"↩ Qaytarildi: {_fmt(d['qaytarildi'])} so‘m")
    if d["past_fakultet"]:
        s.append("📉 Eng past yig‘ish: " + "; ".join(f"{x['nomi']} {round(x['foiz'] * 100)}%" for x in d["past_fakultet"]))
    if d["cheklar"] or d["qaytarish"]:
        s.append(f"🧾 Kutilayotgan: {d['cheklar']} ta chek, {d['qaytarish']} ta qaytarish so‘rovi")
    return "\n".join(s)


def hisobot_oluvchilar(con, R) -> list[int]:
    ids = {r["id"] for r in con.execute("SELECT id FROM users WHERE role='admin' AND active=1")}
    ids |= {int(x) for x in (R.get("hisobot_oluvchilar") or []) if str(x).isdigit()}
    return sorted(ids)


def hisobot_yarat(con, tur: str, t: datetime | None = None, yubor: bool = True) -> dict | None:
    t = t or _tz_now()
    R = rules(con)
    a, b, nom = _davr(tur, t)
    ex = con.execute("SELECT * FROM kt_hisobot WHERE tur=? AND davr=?", (tur, nom)).fetchone()
    if ex:
        return dict(ex)
    d = hisobot_data(con, R, a, b)
    matn = hisobot_matn(tur, nom, d)
    hid = con.execute("INSERT INTO kt_hisobot(tur,davr,matn,data,at) VALUES(?,?,?,?,?)", (tur, nom, matn, json.dumps(d, ensure_ascii=False), db.now())).lastrowid
    con.commit()
    n = 0
    if yubor:
        try:
            from . import telegram_bot as TG
            for uid in hisobot_oluvchilar(con, R):
                try:
                    if TG.notify_user(con, uid, matn):
                        n += 1
                except Exception:
                    pass
        except Exception:
            pass
        con.execute("UPDATE kt_hisobot SET yuborildi=? WHERE id=?", (n, hid))
        con.commit()
    return dict(con.execute("SELECT * FROM kt_hisobot WHERE id=?", (hid,)).fetchone())


def rahbar_hisobot(con) -> dict:
    """Har kuni 08:00 dan keyin – kunlik; dushanba – haftalik; oyning 1-kuni – oylik (super adminlarga)."""
    t = _tz_now()
    if t.hour < 8:
        return {}
    out = {"kunlik": hisobot_yarat(con, "kunlik", t)["id"]}
    if t.weekday() == 0:
        out["haftalik"] = hisobot_yarat(con, "haftalik", t)["id"]
    if t.day == 1:
        out["oylik"] = hisobot_yarat(con, "oylik", t)["id"]
    return out


# ------------------------------------------------------------------ API
def register(app, M):
    role, get_con, current_user = M.role, M.get_con, M.current_user

    def kcon(con=Depends(get_con)):
        ensure(con)
        return con

    def ip(request: Request):
        return request.client.host if request.client else "-"

    def roles_of(con, u) -> dict:
        return {r["rol"]: r["faculty_id"] for r in con.execute("SELECT rol, faculty_id FROM kt_rol WHERE user_id=?", (u["id"],))}

    def is_bux(con, u) -> bool:
        if u["role"] != "rahbariyat":
            return False
        rs = roles_of(con, u)
        if "buxgalter" in rs:
            return True
        if "dekan" in rs or "registrator" in rs:
            return False
        return not con.execute("SELECT 1 FROM kt_rol WHERE rol='buxgalter' LIMIT 1").fetchone()  # buxgalter hali yo‘q

    def scope(con, u):
        """None – hamma; son – faqat shu fakultet (dekan)."""
        if u["role"] == "rahbariyat":
            rs = roles_of(con, u)
            if "dekan" in rs and "buxgalter" not in rs and "registrator" not in rs:
                return rs["dekan"] or -1
        return None

    def view(u=Depends(role("rahbariyat", "admin"))):
        return u  # rahbariyat, buxgalteriya, registrator ofisi, dekan (o‘z fakulteti) va administrator ko‘radi

    def bux(u=Depends(role("rahbariyat")), con=Depends(kcon)):
        if not is_bux(con, u):
            raise HTTPException(403, "Bu amal faqat buxgalteriya uchun")
        return u

    def scoped_rows(con, u, R):
        rows = all_rows(con, R)
        f = scope(con, u)
        return rows if f is None else [r for r in rows if r["fid"] == f]

    def check_sid(con, u, sid):
        f = scope(con, u)
        if f is not None:
            r = con.execute("SELECT g.faculty_id FROM students s LEFT JOIN groups_ g ON g.id=s.group_id WHERE s.id=?", (sid,)).fetchone()
            if not r or r["faculty_id"] != f:
                raise HTTPException(403, "Bu talaba sizning fakultetingizda emas")

    def lazy(con):
        for fn in (tg_eslatma, tg_haftalik, tolov_xabarlar, imtihon_ogoh, rahbar_hisobot):
            try:
                fn(con)
            except Exception:
                pass

    def public_rules(R):
        return {k: R[k] for k in ("yil", "chegirmalar", "chegirma_shakllar", "rejalar", "penya", "namuna_tasdiq", "shartlar", "imtiyozlar")}

    # ---------- rollar: buxgalteriya, registrator ofisi, dekan
    ROL_N = {"buxgalter": "Buxgalteriya", "registrator": "Registrator ofisi", "dekan": "Dekan"}

    @app.get("/api/kontrakt/rol", tags=["Kontrakt"])
    def kt_role(u=Depends(current_user), con=Depends(kcon)):
        rs = roles_of(con, u) if u["role"] == "rahbariyat" else {}
        nom = "buxgalter" if "buxgalter" in rs else "registrator" if "registrator" in rs else "dekan" if "dekan" in rs else ""
        f = scope(con, u) if u["role"] == "rahbariyat" else None
        fn = con.execute("SELECT name FROM faculties WHERE id=?", (f,)).fetchone() if f else None
        return {"buxgalter": is_bux(con, u), "korish": u["role"] in ("rahbariyat", "admin"), "rol": nom, "rol_nomi": ROL_N.get(nom, ""),
                "fakultet": fn["name"] if fn else None, "rollar": list(rs),
                "belgilangan": bool(con.execute("SELECT 1 FROM kt_rol WHERE rol='buxgalter' LIMIT 1").fetchone()),
                "rol_boshqaruv": u["role"] == "admin" or "registrator" in rs or is_bux(con, u)}

    @app.get("/api/kontrakt/rollar", tags=["Kontrakt"])
    def kt_roles_list(u=Depends(role("admin", "rahbariyat")), con=Depends(kcon)):
        rows = con.execute("""SELECT u.id, u.login, u.full_name, u.active, group_concat(k.rol) rollar, max(f.name) fakultet FROM users u
                              LEFT JOIN kt_rol k ON k.user_id=u.id LEFT JOIN faculties f ON f.id=k.faculty_id
                              WHERE u.role='rahbariyat' GROUP BY u.id ORDER BY rollar IS NULL, u.full_name""").fetchall()
        facs = [dict(r) for r in con.execute("SELECT id, name FROM faculties ORDER BY name")]
        return {"users": [{**dict(r), "rollar": (r["rollar"] or "").split(",") if r["rollar"] else []} for r in rows], "fakultetlar": facs}

    @app.post("/api/kontrakt/rollar", tags=["Kontrakt"])
    def kt_roles_add(body: BuxIn, request: Request, u=Depends(role("admin", "rahbariyat")), con=Depends(kcon)):
        rol = body.rol or "buxgalter"
        if rol not in ROL_N:
            raise HTTPException(400, "Rol noto‘g‘ri")
        if u["role"] == "rahbariyat":
            rs = roles_of(con, u)
            ok = (rol == "dekan" and "registrator" in rs) or (rol == "buxgalter" and is_bux(con, u))
            if not ok:
                raise HTTPException(403, "Bu rolni administrator (dekanni – registrator ofisi ham) belgilaydi")
        if rol == "dekan" and not body.faculty_id:
            raise HTTPException(400, "Dekan uchun fakultetni tanlang")
        uid = body.user_id
        if not uid:
            login = (body.login or "").strip()
            if not re.fullmatch(r"[A-Za-z0-9_.-]{3,40}", login):
                raise HTTPException(400, "Login 3–40 belgi: lotin harflari, raqam, _ . -")
            if con.execute("SELECT 1 FROM users WHERE login=?", (login,)).fetchone():
                raise HTTPException(400, "Bu login band")
            err = SEC.password_ok(body.password or "")
            if err:
                raise HTTPException(400, err)
            uid = con.execute("INSERT INTO users(login,password_hash,role,full_name,active,created_at) VALUES(?,?,?,?,1,?)",
                              (login, SEC.hash_password(body.password), "rahbariyat", (body.full_name or ROL_N[rol])[:120], db.now())).lastrowid
        r = con.execute("SELECT role FROM users WHERE id=?", (uid,)).fetchone()
        if not r or r["role"] != "rahbariyat":
            raise HTTPException(400, "Bu rol rahbariyat (xodim) hisobiga beriladi")
        con.execute("INSERT INTO kt_rol(user_id,rol,faculty_id,added_by,at) VALUES(?,?,?,?,?) ON CONFLICT(user_id,rol) DO UPDATE SET faculty_id=excluded.faculty_id",
                    (uid, rol, body.faculty_id if rol == "dekan" else None, u["id"], db.now()))
        con.commit()
        SEC.audit(con, u, "kontrakt_rol_berildi", {"user_id": uid, "rol": rol, "fakultet": body.faculty_id}, ip(request))
        return {"ok": True, "user_id": uid}

    @app.delete("/api/kontrakt/rollar/{uid}/{rol}", tags=["Kontrakt"])
    def kt_roles_del(uid: int, rol: str, request: Request, u=Depends(role("admin", "rahbariyat")), con=Depends(kcon)):
        if u["role"] == "rahbariyat":
            rs = roles_of(con, u)
            if not ((rol == "dekan" and "registrator" in rs) or (rol == "buxgalter" and is_bux(con, u))):
                raise HTTPException(403, "Bu rolni administrator olib tashlaydi")
        con.execute("DELETE FROM kt_rol WHERE user_id=? AND rol=?", (uid, rol))
        con.commit()
        SEC.audit(con, u, "kontrakt_rol_olindi", {"user_id": uid, "rol": rol}, ip(request))
        return {"ok": True}

    # ---------- talaba
    @app.get("/api/kontrakt/me", tags=["Kontrakt"])
    def kt_me(u=Depends(role("talaba")), con=Depends(kcon)):
        lazy(con)
        R = rules(con)
        sid = u["student_id"]
        info = _student_info(con, sid) if sid else {}
        t = talaba_hisob(con, sid, R) if sid else None
        base = (t and t["hisob"]["summa"]) or narx(con, R["yil"], info.get("direction"), norm_shakl(info.get("edu_form")))
        shakl = (t and t["shartnoma"].get("shakl")) or norm_shakl(info.get("edu_form"))
        today = date.today()
        esl = [e for e in eslatmalar_one(t, today, R)] if t else []
        cheks = [dict(r) for r in con.execute("""SELECT id, summa, sana, izoh, fname, mime, holat, javob, created_at, reviewed_at FROM kt_chek
                                                 WHERE student_id=? ORDER BY id DESC LIMIT 30""", (sid,))] if sid else []
        return {"bor": bool(t), "talaba": info, "qoidalar": public_rules(R), "rekvizit": db.get_setting(con, "pay_details", ""),
                "yangilangan": db.get_setting(con, "kt_oxirgi_yuklash", ""), "bugun": today.isoformat(), "eslatmalar": esl,
                "cheklar": cheks, "variantlar": variantlar(base, R, shakl) if base else [], **(t or {})}

    @app.post("/api/kontrakt/chek", tags=["Kontrakt"])
    async def kt_check_up(request: Request, file: UploadFile = File(...), summa: str = Form(""), sana: str = Form(""), izoh: str = Form(""), asl_hash: str = Form(""),
                          u=Depends(role("talaba")), con=Depends(kcon)):
        if not u["student_id"]:
            raise HTTPException(400, "Hisobingiz talaba ro‘yxatiga bog‘lanmagan")
        data = await file.read()
        mime = (file.content_type or "").lower()
        if mime == "image/jpg":
            mime = "image/jpeg"
        if mime not in CHEK_MIME:
            raise HTTPException(400, "Chek rasm (JPG, PNG, WEBP, HEIC) yoki PDF bo‘lishi kerak")
        if not data or len(data) > CHEK_MAX:
            raise HTTPException(400, "Fayl hajmi 8 MB dan oshmasligi kerak")
        if mime == "application/pdf" and not data.startswith(b"%PDF"):
            raise HTTPException(400, "PDF fayl buzilgan")
        if con.execute("SELECT COUNT(*) c FROM kt_chek WHERE student_id=? AND created_at>?", (u["student_id"], (datetime.now(timezone.utc) - timedelta(days=1)).isoformat())).fetchone()["c"] >= 10:
            raise HTTPException(429, "Bir kunda 10 tadan ortiq chek yuklab bo‘lmaydi")
        R = rules(con)
        hsh = hashlib.sha256(data).hexdigest()
        asl = re.sub(r"[^0-9a-f]", "", (asl_hash or "").lower())[:64] or None
        TAKROR = "Bu chek avval yuklangan. Bir chekni ikki marta yuklab bo‘lmaydi – iltimos, buxgalteriyaga uchrashing."
        if con.execute("SELECT 1 FROM kt_chek WHERE holat!='rad' AND (hash=? OR (? IS NOT NULL AND asl_hash=?))", (hsh, asl, asl)).fetchone():
            raise HTTPException(409, TAKROR)
        s_, a_ = pdate(sana), num(summa)
        if s_ and a_ and con.execute("SELECT 1 FROM kt_chek WHERE student_id=? AND holat!='rad' AND sana=? AND summa=?", (u["student_id"], s_, a_)).fetchone():
            raise HTTPException(409, "Shu sana va summadagi chek avval yuborilgan. Agar bu boshqa to‘lov bo‘lsa, buxgalteriyaga uchrashing.")
        cid = con.execute("""INSERT INTO kt_chek(student_id,user_id,yil,summa,sana,izoh,fname,mime,data,size,created_at,hash,asl_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                          (u["student_id"], u["id"], R["yil"], a_, s_, izoh[:300] or None, (file.filename or "chek")[:120], mime,
                           data, len(data), db.now(), hsh, asl)).lastrowid
        con.commit()
        SEC.audit(con, u, "kontrakt_chek_yuklandi", {"id": cid, "summa": num(summa)}, ip(request))
        return {"id": cid, "holat": "yangi"}

    @app.delete("/api/kontrakt/chek/{cid}", tags=["Kontrakt"])
    def kt_check_del(cid: int, u=Depends(role("talaba")), con=Depends(kcon)):
        r = con.execute("SELECT * FROM kt_chek WHERE id=? AND student_id=?", (cid, u["student_id"])).fetchone()
        if not r or r["holat"] != "yangi":
            raise HTTPException(400, "Faqat ko‘rib chiqilmagan chekni o‘chirish mumkin")
        con.execute("DELETE FROM kt_chek WHERE id=?", (cid,))
        con.commit()
        return {"ok": True}

    def _chek_row(con, cid, u):
        r = con.execute(CHEK_SQL + " WHERE c.id=?", (cid,)).fetchone()
        if not r:
            raise HTTPException(404, "Chek topilmadi")
        if u["role"] == "talaba" and r["student_id"] != u["student_id"]:
            raise HTTPException(403, "Ruxsat yo‘q")
        if u["role"] not in ("talaba", "rahbariyat", "admin"):
            raise HTTPException(403, "Ruxsat yo‘q")
        if u["role"] == "rahbariyat":
            check_sid(con, u, r["student_id"])
        return dict(r)

    @app.get("/api/kontrakt/chek/{cid}/fayl", tags=["Kontrakt"])
    def kt_check_file(cid: int, dl: int = 0, u=Depends(current_user), con=Depends(kcon)):
        r = _chek_row(con, cid, u)
        name = f"chek_{cid}.{_ext(r['mime'], r.get('fname'))}"
        return Response(r["data"], media_type=r["mime"],
                        headers={"Content-Disposition": f'{"attachment" if dl else "inline"}; filename="{name}"', "Cache-Control": "private, no-store"})

    @app.get("/api/kontrakt/chek/{cid}/pdf", tags=["Kontrakt"])
    def kt_check_pdf(cid: int, u=Depends(view), con=Depends(kcon)):
        r = _chek_row(con, cid, u)
        return Response(chek_pdf(r), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="chek_{cid}.pdf"'})

    # ---------- buxgalteriya: cheklar
    @app.get("/api/kontrakt/cheklar", tags=["Kontrakt"])
    def kt_checks(holat: str = "", kun: str = "", q: str = "", u=Depends(view), con=Depends(kcon)):
        w, a = [], []
        if holat:
            w.append("c.holat=?"); a.append(holat)
        if kun:
            w.append("substr(datetime(c.created_at, '+5 hours'),1,10)=?"); a.append(kun)
        f = scope(con, u)
        if f is not None:
            w.append("g.faculty_id=?"); a.append(f)
        sql = CHEK_SQL.replace("SELECT c.*", "SELECT c.id,c.student_id,c.summa,c.sana,c.izoh,c.fname,c.mime,c.size,c.holat,c.javob,c.tolov_id,c.ai,c.created_at,c.reviewed_at,c.yuklandi")
        rows = [dict(r) for r in con.execute(sql + (" WHERE " + " AND ".join(w) if w else "") + " ORDER BY c.id DESC LIMIT 500", a)]
        if q:
            ql = q.lower()
            rows = [r for r in rows if ql in (r["fio"] or "").lower() or ql in (r["guruh"] or "").lower()]
        cnt = {r["holat"]: r["c"] for r in con.execute("SELECT holat, COUNT(*) c FROM kt_chek GROUP BY holat")}
        kunlar = [r["k"] for r in con.execute("SELECT DISTINCT substr(datetime(created_at,'+5 hours'),1,10) k FROM kt_chek ORDER BY k DESC LIMIT 60")]
        return {"rows": rows, "soni": cnt, "kunlar": kunlar, "buxgalter": is_bux(con, u)}

    @app.put("/api/kontrakt/chek/{cid}/ai", tags=["Kontrakt"])
    def kt_check_ai(cid: int, body: dict, u=Depends(view), con=Depends(kcon)):
        doc = re.sub(r"\s+", "", str(body.get("hujjat") or ""))
        if len(doc) >= 6:  # bir xil tranzaksiya raqami boshqa chekda ham bo‘lsa – takror
            for o in con.execute("SELECT id, ai FROM kt_chek WHERE id!=? AND holat!='rad' AND ai IS NOT NULL", (cid,)):
                try:
                    od = re.sub(r"\s+", "", str(json.loads(o["ai"]).get("hujjat") or ""))
                except ValueError:
                    continue
                if od == doc:
                    body["takror"] = o["id"]
                    body["ogohlantirish"] = (f"Takror chek: tranzaksiya raqami #{o['id']} chekdagi bilan bir xil. " + str(body.get("ogohlantirish") or "")).strip()
                    break
        s = json.dumps(body, ensure_ascii=False)[:4000]
        con.execute("UPDATE kt_chek SET ai=? WHERE id=?", (s, cid))
        con.commit()
        return {"ok": True}

    @app.post("/api/kontrakt/chek/{cid}/qaror", tags=["Kontrakt"])
    def kt_check_decide(cid: int, body: ChekQaror, request: Request, u=Depends(bux), con=Depends(kcon)):
        r = con.execute("SELECT * FROM kt_chek WHERE id=?", (cid,)).fetchone()
        if not r:
            raise HTTPException(404, "Chek topilmadi")
        if r["holat"] != "yangi":
            raise HTTPException(400, "Chek allaqachon ko‘rib chiqilgan")
        if body.holat not in ("qabul", "rad"):
            raise HTTPException(400, "Qaror: qabul yoki rad")
        pid = None
        if body.holat == "qabul" and r["ai"] and '"takror"' in r["ai"]:
            raise HTTPException(409, "Bu chek boshqa chek bilan bir xil (takror) – qabul qilib bo‘lmaydi")
        if body.holat == "qabul":
            s, amt = pdate(body.sana or r["sana"] or ""), body.summa or r["summa"]
            if not s or not amt:
                raise HTTPException(400, "Qabul qilish uchun to‘lov sanasi va summasi kerak")
            if not con.execute("SELECT 1 FROM kt_shartnoma WHERE student_id=? AND yil=?", (r["student_id"], r["yil"])).fetchone():
                con.execute("INSERT INTO kt_shartnoma(student_id,yil,imtiyoz,updated_at) VALUES(?,?,0,?)", (r["student_id"], r["yil"], db.now()))
            pid = con.execute("INSERT INTO kt_tolov(student_id,yil,sana,summa,hujjat,manba,by_user,created_at) VALUES(?,?,?,?,?,?,?,?)",
                              (r["student_id"], r["yil"], s, int(amt), (body.hujjat or f"chek-{cid}")[:60], "chek", u["id"], db.now())).lastrowid
        elif not body.javob.strip():
            raise HTTPException(400, "Rad etish sababini yozing")
        con.execute("UPDATE kt_chek SET holat=?, javob=?, tolov_id=?, reviewed_by=?, reviewed_at=? WHERE id=?",
                    (body.holat, body.javob[:300] or None, pid, u["id"], db.now(), cid))
        con.commit()
        SEC.audit(con, u, "kontrakt_chek_" + body.holat, {"id": cid}, ip(request))
        try:  # talabaga Telegram orqali xabar
            from . import telegram_bot as TG
            l = con.execute("SELECT chat_id FROM tg_links WHERE user_id=?", (r["user_id"],)).fetchone()
            if l:
                TG.send(con, l["chat_id"], "✅ To‘lov chekingiz qabul qilindi, kontrakt ma’lumotingiz yangilandi." if body.holat == "qabul"
                        else "❌ To‘lov chekingiz rad etildi: " + body.javob[:200])
        except Exception:
            pass
        return {"ok": True, "tolov_id": pid}

    @app.get("/api/kontrakt/cheklar/kunlik", tags=["Kontrakt"])
    def kt_checks_day(request: Request, kun: str = "", tur: str = "zip", u=Depends(view), con=Depends(kcon)):
        kun = kun or _tz_now().date().isoformat()
        f = scope(con, u)
        rows = [dict(r) for r in con.execute(CHEK_SQL + " WHERE substr(datetime(c.created_at,'+5 hours'),1,10)=?" + (" AND g.faculty_id=?" if f is not None else "") + " ORDER BY c.id",
                                             (kun,) + ((f,) if f is not None else ()))]
        if not rows:
            raise HTTPException(404, "Bu kunda chek yuklanmagan")
        SEC.audit(con, u, "kontrakt_cheklar_yuklab_olindi", {"kun": kun, "soni": len(rows), "tur": tur}, ip(request))
        if tur == "excel":
            return Response(cheklar_excel(rows), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            headers={"Content-Disposition": f'attachment; filename="cheklar_{kun}.xlsx"'})
        if tur == "pdf":
            pages = [{"lines": _chek_lines(r), "jpeg": r["data"] if r["mime"] == "image/jpeg" else None} for r in rows]
            return Response(pdf_pages(pages), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="cheklar_{kun}.pdf"'})
        con.execute(f"UPDATE kt_chek SET yuklandi=1 WHERE id IN ({','.join('?' * len(rows))})", [r["id"] for r in rows])
        con.commit()
        return Response(kunlik_zip(rows, kun), media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="cheklar_{kun}.zip"'})

    @app.get("/api/kontrakt/ai-ulanish", tags=["Kontrakt"])
    def kt_ai(u=Depends(view), con=Depends(kcon)):
        key = db.get_setting(con, "gemini_key", "") or ""
        if not key:
            raise HTTPException(400, "Sun’iy intellekt hali ulanmagan (administrator sozlaydi)")
        return {"key": key, "model": db.get_setting(con, "gemini_model", "") or "models/gemini-2.5-flash",
                "mode": db.get_setting(con, "gemini_auth", "") or "h", "rekvizit": db.get_setting(con, "pay_details", "")}

    # ---------- qoidalar, narxlar
    @app.get("/api/kontrakt/qoidalar", tags=["Kontrakt"])
    def kt_rules(u=Depends(view), con=Depends(kcon)):
        return {"qoidalar": rules(con), "rekvizit": db.get_setting(con, "pay_details", ""), "buxgalter": is_bux(con, u)}

    @app.put("/api/kontrakt/qoidalar", tags=["Kontrakt"])
    def kt_rules_put(body: RulesIn, request: Request, u=Depends(bux), con=Depends(kcon)):
        q = body.qoidalar
        R = rules(con)
        for k, v in q.items():
            if k in DEFAULT_RULES:
                R[k] = v
        p = R["penya"]
        try:
            p["kunlik_foiz"] = max(0.0, min(5.0, float(p.get("kunlik_foiz") or 0)))
            p["max_foiz"] = max(0.0, min(100.0, float(p.get("max_foiz") or 0)))
            p["imtiyozli_kun"] = max(0, min(365, int(p.get("imtiyozli_kun") or 0)))
            for c in R["chegirmalar"]:
                c["foiz"] = float(c["foiz"])
                _d(c["muddat"])
            for plan in R["rejalar"].values():
                for x in plan:
                    _d(x["muddat"])
                    x["ulush"] = float(x["ulush"])
            R["imtiyozlar"] = [{"nomi": str(x["nomi"])[:80], "foiz": float(x.get("foiz") or 0), "summa": int(x.get("summa") or 0)}
                               for x in R.get("imtiyozlar", []) if str(x.get("nomi") or "").strip()]
            R["qarz_darajalari"] = [{"nomi": str(x["nomi"])[:40], "kun": int(x["kun"])} for x in R.get("qarz_darajalari", [])]
        except (ValueError, KeyError, TypeError):
            raise HTTPException(400, "Qoidalarda sana (YYYY-MM-DD) yoki son noto‘g‘ri")
        if "rekvizit" in q:
            db.set_setting(con, "pay_details", str(q["rekvizit"])[:2000])
        db.set_setting(con, "kt_qoidalar", json.dumps(R, ensure_ascii=False))
        con.commit()
        SEC.audit(con, u, "kontrakt_qoidalar", {"penya": R["penya"]}, ip(request))
        return {"qoidalar": R}

    @app.get("/api/kontrakt/narxlar", tags=["Kontrakt"])
    def kt_prices(u=Depends(current_user), con=Depends(kcon)):
        R = rules(con)
        rows = [dict(r) for r in con.execute("SELECT * FROM kt_narx WHERE yil=? ORDER BY rowid", (R["yil"],))]
        table = {}
        for r in rows:
            table.setdefault(r["yonalish"], {})[r["shakl"]] = r["summa"]
        return {"yil": R["yil"], "shakllar": SHAKLLAR, "chegirmalar": R["chegirmalar"], "chegirma_shakllar": R["chegirma_shakllar"],
                "jadval": [{"yonalish": k, **v} for k, v in table.items()]}

    @app.put("/api/kontrakt/narxlar", tags=["Kontrakt"])
    def kt_price_put(body: NarxIn, request: Request, u=Depends(bux), con=Depends(kcon)):
        if body.shakl not in SHAKLLAR or not body.yonalish.strip():
            raise HTTPException(400, "Yo‘nalish yoki ta’lim shakli noto‘g‘ri")
        if body.summa:
            con.execute("INSERT INTO kt_narx VALUES(?,?,?,?) ON CONFLICT(yil,yonalish,shakl) DO UPDATE SET summa=excluded.summa",
                        (body.yil, body.yonalish.strip()[:120], body.shakl, int(body.summa)))
        else:
            con.execute("DELETE FROM kt_narx WHERE yil=? AND yonalish=? AND shakl=?", (body.yil, body.yonalish, body.shakl))
        con.commit()
        SEC.audit(con, u, "kontrakt_narx", body.model_dump(), ip(request))
        return {"ok": True}

    # ---------- yuklash
    @app.get("/api/kontrakt/shablon", tags=["Kontrakt"])
    def kt_template(u=Depends(view)):
        return Response(shablon_xlsx(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="kontrakt_shablon.xlsx"'})

    @app.post("/api/kontrakt/yuklash", tags=["Kontrakt"])
    async def kt_upload(request: Request, file: UploadFile = File(...), turi: str = "auto", u=Depends(bux), con=Depends(kcon)):
        data = await file.read()
        if turi not in ("auto", "shartnoma", "tolov"):
            raise HTTPException(400, "Fayl turi noto‘g‘ri")
        try:
            res = import_file(con, file.filename or "fayl.xlsx", data, u["id"], rules(con), turi)
        except ValueError as e:
            raise HTTPException(400, str(e))
        SEC.audit(con, u, "kontrakt_yuklandi", {k: res[k] for k in ("turi", "qator", "topildi", "tolovlar")}, ip(request))
        try:
            res["xabar_yuborildi"] = tolov_xabarlar(con)
        except Exception:
            pass
        return res

    @app.get("/api/kontrakt/yuklashlar", tags=["Kontrakt"])
    def kt_uploads(u=Depends(view), con=Depends(kcon)):
        rs = con.execute("""SELECT y.*, us.full_name by_name FROM kt_yuklash y LEFT JOIN users us ON us.id=y.by_user
                            ORDER BY y.id DESC LIMIT 30""").fetchall()
        return [{**dict(r), "topilmadi": json.loads(r["topilmadi"] or "[]")} for r in rs]

    # ---------- ro‘yxat va panel
    @app.get("/api/kontrakt/royxat", tags=["Kontrakt"])
    def kt_list(q: str = "", holat: str = "", fakultet: str = "", kurs: str = "", guruh: str = "", daraja_: str = "", xavf_: str = "",
                yonalish: str = "", kafedra: str = "", u=Depends(view), con=Depends(kcon)):
        lazy(con)
        R = rules(con)
        rows = scoped_rows(con, u, R)
        sv = svod(rows)
        f = rows
        if q:
            ql = q.lower()
            f = [r for r in f if ql in (r["fio"] or "").lower() or ql in (r["shartnoma_no"] or "").lower() or ql in (r["guruh"] or "").lower()]
        for key, val in (("holat", holat), ("fakultet", fakultet), ("kurs", kurs), ("guruh", guruh), ("daraja", daraja_),
                         ("yonalish", yonalish), ("kafedra", kafedra)):
            if val:
                f = [r for r in f if str(r[key] or "—") == val]
        if xavf_:
            lo, hi = {"yuqori": (60, 101), "orta": (30, 60), "past": (0, 30)}.get(xavf_, (0, 101))
            f = [r for r in f if lo <= r["xavf"] < hi]
        f.sort(key=lambda r: (-r["jami"] if r["holat"] == "qarzdor" else 0, -r["muddati_otgan"], r["fio"] or ""))
        last = db.get_setting(con, "kt_oxirgi_yuklash", "")
        stale = (not last) or (datetime.now(timezone.utc) - datetime.fromisoformat(last)).days >= 2
        guruh_past = sorted((x for x in sv["guruh"] if x["soni"] >= 3), key=lambda x: x["yigish_foizi"])[:5]
        return {"yil": R["yil"], "svod": sv, "rows": f[:3000], "jami_soni": len(f), "namuna_tasdiq": R["namuna_tasdiq"],
                "yangilangan": last, "eski": stale, "prognoz": prognoz(con, R), "darajalar": R["qarz_darajalari"],
                "cheklar_yangi": con.execute("SELECT COUNT(*) c FROM kt_chek WHERE holat='yangi'").fetchone()["c"],
                "guruh_past": guruh_past, "buxgalter": is_bux(con, u)}

    @app.get("/api/kontrakt/eksport", tags=["Kontrakt"])
    def kt_export(request: Request, holat: str = "", u=Depends(view), con=Depends(kcon)):
        rows = scoped_rows(con, u, rules(con))
        if holat:
            rows = [r for r in rows if r["holat"] == holat]
        SEC.audit(con, u, "kontrakt_eksport", {"soni": len(rows)}, ip(request))
        return Response(eksport_xlsx(rows), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="kontrakt_{holat or "holati"}.xlsx"'})

    @app.get("/api/kontrakt/talaba/{sid}", tags=["Kontrakt"])
    def kt_student(sid: int, u=Depends(view), con=Depends(kcon)):
        check_sid(con, u, sid)
        R = rules(con)
        t = talaba_hisob(con, sid, R)
        if not t:
            raise HTTPException(404, "Kontrakt topilmadi")
        cheks = [dict(r) for r in con.execute("SELECT id, summa, sana, holat, javob, created_at FROM kt_chek WHERE student_id=? ORDER BY id DESC", (sid,))]
        return {**t, "talaba": _student_info(con, sid), "qoidalar": public_rules(R), "cheklar": cheks,
                "xavf": xavf(t["hisob"], date.today()), "daraja": daraja(t["hisob"], R), "buxgalter": is_bux(con, u)}

    @app.patch("/api/kontrakt/talaba/{sid}", tags=["Kontrakt"])
    def kt_student_patch(sid: int, body: ShartnomaPatch, request: Request, u=Depends(bux), con=Depends(kcon)):
        R = rules(con)
        ex = con.execute("SELECT id FROM kt_shartnoma WHERE student_id=? AND yil=?", (sid, R["yil"])).fetchone()
        if not ex:
            raise HTTPException(404, "Kontrakt topilmadi")
        d = body.model_dump(exclude_unset=True)
        auto = d.pop("chegirma_auto", False)
        if "reja" in d and d["reja"] not in ("toliq", "2", "4", None):
            raise HTTPException(400, "To‘lov turi: toliq, 2 yoki 4")
        if "shakl" in d:
            d["shakl"] = norm_shakl(d["shakl"])
        if "toifa" in d:
            d["toifa"] = norm_toifa(d["toifa"])
        if "stipendiya" in d:
            d["stipendiya"] = norm_stip(d["stipendiya"])
        if auto:
            d["chegirma_foiz"] = None
        old = dict(con.execute("SELECT * FROM kt_shartnoma WHERE id=?", (ex["id"],)).fetchone())
        if d:
            con.execute(f"UPDATE kt_shartnoma SET {', '.join(k + '=?' for k in d)}, updated_at=? WHERE id=?", (*d.values(), db.now(), ex["id"]))
            con.commit()
        SEC.audit(con, u, "kontrakt_tahrir", {"sid": sid, "oldin": {k: old.get(k) for k in d}, "keyin": d}, ip(request))
        return talaba_hisob(con, sid, R)

    @app.post("/api/kontrakt/talaba/{sid}/tolov", tags=["Kontrakt"])
    def kt_pay_add(sid: int, body: TolovIn, request: Request, u=Depends(bux), con=Depends(kcon)):
        R = rules(con)
        s = pdate(body.sana)
        if not s or not body.summa:
            raise HTTPException(400, "Sana va summa kerak")
        if not con.execute("SELECT 1 FROM kt_shartnoma WHERE student_id=? AND yil=?", (sid, R["yil"])).fetchone():
            raise HTTPException(404, "Kontrakt topilmadi")
        con.execute("INSERT INTO kt_tolov(student_id,yil,sana,summa,hujjat,manba,by_user,created_at) VALUES(?,?,?,?,?,?,?,?)",
                    (sid, R["yil"], s, int(body.summa), body.hujjat[:60], "qolda", u["id"], db.now()))
        con.commit()
        SEC.audit(con, u, "kontrakt_tolov_qoshildi", {"sid": sid, "summa": body.summa}, ip(request))
        try:
            tolov_xabarlar(con)
        except Exception:
            pass
        return talaba_hisob(con, sid, R)

    @app.delete("/api/kontrakt/tolov/{pid}", tags=["Kontrakt"])
    def kt_pay_del(pid: int, request: Request, u=Depends(bux), con=Depends(kcon)):
        r = con.execute("SELECT * FROM kt_tolov WHERE id=?", (pid,)).fetchone()
        if not r:
            raise HTTPException(404, "To‘lov topilmadi")
        con.execute("DELETE FROM kt_tolov WHERE id=?", (pid,))
        con.execute("UPDATE kt_chek SET holat='yangi', tolov_id=NULL, reviewed_at=NULL WHERE tolov_id=?", (pid,))
        con.commit()
        SEC.audit(con, u, "kontrakt_tolov_ochirildi", {"sid": r["student_id"], "summa": r["summa"], "sana": r["sana"]}, ip(request))
        return {"ok": True}

    @app.get("/api/kontrakt/hisobla", tags=["Kontrakt"])
    def kt_calc(yonalish: str, shakl: str, u=Depends(current_user), con=Depends(kcon)):
        R = rules(con)
        sh = norm_shakl(shakl)
        base = narx(con, R["yil"], yonalish, sh)
        if not base:
            raise HTTPException(404, "Bu yo‘nalish va shakl uchun narx yo‘q")
        return {"summa": base, "variantlar": variantlar(base, R, sh)}

    @app.get("/api/kontrakt/guruhlarim", tags=["Kontrakt"])
    def kt_teacher(u=Depends(role("oqituvchi")), con=Depends(kcon)):
        """Kurator: o‘z guruhlari bo‘yicha qarzdorlar – to‘liq ma’lumot va summalar bilan."""
        R = rules(con)
        rows = all_rows(con, R)
        out = []
        for g in con.execute("SELECT g.id, g.name FROM teacher_groups t JOIN groups_ g ON g.id=t.group_id WHERE t.user_id=? ORDER BY g.name", (u["id"],)):
            sids = {r["id"] for r in con.execute("SELECT id FROM students WHERE group_id=?", (g["id"],))}
            rs = [r for r in rows if r["sid"] in sids]
            q = sorted((r for r in rs if r["holat"] == "qarzdor"), key=lambda r: -r["jami"])
            out.append({"guruh": g["name"], "talabalar": len(rs), "qarzdorlar": len(q), "summa": sum(r["jami"] for r in q),
                        "tolangan_foiz": round(sum(min(r["tolangan"], r["tolanishi_kerak"]) for r in rs) / (sum(r["tolanishi_kerak"] for r in rs) or 1), 4),
                        "rows": [{k: r[k] for k in ("sid", "fio", "shartnoma_no", "tolanishi_kerak", "tolangan", "muddati_otgan", "penya_qoldiq",
                                                    "jami", "kechikkan_kun", "daraja", "keyingi")} for r in q]})
        return out

    @app.post("/api/kontrakt/eslatma", tags=["Kontrakt"])
    def kt_remind_now(u=Depends(bux), con=Depends(kcon)):
        return tg_eslatma(con, force=True)

    # ---------- akt sverka
    def _akt_resp(con, sid, tur, R):
        t = talaba_hisob(con, sid, R)
        if not t:
            raise HTTPException(404, "Kontrakt topilmadi")
        a = akt_data(t, _student_info(con, sid))
        nom = re.sub(r"[^A-Za-z0-9_-]+", "_", _ascii(a["fio"]))[:40] or str(sid)
        if tur == "excel":
            return Response(akt_xlsx(a), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            headers={"Content-Disposition": f'attachment; filename="akt_sverka_{nom}.xlsx"'})
        if tur == "pdf":
            return Response(akt_pdf(a, db.get_setting(con, "kt_muassasa", "") or ""), media_type="application/pdf",
                            headers={"Content-Disposition": f'attachment; filename="akt_sverka_{nom}.pdf"'})
        return a

    @app.get("/api/kontrakt/akt/{sid}", tags=["Kontrakt"])
    def kt_akt(sid: int, tur: str = "json", u=Depends(view), con=Depends(kcon)):
        check_sid(con, u, sid)
        return _akt_resp(con, sid, tur, rules(con))

    @app.get("/api/kontrakt/me/akt", tags=["Kontrakt"])
    def kt_akt_me(tur: str = "json", u=Depends(role("talaba")), con=Depends(kcon)):
        if not u["student_id"]:
            raise HTTPException(404, "Kontrakt topilmadi")
        return _akt_resp(con, u["student_id"], tur, rules(con))

    # ---------- ortiqcha to‘lov va qaytarish
    QSQL = """SELECT q.*, COALESCE(r.full_name, k.fio, (SELECT us.full_name FROM users us WHERE us.student_id=k.student_id LIMIT 1)) fio, COALESCE(g.name, k.guruh) guruh, g.faculty_id fid FROM kt_qaytarish q
              LEFT JOIN kt_shartnoma k ON k.student_id=q.student_id AND k.yil=q.yil LEFT JOIN roster r ON r.student_id=q.student_id
              LEFT JOIN students s ON s.id=q.student_id LEFT JOIN groups_ g ON g.id=s.group_id"""

    @app.get("/api/kontrakt/ortiqcha", tags=["Kontrakt"])
    def kt_over(u=Depends(view), con=Depends(kcon)):
        R = rules(con)
        rows = [r for r in scoped_rows(con, u, R) if r["ortiqcha"] > 0]
        rows.sort(key=lambda r: -r["ortiqcha"])
        f = scope(con, u)
        reqs = [dict(r) for r in con.execute(QSQL + " WHERE q.yil=? ORDER BY q.holat!='yangi', q.id DESC", (R["yil"],))]
        if f is not None:
            reqs = [r for r in reqs if r["fid"] == f]
        return {"rows": rows, "jami": sum(r["ortiqcha"] for r in rows), "soni": len(rows), "sorovlar": reqs,
                "qaytarilgan": sum(r["summa"] for r in reqs if r["holat"] == "qaytarildi"), "buxgalter": is_bux(con, u)}

    def _qayt_add(con, sid, summa, izoh, by, R):
        t = talaba_hisob(con, sid, R)
        if not t:
            raise HTTPException(404, "Kontrakt topilmadi")
        ort = t["hisob"]["ortiqcha"]
        band = con.execute("SELECT COALESCE(SUM(summa),0) s FROM kt_qaytarish WHERE student_id=? AND yil=? AND holat='yangi'", (sid, R["yil"])).fetchone()["s"]
        if summa <= 0 or summa > ort - band:
            raise HTTPException(400, f"Qaytarish mumkin bo‘lgan summa: {_fmt(max(0, ort - band))} so‘m")
        qid = con.execute("INSERT INTO kt_qaytarish(student_id,yil,summa,izoh,created_at,by_user) VALUES(?,?,?,?,?,?)",
                          (sid, R["yil"], summa, (izoh or "")[:500], db.now(), by)).lastrowid
        con.commit()
        return qid

    @app.post("/api/kontrakt/qaytarish", tags=["Kontrakt"])
    def kt_refund_req(body: QaytIn, request: Request, u=Depends(role("talaba")), con=Depends(kcon)):
        """Talaba ortiqcha to‘lovni qaytarishni so‘raydi (karta raqami so‘ralmaydi – rekvizitlar buxgalteriyada aniqlanadi)."""
        if not u["student_id"]:
            raise HTTPException(404, "Kontrakt topilmadi")
        qid = _qayt_add(con, u["student_id"], int(body.summa), body.izoh, u["id"], rules(con))
        SEC.audit(con, u, "kontrakt_qaytarish_sorov", {"sid": u["student_id"], "summa": body.summa}, ip(request))
        return {"ok": True, "id": qid}

    @app.post("/api/kontrakt/talaba/{sid}/qaytarish", tags=["Kontrakt"])
    def kt_refund_add(sid: int, body: QaytIn, request: Request, u=Depends(bux), con=Depends(kcon)):
        qid = _qayt_add(con, sid, int(body.summa), body.izoh, u["id"], rules(con))
        SEC.audit(con, u, "kontrakt_qaytarish_sorov", {"sid": sid, "summa": body.summa}, ip(request))
        return {"ok": True, "id": qid}

    @app.post("/api/kontrakt/qaytarish/{qid}/qaror", tags=["Kontrakt"])
    def kt_refund_decide(qid: int, body: QaytQaror, request: Request, u=Depends(bux), con=Depends(kcon)):
        q = con.execute("SELECT * FROM kt_qaytarish WHERE id=?", (qid,)).fetchone()
        if not q:
            raise HTTPException(404, "So‘rov topilmadi")
        if q["holat"] != "yangi":
            raise HTTPException(400, "So‘rov allaqachon ko‘rib chiqilgan")
        pid = None
        if body.holat == "qaytarildi":
            s = pdate(body.sana) if body.sana else date.today().isoformat()
            pid = con.execute("INSERT INTO kt_tolov(student_id,yil,sana,summa,hujjat,manba,by_user,created_at) VALUES(?,?,?,?,?,?,?,?)",
                              (q["student_id"], q["yil"], s, -int(q["summa"]), (body.hujjat or "")[:60], "qaytarish", u["id"], db.now())).lastrowid
        elif body.holat == "rad":
            if not body.javob.strip():
                raise HTTPException(400, "Rad etish sababini yozing")
        else:
            raise HTTPException(400, "Holat: qaytarildi yoki rad")
        con.execute("UPDATE kt_qaytarish SET holat=?, javob=?, tolov_id=?, reviewed_by=?, reviewed_at=? WHERE id=?",
                    (body.holat, body.javob[:500], pid, u["id"], db.now(), qid))
        con.commit()
        SEC.audit(con, u, "kontrakt_qaytarish_" + body.holat, {"sid": q["student_id"], "summa": q["summa"]}, ip(request))
        try:
            from . import telegram_bot as TG
            us = con.execute("SELECT id FROM users WHERE student_id=?", (q["student_id"],)).fetchone()
            if us:
                TG.notify_user(con, us["id"], f"💳 Ortiqcha to‘lovni qaytarish so‘rovingiz ({_fmt(q['summa'])} so‘m): " +
                               ("qaytarildi ✅" if body.holat == "qaytarildi" else f"rad etildi. Sabab: {body.javob}"))
        except Exception:
            pass
        return {"ok": True}

    # ---------- kunlik kassa
    @app.get("/api/kontrakt/kassa", tags=["Kontrakt"])
    def kt_cash(request: Request, kun: str = "", tur: str = "json", u=Depends(view), con=Depends(kcon)):
        kun = pdate(kun) if kun else _tz_now().date().isoformat()
        if not kun:
            raise HTTPException(400, "Sana noto‘g‘ri")
        k = kassa(con, rules(con), kun, scope(con, u))
        if tur == "excel":
            SEC.audit(con, u, "kontrakt_kassa_yuklab", {"kun": kun}, ip(request))
            return Response(kassa_xlsx(k), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            headers={"Content-Disposition": f'attachment; filename="kassa_{kun}.xlsx"'})
        if tur == "pdf":
            SEC.audit(con, u, "kontrakt_kassa_yuklab", {"kun": kun}, ip(request))
            return Response(kassa_pdf(k), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="kassa_{kun}.pdf"'})
        return k

    # ---------- to‘liq statistika (admin va rahbariyat istalgan vaqtda yuklab oladi)
    @app.get("/api/kontrakt/statistika", tags=["Kontrakt"])
    def kt_stats(request: Request, u=Depends(view), con=Depends(kcon)):
        rows = scoped_rows(con, u, rules(con))
        SEC.audit(con, u, "kontrakt_statistika_yuklab", {"soni": len(rows)}, ip(request))
        return Response(statistika_xlsx(rows, svod(rows)), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="kontrakt_statistika_{date.today().isoformat()}.xlsx"'})

    # ---------- o‘zgarishlar jurnali
    JN = {"kontrakt_tahrir": "Shartnoma tahrirlandi", "kontrakt_tolov_qoshildi": "To‘lov qo‘shildi", "kontrakt_tolov_ochirildi": "To‘lov o‘chirildi",
          "kontrakt_yuklandi": "Fayl yuklandi", "kontrakt_chek_yuklandi": "Talaba chek yukladi", "kontrakt_chek_qabul": "Chek qabul qilindi", "kontrakt_chek_rad": "Chek rad etildi",
          "kontrakt_qoidalar": "Qoidalar o‘zgardi", "kontrakt_narx": "Narx o‘zgardi", "kontrakt_rol_berildi": "Rol berildi",
          "kontrakt_rol_olindi": "Rol olindi", "kontrakt_qaytarish_sorov": "Qaytarish so‘rovi", "kontrakt_qaytarish_qaytarildi": "Pul qaytarildi",
          "kontrakt_qaytarish_rad": "Qaytarish rad etildi", "kontrakt_eksport": "Excel yuklab olindi", "kontrakt_ogohlantirish": "Guruhlarga xat yuborildi",
          "kontrakt_kassa_yuklab": "Kassa hisoboti yuklab olindi", "kontrakt_statistika_yuklab": "Statistika yuklab olindi", "kontrakt_imtihon_sozlama": "Imtihon ogohlantirishi sozlandi"}

    @app.get("/api/kontrakt/jurnal", tags=["Kontrakt"])
    def kt_journal(q: str = "", amal: str = "", limit: int = 300, u=Depends(view), con=Depends(kcon)):
        if u["role"] == "rahbariyat" and scope(con, u) is not None:
            raise HTTPException(403, "Jurnal rahbariyat, buxgalteriya, registrator ofisi va administrator uchun")
        sql, a = "SELECT id, ts, login, role, action, details FROM audit_log WHERE action LIKE 'kontrakt%'", []
        if amal:
            sql += " AND action=?"
            a.append(amal)
        if q:
            sql += " AND (login LIKE ? OR details LIKE ?)"
            a += [f"%{q}%", f"%{q}%"]
        rows = [dict(r) for r in con.execute(sql + " ORDER BY id DESC LIMIT ?", (*a, max(1, min(limit, 2000))))]
        names = {}
        for r in rows:
            try:
                d = json.loads(r["details"] or "{}")
            except ValueError:
                d = {}
            r["details"] = d
            r["amal_nomi"] = JN.get(r["action"], r["action"])
            sid = d.get("sid") if isinstance(d, dict) else None
            if sid and sid not in names:
                x = con.execute("SELECT COALESCE(r.full_name, k.fio, (SELECT us.full_name FROM users us WHERE us.student_id=k.student_id LIMIT 1)) n FROM kt_shartnoma k LEFT JOIN roster r ON r.student_id=k.student_id WHERE k.student_id=?",
                                (sid,)).fetchone()
                names[sid] = x["n"] if x else None
            r["talaba"] = names.get(sid)
        return {"rows": rows, "amallar": JN}

    # ---------- grant va stipendiya
    @app.get("/api/kontrakt/grantlar", tags=["Kontrakt"])
    def kt_grants(tur: str = "json", u=Depends(view), con=Depends(kcon)):
        gh = grant_hisobot(scoped_rows(con, u, rules(con)))
        if tur == "excel":
            return Response(grant_xlsx(gh), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            headers={"Content-Disposition": 'attachment; filename="grant_stipendiya.xlsx"'})
        return {**gh, "stip_nomlari": STIP_N}

    # ---------- guruh chatlariga xushmuomala xat (AI)
    def bux_or_reg(u=Depends(role("rahbariyat")), con=Depends(kcon)):
        if not (is_bux(con, u) or "registrator" in roles_of(con, u)):
            raise HTTPException(403, "Bu amal buxgalteriya yoki registrator ofisi uchun")
        return u

    @app.get("/api/kontrakt/ogohlantirish", tags=["Kontrakt"])
    def kt_warn_list(u=Depends(view), con=Depends(kcon)):
        gs = guruh_qarz(con, rules(con))
        f = scope(con, u)
        if f is not None:
            ok = {r["id"] for r in con.execute("SELECT id FROM groups_ WHERE faculty_id=?", (f,))}
            gs = [g for g in gs if g["group_id"] in ok]
        return {"guruhlar": gs, "tg": bool(gs) or bool(con.execute("SELECT name FROM sqlite_master WHERE name='tg_groups'").fetchone())}

    @app.post("/api/kontrakt/ogohlantirish/korish", tags=["Kontrakt"])
    def kt_warn_preview(body: OgohIn, u=Depends(bux_or_reg), con=Depends(kcon)):
        gs = [g for g in guruh_qarz(con, rules(con)) if g["qarzdorlar"] and (not body.group_ids or g["group_id"] in body.group_ids)]
        if not gs:
            raise HTTPException(400, "Telegram chatiga ulangan va qarzdori bor guruh yo‘q")
        g = gs[0]
        return {**ogoh_matn(con, g["guruh"], g["qarzdorlar"], body.ai), "guruh": g["guruh"], "soni": len(gs)}

    @app.post("/api/kontrakt/ogohlantirish", tags=["Kontrakt"])
    def kt_warn_send(body: OgohIn, request: Request, u=Depends(bux_or_reg), con=Depends(kcon)):
        """Har bir guruhga alohida xat: ismlar yo‘q, faqat soni va buxgalteriyaga taklif."""
        gs = [g for g in guruh_qarz(con, rules(con)) if g["qarzdorlar"] and (not body.group_ids or g["group_id"] in body.group_ids)]
        try:
            from . import telegram_bot as TG
        except Exception:
            raise HTTPException(400, "Telegram bot moduli o‘rnatilmagan")
        sent = 0
        for g in gs:
            if body.matn:
                low = body.matn.lower()
                if any(w in low for w in TAQIQ):
                    raise HTTPException(400, "Matnda talabani ranjitishi mumkin bo‘lgan so‘z bor – tahrirlang")
                txt = body.matn.replace("{guruh}", g["guruh"]).replace("{soni}", str(g["qarzdorlar"]))
            else:
                txt = ogoh_matn(con, g["guruh"], g["qarzdorlar"], body.ai)["matn"]
            try:
                TG.send(con, g["chat_id"], txt)
                sent += 1
            except Exception:
                pass
        SEC.audit(con, u, "kontrakt_ogohlantirish", {"guruhlar": len(gs), "yuborildi": sent}, ip(request))
        return {"ok": True, "yuborildi": sent, "guruhlar": len(gs)}

    # ---------- yakuniy imtihon oldidan ogohlantirish
    def _save_rule(con, key, val):
        R = rules(con)
        R[key] = val
        db.set_setting(con, "kt_qoidalar", json.dumps(R, ensure_ascii=False))
        con.commit()

    @app.get("/api/kontrakt/imtihon", tags=["Kontrakt"])
    def kt_exam(u=Depends(view), con=Depends(kcon)):
        R = rules(con)
        I = _imt(R)
        xs = imtihonlar(con, R, kun_oldin=max(30, int(I["kun_oldin"])))
        f = scope(con, u)
        if f is not None:
            ok = {r["id"] for r in con.execute("SELECT id FROM groups_ WHERE faculty_id=?", (f,))}
            xs = [x for x in xs if x["group_id"] in ok]
        for x in xs:
            x.pop("_rows", None)
        return {"sozlama": {**I, "shablon": I.get("shablon") or IMTIHON_SHABLON}, "imtihonlar": xs, "standart": IMTIHON_SHABLON,
                "yozish": is_bux(con, u) or "registrator" in roles_of(con, u)}

    @app.post("/api/kontrakt/imtihon/shablon-ai", tags=["Kontrakt"])
    def kt_exam_ai(u=Depends(bux_or_reg), con=Depends(kcon)):
        return imtihon_shablon_ai(con)

    @app.put("/api/kontrakt/imtihon", tags=["Kontrakt"])
    def kt_exam_put(body: dict, request: Request, u=Depends(bux_or_reg), con=Depends(kcon)):
        I = {**_imt(rules(con)), **{k: v for k, v in body.items() if k in IMTIHON_DEFAULT}}
        sh = str(I.get("shablon") or "").strip()
        if sh:
            miss = [k for k in ("{guruh}", "{sana}", "{fan}") if k not in sh]
            if miss:
                raise HTTPException(400, "Shablonda bo‘lishi shart: " + ", ".join(miss))
            if any(w in sh.lower() for w in TAQIQ):
                raise HTTPException(400, "Shablonda talabani ranjitishi mumkin bo‘lgan so‘z bor – tahrirlang")
        I = {"yoqilgan": bool(I["yoqilgan"]), "kun_oldin": max(1, min(30, int(I["kun_oldin"] or 3))), "filtr": str(I.get("filtr") or "")[:60],
             "shaxsiy": bool(I["shaxsiy"]), "shablon": sh[:2000] if sh != IMTIHON_SHABLON else ""}
        _save_rule(con, "imtihon", I)
        SEC.audit(con, u, "kontrakt_imtihon_sozlama", {"yoqilgan": I["yoqilgan"], "kun_oldin": I["kun_oldin"]}, ip(request))
        return {"ok": True, "sozlama": I}

    @app.post("/api/kontrakt/imtihon/yubor", tags=["Kontrakt"])
    def kt_exam_send(request: Request, u=Depends(bux_or_reg), con=Depends(kcon)):
        r = imtihon_ogoh(con, force=True)
        SEC.audit(con, u, "kontrakt_ogohlantirish", {"imtihon": True, **r}, ip(request))
        return r

    # ---------- rektor / super admin hisobotlari
    @app.get("/api/kontrakt/hisobotlar", tags=["Kontrakt"])
    def kt_reports(tur: str = "", u=Depends(view), con=Depends(kcon)):
        if u["role"] == "rahbariyat" and scope(con, u) is not None:
            raise HTTPException(403, "Hisobotlar butun muassasa bo‘yicha – dekan uchun emas")
        lazy(con)
        sql, a = "SELECT id, tur, davr, matn, yuborildi, at FROM kt_hisobot", []
        if tur:
            sql += " WHERE tur=?"
            a.append(tur)
        R = rules(con)
        ol = [dict(r) for r in con.execute(f"SELECT id, login, full_name FROM users WHERE id IN ({','.join('?' * len(hisobot_oluvchilar(con, R))) or 'NULL'})",
                                            hisobot_oluvchilar(con, R))]
        for o in ol:
            o["telegram"] = bool(con.execute("SELECT name FROM sqlite_master WHERE name='tg_links'").fetchone() and
                                 con.execute("SELECT 1 FROM tg_links WHERE user_id=?", (o["id"],)).fetchone())
        return {"rows": [dict(r) for r in con.execute(sql + " ORDER BY id DESC LIMIT 120", a)], "oluvchilar": ol}

    @app.post("/api/kontrakt/hisobotlar", tags=["Kontrakt"])
    def kt_report_make(body: dict, u=Depends(role("admin", "rahbariyat")), con=Depends(kcon)):
        tur = body.get("tur")
        if tur not in ("kunlik", "haftalik", "oylik"):
            raise HTTPException(400, "Tur: kunlik, haftalik yoki oylik")
        if u["role"] == "rahbariyat" and not is_bux(con, u):
            raise HTTPException(403, "Faqat administrator yoki buxgalteriya")
        return hisobot_yarat(con, tur)

    # ---------- haftalik hisobot (kurator / dekan o‘z rolida ko‘radi)
    @app.get("/api/kontrakt/haftalik", tags=["Kontrakt"])
    def kt_weekly(u=Depends(current_user), con=Depends(kcon)):
        lazy(con)
        R = rules(con)
        if u["role"] == "oqituvchi":
            sids = {r["id"] for r in con.execute("SELECT s.id FROM students s JOIN teacher_groups tg ON tg.group_id=s.group_id WHERE tg.user_id=?", (u["id"],))}
            rs = [r for r in all_rows(con, R) if r["sid"] in sids and r["holat"] == "qarzdor"]
        elif u["role"] in ("rahbariyat", "admin"):
            rs = [r for r in scoped_rows(con, u, R) if r["holat"] == "qarzdor"]
        else:
            raise HTTPException(403, "Ruxsat yo‘q")
        prev = [dict(r) for r in con.execute("SELECT hafta, soni, summa FROM kt_haftalik WHERE user_id=? ORDER BY hafta DESC LIMIT 8", (u["id"],))]
        rs.sort(key=lambda r: -r["jami"])
        return {"soni": len(rs), "summa": sum(r["jami"] for r in rs), "rows": rs, "oldingi": prev}

    @app.post("/api/kontrakt/haftalik/yubor", tags=["Kontrakt"])
    def kt_weekly_send(u=Depends(bux_or_reg), con=Depends(kcon)):
        return tg_haftalik(con, force=True)

    @app.get("/api/v1/kontrakt/cron", tags=["Kontrakt"])
    def kt_cron(k: str = "", con=Depends(kcon)):
        sec = db.get_setting(con, "tg_secret", "") or ""
        if not sec or k != sec[:16]:
            raise HTTPException(403, "Ruxsat yo‘q")
        return {**tg_eslatma(con), "haftalik": tg_haftalik(con), "tolov_xabar": tolov_xabarlar(con), "imtihon": imtihon_ogoh(con),
                "rahbar": rahbar_hisobot(con)}

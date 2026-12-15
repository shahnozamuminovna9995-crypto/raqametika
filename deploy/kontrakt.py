"""Kontrakt (to‘lov-shartnoma) moduli.

- Narxlar jadvali (yo‘nalish × ta’lim shakli) – 2026-2027 o‘quv yili narxlari bilan to‘ldiriladi, rahbariyat o‘zgartira oladi.
- Buxgalteriya (rahbariyat roli) har 2 kunda Excel/CSV yuklaydi: shartnoma summasi, to‘langan summa yoki alohida to‘lovlar.
- Hisob: chegirma (25% / 20% / 10% / 0%), imtiyoz, to‘lov grafigi, qarzdorlik, penya (sozlanadigan qoidalar).
- Talaba faqat o‘z kontraktini ko‘radi. Administrator to‘lov ma’lumotlarini ko‘rmaydi (12-07 qoidasi).
- O‘qituvchi faqat o‘z guruhlaridagi qarzdorlar sonini ko‘radi (summalarsiz).
"""
from __future__ import annotations

import io
import json
import re
from datetime import date, datetime, timedelta

from fastapi import Depends, File, HTTPException, Request, UploadFile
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
    base = int(sh.get("summa") or narx_summa or 0)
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
    for p in pays:
        amt = p["summa"]
        if amt < 0:  # tuzatish (kamaytirish) – oxirgi yopilgan bosqichdan
            for i in reversed(range(len(parts))):
                back = min(-amt, parts[i]["summa"] - cur[i])
                if back > 0:
                    cur[i] += back
                    amt += back
                    timeline.append((p["sana"], i, cur[i]))
                    closed[i] = None
                if amt >= 0:
                    break
            continue
        while amt > 0 and j < len(parts):
            take = min(amt, cur[j])
            cur[j] -= take
            amt -= take
            timeline.append((p["sana"], j, cur[j]))
            if cur[j] <= 0:
                closed[j] = p["sana"]
                j += 1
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
            "chegirma_mumkin": can_disc, "imtiyoz": imt, "tolanishi_kerak": due, "tolangan": paid, "qoldiq": qoldiq,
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


def all_rows(con, R, bugun=None):
    out = []
    for sh in con.execute("""SELECT k.*, COALESCE(r.full_name, k.fio) name, g.name grp, f.name faculty, COALESCE(k.kurs, r.course) kurs2
            FROM kt_shartnoma k LEFT JOIN roster r ON r.student_id=k.student_id LEFT JOIN students s ON s.id=k.student_id
            LEFT JOIN groups_ g ON g.id=s.group_id LEFT JOIN faculties f ON f.id=g.faculty_id WHERE k.yil=?""", (R["yil"],)):
        sh = dict(sh)
        pays = [dict(p) for p in con.execute("SELECT sana, summa FROM kt_tolov WHERE student_id=? AND yil=?", (sh["student_id"], R["yil"]))]
        h = hisob(sh, pays, R, bugun, narx(con, R["yil"], sh.get("yonalish"), sh.get("shakl")))
        out.append({"sid": sh["student_id"], "fio": sh["name"], "guruh": sh["grp"] or sh["guruh"], "fakultet": sh["faculty"],
                    "kurs": sh["kurs2"], "yonalish": sh["yonalish"], "shakl": sh["shakl"], "shartnoma_no": sh["shartnoma_no"],
                    **{k: h[k] for k in ("summa", "chegirma_foiz", "chegirma_summa", "imtiyoz", "tolanishi_kerak", "tolangan", "qoldiq",
                                         "muddati_otgan", "kechikkan_kun", "penya_qoldiq", "jami", "holat", "reja", "foiz_tolangan")},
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
            if con.execute("SELECT 1 FROM kt_tolov WHERE student_id=? AND yil=? AND sana=? AND summa=? AND hujjat=?",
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
    h = ["Talaba ID", "F.I.Sh.", "Yo‘nalish", "Ta’lim shakli", "Kurs", "Guruh", "Shartnoma raqami", "Shartnoma sanasi",
         "Shartnoma summasi", "To‘lov turi", "Chegirma %", "Imtiyoz summa", "To‘langan", "Oxirgi to‘lov sanasi"]
    ws.append(h)
    ws.append(["508231100001", "Namuna Talaba", "Iqtisodiyot", "Kunduzgi", 2, "IQ-24-01", "K-2026/0001", "01.08.2026",
               26510000, "2 ga bo‘lib", "", 0, 11929500, "28.08.2026"])
    ws2 = wb.create_sheet("To‘lovlar (ixtiyoriy)")
    ws2.append(["Talaba ID", "F.I.Sh.", "To‘lov sanasi", "To‘lov summasi", "Hujjat raqami"])
    ws2.append(["508231100001", "Namuna Talaba", "28.08.2026", 11929500, "PP-1234"])
    for w in (ws, ws2):
        for c in w[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1D4ED8")
        for col in "ABCDEFGHIJKLMN":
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
    cols = [("fio", "F.I.Sh."), ("fakultet", "Fakultet"), ("guruh", "Guruh"), ("kurs", "Kurs"), ("yonalish", "Yo‘nalish"),
            ("shakl", "Shakl"), ("shartnoma_no", "Shartnoma"), ("summa", "Kontrakt"), ("chegirma_foiz", "Chegirma %"),
            ("chegirma_summa", "Chegirma"), ("imtiyoz", "Imtiyoz"), ("tolanishi_kerak", "To‘lanishi kerak"), ("tolangan", "To‘langan"),
            ("qoldiq", "Qoldiq"), ("muddati_otgan", "Muddati o‘tgan"), ("kechikkan_kun", "Kechikkan kun"), ("penya_qoldiq", "Penya"),
            ("jami", "Jami to‘lanadigan"), ("keyingi", "Keyingi muddat"), ("holat", "Holat")]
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
    for key in ("fakultet", "yonalish", "kurs", "guruh", "shakl"):
        g = {}
        for r in rows:
            g.setdefault(str(r.get(key) or "—"), []).append(r)
        out[key] = sorted(({"nomi": k, **agg(v)} for k, v in g.items()), key=lambda x: -x["muddati_otgan"])
    return out


def prognoz(con, R, bugun=None):
    """Oylar bo‘yicha kutilayotgan tushum (grafikdagi to‘lanmagan qismlar)."""
    bugun = bugun or date.today()
    months = {}
    for sh in con.execute("SELECT student_id FROM kt_shartnoma WHERE yil=?", (R["yil"],)):
        t = talaba_hisob(con, sh["student_id"], R, bugun)
        for p in t["hisob"]["grafik"]:
            if p["qoldiq"] > 0:
                k = "muddati o‘tgan" if p["muddat"] < bugun.isoformat() else p["muddat"][:7]
                months[k] = months.get(k, 0) + p["qoldiq"]
    return [{"oy": k, "summa": v} for k, v in sorted(months.items(), key=lambda x: ("0" if x[0][0] == "m" else "1") + x[0])]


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


class TolovIn(BaseModel):
    sana: str
    summa: int
    hujjat: str = ""


def register(app, M):
    role, get_con, current_user = M.role, M.get_con, M.current_user
    STAFF = ("rahbariyat",)  # buxgalteriya va rahbariyat; administratorga to‘lov ma’lumotlari ko‘rinmaydi

    def kcon(con=Depends(get_con)):
        ensure(con)
        return con

    def ip(request: Request):
        return request.client.host if request.client else "-"

    def public_rules(R):
        return {k: R[k] for k in ("yil", "chegirmalar", "chegirma_shakllar", "rejalar", "penya", "namuna_tasdiq", "shartlar")}

    @app.get("/api/kontrakt/me", tags=["Kontrakt"])
    def kt_me(u=Depends(role("talaba")), con=Depends(kcon)):
        R = rules(con)
        sid = u["student_id"]
        info = _student_info(con, sid) if sid else {}
        t = talaba_hisob(con, sid, R) if sid else None
        base = (t and t["hisob"]["summa"]) or narx(con, R["yil"], info.get("direction"), norm_shakl(info.get("edu_form")))
        shakl = (t and t["shartnoma"].get("shakl")) or norm_shakl(info.get("edu_form"))
        return {"bor": bool(t), "talaba": info, "qoidalar": public_rules(R), "rekvizit": db.get_setting(con, "pay_details", ""),
                "yangilangan": db.get_setting(con, "kt_oxirgi_yuklash", ""), "bugun": date.today().isoformat(),
                "variantlar": variantlar(base, R, shakl) if base else [], **(t or {})}

    @app.get("/api/kontrakt/qoidalar", tags=["Kontrakt"])
    def kt_rules(u=Depends(current_user), con=Depends(kcon)):
        if u["role"] == "admin":
            raise HTTPException(403, "Administratorga to‘lov ma’lumotlari ko‘rsatilmaydi")
        return {"qoidalar": rules(con), "rekvizit": db.get_setting(con, "pay_details", "")}

    @app.put("/api/kontrakt/qoidalar", tags=["Kontrakt"])
    def kt_rules_put(body: RulesIn, request: Request, u=Depends(role(*STAFF)), con=Depends(kcon)):
        q = body.qoidalar
        R = rules(con)
        allowed = set(DEFAULT_RULES)
        for k, v in q.items():
            if k in allowed:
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
    def kt_price_put(body: NarxIn, u=Depends(role(*STAFF)), con=Depends(kcon)):
        if body.shakl not in SHAKLLAR or not body.yonalish.strip():
            raise HTTPException(400, "Yo‘nalish yoki ta’lim shakli noto‘g‘ri")
        if body.summa:
            con.execute("INSERT INTO kt_narx VALUES(?,?,?,?) ON CONFLICT(yil,yonalish,shakl) DO UPDATE SET summa=excluded.summa",
                        (body.yil, body.yonalish.strip()[:120], body.shakl, int(body.summa)))
        else:
            con.execute("DELETE FROM kt_narx WHERE yil=? AND yonalish=? AND shakl=?", (body.yil, body.yonalish, body.shakl))
        con.commit()
        return {"ok": True}

    @app.get("/api/kontrakt/shablon", tags=["Kontrakt"])
    def kt_template(u=Depends(role(*STAFF))):
        return Response(shablon_xlsx(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="kontrakt_shablon.xlsx"'})

    @app.post("/api/kontrakt/yuklash", tags=["Kontrakt"])
    async def kt_upload(request: Request, file: UploadFile = File(...), turi: str = "auto", u=Depends(role(*STAFF)), con=Depends(kcon)):
        data = await file.read()
        if turi not in ("auto", "shartnoma", "tolov"):
            raise HTTPException(400, "Fayl turi noto‘g‘ri")
        try:
            res = import_file(con, file.filename or "fayl.xlsx", data, u["id"], rules(con), turi)
        except ValueError as e:
            raise HTTPException(400, str(e))
        SEC.audit(con, u, "kontrakt_yuklandi", {k: res[k] for k in ("turi", "qator", "topildi", "tolovlar")}, ip(request))
        return res

    @app.get("/api/kontrakt/yuklashlar", tags=["Kontrakt"])
    def kt_uploads(u=Depends(role(*STAFF)), con=Depends(kcon)):
        rs = con.execute("""SELECT y.*, us.full_name by_name FROM kt_yuklash y LEFT JOIN users us ON us.id=y.by_user
                            ORDER BY y.id DESC LIMIT 30""").fetchall()
        return [{**dict(r), "topilmadi": json.loads(r["topilmadi"] or "[]")} for r in rs]

    @app.get("/api/kontrakt/royxat", tags=["Kontrakt"])
    def kt_list(q: str = "", holat: str = "", fakultet: str = "", kurs: str = "", guruh: str = "", u=Depends(role(*STAFF)), con=Depends(kcon)):
        R = rules(con)
        rows = all_rows(con, R)
        sv = svod(rows)
        f = rows
        if q:
            ql = q.lower()
            f = [r for r in f if ql in (r["fio"] or "").lower() or ql in (r["shartnoma_no"] or "").lower() or ql in (r["guruh"] or "").lower()]
        if holat:
            f = [r for r in f if r["holat"] == holat]
        if fakultet:
            f = [r for r in f if (r["fakultet"] or "—") == fakultet]
        if kurs:
            f = [r for r in f if str(r["kurs"] or "—") == kurs]
        if guruh:
            f = [r for r in f if (r["guruh"] or "—") == guruh]
        f.sort(key=lambda r: (-r["jami"] if r["holat"] == "qarzdor" else 0, -r["muddati_otgan"], r["fio"] or ""))
        return {"yil": R["yil"], "svod": sv, "rows": f[:2000], "jami_soni": len(f), "namuna_tasdiq": R["namuna_tasdiq"],
                "yangilangan": db.get_setting(con, "kt_oxirgi_yuklash", ""), "prognoz": prognoz(con, R)}

    @app.get("/api/kontrakt/eksport", tags=["Kontrakt"])
    def kt_export(request: Request, u=Depends(role(*STAFF)), con=Depends(kcon)):
        rows = all_rows(con, rules(con))
        SEC.audit(con, u, "kontrakt_eksport", {"soni": len(rows)}, ip(request))
        return Response(eksport_xlsx(rows), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="kontrakt_holati.xlsx"'})

    @app.get("/api/kontrakt/talaba/{sid}", tags=["Kontrakt"])
    def kt_student(sid: int, u=Depends(role(*STAFF)), con=Depends(kcon)):
        R = rules(con)
        t = talaba_hisob(con, sid, R)
        if not t:
            raise HTTPException(404, "Kontrakt topilmadi")
        return {**t, "talaba": _student_info(con, sid), "qoidalar": public_rules(R)}

    @app.patch("/api/kontrakt/talaba/{sid}", tags=["Kontrakt"])
    def kt_student_patch(sid: int, body: ShartnomaPatch, request: Request, u=Depends(role(*STAFF)), con=Depends(kcon)):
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
        if auto:
            d["chegirma_foiz"] = None
        if d:
            con.execute(f"UPDATE kt_shartnoma SET {', '.join(k + '=?' for k in d)}, updated_at=? WHERE id=?", (*d.values(), db.now(), ex["id"]))
            con.commit()
        SEC.audit(con, u, "kontrakt_tahrir", {"sid": sid, **{k: v for k, v in d.items() if k != "izoh"}}, ip(request))
        return talaba_hisob(con, sid, R)

    @app.post("/api/kontrakt/talaba/{sid}/tolov", tags=["Kontrakt"])
    def kt_pay_add(sid: int, body: TolovIn, request: Request, u=Depends(role(*STAFF)), con=Depends(kcon)):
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
        return talaba_hisob(con, sid, R)

    @app.delete("/api/kontrakt/tolov/{pid}", tags=["Kontrakt"])
    def kt_pay_del(pid: int, request: Request, u=Depends(role(*STAFF)), con=Depends(kcon)):
        r = con.execute("SELECT * FROM kt_tolov WHERE id=?", (pid,)).fetchone()
        if not r:
            raise HTTPException(404, "To‘lov topilmadi")
        con.execute("DELETE FROM kt_tolov WHERE id=?", (pid,))
        con.commit()
        SEC.audit(con, u, "kontrakt_tolov_ochirildi", {"sid": r["student_id"], "summa": r["summa"], "sana": r["sana"]}, ip(request))
        return {"ok": True}

    @app.get("/api/kontrakt/hisobla", tags=["Kontrakt"])
    def kt_calc(yonalish: str, shakl: str, u=Depends(current_user), con=Depends(kcon)):
        """Kalkulyator: yo‘nalish va shakl bo‘yicha to‘lov variantlari."""
        R = rules(con)
        sh = norm_shakl(shakl)
        base = narx(con, R["yil"], yonalish, sh)
        if not base:
            raise HTTPException(404, "Bu yo‘nalish va shakl uchun narx yo‘q")
        return {"summa": base, "variantlar": variantlar(base, R, sh)}

    @app.get("/api/kontrakt/guruhlarim", tags=["Kontrakt"])
    def kt_teacher(u=Depends(role("oqituvchi")), con=Depends(kcon)):
        """O‘qituvchi (kurator): o‘z guruhlarida nechta talaba kontrakt bo‘yicha qarzdor – summalarsiz."""
        R = rules(con)
        out = []
        for g in con.execute("""SELECT g.id, g.name FROM teacher_groups t JOIN groups_ g ON g.id=t.group_id WHERE t.user_id=? ORDER BY g.name""", (u["id"],)):
            n = debt = 0
            for s in con.execute("""SELECT k.student_id FROM kt_shartnoma k JOIN students s ON s.id=k.student_id
                                    WHERE s.group_id=? AND k.yil=?""", (g["id"], R["yil"])):
                n += 1
                if talaba_hisob(con, s["student_id"], R)["hisob"]["holat"] == "qarzdor":
                    debt += 1
            out.append({"guruh": g["name"], "talabalar": n, "qarzdorlar": debt})
        return out

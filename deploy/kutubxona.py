"""Kutubxona moduli.

- Kutubxonachi (sa_rol jadvalida rol='kutubxonachi'; Super admin ham to‘liq huquqli):
  katalog (bosma, elektron, havola), inventar nusxalari, Excel/CSV import, band qilish so‘rovlari,
  elektron ijara shartnomasi: berish/qaytarish sanasi, kitob holati rasmlari, imzolangan PDF,
  talaba «Shartnomani qabul qildim» → faol; qaytarishda rasmlar solishtiriladi va «Kitobni qabul qildim».
- Talaba: elektron kitoblar, havolalar, qidiruv, band qilish, ijaradagi kitoblari va shartnomalari.
- O‘qituvchi: dars ishlanmalari / resurslar kutubxonasi (kafedra ichida ulashish).
- Fayllar diskda (DATA_DIR/kutubxona), bazada faqat ma’lumot va SHA-256.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import secrets
from datetime import date, datetime, timedelta, timezone

from fastapi import Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

from . import config, db, importer, security as SEC

ROL = "kutubxonachi"
FAOL_HOLAT = ("imzolash", "tasdiqlash", "faol")
HOLAT_NOMI = {"imzolash": "Imzolash bosqichida", "tasdiqlash": "Talaba tasdig‘i kutilmoqda", "faol": "Faol",
              "qaytarildi": "Kitob topshirildi", "bekor": "Bekor qilindi"}
KITOB_HOLAT = {"yangi": "Yangi", "yaxshi": "Yaxshi", "qoniqarli": "Qoniqarli (eskirgan)", "shikastlangan": "Shikastlangan",
               "yoqolgan": "Yo‘qolgan"}
RESURS_TUR = {"dars_ishlanma": "Dars ishlanmasi", "taqdimot": "Taqdimot", "uslubiy": "Uslubiy qo‘llanma",
              "maruza": "Ma’ruza matni", "topshiriq": "Topshiriqlar to‘plami", "boshqa": "Boshqa"}

PHOTO_MIME = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/heic": "heic", "image/heif": "heic"}
EBOOK_MIME = {"application/pdf": "pdf", "application/epub+zip": "epub", "image/vnd.djvu": "djvu", "image/x-djvu": "djvu",
              "application/msword": "doc", "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx"}
RES_EXT = {"pdf", "doc", "docx", "ppt", "pptx", "xls", "xlsx", "odt", "odp", "txt", "zip", "rar", "jpg", "jpeg", "png", "mp4", "mp3"}
EBOOK_EXT = {"pdf", "epub", "djvu", "doc", "docx"}
MB = 1024 * 1024
MAX_PHOTO, MAX_PDF, MAX_EBOOK, MAX_RES = 10 * MB, 20 * MB, 60 * MB, 40 * MB

DEFAULT_RULES = {"muddat_kun": 14, "max_kitob": 3, "uzaytirish_soni": 1, "uzaytirish_kun": 7, "eslatma_kunlar": [3, 1, 0],
                 "tg": True, "min_rasm": 1, "jarima_matn": "", "elektron_hamma": True}

DEFAULT_TEMPLATE = """KITOBNI VAQTINCHA FOYDALANISHGA BERISH (IJARA) SHARTNOMASI № {raqam}

{shahar}                                                                                   {sana}

{muassasa} axborot-resurs markazi (kutubxona) nomidan kutubxonachi {kutubxonachi} (bundan keyin «Kutubxona») bir tomondan, {fakultet} fakulteti {guruh} guruhi talabasi {talaba} (bundan keyin «Foydalanuvchi») ikkinchi tomondan, quyidagilar haqida ushbu shartnomani tuzdilar:

1. SHARTNOMA PREDMETI
1.1. Kutubxona Foydalanuvchiga quyidagi kitobni vaqtincha foydalanish uchun beradi:
     nomi: «{kitob}»; muallif: {muallif}; nashr yili: {yil}; ISBN: {isbn}; inventar raqami: {inv}.
1.2. Kitob berilgan sana: {berish}. Qaytarish muddati: {qaytarish} ({kun} kun).
1.3. Kitobning berilgan paytdagi holati: {holat}. {holat_izoh}
1.4. Kitob holati {rasm_soni} ta fotosurat bilan qayd etilgan; fotosuratlar platformada saqlanadi va shartnomaning ajralmas qismi hisoblanadi.

2. TOMONLARNING MAJBURIYATLARI
2.1. Foydalanuvchi kitobni ehtiyotkorlik bilan saqlash, unga yozuv yozmaslik, varaqlarini yirtmaslik va belgilangan muddatda qaytarishga majbur.
2.2. Foydalanuvchi kitobni uchinchi shaxslarga bermaydi.
2.3. Kutubxona kitobni qabul qilishda uning holatini berilgan paytdagi fotosuratlar bilan solishtiradi.

3. JAVOBGARLIK
3.1. Kitob yo‘qotilgan yoki shikastlangan taqdirda Foydalanuvchi uni xuddi shunday (yoki Kutubxona tan olgan teng qiymatli) nashr bilan almashtiradi yoki qiymatini qoplaydi.
3.2. Qaytarish muddati buzilganda Foydalanuvchiga kutubxona xizmatlari muddat buzilgan kun soniga teng muddatga cheklanishi mumkin. {jarima}

4. YAKUNIY QOIDALAR
4.1. Shartnoma imzolangan va Foydalanuvchi platformada «Shartnomani qabul qildim» tugmasini bosgan paytdan kuchga kiradi hamda kitob to‘liq qaytarilib, Kutubxona «Kitobni qabul qildim» deb belgilagach tugaydi.
4.2. Shartnoma ikki nusxada tuziladi va platformada elektron holda saqlanadi.

TOMONLAR:
Kutubxona: {kutubxonachi} ______________            Foydalanuvchi: {talaba} ______________
Talaba ID: {talaba_id}                                     Telefon: ____________________"""

PLACEHOLDERS = {"raqam": "Shartnoma raqami", "sana": "Shartnoma sanasi", "shahar": "Shahar", "muassasa": "Muassasa nomi",
                "kutubxonachi": "Kutubxonachi F.I.Sh.", "talaba": "Talaba F.I.Sh.", "talaba_id": "Talaba ID (qisman yashirilgan)",
                "guruh": "Guruh", "fakultet": "Fakultet", "kitob": "Kitob nomi", "muallif": "Muallif", "yil": "Nashr yili",
                "isbn": "ISBN", "inv": "Inventar raqami", "berish": "Berilgan sana", "qaytarish": "Qaytarish sanasi",
                "kun": "Muddat (kun)", "holat": "Kitob holati", "holat_izoh": "Holat izohi", "rasm_soni": "Rasmlar soni",
                "jarima": "Jarima/cheklov sharti"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS sa_rol(
  user_id INTEGER NOT NULL, rol TEXT NOT NULL, faculty_id INTEGER, added_by INTEGER, at TEXT,
  PRIMARY KEY(user_id, rol));
CREATE TABLE IF NOT EXISTS kb_faqat(user_id INTEGER PRIMARY KEY, at TEXT);
CREATE TABLE IF NOT EXISTS kb_kitob(
  id INTEGER PRIMARY KEY, nomi TEXT NOT NULL, muallif TEXT, yil INTEGER, nashriyot TEXT, isbn TEXT, til TEXT,
  fan TEXT, tavsif TEXT, udk TEXT, havola TEXT, fayl TEXT, fayl_nomi TEXT, fayl_mime TEXT, fayl_hajm INTEGER,
  muqova TEXT, muqova_mime TEXT, faol INTEGER NOT NULL DEFAULT 1, created_by INTEGER, created_at TEXT NOT NULL, updated_at TEXT,
  oqildi INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS kb_nusxa(
  id INTEGER PRIMARY KEY, kitob_id INTEGER NOT NULL REFERENCES kb_kitob(id) ON DELETE CASCADE, inv_no TEXT NOT NULL UNIQUE,
  joy TEXT, holat TEXT NOT NULL DEFAULT 'yaxshi', izoh TEXT, faol INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kb_ijara(
  id INTEGER PRIMARY KEY, raqam TEXT UNIQUE, kitob_id INTEGER NOT NULL REFERENCES kb_kitob(id),
  nusxa_id INTEGER NOT NULL REFERENCES kb_nusxa(id), student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  fio TEXT, guruh TEXT, kutubxonachi_id INTEGER, kutubxonachi TEXT, berish TEXT NOT NULL, qaytarish TEXT NOT NULL,
  holat TEXT NOT NULL DEFAULT 'imzolash', kitob_holat TEXT, holat_izoh TEXT, matn TEXT,
  imzo_fayl TEXT, imzo_nomi TEXT, imzo_sha TEXT, imzo_at TEXT, imzo_by INTEGER,
  qabul_at TEXT, etiroz TEXT, etiroz_at TEXT,
  qaytdi_at TEXT, qaytdi_sana TEXT, qaytish_holat TEXT, qaytish_izoh TEXT, qabul_qildi INTEGER,
  bekor_sabab TEXT, uzaytirildi INTEGER NOT NULL DEFAULT 0, sorov_id INTEGER, created_at TEXT NOT NULL, updated_at TEXT);
CREATE INDEX IF NOT EXISTS kb_ijara_st ON kb_ijara(student_id, holat);
CREATE TABLE IF NOT EXISTS kb_rasm(
  id INTEGER PRIMARY KEY, ijara_id INTEGER NOT NULL REFERENCES kb_ijara(id) ON DELETE CASCADE, bosqich TEXT NOT NULL,
  fayl TEXT NOT NULL, mime TEXT, sha TEXT, izoh TEXT, by INTEGER, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kb_sorov(
  id INTEGER PRIMARY KEY, kitob_id INTEGER NOT NULL REFERENCES kb_kitob(id) ON DELETE CASCADE,
  student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE, user_id INTEGER, izoh TEXT,
  holat TEXT NOT NULL DEFAULT 'yangi', javob TEXT, ijara_id INTEGER, at TEXT NOT NULL, javob_at TEXT);
CREATE TABLE IF NOT EXISTS kb_uzaytir(
  id INTEGER PRIMARY KEY, ijara_id INTEGER NOT NULL REFERENCES kb_ijara(id) ON DELETE CASCADE, kun INTEGER NOT NULL,
  sabab TEXT, holat TEXT NOT NULL DEFAULT 'yangi', javob TEXT, at TEXT NOT NULL, javob_at TEXT);
CREATE TABLE IF NOT EXISTS kb_esl(ijara_id INTEGER NOT NULL, kalit TEXT NOT NULL, at TEXT, PRIMARY KEY(ijara_id, kalit));
CREATE TABLE IF NOT EXISTS kb_oqish(kitob_id INTEGER NOT NULL, user_id INTEGER, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kb_resurs(
  id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, egasi TEXT, kafedra TEXT,
  nomi TEXT NOT NULL, tur TEXT NOT NULL, fan TEXT, kurs INTEGER, tavsif TEXT, havola TEXT, fayl TEXT, fayl_nomi TEXT,
  fayl_mime TEXT, fayl_hajm INTEGER, korinish TEXT NOT NULL DEFAULT 'kafedra', yuklab INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL);
"""

_READY: set = set()


def ensure(con):
    key = con.execute("PRAGMA database_list").fetchone()[2]
    if key in _READY:
        return
    con.executescript(SCHEMA)
    con.commit()
    _READY.add(key)


# ------------------------------------------------------------------ yordamchilar
def local_now():
    return datetime.now(timezone.utc) + timedelta(hours=config.TZ_HOURS)


def today() -> date:
    return local_now().date()


def pdate(s, name="Sana") -> date:
    try:
        return date.fromisoformat(str(s or "")[:10])
    except ValueError:
        raise HTTPException(400, f"{name} noto‘g‘ri (YYYY-MM-DD)")


def dd(s) -> str:
    s = str(s or "")[:10]
    return ".".join(reversed(s.split("-"))) if s else "—"


def rules(con) -> dict:
    R = json.loads(json.dumps(DEFAULT_RULES))
    try:
        R.update(json.loads(db.get_setting(con, "kb_qoidalar", "{}") or "{}"))
    except ValueError:
        pass
    return R


def template(con) -> dict:
    try:
        t = json.loads(db.get_setting(con, "kb_shablon", "") or "{}")
    except ValueError:
        t = {}
    return {"matn": t.get("matn") or DEFAULT_TEMPLATE, "namuna_tasdiq": bool(t.get("namuna_tasdiq")),
            "shahar": t.get("shahar") or "Navoiy shahri", "standart": not t.get("matn")}


def fdir():
    p = config.DATA_DIR / "kutubxona"
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_file(data: bytes, ext: str) -> str:
    name = secrets.token_hex(12) + "." + re.sub(r"[^a-z0-9]", "", ext.lower())[:6]
    (fdir() / name).write_bytes(data)
    return name


def read_file(name: str) -> bytes:
    if not name or not re.fullmatch(r"[0-9a-f]{24}\.[a-z0-9]{1,6}", name):
        raise HTTPException(404, "Fayl topilmadi")
    p = fdir() / name
    if not p.exists():
        raise HTTPException(404, "Fayl topilmadi")
    return p.read_bytes()


def drop_file(name):
    try:
        if name and re.fullmatch(r"[0-9a-f]{24}\.[a-z0-9]{1,6}", name):
            (fdir() / name).unlink(missing_ok=True)
    except OSError:
        pass


def ext_of(fn: str) -> str:
    m = re.search(r"\.([A-Za-z0-9]{1,6})$", fn or "")
    return m.group(1).lower() if m else ""


def photo_ok(data: bytes, mime: str) -> str:
    mime = (mime or "").lower().replace("image/jpg", "image/jpeg")
    if mime not in PHOTO_MIME:
        raise HTTPException(400, "Rasm JPG, PNG, WEBP yoki HEIC bo‘lishi kerak")
    if not data or len(data) > MAX_PHOTO:
        raise HTTPException(400, "Rasm hajmi 10 MB dan oshmasligi kerak")
    sig = {"image/jpeg": (b"\xff\xd8",), "image/png": (b"\x89PNG",), "image/webp": (b"RIFF",)}
    if mime in sig and not data.startswith(sig[mime]):
        raise HTTPException(400, "Fayl rasm emas yoki buzilgan")
    return mime


def pdf_ok(data: bytes, limit=MAX_PDF):
    if not data or not data.lstrip()[:5].startswith(b"%PDF"):
        raise HTTPException(400, "Fayl PDF bo‘lishi kerak")
    if len(data) > limit:
        raise HTTPException(400, f"PDF hajmi {limit // MB} MB dan oshmasligi kerak")


def disp(fn: str, inline=True) -> dict:
    from urllib.parse import quote
    safe = re.sub(r"[^\w.\-]", "_", fn or "fayl")[:80] or "fayl"
    return {"Content-Disposition": f"{'inline' if inline else 'attachment'}; filename=\"{safe}\"; filename*=UTF-8''{quote(fn or safe)}"}


def mask_id(s):
    return None


def student_info(con, sid: int) -> dict:
    r = con.execute("""SELECT s.id, r.full_name, g.name guruh, g.course, g.faculty_id fid, f.name fakultet,
                       (SELECT u.full_name FROM users u WHERE u.student_id=s.id AND u.role='talaba' ORDER BY u.id LIMIT 1) ufio,
                       (SELECT u.id FROM users u WHERE u.student_id=s.id AND u.role='talaba' ORDER BY u.id LIMIT 1) uid,
                       (SELECT u.login FROM users u WHERE u.student_id=s.id AND u.role='talaba' ORDER BY u.id LIMIT 1) ulogin
                       FROM students s LEFT JOIN roster r ON r.student_id=s.id LEFT JOIN groups_ g ON g.id=s.group_id
                       LEFT JOIN faculties f ON f.id=g.faculty_id WHERE s.id=?""", (sid,)).fetchone()
    if not r:
        raise HTTPException(404, "Talaba topilmadi")
    d = dict(r)
    d["fio"] = d["full_name"] or d["ufio"] or f"Talaba #{sid}"
    return d


def faol_count(con, sid) -> int:
    return con.execute(f"SELECT COUNT(*) FROM kb_ijara WHERE student_id=? AND holat IN {FAOL_HOLAT}", (sid,)).fetchone()[0]


def busy_copy(con, nid, except_id=None) -> bool:
    return bool(con.execute(f"SELECT 1 FROM kb_ijara WHERE nusxa_id=? AND holat IN {FAOL_HOLAT} AND id<>?",
                            (nid, except_id or 0)).fetchone())


def book_avail(con, kid) -> dict:
    r = con.execute(f"""SELECT COUNT(*) jami,
        SUM(CASE WHEN n.faol=1 AND n.holat<>'yoqolgan' AND NOT EXISTS(SELECT 1 FROM kb_ijara i WHERE i.nusxa_id=n.id AND i.holat IN {FAOL_HOLAT}) THEN 1 ELSE 0 END) bosh
        FROM kb_nusxa n WHERE n.kitob_id=? AND n.faol=1""", (kid,)).fetchone()
    return {"jami": r["jami"] or 0, "bosh": r["bosh"] or 0}


def kech(i, bugun: date) -> int:
    if i["holat"] == "faol":
        return max(0, (bugun - date.fromisoformat(i["qaytarish"])).days)
    if i["holat"] == "qaytarildi" and i["qaytdi_sana"]:
        return max(0, (date.fromisoformat(i["qaytdi_sana"]) - date.fromisoformat(i["qaytarish"])).days)
    return 0


def ijara_dict(con, i, bugun=None, full=False) -> dict:
    bugun = bugun or today()
    d = dict(i)
    for k in ("matn", "imzo_fayl"):
        d.pop(k, None)
    d["imzo_bor"] = bool(i["imzo_fayl"])
    d["holat_nomi"] = HOLAT_NOMI.get(i["holat"], i["holat"])
    d["kechikkan"] = kech(i, bugun)
    d["qoldi"] = (date.fromisoformat(i["qaytarish"]) - bugun).days if i["holat"] in FAOL_HOLAT else None
    k = con.execute("SELECT nomi, muallif, yil, isbn, muqova FROM kb_kitob WHERE id=?", (i["kitob_id"],)).fetchone()
    n = con.execute("SELECT inv_no, joy FROM kb_nusxa WHERE id=?", (i["nusxa_id"],)).fetchone()
    d["kitob"] = dict(k) if k else {}
    d["kitob"]["muqova"] = bool(k and k["muqova"])
    d["inv_no"] = n["inv_no"] if n else None
    d["joy"] = n["joy"] if n else None
    if full:
        d["rasmlar"] = [dict(r) for r in con.execute("SELECT id, bosqich, izoh, at FROM kb_rasm WHERE ijara_id=? ORDER BY id", (i["id"],))]
        d["uzaytirish"] = [dict(r) for r in con.execute("SELECT * FROM kb_uzaytir WHERE ijara_id=? ORDER BY id DESC", (i["id"],))]
    else:
        d["rasm_soni"] = con.execute("SELECT COUNT(*) FROM kb_rasm WHERE ijara_id=? AND bosqich='berish'", (i["id"],)).fetchone()[0]
        d["uzaytir_kutilmoqda"] = bool(con.execute("SELECT 1 FROM kb_uzaytir WHERE ijara_id=? AND holat='yangi'", (i["id"],)).fetchone())
    return d


def render(con, i) -> str:
    T = template(con)
    k = con.execute("SELECT * FROM kb_kitob WHERE id=?", (i["kitob_id"],)).fetchone()
    n = con.execute("SELECT * FROM kb_nusxa WHERE id=?", (i["nusxa_id"],)).fetchone()
    st = student_info(con, i["student_id"])
    R = rules(con)
    rasm = con.execute("SELECT COUNT(*) FROM kb_rasm WHERE ijara_id=? AND bosqich='berish'", (i["id"],)).fetchone()[0]
    login = st.get("ulogin") or ""
    vals = {"raqam": i["raqam"], "sana": dd(i["created_at"]), "shahar": T["shahar"],
            "muassasa": db.get_setting(con, "institution", "") or "", "kutubxonachi": i["kutubxonachi"] or "",
            "talaba": i["fio"] or st["fio"], "talaba_id": (login[:4] + "•••" + login[-3:]) if len(login) > 7 else (login or "—"),
            "guruh": i["guruh"] or st.get("guruh") or "—", "fakultet": st.get("fakultet") or "—",
            "kitob": k["nomi"] if k else "", "muallif": (k["muallif"] if k else "") or "—", "yil": (k["yil"] if k else "") or "—",
            "isbn": (k["isbn"] if k else "") or "—", "inv": n["inv_no"] if n else "—", "berish": dd(i["berish"]),
            "qaytarish": dd(i["qaytarish"]), "kun": (date.fromisoformat(i["qaytarish"]) - date.fromisoformat(i["berish"])).days,
            "holat": KITOB_HOLAT.get(i["kitob_holat"] or "", i["kitob_holat"] or "—"), "holat_izoh": i["holat_izoh"] or "",
            "rasm_soni": rasm, "jarima": R.get("jarima_matn") or ""}
    return re.sub(r"\{(\w+)\}", lambda m: str(vals.get(m.group(1), m.group(0))), T["matn"])


def notify(con, uid, text):
    if not uid or not rules(con).get("tg"):
        return False
    try:
        from . import telegram_bot as TG
        return TG.notify_user(con, uid, text)
    except Exception:
        return False


def eslatmalar(con, force=False) -> dict:
    """Kuniga bir marta (09:00 dan keyin): qaytarish muddati yaqinlashgan va o‘tgan ijaralar bo‘yicha Telegram eslatmasi."""
    t = local_now()
    day = t.date().isoformat()
    if not force and (t.hour < 9 or db.get_setting(con, "kb_esl_kun", "") == day):
        return {"sent": 0}
    db.set_setting(con, "kb_esl_kun", day)
    con.commit()
    R = rules(con)
    if not R.get("tg"):
        return {"sent": 0, "off": True}
    sent = 0
    for i in con.execute("""SELECT i.*, k.nomi FROM kb_ijara i JOIN kb_kitob k ON k.id=i.kitob_id WHERE i.holat='faol'""").fetchall():
        qoldi = (date.fromisoformat(i["qaytarish"]) - t.date()).days
        if qoldi in R.get("eslatma_kunlar", []):
            kalit, txt = f"{day}:m", (f"📚 Eslatma: «{i['nomi']}» kitobini {dd(i['qaytarish'])} gacha kutubxonaga qaytarishingiz kerak"
                                      + (f" ({qoldi} kun qoldi)." if qoldi else " – bugun oxirgi kun."))
        elif qoldi < 0 and (-qoldi) % 3 == 1:
            kalit, txt = f"{day}:k", f"⚠️ «{i['nomi']}» kitobini qaytarish muddati {-qoldi} kun o‘tdi ({dd(i['qaytarish'])}). Iltimos, kutubxonaga qaytaring."
        else:
            continue
        if con.execute("SELECT 1 FROM kb_esl WHERE ijara_id=? AND kalit=?", (i["id"], kalit)).fetchone():
            continue
        u = con.execute("SELECT id FROM users WHERE student_id=? AND role='talaba'", (i["student_id"],)).fetchone()
        if u and notify(con, u["id"], txt):
            sent += 1
        con.execute("INSERT OR IGNORE INTO kb_esl VALUES(?,?,?)", (i["id"], kalit, db.now()))
    con.commit()
    return {"sent": sent}


# ------------------------------------------------------------------ katalog importi
IMPORT_COLS = {"nomi": ("nomi", "kitob nomi", "sarlavha", "title", "название", "kitob"),
               "muallif": ("muallif", "mualliflar", "author", "автор"),
               "yil": ("yil", "nashr yili", "year", "год"),
               "nashriyot": ("nashriyot", "publisher", "издательство"),
               "isbn": ("isbn",), "til": ("til", "language", "язык"), "fan": ("fan", "soha", "kategoriya", "subject", "предмет"),
               "udk": ("udk", "bbk", "udk/bbk", "удк"),
               "nusxa": ("nusxa", "nusxa soni", "soni", "copies", "количество"),
               "inv": ("inventar", "inventar raqami", "inv", "inv no", "инвентарный номер"),
               "joy": ("joy", "javon", "shelf", "полка"), "havola": ("havola", "link", "url", "ссылка"),
               "tavsif": ("tavsif", "izoh", "description", "описание")}


def import_catalog(con, fn: str, data: bytes, uid: int) -> dict:
    head, rows = importer.read_table(fn, data)
    norm = [importer._norm(h) for h in head]
    idx = {}
    for key, names in IMPORT_COLS.items():
        for j, h in enumerate(norm):
            if h in names or any(h.startswith(n) for n in names if len(n) > 3):
                idx.setdefault(key, j)
    if "nomi" not in idx:
        raise ValueError("Faylda «Nomi» ustuni topilmadi")
    g = lambda r, k: (str(r[idx[k]]).strip() if k in idx and idx[k] < len(r) and r[idx[k]] is not None else "")
    added = updated = copies = skipped = 0
    for r in rows:
        nomi = g(r, "nomi")
        if not nomi:
            skipped += 1
            continue
        muallif = g(r, "muallif")
        yil = re.sub(r"\D", "", g(r, "yil"))[:4]
        ex = con.execute("SELECT id FROM kb_kitob WHERE lower(nomi)=lower(?) AND lower(coalesce(muallif,''))=lower(?) AND faol=1",
                         (nomi, muallif)).fetchone()
        vals = (g(r, "nashriyot") or None, g(r, "isbn") or None, g(r, "til") or None, g(r, "fan") or None, g(r, "udk") or None,
                g(r, "havola") or None, g(r, "tavsif") or None)
        if ex:
            kid = ex["id"]
            con.execute("""UPDATE kb_kitob SET nashriyot=coalesce(?,nashriyot), isbn=coalesce(?,isbn), til=coalesce(?,til),
                fan=coalesce(?,fan), udk=coalesce(?,udk), havola=coalesce(?,havola), tavsif=coalesce(?,tavsif), updated_at=? WHERE id=?""",
                        vals + (db.now(), kid))
            updated += 1
        else:
            kid = con.execute("""INSERT INTO kb_kitob(nomi,muallif,yil,nashriyot,isbn,til,fan,udk,havola,tavsif,created_by,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""", (nomi, muallif or None, int(yil) if yil else None) + vals + (uid, db.now())).lastrowid
            added += 1
        invs = [x.strip() for x in re.split(r"[;,\n]", g(r, "inv")) if x.strip()]
        try:
            n = int(float(g(r, "nusxa") or 0))
        except ValueError:
            n = 0
        if not invs and n > 0:
            have = con.execute("SELECT COUNT(*) FROM kb_nusxa WHERE kitob_id=?", (kid,)).fetchone()[0]
            invs = [f"K{kid:05d}-{have + j + 1}" for j in range(max(0, n - have))]
        for inv in invs[:500]:
            if not con.execute("SELECT 1 FROM kb_nusxa WHERE inv_no=?", (inv,)).fetchone():
                con.execute("INSERT INTO kb_nusxa(kitob_id,inv_no,joy,created_at) VALUES(?,?,?,?)", (kid, inv, g(r, "joy") or None, db.now()))
                copies += 1
    con.commit()
    return {"qoshildi": added, "yangilandi": updated, "nusxa": copies, "otkazildi": skipped, "qator": len(rows)}


def import_template() -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Katalog"
    head = ["Nomi", "Muallif", "Yil", "Nashriyot", "ISBN", "Til", "Fan", "UDK", "Nusxa soni", "Inventar raqami", "Joy", "Havola", "Tavsif"]
    ws.append(head)
    ws.append(["Axborot texnologiyalari", "A. Karimov", 2022, "O‘zbekiston", "978-9943-00-000-0", "o‘zbek", "Informatika", "004",
               2, "INV-0001; INV-0002", "A-3 javon", "", "Darslik"])
    ws.append(["Raqamli etika asoslari", "B. Rahimova", 2024, "Fan", "", "o‘zbek", "Pedagogika", "", 1, "", "B-1", "https://…", ""])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="0F766E")
    for col, w in zip("ABCDEFGHIJKLM", (36, 22, 8, 18, 20, 10, 16, 8, 11, 22, 12, 24, 24)):
        ws.column_dimensions[col].width = w
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def loans_excel(rows: list) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Ijaralar"
    head = ["Raqam", "Talaba", "Guruh", "Kitob", "Inventar", "Berilgan", "Qaytarish", "Holat", "Kechikish (kun)", "Qaytarilgan", "Qaytishdagi holat"]
    ws.append(head)
    for r in rows:
        ws.append([r["raqam"], r["fio"], r["guruh"], r["kitob"].get("nomi"), r["inv_no"], dd(r["berish"]), dd(r["qaytarish"]),
                   r["holat_nomi"], r["kechikkan"] or 0, dd(r["qaytdi_sana"]) if r["qaytdi_sana"] else "",
                   KITOB_HOLAT.get(r["qaytish_holat"] or "", "")])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="0F766E")
    for col, w in zip("ABCDEFGHIJK", (16, 30, 12, 36, 14, 12, 12, 24, 10, 12, 18)):
        ws.column_dimensions[col].width = w
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


# ------------------------------------------------------------------ modellar
class NusxaIn(BaseModel):
    inv_no: str
    joy: str | None = None
    holat: str = "yaxshi"
    izoh: str | None = None
    faol: int | None = None


class IjaraIn(BaseModel):
    student_id: int
    nusxa_id: int
    berish: str | None = None
    qaytarish: str | None = None
    kitob_holat: str = "yaxshi"
    holat_izoh: str | None = None
    sorov_id: int | None = None


class MatnIn(BaseModel):
    matn: str | None = None


class QaytarIn(BaseModel):
    sana: str | None = None
    holat: str = "yaxshi"
    izoh: str | None = None
    tasdiq: bool = False


class SorovIn(BaseModel):
    kitob_id: int
    izoh: str | None = None


class SorovJavob(BaseModel):
    holat: str
    javob: str | None = None


class UzaytirIn(BaseModel):
    kun: int = 7
    sabab: str | None = None


class UzJavob(BaseModel):
    qabul: bool
    kun: int | None = None
    javob: str | None = None


class ShablonIn(BaseModel):
    matn: str | None = None
    shahar: str | None = None
    namuna_tasdiq: bool | None = None
    standart: bool = False


class RolIn(BaseModel):
    user_id: int | None = None
    yangi_login: str | None = None
    yangi_parol: str | None = None
    yangi_fio: str | None = None


# ------------------------------------------------------------------ marshrutlar
def register(app, M):
    role, get_con, current_user = M.role, M.get_con, M.current_user
    try:
        from . import hujjat as HJ
        HJ.KINDS.setdefault("kutubxona", "Kutubxona ijara shartnomasi")
    except Exception:
        HJ = None

    def kcon(con=Depends(get_con)):
        ensure(con)
        return con

    def ip(request: Request):
        return request.client.host if request.client else "-"

    def is_lib(con, u) -> bool:
        if u["role"] == "admin":
            return True
        if u["role"] == "talaba":
            return False
        return bool(con.execute("SELECT 1 FROM sa_rol WHERE user_id=? AND rol=?", (u["id"], ROL)).fetchone())

    def lib(u=Depends(current_user), con=Depends(kcon)):
        if not is_lib(con, u):
            raise HTTPException(403, "Bu amal faqat kutubxonachi uchun")
        return u

    def viewer(u=Depends(current_user), con=Depends(kcon)):
        if not (is_lib(con, u) or u["role"] == "rahbariyat"):
            raise HTTPException(403, "Ruxsat yo‘q")
        return u

    def student(u=Depends(role("talaba"))):
        if not u["student_id"]:
            raise HTTPException(400, "Hisobingiz talaba ro‘yxatiga bog‘lanmagan")
        return u

    def get_ijara(con, iid):
        i = con.execute("SELECT * FROM kb_ijara WHERE id=?", (iid,)).fetchone()
        if not i:
            raise HTTPException(404, "Shartnoma topilmadi")
        return i

    def own_or_lib(con, u, i):
        if u["role"] == "talaba":
            if u["student_id"] != i["student_id"]:
                raise HTTPException(403, "Bu shartnoma sizniki emas")
        elif not (is_lib(con, u) or u["role"] == "rahbariyat"):
            raise HTTPException(403, "Ruxsat yo‘q")

    def touch(con, iid, **kw):
        kw["updated_at"] = db.now()
        con.execute("UPDATE kb_ijara SET " + ",".join(f"{k}=?" for k in kw) + " WHERE id=?", tuple(kw.values()) + (iid,))
        con.commit()

    def suid(con, sid):
        r = con.execute("SELECT id FROM users WHERE student_id=? AND role='talaba' ORDER BY id LIMIT 1", (sid,)).fetchone()
        return r["id"] if r else None

    # --- kim
    @app.get("/api/kutubxona/men", tags=["Kutubxona"])
    def kb_men(u=Depends(current_user), con=Depends(kcon)):
        L = is_lib(con, u)
        return {"rol": u["role"], "kutubxonachi": L, "admin": u["role"] == "admin",
                "faqat": bool(L and con.execute("SELECT 1 FROM kb_faqat WHERE user_id=?", (u["id"],)).fetchone()),
                "kafedra": (u["kafedra"] if "kafedra" in u.keys() else None), "qoidalar": rules(con)}

    # --- katalog
    @app.get("/api/kutubxona/kitoblar", tags=["Kutubxona"])
    def kb_books(q: str = "", tur: str = "", fan: str = "", u=Depends(current_user), con=Depends(kcon)):
        w, a = ["k.faol=1"], []
        for word in [x for x in re.split(r"\s+", q.strip().lower()) if x][:6]:
            w.append("(lower(k.nomi) LIKE ? OR lower(coalesce(k.muallif,'')) LIKE ? OR lower(coalesce(k.isbn,'')) LIKE ? OR lower(coalesce(k.fan,'')) LIKE ? "
                     "OR EXISTS(SELECT 1 FROM kb_nusxa n WHERE n.kitob_id=k.id AND lower(n.inv_no) LIKE ?))")
            a += [f"%{word}%"] * 5
        if tur == "elektron":
            w.append("k.fayl IS NOT NULL")
        elif tur == "havola":
            w.append("k.havola IS NOT NULL AND k.havola<>''")
        elif tur == "bosma":
            w.append("EXISTS(SELECT 1 FROM kb_nusxa n WHERE n.kitob_id=k.id AND n.faol=1)")
        if fan:
            w.append("k.fan=?")
            a.append(fan)
        rows = con.execute(f"SELECT k.* FROM kb_kitob k WHERE {' AND '.join(w)} ORDER BY k.nomi COLLATE NOCASE LIMIT 600", a).fetchall()
        out = []
        for r in rows:
            d = {k: r[k] for k in ("id", "nomi", "muallif", "yil", "nashriyot", "isbn", "til", "fan", "tavsif", "udk", "havola",
                                   "fayl_nomi", "fayl_mime", "fayl_hajm", "oqildi")}
            d["elektron"] = bool(r["fayl"])
            d["muqova"] = bool(r["muqova"])
            d.update(book_avail(con, r["id"]))
            out.append(d)
        fanlar = [x[0] for x in con.execute("SELECT DISTINCT fan FROM kb_kitob WHERE faol=1 AND fan IS NOT NULL AND fan<>'' ORDER BY fan")]
        return {"kitoblar": out, "fanlar": fanlar}

    @app.get("/api/kutubxona/kitob/{kid}", tags=["Kutubxona"])
    def kb_book(kid: int, u=Depends(current_user), con=Depends(kcon)):
        r = con.execute("SELECT * FROM kb_kitob WHERE id=?", (kid,)).fetchone()
        if not r or (not r["faol"] and not is_lib(con, u)):
            raise HTTPException(404, "Kitob topilmadi")
        d = {k: r[k] for k in r.keys() if k not in ("fayl", "muqova")}
        d["elektron"], d["muqova"] = bool(r["fayl"]), bool(r["muqova"])
        d.update(book_avail(con, kid))
        if is_lib(con, u):
            d["nusxalar"] = []
            for n in con.execute("SELECT * FROM kb_nusxa WHERE kitob_id=? ORDER BY faol DESC, inv_no", (kid,)):
                x = dict(n)
                a = con.execute(f"SELECT id, raqam, fio, holat, qaytarish FROM kb_ijara WHERE nusxa_id=? AND holat IN {FAOL_HOLAT}", (n["id"],)).fetchone()
                x["ijara"] = dict(a) if a else None
                x["ijaralar_soni"] = con.execute("SELECT COUNT(*) FROM kb_ijara WHERE nusxa_id=? AND holat<>'bekor'", (n["id"],)).fetchone()[0]
                d["nusxalar"].append(x)
        if u["role"] == "talaba" and u["student_id"]:
            s = con.execute("SELECT id, holat FROM kb_sorov WHERE kitob_id=? AND student_id=? AND holat='yangi'", (kid, u["student_id"])).fetchone()
            d["mening_sorovim"] = dict(s) if s else None
        return d

    @app.get("/api/kutubxona/kitob/{kid}/fayl", tags=["Kutubxona"])
    def kb_book_file(kid: int, yuklab: int = 0, u=Depends(current_user), con=Depends(kcon)):
        r = con.execute("SELECT fayl, fayl_nomi, fayl_mime, faol FROM kb_kitob WHERE id=?", (kid,)).fetchone()
        if not r or not r["fayl"] or not r["faol"]:
            raise HTTPException(404, "Elektron nusxa yo‘q")
        data = read_file(r["fayl"])
        con.execute("UPDATE kb_kitob SET oqildi=oqildi+1 WHERE id=?", (kid,))
        con.execute("INSERT INTO kb_oqish VALUES(?,?,?)", (kid, u["id"], db.now()))
        con.commit()
        return Response(data, media_type=r["fayl_mime"] or "application/octet-stream", headers=disp(r["fayl_nomi"], not yuklab))

    @app.get("/api/kutubxona/kitob/{kid}/muqova", tags=["Kutubxona"])
    def kb_cover(kid: int, u=Depends(current_user), con=Depends(kcon)):
        r = con.execute("SELECT muqova, muqova_mime FROM kb_kitob WHERE id=?", (kid,)).fetchone()
        if not r or not r["muqova"]:
            raise HTTPException(404, "Muqova yo‘q")
        return Response(read_file(r["muqova"]), media_type=r["muqova_mime"] or "image/jpeg", headers={"Cache-Control": "private, max-age=86400"})

    async def book_form(con, request, kid=None):
        f = await request.form()
        g = lambda k: (str(f.get(k) or "").strip() or None)
        nomi = g("nomi")
        if not nomi:
            raise HTTPException(400, "Kitob nomini kiriting")
        havola = g("havola")
        if havola and not re.match(r"^https?://\S{3,}$", havola):
            raise HTTPException(400, "Havola http:// yoki https:// bilan boshlanishi kerak")
        yil = re.sub(r"\D", "", g("yil") or "")[:4]
        vals = {"nomi": nomi[:300], "muallif": g("muallif"), "yil": int(yil) if yil else None, "nashriyot": g("nashriyot"),
                "isbn": g("isbn"), "til": g("til"), "fan": g("fan"), "tavsif": (g("tavsif") or "")[:3000] or None, "udk": g("udk"),
                "havola": havola}
        old = con.execute("SELECT * FROM kb_kitob WHERE id=?", (kid,)).fetchone() if kid else None
        fl = f.get("fayl")
        if fl is not None and hasattr(fl, "read") and getattr(fl, "filename", ""):
            data = await fl.read()
            ext = ext_of(fl.filename)
            if ext not in EBOOK_EXT:
                raise HTTPException(400, "Elektron kitob PDF, EPUB, DJVU, DOC yoki DOCX bo‘lishi kerak")
            if not data or len(data) > MAX_EBOOK:
                raise HTTPException(400, f"Fayl hajmi {MAX_EBOOK // MB} MB dan oshmasligi kerak")
            if ext == "pdf":
                pdf_ok(data, MAX_EBOOK)
            mime = {"pdf": "application/pdf", "epub": "application/epub+zip", "djvu": "image/vnd.djvu", "doc": "application/msword",
                    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}[ext]
            vals.update(fayl=save_file(data, ext), fayl_nomi=fl.filename[:200], fayl_mime=mime, fayl_hajm=len(data))
            if old:
                drop_file(old["fayl"])
        elif g("fayl_ochir") and old:
            drop_file(old["fayl"])
            vals.update(fayl=None, fayl_nomi=None, fayl_mime=None, fayl_hajm=None)
        mq = f.get("muqova")
        if mq is not None and hasattr(mq, "read") and getattr(mq, "filename", ""):
            data = await mq.read()
            mime = photo_ok(data, mq.content_type)
            vals.update(muqova=save_file(data, PHOTO_MIME[mime]), muqova_mime=mime)
            if old:
                drop_file(old["muqova"])
        return vals, f

    @app.post("/api/kutubxona/kitob", tags=["Kutubxona"])
    async def kb_book_add(request: Request, u=Depends(lib), con=Depends(kcon)):
        vals, f = await book_form(con, request)
        vals.update(created_by=u["id"], created_at=db.now())
        kid = con.execute(f"INSERT INTO kb_kitob({','.join(vals)}) VALUES({','.join('?' * len(vals))})", tuple(vals.values())).lastrowid
        n = 0
        for inv in [x.strip() for x in re.split(r"[;,\n]", str(f.get("inv") or "")) if x.strip()][:300]:
            if con.execute("SELECT 1 FROM kb_nusxa WHERE inv_no=?", (inv,)).fetchone():
                con.rollback()
                raise HTTPException(400, f"Inventar raqami {inv} allaqachon mavjud")
            con.execute("INSERT INTO kb_nusxa(kitob_id,inv_no,joy,created_at) VALUES(?,?,?,?)", (kid, inv, str(f.get("joy") or "").strip() or None, db.now()))
            n += 1
        con.commit()
        SEC.audit(con, u, "kutubxona_kitob", {"id": kid, "nomi": vals["nomi"], "nusxa": n}, ip(request))
        return {"id": kid, "nusxa": n}

    @app.put("/api/kutubxona/kitob/{kid}", tags=["Kutubxona"])
    async def kb_book_edit(kid: int, request: Request, u=Depends(lib), con=Depends(kcon)):
        if not con.execute("SELECT 1 FROM kb_kitob WHERE id=?", (kid,)).fetchone():
            raise HTTPException(404, "Kitob topilmadi")
        vals, _ = await book_form(con, request, kid)
        vals["updated_at"] = db.now()
        con.execute("UPDATE kb_kitob SET " + ",".join(f"{k}=?" for k in vals) + " WHERE id=?", tuple(vals.values()) + (kid,))
        con.commit()
        SEC.audit(con, u, "kutubxona_kitob_tahrir", {"id": kid, "nomi": vals["nomi"]}, ip(request))
        return {"ok": True}

    @app.delete("/api/kutubxona/kitob/{kid}", tags=["Kutubxona"])
    def kb_book_del(kid: int, request: Request, u=Depends(lib), con=Depends(kcon)):
        r = con.execute("SELECT * FROM kb_kitob WHERE id=?", (kid,)).fetchone()
        if not r:
            raise HTTPException(404, "Kitob topilmadi")
        if con.execute(f"SELECT 1 FROM kb_ijara WHERE kitob_id=? AND holat IN {FAOL_HOLAT}", (kid,)).fetchone():
            raise HTTPException(400, "Bu kitob hozir ijarada – avval qaytarilishi kerak")
        if con.execute("SELECT 1 FROM kb_ijara WHERE kitob_id=?", (kid,)).fetchone():
            con.execute("UPDATE kb_kitob SET faol=0, updated_at=? WHERE id=?", (db.now(), kid))  # tarix saqlanadi
            con.execute("UPDATE kb_nusxa SET faol=0 WHERE kitob_id=?", (kid,))
        else:
            con.execute("DELETE FROM kb_kitob WHERE id=?", (kid,))
            drop_file(r["fayl"]), drop_file(r["muqova"])
        con.commit()
        SEC.audit(con, u, "kutubxona_kitob_ochirildi", {"id": kid, "nomi": r["nomi"]}, ip(request))
        return {"ok": True}

    @app.post("/api/kutubxona/kitob/{kid}/nusxa", tags=["Kutubxona"])
    def kb_copy_add(kid: int, b: NusxaIn, request: Request, u=Depends(lib), con=Depends(kcon)):
        if not con.execute("SELECT 1 FROM kb_kitob WHERE id=? AND faol=1", (kid,)).fetchone():
            raise HTTPException(404, "Kitob topilmadi")
        inv = b.inv_no.strip()
        if not inv:
            raise HTTPException(400, "Inventar raqamini kiriting")
        if con.execute("SELECT 1 FROM kb_nusxa WHERE inv_no=?", (inv,)).fetchone():
            raise HTTPException(400, f"Inventar raqami {inv} allaqachon mavjud")
        if b.holat not in KITOB_HOLAT:
            raise HTTPException(400, "Holat noto‘g‘ri")
        nid = con.execute("INSERT INTO kb_nusxa(kitob_id,inv_no,joy,holat,izoh,created_at) VALUES(?,?,?,?,?,?)",
                          (kid, inv[:60], b.joy, b.holat, b.izoh, db.now())).lastrowid
        con.commit()
        SEC.audit(con, u, "kutubxona_nusxa", {"kitob": kid, "inv": inv}, ip(request))
        return {"id": nid}

    @app.patch("/api/kutubxona/nusxa/{nid}", tags=["Kutubxona"])
    def kb_copy_edit(nid: int, b: NusxaIn, request: Request, u=Depends(lib), con=Depends(kcon)):
        n = con.execute("SELECT * FROM kb_nusxa WHERE id=?", (nid,)).fetchone()
        if not n:
            raise HTTPException(404, "Nusxa topilmadi")
        inv = b.inv_no.strip()
        if not inv or con.execute("SELECT 1 FROM kb_nusxa WHERE inv_no=? AND id<>?", (inv, nid)).fetchone():
            raise HTTPException(400, "Inventar raqami bo‘sh yoki band")
        if b.holat not in KITOB_HOLAT:
            raise HTTPException(400, "Holat noto‘g‘ri")
        faol = n["faol"] if b.faol is None else (1 if b.faol else 0)
        if (not faol or b.holat == "yoqolgan") and busy_copy(con, nid):
            raise HTTPException(400, "Nusxa hozir ijarada")
        con.execute("UPDATE kb_nusxa SET inv_no=?, joy=?, holat=?, izoh=?, faol=? WHERE id=?", (inv[:60], b.joy, b.holat, b.izoh, faol, nid))
        con.commit()
        SEC.audit(con, u, "kutubxona_nusxa_tahrir", {"id": nid, "inv": inv, "holat": b.holat, "faol": faol}, ip(request))
        return {"ok": True}

    @app.delete("/api/kutubxona/nusxa/{nid}", tags=["Kutubxona"])
    def kb_copy_del(nid: int, request: Request, u=Depends(lib), con=Depends(kcon)):
        n = con.execute("SELECT * FROM kb_nusxa WHERE id=?", (nid,)).fetchone()
        if not n:
            raise HTTPException(404, "Nusxa topilmadi")
        if busy_copy(con, nid):
            raise HTTPException(400, "Nusxa hozir ijarada")
        if con.execute("SELECT 1 FROM kb_ijara WHERE nusxa_id=?", (nid,)).fetchone():
            con.execute("UPDATE kb_nusxa SET faol=0 WHERE id=?", (nid,))
        else:
            con.execute("DELETE FROM kb_nusxa WHERE id=?", (nid,))
        con.commit()
        SEC.audit(con, u, "kutubxona_nusxa_ochirildi", {"id": nid, "inv": n["inv_no"]}, ip(request))
        return {"ok": True}

    @app.post("/api/kutubxona/import", tags=["Kutubxona"])
    async def kb_import(request: Request, file: UploadFile = File(...), u=Depends(lib), con=Depends(kcon)):
        data = await file.read()
        try:
            res = import_catalog(con, file.filename or "katalog.xlsx", data, u["id"])
        except ValueError as e:
            raise HTTPException(400, str(e))
        SEC.audit(con, u, "kutubxona_import", res, ip(request))
        return res

    @app.get("/api/kutubxona/import/shablon", tags=["Kutubxona"])
    def kb_import_tpl(u=Depends(lib)):
        return Response(import_template(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="kutubxona_katalog_shablon.xlsx"'})

    # --- talabalar qidiruvi (kutubxonachi)
    @app.get("/api/kutubxona/talabalar", tags=["Kutubxona"])
    def kb_students(q: str = "", u=Depends(lib), con=Depends(kcon)):
        q = q.strip()
        if len(q) < 2:
            return {"talabalar": []}
        ids = []
        if re.fullmatch(r"\d{6,20}", q):
            r = con.execute("SELECT id FROM students WHERE pseudonym=?", (SEC.pseudonym(con, q),)).fetchone()
            if r:
                ids.append(r["id"])
            ids += [x[0] for x in con.execute("SELECT student_id FROM users WHERE role='talaba' AND login=? AND student_id IS NOT NULL", (q,))]
        like = f"%{q.lower()}%"
        ids += [x[0] for x in con.execute("""SELECT s.id FROM students s LEFT JOIN roster r ON r.student_id=s.id LEFT JOIN groups_ g ON g.id=s.group_id
               WHERE lower(coalesce(r.full_name,'')) LIKE ? OR lower(coalesce(g.name,'')) LIKE ?
               OR EXISTS(SELECT 1 FROM users u WHERE u.student_id=s.id AND u.role='talaba' AND lower(coalesce(u.full_name,'')) LIKE ?)
               ORDER BY r.full_name LIMIT 40""", (like, like, like))]
        out, seen = [], set()
        R = rules(con)
        for sid in ids:
            if sid in seen:
                continue
            seen.add(sid)
            s = student_info(con, sid)
            qarz = con.execute("SELECT COUNT(*) FROM kb_ijara WHERE student_id=? AND holat='faol' AND qaytarish<?", (sid, today().isoformat())).fetchone()[0]
            out.append({"id": sid, "fio": s["fio"], "guruh": s["guruh"], "fakultet": s["fakultet"], "kurs": s["course"],
                        "hisob": bool(s["uid"]), "faol": faol_count(con, sid), "kechikkan": qarz, "limit": R["max_kitob"]})
        return {"talabalar": out[:40]}

    # --- band qilish so‘rovlari
    @app.post("/api/kutubxona/sorov", tags=["Kutubxona"])
    def kb_req(b: SorovIn, request: Request, u=Depends(student), con=Depends(kcon)):
        if not con.execute("SELECT 1 FROM kb_kitob WHERE id=? AND faol=1", (b.kitob_id,)).fetchone():
            raise HTTPException(404, "Kitob topilmadi")
        if book_avail(con, b.kitob_id)["jami"] == 0:
            raise HTTPException(400, "Bu kitobning bosma nusxasi yo‘q")
        if con.execute("SELECT 1 FROM kb_sorov WHERE kitob_id=? AND student_id=? AND holat='yangi'", (b.kitob_id, u["student_id"])).fetchone():
            raise HTTPException(400, "Siz bu kitobni allaqachon so‘ragansiz")
        if con.execute(f"SELECT 1 FROM kb_ijara WHERE kitob_id=? AND student_id=? AND holat IN {FAOL_HOLAT}", (b.kitob_id, u["student_id"])).fetchone():
            raise HTTPException(400, "Bu kitob sizda ijarada")
        sid = con.execute("INSERT INTO kb_sorov(kitob_id,student_id,user_id,izoh,at) VALUES(?,?,?,?,?)",
                          (b.kitob_id, u["student_id"], u["id"], (b.izoh or "")[:500] or None, db.now())).lastrowid
        con.commit()
        SEC.audit(con, u, "kutubxona_sorov", {"id": sid, "kitob": b.kitob_id}, ip(request))
        return {"id": sid}

    @app.delete("/api/kutubxona/sorov/{rid}", tags=["Kutubxona"])
    def kb_req_del(rid: int, u=Depends(student), con=Depends(kcon)):
        n = con.execute("DELETE FROM kb_sorov WHERE id=? AND student_id=? AND holat='yangi'", (rid, u["student_id"])).rowcount
        con.commit()
        if not n:
            raise HTTPException(404, "So‘rov topilmadi")
        return {"ok": True}

    @app.get("/api/kutubxona/sorovlar", tags=["Kutubxona"])
    def kb_reqs(holat: str = "yangi", u=Depends(current_user), con=Depends(kcon)):
        w, a = [], []
        if u["role"] == "talaba":
            w.append("s.student_id=?")
            a.append(u["student_id"] or -1)
        elif not is_lib(con, u):
            raise HTTPException(403, "Ruxsat yo‘q")
        if holat and holat != "hammasi":
            w.append("s.holat=?")
            a.append(holat)
        rows = con.execute(f"""SELECT s.*, k.nomi, k.muallif FROM kb_sorov s JOIN kb_kitob k ON k.id=s.kitob_id
                               {('WHERE ' + ' AND '.join(w)) if w else ''} ORDER BY s.id DESC LIMIT 300""", a).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            if u["role"] != "talaba":
                s = student_info(con, r["student_id"])
                d.update(fio=s["fio"], guruh=s["guruh"], faol=faol_count(con, r["student_id"]))
            d.update(book_avail(con, r["kitob_id"]))
            out.append(d)
        return {"sorovlar": out}

    @app.patch("/api/kutubxona/sorov/{rid}", tags=["Kutubxona"])
    def kb_req_answer(rid: int, b: SorovJavob, request: Request, u=Depends(lib), con=Depends(kcon)):
        r = con.execute("SELECT s.*, k.nomi FROM kb_sorov s JOIN kb_kitob k ON k.id=s.kitob_id WHERE s.id=?", (rid,)).fetchone()
        if not r:
            raise HTTPException(404, "So‘rov topilmadi")
        if b.holat not in ("rad", "tayyor"):
            raise HTTPException(400, "Holat noto‘g‘ri")
        con.execute("UPDATE kb_sorov SET holat=?, javob=?, javob_at=? WHERE id=?", (b.holat, (b.javob or "")[:500] or None, db.now(), rid))
        con.commit()
        notify(con, r["user_id"], (f"📚 «{r['nomi']}» kitobi tayyor – kutubxonaga keling." if b.holat == "tayyor" else
                                   f"📚 «{r['nomi']}» kitobi bo‘yicha so‘rovingiz rad etildi.") + (f"\n{b.javob}" if b.javob else ""))
        SEC.audit(con, u, "kutubxona_sorov_javob", {"id": rid, "holat": b.holat}, ip(request))
        return {"ok": True}

    # --- ijara shartnomalari
    @app.post("/api/kutubxona/ijara", tags=["Kutubxona"])
    def kb_loan_add(b: IjaraIn, request: Request, u=Depends(lib), con=Depends(kcon)):
        R = rules(con)
        st = student_info(con, b.student_id)
        n = con.execute("SELECT n.*, k.faol kfaol, k.nomi FROM kb_nusxa n JOIN kb_kitob k ON k.id=n.kitob_id WHERE n.id=?", (b.nusxa_id,)).fetchone()
        if not n or not n["faol"] or not n["kfaol"]:
            raise HTTPException(404, "Nusxa topilmadi")
        if n["holat"] == "yoqolgan":
            raise HTTPException(400, "Bu nusxa yo‘qolgan deb belgilangan")
        if busy_copy(con, b.nusxa_id):
            raise HTTPException(400, "Bu nusxa boshqa talabada (yoki shartnomasi tuzilmoqda)")
        if faol_count(con, b.student_id) >= int(R["max_kitob"]):
            raise HTTPException(400, f"Talabada {R['max_kitob']} ta kitob bor – limit to‘lgan")
        if con.execute(f"SELECT 1 FROM kb_ijara WHERE student_id=? AND kitob_id=? AND holat IN {FAOL_HOLAT}", (b.student_id, n["kitob_id"])).fetchone():
            raise HTTPException(400, "Bu kitob talabada allaqachon bor")
        if b.kitob_holat not in KITOB_HOLAT or b.kitob_holat == "yoqolgan":
            raise HTTPException(400, "Kitob holati noto‘g‘ri")
        bd = pdate(b.berish, "Berilgan sana") if b.berish else today()
        qd = pdate(b.qaytarish, "Qaytarish sanasi") if b.qaytarish else bd + timedelta(days=int(R["muddat_kun"]))
        if qd <= bd:
            raise HTTPException(400, "Qaytarish sanasi berilgan sanadan keyin bo‘lishi kerak")
        if (qd - bd).days > 366:
            raise HTTPException(400, "Ijara muddati 1 yildan oshmasligi kerak")
        if bd < today() - timedelta(days=30):
            raise HTTPException(400, "Berilgan sana 30 kundan eski bo‘lmasligi kerak")
        iid = con.execute("""INSERT INTO kb_ijara(kitob_id,nusxa_id,student_id,fio,guruh,kutubxonachi_id,kutubxonachi,berish,qaytarish,
                             kitob_holat,holat_izoh,sorov_id,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                          (n["kitob_id"], n["id"], b.student_id, st["fio"], st["guruh"], u["id"], u["full_name"] or u["login"],
                           bd.isoformat(), qd.isoformat(), b.kitob_holat, (b.holat_izoh or "")[:500] or None, b.sorov_id, db.now(), db.now())).lastrowid
        raqam = f"KB-{bd.year}-{iid:05d}"
        con.execute("UPDATE kb_ijara SET raqam=? WHERE id=?", (raqam, iid))
        con.execute("UPDATE kb_nusxa SET holat=? WHERE id=?", (b.kitob_holat, n["id"]))
        if b.sorov_id:
            con.execute("UPDATE kb_sorov SET holat='bajarildi', ijara_id=?, javob_at=? WHERE id=? AND student_id=?", (iid, db.now(), b.sorov_id, b.student_id))
        con.commit()
        SEC.audit(con, u, "kutubxona_ijara", {"id": iid, "raqam": raqam, "talaba": st["fio"], "kitob": n["nomi"], "inv": n["inv_no"]}, ip(request))
        return {"id": iid, "raqam": raqam}

    @app.get("/api/kutubxona/ijaralar", tags=["Kutubxona"])
    def kb_loans(holat: str = "", q: str = "", u=Depends(viewer), con=Depends(kcon)):
        w, a = [], []
        bugun = today().isoformat()
        if holat == "kechikkan":
            w.append("i.holat='faol' AND i.qaytarish<?")
            a.append(bugun)
        elif holat == "ochiq":
            w.append(f"i.holat IN {FAOL_HOLAT}")
        elif holat:
            w.append("i.holat=?")
            a.append(holat)
        for word in [x for x in q.lower().split() if x][:5]:
            w.append("(lower(coalesce(i.fio,'')) LIKE ? OR lower(coalesce(i.raqam,'')) LIKE ? OR lower(k.nomi) LIKE ? OR lower(coalesce(i.guruh,'')) LIKE ? OR lower(n.inv_no) LIKE ?)")
            a += [f"%{word}%"] * 5
        rows = con.execute(f"""SELECT i.* FROM kb_ijara i JOIN kb_kitob k ON k.id=i.kitob_id JOIN kb_nusxa n ON n.id=i.nusxa_id
                               {('WHERE ' + ' AND '.join(w)) if w else ''} ORDER BY i.id DESC LIMIT 1000""", a).fetchall()
        return {"ijaralar": [ijara_dict(con, r) for r in rows]}

    @app.get("/api/kutubxona/ijaralar.xlsx", tags=["Kutubxona"])
    def kb_loans_xlsx(request: Request, holat: str = "", u=Depends(viewer), con=Depends(kcon)):
        rows = kb_loans(holat, "", u, con)["ijaralar"]
        data = loans_excel(rows)
        if HJ:
            try:
                rec = HJ.issue(con, u, "kutubxona", "eksport:" + (holat or "hammasi"), "Kutubxona ijaralari ro‘yxati",
                               [["Ijaralar soni", len(rows)], ["Faol", sum(1 for r in rows if r["holat"] == "faol")],
                                ["Kechikkan", sum(1 for r in rows if r["kechikkan"] and r["holat"] == "faol")]],
                               ["Raqam", "Talaba", "Kitob", "Holat"], [[r["raqam"], r["fio"], r["kitob"].get("nomi"), r["holat_nomi"]] for r in rows])
                data = HJ.stamp_xlsx(data, rec, request.query_params.get("base") or "")
            except Exception:
                pass
        return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="kutubxona_ijaralar_{today().isoformat()}.xlsx"'})

    @app.get("/api/kutubxona/ijara/{iid}", tags=["Kutubxona"])
    def kb_loan(iid: int, u=Depends(current_user), con=Depends(kcon)):
        i = get_ijara(con, iid)
        own_or_lib(con, u, i)
        d = ijara_dict(con, i, full=True)
        d["matn"] = i["matn"] or render(con, i)
        d["namuna_tasdiq"] = template(con)["namuna_tasdiq"]
        d["talaba"] = {k: v for k, v in student_info(con, i["student_id"]).items() if k in ("fio", "guruh", "fakultet", "course")}
        d["kutubxonachi_men"] = is_lib(con, u)
        return d

    @app.post("/api/kutubxona/ijara/{iid}/rasm", tags=["Kutubxona"])
    async def kb_photo(iid: int, request: Request, file: UploadFile = File(...), bosqich: str = Form("berish"), izoh: str = Form(""),
                       u=Depends(lib), con=Depends(kcon)):
        i = get_ijara(con, iid)
        if bosqich not in ("berish", "qaytarish"):
            raise HTTPException(400, "Bosqich noto‘g‘ri")
        if bosqich == "berish" and i["holat"] != "imzolash":
            raise HTTPException(400, "Berish rasmlarini faqat imzolash bosqichida qo‘shish mumkin")
        if bosqich == "qaytarish" and i["holat"] != "faol":
            raise HTTPException(400, "Qaytarish rasmlari faqat faol shartnomaga qo‘shiladi")
        if con.execute("SELECT COUNT(*) FROM kb_rasm WHERE ijara_id=? AND bosqich=?", (iid, bosqich)).fetchone()[0] >= 12:
            raise HTTPException(400, "Har bir bosqich uchun 12 tagacha rasm")
        data = await file.read()
        mime = photo_ok(data, file.content_type)
        rid = con.execute("INSERT INTO kb_rasm(ijara_id,bosqich,fayl,mime,sha,izoh,by,at) VALUES(?,?,?,?,?,?,?,?)",
                          (iid, bosqich, save_file(data, PHOTO_MIME[mime]), mime, hashlib.sha256(data).hexdigest(), izoh[:200] or None, u["id"], db.now())).lastrowid
        con.commit()
        SEC.audit(con, u, "kutubxona_rasm", {"ijara": iid, "bosqich": bosqich, "rasm": rid}, ip(request))
        return {"id": rid}

    @app.get("/api/kutubxona/rasm/{rid}", tags=["Kutubxona"])
    def kb_photo_get(rid: int, u=Depends(current_user), con=Depends(kcon)):
        r = con.execute("SELECT * FROM kb_rasm WHERE id=?", (rid,)).fetchone()
        if not r:
            raise HTTPException(404, "Rasm topilmadi")
        own_or_lib(con, u, get_ijara(con, r["ijara_id"]))
        return Response(read_file(r["fayl"]), media_type=r["mime"] or "image/jpeg", headers={"Cache-Control": "private, max-age=86400"})

    @app.delete("/api/kutubxona/rasm/{rid}", tags=["Kutubxona"])
    def kb_photo_del(rid: int, request: Request, u=Depends(lib), con=Depends(kcon)):
        r = con.execute("SELECT * FROM kb_rasm WHERE id=?", (rid,)).fetchone()
        if not r:
            raise HTTPException(404, "Rasm topilmadi")
        i = get_ijara(con, r["ijara_id"])
        if (r["bosqich"] == "berish" and i["holat"] != "imzolash") or (r["bosqich"] == "qaytarish" and i["holat"] != "faol"):
            raise HTTPException(400, "Bu bosqich yopilgan – rasmni o‘chirib bo‘lmaydi (dalil sifatida saqlanadi)")
        con.execute("DELETE FROM kb_rasm WHERE id=?", (rid,))
        con.commit()
        drop_file(r["fayl"])
        SEC.audit(con, u, "kutubxona_rasm_ochirildi", {"ijara": i["id"], "rasm": rid}, ip(request))
        return {"ok": True}

    @app.post("/api/kutubxona/ijara/{iid}/qr", tags=["Kutubxona"])
    def kb_qr(iid: int, request: Request, base: str = "", u=Depends(current_user), con=Depends(kcon)):
        i = get_ijara(con, iid)
        own_or_lib(con, u, i)
        if not HJ:
            return {}
        k = con.execute("SELECT nomi FROM kb_kitob WHERE id=?", (i["kitob_id"],)).fetchone()
        n = con.execute("SELECT inv_no FROM kb_nusxa WHERE id=?", (i["nusxa_id"],)).fetchone()
        rec = HJ.issue(con, u, "kutubxona", iid, f"Kutubxona shartnomasi {i['raqam']}",
                       [["Shartnoma", i["raqam"]], ["Talaba", i["fio"]], ["Kitob", k["nomi"] if k else ""], ["Inventar", n["inv_no"] if n else ""],
                        ["Berilgan", dd(i["berish"])], ["Qaytarish", dd(i["qaytarish"])], ["Holat", HOLAT_NOMI.get(i["holat"], i["holat"])]])
        return HJ.qr_info(rec, base)

    @app.post("/api/kutubxona/ijara/{iid}/imzo", tags=["Kutubxona"])
    async def kb_sign(iid: int, request: Request, file: UploadFile = File(...), u=Depends(lib), con=Depends(kcon)):
        i = get_ijara(con, iid)
        if i["holat"] not in ("imzolash", "tasdiqlash"):
            raise HTTPException(400, "Imzolangan shartnomani faqat imzolash bosqichida yuklash mumkin")
        R = rules(con)
        if con.execute("SELECT COUNT(*) FROM kb_rasm WHERE ijara_id=? AND bosqich='berish'", (iid,)).fetchone()[0] < int(R.get("min_rasm", 1)):
            raise HTTPException(400, f"Avval kitob holatining kamida {R.get('min_rasm', 1)} ta rasmini yuklang")
        data = await file.read()
        pdf_ok(data)
        drop_file(i["imzo_fayl"])
        touch(con, iid, imzo_fayl=save_file(data, "pdf"), imzo_nomi=(file.filename or "shartnoma.pdf")[:200], imzo_sha=hashlib.sha256(data).hexdigest(),
              imzo_at=db.now(), imzo_by=u["id"], holat="tasdiqlash", matn=i["matn"] or render(con, i), etiroz=None)
        k = con.execute("SELECT nomi FROM kb_kitob WHERE id=?", (i["kitob_id"],)).fetchone()
        notify(con, suid(con, i["student_id"]), f"📚 «{k['nomi']}» kitobi bo‘yicha imzolangan shartnoma ({i['raqam']}) platformaga yuklandi.\n"
                                                 "Kutubxona → Ijaradagi kitoblarim bo‘limida tekshirib, «Shartnomani qabul qildim» tugmasini bosing.")
        SEC.audit(con, u, "kutubxona_imzo", {"ijara": iid, "raqam": i["raqam"], "sha256": hashlib.sha256(data).hexdigest()[:16]}, ip(request))
        return {"ok": True}

    @app.get("/api/kutubxona/ijara/{iid}/imzo", tags=["Kutubxona"])
    def kb_sign_get(iid: int, yuklab: int = 0, u=Depends(current_user), con=Depends(kcon)):
        i = get_ijara(con, iid)
        own_or_lib(con, u, i)
        if not i["imzo_fayl"]:
            raise HTTPException(404, "Imzolangan shartnoma hali yuklanmagan")
        return Response(read_file(i["imzo_fayl"]), media_type="application/pdf", headers=disp(f"{i['raqam']}.pdf", not yuklab))

    @app.post("/api/kutubxona/ijara/{iid}/qabul", tags=["Kutubxona"])
    def kb_accept(iid: int, request: Request, u=Depends(student), con=Depends(kcon)):
        i = get_ijara(con, iid)
        own_or_lib(con, u, i)
        if i["holat"] != "tasdiqlash":
            raise HTTPException(400, "Shartnoma hali tasdiqlash bosqichida emas" if i["holat"] == "imzolash" else "Shartnoma allaqachon qabul qilingan")
        touch(con, iid, holat="faol", qabul_at=db.now())
        if i["kutubxonachi_id"]:
            notify(con, i["kutubxonachi_id"], f"✅ {i['fio']} {i['raqam']} shartnomani qabul qildi – shartnoma faol.")
        SEC.audit(con, u, "kutubxona_talaba_qabul", {"ijara": iid, "raqam": i["raqam"]}, ip(request))
        return {"ok": True}

    @app.post("/api/kutubxona/ijara/{iid}/etiroz", tags=["Kutubxona"])
    def kb_object(iid: int, b: MatnIn, request: Request, u=Depends(student), con=Depends(kcon)):
        i = get_ijara(con, iid)
        own_or_lib(con, u, i)
        if i["holat"] != "tasdiqlash":
            raise HTTPException(400, "E’tirozni faqat tasdiqlash bosqichida bildirish mumkin")
        m = (b.matn or "").strip()
        if len(m) < 5:
            raise HTTPException(400, "E’tiroz sababini yozing")
        touch(con, iid, holat="imzolash", etiroz=m[:1000], etiroz_at=db.now())
        if i["kutubxonachi_id"]:
            notify(con, i["kutubxonachi_id"], f"⚠️ {i['fio']} {i['raqam']} shartnoma bo‘yicha e’tiroz bildirdi: {m[:300]}")
        SEC.audit(con, u, "kutubxona_etiroz", {"ijara": iid, "matn": m[:200]}, ip(request))
        return {"ok": True}

    @app.post("/api/kutubxona/ijara/{iid}/qaytar", tags=["Kutubxona"])
    def kb_return(iid: int, b: QaytarIn, request: Request, u=Depends(lib), con=Depends(kcon)):
        i = get_ijara(con, iid)
        if i["holat"] != "faol":
            raise HTTPException(400, "Faqat faol shartnoma bo‘yicha kitob qabul qilinadi")
        if not b.tasdiq:
            raise HTTPException(400, "Kitob holatini berilgan paytdagi rasmlar bilan solishtirganingizni tasdiqlang")
        if b.holat not in KITOB_HOLAT:
            raise HTTPException(400, "Holat noto‘g‘ri")
        sd = pdate(b.sana, "Qaytarilgan sana") if b.sana else today()
        if sd < date.fromisoformat(i["berish"]) or sd > today():
            raise HTTPException(400, "Qaytarilgan sana berilgan sana va bugun oralig‘ida bo‘lishi kerak")
        if b.holat in ("shikastlangan", "yoqolgan") and len((b.izoh or "").strip()) < 5:
            raise HTTPException(400, "Shikast yoki yo‘qotish sababini izohda yozing")
        touch(con, iid, holat="qaytarildi", qaytdi_at=db.now(), qaytdi_sana=sd.isoformat(), qaytish_holat=b.holat,
              qaytish_izoh=(b.izoh or "")[:1000] or None, qabul_qildi=u["id"])
        con.execute("UPDATE kb_nusxa SET holat=? WHERE id=?", (b.holat, i["nusxa_id"]))
        con.commit()
        k = con.execute("SELECT nomi FROM kb_kitob WHERE id=?", (i["kitob_id"],)).fetchone()
        late = max(0, (sd - date.fromisoformat(i["qaytarish"])).days)
        notify(con, suid(con, i["student_id"]), f"✅ «{k['nomi']}» kitobi kutubxonaga topshirildi ({dd(sd.isoformat())}). Shartnoma {i['raqam']} yopildi."
               + (f"\nKechikish: {late} kun." if late else ""))
        SEC.audit(con, u, "kutubxona_qaytarildi", {"ijara": iid, "raqam": i["raqam"], "holat": b.holat, "kechikish": late}, ip(request))
        return {"ok": True, "kechikish": late}

    @app.post("/api/kutubxona/ijara/{iid}/bekor", tags=["Kutubxona"])
    def kb_cancel(iid: int, b: MatnIn, request: Request, u=Depends(lib), con=Depends(kcon)):
        i = get_ijara(con, iid)
        if i["holat"] not in ("imzolash", "tasdiqlash"):
            raise HTTPException(400, "Faol yoki yopilgan shartnomani bekor qilib bo‘lmaydi")
        if len((b.matn or "").strip()) < 3:
            raise HTTPException(400, "Bekor qilish sababini yozing")
        touch(con, iid, holat="bekor", bekor_sabab=b.matn.strip()[:500])
        SEC.audit(con, u, "kutubxona_bekor", {"ijara": iid, "raqam": i["raqam"], "sabab": b.matn[:200]}, ip(request))
        return {"ok": True}

    @app.post("/api/kutubxona/ijara/{iid}/uzaytir-sorov", tags=["Kutubxona"])
    def kb_ext_req(iid: int, b: UzaytirIn, request: Request, u=Depends(student), con=Depends(kcon)):
        i = get_ijara(con, iid)
        own_or_lib(con, u, i)
        R = rules(con)
        if i["holat"] != "faol":
            raise HTTPException(400, "Faqat faol ijarani uzaytirish mumkin")
        if i["uzaytirildi"] >= int(R["uzaytirish_soni"]):
            raise HTTPException(400, "Uzaytirish imkoniyati tugagan – kitobni qaytaring")
        if con.execute("SELECT 1 FROM kb_uzaytir WHERE ijara_id=? AND holat='yangi'", (iid,)).fetchone():
            raise HTTPException(400, "So‘rovingiz ko‘rib chiqilmoqda")
        kun = max(1, min(int(b.kun or 0), int(R["uzaytirish_kun"])))
        con.execute("INSERT INTO kb_uzaytir(ijara_id,kun,sabab,at) VALUES(?,?,?,?)", (iid, kun, (b.sabab or "")[:500] or None, db.now()))
        con.commit()
        if i["kutubxonachi_id"]:
            notify(con, i["kutubxonachi_id"], f"⏳ {i['fio']} {i['raqam']} bo‘yicha muddatni {kun} kunga uzaytirishni so‘radi.")
        SEC.audit(con, u, "kutubxona_uzaytir_sorov", {"ijara": iid, "kun": kun}, ip(request))
        return {"ok": True, "kun": kun}

    @app.post("/api/kutubxona/ijara/{iid}/uzaytir", tags=["Kutubxona"])
    def kb_ext(iid: int, b: UzJavob, request: Request, u=Depends(lib), con=Depends(kcon)):
        i = get_ijara(con, iid)
        if i["holat"] != "faol":
            raise HTTPException(400, "Faqat faol ijarani uzaytirish mumkin")
        r = con.execute("SELECT * FROM kb_uzaytir WHERE ijara_id=? AND holat='yangi' ORDER BY id DESC", (iid,)).fetchone()
        if not b.qabul:
            if not r:
                raise HTTPException(400, "Uzaytirish so‘rovi yo‘q")
            con.execute("UPDATE kb_uzaytir SET holat='rad', javob=?, javob_at=? WHERE id=?", ((b.javob or "")[:500] or None, db.now(), r["id"]))
            con.commit()
            notify(con, suid(con, i["student_id"]), f"⏳ Muddatni uzaytirish so‘rovingiz rad etildi ({i['raqam']}). {b.javob or ''}")
            return {"ok": True}
        kun = int(b.kun or (r["kun"] if r else 0) or 0)
        if not 1 <= kun <= 180:
            raise HTTPException(400, "Kun soni 1–180 oralig‘ida bo‘lishi kerak")
        new = (max(date.fromisoformat(i["qaytarish"]), today()) + timedelta(days=kun)).isoformat()
        touch(con, iid, qaytarish=new, uzaytirildi=i["uzaytirildi"] + 1)
        if r:
            con.execute("UPDATE kb_uzaytir SET holat='qabul', kun=?, javob=?, javob_at=? WHERE id=?", (kun, (b.javob or "")[:500] or None, db.now(), r["id"]))
        else:
            con.execute("INSERT INTO kb_uzaytir(ijara_id,kun,sabab,holat,javob,at,javob_at) VALUES(?,?,?,?,?,?,?)",
                        (iid, kun, "Kutubxonachi tomonidan", "qabul", b.javob, db.now(), db.now()))
        con.commit()
        notify(con, suid(con, i["student_id"]), f"⏳ {i['raqam']}: qaytarish muddati {dd(new)} gacha uzaytirildi.")
        SEC.audit(con, u, "kutubxona_uzaytirildi", {"ijara": iid, "kun": kun, "yangi": new}, ip(request))
        return {"ok": True, "qaytarish": new}

    # --- talaba
    @app.get("/api/kutubxona/mening", tags=["Kutubxona"])
    def kb_mine(u=Depends(student), con=Depends(kcon)):
        try:
            eslatmalar(con)
        except Exception:
            pass
        rows = con.execute("SELECT * FROM kb_ijara WHERE student_id=? AND holat<>'bekor' ORDER BY CASE holat WHEN 'tasdiqlash' THEN 0 WHEN 'faol' THEN 1 WHEN 'imzolash' THEN 2 ELSE 3 END, id DESC",
                           (u["student_id"],)).fetchall()
        R = rules(con)
        return {"ijaralar": [ijara_dict(con, r) for r in rows], "qoidalar": {k: R[k] for k in ("muddat_kun", "max_kitob", "uzaytirish_soni", "uzaytirish_kun")},
                "sorovlar": kb_reqs("hammasi", u, con)["sorovlar"][:30]}

    # --- statistika
    @app.get("/api/kutubxona/statistika", tags=["Kutubxona"])
    def kb_stats(u=Depends(viewer), con=Depends(kcon)):
        try:
            eslatmalar(con)
        except Exception:
            pass
        c = lambda q, a=(): con.execute(q, a).fetchone()[0] or 0
        bugun = today()
        b = bugun.isoformat()
        oy = []
        for k in range(5, -1, -1):
            y, m = bugun.year, bugun.month - k
            while m <= 0:
                y, m = y - 1, m + 12
            p = f"{y:04d}-{m:02d}"
            oy.append({"oy": p, "berildi": c("SELECT COUNT(*) FROM kb_ijara WHERE holat<>'bekor' AND substr(berish,1,7)=?", (p,)),
                       "qaytdi": c("SELECT COUNT(*) FROM kb_ijara WHERE holat='qaytarildi' AND substr(qaytdi_sana,1,7)=?", (p,))})
        top = [dict(r) for r in con.execute("""SELECT k.id, k.nomi, k.muallif, COUNT(i.id) n FROM kb_ijara i JOIN kb_kitob k ON k.id=i.kitob_id
                                              WHERE i.holat<>'bekor' GROUP BY k.id ORDER BY n DESC LIMIT 8""")]
        topo = [dict(r) for r in con.execute("SELECT id, nomi, muallif, oqildi n FROM kb_kitob WHERE faol=1 AND fayl IS NOT NULL AND oqildi>0 ORDER BY oqildi DESC LIMIT 8")]
        fak = [dict(r) for r in con.execute(f"""SELECT coalesce(f.name,'—') fakultet, COUNT(*) n,
                    SUM(CASE WHEN i.holat='faol' AND i.qaytarish<? THEN 1 ELSE 0 END) kech FROM kb_ijara i JOIN students s ON s.id=i.student_id
                    LEFT JOIN groups_ g ON g.id=s.group_id LEFT JOIN faculties f ON f.id=g.faculty_id WHERE i.holat IN {FAOL_HOLAT} GROUP BY f.name ORDER BY n DESC""", (b,))]
        kech = [ijara_dict(con, r) for r in con.execute("SELECT * FROM kb_ijara WHERE holat='faol' AND qaytarish<? ORDER BY qaytarish LIMIT 50", (b,))]
        yaqin = [ijara_dict(con, r) for r in con.execute("SELECT * FROM kb_ijara WHERE holat='faol' AND qaytarish BETWEEN ? AND ? ORDER BY qaytarish LIMIT 50",
                                                         (b, (bugun + timedelta(days=3)).isoformat()))]
        return {"kitob": c("SELECT COUNT(*) FROM kb_kitob WHERE faol=1"), "elektron": c("SELECT COUNT(*) FROM kb_kitob WHERE faol=1 AND fayl IS NOT NULL"),
                "havola": c("SELECT COUNT(*) FROM kb_kitob WHERE faol=1 AND havola IS NOT NULL AND havola<>''"),
                "nusxa": c("SELECT COUNT(*) FROM kb_nusxa WHERE faol=1"), "faol": c("SELECT COUNT(*) FROM kb_ijara WHERE holat='faol'"),
                "imzolash": c("SELECT COUNT(*) FROM kb_ijara WHERE holat='imzolash'"), "tasdiqlash": c("SELECT COUNT(*) FROM kb_ijara WHERE holat='tasdiqlash'"),
                "kechikkan": c("SELECT COUNT(*) FROM kb_ijara WHERE holat='faol' AND qaytarish<?", (b,)),
                "qaytarildi": c("SELECT COUNT(*) FROM kb_ijara WHERE holat='qaytarildi'"),
                "shikast": c("SELECT COUNT(*) FROM kb_ijara WHERE holat='qaytarildi' AND qaytish_holat IN ('shikastlangan','yoqolgan')"),
                "sorov": c("SELECT COUNT(*) FROM kb_sorov WHERE holat='yangi'"), "uzaytir": c("SELECT COUNT(*) FROM kb_uzaytir WHERE holat='yangi'"),
                "oqildi": c("SELECT COALESCE(SUM(oqildi),0) FROM kb_kitob"), "talaba": c(f"SELECT COUNT(DISTINCT student_id) FROM kb_ijara WHERE holat IN {FAOL_HOLAT}"),
                "resurs": c("SELECT COUNT(*) FROM kb_resurs"),
                "oylar": oy, "top": top, "top_oqilgan": topo, "fakultet": fak, "kechikkanlar": kech, "yaqin": yaqin,
                "uzaytir_sorovlar": [dict(r, **{"ijara": ijara_dict(con, get_ijara(con, r["ijara_id"]))}) for r in
                                     con.execute("SELECT * FROM kb_uzaytir WHERE holat='yangi' ORDER BY id")],
                "kutubxonachi": is_lib(con, u), "bugun": b}

    @app.post("/api/kutubxona/eslatma", tags=["Kutubxona"])
    def kb_remind(iid: int = 0, u=Depends(lib), con=Depends(kcon)):
        if iid:
            i = get_ijara(con, iid)
            k = con.execute("SELECT nomi FROM kb_kitob WHERE id=?", (i["kitob_id"],)).fetchone()
            ok = notify(con, suid(con, i["student_id"]), f"📚 Kutubxonadan eslatma: «{k['nomi']}» kitobini {dd(i['qaytarish'])} gacha qaytarishingiz kerak edi/kerak.")
            return {"sent": 1 if ok else 0}
        return eslatmalar(con, force=True)

    @app.get("/api/kutubxona/jurnal", tags=["Kutubxona"])
    def kb_log(u=Depends(lib), con=Depends(kcon)):
        return {"jurnal": [dict(r) for r in con.execute(
            "SELECT ts, login, role, action, details FROM audit_log WHERE action LIKE 'kutubxona%' ORDER BY id DESC LIMIT 300")]}

    # --- sozlamalar: shablon, qoidalar, kutubxonachilar
    @app.get("/api/kutubxona/sozlamalar", tags=["Kutubxona"])
    def kb_settings(u=Depends(lib), con=Depends(kcon)):
        libs = [dict(r) for r in con.execute("""SELECT u.id, u.login, u.full_name, u.role, s.at, EXISTS(SELECT 1 FROM kb_faqat f WHERE f.user_id=u.id) faqat
                                               FROM sa_rol s JOIN users u ON u.id=s.user_id WHERE s.rol=? ORDER BY u.full_name""", (ROL,))]
        return {"shablon": template(con), "standart_shablon": DEFAULT_TEMPLATE, "maydonlar": PLACEHOLDERS, "qoidalar": rules(con),
                "kutubxonachilar": libs, "admin": u["role"] == "admin"}

    @app.put("/api/kutubxona/shablon", tags=["Kutubxona"])
    def kb_tpl(b: ShablonIn, request: Request, u=Depends(lib), con=Depends(kcon)):
        cur = template(con)
        new = {"matn": None if b.standart else ((b.matn or "").strip() or None), "shahar": (b.shahar or cur["shahar"]).strip()[:80],
               "namuna_tasdiq": cur["namuna_tasdiq"] if b.namuna_tasdiq is None else bool(b.namuna_tasdiq)}
        if new["matn"] and len(new["matn"]) > 20000:
            raise HTTPException(400, "Shablon juda uzun")
        if new["matn"]:
            bad = sorted(set(re.findall(r"\{(\w+)\}", new["matn"])) - set(PLACEHOLDERS))
            if bad:
                raise HTTPException(400, "Noma’lum maydon(lar): " + ", ".join("{" + x + "}" for x in bad))
        db.set_setting(con, "kb_shablon", json.dumps(new, ensure_ascii=False))
        con.commit()
        SEC.audit(con, u, "kutubxona_shablon", {"standart": not new["matn"], "namuna_tasdiq": new["namuna_tasdiq"]}, ip(request))
        return template(con)

    @app.put("/api/kutubxona/qoidalar", tags=["Kutubxona"])
    def kb_rules(b: dict, request: Request, u=Depends(lib), con=Depends(kcon)):
        R = rules(con)
        for k, lo, hi in (("muddat_kun", 1, 365), ("max_kitob", 1, 50), ("uzaytirish_soni", 0, 10), ("uzaytirish_kun", 1, 180), ("min_rasm", 0, 12)):
            if k in b:
                try:
                    v = int(b[k])
                except (TypeError, ValueError):
                    raise HTTPException(400, f"{k} son bo‘lishi kerak")
                if not lo <= v <= hi:
                    raise HTTPException(400, f"{k}: {lo}–{hi} oralig‘ida bo‘lishi kerak")
                R[k] = v
        if "tg" in b:
            R["tg"] = bool(b["tg"])
        if "jarima_matn" in b:
            R["jarima_matn"] = str(b["jarima_matn"] or "")[:500]
        if "eslatma_kunlar" in b:
            try:
                R["eslatma_kunlar"] = sorted({int(x) for x in b["eslatma_kunlar"] if 0 <= int(x) <= 30}, reverse=True)[:5]
            except (TypeError, ValueError):
                raise HTTPException(400, "Eslatma kunlari noto‘g‘ri")
        db.set_setting(con, "kb_qoidalar", json.dumps(R, ensure_ascii=False))
        con.commit()
        SEC.audit(con, u, "kutubxona_qoidalar", R, ip(request))
        return R

    @app.get("/api/kutubxona/xodimlar", tags=["Kutubxona"])
    def kb_staff(q: str = "", u=Depends(role("admin")), con=Depends(kcon)):
        like = f"%{q.strip().lower()}%"
        return {"xodimlar": [dict(r) for r in con.execute(
            """SELECT id, login, full_name, role FROM users WHERE role IN ('oqituvchi','rahbariyat') AND active=1
               AND (lower(coalesce(full_name,'')) LIKE ? OR lower(login) LIKE ?) ORDER BY full_name LIMIT 30""", (like, like))]}

    @app.post("/api/kutubxona/kutubxonachi", tags=["Kutubxona"])
    def kb_lib_add(b: RolIn, request: Request, u=Depends(role("admin")), con=Depends(kcon)):
        uid, faqat = b.user_id, False
        if not uid:
            login = (b.yangi_login or "").strip()
            if not re.fullmatch(r"[A-Za-z0-9_.\-]{3,40}", login):
                raise HTTPException(400, "Login 3–40 belgi: lotin harflari, raqam, _ . -")
            if con.execute("SELECT 1 FROM users WHERE login=?", (login,)).fetchone():
                raise HTTPException(400, "Bu login band")
            err = SEC.password_ok(b.yangi_parol or "")
            if err:
                raise HTTPException(400, err)
            if len((b.yangi_fio or "").strip()) < 3:
                raise HTTPException(400, "F.I.Sh. ni kiriting")
            uid = con.execute("INSERT INTO users(login,password_hash,role,full_name,active,created_at,position) VALUES(?,?,?,?,1,?,?)",
                              (login, SEC.hash_password(b.yangi_parol), "oqituvchi", b.yangi_fio.strip()[:120], db.now(), "Kutubxonachi")).lastrowid
            con.execute("INSERT OR IGNORE INTO kb_faqat VALUES(?,?)", (uid, db.now()))
            faqat = True
        t = con.execute("SELECT id, role, full_name, login FROM users WHERE id=?", (uid,)).fetchone()
        if not t or t["role"] not in ("oqituvchi", "rahbariyat"):
            raise HTTPException(400, "Kutubxonachi faqat xodim hisobiga beriladi")
        if not con.execute("SELECT 1 FROM sa_rol WHERE user_id=? AND rol=?", (uid, ROL)).fetchone():
            con.execute("INSERT INTO sa_rol(user_id,rol,faculty_id,added_by,at) VALUES(?,?,?,?,?)", (uid, ROL, None, u["id"], db.now()))
        con.commit()
        SEC.audit(con, u, "kutubxona_rol_berildi", {"user_id": uid, "login": t["login"], "yangi_hisob": faqat}, ip(request))
        return {"ok": True, "user_id": uid}

    @app.delete("/api/kutubxona/kutubxonachi/{uid}", tags=["Kutubxona"])
    def kb_lib_del(uid: int, request: Request, u=Depends(role("admin")), con=Depends(kcon)):
        con.execute("DELETE FROM sa_rol WHERE user_id=? AND rol=?", (uid, ROL))
        con.commit()
        SEC.audit(con, u, "kutubxona_rol_olindi", {"user_id": uid}, ip(request))
        return {"ok": True}

    # --- o‘qituvchi resurslari (kafedra ichida)
    def res_where(con, u):
        if u["role"] in ("admin", "rahbariyat"):
            return "1=1", []
        if u["role"] != "oqituvchi":
            raise HTTPException(403, "Ruxsat yo‘q")
        kaf = (u["kafedra"] if "kafedra" in u.keys() else None) or ""
        return "(r.owner_id=? OR r.korinish='hamma' OR (r.kafedra IS NOT NULL AND r.kafedra<>'' AND r.kafedra=?))", [u["id"], kaf]

    @app.get("/api/kutubxona/resurslar", tags=["Kutubxona"])
    def kb_res(q: str = "", tur: str = "", mening: int = 0, u=Depends(current_user), con=Depends(kcon)):
        w, a = res_where(con, u)
        w = [w]
        if mening:
            w.append("r.owner_id=?")
            a.append(u["id"])
        if tur:
            w.append("r.tur=?")
            a.append(tur)
        for word in [x for x in q.lower().split() if x][:5]:
            w.append("(lower(r.nomi) LIKE ? OR lower(coalesce(r.fan,'')) LIKE ? OR lower(coalesce(r.egasi,'')) LIKE ? OR lower(coalesce(r.tavsif,'')) LIKE ?)")
            a += [f"%{word}%"] * 4
        rows = con.execute(f"SELECT r.* FROM kb_resurs r WHERE {' AND '.join(w)} ORDER BY r.id DESC LIMIT 500", a).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d.pop("fayl", None)
            d["bor_fayl"] = bool(r["fayl"])
            d["meniki"] = r["owner_id"] == u["id"]
            d["tur_nomi"] = RESURS_TUR.get(r["tur"], r["tur"])
            out.append(d)
        kaf = (u["kafedra"] if "kafedra" in u.keys() else None)
        return {"resurslar": out, "turlar": RESURS_TUR, "kafedra": kaf}

    @app.post("/api/kutubxona/resurs", tags=["Kutubxona"])
    async def kb_res_add(request: Request, u=Depends(role("oqituvchi", "rahbariyat", "admin")), con=Depends(kcon)):
        f = await request.form()
        g = lambda k: (str(f.get(k) or "").strip() or None)
        nomi, tur = g("nomi"), g("tur") or "dars_ishlanma"
        if not nomi:
            raise HTTPException(400, "Resurs nomini kiriting")
        if tur not in RESURS_TUR:
            raise HTTPException(400, "Resurs turi noto‘g‘ri")
        havola = g("havola")
        if havola and not re.match(r"^https?://\S{3,}$", havola):
            raise HTTPException(400, "Havola http:// yoki https:// bilan boshlanishi kerak")
        fl = f.get("fayl")
        vals = {}
        if fl is not None and hasattr(fl, "read") and getattr(fl, "filename", ""):
            data = await fl.read()
            ext = ext_of(fl.filename)
            if ext not in RES_EXT:
                raise HTTPException(400, "Fayl turi qabul qilinmaydi (PDF, Word, PowerPoint, Excel, ZIP, rasm, MP4, MP3)")
            if not data or len(data) > MAX_RES:
                raise HTTPException(400, f"Fayl hajmi {MAX_RES // MB} MB dan oshmasligi kerak")
            vals = {"fayl": save_file(data, ext), "fayl_nomi": fl.filename[:200], "fayl_mime": getattr(fl, "content_type", None) or "application/octet-stream",
                    "fayl_hajm": len(data)}
        if not vals and not havola:
            raise HTTPException(400, "Fayl yuklang yoki havola kiriting")
        kurs = re.sub(r"\D", "", g("kurs") or "")[:1]
        kaf = (u["kafedra"] if "kafedra" in u.keys() else None)
        rid = con.execute("""INSERT INTO kb_resurs(owner_id,egasi,kafedra,nomi,tur,fan,kurs,tavsif,havola,fayl,fayl_nomi,fayl_mime,fayl_hajm,korinish,created_at)
                             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                          (u["id"], u["full_name"] or u["login"], kaf, nomi[:300], tur, g("fan"), int(kurs) if kurs else None, (g("tavsif") or "")[:2000] or None,
                           havola, vals.get("fayl"), vals.get("fayl_nomi"), vals.get("fayl_mime"), vals.get("fayl_hajm"),
                           "hamma" if g("korinish") == "hamma" else "kafedra", db.now())).lastrowid
        con.commit()
        SEC.audit(con, u, "kutubxona_resurs", {"id": rid, "nomi": nomi, "tur": tur}, ip(request))
        return {"id": rid}

    @app.get("/api/kutubxona/resurs/{rid}/fayl", tags=["Kutubxona"])
    def kb_res_file(rid: int, u=Depends(current_user), con=Depends(kcon)):
        w, a = res_where(con, u)
        r = con.execute(f"SELECT r.* FROM kb_resurs r WHERE r.id=? AND {w}", [rid] + a).fetchone()
        if not r or not r["fayl"]:
            raise HTTPException(404, "Fayl topilmadi")
        con.execute("UPDATE kb_resurs SET yuklab=yuklab+1 WHERE id=?", (rid,))
        con.commit()
        inline = (r["fayl_mime"] or "").startswith(("application/pdf", "image/", "video/", "audio/"))
        return Response(read_file(r["fayl"]), media_type=r["fayl_mime"] or "application/octet-stream", headers=disp(r["fayl_nomi"], inline))

    @app.delete("/api/kutubxona/resurs/{rid}", tags=["Kutubxona"])
    def kb_res_del(rid: int, request: Request, u=Depends(current_user), con=Depends(kcon)):
        r = con.execute("SELECT * FROM kb_resurs WHERE id=?", (rid,)).fetchone()
        if not r:
            raise HTTPException(404, "Resurs topilmadi")
        if r["owner_id"] != u["id"] and u["role"] != "admin":
            raise HTTPException(403, "Faqat muallif o‘chira oladi")
        con.execute("DELETE FROM kb_resurs WHERE id=?", (rid,))
        con.commit()
        drop_file(r["fayl"])
        SEC.audit(con, u, "kutubxona_resurs_ochirildi", {"id": rid, "nomi": r["nomi"]}, ip(request))
        return {"ok": True}

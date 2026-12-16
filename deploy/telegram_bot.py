"""Telegram bot integratsiyasi: foydalanuvchini botga bog‘lash, so‘rovnomani Telegram orqali yuborish, bildirishnomalar.

Bot tokeni faqat serverdagi ma’lumotlar bazasida (settings.tg_token) saqlanadi; kodda yoki repozitoriyda emas.
Telegram -> server: webhook (POST /api/v1/telegram/webhook, maxfiy sarlavha bilan tekshiriladi).
Server -> Telegram: api.telegram.org (PythonAnywhere bepul tarifida proxy orqali).
"""
from __future__ import annotations

import html
import json
import os
import re
import secrets
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from fastapi import Depends, File, Header, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field

from . import db, security as SEC, sorovnoma as SV

API = "https://api.telegram.org/bot{token}/{method}"
DEFAULT_URL = "https://raqametikanavoiy.pythonanywhere.com"
CODE_TTL_MIN = 30

SCHEMA = """
CREATE TABLE IF NOT EXISTS tg_links(
  user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  chat_id INTEGER NOT NULL, tg_username TEXT, tg_name TEXT, linked_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tg_codes(
  code TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tg_subs(
  chat_id INTEGER PRIMARY KEY, tg_username TEXT, tg_name TEXT, first_at TEXT NOT NULL, last_at TEXT, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS tg_delivered(
  chat_id INTEGER NOT NULL, survey_id INTEGER NOT NULL, at TEXT NOT NULL, PRIMARY KEY(chat_id, survey_id));
CREATE TABLE IF NOT EXISTS tg_fill(
  chat_id INTEGER PRIMARY KEY, survey_id INTEGER NOT NULL, pos INTEGER NOT NULL DEFAULT 0, row_ INTEGER NOT NULL DEFAULT 0,
  answers TEXT NOT NULL DEFAULT '{}', demo TEXT NOT NULL DEFAULT '{}', msg_id INTEGER, started_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tg_fill_done(
  chat_id INTEGER NOT NULL, survey_id INTEGER NOT NULL, at TEXT NOT NULL, PRIMARY KEY(chat_id, survey_id));
CREATE TABLE IF NOT EXISTS tg_quiz(
  chat_id INTEGER PRIMARY KEY, n INTEGER NOT NULL DEFAULT 0, ok INTEGER NOT NULL DEFAULT 0, streak INTEGER NOT NULL DEFAULT 0,
  best INTEGER NOT NULL DEFAULT 0, cur TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS tg_groups(
  chat_id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL, title TEXT, linked_by INTEGER, linked_at TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS tg_gcodes(
  code TEXT PRIMARY KEY, group_id INTEGER NOT NULL, user_id INTEGER NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tg_bdays(
  student_id INTEGER PRIMARY KEY, md TEXT NOT NULL, src TEXT, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tg_daily(
  kind TEXT NOT NULL, ref INTEGER NOT NULL, day TEXT NOT NULL, PRIMARY KEY(kind, ref, day));
CREATE TABLE IF NOT EXISTS tg_motiv(
  day TEXT NOT NULL, prof TEXT NOT NULL, direction TEXT NOT NULL, text TEXT NOT NULL, src TEXT, at TEXT NOT NULL,
  PRIMARY KEY(day, direction));
CREATE TABLE IF NOT EXISTS tg_sends(
  id INTEGER PRIMARY KEY, kind TEXT NOT NULL, ref_id INTEGER, by_user INTEGER, at TEXT NOT NULL,
  audience INTEGER, linked INTEGER, sent INTEGER, failed INTEGER, skipped_done INTEGER);
"""


# ------------------------------------------------------------------ Telegram API
def _opener():
    if os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY"):
        return urllib.request.build_opener()
    if os.environ.get("PYTHONANYWHERE_DOMAIN") or os.path.isdir("/home/raqametikanavoiy"):
        p = "http://proxy.server:3128"
        return urllib.request.build_opener(urllib.request.ProxyHandler({"http": p, "https": p}))
    return urllib.request.build_opener()


def call(token: str, method: str, payload: dict | None = None, timeout: int = 15) -> dict:
    if not token:
        raise RuntimeError("Telegram bot tokeni kiritilmagan")
    data = json.dumps(payload or {}).encode()
    req = urllib.request.Request(API.format(token=token, method=method), data=data,
                                 headers={"Content-Type": "application/json"})
    try:
        try:
            with _opener().open(req, timeout=timeout) as r:
                res = json.loads(r.read().decode())
        except urllib.error.URLError as e1:
            if isinstance(e1, urllib.error.HTTPError):
                raise
            time.sleep(0.7)  # proxy ba’zan bir lahzaga uziladi – bir marta qayta urinish
            with _opener().open(req, timeout=timeout) as r:
                res = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            res = json.loads(e.read().decode())
        except Exception:  # noqa: BLE001
            res = {"ok": False, "description": f"HTTP {e.code}", "error_code": e.code}
    except Exception as e:  # noqa: BLE001
        res = {"ok": False, "description": f"Telegram bilan aloqa yo‘q: {type(e).__name__}"}
    return res


def _tok(con) -> str:
    return db.get_setting(con, "tg_token", "") or ""


def _base(con) -> str:
    return (db.get_setting(con, "public_url", "") or DEFAULT_URL).rstrip("/")


def _kb(rows):
    return {"keyboard": [[{"text": x} for x in r] for r in rows], "resize_keyboard": True, "is_persistent": True}


MENU = _kb([["📋 So‘rovnomalar", "📝 Testlarim"], ["📅 Dars jadvali", "📊 Natijalarim"], ["✉️ Murojaatlarim", "🧠 Viktorina"],
            ["🏆 Reyting", "💡 Kun maslahati"], ["🤖 AI yordamchi", "🎂 Tug‘ilgan kunim"], ["✨ Imkoniyatlar", "🌐 Platforma"]])
STAFF_MENU = _kb([["📋 So‘rovnomalar", "📊 Tahlil"], ["👥 Guruhlarim", "📣 E’lon"], ["📈 Statistika", "📅 Dars jadvali"],
                  ["🧠 Viktorina", "🏆 Reyting"], ["🤖 AI yordamchi", "💡 Kun maslahati"], ["✨ Imkoniyatlar", "🌐 Platforma"]])
GUEST_MENU = _kb([["📋 So‘rovnomalar", "🧠 Viktorina"], ["📝 Testlarim", "📅 Dars jadvali"], ["📊 Natijalarim", "✉️ Murojaatlarim"],
                  ["🏆 Reyting", "💡 Kun maslahati"], ["🤖 AI yordamchi", "✨ Imkoniyatlar"], ["🔗 Hisobni ulash"]])
MENU_CMD = {"🧠 Viktorina": "/viktorina", "💡 Kun maslahati": "/maslahat", "🤖 AI yordamchi": "/ai", "🔗 Hisobni ulash": "/ulash",
            "ℹ️ Yordam": "/yordam", "📋 So‘rovnomalar": "/sorovlar", "📝 Testlarim": "/testlar", "📅 Dars jadvali": "/jadval",
            "📊 Natijalarim": "/natijalar", "✉️ Murojaatlarim": "/murojaatlar", "🌐 Platforma": "/platforma", "🏆 Reyting": "/reyting",
            "🎂 Tug‘ilgan kunim": "/tugilgan", "✨ Imkoniyatlar": "/imkoniyatlar", "📊 Tahlil": "/tahlil", "👥 Guruhlarim": "/guruhlarim",
            "📣 E’lon": "/elon", "📈 Statistika": "/statistika"}
STAFF = ("oqituvchi", "rahbariyat", "admin")


STAFF_COMMANDS = [{"command": c, "description": d} for c, d in (
    ("start", "🏠 Bosh menyu"), ("guruhlarim", "👥 Guruh chatlarini ulash"), ("tahlil", "📊 So‘rovnoma tahlili + AI"),
    ("elon", "📣 E’lon yuborish"), ("statistika", "📈 Bot statistikasi"), ("sorovlar", "📋 So‘rovnomalar"),
    ("jadval", "📅 Dars jadvali"), ("viktorina", "🧠 Viktorina"), ("reyting", "🏆 Reyting"), ("imkoniyatlar", "✨ Imkoniyatlar"))]


def menu_for(link):
    if not link:
        return GUEST_MENU
    return STAFF_MENU if link["role"] in STAFF else MENU


FEATURES = """✨ <b>RaqamEtika boti imkoniyatlari</b>

<b>Hamma uchun (hoziroq):</b>
📋 Anonim so‘rovnomalar (SWOT va b.) – shu yerda tugmalar bilan to‘ldiriladi
🧠 Raqamli etika viktorinasi + 🏆 reyting
💡 Kun maslahati · 🤖 AI yordamchi (istalgan savolni yozing)

<b>Hisob ulangandan keyin (🔗 Hisobni ulash):</b>
📝 Testlarim · 📊 Natijalarim · 📅 Bugungi/ertangi dars jadvali
✉️ Murojaatlarim + javob kelganda xabar
🔔 Yangi test, so‘rovnoma, muddat eslatmalari
📬 Yakshanba – haftalik shaxsiy dayjest
🎂 Tug‘ilgan kun tabrigi (09:00)

<b>Talabalar guruhi chatida (bot guruhga qo‘shilgach):</b>
⏰ Birinchi darsdan 1 soat oldin – kasbga moslab AI yozgan motivatsion xat + bugungi jadval (#yaxshiyamborsiz)
🌙 19:00 – ertangi dars jadvali
🎉 09:00 – guruhdoshning tug‘ilgan kuni tabrigi (F.I.Sh.)
🧠 Chorshanba 14:00 – guruh viktorinasi
/jadval · /ertaga

<b>O‘qituvchi, rahbariyat, admin uchun:</b>
👥 Guruhlarim – guruh chatlarini botga ulash
📊 Tahlil – so‘rovnoma natijalari + AI xulosasi
📣 E’lon – hammaga yoki talabalarga xabar
📈 Statistika – obunachilar, javoblar, viktorina"""


def _btn(b):
    return {"text": b[0], "callback_data": b[1][3:]} if b[1].startswith("cb:") else {"text": b[0], "url": b[1]}


def send(con, chat_id: int, text: str, button: tuple | None = None, markup: dict | None = None) -> dict:
    p = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if button:
        p["reply_markup"] = {"inline_keyboard": [[_btn(b)] for b in (button if isinstance(button, list) else [button])]}
    elif markup:
        p["reply_markup"] = markup
    return call(_tok(con), "sendMessage", p)


def notify_user(con, user_id: int, text: str, button: tuple | None = None) -> bool:
    """Boshqa modullar uchun: foydalanuvchi botga bog‘langan bo‘lsa xabar yuboradi (xato bo‘lsa jim)."""
    if not _tok(con):
        return False
    r = con.execute("SELECT chat_id FROM tg_links WHERE user_id=?", (user_id,)).fetchone()
    if not r:
        return False
    res = send(con, r["chat_id"], text, button)
    if not res.get("ok") and res.get("error_code") == 403:  # foydalanuvchi botni bloklagan
        con.execute("DELETE FROM tg_links WHERE user_id=?", (user_id,))
        con.commit()
    return bool(res.get("ok"))


_READY: set = set()
_HOOKS: dict = {}  # sinov va boshqa modullar uchun ichki funksiyalarga havola


def _ensure(con):
    key = con.execute("PRAGMA database_list").fetchone()[2]
    if key in _READY:
        return
    con.executescript(SCHEMA)
    con.commit()
    _READY.add(key)


def _now():
    return db.now()


def _code_ok(con, code: str):
    r = con.execute("SELECT * FROM tg_codes WHERE code=?", (code,)).fetchone()
    if not r:
        return None
    try:
        t = datetime.fromisoformat(r["created_at"])
    except ValueError:
        return None
    if datetime.now(timezone.utc) - t > timedelta(minutes=CODE_TTL_MIN):
        con.execute("DELETE FROM tg_codes WHERE code=?", (code,))
        return None
    return r


ROLE_UZ = {"talaba": "Talaba", "oqituvchi": "O‘qituvchi", "rahbariyat": "Rahbariyat", "admin": "Administrator"}
E = html.escape


def _pending_surveys(con, user, open_fn):
    p = SV.profile(con, user)
    done = {r["survey_id"] for r in con.execute("SELECT survey_id FROM survey_done WHERE user_id=?", (user["id"],))}
    out = []
    for s in con.execute("SELECT * FROM surveys WHERE status='open' AND deleted_at IS NULL ORDER BY id DESC"):
        if s["id"] in done or not open_fn(s) or not SV.matches(json.loads(s["targets"] or "{}"), user, p):
            continue
        out.append(s)
    return out


def _pub(con, sid):
    try:
        r = con.execute("SELECT token FROM survey_public WHERE survey_id=? AND active=1", (sid,)).fetchone()
        return r["token"] if r else None
    except Exception:  # noqa: BLE001  (ochiq havola moduli yo‘q bo‘lsa)
        return None


def public_surveys(con, open_fn):
    try:
        rows = con.execute("SELECT s.*, p.token FROM surveys s JOIN survey_public p ON p.survey_id=s.id "
                           "WHERE p.active=1 AND s.status='open' AND s.deleted_at IS NULL ORDER BY s.id").fetchall()
    except Exception:  # noqa: BLE001
        return []
    return [r for r in rows if open_fn(r)]


def fillable(con, s) -> bool:
    """Telegram ichida to‘ldirish mumkinmi: anonim + ochiq havolali, majburiy fayl savoli yo‘q."""
    if not s["anonymous"] or not _pub(con, s["id"]):
        return False
    return not con.execute("SELECT 1 FROM survey_questions WHERE survey_id=? AND type='file' AND required=1", (s["id"],)).fetchone()


def survey_message(con, s, name: str | None = None):
    tok = _pub(con, s["id"])
    url = f"{_base(con)}/s/{tok}" if tok else f"{_base(con)}/#/sorovlar?s={s['id']}"
    lines = [f"📋 <b>Yangi so‘rovnoma</b>" + (f", {E(name.split()[0] if name else '')}" if name else ""), "",
             f"<b>{E(s['title'])}</b>"]
    if s["description"]:
        lines.append(E(s["description"][:600]))
    if s["closes_at"]:
        lines.append(f"\n⏳ Muddat: {E(str(s['closes_at'])[:16].replace('T', ' '))} (UTC)")
    if tok:
        lines.append("\n🔒 Anonim: ism so‘ralmaydi, ro‘yxatdan o‘tish shart emas – tugmani bosing.")
    else:
        lines.append("\n" + ("🔒 Javoblar anonim." if s["anonymous"] else "")
                     + " Platformaga o‘z login/parolingiz bilan kiring.")
    if tok and fillable(con, s):
        return "\n".join(lines).strip(), [("✍️ Shu yerda – Telegramda to‘ldirish", f"cb:f:{s['id']}"), ("🌐 Saytda ochish", url)]
    return "\n".join(lines).strip(), ("📝 So‘rovnomani ochish", url)


MOTIV = [
    "⏰ Vaqtida kelish – o‘qituvchiga, guruhdoshlarga va o‘zingizga bo‘lgan hurmat belgisi.",
    "🚀 Muvaffaqiyat katta qadamlardan emas, har kuni vaqtida qo‘yilgan kichik qadamlardan tug‘iladi.",
    "📚 Darsning birinchi 5 daqiqasi – mavzuning kaliti. Uni o‘tkazib yubormang!",
    "🌅 Erta turgan – yo‘l ochar. Bugun ham darsga 5 daqiqa oldin keling.",
    "🎯 Intizom – maqsad bilan natija orasidagi ko‘prik.",
    "💪 Bugun vaqtida kelish – ertangi muvaffaqiyatning poydevori.",
    "🕗 Kechikish odat bo‘lmasin: soatingizni 10 daqiqa oldinga qo‘yib ko‘ring.",
    "🌟 Har bir dars – yangi imkoniyat. Imkoniyat esa kechikkanni kutmaydi.",
    "🧭 Rejali talaba vaqtni boshqaradi, rejasiz talabani vaqt boshqaradi.",
    "📖 Bilim – eng ishonchli sarmoya. Uning foizi esa har kuni darsda to‘lanadi.",
    "⚡ O‘z vaqtida boshlangan kun – yarim bajarilgan kun.",
    "🤝 Guruhingiz – jamoa. Jamoada har bir a’zoning o‘z vaqtida bo‘lishi muhim.",
    "🏆 Chempionlar mashg‘ulotga kechikmaydi. Siz ham bugungi darsning chempioni bo‘ling!",
    "🌱 Kichik odatlar katta o‘zgarish yasaydi: bugun darsga birinchilardan bo‘lib keling.",
    "🔔 Qo‘ng‘iroq sizni emas, siz qo‘ng‘iroqni kuting.",
    "🛡 Raqamli etika ham intizomdan boshlanadi: telefonni dars paytida ovozsiz qiling.",
    "📵 Darsda ijtimoiy tarmoq emas, bilim yangilansin.",
    "☕ Nonushta qiling, yo‘lga erta chiqing – miyangiz sizga rahmat aytadi.",
    "🎓 Diplom bir kunda emas, har kuni vaqtida kelingan darslar bilan yoziladi.",
    "🧠 Diqqat – eng qimmat resurs. Uni dars boshidan to‘liq bering.",
    "⭐ Bugungi harakatingiz – ertangi kasbingizning tayanchi.",
    "🗓 Jadvalni oldindan ko‘rib qo‘ying – kun hayratsiz o‘tadi.",
    "🌍 Dunyo vaqtni qadrlaydiganlarni qadrlaydi.",
    "🔥 Motivatsiya boshlatadi, odat esa davom ettiradi. Vaqtida kelish odatini yarating!",
    "💡 Savolingiz bo‘lsa – darsda bering. Eng yaxshi javob ham o‘sha yerda.",
]

# ------------------------------------------------------------------ Kunlik motivatsion xat (kasbga moslashtirilgan)
HASHTAG = "#yaxshiyamborsiz"

PROF = {  # kalit so‘zlar -> (kasb nomi, kasbga xos jumlalar)
    "it": (("axborot", "dastur", "kompyuter", "informatika", "raqamli", "kiber", "it", "telekommunik", "sun’iy", "suniy"), "dasturchi va IT mutaxassisi", [
        "Kod ham, karyera ham bir xil qoidaga bo‘ysunadi: kichik, lekin har kungi commitlar katta loyihani yaratadi.",
        "Dasturchi uchun deadline – muqaddas. O‘qishdagi deadline esa dars boshlanish vaqti.",
        "Server bir soniya kechiksa, minglab foydalanuvchi kutib qoladi. Siz ham kelajakdagi tizimingizni hozirdan intizomga o‘rgating.",
        "Eng yaxshi algoritm ham to‘g‘ri vaqtda ishga tushmasa foydasiz – bugungi darsga o‘z vaqtida «deploy» bo‘ling.",
        "Bug’ni topish uchun diqqat kerak, diqqat esa darsning birinchi daqiqasidan boshlanadi.",
        "Kiberxavfsizlik mutaxassisi hech qachon «keyinroq» demaydi – bilim ham shunday.",
        "IT dunyosida har kuni yangi texnologiya chiqadi. Ulgurish uchun bugungi darsdan boshlang.",
        "Toza kod – toza odatlardan. Vaqtida kelish – eng toza odat.",
        "Har bir dars – yangi kutubxona: uni bugun «import» qilsangiz, ertaga loyihangizda ishlatasiz.",
        "Startaplar g‘oyadan emas, intizomli jamoadan o‘sadi.",
        "Sun’iy intellektni yaratadigan ham, boshqaradigan ham – bilimli inson.",
        "Tarmoqdagi kechikish (latency) kabi, darsga kechikish ham natijani sekinlashtiradi.",
        "Dasturchi xato kodni tuzatadi, talaba esa yo‘qotilgan darsni tuzata olmaydi – vaqtida keling.",
        "Bugungi mavzu ertangi intervyu savoli bo‘lishi mumkin.",
        "Raqamli dunyoni o‘zgartiradiganlar – vaqtni qadrlaydiganlar.",
        "Har bir yozilgan qator kod kabi, har bir qatnashilgan dars ham portfelingizga qo‘shiladi.",
        "Debug qilishdan ko‘ra xatoning oldini olish oson – darsni o‘tkazib yubormaslik ham shunday.",
    ]),
    "ped": (("pedagog", "o‘qituvchi", "oqituvchi", "ta’lim", "talim", "maktabgacha", "boshlang‘ich", "boshlangich", "psixolog", "defektolog", "tarbiya"), "pedagog", [
        "Ertaga sizdan o‘rnak oladigan o‘quvchilar bor – vaqtida kelish odatini bugundan shakllantiring.",
        "Ustoz bo‘lish – avvalo shogird bo‘la bilishdan boshlanadi.",
        "Sinf eshigidan birinchi bo‘lib kiradigan o‘qituvchi bo‘lish uchun bugun auditoriyaga birinchilardan bo‘lib keling.",
        "Bolalar so‘zdan ko‘ra namunaga ko‘proq ergashadi. Sizning namunangiz bugundan yoziladi.",
        "Yaxshi pedagog darsni qo‘ng‘iroqdan oldin boshlaydi – tayyorgarlik bilan.",
        "Har bir dars – kelajakdagi o‘quvchilaringizga beradigan bilimingizning poydevori.",
        "Intizomli o‘qituvchi intizomli avlod tarbiyalaydi.",
        "Pedagogika – sabr va vaqtni qadrlash san’ati.",
        "Bugun o‘rgangan metodikangiz ertaga yuzlab bolalar hayotini o‘zgartirishi mumkin.",
        "O‘qituvchi kechiksa – butun sinf kutadi. Bu mas’uliyatni hozirdan his qiling.",
        "Bilim nuri – ustozdan shogirdga. Nur o‘z vaqtida yonishi kerak.",
        "Eng yaxshi dars rejasi ham o‘z vaqtida boshlanmasa samarasiz.",
        "Siz – kelajak maktabining yuzi. Yuz esa odobdan boshlanadi.",
        "Psixologiya aytadi: odatlar 21 kunda shakllanadi. Bugun vaqtida kelishning 1-kuni bo‘lsin.",
        "Ta’lim – millat kelajagi. Kelajak esa bugungi darsdan qurilmoqda.",
        "O‘quvchining ishonchi o‘qituvchining punktualligidan boshlanadi.",
        "Har bir yangi bilim – kelajakdagi darsingiz uchun yangi slayd.",
    ]),
    "eco": (("iqtisod", "moliya", "buxgalter", "bank", "menejment", "marketing", "biznes", "soliq", "audit", "logistika", "turizm"), "iqtisodchi va menejer", [
        "Biznesda vaqt – pul. O‘qishda esa vaqt – bilim, bilim esa kelajakdagi daromad.",
        "Har bir qatnashilgan dars – shaxsiy kapitalingizga qilingan investitsiya.",
        "Muvaffaqiyatli menejer uchrashuvga kechikmaydi. Mashqni bugungi darsdan boshlang.",
        "Bozor kechikkanlarni kutmaydi – raqobatda oldinda bo‘lish punktuallikdan boshlanadi.",
        "Murakkab foiz kabi: har kungi kichik intizom yillar o‘tib ulkan natija beradi.",
        "Bankir ishonchni vaqtida bajarilgan majburiyatlar bilan qozonadi.",
        "Marketingda birinchi taassurot hal qiluvchi. Darsga vaqtida kelish – o‘qituvchidagi taassurotingiz.",
        "Moliyaviy hisobot aniqlikni yaxshi ko‘radi – vaqt ham shunday.",
        "Eng qimmat aktiv – vaqt. Uni bugun to‘g‘ri sarflang.",
        "Lider jamoasidan oldin keladi. Siz ham guruhingizda lider bo‘ling.",
        "Logistikada bir soat kechikish – yo‘qotilgan buyurtma. Darsda – yo‘qotilgan mavzu.",
        "Tadbirkorlik g‘oyasi bir kunda tug‘iladi, uni amalga oshirish uchun esa har kungi intizom kerak.",
        "Bugungi daromad – kechagi bilim; ertangi daromad – bugungi dars.",
        "Auditor xatoni topadi, intizomli talaba esa xatoga yo‘l qo‘ymaydi.",
        "Turizmda vaqtida jo‘nagan poyezd sayohatni boshlaydi – darsingiz ham.",
        "Risklarni boshqarishni o‘rganing: eng katta risk – darsni o‘tkazib yuborish.",
        "Rejalashtirish – menejmentning birinchi funksiyasi. Ertangi kuningizni bugun rejalang.",
    ]),
    "med": (("tibbiy", "tibbiyot", "hamshira", "farmats", "stomatolog", "davolash", "pediatr", "sog‘liq", "sogliq"), "shifokor va tibbiyot xodimi", [
        "Tibbiyotda bir daqiqa – inson hayoti. Punktuallikni bugundan odat qiling.",
        "Shifokorning bilimi – bemorning ishonchi. Har bir dars shu ishonchni mustahkamlaydi.",
        "Navbatchilikka kechikmaydigan shifokor talabalikda darsga kechikmagan.",
        "Anatomiyadagi har bir atama ertaga to‘g‘ri tashxisga aylanadi.",
        "Qasamyodga sodiqlik intizomdan boshlanadi.",
        "Sog‘lom turmush tarzi: erta yotish, erta turish va darsga vaqtida kelish.",
        "Bemorlar sizni kutadi – bugun esa bilim sizni kutyapti.",
        "Tibbiyot – umrbod o‘qish kasbi. Bugungi dars – shu yo‘lning yana bir qadami.",
        "Aniqlik – shifokorning eng yaxshi do‘sti. Vaqtda ham aniq bo‘ling.",
        "Hamshiraning e’tibori bemorni tuzatadi, talabaning e’tibori esa kelajagini.",
        "Laboratoriyadagi har bir tajriba kelajakdagi kashfiyotning boshlanishi.",
        "Shoshilinch holatda tezlik kerak, o‘qishda esa muntazamlik.",
        "Mehr va bilim – tibbiyotning ikki qanoti. Bugun bilim qanotini mustahkamlang.",
        "Har kuni o‘rganilgan bitta yangi narsa – kelajakda qutqarilgan bitta hayot.",
        "Dori o‘z vaqtida ichilsa foyda beradi – bilim ham o‘z vaqtida olinsa.",
        "Ertangi jarroh bugun darsda diqqat bilan o‘tiradi.",
        "Inson salomatligi – eng oliy qadriyat; unga xizmat qilish uchun bugundan tayyorlaning.",
    ]),
    "eng": (("muhandis", "texnolog", "qurilish", "energetika", "mashinasozlik", "elektr", "konchilik", "metallurg", "kimyo", "transport", "avtomat", "arxitekt", "geolog", "neft"), "muhandis", [
        "Ko‘prik ham, karyera ham mustahkam poydevordan quriladi – poydevor esa har kungi darslar.",
        "Muhandislikda aniqlik millimetrda, intizom esa daqiqada o‘lchanadi.",
        "Zavodda smena vaqtida boshlanadi – o‘qishda ham shunday bo‘lsin.",
        "Har bir formula ertaga real loyihada ishlaydigan qurolga aylanadi.",
        "Mexanizm bitta tishli g‘ildirak kechiksa to‘xtaydi. Guruhingizning mexanizmida o‘z o‘rningizni bilib keling.",
        "Energetik kabi o‘ylang: energiyani bekorga sarflamang – vaqtni ham.",
        "Qurilishda chizma – reja, intizom – sifat kafolati.",
        "Bugungi laboratoriya ertangi ishlab chiqarishning prototipi.",
        "Texnika xavfsizligi qoidasi: shoshilmang, kechikmang, e’tiborli bo‘ling.",
        "Katta inshootlar kichik, lekin aniq qadamlar bilan quriladi.",
        "Muhandis muammoni ko‘radi va yechim topadi. Bugungi yechim – darsga vaqtida kelish.",
        "Sifat nazorati boshidan boshlanadi – kuningiz ham.",
        "Arxitektor kelajakni chizadi. Siz ham bugun o‘z kelajagingiz chizmasini chizing.",
        "Kimyoda reaksiya to‘g‘ri sharoitda boradi – bilim ham diqqatli darsda.",
        "Transport jadval bilan ishlaydi; muvaffaqiyatli talaba ham.",
        "Har bir yangi tushuncha – loyihangizdagi yana bir mustahkam detal.",
        "Ishonchli muhandis – vaqtida topshirilgan loyiha egasi.",
    ]),
    "law": (("huquq", "yurist", "sud", "prokuror", "xalqaro munosabat", "siyosat", "davlat boshqaruvi"), "huquqshunos", [
        "Sud majlisi kechikkan advokatni kutmaydi. Punktuallik – huquqshunosning sharafi.",
        "Qonun aniqlikni talab qiladi – vaqt ham.",
        "Adolat bilimdan boshlanadi, bilim esa har kungi darsdan.",
        "Yaxshi yurist dalilni o‘z vaqtida taqdim etadi. Siz ham bugun o‘z vaqtida keling.",
        "Huquqiy madaniyat – intizom madaniyatining davomi.",
        "Har bir modda ertaga kimningdir huquqini himoya qilishingizga yordam beradi.",
        "Muzokaralarda birinchi kelgan tomon ustunlikka ega.",
        "Davlat xizmatchisining obro‘si vaqtida bajarilgan vazifalardan yig‘iladi.",
        "Qonunni bilish – huquq, uni hurmat qilish – madaniyat.",
        "Notiqlik san’ati tayyorgarlikdan, tayyorgarlik esa darsdan boshlanadi.",
        "Xalqaro munosabatlarda protokol muhim: vaqtida kelish – eng birinchi qoida.",
        "Adolatli jamiyat mas’uliyatli fuqarolardan quriladi.",
        "Har bir ish hujjatlardan, har bir karyera intizomdan boshlanadi.",
        "Bugungi bahs-munozara ertangi g‘alabali nutqning mashqi.",
        "Ishonchli himoyachi – vaqtni boshqara oladigan himoyachi.",
        "Qonun ustuvorligi o‘zimizdan – o‘z vaqtimizni hurmat qilishdan boshlanadi.",
        "Siz – kelajak adolati posboni. Posbon postiga kechikmaydi.",
    ]),
    "fil": (("filolog", "til", "adabiyot", "tarjima", "jurnalist", "tarix", "san’at", "sanat", "musiqa", "dizayn", "sport", "jismoniy", "madaniyat"), "ijodkor va gumanitar soha mutaxassisi", [
        "Har bir buyuk asar bir sahifadan, har bir buyuk karyera bir darsdan boshlanadi.",
        "So‘z – qurol, bilim – uning o‘tkirligi. Bugun qurolingizni charxlang.",
        "Tarjimon bir so‘zni o‘tkazib yuborsa, ma’no o‘zgaradi. Bir darsni o‘tkazib yuborsangiz – bilim.",
        "Jurnalist yangilikka kechikmaydi. Siz ham bilimga kechikmang.",
        "Tarix vaqtni qadrlaganlarni eslaydi.",
        "Ilhom ishlayotgan odamga keladi – auditoriyada sizni kutadi.",
        "Har bir til – yangi dunyo; bugun shu dunyoga yana bir qadam qo‘ying.",
        "Sportchi mashg‘ulotni o‘tkazib yubormaydi – chempionlik intizomdan.",
        "Musiqada ritm hamma narsa. Kuningizning ritmini vaqtida kelish bilan boshlang.",
        "Dizayner detallarni ko‘radi; kuningizning eng muhim detali – darsga vaqtida kelish.",
        "Kitob o‘qigan aql – keng, intizomli aql – kuchli.",
        "Buyuk shoirlar ham ustozlaridan saboq olgan.",
        "Madaniyat – birinchi navbatda o‘zgalar vaqtini hurmat qilish.",
        "Har bir yangi qoida ertaga ravon nutqingizga aylanadi.",
        "Ijod erkinlik, lekin uni tartib oziqlantiradi.",
        "Sahna kechikkan aktyorni kutmaydi.",
        "Bugungi kichik mashq ertangi katta sahnaning kaliti.",
    ]),
}
GENERAL = ("mutaxassis", [
    "Har bir dars – kelajakdagi kasbingizga qo‘yilgan g‘isht.",
    "Muvaffaqiyat – har kuni takrorlangan kichik harakatlar yig‘indisi.",
    "Kasbingiz ustasi bo‘lish uchun bugungi mavzuni ham o‘zlashtiring.",
    "Intizomli talaba – ishonchli mutaxassis.",
    "Kelajakdagi ish beruvchingiz sizning odatlaringizni ko‘radi.",
    "Bilim – hech kim tortib ololmaydigan boylik.",
    "Bugun o‘rgangan narsangiz ertaga sizni boshqalardan ajratib turadi.",
    "Mas’uliyat kichik narsalardan – vaqtida kelishdan boshlanadi.",
    "Professional bo‘lish – har kuni o‘z ustida ishlash.",
    "Har bir savol – yangi imkoniyat. Darsda savol bering.",
    "Orzu qilish – boshlanish, o‘qish – yo‘l, intizom – yetib borish.",
    "Mutaxassislar ham bir vaqtlar siz o‘tirgan partada o‘tirgan.",
    "Bugungi kun – qolgan hayotingizning birinchi kuni. Uni to‘g‘ri boshlang.",
    "Har bir qadam muhim – ayniqsa darsga tomon qo‘yilgani.",
    "Vaqtida kelish – o‘zingizga va jamoangizga bo‘lgan hurmat.",
    "Kasbiy muvaffaqiyat talabalik odatlaridan o‘sadi.",
    "Siz – kelajakning kadri. Kadr esa intizomli bo‘ladi.",
])
OPEN = [
    "🌅 Xayrli tong, aziz talabalar!", "☀️ Assalomu alaykum, kelajak mutaxassislari!", "🌤 Yangi kun – yangi imkoniyat!",
    "🔔 Darsga 1 soat qoldi!", "⏰ Diqqat, bugungi darslar tez orada boshlanadi!", "🌱 Yana bir o‘sish kuni boshlandi!",
    "💫 Bugun ham yangi bilimlar sizni kutmoqda!", "🚀 Tayyormisiz? Bugungi darslar yaqinlashmoqda!",
    "🌞 Hayrli kun, guruhimiz a’zolari!", "📣 Eslatma: darslar 1 soatdan keyin!", "🎯 Bugungi maqsad – bilim!",
    "🌄 Erta turgan – yo‘l ochar!", "🙌 Salom, guruhdoshlar!", "✨ Ajoyib kun boshlanmoqda!", "📚 Bilim sari yana bir kun!",
    "🧭 Kunni to‘g‘ri boshlaymiz!", "🔥 Bugun ham olg‘a!", "🌸 Tongingiz xayrli bo‘lsin!", "💡 Yangi kun – yangi g‘oyalar!",
    "🏁 Start oldidan 1 soat!", "🌍 Dunyo bugun ham bilimlilarni kutmoqda!", "🎓 Kelajak egalariga salom!", "⚡ Energiya bilan boshlaymiz!",
]
CLOSE = [
    "Darsga kechikmang – auditoriyada 5–10 daqiqa oldin bo‘ling.", "Yo‘lga hoziroq chiqsangiz, xotirjam yetib kelasiz.",
    "Kechikish – o‘qituvchi va guruhdoshlarga hurmatsizlik. Vaqtida keling!", "Telefoningizni ovozsiz qiling va darsga vaqtida keling.",
    "Bugun guruhda birinchilardan bo‘lib keling!", "Nonushtani unutmang va vaqtida yo‘lga chiqing.",
    "Yo‘lda tirbandlik bo‘lishi mumkin – erta chiqing.", "Daftaringiz va zaryadlangan qurilmangizni olib, vaqtida keling.",
    "Kechikib kelgan talaba mavzuning eng muhim qismini yo‘qotadi.", "Birinchi para – kun ritmi. Uni boy bermang!",
    "Davomat – reytingning bir qismi. Vaqtida keling!", "O‘z vaqtida kelish – eng oddiy, lekin eng kuchli odat.",
    "Bugun «kechikkanlar» ro‘yxatida emas, «faollar» ro‘yxatida bo‘ling.",
]


def _prof(direction: str):
    d = (direction or "").lower()
    for key, (kw, name, lines) in PROF.items():
        if any(k in d for k in kw):
            return key, name, lines
    return "gen", GENERAL[0], GENERAL[1]


def motiv_fallback(direction: str, day) -> str:
    """AI ishlamasa ham yilning har kuni boshqacha matn: kombinatsiya indekslari o‘zaro tub uzunliklar orqali takrorlanmaydi."""
    key, name, lines = _prof(direction)
    i = day.timetuple().tm_yday + day.year * 366
    return f"{OPEN[i % len(OPEN)]}\n\n{lines[i % len(lines)]}\n\n{CLOSE[i % len(CLOSE)]}\n\n{HASHTAG}"


def motiv_ai_prompt(direction: str, day, recent: list[str]) -> str:
    key, name, _ = _prof(direction)
    return (f"Bugun {day.strftime('%d.%m.%Y')} ({['dushanba', 'seshanba', 'chorshanba', 'payshanba', 'juma', 'shanba', 'yakshanba'][day.weekday()]}). "
            f"«{direction or 'umumiy'}» yo‘nalishida o‘qiydigan oliy ta’lim talabalari (kelajakdagi {name}lar) guruhining Telegram chatiga "
            "dars boshlanishidan 1 soat oldin yuboriladigan qisqa motivatsion xat yoz. Talablar: o‘zbek tilida (lotin), 3–5 jumla, "
            "boshida mos emoji bilan salom, kasbiga oid aniq misol yoki obraz, darsga kechikmay kelishni iliq eslatish, "
            "nasihatomuz emas – ruhlantiruvchi ohang, siyosat va din mavzusisiz, hech qanday HTML yoki Markdown belgisiz. "
            f"Oxirgi qator aynan shunday bo‘lsin: {HASHTAG}\n"
            "Oldingi kunlardagi xatlardan farqli bo‘lsin (takrorlama):\n- " + "\n- ".join(r[:160] for r in recent[-8:]))


# ------------------------------------------------------------------ AI yordamchi (Gemini, serverdagi umumiy kalit)
GEM = "https://generativelanguage.googleapis.com/v1beta/"
AI_DAY = 40  # bir foydalanuvchiga kunlik AI savollar
_ai_use: dict = {}

AI_SYS = """Sen «RaqamEtika» – Navoiy oliy ta’lim muassasasidagi raqamli etika (digital ethics) tahliliy platformasining
Telegram botidagi yordamchisan. Foydalanuvchi: {role}. Qisqa (ko‘pi bilan 8 jumla), aniq, xushmuomala javob ber; foydalanuvchi
qaysi tilda yozsa shu tilda (odatda o‘zbek lotin) javob ber. Mavzular: raqamli etika tamoyillari (akademik halollik, shaxsiy
ma’lumotlar maxfiyligi, kiberxavfsizlik va raqamli gigiyena, onlayn muloqot madaniyati, sun’iy intellektdan mas’uliyatli
foydalanish), platformadan foydalanish, o‘qish, so‘rovnomalar (masalan SWOT tahlil – kuchli/zaif tomonlar, imkoniyatlar,
xavflar). Platforma bo‘limlari: So‘rovnomalar, Fan testlari, Diagnostika, Mening natijam, Tavsiyalar, Dars jadvali,
Murojaat yuborish. Botda menyu: So‘rovnomalar, Testlarim, Dars jadvali, Natijalarim, Murojaatlarim. Test yoki imtihon
savollarining javobini AYTMA, uy vazifasini o‘rniga bajarib berma – o‘rgatuvchi yo‘l-yo‘riq ber. Parol, login yoki shaxsiy
ma’lumot so‘rama. Bilmasang – «Murojaat yuborish» bo‘limini tavsiya qil. HTML/Markdown belgilarisiz oddiy matn yoz."""

FAQ = [
    (r"parol|login|kir(a|o)lmay|kirish", "🔑 Parolni unutgan bo‘lsangiz, guruh kuratoringiz yoki platforma administratoriga murojaat qiling. "
     "Talabalar Talaba ID bilan ro‘yxatdan o‘tadi."),
    (r"so.?rov|swot|anketa", "📋 Sizga yuborilgan so‘rovnomalar: menyudagi «📋 So‘rovnomalar» tugmasi. Har birida «So‘rovnomani ochish» tugmasi bor."),
    (r"test|imtihon|qaydnoma", "📝 Testlaringiz: «📝 Testlarim». Natijalar: «📊 Natijalarim»."),
    (r"jadval|dars", "📅 Bugungi va ertangi darslar: «📅 Dars jadvali»."),
    (r"murojaat|shikoyat|taklif", "✉️ Murojaatlaringiz holati: «✉️ Murojaatlarim». Yangi murojaat platformadagi «Murojaat yuborish» bo‘limidan yuboriladi."),
    (r"etika|plagiat|halol|maxfiy|xavfsiz", "🛡 Raqamli etika – raqamli muhitda halollik, maxfiylik, xavfsizlik, muloqot madaniyati va SI dan mas’uliyatli "
     "foydalanish. O‘z darajangizni platformadagi «Diagnostika» bo‘limida aniqlang."),
]


def _gem(con, prompt: str, timeout: int = 25) -> str:
    key = db.get_setting(con, "gemini_key", "") or ""
    if not key:
        return ""
    model = db.get_setting(con, "gemini_model", "") or "models/gemini-2.5-flash"
    mode = db.get_setting(con, "gemini_auth", "") or "h"
    url, h = GEM + f"{model}:generateContent", {"x-goog-api-key": key}
    if mode == "q":
        from urllib.parse import quote
        url, h = url + "?key=" + quote(key, safe=""), {}
    elif mode == "b":
        h = {"Authorization": "Bearer " + key}
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.5, "maxOutputTokens": 700, "thinkingConfig": {"thinkingBudget": 0}}}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **h}, method="POST")
    try:
        with _opener().open(req, timeout=timeout) as r:
            j = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        if e.code == 400 and "thinking" in e.read().decode(errors="ignore").lower():
            body["generationConfig"].pop("thinkingConfig", None)
            req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **h}, method="POST")
            with _opener().open(req, timeout=timeout) as r:
                j = json.loads(r.read().decode())
        else:
            raise
    parts = (((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
    return "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()


def faq_answer(con, usr, text: str) -> str:
    low = text.lower()
    if db.get_setting(con, "tg_ai", "1") == "1" and db.get_setting(con, "gemini_key", ""):
        day = datetime.now(timezone.utc).strftime("%Y%m%d")
        k = (usr["id"], day)
        if _ai_use.get(k, 0) < AI_DAY:
            _ai_use[k] = _ai_use.get(k, 0) + 1
            try:
                ans = _gem(con, AI_SYS.format(role=ROLE_UZ.get(usr["role"], usr["role"])) + "\n\nSavol: " + text[:1500])
                if ans:
                    db.set_setting(con, "tg_ai_last_ok", db.now())
                    con.commit()
                    return "🤖 " + E(ans[:3500])
            except Exception as e:  # noqa: BLE001
                db.set_setting(con, "tg_ai_last_error", f"{db.now()} {type(e).__name__}: {str(e)[:150]}")
                con.commit()
        else:
            return "🤖 Bugungi AI savollar limiti tugadi. Ertaga yana yozing yoki menyudan foydalaning."
    for rx, ans in FAQ:
        if re.search(rx, low):
            return ans
    return "Men RaqamEtika botiman. Pastdagi menyudan tanlang: so‘rovnomalar, testlar, dars jadvali, natijalar, murojaatlar."


# ------------------------------------------------------------------ marshrutlar
class AnnIn(BaseModel):
    text: str = Field(min_length=3, max_length=3500)
    target: str = "hammasi"  # hammasi | ulangan | talaba | oqituvchi | rahbariyat


class DailyIn(BaseModel):
    gquiz: bool | None = None
    digest: bool | None = None
    daily: bool | None = None
    evening: bool | None = None
    dm: bool | None = None


class TokenIn(BaseModel):
    token: str = Field(default="", max_length=100)
    public_url: str | None = Field(default=None, max_length=200)
    ai_on: bool | None = None
    auto_survey: bool | None = None
    reminders: bool | None = None


def register(app, M):
    """M – app.main moduli (role, get_con, current_user, _survey, _survey_open, SURVEY_EDITORS va boshqalar)."""
    role, get_con, current_user = M.role, M.get_con, M.current_user
    survey_get, survey_open, editors = M._survey, M._survey_open, M.SURVEY_EDITORS
    def tcon(con=Depends(get_con)):
        _ensure(con)
        return con

    def _ip(request: Request) -> str:
        return request.client.host if request.client else "-"

    # ---------- har bir foydalanuvchi: holat va bog‘lash
    @app.get("/api/telegram/me", tags=["Telegram"])
    def tg_me(u=Depends(current_user), con=Depends(tcon)):
        r = con.execute("SELECT tg_username, tg_name, linked_at FROM tg_links WHERE user_id=?", (u["id"],)).fetchone()
        return {"configured": bool(_tok(con)), "bot": db.get_setting(con, "tg_bot_username", ""),
                "linked": bool(r), "tg_username": r["tg_username"] if r else None,
                "tg_name": r["tg_name"] if r else None, "linked_at": r["linked_at"] if r else None}

    @app.post("/api/telegram/link", tags=["Telegram"])
    def tg_link(u=Depends(current_user), con=Depends(tcon)):
        bot = db.get_setting(con, "tg_bot_username", "")
        if not _tok(con) or not bot:
            raise HTTPException(400, "Telegram bot hali sozlanmagan (administrator token kiritishi kerak)")
        con.execute("DELETE FROM tg_codes WHERE user_id=?", (u["id"],))
        code = "re" + secrets.token_urlsafe(12).replace("-", "x").replace("_", "y")
        con.execute("INSERT INTO tg_codes(code,user_id,created_at) VALUES(?,?,?)", (code, u["id"], _now()))
        con.commit()
        return {"code": code, "url": f"https://t.me/{bot}?start={code}", "bot": bot, "ttl_min": CODE_TTL_MIN}

    @app.delete("/api/telegram/me", tags=["Telegram"])
    def tg_unlink(request: Request, u=Depends(current_user), con=Depends(tcon)):
        r = con.execute("SELECT chat_id FROM tg_links WHERE user_id=?", (u["id"],)).fetchone()
        if r:
            con.execute("DELETE FROM tg_links WHERE user_id=?", (u["id"],))
            con.commit()
            send(con, r["chat_id"], "🔌 Hisobingiz RaqamEtika platformasidan uzildi.")
            SEC.audit(con, u, "telegram_uzildi", None, _ip(request))
        return {"ok": True}

    # ---------- administrator: token va holat
    @app.get("/api/telegram/admin", tags=["Telegram"])
    def tg_admin(u=Depends(role("admin")), con=Depends(tcon)):
        tok = _tok(con)
        info = call(tok, "getWebhookInfo") if tok else {}
        res = info.get("result") or {}
        by_role = {r["role"]: r["c"] for r in con.execute(
            "SELECT u.role, COUNT(*) c FROM tg_links l JOIN users u ON u.id=l.user_id GROUP BY u.role")}
        return {"configured": bool(tok), "token_hint": (tok[:4] + "…" + tok[-4:]) if tok else "",
                "bot": db.get_setting(con, "tg_bot_username", ""), "bot_name": db.get_setting(con, "tg_bot_name", ""),
                "public_url": _base(con),
                "cron_url": (f"{_base(con)}/api/v1/telegram/cron?k=" + db.get_setting(con, "tg_secret", "")[:16]) if tok else "",
                "webhook_ok": bool(res.get("url")), "pending": res.get("pending_update_count"),
                "last_error": res.get("last_error_message"), "error": None if info.get("ok", True) else info.get("description"),
                "linked": by_role, "linked_total": sum(by_role.values()),
                "subs": con.execute("SELECT COUNT(*) c FROM tg_subs WHERE active=1").fetchone()["c"],
                "ai_key": bool(db.get_setting(con, "gemini_key", "")), "ai_on": db.get_setting(con, "tg_ai", "1") == "1",
                "ai_last_ok": db.get_setting(con, "tg_ai_last_ok", ""), "ai_last_error": db.get_setting(con, "tg_ai_last_error", ""),
                "auto_survey": db.get_setting(con, "tg_auto_survey", "1") == "1", "reminders": db.get_setting(con, "tg_reminders", "1") == "1",
                "sends": [dict(r) for r in con.execute("SELECT * FROM tg_sends ORDER BY id DESC LIMIT 15")]}

    @app.put("/api/telegram/settings", tags=["Telegram"])
    def tg_settings(b: TokenIn, request: Request, u=Depends(role("admin")), con=Depends(tcon)):
        if b.public_url is not None:
            pu = b.public_url.strip().rstrip("/")
            if pu and not re.fullmatch(r"https://[A-Za-z0-9.\-]+(:\d+)?", pu):
                raise HTTPException(400, "Sayt manzili https://... ko‘rinishida bo‘lsin")
            db.set_setting(con, "public_url", pu)
        for k, v in (("tg_ai", b.ai_on), ("tg_auto_survey", b.auto_survey), ("tg_reminders", b.reminders)):
            if v is not None:
                db.set_setting(con, k, "1" if v else "0")
        tok = b.token.strip()
        if not tok:
            con.commit()
            return tg_admin(u, con)
        if not re.fullmatch(r"\d{5,15}:[A-Za-z0-9_\-]{30,60}", tok):
            raise HTTPException(400, "Token formati noto‘g‘ri (BotFather bergan 123456789:AA... ko‘rinishidagi matn)")
        me = call(tok, "getMe")
        if not me.get("ok"):
            raise HTTPException(400, "Telegram tokenni qabul qilmadi: " + str(me.get("description", "")))
        secret = secrets.token_urlsafe(24).replace("-", "x").replace("_", "y")
        hook = call(tok, "setWebhook", {"url": f"{_base(con)}/api/v1/telegram/webhook", "secret_token": secret,
                                         "allowed_updates": ["message", "callback_query"], "drop_pending_updates": True})
        if not hook.get("ok"):
            raise HTTPException(400, "Webhook o‘rnatilmadi: " + str(hook.get("description", "")))
        call(tok, "setMyCommands", {"commands": [
            {"command": "start", "description": "🏠 Bosh menyu"},
            {"command": "sorovlar", "description": "📋 So‘rovnomalar (SWOT va b.)"},
            {"command": "testlar", "description": "📝 Testlarim"},
            {"command": "jadval", "description": "📅 Bugungi dars jadvali"},
            {"command": "natijalar", "description": "📊 Natijalarim"},
            {"command": "murojaatlar", "description": "✉️ Murojaatlarim"},
            {"command": "viktorina", "description": "🧠 Raqamli etika viktorinasi"},
            {"command": "maslahat", "description": "💡 Kun maslahati"},
            {"command": "reyting", "description": "🏆 Viktorina reytingi"},
            {"command": "imkoniyatlar", "description": "✨ Bot imkoniyatlari"},
            {"command": "tugilgan", "description": "🎂 Tug‘ilgan kunimni kiritish"},
            {"command": "tahlil", "description": "📊 So‘rovnoma natijalari (xodimlar uchun)"},
            {"command": "ai", "description": "🤖 AI yordamchi"},
            {"command": "yordam", "description": "ℹ️ Yordam"},
            {"command": "uzish", "description": "🔌 Hisobni uzish / xabarlarni to‘xtatish"}]})
        call(tok, "setMyDescription", {"description": (
            "🛡 RaqamEtika – ta’lim jarayonida raqamli etika tahliliy platformasining rasmiy boti.\n\n"
            "📋 Anonim so‘rovnomalar (SWOT tahlil va b.)\n🤖 AI yordamchi: raqamli etika bo‘yicha maslahat\n"
            "📝 Testlar, 📅 dars jadvali, 📊 natijalar va ✉️ murojaatlar – platforma hisobingiz ulanganda\n\n"
            "«START» ni bosing 👇")})
        call(tok, "setMyShortDescription", {"short_description":
            "Raqamli etika platformasi: anonim so‘rovnomalar, AI yordamchi, testlar, dars jadvali va bildirishnomalar."})
        db.set_setting(con, "tg_token", tok)
        db.set_setting(con, "tg_secret", secret)
        db.set_setting(con, "tg_bot_username", me["result"].get("username", ""))
        db.set_setting(con, "tg_bot_name", me["result"].get("first_name", ""))
        old = con.execute("SELECT COUNT(*) c FROM tg_links").fetchone()["c"]
        if db.get_setting(con, "tg_bot_id", "") not in ("", str(me["result"].get("id"))):
            con.execute("DELETE FROM tg_links")  # boshqa bot: eski bog‘lanishlar endi ishlamaydi
        db.set_setting(con, "tg_bot_id", str(me["result"].get("id")))
        con.commit()
        SEC.audit(con, u, "telegram_sozlandi", {"bot": me["result"].get("username"), "oldingi_ulanishlar": old}, _ip(request))
        return tg_admin(u, con)

    @app.delete("/api/telegram/settings", tags=["Telegram"])
    def tg_off(request: Request, u=Depends(role("admin")), con=Depends(tcon)):
        tok = _tok(con)
        if tok:
            call(tok, "deleteWebhook")
        for k in ("tg_token", "tg_secret"):
            con.execute("DELETE FROM settings WHERE key=?", (k,))
        con.commit()
        SEC.audit(con, u, "telegram_ochirildi", None, _ip(request))
        return {"ok": True}

    # ---------- so‘rovnomani Telegram orqali yuborish
    def _aud(con, s):
        aud = SV.audience(con, json.loads(s["targets"] or "{}"))
        done_u = {r["user_id"] for r in con.execute("SELECT user_id FROM survey_done WHERE survey_id=?", (s["id"],))}
        links = {r["user_id"]: r["chat_id"] for r in con.execute("SELECT user_id, chat_id FROM tg_links")}
        return aud, done_u, links

    @app.get("/api/telegram/surveys", tags=["Telegram"])
    def tg_surveys(u=Depends(role(*editors)), con=Depends(tcon)):
        out = []
        for s in con.execute("SELECT * FROM surveys WHERE status='open' AND deleted_at IS NULL ORDER BY id DESC"):
            try:
                survey_get(con, s["id"], u)
            except HTTPException:
                continue
            aud, done_u, links = _aud(con, s)
            ids = [x[0]["id"] for x in aud]
            last = con.execute("SELECT at, sent FROM tg_sends WHERE kind='survey' AND ref_id=? ORDER BY id DESC LIMIT 1",
                               (s["id"],)).fetchone()
            out.append({"id": s["id"], "title": s["title"], "is_open": survey_open(s), "audience": len(ids),
                        "public": bool(_pub(con, s["id"])),
                        "subs_new": con.execute("SELECT COUNT(*) c FROM tg_subs WHERE active=1 AND chat_id NOT IN "
                                                "(SELECT chat_id FROM tg_delivered WHERE survey_id=?)", (s["id"],)).fetchone()["c"],
                        "linked": sum(1 for i in ids if i in links),
                        "waiting": sum(1 for i in ids if i in links and i not in done_u),
                        "done": sum(1 for i in ids if i in done_u),
                        "last_sent_at": last["at"] if last else None, "last_sent": last["sent"] if last else None})
        return {"configured": bool(_tok(con)), "bot": db.get_setting(con, "tg_bot_username", ""), "items": out,
                "subs": con.execute("SELECT COUNT(*) c FROM tg_subs WHERE active=1").fetchone()["c"],
                "can_all": u["role"] in ("admin", "rahbariyat")}

    @app.post("/api/telegram/surveys/{sid}/send-all", tags=["Telegram"])
    def tg_send_all(sid: int, request: Request, u=Depends(role("admin", "rahbariyat")), con=Depends(tcon)):
        """Ochiq (loginsiz) havolasi bor so‘rovnomani botning BARCHA obunachilariga yuborish (har biriga bir marta)."""
        s = survey_get(con, sid, u)
        if not _tok(con):
            raise HTTPException(400, "Telegram bot hali sozlanmagan")
        if not survey_open(s):
            raise HTTPException(400, "So‘rovnoma ochiq emas")
        if not _pub(con, sid):
            raise HTTPException(400, "Bu so‘rovnomaning ochiq (loginsiz) havolasi yo‘q: avval «Ochiq havola» yarating")
        text, btn = survey_message(con, s, None)
        sent = failed = 0
        for r in con.execute("SELECT chat_id FROM tg_subs WHERE active=1 AND chat_id NOT IN "
                             "(SELECT chat_id FROM tg_delivered WHERE survey_id=?)", (sid,)).fetchall():
            res = send(con, r["chat_id"], text, btn)
            if res.get("ok"):
                sent += 1
                con.execute("INSERT OR IGNORE INTO tg_delivered(chat_id,survey_id,at) VALUES(?,?,?)", (r["chat_id"], sid, _now()))
            else:
                failed += 1
                if res.get("error_code") == 403:
                    con.execute("UPDATE tg_subs SET active=0 WHERE chat_id=?", (r["chat_id"],))
                elif res.get("error_code") == 429:
                    time.sleep(min(5, int((res.get("parameters") or {}).get("retry_after", 2))))
            time.sleep(0.04)
        con.execute("INSERT INTO tg_sends(kind,ref_id,by_user,at,sent,failed) VALUES('survey_all',?,?,?,?,?)",
                    (sid, u["id"], _now(), sent, failed))
        con.commit()
        SEC.audit(con, u, "telegram_hammaga", {"id": sid, "yuborildi": sent, "xato": failed}, _ip(request))
        return {"sent": sent, "failed": failed}

    @app.post("/api/telegram/surveys/{sid}/send", tags=["Telegram"])
    def tg_send_survey(sid: int, request: Request, u=Depends(role(*editors)), con=Depends(tcon)):
        s = survey_get(con, sid, u)
        if not _tok(con):
            raise HTTPException(400, "Telegram bot hali sozlanmagan")
        if not survey_open(s):
            raise HTTPException(400, "So‘rovnoma ochiq emas: avval uni yuboring (holati «ochiq» bo‘lsin)")
        r = _broadcast_survey(con, s, u["id"])
        SEC.audit(con, u, "telegram_sorovnoma", {"id": sid, "yuborildi": r["sent"], "xato": r["failed"]}, _ip(request))
        return r

    # ---------- Telegram -> server (webhook)
    @app.post("/api/v1/telegram/webhook", include_in_schema=False)
    async def tg_webhook(request: Request, x_telegram_bot_api_secret_token: str | None = Header(default=None)):
        con = db.connect()
        try:
            _ensure(con)
            secret = db.get_setting(con, "tg_secret", "")
            if not secret or not x_telegram_bot_api_secret_token or not secrets.compare_digest(secret, x_telegram_bot_api_secret_token):
                raise HTTPException(403, "Ruxsat yo‘q")
            try:
                upd = await request.json()
            except Exception:  # noqa: BLE001
                return {"ok": True}
            uid = upd.get("update_id")
            if uid is not None:
                if uid in _seen:
                    return {"ok": True}
                _seen.append(uid)
                del _seen[:-300]
            cq = upd.get("callback_query")
            if cq:
                m = cq.get("message") or {}
                ch = (m.get("chat") or {}).get("id")
                call(_tok(con), "answerCallbackQuery", {"callback_query_id": cq.get("id")}, timeout=5)
                if ch and (m.get("chat") or {}).get("type") == "private":
                    try:
                        _callback(con, ch, m.get("message_id"), cq.get("from") or {}, str(cq.get("data") or ""))
                    except Exception as e:  # noqa: BLE001
                        send(con, ch, f"⚠️ Xatolik: {type(e).__name__}. Qaytadan urinib ko‘ring.")
                return {"ok": True}
            msg = upd.get("message") or {}
            chat = msg.get("chat") or {}
            if chat.get("type") in ("group", "supergroup"):
                try:
                    _group_msg(con, chat, msg)
                except Exception:  # noqa: BLE001
                    pass
                return {"ok": True}
            if chat.get("type") != "private" or not msg.get("text"):
                return {"ok": True}
            frm = msg.get("from") or {}
            nm = " ".join(x for x in (frm.get("first_name"), frm.get("last_name")) if x) or None
            con.execute("""INSERT INTO tg_subs(chat_id,tg_username,tg_name,first_at,last_at,active) VALUES(?,?,?,?,?,1)
                           ON CONFLICT(chat_id) DO UPDATE SET tg_username=excluded.tg_username, tg_name=excluded.tg_name,
                           last_at=excluded.last_at, active=1""", (chat["id"], frm.get("username"), nm, _now(), _now()))
            con.commit()
            txt = msg["text"].strip()
            if not txt.startswith("/") and txt not in MENU_CMD and chat["id"] in _pending_ann and _pending_ann[chat["id"]] is None:
                _ask_ann_target(con, chat["id"], txt)
                return {"ok": True}
            if not txt.startswith("/") and txt not in MENU_CMD and _fill_text(con, chat["id"], txt):
                return {"ok": True}
            _handle(con, chat["id"], frm, txt)
            return {"ok": True}
        finally:
            con.close()

    _seen: list = []
    _pending_ann: dict = {}

    def _ask_ann_target(con, chat_id, text):
        _pending_ann[chat_id] = text[:3500]
        n_all = con.execute("SELECT COUNT(*) c FROM tg_subs WHERE active=1").fetchone()["c"]
        n_st = con.execute("SELECT COUNT(*) c FROM tg_links l JOIN users u ON u.id=l.user_id WHERE u.role='talaba'").fetchone()["c"]
        n_gr = con.execute("SELECT COUNT(*) c FROM tg_groups WHERE active=1").fetchone()["c"]
        send(con, chat_id, f"📣 <b>E’lon:</b>\n\n{E(text[:3500])}\n\nKimga yuboray?", [
            (f"👥 Barcha obunachilarga ({n_all})", "cb:el:hammasi"), (f"🎓 Talabalarga ({n_st})", "cb:el:talaba"),
            (f"💬 Guruh chatlariga ({n_gr})", "cb:el:guruhlar"), ("✖️ Bekor qilish", "cb:el:x")])

    def _guest_surveys(con, chat_id, intro=""):
        ps = public_surveys(con, _open_fn)
        if not ps:
            send(con, chat_id, (intro + "\n\n" if intro else "") + "📋 Hozircha ochiq so‘rovnoma yo‘q. Yangi so‘rovnoma chiqsa, shu yerga xabar keladi.",
                 markup=GUEST_MENU)
            return
        L = [intro + "\n" if intro else "", "📋 <b>Ochiq so‘rovnomalar</b> (anonim, ro‘yxatdan o‘tish shart emas):", ""]
        btn = []
        for i, s in enumerate(ps[:8], 1):
            L.append(f"{i}️⃣ <b>{E(s['title'])}</b>")
            if fillable(con, s):
                btn.append((f"✍️ {i}. {s['title'][:38]}", f"cb:f:{s['id']}"))
            else:
                btn.append((f"🌐 {i}. {s['title'][:38]}", f"{_base(con)}/s/{s['token']}"))
        L.append("\n✍️ – javobni shu yerda, tugmalar bilan berasiz (1–5 daqiqa).\nJavoblar faqat umumlashtirilgan holda ilmiy "
                 "maqsadda ishlatiladi. Rahmat! 🙏")
        send(con, chat_id, "\n".join(L).strip(), btn)
        for s in ps[:8]:
            con.execute("INSERT OR IGNORE INTO tg_delivered(chat_id,survey_id,at) VALUES(?,?,?)", (chat_id, s["id"], _now()))
        con.commit()

    def _handle(con, chat_id, frm, text):
        base = _base(con)
        text = MENU_CMD.get(text, text)
        cmd, _, arg = text.partition(" ")
        cmd = cmd.split("@")[0].lower()
        link = con.execute("SELECT l.user_id, u.full_name, u.role, u.login FROM tg_links l JOIN users u ON u.id=l.user_id "
                           "WHERE l.chat_id=?", (chat_id,)).fetchone()
        MX = menu_for(link)
        code = arg.strip() if cmd == "/start" else (text if re.fullmatch(r"re[A-Za-z0-9]{10,20}", text) else "")
        if code:
            r = _code_ok(con, code)
            if not r:
                send(con, chat_id, "⚠️ Ulash havolasi eskirgan yoki noto‘g‘ri. Platformada «Telegram bot» sahifasidan "
                                   "yangi havola oling.", ("🌐 Platformani ochish", f"{base}/#/telegram"))
                con.commit()
                return
            uid = r["user_id"]
            con.execute("DELETE FROM tg_links WHERE chat_id=? OR user_id=?", (chat_id, uid))
            name = " ".join(x for x in (frm.get("first_name"), frm.get("last_name")) if x)
            con.execute("INSERT INTO tg_links(user_id,chat_id,tg_username,tg_name,linked_at) VALUES(?,?,?,?,?)",
                        (uid, chat_id, frm.get("username"), name or None, _now()))
            con.execute("DELETE FROM tg_codes WHERE user_id=?", (uid,))
            con.commit()
            usr = con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
            SEC.audit(con, usr, "telegram_ulandi", {"tg": frm.get("username")}, None)
            send(con, chat_id, f"✅ <b>Hisobingiz ulandi!</b>\n\n{E(usr['full_name'] or usr['login'])} "
                               f"({ROLE_UZ.get(usr['role'], usr['role'])})\n\nEndi yangi so‘rovnomalar va muhim "
                               "xabarlar shu yerga keladi. Pastdagi menyudan foydalaning.", markup=menu_for({"role": usr["role"]}))
            if usr["role"] in STAFF:
                call(_tok(con), "setMyCommands", {"scope": {"type": "chat", "chat_id": chat_id}, "commands": STAFF_COMMANDS})
                send(con, chat_id, "👥 Endi «👥 Guruhlarim» tugmasi orqali talabalar guruhlari chatlariga botni ulashingiz mumkin.")
            pend = _pending_surveys(con, usr, _open_fn)
            for s in pend[:3]:
                t, b = survey_message(con, s, usr["full_name"])
                send(con, chat_id, t, b)
            return
        if cmd in ("/help", "/yordam"):
            send(con, chat_id, "ℹ️ <b>Yordam</b>\n\n📋 So‘rovnomalar – sizga ochiq so‘rovnomalar\n📝 Testlarim, 📅 Dars jadvali, "
                               "📊 Natijalarim, ✉️ Murojaatlarim – hisob ulangandan keyin\n🤖 Istalgan savolni yozing – AI javob beradi\n\n"
                               "Buyruqlar: /start /sorovlar /holat /uzish", markup=MX)
            return
        if cmd == "/start":
            if link:
                send(con, chat_id, f"👋 Salom, {E((link['full_name'] or link['login']).split()[0])}! Hisobingiz ulangan "
                                   f"({ROLE_UZ.get(link['role'], link['role'])}).\n\nPastdagi menyudan tanlang yoki savolingizni yozing.", markup=MX)
                if link["role"] in STAFF:
                    send(con, chat_id, "👥 <b>Guruhlarim</b> – talabalar guruhi chatiga botni ulash (jadval, motivatsiya, tug‘ilgan kunlar)\n"
                                       "📊 <b>Tahlil</b> – so‘rovnoma natijalari va AI xulosasi\n📣 <b>E’lon</b> – xabar yuborish\n"
                                       "📈 <b>Statistika</b> – bot ko‘rsatkichlari", [("✨ Barcha imkoniyatlar", "cb:fx")])
            else:
                nm = E((frm.get("first_name") or "").strip())
                send(con, chat_id, f"👋 Assalomu alaykum{', ' + nm if nm else ''}!\n\n🛡 <b>RaqamEtika</b> – ta’lim jarayonida "
                                   "<b>raqamli etika</b> tahliliy platformasining rasmiy boti.\n\n"
                                   "Bu yerda siz:\n📋 anonim so‘rovnomalarda (SWOT tahlil va b.) qatnashasiz\n"
                                   "🤖 AI yordamchidan raqamli etika bo‘yicha maslahat olasiz\n"
                                   "🔗 platformadagi hisobingizni ulab, testlar, dars jadvali, natijalar va murojaatlaringizni "
                                   "shu yerda ko‘rasiz.\n\nPastdagi menyuda barcha bo‘limlar bor 👇", markup=MX)
                send(con, chat_id, FEATURES, [("🔐 Hisobni ulash (testlar, jadval, natijalar)", f"{base}/#/telegram?ulash=1"),
                                             ("🧠 Viktorinani boshlash", "cb:q:new")])
                _guest_surveys(con, chat_id)
            return
        if cmd in ("/tugilgan", "/tugilgankun"):
            if not link:
                send(con, chat_id, "🎂 Avval hisobingizni ulang («🔗 Hisobni ulash»).", markup=MX)
                return
            usr = con.execute("SELECT * FROM users WHERE id=?", (link["user_id"],)).fetchone()
            md = _parse_md(arg)
            if not usr["student_id"] or not md:
                send(con, chat_id, "🎂 Tug‘ilgan kuningizni kun.oy ko‘rinishida yozing, masalan: <code>/tugilgan 15.03</code>\n"
                                   "(yil so‘ralmaydi; faqat tabriklash uchun)." if usr["student_id"] else "🎂 Bu imkoniyat talabalar uchun.")
                return
            con.execute("INSERT INTO tg_bdays(student_id,md,src,at) VALUES(?,?,'talaba',?) ON CONFLICT(student_id) DO UPDATE "
                        "SET md=excluded.md, src='talaba', at=excluded.at", (usr["student_id"], md, _now()))
            con.commit()
            send(con, chat_id, f"🎂 Saqlandi: {md[3:]}.{md[:2]}. O‘sha kuni sizni tabriklaymiz! 🎉", markup=MX)
            return
        if cmd in ("/viktorina", "/quiz"):
            _quiz_next(con, chat_id, None)
            return
        if cmd == "/maslahat":
            send(con, chat_id, _tip(), markup=MX)
            return
        if cmd == "/bekor":
            _pending_ann.pop(chat_id, None)
            con.execute("DELETE FROM tg_fill WHERE chat_id=?", (chat_id,))
            con.commit()
            send(con, chat_id, "⏹ So‘rovnoma to‘xtatildi. Javoblar saqlanmadi.", markup=MX)
            return
        if cmd in ("/imkoniyatlar", "/funksiyalar"):
            send(con, chat_id, FEATURES, None if link else [("🔐 Hisobni ulash", f"{base}/#/telegram?ulash=1")])
            return
        if cmd in ("/guruhlarim", "/elon", "/tahlil", "/statistika") and not link:
            send(con, chat_id, "🔐 Bu bo‘lim o‘qituvchi, rahbariyat va admin uchun. Avval hisobingizni ulang.",
                 [("🔐 Saytga kirib ulash", f"{base}/#/telegram?ulash=1")])
            return
        if cmd == "/guruhlarim":
            lu = con.execute("SELECT * FROM users WHERE id=?", (link["user_id"],)).fetchone()
            if lu["role"] not in STAFF:
                send(con, chat_id, "👥 Bu bo‘lim o‘qituvchi va rahbariyat uchun.", markup=MX)
                return
            if lu["role"] == "oqituvchi":
                gids = sorted(M._teacher_groups(con, lu))
            else:
                gids = [r["id"] for r in con.execute("SELECT id FROM groups_ ORDER BY name")]
            linked = {r["group_id"]: r for r in con.execute("SELECT * FROM tg_groups WHERE active=1")}
            bot = db.get_setting(con, "tg_bot_username", "")
            L = ["👥 <b>Guruhlaringiz</b>", "Tugmani bosing → Telegram guruh chatini tanlang → bot o‘sha guruhga biriktiriladi.", ""]
            btn = []
            order = [g for g in gids if g not in linked] + [g for g in gids if g in linked]
            for g in order:
                gn = _gname(con, g)
                if g in linked:
                    L.append(f"✅ {E(gn)} – ulangan ({E(linked[g]['title'] or '')})")
                elif len(btn) < 12:
                    code = "g" + secrets.token_urlsafe(10).replace("-", "x").replace("_", "y")
                    con.execute("INSERT INTO tg_gcodes(code,group_id,user_id,created_at) VALUES(?,?,?,?)", (code, g, lu["id"], _now()))
                    btn.append((f"➕ {gn[:40]}", f"https://t.me/{bot}?startgroup={code}"))
                    L.append(f"▫️ {E(gn)}")
            con.commit()
            if not gids:
                L.append("Sizga guruh biriktirilmagan.")
            elif len(order) > 40:
                L = L[:43] + [f"… va yana {len(order) - 40} ta guruh (saytdagi «✈ Telegram bot» bo‘limida)"]
            send(con, chat_id, "\n".join(L)[:4000], btn or None)
            return
        if cmd == "/elon":
            lu = con.execute("SELECT * FROM users WHERE id=?", (link["user_id"],)).fetchone()
            if lu["role"] not in ("admin", "rahbariyat"):
                send(con, chat_id, "📣 E’lon yuborish rahbariyat va admin uchun.", markup=MX)
                return
            if not arg.strip():
                _pending_ann[chat_id] = None
                send(con, chat_id, "📣 E’lon matnini yozing (keyingi xabaringiz e’lon bo‘ladi). Bekor qilish: /bekor")
                return
            _ask_ann_target(con, chat_id, arg.strip())
            return
        if cmd == "/reyting":
            send(con, chat_id, _rating(con, chat_id), [("🧠 Viktorina", "cb:q:new")])
            return
        if cmd == "/tahlil":
            if not link or link["role"] not in ("admin", "rahbariyat", "oqituvchi"):
                send(con, chat_id, "📊 So‘rovnoma tahlili rahbariyat, o‘qituvchi va administrator uchun.")
                return
            lu = con.execute("SELECT * FROM users WHERE id=?", (link["user_id"],)).fetchone()
            btn = []
            for s in con.execute("SELECT * FROM surveys WHERE status IN ('open','closed') AND deleted_at IS NULL ORDER BY id DESC LIMIT 30").fetchall():
                try:
                    survey_get(con, s["id"], lu)
                except HTTPException:
                    continue
                btn.append((("🟢 " if s["status"] == "open" else "⚪️ ") + s["title"][:45], f"cb:ts:{s['id']}"))
                if len(btn) >= 8:
                    break
            send(con, chat_id, "📊 Qaysi so‘rovnoma natijasini ko‘rsatay?" if btn else "So‘rovnoma yo‘q.", btn or None)
            return
        if cmd == "/statistika":
            if not link or link["role"] not in ("admin", "rahbariyat"):
                send(con, chat_id, "📊 Statistika faqat rahbariyat va administrator uchun.")
            else:
                send(con, chat_id, _stats(con), ("🌐 Telegram bot bo‘limi", f"{base}/#/telegram"))
            return
        if not link:
            if cmd in ("/sorovlar", "/sorov"):
                _guest_surveys(con, chat_id)
            elif cmd == "/platforma":
                send(con, chat_id, "🌐 RaqamEtika platformasi", ("🌐 Platformani ochish", base))
            elif cmd == "/ulash" or cmd in ("/testlar", "/natijalar", "/jadval", "/murojaatlar"):
                lock = {"/testlar": "📝 Testlaringiz", "/natijalar": "📊 Natijalaringiz", "/jadval": "📅 Dars jadvalingiz",
                        "/murojaatlar": "✉️ Murojaatlaringiz"}.get(cmd)
                send(con, chat_id, (f"🔐 {lock} – shaxsiy ma’lumot, shuning uchun avval hisobingizni bir marta ulang.\n\n" if lock else "")
                     + "🔗 <b>Hisobni ulash – 2 qadam:</b>\n\n1) Pastdagi tugmani bosing va saytga o‘z login/parolingiz bilan kiring\n"
                       "2) Telegram o‘zi ochiladi – «START» ni bosing. Tamom!\n\nShundan keyin testlar, dars jadvali, natijalar va "
                       "murojaatlaringiz shu yerda ko‘rinadi.", [("🔐 Saytga kirib ulash (1 daqiqa)", f"{base}/#/telegram?ulash=1")])
            elif cmd in ("/stop", "/uzish"):
                con.execute("UPDATE tg_subs SET active=0 WHERE chat_id=?", (chat_id,))
                con.commit()
                send(con, chat_id, "🔕 Xabarlar to‘xtatildi. Qayta yoqish uchun /start bosing.")
            elif cmd == "/ai":
                send(con, chat_id, "🤖 Savolingizni yozing – masalan: «Sun’iy intellektdan referat yozishda foydalanish etikmi?»",
                     markup=MX)
            elif cmd == "/holat":
                send(con, chat_id, "Hisobingiz hali ulanmagan. «🔗 Hisobni ulash» tugmasini bosing.", markup=MX)
            else:
                call(_tok(con), "sendChatAction", {"chat_id": chat_id, "action": "typing"}, timeout=5)
                send(con, chat_id, faq_answer(con, {"id": -chat_id, "role": "mehmon"}, text), markup=MX)
            return
        if cmd in ("/sorovlar", "/sorov"):
            usr = con.execute("SELECT * FROM users WHERE id=?", (link["user_id"],)).fetchone()
            pend = _pending_surveys(con, usr, _open_fn)
            for s in pend[:5]:
                t, b = survey_message(con, s, usr["full_name"])
                send(con, chat_id, t, b)
            ids = {s["id"] for s in pend}
            if not pend and not [p for p in public_surveys(con, _open_fn) if p["id"] not in ids]:
                send(con, chat_id, "🎉 Hozircha to‘ldirilmagan so‘rovnoma yo‘q.", markup=MX)
            elif [p for p in public_surveys(con, _open_fn) if p["id"] not in ids]:
                _guest_surveys(con, chat_id)
            return
        if cmd == "/ai":
            send(con, chat_id, "🤖 Savolingizni yozing – raqamli etika, o‘qish yoki platforma haqida.", markup=MX)
            return
        if cmd == "/ulash":
            send(con, chat_id, f"✅ Hisobingiz allaqachon ulangan: {E(link['full_name'] or link['login'])}", markup=MX)
            return
        usr = con.execute("SELECT * FROM users WHERE id=?", (link["user_id"],)).fetchone()
        if cmd in ("/testlar", "/natijalar", "/jadval", "/murojaatlar", "/platforma"):
            try:
                t, b = EXTRA[cmd](con, usr, base)
            except Exception as e:  # noqa: BLE001
                t, b = f"⚠️ Ma’lumotni olib bo‘lmadi ({type(e).__name__}). Platformada ko‘ring.", ("🌐 Platforma", base)
            send(con, chat_id, t, b)
            return
        if cmd == "/holat":
            send(con, chat_id, f"✅ Ulangan: {E(link['full_name'] or link['login'])} ({ROLE_UZ.get(link['role'], link['role'])})")
            return
        if cmd in ("/uzish", "/stop"):
            con.execute("DELETE FROM tg_links WHERE chat_id=?", (chat_id,))
            con.commit()
            send(con, chat_id, "🔌 Hisobingiz uzildi. Qayta ulash uchun platformadagi «Telegram bot» bo‘limidan foydalaning.")
            return
        call(_tok(con), "sendChatAction", {"chat_id": chat_id, "action": "typing"}, timeout=5)
        send(con, chat_id, faq_answer(con, usr, text), markup=MX)

    _open_fn = survey_open

    # ================================================================ Talabalar guruhlari (Telegram guruh chatlari)
    def _gname(con, gid):
        r = con.execute("SELECT name FROM groups_ WHERE id=?", (gid,)).fetchone()
        return r["name"] if r else "?"

    def _can_group(con, u, gid):
        if u["role"] in ("admin", "rahbariyat"):
            return True
        if u["role"] == "oqituvchi":
            try:
                return gid in M._teacher_groups(con, u)
            except Exception:  # noqa: BLE001
                return False
        return False

    def _sched_text(con, gid, day_iso, label):
        rows = [r for r in M._schedule(con, gid) if r["weekday"] == day_iso]
        if not rows:
            return ""
        L = [f"📅 <b>{label}</b> ({E(rows[0]['day'])}):"]
        for r in rows:
            L.append(f"  <b>{E(str(r.get('pair') or ''))}</b>. {E(r.get('time') or '')} – <b>{E(r.get('subject') or '')}</b>"
                     + (f" ({E(r['kind'])})" if r.get("kind") else "") + (f"\n      🚪 {E(r['room'])}" if r.get("room") else "")
                     + (f" · 👤 {E(r['teacher'])}" if r.get("teacher") else ""))
        return "\n".join(L)

    def _group_msg(con, chat, msg):
        text = (msg.get("text") or "").strip()
        if not text.startswith("/"):
            return
        cmd, _, arg = text.partition(" ")
        cmd = cmd.split("@")[0].lower()
        cid = chat["id"]
        g = con.execute("SELECT * FROM tg_groups WHERE chat_id=? AND active=1", (cid,)).fetchone()
        if cmd in ("/start", "/guruh") and arg.strip():
            code = arg.strip()
            r = con.execute("SELECT * FROM tg_gcodes WHERE code=?", (code,)).fetchone()
            if not r or not _recent(r["created_at"], CODE_TTL_MIN * 60):
                send(con, cid, "⚠️ Ulash kodi eskirgan yoki noto‘g‘ri. Platformadagi «Telegram bot» → «Guruh chatlari» bo‘limidan yangisini oling.")
                return
            con.execute("DELETE FROM tg_groups WHERE chat_id=? OR group_id=?", (cid, r["group_id"]))
            con.execute("INSERT INTO tg_groups(chat_id,group_id,title,linked_by,linked_at) VALUES(?,?,?,?,?)",
                        (cid, r["group_id"], chat.get("title"), r["user_id"], _now()))
            con.execute("DELETE FROM tg_gcodes WHERE code=?", (code,))
            con.commit()
            gn = _gname(con, r["group_id"])
            send(con, cid, f"✅ <b>Bu chat «{E(gn)}» guruhiga biriktirildi.</b>\n\nEndi bot har kuni ertalab bugungi dars jadvalini "
                           "va motivatsion fikrni, kechqurun ertangi jadvalni yuboradi, guruhdoshlarning tug‘ilgan kunini tabriklaydi. 🎉\n\n"
                           "Buyruqlar: /jadval – bugun, /ertaga – ertangi darslar.\n"
                           f"Har bir talaba shaxsiy xabarlar uchun botga yozib, hisobini ulashi mumkin: @{E(db.get_setting(con, 'tg_bot_username', ''))}")
            return
        if not g:
            if cmd == "/start":
                send(con, cid, "👋 Salom! Meni guruhga biriktirish uchun o‘qituvchi yoki dekanat platformadagi «✈ Telegram bot» → "
                               "«Guruh chatlari» bo‘limidan havola olib, shu guruhga qo‘shishi kerak.")
            return
        now = _tz_now()
        if cmd in ("/jadval", "/bugun"):
            t = _sched_text(con, g["group_id"], now.isoweekday(), "Bugungi darslar")
            send(con, cid, t or "📅 Bugun dars yo‘q. Dam olishni ham, mustaqil o‘qishni ham unutmang! 📚")
        elif cmd == "/ertaga":
            t = _sched_text(con, g["group_id"], now.isoweekday() % 7 + 1, "Ertangi darslar")
            send(con, cid, t or "📅 Ertaga dars yo‘q.")

    @app.get("/api/telegram/groups", tags=["Telegram"])
    def tg_groups(u=Depends(role("oqituvchi", "rahbariyat", "admin")), con=Depends(tcon)):
        if u["role"] == "oqituvchi":
            ids = sorted(M._teacher_groups(con, u))
            gs = [con.execute("SELECT id,name FROM groups_ WHERE id=?", (i,)).fetchone() for i in ids]
        else:
            gs = con.execute("SELECT id,name FROM groups_ ORDER BY name").fetchall()
        linked = {r["group_id"]: dict(r) for r in con.execute("SELECT * FROM tg_groups WHERE active=1")}
        out = []
        for g in gs:
            if not g:
                continue
            nst = con.execute("SELECT COUNT(*) c FROM students WHERE group_id=?", (g["id"],)).fetchone()["c"]
            nl = con.execute("SELECT COUNT(*) c FROM tg_links l JOIN users u ON u.id=l.user_id JOIN students s ON s.id=u.student_id "
                             "WHERE s.group_id=?", (g["id"],)).fetchone()["c"]
            nb = con.execute("SELECT COUNT(*) c FROM tg_bdays b JOIN students s ON s.id=b.student_id WHERE s.group_id=?", (g["id"],)).fetchone()["c"]
            lk = linked.get(g["id"])
            out.append({"id": g["id"], "name": g["name"], "students": nst, "linked_students": nl, "birthdays": nb,
                        "chat": bool(lk), "chat_title": lk["title"] if lk else None, "linked_at": lk["linked_at"] if lk else None})
        return {"configured": bool(_tok(con)), "bot": db.get_setting(con, "tg_bot_username", ""), "items": out,
                "daily": db.get_setting(con, "tg_daily", "1") == "1", "evening": db.get_setting(con, "tg_evening", "1") == "1",
                "dm": db.get_setting(con, "tg_daily_dm", "1") == "1",
                "gquiz": db.get_setting(con, "tg_group_quiz", "1") == "1", "digest": db.get_setting(con, "tg_digest", "1") == "1"}

    @app.post("/api/telegram/groups/{gid}/link", tags=["Telegram"])
    def tg_group_link(gid: int, u=Depends(role("oqituvchi", "rahbariyat", "admin")), con=Depends(tcon)):
        if not _can_group(con, u, gid):
            raise HTTPException(403, "Bu guruh sizga biriktirilmagan")
        bot = db.get_setting(con, "tg_bot_username", "")
        if not _tok(con) or not bot:
            raise HTTPException(400, "Telegram bot hali sozlanmagan")
        code = "g" + secrets.token_urlsafe(10).replace("-", "x").replace("_", "y")
        con.execute("INSERT INTO tg_gcodes(code,group_id,user_id,created_at) VALUES(?,?,?,?)", (code, gid, u["id"], _now()))
        con.commit()
        return {"url": f"https://t.me/{bot}?startgroup={code}", "code": code, "group": _gname(con, gid), "ttl_min": CODE_TTL_MIN}

    @app.delete("/api/telegram/groups/{gid}/link", tags=["Telegram"])
    def tg_group_unlink(gid: int, u=Depends(role("oqituvchi", "rahbariyat", "admin")), con=Depends(tcon)):
        if not _can_group(con, u, gid):
            raise HTTPException(403, "Bu guruh sizga biriktirilmagan")
        for r in con.execute("SELECT chat_id FROM tg_groups WHERE group_id=?", (gid,)).fetchall():
            send(con, r["chat_id"], "🔌 Bu chat platformadagi guruhdan uzildi.")
        con.execute("DELETE FROM tg_groups WHERE group_id=?", (gid,))
        con.commit()
        return {"ok": True}

    @app.post("/api/telegram/groups/{gid}/send-schedule", tags=["Telegram"])
    def tg_group_send(gid: int, u=Depends(role("oqituvchi", "rahbariyat", "admin")), con=Depends(tcon)):
        """Haftalik jadvalni guruh chatiga va guruhning ulangan talabalariga hozir yuborish."""
        if not _can_group(con, u, gid):
            raise HTTPException(403, "Bu guruh sizga biriktirilmagan")
        parts = [t for t in (_sched_text(con, gid, d, "Jadval") for d in range(1, 8)) if t]
        if not parts:
            raise HTTPException(400, "Bu guruhning dars jadvali platformaga yuklanmagan")
        txt = f"🗓 <b>«{E(_gname(con, gid))}» guruhining haftalik dars jadvali</b>\n\n" + "\n\n".join(p.replace("<b>Jadval</b> ", "") for p in parts)
        n = 0
        for r in con.execute("SELECT chat_id FROM tg_groups WHERE group_id=? AND active=1", (gid,)).fetchall():
            n += 1 if send(con, r["chat_id"], txt[:4000]).get("ok") else 0
        for r in _group_students(con, gid):
            n += 1 if send(con, r["chat_id"], txt[:4000]).get("ok") else 0
            time.sleep(0.04)
        return {"sent": n}

    def _group_students(con, gid):
        return con.execute("SELECT l.chat_id, u.full_name, u.student_id FROM tg_links l JOIN users u ON u.id=l.user_id "
                           "JOIN students s ON s.id=u.student_id WHERE s.group_id=? AND u.active=1", (gid,)).fetchall()

    # ---------- tug‘ilgan kunlar
    def _parse_md(v):
        v = str(v or "").strip()
        m = re.search(r"(\d{4})[-./](\d{1,2})[-./](\d{1,2})", v)
        if m:
            mo, d = int(m[2]), int(m[3])
        else:
            m = re.search(r"(\d{1,2})[-./ ](\d{1,2})(?:[-./ ](\d{2,4}))?", v)
            if not m:
                return None
            d, mo = int(m[1]), int(m[2])
        if not (1 <= mo <= 12 and 1 <= d <= 31):
            return None
        return f"{mo:02d}-{d:02d}"

    @app.post("/api/telegram/birthdays", tags=["Telegram"])
    async def tg_bdays_import(request: Request, file: UploadFile = File(...), u=Depends(role("rahbariyat", "admin")), con=Depends(tcon)):
        """HEMIS talabalar eksportidan (Talaba ID + Tug‘ilgan sana) faqat OY-KUN saqlanadi (yil saqlanmaydi) – tabriklash uchun."""
        from . import importer, roster as RS
        data = await file.read()
        try:
            headers, rows = importer.read_table(file.filename or "talabalar.xlsx", data)
        except Exception as e:  # noqa: BLE001
            raise HTTPException(400, f"Faylni o‘qib bo‘lmadi: {e}")
        m = RS.mapping(headers)
        if "id" not in m or "birth" not in m:
            raise HTTPException(400, "Faylda «Talaba ID» va «Tug‘ilgan sana» ustunlari bo‘lishi kerak (HEMIS → Talabalar → Excel)")
        ok = miss = bad = 0
        for r in rows:
            sid_raw = str(r[m["id"]]).strip() if m["id"] < len(r) and r[m["id"]] is not None else ""
            md = _parse_md(r[m["birth"]] if m["birth"] < len(r) else "")
            if not sid_raw or not md:
                bad += 1
                continue
            st = con.execute("SELECT id FROM students WHERE pseudonym=?", (importer.pseudonym(con, sid_raw),)).fetchone()
            if not st:
                miss += 1
                continue
            con.execute("INSERT INTO tg_bdays(student_id,md,src,at) VALUES(?,?,'fayl',?) ON CONFLICT(student_id) DO UPDATE "
                        "SET md=excluded.md, src='fayl', at=excluded.at", (st["id"], md, _now()))
            ok += 1
        con.commit()
        SEC.audit(con, u, "tugilgan_kunlar_yuklandi", {"saqlandi": ok}, _ip(request))
        return {"saved": ok, "not_found": miss, "skipped": bad}

    @app.put("/api/telegram/groups-settings", tags=["Telegram"])
    def tg_groups_settings(b: DailyIn, u=Depends(role("rahbariyat", "admin")), con=Depends(tcon)):
        for k, v in (("tg_daily", b.daily), ("tg_evening", b.evening), ("tg_daily_dm", b.dm),
                     ("tg_group_quiz", b.gquiz), ("tg_digest", b.digest)):
            if v is not None:
                db.set_setting(con, k, "1" if v else "0")
        con.commit()
        return {"ok": True}

    @app.get("/api/v1/telegram/cron", include_in_schema=False)
    def tg_cron(k: str = ""):
        """Tashqi rejalashtiruvchi (PythonAnywhere Tasks yoki cron-job.org) uchun: kunlik xabarlarni tekshiradi."""
        c = db.connect()
        try:
            _ensure(c)
            key = db.get_setting(c, "tg_secret", "")
            if not key or not secrets.compare_digest(key[:16], k):
                raise HTTPException(403, "Ruxsat yo‘q")
        finally:
            c.close()
        _last_daily["t"] = 0
        return {"ok": True, "sent": _maybe_daily(force=True)}

    _last_daily = {"t": 0.0}

    PAIR_START = {1: 8 * 60 + 30, 2: 10 * 60, 3: 11 * 60 + 30, 4: 13 * 60 + 30, 5: 15 * 60, 6: 16 * 60 + 30, 7: 18 * 60}

    def _first_lesson(c, gid, wd):
        """Bugungi birinchi dars boshlanish vaqti (daqiqalarda); jadvalda vaqt bo‘lmasa – para raqami bo‘yicha."""
        best = None
        for r in M._schedule(c, gid):
            if r["weekday"] != wd:
                continue
            m = re.search(r"(\d{1,2})[:.](\d{2})", str(r.get("time") or ""))
            v = int(m[1]) * 60 + int(m[2]) if m else PAIR_START.get(int(r["pair"])) if str(r.get("pair") or "").isdigit() else None
            if v is not None and (best is None or v < best):
                best = v
        return best

    def _gdir(c, gid):
        r = c.execute("SELECT direction, name FROM groups_ WHERE id=?", (gid,)).fetchone()
        return (r["direction"] or "").strip() if r else ""

    def _motiv_today(c, dname, date, day):
        r = c.execute("SELECT text FROM tg_motiv WHERE day=? AND direction=?", (day, dname)).fetchone()
        if r:
            return r["text"]
        key = _prof(dname)[0]
        txt, src = "", "zaxira"
        if db.get_setting(c, "tg_ai", "1") == "1" and db.get_setting(c, "gemini_key", ""):
            recent = [x["text"] for x in c.execute("SELECT text FROM tg_motiv WHERE direction=? ORDER BY day DESC LIMIT 8", (dname,))]
            try:
                txt = _gem(c, motiv_ai_prompt(dname, date, recent), timeout=25).strip()
                if txt and HASHTAG not in txt:
                    txt += "\n\n" + HASHTAG
                if txt and len(txt) > 40 and not c.execute("SELECT 1 FROM tg_motiv WHERE direction=? AND text=?", (dname, txt)).fetchone():
                    src = "ai"
                    db.set_setting(c, "tg_ai_last_ok", db.now())
                else:
                    txt = ""
            except Exception as e:  # noqa: BLE001
                db.set_setting(c, "tg_ai_last_error", f"{db.now()} motiv {type(e).__name__}: {str(e)[:120]}")
                txt = ""
        if not txt:
            txt = motiv_fallback(dname, date)
        c.execute("INSERT OR REPLACE INTO tg_motiv(day,prof,direction,text,src,at) VALUES(?,?,?,?,?,?)", (day, key, dname, txt[:3000], src, _now()))
        c.commit()
        return txt

    @app.get("/api/telegram/motivation", tags=["Telegram"])
    def tg_motiv_list(u=Depends(role("rahbariyat", "admin")), con=Depends(tcon)):
        rows = [dict(r) for r in con.execute("SELECT * FROM tg_motiv ORDER BY day DESC, direction LIMIT 60")]
        return {"items": rows, "total": con.execute("SELECT COUNT(*) c FROM tg_motiv").fetchone()["c"]}

    @app.post("/api/telegram/motivation/preview", tags=["Telegram"])
    def tg_motiv_preview(u=Depends(role("rahbariyat", "admin")), con=Depends(tcon)):
        """Bugungi xatlarni hamma biriktirilgan guruh yo‘nalishlari uchun hozir tayyorlab ko‘rsatish (yubormaydi)."""
        now = _tz_now()
        day = now.strftime("%Y-%m-%d")
        dirs = sorted({_gdir(con, g["group_id"]) for g in con.execute("SELECT group_id FROM tg_groups WHERE active=1")})
        return {"items": [{"direction": d or "(yo‘nalish ko‘rsatilmagan)", "text": _motiv_today(con, d, now.date(), day)} for d in dirs[:6]]}

    def _maybe_daily(force=False):
        """Har 10 daqiqada tekshiriladi: 07:00 dan keyin – bugungi jadval + motivatsiya + tug‘ilgan kunlar;
        19:00 dan keyin – ertangi jadval; tug‘ilgan kun tabrigi – 09:00 dan. Har guruh/talabaga kuniga bir marta."""
        if not force and time.time() - _last_daily["t"] < 600:
            return 0
        _last_daily["t"] = time.time()
        import random
        sent = 0
        c = db.connect()
        try:
            _ensure(c)
            if not _tok(c):
                return 0
            now = _tz_now()
            day = now.strftime("%Y-%m-%d")
            md = now.strftime("%m-%d")
            dm_on = db.get_setting(c, "tg_daily_dm", "1") == "1"

            def once(kind, ref):
                try:
                    c.execute("INSERT INTO tg_daily(kind,ref,day) VALUES(?,?,?)", (kind, ref, day))
                    c.commit()
                    return True
                except Exception:  # noqa: BLE001
                    return False

            groups = c.execute("SELECT * FROM tg_groups WHERE active=1").fetchall()
            if now.hour >= 9:
                # tug‘ilgan kunlar (guruh chati + shaxsiy) – har kuni 09:00 dan
                for b in c.execute("""SELECT b.student_id, s.group_id, COALESCE(r.full_name, u.full_name) fn, u.id uid
                                      FROM tg_bdays b JOIN students s ON s.id=b.student_id
                                      LEFT JOIN roster r ON r.student_id=b.student_id LEFT JOIN users u ON u.student_id=b.student_id
                                      WHERE b.md=?""", (md,)).fetchall():
                    if not once("bday", b["student_id"]):
                        continue
                    fn = E(b["fn"] or "Guruhdoshimiz")
                    wish = random.choice(["sog‘lik, baxt va ilm cho‘qqilarini", "mustahkam sog‘lik, quvonch va katta yutuqlarni",
                                          "orzularingiz ushalishini, o‘qishda va hayotda omad", "bilim, sabr va ezgu maqsadlarga erishishni"])
                    for g in groups:
                        if g["group_id"] == b["group_id"]:
                            send(c, g["chat_id"], f"🎉🎂 <b>Bugun guruhdoshimiz\n{fn}ning tug‘ilgan kuni!</b>\n\n"
                                                  f"Sizga {wish} tilaymiz! 🎈🌷\n\nGuruhdoshlar, tabriklashni unutmang! 🥳")
                            sent += 1
                    lk = c.execute("SELECT chat_id FROM tg_links WHERE user_id=?", (b["uid"],)).fetchone() if b["uid"] else None
                    if lk:
                        send(c, lk["chat_id"], f"🎉🎂 <b>Hurmatli {fn}!</b>\n\nTug‘ilgan kuningiz muborak bo‘lsin! Sizga {wish} tilaymiz. "
                                               "Yangi yoshingiz yangi marralar bilan to‘lsin! 🎈\n\n— RaqamEtika jamoasi")
                        sent += 1
            # kunlik AI motivatsion xatlarni oldindan tayyorlash (har ishga tushishda ko‘pi bilan 2 ta yo‘nalish)
            dirs = sorted({_gdir(c, g["group_id"]) for g in groups})
            made = 0
            for dname in dirs:
                if made >= 2:
                    break
                if not c.execute("SELECT 1 FROM tg_motiv WHERE day=? AND direction=?", (day, dname)).fetchone():
                    _motiv_today(c, dname, now.date(), day)
                    made += 1
            # dars boshlanishidan 1 soat oldin: motivatsion xat + bugungi jadval
            if db.get_setting(c, "tg_daily", "1") == "1":
                for g in groups:
                    first = _first_lesson(c, g["group_id"], now.isoweekday())
                    if first is None:
                        continue
                    mins = now.hour * 60 + now.minute
                    if not (first - 60 <= mins < first) or not once("prelesson", g["chat_id"]):
                        continue
                    mt = _motiv_today(c, _gdir(c, g["group_id"]), now.date(), day)
                    t = _sched_text(c, g["group_id"], now.isoweekday(), "Bugungi darslar")
                    body = E(mt).replace(E(HASHTAG), "").strip()
                    send(c, g["chat_id"], f"{body}\n\n{t}\n\n{HASHTAG}")
                    sent += 1
                    if dm_on:
                        for st in _group_students(c, g["group_id"]):
                            if once("prelesson_dm", st["chat_id"]):
                                send(c, st["chat_id"], f"{body}\n\n{t}\n\n{HASHTAG}")
                                sent += 1
                                time.sleep(0.04)
            # chorshanba 14:00 – guruh chatlarida Telegram viktorina-so‘rovi (quiz poll)
            if now.isoweekday() == 3 and now.hour >= 14 and db.get_setting(c, "tg_group_quiz", "1") == "1":
                for g in groups:
                    if once("gquiz", g["chat_id"]):
                        sent += 1 if _group_poll(c, g["chat_id"]) else 0
            # yakshanba 18:00 – ulangan talabalarga haftalik shaxsiy dayjest
            if now.isoweekday() == 7 and now.hour >= 18 and db.get_setting(c, "tg_digest", "1") == "1":
                for r in c.execute("SELECT l.chat_id, l.user_id FROM tg_links l JOIN users u ON u.id=l.user_id "
                                   "WHERE u.role='talaba' AND u.active=1").fetchall():
                    if once("digest", r["chat_id"]):
                        usr = c.execute("SELECT * FROM users WHERE id=?", (r["user_id"],)).fetchone()
                        try:
                            send(c, r["chat_id"], _digest(c, usr), ("🌐 Platformani ochish", _base(c)))
                            sent += 1
                        except Exception:  # noqa: BLE001
                            pass
                        time.sleep(0.04)
            if now.hour >= 19 and db.get_setting(c, "tg_evening", "1") == "1":
                for g in groups:
                    t = _sched_text(c, g["group_id"], now.isoweekday() % 7 + 1, "Ertangi darslar")
                    if not t or not once("evening", g["chat_id"]):
                        continue
                    send(c, g["chat_id"], f"🌙 <b>Ertangi kunga tayyorgarlik</b>\n\n{t}\n\n😴 Erta yoting – ertaga darsga tetik va o‘z vaqtida keling!")
                    sent += 1
        except Exception:  # noqa: BLE001
            pass
        finally:
            c.close()
        return sent

    # ================================================================ So‘rovnomani Telegram ichida to‘ldirish
    COURSES = ["1-kurs", "2-kurs", "3-kurs", "4-kurs", "5-kurs", "Magistratura"]

    def _qs(con, sid):
        return [q for q in M._sq(con, sid) if q["type"] != "file"]

    def _bar(i, n):
        k = round(10 * i / max(n, 1))
        return "▰" * k + "▱" * (10 - k) + f" {i}/{n}"

    def _edit_or_send(con, chat_id, msg_id, text, rows):
        mk = {"inline_keyboard": rows}
        if msg_id:
            r = call(_tok(con), "editMessageText", {"chat_id": chat_id, "message_id": msg_id, "text": text,
                                                     "parse_mode": "HTML", "reply_markup": mk, "disable_web_page_preview": True})
            if r.get("ok") or "not modified" in str(r.get("description", "")):
                return msg_id
        r = call(_tok(con), "sendMessage", {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "reply_markup": mk,
                                             "disable_web_page_preview": True})
        return ((r.get("result") or {}).get("message_id")) or msg_id

    def _fill_start(con, chat_id, sid):
        s = con.execute("SELECT * FROM surveys WHERE id=? AND deleted_at IS NULL", (sid,)).fetchone()
        if not s or not fillable(con, s) or not survey_open(s):
            send(con, chat_id, "⚠️ Bu so‘rovnoma hozir ochiq emas.")
            return
        if con.execute("SELECT 1 FROM tg_fill_done WHERE chat_id=? AND survey_id=?", (chat_id, sid)).fetchone():
            send(con, chat_id, "✅ Siz bu so‘rovnomada qatnashgansiz. Rahmat! 🙏")
            return
        con.execute("DELETE FROM tg_fill WHERE chat_id=?", (chat_id,))
        con.execute("INSERT INTO tg_fill(chat_id,survey_id,started_at) VALUES(?,?,?)", (chat_id, sid, _now()))
        con.commit()
        n = len(_qs(con, sid))
        intro = (f"📋 <b>{E(s['title'])}</b>\n\n" + (E(s["goal"] or s["description"] or "")[:500] + "\n\n" if (s["goal"] or s["description"]) else "")
                 + f"🔒 Anonim · {n} savol · javob tugmalar bilan.\nTo‘xtatish: /bekor")
        send(con, chat_id, intro)
        _fill_show(con, chat_id)

    def _st(con, chat_id):
        return con.execute("SELECT * FROM tg_fill WHERE chat_id=?", (chat_id,)).fetchone()

    def _save_st(con, chat_id, **kw):
        con.execute(f"UPDATE tg_fill SET {', '.join(k + '=?' for k in kw)} WHERE chat_id=?", [*kw.values(), chat_id])
        con.commit()

    def _fill_show(con, chat_id):
        st = _st(con, chat_id)
        if not st:
            return
        s = con.execute("SELECT * FROM surveys WHERE id=?", (st["survey_id"],)).fetchone()
        demo = json.loads(st["demo"])
        if s["ask_demo"] and "course" not in demo:
            rows = [[{"text": c, "callback_data": f"dc:{i}"} for i, c in enumerate(COURSES[j:j + 3], j)] for j in (0, 3)]
            _save_st(con, chat_id, msg_id=_edit_or_send(con, chat_id, st["msg_id"], "👤 <b>Kursingiz?</b>", rows))
            return
        if s["ask_demo"] and "gender" not in demo:
            rows = [[{"text": "👨 Erkak", "callback_data": "dg:erkak"}, {"text": "👩 Ayol", "callback_data": "dg:ayol"}]]
            _save_st(con, chat_id, msg_id=_edit_or_send(con, chat_id, st["msg_id"], "👤 <b>Jinsingiz?</b>", rows))
            return
        if s["ask_demo"] and "age" not in demo:
            rows = [[{"text": str(a), "callback_data": f"da:{a}"} for a in range(17 + 5 * j, 22 + 5 * j)] for j in range(2)] + \
                   [[{"text": "27–30", "callback_data": "da:28"}, {"text": "31–40", "callback_data": "da:35"}, {"text": "40+", "callback_data": "da:45"}]]
            _save_st(con, chat_id, msg_id=_edit_or_send(con, chat_id, st["msg_id"], "👤 <b>Yoshingiz?</b>", rows))
            return
        qs = _qs(con, s["id"])
        if st["pos"] >= len(qs):
            return _fill_finish(con, chat_id, s, qs)
        q = qs[st["pos"]]
        ans = json.loads(st["answers"])
        head = f"{_bar(st['pos'], len(qs))}\n" + (f"<i>{E(q['section'])}</i>\n" if q.get("section") else "") + f"\n<b>{E(q['text'])}</b>"
        rows = []
        o = q["options"] or []
        t = q["type"]
        if t == "matrix":
            rws = (q.get("extra") or {}).get("rows") or []
            head += f"\n\n▸ {E(rws[st['row_']] if st['row_'] < len(rws) else '')}"
            rows = [[{"text": f"{x}", "callback_data": f"m:{q['id']}:{st['row_']}:{i}"}] for i, x in enumerate(o)]
        elif t == "multi":
            cur = set(ans.get(str(q["id"])) or [])
            rows = [[{"text": ("✅ " if i in cur else "▫️ ") + x[:60], "callback_data": f"t:{q['id']}:{i}"}] for i, x in enumerate(o)]
            rows.append([{"text": "➡️ Tayyor", "callback_data": f"n:{q['id']}"}])
            head += "\n<i>(bir nechtasini tanlang)</i>"
        elif t in ("text", "number"):
            head += "\n\n✏️ <i>Javobingizni xabar qilib yozing.</i>"
        else:
            if t in ("scale", "rating") and len(o) == 5 and max(len(x) for x in o) > 12:
                head += "\n\n" + "\n".join(f"{i + 1} – {E(x)}" for i, x in enumerate(o))
                rows = [[{"text": str(i + 1), "callback_data": f"a:{q['id']}:{i}"} for i in range(5)]]
            else:
                rows = [[{"text": x[:60], "callback_data": f"a:{q['id']}:{i}"}] for i, x in enumerate(o)]
        if not q["required"] and t != "multi":
            rows.append([{"text": "⏭ O‘tkazib yuborish", "callback_data": f"n:{q['id']}"}])
        if st["pos"] > 0:
            rows.append([{"text": "⬅️ Orqaga", "callback_data": "b"}])
        _save_st(con, chat_id, msg_id=_edit_or_send(con, chat_id, st["msg_id"], head, rows))

    def _fill_text(con, chat_id, text):
        st = _st(con, chat_id)
        if not st:
            return False
        qs = _qs(con, st["survey_id"])
        if st["pos"] >= len(qs) or qs[st["pos"]]["type"] not in ("text", "number"):
            return False  # tugmali savol: erkin matn – oddiy savol sifatida javob beriladi, so‘rovnoma holati saqlanadi
        q = qs[st["pos"]]
        ans = json.loads(st["answers"])
        if q["type"] == "number":
            try:
                v = float(text.replace(",", "."))
            except ValueError:
                send(con, chat_id, "🔢 Son kiriting.")
                return True
            ans[str(q["id"])] = int(v) if v.is_integer() else v
        else:
            ans[str(q["id"])] = text[:2000]
        _save_st(con, chat_id, answers=json.dumps(ans, ensure_ascii=False), pos=st["pos"] + 1, row_=0, msg_id=None)
        _fill_show(con, chat_id)
        return True

    def _fill_cb(con, chat_id, msg_id, data):
        st = _st(con, chat_id)
        if not st:
            send(con, chat_id, "⌛ Bu so‘rovnoma sessiyasi tugagan. /sorovlar orqali qayta boshlang.")
            return
        demo = json.loads(st["demo"])
        ans = json.loads(st["answers"])
        qs = _qs(con, st["survey_id"])
        k, *a = data.split(":")
        q = qs[st["pos"]] if st["pos"] < len(qs) else None
        if k == "dc":
            demo["course"] = COURSES[int(a[0])]
        elif k == "dg":
            demo["gender"] = a[0]
        elif k == "da":
            demo["age"] = int(a[0])
        elif k == "b":
            _save_st(con, chat_id, pos=max(0, st["pos"] - 1), row_=0, msg_id=msg_id)
            return _fill_show(con, chat_id)
        elif q is None or int(a[0]) != q["id"]:
            return _fill_show(con, chat_id)  # eski xabardagi tugma
        elif k == "a":
            ans[str(q["id"])] = int(a[1])
            _save_st(con, chat_id, answers=json.dumps(ans, ensure_ascii=False), pos=st["pos"] + 1, row_=0, msg_id=msg_id)
            return _fill_show(con, chat_id)
        elif k == "t":
            cur = set(ans.get(str(q["id"])) or [])
            cur ^= {int(a[1])}
            ans[str(q["id"])] = sorted(cur)
            _save_st(con, chat_id, answers=json.dumps(ans, ensure_ascii=False), msg_id=msg_id)
            return _fill_show(con, chat_id)
        elif k == "n":
            if q["required"] and q["type"] == "multi" and not ans.get(str(q["id"])):
                send(con, chat_id, "☝️ Kamida bitta variantni tanlang.")
                return
            _save_st(con, chat_id, pos=st["pos"] + 1, row_=0, msg_id=msg_id)
            return _fill_show(con, chat_id)
        elif k == "m":
            rws = (q.get("extra") or {}).get("rows") or []
            v = ans.get(str(q["id"])) or [None] * len(rws)
            r = int(a[1])
            if r < len(v):
                v[r] = int(a[2])
            ans[str(q["id"])] = v
            nxt = r + 1
            if nxt >= len(rws):
                _save_st(con, chat_id, answers=json.dumps(ans, ensure_ascii=False), pos=st["pos"] + 1, row_=0, msg_id=msg_id)
            else:
                _save_st(con, chat_id, answers=json.dumps(ans, ensure_ascii=False), row_=nxt, msg_id=msg_id)
            return _fill_show(con, chat_id)
        _save_st(con, chat_id, demo=json.dumps(demo, ensure_ascii=False), msg_id=msg_id)
        _fill_show(con, chat_id)

    def _fill_finish(con, chat_id, s, qs):
        st = _st(con, chat_id)
        demo = json.loads(st["demo"])
        try:
            ans = SV.validate_answers(qs, json.loads(st["answers"]))
        except ValueError as e:
            # majburiy savol o‘tkazib yuborilgan – o‘sha savolga qaytaramiz
            miss = next((i for i, q in enumerate(qs) if q["required"] and str(q["id"]) not in SV.validate_answers(qs, json.loads(st["answers"]), final=False)), 0)
            _save_st(con, chat_id, pos=miss, row_=0)
            send(con, chat_id, "☝️ " + E(str(e)))
            return _fill_show(con, chat_id)
        course, direction = None, None
        if demo.get("course") == "Magistratura":
            direction = "Magistratura"
        elif demo.get("course"):
            course = int(demo["course"][0])
        con.execute("""INSERT INTO survey_responses(survey_id,user_id,name,role,group_name,faculty,direction,course,kafedra,gender,age,answers,at,source)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (s["id"], None, None, "talaba", None, None, direction, course, None, demo.get("gender"), demo.get("age"),
                     SV.dumps(ans), db.now()[:10] + "T00:00:00+00:00", "telegram"))
        con.execute("INSERT OR IGNORE INTO tg_fill_done(chat_id,survey_id,at) VALUES(?,?,?)", (chat_id, s["id"], _now()))
        lk = con.execute("SELECT user_id FROM tg_links WHERE chat_id=?", (chat_id,)).fetchone()
        if lk:
            try:
                con.execute("INSERT OR IGNORE INTO survey_done(survey_id,user_id,at) VALUES(?,?,?)", (s["id"], lk["user_id"], db.now()))
            except Exception:  # noqa: BLE001
                pass
        con.execute("DELETE FROM tg_fill WHERE chat_id=?", (chat_id,))
        con.commit()
        n = con.execute("SELECT COUNT(*) c FROM survey_responses WHERE survey_id=?", (s["id"],)).fetchone()["c"]
        _edit_or_send(con, chat_id, st["msg_id"], f"{_bar(len(qs), len(qs))}\n\n🎉 <b>Rahmat! Javoblaringiz qabul qilindi.</b>\n\n"
                      f"«{E(s['title'])}»\nSiz {n}-ishtirokchisiz. Javoblar anonim va faqat umumlashtirilgan holda "
                      "ilmiy maqsadda ishlatiladi.", [[{"text": "🧠 Raqamli etika viktorinasi", "callback_data": "q:new"}],
                                                       [{"text": "📋 Boshqa so‘rovnomalar", "callback_data": "sl"}]])

    # ================================================================ Viktorina va kun maslahati
    def _em():
        try:
            from . import etika_model as EM
            return EM
        except Exception:  # noqa: BLE001
            return None

    def _quiz_next(con, chat_id, msg_id):
        EM = _em()
        if not EM:
            send(con, chat_id, "Viktorina hozircha mavjud emas.")
            return
        import random
        p = random.choice(list(EM.SITUATIONS))
        i = random.randrange(len(EM.SITUATIONS[p]))
        it = EM.SITUATIONS[p][i]
        con.execute("INSERT INTO tg_quiz(chat_id,cur,at) VALUES(?,?,?) ON CONFLICT(chat_id) DO UPDATE SET cur=excluded.cur, at=excluded.at",
                    (chat_id, f"{p}:{i}", _now()))
        con.commit()
        pr = EM.PRINCIPLES.get(p, {})
        txt = f"🧠 <b>Raqamli etika viktorinasi</b>\n<i>{E(pr.get('code', ''))} · {E(pr.get('name', ''))}</i>\n\n{E(it['q'])}"
        rows = [[{"text": f"{'ABCDE'[j]}) {o[:58]}", "callback_data": f"q:{p}:{i}:{j}"}] for j, o in enumerate(it["o"])]
        txt += "\n\n" + "\n".join(f"<b>{'ABCDE'[j]})</b> {E(o)}" for j, o in enumerate(it["o"]))
        _edit_or_send(con, chat_id, msg_id, txt, rows)

    def _quiz_answer(con, chat_id, msg_id, p, i, j):
        EM = _em()
        r = con.execute("SELECT * FROM tg_quiz WHERE chat_id=?", (chat_id,)).fetchone()
        if not EM or not r or r["cur"] != f"{p}:{i}":
            return _quiz_next(con, chat_id, None)
        it = EM.SITUATIONS[p][i]
        ok = j == it["a"]
        streak = (r["streak"] + 1) if ok else 0
        con.execute("UPDATE tg_quiz SET n=n+1, ok=ok+?, streak=?, best=MAX(best,?), cur=NULL WHERE chat_id=?",
                    (int(ok), streak, streak, chat_id))
        con.commit()
        r = con.execute("SELECT * FROM tg_quiz WHERE chat_id=?", (chat_id,)).fetchone()
        pr = EM.PRINCIPLES.get(p, {})
        fire = " 🔥" * min(streak, 5) if streak >= 2 else ""
        txt = (f"🧠 <i>{E(pr.get('code', ''))} · {E(pr.get('name', ''))}</i>\n\n{E(it['q'])}\n\n"
               + (f"✅ <b>To‘g‘ri!</b>{fire}" if ok else f"❌ <b>Noto‘g‘ri.</b> To‘g‘ri javob: <b>{'ABCDE'[it['a']]})</b> {E(it['o'][it['a']])}")
               + f"\n\n💡 {E(it.get('x', ''))}\n\n📈 Natija: {r['ok']}/{r['n']} ({round(100 * r['ok'] / max(r['n'], 1))}%) · "
               f"seriya: {r['streak']} · rekord: {r['best']}")
        _edit_or_send(con, chat_id, msg_id, txt, [[{"text": "➡️ Keyingi savol", "callback_data": "q:new"},
                                                   {"text": "🏆 Reyting", "callback_data": "rt"}]])

    def _tip():
        EM = _em()
        import random
        if not EM:
            return "💡 Parolingizni hech kimga bermang va har bir xizmat uchun alohida parol ishlating."
        p = random.choice(list(EM.PRINCIPLES))
        pr = EM.PRINCIPLES[p]
        it = random.choice(EM.SITUATIONS.get(p) or [{"x": pr.get("def", "")}])
        return (f"💡 <b>Kun maslahati</b> · <i>{E(pr['code'])} {E(pr['name'])}</i>\n\n{E(it.get('x') or pr.get('def', ''))}\n\n"
                f"📌 {E(pr.get('def', ''))}\n\n🧠 O‘zingizni sinang: /viktorina")

    def _stats(con):
        subs = con.execute("SELECT COUNT(*) c FROM tg_subs WHERE active=1").fetchone()["c"]
        new7 = con.execute("SELECT COUNT(*) c FROM tg_subs WHERE first_at>=?",
                           ((datetime.now(timezone.utc) - timedelta(days=7)).isoformat(),)).fetchone()["c"]
        linked = con.execute("SELECT COUNT(*) c FROM tg_links").fetchone()["c"]
        L = [f"📊 <b>Bot statistikasi</b>\n", f"👥 Obunachilar: <b>{subs}</b> (7 kunda +{new7})", f"🔗 Hisobi ulanganlar: <b>{linked}</b>", ""]
        for s in con.execute("SELECT * FROM surveys WHERE status='open' AND deleted_at IS NULL ORDER BY id DESC LIMIT 8").fetchall():
            tot = con.execute("SELECT COUNT(*) c FROM survey_responses WHERE survey_id=?", (s["id"],)).fetchone()["c"]
            tg = con.execute("SELECT COUNT(*) c FROM survey_responses WHERE survey_id=? AND source='telegram'", (s["id"],)).fetchone()["c"]
            L.append(f"📋 {E(s['title'][:60])}: <b>{tot}</b> javob (Telegramdan {tg})")
        q = con.execute("SELECT COUNT(*) c, COALESCE(SUM(n),0) n, COALESCE(SUM(ok),0) ok FROM tg_quiz").fetchone()
        if q["n"]:
            L.append(f"\n🧠 Viktorina: {q['c']} ishtirokchi, {q['n']} javob, to‘g‘ri {round(100 * q['ok'] / q['n'])}%")
        return "\n".join(L)

    def _callback(con, chat_id, msg_id, frm, data):
        if data.startswith("f:"):
            return _fill_start(con, chat_id, int(data[2:]))
        if data == "sl":
            return _guest_surveys(con, chat_id)
        if data == "q:new":
            return _quiz_next(con, chat_id, None)
        if data.startswith("q:"):
            _, p, i, j = data.split(":")
            return _quiz_answer(con, chat_id, msg_id, int(p), int(i), int(j))
        if data.split(":")[0] in ("dc", "dg", "da", "a", "t", "n", "m", "b"):
            return _fill_cb(con, chat_id, msg_id, data)
        if data.startswith("ts:"):
            lk = con.execute("SELECT u.* FROM tg_links l JOIN users u ON u.id=l.user_id WHERE l.chat_id=?", (chat_id,)).fetchone()
            if not lk or lk["role"] not in ("admin", "rahbariyat", "oqituvchi"):
                return send(con, chat_id, "Ruxsat yo‘q.")
            try:
                s = survey_get(con, int(data[3:]), lk)
            except HTTPException:
                return send(con, chat_id, "So‘rovnoma topilmadi.")
            call(_tok(con), "sendChatAction", {"chat_id": chat_id, "action": "typing"}, timeout=5)
            return send(con, chat_id, _survey_brief(con, s), ("📊 To‘liq hisobot", f"{_base(con)}/#/sorovnoma?s={s['id']}"))
        if data == "fx":
            return send(con, chat_id, FEATURES)
        if data.startswith("el:"):
            txt = _pending_ann.pop(chat_id, None)
            lk = con.execute("SELECT u.* FROM tg_links l JOIN users u ON u.id=l.user_id WHERE l.chat_id=?", (chat_id,)).fetchone()
            if data == "el:x" or not txt or not lk or lk["role"] not in ("admin", "rahbariyat"):
                return _edit_or_send(con, chat_id, msg_id, "✖️ E’lon bekor qilindi.", [])
            tgt = data[3:]
            if tgt == "guruhlar":
                chats = [r["chat_id"] for r in con.execute("SELECT chat_id FROM tg_groups WHERE active=1")]
            elif tgt == "talaba":
                chats = [r["chat_id"] for r in con.execute("SELECT l.chat_id FROM tg_links l JOIN users u ON u.id=l.user_id WHERE u.role='talaba'")]
            else:
                chats = [r["chat_id"] for r in con.execute("SELECT chat_id FROM tg_subs WHERE active=1")]
            body = f"📣 <b>E’lon</b>\n\n{E(txt)}\n\n— {E(lk['full_name'] or 'RaqamEtika')}"
            ok = 0
            for cid in chats:
                ok += 1 if send(con, cid, body).get("ok") else 0
                time.sleep(0.04)
            con.execute("INSERT INTO tg_sends(kind,by_user,at,audience,sent,failed) VALUES('elon',?,?,?,?,?)", (lk["id"], _now(), len(chats), ok, len(chats) - ok))
            con.commit()
            return _edit_or_send(con, chat_id, msg_id, f"✅ E’lon yuborildi: {ok} / {len(chats)}", [])
        if data == "rt":
            return send(con, chat_id, _rating(con, chat_id))

    # ================================================================ Zamonaviy qo‘shimchalar
    def _group_poll(c, chat_id):
        EM = _em()
        if not EM:
            return False
        import random
        for _ in range(10):
            p = random.choice(list(EM.SITUATIONS))
            it = random.choice(EM.SITUATIONS[p])
            if len(it["q"]) <= 290 and all(len(o) <= 100 for o in it["o"]) and 2 <= len(it["o"]) <= 10:
                break
        else:
            return False
        pr = EM.PRINCIPLES.get(p, {})
        r = call(_tok(c), "sendPoll",
                 {"chat_id": chat_id, "question": "🧠 " + it["q"], "options": [{"text": o} for o in it["o"]],
                  "type": "quiz", "correct_option_id": it["a"], "is_anonymous": True, "explanation": (it.get("x") or "")[:190]})
        if r.get("ok"):
            send(c, chat_id, f"📌 Haftalik raqamli etika viktorinasi · <i>{E(pr.get('name', ''))}</i>\nJavob bering va tushuntirishni o‘qing! "
                             f"Shaxsiy viktorina va reyting: @{E(db.get_setting(c, 'tg_bot_username', ''))} → 🧠 Viktorina")
        return bool(r.get("ok"))

    def _rating(con, chat_id=None):
        rows = con.execute("""SELECT q.chat_id, q.n, q.ok, q.best, COALESCE(u.full_name, s.tg_name, 'Ishtirokchi') nm, st.group_id
                              FROM tg_quiz q LEFT JOIN tg_links l ON l.chat_id=q.chat_id LEFT JOIN users u ON u.id=l.user_id
                              LEFT JOIN students st ON st.id=u.student_id LEFT JOIN tg_subs s ON s.chat_id=q.chat_id
                              WHERE q.n>=3""").fetchall()
        if not rows:
            return "🏆 Reyting hali shakllanmadi: kamida 3 ta savolga javob bergan ishtirokchilar kiradi. /viktorina"
        score = lambda r: (r["ok"] * 10 + r["best"] * 3)
        top = sorted(rows, key=score, reverse=True)[:10]
        med = ["🥇", "🥈", "🥉"] + [f"{i}." for i in range(4, 11)]
        L = ["🏆 <b>Raqamli etika viktorinasi reytingi</b>", ""]
        for i, r in enumerate(top):
            parts = (r["nm"] or "").split()
            short = " ".join(parts[:2]) if parts else "Ishtirokchi"
            me = " 👈 siz" if chat_id and r["chat_id"] == chat_id else ""
            L.append(f"{med[i]} {E(short)} – {r['ok']}/{r['n']} ({round(100 * r['ok'] / r['n'])}%), rekord seriya {r['best']}{me}")
        grp: dict = {}
        for r in rows:
            if r["group_id"]:
                a = grp.setdefault(r["group_id"], [0, 0, 0])
                a[0] += r["ok"]; a[1] += r["n"]; a[2] += 1
        if grp:
            L += ["", "👥 <b>Guruhlar</b> (to‘g‘ri javoblar ulushi):"]
            for i, (gid, a) in enumerate(sorted(grp.items(), key=lambda x: x[1][0] / max(x[1][1], 1), reverse=True)[:5]):
                L.append(f"{med[i]} {E(_gname(con, gid))} – {round(100 * a[0] / max(a[1], 1))}% ({a[2]} ishtirokchi)")
        if chat_id:
            me = next((r for r in rows if r["chat_id"] == chat_id), None)
            if me and me not in top:
                pos = sorted(rows, key=score, reverse=True).index(me) + 1
                L += ["", f"📍 Sizning o‘rningiz: {pos} / {len(rows)}"]
        return "\n".join(L)

    def _digest(c, usr):
        nm = (usr["full_name"] or "").split()
        L = [f"📬 <b>Haftalik dayjest</b>{', ' + E(nm[1] if len(nm) > 1 else nm[0]) if nm else ''}!", ""]
        pend = _pending_surveys(c, usr, _open_fn)
        L.append(f"📋 To‘ldirilmagan so‘rovnomalar: <b>{len(pend)}</b>" + (f" – «{E(pend[0]['title'][:50])}»…" if pend else " ✅"))
        try:
            tests = M.tests_student(u=usr, con=c)["tests"]
            act = [x for x in tests if x.get("window") != "closed" and not x.get("passed")]
            L.append(f"📝 Topshirilishi kerak bo‘lgan testlar: <b>{len(act)}</b>" + (" ✅" if not act else ""))
            done = [a for x in tests for a in (x.get("attempts") or []) if not a.get("annulled")]
            if done:
                avg = round(sum(a.get("score") or 0 for a in done) / len(done))
                L.append(f"📊 Testlardagi o‘rtacha natijangiz: <b>{avg}%</b>")
        except Exception:  # noqa: BLE001
            pass
        lk = c.execute("SELECT chat_id FROM tg_links WHERE user_id=?", (usr["id"],)).fetchone()
        q = c.execute("SELECT * FROM tg_quiz WHERE chat_id=?", (lk["chat_id"],)).fetchone() if lk else None
        if q and q["n"]:
            L.append(f"🧠 Viktorina: {q['ok']}/{q['n']} to‘g‘ri, rekord seriya {q['best']}")
        else:
            L.append("🧠 Viktorinada hali qatnashmadingiz – /viktorina")
        gid = SV.profile(c, usr)["group_id"]
        if gid:
            wk = _tz_now().isoweekday() % 7 + 1
            t = _sched_text(c, gid, wk, "Dushanba darslari")
            if t:
                L += ["", t]
        import random
        L += ["", random.choice(MOTIV), "", HASHTAG]
        return "\n".join(L)

    def _survey_brief(con, s):
        qs = M._sq(con, s["id"])
        resp = [json.loads(r["answers"] or "{}") for r in con.execute("SELECT answers FROM survey_responses WHERE survey_id=?", (s["id"],))]
        n = len(resp)
        L = [f"📊 <b>{E(s['title'])}</b>", f"👥 Javoblar: <b>{n}</b>"]
        if not n:
            return "\n".join(L + ["", "Hali javob yo‘q."])
        sec: dict = {}
        texts = []
        for q in qs:
            for a in resp:
                v = a.get(str(q["id"]))
                if v is None:
                    continue
                if q["type"] in ("scale", "rating", "yesno") and isinstance(v, int) and len(q["options"] or []) > 1:
                    sec.setdefault(q.get("section") or "Umumiy", []).append(100 * v / (len(q["options"]) - 1))
                elif q["type"] == "text" and isinstance(v, str):
                    texts.append(v[:200])
        if sec:
            L += ["", "<b>Bo‘limlar bo‘yicha indeks (0–100):</b>"]
            for k, vals in sorted(sec.items(), key=lambda x: -sum(x[1]) / len(x[1])):
                m = sum(vals) / len(vals)
                bar = "█" * round(m / 10) + "░" * (10 - round(m / 10))
                L.append(f"{'🟢' if m >= 75 else '🟡' if m >= 50 else '🔴'} {bar} {round(m)} – {E(k[:40])}")
        if db.get_setting(con, "tg_ai", "1") == "1" and db.get_setting(con, "gemini_key", "") and (sec or texts):
            prompt = ("Quyida oliy ta’lim muassasasidagi anonim so‘rovnoma natijalari. 5–7 jumlada o‘zbek tilida (lotin) xulosa yoz: "
                      "kuchli tomonlar, zaif tomonlar, 2–3 aniq tavsiya. Raqamlarni o‘zgartirma, HTML/Markdown ishlatma.\n"
                      f"So‘rovnoma: {s['title']}; javoblar soni: {n}\nBo‘lim indekslari: "
                      + "; ".join(f"{k}: {round(sum(v) / len(v))}" for k, v in sec.items())
                      + "\nOchiq javoblardan namunalar: " + " | ".join(texts[:25]))
            try:
                ai = _gem(con, prompt, timeout=25)
                if ai:
                    L += ["", "🤖 <b>AI xulosasi</b>", E(ai[:1800])]
            except Exception:  # noqa: BLE001
                pass
        elif texts:
            L += ["", "💬 <b>Ochiq javoblardan:</b>"] + [f"• {E(t[:120])}" for t in texts[:5]]
        return "\n".join(L)[:4000]

    _HOOKS.update(poll=lambda c, cid: _group_poll(c, cid), digest=lambda c, u: _digest(c, u), daily=lambda: _maybe_daily(force=True))

    # ================================================================ E’lon (administrator / rahbariyat)
    @app.post("/api/telegram/announce", tags=["Telegram"])
    def tg_announce(b: AnnIn, request: Request, u=Depends(role("admin", "rahbariyat")), con=Depends(tcon)):
        if not _tok(con):
            raise HTTPException(400, "Telegram bot hali sozlanmagan")
        if b.target == "hammasi":
            chats = [r["chat_id"] for r in con.execute("SELECT chat_id FROM tg_subs WHERE active=1")]
        elif b.target == "ulangan":
            chats = [r["chat_id"] for r in con.execute("SELECT chat_id FROM tg_links")]
        elif b.target in ROLE_UZ:
            chats = [r["chat_id"] for r in con.execute("SELECT l.chat_id FROM tg_links l JOIN users u ON u.id=l.user_id WHERE u.role=?", (b.target,))]
        else:
            raise HTTPException(400, "Noto‘g‘ri auditoriya")
        txt = f"📣 <b>E’lon</b>\n\n{E(b.text.strip())}\n\n— {E(u['full_name'] or 'RaqamEtika')}"
        sent = failed = 0
        for cid in chats:
            res = send(con, cid, txt)
            if res.get("ok"):
                sent += 1
            else:
                failed += 1
                if res.get("error_code") == 403:
                    con.execute("UPDATE tg_subs SET active=0 WHERE chat_id=?", (cid,))
            time.sleep(0.04)
        con.execute("INSERT INTO tg_sends(kind,by_user,at,audience,sent,failed) VALUES('elon',?,?,?,?,?)", (u["id"], _now(), len(chats), sent, failed))
        con.commit()
        SEC.audit(con, u, "telegram_elon", {"auditoriya": b.target, "yuborildi": sent}, _ip(request))
        return {"audience": len(chats), "sent": sent, "failed": failed}

    # ---------- menyu bo‘limlari (mavjud platforma funksiyalaridan foydalanadi)
    def _tz_now():
        return datetime.now(timezone.utc) + timedelta(hours=getattr(M.config, "TZ_HOURS", 5))

    def m_tests(con, usr, base):
        if usr["role"] != "talaba":
            return "📝 Testlar bo‘limi talabalar uchun. O‘qituvchi testlarini platformada boshqaradi.", ("🌐 Fan testlari", f"{base}/#/fantest")
        d = M.tests_student(u=usr, con=con)["tests"]
        act = [x for x in d if x.get("window") != "closed" and not x.get("passed")]
        if not act:
            return "🎉 Hozircha topshirilishi kerak bo‘lgan test yo‘q.", ("🌐 Fan testlari", f"{base}/#/fantest")
        L = ["📝 <b>Testlarim</b>", ""]
        for x in act[:10]:
            st = "🟢 ochiq" if x.get("window") == "open" else "🕒 kutilmoqda"
            when = (f", {x['opens']}" if x.get("opens") and x.get("window") == "upcoming" else "") + \
                   (f", yopiladi {x['closes']}" if x.get("closes") else "")
            L.append(f"• <b>{E(x['title'])}</b> ({E(x.get('subject') or '')}) – {st}{E(when)}"
                     + (f", xona {E(x['room'])}" if x.get("room") else "") + f"; {x['questions']} savol, {x['time_min']} daqiqa")
        return "\n".join(L), ("✍️ Testni topshirish", f"{base}/#/fantest")

    def m_results(con, usr, base):
        if usr["role"] != "talaba":
            return "📊 Natijalar tahlili platformada.", ("🌐 Platforma", base)
        rows = []
        for x in M.tests_student(u=usr, con=con)["tests"]:
            for a in x.get("attempts") or []:
                if not a.get("annulled"):
                    rows.append((a.get("finished_at") or "", x["title"], a))
        rows.sort(key=lambda r: r[0], reverse=True)
        if not rows:
            return "📊 Hali yakunlangan test yo‘q.", ("🌐 Platforma", base)
        L = ["📊 <b>Oxirgi natijalarim</b>", ""]
        for at, title, a in rows[:8]:
            L.append(f"• {E(title)}: <b>{round(a.get('score') or 0)}%</b> ({a.get('correct')}/{a.get('total')}), baho {a.get('mark')}")
        return "\n".join(L), ("◎ Raqamli etika natijam", f"{base}/#/natija")

    def m_schedule(con, usr, base):
        if usr["role"] == "talaba":
            gid = SV.profile(con, usr)["group_id"]
            rows = M._schedule(con, gid) if gid else []
            who = "grp"
        else:
            rows = M.schedule_mine(u=usr, con=con)["items"]
            who = "teacher"
        if not rows:
            return "📅 Dars jadvalingiz platformaga hali yuklanmagan.", ("🌐 Platforma", f"{base}/#/mening-jadval")
        today = _tz_now().isoweekday()
        L = []
        for k, lab in ((today, "Bugun"), (today % 7 + 1, "Ertaga")):
            day = [r for r in rows if r["weekday"] == k]
            L.append(f"📅 <b>{lab}</b>" + (f" ({E(day[0]['day'])})" if day else ""))
            if not day:
                L.append("  dars yo‘q")
            for r in day:
                extra = r.get("teacher") if who == "teacher" else r.get("teacher")
                L.append(f"  {r.get('pair') or ''}. {E(r.get('time') or '')} <b>{E(r.get('subject') or '')}</b>"
                         + (f" – {E(r['kind'])}" if r.get("kind") else "") + (f", {E(r['room'])}" if r.get("room") else "")
                         + (f", {E(extra)}" if extra else ""))
            L.append("")
        return "\n".join(L).strip(), ("📅 To‘liq jadval", f"{base}/#/" + ("kabinet" if usr["role"] == "talaba" else "mening-jadval"))

    ST_UZ = {"yangi": "🆕 yangi", "korilmoqda": "👀 ko‘rilmoqda", "hal_qilindi": "✅ hal qilindi", "rad_etildi": "❌ rad etildi"}

    def m_appeals(con, usr, base):
        rows = M.appeals_my(u=usr, con=con)
        if not rows:
            return "✉️ Sizda murojaat yo‘q. Yangi murojaatni platformada yuborishingiz mumkin.", ("✉️ Murojaat yuborish", f"{base}/#/murojaat")
        L = ["✉️ <b>Murojaatlarim</b>", ""]
        for a in rows[:6]:
            msgs = a.get("msgs") or a.get("messages") or []
            last = next((m for m in reversed(msgs) if m.get("staff")), None)
            L.append(f"• <b>{E(a.get('subject') or '')}</b> – {ST_UZ.get(a.get('status'), E(str(a.get('status'))))}")
            if last:
                L.append(f"   💬 {E((last.get('text') or '')[:200])}")
        return "\n".join(L), ("✉️ Murojaatlar", f"{base}/#/murojaat")

    def m_platform(con, usr, base):
        return "🌐 RaqamEtika platformasi", ("🌐 Platformani ochish", base)

    EXTRA = {"/testlar": m_tests, "/natijalar": m_results, "/jadval": m_schedule, "/murojaatlar": m_appeals, "/platforma": m_platform}

    # ---------- avtomatik bildirishnomalar (platformadagi amallardan keyin)
    RX_SURV = re.compile(r"^/api/surveys/(\d+)$")
    RX_BANK = re.compile(r"^/api/tests/banks/(\d+)$")
    RX_APR = re.compile(r"^/api/appeals/(\d+)/reply$")

    @app.middleware("http")
    async def tg_notify(request: Request, call_next):
        path, meth = request.url.path, request.method
        hook = None
        if meth == "PATCH" and (RX_SURV.match(path) or RX_BANK.match(path)) or \
                (meth == "POST" and (RX_APR.match(path) or path == "/api/appeals")):
            hook = path
        before = None
        if hook:
            try:
                c = db.connect()
                try:
                    if not _tok(c):
                        hook = None
                    elif RX_SURV.match(path):
                        r = c.execute("SELECT status FROM surveys WHERE id=?", (int(RX_SURV.match(path)[1]),)).fetchone()
                        before = r["status"] if r else None
                    elif RX_BANK.match(path):
                        r = c.execute("SELECT active FROM test_banks WHERE id=?", (int(RX_BANK.match(path)[1]),)).fetchone()
                        before = r["active"] if r else None
                    elif path == "/api/appeals":
                        before = c.execute("SELECT COALESCE(MAX(id),0) m FROM appeals").fetchone()["m"]
                finally:
                    c.close()
            except Exception:  # noqa: BLE001
                hook = None
        resp = await call_next(request)
        if hook and resp.status_code == 200:
            try:
                c = db.connect()
                try:
                    _ensure(c)
                    _after(c, path, before)
                finally:
                    c.close()
            except Exception:  # noqa: BLE001
                pass
        if not hook and path.startswith("/api/") and not path.startswith("/api/v1/telegram/cron"):
            _maybe_remind()
            _maybe_daily()
        return resp

    def _after(c, path, before):
        base = _base(c)
        m = RX_SURV.match(path)
        if m:
            s = c.execute("SELECT * FROM surveys WHERE id=?", (int(m[1]),)).fetchone()
            if s and before != "open" and s["status"] == "open" and db.get_setting(c, "tg_auto_survey", "1") == "1":
                _broadcast_survey(c, s, None)
            return
        m = RX_BANK.match(path)
        if m:
            b = c.execute("SELECT * FROM test_banks WHERE id=?", (int(m[1]),)).fetchone()
            if b and not before and b["active"] and not b["deleted_at"]:
                _notify_test(c, b, "🆕 <b>Yangi test e’lon qilindi</b>")
            return
        m = RX_APR.match(path)
        if m:
            a = c.execute("SELECT * FROM appeals WHERE id=?", (int(m[1]),)).fetchone()
            last = c.execute("SELECT * FROM appeal_msgs WHERE appeal_id=? ORDER BY id DESC LIMIT 1", (int(m[1]),)).fetchone()
            if not a:
                return
            if last and last["staff"] and _recent(last["at"]):
                notify_user(c, a["user_id"], f"💬 <b>Murojaatingizga javob keldi</b>\n«{E(a['subject'] or '')}»\n\n"
                            f"{E((last['text'] or '')[:800])}\n\nHolat: {ST_UZ.get(a['status'], a['status'])}",
                            ("✉️ Murojaatni ochish", f"{base}/#/murojaat"))
            elif _recent(a["updated_at"]) and a["status"] in ("hal_qilindi", "rad_etildi"):
                notify_user(c, a["user_id"], f"📌 Murojaatingiz holati: {ST_UZ.get(a['status'])}\n«{E(a['subject'] or '')}»",
                            ("✉️ Murojaatni ochish", f"{base}/#/murojaat"))
            elif last and not last["staff"] and "to_user" in a.keys() and a["to_user"] and _recent(last["at"]):
                notify_user(c, a["to_user"], f"✉️ Murojaatga yangi xabar: «{E(a['subject'] or '')}»", ("✉️ Ochish", f"{base}/#/murojaat"))
            return
        if path == "/api/appeals":
            for a in c.execute("SELECT * FROM appeals WHERE id>? AND to_user IS NOT NULL", (before or 0,)):
                notify_user(c, a["to_user"], f"✉️ <b>Sizga yangi murojaat</b>\n«{E(a['subject'] or '')}»\n"
                            + ("(anonim)" if a["anonymous"] else E(a["name"] or "")), ("✉️ Murojaatni ochish", f"{base}/#/murojaat"))

    def _recent(ts, sec=120):
        try:
            return (datetime.now(timezone.utc) - datetime.fromisoformat(ts)).total_seconds() < sec
        except Exception:  # noqa: BLE001
            return False

    def _notify_test(c, b, head, only_new_kind=None):
        gids = json.loads(b["group_ids"]) if b["group_ids"] else None
        q = ("SELECT l.user_id, l.chat_id, u.full_name FROM tg_links l JOIN users u ON u.id=l.user_id "
             "JOIN students s ON s.id=u.student_id WHERE u.role='talaba' AND u.active=1")
        n = 0
        for r in c.execute(q).fetchall():
            if gids is not None:
                g = c.execute("SELECT group_id FROM students s JOIN users u ON u.student_id=s.id WHERE u.id=?", (r["user_id"],)).fetchone()
                if not g or g["group_id"] not in gids:
                    continue
            if c.execute("SELECT 1 FROM test_attempts WHERE bank_id=? AND user_id=? AND finished_at IS NOT NULL AND score>=?",
                         (b["id"], r["user_id"], b["pass_pct"] or 0)).fetchone():
                continue
            when = ""
            if b["opens_at"]:
                when += f"\n🕒 Boshlanadi: {M._local(b['opens_at'])}"
            if b["closes_at"]:
                when += f"\n⏳ Yopiladi: {M._local(b['closes_at'])}"
            txt = f"{head}\n\n<b>{E(b['title'])}</b> ({E(b['subject'] or '')}){E(when)}" + \
                  (f"\n🚪 Xona: {E(b['room'])}" if b["room"] else "") + f"\n⏱ {b['time_min']} daqiqa"
            res = send(c, r["chat_id"], txt, ("✍️ Testlarim", f"{_base(c)}/#/fantest"))
            n += 1 if res.get("ok") else 0
            time.sleep(0.04)
        c.execute("INSERT INTO tg_sends(kind,ref_id,at,sent) VALUES(?,?,?,?)", (only_new_kind or "test", b["id"], _now(), n))
        c.commit()

    def _broadcast_survey(c, s, by_user):
        aud, done_u, links = _aud(c, s)
        sent = failed = skipped = 0
        for usr, _p in aud:
            cid = links.get(usr["id"])
            if not cid:
                continue
            if usr["id"] in done_u:
                skipped += 1
                continue
            text, btn = survey_message(c, s, usr["full_name"])
            res = send(c, cid, text, btn)
            if res.get("ok"):
                sent += 1
                c.execute("INSERT OR IGNORE INTO tg_delivered(chat_id,survey_id,at) VALUES(?,?,?)", (cid, s["id"], _now()))
            else:
                failed += 1
                if res.get("error_code") == 403:
                    c.execute("DELETE FROM tg_links WHERE user_id=?", (usr["id"],))
                elif res.get("error_code") == 429:
                    time.sleep(min(5, int((res.get("parameters") or {}).get("retry_after", 2))))
            time.sleep(0.04)
        linked = sum(1 for usr, _p in aud if usr["id"] in links)
        c.execute("""INSERT INTO tg_sends(kind,ref_id,by_user,at,audience,linked,sent,failed,skipped_done)
                     VALUES('survey',?,?,?,?,?,?,?,?)""", (s["id"], by_user, _now(), len(aud), linked, sent, failed, skipped))
        c.commit()
        return {"audience": len(aud), "linked": linked, "sent": sent, "failed": failed, "skipped_done": skipped,
                "not_linked": len(aud) - linked}

    _last = {"t": 0.0}

    def _maybe_remind():
        """Soatiga bir marta: 24 soat ichida yopiladigan so‘rovnoma va boshlanadigan test haqida eslatma (bir marta)."""
        if time.time() - _last["t"] < 3600:
            return
        _last["t"] = time.time()
        try:
            c = db.connect()
            try:
                _ensure(c)
                if not _tok(c) or db.get_setting(c, "tg_reminders", "1") != "1":
                    return
                now = datetime.now(timezone.utc)
                soon = (now + timedelta(hours=24)).replace(microsecond=0).isoformat()
                nowi = now.replace(microsecond=0).isoformat()
                for s in c.execute("SELECT * FROM surveys WHERE status='open' AND deleted_at IS NULL AND closes_at IS NOT NULL "
                                   "AND closes_at>? AND closes_at<=?", (nowi, soon)).fetchall():
                    if c.execute("SELECT 1 FROM tg_sends WHERE kind='remind_survey' AND ref_id=?", (s["id"],)).fetchone():
                        continue
                    c.execute("INSERT INTO tg_sends(kind,ref_id,at) VALUES('remind_survey',?,?)", (s["id"], _now()))
                    c.commit()
                    aud, done_u, links = _aud(c, s)
                    for usr, _p in aud:
                        if usr["id"] in links and usr["id"] not in done_u:
                            t, b = survey_message(c, s, usr["full_name"])
                            send(c, links[usr["id"]], "⏰ <b>Eslatma: so‘rovnoma muddati tugayapti</b>\n\n" + t, b)
                            time.sleep(0.04)
                for b in c.execute("SELECT * FROM test_banks WHERE active=1 AND deleted_at IS NULL AND opens_at IS NOT NULL "
                                   "AND opens_at>? AND opens_at<=?", (nowi, soon)).fetchall():
                    if c.execute("SELECT 1 FROM tg_sends WHERE kind='remind_test' AND ref_id=?", (b["id"],)).fetchone():
                        continue
                    _notify_test(c, b, "⏰ <b>Eslatma: test 24 soat ichida boshlanadi</b>", "remind_test")
            finally:
                c.close()
        except Exception:  # noqa: BLE001
            pass

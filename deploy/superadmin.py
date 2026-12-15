"""Super admin markazi (2026-12-15).

1. Rollar va ruxsatlar – har bir xodim kesimida: asosiy rol, qo‘shimcha rollar (buxgalter, registrator ofisi, dekan,
   kutubxonachi …) va shu rollar beradigan ruxsatlar ro‘yxati. Super admin rol beradi/oladi.
2. Tizim holati – server, Telegram bot, sun’iy intellekt (AI) va fayl yuklashlar bir qarashda. Biror funksiya ishlamasa
   panelda qizil «?» chiqadi va super adminlarga Telegram bot orqali xabar boradi (tiklanganda ham).
3. Rollar kesimida foydalanish statistikasi – har bir so‘rov qaysi rol va qaysi bo‘limdan kelgani kunlik yig‘iladi.

Fayl qo‘shimcha (additive): main.py ga faqat register(app, M) chaqiruvi qo‘shiladi.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from fastapi import Body, Depends, HTTPException, Request
from fastapi.responses import JSONResponse

from . import config, db, security as SEC

SCHEMA = """
CREATE TABLE IF NOT EXISTS sa_rol(
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, rol TEXT NOT NULL, faculty_id INTEGER,
  added_by INTEGER, at TEXT NOT NULL, PRIMARY KEY(user_id, rol));
CREATE TABLE IF NOT EXISTS kt_rol(
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, rol TEXT NOT NULL, faculty_id INTEGER,
  added_by INTEGER, at TEXT NOT NULL, PRIMARY KEY(user_id, rol));
CREATE TABLE IF NOT EXISTS sa_faollik(
  kun TEXT NOT NULL, user_id INTEGER NOT NULL, rol TEXT NOT NULL, bolim TEXT NOT NULL,
  soni INTEGER NOT NULL DEFAULT 0, amal INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(kun, user_id, rol, bolim));
CREATE INDEX IF NOT EXISTS sa_faollik_kun ON sa_faollik(kun, rol);
CREATE TABLE IF NOT EXISTS sa_xato(
  id INTEGER PRIMARY KEY, ts TEXT NOT NULL, yol TEXT NOT NULL, metod TEXT, status INTEGER, xato TEXT,
  rol TEXT, user_id INTEGER);
CREATE INDEX IF NOT EXISTS sa_xato_ts ON sa_xato(ts);
CREATE TABLE IF NOT EXISTS sa_holat(
  kalit TEXT PRIMARY KEY, guruh TEXT, nomi TEXT, holat TEXT NOT NULL, xabar TEXT, tafsilot TEXT, ms INTEGER,
  tekshirildi TEXT, ozgardi TEXT, ogohlantirildi TEXT);
CREATE TABLE IF NOT EXISTS sa_tarix(
  id INTEGER PRIMARY KEY, ts TEXT NOT NULL, kalit TEXT NOT NULL, nomi TEXT, eski TEXT, yangi TEXT NOT NULL, xabar TEXT,
  yuborildi INTEGER NOT NULL DEFAULT 0);
"""

BASE_ROLES = ("talaba", "oqituvchi", "rahbariyat", "admin")
ROLE_N = {"talaba": "Talaba", "oqituvchi": "O‘qituvchi", "rahbariyat": "Rahbariyat", "admin": "Super admin"}

# Qo‘shimcha rollar: qaysi jadvalda saqlanadi, qaysi asosiy rolga beriladi, nima ruxsat beradi.
SUBROLES = {
    "buxgalter": {"nomi": "Rahbariyat · Buxgalteriya", "jadval": "kt_rol", "asos": ["rahbariyat"], "fakultet": False,
                  "ruxsat": ["Kontrakt: to‘lov fayllarini yuklash va o‘zgartirish", "Kontrakt: cheklarni qabul/rad qilish",
                             "Kontrakt: narxlar, chegirma va penya qoidalari", "Kontrakt: pul qaytarish, akt-sverka, kunlik kassa"]},
    "registrator": {"nomi": "Registrator ofisi rahbari", "jadval": "kt_rol", "asos": ["rahbariyat"], "fakultet": False,
                    "ruxsat": ["Rahbariyatning barcha bo‘limlari", "Kontrakt: barcha fakultetlar bo‘yicha to‘liq ko‘rish",
                               "Dekanlarni belgilash", "Guruhlarga xat yuborish"]},
    "dekan": {"nomi": "Dekan (Registrator ofisi)", "jadval": "kt_rol", "asos": ["rahbariyat"], "fakultet": True,
              "ruxsat": ["Faqat o‘z fakulteti: talabalar, kontrakt, qarzdorlar", "Haftalik dekan hisoboti (platforma + Telegram)"]},
    "kutubxonachi": {"nomi": "Kutubxonachi", "jadval": "sa_rol", "asos": ["oqituvchi", "rahbariyat"], "fakultet": False,
                     "ruxsat": ["Kutubxona: kitoblar fondi, ijara shartnomalari", "Kitob berish va qabul qilish"]},
}
# Statistikada qo‘shimcha rol asosiy roldan ustun turadi (birinchi topilgani)
SUB_ORDER = ("registrator", "dekan", "buxgalter", "kutubxonachi")

# API yo‘lining birinchi qismi -> bo‘lim nomi
BOLIM = {
    "auth": "Kirish", "me": "Kirish", "meta": "Kirish", "register": "Ro‘yxatdan o‘tish",
    "tests": "Fan testlari", "fantest": "Fan testlari", "test-appeals": "Test izohlari", "testizoh": "Test izohlari",
    "surveys": "So‘rovnomalar", "survey": "So‘rovnomalar", "s": "So‘rovnomalar", "sorov": "So‘rovnomalar",
    "kontrakt": "Kontrakt", "telegram": "Telegram bot", "aitahlil": "AI tahlil", "taqdimot": "Taqdimotlar", "jonli": "Jonli dars",
    "diag": "Diagnostika", "etika": "Raqamli etika", "student": "Talaba kabineti", "rei": "Raqamli etika",
    "appeals": "Murojaatlar", "murojaat": "Murojaatlar", "schedule": "Dars jadvali", "jadval": "Dars jadvali",
    "roster": "Ro‘yxatlar", "staff": "Ro‘yxatlar", "xodimlar": "Ro‘yxatlar", "talabalar": "Ro‘yxatlar",
    "admin": "Boshqaruv", "sa": "Super admin", "panel": "Tahlil panellari", "groups": "Guruhlar", "teacher": "O‘qituvchi kabineti",
    "signals": "Signallar", "reports": "Hisobotlar", "report": "Hisobotlar", "qr": "Hujjatlar (QR)", "verify": "Hujjatlar (QR)",
    "kutubxona": "Kutubxona", "library": "Kutubxona", "registrator": "Registrator ofisi", "malumotnoma": "Registrator ofisi",
}
YUKLASH_YOL = ("import", "upload", "yukla", "fayl", "file", "chek", "birthdays", "rasm", "pdf")
SKIP_YOL = ("/api/sa/holat/qisqa",)  # panel o‘zi tez-tez so‘raydigan yo‘llar statistikaga kirmaydi

CHECK_EVERY = 600          # soniya: avtomatik tekshiruv oralig‘i
REALERT_HOURS = 6          # xato davom etsa necha soatda qayta eslatiladi
ERR_ALERT_MIN = 30         # bitta yo‘ldagi 5xx xato haqida necha daqiqada bir xabar

_READY: set = set()
_LOCK = threading.Lock()
_STATE = {"running": False, "last": 0.0, "started": time.time()}
_ROLE_CACHE: dict = {}
_ERR_SENT: dict = {}


def now() -> str:
    return db.now()


def _ts(s: str | None):
    if not s:
        return None
    try:
        d = datetime.fromisoformat(s)
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def ensure(con):
    key = con.execute("PRAGMA database_list").fetchone()[2]
    if key in _READY:
        return
    con.executescript(SCHEMA)
    con.commit()
    _READY.add(key)


def _has_table(con, name: str) -> bool:
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())


def _cols(con, table: str) -> set:
    return {r[1] for r in con.execute(f"PRAGMA table_info({table})")}


def _real_users_sql(con, alias="u") -> str:
    """Super adminning «rol rejimi» (sandbox) hisoblari statistikaga va ro‘yxatga kirmaydi."""
    return f" AND {alias}.sandbox_of IS NULL" if "sandbox_of" in _cols(con, "users") else ""


def sub_roles(con, uid: int) -> dict:
    out = {}
    for t in ("kt_rol", "sa_rol"):
        if _has_table(con, t):
            for r in con.execute(f"SELECT rol, faculty_id FROM {t} WHERE user_id=?", (uid,)):
                if r["rol"] in SUBROLES:
                    out[r["rol"]] = r["faculty_id"]
    return out


def has_subrole(con, uid: int, rol: str) -> bool:
    """Boshqa modullar uchun: foydalanuvchida shu qo‘shimcha rol bormi (masalan, 'kutubxonachi')."""
    return rol in sub_roles(con, uid)


def stat_role(con, u) -> str:
    """Statistika uchun rol: qo‘shimcha rol bo‘lsa – u, aks holda asosiy rol."""
    if u["role"] in ("talaba", "admin"):
        return u["role"]
    k = (u["id"], int(time.time() // 120))
    if k in _ROLE_CACHE:
        return _ROLE_CACHE[k]
    subs = sub_roles(con, u["id"])
    r = next((s for s in SUB_ORDER if s in subs), u["role"])
    if len(_ROLE_CACHE) > 5000:
        _ROLE_CACHE.clear()
    _ROLE_CACHE[k] = r
    return r


def bolim_of(path: str) -> str:
    parts = [p for p in path.split("/") if p]
    if len(parts) < 2 or parts[0] != "api":
        return "Boshqa"
    seg = parts[1]
    if seg == "v1" and len(parts) > 2:
        seg = parts[2]
    return BOLIM.get(seg, seg[:30])


# ------------------------------------------------------------------ faollik va xatolarni yozish (middleware)
def record(path: str, method: str, status: int, token: str | None, err: str | None = None):
    try:
        con = db.connect()
    except Exception:  # noqa: BLE001
        return
    try:
        ensure(con)
        u = SEC.session_user(con, token) if token else None
        skip_stat = bool(u is not None and "sandbox_of" in u.keys() and u["sandbox_of"])  # super admin rol rejimi
        rol = stat_role(con, u) if u is not None else None
        if u is not None and not skip_stat and status < 500 and path not in SKIP_YOL:
            amal = 1 if method in ("POST", "PUT", "PATCH", "DELETE") else 0
            con.execute("""INSERT INTO sa_faollik(kun,user_id,rol,bolim,soni,amal) VALUES(?,?,?,?,1,?)
                           ON CONFLICT(kun,user_id,rol,bolim) DO UPDATE SET soni=soni+1, amal=amal+excluded.amal""",
                        (now()[:10], u["id"], rol, bolim_of(path), amal))
        if status >= 500:
            con.execute("INSERT INTO sa_xato(ts,yol,metod,status,xato,rol,user_id) VALUES(?,?,?,?,?,?,?)",
                        (now(), path[:300], method, status, (err or "")[-1500:], rol, u["id"] if u is not None else None))
            con.execute("DELETE FROM sa_xato WHERE id < (SELECT MAX(id) - 3000 FROM sa_xato)")
        con.commit()
        if status >= 500:
            _alert_error(con, path, method, status, err, rol)
    except Exception:  # noqa: BLE001
        pass
    finally:
        con.close()


def _norm_path(p: str) -> str:
    return "/".join("{id}" if s.isdigit() else s for s in p.split("/"))


def _alert_error(con, path, method, status, err, rol):
    k = method + " " + _norm_path(path)
    last = _ERR_SENT.get(k, 0)
    if time.time() - last < ERR_ALERT_MIN * 60:
        return
    _ERR_SENT[k] = time.time()
    line = (err or "").strip().splitlines()[-1:] or [""]
    txt = (f"🔴 <b>RaqamEtika: funksiyada xato</b>\n{_h(bolim_of(path))}: <code>{_h(method)} {_h(_norm_path(path))}</code>\n"
           f"Javob: {status}" + (f" · rol: {_h(ROLE_N.get(rol, rol or '—'))}" if rol else "")
           + (f"\n<i>{_h(line[0][:300])}</i>" if line[0] else "") + "\n\nPanel: Super admin → Tizim holati")
    _notify_admins(con, txt)


# ------------------------------------------------------------------ Telegram
def _h(s) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _opener():
    if os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY"):
        return urllib.request.build_opener()
    if os.environ.get("PYTHONANYWHERE_DOMAIN") or os.path.isdir("/home/raqametikanavoiy"):
        p = "http://proxy.server:3128"
        return urllib.request.build_opener(urllib.request.ProxyHandler({"http": p, "https": p}))
    return urllib.request.build_opener()


def tg_call(token: str, method: str, payload: dict | None = None, timeout: int = 12) -> dict:
    if not token:
        return {"ok": False, "description": "token yo‘q"}
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}", data=json.dumps(payload or {}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with _opener().open(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:  # noqa: BLE001
            return {"ok": False, "description": f"HTTP {e.code}", "error_code": e.code}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "description": f"Telegram bilan aloqa yo‘q: {type(e).__name__}"}


def admin_chats(con) -> list:
    """Telegram botga ulangan super adminlar (users.role='admin')."""
    if not _has_table(con, "tg_links"):
        return []
    return [dict(r) for r in con.execute(
        f"""SELECT l.chat_id, u.id user_id, u.full_name, u.login FROM tg_links l JOIN users u ON u.id=l.user_id
            WHERE u.role='admin' AND u.active=1{_real_users_sql(con)}""")]


def _notify_admins(con, text: str) -> int:
    if db.get_setting(con, "sa_tg_ogoh", "1") != "1":
        return 0
    tok = db.get_setting(con, "tg_token", "") or ""
    sent = 0
    for c in admin_chats(con):
        r = tg_call(tok, "sendMessage", {"chat_id": c["chat_id"], "text": text, "parse_mode": "HTML",
                                         "disable_web_page_preview": True})
        sent += 1 if r.get("ok") else 0
    return sent


# ------------------------------------------------------------------ tekshiruvlar
def _res(kalit, guruh, nomi, holat, xabar, tafsilot=None, ms=None):
    return {"kalit": kalit, "guruh": guruh, "nomi": nomi, "holat": holat, "xabar": xabar,
            "tafsilot": tafsilot or [], "ms": ms}


def _timed(fn, *a):
    t = time.time()
    try:
        r = fn(*a)
    except Exception as e:  # noqa: BLE001
        r = ("xato", f"Tekshiruvda xato: {type(e).__name__}: {str(e)[:200]}", [])
    return r, int((time.time() - t) * 1000)


def chk_db(con):
    n = con.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]
    q = con.execute("PRAGMA quick_check").fetchone()[0]
    if q != "ok":
        return "xato", f"Ma’lumotlar bazasi butunligi buzilgan: {q}", []
    size = os.path.getsize(config.DB_PATH) if os.path.exists(str(config.DB_PATH)) else 0
    return "ok", f"Baza ishlayapti · {n} foydalanuvchi · {size / 1048576:.1f} MB", []


def chk_disk(con):
    d = str(config.DATA_DIR)
    du = shutil.disk_usage(d)
    used = 0
    for root, _, files in os.walk(d):
        for f in files:
            try:
                used += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    limit = float(db.get_setting(con, "sa_disk_mb", "450") or 450)  # PythonAnywhere bepul tarif: 512 MB
    mb = used / 1048576
    info = [f"Ma’lumotlar papkasi: {mb:.1f} MB (chegara {limit:.0f} MB)", f"Diskda bo‘sh: {du.free / 1073741824:.1f} GB"]
    if mb > limit or du.free < 50 * 1048576:
        return "xato", f"Joy tugayapti: {mb:.0f} MB band", info
    if mb > limit * 0.8:
        return "ogoh", f"Joy 80% dan ko‘p band: {mb:.0f} MB", info
    return "ok", f"{mb:.1f} MB band · joy yetarli", info


def chk_errors(con):
    since1 = (datetime.now(timezone.utc) - timedelta(hours=1)).replace(microsecond=0).isoformat()
    since24 = (datetime.now(timezone.utc) - timedelta(hours=24)).replace(microsecond=0).isoformat()
    n1 = con.execute("SELECT COUNT(*) c FROM sa_xato WHERE ts>=?", (since1,)).fetchone()["c"]
    rows = con.execute("SELECT metod, yol, COUNT(*) c, MAX(ts) t FROM sa_xato WHERE ts>=? GROUP BY metod, yol ORDER BY c DESC LIMIT 8",
                       (since24,)).fetchall()
    n24 = sum(r["c"] for r in rows)
    det = [f"{bolim_of(r['yol'])}: {r['metod']} {_norm_path(r['yol'])} – {r['c']} marta" for r in rows]
    if n1:
        return "xato", f"Oxirgi 1 soatda {n1} ta server xatosi", det
    if n24:
        return "ogoh", f"Oxirgi 24 soatda {n24} ta server xatosi (hozir takrorlanmayapti)", det
    return "ok", "Oxirgi 24 soatda server xatosi yo‘q", []


def chk_modules(app):
    def f(con):
        paths = {getattr(r, "path", "") for r in app.routes}
        mods = [("Fan testlari", "/api/tests"), ("So‘rovnomalar", "/api/surveys"), ("Murojaatlar", "/api/appeals"),
                ("Kontrakt", "/api/kontrakt"), ("Telegram bot", "/api/telegram"), ("AI tahlil", "/api/aitahlil"),
                ("Taqdimotlar", "/api/taqdimot"), ("Kutubxona", "/api/kutubxona"), ("Registrator ofisi", "/api/registrator")]
        det, n = [], 0
        for name, pre in mods:
            c = sum(1 for p in paths if p.startswith(pre))
            if c:
                n += 1
                det.append(f"✓ {name}: {c} ta API")
        return "ok", f"{n} ta modul ishga tushgan · {len(paths)} ta yo‘l", det
    return f


def chk_bot(con):
    tok = db.get_setting(con, "tg_token", "") or ""
    if not tok:
        return "ogoh", "Telegram bot tokeni kiritilmagan (✈ Telegram bot sahifasi)", []
    me = tg_call(tok, "getMe")
    if not me.get("ok"):
        return "xato", "Bot javob bermadi: " + str(me.get("description", ""))[:150], []
    det = ["@" + str((me.get("result") or {}).get("username", ""))]
    w = tg_call(tok, "getWebhookInfo")
    res = w.get("result") or {}
    if not res.get("url"):
        return "xato", "Webhook o‘rnatilmagan – bot xabarlarni qabul qilmaydi", det
    pend = res.get("pending_update_count") or 0
    det.append(f"Navbatdagi xabarlar: {pend}")
    le = res.get("last_error_date")
    if le and time.time() - le < 3600:
        det.append("Oxirgi xato: " + str(res.get("last_error_message", ""))[:150])
        return "xato", "Telegram saytga yetib kelolmayapti: " + str(res.get("last_error_message", ""))[:120], det
    if pend > 100:
        return "ogoh", f"Bot javob berishga ulgurmayapti ({pend} ta navbatda)", det
    chats = admin_chats(con)
    det.append(f"Botga ulangan super adminlar: {len(chats)}")
    if not chats:
        return "ogoh", "Bot ishlayapti, lekin super admin Telegramga ulanmagan – ogohlantirishlar bormaydi", det
    return "ok", f"Bot ishlayapti · {len(chats)} super admin ogohlantirish oladi", det


def chk_ai_key(con):
    key = db.get_setting(con, "gemini_key", "") or ""
    if not key:
        return "ogoh", "AI kaliti kiritilmagan (🧠 AI tahlil sahifasi)", []
    det = ["Model: " + (db.get_setting(con, "gemini_model", "") or "models/gemini-2.5-flash")]
    b = db.get_setting(con, "sa_ai_brauzer", "")
    if b:
        try:
            j = json.loads(b)
            age = (datetime.now(timezone.utc) - (_ts(j.get("ts")) or datetime.now(timezone.utc))).total_seconds() / 3600
            det.append(f"Brauzer tekshiruvi ({age:.0f} soat oldin): " + ("ishladi" if j.get("ok") else "XATO – " + str(j.get("xato", ""))[:120]))
            if not j.get("ok") and age < 24:
                return "xato", "AI javob bermadi: " + str(j.get("xato", ""))[:120], det
        except ValueError:
            pass
    srv = db.get_setting(con, "sa_ai_server", "")
    if srv:
        det.append("Server orqali: " + srv)
    return "ok", "AI kaliti bor · hisobotlar ishlaydi", det


def chk_ai_queue(con):
    if not _has_table(con, "ai_hisobot"):
        return "ok", "Hali AI hisobot tayyorlanmagan · navbat bo‘sh", []
    old = (datetime.now(timezone.utc) - timedelta(hours=3)).replace(microsecond=0).isoformat()
    cols = _cols(con, "ai_hisobot")
    tcol = "created_at" if "created_at" in cols else None
    n = con.execute("SELECT COUNT(*) c FROM ai_hisobot WHERE status='navbat'" + (f" AND {tcol}<?" if tcol else ""),
                    (old,) if tcol else ()).fetchone()["c"]
    tot = con.execute("SELECT COUNT(*) c FROM ai_hisobot WHERE status='tayyor'").fetchone()["c"]
    if n >= 5:
        return "xato", f"{n} ta AI hisobot 3 soatdan beri navbatda turibdi", [f"Tayyor hisobotlar: {tot}"]
    if n:
        return "ogoh", f"{n} ta AI hisobot navbatda kutmoqda", [f"Tayyor hisobotlar: {tot}"]
    return "ok", f"Navbat bo‘sh · {tot} ta tayyor hisobot", []


def chk_upload_dir(con):
    d = config.DATA_DIR
    p = os.path.join(str(d), f".sa_yozish_{os.getpid()}.tmp")
    with open(p, "wb") as f:
        f.write(b"ok" * 512)
    with open(p, "rb") as f:
        ok = f.read() == b"ok" * 512
    os.remove(p)
    try:
        try:
            import python_multipart  # noqa: F401  (fayl yuklash uchun shart)
        except ImportError:
            import multipart  # noqa: F401
        mp = True
    except Exception:  # noqa: BLE001
        mp = False
    if not ok:
        return "xato", "Papkaga yozib bo‘lmayapti", []
    if not mp:
        return "xato", "python-multipart o‘rnatilmagan – fayl yuklash ishlamaydi", []
    return "ok", "Fayl saqlash va qabul qilish ishlayapti", []


def chk_parsers(con):
    det, bad = [], []
    from . import importer
    try:
        h, rows = importer.read_table("sinov.csv", "student_id;group\nS1;A-1\n".encode("utf-8"))
        assert h and rows, "bo‘sh"
        det.append("✓ CSV/Excel import")
    except Exception as e:  # noqa: BLE001
        bad.append(f"CSV/Excel import: {type(e).__name__}")
    try:
        from . import fantest
        res = fantest.parse_file("sinov.txt", "1. 2+2=?\n#A) 4\nB) 5\nC) 6\nD) 3\n".encode("utf-8"))
        qs = res[0] if isinstance(res, tuple) else res
        det.append("✓ Test fayllari (savollar)" if qs else "• Test fayllari: sinov namunasi o‘qilmadi (format farq qilishi mumkin)")
    except Exception as e:  # noqa: BLE001
        bad.append(f"Test fayllari: {type(e).__name__}: {str(e)[:80]}")
    try:
        import openpyxl  # noqa: F401
        det.append("✓ Excel kutubxonasi")
    except Exception:  # noqa: BLE001
        bad.append("openpyxl yo‘q – Excel o‘qilmaydi")
    if bad:
        return "xato", "Yuklashda muammo: " + "; ".join(bad), det + ["✗ " + b for b in bad]
    return "ok", "Import va test fayllarini o‘qish ishlayapti", det


def chk_upload_errors(con):
    since = (datetime.now(timezone.utc) - timedelta(hours=24)).replace(microsecond=0).isoformat()
    rows = con.execute("SELECT yol, COUNT(*) c, MAX(ts) t FROM sa_xato WHERE ts>=? AND metod IN ('POST','PUT') GROUP BY yol", (since,)).fetchall()
    rows = [r for r in rows if any(k in r["yol"].lower() for k in YUKLASH_YOL)]
    if not rows:
        return "ok", "Oxirgi 24 soatda yuklash xatosi yo‘q", []
    recent = any((_ts(r["t"]) or datetime.min.replace(tzinfo=timezone.utc)) > datetime.now(timezone.utc) - timedelta(hours=1) for r in rows)
    det = [f"{bolim_of(r['yol'])}: {_norm_path(r['yol'])} – {r['c']} marta" for r in rows]
    n = sum(r["c"] for r in rows)
    return ("xato" if recent else "ogoh"), f"{n} ta yuklash muvaffaqiyatsiz tugagan", det


def checks(app):
    return [
        ("server.baza", "server", "Ma’lumotlar bazasi", chk_db),
        ("server.joy", "server", "Disk joyi", chk_disk),
        ("server.xatolar", "server", "Server xatolari (5xx)", chk_errors),
        ("server.modullar", "server", "Modullar", chk_modules(app)),
        ("bot.telegram", "bot", "Telegram bot", chk_bot),
        ("ai.kalit", "ai", "AI ulanishi (Gemini)", chk_ai_key),
        ("ai.navbat", "ai", "AI hisobotlar navbati", chk_ai_queue),
        ("yuklash.papka", "yuklash", "Fayl saqlash", chk_upload_dir),
        ("yuklash.oquvchi", "yuklash", "Fayl o‘qish (import, testlar)", chk_parsers),
        ("yuklash.xatolar", "yuklash", "Yuklash xatolari", chk_upload_errors),
    ]


HOLAT_BELGI = {"ok": "🟢", "ogoh": "🟡", "xato": "🔴", "ochiq": "⚪"}


def run_checks(app, con, notify: bool = True) -> list:
    ensure(con)
    out = []
    for kalit, guruh, nomi, fn in checks(app):
        (h, x, det), ms = _timed(fn, con)
        out.append(_res(kalit, guruh, nomi, h, x, det, ms))
    ts = now()
    msgs = []
    for r in out:
        old = con.execute("SELECT * FROM sa_holat WHERE kalit=?", (r["kalit"],)).fetchone()
        eski = old["holat"] if old else None
        ozgardi = ts if eski != r["holat"] else (old["ozgardi"] if old else ts)
        ogoh = old["ogohlantirildi"] if old else None
        if eski != r["holat"] and eski is not None:
            con.execute("INSERT INTO sa_tarix(ts,kalit,nomi,eski,yangi,xabar) VALUES(?,?,?,?,?,?)",
                        (ts, r["kalit"], r["nomi"], eski, r["holat"], r["xabar"]))
        if r["holat"] == "xato":
            last = _ts(ogoh)
            if eski != "xato" or not last or datetime.now(timezone.utc) - last > timedelta(hours=REALERT_HOURS):
                msgs.append(f"🔴 <b>{_h(r['nomi'])}</b>: {_h(r['xabar'])}")
                ogoh = ts
        elif eski == "xato":
            msgs.append(f"🟢 <b>{_h(r['nomi'])}</b> tiklandi: {_h(r['xabar'])}")
            ogoh = None
        con.execute("""INSERT INTO sa_holat(kalit,guruh,nomi,holat,xabar,tafsilot,ms,tekshirildi,ozgardi,ogohlantirildi)
                       VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(kalit) DO UPDATE SET guruh=excluded.guruh, nomi=excluded.nomi,
                       holat=excluded.holat, xabar=excluded.xabar, tafsilot=excluded.tafsilot, ms=excluded.ms,
                       tekshirildi=excluded.tekshirildi, ozgardi=excluded.ozgardi, ogohlantirildi=excluded.ogohlantirildi""",
                    (r["kalit"], r["guruh"], r["nomi"], r["holat"], r["xabar"], json.dumps(r["tafsilot"], ensure_ascii=False),
                     r["ms"], ts, ozgardi, ogoh))
        r["ozgardi"] = ozgardi
        r["tekshirildi"] = ts
    con.commit()
    if msgs and notify:
        n = _notify_admins(con, "🛡 <b>RaqamEtika · Tizim holati</b>\n\n" + "\n".join(msgs) + "\n\nPanel: Super admin → Tizim holati")
        if n:
            con.execute("UPDATE sa_tarix SET yuborildi=1 WHERE ts=?", (ts,))
            con.commit()
    _STATE["last"] = time.time()
    return out


def maybe_run(app, force: bool = False):
    """Har 10 daqiqada bir marta, alohida oqimda (foydalanuvchi so‘rovini sekinlashtirmaydi)."""
    if not force and time.time() - _STATE["last"] < CHECK_EVERY:
        return
    with _LOCK:
        if _STATE["running"] or (not force and time.time() - _STATE["last"] < CHECK_EVERY):
            return
        _STATE["running"] = True
        _STATE["last"] = time.time()

    def job():
        try:
            con = db.connect()
            try:
                run_checks(app, con)
            finally:
                con.close()
        except Exception:  # noqa: BLE001
            pass
        finally:
            _STATE["running"] = False
    try:
        threading.Thread(target=job, daemon=True).start()
    except RuntimeError:
        _STATE["running"] = False


def stored(con) -> list:
    rows = con.execute("SELECT * FROM sa_holat").fetchall()
    order = {k: i for i, (k, *_r) in enumerate(checks_keys())}
    out = []
    for r in rows:
        d = dict(r)
        try:
            d["tafsilot"] = json.loads(d["tafsilot"] or "[]")
        except ValueError:
            d["tafsilot"] = []
        out.append(d)
    out.sort(key=lambda d: order.get(d["kalit"], 99))
    return out


def checks_keys():
    return [("server.baza",), ("server.joy",), ("server.xatolar",), ("server.modullar",), ("bot.telegram",), ("ai.kalit",),
            ("ai.navbat",), ("yuklash.papka",), ("yuklash.oquvchi",), ("yuklash.xatolar",)]


def summary(items: list) -> dict:
    groups = {}
    for it in items:
        g = groups.setdefault(it["guruh"], {"holat": "ok", "xato": 0, "ogoh": 0})
        if it["holat"] == "xato":
            g["xato"] += 1
        elif it["holat"] == "ogoh":
            g["ogoh"] += 1
    for g in groups.values():
        g["holat"] = "xato" if g["xato"] else "ogoh" if g["ogoh"] else "ok"
    tot = "xato" if any(g["holat"] == "xato" for g in groups.values()) else "ogoh" if any(g["holat"] == "ogoh" for g in groups.values()) else "ok"
    return {"holat": tot, "guruhlar": groups, "xato": sum(g["xato"] for g in groups.values()),
            "ogoh": sum(g["ogoh"] for g in groups.values())}


# ------------------------------------------------------------------ statistika
def role_totals(con) -> dict:
    real = _real_users_sql(con)
    base = {r["role"]: r["c"] for r in con.execute(f"SELECT u.role, COUNT(*) c FROM users u WHERE u.active=1{real} GROUP BY u.role")}
    subs = {}
    for t in ("kt_rol", "sa_rol"):
        if _has_table(con, t):
            for r in con.execute(f"SELECT k.user_id, k.rol, u.role FROM {t} k JOIN users u ON u.id=k.user_id WHERE u.active=1{real}"):
                if r["rol"] in SUBROLES:
                    subs.setdefault(r["user_id"], (r["role"], set()))[1].add(r["rol"])
    out = dict(base)
    for uid, (brole, rs) in subs.items():
        top = next((s for s in SUB_ORDER if s in rs), None)
        if top and brole not in ("talaba", "admin"):
            out[top] = out.get(top, 0) + 1
            out[brole] = max(0, out.get(brole, 0) - 1)
    return out


def usage_stats(con, days: int = 30) -> dict:
    today = datetime.now(timezone.utc).date()
    d0 = (today - timedelta(days=days - 1)).isoformat()
    d7 = (today - timedelta(days=6)).isoformat()
    tot = role_totals(con)
    roles = [r for r in ("talaba", "oqituvchi", "rahbariyat", "buxgalter", "registrator", "dekan", "kutubxonachi", "admin")
             if tot.get(r) or con.execute("SELECT 1 FROM sa_faollik WHERE rol=? LIMIT 1", (r,)).fetchone()]
    rows = []
    for r in roles:
        a = con.execute("""SELECT COUNT(DISTINCT user_id) f, COALESCE(SUM(soni),0) s, COALESCE(SUM(amal),0) a
                           FROM sa_faollik WHERE rol=? AND kun>=?""", (r, d0)).fetchone()
        a7 = con.execute("SELECT COUNT(DISTINCT user_id) f FROM sa_faollik WHERE rol=? AND kun>=?", (r, d7)).fetchone()["f"]
        a1 = con.execute("SELECT COUNT(DISTINCT user_id) f FROM sa_faollik WHERE rol=? AND kun=?", (r, today.isoformat())).fetchone()["f"]
        top = [dict(x) for x in con.execute("""SELECT bolim, SUM(soni) s, SUM(amal) a FROM sa_faollik WHERE rol=? AND kun>=?
                                               GROUP BY bolim ORDER BY s DESC LIMIT 6""", (r, d0))]
        n = tot.get(r, 0)
        rows.append({"rol": r, "nomi": ROLE_N.get(r) or SUBROLES.get(r, {}).get("nomi", r), "jami": n, "bugun": a1, "hafta": a7,
                     "oy": a["f"], "sorovlar": a["s"], "amallar": a["a"],
                     "daraja": round(a["f"] / n, 4) if n else None,
                     "ortacha": round(a["s"] / a["f"], 1) if a["f"] else 0, "bolimlar": top})
    kunlar = [(today - timedelta(days=i)).isoformat() for i in range(days - 1, -1, -1)]
    seriya = {r: [0] * days for r in roles}
    faol = {r: [0] * days for r in roles}
    idx = {k: i for i, k in enumerate(kunlar)}
    for x in con.execute("SELECT kun, rol, SUM(soni) s, COUNT(DISTINCT user_id) f FROM sa_faollik WHERE kun>=? GROUP BY kun, rol", (d0,)):
        if x["rol"] in seriya and x["kun"] in idx:
            seriya[x["rol"]][idx[x["kun"]]] = x["s"]
            faol[x["rol"]][idx[x["kun"]]] = x["f"]
    bolimlar = [dict(x) for x in con.execute("""SELECT bolim, rol, SUM(soni) s FROM sa_faollik WHERE kun>=?
                                                 GROUP BY bolim, rol""", (d0,))]
    # Statistika yig‘ilishidan oldingi kunlar uchun kirishlar (harakatlar jurnalidan)
    kirish = {}
    if _has_table(con, "audit_log"):
        for x in con.execute("""SELECT substr(ts,1,10) kun, role, COUNT(DISTINCT user_id) f FROM audit_log
                                WHERE action='kirish' AND ts>=? GROUP BY kun, role""", (d0,)):
            kirish.setdefault(x["role"] or "?", [0] * days)
            if x["kun"] in idx:
                kirish[x["role"] or "?"][idx[x["kun"]]] = x["f"]
    first = con.execute("SELECT MIN(kun) k FROM sa_faollik").fetchone()["k"]
    return {"kunlar": kunlar, "rollar": rows, "seriya": seriya, "faol": faol, "bolimlar": bolimlar, "kirishlar": kirish,
            "boshlangan": first, "kun_soni": days}


def user_activity(con, uid: int, days: int = 30) -> dict:
    d0 = (datetime.now(timezone.utc).date() - timedelta(days=days - 1)).isoformat()
    b = [dict(x) for x in con.execute("""SELECT bolim, SUM(soni) s, SUM(amal) a, MAX(kun) oxirgi FROM sa_faollik
                                         WHERE user_id=? AND kun>=? GROUP BY bolim ORDER BY s DESC""", (uid, d0))]
    last = con.execute("SELECT MAX(kun) k, COUNT(DISTINCT kun) n FROM sa_faollik WHERE user_id=? AND kun>=?", (uid, d0)).fetchone()
    lk = None
    if _has_table(con, "audit_log"):
        r = con.execute("SELECT MAX(ts) t FROM audit_log WHERE user_id=? AND action='kirish'", (uid,)).fetchone()
        lk = r["t"] if r else None
    return {"bolimlar": b, "oxirgi_kun": last["k"], "faol_kunlar": last["n"], "oxirgi_kirish": lk}


# ------------------------------------------------------------------ marshrutlar
def register(app, M):
    role, get_con = M.role, M.get_con
    COOKIE = getattr(M, "COOKIE", "re_session")

    def scon(con=Depends(get_con)):
        ensure(con)
        return con

    def ip(request: Request) -> str:
        return request.client.host if request.client else "-"

    @app.middleware("http")
    async def sa_monitor(request: Request, call_next):
        path = request.url.path
        if not path.startswith("/api/"):
            return await call_next(request)
        from starlette.concurrency import run_in_threadpool
        tok = request.cookies.get(COOKIE)
        try:
            resp = await call_next(request)
        except Exception as e:  # noqa: BLE001  – kutilmagan xato: yozamiz va 500 qaytaramiz
            err = "".join(traceback.format_exception(type(e), e, e.__traceback__))[-1500:]
            await run_in_threadpool(record, path, request.method, 500, tok, err)
            return JSONResponse({"detail": "Serverda kutilmagan xato. Administrator xabardor qilindi."}, status_code=500)
        try:
            await run_in_threadpool(record, path, request.method, resp.status_code, tok,
                                    None if resp.status_code < 500 else f"HTTP {resp.status_code}")
            maybe_run(app)
        except Exception:  # noqa: BLE001
            pass
        return resp

    # ---------- tizim holati
    @app.get("/api/sa/holat", tags=["Super admin"])
    def holat(yangila: int = 0, u=Depends(role("admin")), con=Depends(scon)):
        items = run_checks(app, con) if yangila or not con.execute("SELECT 1 FROM sa_holat LIMIT 1").fetchone() else stored(con)
        tarix = [dict(r) for r in con.execute("SELECT * FROM sa_tarix ORDER BY id DESC LIMIT 30")]
        xatolar = [dict(r) for r in con.execute("SELECT id, ts, yol, metod, status, rol, xato FROM sa_xato ORDER BY id DESC LIMIT 40")]
        for x in xatolar:
            x["bolim"] = bolim_of(x["yol"])
            x["yol"] = _norm_path(x["yol"])
            x["xato"] = ((x["xato"] or "").strip().splitlines() or [""])[-1][:300]
        return {"items": items, "summary": summary(items), "tarix": tarix, "xatolar": xatolar,
                "adminlar": [{"name": c["full_name"] or c["login"]} for c in admin_chats(con)],
                "bot": bool(db.get_setting(con, "tg_token", "")), "tg_ogoh": db.get_setting(con, "sa_tg_ogoh", "1") == "1",
                "ishlayapti": int(time.time() - _STATE["started"]), "python": sys.version.split()[0],
                "oxirgi": max([i.get("tekshirildi") or "" for i in items] or [""])}

    @app.get("/api/sa/holat/qisqa", tags=["Super admin"])
    def holat_qisqa(u=Depends(role("admin")), con=Depends(scon)):
        maybe_run(app)
        return summary(stored(con))

    @app.post("/api/sa/holat/ai", tags=["Super admin"])
    def holat_ai(body: dict = Body(...), u=Depends(role("admin")), con=Depends(scon)):
        """Brauzerdan qilingan AI tekshiruvi natijasi (AI so‘rovlari brauzerdan yuboriladi)."""
        db.set_setting(con, "sa_ai_brauzer", json.dumps({"ok": bool(body.get("ok")), "xato": str(body.get("xato", ""))[:300],
                                                         "ms": body.get("ms"), "ts": now()}, ensure_ascii=False))
        con.commit()
        return {"items": run_checks(app, con)}

    @app.post("/api/sa/holat/sinov", tags=["Super admin"])
    def holat_sinov(u=Depends(role("admin")), con=Depends(scon)):
        chats = admin_chats(con)
        if not db.get_setting(con, "tg_token", ""):
            raise HTTPException(400, "Telegram bot hali sozlanmagan")
        if not chats:
            raise HTTPException(400, "Hech bir super admin Telegram botga ulanmagan (✈ Telegram bot → Hisobni ulash)")
        n = _notify_admins(con, "✅ <b>RaqamEtika · sinov xabari</b>\nTizim holati ogohlantirishlari shu chatga keladi.")
        return {"yuborildi": n, "jami": len(chats)}

    @app.put("/api/sa/holat/sozlama", tags=["Super admin"])
    def holat_sozlama(body: dict = Body(...), u=Depends(role("admin")), con=Depends(scon)):
        if "tg_ogoh" in body:
            db.set_setting(con, "sa_tg_ogoh", "1" if body["tg_ogoh"] else "0")
        con.commit()
        return {"ok": True}

    @app.get("/api/v1/sa/cron", tags=["Super admin"])
    def holat_cron(k: str = "", con=Depends(scon)):
        sec = db.get_setting(con, "sa_cron", "")
        if not sec:
            return JSONResponse({"detail": "sozlanmagan"}, status_code=404)
        if not k or k != sec:
            return JSONResponse({"detail": "kalit noto‘g‘ri"}, status_code=403)
        items = run_checks(app, con)
        return {"ok": True, "summary": summary(items)}

    @app.get("/api/sa/cron-url", tags=["Super admin"])
    def cron_url(request: Request, u=Depends(role("admin")), con=Depends(scon)):
        sec = db.get_setting(con, "sa_cron", "")
        if not sec:
            sec = hashlib.sha256(os.urandom(32)).hexdigest()[:24]
            db.set_setting(con, "sa_cron", sec)
            con.commit()
        base = (db.get_setting(con, "public_url", "") or str(request.base_url)).rstrip("/")
        return {"url": f"{base}/api/v1/sa/cron?k={sec}"}

    # ---------- statistika
    @app.get("/api/sa/statistika", tags=["Super admin"])
    def statistika(kun: int = 30, u=Depends(role("admin")), con=Depends(scon)):
        return usage_stats(con, max(7, min(kun, 90)))

    # ---------- rollar va ruxsatlar
    @app.get("/api/sa/rollar", tags=["Super admin"])
    def rollar(u=Depends(role("admin")), con=Depends(scon)):
        real = _real_users_sql(con)
        ucols = _cols(con, "users")
        fac = "u.faculty_id" if "faculty_id" in ucols else "NULL"
        users = [dict(r) for r in con.execute(f"""SELECT u.id, u.login, u.full_name, u.role, u.active, {fac} faculty_id, f.name fakultet
                     FROM users u LEFT JOIN faculties f ON f.id={fac} WHERE u.role!='talaba'{real}
                     ORDER BY CASE u.role WHEN 'admin' THEN 0 WHEN 'rahbariyat' THEN 1 ELSE 2 END, u.full_name, u.login""")]
        subs = {}
        facs = {r["id"]: r["name"] for r in con.execute("SELECT id, name FROM faculties")}
        for t in ("kt_rol", "sa_rol"):
            for r in con.execute(f"SELECT user_id, rol, faculty_id FROM {t}"):
                if r["rol"] in SUBROLES:
                    subs.setdefault(r["user_id"], []).append({"rol": r["rol"], "faculty_id": r["faculty_id"],
                                                              "fakultet": facs.get(r["faculty_id"])})
        d30 = (datetime.now(timezone.utc).date() - timedelta(days=29)).isoformat()
        act = {r["user_id"]: dict(r) for r in con.execute(
            "SELECT user_id, SUM(soni) s, MAX(kun) oxirgi FROM sa_faollik WHERE kun>=? GROUP BY user_id", (d30,))}
        tg = set()
        if _has_table(con, "tg_links"):
            tg = {r["user_id"] for r in con.execute("SELECT user_id FROM tg_links")}
        for x in users:
            x["qoshimcha"] = subs.get(x["id"], [])
            a = act.get(x["id"]) or {}
            x["faollik"] = a.get("s", 0)
            x["oxirgi"] = a.get("oxirgi")
            x["telegram"] = x["id"] in tg
        nt = con.execute(f"SELECT COUNT(*) c FROM users u WHERE u.role='talaba'{real}").fetchone()["c"]
        return {"users": users, "talabalar": nt, "fakultetlar": [{"id": k, "name": v} for k, v in sorted(facs.items(), key=lambda x: x[1] or "")],
                "subroles": {k: {kk: v[kk] for kk in ("nomi", "asos", "fakultet", "ruxsat")} for k, v in SUBROLES.items()},
                "rol_nomlari": ROLE_N, "men": u["id"]}

    @app.get("/api/sa/rollar/{uid}", tags=["Super admin"])
    def rol_user(uid: int, u=Depends(role("admin")), con=Depends(scon)):
        x = con.execute("SELECT id, login, full_name, role, active FROM users WHERE id=?", (uid,)).fetchone()
        if not x:
            raise HTTPException(404, "Foydalanuvchi topilmadi")
        jr = []
        if _has_table(con, "audit_log"):
            jr = [dict(r) for r in con.execute("""SELECT ts, action, login FROM audit_log WHERE user_id=? ORDER BY id DESC LIMIT 12""", (uid,))]
        return {**dict(x), "qoshimcha": sub_roles(con, uid), "faollik": user_activity(con, uid), "jurnal": jr}

    @app.put("/api/sa/rollar/{uid}/asosiy", tags=["Super admin"])
    def set_base(uid: int, request: Request, body: dict = Body(...), u=Depends(role("admin")), con=Depends(scon)):
        new = str(body.get("role", ""))
        if new not in ("oqituvchi", "rahbariyat", "admin"):
            raise HTTPException(400, "Xodimga faqat O‘qituvchi, Rahbariyat yoki Super admin roli beriladi")
        x = con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if not x:
            raise HTTPException(404, "Foydalanuvchi topilmadi")
        if x["role"] == "talaba":
            raise HTTPException(400, "Talaba hisobining rolini bu yerda o‘zgartirib bo‘lmaydi")
        if x["role"] == new:
            return {"ok": True}
        if x["role"] == "admin":
            if uid == u["id"]:
                raise HTTPException(400, "O‘zingizning super admin rolingizni olib tashlay olmaysiz")
            n = con.execute(f"SELECT COUNT(*) c FROM users u WHERE u.role='admin' AND u.active=1{_real_users_sql(con)}").fetchone()["c"]
            if n <= 1:
                raise HTTPException(400, "Kamida bitta super admin qolishi kerak")
        con.execute("UPDATE users SET role=? WHERE id=?", (new, uid))
        # yangi rolga mos kelmaydigan qo‘shimcha rollar olib tashlanadi
        for k, v in SUBROLES.items():
            if new not in v["asos"]:
                con.execute(f"DELETE FROM {v['jadval']} WHERE user_id=? AND rol=?", (uid, k))
        con.execute("DELETE FROM sessions WHERE user_id=?", (uid,))  # yangi rol bilan qayta kiradi
        con.commit()
        _ROLE_CACHE.clear()
        SEC.audit(con, u, "sa_rol_ozgardi", {"user_id": uid, "login": x["login"], "eski": x["role"], "yangi": new}, ip(request))
        return {"ok": True}

    @app.post("/api/sa/rollar/{uid}/qoshimcha", tags=["Super admin"])
    def add_sub(uid: int, request: Request, body: dict = Body(...), u=Depends(role("admin")), con=Depends(scon)):
        rol = str(body.get("rol", ""))
        if rol not in SUBROLES:
            raise HTTPException(400, "Rol noto‘g‘ri")
        S = SUBROLES[rol]
        x = con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if not x:
            raise HTTPException(404, "Foydalanuvchi topilmadi")
        if x["role"] not in S["asos"]:
            raise HTTPException(400, f"«{S['nomi']}» roli faqat " + ", ".join(ROLE_N[r] for r in S["asos"]) + " hisobiga beriladi")
        fid = body.get("faculty_id")
        if S["fakultet"]:
            if not fid or not con.execute("SELECT 1 FROM faculties WHERE id=?", (fid,)).fetchone():
                raise HTTPException(400, "Fakultetni tanlang")
        else:
            fid = None
        con.execute(f"""INSERT INTO {S['jadval']}(user_id,rol,faculty_id,added_by,at) VALUES(?,?,?,?,?)
                        ON CONFLICT(user_id,rol) DO UPDATE SET faculty_id=excluded.faculty_id""", (uid, rol, fid, u["id"], now()))
        con.commit()
        _ROLE_CACHE.clear()
        SEC.audit(con, u, "sa_rol_berildi", {"user_id": uid, "login": x["login"], "rol": rol, "fakultet": fid}, ip(request))
        return {"ok": True}

    @app.delete("/api/sa/rollar/{uid}/qoshimcha/{rol}", tags=["Super admin"])
    def del_sub(uid: int, rol: str, request: Request, u=Depends(role("admin")), con=Depends(scon)):
        if rol not in SUBROLES:
            raise HTTPException(400, "Rol noto‘g‘ri")
        con.execute(f"DELETE FROM {SUBROLES[rol]['jadval']} WHERE user_id=? AND rol=?", (uid, rol))
        con.commit()
        _ROLE_CACHE.clear()
        SEC.audit(con, u, "sa_rol_olindi", {"user_id": uid, "rol": rol}, ip(request))
        return {"ok": True}

    @app.put("/api/sa/rollar/{uid}/faol", tags=["Super admin"])
    def set_active(uid: int, request: Request, body: dict = Body(...), u=Depends(role("admin")), con=Depends(scon)):
        if uid == u["id"]:
            raise HTTPException(400, "O‘z hisobingizni bloklay olmaysiz")
        x = con.execute("SELECT login, role FROM users WHERE id=?", (uid,)).fetchone()
        if not x:
            raise HTTPException(404, "Foydalanuvchi topilmadi")
        on = 1 if body.get("active") else 0
        if not on and x["role"] == "admin":
            n = con.execute(f"SELECT COUNT(*) c FROM users u WHERE u.role='admin' AND u.active=1{_real_users_sql(con)}").fetchone()["c"]
            if n <= 1:
                raise HTTPException(400, "Kamida bitta faol super admin qolishi kerak")
        con.execute("UPDATE users SET active=? WHERE id=?", (on, uid))
        if not on:
            con.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
        con.commit()
        SEC.audit(con, u, "sa_faollik_ozgardi", {"user_id": uid, "login": x["login"], "active": on}, ip(request))
        return {"ok": True}

    # Boshqa modullar foydalanishi uchun
    M.SA_HAS_SUBROLE = has_subrole

"""Xavfsizlik (T8): parol xeshlash, sessiyalar, psevdonimlashtirish, harakatlar jurnali."""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone

from . import config
from .db import now

ITER = 200_000


def hash_password(pw: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), ITER)
    return f"pbkdf2_sha256${ITER}${salt}${dk.hex()}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        _, it, salt, h = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), int(it))
        return hmac.compare_digest(dk.hex(), h)
    except Exception:
        return False


def password_ok(pw: str) -> str | None:
    if len(pw) < 8:
        return "Parol kamida 8 belgidan iborat bo‘lishi kerak"
    if pw.isalpha() or pw.isdigit():
        return "Parolda harf va raqam bo‘lishi kerak"
    return None


def _secret(con) -> bytes:
    r = con.execute("SELECT value FROM settings WHERE key='pseudo_secret'").fetchone()
    if r:
        return bytes.fromhex(r["value"])
    s = secrets.token_hex(32)
    con.execute("INSERT INTO settings(key,value) VALUES('pseudo_secret',?)", (s,))
    con.commit()
    return bytes.fromhex(s)


def pseudonym(con, external_id: str) -> str:
    """Talaba raqamidan qaytarib bo‘lmaydigan psevdonim (T4)."""
    ext = str(external_id).strip().upper()
    d = hmac.new(_secret(con), ext.encode(), hashlib.sha256).hexdigest()
    return "T-" + d[:10].upper()


def new_session(con, user_id: int, origin: int | None = None) -> str:
    """origin – super admin boshqa rolni sinab ko‘rayotgan bo‘lsa, uning asl hisobi (qaytish uchun)."""
    tok = secrets.token_urlsafe(32)
    exp = (datetime.now(timezone.utc) + timedelta(hours=config.SESSION_HOURS)).replace(microsecond=0).isoformat()
    con.execute("DELETE FROM sessions WHERE expires_at < ?", (now(),))
    con.execute("INSERT INTO sessions(token,user_id,expires_at,origin) VALUES(?,?,?,?)",
                (hashlib.sha256(tok.encode()).hexdigest(), user_id, exp, origin))
    con.commit()
    return tok


def session_user(con, tok: str | None):
    if not tok:
        return None
    h = hashlib.sha256(tok.encode()).hexdigest()
    r = con.execute("""SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id
                       WHERE s.token=? AND s.expires_at>? AND u.active=1""", (h, now())).fetchone()
    return r


def session_origin(con, tok: str | None):
    """Sinov rejimidagi sessiya uchun asl super admin hisobi (faol va hali ham admin bo‘lsa)."""
    if not tok:
        return None
    r = con.execute("SELECT origin FROM sessions WHERE token=? AND expires_at>?", (hashlib.sha256(tok.encode()).hexdigest(), now())).fetchone()
    if not r or not r["origin"]:
        return None
    return con.execute("SELECT * FROM users WHERE id=? AND role='admin' AND active=1", (r["origin"],)).fetchone()


def end_session(con, tok: str | None):
    if tok:
        con.execute("DELETE FROM sessions WHERE token=?", (hashlib.sha256(tok.encode()).hexdigest(),))
        con.commit()


def hash_key(k: str) -> str:
    return hashlib.sha256(k.encode()).hexdigest()


def audit(con, user, action: str, details=None, ip: str | None = None):
    con.execute("INSERT INTO audit_log(ts,user_id,login,role,action,details,ip) VALUES(?,?,?,?,?,?,?)",
                (now(), user["id"] if user else None, user["login"] if user else None,
                 user["role"] if user else None, action,
                 json.dumps(details, ensure_ascii=False) if details is not None else None, ip))
    con.commit()

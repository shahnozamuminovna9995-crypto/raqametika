"""RaqamEtika – FastAPI ilovasi (REST API + veb-interfeys).

Ishga tushirish:  python -m app   (yoki ishga_tushirish.bat)
API hujjatlari:   http://127.0.0.1:8000/docs
"""
from __future__ import annotations

import base64
import io
import json
import re
import secrets
from contextlib import asynccontextmanager
import time
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__, analytics as A, config, db, demo, importer, instruments as INS
try:  # rahbariyat hisoblari faqat o‘rnatilgan nusxada (ochiq repoda yo‘q)
    from . import rahbar_hisoblari as RH
except ImportError:
    RH = None
from . import tavsiya as TV
from . import hujjat as HJ
from . import sorov_hisobot as SH
from . import etika_model as EM, diag_tahlil as DT2
from . import fantest as FT, roster as RS, sorovnoma as SV, jadval as JD, xodimlar as XD, i18n as L, rei as R, reports as REP, security as SEC, stats as S
from fastapi.exceptions import HTTPException as _HE
from starlette.exceptions import HTTPException as StarletteHTTPException

STATIC = Path(__file__).parent / "static"
COOKIE = "re_session"

@asynccontextmanager
async def lifespan(_app):
    _startup()
    yield


app = FastAPI(title="RaqamEtika API", version=__version__, lifespan=lifespan,
              description="O‘quv jarayonida raqamli etika tamoyillarini joriy etish uchun tahliliy platforma. "
                          "Barcha agregatlar etik filtrdan (rozilik, n ≥ 10) o‘tadi.")

CONSTRAINTS = [
    ("T1", "Maqsad aniqligi", "Har bir indikator nima uchun yig‘ilishi interfeysda ko‘rsatiladi"),
    ("T2", "Ongli rozilik", "Rozilik moduli; rozilikni istalgan vaqtda qaytarib olish"),
    ("T3", "Minimallashtirish", "Faqat zarur indikatorlar yig‘iladi; yozishmalar matni tahlil qilinmaydi"),
    ("T4", "Anonimlashtirish", "Rahbariyat hisobotlari anonim; n < 10 guruhlar yashiriladi"),
    ("T5", "Shaffoflik", "Talaba o‘z ko‘rsatkichlari va hisoblash usulini ko‘radi"),
    ("T6", "Inson nazorati", "Platforma faqat tavsiya beradi, qarorni inson qabul qiladi"),
    ("T7", "Xolislik auditi", "Guruhlar kesimida tizimli farqlar tekshiriladi"),
    ("T8", "Xavfsizlik va hisobdorlik", "Rolga asoslangan kirish, harakatlar jurnali, saqlash muddati"),
]

CONSENT_TEXT = (
    "Men «RaqamEtika» platformasi raqamli etika bo‘yicha bilim testi, o‘zini o‘zi baholash so‘rovnomasi va "
    "LMS dan olinadigan umumlashtirilgan ko‘rsatkichlarimni (2FA dan foydalanish, o‘xshashlik me’yoridan oshmagan "
    "ishlar ulushi, SI ishtiroki e’tirof etilgan ishlar ulushi, tasdiqlangan muloqot qoidabuzarliklari soni) "
    "faqat ta’limiy maqsadda – raqamli etika indeksini hisoblash va menga tavsiyalar berish uchun qayta ishlashiga "
    "roziman. Mening ismim hisobotlarda ko‘rsatilmaydi; o‘qituvchi va rahbariyat faqat kamida 10 nafar talabadan "
    "iborat guruhlarning umumlashtirilgan natijalarini ko‘radi. Yozishmalarim matni tahlil qilinmaydi. "
    "Natijalar asosida avtomatik intizomiy chora qo‘llanilmaydi. Roziligimni istalgan vaqtda qaytarib olishim "
    "va ma’lumotlarimni o‘chirishni so‘rashim mumkin (“Shaxsga doir ma’lumotlar to‘g‘risida”gi Qonun).")


# ------------------------------------------------------------------ infratuzilma
def _startup():
    con = db.connect()
    db.init(con)
    if config.AUTO_DEMO and con.execute("SELECT COUNT(*) c FROM users").fetchone()["c"] == 0:
        demo.load(con)
    elif con.execute("SELECT COUNT(*) c FROM users WHERE role='admin'").fetchone()["c"] == 0:
        con.execute("INSERT INTO users(login,password_hash,role,full_name,created_at) VALUES(?,?,?,?,?)",
                    ("admin", SEC.hash_password(config.ADMIN_PASSWORD or "Admin2026"), "admin", "Tizim administratori", db.now()))
        con.commit()
    if RH:
        RH.ensure(con)
    if not config.AUTO_DEMO and not con.execute("SELECT 1 FROM periods").fetchone():
        # haqiqiy rejim: joriy o‘quv yili uchun boshlang‘ich o‘lchov davri (panellar bo‘sh xato bermasligi uchun)
        n_ = _dt.now()
        y = n_.year if n_.month >= 9 else n_.year - 1
        con.execute("INSERT INTO periods(name,kind,start_date,created_at) VALUES(?,?,?,?)",
                    (f"{y}-{y + 1} o‘quv yili, boshlang‘ich o‘lchov", "boshlangich", f"{y}-09-01", db.now()))
        con.commit()
    try:
        JD.sync_teacher_groups(con)  # o‘qituvchi – HEMIS dars jadvalidagi guruhlari
    except Exception:
        pass
    con.close()


def get_lang(request: Request) -> str:
    return L.norm_lang(request.headers.get("x-lang") or request.query_params.get("lang"))


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    lang = L.norm_lang(request.headers.get("x-lang") or request.query_params.get("lang"))
    return JSONResponse({"detail": L.tr_error(exc.detail, lang)}, status_code=exc.status_code,
                        headers=getattr(exc, "headers", None))


def get_con():
    con = db.connect()
    try:
        yield con
    finally:
        con.close()


@app.middleware("http")
async def security_headers(request: Request, call_next):
    # CSRF himoyasi: API ga o‘zgartiruvchi so‘rovlar faqat ilova interfeysidan (maxsus sarlavha bilan)
    if (request.url.path.startswith("/api/") and not request.url.path.startswith("/api/v1/")
            and request.method in ("POST", "PUT", "PATCH", "DELETE")
            and request.headers.get("x-re") != "1"):
        return JSONResponse({"detail": L.tr_error("So‘rov rad etildi (CSRF himoyasi)", L.norm_lang(request.headers.get("x-lang")))}, status_code=403)
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    if not request.url.path.startswith(("/docs", "/redoc", "/openapi")):
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; "
            "frame-ancestors 'none'")
    if request.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


def ip(request: Request) -> str:
    return request.client.host if request.client else "-"


def current_user(request: Request, con=Depends(get_con)):
    u = SEC.session_user(con, request.cookies.get(COOKIE))
    if not u:
        raise HTTPException(401, "Tizimga kiring")
    return u


def role(*roles):
    def dep(u=Depends(current_user)):
        if u["role"] not in roles:
            raise HTTPException(403, "Sizning rolingiz uchun ruxsat yo‘q (T8)")
        return u
    return dep


def latest_period(con, period_id: Optional[int]):
    if period_id:
        p = con.execute("SELECT * FROM periods WHERE id=?", (period_id,)).fetchone()
    else:
        p = con.execute("SELECT * FROM periods ORDER BY id DESC LIMIT 1").fetchone()
    if not p:
        raise HTTPException(404, "O‘lchov davri topilmadi. Administrator davr yaratishi kerak.")
    return p


def is_demo(con) -> bool:
    return db.get_setting(con, "demo", "0") == "1"


# ------------------------------------------------------------------ umumiy
@app.get("/api/meta", tags=["Umumiy"])
def meta(con=Depends(get_con), lang: str = Depends(get_lang)):
    return {
        "version": __version__, "demo": is_demo(con),
        "institution": db.get_setting(con, "institution"),
        "lang": lang, "principles": L.principles(lang),
        "indicators": L.indicators(lang),
        "sources": L.sources(lang),
        "weights": db.weights(con), "levels": {"yuqori": R.HIGH, "orta": R.MID},
        "min_group_n": A.min_n(con), "signal_threshold": float(db.get_setting(con, "signal_threshold", "0.5")),
        "constraints": L.constraints(CONSTRAINTS, lang),
        "consent_text": L.consent_text(CONSENT_TEXT, lang), "consent_version": db.get_setting(con, "consent_version"),
        "periods": [dict(p) for p in con.execute("SELECT id,name,kind,start_date FROM periods ORDER BY id")],
    }


class LoginIn(BaseModel):
    login: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


_fails: dict[str, list[float]] = {}


@app.post("/api/auth/login", tags=["Autentifikatsiya"])
def login(body: LoginIn, request: Request, response: Response, con=Depends(get_con)):
    key = body.login.lower()
    recent = [t for t in _fails.get(key, []) if time.time() - t < 300]
    if len(recent) >= 5:
        raise HTTPException(429, "Juda ko‘p noto‘g‘ri urinish. 5 daqiqadan so‘ng qayta urinib ko‘ring.")
    u = con.execute("SELECT * FROM users WHERE lower(login)=?", (key,)).fetchone()
    if not u and re.fullmatch(r"\d{6,20}", body.login.strip()):
        # talaba o‘z Talaba ID (HEMIS) raqami bilan ham kira oladi: ID psevdonimga aylantirilib qidiriladi
        u = con.execute("""SELECT u.* FROM users u JOIN students s ON s.id=u.student_id WHERE s.pseudonym=?""",
                        (importer.pseudonym(con, body.login.strip()),)).fetchone() or \
            con.execute("""SELECT u.* FROM users u JOIN staff s ON s.id=u.staff_id WHERE s.pseudonym=?""",
                        (importer.pseudonym(con, "X:" + body.login.strip()),)).fetchone()
    if u and not u["active"] and u["self_reg"] and SEC.verify_password(body.password, u["password_hash"]):
        # avval tasdiq kutib qolgan hisoblar: endi admin ruxsati talab qilinmaydi
        con.execute("UPDATE users SET active=1, self_reg=0 WHERE id=?", (u["id"],)); con.commit()
        u = con.execute("SELECT * FROM users WHERE id=?", (u["id"],)).fetchone()
    if u and not u["active"]:
        if u["blocked_reason"] and SEC.verify_password(body.password, u["password_hash"]):
            SEC.audit(con, None, "kirish_rad_etildi", {"login": body.login, "sabab": "bloklangan"}, ip(request))
            raise HTTPException(403, "Hisobingiz bloklangan: " + u["blocked_reason"] + ". Dekanat yoki administratorga murojaat qiling.")
        u = None
    if not u or not SEC.verify_password(body.password, u["password_hash"]):
        _fails[key] = recent + [time.time()]
        SEC.audit(con, None, "kirish_rad_etildi", {"login": body.login}, ip(request))
        raise HTTPException(401, "Login yoki parol noto‘g‘ri")
    _fails.pop(key, None)
    tok = SEC.new_session(con, u["id"])
    response.set_cookie(COOKIE, tok, httponly=True, samesite="strict", max_age=config.SESSION_HOURS * 3600)
    SEC.audit(con, u, "kirish", None, ip(request))
    return {"ok": True, "role": u["role"]}


@app.post("/api/auth/logout", tags=["Autentifikatsiya"])
def logout(request: Request, response: Response, con=Depends(get_con)):
    u = SEC.session_user(con, request.cookies.get(COOKIE))
    SEC.end_session(con, request.cookies.get(COOKIE))
    if u:
        SEC.audit(con, u, "chiqish", None, ip(request))
    response.delete_cookie(COOKIE)
    return {"ok": True}


@app.get("/api/me", tags=["Autentifikatsiya"])
def me(request: Request, u=Depends(current_user), con=Depends(get_con)):
    out = {"id": u["id"], "login": u["login"], "role": u["role"], "full_name": u["full_name"]}
    org = SEC.session_origin(con, request.cookies.get(COOKIE))
    if org:
        out["acting"] = {"name": org["full_name"] or org["login"], "role": u["role"]}
    if u["role"] == "admin" or org:
        out["can_act"] = ["talaba", "oqituvchi", "rahbariyat"]
    if u["role"] == "talaba":
        out["consent"] = A.consent_map(con).get(u["student_id"], False) if u["student_id"] else False
        out["linked"] = bool(u["student_id"])
    if u["role"] == "oqituvchi":
        out["groups"] = [dict(r) for r in con.execute(
            "SELECT g.id,g.name FROM teacher_groups t JOIN groups_ g ON g.id=t.group_id WHERE t.user_id=? ORDER BY g.name", (u["id"],))]
    return out


SANDBOX = {"talaba": "Talaba rejimi", "oqituvchi": "O‘qituvchi rejimi", "rahbariyat": "Rahbariyat rejimi"}


def _sandbox(con, admin, r: str):
    """Super adminning doimiy rol hisobi (har rol uchun bittadan). Talaba va o‘qituvchi «SUPER ADMIN» guruhiga biriktiriladi,
    shunda super admin test topshirish, so‘rovnomadan o‘tish va so‘rovnoma yuborishni har bir rol ko‘zi bilan bajaradi."""
    u = con.execute("SELECT * FROM users WHERE sandbox_of=? AND role=?", (admin["id"], r)).fetchone()
    gname = "SUPER ADMIN (rol rejimi)"
    g = con.execute("SELECT id FROM groups_ WHERE name=?", (gname,)).fetchone()
    gid = g["id"] if g else con.execute("INSERT INTO groups_(name,direction,course) VALUES(?,?,?)", (gname, "Rol rejimi", 1)).lastrowid
    if not u:
        name = f"{SANDBOX[r]} ({admin['full_name'] or admin['login']})"
        sid = importer.ensure_student(con, f"sinov-{admin['id']}", gid) if r == "talaba" else None
        if sid:
            con.execute("INSERT OR IGNORE INTO roster(student_id,full_name,course,imported_at) VALUES(?,?,?,?)", (sid, name, 1, db.now()))
        uid = con.execute("""INSERT INTO users(login,password_hash,role,full_name,student_id,active,created_at,sandbox_of)
                             VALUES(?,?,?,?,?,1,?,?)""", (f"sinov_{r}_{admin['id']}", SEC.hash_password(secrets.token_urlsafe(24)), r, name,
                                                         sid, db.now(), admin["id"])).lastrowid
        u = con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if r == "oqituvchi":
        con.execute("INSERT OR IGNORE INTO teacher_groups(user_id,group_id) VALUES(?,?)", (u["id"], gid))
    con.commit()
    return u


class ActIn(BaseModel):
    role: str


@app.post("/api/auth/act-as", tags=["Autentifikatsiya"])
def act_as(b: ActIn, request: Request, response: Response, u=Depends(current_user), con=Depends(get_con)):
    """Super admin bir bosishda talaba, o‘qituvchi yoki rahbariyat rolida ishlaydi; «admin» – super admin rejimiga qaytish."""
    tok = request.cookies.get(COOKIE)
    org = SEC.session_origin(con, tok) or (u if u["role"] == "admin" else None)
    if not org:
        raise HTTPException(403, "Bu imkoniyat faqat super administrator uchun")
    if b.role == "admin":
        target, origin = org, None
    elif b.role in SANDBOX:
        for r_ in SANDBOX:  # uchala rol hisobi birga tayyorlanadi: o‘qituvchi rejimida yuborilgan so‘rovnoma talaba rejimiga darhol keladi
            _sandbox(con, org, r_)
        target, origin = _sandbox(con, org, b.role), org["id"]
    else:
        raise HTTPException(400, "Noto‘g‘ri rol")
    SEC.end_session(con, tok)
    new = SEC.new_session(con, target["id"], origin)
    response.set_cookie(COOKIE, new, httponly=True, samesite="strict", max_age=config.SESSION_HOURS * 3600)
    SEC.audit(con, org, "rol_rejimi", {"rol": b.role}, ip(request))
    return {"ok": True, "role": target["role"]}


class PwIn(BaseModel):
    old: str
    new: str


@app.post("/api/me/password", tags=["Autentifikatsiya"])
def change_pw(body: PwIn, request: Request, u=Depends(current_user), con=Depends(get_con)):
    if not SEC.verify_password(body.old, u["password_hash"]):
        raise HTTPException(400, "Joriy parol noto‘g‘ri")
    err = SEC.password_ok(body.new)
    if err:
        raise HTTPException(400, err)
    con.execute("UPDATE users SET password_hash=? WHERE id=?", (SEC.hash_password(body.new), u["id"]))
    con.commit()
    SEC.audit(con, u, "parol_ozgartirildi", None, ip(request))
    return {"ok": True}


# ------------------------------------------------------------------ ro'yxatdan o'tish
class RegisterIn(BaseModel):
    role: str
    full_name: str = Field(min_length=3, max_length=120)
    login: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_.\-]+$")
    password: str = Field(min_length=1, max_length=128)
    student_number: Optional[str] = Field(default=None, max_length=40)
    group: Optional[str] = Field(default=None, max_length=60)
    note: Optional[str] = Field(default=None, max_length=300)
    faculty: Optional[str] = Field(default=None, max_length=120)
    kafedra: Optional[str] = Field(default=None, max_length=120)
    staff_number: Optional[str] = Field(default=None, max_length=40)


_reg_hits: dict[str, list[float]] = {}


@app.get("/api/auth/register-info", tags=["Autentifikatsiya"])
def register_info(con=Depends(get_con)):
    return {"open": db.get_setting(con, "registration_open", "1") == "1",
            "roster": con.execute("SELECT COUNT(*) c FROM roster").fetchone()["c"] > 0,
            "staff": con.execute("SELECT COUNT(*) c FROM staff").fetchone()["c"] > 0,
            "groups": [r["name"] for r in con.execute("SELECT name FROM groups_ ORDER BY name")],
            "faculties": [r["name"] for r in con.execute("SELECT name FROM faculties ORDER BY name")],
            "kafedras": [r["kafedra"] for r in con.execute("SELECT DISTINCT kafedra FROM users WHERE kafedra IS NOT NULL AND kafedra<>'' ORDER BY kafedra")]}


@app.post("/api/auth/register", tags=["Autentifikatsiya"])
def register(body: RegisterIn, request: Request, con=Depends(get_con)):
    if db.get_setting(con, "registration_open", "1") != "1":
        raise HTTPException(403, "Ro‘yxatdan o‘tish hozircha yopiq. Administratorga murojaat qiling.")
    who = ip(request)
    recent = [t for t in _reg_hits.get(who, []) if time.time() - t < 600]
    if len(recent) >= 60:  # kompyuter sinfida bir qurilmadan ko‘p talaba ketma-ket ro‘yxatdan o‘tishi mumkin
        raise HTTPException(429, "Juda ko‘p urinish. 10 daqiqadan so‘ng qayta urinib ko‘ring.")
    _reg_hits[who] = recent + [time.time()]
    if body.role not in ("talaba", "oqituvchi", "rahbariyat"):
        raise HTTPException(400, "Faqat talaba, o‘qituvchi yoki rahbariyat sifatida ro‘yxatdan o‘tish mumkin")
    err = SEC.password_ok(body.password)
    if err:
        raise HTTPException(400, err)
    if con.execute("SELECT 1 FROM users WHERE lower(login)=?", (body.login.lower(),)).fetchone():
        raise HTTPException(400, "Bunday login mavjud")
    sid = None
    if body.role == "talaba":
        if not (body.student_number or "").strip():
            raise HTTPException(400, "Talaba uchun talaba raqami (ID) kerak – u psevdonimga aylantiriladi")
        if con.execute("SELECT 1 FROM removed_people WHERE pseudonym=?", (importer.pseudonym(con, body.student_number.strip()),)).fetchone():
            raise HTTPException(403, "Bu Talaba ID tizimdan chiqarilgan. Dekanatga murojaat qiling.")
        if con.execute("SELECT COUNT(*) c FROM roster").fetchone()["c"]:
            # talabalar ro‘yxati yuklangan: ID ro‘yxatda bo‘lishi shart, ism va guruh ro‘yxatdan olinadi
            rr = RS.find(con, body.student_number)
            if not rr:
                raise HTTPException(400, "Bu Talaba ID universitet ro‘yxatida topilmadi. ID ni tekshiring yoki dekanatga murojaat qiling.")
            if rr["blocked"]:
                raise HTTPException(403, "Bu Talaba ID bo‘yicha faollik cheklangan" + (f": {rr['block_reason']}" if rr["block_reason"] else "") + ". Dekanatga murojaat qiling.")
            sid = rr["sid"]
            body.full_name = rr["full_name"]
        else:
            groups = [r["name"] for r in con.execute("SELECT name FROM groups_")]
            if groups and body.group not in groups:
                raise HTTPException(400, "Guruhni ro‘yxatdan tanlang")
            gid = importer.get_or_create(con, "groups_", body.group) if body.group else None
            sid = importer.ensure_student(con, body.student_number.strip(), gid)
        if con.execute("SELECT 1 FROM users WHERE student_id=?", (sid,)).fetchone():
            raise HTTPException(400, "Bu talaba raqami bilan hisob allaqachon mavjud")
    fid, staff_id, position = None, None, None
    kafedra = (body.kafedra or "").strip() or None if body.role != "talaba" else None
    if body.role != "talaba" and (body.faculty or "").strip():
        f = con.execute("SELECT id FROM faculties WHERE name=?", (body.faculty.strip(),)).fetchone()
        fid = f["id"] if f else None
    if body.role != "talaba" and con.execute("SELECT COUNT(*) c FROM staff").fetchone()["c"]:
        # xodimlar ro‘yxati yuklangan: Xodim ID ro‘yxatda bo‘lishi shart, F.I.Sh., fakultet, kafedra, lavozim ro‘yxatdan olinadi
        st = XD.find(con, body.staff_number or "") if (body.staff_number or "").strip() else None
        if (body.staff_number or "").strip() and XD.removed(con, importer.pseudonym(con, "X:" + body.staff_number.strip())):
            raise HTTPException(403, "Bu Xodim ID tizimdan chiqarilgan (HEMIS’da faol emas). Kadrlar bo‘limiga murojaat qiling.")
        if st and st["blocked"]:
            raise HTTPException(403, "Bu Xodim ID bo‘yicha kirish to‘xtatilgan" + (f": {st['block_reason']}" if st["block_reason"] else "") + ". Kadrlar bo‘limiga murojaat qiling.")
        if not st:
            raise HTTPException(400, "Xodim ID universitet xodimlari ro‘yxatida topilmadi. ID ni tekshiring yoki kadrlar bo‘limiga murojaat qiling.")
        if con.execute("SELECT 1 FROM users WHERE staff_id=?", (st["id"],)).fetchone():
            raise HTTPException(400, "Bu Xodim ID bilan hisob allaqachon mavjud")
        staff_id, position, fid, kafedra = st["id"], st["position"], st["faculty_id"], st["kafedra"]
        body.full_name = st["full_name"]
    if body.role == "rahbariyat" and not staff_id:
        raise HTTPException(400, "Rahbariyat sifatida faqat xodimlar ro‘yxatidagi Xodim ID bilan ro‘yxatdan o‘tiladi.")
    # admin tasdig‘i kerak emas: ro‘yxat (talabalar / xodimlar) asosida darhol faol hisob ochiladi
    cur = con.execute("""INSERT INTO users(login,password_hash,role,full_name,student_id,active,created_at,self_reg,reg_note,faculty_id,kafedra,staff_id,position)
        VALUES(?,?,?,?,?,1,?,0,?,?,?,?,?)""", (body.login, SEC.hash_password(body.password), body.role, body.full_name.strip(),
                                         sid, db.now(), (body.note or "").strip() or None, fid, kafedra, staff_id, position))
    con.commit()
    if body.role == "oqituvchi":
        JD.sync_teacher_groups(con, cur.lastrowid)
    SEC.audit(con, None, "royxatdan_otish", {"login": body.login, "rol": body.role}, who)
    return {"ok": True, "pending": False, "id": cur.lastrowid}


class RegOpenIn(BaseModel):
    open: bool


# ------------------------------------------------------------------ talaba
def _student(u):
    if not u["student_id"]:
        raise HTTPException(400, "Hisobingiz talaba yozuviga bog‘lanmagan. Administratorga murojaat qiling.")
    return u["student_id"]


class ConsentIn(BaseModel):
    given: bool


@app.post("/api/student/consent", tags=["Talaba"])
def student_consent(body: ConsentIn, request: Request, u=Depends(role("talaba")), con=Depends(get_con)):
    sid = _student(u)
    con.execute("INSERT INTO consents(student_id,given,version,source,created_at) VALUES(?,?,?,?,?)",
                (sid, int(body.given), db.get_setting(con, "consent_version"), "platforma", db.now()))
    con.commit()
    SEC.audit(con, u, "rozilik_berildi" if body.given else "rozilik_qaytarib_olindi", None, ip(request))
    return {"ok": True, "consent": body.given}


@app.get("/api/student/overview", tags=["Talaba"])
def student_overview(period_id: Optional[int] = None, u=Depends(role("talaba")), con=Depends(get_con),
                     lang: str = Depends(get_lang)):
    inds = {d["code"]: d for d in L.indicators(lang)}
    sid = _student(u)
    consent = A.consent_map(con).get(sid, False)
    hist = con.execute("SELECT * FROM consents WHERE student_id=? ORDER BY id DESC LIMIT 10", (sid,)).fetchall()
    base = {"consent": consent, "consent_history": [dict(h) for h in hist]}
    if not consent:
        return {**base, "consent_required": True}
    meta_ = A.student_meta(con).get(sid, {})
    w = db.weights(con)
    mn = A.min_n(con)
    periods = []
    for p in con.execute("SELECT * FROM periods ORDER BY id"):
        vals = {r["indicator"]: r["value"] for r in con.execute(
            "SELECT indicator,value FROM measurements WHERE student_id=? AND period_id=?", (sid, p["id"]))}
        if not vals:
            continue
        res = R.compute(vals, w)
        detail = [{"code": i.code, "k": i.k, "source": i.source, "title": inds[i.code]["title"], "purpose": inds[i.code]["purpose"],
                   "raw": vals.get(i.code), "min": i.vmin, "max": i.vmax, "reverse": i.reverse,
                   "norm": R.normalize(vals[i.code], i) if vals.get(i.code) is not None else None}
                  for i in R.INDICATORS]
        grp = [r for r in A.analyze(con, p["id"])["records"] if r.get("group_id") == meta_.get("group_id")]
        gs = A.summarize(grp) if len(grp) >= mn else None
        periods.append({"period_id": p["id"], "period": p["name"], "kind": p["kind"], **res,
                        "detail": detail, "group": ({"n": gs["n"], "REI": gs["REI"], "I": gs["I"]} if gs else None)})
    recs = []
    if periods:
        last = periods[-1]
        order = sorted([(v, k) for k, v in enumerate(last["I"]) if v is not None])
        for v, k in order:
            if v < R.HIGH:
                recs.append({"k": k + 1, "value": v, "level": R.level(v), **L.recommendation(k + 1, lang)})
    return {**base, "group": meta_.get("gname"), "pseudonym": meta_.get("pseudonym"), "weights": w,
            "periods": periods, "recommendations": recs}


@app.get("/api/student/instruments", tags=["Talaba"])
def student_instruments(u=Depends(role("talaba")), con=Depends(get_con), lang: str = Depends(get_lang)):
    p = latest_period(con, None)
    return {"period": dict(p), "test": L.public_test(lang), "survey": L.survey(lang), "likert": L.likert(lang),
            "principles": L.principles(lang)}


class DiagIn(BaseModel):
    period_id: Optional[int] = None
    test: dict[str, list[int]]
    survey: dict[str, list[int]]


@app.post("/api/student/diagnostic", tags=["Talaba"])
def student_diagnostic(body: DiagIn, request: Request, u=Depends(role("talaba")), con=Depends(get_con)):
    sid = _student(u)
    if not A.consent_map(con).get(sid):
        raise HTTPException(403, "Natijalar saqlanishi uchun avval rozilik bering (T2)")
    p = latest_period(con, body.period_id)
    try:
        ts = INS.score_test(body.test)
        ss = INS.score_survey(body.survey)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if len(ts) != 5 or len(ss) != 5:
        raise HTTPException(400, "Barcha 5 tamoyil bo‘yicha javoblar kerak")
    with db.tx(con):
        for k in range(1, 6):
            for code, v in ((f"p{k}_test", ts[k]), (f"p{k}_sorov", ss[k])):
                con.execute("""INSERT INTO measurements(student_id,period_id,indicator,value,origin,created_at)
                    VALUES(?,?,?,?,?,?) ON CONFLICT(student_id,period_id,indicator)
                    DO UPDATE SET value=excluded.value, origin=excluded.origin, created_at=excluded.created_at""",
                            (sid, p["id"], code, v, "platforma", db.now()))
            for i, v in enumerate(body.survey[str(k)], 1):
                con.execute("INSERT OR REPLACE INTO survey_items VALUES(?,?,?,?,?)", (sid, p["id"], k, i, int(v)))
    SEC.audit(con, u, "diagnostika_topshirildi", {"davr": p["name"]}, ip(request))
    review = {str(k): [{"answer": a, "right": q["a"], "correct": a == q["a"]}
                       for a, q in zip(body.test[str(k)], INS.TEST[k])] for k in range(1, 6)}
    return {"ok": True, "test": ts, "survey": ss, "review": review}


# ------------------------------------------------------------------ Raqamli etika modeli va diagnostika (II bob 2.2–2.3)
@app.get("/api/etika/model", tags=["Raqamli etika"])
def etika_model(u=Depends(current_user)):
    """Dissertatsiya modellari: tamoyillar, muammolar, omillar, matritsa, 5×3 kompetensiya, darajalar, T1–T8, choralar."""
    return EM.model()


def _diag_public(con, row):
    pl = json.loads(row["plan"])
    p = con.execute("SELECT id,name FROM periods WHERE id=?", (row["period_id"],)).fetchone()
    return {"id": row["id"], "period": dict(p) if p else None, "items": EM.public(pl), "freq": EM.FREQ, "likert": EM.LIKERT,
            "principles": {str(k): v["name"] for k, v in EM.PRINCIPLES.items()}, "started_at": row["started_at"],
            "finished_at": row["finished_at"]}


@app.post("/api/diag/start", tags=["Raqamli etika"])
def diag_start(request: Request, u=Depends(role("talaba")), con=Depends(get_con)):
    """Yangi diagnostika urinishi: bankdan tasodifiy vaziyatli test va amaliy topshiriqlar (har safar boshqacha)."""
    sid = _student(u)
    if not A.consent_map(con).get(sid):
        raise HTTPException(403, "Natijalar saqlanishi uchun avval rozilik bering (T2)")
    p = latest_period(con, None)
    row = con.execute("SELECT * FROM diag_attempts WHERE student_id=? AND finished_at IS NULL ORDER BY id DESC LIMIT 1", (sid,)).fetchone()
    if row and row["period_id"] == p["id"]:
        return _diag_public(con, row)
    pl = EM.plan(secrets.randbits(32))
    cur = con.execute("INSERT INTO diag_attempts(student_id,period_id,plan,started_at) VALUES(?,?,?,?)",
                      (sid, p["id"], json.dumps(pl), db.now()))
    con.commit()
    SEC.audit(con, u, "diagnostika_boshlandi", {"davr": p["name"]}, ip(request))
    return _diag_public(con, con.execute("SELECT * FROM diag_attempts WHERE id=?", (cur.lastrowid,)).fetchone())


class DiagAns(BaseModel):
    answers: dict


@app.post("/api/diag/{aid}/submit", tags=["Raqamli etika"])
def diag_submit(aid: int, body: DiagAns, request: Request, u=Depends(role("talaba")), con=Depends(get_con)):
    sid = _student(u)
    row = con.execute("SELECT * FROM diag_attempts WHERE id=? AND student_id=?", (aid, sid)).fetchone()
    if not row:
        raise HTTPException(404, "Urinish topilmadi")
    if row["finished_at"]:
        raise HTTPException(400, "Bu urinish allaqachon yakunlangan")
    if not A.consent_map(con).get(sid):
        raise HTTPException(403, "Avval rozilik bering (T2)")
    pl = json.loads(row["plan"])
    try:
        res = EM.score(pl, body.answers)
    except (ValueError, TypeError, KeyError) as e:
        raise HTTPException(400, str(e))
    with db.tx(con):
        con.execute("UPDATE diag_attempts SET answers=?, result=?, k=?, finished_at=? WHERE id=?",
                    (json.dumps(body.answers), json.dumps(res, ensure_ascii=False), res["K"], db.now(), aid))
        # REI indikatorlari (3.4-jadval): B – bilim testi 0–100; S – ko‘nikma va munosabat (1–5)
        for k in range(1, 6):
            pk = res["per"][str(k)]
            s_val = round(1 + 4 * (pk["C"] + pk["M"]) / 2, 3)
            for code, v in ((f"p{k}_test", round(pk["B"] * 100, 2)), (f"p{k}_sorov", s_val)):
                con.execute("""INSERT INTO measurements(student_id,period_id,indicator,value,origin,created_at)
                    VALUES(?,?,?,?,?,?) ON CONFLICT(student_id,period_id,indicator)
                    DO UPDATE SET value=excluded.value, origin=excluded.origin, created_at=excluded.created_at""",
                            (sid, row["period_id"], code, v, "diagnostika", db.now()))
            for i, v in enumerate(pk["d_items"], 1):
                con.execute("INSERT OR REPLACE INTO survey_items VALUES(?,?,?,?,?)", (sid, row["period_id"], k, i, int(v)))
    SEC.audit(con, u, "diagnostika_topshirildi", {"K": res["K"]}, ip(request))
    return {"ok": True, "id": aid, "result": res, **_diag_public(con, con.execute("SELECT * FROM diag_attempts WHERE id=?", (aid,)).fetchone())}


@app.get("/api/diag/my", tags=["Raqamli etika"])
def diag_my(u=Depends(role("talaba")), con=Depends(get_con)):
    """Talabaning o‘z diagnostika tarixi (T5 – shaffoflik)."""
    sid = _student(u)
    out = []
    for r in con.execute("""SELECT d.id, d.result, d.finished_at, p.name period FROM diag_attempts d
            LEFT JOIN periods p ON p.id=d.period_id WHERE d.student_id=? AND d.finished_at IS NOT NULL ORDER BY d.id""", (sid,)):
        res = json.loads(r["result"])
        out.append({"id": r["id"], "period": r["period"], "at": r["finished_at"], "K": res["K"], "level": res["level"],
                    "comp": res["comp"], "I": [res["per"][str(k)]["K"] for k in range(1, 6)], "weakest": res["weakest"]})
    last = None
    if out:
        row = con.execute("SELECT * FROM diag_attempts WHERE id=?", (out[-1]["id"],)).fetchone()
        last = {"result": json.loads(row["result"]), **_diag_public(con, row)}
    return {"attempts": out, "last": last}


@app.get("/api/diag/result/{aid}", tags=["Raqamli etika"])
def diag_get(aid: int, u=Depends(role("talaba")), con=Depends(get_con)):
    sid = _student(u)
    row = con.execute("SELECT * FROM diag_attempts WHERE id=? AND student_id=?", (aid, sid)).fetchone()
    if not row or not row["finished_at"]:
        raise HTTPException(404, "Natija topilmadi")
    return {"result": json.loads(row["result"]), **_diag_public(con, row)}


def _diag_rows(con, period_id, allowed_groups=None, faculty_id=None, group_id=None):
    cm = A.consent_map(con)
    meta = A.student_meta(con)
    rows = {}
    for r in con.execute("SELECT student_id, result FROM diag_attempts WHERE period_id=? AND finished_at IS NOT NULL ORDER BY id", (period_id,)):
        if not cm.get(r["student_id"]):
            continue
        m = meta.get(r["student_id"], {})
        if allowed_groups is not None and m.get("group_id") not in allowed_groups:
            continue
        if faculty_id and m.get("faculty_id") != faculty_id:
            continue
        if group_id and m.get("group_id") != group_id:
            continue
        rows[r["student_id"]] = {**m, "res": json.loads(r["result"])}  # oxirgi urinish
    return list(rows.values())


@app.get("/api/diag/stats", tags=["Raqamli etika"])
def diag_stats(period_id: Optional[int] = None, faculty_id: Optional[int] = None, group_id: Optional[int] = None,
               u=Depends(role("oqituvchi", "rahbariyat", "admin")), con=Depends(get_con)):
    """Diagnostika tahlili: 2.6–2.10-jadvallar, kesimlar (n ≥ min_n, T4), dinamika."""
    mn = A.min_n(con)
    allowed = _teacher_groups(con, u) if u["role"] == "oqituvchi" else None
    p = latest_period(con, period_id)
    trend = []
    for pp in con.execute("SELECT id,name FROM periods ORDER BY id"):
        rs = _diag_rows(con, pp["id"], allowed, faculty_id, group_id)
        if not rs:
            continue
        if len(rs) < mn:
            trend.append({"period_id": pp["id"], "period": pp["name"], "n": len(rs), "hidden": True})
        else:
            s = DT2.summary(rs)
            trend.append({"period_id": pp["id"], "period": pp["name"], "n": s["n"], "hidden": False, "K": s["K"], "comp": s["comp"],
                          "I": [s["per"][str(k)]["K"] for k in range(1, 6)], "levels_pct": s["levels_pct"]})
    rows = _diag_rows(con, p["id"], allowed, faculty_id, group_id)
    res = DT2.analyze(rows, mn, trend)
    res["period"] = dict(p)
    res["periods"] = [dict(r) for r in con.execute("SELECT id,name FROM periods ORDER BY id")]
    res["principles"] = {str(k): v["name"] for k, v in EM.PRINCIPLES.items()}
    return res


@app.get("/api/student/export", tags=["Talaba"])
def student_export(request: Request, u=Depends(role("talaba")), con=Depends(get_con)):
    sid = _student(u)
    data = {
        "psevdonim": con.execute("SELECT pseudonym FROM students WHERE id=?", (sid,)).fetchone()["pseudonym"],
        "roziliklar": [dict(r) for r in con.execute("SELECT given,version,source,created_at FROM consents WHERE student_id=?", (sid,))],
        "olchovlar": [dict(r) for r in con.execute("""SELECT p.name davr, m.indicator, m.value, m.origin, m.created_at
            FROM measurements m JOIN periods p ON p.id=m.period_id WHERE m.student_id=?""", (sid,))],
    }
    SEC.audit(con, u, "malumotlar_yuklab_olindi", None, ip(request))
    return Response(json.dumps(data, ensure_ascii=False, indent=2), media_type="application/json",
                    headers={"Content-Disposition": "attachment; filename=mening_malumotlarim.json"})


@app.delete("/api/student/data", tags=["Talaba"])
def student_erase(request: Request, u=Depends(role("talaba")), con=Depends(get_con)):
    sid = _student(u)
    with db.tx(con):
        con.execute("DELETE FROM measurements WHERE student_id=?", (sid,))
        con.execute("DELETE FROM diag_attempts WHERE student_id=?", (sid,))
        con.execute("DELETE FROM survey_items WHERE student_id=?", (sid,))
        con.execute("INSERT INTO consents(student_id,given,version,source,created_at) VALUES(?,?,?,?,?)",
                    (sid, 0, db.get_setting(con, "consent_version"), "platforma", db.now()))
    SEC.audit(con, u, "malumotlar_ochirildi", None, ip(request))
    return {"ok": True}


# ------------------------------------------------------------------ SUS
class SusIn(BaseModel):
    answers: list[int]


@app.get("/api/sus/items", tags=["Umumiy"])
def sus_items(lang: str = Depends(get_lang)):
    return {"items": L.sus(lang), "likert": L.likert(lang)}


@app.post("/api/sus", tags=["Umumiy"])
def sus_submit(body: SusIn, request: Request, u=Depends(current_user), con=Depends(get_con)):
    try:
        sc = S.sus_score(body.answers)
    except ValueError as e:
        raise HTTPException(400, str(e))
    con.execute("INSERT INTO sus_responses(user_id,role,answers,score,created_at) VALUES(?,?,?,?,?)",
                (u["id"], u["role"], json.dumps(body.answers), sc, db.now()))
    con.commit()
    SEC.audit(con, u, "sus_topshirildi", None, ip(request))
    return {"score": sc}


# ------------------------------------------------------------------ o‘qituvchi
def _teacher_groups(con, u):
    return {r["group_id"] for r in con.execute("SELECT group_id FROM teacher_groups WHERE user_id=?", (u["id"],))}


@app.get("/api/teacher/overview", tags=["O‘qituvchi"])
def teacher_overview(period_id: Optional[int] = None, u=Depends(role("oqituvchi")), con=Depends(get_con),
                     lang: str = Depends(get_lang)):
    p = latest_period(con, period_id)
    mine = _teacher_groups(con, u)
    a = A.analyze(con, p["id"])
    recs = [r for r in a["records"] if r.get("group_id") in mine]
    mn = A.min_n(con)
    groups = A.aggregate(recs, "group_id", "gname", mn)
    present = {g["id"] for g in groups}
    for gid in mine - present:
        name = con.execute("SELECT name FROM groups_ WHERE id=?", (gid,)).fetchone()["name"]
        groups.append({"id": gid, "name": name, "hidden": True, "n": None})
    groups.sort(key=lambda g: g["name"])
    sig = con.execute(f"""SELECT s.*, g.name gname FROM signals s JOIN groups_ g ON g.id=s.group_id
        WHERE s.period_id=? AND s.group_id IN ({','.join('?' * len(mine)) or 'NULL'}) ORDER BY s.status, s.value""",
                      (p["id"], *mine)).fetchall()
    allshown = [r for r in recs if any(g["id"] == r["group_id"] and not g["hidden"] for g in groups)]
    return {"period": dict(p), "groups": groups, "summary": A.summarize(allshown) if len(allshown) >= mn else {"n": 0},
            "signals": [dict(s) for s in sig], "min_n": mn, "recommendations": L.recommendations(lang)}


class SignalIn(BaseModel):
    status: str
    decision: Optional[str] = Field(default=None, max_length=2000)


@app.post("/api/signals/{sid}", tags=["O‘qituvchi"])
def review_signal(sid: int, body: SignalIn, request: Request, u=Depends(role("oqituvchi", "rahbariyat")),
                  con=Depends(get_con)):
    s = con.execute("SELECT * FROM signals WHERE id=?", (sid,)).fetchone()
    if not s:
        raise HTTPException(404, "Signal topilmadi")
    if u["role"] == "oqituvchi" and s["group_id"] not in _teacher_groups(con, u):
        raise HTTPException(403, "Bu guruh sizga biriktirilmagan")
    if body.status not in ("yangi", "korib_chiqilmoqda", "yopildi"):
        raise HTTPException(400, "Noto‘g‘ri holat")
    if body.status == "yopildi" and not (body.decision or "").strip():
        raise HTTPException(400, "Signalni yopish uchun qabul qilingan qaror/chorani yozing (T6 – inson qarori)")
    con.execute("UPDATE signals SET status=?, decision=?, reviewed_by=?, reviewed_at=? WHERE id=?",
                (body.status, body.decision, u["id"], db.now(), sid))
    con.commit()
    SEC.audit(con, u, "signal_korib_chiqildi", {"signal": sid, "holat": body.status}, ip(request))
    return {"ok": True}


# ------------------------------------------------------------------ rahbariyat
@app.get("/api/leader/overview", tags=["Rahbariyat"])
def leader_overview(period_id: Optional[int] = None, faculty_id: Optional[int] = None,
                    u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    p = latest_period(con, period_id)
    mn = A.min_n(con)
    a = A.analyze(con, p["id"])
    recs = a["records"]
    if faculty_id:
        recs = [r for r in recs if r.get("faculty_id") == faculty_id]
    sig = con.execute("""SELECT k, status, COUNT(*) c FROM signals WHERE period_id=? GROUP BY k, status""", (p["id"],)).fetchall()
    cm = A.consent_map(con)
    n_students = con.execute("SELECT COUNT(*) c FROM students").fetchone()["c"]
    return {
        "period": dict(p), "demo": is_demo(con), "min_n": mn, "weights": a["weights"],
        "summary": A.summarize(recs) if len(recs) >= mn else {"n": len(recs), "hidden": True},
        "by_faculty": A.aggregate(recs, "faculty_id", "fname", mn),
        "by_group": A.aggregate(recs, "group_id", "gname", mn),
        "by_direction": A.aggregate(recs, "direction", "direction", mn),
        "by_course": A.aggregate(recs, "course", "course", mn),
        "trends": A.trends(con, mn, faculty_id),
        "signals": [dict(s) for s in sig],
        "ethics": {"students": n_students, "consented": sum(1 for v in cm.values() if v),
                   "excluded_no_consent": a["excluded_no_consent"], "incomplete": a["incomplete"],
                   "hidden_groups": sum(1 for g in A.aggregate(a["records"], "group_id", "gname", mn) if g["hidden"])},
        "faculties": [dict(f) for f in con.execute("SELECT id,name FROM faculties ORDER BY name")],
    }


@app.get("/api/leader/pipeline", tags=["Rahbariyat"])
def leader_pipeline(period_id: Optional[int] = None, u=Depends(role("rahbariyat", "admin", "oqituvchi")),
                    con=Depends(get_con)):
    """REI hisoblash algoritmi bosqichlari bo‘yicha yozuvlar soni va T1–T8 jonli muvofiqlik dalillari."""
    p = latest_period(con, period_id)
    if u["role"] == "oqituvchi":
        return {"period": dict(p), **A.pipeline(con, p["id"], set(_teacher_groups(con, u)))}
    return {"period": dict(p), **A.pipeline(con, p["id"]), "compliance": A.compliance(con, p["id"])}


@app.get("/api/leader/bias", tags=["Rahbariyat"])
def leader_bias(period_id: Optional[int] = None, u=Depends(role("rahbariyat", "admin")), con=Depends(get_con),
                lang: str = Depends(get_lang)):
    p = latest_period(con, period_id)
    return {"period": dict(p), **L.bias(A.bias_audit(con, p["id"]), lang)}


@app.get("/api/leader/experiment", tags=["Rahbariyat"])
def leader_experiment(u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    return A.experiment(con)


@app.get("/api/leader/quality", tags=["Rahbariyat"])
def leader_quality(period_id: Optional[int] = None, u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    p = latest_period(con, period_id)
    sus = [r["score"] for r in con.execute("SELECT score FROM sus_responses")]
    return {"period": dict(p), "reliability": A.reliability(con, p["id"]),
            "sus": {"n": len(sus), "mean": S.mean(sus), "sd": S.sd(sus)}}


@app.get("/api/leader/signals", tags=["Rahbariyat"])
def leader_signals(period_id: Optional[int] = None, u=Depends(role("rahbariyat", "admin")), con=Depends(get_con),
                   lang: str = Depends(get_lang)):
    p = latest_period(con, period_id)
    rows = con.execute("""SELECT s.id,s.k,s.value,s.threshold,s.status,s.decision,s.reviewed_at,s.created_at,
        g.name gname, f.name fname FROM signals s JOIN groups_ g ON g.id=s.group_id
        LEFT JOIN faculties f ON f.id=g.faculty_id WHERE s.period_id=? ORDER BY s.status, s.value""", (p["id"],)).fetchall()
    return {"period": dict(p), "signals": [dict(r) for r in rows], "recommendations": L.recommendations(lang)}


# ------------------------------------------------------------------ hisobotlar
def _report_blocks(con, u, p):
    mn = A.min_n(con)
    recs = A.analyze(con, p["id"])["records"]
    if u["role"] == "oqituvchi":
        mine = _teacher_groups(con, u)
        recs = [r for r in recs if r.get("group_id") in mine]
        return [("Guruh", A.aggregate(recs, "group_id", "gname", mn))]
    return [("Jami", [{"name": "Barcha talabalar", **(A.summarize(recs) if len(recs) >= mn else {"hidden": True})}]),
            ("Fakultet", A.aggregate(recs, "faculty_id", "fname", mn)),
            ("Yo‘nalish", A.aggregate(recs, "direction", "direction", mn)),
            ("Kurs", A.aggregate(recs, "course", "course", mn))]


def _stamp(con, u, request, data: bytes, kind, ref, title, summary, head=None, rows=None) -> bytes:
    """Excel hujjatiga QR tekshiruv varag‘ini qo‘shadi (asl ma’lumotlar nusxasi doc_verify jadvalida saqlanadi)."""
    rec = HJ.issue(con, u, kind, ref, title, summary, head, rows)
    return HJ.stamp_xlsx(data, rec, request.query_params.get("base") or "")


@app.get("/api/reports/{fmt}", tags=["Hisobotlar"])
def report(fmt: str, request: Request, period_id: Optional[int] = None,
           u=Depends(role("oqituvchi", "rahbariyat", "admin")), con=Depends(get_con), lang: str = Depends(get_lang)):
    p = latest_period(con, period_id)
    rows = REP.overview_rows(_report_blocks(con, u, p), lang)
    RT = RTXT[lang]
    SEC.audit(con, u, "hisobot_eksport", {"format": fmt, "davr": p["name"]}, ip(request))
    fname = f"RaqamEtika_hisobot_{p['id']}"
    if fmt == "csv":
        return Response(REP.to_csv(rows), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f"attachment; filename={fname}.csv"})
    if fmt != "xlsx":
        raise HTTPException(404, "Format: csv yoki xlsx")
    demo_ = is_demo(con)
    meta_ = {"_title": RT["title"], RT["inst"]: db.get_setting(con, "institution"), RT["period"]: p["name"],
             RT["made"]: db.now(), RT["role"]: u["role"], RT["dtype"]: RT["synth"] if demo_ else RT["real"],
             RT["w"]: ", ".join(f"{x:.3f}" for x in db.weights(con)),
             RT["anon"]: f"n ≥ {A.min_n(con)} (T4)",
             RT["form"]: "x′=(x−min)/(max−min); I_k=(1/m_k)Σx′; REI=Σw_k·I_k"}
    if demo_:
        meta_["_warn"] = RT["warn"]
    sheets = [(RT["s_res"], rows)]
    if u["role"] != "oqituvchi":
        b = L.bias(A.bias_audit(con, p["id"]), lang)
        brow = [RT["bias_cols"]]
        for d in b["dimensions"]:
            for g in d["groups"]:
                an = d["anova"] or {}
                brow.append([d["dimension"], g["name"], g["n"], REP._f(g["REI"]), REP._f(g["sd"]),
                             REP._f(an.get("F")), REP._f(an.get("p"), 4), REP._f(an.get("eta2")), d["note"]])
        sheets.append((RT["s_bias"], brow))
        e = A.experiment(con)
        if e.get("ready"):
            erow = [RT["exp_cols"]]
            for r in e["rows"]:
                erow.append([RT["coh"][r["cohort"]], r["n"], REP._f(r["pre"]), REP._f(r["post"]), REP._f(r["diff"]),
                             REP._f(r["paired"]["t"]) if r["paired"] else None, REP._f(r["paired"]["p"], 4) if r["paired"] else None])
            g = e["post_compare"]
            erow.append([RT["welch"], "", "", "", "", REP._f(g["t"]), REP._f(g["p"], 4)])
            sheets.append((RT["s_exp"], erow))
    inds = L.indicators(lang)
    sheets.append((RT["s_ind"], [RT["ind_cols"]] +
                   [[i["code"], f"I{i['k']}", i["source"], i["vmin"], i["vmax"], RT["yes"] if i["reverse"] else RT["no"], i["title"], i["purpose"]] for i in inds]))
    data = _stamp(con, u, request, REP.to_xlsx(meta_, sheets), "report", p["id"], f"{RT['title']} – {p['name']}",
                  [["Muassasa", db.get_setting(con, "institution")], ["O‘lchov davri", p["name"]], ["Ma’lumot turi", "sintetik (demo)" if demo_ else "haqiqiy"],
                   ["Qatorlar", len(rows) - 1]], rows[0] if rows else None, rows[1:] if rows else None)
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f"attachment; filename={fname}.xlsx"})


RTXT = {
    "uz": {"title": "RaqamEtika – raqamli etika tahliliy platformasi: hisobot", "inst": "Muassasa", "period": "O‘lchov davri",
           "made": "Hisobot tuzildi", "role": "Tuzuvchi roli", "dtype": "Ma’lumot turi", "synth": "SINTETIK (demo) ma’lumotlar",
           "real": "Haqiqiy ma’lumotlar", "w": "Vaznlar w1..w5", "anon": "Anonimlik chegarasi", "form": "Formulalar",
           "warn": "DIQQAT: hisobotdagi raqamlar sintetik (demo) ma’lumotlar asosida olingan va tadqiqot natijasi emas.",
           "s_res": "Natijalar", "s_bias": "Xolislik auditi (T7)", "s_exp": "Tajriba-sinov", "s_ind": "Indikatorlar",
           "bias_cols": ["Kesim", "Guruh", "n", "REI o‘rtacha", "SD", "F", "p", "η²", "Xulosa"],
           "exp_cols": ["Guruh", "n", "REI boshida", "REI oxirida", "Farq", "Juftlangan t", "p"],
           "coh": {"tajriba": "Tajriba guruhi", "nazorat": "Nazorat guruhi"}, "welch": "Yakuniy REI: tajriba vs nazorat (Uelch t)",
           "ind_cols": ["Kod", "Tamoyil", "Manba", "Min", "Max", "Teskari", "Nomi", "Maqsadi (T1)"], "yes": "ha", "no": "yo‘q"},
    "ru": {"title": "RaqamEtika – аналитическая платформа цифровой этики: отчёт", "inst": "Учреждение", "period": "Период измерения",
           "made": "Отчёт сформирован", "role": "Роль составителя", "dtype": "Тип данных", "synth": "СИНТЕТИЧЕСКИЕ (демо) данные",
           "real": "Реальные данные", "w": "Веса w1..w5", "anon": "Порог анонимности", "form": "Формулы",
           "warn": "ВНИМАНИЕ: цифры отчёта получены на синтетических (демо) данных и не являются результатами исследования.",
           "s_res": "Результаты", "s_bias": "Аудит предвзятости (T7)", "s_exp": "Эксперимент", "s_ind": "Индикаторы",
           "bias_cols": ["Срез", "Группа", "n", "Среднее REI", "SD", "F", "p", "η²", "Вывод"],
           "exp_cols": ["Группа", "n", "REI в начале", "REI в конце", "Разница", "Парный t", "p"],
           "coh": {"tajriba": "Экспериментальная группа", "nazorat": "Контрольная группа"}, "welch": "Итоговый REI: эксп. vs контр. (t Уэлча)",
           "ind_cols": ["Код", "Принцип", "Источник", "Мин", "Макс", "Обратный", "Название", "Цель (T1)"], "yes": "да", "no": "нет"},
    "en": {"title": "RaqamEtika – digital ethics analytics platform: report", "inst": "Institution", "period": "Measurement period",
           "made": "Report generated", "role": "Author role", "dtype": "Data type", "synth": "SYNTHETIC (demo) data",
           "real": "Real data", "w": "Weights w1..w5", "anon": "Anonymity threshold", "form": "Formulas",
           "warn": "NOTE: the figures in this report are based on synthetic (demo) data and are not research results.",
           "s_res": "Results", "s_bias": "Bias audit (T7)", "s_exp": "Experiment", "s_ind": "Indicators",
           "bias_cols": ["Breakdown", "Group", "n", "Mean REI", "SD", "F", "p", "η²", "Conclusion"],
           "exp_cols": ["Group", "n", "REI pre", "REI post", "Difference", "Paired t", "p"],
           "coh": {"tajriba": "Experimental group", "nazorat": "Control group"}, "welch": "Final REI: experimental vs control (Welch t)",
           "ind_cols": ["Code", "Principle", "Source", "Min", "Max", "Reverse", "Name", "Purpose (T1)"], "yes": "yes", "no": "no"},
}


# ------------------------------------------------------------------ administrator
admin_dep = role("admin")


class PeriodIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    kind: str
    start_date: Optional[str] = None


@app.get("/api/admin/summary", tags=["Administrator"])
def admin_summary(u=Depends(admin_dep), con=Depends(get_con)):
    c = lambda q: con.execute(q).fetchone()[0]
    return {"users": c("SELECT COUNT(*) FROM users"), "students": c("SELECT COUNT(*) FROM students"),
            "groups": c("SELECT COUNT(*) FROM groups_"), "faculties": c("SELECT COUNT(*) FROM faculties"),
            "measurements": c("SELECT COUNT(*) FROM measurements"), "periods": c("SELECT COUNT(*) FROM periods"),
            "signals_open": c("SELECT COUNT(*) FROM signals WHERE status!='yopildi'"),
            "audit": c("SELECT COUNT(*) FROM audit_log"), "demo": is_demo(con),
            "imports": [dict(r) for r in con.execute("SELECT * FROM imports ORDER BY id DESC LIMIT 10")]}


@app.get("/api/admin/home", tags=["Administrator"])
def admin_home(u=Depends(admin_dep), con=Depends(get_con)):
    """Bosh ekran: real ish ko‘rsatkichlari, diqqat talab qiladigan ishlar, 14 kunlik faollik, oxirgi amallar."""
    c = lambda q, a=(): con.execute(q, a).fetchone()[0]
    today = _dt.now(_tz.utc) + _td(hours=config.TZ_HOURS)
    days = [(today - _td(days=i)).strftime("%Y-%m-%d") for i in range(13, -1, -1)]
    since = (_dt.now(_tz.utc) - _td(days=14)).isoformat()

    def per_day(q):
        out = dict.fromkeys(days, 0)
        for (ts,) in con.execute(q, (since,)):
            try:
                d = (_parse_ts(ts) + _td(hours=config.TZ_HOURS)).strftime("%Y-%m-%d")
            except Exception:
                continue
            if d in out:
                out[d] += 1
        return [out[d] for d in days]
    logins = per_day("SELECT ts FROM audit_log WHERE action='kirish' AND ts>=?")
    attempts = per_day("SELECT started_at FROM test_attempts WHERE started_at>=?")
    roles = {r["role"]: r["n"] for r in con.execute("SELECT role, COUNT(*) n FROM users WHERE active=1 GROUP BY role")}
    fin = con.execute("""SELECT COUNT(*) n, AVG(a.score) avg, SUM(CASE WHEN a.score>=b.pass_pct THEN 1 ELSE 0 END) ok FROM test_attempts a
        JOIN test_banks b ON b.id=a.bank_id WHERE a.finished_at IS NOT NULL AND a.annulled=0 AND (b.mode IS NULL OR b.mode='exam')""").fetchone()
    d = {"name": u["full_name"] or u["login"], "institution": db.get_setting(con, "institution", ""), "days": days,
         "logins": logins, "attempts": attempts, "roles": roles,
         "users_new7": c("SELECT COUNT(*) FROM users WHERE created_at>=?", ((_dt.now(_tz.utc) - _td(days=7)).isoformat(),)),
         "roster": c("SELECT COUNT(*) FROM roster"), "staff": c("SELECT COUNT(*) FROM staff"),
         "groups": c("SELECT COUNT(*) FROM groups_"), "faculties": c("SELECT COUNT(*) FROM faculties"),
         "tests_active": c("SELECT COUNT(*) FROM test_banks WHERE active=1 AND deleted_at IS NULL"),
         "tests_total": c("SELECT COUNT(*) FROM test_banks WHERE deleted_at IS NULL"),
         "exam_done": fin["n"], "exam_avg": fin["avg"], "exam_pass": (fin["ok"] or 0) / fin["n"] if fin["n"] else None,
         "surveys_open": c("SELECT COUNT(*) FROM surveys WHERE status='open' AND deleted_at IS NULL"),
         "survey_resp": c("SELECT COUNT(*) FROM survey_responses"),
         "appeals_new": c("SELECT COUNT(*) FROM appeals WHERE status='yangi'"),
         "appeals_open": c("SELECT COUNT(*) FROM appeals WHERE status IN ('yangi','korilmoqda')"),
         "appeals_total": c("SELECT COUNT(*) FROM appeals"),
         "registration_open": db.get_setting(con, "registration_open", "1") == "1",
         "schedule": c("SELECT COUNT(*) FROM schedule"), "demo": is_demo(con),
         "recent": [dict(r) for r in con.execute("SELECT ts, login, role, action FROM audit_log ORDER BY id DESC LIMIT 8")]}
    return d


@app.get("/api/home", tags=["Bosh ekran"])
def role_home(u=Depends(role("rahbariyat", "oqituvchi")), con=Depends(get_con)):
    """Rahbariyat va o‘qituvchi bosh ekrani: bajarilishi kerak bo‘lgan ishlar va real ko‘rsatkichlar."""
    c = lambda q, a=(): con.execute(q, a).fetchone()[0]
    day0 = ((_dt.now(_tz.utc) + _td(hours=config.TZ_HOURS)).replace(hour=0, minute=0, second=0, microsecond=0) - _td(hours=config.TZ_HOURS)).isoformat()
    lead = u["role"] == "rahbariyat"
    own = "" if lead else " AND b.created_by=%d" % u["id"]
    d = {"name": u["full_name"] or u["login"], "position": u["position"] if "position" in u.keys() else None,
         "institution": db.get_setting(con, "institution", ""), "role": u["role"],
         "tests_active": c(f"SELECT COUNT(*) FROM test_banks b WHERE b.active=1 AND b.deleted_at IS NULL{own}"),
         "tests_total": c(f"SELECT COUNT(*) FROM test_banks b WHERE b.deleted_at IS NULL{own}"),
         "attempts_today": c(f"SELECT COUNT(*) FROM test_attempts a JOIN test_banks b ON b.id=a.bank_id WHERE a.started_at>=?{own}", (day0,)),
         "test_appeals_new": c(f"""SELECT COUNT(*) FROM test_appeals x JOIN test_attempts a ON a.id=x.attempt_id JOIN test_banks b ON b.id=a.bank_id
                                   WHERE x.status='yangi'{own}"""),
         "surveys_open": c("SELECT COUNT(*) FROM surveys WHERE status='open' AND deleted_at IS NULL" + ("" if lead else " AND created_by=%d" % u["id"])),
         "surveys_for_me": 0}
    fin = con.execute(f"""SELECT COUNT(*) n, AVG(a.score) avg, SUM(CASE WHEN a.score>=b.pass_pct THEN 1 ELSE 0 END) ok FROM test_attempts a
        JOIN test_banks b ON b.id=a.bank_id WHERE a.finished_at IS NOT NULL AND a.annulled=0 AND (b.mode IS NULL OR b.mode='exam'){own}""").fetchone()
    d.update(exam_done=fin["n"], exam_avg=fin["avg"], exam_pass=(fin["ok"] or 0) / fin["n"] if fin["n"] else None)
    d["surveys_for_me"] = my_surveys(u, con)["pending"]
    if lead:
        d.update(payments_new=c("SELECT COUNT(*) FROM test_payments WHERE status='yuklandi'"),
                 appeals_new=c("SELECT COUNT(*) FROM appeals WHERE status='yangi'"),
                 appeals_open=c("SELECT COUNT(*) FROM appeals WHERE status IN ('yangi','korilmoqda')"),
                 roster=c("SELECT COUNT(*) FROM roster"), staff=c("SELECT COUNT(*) FROM staff"), groups=c("SELECT COUNT(*) FROM groups_"))
    else:
        d.update(groups=c("SELECT COUNT(*) FROM teacher_groups WHERE user_id=?", (u["id"],)),
                 appeals_open=c("SELECT COUNT(*) FROM appeals WHERE user_id=? AND status IN ('yangi','korilmoqda')", (u["id"],)))
    d["upcoming"] = [x for x in tests_calendar(u, con)["exams"] if x["window"] in ("upcoming", "open")][:5]
    return d


@app.get("/api/admin/periods", tags=["Administrator"])
def periods(u=Depends(admin_dep), con=Depends(get_con)):
    return [dict(r) for r in con.execute("""SELECT p.*, (SELECT COUNT(DISTINCT student_id) FROM measurements m
        WHERE m.period_id=p.id) students FROM periods p ORDER BY id""")]


@app.post("/api/admin/periods", tags=["Administrator"])
def add_period(body: PeriodIn, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    if body.kind not in ("boshlangich", "oraliq", "yakuniy"):
        raise HTTPException(400, "Davr turi: boshlangich, oraliq yoki yakuniy")
    try:
        con.execute("INSERT INTO periods(name,kind,start_date,created_at) VALUES(?,?,?,?)",
                    (body.name, body.kind, body.start_date, db.now()))
        con.commit()
    except Exception:
        raise HTTPException(400, "Bunday nomli davr mavjud")
    SEC.audit(con, u, "davr_yaratildi", body.model_dump(), ip(request))
    return {"ok": True}


@app.delete("/api/admin/periods/{pid}", tags=["Administrator"])
def del_period(pid: int, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    con.execute("DELETE FROM periods WHERE id=?", (pid,))
    con.commit()
    SEC.audit(con, u, "davr_ochirildi", {"id": pid}, ip(request))
    return {"ok": True}


_uploads: dict[str, tuple[float, str, list, list]] = {}


@app.post("/api/admin/import/preview", tags=["Administrator"])
async def import_preview(file: UploadFile = File(...), u=Depends(admin_dep)):
    data = await file.read()
    try:
        headers, rows = importer.read_table(file.filename or "fayl.csv", data)
    except Exception as e:
        raise HTTPException(400, f"Faylni o‘qib bo‘lmadi: {e}")
    tok = secrets.token_urlsafe(12)
    for k in [k for k, v in _uploads.items() if time.time() - v[0] > 1800]:
        _uploads.pop(k, None)
    _uploads[tok] = (time.time(), file.filename or "fayl", headers, rows)
    return {"token": tok, "filename": file.filename, "headers": headers, "rows": len(rows),
            "preview": rows[:5], "mapping": importer.guess_mapping(headers),
            "fields": ["id", "guruh", "fakultet", "kurs", "yonalish", "rozilik"] + [i.code for i in R.INDICATORS]}


class CommitIn(BaseModel):
    token: str
    period_id: int
    mapping: dict[str, Optional[str]]
    dry_run: bool = False


@app.post("/api/admin/import/commit", tags=["Administrator"])
def import_commit(body: CommitIn, request: Request, u=Depends(admin_dep), con=Depends(get_con),
                  lang: str = Depends(get_lang)):
    up = _uploads.get(body.token)
    if not up:
        raise HTTPException(400, "Fayl muddati o‘tgan, qayta yuklang")
    latest_period(con, body.period_id)
    try:
        res = importer.run_import(con, up[2], up[3], body.mapping, body.period_id,
                                  db.get_setting(con, "consent_version"), body.dry_run)
    except ValueError as e:
        raise HTTPException(400, str(e))
    for e in res["errors"]:
        e["error"] = L.tr_row_error(e["error"], lang)
    if not body.dry_run:
        con.execute("INSERT INTO imports(filename,period_id,rows_total,rows_ok,rows_err,user_id,created_at) VALUES(?,?,?,?,?,?,?)",
                    (up[1], body.period_id, res["rows_total"], res["rows_ok"], res["rows_err"], u["id"], db.now()))
        con.commit()
        res["signals_created"] = A.refresh_signals(con, body.period_id)
        SEC.audit(con, u, "import", {"fayl": up[1], "qatorlar": res["rows_ok"], "xatolar": res["rows_err"]}, ip(request))
        _uploads.pop(body.token, None)
    return res


@app.get("/api/admin/import/template", tags=["Administrator"])
def import_template(u=Depends(admin_dep)):
    return Response(("﻿" + importer.template_csv()).encode("utf-8"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=RaqamEtika_shablon.csv"})


class UserIn(BaseModel):
    login: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9_.\-]+$")
    password: str
    role: str
    full_name: Optional[str] = None
    student_number: Optional[str] = None
    group: Optional[str] = None
    group_ids: list[int] = []


@app.get("/api/admin/users", tags=["Administrator"])
def list_users(u=Depends(admin_dep), con=Depends(get_con)):
    rows = con.execute("""SELECT u.id,u.login,u.role,u.full_name,u.active,u.created_at,s.pseudonym,u.self_reg,u.reg_note,u.kafedra,u.faculty_id,u.position,
        (SELECT name FROM faculties f WHERE f.id=u.faculty_id) faculty,
        (SELECT group_concat(g.name, ', ') FROM teacher_groups t JOIN groups_ g ON g.id=t.group_id WHERE t.user_id=u.id) groups
        FROM users u LEFT JOIN students s ON s.id=u.student_id
        ORDER BY (u.active=0 AND u.self_reg=1) DESC, u.role, u.login""").fetchall()
    return [dict(r) for r in rows]


@app.post("/api/admin/registration", tags=["Administrator"])
def set_registration(body: RegOpenIn, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    db.set_setting(con, "registration_open", "1" if body.open else "0")
    con.commit()
    SEC.audit(con, u, "royxat_sozlamasi", {"ochiq": body.open}, ip(request))
    return {"ok": True, "open": body.open}


@app.post("/api/admin/users", tags=["Administrator"])
def add_user(body: UserIn, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    if body.role not in ("talaba", "oqituvchi", "rahbariyat", "admin"):
        raise HTTPException(400, "Noto‘g‘ri rol")
    err = SEC.password_ok(body.password)
    if err:
        raise HTTPException(400, err)
    sid = None
    if body.role == "talaba":
        if not body.student_number:
            raise HTTPException(400, "Talaba uchun talaba raqami (ID) kerak – u psevdonimga aylantiriladi")
        gid = importer.get_or_create(con, "groups_", body.group) if body.group else None
        sid = importer.ensure_student(con, body.student_number, gid)
    try:
        cur = con.execute("INSERT INTO users(login,password_hash,role,full_name,student_id,created_at) VALUES(?,?,?,?,?,?)",
                          (body.login, SEC.hash_password(body.password), body.role, body.full_name, sid, db.now()))
    except Exception:
        raise HTTPException(400, "Bunday login mavjud")
    for g in body.group_ids if body.role == "oqituvchi" else []:
        con.execute("INSERT OR IGNORE INTO teacher_groups VALUES(?,?)", (cur.lastrowid, g))
    con.commit()
    SEC.audit(con, u, "foydalanuvchi_yaratildi", {"login": body.login, "rol": body.role}, ip(request))
    return {"ok": True, "id": cur.lastrowid}


class UserPatch(BaseModel):
    active: Optional[bool] = None
    password: Optional[str] = None
    group_ids: Optional[list[int]] = None
    faculty_id: Optional[int] = None
    kafedra: Optional[str] = Field(default=None, max_length=120)


@app.patch("/api/admin/users/{uid}", tags=["Administrator"])
def patch_user(uid: int, body: UserPatch, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    t = con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not t:
        raise HTTPException(404, "Foydalanuvchi topilmadi")
    if body.active is not None:
        if uid == u["id"] and not body.active:
            raise HTTPException(400, "O‘zingizni bloklay olmaysiz")
        con.execute("UPDATE users SET active=? WHERE id=?", (int(body.active), uid))
        if body.active and t["self_reg"]:
            con.execute("UPDATE users SET self_reg=0 WHERE id=?", (uid,))
            SEC.audit(con, u, "royxat_tasdiqlandi", {"login": t["login"]}, ip(request))
        if not body.active:
            con.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
    if body.password:
        err = SEC.password_ok(body.password)
        if err:
            raise HTTPException(400, err)
        con.execute("UPDATE users SET password_hash=? WHERE id=?", (SEC.hash_password(body.password), uid))
    if body.faculty_id is not None:
        con.execute("UPDATE users SET faculty_id=? WHERE id=?", (body.faculty_id or None, uid))
    if body.kafedra is not None:
        con.execute("UPDATE users SET kafedra=? WHERE id=?", (body.kafedra.strip() or None, uid))
    if body.group_ids is not None:
        con.execute("DELETE FROM teacher_groups WHERE user_id=?", (uid,))
        for g in body.group_ids:
            con.execute("INSERT OR IGNORE INTO teacher_groups VALUES(?,?)", (uid, g))
    con.commit()
    SEC.audit(con, u, "foydalanuvchi_ozgartirildi", {"login": t["login"]}, ip(request))
    return {"ok": True}


@app.delete("/api/admin/users/{uid}", tags=["Administrator"])
def reject_registration(uid: int, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    t = con.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not t:
        raise HTTPException(404, "Foydalanuvchi topilmadi")
    if t["active"] or not t["self_reg"]:
        raise HTTPException(400, "Faqat tasdiq kutayotgan arizani o‘chirish mumkin. Faol hisobni bloklang.")
    con.execute("DELETE FROM users WHERE id=?", (uid,))
    con.commit()
    SEC.audit(con, u, "royxat_rad_etildi", {"login": t["login"]}, ip(request))
    return {"ok": True}


@app.get("/api/admin/groups", tags=["Administrator"])
def list_groups(u=Depends(admin_dep), con=Depends(get_con)):
    cm = A.consent_map(con)
    rows = con.execute("""SELECT g.*, f.name fname, (SELECT COUNT(*) FROM students s WHERE s.group_id=g.id) n
        FROM groups_ g LEFT JOIN faculties f ON f.id=g.faculty_id ORDER BY f.name, g.name""").fetchall()
    out = []
    for r in rows:
        ids = [x["id"] for x in con.execute("SELECT id FROM students WHERE group_id=?", (r["id"],))]
        out.append({**dict(r), "consented": sum(1 for i in ids if cm.get(i))})
    return {"groups": out, "faculties": [dict(f) for f in con.execute("SELECT * FROM faculties ORDER BY name")]}


class GroupPatch(BaseModel):
    cohort: Optional[str] = None
    course: Optional[int] = None
    direction: Optional[str] = None
    faculty: Optional[str] = None


@app.patch("/api/admin/groups/{gid}", tags=["Administrator"])
def patch_group(gid: int, body: GroupPatch, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    if body.cohort is not None:
        con.execute("UPDATE groups_ SET cohort=? WHERE id=?", (body.cohort or None, gid))
    if body.course is not None:
        con.execute("UPDATE groups_ SET course=? WHERE id=?", (body.course, gid))
    if body.direction is not None:
        con.execute("UPDATE groups_ SET direction=? WHERE id=?", (body.direction or None, gid))
    if body.faculty:
        con.execute("UPDATE groups_ SET faculty_id=? WHERE id=?", (importer.get_or_create(con, "faculties", body.faculty), gid))
    con.commit()
    SEC.audit(con, u, "guruh_ozgartirildi", {"id": gid, **body.model_dump(exclude_none=True)}, ip(request))
    return {"ok": True}


class SettingsIn(BaseModel):
    weights: Optional[list[float]] = None
    min_group_n: Optional[int] = None
    signal_threshold: Optional[float] = None
    retention_days: Optional[int] = None
    institution: Optional[str] = None
    consent_version: Optional[str] = None


@app.get("/api/admin/settings", tags=["Administrator"])
def get_settings(u=Depends(admin_dep), con=Depends(get_con)):
    rows = {r["key"]: r["value"] for r in con.execute("SELECT * FROM settings WHERE key!='pseudo_secret'")}
    rows["weights"] = json.loads(rows["weights"])
    return rows


@app.put("/api/admin/settings", tags=["Administrator"])
def put_settings(body: SettingsIn, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    if body.weights is not None:
        try:
            R.check_weights(body.weights)
        except ValueError as e:
            raise HTTPException(400, str(e))
        db.set_setting(con, "weights", json.dumps([round(x, 6) for x in body.weights]))
    if body.min_group_n is not None:
        if body.min_group_n < 5:
            raise HTTPException(400, "Anonimlik chegarasi 5 dan kam bo‘lmasligi kerak (T4)")
        db.set_setting(con, "min_group_n", body.min_group_n)
    if body.signal_threshold is not None:
        if not 0 < body.signal_threshold < 1:
            raise HTTPException(400, "Signal chegarasi 0 va 1 oralig‘ida bo‘lishi kerak")
        db.set_setting(con, "signal_threshold", body.signal_threshold)
    if body.retention_days is not None:
        if body.retention_days < 30:
            raise HTTPException(400, "Saqlash muddati kamida 30 kun")
        db.set_setting(con, "retention_days", body.retention_days)
    if body.institution is not None:
        db.set_setting(con, "institution", body.institution)
    if body.consent_version is not None:
        db.set_setting(con, "consent_version", body.consent_version)
    con.commit()
    SEC.audit(con, u, "sozlamalar_ozgartirildi", body.model_dump(exclude_none=True), ip(request))
    return {"ok": True}


class AhpIn(BaseModel):
    matrix: list[list[float]]
    apply: bool = False


@app.post("/api/admin/ahp", tags=["Administrator"])
def ahp(body: AhpIn, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    try:
        res = S.ahp(body.matrix)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if body.apply:
        if not res["consistent"]:
            raise HTTPException(400, f"Muvofiqlik nisbati CR = {res['CR']:.3f} ≥ 0,10: baholarni qayta ko‘rib chiqing")
        w = [round(x, 4) for x in res["weights"]]
        w[-1] = round(1 - sum(w[:-1]), 4)
        db.set_setting(con, "weights", json.dumps(w))
        con.commit()
        SEC.audit(con, u, "ahp_vaznlar_qollandi", {"w": w, "CR": res["CR"]}, ip(request))
    return res


@app.post("/api/admin/signals/refresh", tags=["Administrator"])
def signals_refresh(period_id: Optional[int] = None, u=Depends(admin_dep), con=Depends(get_con)):
    p = latest_period(con, period_id)
    return {"created": A.refresh_signals(con, p["id"])}


@app.get("/api/admin/audit", tags=["Administrator"])
def audit_log(limit: int = Query(100, le=1000), offset: int = 0, q: Optional[str] = None,
              u=Depends(admin_dep), con=Depends(get_con)):
    if q:
        rows = con.execute("SELECT * FROM audit_log WHERE action LIKE ? OR login LIKE ? ORDER BY id DESC LIMIT ? OFFSET ?",
                           (f"%{q}%", f"%{q}%", limit, offset)).fetchall()
    else:
        rows = con.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
    return [dict(r) for r in rows]


@app.post("/api/admin/retention/purge", tags=["Administrator"])
def purge(request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    """Saqlash muddati o‘tgan o‘lchov davrlari va jurnal yozuvlarini o‘chirish (T8)."""
    from datetime import datetime, timedelta, timezone
    days = int(db.get_setting(con, "retention_days", "1095"))
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).date().isoformat()
    old = con.execute("SELECT id FROM periods WHERE start_date IS NOT NULL AND start_date < ?", (cutoff,)).fetchall()
    for p in old:
        con.execute("DELETE FROM periods WHERE id=?", (p["id"],))
    n_log = con.execute("DELETE FROM audit_log WHERE ts < ?", (cutoff,)).rowcount
    con.commit()
    SEC.audit(con, u, "muddati_otgan_malumotlar_tozalandi", {"davrlar": len(old), "jurnal": n_log}, ip(request))
    return {"periods_deleted": len(old), "audit_deleted": n_log, "cutoff": cutoff}


@app.post("/api/admin/demo/{action}", tags=["Administrator"])
def demo_action(action: str, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    if action == "clear":
        demo.clear_all(con)
    elif action == "load":
        if con.execute("SELECT COUNT(*) FROM students").fetchone()[0]:
            raise HTTPException(400, "Bazada ma’lumot bor. Avval tozalang.")
        demo.load(con)
        if RH:
            RH.ensure(con)
    else:
        raise HTTPException(404, "Noma’lum amal")
    SEC.audit(con, u, f"demo_{action}", None, ip(request))
    return {"ok": True}


class KeyIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)


@app.get("/api/admin/apikeys", tags=["Administrator"])
def list_keys(u=Depends(admin_dep), con=Depends(get_con)):
    return [dict(r) for r in con.execute("SELECT id,name,created_at,active FROM api_keys ORDER BY id DESC")]


@app.post("/api/admin/apikeys", tags=["Administrator"])
def add_key(body: KeyIn, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    k = "re_" + secrets.token_urlsafe(24)
    con.execute("INSERT INTO api_keys(name,key_hash,created_at) VALUES(?,?,?)", (body.name, SEC.hash_key(k), db.now()))
    con.commit()
    SEC.audit(con, u, "api_kalit_yaratildi", {"nomi": body.name}, ip(request))
    return {"key": k, "note": "Kalit faqat bir marta ko‘rsatiladi. Uni xavfsiz joyda saqlang."}


@app.delete("/api/admin/apikeys/{kid}", tags=["Administrator"])
def del_key(kid: int, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    con.execute("UPDATE api_keys SET active=0 WHERE id=?", (kid,))
    con.commit()
    SEC.audit(con, u, "api_kalit_bekor_qilindi", {"id": kid}, ip(request))
    return {"ok": True}


# ------------------------------------------------------------------ LMS integratsiyasi (API)
class ApiRecord(BaseModel):
    id: str
    guruh: Optional[str] = None
    fakultet: Optional[str] = None
    rozilik: Optional[bool] = None
    values: dict[str, float]


class ApiBatch(BaseModel):
    period_id: int
    records: list[ApiRecord] = Field(max_length=5000)


@app.post("/api/v1/integratsiya/olchovlar", tags=["LMS integratsiyasi"])
def api_ingest(body: ApiBatch, request: Request, x_api_key: str = Header(...), con=Depends(get_con)):
    """Moodle/HEMIS kabi tizimlardan indikator qiymatlarini qabul qilish (X-API-Key sarlavhasi bilan)."""
    k = con.execute("SELECT * FROM api_keys WHERE key_hash=? AND active=1", (SEC.hash_key(x_api_key),)).fetchone()
    if not k:
        raise HTTPException(401, "API kaliti noto‘g‘ri")
    latest_period(con, body.period_id)
    headers = ["id", "guruh", "fakultet", "rozilik"] + [i.code for i in R.INDICATORS]
    rows = [[r.id, r.guruh or "", r.fakultet or "", "" if r.rozilik is None else str(int(r.rozilik))] +
            ["" if r.values.get(i.code) is None else str(r.values[i.code]) for i in R.INDICATORS] for r in body.records]
    unknown = sorted({c for r in body.records for c in r.values} - set(R.IND_BY_CODE))
    res = importer.run_import(con, headers, rows, {h: h for h in headers}, body.period_id,
                              db.get_setting(con, "consent_version"))
    res["ignored_indicators"] = unknown
    con.execute("INSERT INTO imports(filename,period_id,rows_total,rows_ok,rows_err,user_id,created_at) VALUES(?,?,?,?,?,?,?)",
                (f"API: {k['name']}", body.period_id, res["rows_total"], res["rows_ok"], res["rows_err"], None, db.now()))
    con.commit()
    A.refresh_signals(con, body.period_id)
    SEC.audit(con, None, "api_import", {"kalit": k["name"], "qatorlar": res["rows_ok"]}, ip(request))
    return res


# ------------------------------------------------------------------ fan testlari
from datetime import datetime as _dt, timedelta as _td, timezone as _tz  # noqa: E402

TEST_EDITORS = ("rahbariyat", "admin", "oqituvchi")  # o‘qituvchi faqat o‘zi yuklagan testlarni boshqaradi va ko‘radi
GRACE_SEC = 60


class BankIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    subject: Optional[str] = Field(default=None, max_length=200)
    per_attempt: int = Field(default=25, ge=1, le=500)
    time_min: int = Field(default=30, ge=0, le=600)
    pass_pct: int = Field(default=56, ge=0, le=100)
    max_attempts: int = Field(default=1, ge=1, le=20)
    max_ball: float = Field(default=50, gt=0, le=1000)
    examiner: Optional[str] = Field(default=None, max_length=200)
    teacher_name: Optional[str] = Field(default=None, max_length=200)
    show_answers: bool = True
    active: bool = False
    group_ids: Optional[list[int]] = None
    opens_at: Optional[str] = Field(default=None, max_length=30)   # mahalliy vaqt «2026-12-10T09:00»
    closes_at: Optional[str] = Field(default=None, max_length=30)
    access_code: Optional[str] = Field(default=None, max_length=20)
    room: Optional[str] = Field(default=None, max_length=100)
    mode: Optional[str] = Field(default=None, pattern=r"^(exam|practice)$")
    mix: Optional[str] = Field(default=None, pattern=r"^(random|balanced)$")
    max_leaves: Optional[int] = Field(default=None, ge=0, le=50)
    credits: Optional[float] = Field(default=None, ge=0, le=60)


class BankPatch(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    subject: Optional[str] = Field(default=None, max_length=200)
    per_attempt: Optional[int] = Field(default=None, ge=1, le=500)
    time_min: Optional[int] = Field(default=None, ge=0, le=600)
    pass_pct: Optional[int] = Field(default=None, ge=0, le=100)
    max_attempts: Optional[int] = Field(default=None, ge=1, le=20)
    max_ball: Optional[float] = Field(default=None, gt=0, le=1000)
    examiner: Optional[str] = Field(default=None, max_length=200)
    teacher_name: Optional[str] = Field(default=None, max_length=200)
    show_answers: Optional[bool] = None
    active: Optional[bool] = None
    group_ids: Optional[list[int]] = None
    all_groups: bool = False
    opens_at: Optional[str] = Field(default=None, max_length=30)   # mahalliy vaqt «2026-12-10T09:00»
    closes_at: Optional[str] = Field(default=None, max_length=30)
    access_code: Optional[str] = Field(default=None, max_length=20)
    room: Optional[str] = Field(default=None, max_length=100)
    mode: Optional[str] = Field(default=None, pattern=r"^(exam|practice)$")
    mix: Optional[str] = Field(default=None, pattern=r"^(random|balanced)$")
    max_leaves: Optional[int] = Field(default=None, ge=0, le=50)
    credits: Optional[float] = Field(default=None, ge=0, le=60)


class QuestionIn(BaseModel):
    text: str = Field(min_length=2, max_length=4000)
    options: list[str] = []
    correct: int = 0
    qtype: str = Field(default="single", pattern=r"^(single|multi|text)$")
    corrects: Optional[list[int]] = None
    answers: Optional[list[str]] = None
    difficulty: Optional[int] = None
    image: Optional[str] = None


class AnswersIn(BaseModel):
    answers: list  # har bir savol uchun: variant raqami, variantlar ro‘yxati (bir nechta javob) yoki matn
    final: bool = False


BANK_TEXT = ("examiner", "teacher_name", "subject", "access_code", "room")


def _bank_extra(body, partial=False):
    """Imtihon oynasi, kirish kodi, xona, rejim va halollik sozlamalari (mahalliy vaqt → UTC)."""
    d = {}
    for k in ("opens_at", "closes_at"):
        v = getattr(body, k)
        if v is not None or not partial:
            d[k] = _utc_from_local(v) if v else None
    for k in ("access_code", "room"):
        v = getattr(body, k)
        if v is not None or not partial:
            d[k] = (v or "").strip() or None
    if body.mode is not None or not partial:
        d["mode"] = body.mode or "exam"
    if body.mix is not None or not partial:
        d["mix"] = None if (body.mix or "random") == "random" else body.mix
    if body.max_leaves is not None or not partial:
        d["max_leaves"] = body.max_leaves or None
    if body.credits is not None or not partial:
        d["credits"] = body.credits or 0
    if d.get("opens_at") and d.get("closes_at") and d["closes_at"] <= d["opens_at"]:
        raise HTTPException(400, "Tugash vaqti boshlanish vaqtidan keyin bo‘lishi kerak")
    return d


def _q_insert(con, bid, q):
    extra = q.get("corrects") if q.get("qtype") == "multi" else q.get("answers") if q.get("qtype") == "text" else None
    return con.execute("INSERT INTO test_questions(bank_id,text,options,correct,qtype,answer_text,difficulty,image) VALUES(?,?,?,?,?,?,?,?)",
                       (bid, q["text"], json.dumps(q["options"], ensure_ascii=False), q["correct"], q.get("qtype") or "single",
                        json.dumps(extra, ensure_ascii=False) if extra is not None else None, q.get("difficulty"), q.get("image")))


def _qkey(r):
    """Savol kaliti (faqat serverda): turi, to‘g‘ri variant(lar) yoki qabul qilinadigan matnlar."""
    t = (r["qtype"] if "qtype" in r.keys() else None) or "single"
    extra = json.loads(r["answer_text"]) if "answer_text" in r.keys() and r["answer_text"] else None
    k = {"qtype": t, "correct": r["correct"]}
    if t == "multi":
        k["corrects"] = extra or [r["correct"]]
    if t == "text":
        k["answers"] = extra or []
    return k


def _keys(con, qids):
    return {r["id"]: _qkey(r) for r in con.execute(
        f"SELECT * FROM test_questions WHERE id IN ({','.join('?' * len(qids)) or 'NULL'})", list(qids))}


def _window(b):
    """Imtihon oynasi holati: kutilmoqda / ochiq / yopilgan."""
    now = _dt.now(_tz.utc)
    if b["opens_at"] and now < _parse_ts(b["opens_at"]):
        return "upcoming"
    if b["closes_at"] and now > _parse_ts(b["closes_at"]):
        return "closed"
    return "open"


def _bank(con, bid, u=None):
    """u berilsa – tahrirlash/natija huquqi tekshiriladi: o‘qituvchi faqat o‘zi yaratgan testga kira oladi."""
    b = con.execute("SELECT * FROM test_banks WHERE id=?", (bid,)).fetchone()
    if not b or (u is not None and u["role"] == "oqituvchi" and b["created_by"] != u["id"]):
        raise HTTPException(404, "Test topilmadi")
    if b["deleted_at"] and (u is None or u["role"] != "admin"):  # o‘chirilgan test faqat administrator statistikasida qoladi
        raise HTTPException(404, "Test topilmadi")
    return b


def _bank_json(con, b):
    d = dict(b)
    d["group_ids"] = json.loads(b["group_ids"]) if b["group_ids"] else None
    d["questions"] = con.execute("SELECT COUNT(*) c FROM test_questions WHERE bank_id=?", (b["id"],)).fetchone()["c"]
    r = con.execute("SELECT COUNT(*) n, AVG(score) avg FROM test_attempts WHERE bank_id=? AND finished_at IS NOT NULL", (b["id"],)).fetchone()
    d["attempts"], d["avg"] = r["n"], r["avg"]
    d["opens_local"], d["closes_local"] = _iso_local(b["opens_at"]), _iso_local(b["closes_at"])
    d["window"] = _window(b)
    d["mode"] = b["mode"] or "exam"
    return d


def _iso_local(ts):
    """UTC → «2026-12-10T09:00» (input[type=datetime-local] uchun)."""
    try:
        return (_parse_ts(ts) + _td(hours=config.TZ_HOURS)).strftime("%Y-%m-%dT%H:%M") if ts else None
    except Exception:
        return None


def _student_group(con, u):
    if not u["student_id"]:
        return None
    r = con.execute("SELECT group_id FROM students WHERE id=?", (u["student_id"],)).fetchone()
    return r["group_id"] if r else None


def _parse_ts(s):
    return _dt.fromisoformat(s) if s else None


def _finish(con, a, answers=None):
    """Urinishni yakunlash va baholash (to‘g‘ri javoblar faqat serverda)."""
    items = json.loads(a["items"])
    ans = answers if answers is not None else json.loads(a["answers"])
    ok = FT.grade(items, ans, _keys(con, [it["q"] for it in items]))
    score = round(100 * ok / len(items), 1) if items else 0.0
    con.execute("UPDATE test_attempts SET answers=?, correct=?, score=?, finished_at=? WHERE id=?",
                (json.dumps(ans), ok, score, db.now(), a["id"]))
    con.commit()


def _expire_overdue(con, where="1=1", args=()):
    now = _dt.now(_tz.utc)
    for a in con.execute(f"SELECT * FROM test_attempts WHERE finished_at IS NULL AND deadline IS NOT NULL AND {where}", args).fetchall():
        if now > _parse_ts(a["deadline"]) + _td(seconds=GRACE_SEC):
            _finish(con, a)


def _visible_bank(b, gid):
    if not b["active"]:
        return False
    gids = json.loads(b["group_ids"]) if b["group_ids"] else None
    return gids is None or gid in gids


def _stats(rows, pass_pct):
    sc = [r["score"] for r in rows]
    if not sc:
        return {"n": 0}
    marks = {5: 0, 4: 0, 3: 0, 2: 0}
    for v in sc:
        marks[FT.mark(v)] += 1
    return {"n": len(sc), "avg": round(sum(sc) / len(sc), 1), "min": min(sc), "max": max(sc),
            "passed": sum(1 for v in sc if v >= pass_pct), "marks": marks}


def _final_attempts(con, bid, group_ids=None):
    """Har bir talabaning eng yaxshi yakunlangan urinishi."""
    q = """SELECT a.*, u.full_name, u.login, u.student_id, s.group_id, g.name gname, g.direction, g.course, f.name fname FROM test_attempts a
           JOIN users u ON u.id=a.user_id LEFT JOIN students s ON s.id=u.student_id LEFT JOIN groups_ g ON g.id=s.group_id
           LEFT JOIN faculties f ON f.id=g.faculty_id
           WHERE a.bank_id=? AND a.finished_at IS NOT NULL AND a.annulled=0"""
    best, cnt = {}, {}
    for r in con.execute(q, (bid,)).fetchall():
        if group_ids is not None and r["group_id"] not in group_ids:
            continue
        cnt[r["user_id"]] = cnt.get(r["user_id"], 0) + 1
        if r["user_id"] not in best or r["score"] > best[r["user_id"]]["score"]:
            best[r["user_id"]] = r
    return [dict(r, n_attempts=cnt[k]) for k, r in best.items()]


def _minutes(a, b):
    try:
        return max(1, round((_parse_ts(b) - _parse_ts(a)).total_seconds() / 60))
    except Exception:
        return None


def _local(ts):
    """UTC vaqtni mahalliy vaqtga (config.TZ_HOURS) o‘tkazish: 22.05.2026 15:13"""
    try:
        return (_parse_ts(ts) + _td(hours=config.TZ_HOURS)).strftime("%d.%m.%Y %H:%M")
    except Exception:
        return ""


def _device(ua):
    """Brauzer qatoridan qisqa qurilma nomi (halollik nazorati uchun)."""
    ua = ua or ""
    os_ = next((n for k, n in (("Android", "Android"), ("iPhone", "iPhone"), ("iPad", "iPad"), ("Windows", "Windows"),
                                 ("Mac OS", "macOS"), ("Linux", "Linux")) if k in ua), "")
    br = next((n for k, n in (("Edg/", "Edge"), ("OPR/", "Opera"), ("YaBrowser", "Yandex"), ("Chrome/", "Chrome"),
                                ("Firefox/", "Firefox"), ("Safari/", "Safari")) if k in ua), "")
    return " · ".join(x for x in (os_, br) if x)


def _student_rows(rows, b):
    pass_pct, mb = b["pass_pct"], b["max_ball"] or 50
    ip_users = {}
    for r in rows:  # bitta IP manzildan bir nechta talaba topshirgan bo‘lsa – ogohlantirish
        if r["ip"]:
            ip_users[r["ip"]] = ip_users.get(r["ip"], 0) + 1
    return sorted(({"name": r["full_name"] or r["login"], "login": r["login"], "student_id": r["student_id"], "faculty": r["fname"], "direction": r["direction"],
                    "course": r["course"], "group": r["gname"], "score": r["score"], "correct": r["correct"], "total": r["total"],
                    "ball": round(r["score"] * mb / 100, 1), "ip": r["ip"] or "", "started": _local(r["started_at"]), "finished": _local(r["finished_at"]),
                    "minutes": _minutes(r["started_at"], r["finished_at"]),
                    "mark": FT.mark(r["score"]), "passed": r["score"] >= pass_pct, "attempts": r["n_attempts"],
                    "started_at": r["started_at"], "finished_at": r["finished_at"],
                    "leaves": r["leaves"] or 0, "device": _device(r["ua"]), "auto_finished": "auto" in (r["events"] or ""),
                    "shared_ip": bool(r["ip"]) and ip_users.get(r["ip"], 0) > 1}
                   for r in rows), key=lambda x: (x["group"] or "", x["name"]))


@app.get("/api/tests/banks", tags=["Fan testlari"])
def tests_banks(u=Depends(role(*TEST_EDITORS)), con=Depends(get_con)):
    _expire_overdue(con)
    groups = [dict(id=r["id"], name=r["name"]) for r in con.execute("SELECT id,name FROM groups_ ORDER BY name")]
    if u["role"] == "oqituvchi":
        mine = _teacher_groups(con, u)
        groups = [dict(g, mine=True) for g in groups if g["id"] in mine] + [g for g in groups if g["id"] not in mine]
        rows = con.execute("SELECT * FROM test_banks WHERE created_by=? AND deleted_at IS NULL ORDER BY id DESC", (u["id"],)).fetchall()
    else:
        rows = con.execute("SELECT * FROM test_banks WHERE deleted_at IS NULL ORDER BY id DESC").fetchall()
    return {"banks": [_bank_json(con, b) for b in rows], "groups": groups}


@app.post("/api/tests/banks", tags=["Fan testlari"])
def tests_bank_add(body: BankIn, request: Request, u=Depends(role(*TEST_EDITORS)), con=Depends(get_con)):
    if u["role"] == "oqituvchi" and not body.group_ids:
        raise HTTPException(400, "Test qaysi guruh(lar) uchun ekanini tanlang")
    cur = con.execute("""INSERT INTO test_banks(title,subject,per_attempt,time_min,pass_pct,max_attempts,max_ball,examiner,teacher_name,created_by_name,show_answers,active,group_ids,created_by,created_at)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (body.title.strip(), (body.subject or "").strip() or None, body.per_attempt, body.time_min,
                                           body.pass_pct, body.max_attempts, body.max_ball, (body.examiner or "").strip() or None,
                                           (body.teacher_name or "").strip() or None, u["full_name"] or u["login"], int(body.show_answers), int(body.active),
                                           json.dumps(body.group_ids) if body.group_ids else None, u["id"], db.now()))
    ex = _bank_extra(body)
    con.execute(f"UPDATE test_banks SET {', '.join(k + '=?' for k in ex)} WHERE id=?", (*ex.values(), cur.lastrowid))
    con.commit()
    SEC.audit(con, u, "test_yaratildi", {"test": body.title}, ip(request))
    return {"ok": True, "id": cur.lastrowid}


@app.patch("/api/tests/banks/{bid}", tags=["Fan testlari"])
def tests_bank_patch(bid: int, body: BankPatch, request: Request, u=Depends(role(*TEST_EDITORS)), con=Depends(get_con)):
    b = _bank(con, bid, u)
    skip = ("group_ids", "all_groups", "opens_at", "closes_at", "access_code", "room", "mode", "mix", "max_leaves")
    upd = {k: v for k, v in body.model_dump().items() if v is not None and k not in skip}
    upd.update(_bank_extra(body, partial=True))
    for k in ("examiner", "teacher_name", "subject"):
        if k in upd:
            upd[k] = upd[k].strip() or None
    for k in ("show_answers", "active"):
        if k in upd:
            upd[k] = int(upd[k])
    if u["role"] == "oqituvchi" and (body.all_groups or body.group_ids == []):
        raise HTTPException(400, "Test qaysi guruh(lar) uchun ekanini tanlang")
    if body.all_groups:
        upd["group_ids"] = None
    elif body.group_ids is not None:
        upd["group_ids"] = json.dumps(body.group_ids) if body.group_ids else None
    if upd.get("active") == 1:
        n = con.execute("SELECT COUNT(*) c FROM test_questions WHERE bank_id=?", (bid,)).fetchone()["c"]
        if n == 0:
            raise HTTPException(400, "Testni faollashtirishdan oldin savollar qo‘shing")
    if upd:
        con.execute(f"UPDATE test_banks SET {', '.join(k + '=?' for k in upd)} WHERE id=?", (*upd.values(), bid))
        con.commit()
    SEC.audit(con, u, "test_ozgartirildi", {"test": b["title"], **{k: v for k, v in upd.items() if k not in ("group_ids", "access_code")}}, ip(request))
    return {"ok": True}


@app.delete("/api/tests/banks/{bid}", tags=["Fan testlari"])
def tests_bank_delete(bid: int, request: Request, u=Depends(role(*TEST_EDITORS)), con=Depends(get_con)):
    b = _bank(con, bid, u)
    # natijalar yo‘qolmasligi uchun test faqat yashiriladi: administrator statistikasida saqlanib qoladi
    con.execute("UPDATE test_banks SET deleted_at=?, active=0 WHERE id=?", (db.now(), bid))
    con.commit()
    SEC.audit(con, u, "test_ochirildi", {"test": b["title"]}, ip(request))
    return {"ok": True}


@app.get("/api/tests/banks/{bid}/questions", tags=["Fan testlari"])
def tests_questions(bid: int, u=Depends(role(*TEST_EDITORS)), con=Depends(get_con)):
    b = _bank(con, bid, u)
    qs = [{"id": r["id"], "text": r["text"], "options": json.loads(r["options"]), "correct": r["correct"], "image": r["image"],
           "difficulty": r["difficulty"], **_qkey(r)}
          for r in con.execute("SELECT * FROM test_questions WHERE bank_id=? ORDER BY id", (bid,))]
    return {"bank": _bank_json(con, b), "questions": qs}


@app.post("/api/tests/banks/{bid}/questions", tags=["Fan testlari"])
def tests_question_add(bid: int, body: QuestionIn, request: Request, u=Depends(role(*TEST_EDITORS)), con=Depends(get_con)):
    _bank(con, bid, u)
    try:
        q = FT.clean_question(body.text, body.options, body.correct, body.qtype, body.corrects, body.answers, body.difficulty, body.image)
    except ValueError as e:
        raise HTTPException(400, str(e))
    cur = _q_insert(con, bid, q)
    con.commit()
    return {"ok": True, "id": cur.lastrowid}


@app.delete("/api/tests/questions/{qid}", tags=["Fan testlari"])
def tests_question_delete(qid: int, u=Depends(role(*TEST_EDITORS)), con=Depends(get_con)):
    q = con.execute("SELECT bank_id FROM test_questions WHERE id=?", (qid,)).fetchone()
    if q:
        _bank(con, q["bank_id"], u)
    con.execute("DELETE FROM test_questions WHERE id=?", (qid,))
    if q:
        _drop_stale_attempts(con, q["bank_id"])
    con.commit()
    return {"ok": True}


def _drop_stale_attempts(con, bid):
    """Savollar o‘chirilsa yoki qayta yuklansa, tugallanmagan urinishlar eski savollarga bog‘liq bo‘lib qoladi
    (talabada savol va variantlar o‘rnida «—» chiqadi). Bunday urinishlar o‘chiriladi: talaba testni yangidan boshlaydi."""
    ids = {r["id"] for r in con.execute("SELECT id FROM test_questions WHERE bank_id=?", (bid,))}
    for a in con.execute("SELECT id, items FROM test_attempts WHERE bank_id=? AND finished_at IS NULL", (bid,)).fetchall():
        if any(it.get("q") not in ids for it in json.loads(a["items"] or "[]")):
            con.execute("DELETE FROM test_attempts WHERE id=?", (a["id"],))


@app.post("/api/tests/banks/{bid}/import", tags=["Fan testlari"])
async def tests_import(bid: int, request: Request, file: UploadFile = File(...), replace: bool = Query(False),
                       u=Depends(role(*TEST_EDITORS)), con=Depends(get_con)):
    b = _bank(con, bid, u)
    data = await file.read()
    try:
        qs, errs = FT.parse_file(file.filename or "fayl.txt", data)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(400, f"Faylni o‘qib bo‘lmadi: {e}")
    if not qs:
        raise HTTPException(400, "Faylda birorta ham to‘g‘ri tuzilgan savol topilmadi. Namuna formatini tekshiring.")
    if replace:
        con.execute("DELETE FROM test_questions WHERE bank_id=?", (bid,))
    for q in qs:
        _q_insert(con, bid, q)
    if replace:  # yangi savollar eski id larni qayta olishi mumkin: tugallanmagan urinishlar yangidan boshlanadi
        con.execute("DELETE FROM test_attempts WHERE bank_id=? AND finished_at IS NULL", (bid,))
    con.commit()
    SEC.audit(con, u, "test_savollari_yuklandi", {"test": b["title"], "fayl": file.filename, "savollar": len(qs), "xatolar": len(errs)}, ip(request))
    return {"ok": True, "added": len(qs), "errors": errs[:50], "errors_total": len(errs)}


@app.get("/api/tests/banks/{bid}/results", tags=["Fan testlari"])
def tests_results(bid: int, u=Depends(role(*TEST_EDITORS)), con=Depends(get_con)):
    """Fan testi natijalari: talabalar ro‘yxati (F.I.Sh., fakultet, yo‘nalish, kurs, guruh), guruhlar kesimi
    va savollar tahlili. Admin va rahbariyat – barcha testlar, o‘qituvchi – faqat o‘zi yuklagan testlar (T8)."""
    b = _bank(con, bid, u)
    _expire_overdue(con, "bank_id=?", (bid,))
    rows = _final_attempts(con, bid)
    by_group = {}
    for r in rows:
        by_group.setdefault(r["gname"] or "—", []).append(r)
    groups = [{"name": k, **_stats(v, b["pass_pct"])} for k, v in sorted(by_group.items())]
    # savollar tahlili: qiyinlik (p), ajrata olish (D) va ogohlantirishlar
    keys = {r["id"]: _qkey(r) for r in con.execute("SELECT * FROM test_questions WHERE bank_id=?", (bid,))}
    pairs = {}
    for r in rows:
        items, ans = json.loads(r["items"]), json.loads(r["answers"])
        for i, it in enumerate(items):
            pairs.setdefault(it["q"], []).append((r["score"], FT.is_correct(it, ans[i] if i < len(ans) else None, keys.get(it["q"]))))
    ia = FT.item_analysis(pairs)
    texts = {r["id"]: (r["text"], r["qtype"] or "single", r["difficulty"]) for r in con.execute(
        "SELECT id,text,qtype,difficulty FROM test_questions WHERE bank_id=?", (bid,))}
    items = sorted(({"id": q, "text": texts[q][0][:200], "qtype": texts[q][1], "difficulty": texts[q][2], "shown": v["n"],
                     "p": v["p"], "d": v["d"], "flags": v["flags"]} for q, v in ia.items() if q in texts), key=lambda x: x["p"])
    out = {"bank": _bank_json(con, b), "total": _stats(rows, b["pass_pct"]), "groups": groups,
           "items": items[:15] + (items[-5:] if len(items) > 20 else []), "all_items": items,
           "flagged": sum(1 for x in items if x["flags"])}
    out["students"] = _student_rows(rows, b)
    return out


FT_TXT = {
    "uz": {"title": "Fan testi natijalari", "inst": "Muassasa", "test": "Test", "subject": "Fan", "made": "Yuklab olindi", "by": "Yuklab oluvchi",
           "q": "Har bir talabaga savollar", "pass": "O‘tish chegarasi, %", "s1": "Natijalar", "s2": "Guruhlar", "s3": "Savollar tahlili",
           "cols": ["Imtihon", "Talaba", "Guruh", "Fakultet", "Yo‘nalish", "Kurs", "IP manzil", "Urinishlar", "To‘g‘ri", "Ball", "Foiz",
                    "Baho", "Holat", "Boshlandi", "Vaqt", "Tugadi"], "min": "daqiqa",
           "gcols": ["Guruh", "Topshirganlar", "O‘rtacha, %", "Eng past, %", "Eng yuqori, %", "O‘tganlar", "«5»", "«4»", "«3»", "«2»"],
           "qcols": ["Savol", "Necha marta berildi", "To‘g‘ri javoblar ulushi (p)"], "ok": "o‘tdi", "no": "o‘tmadi"},
    "ru": {"title": "Результаты предметного теста", "inst": "Учреждение", "test": "Тест", "subject": "Предмет", "made": "Выгружено", "by": "Выгрузил",
           "q": "Вопросов каждому студенту", "pass": "Проходной порог, %", "s1": "Результаты", "s2": "Группы", "s3": "Анализ вопросов",
           "cols": ["Экзамен", "Студент", "Группа", "Факультет", "Направление", "Курс", "IP-адрес", "Попытки", "Верно", "Балл", "Процент",
                    "Оценка", "Статус", "Начат", "Время", "Завершён"], "min": "мин.",
           "gcols": ["Группа", "Сдавали", "Среднее, %", "Мин., %", "Макс., %", "Сдали", "«5»", "«4»", "«3»", "«2»"],
           "qcols": ["Вопрос", "Сколько раз выдан", "Доля верных ответов (p)"], "ok": "сдал", "no": "не сдал"},
    "en": {"title": "Subject test results", "inst": "Institution", "test": "Test", "subject": "Subject", "made": "Exported", "by": "Exported by",
           "q": "Questions per student", "pass": "Pass mark, %", "s1": "Results", "s2": "Groups", "s3": "Item analysis",
           "cols": ["Exam", "Student", "Group", "Faculty", "Programme", "Year", "IP address", "Attempts", "Correct", "Points", "Percent",
                    "Mark", "Status", "Started", "Time", "Finished"], "min": "min",
           "gcols": ["Group", "Took", "Average, %", "Min, %", "Max, %", "Passed", "«5»", "«4»", "«3»", "«2»"],
           "qcols": ["Question", "Times shown", "Share correct (p)"], "ok": "passed", "no": "failed"},
}


@app.get("/api/tests/banks/{bid}/export", tags=["Fan testlari"])
def tests_export(bid: int, request: Request, fmt: str = "xlsx", u=Depends(role(*TEST_EDITORS)),
                 con=Depends(get_con), lang: str = Depends(get_lang)):
    """Natijalarni Excel yoki CSV ko‘rinishida yuklab olish (o‘qituvchi – faqat o‘z guruhlari)."""
    d = tests_results(bid, u, con)
    T, b = FT_TXT[lang], d["bank"]
    exam = b["title"] + (f" ({b['subject']})" if b["subject"] else "")
    rows = [T["cols"]] + [[exam, r["name"], r["group"] or "", r["faculty"] or "", r["direction"] or "", r["course"] or "", r["ip"],
                           r["attempts"], r["correct"], r["ball"], r["score"], r["mark"], T["ok"] if r["passed"] else T["no"],
                           r["started"], f"{r['minutes']} {T['min']}" if r["minutes"] else "", r["finished"]] for r in d["students"]]
    SEC.audit(con, u, "test_natijalari_yuklandi", {"test": b["title"], "format": fmt, "talabalar": len(d["students"])}, ip(request))
    fname = "test_natijalari_" + str(bid)
    if fmt == "csv":
        return Response(REP.to_csv(rows), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f"attachment; filename={fname}.csv"})
    if fmt != "xlsx":
        raise HTTPException(404, "Format: csv yoki xlsx")
    groups = [T["gcols"]] + [[g["name"], g["n"], g["avg"], g["min"], g["max"], g["passed"], *[g["marks"][m] for m in (5, 4, 3, 2)]] for g in d["groups"]]
    texts = {r["id"]: r["text"] for r in con.execute("SELECT id,text FROM test_questions WHERE bank_id=?", (bid,))}
    items = [T["qcols"]] + [[texts.get(q["id"], q["text"]), q["shown"], q["p"]] for q in d.get("all_items", d["items"])]
    meta_ = {"_title": T["title"], T["inst"]: db.get_setting(con, "institution"), T["test"]: b["title"], T["subject"]: b["subject"] or "",
             T["q"]: b["per_attempt"], T["pass"]: b["pass_pct"], T["made"]: _local(db.now()),
             T["by"]: u["full_name"] or u["login"], "_info_last": True}
    if is_demo(con):
        meta_["_warn"] = RTXT[lang]["warn"]
    st = d["students"]
    sc = [r["score"] for r in st if r["score"] is not None]
    data = _stamp(con, u, request, REP.to_xlsx(meta_, [(T["s1"], rows), (T["s2"], groups), (T["s3"], items)]), "test_results", bid, exam,
                  [["Test", b["title"]], ["Fan", b["subject"] or "—"], ["Talabalar", len(st)],
                   ["O‘rtacha natija, %", round(sum(sc) / len(sc), 1) if sc else "—"], ["O‘tganlar", sum(1 for r in st if r["passed"])]],
                  rows[0], rows[1:])
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f"attachment; filename={fname}.xlsx"})


@app.get("/api/tests/teacher", tags=["Fan testlari"])
def tests_teacher(u=Depends(role("oqituvchi")), con=Depends(get_con)):
    tg = _teacher_groups(con, u)
    banks = []
    for b in con.execute("SELECT * FROM test_banks WHERE deleted_at IS NULL ORDER BY id DESC").fetchall():
        gids = json.loads(b["group_ids"]) if b["group_ids"] else None
        if gids is None or tg & set(gids):
            banks.append(_bank_json(con, b))
    return {"banks": banks}


@app.get("/api/tests/student", tags=["Fan testlari"])
def tests_student(u=Depends(role("talaba")), con=Depends(get_con)):
    _expire_overdue(con, "user_id=?", (u["id"],))
    gid = _student_group(con, u)
    out = []
    for b in con.execute("SELECT * FROM test_banks WHERE active=1 AND deleted_at IS NULL ORDER BY id DESC").fetchall():
        if not _visible_bank(b, gid):
            continue
        att = con.execute("SELECT * FROM test_attempts WHERE bank_id=? AND user_id=? ORDER BY id", (b["id"], u["id"])).fetchall()
        done = [a for a in att if a["finished_at"]]
        open_ = next((a for a in att if not a["finished_at"]), None)
        nq = con.execute("SELECT COUNT(*) c FROM test_questions WHERE bank_id=?", (b["id"],)).fetchone()["c"]
        practice = (b["mode"] or "exam") == "practice"
        q = {} if practice else _qaydnoma_state(con, b, u["id"], done)
        out.append({**q, "id": b["id"], "title": b["title"], "subject": b["subject"], "questions": min(b["per_attempt"], nq),
                    "time_min": b["time_min"], "pass_pct": b["pass_pct"], "max_attempts": 999 if practice else b["max_attempts"],
                    "mode": b["mode"] or "exam", "window": _window(b), "opens": _local(b["opens_at"]) if b["opens_at"] else None,
                    "closes": _local(b["closes_at"]) if b["closes_at"] else None, "room": b["room"], "needs_code": bool(b["access_code"]),
                    "max_leaves": b["max_leaves"],
                    "used": len(done), "open_attempt": open_["id"] if open_ else None,
                    "attempts": [{"id": a["id"], "score": a["score"], "correct": a["correct"], "total": a["total"],
                                  "mark": FT.mark(a["score"]), "finished_at": a["finished_at"], "qaydnoma": a["qaydnoma"],
                                  "annulled": bool(a["annulled"])} for a in done]})
    return {"tests": out}


def _qaydnoma_state(con, b, uid, done):
    """Imtihon: 1-qaydnoma – oddiy; 2-qaydnoma – tayyorlikni tasdiqlash; 3-qaydnoma – kredit-modul to‘lovi cheki
    rahbariyat (dekanat / registrator ofisi) tomonidan tasdiqlangandan keyin ochiladi. Testdan o‘tgan talaba qayta topshirmaydi."""
    valid = [a for a in done if not a["annulled"]]
    passed = any((a["score"] or 0) >= b["pass_pct"] for a in valid)
    nxt = len(valid) + 1
    pay = con.execute("SELECT id,status,note,amount,created_at FROM test_payments WHERE bank_id=? AND user_id=? AND qaydnoma=? ORDER BY id DESC LIMIT 1",
                      (b["id"], uid, nxt)).fetchone() if nxt >= 3 else None
    price = float(db.get_setting(con, "credit_price", "0") or 0)
    return {"passed": passed, "next_qaydnoma": nxt, "need_ready": nxt == 2,
            "need_pay": nxt >= 3 and not (pay and pay["status"] == "tasdiqlandi"),
            "payment": dict(pay) if pay else None, "credits": b["credits"] or 0,
            "pay_amount": round((b["credits"] or 0) * price) if price else None,
            "pay_details": db.get_setting(con, "pay_details", "") if nxt >= 3 else None}


def _reveal(it, key):
    """To‘g‘ri javobni talaba ko‘rgan tartibda ko‘rsatish."""
    perm = it.get("perm") or []
    if key["qtype"] == "text":
        return {"correct_text": key.get("answers") or []}
    if key["qtype"] == "multi":
        return {"corrects": sorted(perm.index(c) for c in key.get("corrects") or [] if c in perm)}
    return {"correct": perm.index(key["correct"]) if key["correct"] in perm else None}


def _attempt_view(con, a, b):
    items = json.loads(a["items"])
    qs = {r["id"]: r for r in con.execute(
        f"SELECT * FROM test_questions WHERE id IN ({','.join('?' * len(items)) or 'NULL'})", [it["q"] for it in items])}
    finished = bool(a["finished_at"])
    reveal = finished and b["show_answers"]
    ans = json.loads(a["answers"])
    out_q = []
    for i, it in enumerate(items):
        q = qs.get(it["q"])
        if not q:
            out_q.append({"text": "—", "options": []})
            continue
        opts, key = json.loads(q["options"]), _qkey(q)
        d = {"text": q["text"], "options": [opts[k] for k in it["perm"] if k < len(opts)], "qtype": key["qtype"]}
        if q["image"]:
            d["image"] = q["image"]
        if reveal:
            d.update(_reveal(it, key))
            d["ok"] = FT.is_correct(it, ans[i] if i < len(ans) else None, key)
        out_q.append(d)
    res = {"id": a["id"], "bank": {"id": b["id"], "title": b["title"], "subject": b["subject"], "pass_pct": b["pass_pct"],
                                   "mode": b["mode"] or "exam", "max_leaves": b["max_leaves"]},
           "questions": out_q, "answers": ans, "deadline": a["deadline"], "finished": finished, "server_time": db.now(),
           "leaves": a["leaves"] or 0}
    if finished:
        res.update(score=a["score"], correct=a["correct"], total=a["total"], mark=FT.mark(a["score"]),
                   passed=a["score"] >= b["pass_pct"], show_answers=bool(b["show_answers"]))
        dn = {1: "oson", 2: "orta", 3: "qiyin"}
        wrong = {}
        for i, it in enumerate(items):
            q = qs.get(it["q"])
            if not q:
                continue
            if not FT.is_correct(it, ans[i] if i < len(ans) else None, _qkey(q)):
                k = dn.get(q["difficulty"], "noma")
                wrong[k] = wrong.get(k, 0) + 1
        keys = a.keys()
        res["feedback"] = TV.test_feedback(a["score"] or 0, b["pass_pct"], wrong, a["total"],
                                           qaydnoma=a["qaydnoma"] if "qaydnoma" in keys else None,
                                           practice=(b["mode"] or "exam") == "practice", max_attempts=b["max_attempts"] or 1)
    return res


@app.post("/api/tests/{bid}/start", tags=["Fan testlari"])
def tests_start(bid: int, request: Request, code: str = "", ready: int = 0, u=Depends(role("talaba")), con=Depends(get_con)):
    b = _bank(con, bid)
    if not _visible_bank(b, _student_group(con, u)):
        raise HTTPException(403, "Bu test siz uchun ochiq emas")
    _expire_overdue(con, "user_id=?", (u["id"],))
    _drop_stale_attempts(con, bid)
    con.commit()
    a = con.execute("SELECT * FROM test_attempts WHERE bank_id=? AND user_id=? AND finished_at IS NULL", (bid, u["id"])).fetchone()
    if not a:
        win = _window(b)
        if win == "upcoming":
            raise HTTPException(400, "Imtihon hali boshlanmagan")
        if win == "closed":
            raise HTTPException(400, "Imtihon vaqti tugagan")
        if b["access_code"] and code.strip().upper() != b["access_code"].strip().upper():
            SEC.audit(con, u, "test_kodi_xato", {"test": b["title"]}, ip(request))
            raise HTTPException(403, "Kirish kodi noto‘g‘ri")
        practice = (b["mode"] or "exam") == "practice"
        done = con.execute("SELECT * FROM test_attempts WHERE bank_id=? AND user_id=? AND finished_at IS NOT NULL", (bid, u["id"])).fetchall()
        qn = None
        if not practice:
            st = _qaydnoma_state(con, b, u["id"], done)
            if st["passed"]:
                raise HTTPException(400, "Siz bu testdan o‘tgansiz")
            if st["next_qaydnoma"] > b["max_attempts"]:
                raise HTTPException(400, "Urinishlar soni tugagan")
            if st["need_ready"] and not ready:
                raise HTTPException(409, "2-qaydnoma: testni boshlashga tayyorligingizni tasdiqlang")
            if st["need_pay"]:
                raise HTTPException(402, "3-qaydnoma uchun to‘lov cheki tasdiqlanishi kerak")
            qn = st["next_qaydnoma"]
        qrows = con.execute("SELECT id, options, difficulty FROM test_questions WHERE bank_id=?", (bid,)).fetchall()
        if not qrows:
            raise HTTPException(400, "Testda savollar yo‘q")
        items = FT.make_variant([r["id"] for r in qrows], {r["id"]: len(json.loads(r["options"])) for r in qrows}, b["per_attempt"],
                                difficulty={r["id"]: r["difficulty"] for r in qrows}, balanced=b["mix"] == "balanced")
        now = _dt.now(_tz.utc).replace(microsecond=0)
        dl = (now + _td(minutes=b["time_min"])).isoformat() if b["time_min"] else None
        if b["closes_at"] and dl and dl > b["closes_at"]:
            dl = b["closes_at"]  # imtihon oynasi yopilganda urinish ham tugaydi
        cur = con.execute("INSERT INTO test_attempts(bank_id,user_id,items,answers,total,started_at,deadline,ip,ua,qaydnoma) VALUES(?,?,?,?,?,?,?,?,?,?)",
                          (bid, u["id"], json.dumps(items), json.dumps([None] * len(items)), len(items), now.isoformat(), dl, ip(request),
                           (request.headers.get("user-agent") or "")[:300], qn))
        con.commit()
        SEC.audit(con, u, "test_boshlandi", {"test": b["title"]}, ip(request))
        a = con.execute("SELECT * FROM test_attempts WHERE id=?", (cur.lastrowid,)).fetchone()
    return _attempt_view(con, a, b)


def _own_attempt(con, aid, u):
    a = con.execute("SELECT * FROM test_attempts WHERE id=? AND user_id=?", (aid, u["id"])).fetchone()
    if not a:
        raise HTTPException(404, "Urinish topilmadi")
    return a


@app.get("/api/tests/attempts/{aid}", tags=["Fan testlari"])
def tests_attempt(aid: int, u=Depends(role("talaba")), con=Depends(get_con)):
    _expire_overdue(con, "id=?", (aid,))
    a = _own_attempt(con, aid, u)
    return _attempt_view(con, a, _bank(con, a["bank_id"]))


@app.post("/api/tests/attempts/{aid}/answers", tags=["Fan testlari"])
def tests_answers(aid: int, body: AnswersIn, request: Request, u=Depends(role("talaba")), con=Depends(get_con)):
    a = _own_attempt(con, aid, u)
    b = _bank(con, a["bank_id"])
    if a["finished_at"]:
        return _attempt_view(con, a, b)
    items = json.loads(a["items"])
    types = {r["id"]: r["qtype"] or "single" for r in con.execute(
        f"SELECT id, qtype FROM test_questions WHERE id IN ({','.join('?' * len(items)) or 'NULL'})", [it["q"] for it in items])}
    ans = [FT.clean_answer(items[i], x, types.get(items[i]["q"], "single")) for i, x in enumerate(body.answers[:len(items)])]
    ans += [None] * (len(items) - len(ans))
    late = a["deadline"] and _dt.now(_tz.utc) > _parse_ts(a["deadline"]) + _td(seconds=GRACE_SEC)
    if late:
        ans = None  # vaqt tugagan: faqat oldin saqlangan javoblar baholanadi
    if body.final or late:
        _finish(con, a, ans)
        SEC.audit(con, u, "test_yakunlandi", {"test": b["title"]}, ip(request))
    else:
        con.execute("UPDATE test_attempts SET answers=? WHERE id=?", (json.dumps(ans), aid))
        con.commit()
    return _attempt_view(con, con.execute("SELECT * FROM test_attempts WHERE id=?", (aid,)).fetchone(), b)


EVENT_KINDS = ("leave", "back", "copy", "paste", "fullscreen_exit", "offline", "online")


@app.post("/api/tests/attempts/{aid}/event", tags=["Fan testlari"])
def tests_event(aid: int, request: Request, kind: str = "leave", u=Depends(role("talaba")), con=Depends(get_con)):
    """Halollik nazorati: talaba test oynasidan chiqsa (boshqa ilova/varaq), nusxa olsa va h.k. – qayd etiladi.
    Imtihon rejimida chiqishlar soni ruxsat etilganidan oshsa, urinish avtomatik yakunlanadi."""
    if kind not in EVENT_KINDS:
        raise HTTPException(400, "Noma’lum hodisa")
    a = _own_attempt(con, aid, u)
    b = _bank(con, a["bank_id"])
    if a["finished_at"]:
        return {"leaves": a["leaves"] or 0, "finished": True}
    ev = json.loads(a["events"]) if a["events"] else []
    if len(ev) < 300:
        ev.append({"k": kind, "t": db.now()})
    leaves = (a["leaves"] or 0) + (1 if kind == "leave" else 0)
    con.execute("UPDATE test_attempts SET leaves=?, events=? WHERE id=?", (leaves, json.dumps(ev), aid))
    con.commit()
    finished = False
    if kind == "leave" and (b["mode"] or "exam") == "exam" and b["max_leaves"] and leaves > b["max_leaves"]:
        ev.append({"k": "auto", "t": db.now()})
        con.execute("UPDATE test_attempts SET events=? WHERE id=?", (json.dumps(ev), aid))
        _finish(con, con.execute("SELECT * FROM test_attempts WHERE id=?", (aid,)).fetchone())
        SEC.audit(con, u, "test_avtomatik_yakunlandi", {"test": b["title"], "chiqishlar": leaves}, ip(request))
        finished = True
    return {"leaves": leaves, "max_leaves": b["max_leaves"], "finished": finished}


@app.get("/api/tests/attempts/{aid}/check", tags=["Fan testlari"])
def tests_check(aid: int, i: int, u=Depends(role("talaba")), con=Depends(get_con)):
    """Mashq rejimi: savolga javob berilgach darhol to‘g‘ri/noto‘g‘ri va to‘g‘ri javobni ko‘rsatish (baho qo‘yilmaydi)."""
    a = _own_attempt(con, aid, u)
    b = _bank(con, a["bank_id"])
    if (b["mode"] or "exam") != "practice":
        raise HTTPException(403, "Faqat mashq rejimida")
    items, ans = json.loads(a["items"]), json.loads(a["answers"])
    if not 0 <= i < len(items):
        raise HTTPException(404, "Savol topilmadi")
    key = _keys(con, [items[i]["q"]]).get(items[i]["q"])
    if not key:
        raise HTTPException(404, "Savol topilmadi")
    return {"ok": FT.is_correct(items[i], ans[i] if i < len(ans) else None, key), **_reveal(items[i], key)}


@app.get("/api/tests/calendar", tags=["Fan testlari"])
def tests_calendar(u=Depends(current_user), con=Depends(get_con)):
    """Imtihonlar jadvali: vaqti, xonasi va guruhlari belgilangan testlar (talaba – faqat o‘ziga ochiqlari)."""
    rows = con.execute("SELECT * FROM test_banks WHERE deleted_at IS NULL AND (opens_at IS NOT NULL OR room IS NOT NULL) ORDER BY COALESCE(opens_at,'9')").fetchall()
    gnames = {r["id"]: r["name"] for r in con.execute("SELECT id,name FROM groups_")}
    gid = _student_group(con, u) if u["role"] == "talaba" else None
    tg = _teacher_groups(con, u) if u["role"] == "oqituvchi" else None
    out = []
    for b in rows:
        gids = json.loads(b["group_ids"]) if b["group_ids"] else None
        if u["role"] == "talaba" and not _visible_bank(b, gid):
            continue
        if u["role"] == "oqituvchi" and b["created_by"] != u["id"] and not (gids is None or tg & set(gids)):
            continue
        if u["role"] == "talaba" and not b["active"]:
            continue
        out.append({"id": b["id"], "title": b["title"], "subject": b["subject"], "opens": _local(b["opens_at"]) if b["opens_at"] else None,
                    "closes": _local(b["closes_at"]) if b["closes_at"] else None, "room": b["room"], "time_min": b["time_min"],
                    "mode": b["mode"] or "exam", "window": _window(b), "active": bool(b["active"]),
                    "groups": [gnames.get(g, "?") for g in gids] if gids else None, "examiner": b["examiner"]})
    return {"exams": out}


QD_TXT = {
    "uz": {"title": "TEST SINOVI QAYDNOMASI", "subject": "Fan", "exam": "Imtihon", "faculty": "Fakultet", "dir": "Yo‘nalish", "course": "Kurs",
           "group": "Guruh", "date": "Sana", "all": "barcha guruhlar",
           "cols": ["№", "Talabaning familiyasi, ismi, otasining ismi", "Guruh", "To‘g‘ri javoblar", "Ball", "Foiz", "Baho", "Talaba imzosi"],
           "absent": "kelmadi", "total": "Ro‘yxatdagi talabalar", "took": "Test topshirdi", "passed": "O‘tdi", "marks": "Baholar",
           "examiner": "Test oluvchi", "teacher": "Fan o‘qituvchisi", "head": "Kafedra mudiri", "sign": "(imzo)", "fio": "(F.I.Sh.)"},
    "ru": {"title": "ВЕДОМОСТЬ ТЕСТИРОВАНИЯ", "subject": "Предмет", "exam": "Экзамен", "faculty": "Факультет", "dir": "Направление", "course": "Курс",
           "group": "Группа", "date": "Дата", "all": "все группы",
           "cols": ["№", "Фамилия, имя, отчество студента", "Группа", "Верных ответов", "Балл", "Процент", "Оценка", "Подпись студента"],
           "absent": "не явился", "total": "Студентов в списке", "took": "Прошли тест", "passed": "Сдали", "marks": "Оценки",
           "examiner": "Тестирование провёл", "teacher": "Преподаватель предмета", "head": "Заведующий кафедрой", "sign": "(подпись)", "fio": "(Ф.И.О.)"},
    "en": {"title": "TEST RESULTS SHEET", "subject": "Subject", "exam": "Exam", "faculty": "Faculty", "dir": "Programme", "course": "Year",
           "group": "Group", "date": "Date", "all": "all groups",
           "cols": ["No.", "Student's full name", "Group", "Correct answers", "Points", "Percent", "Mark", "Student's signature"],
           "absent": "absent", "total": "Students on the list", "took": "Took the test", "passed": "Passed", "marks": "Marks",
           "examiner": "Test administered by", "teacher": "Subject teacher", "head": "Head of department", "sign": "(signature)", "fio": "(full name)"},
}


def _qaydnoma(con, u, bid, group):
    d = tests_results(bid, u, con)
    b = d["bank"]
    studs = [r for r in d["students"] if not group or (r["group"] or "") == group]
    # ro‘yxatdagi, ammo test topshirmagan talabalar ("kelmadi")
    allowed = None
    gids = set(b["group_ids"]) if b["group_ids"] else None
    # guruhdagi barcha talabalar: yuklangan ro‘yxat (HEMIS) va ro‘yxatdan o‘tgan hisoblar
    q = """SELECT s.id sid, COALESCE(r.full_name, u.full_name, u.login) full_name, g.id gid, g.name gname FROM students s
           JOIN groups_ g ON g.id=s.group_id LEFT JOIN roster r ON r.student_id=s.id
           LEFT JOIN users u ON u.student_id=s.id AND u.role='talaba' AND u.active=1
           WHERE r.student_id IS NOT NULL OR u.id IS NOT NULL"""
    took = {r["student_id"] for r in studs}
    absent, seen = [], set()
    for r in con.execute(q).fetchall():
        if (group and r["gname"] != group) or r["sid"] in took or r["sid"] in seen:
            continue
        seen.add(r["sid"])
        if (allowed is not None and r["gid"] not in allowed) or (gids is not None and r["gid"] not in gids):
            continue
        absent.append({"name": r["full_name"], "group": r["gname"]})
    ginfo = con.execute("""SELECT g.direction, g.course, f.name fname FROM groups_ g LEFT JOIN faculties f ON f.id=g.faculty_id
                           WHERE g.name=?""", (group,)).fetchone() if group else None
    dates = sorted({r["finished"][:10] for r in studs if r["finished"]})
    return {"bank": b, "group": group, "students": studs, "absent": sorted(absent, key=lambda x: (x["group"], x["name"])),
            "faculty": ginfo["fname"] if ginfo else None, "direction": ginfo["direction"] if ginfo else None,
            "course": ginfo["course"] if ginfo else None, "dates": dates, "institution": db.get_setting(con, "institution"),
            "groups": sorted({r["group"] for r in d["students"] if r["group"]} | {a["group"] for a in absent})}


@app.get("/api/tests/banks/{bid}/qaydnoma", tags=["Fan testlari"])
def tests_qaydnoma(bid: int, request: Request, group: str = "", fmt: str = "json", u=Depends(role(*TEST_EDITORS)),
                   con=Depends(get_con), lang: str = Depends(get_lang)):
    """Guruh bo‘yicha qaydnoma (vedomost): talabalar, ball, baho, imzo joylari; test oluvchi va fan o‘qituvchisi imzosi."""
    q = _qaydnoma(con, u, bid, group)
    if fmt == "json":
        return q
    if fmt != "xlsx":
        raise HTTPException(404, "Format: csv yoki xlsx")
    SEC.audit(con, u, "qaydnoma_yuklandi", {"test": q["bank"]["title"], "guruh": group or "*"}, ip(request))
    data = _stamp(con, u, request, _qaydnoma_xlsx(q, QD_TXT[lang], FT_TXT[lang]), "qaydnoma", f"{bid}:{group}", *_qd_snapshot(q))
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f"attachment; filename=qaydnoma_{bid}.xlsx"})


def _qd_snapshot(q):
    b, st = q["bank"], q["students"]
    title = f"Qaydnoma: {b['title']}" + (f" – {q['group']}" if q["group"] else "")
    summary = [["Test", b["title"]], ["Fan", b.get("subject") or "—"], ["Guruh", q["group"] or "barcha"], ["Talabalar", len(st)],
               ["O‘tganlar", sum(1 for r in st if r.get("passed"))], ["Kelmaganlar", len(q.get("absent") or [])]]
    rows = [[i, r["name"], r.get("group") or "", r.get("ball"), r.get("score"), r.get("mark"), (r.get("finished") or "")[:16]] for i, r in enumerate(st, 1)]
    return title, summary, ["№", "F.I.Sh.", "Guruh", "Ball", "Foiz", "Baho", "Sana"], rows


def _qaydnoma_xlsx(q, T, F) -> bytes:
    import io as _io
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    b = q["bank"]
    wb = Workbook()
    ws = wb.active
    ws.title = (q["group"] or "Qaydnoma")[:30]
    thin = Side(style="thin", color="000000")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    widths = [5, 40, 12, 11, 8, 9, 8, 20]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + i)].width = w
    r = 1

    def line(text, bold=False, size=12, align="center"):
        nonlocal r
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
        c = ws.cell(r, 1, text)
        c.font = Font(name="Times New Roman", bold=bold, size=size)
        c.alignment = Alignment(horizontal=align, vertical="center", wrap_text=True)
        r += 1

    line(q["institution"] or "", True, 13)
    line(T["title"], True, 14)
    r += 1
    line(f"{T['subject']}: {b['subject'] or ''}    {T['exam']}: {b['title']}", align="left")
    parts = [f"{T['faculty']}: {q['faculty'] or '________'}", f"{T['dir']}: {q['direction'] or '________'}",
             f"{T['course']}: {q['course'] or '___'}", f"{T['group']}: {q['group'] or T['all']}"]
    line("    ".join(parts[:2]), align="left")
    line("    ".join(parts[2:]) + f"    {T['date']}: {', '.join(q['dates']) or '____________'}", align="left")
    r += 1
    hdr = r
    for i, h in enumerate(T["cols"], 1):
        c = ws.cell(r, i, h)
        c.font = Font(name="Times New Roman", bold=True, size=11)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.fill = PatternFill("solid", fgColor="E5E7EB")
        c.border = box
    ws.row_dimensions[r].height = 32
    r += 1
    n = 0
    rows = [[x["name"], x["group"] or "", f"{x['correct']}/{x['total']}", x["ball"], x["score"], x["mark"]] for x in q["students"]]
    rows += [[x["name"], x["group"], T["absent"], "", "", ""] for x in q["absent"]]
    for vals in rows:
        n += 1
        for i, v in enumerate([n] + vals + [""], 1):
            c = ws.cell(r, i, v)
            c.font = Font(name="Times New Roman", size=11)
            c.border = box
            c.alignment = Alignment(horizontal="left" if i == 2 else "center", vertical="center", wrap_text=True)
        ws.row_dimensions[r].height = 24
        r += 1
    r += 1
    marks = {m: sum(1 for x in q["students"] if x["mark"] == m) for m in (5, 4, 3, 2)}
    line(f"{T['total']}: {n}.  {T['took']}: {len(q['students'])}.  {T['passed']}: {sum(1 for x in q['students'] if x['passed'])}.  "
         f"{T['marks']}: «5» – {marks[5]}, «4» – {marks[4]}, «3» – {marks[3]}, «2» – {marks[2]}.", align="left", size=11)
    r += 1
    for role_, name in ((T["examiner"], b.get("examiner")), (T["teacher"], b.get("teacher_name")), (T["head"], None)):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)
        ws.cell(r, 1, role_ + ":").font = Font(name="Times New Roman", bold=True, size=12)
        ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=6)
        c = ws.cell(r, 4, "______________")
        c.alignment = Alignment(horizontal="center")
        ws.merge_cells(start_row=r, start_column=7, end_row=r, end_column=8)
        ws.cell(r, 7, name or "______________________").font = Font(name="Times New Roman", size=12, underline=None if name else None)
        r += 1
        ws.cell(r, 4, T["sign"]).alignment = Alignment(horizontal="center")
        ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=6)
        ws.cell(r, 7, T["fio"]).font = Font(name="Times New Roman", size=9, italic=True)
        ws.cell(r, 4).font = Font(name="Times New Roman", size=9, italic=True)
        r += 2
    ws.print_title_rows = f"{hdr}:{hdr}"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = ws.page_margins.right = 0.5
    out = _io.BytesIO()
    wb.save(out)
    return out.getvalue()


ST_TXT = {
    "uz": {"title": "Fan testlari va o‘qituvchilar faolligi statistikasi", "s1": "Umumiy", "s2": "O‘qituvchilar faolligi", "s3": "Testlar", "s4": "Oylar bo‘yicha",
           "tot": ["Ko‘rsatkich", "Qiymat"], "k": {"banks": "Testlar (jami)", "active": "Ochiq testlar", "deleted": "O‘chirilgan (saqlangan) testlar",
                                                  "questions": "Savollar bankida", "attempts": "Yakunlangan urinishlar", "students": "Test topshirgan talabalar",
                                                  "avg": "O‘rtacha natija, %", "pass": "O‘tganlar ulushi, %", "teachers": "Faol o‘qituvchilar (30 kun)"},
           "tcols": ["F.I.Sh.", "Login", "Rol", "Oxirgi kirish", "Kirishlar (30 kun)", "Yaratgan testlari", "Yuklagan savollari", "Test topshirgan talabalar",
                     "Urinishlar", "O‘rtacha natija, %", "Oxirgi faollik"],
           "bcols": ["Test", "Fan", "Muallif", "Yaratilgan", "Holat", "Savollar", "Talabalar", "O‘rtacha, %", "O‘tganlar, %"],
           "mcols": ["Oy", "Urinishlar", "O‘rtacha, %"], "st": {"open": "ochiq", "closed": "yopiq", "deleted": "o‘chirilgan"}},
    "ru": {"title": "Статистика предметных тестов и активности преподавателей", "s1": "Итого", "s2": "Активность преподавателей", "s3": "Тесты", "s4": "По месяцам",
           "tot": ["Показатель", "Значение"], "k": {"banks": "Тестов (всего)", "active": "Открытых тестов", "deleted": "Удалённых (сохранённых) тестов",
                                                   "questions": "Вопросов в банках", "attempts": "Завершённых попыток", "students": "Студентов прошли тест",
                                                   "avg": "Средний результат, %", "pass": "Доля сдавших, %", "teachers": "Активных преподавателей (30 дней)"},
           "tcols": ["Ф.И.О.", "Логин", "Роль", "Последний вход", "Входов (30 дней)", "Создано тестов", "Загружено вопросов", "Студентов прошли",
                     "Попыток", "Средний результат, %", "Последняя активность"],
           "bcols": ["Тест", "Предмет", "Автор", "Создан", "Статус", "Вопросов", "Студентов", "Среднее, %", "Сдали, %"],
           "mcols": ["Месяц", "Попыток", "Среднее, %"], "st": {"open": "открыт", "closed": "закрыт", "deleted": "удалён"}},
    "en": {"title": "Subject tests and teacher activity statistics", "s1": "Summary", "s2": "Teacher activity", "s3": "Tests", "s4": "By month",
           "tot": ["Indicator", "Value"], "k": {"banks": "Tests (total)", "active": "Open tests", "deleted": "Deleted (kept) tests",
                                               "questions": "Questions in banks", "attempts": "Finished attempts", "students": "Students tested",
                                               "avg": "Average score, %", "pass": "Pass rate, %", "teachers": "Active teachers (30 days)"},
           "tcols": ["Full name", "Login", "Role", "Last login", "Logins (30 days)", "Tests created", "Questions uploaded", "Students tested",
                     "Attempts", "Average score, %", "Last activity"],
           "bcols": ["Test", "Subject", "Author", "Created", "Status", "Questions", "Students", "Average, %", "Passed, %"],
           "mcols": ["Month", "Attempts", "Average, %"], "st": {"open": "open", "closed": "closed", "deleted": "deleted"}},
}


def _test_stats(con):
    _expire_overdue(con)
    since = (_dt.now(_tz.utc) - _td(days=30)).replace(microsecond=0).isoformat()
    banks = con.execute("SELECT * FROM test_banks ORDER BY id DESC").fetchall()
    att = con.execute("""SELECT a.bank_id, a.user_id, a.score, a.finished_at, b.pass_pct FROM test_attempts a
                         JOIN test_banks b ON b.id=a.bank_id WHERE a.finished_at IS NOT NULL""").fetchall()
    nq = {r["bank_id"]: r["c"] for r in con.execute("SELECT bank_id, COUNT(*) c FROM test_questions GROUP BY bank_id")}
    avg = lambda xs: round(sum(xs) / len(xs), 1) if xs else None
    blist = []
    for b in banks:
        a = [x for x in att if x["bank_id"] == b["id"]]
        status = "deleted" if b["deleted_at"] else "open" if b["active"] else "closed"
        blist.append({"id": b["id"], "title": b["title"], "subject": b["subject"], "author": b["created_by_name"] or "—",
                      "created_by": b["created_by"], "created_at": _local(b["created_at"]), "status": status, "questions": nq.get(b["id"], 0),
                      "students": len({x["user_id"] for x in a}), "attempts": len(a), "avg": avg([x["score"] for x in a]),
                      "pass": round(100 * sum(1 for x in a if x["score"] >= x["pass_pct"]) / len(a), 1) if a else None})
    users = con.execute("""SELECT id, login, full_name, role FROM users WHERE role IN ('oqituvchi','rahbariyat','admin')
                           AND (role='oqituvchi' OR id IN (SELECT created_by FROM test_banks WHERE created_by IS NOT NULL)) ORDER BY role, full_name""").fetchall()
    teachers = []
    for u_ in users:
        mine = [b for b in blist if b["created_by"] == u_["id"]]
        ids = {b["id"] for b in mine}
        a = [x for x in att if x["bank_id"] in ids]
        last_login = con.execute("SELECT MAX(ts) t FROM audit_log WHERE user_id=? AND action='kirish'", (u_["id"],)).fetchone()["t"]
        n30 = con.execute("SELECT COUNT(*) c FROM audit_log WHERE user_id=? AND action='kirish' AND ts>=?", (u_["id"], since)).fetchone()["c"]
        last_act = con.execute("SELECT MAX(ts) t FROM audit_log WHERE user_id=?", (u_["id"],)).fetchone()["t"]
        teachers.append({"name": u_["full_name"] or u_["login"], "login": u_["login"], "role": u_["role"], "last_login": _local(last_login),
                         "logins30": n30, "tests": len(mine), "questions": sum(b["questions"] for b in mine),
                         "students": len({x["user_id"] for x in a}), "attempts": len(a), "avg": avg([x["score"] for x in a]),
                         "last_activity": _local(last_act)})
    months = {}
    for x in att:
        months.setdefault(_local(x["finished_at"])[3:10], []).append(x["score"])
    mlist = sorted(({"month": k, "attempts": len(v), "avg": avg(v)} for k, v in months.items()), key=lambda m: m["month"][3:] + m["month"][:2])
    total = {"banks": len(banks), "active": sum(1 for b in blist if b["status"] == "open"), "deleted": sum(1 for b in blist if b["status"] == "deleted"),
             "questions": sum(nq.values()), "attempts": len(att), "students": len({x["user_id"] for x in att}),
             "avg": avg([x["score"] for x in att]),
             "pass": round(100 * sum(1 for x in att if x["score"] >= x["pass_pct"]) / len(att), 1) if att else None,
             "teachers": sum(1 for t_ in teachers if t_["role"] == "oqituvchi" and t_["logins30"])}
    return {"total": total, "teachers": teachers, "banks": blist, "months": mlist}


@app.get("/api/admin/test-stats", tags=["Administrator"])
def admin_test_stats(request: Request, fmt: str = "json", u=Depends(admin_dep), con=Depends(get_con), lang: str = Depends(get_lang)):
    """Super administrator: barcha fan testlari (o‘chirilganlari ham) va o‘qituvchilar faolligi statistikasi."""
    d = _test_stats(con)
    if fmt == "json":
        return d
    T = ST_TXT[lang]
    RN = {"oqituvchi": "O‘qituvchi", "rahbariyat": "Rahbariyat", "admin": "Administrator"}
    SEC.audit(con, u, "statistika_yuklandi", None, ip(request))
    sheets = [(T["s1"], [T["tot"]] + [[T["k"][k], v if v is not None else ""] for k, v in d["total"].items()]),
              (T["s2"], [T["tcols"]] + [[x["name"], x["login"], L.tr_error(RN[x["role"]], lang) if False else RN[x["role"]], x["last_login"], x["logins30"],
                                          x["tests"], x["questions"], x["students"], x["attempts"], x["avg"], x["last_activity"]] for x in d["teachers"]]),
              (T["s3"], [T["bcols"]] + [[b["title"], b["subject"] or "", b["author"], b["created_at"], T["st"][b["status"]], b["questions"],
                                          b["students"], b["avg"], b["pass"]] for b in d["banks"]]),
              (T["s4"], [T["mcols"]] + [[m["month"], m["attempts"], m["avg"]] for m in d["months"]])]
    meta_ = {"_title": T["title"], "_info_last": True, T["k"]["banks"]: d["total"]["banks"]}
    data = _stamp(con, u, request, REP.to_xlsx(meta_, sheets), "test_stats", None, T["title"],
                  [[ST_TXT["uz"]["k"][k], v if v is not None else "—"] for k, v in d["total"].items()],
                  T["bcols"], [r[0:] for r in sheets[2][1][1:]])
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=statistika.xlsx"})


# ------------------------------------------------------------------ talabalar ro‘yxati (HEMIS)
@app.post("/api/roster/import", tags=["Talabalar ro‘yxati"])
async def roster_import(request: Request, file: UploadFile = File(...), only: str = Query(""), u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    """HEMIS → Talabalar → Excel eksportini yuklash. Faqat ism, kurs, fakultet, guruh, mutaxassislik, ta’lim shakli va tili saqlanadi."""
    data = await file.read()
    try:
        headers, rows = importer.read_table(file.filename or "talabalar.xlsx", data)
        res = RS.import_rows(con, headers, rows, only)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(400, f"Faylni o‘qib bo‘lmadi: {e}")
    SEC.audit(con, u, "talabalar_royxati_yuklandi", {"fayl": file.filename, "filtr": only or None, "yangi": res["added"], "yangilangan": res["updated"]}, ip(request))
    return res


class GSheetIn(BaseModel):
    url: str = Field("", max_length=500)
    id_prefix: str = Field("", max_length=60)
    only: str = Field("", max_length=60)


@app.post("/api/roster/gsheet", tags=["Talabalar ro‘yxati"])
def roster_gsheet(b: GSheetIn, request: Request, u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    """Google Sheets jadvalidan talabalar ro‘yxatini FAQAT O‘QIB olish. Jadvalga hech narsa yozilmaydi.
    url bo‘sh bo‘lsa – oldin saqlangan havola qayta o‘qiladi (yangilash)."""
    url = b.url.strip() or (db.get_setting(con, "roster_gsheet_url") or "")
    prefix = b.id_prefix.strip() if b.url.strip() else (db.get_setting(con, "roster_gsheet_prefix") or b.id_prefix.strip())
    if not url:
        raise HTTPException(400, "Google Sheets havolasini kiriting")
    try:
        res = RS.import_gsheet(con, url, prefix, b.only)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except PermissionError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(502, f"Google jadvalni o‘qib bo‘lmadi: {e}")
    db.set_setting(con, "roster_gsheet_url", url)
    db.set_setting(con, "roster_gsheet_prefix", prefix)
    con.commit()
    SEC.audit(con, u, "talabalar_royxati_gsheet", {"fayllar": res["files"], "filtr": prefix or None, "yangi": res["added"], "yangilangan": res["updated"]}, ip(request))
    return res


@app.post("/api/staff/import", tags=["Xodimlar ro‘yxati"])
async def staff_import(request: Request, file: UploadFile = File(...), u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    """HEMIS → Xodimlar → Excel. Faqat F.I.Sh., fakultet, kafedra/bo‘lim, lavozim, ilmiy daraja/unvon, mehnat shakli, stavka,
    mutaxassislik saqlanadi; pasport, JSHSHIR, telefon, manzil va h.k. o‘qilmaydi."""
    try:
        headers, rows = importer.read_table(file.filename or "xodimlar.xlsx", await file.read())
        res = XD.import_rows(con, headers, rows)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(400, f"Faylni o‘qib bo‘lmadi: {e}")
    SEC.audit(con, u, "xodimlar_royxati_yuklandi", {"yangi": res["added"], "yangilangan": res["updated"]}, ip(request))
    return res


@app.get("/api/staff", tags=["Xodimlar ro‘yxati"])
def staff_list(kafedra: str = "", position: str = "", q: str = "", status: str = "", u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    base = "FROM staff s LEFT JOIN faculties f ON f.id=s.faculty_id"
    reg = "EXISTS(SELECT 1 FROM users u WHERE u.staff_id=s.id AND u.active=1)"
    where, args = [], []
    if kafedra:
        where.append("s.kafedra=?"); args.append(kafedra)
    if position:
        where.append("s.position=?"); args.append(position)
    if q.strip():
        where.append("lower(s.full_name) LIKE ?"); args.append("%" + q.strip().lower() + "%")
    if status == "blocked":
        where.append("s.blocked=1")
    elif status == "active":
        where.append("s.blocked=0")
    w = ("WHERE " + " AND ".join(where)) if where else ""
    return {"total": con.execute("SELECT COUNT(*) c FROM staff").fetchone()["c"],
            "teachers": con.execute("SELECT COUNT(*) c FROM staff WHERE teacher=1").fetchone()["c"],
            "registered": con.execute(f"SELECT COUNT(*) c FROM staff s WHERE {reg}").fetchone()["c"],
            "kafedras": [dict(r) for r in con.execute(f"SELECT COALESCE(f.name,'—') faculty, s.kafedra name, COUNT(*) n, SUM({reg}) registered {base} GROUP BY s.kafedra ORDER BY (f.name IS NULL), f.name, s.kafedra")],
            "positions": [dict(r) for r in con.execute("SELECT position name, COUNT(*) n FROM staff GROUP BY position ORDER BY n DESC")],
            "degrees": [dict(r) for r in con.execute("SELECT COALESCE(degree,'—') name, COUNT(*) n FROM staff WHERE teacher=1 GROUP BY degree ORDER BY n DESC")],
            "rows": [dict(r) for r in con.execute(f"""SELECT s.id, s.full_name, f.name faculty, s.kafedra, s.position, s.positions, s.degree, s.title,
                     s.work_form, s.rate, s.specialty, s.teacher, s.hemis_roles, s.blocked, s.block_reason, {reg} registered,
                     (SELECT COUNT(*) FROM users u WHERE u.staff_id=s.id) accounts {base} {w} ORDER BY s.blocked, (f.name IS NULL), f.name, s.kafedra, s.full_name LIMIT 500""", args)],
            "blocked": con.execute("SELECT COUNT(*) c FROM staff WHERE blocked=1").fetchone()["c"],
            "unneeded": len(XD.candidates(con)) if u["role"] == "admin" else None,
            "removed": con.execute("SELECT COUNT(*) c FROM removed_people WHERE kind='xodim'").fetchone()["c"],
            "updated": con.execute("SELECT MAX(imported_at) t FROM staff").fetchone()["t"]}


@app.get("/api/roster", tags=["Talabalar ro‘yxati"])
def roster_list(group: str = "", q: str = "", status: str = "", u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    # super adminning «rolni sinash» hisobi (sinov talabasi) HEMIS ro‘yxatiga kirmaydi
    real = "NOT EXISTS(SELECT 1 FROM users su WHERE su.student_id=s.id AND su.sandbox_of IS NOT NULL)"
    base = f"""FROM roster r JOIN students s ON s.id=r.student_id LEFT JOIN groups_ g ON g.id=s.group_id
              LEFT JOIN faculties f ON f.id=g.faculty_id"""
    total = con.execute(f"SELECT COUNT(*) c {base} WHERE {real}").fetchone()["c"]
    groups = [dict(x) for x in con.execute(f"""SELECT g.name, f.name faculty, g.direction, g.course, COUNT(*) n,
              SUM(CASE WHEN EXISTS(SELECT 1 FROM users u WHERE u.student_id=s.id AND u.active=1) THEN 1 ELSE 0 END) registered
              {base} WHERE {real} GROUP BY g.id ORDER BY f.name, g.course, g.name""")]
    faculties = [dict(x) for x in con.execute(f"SELECT f.name, COUNT(*) n {base} WHERE {real} GROUP BY f.id ORDER BY f.name")]
    where, args = [real], []
    if group:
        where.append("g.name=?"); args.append(group)
    if q.strip():
        where.append("lower(r.full_name) LIKE ?"); args.append("%" + q.strip().lower() + "%")
    if status == "blocked":
        where.append("r.blocked=1")
    rows = [dict(x) for x in con.execute(f"""SELECT s.id sid, r.full_name, r.course, r.edu_form, r.edu_lang, r.gender, g.name grp, g.direction, f.name faculty,
              r.blocked, r.block_reason, (SELECT u.login FROM users u WHERE u.student_id=s.id LIMIT 1) login,
              EXISTS(SELECT 1 FROM users u WHERE u.student_id=s.id AND u.active=1) registered
              {base} {'WHERE ' + ' AND '.join(where) if where else ''} ORDER BY f.name, g.course, g.name, r.full_name LIMIT 300""", args)]
    return {"total": total, "groups": groups, "faculties": faculties, "rows": rows,
            "updated": con.execute("SELECT MAX(imported_at) t FROM roster").fetchone()["t"],
            "gsheet": db.get_setting(con, "roster_gsheet_url") or "", "gsheet_prefix": db.get_setting(con, "roster_gsheet_prefix") or "",
            "blocked": con.execute("SELECT COUNT(*) c FROM roster WHERE blocked=1").fetchone()["c"],
            "removed": con.execute("SELECT COUNT(*) c FROM removed_people WHERE kind='talaba'").fetchone()["c"],
            "all_groups": [r["name"] for r in con.execute(f"SELECT DISTINCT g.name {base} WHERE {real} ORDER BY g.name")]}


# ------------------------------------------------------------------ bloklash, tahrirlash, ro‘yxatdan chiqarish
class PeopleAction(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=5000)
    action: str
    reason: Optional[str] = Field(default=None, max_length=300)


def _block_users(con, where: str, arg, reason: Optional[str]):
    """Hisoblarni bloklash (kirish yopiladi, ochiq seanslar tugatiladi) yoki reason=None bo‘lsa – blokdan chiqarish."""
    ids = [r["id"] for r in con.execute(f"SELECT id FROM users WHERE {where}=? AND role<>'admin'", (arg,))]
    for i in ids:
        if reason is None:
            con.execute("UPDATE users SET active=1, blocked_reason=NULL, blocked_at=NULL WHERE id=?", (i,))
        else:
            con.execute("UPDATE users SET active=0, self_reg=0, blocked_reason=?, blocked_at=? WHERE id=?", (reason, db.now(), i))
            con.execute("DELETE FROM sessions WHERE user_id=?", (i,))
    return len(ids)


def _delete_users(con, where: str, arg):
    ids = [r["id"] for r in con.execute(f"SELECT id FROM users WHERE {where}=? AND role<>'admin'", (arg,))]
    for i in ids:
        for t, c in _plain_user_refs(con):
            con.execute(f"UPDATE {t} SET {c}=NULL WHERE {c}=?", (i,))
        con.execute("DELETE FROM users WHERE id=?", (i,))
    return len(ids)


def _plain_user_refs(con):
    """users(id) ga ON DELETE qoidasiz bog‘langan ustunlar – o‘chirishdan oldin bo‘shatiladi."""
    out = []
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        for fk in con.execute(f"PRAGMA foreign_key_list({t})").fetchall():
            if fk[2] == "users" and fk[6] not in ("CASCADE", "SET NULL"):
                out.append((t, fk[3]))
    return out


def _removed_add(con, ps, kind, name, info, reason, u):
    con.execute("""INSERT INTO removed_people(pseudonym,kind,full_name,info,reason,by_name,at) VALUES(?,?,?,?,?,?,?)
                   ON CONFLICT(pseudonym) DO UPDATE SET reason=excluded.reason, by_name=excluded.by_name, at=excluded.at""",
                (ps, kind, name, info, reason, u["full_name"] or u["login"], db.now()))


@app.get("/api/staff/cleanup", tags=["Xodimlar ro‘yxati"])
def staff_cleanup(u=Depends(admin_dep), con=Depends(get_con)):
    """Super admin: HEMIS’da faqat «Foydalanuvchi» roli qolgan yoki roli yo‘q (ishdan ketgan) xodimlar."""
    known = con.execute("SELECT COUNT(*) c FROM staff WHERE hemis_roles IS NOT NULL").fetchone()["c"]
    return {"rows": XD.candidates(con), "known_roles": known, "total": con.execute("SELECT COUNT(*) c FROM staff").fetchone()["c"]}


@app.post("/api/staff/roles-import", tags=["Xodimlar ro‘yxati"])
async def staff_roles_import(request: Request, file: UploadFile = File(...), absent: int = Query(0), u=Depends(admin_dep), con=Depends(get_con)):
    try:
        headers, rows = importer.read_table(file.filename or "rollar.xlsx", await file.read())
        res = XD.roles_import(con, headers, rows, bool(absent))
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(400, f"Faylni o‘qib bo‘lmadi: {e}")
    SEC.audit(con, u, "xodim_rollari_yuklandi", {"mos": res["matched"], "keraksiz": res["unneeded"]}, ip(request))
    return res


@app.post("/api/staff/action", tags=["Xodimlar ro‘yxati"])
def staff_action(b: PeopleAction, request: Request, u=Depends(admin_dep), con=Depends(get_con)):
    """Faqat super admin: xodimni bloklash (kirish yopiladi), blokdan chiqarish yoki tizimdan o‘chirish
    (hisobi va ro‘yxatdagi yozuvi o‘chiriladi; qayta yuklashda olinmaydi, ro‘yxatdan o‘tolmaydi)."""
    if b.action not in ("block", "unblock", "delete"):
        raise HTTPException(400, "Noto‘g‘ri amal")
    reason = (b.reason or "").strip() or "HEMIS’da faol emas (ishdan ketgan)"
    done = accounts = 0
    for sid in b.ids:
        st = con.execute("SELECT * FROM staff WHERE id=?", (sid,)).fetchone()
        if not st:
            continue
        if con.execute("SELECT 1 FROM users WHERE staff_id=? AND id=?", (sid, u["id"])).fetchone():
            raise HTTPException(400, "O‘zingizni bloklay yoki o‘chira olmaysiz")
        if b.action == "block":
            con.execute("UPDATE staff SET blocked=1, block_reason=?, blocked_at=? WHERE id=?", (reason, db.now(), sid))
            accounts += _block_users(con, "staff_id", sid, reason)
        elif b.action == "unblock":
            con.execute("UPDATE staff SET blocked=0, block_reason=NULL, blocked_at=NULL WHERE id=?", (sid,))
            accounts += _block_users(con, "staff_id", sid, None)
        else:
            _removed_add(con, st["pseudonym"], "xodim", st["full_name"], ", ".join(x for x in (st["kafedra"], st["position"]) if x), reason, u)
            accounts += _delete_users(con, "staff_id", sid)
            con.execute("DELETE FROM staff WHERE id=?", (sid,))
        done += 1
    con.commit()
    SEC.audit(con, u, {"block": "xodim_bloklandi", "unblock": "xodim_blokdan_chiqarildi", "delete": "xodim_ochirildi"}[b.action],
              {"soni": done, "hisoblar": accounts, "sabab": reason if b.action != "unblock" else None}, ip(request))
    return {"ok": True, "done": done, "accounts": accounts}


class RosterPatch(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=200)
    group: Optional[str] = Field(default=None, max_length=120)
    course: Optional[int] = Field(default=None, ge=1, le=7)
    edu_form: Optional[str] = Field(default=None, max_length=60)
    edu_lang: Optional[str] = Field(default=None, max_length=60)
    gender: Optional[str] = Field(default=None, max_length=10)


@app.patch("/api/roster/{sid}", tags=["Talabalar ro‘yxati"])
def roster_edit(sid: int, b: RosterPatch, request: Request, u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    r = con.execute("SELECT * FROM roster WHERE student_id=?", (sid,)).fetchone()
    if not r:
        raise HTTPException(404, "Talaba topilmadi")
    ch = {}
    if b.full_name is not None and b.full_name.strip():
        ch["full_name"] = re.sub(r"\s+", " ", b.full_name.strip())
        con.execute("UPDATE users SET full_name=? WHERE student_id=?", (ch["full_name"], sid))
    for k in ("course", "edu_form", "edu_lang"):
        v = getattr(b, k)
        if v is not None:
            ch[k] = (v.strip() or None) if isinstance(v, str) else v
    if b.gender is not None:
        ch["gender"] = b.gender if b.gender in ("erkak", "ayol") else None
    if ch:
        con.execute(f"UPDATE roster SET {', '.join(k + '=?' for k in ch)} WHERE student_id=?", (*ch.values(), sid))
    if b.group is not None and b.group.strip():
        gid = RS._same_group(con, b.group.strip()) or importer.get_or_create(con, "groups_", b.group.strip())
        con.execute("UPDATE students SET group_id=? WHERE id=?", (gid, sid))
        ch["group"] = b.group.strip()
    con.commit()
    SEC.audit(con, u, "talaba_tahrirlandi", {"talaba": sid, "maydonlar": list(ch)}, ip(request))
    return {"ok": True}


@app.post("/api/roster/action", tags=["Talabalar ro‘yxati"])
def roster_action(b: PeopleAction, request: Request, u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    """Rahbariyat va super admin: talabaning faolligini cheklash (kirish yopiladi), cheklovni olish yoki tizimdan o‘chirish
    (hisobi, test natijalari va ro‘yxatdagi yozuvi o‘chiriladi; anonim tahliliy ma’lumotlar saqlanadi)."""
    if b.action not in ("block", "unblock", "delete"):
        raise HTTPException(400, "Noto‘g‘ri amal")
    reason = (b.reason or "").strip() or "Rahbariyat qarori bilan"
    done = accounts = 0
    for sid in b.ids:
        r = con.execute("""SELECT r.*, s.pseudonym, g.name gname FROM roster r JOIN students s ON s.id=r.student_id
                           LEFT JOIN groups_ g ON g.id=s.group_id WHERE r.student_id=?""", (sid,)).fetchone()
        if not r:
            continue
        if b.action == "block":
            con.execute("UPDATE roster SET blocked=1, block_reason=?, blocked_at=? WHERE student_id=?", (reason, db.now(), sid))
            accounts += _block_users(con, "student_id", sid, reason)
        elif b.action == "unblock":
            con.execute("UPDATE roster SET blocked=0, block_reason=NULL, blocked_at=NULL WHERE student_id=?", (sid,))
            accounts += _block_users(con, "student_id", sid, None)
        else:
            _removed_add(con, r["pseudonym"], "talaba", r["full_name"], r["gname"], reason, u)
            accounts += _delete_users(con, "student_id", sid)
            con.execute("DELETE FROM roster WHERE student_id=?", (sid,))
        done += 1
    con.commit()
    SEC.audit(con, u, {"block": "talaba_cheklandi", "unblock": "talaba_cheklovi_olindi", "delete": "talaba_ochirildi"}[b.action],
              {"soni": done, "hisoblar": accounts, "sabab": reason if b.action != "unblock" else None}, ip(request))
    return {"ok": True, "done": done, "accounts": accounts}


@app.get("/api/removed", tags=["Talabalar ro‘yxati"])
def removed_list(kind: str = Query("talaba"), u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    if kind == "xodim" and u["role"] != "admin":
        raise HTTPException(403, "Faqat super admin")
    return [dict(r) for r in con.execute("SELECT id, full_name, info, reason, by_name, at FROM removed_people WHERE kind=? ORDER BY at DESC", (kind,))]


@app.post("/api/removed/{rid}/restore", tags=["Talabalar ro‘yxati"])
def removed_restore(rid: int, request: Request, u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    """Ro‘yxatdan chiqarishni bekor qilish: keyingi HEMIS yuklashda shaxs yana ro‘yxatga olinadi va ro‘yxatdan o‘ta oladi."""
    r = con.execute("SELECT * FROM removed_people WHERE id=?", (rid,)).fetchone()
    if not r:
        raise HTTPException(404, "Topilmadi")
    if r["kind"] == "xodim" and u["role"] != "admin":
        raise HTTPException(403, "Faqat super admin")
    con.execute("DELETE FROM removed_people WHERE id=?", (rid,))
    con.commit()
    SEC.audit(con, u, "royxatga_qaytarildi", {"tur": r["kind"], "ism": r["full_name"]}, ip(request))
    return {"ok": True}


# ------------------------------------------------------------------ so‘rovnomalar
SURVEY_EDITORS = ("rahbariyat", "admin", "oqituvchi")


def _creator_role(s):
    return s["creator_role"] or "admin"


def _survey_visible(u, s) -> bool:
    """Kim ko‘radi: o‘qituvchi yaratgan – o‘qituvchi o‘zi, rahbariyat va super admin; rahbariyat yaratgan – rahbariyat va
    super admin; super admin (admin) yaratgan – faqat super admin."""
    if u["role"] == "admin":
        return True
    if u["role"] == "rahbariyat":
        return _creator_role(s) in ("rahbariyat", "oqituvchi")
    if u["role"] == "oqituvchi":
        return s["created_by"] == u["id"]
    return False


def _survey(con, sid, u=None):
    s = con.execute("SELECT * FROM surveys WHERE id=?", (sid,)).fetchone()
    if not s or (s["deleted_at"] and (not u or u["role"] != "admin")):
        raise HTTPException(404, "So‘rovnoma topilmadi")
    if u and not _survey_visible(u, s):
        raise HTTPException(404, "So‘rovnoma topilmadi")
    return s


def _sq(con, sid):
    out = []
    for r in con.execute("SELECT * FROM survey_questions WHERE survey_id=? ORDER BY pos, id", (sid,)):
        d = dict(r)
        d["options"] = json.loads(d["options"] or "[]")
        d["extra"] = json.loads(d.get("extra") or "{}")
        out.append(d)
    return out


def _survey_open(s) -> bool:
    if s["status"] != "open" or s["deleted_at"]:
        return False
    t = db.now()
    if s["opens_at"] and t < s["opens_at"]:
        return False
    if s["closes_at"] and t > s["closes_at"]:
        return False
    return True


def _teacher_scope(con, u, targets: dict) -> dict:
    """O‘qituvchi faqat o‘z guruhlariga (va shu guruh talabalariga) yubora oladi."""
    mine = _teacher_groups(con, u)
    t = SV.clean_targets(targets)
    t["groups"] = sorted(set(t.get("groups", [])) & mine) or sorted(mine)
    t["roles"] = ["talaba"]
    if t.get("users"):
        ok = {r["id"] for r in con.execute(
            f"SELECT u.id FROM users u JOIN students s ON s.id=u.student_id WHERE s.group_id IN ({','.join('?' * len(mine)) or 'NULL'})", list(mine))}
        t["users"] = [x for x in t["users"] if x in ok]
    for k in ("directions", "courses", "faculties", "kafedras", "positions"):
        t.pop(k, None)
    return t


def _survey_row(con, s, aud_n=None):
    d = dict(s)
    d["targets"] = json.loads(s["targets"] or "{}")
    d["questions"] = con.execute("SELECT COUNT(*) c FROM survey_questions WHERE survey_id=?", (s["id"],)).fetchone()["c"]
    d["responses"] = con.execute("SELECT COUNT(*) c FROM survey_responses WHERE survey_id=?", (s["id"],)).fetchone()["c"]
    if aud_n is not None:
        d["audience"] = aud_n
    d["is_open"] = _survey_open(s)
    d["diss"] = bool(con.execute("""SELECT 1 FROM survey_questions WHERE survey_id=? AND extra LIKE '%"block": "C"%' LIMIT 1""", (s["id"],)).fetchone())
    return d


@app.get("/api/surveys/meta", tags=["So‘rovnomalar"])
def surveys_meta(u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    """Yuborish uchun tanlov ro‘yxatlari: guruhlar, yo‘nalishlar, kurslar, fakultetlar (dekanatlar), kafedralar, foydalanuvchilar."""
    mine = _teacher_groups(con, u) if u["role"] == "oqituvchi" else None
    groups = [dict(r) for r in con.execute("""SELECT g.id, g.name, g.direction, g.course, f.name faculty FROM groups_ g
              LEFT JOIN faculties f ON f.id=g.faculty_id ORDER BY g.name""") if mine is None or r["id"] in mine]
    users = [dict(r) for r in con.execute("""SELECT u.id, u.full_name, u.login, u.role, g.name grp, u.kafedra FROM users u
              LEFT JOIN students s ON s.id=u.student_id LEFT JOIN groups_ g ON g.id=s.group_id
              WHERE u.active=1 ORDER BY u.role, u.full_name""")
             if mine is None or (r["role"] == "talaba" and any(g["name"] == r["grp"] for g in groups))]
    return {"groups": groups, "users": users[:5000],
            "directions": sorted({g["direction"] for g in groups if g["direction"]}),
            "courses": sorted({g["course"] for g in groups if g["course"]}),
            "faculties": [dict(r) for r in con.execute("SELECT id, name FROM faculties ORDER BY name")] if mine is None else [],
            "kafedras": [r["kafedra"] for r in con.execute("SELECT DISTINCT kafedra FROM users WHERE kafedra IS NOT NULL AND kafedra<>'' UNION SELECT DISTINCT kafedra FROM staff WHERE kafedra IS NOT NULL ORDER BY 1")] if mine is None else [],
            "positions": [r["p"] for r in con.execute("SELECT DISTINCT position p FROM users WHERE position IS NOT NULL UNION SELECT DISTINCT position FROM staff WHERE position IS NOT NULL ORDER BY 1")] if mine is None else [],
            "templates": sorted([{"key": k, "title": v["title"], "description": v["description"], "goal": v.get("goal") or "",
                                  "anonymous": bool(v.get("anonymous")), "diss": k.startswith("diss_"), "questions": len(v["questions"])}
                                 for k, v in SV.TEMPLATES.items()], key=lambda x: not x["diss"]),
            "teacher": u["role"] == "oqituvchi"}


@app.get("/api/surveys", tags=["So‘rovnomalar"])
def surveys_list(u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    q = "SELECT * FROM surveys" + ("" if u["role"] == "admin" else " WHERE deleted_at IS NULL")
    return [_survey_row(con, s) for s in con.execute(q + " ORDER BY id DESC") if _survey_visible(u, s)]


class SurveyIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    goal: Optional[str] = Field(default=None, max_length=1000)
    anonymous: bool = False
    ask_demo: bool = False
    template: Optional[str] = None


@app.post("/api/surveys", tags=["So‘rovnomalar"])
def survey_create(b: SurveyIn, request: Request, u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    cur = con.execute("""INSERT INTO surveys(title,description,goal,anonymous,ask_demo,created_by,created_by_name,creator_role,created_at)
                         VALUES(?,?,?,?,?,?,?,?,?)""", (b.title.strip(), (b.description or "").strip() or None, (b.goal or "").strip() or None,
                                                       int(b.anonymous), int(b.ask_demo), u["id"], u["full_name"] or u["login"], u["role"], db.now()))
    sid = cur.lastrowid
    tpl = SV.TEMPLATES.get(b.template or "")
    if tpl:
        for i, q in enumerate(tpl["questions"]):
            _add_q(con, sid, SV.clean_question(q), i)
        con.execute("UPDATE surveys SET goal=COALESCE(goal,?), description=COALESCE(description,?), anonymous=MAX(anonymous,?) WHERE id=?",
                    (tpl.get("goal"), tpl.get("description"), int(bool(tpl.get("anonymous"))), sid))
    con.commit()
    SEC.audit(con, u, "sorovnoma_yaratildi", {"id": sid, "shablon": b.template}, ip(request))
    return {"id": sid}


def _add_q(con, sid, q, pos=None):
    if pos is None:
        pos = con.execute("SELECT COALESCE(MAX(pos),-1)+1 p FROM survey_questions WHERE survey_id=?", (sid,)).fetchone()["p"]
    return con.execute("""INSERT INTO survey_questions(survey_id,pos,type,text,options,required,swot,section,extra)
                          VALUES(?,?,?,?,?,?,?,?,?)""", (sid, pos, q["type"], q["text"], SV.dumps(q["options"]),
                                                       q["required"], q["swot"], q["section"], SV.dumps(q.get("extra") or {}))).lastrowid


@app.get("/api/surveys/{sid}", tags=["So‘rovnomalar"])
def survey_get(sid: int, u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    s = _survey(con, sid, u)
    d = _survey_row(con, s, len(SV.audience(con, json.loads(s["targets"] or "{}"))))
    d["items"] = _sq(con, sid)
    return d


class SurveyPatch(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    goal: Optional[str] = Field(default=None, max_length=1000)
    ask_demo: Optional[bool] = None
    show_votes: Optional[bool] = None
    anonymous: Optional[bool] = None
    status: Optional[str] = None
    opens_at: Optional[str] = None
    closes_at: Optional[str] = None
    targets: Optional[dict] = None


def _utc_from_local(v: str | None):
    """«2026-12-07T10:00» (mahalliy vaqt) → UTC ISO; bo‘sh – None."""
    if not v:
        return None
    try:
        t = _dt.fromisoformat(v.replace("Z", ""))
    except ValueError:
        raise HTTPException(400, "Sana noto‘g‘ri")
    return (t.replace(tzinfo=None) - _td(hours=config.TZ_HOURS)).replace(tzinfo=_tz.utc).isoformat()


@app.patch("/api/surveys/{sid}", tags=["So‘rovnomalar"])
def survey_patch(sid: int, b: SurveyPatch, request: Request, u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    s = _survey(con, sid, u)
    sets = {}
    if b.title is not None and b.title.strip():
        sets["title"] = b.title.strip()
    if b.description is not None:
        sets["description"] = b.description.strip() or None
    if b.goal is not None:
        sets["goal"] = b.goal.strip() or None
    for k in ("ask_demo", "show_votes"):
        if getattr(b, k) is not None:
            sets[k] = int(getattr(b, k))
    if b.anonymous is not None:
        if con.execute("SELECT 1 FROM survey_responses WHERE survey_id=?", (sid,)).fetchone() and bool(b.anonymous) != bool(s["anonymous"]):
            raise HTTPException(400, "Javoblar kelgandan keyin anonimlik rejimini o‘zgartirib bo‘lmaydi")
        sets["anonymous"] = int(b.anonymous)
    if b.targets is not None:
        t = _teacher_scope(con, u, b.targets) if u["role"] == "oqituvchi" else SV.clean_targets(b.targets)
        sets["targets"] = SV.dumps(t)
    if b.opens_at is not None:
        sets["opens_at"] = _utc_from_local(b.opens_at)
    if b.closes_at is not None:
        sets["closes_at"] = _utc_from_local(b.closes_at)
    if b.status is not None:
        if b.status not in ("draft", "open", "closed"):
            raise HTTPException(400, "Noto‘g‘ri holat")
        if b.status == "open":
            if not con.execute("SELECT 1 FROM survey_questions WHERE survey_id=?", (sid,)).fetchone():
                raise HTTPException(400, "So‘rovnomada savol yo‘q")
            if not json.loads(sets.get("targets", s["targets"]) or "{}"):
                raise HTTPException(400, "Kimga yuborishni tanlang")
        sets["status"] = b.status
    if sets:
        con.execute(f"UPDATE surveys SET {', '.join(k + '=?' for k in sets)} WHERE id=?", [*sets.values(), sid])
        con.commit()
        SEC.audit(con, u, "sorovnoma_yuborildi" if sets.get("status") == "open" else "sorovnoma_ozgartirildi",
                  {"id": sid, **({"holat": sets["status"]} if "status" in sets else {})}, ip(request))
    s = _survey(con, sid, u)
    return _survey_row(con, s, len(SV.audience(con, json.loads(s["targets"] or "{}"))))


@app.delete("/api/surveys/{sid}", tags=["So‘rovnomalar"])
def survey_delete(sid: int, request: Request, u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    _survey(con, sid, u)
    con.execute("UPDATE surveys SET deleted_at=?, status='closed' WHERE id=?", (db.now(), sid))
    con.commit()
    SEC.audit(con, u, "sorovnoma_ochirildi", {"id": sid}, ip(request))
    return {"ok": True}


class SQIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    type: str = "scale"
    options: list[str] = []
    required: bool = True
    swot: Optional[str] = None
    section: Optional[str] = Field(default=None, max_length=120)
    extra: Optional[dict] = None


def _no_answers_yet(con, sid):
    if con.execute("SELECT 1 FROM survey_responses WHERE survey_id=?", (sid,)).fetchone():
        raise HTTPException(400, "Javoblar kelgan so‘rovnomaning savollarini o‘zgartirib bo‘lmaydi. Nusxa oling.")


@app.post("/api/surveys/{sid}/questions", tags=["So‘rovnomalar"])
def survey_add_q(sid: int, b: SQIn, u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    _survey(con, sid, u)
    _no_answers_yet(con, sid)
    try:
        q = SV.clean_question(b.model_dump() if hasattr(b, "model_dump") else b.dict())
    except ValueError as e:
        raise HTTPException(400, str(e))
    qid = _add_q(con, sid, q)
    con.commit()
    return {"id": qid}


@app.put("/api/surveys/{sid}/questions/{qid}", tags=["So‘rovnomalar"])
def survey_edit_q(sid: int, qid: int, b: SQIn, u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    _survey(con, sid, u)
    _no_answers_yet(con, sid)
    try:
        q = SV.clean_question(b.model_dump() if hasattr(b, "model_dump") else b.dict())
    except ValueError as e:
        raise HTTPException(400, str(e))
    con.execute("UPDATE survey_questions SET type=?, text=?, options=?, required=?, swot=?, section=?, extra=? WHERE id=? AND survey_id=?",
                (q["type"], q["text"], SV.dumps(q["options"]), q["required"], q["swot"], q["section"], SV.dumps(q.get("extra") or {}), qid, sid))
    con.commit()
    return {"ok": True}


@app.delete("/api/surveys/{sid}/questions/{qid}", tags=["So‘rovnomalar"])
def survey_del_q(sid: int, qid: int, u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    _survey(con, sid, u)
    _no_answers_yet(con, sid)
    con.execute("DELETE FROM survey_questions WHERE id=? AND survey_id=?", (qid, sid))
    con.commit()
    return {"ok": True}


class MoveIn(BaseModel):
    order: list[int]


@app.post("/api/surveys/{sid}/order", tags=["So‘rovnomalar"])
def survey_order(sid: int, b: MoveIn, u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    _survey(con, sid, u)
    for i, qid in enumerate(b.order):
        con.execute("UPDATE survey_questions SET pos=? WHERE id=? AND survey_id=?", (i, qid, sid))
    con.commit()
    return {"ok": True}


@app.post("/api/surveys/{sid}/import", tags=["So‘rovnomalar"])
async def survey_import_q(sid: int, request: Request, file: UploadFile = File(...), replace: bool = Query(False),
                          u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    """Tayyor savollar ro‘yxatini yuklash: Excel/CSV (Savol | Turi | Variantlar | Majburiy | SWOT | Bo‘lim) yoki Word/TXT."""
    _survey(con, sid, u)
    _no_answers_yet(con, sid)
    try:
        qs, errs = SV.parse_file(file.filename or "", await file.read())
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(400, f"Faylni o‘qib bo‘lmadi: {e}")
    if not qs:
        raise HTTPException(400, "Fayldan savol topilmadi. " + "; ".join(errs[:5]))
    if replace:
        con.execute("DELETE FROM survey_questions WHERE survey_id=?", (sid,))
    for q in qs:
        _add_q(con, sid, q)
    con.commit()
    SEC.audit(con, u, "sorovnoma_savollari_yuklandi", {"id": sid, "soni": len(qs)}, ip(request))
    return {"added": len(qs), "errors": errs[:20]}


@app.post("/api/surveys/{sid}/copy", tags=["So‘rovnomalar"])
def survey_copy(sid: int, request: Request, u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    s = _survey(con, sid, u)
    cur = con.execute("""INSERT INTO surveys(title,description,goal,anonymous,ask_demo,targets,created_by,created_by_name,creator_role,created_at)
                         VALUES(?,?,?,?,?,?,?,?,?,?)""", (s["title"] + " (nusxa)", s["description"], s["goal"], s["anonymous"], s["ask_demo"],
                                                         s["targets"], u["id"], u["full_name"] or u["login"], u["role"], db.now()))
    for q in _sq(con, sid):
        _add_q(con, cur.lastrowid, q, q["pos"])
    con.commit()
    return {"id": cur.lastrowid}


def _responses(con, sid):
    out = []
    for r in con.execute("SELECT * FROM survey_responses WHERE survey_id=? ORDER BY id", (sid,)):
        out.append({"name": r["name"], "role": r["role"], "group": r["group_name"], "faculty": r["faculty"],
                    "direction": r["direction"], "course": r["course"], "kafedra": r["kafedra"],
                    "gender": r["gender"], "age": r["age"], "age_band": _age_band(r["age"]),
                    "answers": json.loads(r["answers"]), "at": _local(r["at"]), "source": r["source"]})
    return out


BY = {"group": "group", "faculty": "faculty", "direction": "direction", "course": "course", "role": "role", "kafedra": "kafedra",
      "gender": "gender", "age": "age_band"}


def _age_band(a):
    if not a:
        return None
    return "17–19" if a < 20 else "20–22" if a < 23 else "23–25" if a < 26 else "26–30" if a < 31 else "31+"


@app.get("/api/surveys/{sid}/results", tags=["So‘rovnomalar"])
def survey_results(sid: int, by: str = "faculty", u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    """Natijalar: savollar bo‘yicha taqsimot, indeks (0–100), kesim, SWOT, auditoriya qamrovi.
    Rahbariyat va admin barcha so‘rovnomalarni, o‘qituvchi faqat o‘zinikini ko‘radi."""
    s = _survey(con, sid, u)
    qs = _sq(con, sid)
    rs = _responses(con, sid)
    mn = max(5, A.min_n(con)) if s["anonymous"] else 1
    an = SV.analyze(qs, rs, mn, BY.get(by, "faculty"))
    aud = SV.audience(con, json.loads(s["targets"] or "{}"))
    done = {r["user_id"] for r in con.execute("SELECT user_id FROM survey_done WHERE survey_id=?", (sid,))}
    cov = {}
    for usr, p in aud:
        k = p["group"] or {"oqituvchi": "O‘qituvchilar", "rahbariyat": "Rahbariyat", "admin": "Admin"}.get(usr["role"], "—")
        c = cov.setdefault(k, {"name": k, "total": 0, "done": 0, "missing": []})
        c["total"] += 1
        if usr["id"] in done:
            c["done"] += 1
        else:
            c["missing"].append(usr["full_name"] or usr["login"])
    people = [] if s["anonymous"] else [{"name": r["name"], "role": r["role"], "group": r["group"], "faculty": r["faculty"],
                                          "direction": r["direction"], "course": r["course"], "at": r["at"],
                                          "score": _resp_score(qs, r["answers"])} for r in rs]
    return {"survey": _survey_row(con, s, len(aud)), "analysis": an, "swot": SV.swot(an),
            "coverage": sorted(cov.values(), key=lambda x: x["name"]), "people": people,
            "audience": len(aud), "done": len(done & {x[0]["id"] for x in aud}), "min_n": mn}


def _resp_score(qs, ans):
    sc = [SV.q_score(q, [ans[str(q["id"])]]) for q in qs if str(q["id"]) in ans and q["type"] in SV.SCORED]
    sc = [x for x in sc if x is not None]
    return round(sum(sc) / len(sc), 1) if sc else None


@app.get("/api/surveys/{sid}/export", tags=["So‘rovnomalar"])
def survey_export(sid: int, request: Request, by: str = "faculty", u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    s = _survey(con, sid, u)
    rp = _survey_report(con, s)
    qs, rs = rp.pop("questions"), rp.pop("responses")
    data = SH.to_xlsx(rp, qs, rs, SV.swot(rp["analysis"]), bool(s["anonymous"]), db.get_setting(con, "institution") or "")
    head, rows = SH.table(rp)
    data = _stamp(con, u, request, data, "survey", sid, f"So‘rovnoma natijalari: {s['title']}", SH.summary(rp), head, rows)
    SEC.audit(con, u, "sorovnoma_natijasi_yuklab_olindi", {"id": sid}, ip(request))
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f"attachment; filename=sorovnoma_{sid}.xlsx"})


@app.post("/api/surveys/{sid}/responses/import", tags=["So‘rovnomalar"])
async def survey_import_responses(sid: int, request: Request, file: UploadFile = File(...),
                                  u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    """Tashqi natijalarni yuklash (masalan, Google Forms → Excel/CSV): ustun nomlari savol matniga mos bo‘lishi kerak."""
    s = _survey(con, sid, u)
    qs = _sq(con, sid)
    try:
        headers, rows = importer.read_table(file.filename or "natija.xlsx", await file.read())
        rs, errs = SV.import_responses(qs, headers, rows)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(400, f"Faylni o‘qib bo‘lmadi: {e}")
    for r in rs:
        con.execute("""INSERT INTO survey_responses(survey_id,user_id,name,role,group_name,faculty,direction,course,answers,source,at)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?)""", (sid, None, None, r.get("role"), r.get("group"), r.get("faculty"),
                                                         r.get("direction"), int(r["course"]) if str(r.get("course") or "").isdigit() else None,
                                                         SV.dumps(r["answers"]), "import", db.now()))
    con.commit()
    SEC.audit(con, u, "sorovnoma_javoblari_import", {"id": sid, "soni": len(rs)}, ip(request))
    return {"added": len(rs), "errors": errs}


# ---- respondent tomoni
@app.get("/api/my/surveys", tags=["So‘rovnomalar"])
def my_surveys(u=Depends(current_user), con=Depends(get_con)):
    p = SV.profile(con, u)
    done = {r["survey_id"]: r["at"] for r in con.execute("SELECT survey_id, at FROM survey_done WHERE user_id=?", (u["id"],))}
    out = []
    for s in con.execute("SELECT * FROM surveys WHERE status IN ('open','closed') AND deleted_at IS NULL ORDER BY id DESC"):
        if not SV.matches(json.loads(s["targets"] or "{}"), u, p):
            continue
        if s["status"] == "closed" and s["id"] not in done:
            continue
        out.append({"id": s["id"], "title": s["title"], "description": s["description"], "anonymous": bool(s["anonymous"]),
                    "open": _survey_open(s), "done": s["id"] in done, "done_at": _local(done.get(s["id"])) if s["id"] in done else None,
                    "closes_at": _local(s["closes_at"]) if s["closes_at"] else None,
                    "questions": con.execute("SELECT COUNT(*) c FROM survey_questions WHERE survey_id=?", (s["id"],)).fetchone()["c"]})
    return {"items": out, "pending": sum(1 for x in out if x["open"] and not x["done"])}


def _my_survey(con, sid, u):
    s = con.execute("SELECT * FROM surveys WHERE id=? AND deleted_at IS NULL", (sid,)).fetchone()
    if not s or not SV.matches(json.loads(s["targets"] or "{}"), u, SV.profile(con, u)):
        raise HTTPException(404, "So‘rovnoma topilmadi")
    return s


@app.get("/api/my/surveys/{sid}", tags=["So‘rovnomalar"])
def my_survey(sid: int, u=Depends(current_user), con=Depends(get_con)):
    s = _my_survey(con, sid, u)
    p = SV.profile(con, u)
    fac = con.execute("SELECT name FROM faculties WHERE id=?", (p["faculty_id"],)).fetchone() if p["faculty_id"] else None
    dm = _demo_of(con, u)
    return {"id": s["id"], "title": s["title"], "description": s["description"], "goal": s["goal"], "anonymous": bool(s["anonymous"]),
            "ask_demo": bool(s["ask_demo"]), "demo": dm,
            "open": _survey_open(s), "done": bool(con.execute("SELECT 1 FROM survey_done WHERE survey_id=? AND user_id=?", (sid, u["id"])).fetchone()),
            "items": [{**{k: q[k] for k in ("id", "type", "text", "options", "required", "section")},
                       "extra": {k: v for k, v in q["extra"].items() if k != "correct"}} for q in _sq(con, sid)],
            "me": {"name": u["full_name"], "group": p["group"], "direction": p["direction"], "course": p["course"],
                   "faculty": fac["name"] if fac else None, "kafedra": p["kafedra"]}}


def _demo_of(con, u):
    """Jins va yosh: talaba ro‘yxatidan (HEMIS), bo‘lmasa respondent o‘zi kiritadi."""
    if not u["student_id"]:
        return {"gender": None, "age": None}
    r = con.execute("SELECT gender, birth_year FROM roster WHERE student_id=?", (u["student_id"],)).fetchone()
    if not r:
        return {"gender": None, "age": None}
    return {"gender": r["gender"], "age": (_dt.now(_tz.utc).year - r["birth_year"]) if r["birth_year"] else None}


class SAnsIn(BaseModel):
    answers: dict
    gender: Optional[str] = None
    age: Optional[int] = Field(default=None, ge=10, le=100)


class SFileIn(BaseModel):
    file: str = Field(max_length=7_200_000)
    fname: Optional[str] = Field(default=None, max_length=200)


@app.post("/api/my/surveys/{sid}/file", tags=["So‘rovnomalar"])
def my_survey_file(sid: int, q: int, b: SFileIn, u=Depends(current_user), con=Depends(get_con)):
    """Fayl javobi (Word, PDF yoki rasm, 5 MB gacha). Qaytgan raqam javobga yoziladi."""
    s = _my_survey(con, sid, u)
    if not _survey_open(s):
        raise HTTPException(400, "So‘rovnoma yopiq")
    qq = next((x for x in _sq(con, sid) if x["id"] == q and x["type"] == "file"), None)
    if not qq:
        raise HTTPException(404, "Savol topilmadi")
    m = re.match(r"^data:([\w/.+-]+);base64,(.+)$", b.file, re.S)
    if not m:
        raise HTTPException(400, "Fayl o‘qilmadi")
    mime, data = m.group(1).lower(), m.group(2)
    kind = qq["extra"].get("accept", "any")
    allowed = SV.FILE_MIME.get(kind) or sum(SV.FILE_MIME.values(), ())
    if mime not in allowed:
        raise HTTPException(400, "Bu savolga faqat quyidagi fayl turi qabul qilinadi: " + SV.FILE_KINDS.get(kind, ""))
    try:
        raw = base64.b64decode(data, validate=True)
    except Exception:
        raise HTTPException(400, "Fayl buzilgan")
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(400, "Fayl hajmi 5 MB dan oshmasligi kerak")
    cur = con.execute("INSERT INTO survey_files(survey_id,question_id,user_id,data,mime,fname,size,at) VALUES(?,?,?,?,?,?,?,?)",
                      (sid, q, u["id"], data, mime, (b.fname or "fayl")[:200], len(raw), db.now()))
    con.commit()
    return {"id": cur.lastrowid, "fname": b.fname, "size": len(raw)}


@app.get("/api/surveys/{sid}/files/{fid}", tags=["So‘rovnomalar"])
def survey_file_get(sid: int, fid: int, u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    _survey(con, sid, u)
    f = con.execute("SELECT * FROM survey_files WHERE id=? AND survey_id=?", (fid, sid)).fetchone()
    if not f:
        raise HTTPException(404, "Fayl topilmadi")
    return {"mime": f["mime"], "fname": f["fname"], "data": f["data"]}


@app.post("/api/my/surveys/{sid}", tags=["So‘rovnomalar"])
def my_survey_submit(sid: int, b: SAnsIn, request: Request, u=Depends(current_user), con=Depends(get_con)):
    """Javobni yuborish. Ism-familiya, guruh, yo‘nalish, kurs, fakultet hisobdan avtomatik olinadi
    (anonim so‘rovnomada ism saqlanmaydi, faqat kesim)."""
    s = _my_survey(con, sid, u)
    if not _survey_open(s):
        raise HTTPException(400, "So‘rovnoma yopiq")
    if con.execute("SELECT 1 FROM survey_done WHERE survey_id=? AND user_id=?", (sid, u["id"])).fetchone():
        raise HTTPException(400, "Siz bu so‘rovnomadan o‘tgansiz")
    qs = _sq(con, sid)
    try:
        ans = SV.validate_answers(qs, {str(k): v for k, v in b.answers.items()})
    except ValueError as e:
        raise HTTPException(400, str(e))
    for q in qs:  # fayl javobi shu foydalanuvchi shu savolga yuklagan fayl bo‘lishi shart
        fid = ans.get(str(q["id"])) if q["type"] == "file" else None
        if fid and not con.execute("SELECT 1 FROM survey_files WHERE id=? AND survey_id=? AND question_id=? AND user_id=?",
                                   (fid, sid, q["id"], u["id"])).fetchone():
            raise HTTPException(400, f"«{q['text'][:50]}»: faylni qayta yuklang")
    dm = _demo_of(con, u)
    gender = dm["gender"] or (b.gender if b.gender in ("erkak", "ayol") else None)
    age = dm["age"] or b.age
    if s["ask_demo"] and (not gender or not age):
        raise HTTPException(400, "Jinsingiz va yoshingizni belgilang")
    p = SV.profile(con, u)
    fac = con.execute("SELECT name FROM faculties WHERE id=?", (p["faculty_id"],)).fetchone() if p["faculty_id"] else None
    anon = bool(s["anonymous"])
    con.execute("INSERT INTO survey_done(survey_id,user_id,at) VALUES(?,?,?)", (sid, u["id"], db.now()))
    con.execute("""INSERT INTO survey_responses(survey_id,user_id,name,role,group_name,faculty,direction,course,kafedra,gender,age,answers,at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (sid, None if anon else u["id"], None if anon else (u["full_name"] or u["login"]), u["role"], p["group"],
                 fac["name"] if fac else None, p["direction"], p["course"], p["kafedra"], gender, age, SV.dumps(ans),
                 db.now()[:10] + "T00:00:00+00:00" if anon else db.now()))
    if anon:  # anonim so‘rovnomada fayl ham shaxsga bog‘lanmaydi
        con.execute("UPDATE survey_files SET user_id=NULL WHERE survey_id=? AND user_id=?", (sid, u["id"]))
    con.commit()
    SEC.audit(con, u, "sorovnomadan_otdi", {"id": sid}, ip(request))
    try:
        fb = TV.survey_feedback(qs, ans)
    except Exception:  # tavsiya – qo‘shimcha xizmat, javob saqlanishiga to‘sqinlik qilmaydi
        fb = None
    extra = {}
    quiz = [q for q in qs if q["type"] == "quiz"]
    if quiz:
        ok = [{"text": q["text"], "your": q["options"][ans[str(q["id"])]] if str(q["id"]) in ans else None,
               "correct": q["options"][q["extra"]["correct"]], "ok": ans.get(str(q["id"])) == q["extra"]["correct"]} for q in quiz]
        extra["quiz"] = {"items": ok, "score": round(100 * sum(x["ok"] for x in ok) / len(ok), 1)}
    votes = [q for q in qs if q["type"] == "vote"]
    if votes and s["show_votes"]:
        an = SV.analyze(votes, _responses(con, sid), 1)
        extra["votes"] = [{"text": q["text"], "options": q["options"], "counts": q["counts"], "pct": q["pct"], "n": q["n"]} for q in an["questions"]]
    return {"ok": True, "feedback": fb, **extra}


@app.get("/api/my/surveys/{sid}/feedback", tags=["So‘rovnomalar"])
def my_survey_feedback(sid: int, u=Depends(current_user), con=Depends(get_con)):
    """Ismli so‘rovnomada talaba o‘z natijasi va tavsiyalarini qayta ko‘radi (anonimda javob shaxsga bog‘lanmaydi)."""
    s = _my_survey(con, sid, u)
    r = con.execute("SELECT answers FROM survey_responses WHERE survey_id=? AND user_id=? ORDER BY id DESC LIMIT 1", (sid, u["id"])).fetchone()
    if s["anonymous"] or not r:
        raise HTTPException(404, "Anonim so‘rovnomada tavsiyalar faqat yuborilgan zahoti ko‘rsatiladi")
    return {"title": s["title"], "feedback": TV.survey_feedback(_sq(con, sid), json.loads(r["answers"]))}


@app.get("/api/surveys-sample/{kind}", tags=["So‘rovnomalar"])
def survey_sample(kind: str, u=Depends(role(*SURVEY_EDITORS))):
    if kind == "csv":
        return Response(SV.SAMPLE_CSV.encode("utf-8-sig"), media_type="text/csv",
                        headers={"Content-Disposition": "attachment; filename=sorovnoma_namuna.csv"})
    return Response(SV.SAMPLE_TXT.encode("utf-8"), media_type="text/plain; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=sorovnoma_namuna.txt"})


@app.get("/api/surveys-overview", tags=["So‘rovnomalar"])
def surveys_overview(u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    """Statistik jadval: har bir so‘rovnoma maqsadi, muallifi, ishtirokchilar, natija, foydalilik, asosiy xulosa va tavsiya.
    Super admin barcha so‘rovnomalarni, rahbariyat – o‘qituvchi va rahbariyat yaratganlarini ko‘radi."""
    rows = []
    for s in con.execute("SELECT * FROM surveys WHERE deleted_at IS NULL AND status<>'draft' ORDER BY id DESC"):
        if not _survey_visible(u, s):
            continue
        rp = _survey_report(con, s)
        rows.append({"id": s["id"], "title": s["title"], "goal": s["goal"], "author": s["created_by_name"], "creator_role": _creator_role(s),
                     "status": s["status"], "anonymous": bool(s["anonymous"]), "created_at": _local(s["created_at"]),
                     "responses": rp["n"], "audience": rp["audience"], "rate": rp["coverage"],
                     "index": rp["analysis"]["index"], "level": rp["analysis"]["level"], "usefulness": rp["usefulness"],
                     "useful_level": rp["useful_level"], "conclusion": (rp["conclusions"] or [""])[1 if len(rp["conclusions"]) > 1 else 0],
                     "recommendation": rp["recommendations"][0]["action"] if rp["recommendations"] else None,
                     "types": sorted({q["type"] for q in rp["analysis"]["questions"]})})
    return {"surveys": rows}


def _survey_report(con, s):
    qs = _sq(con, s["id"])
    rs = _responses(con, s["id"])
    mn = max(5, A.min_n(con)) if s["anonymous"] else 1
    aud = SV.audience(con, json.loads(s["targets"] or "{}"))
    done = {r["user_id"] for r in con.execute("SELECT user_id FROM survey_done WHERE survey_id=?", (s["id"],))}
    sd = dict(s)
    sd["created_at"] = _local(s["created_at"])
    sd["creator_role"] = _creator_role(s)
    rp = SH.build(sd, qs, rs, len(aud), len(done & {x[0]["id"] for x in aud}) if aud else len(rs), mn)
    rp["questions"], rp["responses"] = qs, rs
    return rp


@app.get("/api/diss/summary", tags=["So‘rovnomalar"])
def diss_summary(u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    """Dissertatsiya so‘rovnomalari: har biri bo‘yicha n, REI₀, tamoyillar K_i (II bob uchun umumiy ko‘rinish)."""
    out = []
    for s in con.execute("SELECT * FROM surveys WHERE deleted_at IS NULL ORDER BY id DESC"):
        if not _survey_visible(u, s) or not _survey_row(con, s)["diss"]:
            continue
        d = _survey_report(con, s).get("diss") or {}
        out.append({"id": s["id"], "title": s["title"], "status": s["status"], "created_at": _local(s["created_at"]), "n": d.get("n", 0),
                    "rei0": d.get("rei0"), "level": d.get("rei0_level"), "principles": d.get("principles", []),
                    "kind": "talaba" if any(p.get("B") is not None for p in d.get("principles", [])) else "oqituvchi",
                    "alpha": {x["scale"][:1]: x["alpha"] for x in d.get("reliability", []) if x["scale"][:1] in "CDE"}})
    return {"surveys": out, "templates": [{"key": k, "title": v["title"], "questions": len(v["questions"])} for k, v in SV.TEMPLATES_DISS.items()]}


@app.get("/api/surveys/{sid}/report", tags=["So‘rovnomalar"])
def survey_report(sid: int, u=Depends(role(*SURVEY_EDITORS)), con=Depends(get_con)):
    """To‘liq tahliliy hisobot (PDF uchun): maqsad, ishtirokchilar, kesimlar, natijalar, xulosalar, foydalilik, tavsiyalar."""
    s = _survey(con, sid, u)
    rp = _survey_report(con, s)
    qs, rs = rp.pop("questions"), rp.pop("responses")
    imgs = {q["id"]: q["extra"].get("image") for q in qs if q["extra"].get("image")}
    for q in rp["analysis"]["questions"]:
        if q["id"] in imgs:
            q["image"] = imgs[q["id"]]
    rp["people"] = [] if s["anonymous"] else [{"name": r["name"], "group": r["group"], "course": r["course"], "gender": r["gender"],
                                                "age": r["age"], "at": r["at"], "score": _resp_score(qs, r["answers"])} for r in rs]
    rp["targets"] = json.loads(s["targets"] or "{}")
    rp["institution"] = db.get_setting(con, "institution")
    return rp


class IssueIn(BaseModel):
    kind: str
    ref: str = ""
    base: str = ""


@app.post("/api/verify/issue", tags=["Hujjat tekshiruvi"])
def verify_issue(b: IssueIn, request: Request, u=Depends(current_user), con=Depends(get_con)):
    """Chop etiladigan (PDF) hujjat uchun QR: ma’lumotlar server tomonida qayta hisoblanadi va nusxasi saqlanadi."""
    if b.kind == "survey":
        if u["role"] not in SURVEY_EDITORS:
            raise HTTPException(403, "Ruxsat yo‘q")
        s = _survey(con, int(b.ref or 0), u)
        rp = _survey_report(con, s)
        head, rows = SH.table(rp)
        rec = HJ.issue(con, u, "survey", s["id"], f"So‘rovnoma natijalari: {s['title']}", SH.summary(rp), head, rows)
    elif b.kind == "qaydnoma":
        if u["role"] not in TEST_EDITORS:
            raise HTTPException(403, "Ruxsat yo‘q")
        bid, _, grp = (b.ref or "").partition(":")
        q = _qaydnoma(con, u, int(bid or 0), grp)
        rec = HJ.issue(con, u, "qaydnoma", b.ref, *_qd_snapshot(q))
    elif b.kind == "attempt":
        a = con.execute("SELECT * FROM test_attempts WHERE id=?", (int(b.ref or 0),)).fetchone()
        if not a or not a["finished_at"] or (u["role"] == "talaba" and a["user_id"] != u["id"]) or u["role"] not in ("talaba", *TEST_EDITORS):
            raise HTTPException(404, "Natija topilmadi")
        bk = con.execute("SELECT * FROM test_banks WHERE id=?", (a["bank_id"],)).fetchone()
        st = con.execute("SELECT full_name, login FROM users WHERE id=?", (a["user_id"],)).fetchone()
        rec = HJ.issue(con, u, "attempt", a["id"], f"Test natijasi: {bk['title']}",
                       [["Talaba", st["full_name"] or st["login"]], ["Test", bk["title"]], ["Fan", bk["subject"] or "—"],
                        ["Natija, %", a["score"]], ["To‘g‘ri javoblar", f"{a['correct']}/{a['total']}"], ["Baho", FT.mark(a["score"])],
                        ["Qaydnoma", a["qaydnoma"] or "—"], ["Topshirilgan", _local(a["finished_at"])]])
    elif b.kind == "report":
        if u["role"] not in ("oqituvchi", "rahbariyat", "admin"):
            raise HTTPException(403, "Ruxsat yo‘q")
        p = latest_period(con, int(b.ref) if (b.ref or "").isdigit() else None)
        rows = REP.overview_rows(_report_blocks(con, u, p), "uz")
        rec = HJ.issue(con, u, "report", p["id"], f"Tahliliy hisobot – {p['name']}",
                       [["Muassasa", db.get_setting(con, "institution")], ["O‘lchov davri", p["name"]],
                        ["Ma’lumot turi", "sintetik (demo)" if is_demo(con) else "haqiqiy"]], rows[0] if rows else None, rows[1:] if rows else None)
    else:
        raise HTTPException(400, "Noma’lum hujjat turi")
    SEC.audit(con, u, "hujjat_qr_berildi", {"tur": b.kind, "kod": rec["code"]}, ip(request))
    return HJ.qr_info(rec, b.base)


@app.get("/api/verify/{code}", tags=["Hujjat tekshiruvi"])
def verify_get(code: str, con=Depends(get_con)):
    """Ochiq (login talab qilinmaydi): QR kod bo‘yicha hujjatning asl ma’lumotlari va sanasi."""
    r = HJ.get(con, code)
    if not r:
        raise HTTPException(404, "Hujjat topilmadi")
    r["kind_name"] = HJ.KINDS.get(r["kind"], r["kind"])
    r.pop("ref", None)
    return r


# ------------------------------------------------------------------ murojaatlar
APPEAL_CATS = ("oquv", "dars_jadvali", "baholash", "oqituvchi", "moliya", "yotoqxona", "texnik", "kamsitish", "boshqa")
APPEAL_STATUS = ("yangi", "korilmoqda", "hal_qilindi", "rad_etildi")


class AppealIn(BaseModel):
    category: str
    subject: str = Field(min_length=3, max_length=200)
    text: str = Field(min_length=5, max_length=5000)
    anonymous: bool = False


def _appeal_row(con, a, staff: bool):
    d = dict(a)
    if a["anonymous"] and staff:
        d["name"] = None
    d["created"] = _local(a["created_at"])
    d["updated"] = _local(a["updated_at"])
    d["msgs"] = [{"id": m["id"], "author": (m["author"] if (m["staff"] or not a["anonymous"] or not staff) else None), "staff": bool(m["staff"]),
                  "text": m["text"], "at": _local(m["at"]), "reaction": m["reaction"]} for m in con.execute("SELECT * FROM appeal_msgs WHERE appeal_id=? ORDER BY id", (a["id"],))]
    d.pop("user_id", None)
    return d


@app.post("/api/appeals", tags=["Murojaatlar"])
def appeal_create(b: AppealIn, request: Request, u=Depends(current_user), con=Depends(get_con)):
    if b.category not in APPEAL_CATS:
        raise HTTPException(400, "Murojaat turini tanlang")
    recent = con.execute("SELECT COUNT(*) c FROM appeals WHERE user_id=? AND created_at>?",
                         (u["id"], (_dt.now(_tz.utc) - _td(hours=1)).replace(microsecond=0).isoformat())).fetchone()["c"]
    if recent >= 5:
        raise HTTPException(429, "Bir soatda 5 tadan ortiq murojaat yuborib bo‘lmaydi")
    p = SV.profile(con, u)
    fac = con.execute("SELECT name FROM faculties WHERE id=?", (p["faculty_id"],)).fetchone() if p["faculty_id"] else None
    pr = "yuqori" if b.category in ("kamsitish",) else "oddiy"
    t = db.now()
    cur = con.execute("""INSERT INTO appeals(user_id,category,subject,text,anonymous,priority,name,role,group_name,faculty,created_at,updated_at)
                         VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""", (u["id"], b.category, b.subject.strip(), b.text.strip(), int(b.anonymous), pr,
                                                             u["full_name"] or u["login"], u["role"], p["group"], fac["name"] if fac else None, t, t))
    con.commit()
    SEC.audit(con, u, "murojaat_yuborildi", {"id": cur.lastrowid, "tur": b.category}, ip(request))
    return {"id": cur.lastrowid}


@app.get("/api/appeals/my", tags=["Murojaatlar"])
def appeals_my(u=Depends(current_user), con=Depends(get_con)):
    return [_appeal_row(con, a, False) for a in con.execute("SELECT * FROM appeals WHERE user_id=? ORDER BY id DESC", (u["id"],))]


@app.get("/api/appeals", tags=["Murojaatlar"])
def appeals_all(status: str = "", category: str = "", q: str = "", u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    where, args = [], []
    if status:
        where.append("status=?"); args.append(status)
    if category:
        where.append("category=?"); args.append(category)
    if q.strip():
        where.append("(lower(subject) LIKE ? OR lower(text) LIKE ?)"); args += ["%" + q.strip().lower() + "%"] * 2
    rows = [_appeal_row(con, a, True) for a in con.execute(
        f"SELECT * FROM appeals {'WHERE ' + ' AND '.join(where) if where else ''} ORDER BY (status='yangi') DESC, priority='yuqori' DESC, id DESC LIMIT 500", args)]
    stats = {"by_status": {r["status"]: r["c"] for r in con.execute("SELECT status, COUNT(*) c FROM appeals GROUP BY status")},
             "by_category": {r["category"]: r["c"] for r in con.execute("SELECT category, COUNT(*) c FROM appeals GROUP BY category")},
             "by_faculty": [dict(r) for r in con.execute("SELECT COALESCE(faculty,'—') name, COUNT(*) c FROM appeals GROUP BY faculty ORDER BY c DESC LIMIT 20")],
             "total": con.execute("SELECT COUNT(*) c FROM appeals").fetchone()["c"]}
    closed = con.execute("SELECT created_at, closed_at FROM appeals WHERE closed_at IS NOT NULL").fetchall()
    hours = [(_parse_ts(c["closed_at"]) - _parse_ts(c["created_at"])).total_seconds() / 3600 for c in closed]
    stats["avg_hours"] = round(sum(hours) / len(hours), 1) if hours else None
    rt = con.execute("SELECT AVG(rating) r, COUNT(rating) n FROM appeals WHERE rating IS NOT NULL").fetchone()
    stats["rating"] = round(rt["r"], 2) if rt["r"] else None
    stats["rated"] = rt["n"]
    stats["reactions"] = {r["reaction"]: r["c"] for r in con.execute("SELECT reaction, COUNT(*) c FROM appeal_msgs WHERE reaction IS NOT NULL GROUP BY reaction")}
    return {"items": rows, "stats": stats}


class AppealReply(BaseModel):
    text: Optional[str] = Field(default=None, max_length=5000)
    status: Optional[str] = None


@app.post("/api/appeals/{aid}/reply", tags=["Murojaatlar"])
def appeal_reply(aid: int, b: AppealReply, request: Request, u=Depends(current_user), con=Depends(get_con)):
    a = con.execute("SELECT * FROM appeals WHERE id=?", (aid,)).fetchone()
    staff = u["role"] in ("rahbariyat", "admin")
    if not a or (not staff and a["user_id"] != u["id"]):
        raise HTTPException(404, "Murojaat topilmadi")
    t = db.now()
    if b.text and b.text.strip():
        con.execute("INSERT INTO appeal_msgs(appeal_id,user_id,author,staff,text,at) VALUES(?,?,?,?,?,?)",
                    (aid, u["id"], u["full_name"] or u["login"], int(staff), b.text.strip(), t))
        if staff and a["status"] == "yangi" and not b.status:
            con.execute("UPDATE appeals SET status='korilmoqda' WHERE id=?", (aid,))
        if not staff and a["status"] in ("hal_qilindi", "rad_etildi"):
            con.execute("UPDATE appeals SET status='korilmoqda', closed_at=NULL WHERE id=?", (aid,))
    if b.status:
        if not staff or b.status not in APPEAL_STATUS:
            raise HTTPException(400, "Noto‘g‘ri holat")
        con.execute("UPDATE appeals SET status=?, closed_at=? WHERE id=?",
                    (b.status, t if b.status in ("hal_qilindi", "rad_etildi") else None, aid))
    con.execute("UPDATE appeals SET updated_at=? WHERE id=?", (t, aid))
    con.commit()
    SEC.audit(con, u, "murojaatga_javob", {"id": aid, "holat": b.status}, ip(request))
    return _appeal_row(con, con.execute("SELECT * FROM appeals WHERE id=?", (aid,)).fetchone(), staff)


@app.get("/api/appeals/export", tags=["Murojaatlar"])
def appeals_export(request: Request, u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Murojaatlar"
    ws.append(["№", "Sana", "Turi", "Mavzu", "Matn", "Muallif", "Rol", "Guruh", "Fakultet", "Holat", "Muhimlik", "Javoblar", "Yopilgan"])
    for a in con.execute("SELECT * FROM appeals ORDER BY id"):
        d = _appeal_row(con, a, True)
        ws.append([a["id"], d["created"], a["category"], a["subject"], a["text"], d["name"] or "anonim", a["role"],
                   a["group_name"], a["faculty"], a["status"], a["priority"],
                   "\n".join(f"{m['at']} {m['author'] or 'talaba'}: {m['text']}" for m in d["msgs"]), _local(a["closed_at"]) if a["closed_at"] else ""])
    for col, w in zip("ABCDEFGHIJKLM", (5, 16, 14, 30, 60, 24, 10, 12, 20, 12, 10, 60, 16)):
        ws.column_dimensions[col].width = w
    bio = io.BytesIO()
    wb.save(bio)
    SEC.audit(con, u, "murojaatlar_yuklab_olindi", None, ip(request))
    st = {r["status"]: r["c"] for r in con.execute("SELECT status, COUNT(*) c FROM appeals GROUP BY status")}
    data = _stamp(con, u, request, bio.getvalue(), "appeals", None, "Murojaatlar hisoboti",
                  [["Jami", sum(st.values())], ["Yangi", st.get("yangi", 0)], ["Ko‘rib chiqilmoqda", st.get("korilmoqda", 0)],
                   ["Hal qilindi", st.get("hal_qilindi", 0)], ["Rad etildi", st.get("rad_etildi", 0)]])
    return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=murojaatlar.xlsx"})


# ------------------------------------------------------------------ dars jadvali
@app.post("/api/schedule/import", tags=["Dars jadvali"])
async def schedule_import(request: Request, file: UploadFile = File(...), u=Depends(role("rahbariyat", "admin")), con=Depends(get_con)):
    try:
        headers, rows = importer.read_table(file.filename or "jadval.xlsx", await file.read())
        res = JD.import_rows(con, headers, rows)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(400, f"Faylni o‘qib bo‘lmadi: {e}")
    SEC.audit(con, u, "dars_jadvali_yuklandi", {"darslar": res["added"], "guruhlar": res["groups"]}, ip(request))
    return res


def _schedule(con, gid):
    rows = [dict(r) for r in con.execute("SELECT weekday, pair, time, subject, teacher, room, kind, week FROM schedule WHERE group_id=? ORDER BY weekday, pair, time", (gid,))]
    for r in rows:
        r["day"] = JD.DAY_NAMES[r["weekday"]]
    return rows


@app.get("/api/schedule", tags=["Dars jadvali"])
def schedule_get(group: str = "", u=Depends(current_user), con=Depends(get_con)):
    if u["role"] == "talaba":
        gid = SV.profile(con, u)["group_id"]
    else:
        g = con.execute("SELECT id FROM groups_ WHERE name=?", (group,)).fetchone() if group else None
        if u["role"] == "oqituvchi" and g and g["id"] not in _teacher_groups(con, u):
            raise HTTPException(403, "Sizning rolingiz uchun ruxsat yo‘q (T8)")
        gid = g["id"] if g else None
    groups = [r["name"] for r in con.execute("SELECT DISTINCT g.name FROM schedule s JOIN groups_ g ON g.id=s.group_id ORDER BY g.name")] \
        if u["role"] in ("rahbariyat", "admin") else []
    return {"items": _schedule(con, gid) if gid else [], "groups": groups}


@app.get("/api/schedule/mine", tags=["Dars jadvali"])
def schedule_mine(u=Depends(role("oqituvchi")), con=Depends(get_con)):
    """O‘qituvchining o‘z dars jadvali (HEMIS jadvalidagi F.I.Sh. bo‘yicha): kun, para, guruh, fan."""
    st = con.execute("SELECT full_name FROM staff WHERE id=?", (u["staff_id"],)).fetchone() if u["staff_id"] else None
    me = JD._pkey(st["full_name"] if st else u["full_name"])
    rows = [dict(r) for r in con.execute("""SELECT s.weekday, s.pair, s.time, s.subject, s.teacher, s.room, s.kind, s.week, g.name grp
            FROM schedule s JOIN groups_ g ON g.id=s.group_id ORDER BY s.weekday, s.pair, s.time, g.name""") if JD._pkey(r["teacher"]) == me]
    for r in rows:
        r["day"] = JD.DAY_NAMES[r["weekday"]]
        r["teacher"] = r.pop("grp")  # jadval kartasida o‘qituvchi o‘rniga guruh ko‘rsatiladi
    return {"items": rows, "today": _dt.now().isoweekday()}


@app.get("/api/schedule-sample", tags=["Dars jadvali"])
def schedule_sample(u=Depends(role("rahbariyat", "admin"))):
    return Response(JD.SAMPLE_CSV.encode("utf-8-sig"), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=dars_jadvali_namuna.csv"})


# ------------------------------------------------------------------ talaba kabineti
@app.get("/api/student/cabinet", tags=["Talaba"])
def student_cabinet(u=Depends(role("talaba")), con=Depends(get_con)):
    """Talabaning shaxsiy sahifasi: F.I.Sh., guruh, kurs, yo‘nalish, fakultet, fanlar, dars jadvali,
    so‘rovnomalar, testlar, natijalar va murojaatlar soni."""
    p = SV.profile(con, u)
    fac = con.execute("SELECT name FROM faculties WHERE id=?", (p["faculty_id"],)).fetchone() if p["faculty_id"] else None
    ro = con.execute("SELECT * FROM roster WHERE student_id=?", (u["student_id"],)).fetchone() if u["student_id"] else None
    sched = _schedule(con, p["group_id"]) if p["group_id"] else []
    subjects = {}
    for r in sched:
        s = subjects.setdefault(r["subject"], {"name": r["subject"], "teachers": set(), "hours": 0})
        if r["teacher"]:
            s["teachers"].add(r["teacher"])
        s["hours"] += 2
    tests = tests_student(u, con)["tests"]
    for t in tests:
        if t["subject"] and t["subject"] not in subjects:
            subjects[t["subject"]] = {"name": t["subject"], "teachers": set(), "hours": 0}
    today = (_dt.now(_tz.utc) + _td(hours=config.TZ_HOURS)).isoweekday()
    surveys = my_surveys(u, con)
    ap = con.execute("""SELECT COUNT(*) c, SUM(CASE WHEN status IN ('yangi','korilmoqda') THEN 1 ELSE 0 END) open,
                        SUM(CASE WHEN EXISTS(SELECT 1 FROM appeal_msgs m WHERE m.appeal_id=a.id AND m.staff=1 AND m.reaction IS NULL) THEN 1 ELSE 0 END) unread
                        FROM appeals a WHERE user_id=?""", (u["id"],)).fetchone()
    results = [{"test": t["title"], "subject": t["subject"], **a} for t in tests for a in t["attempts"]]
    return {"me": {"name": u["full_name"], "login": u["login"], "group": p["group"], "course": p["course"],
                   "direction": p["direction"], "faculty": fac["name"] if fac else None,
                   "edu_form": ro["edu_form"] if ro else None, "edu_lang": ro["edu_lang"] if ro else None},
            "subjects": [{**s, "teachers": sorted(s["teachers"])} for s in subjects.values()],
            "schedule": sched, "today": today, "today_name": JD.DAY_NAMES[today],
            "surveys_pending": surveys["pending"], "tests_open": sum(1 for t in tests if t["open_attempt"] or (t["used"] < t["max_attempts"] and not t.get("passed")
                                                                          and t.get("window", "open") == "open")),
            "tests_pay": sum(1 for t in tests if t.get("need_pay") and not t.get("passed")),
            "results": results[-10:],
            "appeals": {"total": ap["c"] or 0, "open": ap["open"] or 0, "answered": ap["unread"] or 0}}


# ------------------------------------------------------------------ test natijasiga izoh / e’tiroz
class TAppealIn(BaseModel):
    text: str = Field(min_length=3, max_length=3000)
    question_no: Optional[int] = None


@app.post("/api/tests/attempts/{aid}/appeal", tags=["Fan testlari"])
def test_appeal(aid: int, b: TAppealIn, request: Request, u=Depends(role("talaba")), con=Depends(get_con)):
    a = con.execute("SELECT * FROM test_attempts WHERE id=? AND user_id=?", (aid, u["id"])).fetchone()
    if not a or not a["finished_at"]:
        raise HTTPException(404, "Urinish topilmadi")
    if con.execute("SELECT COUNT(*) c FROM test_appeals WHERE attempt_id=?", (aid,)).fetchone()["c"] >= 5:
        raise HTTPException(400, "Bitta natija bo‘yicha 5 tadan ortiq izoh yozib bo‘lmaydi")
    qid = None
    if b.question_no:
        items = json.loads(a["items"])
        if 1 <= b.question_no <= len(items):
            qid = items[b.question_no - 1]["q"]
    cur = con.execute("INSERT INTO test_appeals(attempt_id,user_id,question_id,text,created_at) VALUES(?,?,?,?,?)",
                      (aid, u["id"], qid, b.text.strip(), db.now()))
    con.commit()
    SEC.audit(con, u, "test_natijasiga_izoh", {"urinish": aid}, ip(request))
    return {"id": cur.lastrowid}


def _tappeal_rows(con, where, args):
    out = []
    for r in con.execute(f"""SELECT ta.*, b.title, b.id bank_id, u.full_name, a.score, a.items, q.text qtext FROM test_appeals ta
                             JOIN test_attempts a ON a.id=ta.attempt_id JOIN test_banks b ON b.id=a.bank_id
                             LEFT JOIN users u ON u.id=ta.user_id LEFT JOIN test_questions q ON q.id=ta.question_id
                             WHERE {where} ORDER BY ta.id DESC""", args):
        items = [it["q"] for it in json.loads(r["items"])]
        out.append({"id": r["id"], "attempt_id": r["attempt_id"], "bank_id": r["bank_id"], "test": r["title"], "student": r["full_name"],
                    "score": r["score"], "question_no": items.index(r["question_id"]) + 1 if r["question_id"] in items else None,
                    "question": r["qtext"], "text": r["text"], "status": r["status"], "reply": r["reply"],
                    "resolved_by": r["resolved_by"], "created": _local(r["created_at"]),
                    "resolved": _local(r["resolved_at"]) if r["resolved_at"] else None})
    return out


@app.get("/api/tests/my-appeals", tags=["Fan testlari"])
def test_my_appeals(u=Depends(role("talaba")), con=Depends(get_con)):
    return _tappeal_rows(con, "ta.user_id=?", (u["id"],))


@app.get("/api/tests/appeals", tags=["Fan testlari"])
def test_appeals_list(bank: Optional[int] = None, u=Depends(role(*TEST_EDITORS)), con=Depends(get_con)):
    where, args = ["1=1"], []
    if u["role"] == "oqituvchi":
        where.append("b.created_by=?"); args.append(u["id"])
    if bank:
        where.append("b.id=?"); args.append(bank)
    return _tappeal_rows(con, " AND ".join(where), args)


class TAppealReply(BaseModel):
    reply: str = Field(min_length=1, max_length=3000)
    status: str = "korildi"


@app.post("/api/tests/appeals/{tid}", tags=["Fan testlari"])
def test_appeal_reply(tid: int, b: TAppealReply, request: Request, u=Depends(role(*TEST_EDITORS)), con=Depends(get_con)):
    r = con.execute("""SELECT ta.*, b.created_by FROM test_appeals ta JOIN test_attempts a ON a.id=ta.attempt_id
                       JOIN test_banks b ON b.id=a.bank_id WHERE ta.id=?""", (tid,)).fetchone()
    if not r or (u["role"] == "oqituvchi" and r["created_by"] != u["id"]):
        raise HTTPException(404, "Izoh topilmadi")
    if b.status not in ("korildi", "qabul_qilindi", "rad_etildi"):
        raise HTTPException(400, "Noto‘g‘ri holat")
    con.execute("UPDATE test_appeals SET reply=?, status=?, resolved_by=?, resolved_at=? WHERE id=?",
                (b.reply.strip(), b.status, u["full_name"] or u["login"], db.now(), tid))
    con.commit()
    SEC.audit(con, u, "test_izohiga_javob", {"id": tid, "holat": b.status}, ip(request))
    return {"ok": True}


# ------------------------------------------------------------------ murojaat javobiga reaksiya va baho
REACTIONS = ("👍", "❤️", "🙏", "😊", "😐", "👎")


class ReactIn(BaseModel):
    reaction: Optional[str] = None
    rating: Optional[int] = None


@app.post("/api/appeals/{aid}/react", tags=["Murojaatlar"])
def appeal_react(aid: int, b: ReactIn, msg: Optional[int] = None, u=Depends(current_user), con=Depends(get_con)):
    a = con.execute("SELECT * FROM appeals WHERE id=? AND user_id=?", (aid, u["id"])).fetchone()
    if not a:
        raise HTTPException(404, "Murojaat topilmadi")
    if b.reaction is not None:
        if b.reaction and b.reaction not in REACTIONS:
            raise HTTPException(400, "Noto‘g‘ri reaksiya")
        m = con.execute("SELECT id FROM appeal_msgs WHERE appeal_id=? AND staff=1 AND (?=0 OR id=?) ORDER BY id DESC LIMIT 1",
                        (aid, msg or 0, msg or 0)).fetchone()
        if not m:
            raise HTTPException(400, "Hali javob yo‘q")
        con.execute("UPDATE appeal_msgs SET reaction=? WHERE id=?", (b.reaction or None, m["id"]))
    if b.rating is not None:
        if not 1 <= b.rating <= 5:
            raise HTTPException(400, "Baho 1–5 bo‘lishi kerak")
        con.execute("UPDATE appeals SET rating=? WHERE id=?", (b.rating, aid))
    con.commit()
    return _appeal_row(con, con.execute("SELECT * FROM appeals WHERE id=?", (aid,)).fetchone(), False)


# ------------------------------------------------------------------ veb-interfeys
# ---------------------------------------------------------------- 3-qaydnoma: kredit-modul to‘lovi cheklari
class PaymentIn(BaseModel):
    file: str = Field(max_length=7_000_000)        # data:image/...;base64,... yoki data:application/pdf;base64,...
    fname: Optional[str] = Field(default=None, max_length=200)
    amount: Optional[float] = Field(default=None, ge=0, le=1e9)


PAY_MIME = ("image/jpeg", "image/png", "image/webp", "application/pdf")


@app.post("/api/tests/{bid}/payment", tags=["To‘lovlar"])
def payment_upload(bid: int, body: PaymentIn, request: Request, u=Depends(role("talaba")), con=Depends(get_con)):
    b = _bank(con, bid)
    if not _visible_bank(b, _student_group(con, u)) or (b["mode"] or "exam") == "practice":
        raise HTTPException(403, "Bu test siz uchun ochiq emas")
    done = con.execute("SELECT * FROM test_attempts WHERE bank_id=? AND user_id=? AND finished_at IS NOT NULL", (bid, u["id"])).fetchall()
    st = _qaydnoma_state(con, b, u["id"], done)
    if st["passed"] or not st["need_pay"]:
        raise HTTPException(400, "Bu test uchun to‘lov cheki talab qilinmaydi")
    if st["next_qaydnoma"] > b["max_attempts"]:
        raise HTTPException(400, "Urinishlar soni tugagan")
    m = re.fullmatch(r"data:([\w/+.-]+);base64,([A-Za-z0-9+/=\s]+)", body.file.strip())
    if not m or m.group(1) not in PAY_MIME:
        raise HTTPException(400, "Chek rasm (JPG, PNG) yoki PDF ko‘rinishida bo‘lishi kerak")
    try:
        raw = base64.b64decode(m.group(2), validate=False)
    except Exception:
        raise HTTPException(400, "Fayl o‘qilmadi")
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(400, "Fayl hajmi 5 MB dan oshmasligi kerak")
    sig = {"application/pdf": b"%PDF", "image/png": b"\x89PNG", "image/jpeg": b"\xff\xd8"}.get(m.group(1))
    if sig and not raw.startswith(sig):
        raise HTTPException(400, "Fayl turi mos emas")
    if st["payment"] and st["payment"]["status"] == "yuklandi":
        con.execute("DELETE FROM test_payments WHERE id=?", (st["payment"]["id"],))  # tasdiqlanmagan eski chek almashtiriladi
    con.execute("""INSERT INTO test_payments(bank_id,user_id,qaydnoma,amount,file,mime,fname,status,created_at) VALUES(?,?,?,?,?,?,?,'yuklandi',?)""",
                (bid, u["id"], st["next_qaydnoma"], body.amount if body.amount is not None else st["pay_amount"],
                 base64.b64encode(raw).decode(), m.group(1), (body.fname or "")[:200] or None, db.now()))
    con.commit()
    SEC.audit(con, u, "tolov_cheki_yuklandi", {"test": b["title"], "qaydnoma": st["next_qaydnoma"]}, ip(request))
    return {"ok": True}


def _pay_rows(con, where="1=1", args=()):
    return [dict(r) for r in con.execute(f"""SELECT p.id,p.bank_id,p.user_id,p.qaydnoma,p.amount,p.mime,p.fname,p.status,p.note,p.created_at,p.reviewed_at,
        b.title,b.subject,b.credits,u.full_name,u.login,g.name gname,f.name fname2,r.full_name reviewer
        FROM test_payments p JOIN test_banks b ON b.id=p.bank_id JOIN users u ON u.id=p.user_id
        LEFT JOIN students s ON s.id=u.student_id LEFT JOIN groups_ g ON g.id=s.group_id LEFT JOIN faculties f ON f.id=g.faculty_id
        LEFT JOIN users r ON r.id=p.reviewed_by WHERE {where} ORDER BY (p.status='yuklandi') DESC, p.id DESC""", args)]


@app.get("/api/payments", tags=["To‘lovlar"])
def payments_list(u=Depends(role("rahbariyat")), con=Depends(get_con)):
    rows = _pay_rows(con)
    st = {k: sum(1 for r in rows if r["status"] == k) for k in ("yuklandi", "tasdiqlandi", "rad_etildi")}
    return {"items": rows, "stats": st, "sum_ok": sum(r["amount"] or 0 for r in rows if r["status"] == "tasdiqlandi"),
            "credit_price": float(db.get_setting(con, "credit_price", "0") or 0), "pay_details": db.get_setting(con, "pay_details", "")}


@app.get("/api/payments/{pid}/file", tags=["To‘lovlar"])
def payments_file(pid: int, u=Depends(role("rahbariyat", "talaba")), con=Depends(get_con)):
    r = con.execute("SELECT * FROM test_payments WHERE id=?", (pid,)).fetchone()
    if not r or (u["role"] == "talaba" and r["user_id"] != u["id"]):
        raise HTTPException(404, "Topilmadi")
    return {"mime": r["mime"], "data": r["file"], "fname": r["fname"]}


class PayStatusIn(BaseModel):
    status: str = Field(pattern=r"^(tasdiqlandi|rad_etildi)$")
    note: Optional[str] = Field(default=None, max_length=300)


@app.post("/api/payments/{pid}/status", tags=["To‘lovlar"])
def payments_status(pid: int, body: PayStatusIn, request: Request, u=Depends(role("rahbariyat")), con=Depends(get_con)):
    r = con.execute("SELECT * FROM test_payments WHERE id=?", (pid,)).fetchone()
    if not r:
        raise HTTPException(404, "Topilmadi")
    if body.status == "rad_etildi" and not (body.note or "").strip():
        raise HTTPException(400, "Rad etish sababini yozing")
    con.execute("UPDATE test_payments SET status=?, note=?, reviewed_by=?, reviewed_at=? WHERE id=?",
                (body.status, (body.note or "").strip() or None, u["id"], db.now(), pid))
    if body.status == "rad_etildi":  # soxta chek bilan topshirilgan 3-qaydnoma natijasi bekor qilinadi
        con.execute("UPDATE test_attempts SET annulled=1 WHERE bank_id=? AND user_id=? AND qaydnoma=?", (r["bank_id"], r["user_id"], r["qaydnoma"]))
    con.commit()
    SEC.audit(con, u, "tolov_cheki_" + body.status, {"id": pid}, ip(request))
    return {"ok": True}


class PaySettingsIn(BaseModel):
    credit_price: float = Field(ge=0, le=1e9)
    pay_details: str = Field(default="", max_length=1000)


@app.put("/api/payments/settings", tags=["To‘lovlar"])
def payments_settings(body: PaySettingsIn, u=Depends(role("rahbariyat")), con=Depends(get_con)):
    db.set_setting(con, "credit_price", str(body.credit_price))
    db.set_setting(con, "pay_details", body.pay_details.strip())
    con.commit()
    return {"ok": True}


app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")

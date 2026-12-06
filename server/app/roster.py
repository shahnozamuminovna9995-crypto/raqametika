"""Talabalar ro‘yxatini HEMIS Excel eksportidan import qilish.

Fayldan faqat quyidagilar olinadi: Talaba ID (psevdonimga aylantiriladi, ochiq saqlanmaydi), to‘liq ismi,
kurs, fakultet, guruh, mutaxassislik, ta’lim shakli va tili, jinsi va tug‘ilgan yili (so‘rovnoma kesimlari uchun;
to‘liq tug‘ilgan sana saqlanmaydi). Qolgan ustunlar (pasport, millat, manzil, GPA, kontrakt va h.k.) o‘qilmaydi va saqlanmaydi – ma’lumotlarni minimallashtirish (T3).
"""
from __future__ import annotations

import re

from . import importer
from .db import now

FIELDS = {
    "id": ("talabaid", "id", "talabaraqami", "studentid", "hemisid"),
    "name": ("toliqismi", "fish", "fio", "talaba", "ism", "fullname", "talabafish"),
    "course": ("kurs", "course"),
    "faculty": ("fakultet", "faculty"),
    "group": ("guruh", "group"),
    "spec": ("mutaxassislik", "yonalish", "specialty", "direction"),
    "form": ("talimshakli", "shakl"),
    "lang": ("talimtili", "til"),
    "gender": ("jinsi", "jins", "gender", "пол"),
    "birth": ("tugilgansana", "tugilganyili", "tugilgankun", "birthdate", "датарождения"),
    "region": ("viloyat", "region", "hudud"),  # faqat filtr uchun o‘qiladi, saqlanmaydi
}


def _n(h) -> str:
    return re.sub(r"[^a-z0-9а-я]", "", str(h or "").lower().replace("‘", "").replace("’", "").replace("'", "").replace("ʻ", ""))


def mapping(headers: list[str]) -> dict[str, int]:
    nh = [_n(h) for h in headers]
    out = {}
    for f, keys in FIELDS.items():
        for k in keys:
            if k in nh:
                out[f] = nh.index(k)
                break
    return out


def import_rows(con, headers, rows, only: str = "", id_prefix: str = "") -> dict:
    """only – masalan «Navoiy»: faqat viloyati (yoki fakulteti/guruhi) shu so‘zni o‘z ichiga olgan talabalar olinadi."""
    m = mapping(headers)
    if "id" not in m or "name" not in m:
        raise ValueError("Faylda «Talaba ID» va «To‘liq ismi» ustunlari bo‘lishi kerak (HEMIS → Talabalar → Excel)")
    get = lambda r, f: (str(r[m[f]]).strip() if f in m and m[f] < len(r) and r[m[f]] is not None else "")
    added = updated = skipped = filtered = removed = 0
    only = only.strip().lower()
    groups = set()
    for r in rows:
        sid_raw, name = get(r, "id"), get(r, "name")
        if not sid_raw or not name:
            skipped += 1
            continue
        if id_prefix and not any(sid_raw.startswith(p.strip()) for p in id_prefix.split(",") if p.strip()) \
                and not find(con, sid_raw):  # HEMIS ro‘yxatida bor talaba (boshqa ID bilan) baribir yangilanadi
            filtered += 1
            continue
        if only and not any(only in get(r, f).lower() for f in ("region", "faculty", "group")):
            filtered += 1
            continue
        if con.execute("SELECT 1 FROM removed_people WHERE pseudonym=?", (importer.pseudonym(con, sid_raw),)).fetchone():
            removed += 1  # rahbariyat yoki super admin o‘chirgan talaba qayta olinmaydi
            continue
        course = re.match(r"\d+", get(r, "course"))
        course = int(course.group()) if course else None
        gid = None
        if get(r, "group"):
            fid = importer.get_or_create(con, "faculties", get(r, "faculty")) if get(r, "faculty") else None
            gid = _same_group(con, get(r, "group")) or importer.get_or_create(con, "groups_", get(r, "group"), {"faculty_id": fid, "direction": get(r, "spec") or None, "course": course})
            con.execute("UPDATE groups_ SET faculty_id=COALESCE(faculty_id,?), direction=COALESCE(direction,?), course=COALESCE(?,course) WHERE id=?",
                        (fid, get(r, "spec") or None, course, gid))
            groups.add(gid)
        sid = importer.ensure_student(con, sid_raw, gid)
        gender = gender_of(get(r, "gender"))
        by = re.search(r"(19|20)\d\d", get(r, "birth"))
        by = int(by.group()) if by else None
        ex = con.execute("SELECT 1 FROM roster WHERE student_id=?", (sid,)).fetchone()
        con.execute("""INSERT INTO roster(student_id,full_name,course,edu_form,edu_lang,gender,birth_year,imported_at) VALUES(?,?,?,?,?,?,?,?)
                       ON CONFLICT(student_id) DO UPDATE SET full_name=excluded.full_name, course=COALESCE(excluded.course,course),
                       edu_form=COALESCE(excluded.edu_form,edu_form), edu_lang=COALESCE(excluded.edu_lang,edu_lang),
                       gender=COALESCE(excluded.gender,gender), birth_year=COALESCE(excluded.birth_year,birth_year),
                       imported_at=excluded.imported_at""",
                    (sid, name[:200], course, get(r, "form") or None, get(r, "lang") or None, gender, by, now()))
        if ex:
            updated += 1
        else:
            added += 1
    con.commit()
    return {"added": added, "updated": updated, "skipped": skipped, "filtered": filtered, "groups": len(groups), "removed": removed,
            "used_columns": [headers[i] for k, i in sorted(m.items(), key=lambda x: x[1]) if k != "region"]}


def gender_of(v: str):
    s = _n(v)
    if not s:
        return None
    if s.startswith(("ay", "q", "f", "ж", "аё", "қ")) or s in ("female", "w"):
        return "ayol"
    if s.startswith(("er", "o", "m", "м", "эр", "ў")) or s == "male":
        return "erkak"
    return None


_CYR = str.maketrans("АВЕКМНОРСТХаеокмнорстхИДЛПУФБЗи", "ABEKMHOPCTXaeokmhopctxIDLPUFBZi")


def gkey(name: str) -> str:
    """Guruh nomini solishtirish kaliti: «ATTK 01-25», «ATTK-01-25», «АТТК-01-25» bir xil hisoblanadi."""
    return re.sub(r"[^a-z0-9]", "", str(name or "").translate(_CYR).lower())


def _same_group(con, name: str):
    k = gkey(name)
    if not k:
        return None
    for g in con.execute("SELECT id, name FROM groups_"):
        if gkey(g["name"]) == k:
            return g["id"]
    return None


# ---------------------------------------------------------------- Google Sheets (faqat o‘qish)
SHEET_RE = re.compile(r"docs\.google\.com/spreadsheets/d/([A-Za-z0-9_-]{20,})")
MAX_LINKED = 60


def sheet_ids(text: str) -> list[str]:
    out = []
    for m in SHEET_RE.finditer(text or ""):
        if m.group(1) not in out:
            out.append(m.group(1))
    return out


def _download_xlsx(sid: str, timeout=60) -> bytes:
    """Jadvalni faqat o‘qish uchun xlsx sifatida yuklab olish (jadval o‘zgartirilmaydi).
    Jadval «Havolaga ega har kim ko‘ra oladi» qilib ulashilgan bo‘lishi kerak."""
    import urllib.request
    url = f"https://docs.google.com/spreadsheets/d/{sid}/export?format=xlsx"
    req = urllib.request.Request(url, headers={"User-Agent": "RaqamEtika/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(40 * 1024 * 1024)
        ctype = r.headers.get("Content-Type", "")
    if not data.startswith(b"PK") or "html" in ctype:
        raise PermissionError("Google jadval ochilmadi: uni «Havolaga ega har kim – ko‘ruvchi» qilib ulashing")
    return data


GVIZ_TABS = ("", "Qo'shilganlar", "Qo'shilmaganlar", "Talabalar", "Guruhlar")


def _gviz_sheets(sid: str, timeout=60):
    """Zaxira yo‘l: xlsx eksporti yopiq tarmoqda (masalan, PythonAnywhere bepul tarifida) ochilmasa,
    varaqlar docs.google.com/gviz orqali CSV ko‘rinishida o‘qiladi (faqat o‘qish)."""
    import csv, io, urllib.parse, urllib.request
    out, seen = [], set()
    for tab in GVIZ_TABS:
        url = f"https://docs.google.com/spreadsheets/d/{sid}/gviz/tq?tqx=out:csv" + (f"&sheet={urllib.parse.quote(tab)}" if tab else "")
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "RaqamEtika/1.0"}), timeout=timeout) as r:
                if "html" in r.headers.get("Content-Type", ""):
                    raise PermissionError("Google jadval ochilmadi: uni «Havolaga ega har kim – ko‘ruvchi» qilib ulashing")
                text = r.read(40 * 1024 * 1024).decode("utf-8-sig", "replace")
        except PermissionError:
            raise
        except Exception:
            if not tab:
                raise
            continue
        rows = [x for x in csv.reader(io.StringIO(text)) if any(c.strip() for c in x)]
        key = text[:2000]
        if rows and key not in seen:  # noma’lum varaq nomida gviz birinchi varaqni qaytaradi – takrorini tashlaymiz
            seen.add(key)
            out.append((tab or "1", rows))
    return out


def _sheets(data: bytes):
    import io
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    for ws in wb.worksheets:
        rows = [["" if c is None else str(c) for c in r] for r in ws.iter_rows(values_only=True)]
        rows = [r for r in rows if any(x.strip() for x in r)]
        if rows:
            yield ws.title, rows


def import_gsheet(con, url: str, id_prefix: str = "", only: str = "", fetch=None) -> dict:
    """Asosiy jadval: talabalar varaqlari bo‘lsa – ular olinadi; «Ro‘yxat havolasi» ustunidagi boshqa jadvallar ham o‘qiladi.
    Telefon, Telegram ID va boshqa ustunlar o‘qilmaydi (faqat Talaba ID, F.I.Sh., guruh)."""
    fetch = fetch or _download_xlsx
    ids = sheet_ids(url)
    if not ids:
        raise ValueError("Google Sheets havolasi noto‘g‘ri (docs.google.com/spreadsheets/d/… bo‘lishi kerak)")
    queue, seen, total = [ids[0]], set(), {"added": 0, "updated": 0, "skipped": 0, "filtered": 0, "groups": 0, "removed": 0,
                                           "sheets": 0, "files": 0, "errors": []}
    while queue and total["files"] <= MAX_LINKED:
        sid = queue.pop(0)
        if sid in seen:
            continue
        seen.add(sid)
        try:
            try:
                sheets = list(_sheets(fetch(sid)))
            except PermissionError:
                raise
            except Exception:
                if fetch is not _download_xlsx:
                    raise
                sheets = _gviz_sheets(sid)
        except Exception as e:
            if sid == ids[0]:
                raise
            total["errors"].append(f"{sid[:10]}…: {e}")
            continue
        total["files"] += 1
        for title, rows in sheets:
            hdr = [str(h).strip() for h in rows[0]]
            if "id" in mapping(hdr) and "name" in mapping(hdr):
                res = import_rows(con, hdr, rows[1:], only, id_prefix)
                total["sheets"] += 1
                for k in ("added", "updated", "skipped", "filtered", "groups", "removed"):
                    total[k] += res[k]
            elif sid == ids[0]:
                for r in rows[1:]:
                    for c in r:
                        for x in sheet_ids(c):
                            if x not in seen and x not in queue:
                                queue.append(x)
    total["students"] = con.execute("SELECT COUNT(*) c FROM roster").fetchone()["c"]
    return total


def find(con, student_no: str):
    """Talaba ID bo‘yicha ro‘yxatdan topish (ID psevdonimga aylantirilib solishtiriladi)."""
    ps = importer.pseudonym(con, student_no.strip())
    return con.execute("""SELECT r.*, s.id sid, s.group_id, g.name gname FROM roster r JOIN students s ON s.id=r.student_id
                          LEFT JOIN groups_ g ON g.id=s.group_id WHERE s.pseudonym=?""", (ps,)).fetchone()

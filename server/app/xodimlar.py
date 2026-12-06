"""Xodimlar ro‘yxatini HEMIS «Xodimlar» Excel eksportidan import qilish.

Olinadi: Xodim ID (psevdonimga aylantiriladi), F.I.Sh., fakultet, kafedra/bo‘lim, lavozim, ilmiy daraja va unvon,
mehnat shakli, stavka, mutaxassislik. O‘qilmaydi va saqlanmaydi: pasport, JSHSHIR, tug‘ilgan sana, yosh, jins,
telefon, e-pochta, viloyat, tuman, uy manzili, kontrakt va buyruq raqamlari (T3 – ma’lumotlarni minimallashtirish).
"""
from __future__ import annotations

import re

from . import importer
from .db import now

FIELDS = {
    "id": ("xodimid", "xodim", "id", "employeeid"),
    "first": ("ismi", "ism"),
    "last": ("familiya", "familiyasi"),
    "middle": ("otasiningismi", "otasining"),
    "name": ("fish", "toliqismi", "fio"),
    "faculty": ("fakultet", "faculty"),
    "kafedra": ("kafedrabolim", "kafedra", "bolim", "department"),
    "position": ("lavozim", "lavozimi", "position"),
    "degree": ("ilmiydaraja",),
    "title": ("ilmiyunvon",),
    "work_form": ("mehnatshakli",),
    "rate": ("stavka",),
    "specialty": ("mutaxassislik", "yonalish"),
}
TEACHER_POS = ("o‘qituvchi", "o'qituvchi", "oqituvchi", "assistent", "dotsent", "professor", "kafedra mudiri", "stajer")
LEADER_POS = ("rektor", "direktor", "prorektor", "dekan", "o‘rinbosar", "o'rinbosar", "boshlig", "mudir")


def _n(h) -> str:
    return re.sub(r"[^a-z0-9а-я]", "", str(h or "").lower().replace("‘", "").replace("’", "").replace("'", "").replace("ʻ", ""))


def _cap(s: str) -> str:
    s = re.sub(r"\s+", " ", str(s or "").strip())
    return " ".join(w[:1].upper() + w[1:].lower() for w in s.split(" ")) if s.isupper() else s


def is_teacher(position: str) -> bool:
    p = (position or "").lower()
    return any(k in p for k in TEACHER_POS)


def import_rows(con, headers, rows) -> dict:
    nh = [_n(h) for h in headers]
    m = {}
    for f, keys in FIELDS.items():
        for k in keys:
            if k in nh:
                m[f] = nh.index(k)
                break
    if "id" not in m or not ("name" in m or ("first" in m and "last" in m)):
        raise ValueError("Faylda «Xodim ID», «Familiya», «Ismi» ustunlari bo‘lishi kerak (HEMIS → Xodimlar → Excel)")
    get = lambda r, f: (re.sub(r"\s+", " ", str(r[m[f]]).strip()) if f in m and m[f] < len(r) and r[m[f]] not in (None, "None") else "")
    people, skipped = {}, 0
    for r in rows:
        xid = get(r, "id")
        name = get(r, "name") or " ".join(x for x in (get(r, "last"), get(r, "first"), get(r, "middle")) if x)
        if not xid or not name:
            skipped += 1
            continue
        pos = get(r, "position")
        p = people.setdefault(xid, {"name": _cap(name), "rows": []})
        p["rows"].append({k: get(r, k) for k in ("faculty", "kafedra", "position", "degree", "title", "work_form", "rate", "specialty")})
    added = updated = 0
    for xid, p in people.items():
        rs = sorted(p["rows"], key=lambda x: (not x["work_form"].lower().startswith("asosiy"), not is_teacher(x["position"])))
        main = rs[0]
        positions = sorted({x["position"] for x in rs if x["position"]})
        fid = importer.get_or_create(con, "faculties", main["faculty"]) if main["faculty"] else None
        ps = importer.pseudonym(con, "X:" + xid)
        ex = con.execute("SELECT id, positions FROM staff WHERE pseudonym=?", (ps,)).fetchone()
        if ex and ex["positions"]:  # bir xodim ikki faylda (masalan, ma’muriy va o‘qituvchi lavozimi) – lavozimlar birlashtiriladi
            positions = sorted(set(positions) | set(ex["positions"].split("; ")))
        vals = (p["name"][:200], fid, main["kafedra"].strip() or None, main["position"] or None, "; ".join(positions) or None,
                main["degree"] or None, main["title"] or None, main["work_form"] or None, main["rate"] or None,
                main["specialty"] or None, int(any(is_teacher(x) for x in positions)), now())
        if ex:
            con.execute("""UPDATE staff SET full_name=?, faculty_id=?, kafedra=?, position=?, positions=?, degree=?, title=?, work_form=?,
                           rate=?, specialty=?, teacher=?, imported_at=? WHERE id=?""", (*vals, ex["id"]))
            sid = ex["id"]
            updated += 1
        else:
            sid = con.execute("""INSERT INTO staff(full_name,faculty_id,kafedra,position,positions,degree,title,work_form,rate,specialty,teacher,imported_at,pseudonym)
                                 VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""", (*vals, ps)).lastrowid
            added += 1
        # bog‘langan hisob bo‘lsa – kafedra, fakultet va lavozim yangilanadi
        con.execute("UPDATE users SET kafedra=?, position=?, faculty_id=COALESCE(?, faculty_id) WHERE staff_id=?",
                    (vals[2], vals[3], fid, sid))
    con.commit()
    return {"added": added, "updated": updated, "skipped": skipped, "people": len(people),
            "teachers": sum(1 for p in people.values() if any(is_teacher(x["position"]) for x in p["rows"]))}


def find(con, xodim_id: str):
    return con.execute("""SELECT s.*, f.name faculty FROM staff s LEFT JOIN faculties f ON f.id=s.faculty_id WHERE s.pseudonym=?""",
                       (importer.pseudonym(con, "X:" + xodim_id.strip()),)).fetchone()


def suggest_role(position: str) -> str:
    p = (position or "").lower()
    if any(k in p for k in LEADER_POS) and "kafedra mudiri" not in p:
        return "rahbariyat"
    return "oqituvchi"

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
    "roles": ("rollar", "rol", "roli", "roles", "role", "hemisrollari", "tizimroli", "foydalanuvchiroli", "роли", "роль"),
}
# HEMIS’da ishdan ketgan xodimda faqat «Foydalanuvchi» roli qoladi yoki hech qanday rol bo‘lmaydi
EMPTY_ROLES = {"", "foydalanuvchi", "user", "пользователь", "—", "-", "yoq", "нет"}
TEACHER_POS = ("o‘qituvchi", "o'qituvchi", "oqituvchi", "assistent", "dotsent", "professor", "kafedra mudiri", "stajer")
LEADER_POS = ("rektor", "direktor", "prorektor", "dekan", "o‘rinbosar", "o'rinbosar", "boshlig", "mudir")


def _n(h) -> str:
    return re.sub(r"[^a-z0-9а-я]", "", str(h or "").lower().replace("‘", "").replace("’", "").replace("'", "").replace("ʻ", ""))


def _cap(s: str) -> str:
    s = re.sub(r"\s+", " ", str(s or "").strip())
    if not s.isupper():
        return s
    out = " ".join(w[:1].upper() + w[1:].lower() for w in s.split(" "))
    return re.sub(r"\b(O‘g‘li|O'g'li|Qizi|Ogli|O’g’li)\b", lambda m: m.group(0).lower(), out)


def role_set(roles) -> set:
    return {r for r in (_n(x) for x in re.split(r"[,;/|\n]+", str(roles or ""))) if r}


def is_unneeded(roles) -> bool:
    """HEMIS rollari ma’lum va ularda «Foydalanuvchi»dan boshqa rol yo‘q – xodim ishdan ketgan deb hisoblanadi."""
    return roles is not None and not (role_set(roles) - {_n(x) for x in EMPTY_ROLES})


def removed(con, pseudonym: str):
    return con.execute("SELECT * FROM removed_people WHERE pseudonym=?", (pseudonym,)).fetchone()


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
    people, skipped, dropped = {}, 0, 0
    for r in rows:
        xid = get(r, "id")
        if xid and removed(con, importer.pseudonym(con, "X:" + xid)):  # super admin o‘chirgan xodim qayta olinmaydi
            dropped += 1
            continue
        name = get(r, "name") or " ".join(x for x in (get(r, "last"), get(r, "first"), get(r, "middle")) if x)
        if not xid or not name:
            skipped += 1
            continue
        pos = get(r, "position")
        p = people.setdefault(xid, {"name": _cap(name), "rows": [], "roles": set() if "roles" in m else None})
        if p["roles"] is not None:
            p["roles"] |= {x.strip() for x in re.split(r"[,;/|\n]+", get(r, "roles")) if x.strip()}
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
        if p["roles"] is not None:
            con.execute("UPDATE staff SET hemis_roles=? WHERE id=?", (", ".join(sorted(p["roles"])), sid))
    con.commit()
    return {"added": added, "updated": updated, "skipped": skipped, "people": len(people), "removed": dropped,
            "roles": "roles" in m, "unneeded": len(candidates(con)) if "roles" in m else None,
            "teachers": sum(1 for p in people.values() if any(is_teacher(x["position"]) for x in p["rows"]))}


def find(con, xodim_id: str):
    return con.execute("""SELECT s.*, f.name faculty FROM staff s LEFT JOIN faculties f ON f.id=s.faculty_id WHERE s.pseudonym=?""",
                       (importer.pseudonym(con, "X:" + xodim_id.strip()),)).fetchone()


def suggest_role(position: str) -> str:
    p = (position or "").lower()
    if any(k in p for k in LEADER_POS) and "kafedra mudiri" not in p:
        return "rahbariyat"
    return "oqituvchi"


def roles_import(con, headers, rows, absent_empty: bool = False) -> dict:
    """HEMIS foydalanuvchilar/rollar fayli: Xodim ID (yoki F.I.Sh.) va «Rollar» ustuni. Faqat rollar yangilanadi."""
    nh = [_n(h) for h in headers]
    col = lambda keys: next((nh.index(k) for k in keys if k in nh), None)
    ri, ii = col(FIELDS["roles"]), col(FIELDS["id"])
    ni = col(FIELDS["name"]) if col(FIELDS["name"]) is not None else col(("foydalanuvchi", "xodim", "fio", "ism"))
    fi, li, mi = col(FIELDS["first"]), col(FIELDS["last"]), col(FIELDS["middle"])
    if ri is None or (ii is None and ni is None and (fi is None or li is None)):
        raise ValueError("Faylda «Rollar» (yoki «Rol») ustuni va «Xodim ID» yoki «F.I.Sh.» ustuni bo‘lishi kerak")
    cell = lambda r, i: re.sub(r"\s+", " ", str(r[i]).strip()) if i is not None and i < len(r) and r[i] not in (None, "None") else ""
    key = lambda name: " ".join(sorted(_n(w) for w in str(name).split() if _n(w)))
    by_name = {}
    for s in con.execute("SELECT id, full_name FROM staff"):
        by_name.setdefault(key(s["full_name"]), []).append(s["id"])
    roles, matched, unknown = {}, set(), 0
    for r in rows:
        sid = None
        if cell(r, ii):
            st = find(con, cell(r, ii))
            sid = st["id"] if st else None
        if sid is None:
            nm = cell(r, ni) or " ".join(x for x in (cell(r, li), cell(r, fi), cell(r, mi)) if x)
            ids = by_name.get(key(nm), []) if nm else []
            sid = ids[0] if len(ids) == 1 else None
        if sid is None:
            unknown += 1
            continue
        matched.add(sid)
        roles.setdefault(sid, set()).update(x.strip() for x in re.split(r"[,;/|\n]+", cell(r, ri)) if x.strip())
    for sid, rs in roles.items():
        con.execute("UPDATE staff SET hemis_roles=? WHERE id=?", (", ".join(sorted(rs)), sid))
    if absent_empty and matched:  # faylda umuman yo‘q xodim – HEMIS’da roli yo‘q deb belgilanadi
        con.execute(f"UPDATE staff SET hemis_roles='' WHERE id NOT IN ({','.join(map(str, matched))})")
    con.commit()
    return {"matched": len(matched), "unknown": unknown, "unneeded": len(candidates(con)),
            "not_in_file": con.execute(f"SELECT COUNT(*) c FROM staff WHERE id NOT IN ({','.join(map(str, matched)) or '0'})").fetchone()["c"]}


def candidates(con) -> list:
    """Keraksiz (ishdan ketgan) xodimlar: HEMIS rollari faqat «Foydalanuvchi» yoki bo‘sh; hali bloklanmagan."""
    out = []
    for s in con.execute("""SELECT s.*, f.name faculty, (SELECT COUNT(*) FROM users u WHERE u.staff_id=s.id) accounts
                            FROM staff s LEFT JOIN faculties f ON f.id=s.faculty_id WHERE s.blocked=0 AND s.hemis_roles IS NOT NULL
                            ORDER BY s.kafedra, s.full_name"""):
        if is_unneeded(s["hemis_roles"]):
            out.append({"id": s["id"], "full_name": s["full_name"], "faculty": s["faculty"], "kafedra": s["kafedra"], "position": s["position"],
                        "roles": s["hemis_roles"] or "", "accounts": s["accounts"],
                        "reason": "Faqat «Foydalanuvchi» roli" if s["hemis_roles"] else "HEMIS’da rol yo‘q"})
    return out

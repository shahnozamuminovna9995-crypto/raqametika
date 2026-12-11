"""Dars jadvalini Excel/CSV’dan import qilish.

Ustunlar: Guruh | Kun | Para | Vaqt | Fan | O‘qituvchi | Xona | Turi | Hafta (oxirgi to‘rttasi ixtiyoriy).
Kun: Dushanba…Shanba yoki 1–6. HEMIS «Dars jadvali» eksportidagi shu nomli ustunlar ham tushuniladi.
"""
from __future__ import annotations

import re

from . import importer, roster

DAYS = {"dushanba": 1, "seshanba": 2, "chorshanba": 3, "payshanba": 4, "juma": 5, "shanba": 6, "yakshanba": 7,
        "понедельник": 1, "вторник": 2, "среда": 3, "четверг": 4, "пятница": 5, "суббота": 6,
        "monday": 1, "tuesday": 2, "wednesday": 3, "thursday": 4, "friday": 5, "saturday": 6,
        "du": 1, "se": 2, "chor": 3, "pay": 4, "ju": 5, "sh": 6}
DAY_NAMES = ["", "Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba"]
COLS = {
    "group": ("guruh", "group", "группа"),
    "day": ("kun", "hafta kuni", "haftakuni", "day", "день"),
    "pair": ("para", "juftlik", "pair", "пара"),
    "time": ("vaqt", "time", "время", "soat"),
    "subject": ("fan", "fan nomi", "fannomi", "subject", "предмет", "dars"),
    "teacher": ("oqituvchi", "o‘qituvchi", "teacher", "преподаватель"),
    "room": ("xona", "auditoriya", "room", "аудитория"),
    "kind": ("turi", "mashgulot turi", "mashgulotturi", "type", "тип"),
    "week": ("hafta", "week", "неделя"),
}


def _n(s) -> str:
    return re.sub(r"[^a-zа-я0-9 ]", "", str(s or "").lower().replace("‘", "").replace("'", "").replace("ʻ", "")).strip()


def day_of(v) -> int | None:
    s = _n(v)
    if s.isdigit() and 1 <= int(s) <= 7:
        return int(s)
    for k, d in DAYS.items():
        if s == k or (len(k) > 3 and s.startswith(k[:4])):
            return d
    return None


PAIR_TIMES = {1: "08:30–09:50", 2: "10:00–11:20", 3: "11:30–12:50", 4: "13:30–14:50", 5: "15:00–16:20", 6: "16:30–17:50"}


def import_rows(con, headers, rows, replace=True) -> dict:
    nh = [_n(h) for h in headers]
    idx = {}
    for f, keys in COLS.items():
        for k in keys:
            k2 = _n(k)
            if k2 in nh:
                idx[f] = nh.index(k2)
                break
    if not all(k in idx for k in ("group", "day", "subject")):
        raise ValueError("Jadvalda «Guruh», «Kun» va «Fan» ustunlari bo‘lishi kerak (Guruh | Kun | Para | Vaqt | Fan | O‘qituvchi | Xona | Turi)")
    g = lambda r, f: (str(r[idx[f]]).strip() if f in idx and idx[f] < len(r) and r[idx[f]] is not None else "")
    items, errs, groups = [], [], {}
    for n, r in enumerate(rows, 2):
        gname, subj = g(r, "group"), g(r, "subject")
        if not gname and not subj:
            continue
        d = day_of(g(r, "day"))
        if not gname or not subj or not d:
            errs.append(f"{n}-qator: guruh, kun yoki fan noto‘g‘ri")
            continue
        if gname not in groups:
            groups[gname] = roster._same_group(con, gname) or importer.get_or_create(con, "groups_", gname)
        p = re.match(r"\d+", g(r, "pair"))
        pair = int(p.group()) if p else None
        items.append((groups[gname], d, pair, g(r, "time") or PAIR_TIMES.get(pair or 0), subj[:200], g(r, "teacher")[:120] or None,
                      g(r, "room")[:40] or None, g(r, "kind")[:40] or None, g(r, "week")[:40] or None))
    if replace and groups:
        con.executemany("DELETE FROM schedule WHERE group_id=?", [(x,) for x in set(groups.values())])
    con.executemany("INSERT INTO schedule(group_id,weekday,pair,time,subject,teacher,room,kind,week) VALUES(?,?,?,?,?,?,?,?,?)", items)
    con.commit()
    linked = sync_teacher_groups(con)
    return {"added": len(items), "groups": len(groups), "errors": errs[:30], "teacher_links": linked}


SAMPLE_CSV = ("Guruh;Kun;Para;Vaqt;Fan;O‘qituvchi;Xona;Turi\n"
              "AT-24;Dushanba;1;08:30–09:50;Informatika;Karimov A.;204;ma’ruza\n"
              "AT-24;Dushanba;2;10:00–11:20;Oliy matematika;Rahimova D.;310;amaliy\n"
              "AT-24;Seshanba;1;08:30–09:50;Raqamli etika;Asadova Sh.;Lab-2;laboratoriya\n")


def _pkey(name) -> str:
    """F.I.Sh. solishtirish kaliti (katta-kichik harf, tutuq belgilari va so‘zlar tartibidan qat’i nazar)."""
    words = re.sub(r"[‘’'ʻʼ`]", "", str(name or "")).lower().split()
    return " ".join(sorted(w for w in words if w not in ("ogli", "qizi", "o‘g‘li")))


def sync_teacher_groups(con, user_id=None) -> int:
    """HEMIS dars jadvali bo‘yicha o‘qituvchi hisobiga dars beradigan guruhlari avtomatik biriktiriladi
    (jadvaldagi o‘qituvchi F.I.Sh. = xodimlar ro‘yxatidagi F.I.Sh.). Qo‘lda biriktirilganlar saqlanib qoladi."""
    by_teacher = {}
    for r in con.execute("SELECT DISTINCT teacher, group_id FROM schedule WHERE teacher IS NOT NULL AND teacher<>''"):
        by_teacher.setdefault(_pkey(r["teacher"]), set()).add(r["group_id"])
    if not by_teacher:
        return 0
    q = """SELECT u.id, COALESCE(s.full_name, u.full_name) name FROM users u LEFT JOIN staff s ON s.id=u.staff_id
           WHERE u.role='oqituvchi' AND u.active=1""" + (" AND u.id=?" if user_id else "")
    added = 0
    for u in con.execute(q, (user_id,) if user_id else ()).fetchall():
        for gid in by_teacher.get(_pkey(u["name"]), ()):
            added += con.execute("INSERT OR IGNORE INTO teacher_groups(user_id,group_id) VALUES(?,?)", (u["id"], gid)).rowcount
    con.commit()
    return added

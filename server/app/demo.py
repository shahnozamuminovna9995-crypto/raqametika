"""SINTETIK (demo) ma’lumotlar generatori.

DIQQAT: bu yerda yaratiladigan barcha raqamlar tasodifiy sintetik ma’lumot bo‘lib, tadqiqot
natijasi EMAS. Ular faqat platforma funksiyalarini namoyish qilish uchun ishlatiladi.
"""
from __future__ import annotations

import json
import random

from . import rei as R
from . import stats as S
from .db import now, set_setting
from .importer import ensure_student, get_or_create
from .security import hash_password

DEMO_USERS = [
    ("admin", "Admin2026", "admin", "Tizim administratori"),
    ("rahbar", "Rahbar2026", "rahbariyat", "O‘quv ishlari bo‘yicha prorektor (demo)"),
    ("oqituvchi", "Oqituvchi2026", "oqituvchi", "Kurator o‘qituvchi (demo)"),
    ("talaba", "Talaba2026", "talaba", "Demo talaba"),
]

FACULTIES = {
    "Axborot texnologiyalari": [("AT-24", 25, "tajriba", "Kompyuter injiniringi"), ("AT-25", 24, "nazorat", "Kompyuter injiniringi"),
                                ("DI-26", 22, None, "Dasturiy injiniring")],
    "Pedagogika": [("PD-24", 26, "tajriba", "Boshlang‘ich ta’lim"), ("PD-25", 23, "nazorat", "Boshlang‘ich ta’lim"),
                   ("BT-26", 8, None, "Maktabgacha ta’lim")],
    "Iqtisodiyot": [("IQ-24", 24, "tajriba", "Iqtisodiyot"), ("IQ-25", 21, "nazorat", "Iqtisodiyot"),
                    ("MN-26", 20, None, "Menejment")],
}
# Tamoyillar bo‘yicha sintetik bazaviy daraja (SI tamoyili ataylab pastroq – signal namoyishi uchun)
BASE = [0.66, 0.62, 0.47, 0.70, 0.58]


def _clip(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def synth_diag(rnd, lat):
    """Sintetik diagnostika javoblari (demo): lat – 5 tamoyil bo‘yicha yashirin daraja 0..1.
    Bilim ko‘nikmadan biroz yuqori (H1 dagi xalqaro qonuniyat), barcha qiymatlar tasodifiy – tadqiqot natijasi emas."""
    from . import etika_model as EM
    pl = EM.plan(rnd.getrandbits(32))
    ans = {}
    for k in range(1, 6):
        p, L = pl[str(k)], lat[k - 1]
        def pick(src, i, perm, pr):
            right = perm.index(src[k][i]["a"])
            if rnd.random() < pr:
                return right
            return rnd.choice([j for j in range(len(perm)) if j != right])
        B = [pick(EM.SITUATIONS, i, perm, _clip(L + 0.10)) for i, perm in p["B"]]
        T = [pick(EM.TASKS, i, perm, _clip(L - 0.04)) for i, perm in p["T"]]
        def lik(rev, shift):
            v = int(_clip(round(1 + 4 * _clip(L + shift + rnd.gauss(0, 0.14))), 1, 5))
            return 6 - v if rev else v
        C = [lik(x.get("r"), -0.08) for x in EM.BEHAVIOR[k]]
        D = [lik(x.get("r"), 0.04) for x in EM.ATTITUDE[k]]
        ans[str(k)] = {"B": B, "T": T, "C": C, "D": D}
    return pl, ans, EM.score(pl, ans)


def load(con, seed: int = 2026):
    rnd = random.Random(seed)
    for login, pw, role, name in DEMO_USERS:
        con.execute("INSERT OR IGNORE INTO users(login,password_hash,role,full_name,created_at) VALUES(?,?,?,?,?)",
                    (login, hash_password(pw), role, name, now()))
    p1 = con.execute("INSERT OR IGNORE INTO periods(name,kind,start_date,created_at) VALUES(?,?,?,?)",
                     ("2026-27 o‘quv yili, 1-semestr boshi", "boshlangich", "2026-09-15", now()))
    p2 = con.execute("INSERT OR IGNORE INTO periods(name,kind,start_date,created_at) VALUES(?,?,?,?)",
                     ("2026-27 o‘quv yili, 1-semestr oxiri", "yakuniy", "2026-12-20", now()))
    pids = [r["id"] for r in con.execute("SELECT id FROM periods ORDER BY id LIMIT 2")]
    counter = 0
    for fname, groups in FACULTIES.items():
        fid = get_or_create(con, "faculties", fname)
        for gname, n, cohort, direction in groups:
            course = 27 - int(gname.split("-")[1])  # 2026-27 o‘quv yili: -24 → 3-kurs
            gid = get_or_create(con, "groups_", gname, {"faculty_id": fid, "course": course, "cohort": cohort,
                                                       "direction": direction})
            gshift = rnd.uniform(-0.06, 0.06)
            for _ in range(n):
                counter += 1
                ext = f"U2024{counter:03d}"
                sid = ensure_student(con, ext, gid)
                consent = rnd.random() < 0.88 or ext == "U2024001"
                con.execute("INSERT INTO consents(student_id,given,version,source,created_at) VALUES(?,?,?,?,?)",
                            (sid, int(consent), "1.0", "import", now()))
                ability = rnd.gauss(0, 0.09)
                gain = {"tajriba": 0.10, "nazorat": 0.025}.get(cohort, 0.04)
                for t, pid in enumerate(pids):
                    for k in range(5):
                        lat = _clip(BASE[k] + gshift + ability + (gain + rnd.gauss(0, 0.04)) * t + rnd.gauss(0, 0.05))
                        test = round(_clip(lat + rnd.gauss(0, 0.08)) * 100 / 25) * 25  # 4 savol -> 0,25,50,75,100
                        items = [int(_clip(round(1 + 4 * _clip(lat + rnd.gauss(0, 0.12))), 1, 5)) for _ in range(3)]
                        sorov = round(sum(items) / 3, 3)
                        vals = {f"p{k+1}_test": test, f"p{k+1}_sorov": sorov}
                        if k < 3:
                            vals[f"p{k+1}_lms"] = round(_clip(lat + rnd.gauss(0, 0.12)), 2)
                        elif k == 3:
                            vals["p4_qoidabuzarlik"] = max(0, min(10, int(rnd.expovariate(1 / max(0.2, (1 - lat) * 2.2)))))
                        for code, v in vals.items():
                            con.execute("""INSERT OR REPLACE INTO measurements(student_id,period_id,indicator,value,origin,created_at)
                                           VALUES(?,?,?,?,?,?)""", (sid, pid, code, v, "demo", now()))
                        for i, v in enumerate(items, 1):
                            con.execute("INSERT OR REPLACE INTO survey_items VALUES(?,?,?,?,?)", (sid, pid, k + 1, i, v))
                    if consent:
                        lat5 = [_clip(BASE[k] + gshift + ability + (gain + rnd.gauss(0, 0.04)) * t + rnd.gauss(0, 0.05)) for k in range(5)]
                        pl, ans, res = synth_diag(rnd, lat5)
                        con.execute("""INSERT INTO diag_attempts(student_id,period_id,plan,answers,result,k,started_at,finished_at)
                            VALUES(?,?,?,?,?,?,?,?)""", (sid, pid, json.dumps(pl), json.dumps(ans), json.dumps(res, ensure_ascii=False), res["K"], now(), now()))
                        for k in range(1, 6):
                            pk = res["per"][str(k)]
                            for code, v in ((f"p{k}_test", round(pk["B"] * 100, 2)), (f"p{k}_sorov", round(1 + 4 * (pk["C"] + pk["M"]) / 2, 3))):
                                con.execute("UPDATE measurements SET value=? WHERE student_id=? AND period_id=? AND indicator=?", (v, sid, pid, code))
                            for i, v in enumerate(pk["d_items"], 1):
                                con.execute("INSERT OR REPLACE INTO survey_items VALUES(?,?,?,?,?)", (sid, pid, k, i, int(v)))
                if ext == "U2024001":
                    con.execute("UPDATE users SET student_id=? WHERE login='talaba'", (sid,))
    # O‘qituvchi – Axborot texnologiyalari fakulteti guruhlari kuratori
    t = con.execute("SELECT id FROM users WHERE login='oqituvchi'").fetchone()["id"]
    for g in ("AT-24", "AT-25", "DI-26"):
        gid = con.execute("SELECT id FROM groups_ WHERE name=?", (g,)).fetchone()["id"]
        con.execute("INSERT OR IGNORE INTO teacher_groups VALUES(?,?)", (t, gid))
    # Sintetik SUS javoblari
    for _ in range(18):
        ans = [rnd.choice([4, 5, 4, 3]) if i % 2 == 0 else rnd.choice([1, 2, 2, 1]) for i in range(10)]
        con.execute("INSERT INTO sus_responses(user_id,role,answers,score,created_at) VALUES(?,?,?,?,?)",
                    (None, rnd.choice(["talaba", "talaba", "oqituvchi"]), json.dumps(ans), S.sus_score(ans), now()))
    set_setting(con, "demo", "1")
    con.commit()
    from .analytics import refresh_signals
    for pid in pids:
        refresh_signals(con, pid)
    # Inson nazorati (T6) namunasi: boshlang‘ich davr signallari ko‘rib chiqilib, yozma qaror bilan yopilgan
    teacher = con.execute("SELECT id FROM users WHERE login='oqituvchi'").fetchone()
    first = con.execute("SELECT id FROM signals WHERE period_id=? ORDER BY value", (pids[0],)).fetchall()
    for i, r in enumerate(first):
        if i % 3 == 2:
            continue
        st, dec = ("yopildi", "(demo) Guruhda «SI vositalaridan mas’uliyatli foydalanish» mavzusida 2 soatlik "
                   "amaliy mashg‘ulot o‘tkazildi, kurator bilan suhbat rejalashtirildi.") if i % 3 == 0 else \
                  ("korib_chiqilmoqda", "(demo) Sabablar o‘rganilmoqda: LMS ma’lumotlari to‘liqligi tekshirilmoqda.")
        con.execute("UPDATE signals SET status=?, decision=?, reviewed_by=?, reviewed_at=? WHERE id=?",
                    (st, dec, teacher["id"] if teacher else None, now(), r["id"]))
    con.commit()


def clear_all(con):
    """Barcha ma’lumotlarni (foydalanuvchilardan tashqari admin) o‘chirish – real ishga o‘tish uchun."""
    for t in ("diag_attempts", "signals", "survey_items", "measurements", "consents", "teacher_groups", "sessions",
              "sus_responses", "imports"):
        con.execute(f"DELETE FROM {t}")
    con.execute("DELETE FROM users WHERE role!='admin'")
    con.execute("DELETE FROM students")
    con.execute("DELETE FROM groups_")
    con.execute("DELETE FROM faculties")
    con.execute("DELETE FROM periods")
    set_setting(con, "demo", "0")
    con.commit()

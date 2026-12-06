"""Etik filtr va tahlil modullari (3.3-rasm: ma’lumot qabul qilish → etik filtr → tahlil → hisobot).

Etik filtr: (T2) rozilik bermaganlar chiqariladi; (T4) n < min_group_n bo‘lgan agregatlar yashiriladi.
Tahlil: (3.1)–(3.3) bo‘yicha I_k va REI; signallar (T6); xolislik auditi (T7); tajriba-sinov.
"""
from __future__ import annotations

from collections import defaultdict

from . import rei as R
from . import stats as S
from .db import get_setting, now, weights


# ---------------------------------------------------------------- Etik filtr
def consent_map(con) -> dict[int, bool]:
    rows = con.execute("""SELECT c.student_id, c.given FROM consents c
        JOIN (SELECT student_id, MAX(id) mid FROM consents GROUP BY student_id) m
        ON m.mid=c.id""").fetchall()
    return {r["student_id"]: bool(r["given"]) for r in rows}


def min_n(con) -> int:
    return int(get_setting(con, "min_group_n", "10"))


def period_values(con, period_id: int) -> dict[int, dict[str, float]]:
    out: dict[int, dict[str, float]] = defaultdict(dict)
    for r in con.execute("SELECT student_id, indicator, value FROM measurements WHERE period_id=?", (period_id,)):
        out[r["student_id"]][r["indicator"]] = r["value"]
    return out


def student_meta(con) -> dict[int, dict]:
    rows = con.execute("""SELECT s.id, s.pseudonym, s.group_id, g.name gname, g.faculty_id, f.name fname,
        g.direction, g.course, g.cohort FROM students s LEFT JOIN groups_ g ON g.id=s.group_id
        LEFT JOIN faculties f ON f.id=g.faculty_id""").fetchall()
    return {r["id"]: dict(r) for r in rows}


def analyze(con, period_id: int) -> dict:
    """Davr bo‘yicha barcha talabalar uchun I_k va REI. Rozilik bermaganlar chiqariladi."""
    w = weights(con)
    cm = consent_map(con)
    meta = student_meta(con)
    vals = period_values(con, period_id)
    recs, excluded, incomplete = [], 0, 0
    for sid, v in vals.items():
        if not cm.get(sid, False):
            excluded += 1
            continue
        res = R.compute(v, w)
        if res["REI"] is None:
            incomplete += 1
            continue
        m = meta.get(sid, {})
        has_x = any(v.get(i.code) is not None for i in R.INDICATORS if i.source == "X")
        recs.append({"sid": sid, **m, "I": res["I"], "REI": res["REI"], "level": res["level"],
                     "complete": len(v) == len(R.INDICATORS), "has_x": has_x})
    return {"records": recs, "excluded_no_consent": excluded, "incomplete": incomplete,
            "total_with_data": len(vals), "weights": w}


def summarize(recs: list[dict]) -> dict:
    n = len(recs)
    if not n:
        return {"n": 0}
    I = [S.mean([r["I"][k] for r in recs]) for k in range(5)]
    lv = {"yuqori": 0, "orta": 0, "past": 0}
    for r in recs:
        lv[r["level"]] = lv.get(r["level"], 0) + 1
    reis = [r["REI"] for r in recs]
    return {"n": n, "REI": S.mean(reis), "sd": S.sd(reis), "level": R.level(S.mean(reis)), "I": I,
            "levels": lv, "hist": S.histogram(reis, 10)}


def aggregate(recs: list[dict], key: str, label: str, mn: int) -> list[dict]:
    """Kalit bo‘yicha agregat. n < mn bo‘lsa natija yashiriladi (T4)."""
    buckets: dict = defaultdict(list)
    labels = {}
    for r in recs:
        buckets[r.get(key)].append(r)
        labels[r.get(key)] = r.get(label)
    out = []
    for k, rs in buckets.items():
        if len(rs) < mn:
            out.append({"id": k, "name": labels[k] or "—", "hidden": True, "n": None})
        else:
            out.append({"id": k, "name": labels[k] or "—", "hidden": False, **summarize(rs)})
    out.sort(key=lambda x: str(x["name"]))
    return out


# ---------------------------------------------------------------- Signallar (T6)
def refresh_signals(con, period_id: int) -> int:
    """Qoidaga asoslangan signal: guruhda I_k < chegara bo‘lsa o‘qituvchiga tekshirish uchun xabar.
    Platforma faqat tavsiya beradi; yakuniy xulosani inson chiqaradi."""
    thr = float(get_setting(con, "signal_threshold", "0.50"))
    mn = min_n(con)
    recs = analyze(con, period_id)["records"]
    created = 0
    for g in aggregate(recs, "group_id", "gname", mn):
        if g["hidden"] or g["id"] is None:
            continue
        for k, v in enumerate(g["I"]):
            if v is not None and v < thr:
                cur = con.execute("INSERT OR IGNORE INTO signals(period_id,group_id,k,value,threshold,created_at)"
                                  " VALUES(?,?,?,?,?,?)", (period_id, g["id"], k + 1, v, thr, now()))
                created += cur.rowcount
    con.commit()
    return created


# ---------------------------------------------------------------- Xolislik auditi (T7)
def bias_audit(con, period_id: int) -> dict:
    mn = min_n(con)
    a = analyze(con, period_id)
    recs = a["records"]
    cm = consent_map(con)
    meta = student_meta(con)
    vals = period_values(con, period_id)
    out = {"dimensions": [], "coverage": []}
    for key, lab, title in [("faculty_id", "fname", "Fakultet"), ("course", "course", "Kurs"),
                            ("direction", "direction", "Yo‘nalish")]:
        groups = defaultdict(list)
        for r in recs:
            groups[r.get(lab) or "—"].append(r["REI"])
        shown = {k: v for k, v in groups.items() if len(v) >= mn}
        res = S.anova(shown)
        flag = bool(res and res["p"] < 0.05 and res["eta2"] >= 0.06)
        out["dimensions"].append({
            "dimension": title,
            "groups": [{"name": str(k), "n": len(v), "REI": S.mean(v), "sd": S.sd(v)} for k, v in sorted(shown.items(), key=lambda x: str(x[0]))],
            "hidden_groups": len(groups) - len(shown), "anova": res, "flag": flag,
            "note": ("Tizimli farq aniqlandi: sabablarini (ma’lumot to‘liqligi, o‘quv sharoiti, indikator mosligi) "
                     "inson tomonidan tekshirish tavsiya etiladi." if flag else
                     "Guruhlar o‘rtasida amaliy ahamiyatli tizimli farq aniqlanmadi.")})
    # Ma’lumot qamrovi va rozilik ulushi (tanlanma siljishi xavfi)
    fac = defaultdict(lambda: {"all": 0, "consent": 0, "with_x": 0})
    for sid, v in vals.items():
        f = meta.get(sid, {}).get("fname") or "—"
        fac[f]["all"] += 1
        if cm.get(sid):
            fac[f]["consent"] += 1
            if any(v.get(i.code) is not None for i in R.INDICATORS if i.source == "X"):
                fac[f]["with_x"] += 1
    for f, d in sorted(fac.items()):
        if d["all"] < mn:
            out["coverage"].append({"name": f, "hidden": True})
            continue
        out["coverage"].append({"name": f, "hidden": False, "n": d["all"],
                                "consent_rate": d["consent"] / d["all"],
                                "lms_coverage": d["with_x"] / d["consent"] if d["consent"] else None})
    return out


# ---------------------------------------------------------------- Tajriba-sinov (3.12-jadval)
def experiment(con) -> dict:
    mn = min_n(con)
    pre = con.execute("SELECT * FROM periods WHERE kind='boshlangich' ORDER BY id DESC LIMIT 1").fetchone()
    post = con.execute("SELECT * FROM periods WHERE kind='yakuniy' ORDER BY id DESC LIMIT 1").fetchone()
    if not pre or not post:
        return {"ready": False, "message": "Boshlang‘ich va yakuniy o‘lchov davrlari kerak."}
    A = {r["sid"]: r for r in analyze(con, pre["id"])["records"]}
    B = {r["sid"]: r for r in analyze(con, post["id"])["records"]}
    rows, data = [], {}
    for cohort, title in [("tajriba", "Tajriba guruhi"), ("nazorat", "Nazorat guruhi")]:
        ids = [s for s in A if s in B and A[s].get("cohort") == cohort]
        x = [A[s]["REI"] for s in ids]
        y = [B[s]["REI"] for s in ids]
        data[cohort] = (x, y, [b - a for a, b in zip(x, y)], ids)
        if len(ids) < mn:
            rows.append({"cohort": cohort, "title": title, "hidden": True, "n": len(ids)})
            continue
        pt = S.paired_t(x, y)
        rows.append({"cohort": cohort, "title": title, "hidden": False, "n": len(ids),
                     "pre": S.mean(x), "post": S.mean(y), "diff": S.mean(y) - S.mean(x),
                     "pre_sd": S.sd(x), "post_sd": S.sd(y), "paired": pt,
                     "I_pre": [S.mean([A[s]["I"][k] for s in ids]) for k in range(5)],
                     "I_post": [S.mean([B[s]["I"][k] for s in ids]) for k in range(5)]})
    ready = all(not r["hidden"] for r in rows)
    res = {"ready": ready, "pre_period": pre["name"], "post_period": post["name"], "rows": rows}
    if ready:
        res["pre_equivalence"] = S.welch_t(data["tajriba"][0], data["nazorat"][0])
        res["post_compare"] = S.welch_t(data["tajriba"][1], data["nazorat"][1])
        res["gain_compare"] = S.welch_t(data["tajriba"][2], data["nazorat"][2])
    return res


# ---------------------------------------------------------------- Ishonchlilik (Kronbax α)
def reliability(con, period_id: int) -> list[dict]:
    cm = consent_map(con)
    out = []
    for k in range(1, 6):
        per = defaultdict(dict)
        for r in con.execute("SELECT student_id, item, value FROM survey_items WHERE period_id=? AND k=?", (period_id, k)):
            if cm.get(r["student_id"]):
                per[r["student_id"]][r["item"]] = r["value"]
        rows = [[d[i] for i in sorted(d)] for d in per.values() if len(d) == 3]
        out.append({"k": k, "n": len(rows), "alpha": S.cronbach_alpha(rows)})
    return out


def trends(con, mn: int, faculty_id: int | None = None) -> list[dict]:
    out = []
    for p in con.execute("SELECT * FROM periods ORDER BY id"):
        recs = analyze(con, p["id"])["records"]
        if faculty_id:
            recs = [r for r in recs if r.get("faculty_id") == faculty_id]
        s = summarize(recs) if len(recs) >= mn else {"n": len(recs), "hidden": True}
        out.append({"period_id": p["id"], "period": p["name"], **s})
    return out


# ---------------------------------------------------------------- Algoritm izi (3.2.x-rasm: REI hisoblash algoritmi)
def pipeline(con, period_id: int, group_ids: set | None = None) -> dict:
    """REI hisoblash algoritmining har bir bosqichida nechta yozuv o‘tganini qaytaradi.

    Bosqichlar dissertatsiyadagi blok-sxema bilan bir xil: yuklash → rozilik = 1 ? (T2) →
    (3.1) me’yorlash → (3.2) I_k → (3.3) REI → guruhlar bo‘yicha agregatsiya → n ≥ min ? (T4) →
    panel va tavsiyalar (T5) → inson qarori (T6).
    """
    mn = min_n(con)
    cm = consent_map(con)
    meta = student_meta(con)
    vals = period_values(con, period_id)
    if group_ids is not None:
        vals = {s: v for s, v in vals.items() if meta.get(s, {}).get("group_id") in group_ids}
    loaded = len(vals)
    n_values = sum(len(v) for v in vals.values())
    consented = {s: v for s, v in vals.items() if cm.get(s, False)}
    a = analyze(con, period_id)
    recs = [r for r in a["records"] if group_ids is None or r.get("group_id") in group_ids]
    normalized = sum(len(v) for v in consented.values())
    groups = aggregate(recs, "group_id", "gname", mn)
    shown = [g for g in groups if not g["hidden"]]
    q = "SELECT status, COUNT(*) c FROM signals WHERE period_id=?"
    args: list = [period_id]
    if group_ids is not None:
        q += " AND group_id IN (%s)" % ",".join("?" * len(group_ids)) if group_ids else " AND 0"
        args += list(group_ids)
    sig = {r["status"]: r["c"] for r in con.execute(q + " GROUP BY status", args)}
    decided = con.execute(
        "SELECT COUNT(*) c FROM signals WHERE period_id=? AND decision IS NOT NULL AND TRIM(decision)<>''",
        (period_id,)).fetchone()["c"] if group_ids is None else None
    return {
        "min_n": mn,
        "steps": {
            "loaded": loaded, "values": n_values,
            "consent_yes": len(consented), "consent_no": loaded - len(consented),
            "normalized_values": normalized,
            "ik_computed": len(recs) + sum(1 for s, v in consented.items()
                                           if R.compute(v, a["weights"])["REI"] is None),
            "rei_computed": len(recs),
            "incomplete": len(consented) - len(recs),
            "groups": len(groups), "groups_shown": len(shown), "groups_hidden": len(groups) - len(shown),
            "students_in_hidden": len(recs) - sum(g["n"] for g in shown),
            "signals_total": sum(sig.values()), "signals_open": sig.get("yangi", 0) + sig.get("korib_chiqilmoqda", 0),
            "signals_closed": sig.get("yopildi", 0), "decisions": decided,
        },
    }


def compliance(con, period_id: int) -> list[dict]:
    """T1–T8 etik cheklovlarining platformada amalda bajarilishini tasdiqlovchi jonli dalillar."""
    mn = min_n(con)
    p = pipeline(con, period_id)["steps"]
    cnt = lambda q, *a: con.execute(q, a).fetchone()[0]
    n_ind = len(R.INDICATORS)
    raw_cols = [r[1] for r in con.execute("PRAGMA table_info(students)")]
    audit_n = cnt("SELECT COUNT(*) FROM audit_log")
    audit_kinds = cnt("SELECT COUNT(DISTINCT action) FROM audit_log")
    ba = bias_audit(con, period_id)
    flags = sum(1 for d in ba["dimensions"] if d["flag"])
    closed_wo = cnt("SELECT COUNT(*) FROM signals WHERE status='yopildi' AND (decision IS NULL OR TRIM(decision)='')")
    return [
        {"code": "T1", "ok": True, "metric": n_ind, "detail": {"indicators": n_ind}},
        {"code": "T2", "ok": True, "metric": p["consent_no"],
         "detail": {"consented": p["consent_yes"], "excluded": p["consent_no"]}},
        {"code": "T3", "ok": not any(c in raw_cols for c in ("name", "full_name", "email", "student_number")),
         "metric": n_ind, "detail": {"columns": len(raw_cols)}},
        {"code": "T4", "ok": mn >= 5, "metric": p["groups_hidden"],
         "detail": {"min_n": mn, "hidden": p["groups_hidden"],
                    "pseudonyms": cnt("SELECT COUNT(*) FROM students WHERE pseudonym LIKE 'T-%'")}},
        {"code": "T5", "ok": True, "metric": 3, "detail": {"formulas": 3}},
        {"code": "T6", "ok": closed_wo == 0, "metric": p["signals_total"],
         "detail": {"open": p["signals_open"], "closed": p["signals_closed"], "closed_without_decision": closed_wo}},
        {"code": "T7", "ok": True, "metric": flags, "detail": {"dimensions": len(ba["dimensions"]), "flags": flags}},
        {"code": "T8", "ok": audit_n > 0, "metric": audit_n, "detail": {"entries": audit_n, "kinds": audit_kinds}},
    ]

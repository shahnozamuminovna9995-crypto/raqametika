"""Diagnostika natijalarining tahlili (II bob 2.2–2.3: 2.6, 2.7, 2.9, 2.10-jadvallar).

Kirish: har talaba uchun davrdagi oxirgi tugallangan urinish (result JSON) + meta (kurs, yo‘nalish, fakultet, guruh).
Chiqish: tamoyillar bo‘yicha B, N, M, Kᵢ o‘rtachalari; darajalar taqsimoti; H1 (juftlangan t, B > N),
H2 (ANOVA, kurslar va yo‘nalishlar kesimi), Kronbax α (xulq-atvor va munosabat shkalalari),
savollar qiyinligi, davrlar dinamikasi, eng past tamoyil va 3.10-jadval choralari.
n < min_n bo‘lgan kesimlar yashiriladi (T4).
"""
from __future__ import annotations

import math
from collections import defaultdict

from . import etika_model as EM, stats as S

C3 = ("B", "N", "M", "K")


def _m(v):
    v = [x for x in v if x is not None]
    return round(sum(v) / len(v), 3) if v else None


def summary(rows: list[dict]) -> dict:
    """rows: {"res": result, ...meta}. Tamoyillar × komponentlar o‘rtachalari va darajalar."""
    n = len(rows)
    per = {}
    for k in range(1, 6):
        per[str(k)] = {c: _m([r["res"]["per"][str(k)][c] for r in rows]) for c in C3}
        per[str(k)]["level"] = EM.level(per[str(k)]["K"])
    comp = {c: _m([r["res"]["comp"][c] for r in rows]) for c in ("B", "N", "M")}
    K = _m([r["res"]["K"] for r in rows])
    lv = {"yuqori": 0, "orta": 0, "past": 0}
    for r in rows:
        lv[r["res"]["level"]] += 1
    return {"n": n, "K": K, "level": EM.level(K), "comp": comp, "per": per, "levels": lv,
            "levels_pct": {a: round(100 * b / n, 1) if n else 0 for a, b in lv.items()},
            "hist": S.histogram([r["res"]["K"] for r in rows], 10)}


def _cut(rows, key, label, mn):
    b, names = defaultdict(list), {}
    for r in rows:
        b[r.get(key)].append(r)
        names[r.get(key)] = r.get(label)
    out = []
    for k, rs in b.items():
        name = names[k] if names[k] is not None else "—"
        if key == "course" and k is not None:
            name = f"{k}-kurs"
        if len(rs) < mn:
            out.append({"id": k, "name": str(name), "n": len(rs), "hidden": True})
        else:
            s = summary(rs)
            out.append({"id": k, "name": str(name), "n": s["n"], "hidden": False, "K": s["K"], "comp": s["comp"],
                        "I": [s["per"][str(i)]["K"] for i in range(1, 6)], "levels_pct": s["levels_pct"]})
    out.sort(key=lambda x: (x["id"] is None, str(x["id"]) if key != "course" else (x["id"] or 0)))
    return out


def h1(rows):
    """H1: B > N (juftlangan t, Koen d). Tamoyil kesimida ham."""
    def one(bs, ns):
        r = S.paired_t(ns, bs)  # after - before = B - N
        if not r:
            return None
        diffs = [b - n for b, n in zip(bs, ns)]
        sd = S.sd(diffs)
        d = r["mean_diff"] / sd if sd else None
        return {"t": round(r["t"], 3), "df": r["df"], "p": r["p"], "d": round(d, 3) if d is not None else None,
                "mean_B": _m(bs), "mean_N": _m(ns), "diff": round(r["mean_diff"], 3),
                "ok": bool(r["p"] is not None and r["p"] < 0.05 and r["mean_diff"] > 0)}
    out = {"all": one([r["res"]["comp"]["B"] for r in rows], [r["res"]["comp"]["N"] for r in rows])}
    out["by_k"] = {str(k): one([r["res"]["per"][str(k)]["B"] for r in rows], [r["res"]["per"][str(k)]["N"] for r in rows]) for k in range(1, 6)}
    return out


def h2(rows, key, mn):
    groups = defaultdict(list)
    for r in rows:
        if r.get(key) is not None:
            groups[r[key]].append(r["res"]["K"])
    groups = {k: v for k, v in groups.items() if len(v) >= mn}
    a = S.anova(groups)
    if not a:
        return None
    return {"F": round(a["F"], 3), "df1": a["df1"], "df2": a["df2"], "p": a["p"], "eta2": round(a["eta2"], 3),
            "k": a["k"], "n": a["n"], "ok": bool(a["p"] is not None and a["p"] < 0.05)}


def reliability(rows):
    out = []
    for name, key in (("Xulq-atvor (N, C blok)", "c_items"), ("Munosabat (M, D blok)", "d_items")):
        allrows = [[v for k in range(1, 6) for v in r["res"]["per"][str(k)][key]] for r in rows]
        a = S.cronbach_alpha(allrows)
        out.append({"scale": name, "items": len(allrows[0]) if allrows else 0, "alpha": round(a, 3) if a is not None else None,
                    "ok": a is not None and a >= 0.70})
    for k in range(1, 6):
        items = [r["res"]["per"][str(k)]["c_items"] + r["res"]["per"][str(k)]["d_items"] for r in rows]
        a = S.cronbach_alpha(items)
        out.append({"scale": f"I{k}: xulq-atvor + munosabat", "items": 6, "alpha": round(a, 3) if a is not None else None,
                    "ok": a is not None and a >= 0.70})
    return out


def items(rows):
    """Vaziyatli test va amaliy topshiriqlar qiyinligi: p = to‘g‘ri javoblar ulushi."""
    st = defaultdict(lambda: [0, 0])
    for r in rows:
        for k, rv in r["res"]["review"].items():
            for it in rv:
                s = st[it["item"]]
                s[0] += 1
                s[1] += 1 if it["correct"] else 0
    out = []
    for code, (n, ok) in st.items():
        k = int(code[1])
        i = int(code.split(".")[1]) - 1
        src = EM.SITUATIONS if code[0] == "S" else EM.TASKS
        q = src[k][i]["q"] if i < len(src[k]) else code
        p = ok / n if n else None
        out.append({"item": code, "k": k, "kind": "Vaziyatli test" if code[0] == "S" else "Amaliy topshiriq",
                    "q": q, "n": n, "p": round(p, 3) if p is not None else None,
                    "diff": None if p is None else ("oson" if p >= 0.8 else ("o‘rta" if p >= 0.4 else "qiyin"))})
    out.sort(key=lambda x: (x["p"] if x["p"] is not None else 1))
    return out


def _p(p):
    return "—" if p is None else ("< 0.001" if p < 0.001 else str(round(p, 4)))


def analyze(rows: list[dict], mn: int, trend: list | None = None) -> dict:
    if len(rows) < mn:
        return {"n": len(rows), "hidden": True, "min_n": mn, "trend": trend or []}
    s = summary(rows)
    order = sorted(range(1, 6), key=lambda k: s["per"][str(k)]["K"] or 0)
    gaps = {k: (s["per"][str(k)]["B"] or 0) - (s["per"][str(k)]["N"] or 0) for k in range(1, 6)}
    gk = max(gaps, key=gaps.get)
    concl = []
    w = order[0]
    concl.append(f"Eng past kompetensiya – {EM.PRINCIPLES[w]['name']} (Kᵢ = {s['per'][str(w)]['K']}); u birinchi navbatdagi aralashuv yo‘nalishi.")
    concl.append(f"Eng yuqori – {EM.PRINCIPLES[order[-1]]['name']} (Kᵢ = {s['per'][str(order[-1])]['K']}).")
    if gaps[gk] > 0:
        concl.append(f"Bilim va ko‘nikma o‘rtasidagi eng katta tafovut – {EM.PRINCIPLES[gk]['name']} (B − N = {round(gaps[gk], 3)}).")
    hh1 = h1(rows)
    if hh1["all"]:
        concl.append("H1 " + ("tasdiqlandi" if hh1["all"]["ok"] else "tasdiqlanmadi") +
                     f": B = {hh1['all']['mean_B']}, N = {hh1['all']['mean_N']}, t = {hh1['all']['t']}, p {_p(hh1['all']['p'])}.")
    hc = h2(rows, "course", mn)
    if hc:
        concl.append("H2 (kurslar) " + ("tasdiqlandi" if hc["ok"] else "tasdiqlanmadi") +
                     f": F = {hc['F']}, p {_p(hc['p'])}, η² = {hc['eta2']}." +
                     ("" if hc["ok"] else " Kurs oshgani sari kompetensiya o‘smayapti – ta’lim mazmunida raqamli etikaga maqsadli e’tibor kerak."))
    meas = [{"k": k, "name": EM.PRINCIPLES[k]["name"], "K": s["per"][str(k)]["K"], "level": s["per"][str(k)]["level"],
             "measure": EM.MEASURES[k][0], "who": EM.MEASURES[k][1], "izoh": EM.interpret(s["per"][str(k)]["B"] or 0, s["per"][str(k)]["N"] or 0, s["per"][str(k)]["M"] or 0)}
            for k in order if (s["per"][str(k)]["K"] or 0) < EM.HIGH]
    return {**s, "hidden": False, "min_n": mn, "order": order, "gaps": {str(k): round(v, 3) for k, v in gaps.items()},
            "h1": hh1, "h2": {"course": hc, "direction": h2(rows, "direction", mn), "faculty": h2(rows, "faculty_id", mn)},
            "by_course": _cut(rows, "course", "course", mn), "by_direction": _cut(rows, "direction", "direction", mn),
            "by_faculty": _cut(rows, "faculty_id", "fname", mn), "by_group": _cut(rows, "group_id", "gname", mn),
            "reliability": reliability(rows), "items": items(rows), "measures": meas, "conclusions": concl,
            "trend": trend or []}

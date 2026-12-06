"""Dissertatsiya instrumenti (2.2–2.3-paragraflar) bo‘yicha tahlil: so‘rovnoma savollari extra.block (A–F),
extra.principle (I1–I5), extra.factor va extra.reverse belgilari bilan keladi.

Hisoblanadi:
  • bandlar statistikasi: o‘rtacha (1–5) yoki to‘g‘ri javob ulushi, SD, n, korreksiyalangan band–yig‘indi korrelyatsiyasi;
  • ishonchlilik: Kronbax α (C, D, E bloklari va har bir tamoyilning C+D bandlari);
  • kompetensiya: K_i = (B_i + N_i + M_i) / 3, bunda B_i – bilim testidagi to‘g‘ri javob ulushi, N_i = (C_i − 1) / 4,
    M_i = (D_i − 1) / 4 (0–1 shkala); darajalar: ≥ 0,75 yuqori, 0,50–0,74 o‘rta, < 0,50 past (2.2-paragraf);
  • REI₀ = Σ w_i · K_i · 100, w_i = 0,20 (teng vaznlar, 2.3-paragraf);
  • A blok kesimlari (kurs, jins va h.k.) bo‘yicha respondent K ko‘rsatkichi: n, o‘rtacha, SD (n < min_n – yashiriladi);
  • E blok omillari: o‘rtacha va respondent K bilan Pirson r.
Statistik ahamiyatlilik testlari (t, ANOVA, regressiya) SPSS/JASP’da «Javoblar» varag‘idagi xom ma’lumot bilan bajariladi."""
from __future__ import annotations

import math
import statistics

from . import sorovnoma as SV

W = 0.20


def _lvl(k):
    return None if k is None else "yuqori" if k >= 0.75 else "orta" if k >= 0.50 else "past"


def _val(q, a):
    """Javobni sonli qiymatga: shkala → 1..k (teskari savolda aylantiriladi), test → 1/0."""
    if a is None:
        return None
    ex = q.get("extra") or {}
    if q["type"] == "quiz":
        return 1.0 if a == ex.get("correct") else 0.0
    if q["type"] in ("scale", "rating") and isinstance(a, int):
        k = len(q["options"])
        v = a + 1
        return float(k + 1 - v) if ex.get("reverse") else float(v)
    return None


def alpha(rows):
    """rows – har bir respondent uchun bandlar qiymatlari (to‘liq javob berganlar). Kronbax α."""
    rows = [r for r in rows if all(x is not None for x in r)]
    if len(rows) < 3 or not rows or len(rows[0]) < 2:
        return None
    k = len(rows[0])
    var_items = sum(statistics.pvariance([r[i] for r in rows]) for i in range(k))
    var_tot = statistics.pvariance([sum(r) for r in rows])
    if var_tot == 0:
        return None
    return round(k / (k - 1) * (1 - var_items / var_tot), 3)


def _r(x, y):
    pts = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    if len(pts) < 3:
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    sx, sy = statistics.pstdev(xs), statistics.pstdev(ys)
    if not sx or not sy:
        return None
    mx, my = statistics.mean(xs), statistics.mean(ys)
    return round(sum((a - mx) * (b - my) for a, b in pts) / (len(pts) * sx * sy), 3)


def _mean(v):
    v = [x for x in v if x is not None]
    return statistics.mean(v) if v else None


def is_diss(questions) -> bool:
    return any((q.get("extra") or {}).get("block") in ("B", "C", "D") for q in questions)


def analyze(questions: list, responses: list, min_n: int = 5) -> dict | None:
    if not is_diss(questions):
        return None
    qs = [q for q in questions if (q.get("extra") or {}).get("block")]
    blk = lambda b: [q for q in qs if q["extra"]["block"] == b]
    vals = {q["id"]: [_val(q, r["answers"].get(str(q["id"]))) for r in responses] for q in qs}
    n = len(responses)

    def block_score(items, idx):  # respondentning blok (yoki tamoyil) o‘rtachasi
        v = [vals[q["id"]][idx] for q in items if vals[q["id"]][idx] is not None]
        return statistics.mean(v) if v else None

    # bandlar statistikasi
    items = []
    for b in ("B", "C", "D", "E"):
        bq = blk(b)
        for q in bq:
            v = [x for x in vals[q["id"]] if x is not None]
            rest = [block_score([o for o in bq if o["id"] != q["id"]], i) for i in range(n)]
            items.append({"block": b, "principle": q["extra"].get("principle"), "factor": q["extra"].get("factor"), "text": q["text"],
                          "reverse": bool(q["extra"].get("reverse")), "n": len(v),
                          "mean": round(statistics.mean(v), 2) if v else None, "sd": round(statistics.pstdev(v), 2) if len(v) > 1 else None,
                          "pct": round(100 * statistics.mean(v), 1) if v and b == "B" else None,
                          "r_it": _r(vals[q["id"]], rest) if b != "B" else None})

    # ishonchlilik
    rel = []
    for b, name in (("C", "C. Xulq-atvor"), ("D", "D. Munosabat"), ("E", "E. Omillar"), ("B", "B. Bilim (KR-20)")):
        bq = blk(b)
        if len(bq) >= 2:
            a = alpha([[vals[q["id"]][i] for q in bq] for i in range(n)])
            rel.append({"scale": name, "items": len(bq), "alpha": a})
    for p, pname in SV.PRINCIPLES.items():
        pq = [q for q in blk("C") + blk("D") if q["extra"].get("principle") == p]
        if len(pq) >= 2:
            rel.append({"scale": f"{p} · {pname} (C+D)", "items": len(pq), "alpha": alpha([[vals[q["id"]][i] for q in pq] for i in range(n)])})
    for x in rel:
        a = x["alpha"]
        x["verdict"] = None if a is None else "a’lo" if a >= 0.9 else "yaxshi" if a >= 0.8 else "qabul qilinadi" if a >= 0.7 else "shubhali" if a >= 0.6 else "past"

    # tamoyillar bo‘yicha kompetensiya
    princ, per_resp = [], [[] for _ in range(n)]
    for p, pname in SV.PRINCIPLES.items():
        comp = {}
        rk = [[] for _ in range(n)]
        for b, key in (("B", "B"), ("C", "N"), ("D", "M")):
            pq = [q for q in blk(b) if q["extra"].get("principle") == p]
            if not pq:
                continue
            per = [block_score(pq, i) for i in range(n)]
            m = _mean(per)
            if m is None:
                continue
            norm = (lambda x: x) if b == "B" else (lambda x: (x - 1) / 4)
            comp[key] = round(norm(m), 3)
            for i, x in enumerate(per):
                if x is not None:
                    rk[i].append(norm(x))
        k = round(statistics.mean(comp.values()), 3) if comp else None
        for i in range(n):
            if rk[i]:
                per_resp[i].append(statistics.mean(rk[i]))
        princ.append({"code": p, "name": pname, **comp, "K": k, "level": _lvl(k)})
    ks = [x["K"] for x in princ if x["K"] is not None]
    rei0 = round(sum(W * x["K"] for x in princ if x["K"] is not None) / (W * len(ks)) * 100, 1) if ks else None
    resp_k = [statistics.mean(x) * 100 if x else None for x in per_resp]

    # A blok kesimlari
    groups = []
    for q in blk("A"):
        if q["type"] not in ("single", "scale", "yesno"):
            continue
        rows = []
        for oi, o in enumerate(q["options"]):
            kk = [resp_k[i] for i, r in enumerate(responses) if r["answers"].get(str(q["id"])) == oi and resp_k[i] is not None]
            hidden = 0 < len(kk) < min_n
            rows.append({"label": o, "n": len(kk), "mean": None if hidden or not kk else round(statistics.mean(kk), 1),
                         "sd": None if hidden or len(kk) < 2 else round(statistics.pstdev(kk), 1), "hidden": hidden})
        shown = [x["mean"] for x in rows if x["mean"] is not None]
        groups.append({"question": q["text"], "rows": rows, "gap": round(max(shown) - min(shown), 1) if len(shown) > 1 else None})

    # E blok omillari
    factors = []
    for f, fname in SV.FACTORS.items():
        fq = [q for q in blk("E") if q["extra"].get("factor") == f]
        if not fq:
            continue
        per = [block_score(fq, i) for i in range(n)]
        m = _mean(per)
        factors.append({"factor": fname, "items": len(fq), "mean": round(m, 2) if m is not None else None, "r_K": _r(per, resp_k)})

    weakest = sorted([x for x in princ if x["K"] is not None], key=lambda x: x["K"])[:2]
    concl = []
    if rei0 is not None:
        concl.append(f"Raqamli etika indeksining boshlang‘ich qiymati REI₀ = {rei0} ({ {'yuqori': 'yuqori', 'orta': 'o‘rta', 'past': 'past'}[_lvl(rei0 / 100)] } daraja; n = {n}).")
    if weakest:
        concl.append("Indeksga eng kam hissa qo‘shgan tamoyillar: " + ", ".join(f"{x['code']} {x['name']} (K = {x['K']:.2f})" for x in weakest)
                     + " – platformada birinchi navbatda kuzatiladi va tavsiyalar beriladi.")
    al = [x for x in rel if x["alpha"] is not None and not x["scale"].startswith("I")]
    if al:
        concl.append("Ishonchlilik: " + "; ".join(f"{x['scale']} α = {x['alpha']:.2f} ({x['verdict']})" for x in al) + ".")
    fr = [x for x in factors if x["r_K"] is not None]
    if fr:
        top = max(fr, key=lambda x: abs(x["r_K"]))
        concl.append(f"Kompetensiya bilan eng kuchli bog‘langan omil – {top['factor'].lower()} (r = {top['r_K']:.2f}).")
    for g in groups:
        if g["gap"] is not None and g["gap"] >= 10:
            concl.append(f"«{g['question']}» kesimida sezilarli farq bor ({g['gap']} ball) – statistik ahamiyatini t-test/ANOVA bilan tekshiring.")
    if n and n < 30:
        concl.append(f"Javoblar soni {n} ta: ishonchlilik va omil tahlili uchun kamida 100–150 ta javob tavsiya etiladi.")
    return {"n": n, "rei0": rei0, "rei0_level": _lvl(rei0 / 100) if rei0 is not None else None, "principles": princ, "reliability": rel,
            "items": items, "groups": groups, "factors": factors, "conclusions": concl, "min_n": min_n,
            "formula": "K_i = (B_i + N_i + M_i) / 3;  N_i = (C_i − 1)/4;  M_i = (D_i − 1)/4;  REI₀ = Σ 0,20 · K_i · 100"}


def add_sheets(wb, d: dict, head, box, F):
    """«II bob» varaqlari: tamoyillar (K_i, REI₀), ishonchlilik, kesimlar, omillar, bandlar."""
    from openpyxl.styles import Alignment, Font
    navy = "0B1F4B"
    LV = {"yuqori": "C6EFCE", "orta": "FFEB9C", "past": "FFC7CE"}
    ws = wb.create_sheet("II bob – REI₀", 1)
    ws.sheet_view.showGridLines = False
    ws["A1"].value, ws["A1"].font = "Dissertatsiya instrumenti bo‘yicha tahlil (2.3-paragraf)", Font(bold=True, size=15, color=navy)
    ws["A2"].value, ws["A2"].font = d["formula"], Font(italic=True, size=9, color="5F6672")
    ws["A3"].value = f"REI₀ = {d['rei0'] if d['rei0'] is not None else '—'}   ·   n = {d['n']}"
    ws["A3"].font = Font(bold=True, size=13, color="2563EB")
    head(ws, 5, ["Tamoyil", "Nomi", "B (bilim)", "N (ko‘nikma)", "M (munosabat)", "K_i", "Daraja", "w_i · K_i"], [8, 44, 11, 13, 14, 9, 10, 11])
    r = 6
    for x in d["principles"]:
        row = [x["code"], x["name"], x.get("B"), x.get("N"), x.get("M"), x["K"], {"yuqori": "Yuqori", "orta": "O‘rta", "past": "Past"}.get(x["level"], "—"),
               round(W * x["K"], 3) if x["K"] is not None else None]
        for i, v in enumerate(row, 1):
            c = ws.cell(row=r, column=i, value=v)
            c.border = box
        if x["level"]:
            ws.cell(row=r, column=7).fill = F(LV[x["level"]])
        r += 1
    r += 1
    ws.cell(row=r, column=1, value="Xulosalar").font = Font(bold=True, size=12, color=navy)
    for t in d["conclusions"]:
        r += 1
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
        ws.cell(row=r, column=1, value="• " + t).alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 15 * (1 + len(t) // 110)

    ws = wb.create_sheet("II bob – ishonchlilik", 2)
    head(ws, 1, ["Shkala", "Bandlar", "Kronbax α", "Baho"], [50, 10, 12, 16])
    for x in d["reliability"]:
        ws.append([x["scale"], x["items"], x["alpha"], x["verdict"] or "n yetarli emas"])
    ws.append([])
    ws.append(["α ≥ 0,9 a’lo; 0,8–0,9 yaxshi; 0,7–0,8 qabul qilinadi; 0,6–0,7 shubhali; < 0,6 past"])

    ws = wb.create_sheet("II bob – kesimlar", 3)
    for col, w in zip("ABCDE", (40, 10, 14, 10, 30)):
        ws.column_dimensions[col].width = w
    r = 1
    for g in d["groups"]:
        ws.cell(row=r, column=1, value=g["question"] + (f" (farq {g['gap']} ball)" if g["gap"] is not None else "")).font = Font(bold=True, color=navy)
        r += 1
        head(ws, r, ["Guruh", "n", "K, o‘rtacha (0–100)", "SD", "Izoh"])
        r += 1
        for x in g["rows"]:
            for i, v in enumerate([x["label"], x["n"], x["mean"], x["sd"], f"yashirilgan: n < {d['min_n']}" if x["hidden"] else ""], 1):
                ws.cell(row=r, column=i, value=v).border = box
            r += 1
        r += 1
    ws.cell(row=r, column=1, value="Omillar (E blok)").font = Font(bold=True, color=navy)
    r += 1
    head(ws, r, ["Omil", "Bandlar", "O‘rtacha (1–5)", "r (K bilan)", ""])
    for x in d["factors"]:
        r += 1
        for i, v in enumerate([x["factor"], x["items"], x["mean"], x["r_K"]], 1):
            ws.cell(row=r, column=i, value=v).border = box

    ws = wb.create_sheet("II bob – bandlar", 4)
    head(ws, 1, ["Blok", "Tamoyil / omil", "Band", "Teskari", "n", "O‘rtacha (1–5)", "SD", "To‘g‘ri, %", "r(band–yig‘indi)"], [7, 16, 70, 8, 6, 13, 7, 10, 14])
    for x in d["items"]:
        ws.append([x["block"], x["principle"] or SV.FACTORS.get(x["factor"] or "", ""), x["text"], "ha" if x["reverse"] else "", x["n"],
                   x["mean"] if x["block"] != "B" else None, x["sd"], x["pct"], x["r_it"]])
        for c in ws[ws.max_row]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"

"""So‘rovnoma bo‘yicha to‘liq tahliliy hisobot: maqsad, ishtirokchilar, kesimlar (kurs, guruh, jins, yosh, yo‘nalish,
fakultet, rol), natijalar, avtomatik xulosalar, foydalilik ko‘rsatkichi va tavsiyalar.

Foydalilik (0–100) = 0,5·qamrov + 0,25·to‘liqlik + 0,25·tanlanma yetarliligi, bunda
  qamrov – javob berganlar / auditoriya; to‘liqlik – har bir javobda to‘ldirilgan savollar ulushi (o‘rtacha);
  tanlanma yetarliligi – min(100, n / 30 · 100) (30 ta javob – dastlabki xulosa uchun yetarli minimum)."""
from __future__ import annotations

import re
import statistics
from collections import Counter

from . import sorovnoma as SV
from . import tavsiya as TV
from . import diss_tahlil as DT

DIMS = [("course", "Kurs"), ("group", "Guruh"), ("gender", "Jins"), ("age_band", "Yosh"), ("direction", "Yo‘nalish"),
        ("faculty", "Fakultet"), ("role", "Rol")]
GENDER = {"erkak": "O‘g‘il (erkak)", "ayol": "Qiz (ayol)"}
ROLE = {"talaba": "Talaba", "oqituvchi": "O‘qituvchi", "rahbariyat": "Rahbariyat", "admin": "Administrator"}
STOP = set("va bilan uchun ham bu shu juda yana lekin ammo yoki kerak emas bor yo‘q edi qilib bo‘lsa bo‘ladi chunki "
           "the and for that this with".split())


def _label(dim, v):
    if v in (None, ""):
        return "ko‘rsatilmagan"
    if dim == "gender":
        return GENDER.get(v, v)
    if dim == "role":
        return ROLE.get(v, v)
    if dim == "course":
        return f"{v}-kurs"
    return str(v)


def _dims(questions, responses, min_n):
    out = []
    for key, title in DIMS:
        vals = {r.get(key) for r in responses}
        if len(vals) <= 1 and None in vals:
            continue
        rows = []
        for b in SV.breakdown(questions, responses, key, min_n):
            b["label"] = _label(key, None if b["name"] == "—" else b["name"])
            b.pop("per", None)
            rows.append(b)
        rows.sort(key=lambda x: (x["label"] == "ko‘rsatilmagan", str(x["label"])))
        shown = [x["index"] for x in rows if not x.get("hidden") and x.get("index") is not None]
        out.append({"key": key, "title": title, "rows": rows,
                    "gap": round(max(shown) - min(shown), 1) if len(shown) >= 2 else None})
    return out


def _words(texts, k=10):
    c = Counter()
    for t in texts:
        for w in re.findall(r"[a-zA-Zа-яА-ЯёЁʻʼ‘’'`ўқғҳЎҚҒҲ-]{4,}", str(t).lower()):
            w = w.strip("-‘’'`")
            if w and w not in STOP:
                c[w] += 1
    return [{"word": w, "n": n} for w, n in c.most_common(k) if n >= 2]


def build(survey: dict, questions: list, responses: list, audience: int, done: int, min_n: int) -> dict:
    an = SV.analyze(questions, responses, min_n)
    n = an["n"]
    cov = round(100 * done / audience, 1) if audience else None
    req = [q for q in questions if q["type"] not in ("file",)]
    comp = []
    for r in responses:
        if req:
            comp.append(100 * sum(1 for q in req if str(q["id"]) in r["answers"]) / len(req))
    completeness = round(statistics.mean(comp), 1) if comp else None
    sample = round(min(100.0, n / 30 * 100), 1)
    useful = None
    if n:
        useful = round(0.5 * (cov if cov is not None else sample) + 0.25 * (completeness or 0) + 0.25 * sample, 1)
    scored = [q for q in an["questions"] if q.get("score") is not None]
    best = sorted(scored, key=lambda q: -q["score"])[:3]
    worst = sorted(scored, key=lambda q: q["score"])[:3]
    dims = _dims(questions, responses, min_n)

    concl = []
    if not n:
        concl.append("Hali javob kelmagan – xulosa chiqarish uchun so‘rovnomani yuboring va respondentlarga eslatma bering.")
    else:
        if cov is not None:
            concl.append(f"Auditoriyaning {cov}% qismi ({done} / {audience}) ishtirok etdi – qamrov "
                         + ("yuqori, natijalar ishonchli." if cov >= 70 else "o‘rtacha, xulosalarni ehtiyotkorlik bilan qo‘llang." if cov >= 40
                            else "past, natijalar butun auditoriyani to‘liq aks ettirmaydi."))
        if an["index"] is not None:
            concl.append(f"Umumiy indeks {an['index']}% – {TV.LEVEL_NAME.get(SV.level(an['index']), '').lower() or SV.level(an['index'])} "
                         "(dissertatsiyadagi shkala: 0–49 past, 50–74 o‘rta, 75–100 yuqori).")
        if best:
            concl.append("Eng yuqori baholangan jihatlar: " + "; ".join(f"«{q['text'][:70]}» ({q['score']}%)" for q in best) + ".")
        if worst and worst[0]["score"] < 75:
            concl.append("E’tibor talab qiladigan jihatlar: " + "; ".join(f"«{q['text'][:70]}» ({q['score']}%)" for q in worst if q["score"] < 75) + ".")
        for d in dims:
            if d["gap"] is not None and d["gap"] >= 10:
                rs = [x for x in d["rows"] if not x.get("hidden") and x.get("index") is not None]
                hi, lo = max(rs, key=lambda x: x["index"]), min(rs, key=lambda x: x["index"])
                concl.append(f"{d['title']} kesimida sezilarli farq bor: {hi['label']} – {hi['index']}%, {lo['label']} – {lo['index']}% "
                             f"(farq {d['gap']} ball).")
        for q in an["questions"]:
            if q["type"] == "vote" and q.get("winner"):
                concl.append(f"Ovoz berish «{q['text'][:60]}»: g‘olib – {', '.join(q['winner'])} ({max(q['pct'])}%).")
            if q["type"] == "quiz" and q.get("score") is not None:
                concl.append(f"Test savoli «{q['text'][:60]}»: to‘g‘ri javob bergan respondentlar {q['score']}%.")
        if n < 30:
            concl.append(f"Javoblar soni {n} ta – bu dastlabki natija; mustahkam xulosa uchun kamida 30 ta javob tavsiya etiladi.")

    recs = []
    for q in worst:
        if q["score"] >= 60:
            continue
        p = TV._principle((q.get("section") or "") + " " + q["text"])
        if p:
            recs.append({"area": p["title"], "item": q["text"], "score": q["score"], "who": "O‘quv-uslubiy bo‘lim, kuratorlar",
                         "action": p["past"][0] if q["score"] < 50 else p["orta"][0]})
            continue
        sv = TV._service((q.get("section") or "") + " " + q["text"])
        recs.append({"area": sv["title"] if sv else (q.get("section") or "Umumiy"), "item": q["text"], "score": q["score"],
                     "who": {"oquv": "Dekanat", "dars_jadvali": "O‘quv bo‘limi (jadval)", "baholash": "Registrator ofisi, kafedra",
                             "oqituvchi": "Kafedra mudiri", "texnik": "Axborot texnologiyalari bo‘limi", "yotoqxona": "Yotoqxona ma’muriyati",
                             "moliya": "Buxgalteriya"}.get(sv["category"] if sv else "", "Mas’ul prorektor"),
                     "action": "Muammo sabablarini fokus-guruh suhbati bilan aniqlang, 1 oy ichida chora-tadbir rejasini tuzing va "
                               "keyingi so‘rovnomada qayta o‘lchang."})
    if cov is not None and cov < 50 and n:
        recs.append({"area": "Ishtirok", "item": "Qamrov", "score": cov, "who": "So‘rovnoma muallifi, guruh kuratorlari",
                     "action": "Javob bermaganlarga eslatma yuboring (Natijalar → Qamrov ro‘yxati), muddatni 3–5 kunga uzaytiring."})
    if not recs and n:
        recs.append({"area": "Umumiy", "item": "Barcha ko‘rsatkichlar", "score": an["index"], "who": "Rahbariyat",
                     "action": "Natijalar yaxshi. Kuchli tomonlarni saqlash uchun yarim yilda bir marta qayta o‘lchang va ijobiy tajribani boshqa guruhlarga yoyish."})

    texts = [t for q in an["questions"] if q.get("texts") for t in q["texts"]]
    diss = DT.analyze(questions, responses, min_n)
    if diss:
        concl = diss["conclusions"] + concl
    return {"diss": diss, "survey": survey, "analysis": an, "n": n, "audience": audience, "done": done, "coverage": cov,
            "completeness": completeness, "sample": sample, "usefulness": useful, "useful_level": SV.level(useful),
            "best": [{"text": q["text"], "score": q["score"]} for q in best],
            "worst": [{"text": q["text"], "score": q["score"]} for q in worst],
            "dims": dims, "conclusions": concl, "recommendations": recs, "words": _words(texts), "min_n": min_n,
            "formula": "Foydalilik = 0,5·qamrov + 0,25·to‘liqlik + 0,25·tanlanma yetarliligi (n/30)"}


def summary(rep: dict) -> list:
    s = rep["survey"]
    return [["So‘rovnoma", s["title"]], ["Maqsad", (s.get("goal") or "—")[:200]], ["Muallif", s.get("created_by_name") or "—"],
            ["Javoblar", rep["n"]], ["Auditoriya", rep["audience"]], ["Qamrov, %", rep["coverage"] if rep["coverage"] is not None else "—"],
            ["Umumiy indeks, %", rep["analysis"]["index"] if rep["analysis"]["index"] is not None else "—"],
            ["Foydalilik, %", rep["usefulness"] if rep["usefulness"] is not None else "—"]]


def table(rep: dict):
    head = ["№", "Bo‘lim", "Savol", "Turi", "Javoblar", "Baho, %", "Daraja"]
    LN = {"yuqori": "yuqori", "orta": "o‘rta", "past": "past"}
    rows = [[i, q.get("section") or "", q["text"], TYPE_NAME.get(q["type"], q["type"]), q["n"], q.get("score"), LN.get(q.get("level"), "")]
            for i, q in enumerate(rep["analysis"]["questions"], 1)]
    return head, rows


# ------------------------------------------------------------------ Excel (zamonaviy dizayn)
LV = {"yuqori": ("Yuqori", "C6EFCE", "006100"), "orta": ("O‘rta", "FFEB9C", "9C5700"), "past": ("Past", "FFC7CE", "9C0006"), "na": ("—", "EEEEEE", "555555")}
TYPE_NAME = {"single": "Bitta javob", "multi": "Bir nechta", "scale": "Shkala", "yesno": "Ha/Yo‘q", "text": "Yozma", "rating": "Reyting",
             "reaction": "Reaksiya", "vote": "Ovoz berish", "quiz": "Test", "matrix": "Jadvalli", "file": "Fayl", "number": "Son"}


def _answer_text(q, a):
    if a is None:
        return ""
    t = q["type"]
    if t == "multi":
        return "; ".join(q["options"][x] for x in a if x < len(q["options"]))
    if t in ("text",):
        return a
    if t == "number":
        return a
    if t == "file":
        return f"fayl #{a}"
    if t == "matrix":
        rows = (q.get("extra") or {}).get("rows") or []
        return "; ".join(f"{r}: {q['options'][v] if v is not None else '—'}" for r, v in zip(rows, a))
    return q["options"][a] if isinstance(a, int) and a < len(q["options"]) else str(a)


def to_xlsx(rep: dict, questions: list, responses: list, sw: dict, anonymous: bool, institution: str = "") -> bytes:
    import io
    from openpyxl import Workbook
    from openpyxl.formatting.rule import DataBarRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    wb = Workbook()
    navy, blue = "0B1F4B", "2563EB"
    F = lambda c: PatternFill("solid", fgColor=c)
    thin = Side(style="thin", color="D9DEE7")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    wrap = Alignment(wrap_text=True, vertical="top")
    s = rep["survey"]

    def head(ws, row, cols, widths=None):
        for i, c in enumerate(cols, 1):
            x = ws.cell(row=row, column=i, value=c)
            x.fill, x.font, x.alignment, x.border = F(navy), Font(bold=True, color="FFFFFF"), Alignment(wrap_text=True, vertical="center"), box
            if widths:
                ws.column_dimensions[x.column_letter].width = widths[i - 1]
        ws.row_dimensions[row].height = 30

    def lvl(cell, level):
        name, bg, fg = LV.get(level or "na", LV["na"])
        cell.value, cell.fill, cell.font = name, F(bg), Font(bold=True, color=fg)

    # 1. Hisobot
    ws = wb.active
    ws.title = "Hisobot"
    ws.sheet_view.showGridLines = False
    for col, w in zip("ABCDEFGH", (22, 18, 18, 18, 18, 18, 18, 18)):
        ws.column_dimensions[col].width = w
    ws.merge_cells("A1:H1")
    c = ws["A1"]
    c.value, c.fill, c.font = s["title"], F(navy), Font(bold=True, size=18, color="FFFFFF")
    c.alignment = Alignment(vertical="center", indent=1, wrap_text=True)
    ws.row_dimensions[1].height = 42
    ws.merge_cells("A2:H2")
    ws["A2"].value = f"{institution} · So‘rovnoma tahliliy hisoboti · RaqamEtika"
    ws["A2"].fill, ws["A2"].font = F(blue), Font(color="FFFFFF", italic=True)
    meta = [("Maqsad", s.get("goal") or "—"), ("Izoh", s.get("description") or "—"), ("Muallif", f"{s.get('created_by_name') or '—'} ({ROLE.get(s.get('creator_role'), s.get('creator_role') or '')})"),
            ("Tuzilgan", (s.get("created_at") or "")[:10]), ("Turi", "anonim" if anonymous else "ismli"), ("Holat", {"draft": "qoralama", "open": "ochiq", "closed": "yopilgan"}.get(s.get("status"), s.get("status")))]
    r = 4
    for a, b in meta:
        ws.cell(row=r, column=1, value=a).font = Font(bold=True, color=navy)
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=8)
        ws.cell(row=r, column=2, value=b).alignment = wrap
        ws.row_dimensions[r].height = 18 if len(str(b)) < 110 else 32
        r += 1
    r += 1
    kpis = [("Javoblar", rep["n"], "DBEAFE"), ("Auditoriya", rep["audience"], "E0E7FF"), ("Qamrov", f"{rep['coverage']}%" if rep["coverage"] is not None else "—", "DCFCE7"),
            ("Umumiy indeks", f"{rep['analysis']['index']}%" if rep["analysis"]["index"] is not None else "—", "FEF3C7"),
            ("Foydalilik", f"{rep['usefulness']}%" if rep["usefulness"] is not None else "—", "FCE7F3"),
            ("To‘liqlik", f"{rep['completeness']}%" if rep["completeness"] is not None else "—", "EDE9FE")]
    for i, (a, b, col) in enumerate(kpis, 1):
        x = ws.cell(row=r, column=i + 1 if i < 7 else i, value=b)
        x.font, x.fill, x.alignment, x.border = Font(bold=True, size=16, color=navy), F(col), Alignment(horizontal="center", vertical="center"), box
        y = ws.cell(row=r + 1, column=i + 1, value=a)
        y.font, y.fill, y.alignment, y.border = Font(size=9, color="5F6672"), F(col), Alignment(horizontal="center"), box
    ws.row_dimensions[r].height = 34
    r += 3
    ws.cell(row=r, column=1, value="Xulosalar").font = Font(bold=True, size=13, color=navy)
    r += 1
    for t in rep["conclusions"] or ["—"]:
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
        ws.cell(row=r, column=1, value="• " + t).alignment = wrap
        ws.row_dimensions[r].height = 15 * (1 + len(t) // 120)
        r += 1
    r += 1
    ws.cell(row=r, column=1, value="Tavsiyalar (chora-tadbirlar)").font = Font(bold=True, size=13, color=navy)
    r += 1
    for i, h in enumerate(["Yo‘nalish", "Ko‘rsatkich", "", "Baho, %", "Mas’ul", "Chora", "", ""], 1):
        x = ws.cell(row=r, column=i, value=h)
        x.fill, x.font = F(navy), Font(bold=True, color="FFFFFF")
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
    ws.merge_cells(start_row=r, start_column=6, end_row=r, end_column=8)
    r += 1
    for x in rep["recommendations"]:
        ws.cell(row=r, column=1, value=x["area"]).alignment = wrap
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
        ws.cell(row=r, column=2, value=x["item"]).alignment = wrap
        ws.cell(row=r, column=4, value=x["score"])
        ws.cell(row=r, column=5, value=x["who"]).alignment = wrap
        ws.merge_cells(start_row=r, start_column=6, end_row=r, end_column=8)
        ws.cell(row=r, column=6, value=x["action"]).alignment = wrap
        ws.row_dimensions[r].height = 15 * (1 + max(len(x["action"]) // 55, len(x["item"]) // 35))
        r += 1
    r += 1
    ws.cell(row=r, column=1, value=rep["formula"]).font = Font(italic=True, size=9, color="5F6672")

    # 2. Savollar
    ws2 = wb.create_sheet("Savollar")
    head(ws2, 1, ["№", "Bo‘lim", "Savol", "Turi", "Javoblar", "O‘rtacha", "Baho, %", "Daraja", "Taqsimot"], [5, 18, 55, 12, 10, 10, 10, 10, 70])
    for i, q in enumerate(rep["analysis"]["questions"], 1):
        if q["type"] == "matrix":
            dist = "; ".join(f"{x['text']}: {x['score']}%" for x in q.get("rows", []))
        elif q.get("counts"):
            dist = "; ".join(f"{o}: {c} ({p}%)" for o, c, p in zip(q["options"], q["counts"], q["pct"]))
        elif q["type"] == "number" and q.get("mean") is not None:
            dist = f"o‘rtacha {q['mean']}, mediana {q['median']}, min {q['min']}, max {q['max']}"
        elif q.get("texts") is not None:
            dist = f"{len(q['texts'])} ta yozma javob (Javoblar varag‘ida)"
        elif q.get("files") is not None:
            dist = f"{len(q['files'])} ta fayl"
        else:
            dist = ""
        ws2.append([i, q.get("section") or "", q["text"], TYPE_NAME.get(q["type"], q["type"]), q["n"], q.get("mean"), q.get("score"), "", dist])
        rr = ws2.max_row
        for cc in ws2[rr]:
            cc.alignment, cc.border = wrap, box
        if q.get("score") is not None:
            lvl(ws2.cell(row=rr, column=8), q.get("level"))
    if ws2.max_row > 1:
        ws2.conditional_formatting.add(f"G2:G{ws2.max_row}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=100, color="2563EB"))
    ws2.freeze_panes = "A2"

    # 3. Kesimlar
    ws3 = wb.create_sheet("Kesimlar")
    for col, w in zip("ABCDE", (34, 12, 12, 12, 40)):
        ws3.column_dimensions[col].width = w
    r = 1
    for d in rep["dims"]:
        ws3.cell(row=r, column=1, value=f"{d['title']} kesimi" + (f" (farq {d['gap']} ball)" if d["gap"] is not None else "")).font = Font(bold=True, size=12, color=navy)
        r += 1
        head(ws3, r, [d["title"], "Javoblar", "Indeks, %", "Daraja", "Izoh"])
        r += 1
        for x in d["rows"]:
            ws3.cell(row=r, column=1, value=x["label"]).border = box
            ws3.cell(row=r, column=2, value=x["n"]).border = box
            if x.get("hidden"):
                ws3.cell(row=r, column=5, value=f"yashirilgan: n < {rep['min_n']} (anonimlik)")
            else:
                ws3.cell(row=r, column=3, value=x.get("index")).border = box
                lvl(ws3.cell(row=r, column=4), x.get("level"))
            r += 1
        r += 1

    # 4. Javoblar
    ws4 = wb.create_sheet("Javoblar")
    cols = ([] if anonymous else ["F.I.Sh."]) + ["Rol", "Fakultet", "Yo‘nalish", "Kurs", "Guruh", "Jins", "Yosh", "Vaqt"] + [q["text"][:80] for q in questions]
    head(ws4, 1, cols, [26] * (0 if anonymous else 1) + [12, 20, 20, 6, 12, 8, 6, 17] + [24] * len(questions))
    for x in responses:
        row = ([] if anonymous else [x.get("name") or ""]) + [ROLE.get(x.get("role"), x.get("role") or ""), x.get("faculty") or "", x.get("direction") or "",
                                                             x.get("course") or "", x.get("group") or "", GENDER.get(x.get("gender"), ""),
                                                             x.get("age") or "", x.get("at") or ""]
        row += [_answer_text(q, x["answers"].get(str(q["id"]))) for q in questions]
        ws4.append(row)
    ws4.freeze_panes = "A2"

    # 5. SWOT
    if any(sw["matrix"][k] for k in "SWOT"):
        ws5 = wb.create_sheet("SWOT")
        names = {"S": "Kuchli tomonlar (S)", "W": "Zaif tomonlar (W)", "O": "Imkoniyatlar (O)", "T": "Xavflar (T)"}
        fills = {"S": "C6EFCE", "W": "FFC7CE", "O": "DDEBF7", "T": "FFEB9C"}
        head(ws5, 1, ["Kvadrant", "Omil", "Baho, %", "Turi"], [24, 80, 10, 10])
        for k in "SWOT":
            for x in sw["matrix"][k]:
                ws5.append([names[k], x["text"], x["score"], x["kind"]])
                ws5.cell(row=ws5.max_row, column=1).fill = F(fills[k])
        ws5.append([])
        for st in sw["strategies"]:
            ws5.append([st["code"], st["text"] + " Masalan: " + " + ".join(st["pair"])])
    if rep.get("diss"):
        DT.add_sheets(wb, rep["diss"], head, box, F)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()

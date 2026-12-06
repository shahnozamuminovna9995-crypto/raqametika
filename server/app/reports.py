"""Hisobot generatsiyasi moduli: Excel (XLSX) va CSV. Faqat agregatlangan, anonim ma’lumotlar."""
from __future__ import annotations

import csv
import io

from . import rei as R

PN = [p["name"] for p in R.PRINCIPLES]


def _f(v, nd=3):
    return None if v is None else round(v, nd)


def overview_rows(blocks: list[dict], lang: str = "uz") -> list[list]:
    from .i18n import REPORT
    T = REPORT[lang]
    rows = [T["cols"] + [f"I{k+1}" for k in range(5)]]
    for title, items in blocks:
        for g in items:
            name = T["blocks"].get(str(g["name"]), g["name"])
            if g.get("hidden"):
                rows.append([T["blocks"].get(title, title), name, "n<min", T["hidden"], "", "", "", "", "", ""])
            else:
                rows.append([T["blocks"].get(title, title), name, g["n"], _f(g["REI"]), T["levels"][g["level"]]] + [_f(x) for x in g["I"]])
    return rows


def to_csv(rows: list[list]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    for r in rows:
        w.writerow(["" if x is None else x for x in r])
    return ("﻿" + buf.getvalue()).encode("utf-8")


def to_xlsx(meta: dict, sheets: list[tuple[str, list[list]]]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Info"
    head = Font(bold=True, color="FFFFFF")
    fill = PatternFill("solid", fgColor="1E3A8A")
    ws["A1"] = meta.pop("_title", "RaqamEtika – raqamli etika tahliliy platformasi: hisobot")
    warn = meta.pop("_warn", None)
    info_last = meta.pop("_info_last", False)
    ws["A1"].font = Font(bold=True, size=14)
    r = 3
    for k, v in meta.items():
        ws.cell(r, 1, k).font = Font(bold=True)
        ws.cell(r, 2, v)
        r += 1
    if warn:
        ws.cell(r + 1, 1, warn).font = Font(bold=True, color="B45309")
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 70
    for name, rows in sheets:
        s = wb.create_sheet(name[:31])
        for i, row in enumerate(rows, 1):
            for j, v in enumerate(row, 1):
                c = s.cell(i, j, v)
                if i == 1:
                    c.font, c.fill = head, fill
                    c.alignment = Alignment(wrap_text=True, vertical="center")
        for j in range(1, max(len(x) for x in rows) + 1 if rows else 1):
            s.column_dimensions[get_column_letter(j)].width = 16 if j > 1 else 28
        s.freeze_panes = "A2"
    out = io.BytesIO()
    if info_last:
        wb.move_sheet(ws, offset=len(sheets))
        wb.active = 0
    wb.save(out)
    return out.getvalue()

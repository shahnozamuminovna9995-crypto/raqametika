"""Yuklab olinadigan hujjatlarni QR kod bilan tasdiqlash.

Har bir hujjat (Excel, PDF) chiqarilganda uning asosiy ma’lumotlari nusxasi va SHA-256 xeshi doc_verify jadvaliga
yoziladi. QR kodda tekshirish havolasi bor: «…/#/tekshir?k=KOD&d=…». Havola ochilganda platforma bazadagi asl yozuvni
ko‘rsatadi – hujjatdagi raqamlar unga mos kelmasa, hujjat o‘zgartirilgan (soxta) bo‘ladi. «d» – qisqa xulosa:
brauzer versiyasida (ma’lumotlar har qurilmada alohida) boshqa telefon bilan skanerlanganda ham asosiy raqamlar ko‘rinadi."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import secrets

from . import qr
from .db import now

ALPH = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
KINDS = {"survey": "So‘rovnoma natijalari", "test_results": "Fan testi natijalari", "qaydnoma": "Qaydnoma",
         "test_stats": "Fan testlari statistikasi", "attempt": "Talabaning test natijasi", "report": "Tahliliy hisobot",
         "appeals": "Murojaatlar hisoboti"}


def _code() -> str:
    return "".join(secrets.choice(ALPH) for _ in range(12))


def _hash(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def issue(con, user, kind: str, ref, title: str, summary: list, head: list | None = None, rows: list | None = None) -> dict:
    """summary – [[nomi, qiymati], …]; head/rows – hujjatdagi asosiy jadval (2000 qatorgacha)."""
    payload = {"summary": [[str(a), b] for a, b in summary]}
    if head and rows is not None:
        payload["head"] = [str(h) for h in head]
        payload["rows"] = [[("" if v is None else v) for v in r] for r in rows[:2000]]
    rec = {"code": _code(), "kind": kind, "ref": str(ref) if ref is not None else None, "title": title[:300],
           "issuer": (user["full_name"] or user["login"]) if user else None, "issuer_role": user["role"] if user else None,
           "created_at": now(), "payload": payload, "hash": _hash(payload)}
    con.execute("INSERT INTO doc_verify(code,kind,ref,title,issuer,issuer_role,created_at,payload,hash) VALUES(?,?,?,?,?,?,?,?,?)",
                (rec["code"], kind, rec["ref"], rec["title"], rec["issuer"], rec["issuer_role"], rec["created_at"],
                 json.dumps(payload, ensure_ascii=False), rec["hash"]))
    con.commit()
    return rec


def get(con, code: str) -> dict | None:
    r = con.execute("SELECT * FROM doc_verify WHERE code=?", (re.sub(r"[^A-Z0-9]", "", (code or "").upper())[:20],)).fetchone()
    if not r:
        return None
    d = dict(r)
    d["payload"] = json.loads(d["payload"])
    d["intact"] = _hash(d["payload"]) == d["hash"]
    return d


def compact(rec: dict) -> str:
    """QR ichidagi qisqa xulosa (base64url JSON): nom, sana, chiqargan, 5 ta asosiy ko‘rsatkich, xesh boshi."""
    s = {"t": rec["title"][:90], "k": rec["kind"], "a": rec["created_at"][:16], "i": (rec.get("issuer") or "")[:40],
         "s": [[a[:28], (str(b)[:24] if b is not None else "")] for a, b in rec["payload"]["summary"][:5]], "h": rec["hash"][:16]}
    return base64.urlsafe_b64encode(json.dumps(s, ensure_ascii=False, separators=(",", ":")).encode()).decode().rstrip("=")


def clean_base(base: str | None) -> str:
    base = (base or "").strip()
    if not re.match(r"^https?://[^\s#\"'<>]{3,200}$", base):
        return ""
    return base


def url(rec: dict, base: str) -> str:
    return f"{clean_base(base) or '/'}#/tekshir?k={rec['code']}&d={compact(rec)}"


def qr_info(rec: dict, base: str) -> dict:
    u = url(rec, base)
    return {"code": rec["code"], "url": u, "matrix": qr.matrix(u, "M"), "created_at": rec["created_at"], "hash": rec["hash"],
            "title": rec["title"], "issuer": rec.get("issuer")}


def stamp_xlsx(data: bytes, rec: dict, base: str) -> bytes:
    """Excel faylning oxiriga «QR tekshiruv» varag‘ini qo‘shadi: QR kod (katakchalar bilan chizilgan), kod, sana, xesh."""
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = load_workbook(io.BytesIO(data))
    first = wb.worksheets[0]
    r0 = first.max_row + 2
    first.cell(row=r0, column=1, value=f"Hujjat haqiqiyligini tekshirish: kod {rec['code']} – «QR tekshiruv» varag‘idagi QR kodni skanerlang.")
    first.cell(row=r0, column=1).font = Font(italic=True, color="1F4E79")
    ws = wb.create_sheet("QR tekshiruv")
    ws.sheet_view.showGridLines = False
    u = url(rec, base)
    m = qr.matrix(u, "M")
    n = len(m)
    navy, black = PatternFill("solid", fgColor="0B1F4B"), PatternFill("solid", fgColor="000000")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(n + 2, 30))
    c = ws.cell(row=1, column=1, value="Hujjatni tekshirish (QR)")
    c.font, c.fill, c.alignment = Font(bold=True, size=16, color="FFFFFF"), navy, Alignment(vertical="center", indent=1)
    ws.row_dimensions[1].height = 30
    info = [("Hujjat", rec["title"]), ("Turi", KINDS.get(rec["kind"], rec["kind"])), ("Tekshirish kodi", rec["code"]),
            ("Chiqarilgan sana (UTC)", rec["created_at"][:19].replace("T", " ")), ("Chiqargan", rec.get("issuer") or "—"),
            ("SHA-256 xesh", rec["hash"])]
    for i, (a, b) in enumerate(info, 3):
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=12)
        ws.merge_cells(start_row=i, start_column=13, end_row=i, end_column=max(n + 2, 30))
        ws.cell(row=i, column=1, value=a).font = Font(bold=True, color="1F4E79")
        ws.cell(row=i, column=13, value=b)
    top = len(info) + 4
    for col in range(1, n + 3):
        ws.column_dimensions[get_column_letter(col)].width = 2.2
    for y in range(n + 2):
        ws.row_dimensions[top + y].height = 12.5
    for y, row in enumerate(m):
        for x, v in enumerate(row):
            if v:
                ws.cell(row=top + 1 + y, column=2 + x).fill = black
    foot = top + n + 3
    ws.merge_cells(start_row=foot, start_column=1, end_row=foot + 2, end_column=max(n + 2, 30))
    t = ws.cell(row=foot, column=1, value="Telefon kamerasi bilan skanerlang: ochilgan sahifada shu hujjatning platformadagi asl ma’lumotlari va "
                                          "chiqarilgan sanasi ko‘rinadi. Raqamlar mos kelmasa, hujjat o‘zgartirilgan (soxta) hisoblanadi.")
    t.alignment = Alignment(wrap_text=True, vertical="top")
    t.font = Font(italic=True, color="5F6672")
    ws.cell(row=foot + 4, column=1, value=u).font = Font(size=8, color="5F6672")
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()

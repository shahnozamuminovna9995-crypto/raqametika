"""Ma’lumot qabul qilish moduli: CSV / XLSX import (LMS – Moodle, HEMIS eksporti) va API.

T1/T3: faqat 3.2.2-jadvaldagi indikatorlar qabul qilinadi, qolgan ustunlar e’tiborsiz qoldiriladi
(ism-familiya, yozishmalar matni va h.k. bazaga yozilmaydi).
T4: talaba raqami darhol psevdonimga aylantiriladi, asl raqam saqlanmaydi.
"""
from __future__ import annotations

import csv
import io
import re

from . import rei as R
from .db import now
from .security import pseudonym

ID_ALIASES = ["id", "talaba_id", "student_id", "id raqami", "idnumber", "id number", "username", "foydalanuvchi", "talaba"]
GROUP_ALIASES = ["guruh", "group", "guruh nomi", "groups", "akademik guruh"]
FAC_ALIASES = ["fakultet", "faculty", "department", "bo‘lim", "bo'lim"]
CONSENT_ALIASES = ["rozilik", "consent", "roziligi"]
COURSE_ALIASES = ["kurs", "course", "bosqich"]
DIR_ALIASES = ["yo‘nalish", "yonalish", "yo'nalish", "direction", "mutaxassislik"]

MAX_BYTES = 10 * 1024 * 1024


def _norm(h: str) -> str:
    return re.sub(r"\s+", " ", str(h or "").strip().lower().replace("ʻ", "‘").replace("'", "‘"))


def read_table(filename: str, data: bytes) -> tuple[list[str], list[list[str]]]:
    if len(data) > MAX_BYTES:
        raise ValueError("Fayl hajmi 10 MB dan oshmasligi kerak")
    if filename.lower().endswith((".xlsx", ".xlsm")):
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        ws = wb.worksheets[0]
        rows = [["" if c is None else str(c) for c in r] for r in ws.iter_rows(values_only=True)]
        rows = [r for r in rows if any(x.strip() for x in r)]
    else:
        text = None
        for enc in ("utf-8-sig", "cp1251", "latin-1"):
            try:
                text = data.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        sample = text[:4096]
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        rows = [r for r in csv.reader(io.StringIO(text), dialect) if any(x.strip() for x in r)]
    if len(rows) < 2:
        raise ValueError("Faylda sarlavha va kamida bitta qator bo‘lishi kerak")
    return [str(h).strip() for h in rows[0]], rows[1:]


def guess_mapping(headers: list[str]) -> dict[str, str | None]:
    """Platforma maydoni -> fayl ustuni (avtomatik moslashtirish)."""
    nh = {_norm(h): h for h in headers}
    m: dict[str, str | None] = {}

    def find(aliases):
        for a in aliases:
            if _norm(a) in nh:
                return nh[_norm(a)]
        return None
    m["id"] = find(ID_ALIASES)
    m["guruh"] = find(GROUP_ALIASES)
    m["fakultet"] = find(FAC_ALIASES)
    m["rozilik"] = find(CONSENT_ALIASES)
    m["kurs"] = find(COURSE_ALIASES)
    m["yonalish"] = find(DIR_ALIASES)
    for i in R.INDICATORS:
        m[i.code] = nh.get(i.code)
    return m


def _num(s):
    if s is None:
        return None
    s = str(s).strip().replace(",", ".").replace("%", "")
    if s == "" or s.lower() in ("na", "n/a", "-", "—"):
        return None
    return float(s)


def _bool(s):
    s = str(s or "").strip().lower()
    if s in ("1", "ha", "yes", "true", "bor", "rozi", "1.0"):
        return True
    if s in ("0", "yo‘q", "yo'q", "yoq", "no", "false", "0.0"):
        return False
    return None


def get_or_create(con, table, name, extra=None):
    r = con.execute(f"SELECT id FROM {table} WHERE name=?", (name,)).fetchone()
    if r:
        return r["id"]
    cols = {"name": name, **(extra or {})}
    cur = con.execute(f"INSERT INTO {table}({','.join(cols)}) VALUES({','.join('?' * len(cols))})", tuple(cols.values()))
    return cur.lastrowid


def ensure_student(con, external_id: str, group_id: int | None) -> int:
    ps = pseudonym(con, external_id)
    r = con.execute("SELECT id, group_id FROM students WHERE pseudonym=?", (ps,)).fetchone()
    if r:
        if group_id and r["group_id"] != group_id:
            con.execute("UPDATE students SET group_id=? WHERE id=?", (group_id, r["id"]))
        return r["id"]
    return con.execute("INSERT INTO students(pseudonym,group_id,created_at) VALUES(?,?,?)",
                       (ps, group_id, now())).lastrowid


def apply_import_consent(con, sid: int, given: bool, version: str):
    """Import qilingan rozilik faqat talaba platformada o‘zi qaror bildirmagan bo‘lsa qo‘llanadi
    (talabaning platformadagi qarori ustun – T2)."""
    own = con.execute("SELECT 1 FROM consents WHERE student_id=? AND source='platforma' LIMIT 1", (sid,)).fetchone()
    if own:
        return
    cur = con.execute("SELECT given FROM consents WHERE student_id=? ORDER BY id DESC LIMIT 1", (sid,)).fetchone()
    if cur is None or bool(cur["given"]) != given:
        con.execute("INSERT INTO consents(student_id,given,version,source,created_at) VALUES(?,?,?,?,?)",
                    (sid, int(given), version, "import", now()))


def run_import(con, headers, rows, mapping: dict, period_id: int, consent_version: str, dry_run=False) -> dict:
    hidx = {h: i for i, h in enumerate(headers)}
    if not mapping.get("id") or mapping["id"] not in hidx:
        raise ValueError("Talaba identifikatori ustuni tanlanmagan")
    ind_cols = {code: hidx[c] for code, c in mapping.items()
                if code in R.IND_BY_CODE and c and c in hidx}
    if not ind_cols:
        raise ValueError("Kamida bitta indikator ustuni tanlanishi kerak")

    def col(name, row):
        c = mapping.get(name)
        if c and c in hidx and hidx[c] < len(row):
            return str(row[hidx[c]]).strip()
        return None

    ok, errors, values = 0, [], 0
    for n, row in enumerate(rows, start=2):
        try:
            ext = col("id", row)
            if not ext:
                raise ValueError("identifikator bo‘sh")
            vals = {}
            for code, ci in ind_cols.items():
                v = _num(row[ci]) if ci < len(row) else None
                if v is None:
                    continue
                ind = R.IND_BY_CODE[code]
                if not (ind.vmin <= v <= ind.vmax):
                    raise ValueError(f"{code}={v} ruxsat etilgan oraliqdan tashqarida [{ind.vmin:g}; {ind.vmax:g}]")
                vals[code] = v
            consent = _bool(col("rozilik", row)) if mapping.get("rozilik") else None
            if dry_run:
                ok += 1
                values += len(vals)
                continue
            gid = None
            gname = col("guruh", row)
            if gname:
                fname = col("fakultet", row)
                fid = get_or_create(con, "faculties", fname) if fname else None
                extra = {"faculty_id": fid}
                kurs = col("kurs", row)
                if kurs and kurs.strip().isdigit():
                    extra["course"] = int(kurs)
                yo = col("yonalish", row)
                if yo:
                    extra["direction"] = yo
                gid = get_or_create(con, "groups_", gname, extra)
                if fid:
                    con.execute("UPDATE groups_ SET faculty_id=COALESCE(faculty_id, ?) WHERE id=?", (fid, gid))
            sid = ensure_student(con, ext, gid)
            if consent is not None:
                apply_import_consent(con, sid, consent, consent_version)
            for code, v in vals.items():
                con.execute("""INSERT INTO measurements(student_id,period_id,indicator,value,origin,created_at)
                    VALUES(?,?,?,?,?,?) ON CONFLICT(student_id,period_id,indicator)
                    DO UPDATE SET value=excluded.value, origin=excluded.origin, created_at=excluded.created_at""",
                            (sid, period_id, code, v, "import", now()))
                values += 1
            ok += 1
        except (ValueError, IndexError) as e:
            errors.append({"row": n, "error": str(e)})
    if not dry_run:
        con.commit()
    return {"rows_total": len(rows), "rows_ok": ok, "rows_err": len(errors), "values": values,
            "errors": errors[:100], "ignored_columns": [h for h in headers if h not in set(mapping.values())]}


def template_csv() -> str:
    cols = ["id", "guruh", "fakultet", "kurs", "rozilik"] + [i.code for i in R.INDICATORS]
    ex = ["U2024001", "AT-21", "Axborot texnologiyalari", "2", "1",
          "80", "4", "1", "75", "4.3", "0.9", "70", "3.7", "0.6", "85", "4.5", "0", "65", "3.2"]
    return ",".join(cols) + "\n" + ",".join(ex) + "\n"

"""Fan testlari: savollar bankini fayldan o‘qish, tasodifiy variant tuzish va avtomatik baholash.

Qo‘llab-quvvatlanadigan fayllar:
  * .xlsx / .csv – ustunlar: savol | A | B | C | D | (E, F) | to‘g‘ri javob (harf, raqam yoki matn);
    yoki HEMIS jadvali: savol | to‘g‘ri javob | muqobil 1 | muqobil 2 | …
  * .txt / .docx – HEMIS formati: savollar «++++» bilan, variantlar «====» bilan ajratiladi,
    to‘g‘ri variant oldiga «#» qo‘yiladi;
    yoki oddiy format: «1. Savol» qatoridan keyin «A) …» variantlar, to‘g‘ri variant oldida «*» yoki «+».
"""
from __future__ import annotations

import io
import random
import re
import zipfile
from xml.etree import ElementTree as ET

MAX_BYTES = 10 * 1024 * 1024
MAX_OPTIONS = 8
LETTERS = "ABCDEFGH"


def _norm(s: str) -> str:
    return re.sub(r"[^a-zа-я0-9]", "", s.lower().replace("‘", "").replace("'", "").replace("’", "").replace("ʻ", ""))


# --------------------------------------------------------------- matnli formatlar
def _docx_lines(data: bytes) -> list[str]:
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    lines = []
    for p in root.iter(ns + "p"):
        txt = "".join((n.text or "") if n.tag == ns + "t" else "\t" if n.tag == ns + "tab" else "\n" if n.tag == ns + "br" else ""
                      for n in p.iter() if n.tag in (ns + "t", ns + "tab", ns + "br"))
        lines.extend(txt.split("\n"))
    return lines


def _decode(data: bytes) -> str:
    for enc in ("utf-8-sig", "cp1251", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


_OPT = re.compile(r"^\s*([*+#])?\s*([A-Ha-hА-Еа-е])\s*[\)\.]\s*(.*)$")
_QNUM = re.compile(r"^\s*(\d{1,4})\s*[\.\)]\s*(.+)$")
_CYR = dict(zip("АБВГДЕабвгде", "ABCDEFabcdef"))


def parse_text(lines: list[str]) -> tuple[list[dict], list[str]]:
    text = "\n".join(lines)
    if "++++" in text or "====" in text:
        return _parse_hemis(text)
    return _parse_simple(lines)


def _parse_hemis(text: str) -> tuple[list[dict], list[str]]:
    out, errs = [], []
    blocks = [b for b in re.split(r"^\s*\+{4,}\s*$", text, flags=re.M) if b.strip()]
    for n, b in enumerate(blocks, 1):
        parts = [p.strip() for p in re.split(r"^\s*={4,}\s*$", b, flags=re.M)]
        parts = [p for p in parts if p]
        if len(parts) < 3:
            errs.append(f"{n}-savol: kamida 2 ta variant kerak")
            continue
        q, opts, correct = parts[0], [], None
        for o in parts[1:]:
            if o.startswith("#"):
                if correct is not None:
                    errs.append(f"{n}-savol: bir nechta to‘g‘ri javob belgilangan (#)")
                correct = len(opts)
                o = o[1:].strip()
            opts.append(o)
        if q.startswith("#"):
            q = q[1:].strip()
        if correct is None:
            errs.append(f"{n}-savol: to‘g‘ri javob «#» bilan belgilanmagan")
            continue
        out.append({"text": q, "options": opts[:MAX_OPTIONS], "correct": correct})
    return out, errs


def _parse_simple(lines: list[str]) -> tuple[list[dict], list[str]]:
    out, errs, cur = [], [], None

    def flush():
        if not cur:
            return
        n = len(out) + len(errs) + 1
        if len(cur["options"]) < 2:
            errs.append(f"{n}-savol: kamida 2 ta variant kerak")
        elif cur["correct"] is None:
            errs.append(f"{n}-savol: to‘g‘ri javob belgilanmagan («*» yoki «+»)")
        else:
            out.append({"text": cur["text"].strip(), "options": cur["options"][:MAX_OPTIONS], "correct": cur["correct"]})

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        m = _OPT.match(line)
        if m and cur is not None and (m.group(1) or len(m.group(3)) > 0):
            if m.group(1):
                cur["correct"] = len(cur["options"])
            cur["options"].append(m.group(3).strip())
            continue
        m = re.match(r"^\s*(?:javob|to.?g.?ri javob|ответ|answer)\s*[:\-]\s*([A-Ha-hА-Еа-е])\s*$", line, re.I)
        if m and cur is not None:
            k = LETTERS.find(_CYR.get(m.group(1), m.group(1)).upper())
            if 0 <= k < len(cur["options"]):
                cur["correct"] = k
            continue
        q = _QNUM.match(line)
        if q or cur is None or cur["options"]:
            flush()
            cur = {"text": q.group(2) if q else line, "options": [], "correct": None}
        else:
            cur["text"] += " " + line
    flush()
    return out, errs


# --------------------------------------------------------------- jadvallar
def parse_table(rows: list[list[str]]) -> tuple[list[dict], list[str]]:
    rows = [[("" if c is None else str(c)).strip() for c in r] for r in rows]
    rows = [r for r in rows if any(r)]
    if not rows:
        return [], ["Fayl bo‘sh"]
    head = [_norm(h) for h in rows[0]]
    ans_keys = ("togrijavob", "togri", "javob", "correct", "answer", "правильныйответ", "ответ", "kalit", "key")
    q_keys = ("savol", "question", "вопрос", "savolmatni", "topshiriq")
    has_head = any(h in q_keys for h in head) or any(h in ans_keys for h in head)
    body = rows[1:] if has_head else rows
    qi = next((i for i, h in enumerate(head) if h in q_keys), 0) if has_head else 0
    ai = next((i for i, h in enumerate(head) if h in ans_keys), None) if has_head else None
    out, errs = [], []
    # HEMIS jadvali: savoldan keyingi ustun – to‘g‘ri javob matni, qolganlari muqobil variantlar
    hemis = ai is not None and ai == qi + 1 and not all(re.fullmatch(r"[A-Ha-h1-8]?", (r[ai] if ai < len(r) else "")) for r in body[:20])
    for n, r in enumerate(body, 2 if has_head else 1):
        q = r[qi] if qi < len(r) else ""
        if not q:
            continue
        if hemis:
            opts = [r[ai]] + [x for i, x in enumerate(r) if i not in (qi, ai) and x]
            correct = 0
        else:
            opt_idx = [i for i in range(len(r)) if i not in (qi, ai)]
            if ai is None and len(r) >= 4:  # sarlavhasiz: oxirgi ustun – javob
                ai_local, opt_idx = len(r) - 1, opt_idx[:-1]
            else:
                ai_local = ai
            opts = [r[i] for i in opt_idx if r[i]]
            key = (r[ai_local] if ai_local is not None and ai_local < len(r) else "").strip()
            correct = None
            k = _CYR.get(key, key).upper()
            if len(k) == 1 and k in LETTERS and LETTERS.index(k) < len(opts):
                correct = LETTERS.index(k)
            elif key.isdigit() and 1 <= int(key) <= len(opts):
                correct = int(key) - 1
            elif key in opts:
                correct = opts.index(key)
        if len(opts) < 2:
            errs.append(f"{n}-qator: kamida 2 ta variant kerak")
            continue
        if correct is None:
            errs.append(f"{n}-qator: to‘g‘ri javob aniqlanmadi")
            continue
        out.append({"text": q, "options": opts[:MAX_OPTIONS], "correct": correct})
    return out, errs


def parse_file(filename: str, data: bytes) -> tuple[list[dict], list[str]]:
    if len(data) > MAX_BYTES:
        raise ValueError("Fayl hajmi 10 MB dan oshmasligi kerak")
    fn = filename.lower()
    if fn.endswith((".xlsx", ".xlsm")):
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        return parse_table([list(r) for r in wb.worksheets[0].iter_rows(values_only=True)])
    if fn.endswith(".docx"):
        return parse_text(_docx_lines(data))
    if fn.endswith(".csv"):
        import csv
        text = _decode(data)
        try:
            dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        return parse_table(list(csv.reader(io.StringIO(text), dialect)))
    if fn.endswith(".txt"):
        return parse_text(_decode(data).splitlines())
    raise ValueError("Fayl turi qo‘llab-quvvatlanmaydi: .xlsx, .csv, .docx yoki .txt yuklang")


def clean_question(text: str, options: list[str], correct: int) -> dict:
    text = (text or "").strip()
    opts = [o.strip() for o in options if o and o.strip()]
    if len(text) < 2:
        raise ValueError("Savol matni bo‘sh")
    if not 2 <= len(opts) <= MAX_OPTIONS:
        raise ValueError("Variantlar soni 2 dan 8 gacha bo‘lishi kerak")
    if not 0 <= correct < len(opts):
        raise ValueError("To‘g‘ri javobni belgilang")
    return {"text": text[:4000], "options": [o[:1000] for o in opts], "correct": correct}


# --------------------------------------------------------------- variant va baho
def make_variant(question_ids: list[int], n_options: dict[int, int], k: int, rng=None) -> list[dict]:
    """Bankdan k ta tasodifiy savol; har bir savolda variantlar tartibi ham aralashtiriladi."""
    rng = rng or random.SystemRandom()
    chosen = rng.sample(question_ids, min(k, len(question_ids)))
    items = []
    for q in chosen:
        perm = list(range(n_options[q]))
        rng.shuffle(perm)
        items.append({"q": q, "perm": perm})
    return items


def grade(items: list[dict], answers: list, correct_of: dict[int, int]) -> int:
    """answers[i] – talaba ko‘rgan tartibdagi variant raqami (yoki None)."""
    ok = 0
    for i, it in enumerate(items):
        a = answers[i] if i < len(answers) else None
        if isinstance(a, int) and 0 <= a < len(it["perm"]) and it["perm"][a] == correct_of.get(it["q"]):
            ok += 1
    return ok


def mark(score_pct: float) -> int:
    """O‘zbekistondagi 5 ballik baho: 86–100 → 5, 71–85 → 4, 56–70 → 3, aks holda 2."""
    return 5 if score_pct >= 86 else 4 if score_pct >= 71 else 3 if score_pct >= 56 else 2

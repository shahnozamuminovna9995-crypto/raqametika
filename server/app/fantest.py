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
    mt = "{http://schemas.openxmlformats.org/officeDocument/2006/math}t"  # formulalar (OMML) matni
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    lines = []
    for p in root.iter(ns + "p"):
        txt = "".join((n.text or "") if n.tag in (ns + "t", mt) else "\t" if n.tag == ns + "tab" else "\n" if n.tag == ns + "br" else ""
                      for n in p.iter() if n.tag in (ns + "t", mt, ns + "tab", ns + "br"))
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


# --------------------------------------------------------------- savol turlari va qiyinlik
QTYPES = ("single", "multi", "text")
MAX_IMAGE = 700_000  # data:image/...;base64 (≈ 500 KB rasm)
_DIFF = {"oson": 1, "easy": 1, "легкий": 1, "лёгкий": 1, "1": 1, "orta": 2, "medium": 2, "средний": 2, "2": 2,
         "qiyin": 3, "hard": 3, "сложный": 3, "3": 3}
_DIFF_TAG = re.compile(r"\s*\[\s*(oson|o\W?rta|qiyin|easy|medium|hard|л[её]гкий|средний|сложный|[123])\s*\]\s*", re.I)


def parse_difficulty(v) -> int | None:
    k = re.sub(r"\W", "", str(v or "").strip().lower())
    return _DIFF.get(k)


def split_difficulty(text: str) -> tuple[str, int | None]:
    """«Savol matni [qiyin]» → («Savol matni», 3)."""
    m = _DIFF_TAG.search(text or "")
    if not m:
        return text, None
    return (text[:m.start()] + " " + text[m.end():]).strip(), parse_difficulty(m.group(1))


def letter_keys(key: str, n: int) -> list[int] | None:
    """«B», «2», «A, C», «1;3» → variant indekslari; aniqlanmasa None."""
    parts = [p.strip() for p in re.split(r"[,;\s]+", (key or "").strip()) if p.strip()]
    if not parts:
        return None
    out = []
    for p in parts:
        k = _CYR.get(p, p).upper()
        if len(k) == 1 and k in LETTERS and LETTERS.index(k) < n:
            out.append(LETTERS.index(k))
        elif p.isdigit() and 1 <= int(p) <= n:
            out.append(int(p) - 1)
        else:
            return None
    return sorted(set(out))


def _mk(text, options, marks, difficulty=None, qtype=None, answers=None) -> dict:
    qtype = qtype or ("multi" if len(marks) > 1 else "single")
    d = {"text": text, "options": options, "correct": marks[0] if marks else 0, "qtype": qtype, "difficulty": difficulty}
    if qtype == "multi":
        d["corrects"] = marks
    if qtype == "text":
        d["answers"] = answers or []
    return d


def norm_answer(s: str) -> str:
    """Qisqa javoblarni solishtirish: kichik harf, apostroflar bir xil, ortiqcha bo‘shliq va tinish belgilari olib tashlanadi."""
    s = str(s or "").lower().replace("ё", "е")
    for a in "‘’ʻʼ`´":
        s = s.replace(a, "'")
    s = re.sub(r"[^\w'+\-.,/ ]", " ", s)
    return re.sub(r"\s+", " ", s).strip(" .,")


def valid_image(img: str | None) -> str | None:
    if not img:
        return None
    if len(img) > MAX_IMAGE or not re.match(r"^data:image/(png|jpeg|gif|webp);base64,[A-Za-z0-9+/=\s]+$", img):
        raise ValueError("Rasm PNG, JPG, GIF yoki WEBP bo‘lishi va 500 KB dan oshmasligi kerak")
    return img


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
        q, opts, marks = parts[0], [], []
        for o in parts[1:]:
            if o.startswith("#"):
                marks.append(len(opts))
                o = o[1:].strip()
            opts.append(o)
        if q.startswith("#"):
            q = q[1:].strip()
        if not marks:
            errs.append(f"{n}-savol: to‘g‘ri javob «#» bilan belgilanmagan")
            continue
        q, diff = split_difficulty(q)
        out.append(_mk(q, opts[:MAX_OPTIONS], [m for m in marks if m < MAX_OPTIONS] or [0], diff))
    return out, errs


def _parse_simple(lines: list[str]) -> tuple[list[dict], list[str]]:
    out, errs, cur = [], [], None

    def flush():
        if not cur:
            return
        n = len(out) + len(errs) + 1
        text, diff = split_difficulty(cur["text"].strip())
        if not cur["options"] and cur["texts"]:  # qisqa javobli (matnli) savol
            out.append(_mk(text, [], [], diff, qtype="text", answers=cur["texts"]))
        elif len(cur["options"]) < 2:
            errs.append(f"{n}-savol: kamida 2 ta variant kerak")
        elif not cur["marks"]:
            errs.append(f"{n}-savol: to‘g‘ri javob belgilanmagan («*» yoki «+»)")
        else:
            out.append(_mk(text, cur["options"][:MAX_OPTIONS], [m for m in cur["marks"] if m < MAX_OPTIONS] or [0], diff))

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        m = _OPT.match(line)
        if m and cur is not None and (m.group(1) or len(m.group(3)) > 0):
            if m.group(1):
                cur["marks"].append(len(cur["options"]))
            cur["options"].append(m.group(3).strip())
            continue
        m = re.match(r"^\s*(?:javob|to.?g.?ri javob|ответ|answer)\s*[:\-]\s*(.+?)\s*$", line, re.I)
        if m and cur is not None:
            keys = letter_keys(m.group(1), len(cur["options"])) if cur["options"] else None
            if keys:
                cur["marks"] = keys
            elif not cur["options"]:
                cur["texts"] = [x.strip() for x in re.split(r"[|;]", m.group(1)) if x.strip()]
            continue
        q = _QNUM.match(line)
        if q or cur is None or cur["options"] or cur["texts"]:
            flush()
            cur = {"text": q.group(2) if q else line, "options": [], "marks": [], "texts": []}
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
    type_keys = ("turi", "savolturi", "type", "тип", "типвопроса")
    diff_keys = ("qiyinlik", "qiyinligi", "daraja", "difficulty", "сложность")
    has_head = any(h in q_keys for h in head) or any(h in ans_keys for h in head)
    body = rows[1:] if has_head else rows
    qi = next((i for i, h in enumerate(head) if h in q_keys), 0) if has_head else 0
    ai = next((i for i, h in enumerate(head) if h in ans_keys), None) if has_head else None
    ti = next((i for i, h in enumerate(head) if h in type_keys), None) if has_head else None
    di = next((i for i, h in enumerate(head) if h in diff_keys), None) if has_head else None
    extra = {i for i in (ti, di) if i is not None}
    if extra:
        rows = [[c for i, c in enumerate(r) if i not in extra] for r in rows]
        meta = [(r[ti] if ti is not None and ti < len(r) else "", r[di] if di is not None and di < len(r) else "") for r in body]
        shift = lambda i: None if i is None else i - sum(1 for e in extra if e < i)
        qi, ai = shift(qi), shift(ai)
        body = rows[1:]
    else:
        meta = [("", "")] * len(body)
    out, errs = [], []
    # HEMIS jadvali: savoldan keyingi ustun – to‘g‘ri javob matni, qolganlari muqobil variantlar
    hemis = ai is not None and ai == qi + 1 and not all(re.fullmatch(r"[A-Ha-h1-8]?", (r[ai] if ai < len(r) else "")) for r in body[:20])
    for n, (r, (rtype, rdiff)) in enumerate(zip(body, meta), 2 if has_head else 1):
        q = r[qi] if qi < len(r) else ""
        if not q:
            continue
        q, diff = split_difficulty(q)
        diff = parse_difficulty(rdiff) or diff
        if _norm(rtype) in ("matn", "matnli", "qisqa", "qisqajavob", "text", "short", "текст", "краткий"):
            key = r[ai] if ai is not None and ai < len(r) else ""
            texts = [x.strip() for x in re.split(r"[|;]", key) if x.strip()]
            if not texts:
                errs.append(f"{n}-qator: qisqa javobli savol uchun to‘g‘ri javob matni kerak")
                continue
            out.append(_mk(q, [], [], diff, qtype="text", answers=texts))
            continue
        marks = None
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
            if key in opts:
                correct = opts.index(key)
            else:
                marks = letter_keys(key, len(opts))
                correct = marks[0] if marks else None
        if len(opts) < 2:
            errs.append(f"{n}-qator: kamida 2 ta variant kerak")
            continue
        if correct is None:
            errs.append(f"{n}-qator: to‘g‘ri javob aniqlanmadi")
            continue
        out.append(_mk(q, opts[:MAX_OPTIONS], [m for m in (marks or [correct]) if m < MAX_OPTIONS] or [0], diff))
    return out, errs


def _has_text(s) -> bool:
    return bool(re.search(r"\w", str(s or "")))


def _check_empty(res: tuple[list[dict], list[str]]) -> tuple[list[dict], list[str]]:
    """Matni yo‘q savollarni (faqat «—», «-», «…» yoki rasm/formula bo‘lib, matn o‘qilmagan) bankka qo‘shmaslik."""
    qs, errs = res
    out = []
    for n, q in enumerate(qs, 1):
        if not _has_text(q["text"]):
            errs.append(f"{n}-savol: savol matni o‘qilmadi (bo‘sh yoki faqat rasm/formula)")
        elif q["options"] and sum(_has_text(o) for o in q["options"]) < 2:
            errs.append(f"{n}-savol: javob variantlari matni o‘qilmadi (bo‘sh yoki faqat rasm/formula)")
        else:
            out.append(q)
    return out, errs


def parse_file(filename: str, data: bytes) -> tuple[list[dict], list[str]]:
    return _check_empty(_parse_file(filename, data))


def _parse_file(filename: str, data: bytes) -> tuple[list[dict], list[str]]:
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


def clean_question(text: str, options: list[str], correct: int = 0, qtype: str = "single", corrects=None,
                   answers=None, difficulty=None, image=None) -> dict:
    text = (text or "").strip()
    qtype = qtype if qtype in QTYPES else "single"
    if len(text) < 2:
        raise ValueError("Savol matni bo‘sh")
    d = {"text": text[:4000], "qtype": qtype, "image": valid_image(image),
         "difficulty": difficulty if difficulty in (1, 2, 3) else None}
    if qtype == "text":
        ans = [str(a).strip()[:300] for a in (answers or []) if str(a).strip()][:20]
        if not ans:
            raise ValueError("Qisqa javobli savol uchun kamida bitta to‘g‘ri javob yozing")
        return {**d, "options": [], "correct": 0, "answers": ans}
    opts = [o.strip() for o in options if o and o.strip()]
    if not 2 <= len(opts) <= MAX_OPTIONS:
        raise ValueError("Variantlar soni 2 dan 8 gacha bo‘lishi kerak")
    if qtype == "multi":
        cs = sorted({c for c in (corrects or []) if isinstance(c, int) and 0 <= c < len(opts)})
        if not cs:
            raise ValueError("To‘g‘ri javobni belgilang")
        return {**d, "options": [o[:1000] for o in opts], "correct": cs[0], "corrects": cs}
    if not 0 <= correct < len(opts):
        raise ValueError("To‘g‘ri javobni belgilang")
    return {**d, "options": [o[:1000] for o in opts], "correct": correct}


# --------------------------------------------------------------- variant va baho
def make_variant(question_ids: list[int], n_options: dict[int, int], k: int, rng=None,
                 difficulty: dict[int, int | None] | None = None, balanced: bool = False) -> list[dict]:
    """Bankdan k ta tasodifiy savol; har bir savolda variantlar tartibi ham aralashtiriladi.
    balanced=True bo‘lsa savollar oson/o‘rta/qiyin guruhlaridan navbatma-navbat (teng ulushda) olinadi."""
    rng = rng or random.SystemRandom()
    k = min(k, len(question_ids))
    if balanced and difficulty:
        buckets = {}
        for q in question_ids:
            buckets.setdefault(difficulty.get(q) or 2, []).append(q)
        for b in buckets.values():
            rng.shuffle(b)
        order, chosen = sorted(buckets), []
        while len(chosen) < k:
            for lv in order:
                if buckets[lv] and len(chosen) < k:
                    chosen.append(buckets[lv].pop())
        rng.shuffle(chosen)
    else:
        chosen = rng.sample(question_ids, k)
    items = []
    for q in chosen:
        perm = list(range(n_options[q]))
        rng.shuffle(perm)
        items.append({"q": q, "perm": perm})
    return items


def _key(k):
    return {"qtype": "single", "correct": k} if isinstance(k, int) else (k or {})


def is_correct(item: dict, a, key) -> bool:
    """a – talaba ko‘rgan tartibdagi javob: bitta variant (int), bir nechta variant (list) yoki matn (str)."""
    key = _key(key)
    perm, t = item.get("perm") or [], key.get("qtype") or "single"
    if t == "text":
        return isinstance(a, str) and bool(norm_answer(a)) and norm_answer(a) in {norm_answer(x) for x in key.get("answers") or []}
    if t == "multi":
        if not isinstance(a, list) or not a or any(not isinstance(x, int) or isinstance(x, bool) or not 0 <= x < len(perm) for x in a):
            return False
        return {perm[x] for x in a} == set(key.get("corrects") or [])
    return isinstance(a, int) and not isinstance(a, bool) and 0 <= a < len(perm) and perm[a] == key.get("correct")


def clean_answer(item: dict, a, qtype: str = "single"):
    """Saqlashdan oldin javobni tekshirish; noto‘g‘ri ko‘rinishdagi javob – None."""
    n = len(item.get("perm") or [])
    if qtype == "text":
        return str(a).strip()[:500] or None if isinstance(a, (str, int, float)) and not isinstance(a, bool) else None
    if qtype == "multi":
        if isinstance(a, int) and not isinstance(a, bool):
            a = [a]
        if not isinstance(a, list):
            return None
        v = sorted({x for x in a if isinstance(x, int) and not isinstance(x, bool) and 0 <= x < n})
        return v or None
    return a if isinstance(a, int) and not isinstance(a, bool) and 0 <= a < n else None


def grade(items: list[dict], answers: list, correct_of: dict) -> int:
    """answers[i] – talaba ko‘rgan tartibdagi javob; correct_of – savol kaliti (int yoki {qtype, correct, corrects, answers})."""
    return sum(1 for i, it in enumerate(items)
               if is_correct(it, answers[i] if i < len(answers) else None, correct_of.get(it["q"])))


def item_analysis(rows: dict) -> dict:
    """Savollar sifati. rows = {qid: [(talabaning umumiy foizi, shu savolga to‘g‘ri javob berdimi), ...]}.
    Qaytaradi: p – qiyinlik (to‘g‘ri javoblar ulushi), D – ajrata olish (yuqori 27% − quyi 27%) va ogohlantirishlar."""
    out = {}
    for q, pairs in rows.items():
        n = len(pairs)
        p = sum(1 for _, ok in pairs if ok) / n if n else 0
        d = None
        if n >= 6:
            srt = sorted(pairs, key=lambda x: x[0])
            g = max(1, round(n * 0.27))
            lo, hi = srt[:g], srt[-g:]
            d = round(sum(ok for _, ok in hi) / g - sum(ok for _, ok in lo) / g, 2)
        flags = []
        if n >= 5 and p >= 0.9:
            flags.append("juda_oson")
        if n >= 5 and p <= 0.2:
            flags.append("juda_qiyin")
        if d is not None and d < 0.2:
            flags.append("past_ajratish")
        if d is not None and d < 0:
            flags.append("kalitni_tekshiring")
        out[q] = {"p": round(p, 2), "d": d, "flags": flags, "n": n}
    return out


def mark(score_pct: float) -> int:
    """O‘zbekistondagi 5 ballik baho: 86–100 → 5, 71–85 → 4, 56–70 → 3, aks holda 2."""
    return 5 if score_pct >= 86 else 4 if score_pct >= 71 else 3 if score_pct >= 56 else 2

"""O‘qituvchi uchun taqdimot konstruktori: matndan/mavzudan slaydlar, pedagogik o‘yinlar, PPTX eksport,
kutubxona (saqlash) API. main.py oxirida `taqdimot.register(app, role, get_con)` chaqiriladi."""
from __future__ import annotations

import io
import json
import random
import re
import zipfile
from datetime import datetime, timezone
from typing import Any, Optional
from xml.sax.saxutils import escape as xesc

from . import taqdimot_katalog as K

try:  # FastAPI annotatsiyalarni modul darajasida qidiradi (from __future__ annotations)
    from fastapi import Request
except Exception:  # noqa: BLE001
    Request = Any

MAX_DECK = 4_000_000  # saqlanadigan taqdimot hajmi (rasmlar bilan), bayt


# ================================================================== matn tahlili
_SENT = re.compile(r"(?<=[.!?…])\s+(?=[A-ZА-ЯЁЎҚҒҲO‘G‘ʻ\"«(0-9])")
_TERM = [
    re.compile(r"^\s*[-•*\d.)]*\s*([^.:;!?]{2,60}?)\s+[—–-]\s*(?:bu\s+)?(.{8,})$"),
    re.compile(r"^\s*[-•*\d.)]*\s*([^.:;!?]{2,50}?)\s*:\s+(.{8,})$"),
    re.compile(r"^\s*([^.,:;!?]{2,50}?)\s+(?:deganda|deb)\s+(.{8,})$"),
]
_HEAD = re.compile(r"^\s*(?:\d+(?:\.\d+)*[.)]?|[IVX]+\.|#+)\s*(.{3,90})$")
_YEAR = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})(?:\s*-?\s*yil)?")


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip()


def _short(s: str, n: int = 150) -> str:
    s = _clean(s)
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(" ", 1)[0]
    return cut.rstrip(",;:") + "…"


def sentences(text: str) -> list[str]:
    out = []
    for para in re.split(r"\n\s*\n|\n", text or ""):
        para = _clean(para)
        if para:
            out += [x for x in _SENT.split(para) if len(x) > 3]
    return out


_SPECIAL = [  # xizmat bo‘limlari: mazmun slaydlariga emas, o‘z slaydiga boradi
    ("agenda", r"(ma’ruza |mavzu |dars )?reja(si)?"), ("terms", r"(tayanch|asosiy|kalit) (tushuncha|ibora|so‘z)lar|atamalar|glossariy"),
    ("goals", r"(o‘quv |dars )?maqsad(lar)?i?|maqsad va vazifalar"), ("summary", r"xulosa(lar)?"),
    ("questions", r"(nazorat|mustahkamlash|muhokama) (savollari|uchun savollar)|savollar|test savollari"),
    ("refs", r"(foydalanilgan |asosiy |tavsiya etilgan )?(adabiyotlar|manbalar)( ro‘yxati)?"), ("homework", r"uy vazifasi|mustaqil ish( topshiriqlari)?"),
]
_BIBLIO = re.compile(r"(nashriyot|Verlag|Nauka|Toshkent:|Moskva:|Москва|Тошкент|Press|Publishing|Tom|т\.\s*\d|ISBN|https?://|\d+\s*b\.|pp?\.\s*\d|jurnal)", re.I)


def _norm_ap(x: str) -> str:
    return x.replace("'", "’").replace("`", "‘").replace("ʻ", "‘").replace("ʼ", "’").replace("o’", "o‘").replace("g’", "g‘").replace("O’", "O‘").replace("G’", "G‘")


def parse_text(text: str) -> dict:
    """Ma’ruza matnini bo‘limlar, tushunchalar, faktlar, bosqichlar, yillarga ajratadi."""
    sections: list[dict] = []
    cur = {"title": "", "lines": []}
    terms, steps, years, code, formulas = [], [], [], [], []
    special: dict[str, list] = {}
    mode = None  # joriy xizmat bo‘limi
    topic = ""
    for raw in (text or "").splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        st0 = _norm_ap(_clean(line)).strip().strip("*#").strip()
        low = re.sub(r"^\s*(\d+[.)]|[IVX]+\.)\s*", "", st0).strip().rstrip(":").strip().lower()
        mt = re.match(r"^(mavzu|тема|topic)\s*[:\-–—]\s*(.+)$", st0, re.I)
        if mt:
            topic = topic or _clean(mt.group(2)).strip("«»\"").capitalize() if mt.group(2).isupper() else (topic or _clean(mt.group(2)).strip("«»\""))
            continue
        if re.match(r"^(fan|kafedra|guruh|o‘qituvchi|ma’ruzachi|soat|dars turi|kurs)\s*[:\-–—]", st0, re.I):
            continue
        if re.match(r"^(hurmatli|assalomu|aziz) ", low):
            continue
        kind = next((k for k, rx in _SPECIAL if re.fullmatch(rx, low)), None)
        if kind and len(low) < 60:
            if cur["lines"] or cur["title"]:
                sections.append(cur)
            cur = {"title": "", "lines": []}
            mode = kind
            continue
        if mode and mode != "terms":
            item = re.sub(r"^\s*(\d+[.)]|[-•*–])\s+", "", st0).strip()
            is_head = bool(_HEAD.match(st0)) and len(st0) < 90 and not st0.endswith((".", ",", ";")) and mode not in ("agenda", "refs", "questions")
            if not is_head:
                if item:
                    special.setdefault(mode, []).append(item)
                continue
            mode = None
        if mode == "terms" and not any(rx.match(st0) for rx in _TERM) and _HEAD.match(st0):
            mode = None
        if raw.startswith(("    ", "\t")) and re.search(r"[(){};=]|def |print|for |if ", line):
            code.append(line.strip("\n"))
            continue
        st = _clean(line)
        m = _HEAD.match(st)
        is_head = (m and len(st) < 90 and not st.endswith((".", ",", ";"))) or (
            len(st) < 70 and st.isupper() and len(st) > 3) or (len(st) < 60 and st.endswith(":") and " " in st)
        if is_head:
            if cur["lines"] or cur["title"]:
                sections.append(cur)
            cur = {"title": _clean((m.group(1) if m else st).rstrip(":")).capitalize() if st.isupper() else _clean((m.group(1) if m else st).rstrip(":")), "lines": []}
            continue
        if re.match(r"^\s*(\d+[.)]|[-•*–])\s+", line):
            st = re.sub(r"^\s*(\d+[.)]|[-•*–])\s+", "", st)
            steps.append(st)
        for rx in _TERM:
            tm = rx.match(st)
            if tm and len(tm.group(1).split()) <= 6 and not re.fullmatch(r"(qiziqarli fakt|fakt|misol|masalan|eslatma|izoh|savol|javob|xulosa|muhim|diqqat|topshiriq|vazifa|hayotiy misol|amaliy misol)", _clean(tm.group(1)).strip().lower()):
                terms.append({"t": _clean(tm.group(1)).strip("«»\"").rstrip(" -–—"), "d": _short(tm.group(2), 160)})
                break
        if mode == "terms":
            continue
        if "=" in st and len(st) < 120 and re.search(r"[a-zA-Z]\s*=|=\s*[\d a-zA-Z(]", st):
            formulas.append(st)
        if not _BIBLIO.search(st):
            for sn in sentences(st):
                for y in _YEAR.finditer(sn):
                    years.append((int(y.group(1)), _short(sn, 110)))
        cur["lines"].append(st)
    if cur["lines"] or cur["title"]:
        sections.append(cur)
    sents = [s for sec in sections for s in sentences("\n".join(sec["lines"]))]
    facts = [s for s in sents if 35 <= len(s) <= 220]
    seen, tt = set(), []
    for x in terms:
        k = x["t"].lower()
        if k not in seen and len(k) > 1:
            seen.add(k)
            tt.append(x)
    yy, ys = [], set()
    for y, s in sorted(years):
        if y not in ys:
            ys.add(y)
            yy.append({"y": str(y), "t": s})
    # reja bandlari bo‘lim sarlavhalari bilan bir xil bo‘lsa – takrorlanmasin
    for k in list(special):
        seen2, uniq = set(), []
        for x in special[k]:
            kk = x.lower()
            if kk not in seen2:
                seen2.add(kk)
                uniq.append(x)
        special[k] = uniq
    return {"sections": sections, "terms": tt[:20], "facts": facts[:40], "steps": steps[:12],
            "years": yy[:8], "code": code[:30], "formulas": formulas[:6], "sentences": sents, "special": special, "topic": topic}


# ================================================================== shablon matnlar (matn berilmaganda)
def _placeholder(kind: str, topic: str, lt: str, subj: str) -> dict:
    T = topic or "Mavzu"
    P = {
        "agenda": [f"{T}: asosiy tushunchalar", f"{T}ning nazariy asoslari", "Amaliy misollar va tahlil",
                   "Mustahkamlash va xulosa"],
        "goals": [f"Bilish: {T} bo‘yicha asosiy tushunchalarni aytib bera oladi",
                  f"Tushunish: {T} mohiyatini o‘z so‘zlari bilan tushuntiradi",
                  "Qo‘llash: olingan bilimni amaliy vaziyatda qo‘llaydi",
                  "Tahlil va baholash: turli yondashuvlarni solishtirib xulosa chiqaradi"],
        "problem": [f"Nima uchun {T} bugungi kunda dolzarb?", "Agar bu bilim bo‘lmasa, qanday muammolar yuzaga keladi?"],
        "summary": [f"{T} – fanning muhim tayanch mavzularidan biri", "Asosiy tushunchalar o‘zaro bog‘liq holda o‘rganildi",
                    "Amaliy qo‘llash yo‘llari ko‘rib chiqildi", "Keyingi mavzu bilan bog‘liqligi belgilandi"],
        "questions": [f"{T} deganda nimani tushunasiz?", f"{T}ning asosiy belgilarini sanab bering",
                      "Amaliyotdan misol keltiring", "Qanday afzallik va kamchiliklari bor?", "O‘z xulosangizni asoslang"],
        "homework": [f"{T} bo‘yicha konspektni to‘ldiring", "2–3 ta amaliy misol tayyorlang",
                     "Qo‘shimcha adabiyotdan bitta manbani o‘qib, qisqa annotatsiya yozing"],
        "refs": ["Asosiy darslik (muallif, yil, nashriyot)", "O‘quv qo‘llanma", "Ilmiy maqola (jurnal, yil)",
                 "Elektron manba (URL, murojaat sanasi)"],
        "reflection": ["Bugun nimani yangi bildim?", "Nima qiyin bo‘ldi?", "Bilimimni qayerda qo‘llayman?"],
        "safety": ["Ish joyini tartibda saqlang", "Jihozlarni faqat o‘qituvchi ruxsati bilan yoqing",
                   "Shaxsiy himoya vositalaridan foydalaning", "Nosozlik bo‘lsa darhol xabar bering"],
        "equipment": ["Asosiy jihoz/qurilma", "O‘lchov asboblari", "Materiallar va reaktivlar / dasturiy ta’minot",
                      "Yo‘riqnoma va hisobot blanki"],
        "steps": ["Tayyorgarlik: shartni o‘qish va tahlil", "Ma’lumotlarni yig‘ish/o‘lchash", "Hisoblash yoki bajarish",
                  "Natijani tekshirish", "Xulosa yozish"],
        "bullets": [f"{T}ning mohiyati", "Asosiy xususiyatlari", "Amaliy ahamiyati", "Misol"],
        "terms": [f"{T} — mavzuning asosiy tushunchasi (ta’rifni kiriting)", "Tushuncha 2 — ta’rif",
                  "Tushuncha 3 — ta’rif", "Tushuncha 4 — ta’rif"],
    }
    return {"items": P.get(kind, P["bullets"])}


# ================================================================== deck generatsiyasi
def _slide(kind: str, title: str, items: Optional[list] = None, notes: str = "", **extra) -> dict:
    return {"id": "s" + "".join(random.choice("abcdefghijkmnpqrstuvwxyz23456789") for _ in range(7)),
            "type": kind, "title": title, "items": [i for i in (items or []) if i], "notes": notes, "extra": extra}


def _content_slides(n: int, topic: str, info: dict, subj: dict, density: int) -> list[dict]:
    per = {1: 3, 2: 4, 3: 6}.get(density, 4)
    out: list[dict] = []
    secs = [s for s in info["sections"] if s["lines"]]
    pref = list(subj.get("layouts") or [])
    # fanga xos maxsus slaydlar (ma’lumot bo‘lsa)
    special = []
    if info["formulas"]:
        special.append(_slide("formula", "Asosiy formulalar", info["formulas"][:4],
                              "Formulalardagi har bir kattalikni izohlang.", formula=info["formulas"][0]))
    if info["code"]:
        special.append(_slide("code", "Dastur kodi namunasi", [], "Kodni qatorma-qator tushuntiring.",
                              code="\n".join(info["code"][:18]), lang="python"))
    if len(info["years"]) >= 3:
        special.append(_slide("timeline", "Tarixiy rivojlanish", [f'{y["y"]} — {y["t"]}' for y in info["years"][:6]]))
    if secs:
        # bo‘limlarni slaydlarga taqsimlash
        def mk(pp):
            ch = []
            for s in secs:
                ss = sentences("\n".join(s["lines"]))
                k = max(1, -(-len(ss) // pp))  # bo‘lim gaplarini slaydlarga teng taqsimlash
                for j in range(k):
                    part = ss[j * len(ss) // k:(j + 1) * len(ss) // k]
                    if part:
                        ch.append((s["title"] or topic, part))
            return ch
        budget = max(1, n - len(special))
        chunks = mk(per)
        for pp in range(per - 1, 1, -1):  # slayd ko‘p so‘ralsa – matnni maydaroq bo‘lish
            if len(chunks) >= budget:
                break
            chunks = mk(pp)
        if len(chunks) > budget:  # birlashtirish: har slaydga eng muhim gaplar
            step = len(chunks) / budget
            chunks = [chunks[int(i * step)] for i in range(budget)]
        for k, (title, part) in enumerate(chunks):
            kind = "bullets"
            if pref and k % 3 == 1 and pref[0] in ("twocol", "image", "compare") and len(part) >= 2:
                kind = pref[0]
            items = [_short(x, 170) for x in part]
            sl = _slide(kind, title, items, " ".join(part))
            if kind == "compare":
                h = (len(items) + 1) // 2
                sl["extra"] = {"a": "1-jihat", "b": "2-jihat", "ai": items[:h], "bi": items[h:]}
                sl["items"] = []
            out.append(sl)
        extra_n = budget - len(chunks)
        if extra_n > 0:  # matn yetmasa – tahrirlanadigan qo‘shimcha slaydlar
            pad = _content_slides(extra_n, topic, {**info, "sections": [], "formulas": [], "code": [], "years": []}, subj, density)
            out += pad
    else:
        lay_cycle = (pref or ["bullets"]) + ["bullets", "twocol"]
        heads = [f"{topic}: mohiyati va ahamiyati", "Asosiy xususiyatlar", "Tasnif va turlari", "Amaliy misol",
                 "Qo‘llanilish sohalari", "Afzalliklar va cheklovlar", "Zamonaviy yondashuvlar", "Muammolar va yechimlar",
                 "Tajriba va natijalar", "Istiqbollar"]
        for k in range(max(0, n - len(special))):
            kind = lay_cycle[k % len(lay_cycle)]
            head = heads[k % len(heads)] + (f" ({k // len(heads) + 1})" if k >= len(heads) else "")
            ph = _placeholder("steps" if kind in ("steps", "cycle") else "bullets", topic, "", "")
            sl = _slide(kind, head, ph["items"], "Bu slayd uchun ma’ruza matnini kiriting yoki AI bilan to‘ldiring.")
            if kind == "formula":
                sl["extra"] = {"formula": "y = f(x)"}
            elif kind == "code":
                sl["extra"] = {"code": "# kod namunasi\nprint('Salom, dunyo!')", "lang": "python"}
            elif kind == "chart":
                sl["extra"] = {"labels": ["A", "B", "C", "D"], "values": [40, 65, 30, 80]}
            elif kind == "table":
                sl["extra"] = {"head": ["Ko‘rsatkich", "Qiymat", "Izoh"], "rows": [["1", "", ""], ["2", "", ""], ["3", "", ""]]}
            elif kind == "timeline":
                sl["items"] = ["1-bosqich — voqea", "2-bosqich — voqea", "3-bosqich — voqea", "4-bosqich — voqea"]
            elif kind == "quote":
                sl["extra"] = {"text": "Bilim – eng katta boylik.", "author": "Muallif"}
            elif kind == "compare":
                sl["extra"] = {"a": "Yondashuv A", "b": "Yondashuv B", "ai": ["xususiyat", "afzallik"], "bi": ["xususiyat", "afzallik"]}
            elif kind == "case":
                sl["extra"] = {"text": f"{topic} bo‘yicha real vaziyatni yozing."}
            out.append(sl)
    # maxsus slaydlarni o‘rtaga joylash
    for i, sp in enumerate(special):
        pos = min(len(out), 1 + i * 2)
        out.insert(pos, sp)
    return out[:max(n, len(special))]


def suggest_games(lesson_type: str, subject: str, info: dict, form: str = "", top: int = 8) -> list[dict]:
    subj = K.SUBJECTS.get(subject, K.SUBJECTS["umumiy"])
    lt = K.LESSON_TYPES.get(lesson_type, K.LESSON_TYPES["maruza"])
    have = {"terms": len(info.get("terms", [])) >= 3, "facts": len(info.get("facts", [])) >= 3,
            "steps": len(info.get("steps", [])) >= 3, "questions": True, "compare": True, "none": True}
    res = []
    for g in K.GAMES:
        sc, why = 0.0, []
        if lesson_type in g["types"]:
            sc += 3
            why.append(f"{lt['name'].lower()} uchun mos")
        if g["id"] in lt["games"]:
            sc += 2
        if g["id"] in subj.get("games", []):
            sc += 3
            why.append(f"{subj['name']} faniga xos")
        if have.get(g["needs"]):
            sc += 1.5
            if g["needs"] not in ("none", "questions", "compare"):
                why.append("matningizdagi ma’lumotdan avtomatik tuziladi")
        if form in ("interfaol", "oyin", "masofaviy") and g["min"] <= 10:
            sc += 1
            why.append("qisqa (≤10 daq.)")
        if form == "keys" and g["id"] in ("keys", "qalpoq6", "debat"):
            sc += 2
        res.append({**{k: g[k] for k in ("id", "name", "desc", "min", "bloom", "engine", "steps")},
                    "score": round(sc, 1), "why": ", ".join(why) or "umumiy faollashtirish"})
    res.sort(key=lambda x: -x["score"])
    return res[:top]


def _qbank(info: dict, topic: str) -> list[str]:
    qs = [f"«{x['t']}» tushunchasini izohlang" for x in info.get("terms", [])]
    qs += [f"{s['title']} haqida nimalarni bilasiz?" for s in info.get("sections", []) if s.get("title")]
    base = _placeholder("questions", topic, "", "")["items"]
    seen, out = set(), []
    for q in qs + base:
        if q not in seen:
            seen.add(q)
            out.append(q)
    return out[:12]


def build_game(game_id: str, info: dict, topic: str, rnd: Optional[random.Random] = None) -> dict:
    """O‘yin slaydi uchun ma’lumot (engine + payload)."""
    rnd = rnd or random.Random()
    g = K.GAME_BY_ID.get(game_id) or K.GAME_BY_ID["viktorina"]
    terms = list(info.get("terms") or [])
    if len(terms) < 3:
        terms += [{"t": f"Tushuncha {i}", "d": f"{topic} bo‘yicha {i}-tushuncha ta’rifi (tahrirlang)"} for i in range(1, 5 - len(terms) + 1)]
    facts = list(info.get("facts") or []) or [f"{topic} – fanning muhim mavzusi.", "Har bir tushuncha amaliy misol bilan mustahkamlanadi.",
                                              "Nazariya va amaliyot bir-birini to‘ldiradi."]
    steps = list(info.get("steps") or []) or _placeholder("steps", topic, "", "")["items"]
    qs = _qbank(info, topic)
    e, p = g["engine"], {}
    if e in ("quiz", "quiz_timer"):
        items = []
        for x in terms[:8]:
            wrong = [y["t"] for y in terms if y["t"] != x["t"]]
            rnd.shuffle(wrong)
            opts = wrong[:3] + [x["t"]]
            rnd.shuffle(opts)
            items.append({"q": f"Ta’rif: «{x['d']}». Bu qaysi tushuncha?", "o": opts, "a": opts.index(x["t"])})
        p = {"items": items, "sec": 20 if e == "quiz_timer" else 0}
    elif e == "tf":
        items = []
        for i, f in enumerate(facts[:8]):
            if i % 2 and len(terms) >= 2:
                a, b = terms[i % len(terms)], terms[(i + 1) % len(terms)]
                items.append({"s": f"«{a['t']}» – bu {b['d'][0].lower() + b['d'][1:]}", "a": False, "why": f"To‘g‘ri ta’rif: {a['d']}"})
            else:
                items.append({"s": _short(f, 170), "a": True, "why": "Bu fikr ma’ruza matnida keltirilgan."})
        p = {"items": items}
    elif e in ("match", "memory"):
        p = {"pairs": [[x["t"], _short(x["d"], 90)] for x in terms[:6 if e == "match" else 6]]}
    elif e == "fill":
        items = []
        for f in facts:
            words = [w for w in re.findall(r"[\wʻ‘’'-]{5,}", f)]
            tw = [x["t"] for x in terms if x["t"].lower() in f.lower()]
            ans = tw[0] if tw else (max(words, key=len) if words else None)
            if ans:
                items.append({"s": re.sub(re.escape(ans), "_____", _short(f, 200), count=1, flags=re.I), "a": ans})
            if len(items) >= 6:
                break
        p = {"items": items or [{"s": f"{topic} – _____ fanning muhim mavzusi.", "a": "bu"}]}
    elif e == "order":
        p = {"items": steps[:7]}
    elif e in ("wheel", "boxes", "blitz", "ladder"):
        p = {"items": qs[:10], "sec": 15 if e == "blitz" else 0}
    elif e in ("anagram", "hangman"):
        p = {"items": [{"w": x["t"], "h": x["d"]} for x in terms if 3 <= len(x["t"]) <= 22][:6]}
    elif e == "categorize":
        items = []
        for i, x in enumerate(terms[:8]):
            if i % 2 and len(terms) > 1:
                y = terms[(i + 1) % len(terms)]
                items.append([_short(f"{x['t']} – {y['d']}", 90), 1])
            else:
                items.append([_short(f"{x['t']} – {x['d']}", 90), 0])
        p = {"a": "To‘g‘ri ta’rif", "b": "Noto‘g‘ri ta’rif", "items": items}
    elif e in ("venn", "debate"):
        h = max(2, len(terms) // 2)
        p = {"a": terms[0]["t"] if terms else "A", "b": terms[1]["t"] if len(terms) > 1 else "B",
             "items": [[_short(x, 70), i % 2] for i, x in enumerate(facts[:8])]}
        if e == "debate":
            p["thesis"] = f"{topic}: afzalliklari kamchiliklaridan ko‘proq"
    elif e == "cluster":
        p = {"center": topic, "items": [x["t"] for x in terms[:8]]}
    elif e == "kwl":
        p = {"cols": ["Bilaman", "Bilishni xohlayman", "Bildim"]}
    elif e == "insert":
        p = {"items": [_short(f, 120) for f in facts[:6]], "marks": ["✓", "+", "−", "?"]}
    elif e == "fishbone":
        p = {"head": f"{topic}: muammo", "items": steps[:6]}
    elif e == "hats":
        p = {"hats": [["#f8fafc", "Oq", "Faktlar va ma’lumotlar"], ["#ef4444", "Qizil", "His-tuyg‘ular"],
                      ["#111827", "Qora", "Xavf va kamchiliklar"], ["#facc15", "Sariq", "Afzalliklar"],
                      ["#22c55e", "Yashil", "Yangi g‘oyalar"], ["#3b82f6", "Ko‘k", "Jarayonni boshqarish, xulosa"]]}
    elif e == "case":
        p = {"text": f"{topic} bo‘yicha real vaziyat: … (tahrirlang)", "items": ["Muammo nimada?", "Sabablari?", "Yechim variantlari?", "Eng maqbul yechim va asos"]}
    else:
        p = {"items": g["steps"]}
    return {"game": g["id"], "engine": e, "name": g["name"], "desc": g["desc"], "min": g["min"], "steps": g["steps"],
            "bloom": g["bloom"], "data": p}


def generate(body: dict) -> dict:
    topic = _clean(body.get("topic") or "Yangi mavzu")[:160]
    lt_id = body.get("lesson_type") if body.get("lesson_type") in K.LESSON_TYPES else "maruza"
    subj_id = body.get("subject") if body.get("subject") in K.SUBJECTS else "umumiy"
    form_id = body.get("form") if body.get("form") in K.LESSON_FORMS else "anaviy"
    lt, subj, form = K.LESSON_TYPES[lt_id], K.SUBJECTS[subj_id], K.LESSON_FORMS[form_id]
    n = int(body.get("slides") or lt["default"])
    n = max(4, min(60, n))
    density = int(body.get("density") or 2)
    inc = set(body.get("include") or ["agenda", "goals", "problem", "terms", "summary", "questions", "refs", "homework",
                                      "reflection", "game", "safety", "equipment", "results", "chart", "steps", "case",
                                      "compare", "table", "thanks"])
    n_games = max(0, min(6, int(body.get("games", 1) if body.get("games") is not None else 1)))
    info = parse_text(body.get("text") or "")
    rnd = random.Random(body.get("seed"))
    sugg = suggest_games(lt_id, subj_id, info, form_id, top=10)
    chosen_games = [g for g in (body.get("game_ids") or []) if g in K.GAME_BY_ID] or [g["id"] for g in sugg]

    fixed: list[dict] = []
    gi = 0
    for kind, title in lt["structure"]:
        if kind == "*":
            fixed.append({"type": "*"})
            continue
        if kind not in ("title",) and kind not in inc:
            continue
        if kind == "game":
            continue  # o‘yinlar alohida qo‘shiladi
        fixed.append(_slide(kind, title.replace("{mavzu}", topic)))
    for kind, title in form["add"]:
        if kind == "game" or (kind not in inc and kind != "case"):
            continue
        pos = next((i for i, s in enumerate(fixed) if s["type"] in ("summary", "results", "reflection", "questions")), len(fixed))
        fixed.insert(pos, _slide(kind, title))
    # o‘yin slaydlari soni
    if "game" in inc:
        n_games = max(n_games, sum(1 for k, _ in form["add"] if k == "game"))
    else:
        n_games = 0
    # hajmni moslash: belgilangan slaydlar + o‘yinlar + kontent = n
    drop_order = ["reflection", "refs", "problem", "agenda", "homework", "equipment", "chart", "results", "table",
                  "compare", "case", "steps", "questions", "goals", "terms", "summary", "safety", "thanks"]
    fixed_count = lambda: sum(1 for s in fixed if s["type"] != "*")
    min_content = 1 if n <= 6 else 2
    while fixed_count() + n_games + min_content > n and n_games:
        n_games -= 1
    for kind in drop_order:
        if fixed_count() + n_games + min_content <= n:
            break
        for i, s in enumerate(fixed):
            if s["type"] == kind:
                fixed.pop(i)
                break
    n_content = max(min_content, n - fixed_count() - n_games)
    content = _content_slides(n_content, topic, info, subj, density)

    slides: list[dict] = []
    for s in fixed:
        if s["type"] == "*":
            slides += content
        else:
            slides.append(s)
    # o‘yinlarni joylash: kontent orasiga teng taqsimlab (interfaol shakllarda har k slayddan keyin)
    if n_games:
        cidx = [i for i, s in enumerate(slides) if s in content] or [len(slides) - 2]
        positions = []
        for k in range(n_games):
            j = cidx[min(len(cidx) - 1, int((k + 1) * len(cidx) / (n_games + 1)))]
            positions.append(j + 1)
        for k, pos in enumerate(sorted(positions, reverse=True)):
            gid = chosen_games[(n_games - 1 - k) % len(chosen_games)]
            gd = build_game(gid, info, topic, rnd)
            slides.insert(pos, _slide("game", gd["name"], [], "O‘yin qoidasini tushuntiring, vaqtni belgilang.", **gd))
    # belgilangan slaydlar mazmuni
    T = topic
    for s in slides:
        k = s["type"]
        if s["items"] or s["extra"]:
            continue
        if k == "title":
            s["extra"] = {"subtitle": f"{lt['name']} · {subj['name']}", "author": body.get("author") or "",
                          "org": body.get("institution") or ""}
        elif k in ("agenda", "goals", "summary", "refs", "homework") and (info.get("special") or {}).get(k):
            s["items"] = [_short(x, 170) for x in info["special"][k][:7]]
        elif k == "questions" and (info.get("special") or {}).get("questions"):
            s["items"] = [_short(x, 170) for x in info["special"]["questions"][:7]]
        elif k == "agenda":
            heads = list(dict.fromkeys(x["title"] for x in info["sections"] if x["title"]))[:6]
            s["items"] = heads or _placeholder("agenda", T, lt_id, subj_id)["items"]
        elif k == "terms":
            s["items"] = [f"{x['t']} — {x['d']}" for x in info["terms"][:6]] or _placeholder("terms", T, lt_id, subj_id)["items"]
        elif k == "steps":
            s["items"] = info["steps"][:6] or _placeholder("steps", T, lt_id, subj_id)["items"]
        elif k == "summary" and info["facts"]:
            s["items"] = [_short(x, 140) for x in (info["facts"][-3:] + info["facts"][:1])][:4]
        elif k == "questions":
            s["items"] = _qbank(info, T)[:6]
        elif k == "table" or k == "results":
            if k == "results":
                s["extra"] = {"head": ["№", "O‘lchov", "Natija", "Xatolik"], "rows": [[str(i), "", "", ""] for i in range(1, 5)]}
            else:
                s["extra"] = {"head": ["Mezon", "Ball", "Tavsif"], "rows": [["Mazmun to‘liqligi", "40", "Asosiy g‘oyalar ochilgan"],
                                                                             ["Mantiqiylik", "20", "Fikrlar izchil"],
                                                                             ["Amaliy qo‘llash", "30", "Misol va yechim"],
                                                                             ["Faollik", "10", "Muhokamada ishtirok"]]}
        elif k == "chart":
            s["extra"] = {"labels": ["1-o‘lchov", "2-o‘lchov", "3-o‘lchov", "4-o‘lchov"], "values": [12, 19, 15, 24]}
        elif k == "case":
            s["extra"] = {"text": (info["facts"][0] if info["facts"] else f"{T} bo‘yicha real vaziyat tavsifi (tahrirlang).")}
            s["items"] = ["Vaziyatdagi asosiy muammo nima?", "Qanday yechim taklif qilasiz?", "Yechimingizni asoslang"]
        elif k == "compare":
            s["extra"] = {"a": "1-yondashuv", "b": "2-yondashuv", "ai": ["Mohiyati", "Afzalligi", "Cheklovi"],
                          "bi": ["Mohiyati", "Afzalligi", "Cheklovi"]}
        elif k == "thanks":
            s["extra"] = {"subtitle": "Savollaringiz bo‘lsa, marhamat!"}
        else:
            s["items"] = _placeholder(k, T, lt_id, subj_id)["items"]
        if k == "goals":
            s["notes"] = "Maqsadlar Bloom taksonomiyasi bo‘yicha: bilish → tushunish → qo‘llash → tahlil/baholash."
    # dizayn tanlovi: berilmasa fanga mos palitra
    ds = K.designs()
    design = body.get("design")
    if design not in {d["id"] for d in ds}:
        style = body.get("style") or "gradient"
        design = next((d["id"] for d in ds if d["palette"] == subj.get("palette") and d["style"] == style), "d001")
    deck = {
        "v": 1, "title": topic, "subject": subj_id, "lesson_type": lt_id, "form": form_id, "design": design,
        "aspect": body.get("aspect") if body.get("aspect") in ("16:9", "4:3", "1:1") else "16:9",
        "anim": {"type": body.get("anim") if body.get("anim") in K.ANIMATIONS else "up",
                 "mode": body.get("anim_mode") if body.get("anim_mode") in K.ANIM_MODES else lt["anim"],
                 "speed": float(body.get("anim_speed") or 1), "transition": body.get("transition") if body.get("transition") in K.TRANSITIONS else "fade"},
        "opts": {"numbers": True, "progress": True, "footer": body.get("institution") or "", "bloom": True,
                 "font": int(body.get("font_scale") or 100)},
        "author": body.get("author") or "", "slides": slides,
        "info": {"terms": info["terms"], "facts": info["facts"][:20], "steps": info["steps"], "questions": _qbank(info, topic)},
        "suggest": sugg,
    }
    deck["plan"] = lesson_plan(deck)
    return deck


SLIDE_MIN = {"title": 1, "agenda": 1.5, "goals": 2, "problem": 4, "terms": 5, "bullets": 4, "twocol": 4, "compare": 5,
             "quote": 2, "timeline": 4, "steps": 5, "cycle": 4, "table": 4, "chart": 4, "formula": 5, "code": 6,
             "case": 8, "image": 3, "summary": 3, "questions": 5, "homework": 2, "refs": 1, "safety": 3,
             "equipment": 2, "results": 6, "reflection": 4, "thanks": 1, "section": 1}


def lesson_plan(deck: dict) -> dict:
    lt = K.LESSON_TYPES.get(deck.get("lesson_type"), K.LESSON_TYPES["maruza"])
    rows, tot = [], 0.0
    for i, s in enumerate(deck.get("slides", [])):
        m = s.get("extra", {}).get("min") if s["type"] == "game" else SLIDE_MIN.get(s["type"], 3)
        m = float(m or 3)
        tot += m
        rows.append({"n": i + 1, "type": s["type"], "title": s.get("title", ""), "min": m})
    tips = []
    if tot > lt["minutes"] * 1.1:
        tips.append(f"Reja {round(tot)} daqiqa – dars {lt['minutes']} daqiqa. Ba’zi slaydlarni qisqartiring yoki mustaqil ishga o‘tkazing.")
    elif tot < lt["minutes"] * 0.6:
        tips.append(f"Reja {round(tot)} daqiqa – {lt['minutes']} daqiqalik dars uchun yana o‘yin yoki muhokama qo‘shish mumkin.")
    n_game = sum(1 for s in deck.get("slides", []) if s["type"] == "game")
    content = sum(1 for s in deck.get("slides", []) if s["type"] in ("bullets", "twocol", "image", "terms", "formula", "code"))
    if content >= 6 and n_game == 0:
        tips.append("6 tadan ortiq ma’ruza slaydi ketma-ket – diqqatni ushlash uchun kamida bitta o‘yin qo‘shing.")
    if deck.get("lesson_type") == "laboratoriya" and not any(s["type"] == "safety" for s in deck.get("slides", [])):
        tips.append("Laboratoriya ishida xavfsizlik qoidalari slaydi majburiy.")
    if not tips:
        tips.append("Vaqt taqsimoti dars turiga mos.")
    return {"rows": rows, "total": round(tot, 1), "minutes": lt["minutes"], "factors": lt["factors"], "tips": tips}


def normalize_ai(deck_in: dict, base: dict) -> dict:
    """AI qaytargan JSON (slides/terms/quiz) ni deck formatiga keltiradi."""
    slides = []
    for s in (deck_in.get("slides") or [])[:60]:
        if not isinstance(s, dict):
            continue
        k = s.get("type") if s.get("type") in K.LAYOUTS else "bullets"
        items = [_clean(str(x))[:300] for x in (s.get("items") or s.get("bullets") or []) if str(x).strip()][:8]
        ex = s.get("extra") if isinstance(s.get("extra"), dict) else {}
        sl = _slide(k, _clean(str(s.get("title") or ""))[:160], items, _clean(str(s.get("notes") or ""))[:3000], **ex)
        slides.append(sl)
    terms = [{"t": _clean(str(x.get("t") or x.get("term") or ""))[:80], "d": _clean(str(x.get("d") or x.get("definition") or ""))[:240]}
             for x in (deck_in.get("terms") or []) if isinstance(x, dict)]
    terms = [x for x in terms if x["t"] and x["d"]]
    facts = [_clean(str(x))[:240] for x in (deck_in.get("facts") or []) if str(x).strip()]
    steps = [_clean(str(x))[:200] for x in (deck_in.get("steps") or []) if str(x).strip()]
    info = {"terms": terms, "facts": facts, "steps": steps, "sections": [], "questions": []}
    topic = base.get("title") or ""
    rnd = random.Random()
    for s in slides:
        if s["type"] == "game":
            gid = s["extra"].get("game") if s["extra"].get("game") in K.GAME_BY_ID else None
            gid = gid or (base.get("suggest") or [{"id": "viktorina"}])[0]["id"]
            gd = build_game(gid, info, topic, rnd)
            s["title"] = s["title"] or gd["name"]
            s["extra"] = gd
    out = dict(base)
    if slides:
        out["slides"] = slides
    out["info"] = {"terms": terms or base.get("info", {}).get("terms", []), "facts": facts or base.get("info", {}).get("facts", []),
                   "steps": steps or base.get("info", {}).get("steps", []), "questions": _qbank(info, topic)}
    out["suggest"] = suggest_games(out.get("lesson_type"), out.get("subject"), info, out.get("form"), top=10)
    out["plan"] = lesson_plan(out)
    return out


# ================================================================== PPTX eksport (python-pptx kerak emas)
def _hex(c: str) -> str:
    return (c or "#000000").lstrip("#").upper()[:6]


def _slide_lines(s: dict) -> list[str]:
    ex, k = s.get("extra") or {}, s["type"]
    lines = list(s.get("items") or [])
    if k == "title" or k == "thanks":
        lines = [x for x in [ex.get("subtitle"), ex.get("author"), ex.get("org")] if x]
    elif k == "quote":
        lines = [f"«{ex.get('text', '')}»", "— " + ex.get("author", "")]
    elif k == "formula":
        lines = [ex.get("formula", "")] + lines
    elif k == "code":
        lines = (ex.get("code") or "").splitlines()[:18]
    elif k == "compare":
        lines = [f"{ex.get('a', '')}:"] + ["  • " + x for x in ex.get("ai", [])] + [f"{ex.get('b', '')}:"] + ["  • " + x for x in ex.get("bi", [])]
    elif k in ("table", "results"):
        lines = [" | ".join(ex.get("head", []))] + [" | ".join(r) for r in ex.get("rows", [])]
    elif k == "chart":
        lines = [f"{a}: {b}" for a, b in zip(ex.get("labels", []), ex.get("values", []))]
    elif k == "case":
        lines = [ex.get("text", "")] + lines
    elif k == "game":
        lines = [ex.get("desc", "")] + [f"{i + 1}. {x}" for i, x in enumerate(ex.get("steps", []))]
        d = ex.get("data") or {}
        for it in (d.get("items") or [])[:6]:
            if isinstance(it, dict):
                lines.append("• " + str(it.get("q") or it.get("s") or it.get("w") or ""))
            elif isinstance(it, str):
                lines.append("• " + it)
        for pr in (d.get("pairs") or [])[:6]:
            lines.append(f"• {pr[0]} — {pr[1]}")
    return [_clean(str(x)) for x in lines if _clean(str(x))]


def to_pptx(deck: dict) -> bytes:
    ds = {d["id"]: d for d in K.designs()}
    d = ds.get(deck.get("design"), ds["d001"])
    gd = deck.get("_design")
    if isinstance(gd, dict) and all(isinstance(gd.get(k), str) and re.fullmatch(r"#[0-9a-fA-F]{6}", gd.get(k)) for k in ("bg", "primary", "accent", "text")):
        d = dict(d, bg=gd["bg"], primary=gd["primary"], accent=gd["accent"], text=gd["text"], font=str(gd.get("font") or d["font"])[:120])
    W, H = (12192000, 6858000) if deck.get("aspect", "16:9") == "16:9" else ((9144000, 6858000) if deck.get("aspect") == "4:3" else (6858000, 6858000))
    slides = deck.get("slides") or []
    bg, pr, ac, tx = _hex(d["bg"]), _hex(d["primary"]), _hex(d["accent"]), _hex(d["text"])
    font = d["font"].split(",")[0].strip("'\" ")
    NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
          'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')

    def run(t, sz, color, bold=False):
        return (f'<a:r><a:rPr lang="uz-UZ" sz="{sz}" b="{1 if bold else 0}" dirty="0"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
                f'<a:latin typeface="{xesc(font)}"/><a:cs typeface="{xesc(font)}"/></a:rPr><a:t>{xesc(t)}</a:t></a:r>')

    def box(i, name, x, y, w, h, paras, anchor="t"):
        return (f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{name}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
                f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
                f'<p:txBody><a:bodyPr wrap="square" anchor="{anchor}"><a:normAutofit/></a:bodyPr><a:lstStyle/>{paras}</p:txBody></p:sp>')

    def rect(i, x, y, w, h, color):
        return (f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="Bezak {i}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{x}" y="{y}"/>'
                f'<a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
                f'<a:ln><a:noFill/></a:ln></p:spPr></p:sp>')

    files: dict = {}
    m = int(W * 0.06)
    imgs = deck.get("_images") or []  # brauzerda chizilgan slayd rasmlari (aynan dizayn)
    import base64 as _b64
    for n, s in enumerate(slides, 1):
        k = s["type"]
        img = imgs[n - 1] if n - 1 < len(imgs) and isinstance(imgs[n - 1], str) and imgs[n - 1].startswith("data:image/") else None
        if img:
            raw = _b64.b64decode(img.split(",", 1)[1])
            ext = "jpeg" if img.startswith("data:image/jpeg") else "png"
            files[f"ppt/media/slide{n}.{ext}"] = raw
            alt = xesc(" · ".join([s.get("title") or ""] + [str(x) for x in (s.get("items") or [])])[:900])
            pic = (f'<p:pic><p:nvPicPr><p:cNvPr id="2" name="Slayd {n}" descr="{alt}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
                   f'<p:blipFill><a:blip r:embed="rId3"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
                   f'<p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{W}" cy="{H}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')
            files[f"ppt/slides/slide{n}.xml"] = (
                f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld {NS}><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>{pic}</p:spTree></p:cSld>'
                f'<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr><p:transition spd="med"><p:fade/></p:transition></p:sld>')
            rels = ('<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
                    f'<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/slide{n}.{ext}"/>')
            if s.get("notes"):
                rels += f'<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide" Target="../notesSlides/notesSlide{n}.xml"/>'
                files[f"ppt/notesSlides/notesSlide{n}.xml"] = (
                    f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:notes {NS}><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
                    f'<p:sp><p:nvSpPr><p:cNvPr id="2" name="Izoh"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr/>'
                    f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="uz-UZ"/><a:t>{xesc(s["notes"][:5000])}</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:notes>')
                files[f"ppt/notesSlides/_rels/notesSlide{n}.xml.rels"] = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    f'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="../slides/slide{n}.xml"/>'
                    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesMaster" Target="../notesMasters/notesMaster1.xml"/></Relationships>')
            files[f"ppt/slides/_rels/slide{n}.xml.rels"] = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                                           + rels + "</Relationships>")
            continue
        big = k in ("title", "thanks", "section")
        shapes = rect(10, 0, 0, W, int(H * 0.018), pr) + rect(11, 0, H - int(H * 0.012), W, int(H * 0.012), ac)
        title = s.get("title") or ""
        if big:
            shapes += box(2, "Sarlavha", m, int(H * 0.28), W - 2 * m, int(H * 0.25), f'<a:p><a:pPr algn="ctr"/>{run(title, 4000, pr, True)}</a:p>', "b")
            paras = "".join(f'<a:p><a:pPr algn="ctr"/>{run(x, 2000, tx)}</a:p>' for x in _slide_lines(s))
            shapes += box(3, "Matn", m, int(H * 0.56), W - 2 * m, int(H * 0.3), paras or "<a:p/>")
        else:
            shapes += box(2, "Sarlavha", m, int(H * 0.06), W - 2 * m, int(H * 0.14), f"<a:p>{run(title, 3000, pr, True)}</a:p>", "b")
            lines = _slide_lines(s)
            mono = k == "code"
            sz = 1500 if mono else (2000 if len(lines) <= 5 else 1700 if len(lines) <= 8 else 1400)
            paras = "".join(
                (f'<a:p><a:pPr marL="285750" indent="-285750"><a:buFont typeface="Arial"/><a:buChar char="•"/></a:pPr>{run(x, sz, tx)}</a:p>'
                 if not mono and k not in ("quote", "formula", "table", "results") else f"<a:p>{run(x, sz, tx)}</a:p>") for x in lines)
            shapes += box(3, "Matn", m, int(H * 0.23), W - 2 * m, int(H * 0.68), paras or "<a:p/>")
        if deck.get("opts", {}).get("numbers", True):
            shapes += box(4, "Raqam", W - m - 900000, H - int(H * 0.085), 900000, int(H * 0.06), f'<a:p><a:pPr algn="r"/>{run(str(n), 1100, tx)}</a:p>')
        files[f"ppt/slides/slide{n}.xml"] = (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld {NS}><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="{bg}"/></a:solidFill>'
            f'<a:effectLst/></p:bgPr></p:bg><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>{shapes}</p:spTree></p:cSld>'
            f'<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr><p:transition spd="med"><p:fade/></p:transition></p:sld>')
        rels = ('<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>')
        if s.get("notes"):
            rels += f'<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide" Target="../notesSlides/notesSlide{n}.xml"/>'
            files[f"ppt/notesSlides/notesSlide{n}.xml"] = (
                f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:notes {NS}><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
                f'<p:sp><p:nvSpPr><p:cNvPr id="2" name="Izoh"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr/>'
                f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="uz-UZ"/><a:t>{xesc(s["notes"][:5000])}</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:notes>')
            files[f"ppt/notesSlides/_rels/notesSlide{n}.xml.rels"] = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                f'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="../slides/slide{n}.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesMaster" Target="../notesMasters/notesMaster1.xml"/></Relationships>')
        files[f"ppt/slides/_rels/slide{n}.xml.rels"] = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                                       + rels + "</Relationships>")
    N = len(slides)
    has_notes = any(s.get("notes") for s in slides)
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
          '<Default Extension="png" ContentType="image/png"/><Default Extension="jpeg" ContentType="image/jpeg"/>'
          '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
          '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
          '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
          '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
          + ('<Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml"/>'
             '<Override PartName="/ppt/theme/theme2.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>' if has_notes else "")
          + "".join(f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' for i in range(1, N + 1))
          + "".join(f'<Override PartName="/ppt/notesSlides/notesSlide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>'
                    for i, s in enumerate(slides, 1) if s.get("notes"))
          + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
          '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>')
    theme = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="RaqamEtika">'
             '<a:themeElements><a:clrScheme name="RE">'
             f'<a:dk1><a:srgbClr val="{tx}"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="{pr}"/></a:dk2><a:lt2><a:srgbClr val="{bg}"/></a:lt2>'
             f'<a:accent1><a:srgbClr val="{pr}"/></a:accent1><a:accent2><a:srgbClr val="{ac}"/></a:accent2><a:accent3><a:srgbClr val="16A34A"/></a:accent3>'
             '<a:accent4><a:srgbClr val="F59E0B"/></a:accent4><a:accent5><a:srgbClr val="DC2626"/></a:accent5><a:accent6><a:srgbClr val="7C3AED"/></a:accent6>'
             '<a:hlink><a:srgbClr val="0563C1"/></a:hlink><a:folHlink><a:srgbClr val="954F72"/></a:folHlink></a:clrScheme>'
             f'<a:fontScheme name="RE"><a:majorFont><a:latin typeface="{xesc(font)}"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
             f'<a:minorFont><a:latin typeface="{xesc(font)}"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
             '<a:fmtScheme name="RE"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>'
             '<a:lnStyleLst><a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>'
             '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>'
             '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme>'
             '</a:themeElements></a:theme>')
    sp_empty = '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/></p:spTree></p:cSld>'
    master = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldMaster {NS}>{sp_empty}'
              '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
              '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>')
    layout = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldLayout {NS} type="blank" preserve="1">{sp_empty}'
              '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>')
    nmaster = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:notesMaster {NS}>{sp_empty}'
               '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/></p:notesMaster>')
    R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    pres_rels = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 f'<Relationship Id="rId1" Type="{R}/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
                 f'<Relationship Id="rId2" Type="{R}/theme" Target="theme/theme1.xml"/>'
                 + (f'<Relationship Id="rId3" Type="{R}/notesMaster" Target="notesMasters/notesMaster1.xml"/>' if has_notes else "")
                 + "".join(f'<Relationship Id="rId{100 + i}" Type="{R}/slide" Target="slides/slide{i}.xml"/>' for i in range(1, N + 1))
                 + "</Relationships>")
    pres = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:presentation {NS}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
            + ('<p:notesMasterIdLst><p:notesMasterId r:id="rId3"/></p:notesMasterIdLst>' if has_notes else "")
            + "<p:sldIdLst>" + "".join(f'<p:sldId id="{255 + i}" r:id="rId{100 + i}"/>' for i in range(1, N + 1)) + "</p:sldIdLst>"
            f'<p:sldSz cx="{W}" cy="{H}"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>')
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f'<dc:title>{xesc(deck.get("title", ""))}</dc:title><dc:creator>{xesc(deck.get("author") or "RaqamEtika")}</dc:creator>'
            f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created></cp:coreProperties>')
    app_x = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
             f'<Application>RaqamEtika taqdimot konstruktori</Application><Slides>{N}</Slides></Properties>')
    root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
                 '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
                 '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>')
    rel1 = lambda tp, tg: ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                           f'<Relationship Id="rId1" Type="{R}/{tp}" Target="{tg}"/></Relationships>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("docProps/core.xml", core)
        z.writestr("docProps/app.xml", app_x)
        z.writestr("ppt/presentation.xml", pres)
        z.writestr("ppt/_rels/presentation.xml.rels", pres_rels)
        z.writestr("ppt/theme/theme1.xml", theme)
        z.writestr("ppt/slideMasters/slideMaster1.xml", master)
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   f'<Relationship Id="rId1" Type="{R}/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
                   f'<Relationship Id="rId2" Type="{R}/theme" Target="../theme/theme1.xml"/></Relationships>')
        z.writestr("ppt/slideLayouts/slideLayout1.xml", layout)
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", rel1("slideMaster", "../slideMasters/slideMaster1.xml"))
        if has_notes:
            z.writestr("ppt/notesMasters/notesMaster1.xml", nmaster)
            z.writestr("ppt/notesMasters/_rels/notesMaster1.xml.rels", rel1("theme", "../theme/theme2.xml"))
            z.writestr("ppt/theme/theme2.xml", theme)
        for k, v in files.items():
            z.writestr(k, v)
    return buf.getvalue()


# ================================================================== API
def catalog() -> dict:
    return {"designs": K.designs(), "layouts": K.LAYOUTS, "animations": K.ANIMATIONS, "transitions": K.TRANSITIONS,
            "anim_modes": K.ANIM_MODES,
            "lesson_types": {k: {x: v[x] for x in ("name", "minutes", "range", "default", "factors")} for k, v in K.LESSON_TYPES.items()},
            "forms": {k: {"name": v["name"], "desc": v["desc"]} for k, v in K.LESSON_FORMS.items()},
            "subjects": {k: {x: v.get(x) for x in ("name", "icon", "layouts", "palette", "tip")} for k, v in K.SUBJECTS.items()},
            "games": [{k: g[k] for k in ("id", "name", "desc", "min", "bloom", "types", "steps", "engine")} for g in K.GAMES],
            "functions": [{"icon": a, "name": b, "desc": c} for a, b, c in K.FUNCTIONS]}


SCHEMA = """CREATE TABLE IF NOT EXISTS taqdimotlar (
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, title TEXT NOT NULL,
  subject TEXT, lesson_type TEXT, n_slides INTEGER, data TEXT NOT NULL,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"""


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def register(app, role, get_con):
    """Endpointlarni mavjud FastAPI ilovasiga qo‘shadi (main.py ichidagi role/get_con bilan)."""
    from fastapi import Body, Depends, HTTPException
    from fastapi.responses import Response

    EDIT = ("oqituvchi", "rahbariyat", "admin")
    _ready = {"ok": False}

    def con_t(con=Depends(get_con)):
        if not _ready["ok"]:
            con.execute(SCHEMA)
            con.execute("CREATE INDEX IF NOT EXISTS ix_taqdimot_user ON taqdimotlar(user_id)")
            con.commit()
            _ready["ok"] = True
        return con

    register_live(app, role, get_con)
    register_ai(app, role, get_con)

    @app.get("/api/taqdimot/katalog", tags=["Taqdimot"])
    def tq_catalog(u=Depends(role(*EDIT))):
        return catalog()

    @app.post("/api/taqdimot/yarat", tags=["Taqdimot"])
    def tq_generate(body: dict = Body(...), u=Depends(role(*EDIT))):
        if len(json.dumps(body, ensure_ascii=False)) > 400_000:
            raise HTTPException(413, "Matn juda katta (400 KB gacha)")
        b = dict(body)
        b.setdefault("author", (u["full_name"] if "full_name" in u.keys() else "") or u["login"])
        return generate(b)

    @app.post("/api/taqdimot/ai-normallash", tags=["Taqdimot"])
    def tq_ai(body: dict = Body(...), u=Depends(role(*EDIT))):
        base = body.get("base") or {}
        ai = body.get("ai") or {}
        if not isinstance(base, dict) or not isinstance(ai, dict):
            raise HTTPException(400, "Noto‘g‘ri ma’lumot")
        return normalize_ai(ai, base)

    @app.post("/api/taqdimot/oyin", tags=["Taqdimot"])
    def tq_game(body: dict = Body(...), u=Depends(role(*EDIT))):
        gid = body.get("game")
        if gid not in K.GAME_BY_ID:
            raise HTTPException(404, "O‘yin topilmadi")
        info = body.get("info") or {}
        info = {"terms": info.get("terms") or [], "facts": info.get("facts") or [], "steps": info.get("steps") or [],
                "sections": [], "questions": info.get("questions") or []}
        return build_game(gid, info, str(body.get("topic") or "Mavzu"))

    @app.post("/api/taqdimot/reja", tags=["Taqdimot"])
    def tq_plan(body: dict = Body(...), u=Depends(role(*EDIT))):
        return lesson_plan(body)

    @app.post("/api/taqdimot/pptx", tags=["Taqdimot"])
    def tq_pptx(body: dict = Body(...), u=Depends(role(*EDIT))):
        if not body.get("slides"):
            raise HTTPException(400, "Slaydlar yo‘q")
        data = to_pptx(body)
        return Response(data, media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                        headers={"Content-Disposition": 'attachment; filename="taqdimot.pptx"'})

    @app.get("/api/taqdimot", tags=["Taqdimot"])
    def tq_list(u=Depends(role(*EDIT)), con=Depends(con_t)):
        rows = con.execute("SELECT id,title,subject,lesson_type,n_slides,created_at,updated_at FROM taqdimotlar WHERE user_id=? ORDER BY updated_at DESC",
                           (u["id"],)).fetchall()
        return [dict(r) for r in rows]

    @app.get("/api/taqdimot/{tid}", tags=["Taqdimot"])
    def tq_get(tid: int, u=Depends(role(*EDIT)), con=Depends(con_t)):
        r = con.execute("SELECT * FROM taqdimotlar WHERE id=? AND user_id=?", (tid, u["id"])).fetchone()
        if not r:
            raise HTTPException(404, "Taqdimot topilmadi")
        d = json.loads(r["data"])
        d["_id"] = r["id"]
        return d

    def _save(con, u, deck, tid=None):
        if not isinstance(deck, dict) or not isinstance(deck.get("slides"), list):
            raise HTTPException(400, "Noto‘g‘ri taqdimot")
        deck.pop("_id", None)
        raw = json.dumps(deck, ensure_ascii=False)
        if len(raw) > MAX_DECK:
            raise HTTPException(413, "Taqdimot juda katta (rasmlarni kichraytiring)")
        title = _clean(str(deck.get("title") or "Taqdimot"))[:160]
        if tid:
            cur = con.execute("UPDATE taqdimotlar SET title=?,subject=?,lesson_type=?,n_slides=?,data=?,updated_at=? WHERE id=? AND user_id=?",
                              (title, deck.get("subject"), deck.get("lesson_type"), len(deck["slides"]), raw, _now(), tid, u["id"]))
            if not cur.rowcount:
                raise HTTPException(404, "Taqdimot topilmadi")
        else:
            n = con.execute("SELECT COUNT(*) FROM taqdimotlar WHERE user_id=?", (u["id"],)).fetchone()[0]
            if n >= 200:
                raise HTTPException(400, "Kutubxonada 200 tadan ortiq taqdimot – eskilarini o‘chiring")
            cur = con.execute("INSERT INTO taqdimotlar(user_id,title,subject,lesson_type,n_slides,data,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                              (u["id"], title, deck.get("subject"), deck.get("lesson_type"), len(deck["slides"]), raw, _now(), _now()))
            tid = cur.lastrowid
        con.commit()
        return {"ok": True, "id": tid}

    @app.post("/api/taqdimot", tags=["Taqdimot"])
    def tq_create(body: dict = Body(...), u=Depends(role(*EDIT)), con=Depends(con_t)):
        return _save(con, u, body)

    @app.put("/api/taqdimot/{tid}", tags=["Taqdimot"])
    def tq_update(tid: int, body: dict = Body(...), u=Depends(role(*EDIT)), con=Depends(con_t)):
        return _save(con, u, body, tid)

    @app.delete("/api/taqdimot/{tid}", tags=["Taqdimot"])
    def tq_delete(tid: int, u=Depends(role(*EDIT)), con=Depends(con_t)):
        con.execute("DELETE FROM taqdimotlar WHERE id=? AND user_id=?", (tid, u["id"]))
        con.commit()
        return {"ok": True}


# ================================================================== JONLI DARS (talabalar telefondan qo‘shiladi)
LIVE_SCHEMA = [
    """CREATE TABLE IF NOT EXISTS jonli_dars (code TEXT PRIMARY KEY, owner INTEGER NOT NULL, title TEXT,
       state TEXT NOT NULL DEFAULT '{}', qn INTEGER NOT NULL DEFAULT 0, started REAL, active INTEGER NOT NULL DEFAULT 1,
       created_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS jonli_javob (code TEXT NOT NULL, qn INTEGER NOT NULL, user_id INTEGER NOT NULL,
       name TEXT, answer TEXT, correct INTEGER, points INTEGER NOT NULL DEFAULT 0, ms INTEGER, at TEXT NOT NULL,
       PRIMARY KEY(code, qn, user_id))""",
    """CREATE TABLE IF NOT EXISTS jonli_qatnash (code TEXT NOT NULL, user_id INTEGER NOT NULL, name TEXT, at TEXT NOT NULL,
       PRIMARY KEY(code, user_id))""",
]
LIVE_KINDS = ("quiz", "tf", "open", "pulse", "none")


def _public_state(st: dict, reveal: bool) -> dict:
    out = {k: st.get(k) for k in ("kind", "q", "o", "sec", "title")}
    if reveal:
        out["a"] = st.get("a")
    return out


def register_live(app, role, get_con):
    import secrets
    import time as _t
    from fastapi import Body, Depends, HTTPException

    TEACH = ("oqituvchi", "rahbariyat", "admin")
    ANY = ("talaba", "oqituvchi", "rahbariyat", "admin")
    _ready = {"ok": False}

    def con_l(con=Depends(get_con)):
        if not _ready["ok"]:
            for q in LIVE_SCHEMA:
                con.execute(q)
            con.commit()
            _ready["ok"] = True
        return con

    def _sess(con, code, owner=None):
        r = con.execute("SELECT * FROM jonli_dars WHERE code=?", (str(code).strip().upper(),)).fetchone()
        if not r or (owner is not None and r["owner"] != owner):
            raise HTTPException(404, "Jonli dars topilmadi. Kodni tekshiring.")
        return r

    def _name(u):
        keys = u.keys()
        return (u["full_name"] if "full_name" in keys and u["full_name"] else u["login"])

    @app.post("/api/jonli", tags=["Jonli dars"])
    def live_new(body: dict = Body(default={}), u=Depends(role(*TEACH)), con=Depends(con_l)):
        con.execute("UPDATE jonli_dars SET active=0 WHERE owner=?", (u["id"],))
        for _ in range(20):
            code = "".join(secrets.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(5))
            if not con.execute("SELECT 1 FROM jonli_dars WHERE code=?", (code,)).fetchone():
                break
        con.execute("INSERT INTO jonli_dars(code,owner,title,state,qn,created_at) VALUES(?,?,?,?,0,?)",
                    (code, u["id"], _clean(str(body.get("title") or ""))[:160], json.dumps({"kind": "none"}), _now()))
        con.commit()
        try:
            from . import qr as QR
            mx = QR.matrix(str(body.get("url") or "")[:300] + code) if body.get("url") else None
        except Exception:  # noqa: BLE001
            mx = None
        return {"code": code, "qr": mx}

    @app.post("/api/jonli/{code}/push", tags=["Jonli dars"])
    def live_push(code: str, body: dict = Body(...), u=Depends(role(*TEACH)), con=Depends(con_l)):
        r = _sess(con, code, u["id"])
        kind = body.get("kind") if body.get("kind") in LIVE_KINDS else "none"
        st = {"kind": kind, "q": _clean(str(body.get("q") or ""))[:400], "o": [_clean(str(x))[:160] for x in (body.get("o") or [])][:6],
              "a": body.get("a"), "sec": max(0, min(300, int(body.get("sec") or 0))), "title": r["title"], "reveal": False}
        con.execute("UPDATE jonli_dars SET state=?, qn=qn+1, started=?, active=1 WHERE code=?", (json.dumps(st, ensure_ascii=False), _t.time(), r["code"]))
        con.commit()
        return {"ok": True, "qn": r["qn"] + 1}

    @app.post("/api/jonli/{code}/reveal", tags=["Jonli dars"])
    def live_reveal(code: str, u=Depends(role(*TEACH)), con=Depends(con_l)):
        r = _sess(con, code, u["id"])
        st = json.loads(r["state"])
        st["reveal"] = True
        con.execute("UPDATE jonli_dars SET state=? WHERE code=?", (json.dumps(st, ensure_ascii=False), r["code"]))
        con.commit()
        return {"ok": True}

    @app.post("/api/jonli/{code}/end", tags=["Jonli dars"])
    def live_end(code: str, u=Depends(role(*TEACH)), con=Depends(con_l)):
        r = _sess(con, code, u["id"])
        con.execute("UPDATE jonli_dars SET active=0 WHERE code=?", (r["code"],))
        con.commit()
        return {"ok": True}

    def _board(con, code, limit=10):
        rows = con.execute("""SELECT q.user_id, q.name, COALESCE(SUM(j.points),0) pts, COALESCE(SUM(j.correct),0) ok
                              FROM jonli_qatnash q LEFT JOIN jonli_javob j ON j.code=q.code AND j.user_id=q.user_id
                              WHERE q.code=? GROUP BY q.user_id ORDER BY pts DESC, ok DESC, q.name LIMIT ?""", (code, limit)).fetchall()
        return [{"name": x["name"], "points": x["pts"], "correct": x["ok"], "uid": x["user_id"]} for x in rows]

    @app.get("/api/jonli/{code}/results", tags=["Jonli dars"])
    def live_results(code: str, u=Depends(role(*TEACH)), con=Depends(con_l)):
        r = _sess(con, code, u["id"])
        st = json.loads(r["state"])
        ans = con.execute("SELECT answer, correct, name FROM jonli_javob WHERE code=? AND qn=?", (r["code"], r["qn"])).fetchall()
        n = con.execute("SELECT COUNT(*) FROM jonli_qatnash WHERE code=?", (r["code"],)).fetchone()[0]
        counts: dict[str, int] = {}
        for a in ans:
            counts[a["answer"]] = counts.get(a["answer"], 0) + 1
        words: dict[str, int] = {}
        if st.get("kind") == "open":
            for a in ans:
                for w in re.findall(r"[\wʻ‘’'-]{3,}", (a["answer"] or "").lower()):
                    words[w] = words.get(w, 0) + 1
        return {"code": r["code"], "active": bool(r["active"]), "qn": r["qn"], "state": st, "joined": n, "answered": len(ans),
                "counts": counts, "texts": [a["answer"] for a in ans][:60] if st.get("kind") == "open" else [],
                "words": sorted(words.items(), key=lambda x: -x[1])[:40], "board": _board(con, r["code"])}

    @app.post("/api/jonli/{code}/join", tags=["Jonli dars"])
    def live_join(code: str, u=Depends(role(*ANY)), con=Depends(con_l)):
        r = _sess(con, code)
        if not r["active"]:
            raise HTTPException(400, "Bu jonli dars yakunlangan")
        con.execute("INSERT OR IGNORE INTO jonli_qatnash(code,user_id,name,at) VALUES(?,?,?,?)", (r["code"], u["id"], _name(u), _now()))
        con.commit()
        return {"ok": True, "code": r["code"], "title": r["title"]}

    @app.get("/api/jonli/{code}/state", tags=["Jonli dars"])
    def live_state(code: str, u=Depends(role(*ANY)), con=Depends(con_l)):
        r = _sess(con, code)
        st = json.loads(r["state"])
        mine = con.execute("SELECT answer, correct, points FROM jonli_javob WHERE code=? AND qn=? AND user_id=?", (r["code"], r["qn"], u["id"])).fetchone()
        left = None
        if st.get("sec") and r["started"]:
            left = max(0, int(st["sec"] - (_t.time() - r["started"])))
        board = _board(con, r["code"], 200)
        me = next(({"rank": i + 1, **b} for i, b in enumerate(board) if b["uid"] == u["id"]), None)
        return {"active": bool(r["active"]), "qn": r["qn"], "title": r["title"], "state": _public_state(st, bool(st.get("reveal"))),
                "reveal": bool(st.get("reveal")), "left": left, "mine": dict(mine) if mine else None, "me": me,
                "top": [{k: b[k] for k in ("name", "points")} for b in board[:5]]}

    @app.post("/api/jonli/{code}/answer", tags=["Jonli dars"])
    def live_answer(code: str, body: dict = Body(...), u=Depends(role(*ANY)), con=Depends(con_l)):
        r = _sess(con, code)
        st = json.loads(r["state"])
        if not r["active"] or st.get("kind") in (None, "none"):
            raise HTTPException(400, "Hozir savol yo‘q")
        if st.get("reveal"):
            raise HTTPException(400, "Javob qabul qilish tugadi")
        el = _t.time() - (r["started"] or _t.time())
        if st.get("sec") and el > st["sec"] + 2:
            raise HTTPException(400, "Vaqt tugadi")
        ans = _clean(str(body.get("answer") if body.get("answer") is not None else ""))[:300]
        if not ans:
            raise HTTPException(400, "Javob bo‘sh")
        correct, pts = None, 0
        if st["kind"] in ("quiz", "tf") and st.get("a") is not None:
            correct = int(str(ans) == str(st["a"]))
            if correct:  # tezlik uchun bonus: 500–1000 ball
                lim = st.get("sec") or 30
                pts = int(500 + 500 * max(0.0, 1 - el / lim))
        elif st["kind"] in ("open", "pulse"):
            pts = 100
        con.execute("INSERT OR IGNORE INTO jonli_qatnash(code,user_id,name,at) VALUES(?,?,?,?)", (r["code"], u["id"], _name(u), _now()))
        cur = con.execute("INSERT OR IGNORE INTO jonli_javob(code,qn,user_id,name,answer,correct,points,ms,at) VALUES(?,?,?,?,?,?,?,?,?)",
                          (r["code"], r["qn"], u["id"], _name(u), ans, correct, pts, int(el * 1000), _now()))
        con.commit()
        if not cur.rowcount:
            raise HTTPException(400, "Siz bu savolga javob bergansiz")
        return {"ok": True}


# ================================================================== SUN’IY INTELLEKT: bitta kalit serverda (administrator bir marta kiritadi)
GEM = "https://generativelanguage.googleapis.com/v1beta/"
AI_DAY_LIMIT = 150  # bir o‘qituvchi uchun kunlik so‘rovlar


AUTH_MODES = ("h", "q", "b")  # x-goog-api-key sarlavhasi, ?key=, Authorization: Bearer (yangi «AQ.» kalitlari uchun)


def _auth(path: str, key: str, mode: str):
    from urllib.parse import quote
    if mode == "q":
        return GEM + path + ("&" if "?" in path else "?") + "key=" + quote(key, safe=""), {}
    if mode == "b":
        return GEM + path, {"Authorization": "Bearer " + key}
    return GEM + path, {"x-goog-api-key": key}


def _gem_get(path: str, key: str, mode: str = "h"):
    import urllib.request
    url, h = _auth(path, key, mode)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def _gem_err(e) -> str:
    try:
        j = json.loads(e.read().decode("utf-8"))
        m = (j.get("error") or {}).get("message") or str(e)
    except Exception:  # noqa: BLE001
        m = str(e)
    if "API key not valid" in m or "API_KEY_INVALID" in m:
        return "Google kalitni qabul qilmadi (kalit noto‘g‘ri)."
    return m[:300]


def detect_auth(key: str) -> str:
    """Kalit qaysi usulda qabul qilinishini aniqlaydi (eski AIza… va yangi AQ.… formatlari)."""
    import urllib.error
    last = None
    for m in AUTH_MODES:
        try:
            _gem_get("models?pageSize=1", key, m)
            return m
        except urllib.error.HTTPError as e:
            last = e
            if e.code not in (400, 401, 403):
                raise
    raise last


def pick_models(key: str, mode: str = "h") -> list[str]:
    j = _gem_get("models?pageSize=200", key, mode)
    ok = [m["name"] for m in j.get("models", []) if "generateContent" in (m.get("supportedGenerationMethods") or [])
          and "gemini" in m["name"] and not re.search(r"image|tts|audio|live|embed|vision|thinking-exp|learnlm|robotics|computer", m["name"])]

    def score(n):
        v = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
        return ((float(v.group(1)) if v else 0) * 10 + (3 if "flash" in n else 0) + (1 if "pro" in n else 0)
                - (2 if "lite" in n else 0) - (1.5 if re.search(r"preview|exp", n) else 0) - (0.5 if re.search(r"-\d{3}$", n) else 0))
    return sorted(ok, key=score, reverse=True)


def gem_generate(key: str, model: str, prompt: str, as_json: bool, mode: str = "h") -> str:
    import urllib.request
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7, "maxOutputTokens": 32768}}
    if as_json:
        body["generationConfig"]["responseMimeType"] = "application/json"
    url, h = _auth(f"{model}:generateContent", key, mode)
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json", **h}, method="POST")
    with urllib.request.urlopen(req, timeout=170) as r:
        j = json.loads(r.read().decode("utf-8"))
    parts = (((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
    return "".join(p.get("text", "") for p in parts if not p.get("thought"))


def register_ai(app, role, get_con):
    import urllib.error
    from fastapi import Body, Depends, HTTPException, Request
    from . import db as _db
    TEACH = ("oqituvchi", "rahbariyat", "admin")
    use: dict = {}

    def can_set(con, u, request) -> bool:
        if u["role"] == "admin":
            return True
        try:
            from . import main as M
            org = M.SEC.session_origin(con, request.cookies.get(M.COOKIE))
            return bool(org)
        except Exception:  # noqa: BLE001
            return False

    @app.get("/api/taqdimot/ai/ulanish", tags=["Taqdimot"])
    def ai_conn(u=Depends(role(*TEACH)), con=Depends(get_con)):
        """Brauzer Google’ga to‘g‘ridan-to‘g‘ri ulanadi (foydalanuvchi 2026-12-15 da ruxsat bergan; bepul serverdan POST osilib qoladi)."""
        key = _db.get_setting(con, "gemini_key", "") or ""
        if not key:
            raise HTTPException(400, "Sun’iy intellekt hali ulanmagan (administrator sozlaydi)")
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        k = (u["id"], day)
        if use.get(k, 0) >= AI_DAY_LIMIT * 2:
            raise HTTPException(429, "Bugungi AI so‘rovlar limiti tugadi")
        use[k] = use.get(k, 0) + 1
        return {"key": key, "model": _db.get_setting(con, "gemini_model", "") or "models/gemini-2.5-flash",
                "mode": _db.get_setting(con, "gemini_auth", "") or "h"}

    @app.get("/api/taqdimot/ai/holat", tags=["Taqdimot"])
    def ai_state(request: Request, u=Depends(role(*TEACH)), con=Depends(get_con)):
        k = _db.get_setting(con, "gemini_key", "") or ""
        return {"enabled": bool(k), "model": _db.get_setting(con, "gemini_model", "") or "", "can_set": can_set(con, u, request),
                "key_tail": ("…" + k[-4:]) if k and can_set(con, u, request) else ""}

    @app.put("/api/taqdimot/ai/kalit", tags=["Taqdimot"])
    def ai_set(request: Request, body: dict = Body(...), u=Depends(role(*TEACH)), con=Depends(get_con)):
        if not can_set(con, u, request):
            raise HTTPException(403, "Faqat administrator AI kalitini o‘rnatadi")
        key = re.sub(r"\s+", "", str(body.get("key") or ""))
        if not key:
            _db.set_setting(con, "gemini_key", "")
            con.commit()
            return {"ok": True, "enabled": False}
        if len(key) < 20 or not re.match(r"^[0-9A-Za-z._~+/=-]+$", key):
            raise HTTPException(400, "Bu API kalitiga o‘xshamaydi: aistudio.google.com/apikey sahifasidagi kalitni to‘liq nusxalang.")
        try:
            mode = detect_auth(key)
            models = pick_models(key, mode)
        except urllib.error.HTTPError as e:
            raise HTTPException(400, _gem_err(e))
        except Exception as e:  # noqa: BLE001
            raise HTTPException(502, f"Google bilan aloqa yo‘q: {e}")
        if not models:
            raise HTTPException(400, "Mos Gemini modeli topilmadi")
        _db.set_setting(con, "gemini_key", key)
        _db.set_setting(con, "gemini_auth", mode)
        _db.set_setting(con, "gemini_model", models[0])
        con.commit()
        return {"ok": True, "enabled": True, "model": models[0]}

    @app.post("/api/taqdimot/ai", tags=["Taqdimot"])
    def ai_call(body: dict = Body(...), u=Depends(role(*TEACH)), con=Depends(get_con)):
        key = _db.get_setting(con, "gemini_key", "") or ""
        if not key:
            raise HTTPException(400, "Sun’iy intellekt hali ulanmagan (administrator sozlaydi)")
        prompt = str(body.get("prompt") or "")[:60000]
        if not prompt.strip():
            raise HTTPException(400, "Bo‘sh so‘rov")
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        k = (u["id"], day)
        if use.get(k, 0) >= AI_DAY_LIMIT:
            raise HTTPException(429, "Bugungi AI so‘rovlar limiti tugadi")
        use[k] = use.get(k, 0) + 1
        model = _db.get_setting(con, "gemini_model", "") or "models/gemini-2.5-flash"
        amode = _db.get_setting(con, "gemini_auth", "") or "h"
        try:
            txt = gem_generate(key, model, prompt, bool(body.get("json")), amode)
        except urllib.error.HTTPError as e:
            msg = _gem_err(e)
            if e.code == 404:  # model eskirgan bo‘lsa – yangisini tanlab qayta urinish
                try:
                    model = pick_models(key, amode)[0]
                    _db.set_setting(con, "gemini_model", model)
                    con.commit()
                    txt = gem_generate(key, model, prompt, bool(body.get("json")), amode)
                except Exception:  # noqa: BLE001
                    raise HTTPException(502, "AI: " + msg)
            else:
                raise HTTPException(429 if e.code == 429 else 502, "AI: " + ("Google limiti tugadi, birozdan keyin urinib ko‘ring" if e.code == 429 else msg))
        except Exception as e:  # noqa: BLE001
            raise HTTPException(502, f"AI bilan aloqa yo‘q: {e}")
        if not txt:
            raise HTTPException(502, "AI javob bermadi, qayta urinib ko‘ring")
        return {"text": txt}

"""So‘rovnomalar: shakl yaratish, tayyor savollarni fayldan yuklash, maqsadli yuborish
(talaba, o‘qituvchi, guruh, yo‘nalish, kurs, kafedra, dekanat/fakultet, rol), javoblarni yig‘ish,
natijalarni baholash, kesimlar bo‘yicha tahlil va SWOT tahlil.

Etika qoidalari (T1–T8 bilan mos):
- anonim so‘rovnomada javob foydalanuvchiga bog‘lanmaydi: kim topshirgani alohida jadvalda (survey_done),
  javob esa faqat guruh/fakultet/rol kesimi bilan saqlanadi;
- kesim bo‘yicha natija javoblar soni min_n dan kam bo‘lsa ko‘rsatilmaydi (qayta identifikatsiyadan himoya).
"""
from __future__ import annotations

import io
import json
import re
import statistics
import zipfile
from xml.etree import ElementTree as ET

TYPES = ("single", "multi", "scale", "yesno", "text", "rating", "reaction", "vote", "quiz", "matrix", "file", "number")
SCORED = ("scale", "yesno", "rating", "reaction", "quiz", "matrix")  # indeksga kiradigan (0–100) turlar
CHOICE = ("single", "yesno", "scale", "rating", "reaction", "vote", "quiz")  # bitta variant tanlanadigan turlar
RATING5 = ["1", "2", "3", "4", "5"]
REACTIONS = ["😡 Juda yomon", "🙁 Yomon", "😐 O‘rtacha", "🙂 Yaxshi", "😍 A’lo"]
FILE_KINDS = {"any": "Har qanday (Word, PDF, rasm)", "doc": "Word hujjat", "pdf": "PDF", "image": "Rasm (foto)"}
FILE_MIME = {"doc": ("application/msword", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
             "pdf": ("application/pdf",), "image": ("image/jpeg", "image/png", "image/webp", "image/gif")}
SWOT = ("ichki", "tashqi", "S", "W", "O", "T")
SCALE5 = ["Mutlaqo qo‘shilmayman", "Qo‘shilmayman", "Betaraf", "Qo‘shilaman", "To‘liq qo‘shilaman"]
YESNO = ["Ha", "Yo‘q"]
TYPE_WORDS = {
    "single": ("single", "bitta", "bir", "radio", "tanlov", "один"),
    "multi": ("multi", "kop", "ko‘p", "ko'p", "bir nechta", "checkbox", "несколько"),
    "scale": ("scale", "shkala", "likert", "baho", "1-5", "шкала"),
    "yesno": ("yesno", "ha/yoq", "ha/yo‘q", "ha-yoq", "да/нет"),
    "text": ("text", "matn", "ochiq", "erkin", "izoh", "yozma", "текст"),
    "rating": ("rating", "reyting", "yulduz", "рейтинг"),
    "reaction": ("reaction", "reaksiya", "emoji", "смайл", "реакция"),
    "vote": ("vote", "ovoz", "saylov", "голос"),
    "quiz": ("quiz", "test", "тест", "викторина"),
    "matrix": ("matrix", "jadval", "matritsa", "таблица", "матрица"),
    "file": ("file", "fayl", "hujjat", "rasm", "foto", "файл"),
    "number": ("number", "son", "raqam", "число"),
}


def norm_type(v: str, has_options: bool) -> str:
    s = str(v or "").strip().lower()
    best, blen = None, 0
    for t, words in TYPE_WORDS.items():
        for w in words:
            if s and (s == w or s.startswith(w)) and len(w) > blen:
                best, blen = t, len(w)
    return best or ("single" if has_options else "scale")


def norm_swot(v: str):
    s = str(v or "").strip()
    if not s:
        return None
    up = s.upper()
    if up in ("S", "W", "O", "T"):
        return up
    low = s.lower()
    if low.startswith(("ich", "int", "вну")):
        return "ichki"
    if low.startswith(("tash", "ext", "вне")):
        return "tashqi"
    for k, words in {"S": ("kuchli", "strength"), "W": ("zaif", "weak"), "O": ("imkon", "opportun"), "T": ("xavf", "tahdid", "threat")}.items():
        if low.startswith(words):
            return k
    return None


def clean_question(q: dict) -> dict:
    text = str(q.get("text") or "").strip()
    if not text:
        raise ValueError("Savol matni bo‘sh")
    opts = [str(o).strip() for o in (q.get("options") or []) if str(o).strip()]
    t = q.get("type") if q.get("type") in TYPES else norm_type(q.get("type"), bool(opts))
    ex = q.get("extra") if isinstance(q.get("extra"), dict) else {}
    extra = {}
    if isinstance(ex.get("image"), str) and ex["image"].startswith("data:image/"):
        if len(ex["image"]) > 2_000_000:
            raise ValueError(f"«{text[:40]}»: rasm hajmi 1,5 MB dan oshmasligi kerak")
        extra["image"] = ex["image"]
    if t == "quiz":  # to‘g‘ri javob: extra.correct yoki variant oxirida [+] / (to‘g‘ri)
        corr = ex.get("correct")
        clean = []
        for i, o in enumerate(opts):
            m = re.search(r"\s*(\[\+\]|\(to.g.ri\)|\(\+\))\s*$", o, re.I)
            if m:
                corr = i if corr is None else corr
                o = o[:m.start()].strip()
            clean.append(o)
        opts = clean
        if not isinstance(corr, int) or not 0 <= corr < len(opts):
            raise ValueError(f"«{text[:40]}»: test savolida to‘g‘ri javobni belgilang")
        extra["correct"] = corr
    if t == "matrix":
        rows = [str(r).strip()[:200] for r in (ex.get("rows") or []) if str(r).strip()][:20]
        if len(rows) < 2:
            raise ValueError(f"«{text[:40]}»: jadvalli savolda kamida 2 ta qator kerak")
        extra["rows"] = rows
    if t == "file":
        extra["accept"] = ex.get("accept") if ex.get("accept") in FILE_KINDS else "any"
    if t == "number":
        for k in ("min", "max"):
            try:
                if ex.get(k) not in (None, ""):
                    extra[k] = float(ex[k])
            except (TypeError, ValueError):
                pass
    if ex.get("principle") in ("I1", "I2", "I3", "I4", "I5"):  # dissertatsiya instrumenti: tamoyil, blok, omil, teskari savol
        extra["principle"] = ex["principle"]
    if str(ex.get("block") or "") in ("A", "B", "C", "D", "E", "F"):
        extra["block"] = ex["block"]
    if ex.get("factor") in ("shaxsiy", "pedagogik", "institutsional", "texnologik", "ijtimoiy", "meyoriy"):
        extra["factor"] = ex["factor"]
    if ex.get("reverse") and t in ("scale", "rating"):
        extra["reverse"] = 1
    if t in ("single", "multi", "vote", "quiz") and len(opts) < 2:
        raise ValueError(f"«{text[:40]}»: kamida 2 ta variant kerak")
    if t in ("scale", "matrix"):
        opts = opts if len(opts) in (3, 4, 5, 7, 10) else SCALE5
    if t == "rating":
        opts = RATING5
    if t == "reaction":
        opts = REACTIONS
    if t == "yesno":
        opts = YESNO
    if t in ("text", "file", "number"):
        opts = []
    return {"text": text[:1000], "type": t, "options": [o[:300] for o in opts[:20]], "extra": extra,
            "required": 1 if q.get("required", True) not in (0, False, "0", "yo‘q", "yoq", "no") else 0,
            "swot": norm_swot(q.get("swot")) if q.get("swot") not in SWOT else q.get("swot"),
            "section": (str(q.get("section") or "").strip()[:120] or None)}


# ------------------------------------------------------------------ fayldan savollar
def _docx_lines(data: bytes) -> list[str]:
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    root = ET.fromstring(zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml"))
    return ["".join(t.text or "" for t in p.iter(f"{{{ns['w']}}}t")) for p in root.iter(f"{{{ns['w']}}}p")]


def _decode(data: bytes) -> str:
    for enc in ("utf-8-sig", "cp1251", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


Q_START = re.compile(r"^\s*(\d{1,3})\s*[.)]\s*(.+)$")
ROW = re.compile(r"^\s*(?:qator|row|строка)\s*:\s*(.+)$", re.I)
OPT = re.compile(r"^\s*(?:[-–•*]|[a-zA-Zа-яА-Я]\s*[).]|\d{1,2}\s*\))\s*(.+)$")
TAG = re.compile(r"\[([^\]]+)\]")
SECTION = re.compile(r"^\s*(?:#+|bo‘lim:|bo'lim:|blok:|раздел:)\s*(.+)$", re.I)


def parse_text(lines: list[str]) -> tuple[list[dict], list[str]]:
    """Matn/Word formati:
        # Bo‘lim nomi            (ixtiyoriy)
        1. Savol matni [shkala] [ichki]
        2. Savol [bitta]
           a) Variant
           b) Variant
        3. Fikringiz [matn]
    Teglar: [bitta] [ko‘p] [shkala] [ha/yo‘q] [matn] [reyting] [reaksiya] [ovoz] [test] [jadval] [fayl] [son].
    Test savolida to‘g‘ri variant oxiriga [+] qo‘yiladi; jadvalli savol qatorlari «qator: …» ko‘rinishida. SWOT: [ichki] [tashqi] [S] [W] [O] [T], [ixtiyoriy]."""
    out, errs, cur, section = [], [], None, None

    def flush():
        if cur:
            try:
                out.append(clean_question(cur))
            except ValueError as e:
                errs.append(str(e))

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        m = SECTION.match(line)
        if m and not Q_START.match(line):
            flush(); cur = None
            section = m.group(1).strip()
            continue
        m = Q_START.match(line)
        if m:
            flush()
            body = m.group(2)
            tags = [x.strip() for x in TAG.findall(body)]
            text = TAG.sub("", body).strip()
            cur = {"text": text, "options": [], "type": None, "swot": None, "required": True, "section": section, "extra": {"rows": []}}
            for tg in tags:
                low = tg.lower()
                if low in ("ixtiyoriy", "majburiy emas", "optional"):
                    cur["required"] = False
                elif norm_swot(tg) and (len(tg) == 1 or low.startswith(("ich", "tash"))):
                    cur["swot"] = norm_swot(tg)
                else:
                    cur["type"] = norm_type(tg, False)
            continue
        m = ROW.match(line)
        if cur is not None and m:
            cur["extra"]["rows"].append(m.group(1).strip())
            continue
        m = OPT.match(line)
        if cur is not None and m:
            cur["options"].append(m.group(1).strip())
            continue
        if cur is not None and not cur["options"]:
            cur["text"] += " " + line
    flush()
    for q in out:
        if q["type"] == "scale" and not q["options"]:
            q["options"] = SCALE5
    return out, errs


HEAD = {
    "text": ("savol", "savolmatni", "question", "вопрос"),
    "type": ("turi", "tur", "type", "тип"),
    "options": ("variantlar", "javoblar", "options", "варианты"),
    "required": ("majburiy", "required", "обязательный"),
    "swot": ("swot", "swotguruh", "swotturi"),
    "section": ("bolim", "blok", "section", "раздел"),
}


def _h(s) -> str:
    return re.sub(r"[^a-z0-9а-я]", "", str(s or "").lower().replace("‘", "").replace("'", "").replace("ʻ", ""))


def parse_table(rows: list[list[str]]) -> tuple[list[dict], list[str]]:
    """Excel/CSV: Savol | Turi | Variantlar (; bilan) | Majburiy | SWOT | Bo‘lim.
    Variantlar alohida ustunlarda (A, B, C…) bo‘lishi ham mumkin."""
    if not rows:
        return [], ["Fayl bo‘sh"]
    hdr = [_h(c) for c in rows[0]]
    idx = {}
    for k, keys in HEAD.items():
        for i, h in enumerate(hdr):
            if h in keys:
                idx[k] = i
                break
    if "text" not in idx:
        raise ValueError("Jadvalda «Savol» ustuni bo‘lishi kerak (Savol | Turi | Variantlar | Majburiy | SWOT | Bo‘lim)")
    extra = [i for i, h in enumerate(hdr) if i not in idx.values() and (len(h) == 1 or h.startswith("variant"))]
    out, errs = [], []
    for n, r in enumerate(rows[1:], 2):
        g = lambda k: (str(r[idx[k]]).strip() if k in idx and idx[k] < len(r) and r[idx[k]] is not None else "")
        if not g("text"):
            continue
        opts = [o for o in re.split(r"\s*[;|\n]\s*", g("options")) if o] if g("options") else []
        opts += [str(r[i]).strip() for i in extra if i < len(r) and str(r[i] or "").strip()]
        try:
            out.append(clean_question({"text": g("text"), "type": g("type"), "options": opts, "swot": g("swot"),
                                       "required": g("required") or True, "section": g("section")}))
        except ValueError as e:
            errs.append(f"{n}-qator: {e}")
    return out, errs


def parse_file(filename: str, data: bytes) -> tuple[list[dict], list[str]]:
    name = (filename or "").lower()
    if len(data) > 5 * 1024 * 1024:
        raise ValueError("Fayl hajmi 5 MB dan oshmasligi kerak")
    if name.endswith((".xlsx", ".xlsm")):
        from openpyxl import load_workbook
        ws = load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0]
        rows = [["" if c is None else str(c) for c in r] for r in ws.iter_rows(values_only=True)]
        return parse_table([r for r in rows if any(x.strip() for x in r)])
    if name.endswith(".csv"):
        import csv
        text = _decode(data)
        try:
            dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        return parse_table([r for r in csv.reader(io.StringIO(text), dialect) if any(x.strip() for x in r)])
    if name.endswith(".docx"):
        return parse_text(_docx_lines(data))
    if name.endswith(".txt"):
        return parse_text(_decode(data).splitlines())
    raise ValueError("Fayl turi: .xlsx, .csv, .docx yoki .txt bo‘lishi kerak")


SAMPLE_TXT = """# Ta’lim sifati
1. Darslar mazmuni zamonaviy talablarga javob beradi [shkala] [ichki]
2. O‘qituvchilar talabalarga hurmat bilan munosabatda bo‘ladi [shkala] [ichki]
3. Kutubxona va elektron resurslar yetarli [shkala] [ichki]
# Tashqi muhit
4. Ish beruvchilar bilan amaliyot imkoniyatlari yetarli [shkala] [tashqi]
5. Boshqa OTMlar bilan raqobat bizga xavf tug‘diradi [shkala] [tashqi]
6. Qaysi ta’lim shaklida o‘qiysiz? [bitta]
   a) Kunduzgi
   b) Sirtqi
   c) Kechki
7. Qaysi xizmatlardan foydalanasiz? [ko‘p] [ixtiyoriy]
   a) Kutubxona
   b) Sport zali
   c) Yotoqxona
8. Universitetning eng kuchli tomoni nima? [matn] [S] [ixtiyoriy]
9. Nimani yaxshilash kerak? [matn] [W] [ixtiyoriy]
"""
SAMPLE_CSV = ("Savol;Turi;Variantlar;Majburiy;SWOT;Bo‘lim\n"
              "Darslar mazmuni zamonaviy talablarga javob beradi;shkala;;ha;ichki;Ta’lim sifati\n"
              "Ish beruvchilar bilan amaliyot imkoniyatlari yetarli;shkala;;ha;tashqi;Tashqi muhit\n"
              "Qaysi ta’lim shaklida o‘qiysiz?;bitta;Kunduzgi; Sirtqi; Kechki;ha;;Umumiy\n"
              "Nimani yaxshilash kerak?;matn;;yo‘q;W;Takliflar\n").replace("Kunduzgi; Sirtqi; Kechki", "Kunduzgi|Sirtqi|Kechki")


# ------------------------------------------------------------------ tayyor shablonlar
def _s(text, swot=None, section=None):
    return {"text": text, "type": "scale", "options": SCALE5, "required": 1, "swot": swot, "section": section}


def _t(text, swot=None, section=None):
    return {"text": text, "type": "text", "options": [], "required": 0, "swot": swot, "section": section}


TEMPLATES = {
    "swot_talim": {
        "title": "Ta’lim sifati bo‘yicha SWOT so‘rovnomasi",
        "description": "Universitetning ichki kuchli/zaif tomonlari va tashqi imkoniyat/xavflarini aniqlash.",
        "questions": [
            _s("O‘quv dasturlari zamonaviy va amaliyotga yo‘naltirilgan", "ichki", "Ichki muhit"),
            _s("O‘qituvchilarning kasbiy mahorati yuqori", "ichki", "Ichki muhit"),
            _s("Auditoriya va laboratoriyalar jihozlangan", "ichki", "Ichki muhit"),
            _s("Elektron ta’lim resurslari (LMS, kutubxona) yetarli", "ichki", "Ichki muhit"),
            _s("Baholash tizimi adolatli va shaffof", "ichki", "Ichki muhit"),
            _s("Talabalar fikri boshqaruv qarorlarida hisobga olinadi", "ichki", "Ichki muhit"),
            _s("Ish beruvchilar bilan hamkorlik va amaliyot imkoniyatlari keng", "tashqi", "Tashqi muhit"),
            _s("Xalqaro hamkorlik va akademik almashinuv imkoniyatlari mavjud", "tashqi", "Tashqi muhit"),
            _s("Raqamli texnologiyalar rivoji ta’limga yangi imkoniyat beradi", "tashqi", "Tashqi muhit"),
            _s("Boshqa OTMlar bilan raqobat kuchli emas (xavf past)", "tashqi", "Tashqi muhit"),
            _s("Mehnat bozoridagi o‘zgarishlarga tayyormiz (xavf past)", "tashqi", "Tashqi muhit"),
            _t("Universitetning eng kuchli tomoni nima?", "S", "Ochiq savollar"),
            _t("Qaysi jihatlarni yaxshilash zarur?", "W", "Ochiq savollar"),
            _t("Qanday yangi imkoniyatlardan foydalanish mumkin?", "O", "Ochiq savollar"),
            _t("Qanday tashqi xavflarni ko‘ryapsiz?", "T", "Ochiq savollar"),
        ]},
    "oqituvchi_baholash": {
        "title": "«O‘qituvchi talaba nigohida» so‘rovnomasi",
        "description": "Talabalar o‘qituvchi faoliyatini anonim baholaydi.",
        "questions": [
            _s("O‘qituvchi darsga tayyor holda keladi", "ichki"),
            _s("Mavzuni tushunarli va qiziqarli tushuntiradi", "ichki"),
            _s("Zamonaviy raqamli vositalardan foydalanadi", "ichki"),
            _s("Baholash adolatli va mezonlari oldindan aytiladi", "ichki"),
            _s("Talabalarga hurmat bilan munosabatda bo‘ladi", "ichki"),
            _s("Savollarga o‘z vaqtida javob beradi", "ichki"),
            _t("O‘qituvchiga taklif va istaklaringiz", None),
        ]},
    "raqamli_etika": {
        "title": "Raqamli etika bo‘yicha talabalar so‘rovnomasi",
        "description": "Raqamli etika tamoyillariga amal qilish darajasi (dissertatsiya instrumenti asosida qisqa shakl).",
        "questions": [
            _s("Manbalardan foydalanganda iqtibos keltiraman va plagiatdan saqlanaman", "ichki", "Akademik halollik"),
            _s("Sun’iy intellekt yordamidan foydalanganimni ochiq ko‘rsataman", "ichki", "Akademik halollik"),
            _s("Shaxsiy ma’lumotlarimni (parol, telefon) himoya qilaman", "ichki", "Maxfiylik"),
            _s("Boshqalarning rasm va ma’lumotlarini ruxsatsiz tarqatmayman", "ichki", "Maxfiylik"),
            _s("Onlayn muloqotda hurmat va odob qoidalariga rioya qilaman", "ichki", "Raqamli muloqot"),
            _s("Axborotning ishonchliligini tekshirib, keyin tarqataman", "ichki", "Axborot savodxonligi"),
            _s("Universitet raqamli etika bo‘yicha yetarli bilim beradi", "tashqi", "Muhit"),
            _t("Raqamli etika bo‘yicha qanday mavzularni o‘rganish kerak?", "O"),
        ]},
    "qoniqish": {
        "title": "Talabalarning ta’lim xizmatlaridan qoniqishi",
        "description": "Dekanat, kafedra, kutubxona va boshqa xizmatlar bo‘yicha qisqa so‘rov.",
        "questions": [
            {"text": "Ta’lim shaklingiz", "type": "single", "options": ["Kunduzgi", "Sirtqi", "Kechki", "Masofaviy"], "required": 1, "swot": None, "section": "Umumiy"},
            _s("Dekanat xizmatlaridan qoniqaman", "ichki", "Xizmatlar"),
            _s("Kafedra bilan muloqot qulay", "ichki", "Xizmatlar"),
            _s("Dars jadvali qulay tuzilgan", "ichki", "Xizmatlar"),
            _s("HEMIS va elektron xizmatlar qulay ishlaydi", "ichki", "Xizmatlar"),
            {"text": "Qaysi xizmatlardan foydalanasiz?", "type": "multi", "options": ["Kutubxona", "Sport zali", "Yotoqxona", "Oshxona", "Psixolog"], "required": 0, "swot": None, "section": "Xizmatlar"},
            {"text": "Universitetni do‘stlaringizga tavsiya qilasizmi?", "type": "yesno", "options": YESNO, "required": 1, "swot": None, "section": "Umumiy"},
            _t("Takliflaringiz", "W", "Umumiy"),
        ]},
}

# ------------------------------------------------------------------ dissertatsiya instrumenti (2.3-paragraf, 1-ilova)
FREQ5 = ["Hech qachon", "Kamdan-kam", "Ba’zan", "Tez-tez", "Doimo"]
PRINCIPLES = {"I1": "Maxfiylik va ma’lumotlar himoyasi", "I2": "Akademik halollik", "I3": "Sun’iy intellektdan mas’uliyatli foydalanish",
              "I4": "Raqamli muloqot madaniyati", "I5": "Raqamli farovonlik"}
BLOCKS = {"A": "A. Ijtimoiy-demografik", "B": "B. Bilim", "C": "C. Xulq-atvor", "D": "D. Munosabat", "E": "E. Omillar", "F": "F. Ochiq savollar"}
FACTORS = {"shaxsiy": "Shaxsiy", "pedagogik": "Pedagogik", "institutsional": "Institutsional", "texnologik": "Texnologik",
           "ijtimoiy": "Ijtimoiy-madaniy", "meyoriy": "Me’yoriy-huquqiy"}


def _d(text, opts, block="A", req=1):
    return {"text": text, "type": "single", "options": opts, "required": req, "swot": None, "section": BLOCKS[block], "extra": {"block": block}}


def _b(text, opts, correct, p):
    return {"text": text, "type": "quiz", "options": opts, "required": 1, "swot": None, "section": f"{BLOCKS['B']} · {p}",
            "extra": {"block": "B", "principle": p, "correct": correct}}


def _c(text, p, reverse=False):
    return {"text": text, "type": "scale", "options": FREQ5, "required": 1, "swot": None, "section": f"{BLOCKS['C']} · {p}",
            "extra": {"block": "C", "principle": p, **({"reverse": 1} if reverse else {})}}


def _m(text, p, block="D"):
    return {"text": text, "type": "scale", "options": SCALE5, "required": 1, "swot": None, "section": f"{BLOCKS[block]} · {p}",
            "extra": {"block": block, "principle": p}}


def _f(text, factor, block="E"):
    return {"text": text, "type": "scale", "options": SCALE5, "required": 1, "swot": "tashqi", "section": f"{BLOCKS[block]} · {FACTORS[factor]}",
            "extra": {"block": block, "factor": factor}}


def _o(text):
    return {"text": text, "type": "text", "options": [], "required": 0, "swot": None, "section": BLOCKS["F"], "extra": {"block": "F"}}


TEMPLATES_DISS = {
    "diss_talaba": {
        "title": "Raqamli etika: talabalar so‘rovnomasi (dissertatsiya instrumenti)",
        "description": "O‘quv jarayonida raqamli etika tamoyillariga amal qilish holati. So‘rovnoma anonim; javoblar faqat umumlashtirilgan holda, "
                       "ilmiy maqsadda ishlatiladi. Ishtirok ixtiyoriy.",
        "goal": "Talabalarning besh tamoyil (I1–I5) bo‘yicha raqamli etik kompetensiyasini bilim (B), xulq-atvor (C) va munosabat (D) "
                "komponentlarida o‘lchash, ta’sir etuvchi omillarni (E) aniqlash va REI₀ boshlang‘ich qiymatini hisoblash (2.3-paragraf).",
        "anonymous": True,
        "questions": [
            _d("Kursingiz", ["1-kurs", "2-kurs", "3-kurs", "4-kurs", "Magistratura"]),
            _d("Jinsingiz", ["Erkak", "Ayol"]),
            _d("Ta’lim shaklingiz", ["Kunduzgi", "Sirtqi", "Kechki", "Masofaviy"]),
            _d("Kuniga o‘qish uchun raqamli qurilmalardan necha soat foydalanasiz?", ["2 soatdan kam", "2–4 soat", "4–6 soat", "6 soatdan ko‘p"]),
            _d("Sun’iy intellekt vositalaridan (ChatGPT va h.k.) o‘qishda qanchalik tez-tez foydalanasiz?", FREQ5),
            _b("Guruhdoshingiz parolini so‘radi: «Bir martaga kirib, topshiriqni yuklab qo‘yaman». To‘g‘ri yo‘l qaysi?",
               ["Parolni beraman, u ishonchli odam", "Parolni bermayman, topshiriqni o‘zim yuklashga yordam beraman", "Parolni beraman, keyin o‘zgartiraman"], 1, "I1"),
            _b("Universitet talabalarning onlayn faolligini tahlil qilmoqchi. Etik jihatdan qaysi shart eng muhim?",
               ["Tahlil natijasini ijtimoiy tarmoqda e’lon qilish", "Talabalarni xabardor qilish va ularning roziligini olish", "Faqat a’lochilarni tahlil qilish"], 1, "I1"),
            _b("Mustaqil ishda internetdagi maqoladan bir xatboshi oldingiz. Nima qilish kerak?",
               ["So‘zlarini biroz o‘zgartirsam bo‘ldi", "Iqtibos qilib, manbaga havola beraman", "Hech narsa, internet hammaniki"], 1, "I2"),
            _b("Onlayn test paytida javoblarni guruh chatida almashish nimani buzadi?",
               ["Faqat chat qoidalarini", "Akademik halollikni va baholash adolatini", "Hech narsani, bu jamoaviy ish"], 1, "I2"),
            _b("Referatning bir qismini sun’iy intellekt yordamida yozdingiz. To‘g‘ri yo‘l qaysi?",
               ["SI ishtirokini ko‘rsataman va matnni tekshirib, o‘zim tahrirlayman", "Hech kimga aytmayman", "Butun referatni SI yozdirgani ma’qul"], 0, "I3"),
            _b("SI bergan statistik ma’lumotni ishingizda ishlatmoqchisiz. Avval nima qilasiz?",
               ["Darhol qo‘shaman, SI xato qilmaydi", "Ishonchli manbadan tekshiraman", "Raqamlarni yaxlitlab qo‘yaman"], 1, "I3"),
            _b("Guruh chatida bir talabaning xatosi ustidan kulishmoqda. Raqamli muloqot madaniyatiga mos javob qaysi?",
               ["Men ham qo‘shilaman", "Hurmat bilan to‘xtatishni so‘rayman yoki shaxsan qo‘llab-quvvatlayman", "Skrinshot olib boshqa chatga tarqataman"], 1, "I4"),
            _b("O‘qituvchiga elektron xat yozayotganda qaysi biri to‘g‘ri?",
               ["Mavzusiz, salomlashmasdan yozish", "Mavzu, salomlashish, aniq savol va imzo bilan yozish", "Faqat ovozli xabar yuborish"], 1, "I4"),
            _b("Kechasi soat 01:00 da ham topshiriq ustida ekranda o‘tirish odatiy holga aylandi. Raqamli farovonlik nuqtai nazaridan to‘g‘ri yo‘l?",
               ["Ish vaqtini rejalashtirib, uyqu va ekran vaqtiga chegara qo‘yaman", "Energetik ichimlik ichib davom etaman", "Bu muammo emas"], 0, "I5"),
            _b("Doimiy bildirishnomalar diqqatingizni chalg‘itmoqda. Eng samarali yo‘l?",
               ["Telefonni butunlay tashlab yuborish", "O‘qish vaqtida bildirishnomalarni o‘chirish yoki «Diqqat» rejimini yoqish", "Har bir bildirishnomaga darhol javob berish"], 1, "I5"),
            _c("Turli tizimlar uchun turli parollardan foydalanaman", "I1"),
            _c("Guruhdoshlarimning surati yoki xabarlarini ularning roziligisiz tarqatmayman", "I1"),
            _c("Mustaqil ishlarda foydalangan manbalarimga havola beraman", "I2"),
            _c("Test va topshiriqlarni boshqalarning yordamisiz, mustaqil bajaraman", "I2"),
            _c("SI vositasidan foydalanganimda buni ishda ochiq ko‘rsataman", "I3"),
            _c("SI bergan ma’lumotni boshqa manbalar orqali tekshiraman", "I3"),
            _c("Guruh chatida boshqalarning fikrini hurmat bilan qabul qilaman", "I4"),
            _c("Onlayn muloqotda haqoratli yoki kamsituvchi so‘zlardan saqlanaman", "I4"),
            _c("O‘qish bilan bog‘liq raqamli ishlarni soat 23:00 dan keyin bajaraman", "I5", reverse=True),
            _c("O‘qish vaqtida ijtimoiy tarmoqlar va bildirishnomalarni cheklayman", "I5"),
            _m("Ta’lim muassasasi talabalar haqidagi ma’lumotlarni faqat ularning roziligi bilan tahlil qilishi kerak", "I1"),
            _m("Shaxsiy ma’lumotlarimni himoya qilish o‘zimning ham mas’uliyatim", "I1"),
            _m("Boshqa birovning ishini o‘zimniki sifatida topshirish baholash adolatini buzadi", "I2"),
            _m("Akademik halollik qoidalariga hatto nazorat bo‘lmaganda ham amal qilish kerak", "I2"),
            _m("SI yordamida tayyorlangan ishda SI ishtirokini ko‘rsatish halollik belgisidir", "I3"),
            _m("SI vositalaridan foydalanish qoidalarini bilish har bir talaba uchun zarur", "I3"),
            _m("Onlayn muloqotda ham oflayn muloqotdagi kabi odob qoidalariga amal qilish kerak", "I4"),
            _m("Raqamli muhitda boshqalarning fikrini hurmat qilish ta’lim sifatiga ta’sir qiladi", "I4"),
            _m("Raqamli qurilmalardan foydalanish vaqtini o‘zim nazorat qilishim muhim", "I5"),
            _m("Raqamli farovonlik (uyqu, dam olish, ekran vaqti) o‘qish natijalariga ta’sir qiladi", "I5"),
            _f("Universitetning raqamli etika va akademik halollik qoidalari bilan tanishman", "institutsional"),
            _f("Universitetda shaxsiy ma’lumotlar qanday himoya qilinishi haqida aniq ma’lumot berilgan", "institutsional"),
            _f("O‘qituvchilar topshiriqlarda manbaga havola va SI ishtirokini ko‘rsatishni talab qiladi", "pedagogik"),
            _f("O‘qituvchilar raqamli etika masalalarini darsda muhokama qiladi", "pedagogik"),
            _f("Guruhdoshlarim orasida ko‘chirmachilik qoralanadi", "ijtimoiy"),
            _f("Ta’lim platformalari (HEMIS, LMS) xavfsiz va qulay ishlaydi", "texnologik"),
            _f("Raqamli etika bo‘yicha qonun va me’yoriy hujjatlar talablari menga tushunarli", "meyoriy"),
            _f("Raqamli etikaga oid bilimlarni oshirishga shaxsan qiziqaman", "shaxsiy"),
            _o("O‘qish jarayonida qanday raqamli etik muammolarga duch kelgansiz?"),
            _o("Raqamli etikani o‘quv jarayoniga joriy etish bo‘yicha takliflaringiz"),
        ]},
    "diss_oqituvchi": {
        "title": "Raqamli etika: o‘qituvchilar so‘rovnomasi (dissertatsiya instrumenti)",
        "description": "O‘qituvchilarning raqamli etika tamoyillarini o‘quv jarayoniga joriy etish amaliyoti va ehtiyojlari. So‘rovnoma anonim.",
        "goal": "O‘qituvchilarning besh tamoyil (I1–I5) bo‘yicha amaliyoti (C) va munosabatini (D), institutsional omillar (E) hamda "
                "metodik ehtiyojlarni aniqlash; natijalarni talabalar so‘rovnomasi bilan solishtirish (2.3-paragraf).",
        "anonymous": True,
        "questions": [
            _d("Pedagogik stajingiz", ["5 yilgacha", "5–10 yil", "10–20 yil", "20 yildan ortiq"]),
            _d("Lavozimingiz", ["Stajer-o‘qituvchi / assistent", "Katta o‘qituvchi", "Dotsent", "Professor"]),
            _d("Sun’iy intellekt vositalaridan dars tayyorlashda qanchalik tez-tez foydalanasiz?", FREQ5),
            _c("Talabalar ma’lumotlarini (baho, shaxsiy ma’lumot) faqat ruxsat etilgan kanallar orqali ulashaman", "I1"),
            _c("Talabalar bilan ishlashda ularning shaxsiy ma’lumotlari maxfiyligini ta’minlayman", "I1"),
            _c("Topshiriqlarda manbaga havola berishni talab qilaman va tekshiraman", "I2"),
            _c("Ko‘chirmachilik holatlarida aniq va adolatli tartibni qo‘llayman", "I2"),
            _c("Topshiriqlarda SI vositalaridan foydalanish qoidalarini oldindan tushuntiraman", "I3"),
            _c("Talabalardan SI ishtirokini ochiq ko‘rsatishni talab qilaman", "I3"),
            _c("Onlayn muloqotda (chat, LMS) talabalarga hurmat bilan va o‘z vaqtida javob beraman", "I4"),
            _c("Guruh chatlarida muloqot qoidalarini belgilab qo‘yaman", "I4"),
            _c("Talabalarga kechki va tungi vaqtda topshiriq yoki xabar yuboraman", "I5", reverse=True),
            _c("Topshiriq hajmi va muddatini talabalarning raqamli farovonligini hisobga olib belgilayman", "I5"),
            _m("Raqamli etikani o‘qitish har bir fan o‘qituvchisining vazifasi", "I1"),
            _m("SI davrida akademik halollik qoidalarini qayta ko‘rib chiqish zarur", "I2"),
            _m("SI vositalaridan mas’uliyatli foydalanishni o‘rgatish ta’limning muhim qismi", "I3"),
            _m("O‘qituvchining onlayn muloqot uslubi talabalar uchun namuna bo‘ladi", "I4"),
            _m("Talabalarning raqamli farovonligi ta’lim sifatiga ta’sir qiladi", "I5"),
            _f("Universitetda raqamli etika bo‘yicha yozma qoidalar (siyosat) mavjud va menga ma’lum", "institutsional"),
            _f("Raqamli etika bo‘yicha malaka oshirish imkoniyatlari yetarli", "institutsional"),
            _f("Ko‘chirmachilikni aniqlash va SI ishtirokini baholash uchun ishonchli vositalar mavjud", "texnologik"),
            _f("Hamkasblarim raqamli etika talablariga amal qiladi", "ijtimoiy"),
            _f("Raqamli etika bo‘yicha me’yoriy-huquqiy talablar menga tushunarli", "meyoriy"),
            _o("Raqamli etika bo‘yicha qanday metodik yordam kerak?"),
            _o("Talabalar orasida eng ko‘p uchraydigan raqamli etik muammolar"),
        ]},
}
TEMPLATES.update(TEMPLATES_DISS)

# ------------------------------------------------------------------ maqsadli auditoriya
TARGET_KEYS = ("roles", "users", "groups", "directions", "courses", "faculties", "kafedras", "positions")


def clean_targets(t: dict | None) -> dict:
    t = t or {}
    out = {}
    for k in TARGET_KEYS:
        v = t.get(k) or []
        if not isinstance(v, list):
            v = [v]
        if k in ("users", "groups", "faculties", "courses"):
            v = sorted({int(x) for x in v if str(x).strip().lstrip("-").isdigit()})
        elif k == "roles":
            v = sorted({x for x in v if x in ("talaba", "oqituvchi", "rahbariyat", "admin")})
        else:
            v = sorted({str(x).strip() for x in v if str(x).strip()})
        if v:
            out[k] = v
    return out


def profile(con, user) -> dict:
    """Foydalanuvchining kesim ma’lumotlari: guruh, yo‘nalish, kurs, fakultet, kafedra."""
    d = {"role": user["role"], "group_id": None, "group": None, "direction": None, "course": None,
         "faculty_id": user["faculty_id"] if "faculty_id" in user.keys() else None,
         "kafedra": user["kafedra"] if "kafedra" in user.keys() else None,
         "position": user["position"] if "position" in user.keys() else None, "groups": []}
    if user["student_id"]:
        g = con.execute("""SELECT g.id, g.name, g.direction, g.course, g.faculty_id FROM students s
                           JOIN groups_ g ON g.id=s.group_id WHERE s.id=?""", (user["student_id"],)).fetchone()
        if g:
            d.update(group_id=g["id"], group=g["name"], direction=g["direction"], course=g["course"],
                     faculty_id=g["faculty_id"] or d["faculty_id"], groups=[g["id"]])
    elif user["role"] == "oqituvchi":
        d["groups"] = [r["group_id"] for r in con.execute("SELECT group_id FROM teacher_groups WHERE user_id=?", (user["id"],))]
    return d


def matches(t: dict, user, prof: dict) -> bool:
    if not t:
        return False
    if user["id"] in t.get("users", []):
        return True
    if t.get("roles") and user["role"] not in t["roles"]:
        return False
    sel = [k for k in ("groups", "directions", "courses", "faculties", "kafedras", "positions") if t.get(k)]
    if not sel:
        return bool(t.get("roles"))
    if t.get("groups") and set(prof["groups"]) & set(t["groups"]):
        return True
    if t.get("directions") and prof["direction"] and prof["direction"] in t["directions"]:
        return True
    if t.get("courses") and prof["course"] in t["courses"]:
        return True
    if t.get("faculties") and prof["faculty_id"] in t["faculties"]:
        return True
    if t.get("kafedras") and prof["kafedra"] and prof["kafedra"] in t["kafedras"]:
        return True
    if t.get("positions") and prof["position"] and prof["position"] in t["positions"]:
        return True
    return False


def audience(con, targets: dict) -> list:
    """Maqsadli auditoriyadagi faol foydalanuvchilar ro‘yxati (id, rol, kesim)."""
    out = []
    for u in con.execute("SELECT * FROM users WHERE active=1"):
        p = profile(con, u)
        if matches(targets, u, p):
            out.append((u, p))
    return out


# ------------------------------------------------------------------ javoblarni tekshirish
def validate_answers(questions: list, answers: dict, final: bool = True) -> dict:
    out = {}
    for q in questions:
        a = answers.get(str(q["id"]))
        opts = q["options"]
        ex = q.get("extra") or {}
        if q["type"] in CHOICE:
            if isinstance(a, int) and not isinstance(a, bool) and 0 <= a < len(opts):
                out[str(q["id"])] = a
        elif q["type"] == "matrix":
            rows = ex.get("rows") or []
            if isinstance(a, list):
                v = [x if isinstance(x, int) and 0 <= x < len(opts) else None for x in a[:len(rows)]]
                v += [None] * (len(rows) - len(v))
                if any(x is not None for x in v):
                    if final and q["required"] and None in v:
                        raise ValueError(f"Jadvalning barcha qatorlariga javob bering: «{q['text'][:60]}»")
                    out[str(q["id"])] = v
        elif q["type"] == "number":
            try:
                if a not in (None, ""):
                    x = float(a)
                    if ("min" in ex and x < ex["min"]) or ("max" in ex and x > ex["max"]):
                        raise ValueError(f"«{q['text'][:60]}»: son {ex.get('min', '…')}–{ex.get('max', '…')} oralig‘ida bo‘lishi kerak")
                    out[str(q["id"])] = int(x) if x.is_integer() else round(x, 4)
            except (TypeError, ValueError) as e:
                if "oralig" in str(e):
                    raise
        elif q["type"] == "file":
            if isinstance(a, int) and not isinstance(a, bool) and a > 0:
                out[str(q["id"])] = a
        elif q["type"] == "multi":
            if isinstance(a, list):
                v = sorted({x for x in a if isinstance(x, int) and 0 <= x < len(opts)})
                if v:
                    out[str(q["id"])] = v
        else:
            if isinstance(a, str) and a.strip():
                out[str(q["id"])] = a.strip()[:2000]
        if final and q["required"] and str(q["id"]) not in out:
            raise ValueError(f"Majburiy savolga javob bering: «{q['text'][:60]}»")
    return out


# ------------------------------------------------------------------ tahlil
def level(pct):
    if pct is None:
        return "na"
    return "yuqori" if pct >= 75 else "orta" if pct >= 50 else "past"


def q_score(q, values) -> float | None:
    """0–100 shkalada savol bahosi: shkala – (o‘rtacha−1)/(k−1); ha/yo‘q – «Ha» ulushi."""
    if not values:
        return None
    if q["type"] in ("scale", "rating", "reaction"):
        k = len(q["options"])
        if k <= 1:
            return None
        v = round((statistics.mean(values) / (k - 1)) * 100, 1)
        return round(100 - v, 1) if (q.get("extra") or {}).get("reverse") else v
    if q["type"] == "quiz":
        c = (q.get("extra") or {}).get("correct")
        return round(100 * sum(1 for v in values if v == c) / len(values), 1)
    if q["type"] == "matrix":
        k = len(q["options"])
        flat = [x for v in values for x in v if x is not None]
        return round((statistics.mean(flat) / (k - 1)) * 100, 1) if flat and k > 1 else None
    if q["type"] == "yesno":
        return round(100 * sum(1 for v in values if v == 0) / len(values), 1)
    return None


def analyze(questions: list, responses: list, min_n: int = 5, by: str | None = None) -> dict:
    """responses: [{"answers": {...}, "group":..., "faculty":..., "direction":..., "course":..., "role":...}]"""
    res = []
    for q in questions:
        key = str(q["id"])
        vals = [r["answers"][key] for r in responses if key in r["answers"]]
        item = {"id": q["id"], "text": q["text"], "type": q["type"], "options": q["options"], "swot": q["swot"],
                "section": q["section"], "n": len(vals)}
        item["extra"] = {k: v for k, v in (q.get("extra") or {}).items() if k != "image"}
        if q["type"] in CHOICE:
            cnt = [0] * len(q["options"])
            for v in vals:
                if 0 <= v < len(cnt):
                    cnt[v] += 1
            item["counts"] = cnt
            item["pct"] = [round(100 * c / len(vals), 1) if vals else 0 for c in cnt]
            if q["type"] == "vote" and vals:
                top = max(cnt)
                item["winner"] = [q["options"][i] for i, c in enumerate(cnt) if c == top]
            if q["type"] in ("scale", "rating", "reaction") and vals:
                item["mean"] = round(statistics.mean(v + 1 for v in vals), 2)
                item["sd"] = round(statistics.pstdev(v + 1 for v in vals), 2)
            item["score"] = q_score(q, vals)
            item["level"] = level(item["score"])
        elif q["type"] == "multi":
            cnt = [0] * len(q["options"])
            for v in vals:
                for x in v:
                    cnt[x] += 1
            item["counts"] = cnt
            item["pct"] = [round(100 * c / len(vals), 1) if vals else 0 for c in cnt]
        elif q["type"] == "matrix":
            rows = (q.get("extra") or {}).get("rows") or []
            k = len(q["options"])
            item["rows"] = []
            for ri, rn in enumerate(rows):
                rv = [v[ri] for v in vals if ri < len(v) and v[ri] is not None]
                cnt = [0] * k
                for x in rv:
                    cnt[x] += 1
                sc = round(statistics.mean(rv) / (k - 1) * 100, 1) if rv and k > 1 else None
                item["rows"].append({"text": rn, "n": len(rv), "counts": cnt, "pct": [round(100 * c / len(rv), 1) if rv else 0 for c in cnt],
                                     "mean": round(statistics.mean(x + 1 for x in rv), 2) if rv else None, "score": sc, "level": level(sc)})
            item["score"] = q_score(q, vals)
            item["level"] = level(item["score"])
        elif q["type"] == "number":
            nums = [float(v) for v in vals]
            if nums:
                item.update(mean=round(statistics.mean(nums), 2), median=round(statistics.median(nums), 2), min=min(nums), max=max(nums),
                            sd=round(statistics.pstdev(nums), 2))
        elif q["type"] == "file":
            item["files"] = vals[:500]
        else:
            item["texts"] = vals[:500]
        res.append(item)
    scored = [x["score"] for x in res if x.get("score") is not None]
    index = round(statistics.mean(scored), 1) if scored else None
    out = {"n": len(responses), "index": index, "level": level(index), "questions": res}
    if by:
        out["breakdown"] = breakdown(questions, responses, by, min_n)
    return out


def breakdown(questions, responses, by, min_n=5) -> list:
    groups = {}
    for r in responses:
        groups.setdefault(r.get(by) or "—", []).append(r)
    rows = []
    for name, rs in sorted(groups.items(), key=lambda x: str(x[0])):
        if len(rs) < min_n:
            rows.append({"name": name, "n": len(rs), "hidden": True})
            continue
        scores = []
        per = {}
        for q in questions:
            vals = [r["answers"][str(q["id"])] for r in rs if str(q["id"]) in r["answers"]]
            s = q_score(q, vals)
            if s is not None:
                scores.append(s)
                per[str(q["id"])] = s
        idx = round(statistics.mean(scores), 1) if scores else None
        rows.append({"name": name, "n": len(rs), "index": idx, "level": level(idx), "per": per})
    return rows


SWOT_THRESHOLD = 60.0
STRATEGY = {
    "SO": "Kuchli tomonlardan foydalanib tashqi imkoniyatlarni qo‘lga kiritish (o‘sish strategiyasi).",
    "WO": "Imkoniyatlardan foydalanib zaif tomonlarni bartaraf etish (o‘zgartirish strategiyasi).",
    "ST": "Kuchli tomonlar yordamida tashqi xavflarni kamaytirish (himoya strategiyasi).",
    "WT": "Zaif tomonlar va xavflar kesishmasini minimallashtirish (yashovchanlik strategiyasi).",
}


def swot(analysis: dict, threshold: float = SWOT_THRESHOLD) -> dict:
    """SWOT matritsasi: «ichki» savollar bahosi ≥ chegara – Kuchli (S), aks holda Zaif (W);
    «tashqi» savollar – Imkoniyat (O) yoki Xavf (T). S/W/O/T teglangan ochiq savollar javoblari to‘g‘ridan-to‘g‘ri kiradi."""
    m = {"S": [], "W": [], "O": [], "T": []}
    for q in analysis["questions"]:
        tag = q.get("swot")
        if not tag:
            continue
        if tag in ("ichki", "tashqi") and q.get("score") is not None:
            hi = q["score"] >= threshold
            k = ("S" if hi else "W") if tag == "ichki" else ("O" if hi else "T")
            m[k].append({"text": q["text"], "score": q["score"], "n": q["n"], "kind": "baho"})
        elif tag in m:
            if q.get("texts"):
                for t in q["texts"][:30]:
                    m[tag].append({"text": t, "score": None, "n": 1, "kind": "fikr"})
            elif q.get("score") is not None:
                m[tag].append({"text": q["text"], "score": q["score"], "n": q["n"], "kind": "baho"})
    for k in ("S", "O"):
        m[k].sort(key=lambda x: -(x["score"] or 0))
    for k in ("W", "T"):
        m[k].sort(key=lambda x: (x["score"] if x["score"] is not None else 101))
    def avg(k):
        v = [x["score"] for x in m[k] if x["score"] is not None]
        return round(statistics.mean(v), 1) if v else None
    strengths = {k: avg(k) for k in m}
    strat = []
    for a, b in (("S", "O"), ("W", "O"), ("S", "T"), ("W", "T")):
        if m[a] and m[b]:
            strat.append({"code": a + b, "text": STRATEGY[a + b],
                          "pair": [m[a][0]["text"], m[b][0]["text"]]})
    return {"matrix": m, "avg": strengths, "threshold": threshold, "strategies": strat,
            "counts": {k: len(v) for k, v in m.items()}}


# ------------------------------------------------------------------ tashqi javoblarni import qilish (Google Forms va h.k.)
def import_responses(questions: list, headers: list[str], rows: list[list[str]]) -> tuple[list[dict], list[str]]:
    """Ustun nomi savol matniga mos kelsa, qiymat variant matni yoki raqami bo‘yicha tanlanadi."""
    def k(s):
        return re.sub(r"\W+", "", str(s or "").lower())
    col = {}
    for q in questions:
        for i, h in enumerate(headers):
            if k(h) and (k(h) == k(q["text"]) or k(q["text"]).startswith(k(h)) or k(h).startswith(k(q["text"]))):
                col[q["id"]] = i
                break
    if not col:
        raise ValueError("Fayl ustunlari so‘rovnoma savollariga mos kelmadi (ustun nomi = savol matni bo‘lishi kerak)")
    prof_cols = {f: next((i for i, h in enumerate(headers) if _h(h) in keys), None)
                 for f, keys in {"group": ("guruh", "group"), "faculty": ("fakultet", "faculty"),
                                 "direction": ("yonalish", "mutaxassislik", "direction"), "course": ("kurs", "course"),
                                 "role": ("rol", "role")}.items()}
    out, errs = [], []
    for n, r in enumerate(rows, 2):
        ans = {}
        for q in questions:
            i = col.get(q["id"])
            if i is None or i >= len(r):
                continue
            v = str(r[i] or "").strip()
            if not v:
                continue
            if q["type"] == "text":
                ans[str(q["id"])] = v[:2000]
                continue
            def pick(x):
                x = x.strip()
                for j, o in enumerate(q["options"]):
                    if k(o) == k(x):
                        return j
                if x.isdigit():
                    j = int(x) - 1
                    if 0 <= j < len(q["options"]):
                        return j
                return None
            if q["type"] == "multi":
                v2 = sorted({j for j in (pick(x) for x in re.split(r"[;,]", v)) if j is not None})
                if v2:
                    ans[str(q["id"])] = v2
            else:
                j = pick(v)
                if j is None:
                    errs.append(f"{n}-qator: «{v[:30]}» javobi «{q['text'][:30]}» variantlarida yo‘q")
                else:
                    ans[str(q["id"])] = j
        if ans:
            meta = {f: (str(r[i]).strip() if i is not None and i < len(r) and r[i] is not None else None) for f, i in prof_cols.items()}
            out.append({"answers": ans, **meta})
    return out, errs[:50]


# ------------------------------------------------------------------ Excel eksport
def to_xlsx(survey: dict, questions: list, responses: list, analysis: dict, sw: dict, anonymous: bool) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    hdr_fill, bold = PatternFill("solid", fgColor="1F4E79"), Font(bold=True, color="FFFFFF")

    def head(ws, cols, widths):
        ws.append(cols)
        for i, c in enumerate(ws[ws.max_row], 1):
            c.fill, c.font = hdr_fill, bold
            c.alignment = Alignment(wrap_text=True, vertical="center")
            ws.column_dimensions[c.column_letter].width = widths[i - 1] if i - 1 < len(widths) else 18
        ws.freeze_panes = f"A{ws.max_row + 1}"

    ws = wb.active
    ws.title = "Xulosa"
    ws.append([survey["title"]])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append([f"Javoblar soni: {analysis['n']}", f"Umumiy indeks: {analysis['index'] if analysis['index'] is not None else '—'}%"])
    ws.append([])
    head(ws, ["№", "Bo‘lim", "Savol", "Turi", "Javoblar", "O‘rtacha (1–5)", "Baho, %", "Daraja", "Taqsimot"], [5, 18, 60, 10, 10, 12, 10, 10, 60])
    for i, q in enumerate(analysis["questions"], 1):
        dist = "; ".join(f"{o}: {c} ({p}%)" for o, c, p in zip(q["options"], q.get("counts", []), q.get("pct", [])))
        ws.append([i, q.get("section") or "", q["text"], q["type"], q["n"], q.get("mean"), q.get("score"),
                   {"yuqori": "yuqori", "orta": "o‘rta", "past": "past"}.get(q.get("level"), ""), dist])
    ws2 = wb.create_sheet("Javoblar")
    cols = ([] if anonymous else ["F.I.Sh."]) + ["Rol", "Fakultet", "Yo‘nalish", "Kurs", "Guruh", "Vaqt"] + [q["text"][:80] for q in questions]
    head(ws2, cols, [26, 12, 20, 20, 6, 12, 17] + [24] * len(questions))
    for r in responses:
        row = ([] if anonymous else [r.get("name") or ""]) + [r.get("role") or "", r.get("faculty") or "", r.get("direction") or "",
                                                            r.get("course") or "", r.get("group") or "", r.get("at") or ""]
        for q in questions:
            a = r["answers"].get(str(q["id"]))
            if a is None:
                row.append("")
            elif q["type"] == "multi":
                row.append("; ".join(q["options"][x] for x in a))
            elif q["type"] == "text":
                row.append(a)
            else:
                row.append(q["options"][a])
        ws2.append(row)
    ws3 = wb.create_sheet("SWOT")
    names = {"S": "Kuchli tomonlar (S)", "W": "Zaif tomonlar (W)", "O": "Imkoniyatlar (O)", "T": "Xavflar (T)"}
    fills = {"S": "C6EFCE", "W": "FFC7CE", "O": "DDEBF7", "T": "FFEB9C"}
    head(ws3, ["Kvadrant", "Omil", "Baho, %", "Turi"], [24, 80, 10, 10])
    for k in "SWOT":
        for x in sw["matrix"][k]:
            ws3.append([names[k], x["text"], x["score"], x["kind"]])
            ws3.cell(row=ws3.max_row, column=1).fill = PatternFill("solid", fgColor=fills[k])
    ws3.append([])
    for s in sw["strategies"]:
        ws3.append([s["code"], s["text"] + " Masalan: " + " + ".join(s["pair"])])
    if analysis.get("breakdown"):
        ws4 = wb.create_sheet("Kesim")
        head(ws4, ["Kesim", "Javoblar", "Indeks, %", "Daraja"], [30, 10, 10, 10])
        for b in analysis["breakdown"]:
            ws4.append([b["name"], b["n"], "yashirilgan (n kichik)" if b.get("hidden") else b["index"],
                        "" if b.get("hidden") else b["level"]])
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def dumps(v) -> str:
    return json.dumps(v, ensure_ascii=False)

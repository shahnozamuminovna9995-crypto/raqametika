"""Talabaga natija bo‘yicha shaxsiy tavsiya va yechimlar (dissertatsiyadagi beshta raqamli etika tamoyili asosida).

Ikki xil savol bloki farqlanadi:
  * o‘zini baholash bloklari (tamoyillar: maxfiylik, akademik halollik, SI, muloqot, farovonlik, axborot savodxonligi) –
    past / o‘rta / yuqori darajaga qarab aniq qadamlar va bir haftalik amaliy topshiriq beriladi;
  * xizmat yoki o‘qituvchini baholash bloklari – past baho «muammo» deb olinadi va talabaga yechim yo‘li
    (murojaat toifasi, kimga, qanday) ko‘rsatiladi.
Darajalar dissertatsiyadagi chegaralar bilan bir xil: ≥ 75 yuqori, 50–75 o‘rta, < 50 past (0–100 shkala)."""
from __future__ import annotations

import re

LEVEL_NAME = {"yuqori": "Yuqori daraja", "orta": "O‘rta daraja", "past": "Past daraja – e’tibor bering"}


def level(pct):
    if pct is None:
        return None
    return "yuqori" if pct >= 75 else "orta" if pct >= 50 else "past"


# ---------------------------------------------------------------- tamoyillar (o‘zini baholash)
PRINCIPLES = [
    {"key": "maxfiylik", "title": "Maxfiylik va shaxsiy ma’lumotlar himoyasi",
     "kw": r"maxfiy|shaxsiy ma.lumot|parol|privacy|приват|ruxsatsiz",
     "past": ["Barcha asosiy hisoblaringizda (pochta, HEMIS, ijtimoiy tarmoq) parolni kamida 12 belgili, har biri uchun alohida qiling.",
              "Telefon va pochtada ikki bosqichli autentifikatsiyani yoqing – parol o‘g‘irlansa ham hisob himoyalanadi.",
              "Boshqa odamning rasmi, xabari yoki raqamini uning roziligisiz tarqatmang – bu qonun bilan ham taqiqlangan."],
     "orta": ["Ijtimoiy tarmoqlardagi maxfiylik sozlamalarini tekshiring: profil, telefon raqami va joylashuv kimga ko‘rinadi.",
              "Ochiq Wi-Fi tarmog‘ida bank va HEMIS kabi xizmatlarga kirmang."],
     "yuqori": ["Sizning ma’lumot himoyasi bo‘yicha odatlaringiz yaxshi. Guruhdoshlaringizga ikki bosqichli himoyani yoqishda yordam bering."],
     "task": "Shu hafta: 3 ta asosiy hisobingizda parolni yangilang va ikki bosqichli himoyani yoqing."},
    {"key": "halollik", "title": "Akademik halollik",
     "kw": r"halol|plagiat|iqtibos|ko.chir|честн|integrity",
     "past": ["Har bir yozma ishda foydalangan manbani iqtibos bilan ko‘rsating (muallif, yil, sahifa).",
              "Topshiriqni topshirishdan oldin o‘zingiz antiplagiat tekshiruvidan o‘tkazing; o‘xshashlik yuqori bo‘lsa, fikrni o‘z so‘zingiz bilan qayta yozing.",
              "Tushunmagan mavzuni ko‘chirib yozish o‘rniga o‘qituvchidan maslahat soatida so‘rang."],
     "orta": ["APA yoki GOST iqtibos uslubidan bittasini tanlab, barcha ishlarda bir xil qo‘llang.",
              "Guruh ishlarida har kimning hissasini oldindan kelishib oling va yozib qo‘ying."],
     "yuqori": ["Akademik halollik bo‘yicha natijangiz yuqori. Kurs ishlarida manbalarni to‘g‘ri rasmiylashtirishda guruhdoshlaringizga namuna bo‘ling."],
     "task": "Shu hafta: oxirgi yozma ishingizdagi barcha manbalarni bitta iqtibos uslubida qayta rasmiylashtiring."},
    {"key": "si", "title": "Sun’iy intellektdan mas’uliyatli foydalanish",
     "kw": r"sun.iy intellekt|\bSI\b|\bAI\b|chatgpt|нейрос|ИИ",
     "past": ["SI yozgan matnni o‘z ishingiz sifatida topshirmang; SI dan foydalangan bo‘lsangiz, qayerda va qanday foydalanganingizni ochiq yozing.",
              "SI bergan har bir fakt va manbani asl manbadan tekshiring – SI ko‘pincha mavjud bo‘lmagan manbalarni «to‘qib» chiqaradi.",
              "SI ga shaxsiy yoki boshqalarning maxfiy ma’lumotlarini kiritmang."],
     "orta": ["SI dan g‘oya topish va tushunish uchun foydalaning, yakuniy matnni o‘zingiz yozing.",
              "Fan o‘qituvchisidan SI dan foydalanish qoidalarini aniq so‘rab oling."],
     "yuqori": ["SI dan foydalanishda mas’uliyatli yondashuvingiz yaxshi. Bu tajribani guruhda qisqa taqdimot qilib bo‘lishishingiz mumkin."],
     "task": "Shu hafta: SI dan olingan bitta javobni 2 ta ishonchli manba bilan solishtirib tekshiring."},
    {"key": "muloqot", "title": "Raqamli muloqot madaniyati",
     "kw": r"muloqot|odob|hurmat|kiberbull|xabar|общен|communic",
     "past": ["Xabar yuborishdan oldin uni qayta o‘qing: ohang hurmatli, so‘zlar aniqmi?",
              "Kiberbullingga duch kelsangiz yoki guvoh bo‘lsangiz – javob yozmang, dalillarni (skrinshot) saqlang va platformadagi «Murojaatlar» orqali xabar bering.",
              "O‘qituvchi va xodimlarga rasmiy murojaatda salomlashish, ism va guruhingizni yozing."],
     "orta": ["Guruh chatlarida munozara chiqsa, shaxsga emas, fikrga javob bering.",
              "Kechki va dam olish vaqtida rasmiy xabarlarni zarur bo‘lmasa yubormang."],
     "yuqori": ["Raqamli muloqot madaniyatingiz yuqori. Guruh chatida ijobiy muhitni saqlashda faol bo‘ling."],
     "task": "Shu hafta: bitta rasmiy elektron xat yozing (mavzu, salomlashish, aniq so‘rov, imzo) va uni guruh sardoriga ko‘rsating."},
    {"key": "axborot", "title": "Axborot savodxonligi",
     "kw": r"axborot|ishonchli|yolg.on|fake|manba|информац|media",
     "past": ["Har qanday xabarni tarqatishdan oldin 3 savolni bering: kim yozgan, qachon, qaysi rasmiy manba tasdiqlaydi?",
              "Sarlavhaga emas, matnning o‘ziga va sanasiga qarang; rasmni teskari qidiruv bilan tekshiring.",
              "Ilmiy ishlarda faqat ilmiy bazalardagi (Scopus, Web of Science, Google Scholar) manbalardan foydalaning."],
     "orta": ["Har hafta bitta yangilikni ikki mustaqil manbadan tekshirishni odat qiling."],
     "yuqori": ["Axborotni tekshirish ko‘nikmangiz yuqori. Guruhdoshlaringizga yolg‘on xabarlarni aniqlashda yordam bering."],
     "task": "Shu hafta: ijtimoiy tarmoqdagi bitta mashhur xabarni rasmiy manba orqali tekshiring va natijani yozib qo‘ying."},
    {"key": "farovonlik", "title": "Raqamli farovonlik va xavfsizlik",
     "kw": r"farovon|salomat|ekran vaqt|uyqu|stress|charcha|xavfsiz|благопол|wellbeing",
     "past": ["Kunlik ekran vaqtini telefon sozlamalarida ko‘ring va o‘qishdan tashqari vaqtni 1 soatga qisqartirishni maqsad qiling.",
              "Uxlashdan 1 soat oldin telefonni chetga qo‘ying – bu diqqat va o‘zlashtirishga bevosita ta’sir qiladi.",
              "Charchoq yoki stress kuchli bo‘lsa, universitet psixologiga murojaat qiling – bu bepul va maxfiy."],
     "orta": ["Har 50 daqiqa ekran oldida ishlagandan keyin 10 daqiqa tanaffus qiling.",
              "Bildirishnomalarni faqat zarur ilovalar uchun qoldiring."],
     "yuqori": ["Raqamli farovonlik bo‘yicha odatlaringiz sog‘lom. Shu muvozanatni imtihon davrida ham saqlang."],
     "task": "Shu hafta: 7 kun davomida kunlik ekran vaqtini yozib boring va eng ko‘p vaqt olgan ilovani cheklang."},
]

# ---------------------------------------------------------------- xizmat / o‘qituvchi baholash bloklari
SERVICES = [
    (r"dekanat", "oquv", "Dekanat xizmati", "Muammoni aniq yozib, «Murojaatlar» bo‘limida «O‘quv jarayoni» toifasida yuboring – dekanat javob berishi shart."),
    (r"jadval", "dars_jadvali", "Dars jadvali", "Jadvaldagi noqulaylikni (qaysi kun, qaysi para) «Murojaatlar → Dars jadvali» orqali yozing."),
    (r"baho|adolat|mezon", "baholash", "Baholash", "Natijangiz yoki mezonlar bo‘yicha e’tirozingizni «Test izohlarim» yoki «Murojaatlar → Baholash» orqali yuboring."),
    (r"o.qituvchi|darsga|tushuntir|mavzu", "oqituvchi", "O‘qituvchi faoliyati", "Fikringiz anonim tarzda rahbariyatga yetkaziladi. Aniq taklifingiz bo‘lsa, «Murojaatlar → O‘qituvchi» orqali yozing."),
    (r"hemis|elektron|tizim|platforma|internet|wi-?fi", "texnik", "Elektron xizmatlar", "Texnik muammoni (qaysi sahifa, qanday xato) «Murojaatlar → Texnik» orqali yuboring, iloji bo‘lsa skrinshot qo‘shing."),
    (r"yotoqxona", "yotoqxona", "Yotoqxona", "Yotoqxonadagi muammoni «Murojaatlar → Yotoqxona» orqali yozing."),
    (r"to.lov|kontrakt|stipend", "moliya", "Moliya", "To‘lov yoki kontrakt masalasini «Murojaatlar → Moliya» orqali buxgalteriyaga yuboring."),
    (r"kafedra", "oquv", "Kafedra bilan muloqot", "Kafedraga savolingizni «Murojaatlar → O‘quv jarayoni» orqali yuboring."),
    (r"universitet|muhit|bilim beradi", "oquv", "Universitet muhiti", "Taklifingizni «Murojaatlar → Boshqa» orqali yozing – rahbariyat ko‘rib chiqadi."),
]


def _principle(text):
    for p in PRINCIPLES:
        if re.search(p["kw"], text or "", re.I):
            return p
    return None


def _service(text):
    for kw, cat, title, how in SERVICES:
        if re.search(kw, text or "", re.I):
            return {"category": cat, "title": title, "how": how}
    return None


def _q_pct(q, v):
    """Bitta javobning 0–100 bahosi: shkala (k variant) – v/(k−1); ha/yo‘q – «Ha» = 100."""
    if v is None:
        return None
    if q["type"] in ("scale", "rating", "reaction"):
        k = len(q["options"] or [])
        return 100.0 * v / (k - 1) if k > 1 else None
    if q["type"] == "quiz":
        return 100.0 if v == (q.get("extra") or {}).get("correct") else 0.0
    if q["type"] == "matrix":
        k = len(q["options"] or [])
        vals = [x for x in v if x is not None] if isinstance(v, list) else []
        return 100.0 * sum(vals) / len(vals) / (k - 1) if vals and k > 1 else None
    if q["type"] == "yesno":
        return 100.0 if v == 0 else 0.0
    return None


def survey_feedback(questions, answers):
    """Talabaning o‘z javoblari bo‘yicha bloklar kesimida natija va tavsiyalar."""
    blocks = {}
    for q in questions:
        v = answers.get(str(q["id"]))
        pct = _q_pct(q, v)
        if pct is None:
            continue
        p = _principle(q.get("section") or "") or _principle(q["text"])
        key = ("p", p["key"]) if p else ("s", q.get("section") or "")
        b = blocks.setdefault(key, {"p": p, "section": q.get("section"), "vals": [], "low": []})
        b["vals"].append(pct)
        if pct < 50:
            b["low"].append(q["text"])
    out = []
    for (kind, _), b in blocks.items():
        pct = round(sum(b["vals"]) / len(b["vals"]), 1)
        lv = level(pct)
        if kind == "p":
            p = b["p"]
            out.append({"kind": "tamoyil", "title": p["title"], "pct": pct, "level": lv, "level_name": LEVEL_NAME[lv],
                        "steps": p[lv], "task": p["task"] if lv != "yuqori" else None, "low": b["low"][:5]})
        else:
            probs = []
            for t in b["low"]:
                s = _service(t) or _service(b["section"] or "") or {"category": "boshqa", "title": "Boshqa", "how": "Muammoni «Murojaatlar» bo‘limida yozing – rahbariyat ko‘rib chiqadi."}
                probs.append({"question": t, **s})
            title = b["section"] or "Umumiy baholash"
            out.append({"kind": "baholash", "title": title, "pct": pct, "level": lv, "level_name": LEVEL_NAME[lv], "problems": probs[:6],
                        "steps": ["Siz bu bo‘limdan qoniqasiz. Fikringiz rahbariyatga umumlashgan holda yetkaziladi."] if lv == "yuqori" else
                                 ["Javoblaringiz umumlashgan holda rahbariyatga yetkaziladi va yaxshilash rejasiga kiritiladi."] +
                                 (["Quyidagi masalalar bo‘yicha o‘zingiz ham murojaat yuborishingiz mumkin – shunda javob aynan sizga qaytadi."] if probs else [])})
    out.sort(key=lambda x: x["pct"])
    scored = [x["pct"] for x in out]
    total = round(sum(scored) / len(scored), 1) if scored else None
    return {"index": total, "level": level(total), "blocks": out}


# ---------------------------------------------------------------- fan testi natijasi
def test_feedback(score, pass_pct, wrong_by_diff, total, qaydnoma=None, practice=False, max_attempts=1):
    """score – foiz; wrong_by_diff – {"oson": n, "orta": n, "qiyin": n, "noma": n} noto‘g‘ri javoblar soni."""
    wrong = sum(wrong_by_diff.values())
    steps = []
    if score >= 86:
        head, lv = "A’lo natija! Mavzuni chuqur o‘zlashtirgansiz.", "yuqori"
        steps.append("Bilimingizni mustahkamlash uchun qiyin savollardagi xatolaringizni tahlil qiling.")
        steps.append("Fan bo‘yicha olimpiada yoki ilmiy to‘garakda qatnashishni o‘ylab ko‘ring.")
    elif score >= 71:
        head, lv = "Yaxshi natija. A’lo bahoga oz qoldi.", "yuqori"
        steps.append(f"{wrong} ta xato javobingizni pastdagi «Javoblar tahlili»dan ko‘rib chiqing – har biri uchun to‘g‘ri javob sababini yozing.")
    elif score >= pass_pct:
        head, lv = "Testdan o‘tdingiz, lekin bilimni mustahkamlash kerak.", "orta"
        steps.append("Xato javob bergan savollaringiz mavzularini darslik yoki ma’ruza matnidan qayta o‘qing.")
        steps.append("Mashq testi ochiq bo‘lsa, uni 2–3 marta ishlab chiqing: mashqda javob darhol tekshiriladi.")
    else:
        head, lv = f"Afsuski, o‘tish chegarasiga ({pass_pct}%) yetmadi – lekin buni tuzatish mumkin.", "past"
        steps.append("Avval «Javoblar tahlili»dagi xato savollarni ko‘rib chiqing va qaysi mavzular ekanini yozib oling.")
        steps.append("Fan o‘qituvchisining maslahat soatiga boring va shu mavzularni so‘rang.")
        steps.append("Mashq testi bo‘lsa, kamida 2 marta 80% dan yuqori natija olguningizcha ishlang.")
    if wrong_by_diff.get("oson"):
        steps.append(f"Oson savollarda {wrong_by_diff['oson']} ta xato bor – bu asosiy tushunchalarni takrorlash kerakligini bildiradi.")
    if wrong_by_diff.get("qiyin") and score >= pass_pct:
        steps.append(f"Qiyin savollardagi {wrong_by_diff['qiyin']} ta xato – chuqurroq o‘rganish uchun yaxshi yo‘nalish.")
    nxt = None
    if not practice and score < pass_pct and qaydnoma:
        if qaydnoma == 1 and max_attempts >= 2:
            nxt = "Keyingi qadam: 2-qaydnoma. Tayyor bo‘lganingizda «Fan testlari» bo‘limidan qayta topshirasiz."
        elif qaydnoma == 2 and max_attempts >= 3:
            nxt = "Keyingi qadam: 3-qaydnoma. U kredit-modul to‘lovi cheki dekanat yoki registrator ofisi tomonidan tasdiqlangandan keyin ochiladi."
        else:
            nxt = "Qayta topshirish imkoniyati qolmadi – dekanatga murojaat qiling."
    steps.append("Natija yoki savol bo‘yicha e’tirozingiz bo‘lsa, «Natijaga izoh / e’tiroz yozish» tugmasidan foydalaning.")
    return {"level": lv, "headline": head, "steps": steps, "next": nxt}

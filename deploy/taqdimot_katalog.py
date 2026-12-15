"""O‘qituvchi uchun taqdimot konstruktori – kataloglar.

100 dizayn (20 rang palitrasi × 5 uslub), fanlar kesimidagi shablonlar, dars turlari (ma’ruza, amaliy,
seminar, laboratoriya) va ularning pedagogik omillari, dars shakllari, slayd maketlari, animatsiyalar
va 24 ta pedagogik o‘yin (interfaol metod).
"""
from __future__ import annotations

# ------------------------------------------------------------------ 100 dizayn
# (nom, fon, sirt, asosiy, urg‘u, matn, xira matn)
PALETTES = [
    ("Okean", "#f4f9ff", "#ffffff", "#1d4ed8", "#06b6d4", "#0f172a", "#475569"),
    ("Zumrad", "#f2fbf6", "#ffffff", "#047857", "#f59e0b", "#0b2318", "#3f5f50"),
    ("Shafaq", "#fff7f2", "#ffffff", "#c2410c", "#db2777", "#2a1308", "#6b4a3b"),
    ("Lavanda", "#f8f5ff", "#ffffff", "#6d28d9", "#ec4899", "#1e1033", "#5b4b75"),
    ("Grafit", "#f5f6f8", "#ffffff", "#334155", "#e11d48", "#0f172a", "#52607a"),
    ("Tun", "#0b1220", "#131c2e", "#60a5fa", "#fbbf24", "#e6edf7", "#9fb0c9"),
    ("Kosmos", "#0f0a1f", "#1b1333", "#a78bfa", "#22d3ee", "#efeaff", "#a99cc9"),
    ("O‘rmon", "#0d1a14", "#132a20", "#34d399", "#fde047", "#e8f7ef", "#93b8a6"),
    ("Qahva", "#faf6f1", "#ffffff", "#7c4a1e", "#0e7490", "#2b1a0c", "#6d5a48"),
    ("Anor", "#fff5f6", "#ffffff", "#be123c", "#7c3aed", "#2a0a12", "#6e4652"),
    ("Samo", "#eef6ff", "#ffffff", "#0369a1", "#16a34a", "#08223a", "#456179"),
    ("Qum", "#fbf8ef", "#ffffff", "#a16207", "#1d4ed8", "#2a2108", "#6b6040"),
    ("Yalpiz", "#effcf9", "#ffffff", "#0f766e", "#e11d48", "#06241f", "#3f645e"),
    ("Akademik", "#f7f7f2", "#ffffff", "#1e3a8a", "#b91c1c", "#111827", "#4b5563"),
    ("Neon", "#09090b", "#18181b", "#22c55e", "#e879f9", "#fafafa", "#a1a1aa"),
    ("Marjon", "#fff6f3", "#ffffff", "#e8590c", "#0d9488", "#2b1206", "#6c4c3e"),
    ("Muz", "#f3fbff", "#ffffff", "#0284c7", "#7c3aed", "#062033", "#48647a"),
    ("Oltin", "#14110a", "#221d10", "#f5c542", "#38bdf8", "#fbf6e6", "#bfb393"),
    ("Bahor", "#f7fdf0", "#ffffff", "#4d7c0f", "#db2777", "#18240a", "#54653e"),
    ("Moviy tun", "#0a1630", "#112247", "#38bdf8", "#f472b6", "#e7f1ff", "#97acd0"),
]
STYLES = [
    ("klassik", "Klassik", "Georgia, 'Times New Roman', serif"),
    ("tolqin", "To‘lqin", "'Segoe UI', Roboto, Arial, sans-serif"),
    ("geometrik", "Geometrik", "'Trebuchet MS', 'Segoe UI', sans-serif"),
    ("gradient", "Gradient", "'Segoe UI', Roboto, Arial, sans-serif"),
    ("minimal", "Minimal", "Verdana, 'Segoe UI', sans-serif"),
]


def designs() -> list[dict]:
    out, n = [], 0
    for s_id, s_name, font in STYLES:
        for p in PALETTES:
            n += 1
            name, bg, sf, pr, ac, tx, mu = p
            out.append({"id": f"d{n:03d}", "name": f"{name} · {s_name}", "palette": name, "style": s_id,
                        "bg": bg, "surface": sf, "primary": pr, "accent": ac, "text": tx, "muted": mu,
                        "font": font, "dark": _dark(bg)})
    return out


def _dark(hexc: str) -> bool:
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (0.299 * r + 0.587 * g + 0.114 * b) < 100


# ------------------------------------------------------------------ slayd maketlari (24)
LAYOUTS = {
    "title": "Titul slayd", "section": "Bo‘lim sarlavhasi", "agenda": "Reja", "goals": "Maqsad va natijalar",
    "bullets": "Matn (bandlar)", "twocol": "Ikki ustun", "compare": "Taqqoslash", "quote": "Iqtibos",
    "timeline": "Vaqt chizig‘i", "steps": "Jarayon bosqichlari", "cycle": "Sikl", "table": "Jadval",
    "chart": "Diagramma", "formula": "Formula", "code": "Dastur kodi", "terms": "Tayanch tushunchalar",
    "problem": "Muammoli savol", "case": "Keys (vaziyat)", "image": "Rasm va izoh", "summary": "Xulosa",
    "questions": "Nazorat savollari", "homework": "Uy vazifasi", "refs": "Adabiyotlar", "game": "Pedagogik o‘yin",
    "safety": "Xavfsizlik qoidalari", "equipment": "Jihoz va materiallar", "results": "Natijalar jadvali",
    "reflection": "Refleksiya", "thanks": "Yakuniy slayd",
}

# ------------------------------------------------------------------ animatsiyalar
ANIMATIONS = {
    "fade": "Paydo bo‘lish", "up": "Pastdan ko‘tarilish", "left": "Chapdan kirish", "right": "O‘ngdan kirish",
    "zoom": "Kattalashish", "pop": "Sakrab chiqish", "flip": "Aylanib ochilish", "rotate": "Burilish",
    "blur": "Xiradan aniqlik", "drop": "Yuqoridan tushish", "type": "Yozuv mashinkasi", "bounce": "Prujina",
    "swing": "Tebranish", "none": "Animatsiyasiz",
}
TRANSITIONS = {"fade": "Silliq almashish", "slide": "Surilish", "zoom": "Yaqinlashish", "flip": "3D aylanish",
               "cube": "Kub", "cover": "Ustiga yopilish", "none": "Almashinuvsiz"}
ANIM_MODES = {"click": "Har bir band klik bilan", "auto": "Avtomatik ketma-ket", "all": "Hammasi birdan"}

# ------------------------------------------------------------------ dars turlari va pedagogik omillar
LESSON_TYPES = {
    "maruza": {
        "name": "Ma’ruza", "minutes": 80, "range": [10, 30], "default": 16, "anim": "click",
        "factors": ["Motivatsiya va muammoli kirish", "Mavzu rejasi va o‘quv maqsadlari (Bloom: bilish, tushunish)",
                    "Tayanch tushunchalar ketma-ketligi", "Ko‘rgazmalilik: sxema, diagramma, misol",
                    "Har 15–20 daqiqada faollashtiruvchi savol", "Xulosa va nazorat savollari", "Adabiyot va mustaqil ish"],
        "structure": [("title", "{mavzu}"), ("agenda", "Ma’ruza rejasi"), ("goals", "O‘quv maqsadlari"),
                      ("problem", "Muammoli savol"), ("terms", "Tayanch tushunchalar"), ("*", ""),
                      ("game", "Faollashtiruvchi topshiriq"), ("summary", "Xulosa"), ("questions", "Nazorat savollari"),
                      ("refs", "Adabiyotlar"), ("thanks", "E’tiboringiz uchun rahmat!")],
        "games": ["blits", "viktorina", "klaster", "bbb", "rost_yolgon", "insert"],
    },
    "amaliyot": {
        "name": "Amaliy mashg‘ulot", "minutes": 80, "range": [8, 25], "default": 12, "anim": "click",
        "factors": ["Nazariy bilimni yangilash (qisqa takrorlash)", "Namuna yechim – bosqichma-bosqich",
                    "Mustaqil mashqlar: oddiydan murakkabga", "Juftlik/guruh ishi", "Baholash mezonlari aniq",
                    "Xatolar tahlili va qayta aloqa", "Uy vazifasi – amaliy topshiriq"],
        "structure": [("title", "{mavzu}"), ("goals", "Mashg‘ulot maqsadi va kutilgan ko‘nikmalar"),
                      ("terms", "Nazariyani takrorlash"), ("steps", "Namuna yechim bosqichlari"), ("*", ""),
                      ("bullets", "Mustaqil mashqlar"), ("table", "Baholash mezonlari"), ("game", "Mustahkamlash o‘yini"),
                      ("homework", "Uy vazifasi"), ("thanks", "Muvaffaqiyat!")],
        "games": ["bosh_joy", "tartib", "juftlik", "zinama", "kim_tez", "viktorina"],
    },
    "seminar": {
        "name": "Seminar", "minutes": 80, "range": [6, 20], "default": 10, "anim": "click",
        "factors": ["Muhokama savollari oldindan beriladi", "Talabalar faolligi – o‘qituvchi moderator",
                    "Rollar: ma’ruzachi, opponent, ekspert", "Dalillash va tanqidiy fikrlash",
                    "Guruh ishi va taqdimot", "Baholash: ishtirok + mazmun", "Refleksiya"],
        "structure": [("title", "{mavzu}"), ("goals", "Seminar maqsadi"), ("agenda", "Muhokama rejasi"),
                      ("problem", "Asosiy muammo"), ("*", ""), ("case", "Vaziyatli masala"), ("compare", "Turli qarashlar"),
                      ("game", "Interfaol metod"), ("table", "Baholash mezonlari"), ("reflection", "Refleksiya"),
                      ("thanks", "Rahmat!")],
        "games": ["debat", "qalpoq6", "keys", "akvarium", "bumerang", "venn"],
    },
    "laboratoriya": {
        "name": "Laboratoriya ishi", "minutes": 80, "range": [8, 22], "default": 12, "anim": "click",
        "factors": ["Ishning maqsadi va gipoteza", "Xavfsizlik texnikasi (majburiy)", "Jihoz, reaktiv va dasturlar",
                    "Ishning borishi – aniq bosqichlar", "O‘lchash va natijalarni jadvalga yozish",
                    "Natijalar tahlili va xatolik", "Hisobot talablari va himoya savollari"],
        "structure": [("title", "{mavzu}"), ("goals", "Ishning maqsadi va vazifalari"), ("safety", "Xavfsizlik qoidalari"),
                      ("equipment", "Jihoz va materiallar"), ("terms", "Nazariy qism"), ("steps", "Ishning borishi"), ("*", ""),
                      ("results", "Natijalar jadvali"), ("chart", "Natijalar grafigi"), ("questions", "Himoya savollari"),
                      ("homework", "Hisobot talablari"), ("thanks", "Ish yakuni")],
        "games": ["tartib", "baliq", "bosh_joy", "rost_yolgon", "sirli_quti", "juftlik"],
    },
}

# ------------------------------------------------------------------ dars shakllari
LESSON_FORMS = {
    "anaviy": {"name": "An’anaviy", "add": [], "desc": "Klassik ketma-ketlik: tushuntirish → misol → mustahkamlash."},
    "interfaol": {"name": "Interfaol", "add": [("game", "Interfaol topshiriq")], "every": 4,
                  "desc": "Har 4 slayddan keyin talabalarni faollashtiruvchi o‘yin/savol qo‘shiladi."},
    "muammoli": {"name": "Muammoli ta’lim", "add": [("problem", "Muammo qo‘yilishi"), ("case", "Yechim izlash")],
                 "desc": "Dars muammoli vaziyatdan boshlanadi, yechim bosqichma-bosqich izlanadi."},
    "keys": {"name": "Keys-stadi", "add": [("case", "Keys: vaziyat"), ("questions", "Keys savollari")],
             "desc": "Real vaziyat tahlili, guruhlarda yechim va himoya."},
    "loyiha": {"name": "Loyiha asosida", "add": [("steps", "Loyiha bosqichlari"), ("table", "Loyiha baholash mezonlari")],
               "desc": "Talabalar loyiha rejasi, bosqichlari va natijasini taqdim etadi."},
    "teskari": {"name": "Teskari sinf (flipped)", "add": [("homework", "Darsgacha topshiriq"), ("questions", "Tekshiruv savollari")],
                "desc": "Nazariya uyda o‘rganiladi, darsda amaliy muhokama va mashq."},
    "masofaviy": {"name": "Masofaviy / onlayn", "add": [("game", "Onlayn tezkor so‘rov")], "every": 5,
                  "desc": "Qisqa bloklar, tez-tez tekshiruv savollari, ekran uchun yirik matn."},
    "aralash": {"name": "Aralash (blended)", "add": [("homework", "Onlayn qism topshirig‘i")],
                "desc": "Auditoriya va onlayn qism birgalikda rejalashtiriladi."},
    "binar": {"name": "Binar dars", "add": [("compare", "Ikki fan nuqtai nazari")],
              "desc": "Ikki fan o‘qituvchisi birgalikda: fanlararo bog‘liqlik."},
    "oyin": {"name": "O‘yin texnologiyasi", "add": [("game", "O‘yin bosqichi"), ("game", "Yakuniy o‘yin")],
             "desc": "Dars o‘yin bosqichlari asosida quriladi."},
}

# ------------------------------------------------------------------ fanlar kesimi
SUBJECTS = {
    "umumiy": {"name": "Umumiy", "icon": "📘", "layouts": ["bullets", "twocol", "image"], "palette": "Okean", "games": []},
    "matematika": {"name": "Matematika", "icon": "∑", "layouts": ["formula", "steps", "chart"], "palette": "Akademik",
                   "games": ["bosh_joy", "kim_tez", "zinama"], "tip": "Formulalar, isbot va namunaviy yechim bosqichlari."},
    "informatika": {"name": "Informatika / IT", "icon": "💻", "layouts": ["code", "steps", "table"], "palette": "Neon",
                    "games": ["tartib", "bosh_joy", "sirli_soz"], "tip": "Kod bloklari, algoritm bosqichlari, natija jadvali."},
    "fizika": {"name": "Fizika", "icon": "⚛", "layouts": ["formula", "chart", "steps"], "palette": "Samo",
               "games": ["rost_yolgon", "baliq", "kim_tez"], "tip": "Qonun formulasi, tajriba, grafik."},
    "kimyo": {"name": "Kimyo", "icon": "⚗", "layouts": ["formula", "table", "steps"], "palette": "Yalpiz",
              "games": ["juftlik", "toifa", "xotira"], "tip": "Reaksiya tenglamalari, xossalar jadvali."},
    "biologiya": {"name": "Biologiya", "icon": "🧬", "layouts": ["cycle", "image", "terms"], "palette": "Bahor",
                  "games": ["klaster", "juftlik", "toifa"], "tip": "Sikllar, tuzilma rasmlari, atamalar."},
    "tarix": {"name": "Tarix", "icon": "🏛", "layouts": ["timeline", "quote", "compare"], "palette": "Qahva",
              "games": ["tartib", "insert", "venn"], "tip": "Vaqt chizig‘i, manbadan iqtibos, davrlarni taqqoslash."},
    "til": {"name": "Til va adabiyot", "icon": "✒", "layouts": ["quote", "terms", "twocol"], "palette": "Lavanda",
            "games": ["anagramma", "sirli_soz", "bosh_joy"], "tip": "Iqtibos, lug‘at, matn tahlili."},
    "iqtisodiyot": {"name": "Iqtisodiyot", "icon": "📈", "layouts": ["chart", "table", "compare"], "palette": "Oltin",
                    "games": ["keys", "toifa", "debat"], "tip": "Ko‘rsatkichlar jadvali, diagramma, keys."},
    "pedagogika": {"name": "Pedagogika va psixologiya", "icon": "🧠", "layouts": ["cycle", "compare", "case"], "palette": "Shafaq",
                   "games": ["bbb", "qalpoq6", "bumerang"], "tip": "Modellar, yondashuvlarni taqqoslash, pedagogik vaziyat."},
    "huquq": {"name": "Huquq", "icon": "⚖", "layouts": ["case", "quote", "steps"], "palette": "Grafit",
              "games": ["keys", "debat", "rost_yolgon"], "tip": "Normadan iqtibos, kazus, protsessual bosqichlar."},
    "tibbiyot": {"name": "Tibbiyot", "icon": "⚕", "layouts": ["steps", "table", "image"], "palette": "Muz",
                 "games": ["keys", "tartib", "juftlik"], "tip": "Klinik holat, algoritm, ko‘rsatkichlar jadvali."},
    "muhandislik": {"name": "Muhandislik va texnika", "icon": "⚙", "layouts": ["steps", "formula", "image"], "palette": "Grafit",
                    "games": ["baliq", "tartib", "sirli_quti"], "tip": "Sxema, hisob formulasi, texnologik jarayon."},
    "geografiya": {"name": "Geografiya va ekologiya", "icon": "🌍", "layouts": ["image", "chart", "compare"], "palette": "O‘rmon",
                   "games": ["toifa", "venn", "klaster"], "tip": "Xarita/rasm, statistik diagramma, hududlarni taqqoslash."},
    "sanat": {"name": "San’at va musiqa", "icon": "🎨", "layouts": ["image", "quote", "timeline"], "palette": "Marjon",
              "games": ["xotira", "charxpalak", "venn"], "tip": "Asar rasmi, ijodkor iqtibosi, uslublar tarixi."},
    "chet_tili": {"name": "Chet tili", "icon": "🗣", "layouts": ["terms", "twocol", "quote"], "palette": "Anor",
                  "games": ["juftlik", "anagramma", "xotira"], "tip": "Lug‘at juftliklari, dialog, grammatika jadvali."},
    "raqamli_etika": {"name": "Raqamli etika", "icon": "◈", "layouts": ["case", "compare", "terms"], "palette": "Moviy tun",
                      "games": ["keys", "rost_yolgon", "debat"], "tip": "Etik dilemma, tamoyillar, to‘g‘ri/noto‘g‘ri xulq."},
}

# ------------------------------------------------------------------ 24 ta pedagogik o‘yin
# engine – taqdimot ichidagi interfaol mexanizm; needs – kontentdan nima kerak
GAMES = [
    {"id": "viktorina", "name": "Viktorina", "engine": "quiz", "needs": "terms", "min": 10, "bloom": "Bilish",
     "types": ["maruza", "amaliyot", "laboratoriya"], "desc": "Variantli savollar, to‘g‘ri javob animatsiya bilan ochiladi.",
     "steps": ["Savol ekranga chiqadi", "Talabalar variantni tanlaydi (qo‘l ko‘tarish/karta)", "To‘g‘ri javob ochiladi, izoh beriladi"]},
    {"id": "rost_yolgon", "name": "Rost yoki yolg‘on", "engine": "tf", "needs": "facts", "min": 7, "bloom": "Tushunish",
     "types": ["maruza", "laboratoriya", "seminar"], "desc": "Fikr rostmi yoki yolg‘onmi – tez javob va asoslash.",
     "steps": ["Fikr o‘qiladi", "Talabalar ✓ yoki ✗ ko‘rsatadi", "Javob ochilib, sababi tushuntiriladi"]},
    {"id": "juftlik", "name": "Juftini top", "engine": "match", "needs": "terms", "min": 8, "bloom": "Tushunish",
     "types": ["amaliyot", "laboratoriya", "maruza"], "desc": "Tushuncha va ta’rifni moslashtirish.",
     "steps": ["Chapda tushunchalar, o‘ngda ta’riflar", "Juftlikni bosib tanlash", "Hammasi to‘g‘ri bo‘lsa – tabrik"]},
    {"id": "bosh_joy", "name": "Bo‘sh joyni to‘ldir", "engine": "fill", "needs": "facts", "min": 8, "bloom": "Qo‘llash",
     "types": ["amaliyot", "maruza", "laboratoriya"], "desc": "Gapdagi kalit so‘z yashirilgan – topish kerak.",
     "steps": ["Gap bo‘sh joy bilan ko‘rsatiladi", "Talabalar so‘zni aytadi", "So‘z ochiladi"]},
    {"id": "tartib", "name": "To‘g‘ri tartib", "engine": "order", "needs": "steps", "min": 8, "bloom": "Tahlil",
     "types": ["amaliyot", "laboratoriya"], "desc": "Aralashtirilgan bosqichlarni to‘g‘ri ketma-ketlikka keltirish.",
     "steps": ["Bosqichlar aralash chiqadi", "Strelkalar bilan joyini o‘zgartirish", "«Tekshirish» bosiladi"]},
    {"id": "charxpalak", "name": "Charxpalak (omad g‘ildiragi)", "engine": "wheel", "needs": "questions", "min": 10, "bloom": "Qo‘llash",
     "types": ["maruza", "amaliyot", "seminar", "laboratoriya"], "desc": "G‘ildirak aylanadi va tasodifiy savol/talaba tanlanadi.",
     "steps": ["G‘ildirak aylantiriladi", "Tushgan savolga javob beriladi", "Ball yoziladi"]},
    {"id": "anagramma", "name": "Anagramma", "engine": "anagram", "needs": "terms", "min": 7, "bloom": "Bilish",
     "types": ["maruza", "amaliyot"], "desc": "Harflari aralashgan atamani topish (ta’rif yordamida).",
     "steps": ["Aralash harflar va ta’rif chiqadi", "Talabalar atamani topadi", "Javob ochiladi"]},
    {"id": "toifa", "name": "Toifalarga ajrat", "engine": "categorize", "needs": "compare", "min": 10, "bloom": "Tahlil",
     "types": ["amaliyot", "seminar", "maruza"], "desc": "Elementlarni ikki/uch toifaga ajratish.",
     "steps": ["Elementlar aralash beriladi", "Har birini toifaga bosish", "Tekshirish"]},
    {"id": "xotira", "name": "Xotira kartalari", "engine": "memory", "needs": "terms", "min": 10, "bloom": "Bilish",
     "types": ["amaliyot", "maruza"], "desc": "Yopiq kartalardan atama–ta’rif juftini topish.",
     "steps": ["Ikki karta ochiladi", "Juft bo‘lsa – ochiq qoladi", "Barcha juftlar topilguncha"]},
    {"id": "sirli_soz", "name": "Sirli so‘z", "engine": "hangman", "needs": "terms", "min": 8, "bloom": "Bilish",
     "types": ["maruza", "amaliyot"], "desc": "Ta’rif bo‘yicha harfma-harf atamani topish.",
     "steps": ["Ta’rif ko‘rsatiladi", "Talabalar harf aytadi", "So‘z to‘liq ochilguncha"]},
    {"id": "sirli_quti", "name": "Sirli qutilar", "engine": "boxes", "needs": "questions", "min": 10, "bloom": "Qo‘llash",
     "types": ["maruza", "amaliyot", "laboratoriya", "seminar"], "desc": "Raqamli qutilar ichida savollar – guruhlar navbat bilan ochadi.",
     "steps": ["Guruh quti raqamini tanlaydi", "Savol ochiladi", "Javob uchun ball"]},
    {"id": "blits", "name": "Blits-so‘rov", "engine": "blitz", "needs": "questions", "min": 5, "bloom": "Bilish",
     "types": ["maruza", "amaliyot", "seminar"], "desc": "Taymer bilan tezkor savol-javob.",
     "steps": ["Har savolga 15 soniya", "Tez javob", "Oxirida natija"]},
    {"id": "kim_tez", "name": "Kim tezroq?", "engine": "quiz_timer", "needs": "terms", "min": 8, "bloom": "Qo‘llash",
     "types": ["amaliyot", "maruza"], "desc": "Vaqtga qarshi variantli savollar, jamoalar bellashadi.",
     "steps": ["Jamoalar tuziladi", "Har savolga 20 soniya", "Ball jadvali"]},
    {"id": "zinama", "name": "Zinama-zina", "engine": "ladder", "needs": "questions", "min": 10, "bloom": "Qo‘llash → Tahlil",
     "types": ["amaliyot", "maruza"], "desc": "Savollar oddiydan murakkabga – har javob bir pog‘ona yuqoriga.",
     "steps": ["1-pog‘ona – oson savol", "To‘g‘ri javob – yuqoriga", "Cho‘qqiga chiqqan g‘olib"]},
    {"id": "klaster", "name": "Klaster", "engine": "cluster", "needs": "terms", "min": 10, "bloom": "Tahlil",
     "types": ["maruza", "seminar"], "desc": "Markaziy tushunchadan tarmoqlar – fikrlar xaritasi.",
     "steps": ["Markazda mavzu", "Talabalar bog‘liq tushunchalarni aytadi", "Tarmoqlar ekranga qo‘shiladi"]},
    {"id": "bbb", "name": "Bilaman – Bilishni xohlayman – Bildim (BBB)", "engine": "kwl", "needs": "none", "min": 10, "bloom": "Refleksiya",
     "types": ["maruza", "seminar"], "desc": "Dars boshida va oxirida to‘ldiriladigan 3 ustunli jadval.",
     "steps": ["Dars boshida 1–2 ustun", "Dars oxirida 3-ustun", "Natijalar muhokamasi"]},
    {"id": "insert", "name": "INSERT", "engine": "insert", "needs": "facts", "min": 10, "bloom": "Tahlil",
     "types": ["maruza", "seminar"], "desc": "Matnni belgilar bilan o‘qish: ✓ bilardim, + yangi, − boshqacha o‘ylardim, ? savol bor.",
     "steps": ["Fikrlar ro‘yxati chiqadi", "Har biriga belgi qo‘yiladi", "Jadval bo‘yicha muhokama"]},
    {"id": "venn", "name": "Venn diagrammasi", "engine": "venn", "needs": "compare", "min": 10, "bloom": "Tahlil",
     "types": ["seminar", "maruza"], "desc": "Ikki tushunchaning farqli va umumiy jihatlari.",
     "steps": ["Ikki doira – ikki tushuncha", "Farqlar chetga, umumiy o‘rtaga", "Xulosa"]},
    {"id": "baliq", "name": "Baliq skeleti (Fishbone)", "engine": "fishbone", "needs": "steps", "min": 12, "bloom": "Tahlil",
     "types": ["seminar", "laboratoriya"], "desc": "Muammoning sabablarini tizimli tahlil qilish.",
     "steps": ["Boshda muammo", "Suyaklarda sabablar", "Asosiy sabab va yechim"]},
    {"id": "qalpoq6", "name": "Olti qalpoq (de Bono)", "engine": "hats", "needs": "none", "min": 15, "bloom": "Baholash",
     "types": ["seminar"], "desc": "Muammoga 6 xil nuqtai nazardan qarash.",
     "steps": ["Guruhlarga qalpoq rangi beriladi", "Har guruh o‘z nuqtai nazarini aytadi", "Umumiy qaror"]},
    {"id": "debat", "name": "Debat (Pro va Contra)", "engine": "debate", "needs": "compare", "min": 15, "bloom": "Baholash",
     "types": ["seminar"], "desc": "Ikki jamoa tarafdor va qarshi dalillar keltiradi.",
     "steps": ["Tezis e’lon qilinadi", "Pro / Contra dalillari", "Hakamlar xulosasi"]},
    {"id": "keys", "name": "Keys-stadi", "engine": "case", "needs": "none", "min": 20, "bloom": "Baholash",
     "types": ["seminar", "amaliyot"], "desc": "Real vaziyat – guruhlar yechim ishlab chiqadi.",
     "steps": ["Vaziyat bilan tanishish", "Guruhlarda tahlil", "Yechim taqdimoti va baholash"]},
    {"id": "akvarium", "name": "Akvarium", "engine": "steps_game", "needs": "none", "min": 15, "bloom": "Baholash",
     "types": ["seminar"], "desc": "Ichki doira muhokama qiladi, tashqi doira kuzatib baholaydi.",
     "steps": ["Ichki va tashqi doira tuziladi", "Ichki doira muhokamasi (7 daq.)", "Tashqi doira fikri, rollar almashinadi"]},
    {"id": "bumerang", "name": "Bumerang", "engine": "steps_game", "needs": "none", "min": 20, "bloom": "Tushunish → Baholash",
     "types": ["seminar", "maruza"], "desc": "Matn qismlari guruhlarga bo‘linadi, o‘rganib boshqalarga qaytaradi.",
     "steps": ["Matn bo‘laklarga bo‘linadi", "Har guruh o‘z qismini o‘rganadi", "Guruhlar o‘zaro tushuntiradi va savol beradi"]},
]
GAME_BY_ID = {g["id"]: g for g in GAMES}

# ------------------------------------------------------------------ konstruktor funksiyalari (UI uchun ro‘yxat)
FUNCTIONS = [
    ("🎨", "155 620 ta dizayn", "100 ta tayyor + 155 520 ta takrorlanmas generativ dizayn"),
    ("📚", "Fanlar kesimida shablon", "17 fan: maxsus maketlar va o‘yinlar"),
    ("🧑‍🏫", "Dars turiga mos tuzilma", "Ma’ruza, amaliy, seminar, laboratoriya"),
    ("🧩", "Dars shakli", "10 shakl: interfaol, muammoli, keys, flipped…"),
    ("🔢", "Slaydlar soni", "4 dan 60 gacha, avtomatik taqsimlash"),
    ("📐", "Format", "16:9, 4:3, kvadrat"),
    ("✨", "14 animatsiya", "har bir band uchun kirish effekti"),
    ("🔁", "7 o‘tish effekti", "slaydlar orasida"),
    ("⏱", "Animatsiya tezligi va rejimi", "klik bilan / avtomatik / birdan"),
    ("📝", "Matndan taqdimot", "ma’ruza matnini qo‘ysangiz, slaydlarga bo‘lib beradi"),
    ("🤖", "Sun’iy intellekt (Gemini)", "slaydlar, o‘yinlar va matnni AI to‘ldiradi; o‘qituvchi hech narsa sozlamaydi"),
    ("📖", "AI ma’ruza matni", "mavzu bo‘yicha to‘liq matn tayyorlash"),
    ("✏️", "Slayd muharriri", "tahrirlash, qo‘shish, o‘chirish, ko‘chirish"),
    ("🗒", "Ma’ruzachi izohlari", "har slayd uchun notiq matni"),
    ("🖥", "Namoyish rejimi", "to‘liq ekran, klaviatura, taymer, lazer ko‘rsatkich"),
    ("🖊", "Ekranga chizish", "namoyish paytida belgi qo‘yish"),
    ("🎮", "24 pedagogik o‘yin", "mavzuga mos avtomatik taklif"),
    ("❓", "Avtomatik test va savollar", "tushunchalardan viktorina"),
    ("🖼", "Rasm qo‘shish", "kompyuterdan yuklash"),
    ("🎬", "Video darslik", "animatsiyali avtoijro + mikrofon + subtitr → .webm"),
    ("💾", "Kutubxona", "serverda saqlash, nusxa olish"),
    ("⬇", "Eksport", "HTML (oflayn ishlaydi), PowerPoint (.pptx), PDF (chop etish)"),
    ("🏷", "Bloom darajalari", "maqsad va o‘yinlarda"),
    ("🧭", "Pedagogik tahlil", "darsning vaqt taqsimoti va tavsiyalar"),
]

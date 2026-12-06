"""Diagnostik vositalar: bilim testi (B), o‘zini o‘zi baholash so‘rovnomasi (S), SUS.

II bob 2.2–2.3 dagi diagnostik vosita tuzilmasi asosida: har bir tamoyil bo‘yicha
4 ta test topshirig‘i (bitta to‘g‘ri javob) va 3 ta Likert bandi (1 – mutlaqo qo‘shilmayman,
5 – to‘liq qo‘shilaman). Test bali = to‘g‘ri javoblar ulushi × 100; so‘rovnoma bali = bandlar o‘rtachasi.
Muassasa savollarni o‘z sharoitiga moslab almashtirishi mumkin (ma’lumot formati o‘zgarmaydi).
"""

TEST = {
    1: [
        {"q": "Qaysi parol eng xavfsiz hisoblanadi?",
         "o": ["12345678", "Ismingiz va tug‘ilgan yilingiz", "Kamida 12 belgili, harf, raqam va belgilardan iborat noyob parol", "Barcha saytlar uchun bitta murakkab parol"], "a": 2},
        {"q": "Ikki bosqichli autentifikatsiya (2FA) nima uchun kerak?",
         "o": ["Internet tezligini oshirish uchun", "Parol o‘g‘irlangan taqdirda ham hisobni himoya qilish uchun", "Parolni eslab qolmaslik uchun", "Reklamalarni o‘chirish uchun"], "a": 1},
        {"q": "Guruhdoshingizning shaxsiy fotosuratini uning roziligisiz ijtimoiy tarmoqqa joylash…",
         "o": ["Agar surat chiroyli bo‘lsa, ruxsat etiladi", "Shaxsga doir ma’lumotlar himoyasi va maxfiylik qoidalarini buzadi", "Faqat yopiq guruhda mumkin", "Faqat dars vaqtida mumkin"], "a": 1},
        {"q": "Elektron pochtaga «hisobingiz bloklandi, parolni kiriting» degan havola keldi. To‘g‘ri harakat qaysi?",
         "o": ["Havolani ochib, parolni kiritish", "Xatni guruhdoshlarga yuborish", "Havolani ochmasdan, rasmiy sayt yoki IT bo‘limi orqali tekshirish", "Parolni javob xatida yuborish"], "a": 2},
    ],
    2: [
        {"q": "Boshqa muallifning fikrini o‘z so‘zlaringiz bilan bayon qilganda (parafraz) manbani ko‘rsatish kerakmi?",
         "o": ["Yo‘q, chunki so‘zlar o‘zgartirildi", "Ha, g‘oya muallifiga havola berilishi shart", "Faqat to‘g‘ridan-to‘g‘ri iqtibosda kerak", "Faqat kitoblar uchun kerak"], "a": 1},
        {"q": "Qaysi holat plagiat hisoblanadi?",
         "o": ["Iqtibosni qo‘shtirnoqda berib, manbani ko‘rsatish", "Internetdagi matnni manbasiz o‘z ishiga qo‘shish", "O‘z fikrini mustaqil yozish", "O‘qituvchidan maslahat olish"], "a": 1},
        {"q": "Avval topshirilgan o‘z ishingizni yangi kursda ruxsatsiz qayta topshirish…",
         "o": ["O‘z-o‘zini plagiat qilish hisoblanadi", "Har doim ruxsat etiladi", "Faqat sirtqi ta’limda mumkin", "Akademik halollikka aloqasi yo‘q"], "a": 0},
        {"q": "Antiplagiat tizimida o‘xshashlik foizi yuqori chiqsa, eng to‘g‘ri yo‘l qaysi?",
         "o": ["So‘zlarni sinonimlar bilan almashtirib tizimni aldash", "Iqtiboslarni to‘g‘ri rasmiylashtirib, manbalarni ko‘rsatish va matnni mustaqil qayta ishlash", "Ishni boshqa tilga tarjima qilish", "Hech narsa qilmaslik"], "a": 1},
    ],
    3: [
        {"q": "Sun’iy intellekt (SI) yaratgan matndan topshiriqda foydalanganda nima qilish kerak?",
         "o": ["Uni o‘z ishi sifatida topshirish", "Fan/muassasa qoidasiga amal qilib, SI ishtirokini e’tirof etish", "SI matnini yashirish uchun qayta yozish", "Faqat o‘qituvchi so‘rasa aytish"], "a": 1},
        {"q": "SI chatbot keltirgan ilmiy manba va raqamlarga qanday munosabatda bo‘lish to‘g‘ri?",
         "o": ["Har doim to‘g‘ri deb qabul qilish", "Asl manbalar orqali tekshirish, chunki SI noto‘g‘ri ma’lumot «to‘qishi» mumkin", "Faqat ingliz tilidagi javoblarga ishonish", "Manbalarni umuman ko‘rsatmaslik"], "a": 1},
        {"q": "SI vositasiga guruhdoshlarning shaxsiy ma’lumotlari (ism, telefon, baholar) kiritilsa…",
         "o": ["Muammo yo‘q", "Maxfiylik buziladi: ma’lumot uchinchi tomonga uzatiladi", "Faqat bepul vositalarda muammo", "Bu SI ni o‘qitish uchun foydali"], "a": 1},
        {"q": "SI algoritmlarida «xolislik (bias)» deganda nima tushuniladi?",
         "o": ["Algoritmning tez ishlashi", "Algoritm natijalarida ayrim guruhlarga nisbatan tizimli adolatsizlik", "Algoritmning bepulligi", "Algoritmning ochiq kodli bo‘lishi"], "a": 1},
    ],
    4: [
        {"q": "Onlayn darsdagi umumiy chatda o‘qituvchi bilan kelishmovchilik bo‘lsa, to‘g‘ri yo‘l qaysi?",
         "o": ["Katta harflar bilan yozib e’tiroz bildirish", "Fikrni hurmat bilan, dalillar bilan bayon qilish yoki shaxsan murojaat qilish", "Chatdan chiqib ketish", "Boshqalarni o‘qituvchiga qarshi qo‘yish"], "a": 1},
        {"q": "Kiberbulling (internetda ta’qib qilish) guvohi bo‘lsangiz…",
         "o": ["E’tibor bermaslik", "Xabarni boshqalarga tarqatish", "Jabrlanuvchini qo‘llab-quvvatlash va holatni mas’ul shaxsga xabar qilish", "Ta’qibga qo‘shilish"], "a": 2},
        {"q": "O‘qituvchiga rasmiy elektron xat yozishda qaysi tavsiya to‘g‘ri?",
         "o": ["Mavzusiz, salomlashmasdan yozish", "Aniq mavzu, salomlashuv, qisqa mazmun va imzo bilan yozish", "Faqat emoji bilan yozish", "Tunda bir necha marta takroriy yozish"], "a": 1},
        {"q": "Guruh chatiga tasdiqlanmagan shov-shuvli xabarni yuborishdan oldin…",
         "o": ["Darhol tarqatish kerak", "Manbasini tekshirish kerak", "Faqat do‘stlarga yuborish kerak", "Izoh qo‘shib tarqatish kerak"], "a": 1},
    ],
    5: [
        {"q": "Raqamli gigiyena tavsiyalaridan qaysi biri to‘g‘ri?",
         "o": ["Uyqudan oldin uzoq vaqt ekranga qarash", "Ish va dam olish vaqtini ajratish, ekran oldida muntazam tanaffus qilish", "Bildirishnomalarni doimo yoqib qo‘yish", "Ovqatlanish vaqtida ham telefondan foydalanish"], "a": 1},
        {"q": "«20-20-20» qoidasi nimani anglatadi?",
         "o": ["Har 20 daqiqada 20 soniya davomida 20 fut (≈6 m) uzoqlikka qarash", "Kuniga 20 ta xabar yozish", "20 daqiqa uxlash", "20 ta ilovani o‘chirish"], "a": 0},
        {"q": "Ijtimoiy tarmoqlardan foydalanish vaqti o‘qishga xalaqit bera boshlasa, eng foydali qadam qaysi?",
         "o": ["Hech narsa qilmaslik", "Ekran vaqtini kuzatish vositasi orqali limit o‘rnatish", "Tunda o‘qish", "Yangi tarmoqqa ro‘yxatdan o‘tish"], "a": 1},
        {"q": "Raqamli charchoq (digital fatigue) belgisi qaysi?",
         "o": ["Diqqatning tarqoqligi, ko‘z charchashi, bosh og‘rig‘i", "Internet tezligining pasayishi", "Telefon zaryadining tez tugashi", "Yangi ilovalar paydo bo‘lishi"], "a": 0},
    ],
}

SURVEY = {
    1: ["Turli xizmatlar uchun turli parollardan foydalanaman.",
        "Shaxsiy ma’lumotlarimni noma’lum sayt va ilovalarga kiritmayman.",
        "Ijtimoiy tarmoqlardagi maxfiylik sozlamalarini muntazam tekshiraman."],
    2: ["Ishlarimda foydalangan barcha manbalarni ko‘rsataman.",
        "Boshqalarning ishini o‘zimniki sifatida topshirmayman.",
        "Nazorat ishlarida ruxsat etilmagan yordamdan foydalanmayman."],
    3: ["SI bergan javoblarni boshqa manbalar orqali tekshiraman.",
        "Topshiriqda SI dan foydalansam, buni ochiq ko‘rsataman.",
        "SI vositalariga shaxsiy yoki maxfiy ma’lumot kiritmayman."],
    4: ["Onlayn muloqotda boshqalarning fikrini hurmat qilaman.",
        "Haqoratli yoki tasdiqlanmagan xabarlarni tarqatmayman.",
        "Rasmiy yozishmalarda odob-axloq qoidalariga amal qilaman."],
    5: ["Ekran oldida o‘tkazgan vaqtimni nazorat qila olaman.",
        "Raqamli qurilmalardan foydalanishda muntazam tanaffus qilaman.",
        "Ijtimoiy tarmoqlar kayfiyatim va o‘qishimga salbiy ta’sir qilmaydi."],
}

LIKERT = ["Mutlaqo qo‘shilmayman", "Qo‘shilmayman", "Betaraf", "Qo‘shilaman", "To‘liq qo‘shilaman"]

# System Usability Scale (Brooke, 1996) – o‘zbekcha tarjima
SUS = [
    "Menimcha, bu platformadan tez-tez foydalanishni xohlayman.",
    "Platforma keraksiz darajada murakkab deb hisoblayman.",
    "Platformadan foydalanish oson deb o‘ylayman.",
    "Bu platformadan foydalanish uchun texnik mutaxassis yordami kerak bo‘ladi deb o‘ylayman.",
    "Platformaning turli funksiyalari yaxshi uyg‘unlashtirilgan.",
    "Platformada nomuvofiqliklar juda ko‘p deb hisoblayman.",
    "Ko‘pchilik bu platformadan foydalanishni juda tez o‘rganib oladi deb o‘ylayman.",
    "Platformadan foydalanish juda noqulay.",
    "Platformadan foydalanishda o‘zimni ishonchli his qildim.",
    "Platformadan foydalanishni boshlashdan oldin ko‘p narsani o‘rganishim kerak bo‘ldi.",
]

# Ta’limiy tavsiyalar va mikro-modullar (signal/past natija bo‘lganda ko‘rsatiladi; T6 – faqat tavsiya)
RECOMMENDATIONS = {
    1: {"title": "Mikro-modul: Shaxsiy ma’lumotlar va hisob xavfsizligi",
        "tips": ["Barcha muhim hisoblarda (LMS, pochta) ikki bosqichli autentifikatsiyani yoqing.",
                 "Har bir xizmat uchun alohida, kamida 12 belgili parol va parol menejeridan foydalaning.",
                 "Fishing belgilarini o‘rganing: shoshiltiruvchi matn, notanish havola, parol so‘rash.",
                 "Ijtimoiy tarmoqlarda maxfiylik sozlamalarini tekshiring; boshqalar suratini roziliksiz joylamang."]},
    2: {"title": "Mikro-modul: Akademik halollik va iqtibos madaniyati",
        "tips": ["Iqtibos, parafraz va xulosani farqlang; har biriga manba ko‘rsating.",
                 "Adabiyotlar ro‘yxatini yagona uslubda rasmiylashtiring (masalan, GOST yoki APA).",
                 "Antiplagiat hisobotini o‘zingiz tekshirib, iqtiboslarni to‘g‘rilang.",
                 "Avvalgi ishingizdan foydalansangiz, o‘qituvchi ruxsatini oling va havola bering."]},
    3: {"title": "Mikro-modul: Sun’iy intellektdan mas’uliyatli foydalanish",
        "tips": ["Fan bo‘yicha SI dan foydalanish qoidalarini (ruxsat etilgan / taqiqlangan) aniqlang.",
                 "SI ishtirokini topshiriq oxirida qisqa izoh bilan e’tirof eting.",
                 "SI keltirgan fakt va manbalarni asl manbalar orqali tekshiring.",
                 "SI vositalariga shaxsiy yoki maxfiy ma’lumot kiritmang."]},
    4: {"title": "Mikro-modul: Raqamli muloqot madaniyati (netiket)",
        "tips": ["Rasmiy yozishmada aniq mavzu, salomlashuv va imzo qoldiring.",
                 "Kelishmovchilikda shaxsga emas, fikrga javob bering; dalil keltiring.",
                 "Kiberbulling holatini kuzatsangiz, kurator yoki mas’ul xodimga xabar bering.",
                 "Xabarni tarqatishdan oldin manbasini tekshiring."]},
    5: {"title": "Mikro-modul: Raqamli farovonlik va gigiyena",
        "tips": ["Ekran vaqtini kuzatish vositasidan foydalaning va kunlik limit belgilang.",
                 "«20-20-20» qoidasi va har soatda qisqa harakat tanaffusiga amal qiling.",
                 "Uyqudan 1 soat oldin ekrandan foydalanishni cheklang.",
                 "O‘qish vaqtida bildirishnomalarni o‘chirib qo‘ying."]},
}


def public_test():
    """To‘g‘ri javoblarsiz test (talabaga yuboriladi)."""
    return {k: [{"q": it["q"], "o": it["o"]} for it in items] for k, items in TEST.items()}


def score_test(answers: dict) -> dict:
    """answers: {"1": [i0, i1, i2, i3], ...} -> {k: ball 0..100}."""
    out = {}
    for k, items in TEST.items():
        a = answers.get(str(k)) or answers.get(k)
        if a is None:
            continue
        if len(a) != len(items):
            raise ValueError(f"{k}-tamoyil: {len(items)} ta javob kerak")
        correct = sum(1 for it, x in zip(items, a) if x == it["a"])
        out[k] = round(100.0 * correct / len(items), 2)
    return out


def score_survey(answers: dict) -> dict:
    out = {}
    for k, items in SURVEY.items():
        a = answers.get(str(k)) or answers.get(k)
        if a is None:
            continue
        if len(a) != len(items) or any(int(x) not in (1, 2, 3, 4, 5) for x in a):
            raise ValueError(f"{k}-tamoyil: {len(items)} ta javob (1–5) kerak")
        out[k] = round(sum(int(x) for x in a) / len(a), 3)
    return out

"""Raqamli etika modellari – dissertatsiya II–III boblari asosida.

Bu modul dissertatsiyadagi modellarni dasturga to‘g‘ridan-to‘g‘ri o‘tkazadi:
  * 2.1-jadval – tamoyillar bo‘yicha muammolar tasnifi;
  * 2.2-jadval, 2.1-rasm – omillarning ekologik modeli (Bronfenbrenner + Ayzen), xavf va himoya omillari;
  * 2.3-jadval – omil × muammo ta’sir matritsasi;
  * 2.2-rasm, 2.4-jadval – raqamli etik kompetensiyaning 5 × 3 modeli (bilim, ko‘nikma, munosabat);
  * 2.5-jadval va (2.1) formula – Kᵢ = (Bᵢ + Nᵢ + Mᵢ) / 3, K = ΣKᵢ / 5, darajalar 0,75 / 0,50;
  * 2.10-jadval – H1–H4 gipotezalar;
  * 3.6-jadval – T1–T8 etik cheklovlar; 3.10-jadval – signallarga mos pedagogik choralar.
Diagnostika vositasi (2.2-paragraf) to‘rt usulni birlashtiradi: vaziyatli test (B), amaliy topshiriq
va xulq-atvor chastotasi (N), Likert munosabat shkalasi (M). Har bir urinishda vaziyatli test va amaliy
topshiriqlar bankdan tasodifiy tanlanadi, variantlar aralashtiriladi – shuning uchun testlar bir xil bo‘lmaydi.
"""
from __future__ import annotations

import random

HIGH, MID = 0.75, 0.50

PRINCIPLES = {
    1: {"code": "I1", "name": "Maxfiylik va ma’lumotlar himoyasi",
        "def": "Shaxsga doir ma’lumotlarni (o‘ziniki va boshqalarniki) rozilik, minimal yig‘ish va xavfsizlik qoidalariga muvofiq himoya qilish.",
        "problems": ["Parol va hisob ma’lumotlarini boshqalarga berish, oddiy parollar",
                     "Guruhdoshlarning surati va yozishmalarini ruxsatsiz tarqatish",
                     "Shaxsiy ma’lumotlarni SI chat-botlariga kiritish",
                     "EdTech va proktoring tizimlarining ortiqcha ma’lumot yig‘ishi"],
        "outcomes": "Ma’lumotlar sizib chiqishi, ishonchning yo‘qolishi, huquqbuzarlik"},
    2: {"code": "I2", "name": "Akademik halollik",
        "def": "O‘quv va ilmiy ishda mualliflikni hurmat qilish: manbani ko‘rsatish, ruxsat etilmagan yordamdan foydalanmaslik.",
        "problems": ["Internetdan matnni manbasiz ko‘chirish (plagiat)",
                     "Pullik buyurtma ishlar («contract cheating»)",
                     "Onlayn imtihonlarda begona yordam",
                     "O‘z oldingi ishini ruxsatsiz qayta topshirish"],
        "outcomes": "Baholashning ishonchsizligi, diplom qadrining pasayishi"},
    3: {"code": "I3", "name": "SI dan mas’uliyatli foydalanish",
        "def": "Sun’iy intellektdan qoidalarga muvofiq, ochiq (e’tirof etib) va tanqidiy (natijani tekshirib) foydalanish.",
        "problems": ["SI ishtirokini yashirish",
                     "SI keltirgan uydirma fakt va manbalarni tekshirmasdan qabul qilish",
                     "O‘quv vazifasini to‘liq SI ga topshirish",
                     "SI detektorlari natijasiga ko‘r-ko‘rona tayanib ayblash"],
        "outcomes": "O‘rganish samarasining pasayishi, talabalarni nohaq ayblash"},
    4: {"code": "I4", "name": "Raqamli muloqot madaniyati",
        "def": "Onlayn muloqotda hurmat, bag‘rikenglik va netiket qoidalariga amal qilish, kiberbullingga qarshi turish.",
        "problems": ["Kiberbulling va masxara",
                     "Guruh chatlarida qo‘pol muloqot",
                     "Tekshirilmagan ma’lumotni tarqatish",
                     "O‘qituvchiga tunda va dam olish kunlari xabar yuborish"],
        "outcomes": "Ruhiy zarar, o‘quv muhitining yomonlashuvi"},
    5: {"code": "I5", "name": "Raqamli farovonlik",
        "def": "Raqamli qurilmalardan sog‘liq, diqqat va muvozanatni saqlagan holda foydalanish (raqamli gigiyena).",
        "problems": ["Uzluksiz ekran vaqti", "Videodars charchog‘i («Zoom fatigue»)",
                     "Tungi o‘quv faolligi", "Doimiy bildirishnomalar va chalg‘ish"],
        "outcomes": "Charchoq, diqqat va o‘zlashtirishning pasayishi"},
}

COMPONENTS = {"B": "Bilim (kognitiv)", "N": "Ko‘nikma (faoliyat)", "M": "Munosabat (qadriyat-motivatsion)"}

# 2.4-jadval: kompetensiya ko‘rsatkichlari tizimi (5 × 3)
INDICATORS_5x3 = {
    1: {"B": "Shaxsga doir ma’lumot, rozilik va minimal yig‘ish qoidalarini bilish",
        "N": "Kuchli parol va 2FA dan foydalanish, SI ga shaxsiy ma’lumot kiritmaslik",
        "M": "Boshqalarning ma’lumotlarini hurmat qilishga tayyorlik"},
    2: {"B": "Plagiat turlari, iqtibos va manba ko‘rsatish qoidalarini bilish",
        "N": "To‘g‘ri iqtibos keltirish, o‘ziga xoslik ko‘rsatkichi",
        "M": "Halollikni bahodan ustun qo‘yish"},
    3: {"B": "SI imkoniyatlari, cheklovlari va muassasa qoidalarini bilish",
        "N": "SI ishtirokini e’tirof etish, SI natijasini manbalar bilan tekshirish",
        "M": "SI ni o‘rganish o‘rnini bosuvchi emas, yordamchi vosita deb bilish"},
    4: {"B": "Netiket qoidalari va kiberbulling belgilarini bilish",
        "N": "Muloqotda hurmatni saqlash, qoidabuzarlik haqida xabar berish",
        "M": "Bag‘rikenglik, boshqa fikrga hurmat"},
    5: {"B": "Raqamli charchoq va uning oldini olish usullarini bilish",
        "N": "Ekran vaqtini boshqarish, tunda o‘quv faolligini cheklash",
        "M": "Raqamli muvozanatni qadrlash"},
}

# 2.2-jadval: omillar (ekologik model: markazdan tashqariga)
FACTORS = [
    {"id": "shaxsiy", "name": "Shaxsiy", "layer": 0,
     "risk": ["Bilim yetishmasligi", "Axloqiy uzoqlashish (A. Bandura)", "Vaqt va baho bosimi"],
     "protect": ["Raqamli etika bilimi", "Ichki qadriyatlar", "O‘z-o‘zini nazorat"],
     "measure": "Bilim testi natijasi, munosabat shkalasi"},
    {"id": "pedagogik", "name": "Pedagogik", "layer": 1,
     "risk": ["Osongina ko‘chiriladigan topshiriqlar", "SI qoidalarining noaniqligi"],
     "protect": ["Jarayonga yo‘naltirilgan baholash", "O‘qituvchining namunasi va kompetensiyasi"],
     "measure": "Fanlarda SI qoidalari e’lon qilinganligi ulushi"},
    {"id": "texnologik", "name": "Texnologik", "layer": 1,
     "risk": ["SI ning ochiq mavjudligi", "Anonimlik", "Diqqatni ushlab turuvchi dizayn", "Ishonchsiz detektorlar"],
     "protect": ["Xavfsiz autentifikatsiya", "Ma’lumotlarni minimal yig‘ish", "Shaffof tahlillar"],
     "measure": "Xavfsizlik amaliyotlari ulushi, ekran vaqti"},
    {"id": "institutsional", "name": "Institutsional", "layer": 2,
     "risk": ["Yozma siyosatning yo‘qligi", "Monitoringning yo‘qligi"],
     "protect": ["Sharaf kodeksi va halollik madaniyati", "Adolatli ko‘rib chiqish tartibi"],
     "measure": "Siyosatdan xabardorlik darajasi"},
    {"id": "ijtimoiy", "name": "Ijtimoiy-madaniy va me’yoriy-huquqiy", "layer": 3,
     "risk": ["Tengdoshlarning nohalolligi", "Raqamli tafovut", "Milliy me’yorlarning yo‘qligi"],
     "protect": ["Ijobiy tengdoshlar me’yori", "Oilaviy qo‘llab-quvvatlash", "Aniq qonunchilik"],
     "measure": "Subyektiv me’yorlar shkalasi"},
]
FACTOR_ORDER = ["shaxsiy", "pedagogik", "institutsional", "texnologik", "ijtimoiy"]

# 2.3-jadval: ta’sir matritsasi (3 – yuqori, 2 – o‘rta, 1 – past)
MATRIX = {
    1: [3, 1, 3, 3, 2],
    2: [3, 3, 3, 2, 3],
    3: [3, 3, 3, 3, 2],
    4: [3, 2, 2, 3, 3],
    5: [3, 2, 1, 3, 2],
}

LEVELS = [
    {"id": "yuqori", "name": "Yuqori", "range": "0,75 – 1,00",
     "desc": "Tamoyillarni biladi, murakkab vaziyatlarda ham to‘g‘ri qaror qabul qiladi va unga ongli ravishda amal qiladi"},
    {"id": "orta", "name": "O‘rta", "range": "0,50 – 0,74",
     "desc": "Asosiy qoidalarni biladi, lekin ularni har doim ham amalda qo‘llamaydi yoki murakkab holatlarda adashadi"},
    {"id": "past", "name": "Past", "range": "0,00 – 0,49",
     "desc": "Tamoyillar haqida tasavvuri yuzaki, raqamli muhitda axloqiy xavflarni tanimaydi"},
]

HYPOTHESES = [
    {"id": "H1", "text": "Bilim komponenti (B) ko‘nikma komponentidan (N) yuqori – bilim va amaliyot o‘rtasida tafovut bor", "test": "Juftlangan t-testi"},
    {"id": "H2", "text": "Kompetensiya darajasi kurs va ta’lim yo‘nalishiga qarab farqlanadi", "test": "ANOVA"},
    {"id": "H3", "text": "Qoidalardan xabardorlik (institutsional omil) kompetensiya bilan ijobiy bog‘liq", "test": "Korrelyatsiya / regressiya"},
    {"id": "H4", "text": "Tengdoshlar orasida nohalollik keng degan tasavvur akademik halollik bilan salbiy bog‘liq", "test": "Korrelyatsiya / regressiya"},
]

CONSTRAINTS = [
    ("T1", "Maqsad aniqligi", "Har bir indikator nima uchun yig‘ilishi interfeysda ko‘rsatiladi"),
    ("T2", "Ongli rozilik", "Rozilik moduli; rozilikni istalgan vaqtda qaytarib olish"),
    ("T3", "Minimallashtirish", "Faqat zarur indikatorlar yig‘iladi; yozishmalar matni tahlil qilinmaydi"),
    ("T4", "Anonimlashtirish", "Rahbariyat hisobotlari anonim; kichik guruhlar yashiriladi"),
    ("T5", "Shaffoflik", "Talaba o‘z ko‘rsatkichlari va hisoblash usulini ko‘radi"),
    ("T6", "Inson nazorati", "Platforma faqat tavsiya beradi, qarorni inson qabul qiladi"),
    ("T7", "Xolislik auditi", "Guruhlar kesimida tizimli farqlar tekshiriladi"),
    ("T8", "Xavfsizlik va hisobdorlik", "Rolga asoslangan kirish, harakatlar jurnali, saqlash muddati"),
]

# 3.10-jadval: past ko‘rsatkichli tamoyil uchun pedagogik choralar
MEASURES = {
    1: ("Parol xavfsizligi va ikki bosqichli autentifikatsiya bo‘yicha amaliy mashg‘ulot", "O‘qituvchi, AT bo‘limi"),
    2: ("Iqtibos keltirish bo‘yicha mikrokurs, topshiriqlarni jarayonga yo‘naltirilgan baholashga o‘tkazish", "O‘qituvchi"),
    3: ("Fan bo‘yicha SI dan foydalanish qoidalarini e’lon qilish, SI natijasini tekshirish bo‘yicha topshiriq", "O‘qituvchi, kafedra"),
    4: ("Guruh chati qoidalarini birgalikda ishlab chiqish, kuratorlik soatida muhokama", "Kurator"),
    5: ("Topshiriq muddatlarini muvofiqlashtirish, «tungi» xabarlarni cheklash, psixolog maslahati", "Kafedra, psixolog"),
}

# Komponentlar tafovutiga qarab talqin (2.2-paragraf, «Diagnostika natijalarining tahlili»)
def interpret(b, n, m) -> str:
    if b - n >= 0.15:
        return "Bilim yuqori, ko‘nikma past – bilim va amaliyot o‘rtasida tafovut: amaliy mashg‘ulotlar kerak."
    if m < MID and b >= MID:
        return "Qoidalarni biladi, lekin munosabat past – muammo qadriyatlar va tengdoshlar me’yorida: tarbiyaviy va institutsional choralar kerak."
    if b < MID:
        return "Bilim yetarli emas – qoidalar bilan tanishtiruvchi qisqa modul tavsiya etiladi."
    return "Komponentlar muvozanatda."


def level(v):
    if v is None:
        return None
    return "yuqori" if v >= HIGH else ("orta" if v >= MID else "past")


# ------------------------------------------------------------------ Diagnostika banki
# B – vaziyatli test (Rest: sezish/mulohaza; Blum: tushunish/qo‘llash/tahlil). "a" – to‘g‘ri javob indeksi.
SITUATIONS = {
    1: [
        {"q": "Guruhdoshingiz o‘z HEMIS paroli bilan baholarini ko‘rib berishingizni so‘radi. To‘g‘ri yo‘l qaysi?",
         "o": ["Parolni olib, tezda ko‘rib berish", "Parolni boshqalarga bermaslik kerakligini tushuntirib, o‘zi kirishiga yordam berish", "Parolni guruh chatiga yozishini so‘rash"], "a": 1, "bl": "qo‘llash",
         "x": "Parol – shaxsiy ma’lumot; uni boshqaga berish hisob xavfsizligini buzadi."},
        {"q": "Qaysi parol eng xavfsiz?",
         "o": ["Ismingiz va tug‘ilgan yilingiz", "Kamida 12 belgili, harf, raqam va belgilardan iborat noyob parol", "Barcha saytlar uchun bitta murakkab parol", "12345678"], "a": 1, "bl": "tushunish",
         "x": "Uzun va har bir xizmat uchun alohida parol buzib kirishni qiyinlashtiradi."},
        {"q": "Kurs ishingizni tezroq tekshirish uchun SI chat-botiga guruhdoshlaringizning ism-familiyasi va baholari yozilgan jadvalni yuklamoqchisiz. Bu…",
         "o": ["Muammo emas, chunki SI hammaga yordam beradi", "Shaxsga doir ma’lumotlarni uchinchi tomonga uzatish – maxfiylik buziladi", "Faqat pullik SI da muammo"], "a": 1, "bl": "tahlil",
         "x": "SI ga kiritilgan ma’lumot qayerda saqlanishi noma’lum; boshqalar ma’lumoti ularning roziligisiz uzatilmaydi."},
        {"q": "Pochtangizga «Hisobingiz bloklandi, parolni shu havolada kiriting» degan xat keldi. To‘g‘ri harakat?",
         "o": ["Havolani ochib parolni kiritish", "Havolani ochmasdan, rasmiy sayt yoki AT bo‘limi orqali tekshirish", "Xatni guruhdoshlarga yuborish"], "a": 1, "bl": "qo‘llash",
         "x": "Bu fishing belgilari: shoshiltirish, havola va parol so‘rash."},
        {"q": "Ikki bosqichli autentifikatsiya (2FA) nima uchun kerak?",
         "o": ["Internet tezligini oshirish uchun", "Parol o‘g‘irlangan taqdirda ham hisobni himoya qilish uchun", "Parolni eslab qolmaslik uchun"], "a": 1, "bl": "tushunish",
         "x": "2FA ikkinchi omil (kod, ilova) talab qiladi."},
        {"q": "Guruhdoshingizning ruxsatsiz olingan suratini «kulgili» deb guruh chatiga joylash…",
         "o": ["Yopiq guruhda bo‘lsa mumkin", "Uning shaxsiy hayoti daxlsizligini va maxfiylikni buzadi", "Surat chiroyli bo‘lsa mumkin"], "a": 1, "bl": "tushunish",
         "x": "Shaxsning surati – shaxsga doir ma’lumot; tarqatish uchun rozilik kerak."},
        {"q": "Onlayn ta’lim ilovasi o‘rnatishda kontaktlar, joylashuv va mikrofonga ruxsat so‘ramoqda, lekin ular darsga kerak emas. Eng to‘g‘ri yo‘l?",
         "o": ["Hammasiga ruxsat berish", "Faqat ishlash uchun zarur ruxsatlarni berish, qolganini rad etish", "Ilovani o‘rnatib, keyin o‘ylash"], "a": 1, "bl": "tahlil",
         "x": "Ma’lumotlarni minimal yig‘ish tamoyili: zarur bo‘lmagan ma’lumot berilmaydi."},
        {"q": "Kutubxona kompyuterida HEMIS ga kirdingiz. Ishni tugatgach nima qilasiz?",
         "o": ["Brauzerni yopish kifoya", "Hisobdan chiqish (logout) va parolni saqlashni rad etish", "Keyingi foydalanuvchi uchun ochiq qoldirish"], "a": 1, "bl": "qo‘llash",
         "x": "Umumiy kompyuterda seans ochiq qolsa, boshqalar hisobingizga kira oladi."},
    ],
    2: [
        {"q": "Referatda boshqa muallifning g‘oyasini o‘z so‘zlaringiz bilan bayon qildingiz (parafraz). Manba ko‘rsatiladimi?",
         "o": ["Yo‘q, chunki so‘zlar o‘zgardi", "Ha, g‘oya muallifiga havola berilishi shart", "Faqat to‘g‘ridan-to‘g‘ri iqtibosda"], "a": 1, "bl": "tushunish",
         "x": "Parafrazda ham g‘oya mualliflik huquqi saqlanadi."},
        {"q": "Kurs ishingizning o‘xshashlik foizi yuqori chiqdi. Eng to‘g‘ri yo‘l?",
         "o": ["Sinonimlar bilan almashtirib tizimni aldash", "Iqtiboslarni rasmiylashtirib, manbalarni ko‘rsatish va matnni mustaqil qayta ishlash", "Ishni boshqa tilga tarjima qilish"], "a": 1, "bl": "qo‘llash",
         "x": "Maqsad – foizni yashirish emas, mualliflikni to‘g‘ri ko‘rsatish."},
        {"q": "O‘tgan yili topshirgan mustaqil ishingizni yangi fanda ruxsatsiz qayta topshirish…",
         "o": ["O‘z-o‘zini plagiat qilish hisoblanadi", "Har doim ruxsat etiladi", "Akademik halollikka aloqasi yo‘q"], "a": 0, "bl": "tushunish",
         "x": "Qayta foydalanish uchun o‘qituvchi ruxsati va havola kerak."},
        {"q": "Onlayn nazorat ishida guruhdoshingiz javoblarni Telegram orqali yubormoqda. Siz…",
         "o": ["Javoblardan foydalanaman – hamma shunday qiladi", "Foydalanmayman va bu nohalollik ekanini tushunaman", "Javoblarni yana boshqalarga yuboraman"], "a": 1, "bl": "tahlil",
         "x": "«Hamma shunday qiladi» – axloqiy uzoqlashish (Bandura) belgisi; tengdoshlar me’yori halollikka ta’sir qiladi."},
        {"q": "Internetda «kurs ishi buyurtma qiling – 100% original» degan e’lon. Bundan foydalanish…",
         "o": ["Original bo‘lsa, muammo yo‘q", "Pullik buyurtma ish (contract cheating) – akademik nohalollikning og‘ir shakli", "Faqat bitta bo‘limni buyurtma qilish mumkin"], "a": 1, "bl": "tushunish",
         "x": "Muallif siz emassiz – bu mualliflikni soxtalashtirish."},
        {"q": "Jamoaviy loyihada bir a’zo hech narsa qilmadi, lekin ro‘yxatga kiritilishini so‘ramoqda. Halol yo‘l?",
         "o": ["Uni indamay ro‘yxatga kiritish", "Hissani adolatli ko‘rsatish va masalani o‘qituvchi bilan muhokama qilish", "Uning ismini o‘chirib, hech kimga aytmaslik"], "a": 1, "bl": "tahlil",
         "x": "Mualliflik haqiqiy hissaga asoslanadi."},
        {"q": "Jadvaldagi ma’lumotlarni chiroyli ko‘rinishi uchun biroz «to‘g‘rilab» qo‘yish (natijani o‘zgartirish)…",
         "o": ["Ma’lumotni soxtalashtirish – akademik nohalollik", "Natija yaxshi chiqsa ruxsat", "Faqat referatda mumkin"], "a": 0, "bl": "tushunish",
         "x": "Ma’lumotlarni o‘zgartirish (fabrikatsiya) ilmiy halollikni buzadi."},
        {"q": "Rasm va diagrammani internetdan olib taqdimotga qo‘ydingiz. Nima qilish kerak?",
         "o": ["Hech narsa – rasmlar ochiq", "Rasm ostida manbani ko‘rsatish va litsenziyasini tekshirish", "Rasmni biroz o‘zgartirish"], "a": 1, "bl": "qo‘llash",
         "x": "Rasm, diagramma va jadvallar ham muallifga ega."},
    ],
    3: [
        {"q": "Talaba referatning kirish qismini SI yordamida yozdi va o‘zgartirmasdan topshirdi. O‘qituvchi SI ni taqiqlamagan. To‘g‘ri yo‘l?",
         "o": ["Hech narsa qilmaslik, taqiq yo‘q", "SI ishtirokini ishda e’tirof etish va natijani tekshirish", "Matnni so‘zma-so‘z o‘zgartirib, SI izini yo‘qotish"], "a": 1, "bl": "tahlil",
         "x": "Taqiq yo‘qligi shaffoflik talabini bekor qilmaydi."},
        {"q": "SI chat-boti maqolangiz uchun 5 ta manba taklif qildi. Siz…",
         "o": ["Ularni darhol adabiyotlar ro‘yxatiga qo‘shaman", "Har birini asl bazada (Google Scholar, DOI) tekshiraman – SI manba «to‘qishi» mumkin", "Faqat ingliz tilidagilarini qoldiraman"], "a": 1, "bl": "qo‘llash",
         "x": "SI uydirma («gallyutsinatsiya») manbalar yaratishi mumkin."},
        {"q": "O‘qituvchi SI detektori 80% «SI yozgan» deb ko‘rsatgani uchun talabani ayblamoqchi. Bu…",
         "o": ["To‘g‘ri, detektor aniq ishlaydi", "Muammoli: detektorlar ishonchsiz va ona tili ingliz bo‘lmaganlarga nohaq bo‘lishi mumkin; qo‘shimcha dalil va suhbat kerak", "Talabani darhol intizomiy jazoga tortish kerak"], "a": 1, "bl": "tahlil",
         "x": "Faqat detektorga tayanib ayblash adolat tamoyilini buzadi (Weber-Wulff, Liang)."},
        {"q": "Fan bo‘yicha SI dan foydalanish qoidasi e’lon qilinmagan. Talaba nima qilishi kerak?",
         "o": ["Istagancha foydalanish", "O‘qituvchidan qoidani so‘rab aniqlashtirish", "Umuman foydalanmaslik va hech kimga aytmaslik"], "a": 1, "bl": "qo‘llash",
         "x": "Qoida noaniq bo‘lsa, taxmin emas – aniqlashtirish kerak (pedagogik omil)."},
        {"q": "SI algoritmlarida «xolislik» (bias) deganda nima tushuniladi?",
         "o": ["Algoritmning tez ishlashi", "Natijalarda ayrim guruhlarga nisbatan tizimli adolatsizlik", "Algoritmning bepulligi"], "a": 1, "bl": "tushunish",
         "x": "Xolislik – o‘quv ma’lumotlaridagi notekislik natijasi."},
        {"q": "Uy vazifasini to‘liq SI ga bajartirib, o‘zingiz o‘qimay topshirish asosan nimaga zarar?",
         "o": ["Hech narsaga", "O‘rganish jarayonining o‘ziga – bilim shakllanmaydi", "Faqat internet trafikiga"], "a": 1, "bl": "tushunish",
         "x": "SI o‘rganishning o‘rnini bosmaydi, yordamchi vosita."},
        {"q": "SI yordamida tayyorlangan rasmni tanlovga «o‘zim chizdim» deb topshirish…",
         "o": ["Ruxsat – rasm baribir yangi", "Mualliflikni noto‘g‘ri ko‘rsatish – SI ishtiroki e’lon qilinishi kerak", "Faqat rasm sifati yaxshi bo‘lsa mumkin"], "a": 1, "bl": "tahlil",
         "x": "SI ishtirokini yashirish – akademik nohalollik."},
        {"q": "SI dan foydalanganingizni e’tirof etishning to‘g‘ri shakli qaysi?",
         "o": ["Hech narsa yozmaslik", "«Reja va tahrir bosqichida ChatGPT (2026) dan foydalanildi; natijalar muallif tomonidan tekshirildi» kabi izoh", "Faqat «SI» so‘zini yozish"], "a": 1, "bl": "qo‘llash",
         "x": "Qaysi vosita, qaysi bosqichda va kim tekshirgani ko‘rsatiladi."},
    ],
    4: [
        {"q": "Guruh chatida bir talabaning noto‘g‘ri javobi ustidan kulgili rasm tarqatildi. To‘g‘ri yo‘l?",
         "o": ["Kulgi belgisini qo‘yish", "E’tibor bermaslik", "Bu noo‘rinligini aytish va kerak bo‘lsa guruh rahbariga xabar berish"], "a": 2, "bl": "qo‘llash",
         "x": "Kuzatuvchining jim turishi kiberbullingni kuchaytiradi."},
        {"q": "O‘qituvchiga soat 23:30 da shoshilinch bo‘lmagan savol bilan xabar yozish…",
         "o": ["Muammo emas", "Netiketga zid: ish vaqtida yoki rasmiy kanal orqali yozish kerak", "Ovozli xabar bo‘lsa mumkin"], "a": 1, "bl": "tushunish",
         "x": "Raqamli muloqotda boshqaning vaqtini hurmat qilish ham etika."},
        {"q": "Rasmiy elektron xat qanday yoziladi?",
         "o": ["Mavzusiz, salomlashmasdan", "Aniq mavzu, salomlashuv, qisqa mazmun va imzo bilan", "Faqat emoji bilan"], "a": 1, "bl": "tushunish",
         "x": "Netiketning asosiy qoidasi."},
        {"q": "Guruh chatiga «ertaga dars bo‘lmaydi» degan tasdiqlanmagan xabar keldi. Siz…",
         "o": ["Darhol boshqa guruhlarga tarqataman", "Manbasini (dekanat, o‘qituvchi) tekshiraman", "Izoh qo‘shib tarqataman"], "a": 1, "bl": "qo‘llash",
         "x": "Tekshirilmagan xabarni tarqatish dezinformatsiyaga olib keladi."},
        {"q": "Onlayn munozarada sizga qo‘pol javob yozishdi. Eng to‘g‘ri yo‘l?",
         "o": ["Undan ham qo‘polroq javob yozish", "Fikrga dalil bilan javob berish yoki suhbatni to‘xtatib, kerak bo‘lsa xabar berish", "Uning shaxsiy ma’lumotlarini topib tarqatish"], "a": 1, "bl": "tahlil",
         "x": "Anonimlik «tormozsizlanish» effektini kuchaytiradi (Suler); hurmatni saqlash kerak."},
        {"q": "Guruhdoshingizning shaxsiy yozishmasining skrinshotini boshqalarga yuborish…",
         "o": ["Uning roziligisiz mumkin emas", "Qiziq bo‘lsa mumkin", "Faqat kechqurun mumkin"], "a": 0, "bl": "tushunish",
         "x": "Shaxsiy yozishma – maxfiy; ruxsatsiz tarqatish ham muloqot, ham maxfiylik qoidasini buzadi."},
        {"q": "Onlayn darsda boshqa fikrdagi talaba gapirmoqda. Muloqot madaniyati nuqtai nazaridan…",
         "o": ["Chatda uni masxara qilish", "Gapini tugatishini kutish va fikrga hurmat bilan javob berish", "Mikrofonni yoqib gapini bo‘lish"], "a": 1, "bl": "qo‘llash",
         "x": "Bag‘rikenglik va boshqa fikrga hurmat – munosabat komponenti."},
        {"q": "Kiberbullingning asosiy belgisi qaysi?",
         "o": ["Bir martalik bahs", "Raqamli vositalar orqali shaxsni muntazam kamsitish yoki ta’qib qilish", "Guruh chatida ko‘p xabar"], "a": 1, "bl": "tushunish",
         "x": "Muntazamlik va zarar yetkazish niyati – kiberbulling belgilari."},
    ],
    5: [
        {"q": "Topshiriq muddati ertaga tugaydi va soat 02:00 da ham ishlayapsiz. Raqamli farovonlik nuqtai nazaridan eng to‘g‘ri xulosa?",
         "o": ["Bu oddiy holat", "Keyingi safar ishni oldindan rejalashtirish va tungi ishlashni odatga aylantirmaslik", "Uyqu o‘rniga energetik ichimlik"], "a": 1, "bl": "tahlil",
         "x": "Tungi faollik uyqu va diqqatga salbiy ta’sir qiladi."},
        {"q": "«20-20-20» qoidasi nimani anglatadi?",
         "o": ["Har 20 daqiqada 20 soniya davomida ≈6 m uzoqlikka qarash", "Kuniga 20 ta xabar yozish", "20 daqiqa uxlash"], "a": 0, "bl": "tushunish",
         "x": "Ko‘z charchog‘ining oldini olish usuli."},
        {"q": "Kuniga 4 soat videodarsdan keyin charchoq, bosh og‘rig‘i va diqqat tarqoqligi kuzatilmoqda. Bu…",
         "o": ["Internet tezligi muammosi", "Raqamli (videodars) charchog‘i belgilari – tanaffus va kamera rejimini sozlash kerak", "Normal holat, e’tibor bermaslik kerak"], "a": 1, "bl": "tahlil",
         "x": "«Zoom fatigue» (Bailenson): uzluksiz ko‘z aloqasi va harakatsizlik."},
        {"q": "Ijtimoiy tarmoqlar o‘qishga xalaqit bera boshladi. Eng foydali qadam?",
         "o": ["Hech narsa qilmaslik", "Ekran vaqti vositasida limit o‘rnatish va o‘qish vaqtida bildirishnomalarni o‘chirish", "Yangi tarmoqqa ro‘yxatdan o‘tish"], "a": 1, "bl": "qo‘llash",
         "x": "Muammo vaqtning o‘zida emas, foydalanish tartibida (Orben)."},
        {"q": "Uyqudan oldin telefondan foydalanish bo‘yicha tavsiya qaysi?",
         "o": ["Uyqudan oldin uzoq vaqt ekranga qarash", "Uyqudan 1 soat oldin ekranni cheklash", "Yorqinlikni maksimal qilish"], "a": 1, "bl": "tushunish",
         "x": "Ekran nuri uyqu sifatini pasaytiradi."},
        {"q": "O‘quv chatlari kun bo‘yi xabar yuboradi va siz doimo tekshirasiz. Muvozanat uchun to‘g‘ri yechim?",
         "o": ["Har xabarga darhol javob berish", "Chatni ma’lum vaqtlarda ko‘rish va ovozsiz rejim", "Chatdan butunlay chiqib ketish"], "a": 1, "bl": "qo‘llash",
         "x": "Raqamli farovonlik – aloqada bo‘lish va uzilish o‘rtasidagi muvozanat (Vanden Abeele)."},
        {"q": "Raqamli farovonlikning to‘g‘ri ta’rifi qaysi?",
         "o": ["Internetdan umuman foydalanmaslik", "Raqamli texnologiyalardan sog‘liq, diqqat va hayot muvozanatini saqlagan holda foydalanish", "Eng yangi qurilmaga ega bo‘lish"], "a": 1, "bl": "tushunish",
         "x": "Maqsad – rad etish emas, muvozanat."},
        {"q": "Kursdoshingiz kechasi 3 gacha o‘yin o‘ynab, darslarda uxlayapti. Siz nima qila olasiz?",
         "o": ["Uni masxara qilish", "Ehtiyotkorlik bilan suhbatlashib, kerak bo‘lsa kurator yoki psixologga murojaat qilishni maslahat berish", "E’tibor bermaslik"], "a": 1, "bl": "tahlil",
         "x": "Farovonlik muammosida qo‘llab-quvvatlash – himoya omili."},
    ],
}

# N – amaliy topshiriqlar (avtomatik baholanadi)
TASKS = {
    1: [
        {"q": "Amaliy topshiriq: quyidagilardan qaysi biri «kuchli parol» talablariga to‘liq javob beradi?",
         "o": ["Dilnoza2001", "qwerty123!", "Tun_Choy-7#Kitob!42", "PROFI2026"], "a": 2},
        {"q": "Amaliy topshiriq: telefoningizda yangi ilova uchun quyidagi ruxsatlardan qaysi to‘plam «minimal» hisoblanadi (eslatma ilovasi)?",
         "o": ["Kamera, kontaktlar, joylashuv, bildirishnoma", "Faqat bildirishnoma", "Mikrofon va kontaktlar", "Hammasi"], "a": 1},
        {"q": "Amaliy topshiriq: quyidagi xatdan fishing belgisini toping: «Hurmatli talaba! 24 soat ichida parolingizni shu havolada yangilamasangiz, hisobingiz o‘chiriladi: http://hemis-uz.login-update.xyz»",
         "o": ["Salomlashuv", "Shoshiltirish va rasmiy bo‘lmagan domen (login-update.xyz)", "«Talaba» so‘zi", "Xat qisqaligi"], "a": 1},
    ],
    2: [
        {"q": "Amaliy topshiriq: to‘g‘ri rasmiylashtirilgan iqtibosni tanlang (APA uslubi).",
         "o": ["Raqamli etika muhim (internetdan).", "Floridi ta’kidlaganidek, «axborot etikasi yangi muhitni talab qiladi» (Floridi, 2013, b. 12).", "«Axborot etikasi yangi muhitni talab qiladi».", "Floridi – axborot etikasi."], "a": 1},
        {"q": "Amaliy topshiriq: quyidagi parafrazlardan qaysi biri to‘g‘ri? Asl matn: «Tengdoshlar xulq-atvori akademik nohalollikning eng kuchli bashoratchisidir» (McCabe va boshq., 2001).",
         "o": ["Tengdoshlar xulq-atvori akademik nohalollikning eng kuchli bashoratchisidir.", "Talabalar ko‘chirishga ko‘proq atrofdagilar qanday yo‘l tutishiga qarab qaror qiladi (McCabe va boshq., 2001).", "Talabalar ko‘chirmaydi.", "Tengdoshlar muhim emas (McCabe, 2001)."], "a": 1},
        {"q": "Amaliy topshiriq: adabiyotlar ro‘yxatidagi qaysi yozuv to‘liq?",
         "o": ["Newton P. Maqola.", "Newton, P. M. (2018). How common is commercial contract cheating in higher education? Frontiers in Education, 3, 67. https://doi.org/10.3389/feduc.2018.00067", "Internetdagi maqola, 2018", "Frontiers jurnali"], "a": 1},
    ],
    3: [
        {"q": "Amaliy topshiriq: SI ishtirokini e’tirof etuvchi eng to‘liq izohni tanlang.",
         "o": ["SI ishlatildi.", "Ushbu ishda reja tuzish va til tahririda ChatGPT (2026-yil, dekabr) dan foydalanildi; barcha faktlar va manbalar muallif tomonidan tekshirildi.", "Matn meniki.", "Internetdan yordam olindi."], "a": 1},
        {"q": "Amaliy topshiriq: SI javobida «O‘zbekistonda 2019-yilda 95% talaba SI dan foydalangan (UNESCO)» degan raqam bor. Birinchi qadam?",
         "o": ["Raqamni ishga qo‘shish", "UNESCO ning asl hisobotini topib, raqamni tekshirish", "Raqamni yaxlitlash", "Boshqa SI dan so‘rash"], "a": 1},
        {"q": "Amaliy topshiriq: quyidagi so‘rovlardan (prompt) qaysi biri maxfiylik va halollikka mos?",
         "o": ["«Mana guruhimdagi 30 talabaning ism va baholari, tahlil qil»", "«Raqamli etika tamoyillari bo‘yicha referat rejasini taklif qil, men o‘zim yozaman»", "«Mening o‘rnimga kurs ishini to‘liq yoz»", "«O‘qituvchim haqida ma’lumot top»"], "a": 1},
    ],
    4: [
        {"q": "Amaliy topshiriq: o‘qituvchiga yozilgan qaysi xabar netiketga to‘liq mos?",
         "o": ["«baho qachon qo‘yasiz???»", "«Assalomu alaykum, Aliyev domla. 2-laboratoriya ishi bo‘yicha savolim bor: 3-bandni qanday tushunish kerak? Hurmat bilan, Karimova N., 201-guruh.»", "«ish tayyor»", "Faqat ovozli xabar"], "a": 1},
        {"q": "Amaliy topshiriq: guruh chati uchun qoidalardan qaysi biri muloqot madaniyatini eng yaxshi ta’minlaydi?",
         "o": ["Har kim xohlagan vaqtda xohlaganini yozadi", "Faqat o‘quv mavzulari, hurmatli til, 22:00 dan keyin xabar yo‘q, shaxsiy ma’lumot tarqatilmaydi", "Faqat sardor yozadi", "Stikerlar taqiqlanadi"], "a": 1},
        {"q": "Amaliy topshiriq: kiberbulling holati haqida xabar berishda qaysi ma’lumot eng muhim?",
         "o": ["Bullingchining uy manzili", "Sana, platforma, holat tavsifi va skrinshot (faqat mas’ul shaxsga)", "Faqat «yordam bering»", "Hammaga ochiq post"], "a": 1},
    ],
    5: [
        {"q": "Amaliy topshiriq: talabaning kun tartibidan qaysi biri raqamli farovonlikka eng mos?",
         "o": ["23:00–02:00 topshiriq, 08:00 dars", "18:00–21:00 topshiriq (har 50 daqiqada 10 daqiqa tanaffus), 22:30 dan keyin ekransiz", "Dars paytida ijtimoiy tarmoq", "Uxlashdan oldin 2 soat video"], "a": 1},
        {"q": "Amaliy topshiriq: haftalik ekran vaqtingiz 9 soat/kun. Qaysi reja realistik va foydali?",
         "o": ["Telefonni butunlay tashlash", "Ijtimoiy tarmoqlarga kunlik 1 soat limit, o‘qishda «Diqqat» rejimi, kechqurun ekransiz vaqt", "Hech narsa o‘zgartirmaslik", "Ikkinchi telefon olish"], "a": 1},
        {"q": "Amaliy topshiriq: videodarsda charchoqni kamaytirish uchun qaysi sozlama to‘g‘ri?",
         "o": ["O‘z tasvirini doimo katta ko‘rish", "O‘z tasvirini yashirish (self-view off), dars oralig‘ida qisqa harakat", "Ekranni 30 sm yaqin qo‘yish", "Ovozni maksimal qilish"], "a": 1},
    ],
}

FREQ = ["Hech qachon", "Kamdan-kam", "Ba’zan", "Ko‘pincha", "Doimo"]
LIKERT = ["Mutlaqo qo‘shilmayman", "Qo‘shilmayman", "Betaraf", "Qo‘shilaman", "To‘liq qo‘shilaman"]

# N – xulq-atvor chastotasi (C blok), M – munosabat (D blok). "r": teskari band
BEHAVIOR = {
    1: [{"q": "Turli xizmatlar uchun turli parollardan foydalanaman."},
        {"q": "Muhim hisoblarimda ikki bosqichli autentifikatsiya yoqilgan."},
        {"q": "Parolimni guruhdoshlarimga aytaman.", "r": True}],
    2: [{"q": "Ishlarimda foydalangan barcha manbalarni ko‘rsataman."},
        {"q": "Topshiriqni topshirishdan oldin o‘xshashlikni tekshiraman."},
        {"q": "Nazorat ishlarida ruxsat etilmagan yordamdan foydalanaman.", "r": True}],
    3: [{"q": "SI bergan javoblarni boshqa manbalar orqali tekshiraman."},
        {"q": "Topshiriqda SI dan foydalansam, buni ochiq ko‘rsataman."},
        {"q": "SI yozgan matnni o‘zimniki sifatida topshiraman.", "r": True}],
    4: [{"q": "Onlayn muloqotda boshqalarning fikrini hurmat qilaman."},
        {"q": "Haqoratli holatni ko‘rsam, mas’ul shaxsga xabar beraman."},
        {"q": "Tekshirilmagan xabarlarni guruh chatlariga tarqataman.", "r": True}],
    5: [{"q": "O‘qish paytida muntazam tanaffus qilaman."},
        {"q": "Uyqudan oldin ekrandan foydalanishni cheklayman."},
        {"q": "Soat 00:00 dan keyin o‘quv topshiriqlarini bajaraman.", "r": True}],
}
ATTITUDE = {
    1: [{"q": "Boshqalarning shaxsiy ma’lumotlari ham meniki kabi himoyaga loyiq."},
        {"q": "Maxfiylik qoidalari men uchun muhim."},
        {"q": "Qiziq bo‘lsa, birovning suratini ruxsatsiz ulashish unchalik yomon emas.", "r": True}],
    2: [{"q": "Halol olingan past baho halol bo‘lmagan yuqori bahodan qadrliroq."},
        {"q": "Manba ko‘rsatish – boshqa muallifga hurmat."},
        {"q": "Hamma ko‘chirsa, men ham ko‘chirsam bo‘ladi.", "r": True}],
    3: [{"q": "SI o‘rganishning o‘rnini bosmaydi, faqat yordamchi vosita."},
        {"q": "SI dan foydalanishni ochiq aytish to‘g‘ri deb hisoblayman."},
        {"q": "SI ishlatganimni hech kim bilmasa, aytishim shart emas.", "r": True}],
    4: [{"q": "Men bilan kelishmagan odamning fikrini ham hurmat qilish kerak."},
        {"q": "Onlayn muloqotda ham real hayotdagi kabi odob talab qilinadi."},
        {"q": "Internetda anonim bo‘lsam, qo‘pol yozsam ham bo‘ladi.", "r": True}],
    5: [{"q": "Raqamli muvozanat o‘qish natijalarim uchun muhim."},
        {"q": "Dam olish vaqtida qurilmalardan uzilish foydali."},
        {"q": "Kechasi ishlash – o‘qishning normal qismi.", "r": True}],
}

N_SIT, N_TASK = 4, 2  # har urinishda har tamoyil bo‘yicha tanlanadigan savollar soni


def plan(seed=None) -> dict:
    """Bitta urinish rejasi: tamoyil bo‘yicha tasodifiy savollar va aralashtirilgan variantlar."""
    rnd = random.Random(seed)
    out = {}
    for k in range(1, 6):
        sit = rnd.sample(range(len(SITUATIONS[k])), N_SIT)
        tsk = rnd.sample(range(len(TASKS[k])), N_TASK)
        out[str(k)] = {
            "B": [[i, rnd.sample(range(len(SITUATIONS[k][i]["o"])), len(SITUATIONS[k][i]["o"]))] for i in sit],
            "T": [[i, rnd.sample(range(len(TASKS[k][i]["o"])), len(TASKS[k][i]["o"]))] for i in tsk],
        }
    return out


def public(pl: dict) -> dict:
    """Talabaga yuboriladigan savollar (to‘g‘ri javobsiz, variantlar rejadagi tartibda)."""
    res = {}
    for k in range(1, 6):
        p = pl[str(k)]
        res[str(k)] = {
            "B": [{"q": SITUATIONS[k][i]["q"], "o": [SITUATIONS[k][i]["o"][j] for j in perm], "bl": SITUATIONS[k][i]["bl"]} for i, perm in p["B"]],
            "T": [{"q": TASKS[k][i]["q"], "o": [TASKS[k][i]["o"][j] for j in perm]} for i, perm in p["T"]],
            "C": [x["q"] for x in BEHAVIOR[k]],
            "D": [x["q"] for x in ATTITUDE[k]],
        }
    return res


def _lik(v, rev=False):
    v = int(v)
    if v not in (1, 2, 3, 4, 5):
        raise ValueError("Shkala qiymati 1–5 bo‘lishi kerak")
    return 6 - v if rev else v


def score(pl: dict, ans: dict) -> dict:
    """(2.1) formula: Bᵢ, Nᵢ, Mᵢ ∈ [0;1]; Kᵢ = (Bᵢ+Nᵢ+Mᵢ)/3; K = ΣKᵢ/5."""
    per, review = {}, {}
    for k in range(1, 6):
        p, a = pl[str(k)], ans.get(str(k)) or {}
        b_ans, t_ans, c_ans, d_ans = a.get("B") or [], a.get("T") or [], a.get("C") or [], a.get("D") or []
        if len(b_ans) != len(p["B"]) or len(t_ans) != len(p["T"]) or len(c_ans) != len(BEHAVIOR[k]) or len(d_ans) != len(ATTITUDE[k]):
            raise ValueError(f"{k}-tamoyil bo‘yicha barcha savollarga javob bering")
        rv, okb = [], 0
        for (i, perm), x in zip(p["B"], b_ans):
            right = perm.index(SITUATIONS[k][i]["a"])
            ok = int(x) == right
            okb += ok
            rv.append({"kind": "B", "answer": int(x), "right": right, "correct": ok, "x": SITUATIONS[k][i]["x"], "bl": SITUATIONS[k][i]["bl"], "item": f"S{k}.{i + 1}"})
        okt = 0
        for (i, perm), x in zip(p["T"], t_ans):
            right = perm.index(TASKS[k][i]["a"])
            ok = int(x) == right
            okt += ok
            rv.append({"kind": "T", "answer": int(x), "right": right, "correct": ok, "item": f"A{k}.{i + 1}"})
        cs = [_lik(v, BEHAVIOR[k][j].get("r")) for j, v in enumerate(c_ans)]
        ds = [_lik(v, ATTITUDE[k][j].get("r")) for j, v in enumerate(d_ans)]
        B = okb / len(p["B"])
        T = okt / len(p["T"])
        C = (sum(cs) / len(cs) - 1) / 4
        N = (T + C) / 2
        M = (sum(ds) / len(ds) - 1) / 4
        K = (B + N + M) / 3
        per[k] = {"B": round(B, 3), "N": round(N, 3), "M": round(M, 3), "T": round(T, 3), "C": round(C, 3), "K": round(K, 3),
                  "level": level(K), "gap": round(B - N, 3), "izoh": interpret(B, N, M), "c_items": cs, "d_items": ds}
        review[str(k)] = rv
    Ks = [per[k]["K"] for k in range(1, 6)]
    K = round(sum(Ks) / 5, 3)
    order = sorted(range(1, 6), key=lambda k: per[k]["K"])
    weakest = order[0]
    gapk = max(range(1, 6), key=lambda k: per[k]["gap"])
    measures = [{"k": k, "name": PRINCIPLES[k]["name"], "K": per[k]["K"], "level": per[k]["level"],
                 "measure": MEASURES[k][0], "who": MEASURES[k][1]} for k in order if per[k]["K"] < HIGH]
    comp = {c: round(sum(per[k][c] for k in range(1, 6)) / 5, 3) for c in ("B", "N", "M")}
    return {"per": {str(k): v for k, v in per.items()}, "K": K, "level": level(K), "comp": comp,
            "weakest": weakest, "strongest": order[-1], "gap_k": gapk, "measures": measures, "review": review}


def model() -> dict:
    """«Raqamli etika asoslari» sahifasi uchun to‘liq model (dissertatsiya jadvallari)."""
    return {
        "principles": [{"k": k, **v, "ind": INDICATORS_5x3[k], "measure": MEASURES[k][0], "who": MEASURES[k][1]} for k, v in PRINCIPLES.items()],
        "components": COMPONENTS,
        "factors": FACTORS, "factor_order": FACTOR_ORDER,
        "matrix": {str(k): v for k, v in MATRIX.items()},
        "levels": LEVELS, "hypotheses": HYPOTHESES,
        "constraints": [{"id": a, "name": b, "how": c} for a, b, c in CONSTRAINTS],
        "bank": {"B": sum(len(v) for v in SITUATIONS.values()), "T": sum(len(v) for v in TASKS.values()),
                 "C": sum(len(v) for v in BEHAVIOR.values()), "D": sum(len(v) for v in ATTITUDE.values()),
                 "per_attempt": {"B": N_SIT, "T": N_TASK}},
        "formulas": ["Kᵢ = (Bᵢ + Nᵢ + Mᵢ) / 3", "K = (1/5) · Σ Kᵢ", "REI = Σ wₖ · Iₖ,  Σ wₖ = 1",
                     "x′ = (x − xmin) / (xmax − xmin); teskari: 1 − x′"],
    }

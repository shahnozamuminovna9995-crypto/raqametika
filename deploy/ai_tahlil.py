"""AI tahlil markazi: psixologik diagnostika, raqamli etika tekshiruvi, SWOT tahlillar.

Oqim: brauzer POST /api/aitahlil/boshlash (javoblar) -> server ball hisoblaydi, avtomatik (qoidaga asoslangan)
xulosa va AI uchun anonim prompt tayyorlab, `ai_hisobot` jadvaliga yozadi -> brauzer Gemini'ga so'rov yuboradi
(PA bepul serveridan Google'ga POST osilib qoladi) -> PUT /api/aitahlil/{id}/natija AI javobini bazaga saqlaydi.
Yakunlanmagan hisobotlar (navbat) xodim brauzeri AI markazini ochganda avtomatik yakunlanadi.
main.py oxirida: `from . import ai_tahlil as _AIT; _AIT.register(app, role, get_con)`.
Promptlarga ism, login, guruh nomi yuborilmaydi (T4)."""
import json
import re
from datetime import datetime, timezone

try:
    from fastapi import Body, Depends, HTTPException, Request
except Exception:  # noqa: BLE001
    Body = Depends = HTTPException = Request = None

STAFF = ("oqituvchi", "rahbariyat", "admin")
ALL = ("talaba",) + STAFF
DAY_LIMIT = 120

PRINCIPLES = {
    1: "Maxfiylik va ma’lumotlar himoyasi",
    2: "Akademik halollik",
    3: "SI dan mas’uliyatli foydalanish",
    4: "Raqamli muloqot madaniyati",
    5: "Raqamli farovonlik",
}

# ------------------------------------------------------------------ instrumentlar
PSS = {  # Cohen, Kamarck, Mermelstein (1983) Perceived Stress Scale, 10 band; 4,5,7,8 teskari
    "title": "Seziladigan stress shkalasi (PSS-10)",
    "intro": "So‘nggi bir oy ichida quyidagilar qanchalik tez-tez bo‘ldi?",
    "opts": ["Hech qachon", "Deyarli hech qachon", "Ba’zan", "Tez-tez", "Juda tez-tez"],
    "items": [
        "Kutilmaganda yuz bergan biror narsa tufayli xafa bo‘ldingizmi?",
        "Hayotingizdagi muhim narsalarni nazorat qila olmayotgandek his qildingizmi?",
        "Asabiylashgan va stress holatida bo‘ldingizmi?",
        "Shaxsiy muammolaringizni hal qila olishingizga ishonch his qildingizmi?",
        "Ishlaringiz o‘zingiz xohlagandek ketayotganini his qildingizmi?",
        "Qilishingiz kerak bo‘lgan barcha ishlarga ulgurolmasligingizni sezdingizmi?",
        "Hayotingizdagi asabga tegadigan narsalarni jilovlay oldingizmi?",
        "Vaziyatni to‘liq boshqarayotgandek his qildingizmi?",
        "Nazoratingizdan tashqaridagi narsalar tufayli jahlingiz chiqdimi?",
        "Qiyinchiliklar shunchalik ko‘payib ketdiki, ularni yengib bo‘lmaydigandek tuyuldimi?",
    ],
    "rev": {3, 4, 6, 7},
}
WHO5 = {  # WHO-5 Well-Being Index (WHO, 1998)
    "title": "Farovonlik indeksi (WHO-5)",
    "intro": "So‘nggi ikki hafta ichida o‘zingizni qanday his qildingiz?",
    "opts": ["Hech qachon", "Ba’zida", "Vaqtning yarmidan kamida", "Vaqtning yarmidan ko‘pida", "Ko‘pincha", "Doimo"],
    "items": [
        "Kayfiyatim yaxshi va quvnoq bo‘ldi",
        "O‘zimni xotirjam va bo‘shashgan his qildim",
        "O‘zimni faol va g‘ayratli his qildim",
        "Ertalab tetik va dam olgan holda uyg‘ondim",
        "Kundalik hayotim meni qiziqtiradigan narsalarga to‘la bo‘ldi",
    ],
}
BSMAS = {  # Bergen Social Media Addiction Scale (Andreassen va boshq., 2016)
    "title": "Ijtimoiy tarmoqqa bog‘liqlik shkalasi (BSMAS)",
    "intro": "So‘nggi bir yil ichida quyidagilar qanchalik tez-tez bo‘ldi?",
    "opts": ["Juda kam", "Kam", "Ba’zan", "Tez-tez", "Juda tez-tez"],
    "items": [
        "Ijtimoiy tarmoqlar haqida o‘ylash yoki ulardan foydalanishni rejalashtirishga ko‘p vaqt sarfladingizmi?",
        "Ijtimoiy tarmoqlardan tobora ko‘proq foydalanish istagini sezdingizmi?",
        "Shaxsiy muammolarni unutish uchun ijtimoiy tarmoqlardan foydalandingizmi?",
        "Ijtimoiy tarmoqlardan foydalanishni kamaytirishga urinib, uddalay olmadingizmi?",
        "Ijtimoiy tarmoqlardan foydalanish taqiqlanganda bezovtalanib qoldingizmi?",
        "Ijtimoiy tarmoqlardan shunchalik ko‘p foydalandingizki, bu o‘qishingizga salbiy ta’sir qildimi?",
    ],
}

ETIKA_DILEMMA = {
    1: "Guruhdoshingiz guruh chatiga boshqa talabaning shaxsiy suratini uning ruxsatisiz joyladi va hamma kulyapti. Siz nima qilasiz va nima uchun?",
    2: "Kurs ishi topshirig‘i ertaga, lekin siz ulgurmayapsiz. Tanishingiz pulga tayyor ish yozib berishni taklif qildi. Qanday yo‘l tutasiz?",
    3: "Referat yozishda sun’iy intellekt chat-botidan foydalandingiz va u bir nechta manbalarni keltirdi. Ishni topshirishdan oldin nima qilasiz?",
    4: "Onlayn darsda bir talaba boshqasining xatosini masxara qilib, izohlar yozmoqda. Sizning harakatingiz qanday bo‘ladi?",
    5: "Imtihon haftasida tunlari soat 3 gacha telefonda o‘tirib qolyapsiz va darsda diqqatingiz jamlanmayapti. Nima o‘zgartirasiz?",
}
ETIKA_LIKERT = {
    1: ["Parollarimni hech kimga bermayman va har bir xizmatda alohida parol ishlataman",
        "Boshqalarning surati yoki yozishmalarini ularning roziligisiz tarqatmayman"],
    2: ["Boshqa muallifning fikri yoki matnidan foydalansam, manbasini albatta ko‘rsataman",
        "Onlayn test yoki imtihonda ruxsat etilmagan yordamdan foydalanmayman"],
    3: ["Sun’iy intellektdan foydalanganimni ochiq e’tirof etaman",
        "SI keltirgan fakt va manbalarni boshqa ishonchli manbalar orqali tekshiraman"],
    4: ["Onlayn muloqotda ham yuzma-yuz suhbatdagidek hurmat bilan yozaman",
        "Tekshirilmagan xabarni qayta tarqatishdan oldin manbasini aniqlayman"],
    5: ["Ekran vaqtimni nazorat qilaman va qurilmalardan tanaffus qilaman",
        "Tunda o‘qish yoki ijtimoiy tarmoqlar sababli uyqumni buzmayman"],
}
LIKERT5 = ["Mutlaqo qo‘shilmayman", "Qo‘shilmayman", "Betaraf", "Qo‘shilaman", "To‘liq qo‘shilaman"]
SWOT_Q = [("kuch", "Nimalarda kuchlisiz? (bilim, ko‘nikma, odatlar)"),
          ("qiyin", "Qaysi jihatlarda qiynalyapsiz?"),
          ("maqsad", "Yaqin 6 oy uchun o‘quv va kasbiy maqsadlaringiz"),
          ("tashqi", "Tashqi omillar: imkoniyatlar yoki to‘siqlar (oila, ish, internet, vaqt…)")]

KINDS = {
    "psix": {"title": "Psixologik diagnostika", "icon": "🧠", "roles": ("talaba", "oqituvchi"),
             "desc": "Stress (PSS-10), farovonlik (WHO-5) va ijtimoiy tarmoqqa bog‘liqlik (BSMAS) – AI shaxsiy psixologik hisobot va tavsiyalar beradi."},
    "etika": {"title": "Raqamli etika tekshiruvi", "icon": "⚖", "roles": ("talaba",),
              "desc": "5 tamoyil bo‘yicha 5 ta hayotiy vaziyat (erkin javob) va 10 ta o‘zini baholash bandi. AI javoblarni rubrika bo‘yicha baholaydi."},
    "swot_shaxsiy": {"title": "Shaxsiy SWOT tahlil", "icon": "🎯", "roles": ("talaba",),
                     "desc": "Platformadagi natijalaringiz (testlar, diagnostika) va o‘z fikringiz asosida AI shaxsiy SWOT va 30 kunlik reja tuzadi."},
    "swot_guruh": {"title": "Guruh / muassasa SWOT", "icon": "📊", "roles": STAFF,
                   "desc": "Guruh yoki butun muassasa ma’lumotlari (REI, fan testlari, diagnostika natijalari) asosida AI SWOT va rivojlanish rejasi."},
    "swot_sorov": {"title": "So‘rovnoma SWOT tahlili", "icon": "☑", "roles": STAFF,
                   "desc": "Tanlangan so‘rovnoma natijalari asosida AI kengaytirilgan SWOT tahlil va xulosa yozadi."},
    "etika_matn": {"title": "Materialni etik tekshirish", "icon": "🔍", "roles": STAFF,
                   "desc": "Dars materiali, e’lon, test yoki topshiriq matnini raqamli etika tamoyillariga muvofiqligini AI tekshiradi."},
    "psix_guruh": {"title": "Guruh psixologik iqlimi", "icon": "💬", "roles": STAFF,
                   "desc": "Guruh talabalarining psixologik diagnostika natijalari (anonim, n ≥ min) asosida AI guruh iqlimi hisobotini beradi."},
}

SCHEMA = """CREATE TABLE IF NOT EXISTS ai_hisobot(
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, role TEXT NOT NULL, kind TEXT NOT NULL,
  title TEXT NOT NULL, scope TEXT, ref TEXT, inp TEXT NOT NULL DEFAULT '{}', scores TEXT NOT NULL DEFAULT '{}',
  auto TEXT NOT NULL DEFAULT '{}', prompt TEXT NOT NULL DEFAULT '', ai TEXT, model TEXT,
  status TEXT NOT NULL DEFAULT 'navbat', share INTEGER NOT NULL DEFAULT 0, group_id INTEGER,
  created_at TEXT NOT NULL, done_at TEXT, tries INTEGER NOT NULL DEFAULT 0)"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _ints(a, n, lo, hi, name):
    if not isinstance(a, list) or len(a) != n:
        raise ValueError(f"{name}: {n} ta javob kerak")
    out = []
    for x in a:
        try:
            v = int(x)
        except (TypeError, ValueError):
            raise ValueError(f"{name}: noto‘g‘ri javob")
        if v < lo or v > hi:
            raise ValueError(f"{name}: javob {lo}–{hi} oralig‘ida bo‘lishi kerak")
        out.append(v)
    return out


# ------------------------------------------------------------------ ballash
def score_psix(inp: dict) -> dict:
    pss = _ints(inp.get("pss"), 10, 0, 4, "PSS-10")
    who = _ints(inp.get("who5"), 5, 0, 5, "WHO-5")
    bs = _ints(inp.get("bsmas"), 6, 1, 5, "BSMAS")
    ps = sum((4 - v) if i in PSS["rev"] else v for i, v in enumerate(pss))
    wp = sum(who) * 4
    bt = sum(bs)
    poly = sum(1 for v in bs if v >= 3) >= 4
    return {
        "stress": {"ball": ps, "max": 40, "daraja": "past" if ps <= 13 else "o‘rta" if ps <= 26 else "yuqori"},
        "farovonlik": {"ball": wp, "max": 100, "daraja": "yaxshi" if wp > 50 else "past" if wp > 28 else "juda past"},
        "tarmoq": {"ball": bt, "max": 30, "daraja": "yuqori xavf" if bt >= 24 else "o‘rta xavf" if (bt >= 19 or poly) else "past"},
    }


def score_etika(inp: dict) -> dict:
    lk = inp.get("likert") or {}
    tx = inp.get("javob") or {}
    per = {}
    for k in PRINCIPLES:
        vals = _ints(lk.get(str(k)), len(ETIKA_LIKERT[k]), 1, 5, f"{k}-tamoyil")
        ans = str(tx.get(str(k)) or "").strip()
        if len(ans) < 10:
            raise ValueError(f"{k}-vaziyatga kamida bir-ikki gap bilan javob yozing")
        per[str(k)] = {"nomi": PRINCIPLES[k], "ozbaho": round(sum(v - 1 for v in vals) / (4 * len(vals)) * 100)}
    return {"tamoyillar": per, "ozbaho": round(sum(p["ozbaho"] for p in per.values()) / 5)}


def level100(v):
    return "yuqori" if v >= 75 else "o‘rta" if v >= 50 else "past"


def auto_psix(s: dict) -> dict:
    t = []
    st, fw, tm = s["stress"], s["farovonlik"], s["tarmoq"]
    t.append(f"Stress darajasi: {st['daraja']} ({st['ball']}/40).")
    t.append(f"Farovonlik indeksi: {fw['ball']}/100 – {fw['daraja']}.")
    t.append(f"Ijtimoiy tarmoqqa bog‘liqlik: {tm['ball']}/30 – {tm['daraja']}.")
    rec = []
    if st["daraja"] != "past":
        rec.append("Kun tartibini rejalashtiring, katta vazifalarni kichik qadamlarga bo‘ling, har kuni 20–30 daqiqa jismoniy faollik qiling.")
    if fw["ball"] <= 50:
        rec.append("Dam olish va uyquga e’tibor bering; yaqinlaringiz bilan muloqot qiling.")
    if fw["ball"] <= 28:
        rec.append("Farovonlik ko‘rsatkichi juda past: universitet psixologi yoki shifokor bilan suhbatlashish tavsiya etiladi.")
    if tm["daraja"] != "past":
        rec.append("Ijtimoiy tarmoqlar uchun kunlik vaqt chegarasi qo‘ying, bildirishnomalarni o‘chiring, uxlashdan 1 soat oldin telefonni chetga qo‘ying.")
    if not rec:
        rec.append("Ko‘rsatkichlaringiz yaxshi – hozirgi muvozanatni saqlang.")
    risk = "yuqori" if (st["daraja"] == "yuqori" or fw["ball"] <= 28 or tm["daraja"] == "yuqori xavf") else \
        "o‘rta" if (st["daraja"] == "o‘rta" or fw["ball"] <= 50 or tm["daraja"] != "past") else "past"
    return {"xulosa": " ".join(t), "xavf": risk, "tavsiyalar": rec}


def auto_etika(s: dict) -> dict:
    per = s["tamoyillar"]
    weak = [p["nomi"] for p in per.values() if p["ozbaho"] < 50]
    return {"xulosa": f"O‘zini baholash bo‘yicha umumiy daraja: {s['ozbaho']}/100 ({level100(s['ozbaho'])}).",
            "tavsiyalar": [f"«{w}» tamoyiliga oid qoidalarni qayta ko‘rib chiqing." for w in weak] or
            ["O‘z bahoingiz yuqori – AI erkin javoblaringizni ham baholaydi."]}


# ------------------------------------------------------------------ promptlar
FORMAT = """Javobni FAQAT quyidagi JSON ko‘rinishida qaytar (markdown yo‘q):
{"xulosa": "3–5 gapli umumiy xulosa", "xavf": "past|o‘rta|yuqori", "bolimlar": [{"sarlavha": "...", "matn": "..."}],
 "swot": {"S": ["..."], "W": ["..."], "O": ["..."], "T": ["..."]}, "tavsiyalar": ["aniq, amaliy tavsiya"],
 "reja": [{"muddat": "1-hafta", "harakat": "..."}]%s}"""
LANGS = {"uz": "o‘zbek (lotin)", "ru": "rus", "en": "ingliz"}


def _head(lang: str) -> str:
    return (f"Sen oliy ta’lim muassasasidagi «RaqamEtika» platformasining tahlilchi-psixolog va raqamli etika bo‘yicha "
            f"ekspertisan. Javobni {LANGS.get(lang, LANGS['uz'])} tilida, aniq, xolis, hurmat bilan va tibbiy tashxis "
            f"qo‘ymasdan yoz. Ma’lumotlar anonim.\n\n")


def build_prompt(kind: str, data: dict, lang: str = "uz") -> str:
    J = lambda x: json.dumps(x, ensure_ascii=False)  # noqa: E731
    h = _head(lang)
    if kind == "psix":
        return h + ("Talabaning psixologik skrining natijalari (PSS-10 stress 0–40, WHO-5 farovonlik 0–100, "
                    "BSMAS ijtimoiy tarmoqqa bog‘liqlik 6–30) va bandlar bo‘yicha javoblari:\n" + J(data) +
                    "\n\nShaxsiy psixologik hisobot yoz: holat talqini, kuchli tomonlar va xavf omillari (swot), raqamli "
                    "gigiyena va stressni boshqarish bo‘yicha 5–7 amaliy tavsiya, 4 haftalik reja. Agar WHO-5 ≤ 28 yoki "
                    "stress yuqori bo‘lsa, mutaxassis (psixolog) bilan suhbatni muloyim tavsiya qil.\n" + FORMAT % "")
    if kind == "etika":
        return h + ("Talabaning raqamli etika bo‘yicha 5 ta vaziyatga erkin javoblari va o‘zini baholash (0–100) natijalari:\n"
                    + J(data) + "\n\nHar bir javobni tegishli tamoyil bo‘yicha 0–100 ballda baholang (rubrika: muammoni "
                    "to‘g‘ri aniqlash 30, etik me’yor/qoidaga tayanish 30, mas’uliyatli va amaliy harakat 30, asoslash 10). "
                    "Har bir tamoyil uchun bo‘lim yozing: nima yaxshi, nima yetishmaydi. O‘z bahosi bilan amaliy javob "
                    "o‘rtasidagi farqni izohlang (xavf: zaif tamoyillar soni).\n" + FORMAT % ',\n "ballar": {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}')
    if kind == "swot_shaxsiy":
        return h + ("Talabaning platformadagi natijalari va o‘zi haqidagi fikrlari:\n" + J(data) +
                    "\n\nShaxsiy SWOT tahlil tuz (S – ichki kuchli, W – ichki zaif, O – tashqi imkoniyat, T – tashqi xavf; har "
                    "birida 3–6 band, ma’lumotlarga tayan). So‘ng 30 kunlik rivojlanish rejasi (haftalar bo‘yicha) va tavsiyalar.\n" + FORMAT % "")
    if kind == "swot_guruh":
        return h + ("Quyida o‘quv guruhi yoki muassasa bo‘yicha agregat (anonim) ko‘rsatkichlar: raqamli etika indeksi (REI) "
                    "indikatorlari, fan testlari, psixologik va etika diagnostikasi natijalari:\n" + J(data) +
                    "\n\nTa’lim sifati va raqamli etika nuqtayi nazaridan SWOT tahlil tuz, har bandni raqamlar bilan asosla. "
                    "Rahbariyat va o‘qituvchi uchun ustuvor chora-tadbirlar rejasi (muddat bilan) va xavf darajasini ber.\n" + FORMAT % "")
    if kind == "swot_sorov":
        return h + ("So‘rovnoma natijalari (savollar bo‘yicha indeks 0–100, SWOT teglari, qamrov):\n" + J(data) +
                    "\n\nKengaytirilgan SWOT tahlil, asosiy topilmalar, muammoli savollar talqini, chora-tadbirlar rejasi.\n" + FORMAT % "")
    if kind == "etika_matn":
        return h + ("Quyidagi o‘quv materiali/matnni raqamli etika tamoyillari (maxfiylik va shaxsiy ma’lumotlar, akademik "
                    "halollik va mualliflik huquqi, SI dan mas’uliyatli foydalanish, hurmatli muloqot va kamsitmaslik, "
                    "raqamli farovonlik) bo‘yicha tekshir. Har bir topilgan muammo uchun iqtibos, sabab va to‘g‘rilangan "
                    "variant ber; xavf darajasini baholang.\n\nMATN:\n" + str(data.get("matn", ""))[:30000] +
                    "\n\nQo‘shimcha kontekst: " + J({k: v for k, v in data.items() if k != "matn"}) + "\n" +
                    FORMAT % ',\n "muammolar": [{"tamoyil": "...", "iqtibos": "...", "sabab": "...", "tuzatish": "..."}]')
    if kind == "psix_guruh":
        return h + ("Guruh talabalarining psixologik skrining natijalari (anonim agregat):\n" + J(data) +
                    "\n\nGuruhning psixologik iqlimi bo‘yicha hisobot: holat, xavf guruhlari ulushi, kurator va o‘qituvchi "
                    "uchun amaliy tavsiyalar, 4 haftalik reja. Shaxslarni aniqlashga urinma.\n" + FORMAT % "")
    raise ValueError("Noma’lum tahlil turi")


def clean_ai(text: str) -> dict:
    """AI javobidan JSON ajratib oladi va hajmini cheklaydi."""
    s = (text or "").strip()
    s = re.sub(r"^```(?:json)?|```$", "", s, flags=re.M).strip()
    try:
        j = json.loads(s)
    except Exception:  # noqa: BLE001
        m = re.search(r"\{.*\}", s, re.S)
        try:
            j = json.loads(m.group(0)) if m else None
        except Exception:  # noqa: BLE001
            j = None
    if not isinstance(j, dict):  # uzilgan JSON: hech bo'lmasa xulosani ajratib olamiz
        m = re.search(r'"xulosa"\s*:\s*"((?:[^"\\]|\\.)*)', s)
        if m:
            try:
                return {"xulosa": json.loads('"' + m.group(1) + '"')[:6000]}
            except Exception:  # noqa: BLE001
                return {"xulosa": m.group(1)[:6000]}
        return {"xulosa": s[:20000]}

    def st(x, n=4000):
        return str(x or "")[:n]

    def lst(x, n=20):
        return [st(i, 1500) for i in (x if isinstance(x, list) else [])][:n]
    out = {"xulosa": st(j.get("xulosa"), 6000), "xavf": st(j.get("xavf"), 20)}
    out["bolimlar"] = [{"sarlavha": st(b.get("sarlavha"), 200), "matn": st(b.get("matn"), 6000)}
                       for b in (j.get("bolimlar") or []) if isinstance(b, dict)][:20]
    sw = j.get("swot") if isinstance(j.get("swot"), dict) else {}
    out["swot"] = {k: lst(sw.get(k), 10) for k in "SWOT"}
    out["tavsiyalar"] = lst(j.get("tavsiyalar"))
    out["reja"] = [{"muddat": st(r.get("muddat"), 60), "harakat": st(r.get("harakat"), 800)}
                   for r in (j.get("reja") or []) if isinstance(r, dict)][:20]
    if isinstance(j.get("ballar"), dict):
        b = {}
        for k in map(str, PRINCIPLES):
            try:
                b[k] = max(0, min(100, round(float(j["ballar"].get(k)))))
            except (TypeError, ValueError):
                pass
        out["ballar"] = b
    if isinstance(j.get("muammolar"), list):
        out["muammolar"] = [{k: st(m.get(k), 1500) for k in ("tamoyil", "iqtibos", "sabab", "tuzatish")}
                            for m in j["muammolar"] if isinstance(m, dict)][:30]
    return out


# ------------------------------------------------------------------ platforma ma'lumotlari (anonim)
def _q(con, sql, args=()):
    try:
        return [dict(r) for r in con.execute(sql, args)]
    except Exception:  # noqa: BLE001  (jonli bazada jadval/ustun bo'lmasligi mumkin)
        return []


def _min_n(con) -> int:
    r = _q(con, "SELECT value FROM settings WHERE key='min_group_n'")
    try:
        return int(r[0]["value"]) if r else 10
    except ValueError:
        return 10


def student_context(con, u) -> dict:
    sid = u["student_id"]
    out = {}
    if sid:
        m = _q(con, """SELECT i.title, m.indicator, m.value, p.name davr FROM measurements m JOIN periods p ON p.id=m.period_id
                      LEFT JOIN indicators i ON i.code=m.indicator WHERE m.student_id=? AND m.period_id=
                      (SELECT MAX(period_id) FROM measurements WHERE student_id=?)""", (sid, sid))
        if m:
            out["rei_davr"] = m[0]["davr"]
            out["rei_indikatorlar"] = {(r["title"] or r["indicator"]): round(r["value"], 3) for r in m}
    t = _q(con, """SELECT b.subject, b.title, a.score FROM test_attempts a JOIN test_banks b ON b.id=a.bank_id
                   WHERE a.user_id=? AND a.finished_at IS NOT NULL AND COALESCE(a.annulled,0)=0 ORDER BY a.id DESC LIMIT 30""", (u["id"],))
    if t:
        out["fan_testlari"] = [{"fan": r["subject"] or r["title"], "ball_foiz": r["score"]} for r in t]
    for kind in ("psix", "etika"):
        r = _q(con, "SELECT scores FROM ai_hisobot WHERE user_id=? AND kind=? ORDER BY id DESC LIMIT 1", (u["id"], kind))
        if r:
            out[kind + "_natija"] = json.loads(r[0]["scores"])
    return out


def _avg(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 2) if xs else None


def group_context(con, gid) -> dict:
    """gid=None – butun muassasa. Kichik guruhlarda psixologik ma'lumot yashiriladi (n < min_n, T4)."""
    mn = _min_n(con)
    if gid:
        g = _q(con, """SELECT g.course, g.direction, f.name faculty FROM groups_ g LEFT JOIN faculties f ON f.id=g.faculty_id
                       WHERE g.id=?""", (gid,))
        st = [r["id"] for r in _q(con, "SELECT id FROM students WHERE group_id=?", (gid,))]
        out = {"daraja": "guruh", "kurs": g[0]["course"] if g else None, "yonalish": g[0]["direction"] if g else None}
    else:
        st = [r["id"] for r in _q(con, "SELECT id FROM students")]
        out = {"daraja": "muassasa", "guruhlar_soni": len(_q(con, "SELECT id FROM groups_"))}
    out["talabalar_soni"] = len(st)
    if not st:
        return out
    ph = ",".join("?" * len(st))
    per = _q(con, f"SELECT MAX(period_id) p FROM measurements WHERE student_id IN ({ph})", st)
    if per and per[0]["p"]:
        rows = _q(con, f"""SELECT COALESCE(i.title, m.indicator) t, AVG(m.value) v, COUNT(*) n FROM measurements m
                           LEFT JOIN indicators i ON i.code=m.indicator WHERE m.period_id=? AND m.student_id IN ({ph})
                           GROUP BY m.indicator""", [per[0]["p"]] + st)
        out["rei_indikatorlar_ortacha"] = {r["t"]: {"ortacha": round(r["v"], 3), "n": r["n"]} for r in rows if r["n"] >= min(mn, 3)}
    uids = [r["id"] for r in _q(con, f"SELECT id FROM users WHERE student_id IN ({ph})", st)]
    if uids:
        uh = ",".join("?" * len(uids))
        tr = _q(con, f"""SELECT COALESCE(b.subject,b.title) fan, AVG(a.score) s, COUNT(*) n,
                         SUM(CASE WHEN a.score >= b.pass_pct THEN 1 ELSE 0 END) o FROM test_attempts a
                         JOIN test_banks b ON b.id=a.bank_id WHERE a.finished_at IS NOT NULL AND COALESCE(a.annulled,0)=0
                         AND a.user_id IN ({uh}) GROUP BY fan ORDER BY n DESC LIMIT 15""", uids)
        out["fan_testlari"] = [{"fan": r["fan"], "ortacha_foiz": round(r["s"] or 0, 1), "urinishlar": r["n"],
                                "otish_foizi": round(100 * (r["o"] or 0) / r["n"], 1)} for r in tr]
        out["psixologik"] = psix_aggregate(con, uids, mn)
        et = _latest(con, uids, "etika")
        if len(et) >= min(mn, 5):
            out["etika_diagnostika"] = {"n": len(et), "tamoyillar_ozbaho": {
                PRINCIPLES[k]: _avg([e["tamoyillar"][str(k)]["ozbaho"] for e in et if "tamoyillar" in e]) for k in PRINCIPLES},
                "ai_ballar": {PRINCIPLES[k]: _avg([(e.get("ai_ballar") or {}).get(str(k)) for e in et]) for k in PRINCIPLES}}
    return out


def _latest(con, uids, kind):
    if not uids:
        return []
    uh = ",".join("?" * len(uids))
    rows = _q(con, f"""SELECT scores FROM ai_hisobot WHERE id IN (SELECT MAX(id) FROM ai_hisobot WHERE kind=? AND user_id IN ({uh})
                       GROUP BY user_id)""", [kind] + uids)
    return [json.loads(r["scores"]) for r in rows]


def psix_aggregate(con, uids, mn):
    ps = _latest(con, uids, "psix")
    if len(ps) < mn:
        return {"n": len(ps), "izoh": f"n < {mn}: maxfiylik uchun yashirilgan"}
    agg = {"n": len(ps)}
    for key in ("stress", "farovonlik", "tarmoq"):
        lv = {}
        for p in ps:
            lv[p[key]["daraja"]] = lv.get(p[key]["daraja"], 0) + 1
        agg[key] = {"ortacha": _avg([p[key]["ball"] for p in ps]), "darajalar_foiz": {k: round(100 * v / len(ps)) for k, v in lv.items()}}
    return agg


# ------------------------------------------------------------------ API
def register(app, role, get_con):
    from . import db as _db
    ready = {"ok": False}
    use: dict = {}

    def con_a(con=Depends(get_con)):
        if not ready["ok"]:
            con.execute(SCHEMA)
            con.execute("CREATE INDEX IF NOT EXISTS ix_aih_user ON ai_hisobot(user_id, kind)")
            con.execute("CREATE INDEX IF NOT EXISTS ix_aih_status ON ai_hisobot(status)")
            con.commit()
            ready["ok"] = True
        return con

    def lang_of(request) -> str:
        l = (request.headers.get("x-lang") or "uz")[:2].lower()
        return l if l in LANGS else "uz"

    def my_groups(con, u):
        if u["role"] == "oqituvchi":
            return [r["group_id"] for r in _q(con, "SELECT group_id FROM teacher_groups WHERE user_id=?", (u["id"],))]
        return None  # hammasi

    def group_of(con, u):
        if not u["student_id"]:
            return None
        r = _q(con, "SELECT group_id FROM students WHERE id=?", (u["student_id"],))
        return r[0]["group_id"] if r else None

    def can_see(con, u, r) -> bool:
        if r["user_id"] == u["id"] or u["role"] == "admin":
            return True
        if r["role"] == "talaba":
            if not r["share"]:
                return False
            if u["role"] == "rahbariyat":
                return True
            return u["role"] == "oqituvchi" and r["group_id"] in (my_groups(con, u) or [])
        return u["role"] == "rahbariyat"

    def row_out(r, full=False):
        d = {k: r[k] for k in ("id", "user_id", "role", "kind", "title", "scope", "ref", "status", "share", "created_at", "done_at", "model")}
        d["scores"] = json.loads(r["scores"] or "{}")
        d["auto"] = json.loads(r["auto"] or "{}")
        d["ai"] = json.loads(r["ai"]) if r["ai"] else None
        d["kind_title"] = KINDS.get(r["kind"], {}).get("title", r["kind"])
        d["icon"] = KINDS.get(r["kind"], {}).get("icon", "🤖")
        if full:
            d["inp"] = json.loads(r["inp"] or "{}")
        return d

    def ai_ok(con, u) -> bool:
        if u["role"] in STAFF:
            return True
        return (_db.get_setting(con, "ai_talaba", "1") or "1") == "1"

    @app.get("/api/aitahlil/katalog", tags=["AI tahlil"])
    def katalog(u=Depends(role(*ALL)), con=Depends(con_a)):
        kinds = {k: {kk: v[kk] for kk in ("title", "icon", "desc")} for k, v in KINDS.items() if u["role"] in v["roles"]}
        groups = []
        if u["role"] in STAFF:
            mg = my_groups(con, u)
            gs = _q(con, "SELECT id, name, course FROM groups_ ORDER BY name")
            groups = [g for g in gs if mg is None or g["id"] in mg]
        return {"kinds": kinds, "groups": groups, "enabled": bool(_db.get_setting(con, "gemini_key", "")),
                "ai_for_me": ai_ok(con, u), "ai_talaba": (_db.get_setting(con, "ai_talaba", "1") or "1") == "1",
                "min_n": _min_n(con),
                "instr": {"pss": PSS | {"rev": sorted(PSS["rev"])}, "who5": WHO5, "bsmas": BSMAS,
                          "dilemma": ETIKA_DILEMMA, "etika_likert": ETIKA_LIKERT, "likert5": LIKERT5,
                          "principles": PRINCIPLES, "swot_q": SWOT_Q}}

    @app.get("/api/aitahlil/ulanish", tags=["AI tahlil"])
    def ulanish(u=Depends(role(*ALL)), con=Depends(con_a)):
        """Gemini'ga brauzerdan ulanish (foydalanuvchi 2026-12-15: talabalarga ham ruxsat, admin o'chirib qo'yishi mumkin)."""
        key = _db.get_setting(con, "gemini_key", "") or ""
        if not key:
            raise HTTPException(400, "Sun’iy intellekt hali ulanmagan (administrator sozlaydi)")
        if not ai_ok(con, u):
            raise HTTPException(403, "AI talabalar uchun o‘chirilgan – hisobot xodim tomonidan avtomatik tayyorlanadi")
        k = (u["id"], now()[:10])
        if use.get(k, 0) >= DAY_LIMIT:
            raise HTTPException(429, "Bugungi AI so‘rovlar limiti tugadi")
        use[k] = use.get(k, 0) + 1
        return {"key": key, "model": _db.get_setting(con, "gemini_model", "") or "models/gemini-2.5-flash",
                "mode": _db.get_setting(con, "gemini_auth", "") or "h"}

    @app.put("/api/aitahlil/sozlama", tags=["AI tahlil"])
    def sozlama(body: dict = Body(...), u=Depends(role("admin")), con=Depends(con_a)):
        _db.set_setting(con, "ai_talaba", "1" if body.get("ai_talaba") else "0")
        con.commit()
        return {"ok": True}

    @app.post("/api/aitahlil/boshlash", tags=["AI tahlil"])
    def boshlash(request: Request, body: dict = Body(...), u=Depends(role(*ALL)), con=Depends(con_a)):
        kind = str(body.get("kind") or "")
        if kind not in KINDS or u["role"] not in KINDS[kind]["roles"]:
            raise HTTPException(403, "Bu tahlil turi sizning rolingiz uchun emas")
        inp = body.get("inp") or {}
        if not isinstance(inp, dict) or len(json.dumps(inp)) > 120_000:
            raise HTTPException(400, "Ma’lumot juda katta yoki noto‘g‘ri")
        lang = lang_of(request)
        scores, auto, data, scope, ref, title = {}, {}, {}, "shaxsiy", None, KINDS[kind]["title"]
        gid = group_of(con, u)
        try:
            if kind == "psix":
                scores = score_psix(inp)
                auto = auto_psix(scores)
                data = {"ballar": scores, "pss_javoblar": inp["pss"], "who5_javoblar": inp["who5"], "bsmas_javoblar": inp["bsmas"],
                        "rol": u["role"]}
            elif kind == "etika":
                scores = score_etika(inp)
                auto = auto_etika(scores)
                data = {"tamoyillar": {k: {"nomi": PRINCIPLES[k], "vaziyat": ETIKA_DILEMMA[k],
                                           "javob": str(inp["javob"][str(k)])[:3000],
                                           "ozbaho_0_100": scores["tamoyillar"][str(k)]["ozbaho"]} for k in PRINCIPLES}}
            elif kind == "swot_shaxsiy":
                own = {k: str(inp.get(k) or "")[:2000] for k, _ in SWOT_Q}
                if sum(len(v.strip()) for v in own.values()) < 15:
                    raise ValueError("Kamida bir-ikki savolga javob yozing")
                ctx = student_context(con, u)
                data = {"talaba_fikri": own, "platforma_natijalari": ctx}
                scores = {"manbalar": sorted(ctx.keys())}
                auto = {"xulosa": "Ma’lumotlar to‘plandi: " + (", ".join(ctx.keys()) or "platforma natijalari hali yo‘q") + "."}
            elif kind in ("swot_guruh", "psix_guruh"):
                g = inp.get("group_id")
                mg = my_groups(con, u)
                if g in (None, "", "all"):
                    if u["role"] == "oqituvchi":
                        raise ValueError("Guruhni tanlang")
                    g = None
                else:
                    g = int(g)
                    if mg is not None and g not in mg:
                        raise HTTPException(403, "Bu guruh sizga biriktirilmagan")
                gn = _q(con, "SELECT name FROM groups_ WHERE id=?", (g,)) if g else []
                scope, ref = ("guruh", str(g)) if g else ("muassasa", None)
                title += " – " + (gn[0]["name"] if gn else "Muassasa")
                if kind == "swot_guruh":
                    data = group_context(con, g)
                    data["izoh"] = str(inp.get("izoh") or "")[:3000]
                    scores = {"talabalar": data.get("talabalar_soni", 0)}
                else:
                    st = [r["id"] for r in _q(con, "SELECT id FROM users WHERE student_id IN (SELECT id FROM students"
                                                   + (" WHERE group_id=?)" if g else ")"), (g,) if g else ())]
                    data = psix_aggregate(con, st, _min_n(con))
                    if "stress" not in data:
                        raise ValueError(f"Psixologik diagnostikani topshirganlar soni yetarli emas ({data['n']} < {_min_n(con)}): maxfiylik uchun tahlil qilinmaydi")
                    scores = data
                auto = {"xulosa": f"{scope.capitalize()} ma’lumotlari to‘plandi."}
            elif kind == "swot_sorov":
                sv = inp.get("sorov") or {}
                if not isinstance(sv, dict) or not sv.get("title"):
                    raise ValueError("So‘rovnomani tanlang")
                scope, ref = "sorov", str(inp.get("survey_id") or "")
                title += " – " + str(sv.get("title"))[:120]
                data = sv
                scores = {"javoblar": sv.get("n")}
                auto = {"xulosa": "So‘rovnoma natijalari to‘plandi.", "swot": sv.get("swot") if isinstance(sv.get("swot"), dict) else {}}
            elif kind == "etika_matn":
                txt = str(inp.get("matn") or "").strip()
                if len(txt) < 30:
                    raise ValueError("Tekshiriladigan matnni kiriting (kamida 30 belgi)")
                scope = "matn"
                title += " – " + (str(inp.get("nomi") or "").strip()[:80] or txt[:50])
                data = {"matn": txt[:30000], "turi": str(inp.get("turi") or "")[:80], "auditoriya": str(inp.get("auditoriya") or "")[:80]}
                scores = {"belgilar": len(txt)}
                auto = {"xulosa": "Matn tekshiruvga qabul qilindi."}
        except ValueError as e:
            raise HTTPException(400, str(e))
        prompt = build_prompt(kind, data, lang)
        share = 1 if body.get("share") else 0
        rid = con.execute("""INSERT INTO ai_hisobot(user_id,role,kind,title,scope,ref,inp,scores,auto,prompt,status,share,group_id,created_at)
                             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                          (u["id"], u["role"], kind, title, scope, ref, json.dumps(inp, ensure_ascii=False),
                           json.dumps(scores, ensure_ascii=False), json.dumps(auto, ensure_ascii=False), prompt,
                           "navbat", share, gid, now())).lastrowid
        con.commit()
        r = con.execute("SELECT * FROM ai_hisobot WHERE id=?", (rid,)).fetchone()
        return {**row_out(r), "prompt": prompt, "ai_for_me": ai_ok(con, u)}

    @app.put("/api/aitahlil/{rid}/natija", tags=["AI tahlil"])
    def natija(rid: int, body: dict = Body(...), u=Depends(role(*ALL)), con=Depends(con_a)):
        r = con.execute("SELECT * FROM ai_hisobot WHERE id=?", (rid,)).fetchone()
        if not r:
            raise HTTPException(404, "Hisobot topilmadi")
        if r["user_id"] != u["id"] and not (u["role"] in STAFF and r["status"] != "tayyor"):
            raise HTTPException(403, "Ruxsat yo‘q")
        if body.get("xato"):
            con.execute("UPDATE ai_hisobot SET tries=tries+1 WHERE id=?", (rid,))
            con.commit()
            return {"ok": True}
        txt = str(body.get("text") or "")
        if len(txt.strip()) < 20:
            raise HTTPException(400, "AI javobi bo‘sh")
        ai = clean_ai(txt[:200_000])
        sc = json.loads(r["scores"] or "{}")
        if r["kind"] == "etika" and ai.get("ballar"):
            sc["ai_ballar"] = ai["ballar"]
            per = sc.get("tamoyillar", {})
            for k, v in ai["ballar"].items():
                if k in per:
                    per[k]["ai"] = v
                    per[k]["yakuniy"] = round(0.4 * per[k]["ozbaho"] + 0.6 * v)
            if per and all("yakuniy" in p for p in per.values()):
                sc["yakuniy"] = round(sum(p["yakuniy"] for p in per.values()) / len(per))
        con.execute("UPDATE ai_hisobot SET ai=?, scores=?, model=?, status='tayyor', done_at=? WHERE id=?",
                    (json.dumps(ai, ensure_ascii=False), json.dumps(sc, ensure_ascii=False), str(body.get("model") or "")[:80], now(), rid))
        con.commit()
        return row_out(con.execute("SELECT * FROM ai_hisobot WHERE id=?", (rid,)).fetchone(), True)

    @app.get("/api/aitahlil/navbat", tags=["AI tahlil"])
    def navbat(u=Depends(role(*STAFF)), con=Depends(con_a)):
        """Yakunlanmagan hisobotlar (promptlar anonim) – xodim brauzeri avtomatik yakunlaydi."""
        rows = _q(con, """SELECT id, prompt, kind FROM ai_hisobot WHERE status='navbat' AND tries < 5
                          AND created_at < ? ORDER BY id LIMIT 5""",
                  (datetime.fromtimestamp(datetime.now(timezone.utc).timestamp() - 90, timezone.utc).isoformat(timespec="seconds"),))
        return {"items": rows}

    @app.get("/api/aitahlil/hisobotlar", tags=["AI tahlil"])
    def hisobotlar(kind: str = "", scope: str = "", u=Depends(role(*ALL)), con=Depends(con_a)):
        rows = con.execute("SELECT * FROM ai_hisobot ORDER BY id DESC LIMIT 1500").fetchall()
        out, names = [], {}
        for r in rows:
            if kind and r["kind"] != kind:
                continue
            if scope == "mine" and r["user_id"] != u["id"]:
                continue
            if not can_see(con, u, r):
                continue
            d = row_out(r)
            if r["user_id"] != u["id"]:
                if r["user_id"] not in names:
                    n = _q(con, "SELECT full_name, login FROM users WHERE id=?", (r["user_id"],))
                    names[r["user_id"]] = (n[0]["full_name"] or n[0]["login"]) if n else "—"
                d["owner"] = names[r["user_id"]]
            out.append(d)
            if len(out) >= 300:
                break
        return {"items": out}

    @app.get("/api/aitahlil/hisobot/{rid}", tags=["AI tahlil"])
    def hisobot(rid: int, u=Depends(role(*ALL)), con=Depends(con_a)):
        r = con.execute("SELECT * FROM ai_hisobot WHERE id=?", (rid,)).fetchone()
        if not r or not can_see(con, u, r):
            raise HTTPException(404, "Hisobot topilmadi")
        d = row_out(r, True)
        if r["user_id"] == u["id"] and r["status"] != "tayyor":
            d["prompt"] = r["prompt"]
        return d

    @app.patch("/api/aitahlil/hisobot/{rid}", tags=["AI tahlil"])
    def ulashish(rid: int, body: dict = Body(...), u=Depends(role(*ALL)), con=Depends(con_a)):
        r = con.execute("SELECT * FROM ai_hisobot WHERE id=?", (rid,)).fetchone()
        if not r or r["user_id"] != u["id"]:
            raise HTTPException(404, "Hisobot topilmadi")
        con.execute("UPDATE ai_hisobot SET share=? WHERE id=?", (1 if body.get("share") else 0, rid))
        con.commit()
        return {"ok": True}

    @app.post("/api/aitahlil/hisobot/{rid}/qayta", tags=["AI tahlil"])
    def qayta(rid: int, u=Depends(role(*ALL)), con=Depends(con_a)):
        r = con.execute("SELECT * FROM ai_hisobot WHERE id=?", (rid,)).fetchone()
        if not r or not (r["user_id"] == u["id"] or u["role"] == "admin"):
            raise HTTPException(404, "Hisobot topilmadi")
        return {"id": rid, "prompt": r["prompt"]}

    @app.delete("/api/aitahlil/hisobot/{rid}", tags=["AI tahlil"])
    def ochir(rid: int, u=Depends(role(*ALL)), con=Depends(con_a)):
        r = con.execute("SELECT * FROM ai_hisobot WHERE id=?", (rid,)).fetchone()
        if not r or not (r["user_id"] == u["id"] or u["role"] == "admin"):
            raise HTTPException(404, "Hisobot topilmadi")
        con.execute("DELETE FROM ai_hisobot WHERE id=?", (rid,))
        con.commit()
        return {"ok": True}

    @app.get("/api/aitahlil/statistika", tags=["AI tahlil"])
    def statistika(u=Depends(role(*STAFF)), con=Depends(con_a)):
        mn = _min_n(con)
        mg = my_groups(con, u)
        cnt = _q(con, "SELECT kind, status, COUNT(*) n FROM ai_hisobot GROUP BY kind, status")
        by = {}
        for r in cnt:
            b = by.setdefault(r["kind"], {"title": KINDS.get(r["kind"], {}).get("title", r["kind"]), "jami": 0, "tayyor": 0})
            b["jami"] += r["n"]
            if r["status"] == "tayyor":
                b["tayyor"] += r["n"]
        if mg is None:
            uids = [r["id"] for r in _q(con, "SELECT id FROM users WHERE role='talaba'")]
        elif mg:
            uids = [r["id"] for r in _q(con, f"SELECT id FROM users WHERE student_id IN (SELECT id FROM students WHERE group_id IN ({','.join('?' * len(mg))}))", mg)]
        else:
            uids = []
        et = _latest(con, uids, "etika")
        etika = None
        if len(et) >= min(mn, 5):
            etika = {"n": len(et), "tamoyillar": [{"nomi": PRINCIPLES[k],
                                                    "ozbaho": _avg([e["tamoyillar"][str(k)]["ozbaho"] for e in et if "tamoyillar" in e]),
                                                    "ai": _avg([(e.get("ai_ballar") or {}).get(str(k)) for e in et])} for k in PRINCIPLES]}
        return {"turlar": by, "psix": psix_aggregate(con, uids, mn), "etika": etika, "min_n": mn,
                "navbat": sum(r["n"] for r in cnt if r["status"] == "navbat")}

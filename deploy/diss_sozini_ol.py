#!/usr/bin/env python3
"""RaqamEtika: platformadagi «dissertatsiya» so'zini (uz/ru/en) olib tashlash.
Faqat matn o'zgaradi, funksiyalar o'zgarmaydi. Har bir o'zgargan fayl zaxiralanadi (*.bak_nd_1215),
Python import tekshiruvi o'tmasa hammasi qaytariladi.
Ishlatish:  python3.12 diss_sozini_ol.py [ILOVA_PAPKA] [--db DB] [--dry]
"""
import os, re, sys, shutil, sqlite3, subprocess

VER = "1215nd"
R = [
 # ---------- uz (uzunlari oldin) ----------
 ('Dissertatsiya: Asadova Sh.M., "O‘quv jarayonida raqamli etika (digital ethics) tamoyillarini\njoriy etish uchun tahliliy platforma ishlab chiqish" (magistrlik dissertatsiyasi, III bob).\n', ''),
 ("Bepul hisobda 512 MB joy va 1 ta veb-ilova bor – dissertatsiya tajribasi uchun yetarli.", "Bepul hisobda 512 MB joy va 1 ta veb-ilova bor – tajriba uchun yetarli."),
 ("Bosqichlar dissertatsiyadagi blok-sxema bilan bir xil", "Bosqichlar REI blok-sxemasi bilan bir xil"),
 ("Dissertatsiya instrumenti (2.2–2.3-paragraflar) bo‘yicha tahlil", "Raqamli etika instrumenti bo‘yicha tahlil"),
 ("Dissertatsiya instrumenti bo‘yicha tahlil (2.3-paragraf)", "Raqamli etika instrumenti bo‘yicha tahlil"),
 ("Raqamli etika modellari – dissertatsiya II–III boblari asosida.", "Raqamli etika modellari."),
 ("Bu modul dissertatsiyadagi modellarni", "Bu modul raqamli etika modellarini"),
 (" (dissertatsiya jadvallari)", ""),
 ("Dissertatsiya modellari: tamoyillar", "Raqamli etika modellari: tamoyillar"),
 ("Dissertatsiya so‘rovnomalari: har biri", "Raqamli etika so‘rovnomalari: har biri"),
 ("Dissertatsiya III bob, 3.2-band, (3.1)–(3.3) formulalar:", "REI hisoblash, (3.1)–(3.3) formulalar:"),
 ("(dissertatsiyadagi shkala: ", "(shkala: "),
 ("(dissertatsiya instrumenti asosida qisqa shakl)", "(raqamli etika instrumenti asosida qisqa shakl)"),
 ("dissertatsiya instrumenti (2.3-paragraf, 1-ilova)", "raqamli etika instrumenti"),
 ("so‘rovnomasi (dissertatsiya instrumenti)", "so‘rovnomasi (to‘liq shakl)"),
 ("# dissertatsiya instrumenti:", "# raqamli etika instrumenti:"),
 ("(dissertatsiyadagi beshta raqamli etika tamoyili asosida)", "(beshta raqamli etika tamoyili asosida)"),
 ("Darajalar dissertatsiyadagi chegaralar bilan bir xil:", "Darajalar chegaralari:"),
 ("Dissertatsiya tadqiqoti natijalari", "Raqamli etika tadqiqoti natijalari"),
 ("Raqamli etika – dissertatsiya tadqiqoti", "Raqamli etika tadqiqoti"),
 ("dissertatsiya tadqiqoti: raqamli etika so‘rovnomalari", "raqamli etika tadqiqoti: so‘rovnomalar"),
 ("Dissertatsiya tadqiqoti", "Raqamli etika tadqiqoti"),
 ("Dissertatsiya rasmlarining platformadagi jonli ko‘rinishlari", "Raqamli etika modellarining platformadagi jonli ko‘rinishlari"),
 ("Raqamli etika: dissertatsiya modellari (II–III bob)", "Raqamli etika modellari"),
 ("Dissertatsiya modellari · II–III bob", "Raqamli etika modellari"),
 ("Natijalar dissertatsiyadagi 0–49", "Natijalar 0–49"),
 ("dissertatsiya instrumenti: tamoyillar bo‘yicha", "raqamli etika instrumenti: tamoyillar bo‘yicha"),
 ("Dissertatsiya tahlili (II bob)", "Raqamli etika tahlili"),
 ("diagnostika va dissertatsiya so‘rovnomasi", "diagnostika va raqamli etika so‘rovnomasi"),
 ("Talabalar va o‘qituvchilardan dissertatsiya instrumenti (2.3-paragraf) bo‘yicha so‘rovnoma oling. Natijalar besh tamoyil (I1–I5) bo‘yicha K_i, REI₀ va Kronbax α ko‘rinishida avtomatik hisoblanadi; Excel’da II bob uchun tayyor jadvallar beriladi.",
  "Talabalar va o‘qituvchilardan raqamli etika instrumenti bo‘yicha so‘rovnoma oling. Natijalar besh tamoyil (I1–I5) bo‘yicha K_i, REI₀ va Kronbax α ko‘rinishida avtomatik hisoblanadi; Excel’da tayyor jadvallar beriladi."),
 ("dissertatsiya_sorovnoma_", "raqamli_etika_sorovnoma_"),
 ("Dissertatsiya III bob, 3.2-band; kompozit indekslar metodikasi (OECD/JRC)", "Kompozit indekslar metodikasi (OECD/JRC)"),
 ("Dissertatsiya instrumenti (A–F bloklar, I1–I5) bir bosishda yuboriladi; natijalar II bob jadvallari ko‘rinishida hisoblanadi.",
  "Raqamli etika instrumenti (A–F bloklar, I1–I5) bir bosishda yuboriladi; natijalar jadvallar ko‘rinishida hisoblanadi."),
 ("Bu sahifa dissertatsiyadagi REI hisoblash algoritmi", "Bu sahifa REI hisoblash algoritmi"),
 ("Dissertatsiya 3.12-jadvali shakli", "Tajriba va nazorat guruhlari jadvali"),
 ("Hali dissertatsiya so‘rovnomasi yuborilmagan", "Hali raqamli etika so‘rovnomasi yuborilmagan"),
 ("ilmiy tadqiqot (magistrlik dissertatsiyasi) doirasida", "ilmiy tadqiqot doirasida"),
 ("ilmiy maqsadda (magistrlik dissertatsiyasi) ishlatiladi", "ilmiy maqsadda ishlatiladi"),
 (" (magistrlik dissertatsiyasi)", ""),
 ("Dastur magistrlik dissertatsiyasining III bobidagi modelni amalda bajaradi: «O‘quv jarayonida raqamli etika (digital ethics) tamoyillarini joriy etish uchun tahliliy platforma ishlab chiqish».", "Dastur raqamli etika modelini amalda bajaradi."),
 ("### Dissertatsiya bilan moslik", "### Model va dastur mosligi"),
 ("| Dissertatsiyada | Dasturda |", "| Modelda | Dasturda |"),
 ("Dissertatsiya va qo‘llanma uchun skrinshotlar", "Qo‘llanma uchun skrinshotlar"),
 # ---------- ru ----------
 ("блок-схему алгоритма расчёта REI из диссертации", "блок-схему алгоритма расчёта REI"),
 ("Форма таблицы 3.12 диссертации", "Таблица экспериментальной и контрольной групп"),
 ("Глава III диссертации, п. 3.2; методика композитных индексов (OECD/JRC)", "Методика композитных индексов (OECD/JRC)"),
 ("по шкале 0–49 / 50–74 / 75–100 из диссертации", "по шкале 0–49 / 50–74 / 75–100"),
 ("Инструмент диссертации (блоки A–F, I1–I5) отправляется одним нажатием; результаты рассчитываются в виде таблиц главы II.",
  "Инструмент цифровой этики (блоки A–F, I1–I5) отправляется одним нажатием; результаты рассчитываются в виде таблиц."),
 ("Цифровая этика – исследование диссертации", "Исследование цифровой этики"),
 ("Исследование диссертации", "Исследование цифровой этики"),
 ("Анализ диссертации (глава II)", "Анализ цифровой этики"),
 ("Опрос диссертации ещё не отправлен", "Опрос по цифровой этике ещё не отправлен"),
 ("Проведите опрос студентов и преподавателей по инструменту диссертации (параграф 2.3).", "Проведите опрос студентов и преподавателей по инструменту цифровой этики."),
 ("в Excel даются готовые таблицы для главы II.", "в Excel даются готовые таблицы."),
 ("Модели диссертации · главы II–III", "Модели цифровой этики"),
 ("Результаты диссертационного исследования", "Результаты исследования цифровой этики"),
 # ---------- en ----------
 ("This page shows the dissertation's REI calculation flowchart", "This page shows the REI calculation flowchart"),
 ("Format of dissertation Table 3.12", "Experimental and control group table"),
 ("Dissertation Chapter III, section 3.2; composite index methodology (OECD/JRC)", "Composite index methodology (OECD/JRC)"),
 ("Results use the dissertation's 0–49 / 50–74 / 75–100 scale.", "Results use the 0–49 / 50–74 / 75–100 scale."),
 ("The dissertation instrument (blocks A–F, I1–I5) is sent in one click; results are computed as Chapter II tables.",
  "The digital ethics instrument (blocks A–F, I1–I5) is sent in one click; results are computed as tables."),
 ("Digital ethics – dissertation research", "Digital ethics research"),
 ("Dissertation research results", "Digital ethics research results"),
 ("Dissertation research", "Digital ethics research"),
 ("Dissertation analysis (Chapter II)", "Digital ethics analysis"),
 ("No dissertation survey sent yet", "No digital ethics survey sent yet"),
 ("Survey students and teachers with the dissertation instrument (section 2.3).", "Survey students and teachers with the digital ethics instrument."),
 ("Excel gives ready tables for Chapter II.", "Excel gives ready tables."),
 ("Dissertation models · chapters II–III", "Digital ethics models"),
]
WORD = re.compile(r"(?i)dissert|диссерт")
EXT = (".py", ".js", ".html", ".css", ".md", ".json", ".txt")

def files(root):
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x not in ("__pycache__", ".git", "node_modules", "python", "wheels")]
        for f in fs:
            if f.endswith(EXT) and ".bak" not in f and "_bak" not in f:
                yield os.path.join(d, f)

def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    root = os.path.expanduser(a[0] if a else "~/raqametika_app")
    dry = "--dry" in sys.argv
    db = None
    if "--db" in sys.argv: db = sys.argv[sys.argv.index("--db") + 1]
    elif os.path.exists(os.path.expanduser("~/raqametika_data/raqametika.db")) and not a:
        db = os.path.expanduser("~/raqametika_data/raqametika.db")
    changed, backups = [], []
    for p in files(root):
        try: s = open(p, encoding="utf-8").read()
        except Exception: continue
        n = s
        for o, w in R: n = n.replace(o, w)
        if n != s:
            changed.append(p)
            if not dry:
                b = p + ".bak_nd_" + "1215"
                if not os.path.exists(b): shutil.copy2(p, b)
                backups.append((p, b))
                open(p, "w", encoding="utf-8").write(n)
    # index.html: o'zgargan static fayllar uchun yangi ?v=
    st = {os.path.basename(p) for p in changed if os.sep + "static" + os.sep in p}
    for idx in [os.path.join(root, "app", "static", "index.html")]:
        if st and os.path.exists(idx) and not dry:
            s = open(idx, encoding="utf-8").read(); n = s
            for f in st:
                n = re.sub(r'(/static/' + re.escape(f) + r')(\?v=[^"\']*)?(["\'])', r'\1?v=' + VER + r'\3', n)
            if n != s:
                b = idx + ".bak_nd_1215"
                if not os.path.exists(b): shutil.copy2(idx, b)
                backups.append((idx, b)); open(idx, "w", encoding="utf-8").write(n); changed.append(idx)
    print("O'zgargan fayllar:", len(changed)); [print("  ", c) for c in changed]
    # import tekshiruvi
    if not dry and any(c.endswith(".py") for c in changed):
        py = os.environ.get("ND_PY") or shutil.which("python3.12") or sys.executable
        r = subprocess.run([py, "-c", "import app.main"], cwd=root, capture_output=True, text=True)
        if r.returncode != 0:
            print("XATO: import o'tmadi, hammasi qaytarilyapti\n", r.stderr[-2000:])
            for p, b in backups: shutil.copy2(b, p)
            sys.exit(1)
        print("Import tekshiruvi: OK")
    # ma'lumotlar bazasi: so'rovnoma nomlari/tavsiflari
    if db and os.path.exists(db):
        con = sqlite3.connect(db)
        cols = {r[1] for r in con.execute("PRAGMA table_info(surveys)")}
        rows = [r for r in con.execute("SELECT id, title, description FROM surveys") if WORD.search((r[1] or "") + (r[2] or ""))] if {"title","description"} <= cols else []
        if rows and not dry:
            shutil.copy2(db, db + ".bak_nd_1215")
            for i, t, d in rows:
                t2, d2 = t or "", d or ""
                for o, w in R: t2, d2 = t2.replace(o, w), d2.replace(o, w)
                con.execute("UPDATE surveys SET title=?, description=? WHERE id=?", (t2, d2, i))
            con.commit()
        print("Bazadagi so'rovnomalar:", [(r[0], r[1]) for r in rows])
    if db and os.path.exists(db):
        con = sqlite3.connect(db); dl = []
        for (tb,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
            for c in [r[1] for r in con.execute(f'PRAGMA table_info("{tb}")') if (r[2] or "").upper() in ("TEXT", "")]:
                try:
                    for r in con.execute(f'SELECT rowid, "{c}" FROM "{tb}" WHERE lower("{c}") LIKE ? OR "{c}" LIKE ?', ("%dissert%", "%диссерт%")):
                        dl.append(f"{tb}.{c} #{r[0]}: {str(r[1])[:120]}")
                except Exception: pass
        print("Bazada qolgan uchrashuvlar (o'zgartirilmadi):", len(dl)); [print("  ", x) for x in dl[:40]]
    # qolganlari
    left = []
    for p in files(root):
        try: s = open(p, encoding="utf-8").read()
        except Exception: continue
        for i, line in enumerate(s.splitlines(), 1):
            if WORD.search(line): left.append(f"{p}:{i}: {line.strip()[:160]}")
    print("Qolgan «dissert» uchrashuvlari:", len(left)); [print("  ", l) for l in left]
    if not dry and changed:
        for w in os.listdir("/var/www") if os.path.isdir("/var/www") else []:
            if w.endswith("_wsgi.py"): os.utime(os.path.join("/var/www", w)); print("Sayt qayta yuklandi:", w)

if __name__ == "__main__":
    main()

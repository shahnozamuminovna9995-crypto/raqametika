"""python3.12 ornat_telegram.py SHA VERSIYA – Telegram bot modulini (@raqametika_navoiy_bot) jonli serverga o'rnatadi.
Zaxira oladi (~/*.bak_tg_<VERSIYA>), import tekshiruvi qiladi, xato bo'lsa hammasini qaytaradi. Qayta ishga tushirish xavfsiz.
Token faylga YOZILMAYDI: uni admin sahifasi «Telegram bot»da kiriting."""
import os, re, sys, shutil, subprocess, urllib.request
SHA, V = sys.argv[1], sys.argv[2]
H = os.path.expanduser("~"); A = f"{H}/raqametika_app/app"; S = f"{A}/static"
RAW = f"https://raw.githubusercontent.com/shahnozamuminovna9995-crypto/raqametika/{SHA}/deploy/"
bak, new = {}, []
def backup(p):
    b = f"{H}/{os.path.basename(p)}.bak_tg_{V}"
    if p in bak or p in new: return
    if os.path.exists(p): shutil.copy2(p, b); bak[p] = b
    else: new.append(p)
for f, d in (("telegram_bot.py", A), ("pages_telegram.js", S)):
    data = urllib.request.urlopen(RAW + f, timeout=60).read()
    backup(f"{d}/{f}"); open(f"{d}/{f}", "wb").write(data); print("yuklandi:", f, len(data))
M = f"{A}/main.py"; m = open(M, encoding="utf-8").read(); m0 = m
if "telegram_bot as _TG" not in m:
    anchor = 'app.mount("/static"'
    assert anchor in m, "app.mount topilmadi"
    m = m.replace(anchor, "from . import telegram_bot as _TG  # noqa: E402  (Telegram bot)\nimport sys as _sys2  # noqa: E402\n_TG.register(app, _sys2.modules[__name__])\n\n" + anchor, 1)
# /api/admin/settings token va sirni ko'rsatmasin
old = "SELECT * FROM settings WHERE key!='pseudo_secret'"
newq = "SELECT * FROM settings WHERE key NOT IN ('pseudo_secret','tg_token','tg_secret')"
if old in m: m = m.replace(old, newq); print("settings: tg_token/tg_secret yashirildi")
elif newq in m: print("settings: allaqachon yashirilgan")
else: print("DIQQAT: settings so'rovi topilmadi – tg_token admin sozlamalarida ko'rinishi mumkin")
if m != m0:
    backup(M); open(M, "w", encoding="utf-8").write(m); print("main.py yamaldi")
I = f"{S}/index.html"; s = open(I, encoding="utf-8").read(); backup(I)
try: os.chmod(I, 0o644)
except OSError: pass
js = "pages_telegram.js"
if js in s:
    s = re.sub(r'(/static/pages_telegram\.js)(\?v=[0-9A-Za-z_.-]+)?', r'\1?v=' + V, s)
else:
    tag = f'<script src="/static/{js}?v={V}" defer></script>'
    mm = re.search(r'<script[^>]*pages_ishstol\.js[^>]*></script>', s)
    s = s[:mm.end()] + "\n" + tag + s[mm.end():] if mm else s.replace("</head>", tag + "\n</head>", 1)
open(I, "w", encoding="utf-8").write(s)
if open(I, encoding="utf-8").read() != s: print("DIQQAT: index.html yozilmadi (faqat o'qish uchunmi?)")
print("index:", [l.strip() for l in s.splitlines() if "telegram" in l])
r = subprocess.run(["python3.12", "-c", "import app.main as m; print('import OK', sum(1 for x in m.app.routes if 'telegram' in getattr(x,'path','')))"],
                   cwd=f"{H}/raqametika_app", capture_output=True, text=True)
print(r.stdout.strip(), r.stderr[-600:])
if "import OK" not in r.stdout:
    for p, b in bak.items(): shutil.copy2(b, p)
    for p in new: os.remove(p)
    print("XATO: fayllar oldingi holatiga qaytarildi"); sys.exit(1)
os.utime("/var/www/raqametikanavoiy_pythonanywhere_com_wsgi.py"); print("wsgi touched")
print("TAYYOR – endi admin → «Telegram bot» sahifasida tokenni saqlang (webhook o'rnatiladi).")

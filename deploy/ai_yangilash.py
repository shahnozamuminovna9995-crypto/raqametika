"""AI’ni serverga o‘tkazish: python3.12 ai_yangilash.py SHA VERSIYA"""
import os, re, sys, shutil, subprocess, urllib.request
SHA, V = sys.argv[1], sys.argv[2]
H = os.path.expanduser("~"); A = f"{H}/raqametika_app/app"; S = f"{A}/static"
RAW = f"https://raw.githubusercontent.com/shahnozamuminovna9995-crypto/raqametika/{SHA}/deploy/"
ms = open(f"{A}/main.py", encoding="utf-8").read()
print("main: session_origin", "SEC.session_origin" in ms, "COOKIE", "COOKIE =" in ms)
ds = open(f"{A}/db.py", encoding="utf-8").read()
print("db: get_setting", "def get_setting" in ds, "set_setting", "def set_setting" in ds)
files = {"taqdimot.py": A, "pages_taqdimot.js": S, "dict_taqdimot.js": S}
bak = {}
for f, d in files.items():
    data = urllib.request.urlopen(RAW + f, timeout=60).read()
    b = f"{H}/{f}.bak_ai_1215"
    if not os.path.exists(b):
        shutil.copy2(f"{d}/{f}", b)
    bak[f] = b
    open(f"{d}/{f}", "wb").write(data); print("yuklandi:", f, len(data))
# admin menyusiga Taqdimot konstruktori (AI sozlamasi uchun)
J = f"{S}/app.js"; js = open(J, encoding="utf-8").read()
if not os.path.exists(f"{H}/app_bak_ai_1215.js"):
    shutil.copy2(J, f"{H}/app_bak_ai_1215.js")
m = re.search(r'\s+admin:\s*\[', js)
if m and '["taqdimot", "🎞", t("Taqdimot konstruktori")]' not in js[m.end():m.end() + 3000]:
    seg = js[m.end():m.end() + 3000]
    k = seg.find('["murojaat", "✉", t("Murojaatlar")]')
    if k >= 0:
        k += len('["murojaat", "✉", t("Murojaatlar")]')
        seg = seg[:k] + ', ["taqdimot", "🎞", t("Taqdimot konstruktori")]' + seg[k:]
        js = js[:m.end()] + seg + js[m.end() + 3000:]
        open(J, "w", encoding="utf-8").write(js); print("admin menyu: qo‘shildi")
    else:
        print("admin menyu: murojaat topilmadi, qo‘shilmadi")
else:
    print("admin menyu: bor yoki admin topilmadi", bool(m))
try:
    r = subprocess.run(["node", "--check", J], capture_output=True, text=True)
    print("app.js node check:", r.returncode, r.stderr[:200])
    if r.returncode != 0:
        shutil.copy2(f"{H}/app_bak_ai_1215.js", J); print("XATO: app.js tiklandi")
except FileNotFoundError:
    print("node yo‘q, tekshiruv o‘tkazib yuborildi")
I = f"{S}/index.html"; s = open(I, encoding="utf-8").read()
for f in ["pages_taqdimot.js", "dict_taqdimot.js", "app.js"]:
    s, n = re.subn(r'(/static/' + re.escape(f) + r')\?v=[0-9A-Za-z_.-]+', r'\1?v=' + V, s); print("versiya", f, n)
open(I, "w", encoding="utf-8").write(s)
r = subprocess.run(["python3.12", "-c", "import app.main as m; print('import OK', len(m.app.routes))"], cwd=f"{H}/raqametika_app", capture_output=True, text=True)
print(r.stdout.strip(), r.stderr[-400:])
if "import OK" not in r.stdout:
    shutil.copy2(bak["taqdimot.py"], f"{A}/taqdimot.py"); print("XATO: taqdimot.py tiklandi")
    sys.exit(1)
os.utime("/var/www/raqametikanavoiy_pythonanywhere_com_wsgi.py"); print("wsgi touched")
try:
    urllib.request.urlopen("https://generativelanguage.googleapis.com/v1beta/models", timeout=20)
except urllib.error.HTTPError as e:
    print("Gemini aloqa: BOR (HTTP", e.code, ")")
except Exception as e:
    print("Gemini aloqa: YO‘Q", e)
print("TAYYOR")

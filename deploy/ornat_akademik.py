"""python3.12 ornat_akademik.py SHA VERSIYA – Registrator ofisi va akademik qarzdorlik modulini jonli serverga o‘rnatadi.
Zaxira nusxa oladi (~/*.bak_ak_<VERSIYA>), import tekshiruvi qiladi, xato bo‘lsa hammasini oldingi holatiga qaytaradi."""
import os, re, sys, shutil, subprocess, urllib.request
SHA, V = sys.argv[1], sys.argv[2]
H = os.path.expanduser("~"); A = f"{H}/raqametika_app/app"; S = f"{A}/static"
RAW = f"https://raw.githubusercontent.com/shahnozamuminovna9995-crypto/raqametika/{SHA}/deploy/"
bak, new = {}, []
def backup(p):
    b = f"{H}/{os.path.basename(p)}.bak_ak_{V}"
    if os.path.exists(p): shutil.copy2(p, b); bak[p] = b
    else: new.append(p)
for f, d in (("akademik.py", A), ("pages_akademik.js", S), ("dict_akademik.js", S)):
    data = urllib.request.urlopen(RAW + f, timeout=60).read()
    backup(f"{d}/{f}"); open(f"{d}/{f}", "wb").write(data); print("yuklandi:", f, len(data))
M = f"{A}/main.py"; m = open(M, encoding="utf-8").read()
if "akademik as _AK" not in m:
    backup(M)
    anchor = 'app.mount("/static"'
    assert anchor in m, "app.mount topilmadi"
    m = m.replace(anchor, "from . import akademik as _AK  # noqa: E402  (registrator ofisi va akademik qarzdorlik)\nimport sys as _sys_ak  # noqa: E402\n_AK.register(app, _sys_ak.modules[__name__])\n\n" + anchor, 1)
    open(M, "w", encoding="utf-8").write(m); print("main.py yamaldi")
I = f"{S}/index.html"; s = open(I, encoding="utf-8").read(); backup(I)
try: os.chmod(I, 0o644)
except OSError: pass
for js in ("dict_akademik.js", "pages_akademik.js"):
    if js in s:
        s = re.sub(r'(/static/' + re.escape(js) + r')(\?v=[0-9A-Za-z_.-]+)?', r'\1?v=' + V, s)
    else:
        s = s.replace("</head>", f'<script src="/static/{js}?v={V}" defer></script>\n</head>', 1)
open(I, "w", encoding="utf-8").write(s)
if open(I, encoding="utf-8").read() != s: print("DIQQAT: index.html yozilmadi (faqat o‘qish uchunmi?)")
print("index:", [l.strip() for l in s.splitlines() if "akademik" in l])
r = subprocess.run(["python3.12", "-c", "import app.main as m; print('import OK', sum(1 for x in m.app.routes if '/api/akademik' in getattr(x,'path','')))"],
                   cwd=f"{H}/raqametika_app", capture_output=True, text=True)
print(r.stdout.strip(), r.stderr[-600:])
if "import OK" not in r.stdout:
    for p, b in bak.items(): shutil.copy2(b, p)
    for p in new: os.remove(p)
    print("XATO: fayllar oldingi holatiga qaytarildi"); sys.exit(1)
os.utime("/var/www/raqametikanavoiy_pythonanywhere_com_wsgi.py"); print("wsgi touched")
print("TAYYOR – 30-60 soniyadan keyin saytni yangilang (Ctrl+F5)")

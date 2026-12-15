"""python3.12 app_yangilash.py SHA VERSIYA fayl... (.py -> app/, .js -> app/static/)"""
import os, re, sys, shutil, subprocess, urllib.request
SHA, V, files = sys.argv[1], sys.argv[2], sys.argv[3:]
H = os.path.expanduser("~"); A = f"{H}/raqametika_app/app"; S = f"{A}/static"
RAW = f"https://raw.githubusercontent.com/shahnozamuminovna9995-crypto/raqametika/{SHA}/deploy/"
bak = {}
for f in files:
    d = A if f.endswith(".py") else S
    data = urllib.request.urlopen(RAW + f, timeout=60).read()
    b = f"{H}/{f}.bak_{V}"; shutil.copy2(f"{d}/{f}", b); bak[f] = (b, f"{d}/{f}")
    open(f"{d}/{f}", "wb").write(data); print("yuklandi:", f, len(data))
I = f"{S}/index.html"; s = open(I, encoding="utf-8").read()
for f in files:
    if f.endswith(".js"):
        s, n = re.subn(r'(/static/' + re.escape(f) + r')\?v=[0-9A-Za-z_.-]+', r'\1?v=' + V, s); print("versiya", f, n)
open(I, "w", encoding="utf-8").write(s)
if any(f.endswith(".py") for f in files):
    r = subprocess.run(["python3.12", "-c", "import app.main as m; print('import OK', len(m.app.routes))"], cwd=f"{H}/raqametika_app", capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr[-400:])
    if "import OK" not in r.stdout:
        for f, (b, dst) in bak.items():
            if f.endswith(".py"): shutil.copy2(b, dst)
        print("XATO: .py fayllar tiklandi"); sys.exit(1)
    os.utime("/var/www/raqametikanavoiy_pythonanywhere_com_wsgi.py"); print("wsgi touched")
print("TAYYOR")

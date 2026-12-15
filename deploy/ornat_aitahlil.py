"""python3.12 ornat_aitahlil.py SHA VERSIYA  – AI tahlil markazini jonli serverga o'rnatadi (zaxira + import tekshiruvi)."""
import os, re, sys, shutil, subprocess, urllib.request
SHA, V = sys.argv[1], sys.argv[2]
H = os.path.expanduser("~"); A = f"{H}/raqametika_app/app"; S = f"{A}/static"
RAW = f"https://raw.githubusercontent.com/shahnozamuminovna9995-crypto/raqametika/{SHA}/deploy/"
bak = {}
def backup(p):
    b = f"{H}/{os.path.basename(p)}.bak_ai_{V}"
    if os.path.exists(p): shutil.copy2(p, b); bak[p] = b
for f, d in (("ai_tahlil.py", A), ("pages_aitahlil.js", S)):
    data = urllib.request.urlopen(RAW + f, timeout=60).read()
    backup(f"{d}/{f}"); open(f"{d}/{f}", "wb").write(data); print("yuklandi:", f, len(data))
M = f"{A}/main.py"; m = open(M, encoding="utf-8").read()
if "ai_tahlil" not in m:
    backup(M)
    anchor = 'app.mount("/static"'
    assert anchor in m, "app.mount topilmadi"
    m = m.replace(anchor, "from . import ai_tahlil as _AIT  # noqa: E402  (AI tahlil markazi)\n_AIT.register(app, role, get_con)\n\n" + anchor, 1)
    open(M, "w", encoding="utf-8").write(m); print("main.py yamaldi")
I = f"{S}/index.html"; s = open(I, encoding="utf-8").read(); backup(I)
if "pages_aitahlil.js" in s:
    s = re.sub(r'(/static/pages_aitahlil\.js)\?v=[0-9A-Za-z_.-]+', r'\1?v=' + V, s)
else:
    tag = f'<script src="/static/pages_aitahlil.js?v={V}" defer></script>\n'
    s = s.replace("</head>", tag + "</head>", 1)
open(I, "w", encoding="utf-8").write(s)
print("index:", [l.strip() for l in s.splitlines() if "aitahlil" in l or "ishstol" in l])
r = subprocess.run(["python3.12", "-c", "import app.main as m; print('import OK', len(m.app.routes))"], cwd=f"{H}/raqametika_app", capture_output=True, text=True)
print(r.stdout.strip(), r.stderr[-600:])
if "import OK" not in r.stdout:
    for p, b in bak.items():
        if p.endswith(("main.py", "index.html")): shutil.copy2(b, p)
    if not bak.get(f"{A}/ai_tahlil.py"): os.remove(f"{A}/ai_tahlil.py")
    print("XATO: .py fayllar tiklandi"); sys.exit(1)
os.utime("/var/www/raqametikanavoiy_pythonanywhere_com_wsgi.py"); print("wsgi touched")
print("TAYYOR")

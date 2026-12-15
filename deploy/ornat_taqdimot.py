"""Taqdimot konstruktori + Jonli dars: jonli PythonAnywhere ilovasiga o‘rnatish (zaxira bilan, qayta ishga tushirsa ham xavfsiz)."""
import os, shutil, sys, py_compile, subprocess, urllib.request
SHA = sys.argv[1]
RAW = f"https://raw.githubusercontent.com/shahnozamuminovna9995-crypto/raqametika/{SHA}/deploy/"
H = os.path.expanduser("~")
A = f"{H}/raqametika_app/app"
WSGI = "/var/www/raqametikanavoiy_pythonanywhere_com_wsgi.py"
BK = {f"{A}/main.py": f"{H}/main_bak_taqdimot_1215.py", f"{A}/static/app.js": f"{H}/app_bak_taqdimot_1215.js",
      f"{A}/static/index.html": f"{H}/index_bak_taqdimot_1215.html"}
for s, d in BK.items():
    if not os.path.exists(d):
        shutil.copy2(s, d)
    print("zaxira:", d)
for f, sub in [("taqdimot.py", ""), ("taqdimot_katalog.py", ""), ("taqdimot_player.js", "/static"), ("pages_taqdimot.js", "/static"), ("dict_taqdimot.js", "/static")]:
    data = urllib.request.urlopen(RAW + f, timeout=60).read()
    open(f"{A}{sub}/{f}", "wb").write(data)
    print("yuklandi:", f, len(data))


def patch(path, pairs):
    s = open(path, encoding="utf-8").read()
    for old, new, done in pairs:
        if done in s:
            print("  allaqachon:", done[:50]); continue
        if s.count(old) != 1:
            print("  !!! TOPILMADI:", old[:60]); continue
        s = s.replace(old, new); print("  qo‘shildi:", done[:50])
    open(path, "w", encoding="utf-8").write(s)


M = f"{A}/main.py"
ms = open(M, encoding="utf-8").read()
assert "def role(" in ms and "def get_con(" in ms
print("main.py")
patch(M, [
    ('app.mount("/static", StaticFiles(directory=STATIC), name="static")',
     'from . import taqdimot as _TQD  # noqa: E402  (taqdimot konstruktori + jonli dars)\n_TQD.register(app, role, get_con)\n\napp.mount("/static", StaticFiles(directory=STATIC), name="static")', "_TQD.register(app"),
    ("img-src 'self' data:;", "img-src 'self' data: blob:;", "img-src 'self' data: blob:;"),
    ("\"media-src 'self' https://shahnozamuminovna9995-crypto.github.io; \"", "\"media-src 'self' blob: data: https://shahnozamuminovna9995-crypto.github.io; \"", "media-src 'self' blob: data:"),
    ("\"frame-ancestors 'none'\")", "\"connect-src 'self' https://generativelanguage.googleapis.com; \"\n            \"frame-ancestors 'none'\")", "generativelanguage.googleapis.com"),
])
print("app.js")
patch(f"{A}/static/app.js", [
    ('[["guruhlar", "▦", t("Guruhlarim")], ', '[["guruhlar", "▦", t("Guruhlarim")], ["taqdimot", "🎞", t("Taqdimot konstruktori")], ', '["taqdimot", "🎞"'),
    ('[t("O‘quv jarayoni"), [["testizoh", "✎", t("Test izohlarim")]', '[t("O‘quv jarayoni"), [["jonli", "📡", t("Jonli dars")], ["testizoh", "✎", t("Test izohlarim")]', '["jonli", "📡"'),
])
print("index.html")
I = f"{A}/static/index.html"
s = open(I, encoding="utf-8").read()
if "pages_taqdimot.js" not in s:
    anchor = '<script src="/static/pages_ishstol.js'
    if anchor not in s:
        anchor = "</head>"
    tags = '<script src="/static/dict_taqdimot.js?v=1215ds" defer></script>\n<script src="/static/taqdimot_player.js?v=1215ds" defer></script>\n<script src="/static/pages_taqdimot.js?v=1215ds" defer></script>\n'
    s = s.replace(anchor, tags + anchor, 1)
import re
s = re.sub(r"\?v=[0-9a-z]+", "?v=1215tq", s)
os.chmod(I, 0o644)
open(I, "w", encoding="utf-8").write(s)
print("  ?v=1215tq")
# tekshiruv: sintaksis va import
py_compile.compile(M, doraise=True)
r = subprocess.run(["python3.12", "-c", "import app.main as m; print('import OK', len(m.app.routes))"], cwd=f"{H}/raqametika_app", capture_output=True, text=True)
print(r.stdout, r.stderr[-1500:])
if r.returncode != 0:
    for s_, d in BK.items():
        shutil.copy2(d, s_)
    print("!!! XATO – zaxiradan tiklandi"); sys.exit(1)
os.utime(WSGI)
print("TAYYOR: web ilova qayta yuklandi")

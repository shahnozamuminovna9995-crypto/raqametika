"""Taqdimot JS fayllarini yangilash: python3.12 yangilash.py SHA VERSIYA fayl1 fayl2 ..."""
import os, re, sys, urllib.request
SHA, V, files = sys.argv[1], sys.argv[2], sys.argv[3:]
S = os.path.expanduser("~/raqametika_app/app/static")
for f in files:
    data = urllib.request.urlopen(f"https://raw.githubusercontent.com/shahnozamuminovna9995-crypto/raqametika/{SHA}/deploy/{f}", timeout=60).read()
    open(f"{S}/{f}", "wb").write(data); print("yuklandi:", f, len(data))
I = f"{S}/index.html"; s = open(I, encoding="utf-8").read()
for f in files:
    s, n = re.subn(r'(/static/' + re.escape(f) + r')\?v=[0-9a-z]+', r'\1?v=' + V, s); print("versiya", f, n)
open(I, "w", encoding="utf-8").write(s); print("TAYYOR")

"""AI tezligini sinash (kalit ko‘rsatilmaydi): python3.12 ai_sinov.py"""
import os, sys, time, sqlite3
sys.path.insert(0, os.path.expanduser("~/raqametika_app"))
from app import taqdimot as T
c = sqlite3.connect(os.path.expanduser("~/raqametika_data/raqametika.db"))
g = lambda k: (c.execute("select value from settings where key=?", (k,)).fetchone() or [""])[0]
key, model, mode = g("gemini_key"), g("gemini_model"), g("gemini_auth") or "h"
print("model:", model, "auth:", mode, "key len:", len(key))
ms = T.pick_models(key, mode); print("modellar:", ms[:8])
for m in [model] + [x for x in ms if "flash" in x][:3]:
    t0 = time.time()
    try:
        r = T.gem_generate(key, m, "Bitta gapda: raqamli etika nima?", False, mode)
        print(m, "OK", round(time.time() - t0, 1), "s", r[:60].replace("\n", " "))
    except Exception as e:
        print(m, "XATO", round(time.time() - t0, 1), "s", str(e)[:120])

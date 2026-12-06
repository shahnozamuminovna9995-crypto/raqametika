"""PythonAnywhere uchun WSGI kirish nuqtasi (FastAPI -> WSGI, a2wsgi orqali).
/var/www/<login>_pythonanywhere_com_wsgi.py fayli shu faylni chaqiradi."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REAL = Path.home() / "raqametika_data"
if (REAL / "DEMO_REJIM").exists():
    # demo rejim: haqiqiy baza tegilmaydi, alohida demo baza (sintetik ma'lumot, demo hisoblar) ishlatiladi
    os.environ["RAQAMETIKA_DATA"] = str(Path.home() / "raqametika_demo")
    os.environ["RAQAMETIKA_AUTO_DEMO"] = "1"
    Path(os.environ["RAQAMETIKA_DATA"]).mkdir(exist_ok=True)
else:
    os.environ.setdefault("RAQAMETIKA_DATA", str(REAL))
    os.environ.setdefault("RAQAMETIKA_AUTO_DEMO", "0")   # haqiqiy versiya: demo ma'lumot yo'q

from app.main import app, _startup  # noqa: E402
from a2wsgi import ASGIMiddleware   # noqa: E402

_startup()  # WSGI rejimida lifespan ishlamaydi, shuning uchun bazani shu yerda tayyorlaymiz
application = ASGIMiddleware(app)

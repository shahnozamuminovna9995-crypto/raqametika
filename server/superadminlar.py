"""Ikki super administrator hisobini yaratadi: rektor va rektor yordamchisi (agar hali yo‘q bo‘lsa).
Parollar tasodifiy yaratiladi va ~/raqametika_data/admin_parol.txt fayliga yoziladi."""
import os
import secrets
import string
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app import db, security as SEC  # noqa: E402

ACCOUNTS = [("rektor", "Rektor"), ("rektor_yordamchisi", "Rektor yordamchisi")]
con = db.connect()
db.init(con)
out = []
for login, name in ACCOUNTS:
    if con.execute("SELECT 1 FROM users WHERE login=?", (login,)).fetchone():
        continue
    pw = "Re" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(10)) + "7"
    con.execute("INSERT INTO users(login,password_hash,role,full_name,created_at) VALUES(?,?,?,?,?)",
                (login, SEC.hash_password(pw), "admin", name, db.now()))
    out.append(f"login: {login}   parol: {pw}   ({name}, super administrator)")
con.commit()
if out:
    f = Path(os.environ["RAQAMETIKA_DATA"]) / "admin_parol.txt"
    with open(f, "a", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    os.chmod(f, 0o600)
    print("Super administratorlar yaratildi:", ", ".join(a for a, _ in ACCOUNTS))

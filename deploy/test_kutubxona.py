import io
from datetime import date, timedelta

from conftest import login

JPG = b"\xff\xd8\xff\xe0" + b"0" * 2000
PDF = b"%PDF-1.4\n" + b"x" * 500 + b"\n%%EOF"


def _setup(client):
    from app import db
    con = db.connect()
    sid = con.execute("SELECT student_id FROM users WHERE login='talaba'").fetchone()["student_id"]
    tid = con.execute("SELECT id FROM users WHERE login='oqituvchi'").fetchone()["id"]
    con.close()
    return sid, tid


def test_full_loan_flow(client):
    sid, tid = _setup(client)
    # talaba va o‘qituvchi kutubxonachi emas
    login(client, "talaba", "Talaba2026")
    assert client.get("/api/kutubxona/men").json()["kutubxonachi"] is False
    assert client.post("/api/kutubxona/kitob", data={"nomi": "X"}).status_code == 403
    login(client, "oqituvchi", "Oqituvchi2026")
    assert client.post("/api/kutubxona/kitob", data={"nomi": "X"}).status_code == 403
    # admin o‘qituvchiga kutubxonachi rolini beradi (sa_rol)
    login(client, "admin", "Admin2026")
    assert client.post("/api/kutubxona/kutubxonachi", json={"user_id": tid}).status_code == 200
    r = client.post("/api/kutubxona/kutubxonachi", json={"yangi_login": "kutubxona1", "yangi_parol": "Kutub2026!x", "yangi_fio": "Kutubxonachi Bir"})
    assert r.status_code == 200, r.text
    s = client.get("/api/kutubxona/sozlamalar").json()
    assert {x["login"] for x in s["kutubxonachilar"]} >= {"oqituvchi", "kutubxona1"}
    login(client, "kutubxona1", "Kutub2026!x")
    me = client.get("/api/kutubxona/men").json()
    assert me["kutubxonachi"] and me["faqat"]
    # kitob + 2 nusxa + elektron fayl
    r = client.post("/api/kutubxona/kitob", data={"nomi": "Raqamli etika", "muallif": "A. Muallif", "yil": "2024", "inv": "INV-1; INV-2", "joy": "A-1"},
                    files={"fayl": ("kitob.pdf", PDF, "application/pdf"), "muqova": ("m.jpg", JPG, "image/jpeg")})
    assert r.status_code == 200, r.text
    kid = r.json()["id"]
    assert r.json()["nusxa"] == 2
    assert client.post("/api/kutubxona/kitob", data={"nomi": "Takror", "inv": "INV-1"}).status_code == 400
    b = client.get(f"/api/kutubxona/kitob/{kid}").json()
    assert b["jami"] == 2 and b["bosh"] == 2 and b["elektron"]
    n1 = b["nusxalar"][0]["id"]
    # talaba qidiradi, elektron o‘qiydi, band qiladi
    login(client, "talaba", "Talaba2026")
    L = client.get("/api/kutubxona/kitoblar?q=etika").json()["kitoblar"]
    assert L[0]["id"] == kid and "nusxalar" not in client.get(f"/api/kutubxona/kitob/{kid}").json()
    f = client.get(f"/api/kutubxona/kitob/{kid}/fayl")
    assert f.status_code == 200 and f.content.startswith(b"%PDF")
    rq = client.post("/api/kutubxona/sorov", json={"kitob_id": kid, "izoh": "kerak"})
    assert rq.status_code == 200
    assert client.post("/api/kutubxona/sorov", json={"kitob_id": kid}).status_code == 400
    # kutubxonachi talabani topadi va shartnoma tuzadi
    login(client, "kutubxona1", "Kutub2026!x")
    assert client.get("/api/kutubxona/sorovlar").json()["sorovlar"][0]["kitob_id"] == kid
    st = client.get("/api/kutubxona/talabalar?q=talaba").json()["talabalar"]
    t0 = date.today()
    bad = client.post("/api/kutubxona/ijara", json={"student_id": sid, "nusxa_id": n1, "berish": t0.isoformat(), "qaytarish": t0.isoformat()})
    assert bad.status_code == 400
    r = client.post("/api/kutubxona/ijara", json={"student_id": sid, "nusxa_id": n1, "kitob_holat": "yaxshi", "sorov_id": rq.json()["id"]})
    assert r.status_code == 200, r.text
    iid = r.json()["id"]
    assert r.json()["raqam"].startswith("KB-")
    # nusxa band – ikkinchi marta berilmaydi
    assert client.post("/api/kutubxona/ijara", json={"student_id": sid, "nusxa_id": n1}).status_code == 400
    d = client.get(f"/api/kutubxona/ijara/{iid}").json()
    assert d["holat"] == "imzolash" and "INV-1" in d["matn"] and "Raqamli etika" in d["matn"]
    # rasmsiz imzo yuklab bo‘lmaydi
    assert client.post(f"/api/kutubxona/ijara/{iid}/imzo", files={"file": ("s.pdf", PDF, "application/pdf")}).status_code == 400
    assert client.post(f"/api/kutubxona/ijara/{iid}/rasm", files={"file": ("a.jpg", b"notjpg", "image/jpeg")}).status_code == 400
    ph = client.post(f"/api/kutubxona/ijara/{iid}/rasm", files={"file": ("a.jpg", JPG, "image/jpeg")}, data={"bosqich": "berish"})
    assert ph.status_code == 200, ph.text
    # talaba hali qabul qila olmaydi
    login(client, "talaba", "Talaba2026")
    assert client.post(f"/api/kutubxona/ijara/{iid}/qabul").status_code == 400
    login(client, "kutubxona1", "Kutub2026!x")
    assert client.post(f"/api/kutubxona/ijara/{iid}/imzo", files={"file": ("s.pdf", b"notpdf", "application/pdf")}).status_code == 400
    assert client.post(f"/api/kutubxona/ijara/{iid}/imzo", files={"file": ("s.pdf", PDF, "application/pdf")}).status_code == 200
    # berish rasmi endi o‘chirilmaydi
    assert client.delete(f"/api/kutubxona/rasm/{ph.json()['id']}").status_code == 400
    q = client.post(f"/api/kutubxona/ijara/{iid}/qr", params={"base": "https://x.uz/"})
    assert q.status_code == 200 and q.json()["code"]
    # talaba e’tiroz bildiradi → qayta imzolash → qabul qiladi
    login(client, "talaba", "Talaba2026")
    m = client.get("/api/kutubxona/mening").json()
    assert m["ijaralar"][0]["holat"] == "tasdiqlash" and m["ijaralar"][0]["rasm_soni"] == 1
    assert client.get(f"/api/kutubxona/ijara/{iid}/imzo").content.startswith(b"%PDF")
    assert client.get(f"/api/kutubxona/rasm/{ph.json()['id']}").status_code == 200
    assert client.post(f"/api/kutubxona/ijara/{iid}/etiroz", json={"matn": "Inventar raqami xato yozilgan"}).status_code == 200
    login(client, "kutubxona1", "Kutub2026!x")
    assert client.get(f"/api/kutubxona/ijara/{iid}").json()["etiroz"]
    assert client.post(f"/api/kutubxona/ijara/{iid}/imzo", files={"file": ("s2.pdf", PDF, "application/pdf")}).status_code == 200
    login(client, "talaba", "Talaba2026")
    assert client.post(f"/api/kutubxona/ijara/{iid}/qabul").status_code == 200
    assert client.post(f"/api/kutubxona/ijara/{iid}/qabul").status_code == 400
    # uzaytirish so‘rovi
    assert client.post(f"/api/kutubxona/ijara/{iid}/uzaytir-sorov", json={"kun": 30, "sabab": "imtihon"}).json()["kun"] == 7
    login(client, "kutubxona1", "Kutub2026!x")
    old = client.get(f"/api/kutubxona/ijara/{iid}").json()["qaytarish"]
    r = client.post(f"/api/kutubxona/ijara/{iid}/uzaytir", json={"qabul": True})
    assert r.status_code == 200 and r.json()["qaytarish"] > old
    # boshqa talaba shartnomani ko‘ra olmaydi; bekor qilib bo‘lmaydi
    assert client.post(f"/api/kutubxona/ijara/{iid}/bekor", json={"matn": "xato"}).status_code == 400
    # qaytarish: tasdiqsiz bo‘lmaydi, shikastda izoh shart
    assert client.post(f"/api/kutubxona/ijara/{iid}/qaytar", json={"holat": "yaxshi"}).status_code == 400
    assert client.post(f"/api/kutubxona/ijara/{iid}/qaytar", json={"holat": "shikastlangan", "tasdiq": True}).status_code == 400
    assert client.post(f"/api/kutubxona/ijara/{iid}/rasm", files={"file": ("b.jpg", JPG, "image/jpeg")}, data={"bosqich": "qaytarish"}).status_code == 200
    r = client.post(f"/api/kutubxona/ijara/{iid}/qaytar", json={"holat": "yaxshi", "tasdiq": True})
    assert r.status_code == 200 and r.json()["kechikish"] == 0
    login(client, "talaba", "Talaba2026")
    x = client.get("/api/kutubxona/mening").json()["ijaralar"][0]
    assert x["holat"] == "qaytarildi" and x["holat_nomi"] == "Kitob topshirildi"
    # statistika, eksport, jurnal
    login(client, "kutubxona1", "Kutub2026!x")
    s = client.get("/api/kutubxona/statistika").json()
    assert s["qaytarildi"] == 1 and s["faol"] == 0 and s["kitob"] == 1
    assert client.get("/api/kutubxona/ijaralar.xlsx").status_code == 200
    assert len(client.get("/api/kutubxona/jurnal").json()["jurnal"]) > 5
    # nusxa yana bo‘sh
    assert client.get(f"/api/kutubxona/kitob/{kid}").json()["bosh"] == 2


def test_cancel_limit_template_import(client):
    sid, tid = _setup(client)
    login(client, "admin", "Admin2026")  # admin – to‘liq huquqli kutubxonachi
    kid = client.post("/api/kutubxona/kitob", data={"nomi": "K", "inv": "A1,A2,A3,A4"}).json()["id"]
    ns = [n["id"] for n in client.get(f"/api/kutubxona/kitob/{kid}").json()["nusxalar"]]
    r = client.put("/api/kutubxona/qoidalar", json={"max_kitob": 1, "min_rasm": 0})
    assert r.status_code == 200
    i1 = client.post("/api/kutubxona/ijara", json={"student_id": sid, "nusxa_id": ns[0]}).json()["id"]
    assert client.post("/api/kutubxona/ijara", json={"student_id": sid, "nusxa_id": ns[1]}).status_code == 400  # limit / bir xil kitob
    assert client.post(f"/api/kutubxona/ijara/{i1}/bekor", json={"matn": "noto‘g‘ri nusxa"}).status_code == 200
    assert client.post("/api/kutubxona/ijara", json={"student_id": sid, "nusxa_id": ns[1]}).status_code == 200
    # shablon: noma’lum maydon rad etiladi
    assert client.put("/api/kutubxona/shablon", json={"matn": "Salom {nimadir}"}).status_code == 400
    r = client.put("/api/kutubxona/shablon", json={"matn": "Shartnoma {raqam}: {talaba} – {kitob}", "namuna_tasdiq": True})
    assert r.status_code == 200 and r.json()["namuna_tasdiq"]
    i2 = client.get("/api/kutubxona/ijaralar?holat=ochiq").json()["ijaralar"][0]["id"]
    assert client.get(f"/api/kutubxona/ijara/{i2}").json()["matn"].startswith("Shartnoma KB-")
    assert client.put("/api/kutubxona/shablon", json={"standart": True}).json()["standart"]
    # Excel/CSV import
    csv = "Nomi;Muallif;Yil;Nusxa soni;Havola\nFizika;B. Olim;2020;3;\nTarix;C;2019;0;https://lib.uz/t\n".encode()
    r = client.post("/api/kutubxona/import", files={"file": ("k.csv", csv, "text/csv")})
    assert r.status_code == 200 and r.json()["qoshildi"] == 2 and r.json()["nusxa"] == 3
    assert client.get("/api/kutubxona/kitoblar?tur=havola").json()["kitoblar"][0]["nomi"] == "Tarix"
    assert client.get("/api/kutubxona/import/shablon").status_code == 200
    # ijaradagi kitob o‘chirilmaydi
    assert client.delete(f"/api/kutubxona/kitob/{kid}").status_code == 400
    # rahbariyat statistikani ko‘radi, lekin kitob qo‘sha olmaydi
    login(client, "rahbar", "Rahbar2026")
    assert client.get("/api/kutubxona/statistika").status_code == 200
    assert client.post("/api/kutubxona/kitob", data={"nomi": "Y"}).status_code == 403


def test_teacher_resources(client):
    from app import db
    con = db.connect()
    con.execute("UPDATE users SET kafedra='Informatika' WHERE login IN ('oqituvchi')")
    con.commit(); con.close()
    login(client, "oqituvchi", "Oqituvchi2026")
    assert client.post("/api/kutubxona/resurs", data={"nomi": "Bo‘sh"}).status_code == 400
    assert client.post("/api/kutubxona/resurs", data={"nomi": "Virus", "tur": "boshqa"}, files={"fayl": ("x.exe", b"MZ", "application/x-msdownload")}).status_code == 400
    r = client.post("/api/kutubxona/resurs", data={"nomi": "1-mavzu ishlanmasi", "tur": "dars_ishlanma", "fan": "Informatika"},
                    files={"fayl": ("ish.pdf", PDF, "application/pdf")})
    assert r.status_code == 200, r.text
    rid = r.json()["id"]
    L = client.get("/api/kutubxona/resurslar").json()
    assert L["resurslar"][0]["kafedra"] == "Informatika" and L["resurslar"][0]["meniki"]
    assert client.get(f"/api/kutubxona/resurs/{rid}/fayl").status_code == 200
    login(client, "talaba", "Talaba2026")
    assert client.get("/api/kutubxona/resurslar").status_code == 403
    login(client, "rahbar", "Rahbar2026")
    assert len(client.get("/api/kutubxona/resurslar").json()["resurslar"]) == 1
    assert client.delete(f"/api/kutubxona/resurs/{rid}").status_code == 403
    login(client, "oqituvchi", "Oqituvchi2026")
    assert client.delete(f"/api/kutubxona/resurs/{rid}").status_code == 200

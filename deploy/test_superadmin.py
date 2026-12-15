"""Super admin markazi: rollar, tizim holati, statistika."""
from conftest import login


def _uid(c, login_):
    return next(u["id"] for u in c.get("/api/sa/rollar").json()["users"] if u["login"] == login_)


def test_only_admin(client):
    login(client, "rahbar", "Rahbar2026")
    assert client.get("/api/sa/holat").status_code == 403
    assert client.get("/api/sa/rollar").status_code == 403
    assert client.get("/api/sa/statistika").status_code == 403


def test_health_checks(client):
    login(client, "admin", "Admin2026")
    d = client.get("/api/sa/holat?yangila=1").json()
    keys = {i["kalit"]: i for i in d["items"]}
    assert set(keys) >= {"server.baza", "server.joy", "server.xatolar", "bot.telegram", "ai.kalit", "yuklash.papka", "yuklash.oquvchi"}
    assert keys["server.baza"]["holat"] == "ok"
    assert keys["yuklash.papka"]["holat"] == "ok", keys["yuklash.papka"]
    assert keys["yuklash.oquvchi"]["holat"] == "ok", keys["yuklash.oquvchi"]
    assert keys["bot.telegram"]["holat"] == "ogoh"  # token yo‘q
    assert set(d["summary"]["guruhlar"]) == {"server", "bot", "ai", "yuklash"}
    assert client.get("/api/sa/holat/qisqa").json()["holat"] in ("ok", "ogoh")


def test_error_logged_and_red(client, monkeypatch):
    from app import superadmin as SA
    sent = []
    monkeypatch.setattr(SA, "_notify_admins", lambda con, txt: sent.append(txt) or 1)
    from app.main import app

    @app.get("/api/zz_sinov_xato")
    def boom():
        raise RuntimeError("sinov xatosi")
    login(client, "admin", "Admin2026")
    r = client.get("/api/zz_sinov_xato")
    assert r.status_code == 500
    d = client.get("/api/sa/holat?yangila=1").json()
    it = next(i for i in d["items"] if i["kalit"] == "server.xatolar")
    assert it["holat"] == "xato" and d["summary"]["holat"] == "xato"
    assert d["xatolar"][0]["yol"] == "/api/zz_sinov_xato" and "sinov xatosi" in d["xatolar"][0]["xato"]
    assert any("funksiyada xato" in s for s in sent) and any("Server xatolari" in s for s in sent)
    # tarixga yozildi va qayta tekshirishda yana yuborilmaydi
    n = len(sent)
    client.get("/api/sa/holat?yangila=1")
    assert len(sent) == n


def test_roles_assign(client):
    login(client, "admin", "Admin2026")
    uid = _uid(client, "rahbar")
    assert client.post(f"/api/sa/rollar/{uid}/qoshimcha", json={"rol": "dekan"}).status_code == 400  # fakultet kerak
    fid = client.get("/api/sa/rollar").json()["fakultetlar"][0]["id"]
    assert client.post(f"/api/sa/rollar/{uid}/qoshimcha", json={"rol": "dekan", "faculty_id": fid}).status_code == 200
    assert client.post(f"/api/sa/rollar/{uid}/qoshimcha", json={"rol": "buxgalter"}).status_code == 200
    u = next(x for x in client.get("/api/sa/rollar").json()["users"] if x["id"] == uid)
    assert {q["rol"] for q in u["qoshimcha"]} == {"dekan", "buxgalter"}
    tid = _uid(client, "oqituvchi")
    assert client.post(f"/api/sa/rollar/{tid}/qoshimcha", json={"rol": "buxgalter"}).status_code == 400  # faqat rahbariyat
    assert client.post(f"/api/sa/rollar/{tid}/qoshimcha", json={"rol": "kutubxonachi"}).status_code == 200
    # asosiy rolni o‘zgartirish: rahbariyat → o‘qituvchi, mos kelmaydigan qo‘shimcha rollar olinadi
    assert client.put(f"/api/sa/rollar/{uid}/asosiy", json={"role": "oqituvchi"}).status_code == 200
    u = next(x for x in client.get("/api/sa/rollar").json()["users"] if x["id"] == uid)
    assert u["role"] == "oqituvchi" and u["qoshimcha"] == []
    me = _uid(client, "admin")
    assert client.put(f"/api/sa/rollar/{me}/asosiy", json={"role": "oqituvchi"}).status_code == 400
    assert client.put(f"/api/sa/rollar/{me}/faol", json={"active": False}).status_code == 400
    det = client.get(f"/api/sa/rollar/{tid}").json()
    assert "kutubxonachi" in det["qoshimcha"]
    from app import superadmin as SA, db
    con = db.connect()
    assert SA.has_subrole(con, tid, "kutubxonachi")
    con.close()


def test_usage_stats(client):
    login(client, "oqituvchi", "Oqituvchi2026")
    client.get("/api/me")
    client.get("/api/me")
    login(client, "talaba", "Talaba2026")
    client.get("/api/me")
    login(client, "admin", "Admin2026")
    d = client.get("/api/sa/statistika?kun=7").json()
    R = {r["rol"]: r for r in d["rollar"]}
    assert R["oqituvchi"]["oy"] == 1 and R["oqituvchi"]["sorovlar"] >= 2
    assert R["talaba"]["oy"] == 1 and R["talaba"]["daraja"] is not None
    assert len(d["kunlar"]) == 7 and sum(d["faol"]["oqituvchi"]) == 1
    assert any(b["bolim"] == "Kirish" for b in d["bolimlar"])


def test_cron(client):
    login(client, "admin", "Admin2026")
    url = client.get("/api/sa/cron-url").json()["url"]
    k = url.split("k=")[1]
    client.cookies.clear()
    assert client.get("/api/v1/sa/cron?k=bad").status_code == 403
    assert client.get("/api/v1/sa/cron?k=" + k).json()["ok"]

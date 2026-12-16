from conftest import login
from app import telegram_bot as TG

SENT = []

def fake_call(token, method, payload=None, timeout=15):
    if method == "getMe":
        return {"ok": True, "result": {"id": 42, "username": "raqametika_test_bot", "first_name": "RaqamEtika"}}
    if method == "getWebhookInfo":
        return {"ok": True, "result": {"url": "https://x/api/v1/telegram/webhook", "pending_update_count": 0}}
    if method in ("sendMessage", "editMessageText"):
        SENT.append(payload)
        return {"ok": True, "result": {"message_id": 1}}
    return {"ok": True, "result": True}

TOK = "1234567890:" + "A" * 35

def test_flow(client, monkeypatch):
    monkeypatch.setattr(TG, "call", fake_call)
    login(client, "talaba", "Talaba2026")
    assert client.get("/api/telegram/me").json()["configured"] is False
    assert client.post("/api/telegram/link").status_code == 400
    assert client.put("/api/telegram/settings", json={"token": TOK}).status_code == 403
    login(client, "admin", "Admin2026")
    assert client.put("/api/telegram/settings", json={"token": "bad"}).status_code == 400
    r = client.put("/api/telegram/settings", json={"token": TOK})
    assert r.status_code == 200, r.text
    d = r.json(); assert d["bot"] == "raqametika_test_bot" and TOK not in r.text
    # survey
    login(client, "rahbar", "Rahbar2026")
    sid = client.post("/api/surveys", json={"title": "SWOT", "template": "swot_talim"}).json()["id"]
    client.patch(f"/api/surveys/{sid}", json={"targets": {"roles": ["talaba"]}, "status": "open"})
    # student links
    login(client, "talaba", "Talaba2026")
    lk = client.post("/api/telegram/link").json()
    assert lk["url"].startswith("https://t.me/raqametika_test_bot?start=")
    from app import db
    con = db.connect(); secret = db.get_setting(con, "tg_secret"); con.close()
    upd = {"message": {"chat": {"id": 777, "type": "private"}, "from": {"username": "tal"}, "text": "/start " + lk["code"]}}
    c2 = client
    assert c2.post("/api/v1/telegram/webhook", json=upd, headers={"X-RE": "", "X-Telegram-Bot-Api-Secret-Token": "wrong"}).status_code == 403
    assert c2.post("/api/v1/telegram/webhook", json=upd, headers={"X-Telegram-Bot-Api-Secret-Token": secret}).status_code == 200
    assert client.get("/api/telegram/me").json()["linked"] is True
    assert any("ulandi" in m["text"] for m in SENT)
    assert any("sorovlar?s=%d" % sid in m.get("reply_markup", {}).get("inline_keyboard", [[{}]])[0][0].get("url", "") for m in SENT)
    SENT.clear()
    login(client, "rahbar", "Rahbar2026")
    lst = client.get("/api/telegram/surveys").json()
    it = [x for x in lst["items"] if x["id"] == sid][0]
    assert it["linked"] == 1 and it["waiting"] == 1
    r = client.post(f"/api/telegram/surveys/{sid}/send").json()
    assert r["sent"] == 1 and SENT[0]["chat_id"] == 777
    upd["message"]["text"] = "/sorovlar"
    client.post("/api/v1/telegram/webhook", json=upd, headers={"X-Telegram-Bot-Api-Secret-Token": secret})
    upd["message"]["text"] = "/uzish"
    client.post("/api/v1/telegram/webhook", json=upd, headers={"X-Telegram-Bot-Api-Secret-Token": secret})
    login(client, "admin", "Admin2026")
    a = client.get("/api/telegram/admin").json()
    assert a["linked_total"] == 0 and a["sends"][0]["sent"] == 1


def test_menu_auto_notify(client, monkeypatch):
    SENT.clear()
    monkeypatch.setattr(TG, "call", fake_call)
    login(client, "admin", "Admin2026")
    client.put("/api/telegram/settings", json={"token": TOK})
    from app import db
    con = db.connect(); secret = db.get_setting(con, "tg_secret"); con.close()
    H = {"X-Telegram-Bot-Api-Secret-Token": secret}
    login(client, "talaba", "Talaba2026")
    code = client.post("/api/telegram/link").json()["code"]
    msg = lambda t: client.post("/api/v1/telegram/webhook", json={"message": {"chat": {"id": 5, "type": "private"}, "from": {}, "text": t}}, headers=H)
    msg("/start " + code)
    assert SENT[0].get("reply_markup", {}).get("keyboard")
    for b in ("📝 Testlarim", "📊 Natijalarim", "📅 Dars jadvali", "✉️ Murojaatlarim", "🌐 Platforma", "plagiat nima?"):
        SENT.clear(); assert msg(b).status_code == 200
        assert SENT and "⚠️" not in SENT[-1]["text"], (b, SENT)
    # appeal + reply -> notify
    r = client.post("/api/appeals", json={"category": "oquv", "subject": "Kutubxona", "text": "Kitob kerak edi"})
    aid = r.json()["id"]
    SENT.clear()
    login(client, "rahbar", "Rahbar2026")
    assert client.post(f"/api/appeals/{aid}/reply", json={"text": "Ko‘rib chiqamiz"}).status_code == 200
    assert any("javob keldi" in m["text"] for m in SENT), SENT
    # auto send on survey open
    SENT.clear()
    sid = client.post("/api/surveys", json={"title": "SWOT2", "template": "swot_talim"}).json()["id"]
    client.patch(f"/api/surveys/{sid}", json={"targets": {"roles": ["talaba"]}, "status": "open"})
    assert any("SWOT2" in m["text"] for m in SENT), SENT


def test_guest_public(client, monkeypatch):
    SENT.clear()
    monkeypatch.setattr(TG, "call", fake_call)
    login(client, "admin", "Admin2026")
    client.put("/api/telegram/settings", json={"token": TOK})
    sid = client.post("/api/surveys", json={"title": "SWOT ochiq", "template": "swot_talim", "anonymous": True}).json()["id"]
    client.patch(f"/api/surveys/{sid}", json={"targets": {"roles": ["talaba"]}, "status": "open"})
    from app import db
    con = db.connect(); secret = db.get_setting(con, "tg_secret")
    con.execute("CREATE TABLE IF NOT EXISTS survey_public(survey_id INTEGER PRIMARY KEY, token TEXT UNIQUE NOT NULL, created_by INTEGER, created_at TEXT, active INTEGER DEFAULT 1)")
    con.execute("INSERT INTO survey_public VALUES(?,?,?,?,1)", (sid, "abcDEF12", 1, "x")); con.commit(); con.close()
    H = {"X-Telegram-Bot-Api-Secret-Token": secret}
    uid = [100]
    def msg(t, chat=9):
        uid[0] += 1
        return client.post("/api/v1/telegram/webhook", json={"update_id": uid[0], "message": {"chat": {"id": chat, "type": "private"}, "from": {"first_name": "Ali"}, "text": t}}, headers=H)
    SENT.clear(); msg("/start")
    assert any("f:%d" % sid in str(m.get("reply_markup")) for m in SENT), SENT
    msg("/start", chat=10)
    SENT.clear(); msg("salom, plagiat nima?")
    assert SENT and SENT[-1]["reply_markup"]["keyboard"]
    lst = client.get("/api/telegram/surveys").json()
    it = [x for x in lst["items"] if x["id"] == sid][0]
    assert it["public"] and it["subs_new"] == 0 and lst["subs"] == 2
    con = db.connect(); con.execute("DELETE FROM tg_delivered"); con.commit(); con.close()
    SENT.clear()
    r = client.post(f"/api/telegram/surveys/{sid}/send-all").json()
    assert r["sent"] == 2 and "abcDEF12" in str(SENT[0])
    assert client.post(f"/api/telegram/surveys/{sid}/send-all").json()["sent"] == 0



def test_fill_in_telegram_quiz_announce(client, monkeypatch):
    SENT.clear()
    monkeypatch.setattr(TG, "call", fake_call)
    login(client, "admin", "Admin2026")
    client.put("/api/telegram/settings", json={"token": TOK})
    sid = client.post("/api/surveys", json={"title": "SWOT tg", "template": "swot_talim", "anonymous": True}).json()["id"]
    client.patch(f"/api/surveys/{sid}", json={"targets": {"roles": ["talaba"]}, "status": "open", "ask_demo": True})
    from app import db
    con = db.connect(); secret = db.get_setting(con, "tg_secret")
    con.execute("CREATE TABLE IF NOT EXISTS survey_public(survey_id INTEGER PRIMARY KEY, token TEXT UNIQUE NOT NULL, created_by INTEGER, created_at TEXT, active INTEGER DEFAULT 1)")
    con.execute("INSERT INTO survey_public VALUES(?,?,?,?,1)", (sid, "tgTOK123", 1, "x")); con.commit()
    qs = [dict(r) for r in con.execute("SELECT * FROM survey_questions WHERE survey_id=? ORDER BY pos,id", (sid,))]
    con.close()
    H = {"X-Telegram-Bot-Api-Secret-Token": secret}
    n = [1000]
    def up(body):
        n[0] += 1; body["update_id"] = n[0]
        r = client.post("/api/v1/telegram/webhook", json=body, headers=H); assert r.status_code == 200
    chat = {"id": 77, "type": "private"}
    msg = lambda t: up({"message": {"chat": chat, "from": {}, "text": t}})
    cb = lambda d: up({"callback_query": {"id": "x", "from": {}, "data": d, "message": {"chat": chat, "message_id": 1}}})
    msg("/start")
    assert any("f:%d" % sid in str(m.get("reply_markup")) for m in SENT), SENT
    cb(f"f:{sid}"); cb("dc:1"); cb("dg:ayol"); cb("da:20")
    for q in qs:
        last = SENT[-1]
        kb = str(last.get("reply_markup"))
        if q["type"] == "text":
            msg("Kutubxona yaxshi") if "n:%d" % q["id"] not in kb or q["required"] else cb(f"n:{q['id']}")
        elif q["type"] == "multi":
            cb(f"t:{q['id']}:0"); cb(f"n:{q['id']}")
        else:
            cb(f"a:{q['id']}:3")
    assert "Rahmat" in SENT[-1]["text"], SENT[-1]
    con = db.connect()
    r = con.execute("SELECT * FROM survey_responses WHERE survey_id=? AND source='telegram'", (sid,)).fetchone()
    assert r and r["gender"] == "ayol" and r["course"] == 2
    con.close()
    SENT.clear(); cb(f"f:{sid}"); assert "qatnashgansiz" in SENT[-1]["text"]
    # quiz
    SENT.clear(); msg("🧠 Viktorina")
    d = SENT[-1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
    cb(d); assert "Natija: " in SENT[-1]["text"]
    msg("💡 Kun maslahati"); assert "maslahati" in SENT[-1]["text"]
    a = client.post("/api/telegram/announce", json={"text": "Ertaga seminar", "target": "hammasi"}).json()
    assert a["sent"] >= 1


def test_groups_daily_birthday(client, monkeypatch):
    SENT.clear()
    monkeypatch.setattr(TG, "call", fake_call)
    login(client, "admin", "Admin2026")
    client.put("/api/telegram/settings", json={"token": TOK})
    from app import db, importer
    con = db.connect(); secret = db.get_setting(con, "tg_secret")
    st = con.execute("SELECT u.id uid, u.student_id, s.group_id FROM users u JOIN students s ON s.id=u.student_id WHERE u.login='talaba'").fetchone()
    gid = st["group_id"]
    # schedule for every weekday
    from datetime import datetime as _D, timedelta as _T, timezone as _Z
    soon = _D.now(_Z.utc) + _T(hours=5, minutes=30)
    for d in range(1, 8):
        con.execute("INSERT INTO schedule(group_id,weekday,pair,time,subject,teacher,room) VALUES(?,?,?,?,?,?,?)", (gid, d, 1, soon.strftime("%H:%M") if soon.day == (_D.now(_Z.utc) + _T(hours=5)).day else "23:59", "Raqamli etika", "Karimov A.", "204"))
    con.execute("UPDATE groups_ SET direction='Axborot tizimlari va texnologiyalari' WHERE id=?", (gid,))
    con.commit(); con.close()
    H = {"X-Telegram-Bot-Api-Secret-Token": secret}
    n = [5000]
    def up(body):
        n[0] += 1; body["update_id"] = n[0]
        assert client.post("/api/v1/telegram/webhook", json=body, headers=H).status_code == 200
    g = client.get("/api/telegram/groups").json()
    assert any(x["id"] == gid for x in g["items"])
    lk = client.post(f"/api/telegram/groups/{gid}/link").json()
    assert "startgroup=" in lk["url"]
    gchat = {"id": -100500, "type": "supergroup", "title": "IT-21"}
    up({"message": {"chat": gchat, "from": {"id": 1}, "text": "/start@raqametika_test_bot " + lk["code"]}})
    assert "biriktirildi" in SENT[-1]["text"]
    SENT.clear(); up({"message": {"chat": gchat, "from": {"id": 1}, "text": "/jadval@raqametika_test_bot"}})
    assert "Raqamli etika" in SENT[-1]["text"]
    # student links + sets birthday today
    login(client, "talaba", "Talaba2026")
    code = client.post("/api/telegram/link").json()["code"]
    pchat = {"id": 4242, "type": "private"}
    up({"message": {"chat": pchat, "from": {}, "text": "/start " + code}})
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc) + timedelta(hours=5)
    up({"message": {"chat": pchat, "from": {}, "text": f"/tugilgan {now.day}.{now.month}"}})
    assert "Saqlandi" in SENT[-1]["text"]
    # cron run
    SENT.clear()
    r = client.get("/api/v1/telegram/cron?k=" + secret[:16]).json()
    texts = " | ".join(m["text"] for m in SENT)
    if now.hour >= 9:
        assert "tug‘ilgan kuni" in texts or "Tug‘ilgan kuningiz" in texts, texts
    if now.hour < 23:
        assert "#yaxshiyamborsiz" in texts and "Raqamli etika" in texts, texts
    assert client.get("/api/v1/telegram/cron?k=wrong").status_code == 403
    SENT.clear(); client.get("/api/v1/telegram/cron?k=" + secret[:16])
    assert not any("tug‘ilgan" in m["text"].lower() for m in SENT)  # bir marta
    login(client, "admin", "Admin2026")
    assert client.post(f"/api/telegram/groups/{gid}/send-schedule").json()["sent"] >= 2
    csv = "Talaba ID,To‘liq ismi,Tug‘ilgan sana\n999,Test,15.03.2003\n".encode()
    r = client.post("/api/telegram/birthdays", files={"file": ("t.csv", csv, "text/csv")}).json()
    assert r["not_found"] == 1


def test_motiv_ai(client, monkeypatch):
    monkeypatch.setattr(TG, "call", fake_call)
    monkeypatch.setattr(TG, "_gem", lambda con, prompt, timeout=25: "💻 Salom, kelajak dasturchilari! Kod kabi kun ham vaqtida boshlanadi.")
    login(client, "admin", "Admin2026")
    client.put("/api/telegram/settings", json={"token": TOK})
    from app import db
    con = db.connect(); db.set_setting(con, "gemini_key", "x"); 
    gid = con.execute("SELECT id FROM groups_ LIMIT 1").fetchone()["id"]
    con.execute("UPDATE groups_ SET direction='Dasturiy injiniring' WHERE id=?", (gid,))
    con.execute("CREATE TABLE IF NOT EXISTS tg_groups(chat_id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL, title TEXT, linked_by INTEGER, linked_at TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1)")
    con.execute("INSERT INTO tg_groups(chat_id,group_id,title,linked_at) VALUES(-1,?,?,?)", (gid, "x", "2026")); con.commit(); con.close()
    r = client.post("/api/telegram/motivation/preview").json()
    assert "#yaxshiyamborsiz" in r["items"][0]["text"] and "dasturchi" in r["items"][0]["text"]
    assert client.get("/api/telegram/motivation").json()["items"][0]["src"] == "ai"


def test_modern_extras(client, monkeypatch):
    SENT.clear()
    calls = []
    def fc(token, method, payload=None, timeout=15):
        calls.append((method, payload))
        return fake_call(token, method, payload, timeout)
    monkeypatch.setattr(TG, "call", fc)
    login(client, "admin", "Admin2026")
    client.put("/api/telegram/settings", json={"token": TOK})
    from app import db
    con = db.connect(); secret = db.get_setting(con, "tg_secret"); con.close()
    H = {"X-Telegram-Bot-Api-Secret-Token": secret}
    n = [9000]
    def up(body):
        n[0] += 1; body["update_id"] = n[0]
        assert client.post("/api/v1/telegram/webhook", json=body, headers=H).status_code == 200
    # admin links own account
    code = client.post("/api/telegram/link").json()["code"]
    chat = {"id": 31, "type": "private"}
    msg = lambda t: up({"message": {"chat": chat, "from": {}, "text": t}})
    cb = lambda d: up({"callback_query": {"id": "x", "from": {}, "data": d, "message": {"chat": chat, "message_id": 1}}})
    msg("/start " + code)
    for _ in range(3):
        msg("/viktorina")
        d = SENT[-1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"]; cb(d)
    msg("/reyting"); assert "reytingi" in SENT[-1]["text"] and "👈 siz" in SENT[-1]["text"]
    sid = client.post("/api/surveys", json={"title": "SWOT A", "template": "swot_talim"}).json()["id"]
    client.patch(f"/api/surveys/{sid}", json={"targets": {"roles": ["talaba"]}, "status": "open"})
    login(client, "talaba", "Talaba2026")
    f = client.get(f"/api/my/surveys/{sid}").json()
    ans = {str(q["id"]): (3 if q["type"] == "scale" else "Kutubxona yaxshi") for q in f["items"]}
    assert client.post(f"/api/my/surveys/{sid}", json={"answers": ans}).status_code == 200
    msg("/tahlil"); assert f"ts:{sid}" in str(SENT[-1].get("reply_markup"))
    cb(f"ts:{sid}"); assert "Javoblar: <b>1</b>" in SENT[-1]["text"] and "█" in SENT[-1]["text"], SENT[-1]["text"]
    # poll + digest helpers through cron simulation
    from app import telegram_bot as T
    con = db.connect()
    con.execute("INSERT INTO tg_groups(chat_id,group_id,title,linked_at) VALUES(-77,(SELECT id FROM groups_ LIMIT 1),'g','x')"); con.commit(); con.close()
    SENT.clear(); calls.clear()
    con = db.connect()
    assert T._HOOKS["poll"](con, -77)
    assert any(m == "sendPoll" and p["type"] == "quiz" for m, p in calls)
    usr = con.execute("SELECT * FROM users WHERE login='talaba'").fetchone()
    d = T._HOOKS["digest"](con, usr)
    assert "Haftalik dayjest" in d and "#yaxshiyamborsiz" in d
    con.close()

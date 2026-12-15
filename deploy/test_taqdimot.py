import io
import zipfile
from xml.dom import minidom

from tests.conftest import login
from app import taqdimot as TQ, taqdimot_katalog as K

MATN = """1. Raqamli etika tushunchasi
Raqamli etika — raqamli muhitda insonlar xulq-atvorini tartibga soluvchi axloqiy me’yorlar tizimi.
Maxfiylik — shaxsga oid ma’lumotlarni ruxsatsiz oshkor qilmaslik tamoyili.
Akademik halollik: o‘quv ishlarida mustaqillik va manbalarga to‘g‘ri havola berish.
Mualliflik huquqi — asar muallifining qonun bilan himoyalangan huquqlari majmui.
2. Tarixiy rivojlanish
1985 yilda kompyuter etikasi alohida yo‘nalish sifatida shakllandi. 1992 yilda ACM axloq kodeksi qabul qilindi.
2018 yilda GDPR kuchga kirdi va shaxsiy ma’lumotlar himoyasi kuchaytirildi.
3. Amaliy bosqichlar
- Manbani aniqlash
- Ruxsat va litsenziyani tekshirish
- Havola berish
- Natijani tekshirish
Talabalar ijtimoiy tarmoqlarda boshqalarning shaxsiy ma’lumotlarini tarqatmasligi kerak.
Sun’iy intellekt vositalaridan foydalanganda buni ochiq ko‘rsatish akademik halollik talabidir.
"""


def test_catalog_counts():
    assert len(K.designs()) == 100
    assert len({d["id"] for d in K.designs()}) == 100
    assert len(K.GAMES) >= 20 and len(K.FUNCTIONS) >= 20
    assert set(K.LESSON_TYPES) == {"maruza", "amaliyot", "seminar", "laboratoriya"}
    for g in K.GAMES:  # har bir o‘yin uchun payload quriladi
        d = TQ.build_game(g["id"], TQ.parse_text(MATN), "Raqamli etika")
        assert d["engine"] == g["engine"] and d["data"]


def test_parse_text():
    info = TQ.parse_text(MATN)
    names = [t["t"] for t in info["terms"]]
    assert "Raqamli etika" in names and "Maxfiylik" in names
    assert len(info["steps"]) >= 4 and len(info["years"]) >= 3
    assert any(s["title"].startswith("Tarixiy") for s in info["sections"])


def test_generate_sizes_and_types():
    for lt in K.LESSON_TYPES:
        for n in (5, 12, 30):
            d = TQ.generate({"topic": "Raqamli etika", "lesson_type": lt, "subject": "raqamli_etika", "slides": n, "text": MATN, "games": 2})
            assert len(d["slides"]) == n, (lt, n, len(d["slides"]))
            assert d["slides"][0]["type"] == "title"
            assert d["plan"]["total"] > 0 and d["suggest"]
    lab = TQ.generate({"topic": "Ohm qonuni", "lesson_type": "laboratoriya", "subject": "fizika", "slides": 14})
    assert any(s["type"] == "safety" for s in lab["slides"])
    assert any(s["type"] == "game" for s in lab["slides"])
    # mavzusiz matn ham ishlaydi, interfaol shakl o‘yin qo‘shadi
    d = TQ.generate({"topic": "Integral", "lesson_type": "maruza", "subject": "matematika", "form": "oyin", "slides": 18})
    assert sum(1 for s in d["slides"] if s["type"] == "game") >= 2


def test_suggest_by_subject():
    s = TQ.suggest_games("seminar", "huquq", TQ.parse_text(""))
    assert s[0]["id"] in ("keys", "debat")


def test_pptx_valid():
    d = TQ.generate({"topic": "Raqamli etika", "lesson_type": "maruza", "slides": 12, "text": MATN})
    data = TQ.to_pptx(d)
    z = zipfile.ZipFile(io.BytesIO(data))
    assert z.testzip() is None
    for n in z.namelist():
        if n.endswith(".xml") or n.endswith(".rels"):
            minidom.parseString(z.read(n))  # XML to‘g‘ri
    assert sum(1 for n in z.namelist() if n.startswith("ppt/slides/slide")) == 12


def test_api_flow(client):
    login(client, "oqituvchi", "Oqituvchi2026")
    k = client.get("/api/taqdimot/katalog").json()
    assert len(k["designs"]) == 100 and len(k["games"]) >= 20
    d = client.post("/api/taqdimot/yarat", json={"topic": "Raqamli etika", "lesson_type": "seminar", "slides": 10, "text": MATN}).json()
    assert len(d["slides"]) == 10
    r = client.post("/api/taqdimot", json=d).json()
    tid = r["id"]
    lst = client.get("/api/taqdimot").json()
    assert lst[0]["id"] == tid and lst[0]["n_slides"] == 10
    d["title"] = "Yangi nom"
    assert client.put(f"/api/taqdimot/{tid}", json=d).json()["ok"]
    assert client.get(f"/api/taqdimot/{tid}").json()["title"] == "Yangi nom"
    p = client.post("/api/taqdimot/pptx", json=d)
    assert p.status_code == 200 and p.content[:2] == b"PK"
    g = client.post("/api/taqdimot/oyin", json={"game": "juftlik", "info": d["info"], "topic": "X"}).json()
    assert g["engine"] == "match"
    ai = client.post("/api/taqdimot/ai-normallash", json={"base": d, "ai": {"slides": [{"type": "title", "title": "A"}, {"type": "bullets", "title": "B", "items": ["1", "2"]}, {"type": "game", "title": "", "extra": {"game": "viktorina"}}], "terms": [{"t": "X", "d": "ta’rif"}]}}).json()
    assert len(ai["slides"]) == 3 and ai["slides"][2]["extra"]["engine"] == "quiz"
    # boshqa foydalanuvchi ko‘ra olmaydi
    login(client, "rahbar", "Rahbar2026")
    assert client.get(f"/api/taqdimot/{tid}").status_code == 404
    login(client, "talaba", "Talaba2026")
    assert client.get("/api/taqdimot/katalog").status_code == 403
    login(client, "oqituvchi", "Oqituvchi2026")
    assert client.delete(f"/api/taqdimot/{tid}").json()["ok"]
    assert client.get("/api/taqdimot").json() == []


def test_live_class(client):
    login(client, "oqituvchi", "Oqituvchi2026")
    r = client.post("/api/jonli", json={"title": "Raqamli etika", "url": "https://x/#/jonli?k="}).json()
    code = r["code"]
    assert len(code) == 5 and r["qr"]
    assert client.post(f"/api/jonli/{code}/push", json={"kind": "quiz", "q": "2+2?", "o": ["3", "4"], "a": 1, "sec": 30}).json()["qn"] == 1
    login(client, "talaba", "Talaba2026")
    assert client.post(f"/api/jonli/{code.lower()}/join").json()["ok"]
    st = client.get(f"/api/jonli/{code}/state").json()
    assert st["state"]["q"] == "2+2?" and "a" not in st["state"] or st["state"].get("a") is None
    assert client.post(f"/api/jonli/{code}/answer", json={"answer": "1"}).json()["ok"]
    assert client.post(f"/api/jonli/{code}/answer", json={"answer": "0"}).status_code == 400  # ikkinchi marta emas
    login(client, "oqituvchi", "Oqituvchi2026")
    res = client.get(f"/api/jonli/{code}/results").json()
    assert res["answered"] == 1 and res["counts"] == {"1": 1} and res["board"][0]["points"] >= 500
    client.post(f"/api/jonli/{code}/reveal")
    client.post(f"/api/jonli/{code}/push", json={"kind": "open", "q": "Bir so‘z bilan?"})
    login(client, "talaba", "Talaba2026")
    st = client.get(f"/api/jonli/{code}/state").json()
    assert st["state"]["kind"] == "open" and st["me"]["rank"] == 1
    client.post(f"/api/jonli/{code}/answer", json={"answer": "maxfiylik muhim"})
    login(client, "oqituvchi", "Oqituvchi2026")
    res = client.get(f"/api/jonli/{code}/results").json()
    assert dict(res["words"])["maxfiylik"] == 1
    client.post(f"/api/jonli/{code}/end")
    login(client, "talaba", "Talaba2026")
    assert client.post(f"/api/jonli/{code}/join").status_code == 400

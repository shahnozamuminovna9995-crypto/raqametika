"""Raqamli etika indeksi (REI) hisoblash moduli.

Dissertatsiya III bob, 3.2-band, (3.1)–(3.3) formulalar:
  (3.1)  x' = (x - x_min) / (x_max - x_min);   teskari indikatorlar uchun x' = 1 - x'
  (3.2)  I_k = (1 / m_k) * Σ_j x'_kj,           k = 1..5
  (3.3)  REI = Σ_k w_k * I_k,                    Σ_k w_k = 1
Darajalar: yuqori (REI ≥ 0,75), o‘rta (0,50 ≤ REI < 0,75), past (REI < 0,50).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

PRINCIPLES = [
    {"k": 1, "code": "I1", "name": "Maxfiylik va ma’lumotlar himoyasi", "short": "Maxfiylik"},
    {"k": 2, "code": "I2", "name": "Akademik halollik", "short": "Akademik halollik"},
    {"k": 3, "code": "I3", "name": "SI dan mas’uliyatli foydalanish", "short": "SI dan mas’uliyatli foydalanish"},
    {"k": 4, "code": "I4", "name": "Raqamli muloqot madaniyati", "short": "Raqamli muloqot"},
    {"k": 5, "code": "I5", "name": "Raqamli farovonlik", "short": "Raqamli farovonlik"},
]

SOURCES = {"B": "Bilim testi", "S": "O‘zini o‘zi baholash so‘rovnomasi", "X": "LMS ko‘rsatkichi"}


@dataclass(frozen=True)
class Indicator:
    code: str
    k: int
    source: str          # B, S yoki X
    vmin: float
    vmax: float
    reverse: bool
    title: str
    purpose: str         # T1 – maqsad aniqligi: nima uchun yig‘iladi


# 3.2.2-jadval va 2-ilovadagi ma’lumotlar formati
INDICATORS: list[Indicator] = [
    Indicator("p1_test", 1, "B", 0, 100, False, "Maxfiylik bo‘yicha bilim testi (0–100)",
              "Shaxsga doir ma’lumotlarni himoya qilish qoidalarini bilish darajasini aniqlash"),
    Indicator("p1_sorov", 1, "S", 1, 5, False, "Shaxsiy ma’lumotni himoya qilish odatlari (1–5)",
              "Talabaning o‘z xulq-atvorini qanday baholashini bilish"),
    Indicator("p1_lms", 1, "X", 0, 1, False, "Ikki bosqichli autentifikatsiyadan foydalanish (0–1)",
              "Hisob xavfsizligi amaliyotini kuzatish (faqat ha/yo‘q yoki ulush)"),
    Indicator("p2_test", 2, "B", 0, 100, False, "Havola berish qoidalari bo‘yicha test (0–100)",
              "Akademik halollik qoidalarini bilish darajasini aniqlash"),
    Indicator("p2_sorov", 2, "S", 1, 5, False, "Halollik bo‘yicha o‘zini baholash (1–5)",
              "Halollikka munosabatni aniqlash"),
    Indicator("p2_lms", 2, "X", 0, 1, False, "O‘xshashlik me’yoridan oshmagan ishlar ulushi (0–1)",
              "Antiplagiat natijalarining umumlashtirilgan ulushi (matnlar tahlil qilinmaydi)"),
    Indicator("p3_test", 3, "B", 0, 100, False, "SI siyosati bo‘yicha test (0–100)",
              "SI dan foydalanish qoidalarini bilishni aniqlash"),
    Indicator("p3_sorov", 3, "S", 1, 5, False, "SI natijasini tekshirish odati (1–5)",
              "SI natijalariga tanqidiy munosabatni aniqlash"),
    Indicator("p3_lms", 3, "X", 0, 1, False, "SI ishtiroki e’tirof etilgan ishlar ulushi (0–1)",
              "SI dan shaffof foydalanish amaliyotini kuzatish"),
    Indicator("p4_test", 4, "B", 0, 100, False, "Netiket bo‘yicha test (0–100)",
              "Onlayn muloqot qoidalarini bilishni aniqlash"),
    Indicator("p4_sorov", 4, "S", 1, 5, False, "Onlayn muloqotda o‘zini baholash (1–5)",
              "Muloqot madaniyatiga munosabatni aniqlash"),
    Indicator("p4_qoidabuzarlik", 4, "X", 0, 10, True,
              "Tasdiqlangan muloqot qoidabuzarliklari soni (0–10, teskari)",
              "Faqat rasman tasdiqlangan holatlar soni; yozishmalar matni yig‘ilmaydi (T3)"),
    Indicator("p5_test", 5, "B", 0, 100, False, "Raqamli gigiyena bo‘yicha test (0–100)",
              "Raqamli farovonlik qoidalarini bilishni aniqlash"),
    Indicator("p5_sorov", 5, "S", 1, 5, False, "Raqamli charchoq va ekran vaqtini o‘zini baholash (1–5)",
              "Raqamli muhitdagi farovonlikni aniqlash"),
]
IND_BY_CODE = {i.code: i for i in INDICATORS}
DEFAULT_WEIGHTS = [0.2, 0.2, 0.2, 0.2, 0.2]
HIGH, MID = 0.75, 0.50


def normalize(x: float, ind: Indicator) -> float:
    """(3.1) min-max me’yorlash; qiymat [min; max] oralig‘iga qirqiladi."""
    x = min(max(float(x), ind.vmin), ind.vmax)
    v = (x - ind.vmin) / (ind.vmax - ind.vmin)
    return 1.0 - v if ind.reverse else v


def partial_indices(values: Mapping[str, float | None]) -> list[float | None]:
    """(3.2) I_k – k-tamoyil bo‘yicha mavjud me’yorlangan indikatorlarning o‘rtachasi.

    Indikator yo‘q bo‘lsa (masalan, LMS ma’lumoti yuklanmagan), m_k mavjud
    indikatorlar soniga teng olinadi. Birorta ham indikator bo‘lmasa I_k = None.
    """
    out: list[float | None] = []
    for p in PRINCIPLES:
        xs = [normalize(values[i.code], i) for i in INDICATORS
              if i.k == p["k"] and values.get(i.code) is not None]
        out.append(sum(xs) / len(xs) if xs else None)
    return out


def check_weights(w: list[float]) -> list[float]:
    if len(w) != 5 or any(x < 0 for x in w):
        raise ValueError("5 ta manfiy bo‘lmagan vazn kerak")
    s = sum(w)
    if abs(s - 1.0) > 1e-6:
        raise ValueError(f"Vaznlar yig‘indisi 1 ga teng bo‘lishi kerak (hozir {s:.3f})")
    return w


def rei(ik: list[float | None], w: list[float] | None = None) -> float | None:
    """(3.3) REI = Σ w_k I_k. Biror I_k yo‘q bo‘lsa, vaznlar mavjud tamoyillar
    orasida qayta me’yorlanadi (Σ w = 1 saqlanadi). Kamida 3 ta tamoyil bo‘lishi shart."""
    w = w or DEFAULT_WEIGHTS
    pairs = [(wk, v) for wk, v in zip(w, ik) if v is not None]
    if len(pairs) < 3:
        return None
    sw = sum(wk for wk, _ in pairs)
    if sw <= 0:
        return None
    return sum(wk * v for wk, v in pairs) / sw


def level(v: float | None) -> str:
    if v is None:
        return "na"
    return "yuqori" if v >= HIGH else ("orta" if v >= MID else "past")


LEVEL_NAMES = {"yuqori": "Yuqori", "orta": "O‘rta", "past": "Past", "na": "Ma’lumot yetarli emas"}


def compute(values: Mapping[str, float | None], w: list[float] | None = None) -> dict:
    ik = partial_indices(values)
    r = rei(ik, w)
    return {"I": ik, "REI": r, "level": level(r)}

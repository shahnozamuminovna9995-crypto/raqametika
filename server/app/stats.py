"""Statistik funksiyalar (tashqi kutubxonasiz): t-mezon, ANOVA, Kronbax alfasi, AHP.

III bob 3.3 (tajriba-sinov: Styudent t-mezoni), II bob 2.3 (Kronbax α), 3.2 (AHP vaznlari),
T7 (xolislik auditi: guruhlar kesimida dispersion tahlil).
"""
from __future__ import annotations

import math


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def var(xs):
    xs = [x for x in xs if x is not None]
    n = len(xs)
    if n < 2:
        return None
    m = sum(xs) / n
    return sum((x - m) ** 2 for x in xs) / (n - 1)


def sd(xs):
    v = var(xs)
    return math.sqrt(v) if v is not None else None


# --- Maxsus funksiyalar -----------------------------------------------------
def _betacf(a, b, x):
    MAXIT, EPS, FPMIN = 300, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > FPMIN else FPMIN)
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > FPMIN else FPMIN)
        c = 1 + aa / c
        c = c if abs(c) > FPMIN else FPMIN
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > FPMIN else FPMIN)
        c = 1 + aa / c
        c = c if abs(c) > FPMIN else FPMIN
        de = d * c
        h *= de
        if abs(de - 1) < EPS:
            break
    return h


def betainc(a, b, x):
    """Regulyarlashtirilgan to‘liqmas beta funksiya I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    bt = math.exp(lbt)
    if x < (a + 1) / (a + b + 2):
        return bt * _betacf(a, b, x) / a
    return 1 - bt * _betacf(b, a, 1 - x) / b


def t_pvalue(t, df):
    """Ikki tomonlama p-qiymat (Styudent taqsimoti)."""
    if df <= 0 or t is None or math.isnan(t):
        return None
    return betainc(df / 2, 0.5, df / (df + t * t))


def f_pvalue(f, d1, d2):
    if f is None or f <= 0:
        return 1.0
    return betainc(d2 / 2, d1 / 2, d2 / (d2 + d1 * f))


# --- Mezonlar -----------------------------------------------------------------
def welch_t(a, b):
    """Uelch t-mezoni (dispersiyalar teng bo‘lmagan holat). Qaytaradi: t, df, p, Koen d."""
    a = [x for x in a if x is not None]
    b = [x for x in b if x is not None]
    if len(a) < 2 or len(b) < 2:
        return None
    ma, mb, va, vb = mean(a), mean(b), var(a), var(b)
    na, nb = len(a), len(b)
    se2 = va / na + vb / nb
    if se2 == 0:
        return None
    t = (ma - mb) / math.sqrt(se2)
    df = se2 ** 2 / ((va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1))
    sp = math.sqrt(((na - 1) * va + (nb - 1) * vb) / (na + nb - 2))
    d = (ma - mb) / sp if sp > 0 else None
    return {"t": t, "df": df, "p": t_pvalue(t, df), "d": d, "mean_a": ma, "mean_b": mb, "n_a": na, "n_b": nb}


def paired_t(before, after):
    diffs = [y - x for x, y in zip(before, after) if x is not None and y is not None]
    n = len(diffs)
    if n < 2:
        return None
    m, s = mean(diffs), sd(diffs)
    if not s:
        return None
    t = m / (s / math.sqrt(n))
    return {"t": t, "df": n - 1, "p": t_pvalue(t, n - 1), "mean_diff": m, "n": n}


def anova(groups: dict):
    """Bir omilli dispersion tahlil. groups: nom -> qiymatlar ro‘yxati."""
    gs = {k: [x for x in v if x is not None] for k, v in groups.items()}
    gs = {k: v for k, v in gs.items() if len(v) >= 2}
    k = len(gs)
    allv = [x for v in gs.values() for x in v]
    n = len(allv)
    if k < 2 or n - k < 1:
        return None
    gm = sum(allv) / n
    ssb = sum(len(v) * (mean(v) - gm) ** 2 for v in gs.values())
    ssw = sum((x - mean(v)) ** 2 for v in gs.values() for x in v)
    d1, d2 = k - 1, n - k
    if ssw == 0:
        return None
    f = (ssb / d1) / (ssw / d2)
    return {"F": f, "df1": d1, "df2": d2, "p": f_pvalue(f, d1, d2), "eta2": ssb / (ssb + ssw), "k": k, "n": n}


def cronbach_alpha(items: list[list[float]]):
    """items: har bir respondent uchun bandlar qiymatlari ro‘yxati (bir xil uzunlikda)."""
    rows = [r for r in items if r and all(v is not None for v in r)]
    if len(rows) < 3:
        return None
    k = len(rows[0])
    if k < 2:
        return None
    cols = list(zip(*rows))
    sv = sum(var(list(c)) or 0 for c in cols)
    tv = var([sum(r) for r in rows])
    if not tv:
        return None
    return (k / (k - 1)) * (1 - sv / tv)


# --- AHP (iyerarxiyalar tahlili usuli, T. Saati) -----------------------------
RI = {1: 0, 2: 0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45}


def ahp(matrix: list[list[float]]):
    """Juftlik taqqoslash matritsasidan vaznlar (bosh xos vektor, darajali iteratsiya),
    λ_max, muvofiqlik indeksi CI va muvofiqlik nisbati CR."""
    n = len(matrix)
    if n < 2 or any(len(r) != n for r in matrix):
        raise ValueError("Kvadrat matritsa kerak")
    for i in range(n):
        for j in range(n):
            if matrix[i][j] <= 0:
                raise ValueError("Matritsa elementlari musbat bo‘lishi kerak")
            if abs(matrix[i][j] * matrix[j][i] - 1) > 1e-6:
                raise ValueError("Matritsa teskari-simmetrik bo‘lishi kerak (a_ji = 1/a_ij)")
    w = [1.0 / n] * n
    for _ in range(200):
        nw = [sum(matrix[i][j] * w[j] for j in range(n)) for i in range(n)]
        s = sum(nw)
        nw = [x / s for x in nw]
        if max(abs(a - b) for a, b in zip(w, nw)) < 1e-12:
            w = nw
            break
        w = nw
    aw = [sum(matrix[i][j] * w[j] for j in range(n)) for i in range(n)]
    lmax = sum(aw[i] / w[i] for i in range(n)) / n
    ci = (lmax - n) / (n - 1)
    cr = ci / RI[n] if RI.get(n) else 0.0
    return {"weights": w, "lambda_max": lmax, "CI": ci, "CR": cr, "consistent": cr < 0.10}


def sus_score(answers: list[int]) -> float:
    """System Usability Scale (Brooke, 1996): 10 band, 1–5; natija 0–100."""
    if len(answers) != 10 or any(a not in (1, 2, 3, 4, 5) for a in answers):
        raise ValueError("SUS: 10 ta javob (1–5) kerak")
    s = sum((a - 1) if i % 2 == 0 else (5 - a) for i, a in enumerate(answers))
    return s * 2.5


def histogram(xs, bins=10, lo=0.0, hi=1.0):
    counts = [0] * bins
    for x in xs:
        if x is None:
            continue
        i = int((x - lo) / (hi - lo) * bins)
        counts[min(max(i, 0), bins - 1)] += 1
    return counts

"""QR kod generatori (ISO/IEC 18004, bayt rejimi, xatoni tuzatish darajasi M yoki L).
Tashqi kutubxonasiz – server, Windows dasturi va brauzer (Pyodide) versiyasida bir xil ishlaydi.
matrix(text) → [[0/1, ...], ...] (chegara hoshiyasisiz)."""

_ECC = {  # versiya bo‘yicha: har blokdagi xato tuzatish kodlari soni, bloklar soni
    "L": ([-1, 7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24, 26, 30, 22, 24, 28, 30, 28, 28, 28, 28, 30, 30, 26, 28, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30],
          [-1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7, 8, 8, 9, 9, 10, 12, 12, 12, 13, 14, 15, 16, 17, 18, 19, 19, 20, 21, 22, 24, 25]),
    "M": ([-1, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26, 30, 22, 22, 24, 24, 28, 28, 26, 26, 26, 26, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28],
          [-1, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5, 8, 9, 9, 10, 10, 11, 13, 14, 16, 17, 17, 18, 20, 21, 23, 25, 26, 28, 29, 31, 33, 35, 37, 38, 40, 43, 45, 47, 49]),
}
_FMT_BITS = {"L": 1, "M": 0}


def _raw_modules(ver):
    r = (16 * ver + 128) * ver + 64
    if ver >= 2:
        n = ver // 7 + 2
        r -= (25 * n - 10) * n - 55
        if ver >= 7:
            r -= 36
    return r


def _data_cw(ver, ecl):
    per, blocks = _ECC[ecl]
    return _raw_modules(ver) // 8 - per[ver] * blocks[ver]


def _gf_mul(x, y):
    z = 0
    for i in range(7, -1, -1):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z & 0xFF


def _rs_divisor(deg):
    res = [0] * (deg - 1) + [1]
    root = 1
    for _ in range(deg):
        for j in range(deg):
            res[j] = _gf_mul(res[j], root)
            if j + 1 < deg:
                res[j] ^= res[j + 1]
        root = _gf_mul(root, 2)
    return res


def _rs_remainder(data, div):
    res = [0] * len(div)
    for b in data:
        f = b ^ res.pop(0)
        res.append(0)
        for i, c in enumerate(div):
            res[i] ^= _gf_mul(c, f)
    return res


def _alignment(ver):
    if ver == 1:
        return []
    n = ver // 7 + 2
    step = 26 if ver == 32 else (ver * 4 + n * 2 + 1) // (n * 2 - 2) * 2
    res = [ver * 4 + 10 - i * step for i in range(n - 1)] + [6]
    return sorted(res)


class _Q:
    def __init__(self, ver, ecl, codewords, mask=None):
        self.v, self.ecl, self.n = ver, ecl, ver * 4 + 17
        n = self.n
        self.m = [[False] * n for _ in range(n)]
        self.f = [[False] * n for _ in range(n)]  # funksional modullar
        self._functions()
        self._draw_codewords(self._interleave(codewords))
        best, best_mask = None, 0
        for k in ([mask] if mask is not None else range(8)):
            self._apply_mask(k)
            self._format(k)
            p = self._penalty()
            if best is None or p < best:
                best, best_mask = p, k
            self._apply_mask(k)
        self._apply_mask(best_mask)
        self._format(best_mask)

    def _set(self, x, y, dark):
        self.m[y][x] = dark
        self.f[y][x] = True

    def _functions(self):
        n = self.n
        for i in range(n):
            self._set(6, i, i % 2 == 0)
            self._set(i, 6, i % 2 == 0)
        for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    x, y = cx + dx, cy + dy
                    if 0 <= x < n and 0 <= y < n:
                        d = max(abs(dx), abs(dy))
                        self._set(x, y, d not in (2, 4))
        al = _alignment(self.v)
        k = len(al)
        for i in range(k):
            for j in range(k):
                if (i == 0 and j == 0) or (i == 0 and j == k - 1) or (i == k - 1 and j == 0):
                    continue
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        self._set(al[i] + dx, al[j] + dy, max(abs(dx), abs(dy)) != 1)
        self._format(0)
        if self.v >= 7:
            rem = self.v
            for _ in range(12):
                rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
            bits = self.v << 12 | rem
            for i in range(18):
                b = (bits >> i) & 1 == 1
                a, c = n - 11 + i % 3, i // 3
                self._set(a, c, b)
                self._set(c, a, b)

    def _format(self, mask):
        data = _FMT_BITS[self.ecl] << 3 | mask
        rem = data
        for _ in range(10):
            rem = (rem << 1) ^ ((rem >> 9) * 0x537)
        bits = (data << 10 | rem) ^ 0x5412
        g = lambda i: (bits >> i) & 1 == 1
        n = self.n
        for i in range(6):
            self._set(8, i, g(i))
        self._set(8, 7, g(6))
        self._set(8, 8, g(7))
        self._set(7, 8, g(8))
        for i in range(9, 15):
            self._set(14 - i, 8, g(i))
        for i in range(8):
            self._set(n - 1 - i, 8, g(i))
        for i in range(8, 15):
            self._set(8, n - 15 + i, g(i))
        self._set(8, n - 8, True)

    def _interleave(self, data):
        per, blocks = _ECC[self.ecl]
        nb, ecc = blocks[self.v], per[self.v]
        raw = _raw_modules(self.v) // 8
        short = nb - raw % nb
        short_len = raw // nb
        div = _rs_divisor(ecc)
        bl, k = [], 0
        for i in range(nb):
            dl = short_len - ecc + (0 if i < short else 1)
            d = data[k:k + dl]
            k += dl
            e = _rs_remainder(d, div)
            if i < short:
                d = d + [0]
            bl.append(d + e)
        out = []
        for i in range(len(bl[0])):
            for j, b in enumerate(bl):
                if i != short_len - ecc or j >= short:
                    out.append(b[i])
        return out

    def _draw_codewords(self, cw):
        n, i = self.n, 0
        right = n - 1
        while right >= 1:
            if right == 6:
                right = 5
            for vert in range(n):
                for j in range(2):
                    x = right - j
                    up = (right + 1) & 2 == 0
                    y = n - 1 - vert if up else vert
                    if not self.f[y][x] and i < len(cw) * 8:
                        self.m[y][x] = (cw[i >> 3] >> (7 - (i & 7))) & 1 == 1
                        i += 1
            right -= 2

    def _apply_mask(self, k):
        fn = [lambda x, y: (x + y) % 2 == 0, lambda x, y: y % 2 == 0, lambda x, y: x % 3 == 0,
              lambda x, y: (x + y) % 3 == 0, lambda x, y: (x // 3 + y // 2) % 2 == 0,
              lambda x, y: x * y % 2 + x * y % 3 == 0, lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
              lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0][k]
        for y in range(self.n):
            for x in range(self.n):
                if not self.f[y][x] and fn(x, y):
                    self.m[y][x] = not self.m[y][x]

    def _penalty(self):
        n, m, p = self.n, self.m, 0
        for lines in (m, [list(c) for c in zip(*m)]):
            for row in lines:
                run, prev = 0, None
                for v in row:
                    if v == prev:
                        run += 1
                    else:
                        if run >= 5:
                            p += run - 2
                        run, prev = 1, v
                if run >= 5:
                    p += run - 2
                s = "".join("1" if v else "0" for v in row)
                for pat in ("10111010000", "00001011101"):
                    p += s.count(pat) * 40
        for y in range(n - 1):
            for x in range(n - 1):
                c = m[y][x]
                if c == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1]:
                    p += 3
        dark = sum(sum(r) for r in m)
        total = n * n
        k = (abs(dark * 20 - total * 10) + total - 1) // total - 1
        return p + max(k, 0) * 10


def matrix(text: str, ecl: str = "M") -> list[list[int]]:
    data = text.encode("utf-8")
    for ver in range(1, 41):
        cc = 16 if ver >= 10 else 8
        cap = _data_cw(ver, ecl) * 8
        need = 4 + cc + len(data) * 8
        if need <= cap:
            break
    else:
        raise ValueError("QR uchun matn juda uzun")
    bits = [0, 1, 0, 0] + [(len(data) >> i) & 1 for i in range(cc - 1, -1, -1)]
    for b in data:
        bits += [(b >> i) & 1 for i in range(7, -1, -1)]
    bits += [0] * min(4, cap - len(bits))
    bits += [0] * (-len(bits) % 8)
    pad = 0xEC
    while len(bits) < cap:
        bits += [(pad >> i) & 1 for i in range(7, -1, -1)]
        pad ^= 0xEC ^ 0x11
    cw = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    q = _Q(ver, ecl, cw)
    return [[1 if v else 0 for v in row] for row in q.m]


def svg(text: str, size: int = 160, ecl: str = "M") -> str:
    m = matrix(text, ecl)
    n = len(m) + 8
    path = "".join(f"M{x + 4} {y + 4}h1v1h-1z" for y, row in enumerate(m) for x, v in enumerate(row) if v)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" width="{size}" height="{size}" shape-rendering="crispEdges">'
            f'<rect width="{n}" height="{n}" fill="#fff"/><path d="{path}" fill="#000"/></svg>')

#!/usr/bin/env python3
"""news-image-20261204: sum up Friday 4 December 2026's world news in one image.

Pure standard library. Draws a 1024x1024 broadsheet front page with a
hand-built 5x7 bitmap font and a from-scratch PNG encoder (zlib + struct).
Deterministic: no timestamps, no randomness, no network. Two runs write
byte-identical output.

Run: mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""
import binascii
import math
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (250, 246, 238)
NAVY = (20, 33, 61)
NAVY2 = (38, 58, 94)
INK = (26, 26, 26)
RED = (192, 57, 43)
RED_DK = (150, 40, 30)
GOLD = (212, 160, 23)
TEAL = (27, 122, 110)
SKY = (199, 220, 232)
SKY_DK = (140, 180, 205)
SEA = (46, 110, 160)
SEA_DK = (28, 76, 120)
LAND = (183, 215, 168)
LAND2 = (150, 190, 140)
WOOD = (217, 205, 184)
WOOD_DK = (170, 145, 110)
GREY = (90, 90, 90)
GREY_LT = (220, 220, 220)
WHITE = (255, 255, 255)
CREAM = (239, 231, 216)
GREEN = (46, 134, 70)
YELLOW = (240, 200, 40)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, '#' = on.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    ";": ("00000", "01100", "00000", "01100", "01100", "00100", "01000"),
    ":": ("00000", "01100", "00000", "01100", "01100", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "·": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    "•": ("00000", "00000", "01100", "01100", "00000", "00000", "00000"),
    "↓": ("00100", "00100", "00100", "00100", "11111", "01110", "00100"),
    "↑": ("00100", "01110", "11111", "00100", "00100", "00100", "00100"),
    "→": ("00000", "00100", "00010", "11111", "00010", "00100", "00000"),
    "×": ("00000", "10001", "01010", "00100", "01010", "10001", "00000"),
    "°": ("01100", "10010", "10010", "01100", "00000", "00000", "00000"),
}

_NORMALIZE = {
    "–": "-", "—": "-", "’": "'", "‘": "'", "“": '"', "”": '"',
    "…": "...", "½": "1/2", "É": "E", "Ñ": "N", "é": "E", "ñ": "N",
}


def adv(scale):
    """Character advance in pixels at a given font scale."""
    return 5 * scale + 1


def text_w(txt, scale):
    return len(txt) * adv(scale)


def norm(txt):
    out = []
    for ch in txt.upper():
        out.append(_NORMALIZE.get(ch, ch))
    return "".join(out)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._idx(x, y)
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = c
        for yy in range(y0, y1):
            i = self._idx(x0, yy)
            for xx in range(x0, x1):
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b
                i += 3

    def hline(self, x0, x1, y, c):
        if x1 < x0:
            x0, x1 = x1, x0
        self.fill_rect(x0, y, x1 - x0 + 1, 1, c)

    def vline(self, x, y0, y1, c):
        if y1 < y0:
            y0, y1 = y1, y0
        self.fill_rect(x, y0, 1, y1 - y0 + 1, c)

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def fill_circle(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.hline(cx - dx, cx + dx, cy + dy, c)

    def circle(self, cx, cy, r, c):
        x, y, d = 0, r, 3 - 2 * r
        while x <= y:
            for px, py in ((cx + x, cy + y), (cx - x, cy + y), (cx + x, cy - y),
                           (cx - x, cy - y), (cx + y, cy + x), (cx - y, cy + x),
                           (cx + y, cy - x), (cx - y, cy - x)):
                self.set(px, py, c)
            if d < 0:
                d += 4 * x + 6
            else:
                d += 4 * (x - y) + 10
                y -= 1
            x += 1

    def fill_ellipse(self, cx, cy, rx, ry, c):
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry) if ry else 0.0
            dx = int(rx * math.sqrt(max(0.0, t)))
            self.hline(cx - dx, cx + dx, cy + dy, c)

    def fill_poly(self, pts, c):
        if len(pts) < 3:
            return
        min_y = min(p[1] for p in pts)
        max_y = max(p[1] for p in pts)
        n = len(pts)
        for y in range(min_y, max_y + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / float(y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), y, c)

    def text(self, x, y, scale, c, txt):
        txt = norm(txt)
        cx = x
        for ch in txt:
            g = FONT.get(ch)
            if g is not None:
                for r in range(7):
                    row = g[r]
                    for col in range(5):
                        if row[col] == "1":
                            self.fill_rect(cx + col * scale, y + r * scale,
                                           scale, scale, c)
            cx += adv(scale)
        return cx - x

    def text_center(self, cx, y, scale, c, txt):
        w = text_w(norm(txt), scale)
        return self.text(cx - w // 2, y, scale, c, txt)

    def text_right(self, x, y, scale, c, txt):
        w = text_w(norm(txt), scale)
        return self.text(x - w, y, scale, c, txt)


def warn(msg):
    print("WARN: " + msg, file=sys.stderr)


# ---------------------------------------------------------------- the news
# (field code, one-line summary) — every story reported 4 Dec 2026.
# Field codes: PO politics, DI diplomacy, CO conflict & security, TE technology,
# MK markets & economy, CR cryptocurrency, EN energy, CL climate & disasters,
# SC science, LA law & justice, MI migration, HE health & aid, ED education,
# SP sport, CU culture & media.
COLUMNS = [
    [("NORTH AMERICA", [
        ("TE", "SENATE GRILLS NVIDIA CEO"),
        ("TE", "NSA: GO POST-QUANTUM NOW"),
        ("CR", "BITCOIN -13%, 2-YEAR LOW"),
        ("MK", "STOCKS MIXED: NAS +0.3%"),
        ("MK", "JOBLESS CLAIMS 57-YR LOW"),
        ("PO", "HOUSE SET TO VOTE CAR BAN"),
        ("PO", "PERMIT OVERHAUL PASSES"),
        ("LA", "FORT HOOD EXECUTION OK'D"),
        ("PO", "TRUMP: CALL FROM FED WARSH"),
        ("EN", "OIL DOWN, STOCKS UP 4TH WK"),
    ]),
     ("LATIN AMERICA", [
        ("CL", "M6.8 QUAKE RATTLES MEXICO"),
     ]),
     ("EUROPE", [
        ("EN", "GERMAN EVS OUTSELL HYBRIDS"),
        ("PO", "NORWAY OUSTS NOBEL CHAIR"),
        ("DI", "BERLIN INVITES RUSSIA ENVOY"),
        ("CL", "EU SUMMER LOSSES $120BN"),
        ("CU", "TORINO FC TURNS 120"),
        ("DI", "SWEDEN PM BACKS INDIA TIES"),
        ("MK", "ECB LANE SPEAKS PRE-RATE"),
     ])],
    [("MIDDLE EAST", [
        ("CO", "GAZA FORCE APPROVED"),
        ("CO", "UN: ISRAEL CRIMES, LEBANON"),
        ("CO", "SETTLERS BURN CHURCHES"),
        ("DI", "UAE QUITS SUDAN QUAD"),
        ("EN", "GULF ENERGY MOVES ABROAD"),
        ("LA", "SYRIA COMMANDER EXTRADITED"),
    ]),
     ("AFRICA", [
        ("HE", "UN: $2.8BN FOR HORN HUNGER"),
        ("CO", "ICC CONVICT FIGHTS IN DRC"),
        ("MI", "BOAT CAPSIZES, MAURITANIA"),
     ]),
     ("SOUTH ASIA", [
        ("PO", "WOMEN'S BILL PASSES, INDIA"),
        ("MK", "INDIA PMI 56.0, 5-MO HIGH"),
        ("SP", "GUKESH DRAWS GAME 7"),
        ("ED", "CAT 2026 ANSWER KEY OUT"),
        ("SP", "ABHISHEK SHARMA STARS"),
        ("CL", "NEPAL: 5,366 FLOOD TOLL"),
        ("ED", "$350M ADB SCHOOLS PACKAGE"),
        ("PO", "KATHMANDU VISION 2040"),
     ])],
    [("EAST ASIA", [
        ("DI", "KIM TRAIN REACHES BEIJING"),
        ("EN", "KOREA: 2M EVS BY 2030"),
        ("SC", "AI RIEMANN PROOF WEIGHED"),
        ("MK", "BESSENT, KATAYAMA TALK YEN"),
        ("MK", "CHINA CSI 300 -0.4%"),
    ]),
     ("SOUTHEAST ASIA", [
        ("CL", "MYANMAR BUS CRASH KILLS 24"),
        ("LA", "INDONESIA ANTI-GRAFT DAY"),
        ("HE", "BULLYING SYSTEMIC: EXPERTS"),
     ]),
     ("PACIFIC", [
        ("CL", "M7.5 QUAKE, TSUNAMI ALERT"),
     ]),
     ("GLOBAL", [
        ("CL", "STRONGEST EL NINO TO PEAK"),
        ("MK", "BILLIONAIRES PASS 3,000"),
        ("CU", "GTA 6 CUT HERO IS REAL"),
     ])],
]

# ---------------------------------------------------------------- scenes
def draw_flag(cv, x, y, w, h):
    """Small US flag: stripes + blue canton."""
    stripe = max(1, h // 13)
    for i in range(13):
        cv.fill_rect(x, y + i * stripe, w, stripe,
                     RED if i % 2 == 0 else WHITE)
    cv.fill_rect(x, y, w * 2 // 5, stripe * 7, NAVY2)


def draw_senate(cv, x, y, w, h):
    """Scene 1: Senate hearing chamber, witness at the table."""
    cv.fill_rect(x, y, w, h, WOOD)
    cv.fill_rect(x, y, w, 14, NAVY2)                     # back wall band
    draw_flag(cv, x + 14, y + 20, 34, 22)
    draw_flag(cv, x + w - 48, y + 20, 34, 22)
    # rows of senators' desks with seated figures
    for row in range(3):
        ry = y + 26 + row * 16
        cv.fill_rect(x + 60, ry + 8, w - 120, 6, WOOD_DK)
        for i in range(7):
            px = x + 72 + i * ((w - 144) // 6)
            cv.fill_circle(px, ry + 2, 4, NAVY2)          # head
            cv.fill_rect(px - 5, ry + 5, 10, 5, NAVY2)    # shoulders
            cv.fill_rect(px - 2, ry + 6, 4, 3, WHITE)     # shirt
    # witness table + figure
    ty = y + h - 22
    cv.fill_rect(x + w // 2 - 90, ty, 180, 12, NAVY)
    cv.fill_circle(x + w // 2, ty - 12, 7, INK)           # witness head
    cv.fill_rect(x + w // 2 - 12, ty - 6, 24, 7, INK)     # suit
    cv.fill_rect(x + w // 2 - 2, ty - 6, 4, 7, WHITE)     # tie
    # microphone
    cv.line(x + w // 2 + 26, ty, x + w // 2 + 34, ty - 14, INK)
    cv.fill_circle(x + w // 2 + 34, ty - 15, 3, INK)
    # nameplate
    cv.fill_rect(x + w // 2 - 26, ty + 2, 52, 8, WHITE)
    cv.text(x + w // 2 - 23, ty + 1, 1, NAVY, "NVIDIA")


def draw_bitcoin(cv, x, y, w, h):
    """Scene 2: plunging crypto chart."""
    cv.fill_rect(x, y, w, h, WHITE)
    for gy in range(4):
        yy = y + 8 + gy * ((h - 16) // 3)
        cv.hline(x + 4, x + w - 5, yy, GREY_LT)
    # descending candlesticks
    n = 9
    top = y + 10
    for i in range(n):
        cx = x + 14 + i * ((w - 30) // n)
        bh = 8 + i * ((h - 34) // n)
        by = top + i * ((h - 30) // n)
        cv.fill_rect(cx, by, 10, bh, RED if i % 2 == 0 else RED_DK)
        cv.vline(cx + 5, by - 4, by + bh + 4, RED_DK)
    # plunging line
    pts = [(x + 8, y + 12), (x + w // 4, y + h // 3),
           (x + w // 2, y + h // 2), (x + 3 * w // 4, y + 2 * h // 3),
           (x + w - 10, y + h - 12)]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], RED_DK)
        cv.line(a[0], a[1] + 1, b[0], b[1] + 1, RED_DK)
    cv.text(x + 10, y + 4, 2, NAVY, "BTC")
    cv.text_right(x + w - 8, y + h - 34, 4, RED, "-13%")


def draw_train(cv, x, y, w, h):
    """Scene 3: armoured train crossing to Beijing."""
    cv.fill_rect(x, y, w, h, SKY)
    cv.fill_circle(x + w - 30, y + 12, 10, YELLOW)        # sun
    cv.fill_poly([(x, y + h - 26), (x + 40, y + 8), (x + 90, y + h - 26)],
                 (120, 140, 120))
    cv.fill_poly([(x + 70, y + h - 26), (x + 130, y + 2), (x + 190, y + h - 26)],
                 (100, 125, 105))
    cv.fill_rect(x, y + h - 26, w, 26, (110, 140, 95))    # ground
    # tracks
    cv.hline(x, x + w - 1, y + h - 14, INK)
    cv.hline(x, x + w - 1, y + h - 6, INK)
    for tx in range(x + 4, x + w - 4, 12):
        cv.vline(tx, y + h - 14, y + h - 6, INK)
    # locomotive + cars
    ty = y + h - 40
    cv.fill_rect(x + 18, ty, 74, 26, (40, 90, 60))         # loco
    cv.fill_rect(x + 18, ty - 6, 40, 8, (40, 90, 60))
    cv.fill_rect(x + 26, ty + 3, 16, 10, SKY)              # window
    cv.fill_circle(x + 84, ty + 13, 4, YELLOW)             # headlight
    for ci in range(2):
        cx0 = x + 100 + ci * 82
        cv.fill_rect(cx0, ty, 76, 26, (60, 110, 75))
        for wi in range(3):
            cv.fill_rect(cx0 + 8 + wi * 24, ty + 4, 16, 9, SKY)
    # wheels
    for wx in (x + 30, x + 56, x + 80, x + 116, x + 152, x + 198, x + 234):
        cv.fill_circle(wx, y + h - 13, 5, INK)
    # smoke
    for i, (sx, sy, sr) in enumerate(((x + 30, ty - 14, 5),
                                      (x + 22, ty - 24, 7),
                                      (x + 34, ty - 32, 6))):
        cv.fill_circle(sx, sy, sr, (200, 200, 200))


def draw_tsunami(cv, x, y, w, h):
    """Scene 4: tsunami wave after the Aleutian quake."""
    cv.fill_rect(x, y, w, h, SKY)
    cv.fill_circle(x + w - 26, y + 10, 9, YELLOW)
    # sea
    cv.fill_rect(x, y + h - 18, w, 18, SEA)
    # wave: big curling shape
    cv.fill_ellipse(x + w // 2, y + h - 20, w // 2 - 6, h // 2 + 6, SEA_DK)
    cv.fill_ellipse(x + w // 2 + 18, y + h - 26, w // 3, h // 3, SEA)
    cv.fill_circle(x + w // 2 - 30, y + h // 2 - 6, 7, WHITE)
    cv.fill_circle(x + w // 2 - 8, y + h // 2 - 12, 9, WHITE)
    cv.fill_circle(x + w // 2 + 16, y + h // 2 - 10, 8, WHITE)
    cv.fill_circle(x + w // 2 + 38, y + h // 2 - 4, 6, WHITE)
    # small houses on the shore
    for hx in (x + 12, x + 44):
        cv.fill_rect(hx, y + h - 34, 22, 16, WOOD_DK)
        cv.fill_poly([(hx - 2, y + h - 34), (hx + 11, y + h - 44),
                      (hx + 24, y + h - 34)], RED_DK)
    # warning triangle
    tx, ty = x + w - 46, y + 8
    cv.fill_poly([(tx, ty + 26), (tx + 15, ty), (tx + 30, ty + 26)], YELLOW)
    cv.fill_poly([(tx + 3, ty + 24), (tx + 15, ty + 4), (tx + 27, ty + 24)],
                 (200, 160, 0))
    cv.text(tx + 12, ty + 9, 2, INK, "!")


def draw_chess(cv, x, y, w, h):
    """Scene 5: chess board, Game 7 draw."""
    cv.fill_rect(x, y, w, h, CREAM)
    bs = min(w, h) - 8
    bx, by = x + (w - bs) // 2, y + (h - bs) // 2
    sq = bs // 8
    for r in range(8):
        for c in range(8):
            col = PAPER if (r + c) % 2 == 0 else NAVY
            cv.fill_rect(bx + c * sq, by + r * sq, sq, sq, col)
    # pieces: kings, queen, rooks, knights, bishops, pawns
    pieces = [(4, 0, INK, "K"), (3, 0, INK, "Q"), (0, 0, INK, "R"),
              (1, 0, INK, "N"), (2, 0, INK, "B"),
              (4, 7, WHITE, "K"), (3, 7, WHITE, "Q"), (0, 7, WHITE, "R"),
              (1, 7, WHITE, "N"), (2, 7, WHITE, "B"),
              (4, 3, RED, "K"), (3, 4, GOLD, "Q")]
    for c, r, col, _ in pieces:
        px, py = bx + c * sq + sq // 2, by + r * sq + sq // 2
        cv.fill_circle(px, py, max(3, sq // 2 - 2), col)
        if col != WHITE:
            cv.circle(px, py, max(3, sq // 2 - 2), WHITE)
    for c in range(8):
        cv.fill_circle(bx + c * sq + sq // 2, by + 1 * sq + sq // 2,
                       max(2, sq // 3), INK)
        cv.fill_circle(bx + c * sq + sq // 2, by + 6 * sq + sq // 2,
                       max(2, sq // 3), WHITE)
        cv.circle(bx + c * sq + sq // 2, by + 6 * sq + sq // 2,
                  max(2, sq // 3), INK)


def draw_ev(cv, x, y, w, h):
    """Mini scene: EV car with lightning bolt."""
    cv.fill_rect(x, y, w, h, SKY)
    cv.fill_rect(x, y + h - 10, w, 10, (110, 140, 95))
    cv.fill_poly([(x + 14, y + h - 22), (x + 26, y + h - 34),
                  (x + 70, y + h - 34), (x + 92, y + h - 22)], TEAL)
    cv.fill_rect(x + 10, y + h - 24, 88, 12, TEAL)
    cv.fill_rect(x + 30, y + h - 32, 18, 10, WHITE)
    cv.fill_rect(x + 56, y + h - 32, 18, 10, WHITE)
    cv.fill_circle(x + 28, y + h - 12, 7, INK)
    cv.fill_circle(x + 28, y + h - 12, 3, GREY_LT)
    cv.fill_circle(x + 80, y + h - 12, 7, INK)
    cv.fill_circle(x + 80, y + h - 12, 3, GREY_LT)
    cv.fill_poly([(x + 98, y + 2), (x + 90, y + 16), (x + 97, y + 16),
                  (x + 90, y + 30), (x + 104, y + 12), (x + 97, y + 12)],
                 YELLOW)


def draw_gaza(cv, x, y, w, h):
    """Mini scene: Gaza skyline with dome and minaret."""
    cv.fill_rect(x, y, w, h, (250, 220, 180))
    cv.fill_circle(x + w - 18, y + 10, 9, YELLOW)
    cv.fill_rect(x + 8, y + h - 34, 22, 34, NAVY2)
    cv.fill_rect(x + 34, y + h - 44, 20, 44, NAVY)
    cv.fill_rect(x + 58, y + h - 28, 24, 28, NAVY2)
    cv.fill_rect(x + 86, y + h - 38, 18, 38, NAVY)
    for bx, bw in ((8, 22), (34, 20), (58, 24), (86, 18)):
        for wy in range(y + h - 30, y + h - 8, 8):
            cv.fill_rect(x + bx + 4, wy, 4, 5, YELLOW)
    # dome + minaret
    cv.fill_ellipse(x + 44, y + h - 44, 10, 8, GOLD)
    cv.fill_rect(x + 42, y + h - 46, 4, 2, GOLD)
    cv.fill_rect(x + 108, y + h - 52, 4, 52, NAVY)
    cv.fill_circle(x + 110, y + h - 54, 3, GOLD)


def draw_quake(cv, x, y, w, h):
    """Mini scene: cracked earth, tilting building."""
    cv.fill_rect(x, y, w, h, (235, 220, 200))
    cv.fill_rect(x, y + h - 14, w, 14, (150, 120, 85))
    # tilted building
    cv.fill_poly([(x + 20, y + h - 14), (x + 26, y + 8), (x + 52, y + 12),
                  (x + 48, y + h - 14)], NAVY2)
    for wy in range(y + 16, y + h - 18, 8):
        cv.fill_rect(x + 30, wy, 5, 5, YELLOW)
    # cracks
    cv.line(x + 60, y + h - 14, x + 70, y + h - 6, INK)
    cv.line(x + 70, y + h - 6, x + 64, y + h - 2, INK)
    cv.line(x + 64, y + h - 2, x + 74, y + h, INK)
    cv.line(x + 84, y + h - 14, x + 78, y + h - 4, INK)
    cv.line(x + 78, y + h - 4, x + 88, y + h, INK)
    cv.fill_circle(x + 96, y + h - 20, 4, (200, 190, 170))
    cv.fill_circle(x + 104, y + h - 26, 3, (200, 190, 170))
    cv.fill_circle(x + 92, y + h - 28, 3, (200, 190, 170))


def draw_elnino(cv, x, y, w, h):
    """Mini scene: El Nino globe with warm currents."""
    cv.fill_rect(x, y, w, h, SKY)
    cx, cy, r = x + w // 2 - 12, y + h // 2 + 2, 20
    cv.fill_circle(cx, cy, r, SEA)
    cv.fill_ellipse(cx - 8, cy - 6, 7, 5, GREEN)
    cv.fill_ellipse(cx + 6, cy + 6, 6, 4, GREEN)
    cv.fill_ellipse(cx + 8, cy - 10, 4, 3, LAND2)
    cv.circle(cx, cy, r, NAVY)
    # warm current arrows
    for ay in (cy - 16, cy + 2, cy + 16):
        cv.line(x + 6, ay, x + w - 30, ay, RED)
        cv.line(x + w - 30, ay, x + w - 36, ay - 3, RED)
        cv.line(x + w - 30, ay, x + w - 36, ay + 3, RED)
    cv.fill_circle(x + w - 14, y + 10, 7, YELLOW)
    for a in range(8):
        ang = a * math.pi / 4
        cv.line(int(x + w - 14 + 10 * math.cos(ang)),
                int(y + 10 + 10 * math.sin(ang)),
                int(x + w - 14 + 13 * math.cos(ang)),
                int(y + 10 + 13 * math.sin(ang)), YELLOW)


def draw_cricket(cv, x, y, w, h):
    """Mini scene: cricket bat, ball and stumps."""
    cv.fill_rect(x, y, w, h, (200, 225, 170))
    cv.fill_rect(x, y + h - 10, w, 10, (140, 180, 110))
    for sx in (x + 18, x + 26, x + 34):
        cv.fill_rect(sx, y + h - 34, 4, 24, YELLOW)
    cv.fill_rect(x + 18, y + h - 37, 22, 3, YELLOW)
    # bat, angled
    cv.fill_poly([(x + 62, y + 6), (x + 72, y + 10), (x + 52, y + h - 22),
                  (x + 42, y + h - 26)], (205, 170, 110))
    cv.fill_rect(x + 60, y + 2, 6, 12, (150, 110, 60))
    cv.fill_circle(x + 92, y + h - 16, 6, RED)
    cv.fill_circle(x + 92, y + h - 16, 3, (255, 255, 255))


def draw_oil(cv, x, y, w, h):
    """Mini scene: oil derrick with falling price arrow."""
    cv.fill_rect(x, y, w, h, (250, 235, 210))
    cv.fill_rect(x, y + h - 8, w, 8, (150, 120, 85))
    # derrick A-frame
    dx = x + 30
    cv.line(dx, y + h - 8, dx + 16, y + 6, INK)
    cv.line(dx + 32, y + h - 8, dx + 16, y + 6, INK)
    cv.line(dx + 6, y + h - 20, dx + 26, y + h - 20, INK)
    cv.line(dx + 10, y + h - 30, dx + 22, y + h - 30, INK)
    cv.line(dx, y + h - 8, dx + 32, y + h - 8, INK)
    # barrel
    cv.fill_rect(x + 66, y + h - 22, 16, 14, NAVY)
    cv.fill_rect(x + 66, y + h - 22, 16, 3, NAVY2)
    # falling arrow
    cv.line(x + 92, y + 6, x + 92, y + h - 22, RED)
    cv.line(x + 92, y + 6, x + 92, y + h - 22, RED)
    cv.fill_poly([(x + 84, y + h - 30), (x + 92, y + h - 16),
                  (x + 100, y + h - 30)], RED)
    cv.text(x + 86, y + 2, 1, RED, "$")


def draw_justice(cv, x, y, w, h):
    """Mini scene: scales of justice."""
    cv.fill_rect(x, y, w, h, CREAM)
    cx = x + w // 2
    cv.fill_rect(cx - 2, y + 8, 4, h - 22, GOLD)
    cv.fill_rect(cx - 28, y + 12, 56, 3, GOLD)
    cv.fill_rect(cx - 14, y + h - 12, 28, 4, GOLD)
    for side in (-1, 1):
        px = cx + side * 26
        cv.line(cx + side * 26, y + 14, px - 8, y + 28, INK)
        cv.line(cx + side * 26, y + 14, px + 8, y + 28, INK)
        cv.fill_ellipse(px, y + 28, 10, 4, GOLD)
    cv.fill_circle(cx, y + 8, 4, GOLD)


def draw_gta(cv, x, y, w, h):
    """Mini scene: game controller (GTA 6 coverage)."""
    cv.fill_rect(x, y, w, h, (30, 30, 46))
    cx, cy = x + w // 2, y + h // 2
    cv.fill_rect(cx - 44, cy - 12, 88, 26, (70, 70, 95))
    cv.fill_circle(cx - 44, cy + 1, 13, (70, 70, 95))
    cv.fill_circle(cx + 44, cy + 1, 13, (70, 70, 95))
    # d-pad
    cv.fill_rect(cx - 34, cy - 5, 14, 10, INK)
    cv.fill_rect(cx - 31, cy - 8, 8, 16, INK)
    # buttons
    for bx, by, col in ((cx + 26, cy - 8, YELLOW), (cx + 34, cy, GREEN),
                        (cx + 26, cy + 8, RED), (cx + 18, cy, SKY_DK)):
        cv.fill_circle(bx, by, 4, col)
    # sticks
    cv.fill_circle(cx - 8, cy + 6, 5, INK)
    cv.fill_circle(cx + 8, cy - 6, 5, INK)
    cv.text_center(cx, y + 2, 1, WHITE, "GTA 6")


MINI_SCENES = [
    (draw_ev, "EV BOOM", "GERMAN EVS"),
    (draw_gaza, "GAZA", "GAZA FORCE"),
    (draw_quake, "QUAKE", "MEXICO M6.8"),
    (draw_elnino, "EL NINO", "PEAKS DEC-JAN"),
    (draw_cricket, "CRICKET", "SHARMA STARS"),
    (draw_oil, "OIL FALLS", "PRICES FALL"),
    (draw_justice, "JUSTICE", "ICC / SYRIA"),
    (draw_gta, "GTA 6", "CUT HERO REAL"),
]

# ---------------------------------------------------------------- world map
# Rough continent outlines in (lon, lat).
CONTINENTS = [
    # North America
    [(-168, 66), (-150, 70), (-130, 71), (-115, 68), (-100, 69), (-85, 70),
     (-80, 73), (-70, 62), (-60, 55), (-55, 47), (-65, 44), (-75, 38),
     (-80, 32), (-85, 29), (-90, 21), (-95, 18), (-100, 16), (-105, 20),
     (-110, 24), (-115, 30), (-125, 40), (-125, 49), (-135, 58),
     (-150, 60), (-165, 60)],
    # Greenland
    [(-45, 60), (-32, 68), (-22, 70), (-30, 76), (-45, 76), (-58, 70),
     (-55, 64)],
    # South America
    [(-79, 9), (-70, 11), (-60, 8), (-50, 4), (-40, -3), (-35, -8),
     (-40, -20), (-48, -28), (-57, -38), (-65, -45), (-70, -54),
     (-74, -44), (-73, -30), (-70, -18), (-77, -12), (-81, -4)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 48), (0, 51), (5, 53), (8, 57), (10, 59),
     (18, 56), (21, 55), (28, 59), (30, 62), (32, 70), (40, 68), (44, 66),
     (40, 60), (32, 58), (28, 55), (24, 58), (19, 54), (14, 50), (12, 44),
     (8, 44), (3, 42), (-2, 37)],
    # Africa
    [(-17, 15), (-16, 21), (-10, 31), (-5, 35), (10, 37), (20, 32),
     (30, 31), (34, 27), (37, 22), (39, 18), (43, 12), (51, 11), (51, 2),
     (41, -2), (40, -10), (36, -18), (32, -26), (26, -34), (19, -35),
     (16, -28), (12, -18), (9, -1), (9, 4), (-8, 5), (-13, 8)],
    # Asia
    [(40, 68), (50, 69), (60, 69), (70, 72), (80, 73), (95, 76), (110, 74),
     (125, 72), (140, 72), (155, 70), (170, 67), (178, 65), (170, 60),
     (162, 58), (158, 52), (142, 50), (140, 42), (135, 35), (127, 35),
     (122, 30), (120, 25), (110, 20), (105, 10), (100, 8), (98, 12),
     (94, 17), (90, 22), (86, 20), (80, 15), (77, 8), (73, 16), (70, 23),
     (66, 25), (61, 25), (57, 27), (52, 26), (50, 30), (48, 29), (44, 39),
     (41, 41), (36, 36), (30, 36), (27, 40), (23, 40), (22, 45), (28, 45),
     (30, 46), (33, 51), (35, 55), (38, 60), (40, 64)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (120, -34), (124, -33),
     (129, -32), (132, -32), (135, -35), (138, -35), (140, -38),
     (146, -39), (150, -37), (153, -32), (153, -27), (150, -22),
     (146, -19), (142, -11), (136, -12), (130, -13), (126, -14),
     (122, -17), (117, -20)],
]

PLACES = [
    # (lon, lat, label, label dx, label dy) — label offset from dot
    (-77, 39, "WASHINGTON", -108, -16),
    (-99, 19, "MEXICO CITY", -96, 10),
    (13, 52, "BERLIN", -24, -18),
    (34, 31, "GAZA", -14, 12),
    (46, 9, "HORN OF AFRICA", 8, -6),
    (77, 29, "DELHI", -10, -18),
    (116, 40, "BEIJING", -20, -18),
    (127, 37, "SEOUL", 8, 10),
    (107, -6, "JAKARTA", -22, 12),
    (-175, 52, "ALEUTIANS", 8, 10),
]


def draw_map(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, SKY)
    cv.text(x + 6, y + 4, 2, NAVY, "WHERE IT HAPPENED - 10 PLACES")
    my0, my1 = y + 20, y + h - 4
    mh = my1 - my0

    def proj(lon, lat):
        px = x + int((lon + 180) / 360.0 * w)
        py = my0 + int((72 - lat) / 122.0 * mh)
        return px, py

    for cont in CONTINENTS:
        cv.fill_poly([proj(lon, lat) for lon, lat in cont], LAND)
        pts = [proj(lon, lat) for lon, lat in cont]
        for a, b in zip(pts, pts[1:] + pts[:1]):
            cv.line(a[0], a[1], b[0], b[1], LAND2)
    for lon, lat, label, dx, dy in PLACES:
        px, py = proj(lon, lat)
        cv.fill_circle(px, py, 5, RED)
        cv.circle(px, py, 5, WHITE)
        cv.fill_circle(px, py, 2, WHITE)
        lx, ly = px + dx, py + dy
        lw = text_w(label, 2)
        cv.fill_rect(lx - 2, ly - 2, lw + 4, 17, (255, 255, 255))
        cv.text(lx, ly, 2, NAVY, label)


# ---------------------------------------------------------------- page build
def build():
    cv = Canvas(W, H, PAPER)

    # ---- masthead
    cv.fill_rect(0, 0, W, 84, NAVY)
    cv.fill_rect(0, 84, W, 4, RED)
    cv.text_center(W // 2, 8, 5, WHITE, "THE WORLD IN ONE DAY")
    cv.text_center(W // 2, 48, 3, GOLD, "FRIDAY 4 DECEMBER 2026")
    cv.text_center(W // 2, 70, 2, WHITE,
                   "47 STORIES - 10 REGIONS - 15 FIELDS - 13 SCENES")

    # ---- lead row: Nvidia (left) + Bitcoin (right)
    cv.rect(8, 88, 610, 152, NAVY, 2)
    draw_senate(cv, 10, 90, 606, 66)
    cv.text(16, 162, 4, NAVY, "SENATE GRILLS")
    cv.text(16, 192, 4, NAVY, "NVIDIA CEO HUANG")
    cv.text(330, 168, 2, RED, "TECHNOLOGY")
    cv.text(16, 224, 2, INK, "3+ HOURS OVER SPY AFFAIR, CHIP DIVERSION")
    # red "4 DEC" tag on the lead
    cv.fill_rect(520, 160, 88, 20, RED)
    cv.text(536, 163, 2, WHITE, "4 DEC")

    cv.rect(626, 88, 390, 152, NAVY, 2)
    draw_bitcoin(cv, 628, 90, 386, 62)
    cv.text(634, 154, 4, NAVY, "BITCOIN CRASHES")
    cv.text(634, 186, 2, INK, "LOWEST IN 2+ YEARS")
    cv.text(634, 204, 2, INK, "MARKET UNDER $2 TRILLION")
    cv.text(634, 222, 2, RED, "CRYPTOCURRENCY")

    # ---- secondary row: train / tsunami / chess
    panels = [
        (8, 344, draw_train, "KIM'S TRAIN", "TO BEIJING",
         "STATE VISIT, SUMMIT WITH XI"),
        (360, 336, draw_tsunami, "M7.5 ALEUTIAN", "QUAKE + TSUNAMI",
         "TSUNAMI WARNING, ALASKA"),
        (704, 320, draw_chess, "GUKESH DRAWS", "GAME 7, GENEVA",
         "WORLD CHESS CHAMPIONSHIP"),
    ]
    for px, pw, fn, h1, h2, sub in panels:
        cv.rect(px, 244, pw, 116, NAVY, 2)
        fn(cv, px + 2, 246, pw - 4, 46)
        cv.text(px + 8, 296, 3, NAVY, h1)
        cv.text(px + 8, 318, 3, NAVY, h2)
        cv.text(px + 8, 342, 2, RED, sub)

    # ---- 13 scenes strip: 5 features above + 8 mini scenes here
    cv.text(8, 366, 2, NAVY, "13 SCENES FROM THE DAY")
    for i, (fn, label, cap) in enumerate(MINI_SCENES):
        sx = 8 + i * 125
        cv.rect(sx, 382, 124, 70, NAVY, 1)
        fn(cv, sx + 1, 383, 122, 40)
        cv.text_center(sx + 62, 426, 2, NAVY, label)
        cv.text_center(sx + 62, 442, 1, GREY, cap)

    # ---- world map
    cv.rect(8, 456, 1008, 92, NAVY, 2)
    draw_map(cv, 10, 458, 1004, 88)

    # ---- stories: 3 columns, region sections
    col_x = [8, 348, 688]
    col_w = 326
    y = 554
    for ci, regions in enumerate(COLUMNS):
        cy = y
        cx = col_x[ci]
        for region, stories in regions:
            cv.fill_rect(cx, cy, col_w, 15, NAVY)
            cv.text(cx + 4, cy + 1, 2, WHITE, region)
            cv.text_right(cx + col_w - 4, cy + 1, 2, GOLD, "4 DEC")
            cy += 17
            for code, line in stories:
                full = code + " " + line
                if text_w(full, 2) > col_w:
                    warn("story too wide: %r (%d px > %d)"
                         % (full, text_w(full, 2), col_w))
                cv.text(cx + 2, cy, 2, RED, code)
                cv.text(cx + 2 + 3 * adv(2), cy, 2, INK, line)
                cy += 16
            cy += 2
        if cy > 906:
            warn("stories column %d overflows: ends y=%d" % (ci, cy))

    # ---- 15-field index
    cv.fill_rect(8, 906, 1008, 2, RED)
    cv.text(8, 912, 2, NAVY,
            "FIELDS: POLITICS - DIPLOMACY - CONFLICT & SECURITY - "
            "TECHNOLOGY - MARKETS & ECONOMY")
    cv.text(8, 928, 2, NAVY,
            "CRYPTOCURRENCY - ENERGY - CLIMATE & DISASTERS - SCIENCE - "
            "LAW & JUSTICE")
    cv.text(8, 944, 2, NAVY,
            "MIGRATION - HEALTH & AID - EDUCATION - SPORT - CULTURE & MEDIA")

    # ---- UTC timeline (broad dayparts only, no invented clock times)
    cv.fill_rect(8, 964, 1008, 2, NAVY)
    cv.text(8, 970, 2, NAVY,
            "UTC: OVERNIGHT - KIM TRAIN, ALEUTIAN QUAKE | MORNING - "
            "GERMAN EVS, EU $120BN LOSSES")
    cv.text(8, 986, 2, NAVY,
            "AFTERNOON - SENATE, BITCOIN -13% | EVENING - GAZA FORCE, "
            "HORN APPEAL")
    cv.text_center(W // 2, 1006, 2, RED,
                   "ALL 47 STORIES REPORTED ON FRIDAY 4 DECEMBER 2026")
    return cv


# ---------------------------------------------------------------- PNG out
def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for yy in range(cv.h):
        raw.append(0)
        raw.extend(cv.px[yy * stride:(yy + 1) * stride])
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""news-image-20261128 - entry for @berkahmuse.

Draws a one-page newspaper front page summing up Saturday 28 November 2026
in world news, using only the Python standard library, and writes it to
/output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).

Deterministic by construction: fixed palette, fixed layout, a built-in 5x7
bitmap font, and a hand-rolled PNG encoder (zlib). Two runs write
byte-identical output. No network, no fonts on disk, no timestamps.

Stories (all reported on 28 Nov 2026, AP / Reuters / wire reports):
  1. Kunar, Afghanistan - blast beside a school kills 7 pupils, ~100 hurt
  2. Russia-Ukraine - record drone night, Moscow claims 1,246 downed
  3. Saudi Arabia - Houthi cruise missile over Riyadh intercepted
  4. Victoria, Australia - Liberals win landslide after 12 years of Labor
  5. Taiwan - local elections + nuclear referendum under Chinese pressure
  6. Kenya - cult leader Paul Mackenzie guilty over 123 Shakahola deaths
"""
import hashlib
import math
import os
import struct
import sys
import zlib

W, H = 1024, 1024
PAPER = (247, 243, 232)
INK = (20, 33, 61)
NAVY = (20, 33, 61)
RED = (180, 35, 24)
GOLD = (201, 162, 39)
WHITE = (255, 255, 255)
GREY = (96, 96, 96)

# --- 5x7 bitmap font (uppercase + digits + punctuation), all text is caps ---
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
    "g": (".....", ".####", "#...#", "#...#", ".####", "....#", ".###."),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": ("..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."),
    "j": ("...#.", ".....", "..##.", "...#.", "...#.", "#..#.", ".##.."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "####.", "#....", "#...."),
    "q": (".....", ".....", ".####", "#...#", ".####", "....#", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#...#", ".###."),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", ".####", "....#", ".###."),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.#.#", "#..##"),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "$": ("..#..", ".####", "#.#.#", ".###.", "..#.#", "####.", "..#.."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    ";": (".....", ".##..", ".....", ".##..", ".##..", ".#...", "....."),
    "[": (".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."),
    "]": (".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."),
    ":": (".....", "..#..", ".....", ".....", ".....", "..#..", "....."),
}

# --- canvas ---------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def hline(self, x, y, w, c, t=1):
        self.fill_rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill_rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        half = t // 2
        while True:
            self.fill_rect(x0 - half, y0 - half, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def ring(self, cx, cy, r, c, t=3):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            outer = dx
            inner = int(max(0, (r - t) * (r - t) - dy * dy) ** 0.5) if abs(dy) < r - t else 0
            self.fill_rect(cx - outer, cy + dy, outer - inner, 1, c)
            self.fill_rect(cx + inner, cy + dy, outer - inner + 1, 1, c)

    def triangle(self, p1, p2, p3, c):
        pts = sorted([p1, p2, p3], key=lambda p: p[1])
        (x1, y1), (x2, y2), (x3, y3) = pts
        def interp(xa, ya, xb, yb, y):
            return xa if yb == ya else xa + (xb - xa) * (y - ya) / (yb - ya)
        for y in range(y1, y3 + 1):
            if y < y2:
                xa = interp(x1, y1, x2, y2, y)
                xb = interp(x1, y1, x3, y3, y)
            else:
                xa = interp(x2, y2, x3, y3, y)
                xb = interp(x1, y1, x3, y3, y)
            if xa > xb:
                xa, xb = xb, xa
            self.fill_rect(int(xa), y, int(xb) - int(xa) + 1, 1, c)


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, c):
    for ch in s:
        g = FONT.get(ch, FONT["?"])
        for r, row in enumerate(g):
            for col, bit in enumerate(row):
                if bit == "#":
                    cv.fill_rect(x + col * scale, y + r * scale, scale, scale, c)
        x += 6 * scale


def draw_centered(cv, cx, y, s, scale, c):
    draw_text(cv, cx - text_w(s, scale) // 2, y, s, scale, c)


def wrap(text, max_chars):
    lines, cur = [], ""
    for word in text.split(" "):
        cand = word if not cur else cur + " " + word
        if len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# --- PNG encoder (stdlib only) --------------------------------------------
def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))

# --- pictograms (white, drawn inside a 64x64 icon box) --------------------
def icon_burst(cv, cx, cy):
    for k in range(8):
        ang = k * math.pi / 4
        x2 = cx + int(24 * math.cos(ang))
        y2 = cy + int(24 * math.sin(ang))
        cv.line(cx, cy, x2, y2, WHITE, 4)
    cv.circle(cx, cy, 7, WHITE)


def icon_drone(cv, cx, cy):
    cv.fill_rect(cx - 11, cy - 5, 22, 10, WHITE)
    for dx, dy in ((-24, -16), (24, -16), (-24, 16), (24, 16)):
        cv.line(cx, cy, cx + dx, cy + dy, WHITE, 3)
        cv.ring(cx + dx, cy + dy, 7, WHITE, 3)
    cv.circle(cx, cy, 3, NAVY)


def icon_missile(cv, cx, cy):
    cv.line(cx - 16, cy + 16, cx + 8, cy - 8, WHITE, 9)
    cv.triangle((cx + 8, cy - 8), (cx + 22, cy - 2), (cx + 14, cy - 20), WHITE)
    cv.triangle((cx - 16, cy + 16), (cx - 24, cy + 10), (cx - 10, cy + 24), WHITE)
    cv.triangle((cx - 18, cy + 18), (cx - 26, cy + 26), (cx - 10, cy + 26), GOLD)


def icon_ballot(cv, cx, cy):
    cv.fill_rect(cx - 15, cy - 22, 30, 16, WHITE)
    cv.line(cx - 10, cy - 14, cx - 4, cy - 8, NAVY, 3)
    cv.line(cx - 4, cy - 8, cx + 11, cy - 20, NAVY, 3)
    cv.fill_rect(cx - 18, cy - 2, 36, 22, WHITE)
    cv.fill_rect(cx - 18, cy - 2, 36, 3, NAVY)
    cv.fill_rect(cx - 6, cy - 2, 12, 3, NAVY)


def icon_vote(cv, cx, cy):
    cv.ring(cx, cy, 21, WHITE, 4)
    cv.line(cx - 12, cy, cx - 3, cy + 9, WHITE, 5)
    cv.line(cx - 3, cy + 9, cx + 13, cy - 11, WHITE, 5)


def icon_gavel(cv, cx, cy):
    cv.line(cx - 16, cy - 12, cx + 6, cy - 18, WHITE, 11)
    cv.line(cx - 4, cy - 6, cx + 14, cy + 16, WHITE, 6)
    cv.hline(cx - 18, cy + 20, 36, WHITE, 4)


STORIES = [
    dict(region="AFGHANISTAN", color=(180, 35, 24), icon=icon_burst,
         head=["BLAST BESIDE SCHOOL", "KILLS 7 PUPILS"],
         body="Explosion at a mining-explosives depot next to a middle school "
              "in Asadabad, Kunar, injures about 100 people."),
    dict(region="UKRAINE - RUSSIA", color=(29, 53, 87), icon=icon_drone,
         head=["RECORD DRONE NIGHT", "OVER RUSSIA"],
         body="Moscow says it shot down 1,246 Ukrainian drones overnight, a "
              "record claim; Kyiv offers a Black Sea ceasefire."),
    dict(region="SAUDI ARABIA", color=(15, 118, 110), icon=icon_missile,
         head=["MISSILE OVER RIYADH", "INTERCEPTED"],
         body="Saudi defences destroy a Houthi cruise missile aimed at the "
              "capital, the third attack in 72 hours."),
    dict(region="AUSTRALIA", color=(46, 125, 50), icon=icon_ballot,
         head=["VICTORIA TURNS BLUE", "AFTER 12 YEARS"],
         body="Liberals win a landslide in Victoria; Jess Wilson to become "
              "the state's first popularly elected woman premier."),
    dict(region="TAIWAN", color=(106, 63, 181), icon=icon_vote,
         head=["TAIWAN VOTES AS", "JETS CIRCLE"],
         body="Local elections in 22 cities and a nuclear referendum, as "
              "China sends warplanes and warships around the island."),
    dict(region="KENYA", color=(141, 90, 43), icon=icon_gavel,
         head=["CULT LEADER GUILTY", "OF 123 DEATHS"],
         body="A court in Mombasa convicts Paul Mackenzie over the "
              "Shakahola fasting deaths of 123 followers."),
]


def draw_panel(cv, x, y, st):
    pw, ph = 488, 232
    cv.fill_rect(x, y, pw, ph, WHITE)
    cv.hline(x, y, pw, st["color"], 5)
    cv.hline(x, y + ph - 2, pw, INK, 2)
    cv.vline(x, y, ph, INK, 2)
    cv.vline(x + pw - 2, y, ph, INK, 2)
    cv.hline(x, y, pw, INK, 2)
    cv.fill_rect(x + 14, y + 16, 64, 64, st["color"])
    st["icon"](cv, x + 14 + 32, y + 16 + 32)
    draw_text(cv, x + 92, y + 18, st["region"], 2, RED)
    for i, line in enumerate(st["head"]):
        draw_text(cv, x + 92, y + 42 + i * 24, line, 3, INK)
    for i, line in enumerate(wrap(st["body"], 38)):
        draw_text(cv, x + 14, y + 96 + i * 20, line, 2, (40, 40, 40))
    cv.fill_rect(x + 14, y + ph - 22, 10, 10, st["color"])
    draw_text(cv, x + 30, y + ph - 21, "28 NOV 2026", 1, GREY)


def build():
    cv = Canvas(W, H, PAPER)
    # masthead
    cv.fill_rect(0, 0, W, 148, NAVY)
    draw_centered(cv, W // 2, 26, "THE WORLD IN ONE DAY", 5, WHITE)
    draw_centered(cv, W // 2, 76, "SATURDAY, 28 NOVEMBER 2026", 3, GOLD)
    draw_centered(cv, W // 2, 114, "THE DAY'S NEWS, IN ONE PICTURE", 2, (200, 205, 220))
    cv.hline(0, 148, W, RED, 4)
    draw_centered(cv, W // 2, 168, "SIX STORIES THAT DEFINED THE DAY - FROM KABUL TO TAIPEI", 2, INK)
    # panels: 2 cols x 3 rows
    for i, st in enumerate(STORIES):
        px = 16 + (i % 2) * 504
        py = 196 + (i // 2) * 246
        draw_panel(cv, px, py, st)
    # footer
    cv.hline(16, 930, 992, INK, 2)
    draw_centered(cv, W // 2, 944, "MARKETS: S AND P 500 +1.6% - BRENT CRUDE $90.84 - STOCKS REBOUND AS AI FEARS EASE", 2, INK)
    draw_centered(cv, W // 2, 966, "ALSO: GAZA - ISRAEL ADMITS STRIKE THAT KILLED TWO MSF STAFF - SPAIN VOTES SUNDAY", 2, (60, 60, 60))
    draw_centered(cv, W // 2, 988, "GERMANY PASSES RECORD 556 BN EURO BUDGET - PERU HELICOPTER CRASH KILLS 8", 2, (60, 60, 60))
    draw_centered(cv, W // 2, 1010, "COMPILED FROM AP, REUTERS AND WIRE REPORTS - 28 NOVEMBER 2026", 1, GREY)
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    data = png_bytes(build())
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, sha256 %s)" % (path, len(data), hashlib.sha256(data).hexdigest()), file=sys.stderr)
    if len(data) > 1048576:
        print("picture cap: entry.png is over 1 MiB", file=sys.stderr)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""compose.py — draws the news-image-20261205 front page, v2 (local build only).

Saturday 5 December 2026, 29 verified stories: 3 leads + 12 cards + 14 briefs.
Sparser than v1 (38 stories) to match this edition's top format (29 stories /
13 drawn scenes). Strip labels raised to the 26px floor (numbers, UTC,
regions, masthead, section headers, sources line); card decks/briefs stay
small body text, as the format requires. Two cards (Doha, Zambia) are
text-only, so drawn scenes = 3 leads + 10 cards = 13.
Runs here on the build machine with Pillow; the graded entrypoint (main.py)
is a stdlib-only copier and never imports this file. Output is deterministic:
same bytes for the same inputs, no timestamps, no randomness.

Layout (1024x1024, cream broadsheet): navy masthead, huge Playfair date,
numbers strip, region bar + legend, UTC strip, 3 lead scenes, 12 cards
(10 with art, 2 text-only), dotted world map with numbered pins + 14 briefs,
boxed DATE CHECK footer.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "fonts")
OUT = os.path.join(HERE, "entry.png")

W, H = 1024, 1024
MARGIN = 28
JPEG_QUALITY = 45

# ------------------------------------------------------------------ palette
PAPER = (247, 243, 232)
INK = (18, 22, 30)
NAVY = (16, 32, 64)
NAVY2 = (24, 46, 90)
RED = (178, 34, 34)
RED_DK = (140, 24, 24)
GOLD = (198, 142, 32)
TEAL = (31, 120, 110)
GREY = (92, 88, 80)
GREY_LT = (226, 220, 205)
CARD_BG = (255, 252, 244)
MAP_LAND = (203, 196, 175)
MAP_SEA = (16, 32, 64)
MAP_PIN = (178, 34, 34)
WHITE = (255, 255, 255)
CREAM_LINE = (210, 202, 184)

REGION_COLOURS = {
    "ASIA-PACIFIC": (200, 120, 20),
    "MIDDLE EAST": (178, 34, 34),
    "EUROPE": (38, 84, 150),
    "N. AMERICA": (34, 122, 76),
    "LATIN AMERICA": (150, 90, 140),
    "AFRICA": (196, 110, 30),
    "GLOBAL": (96, 96, 96),
}

TAG_FILL = {
    "CONFIRMED": (34, 122, 76),
    "CLAIM": (178, 34, 34),
    "FORECAST": (96, 96, 96),
}


# -------------------------------------------------------------------- fonts
def load_font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def pf_black(size):
    return load_font("PlayfairDisplay-Black.ttf", size)


def pf_bold(size):
    return load_font("PlayfairDisplay-Bold.ttf", size)


def an(size, bold=True):
    return load_font("archivo-narrow-v35-latin-700.ttf" if bold else
                     "archivo-narrow-v35-latin-600.ttf", size)


def nr(size, bold=True):
    return load_font("Newsreader-SemiBold.ttf" if bold else
                     "Newsreader-Regular.ttf", size)


# -------------------------------------------------------------- text helpers
def measure(draw, s, f):
    return draw.textlength(s, font=f)


def fit_playfair(draw, s, start, max_w):
    """Largest Playfair Black size <= start at which s fits max_w."""
    size = start
    while size > 20:
        f = pf_black(size)
        if draw.textlength(s, font=f) <= max_w:
            return f
        size -= 1
    return pf_black(20)


def wrap_text(draw, s, f, max_w):
    """Greedy word wrap; returns a list of lines."""
    words = s.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=f) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_lines(draw, x, y, s, f, max_w, fill, leading=None, max_lines=None):
    lines = wrap_text(draw, s, f, max_w)
    if max_lines:
        lines = lines[:max_lines]
    lh = leading or int(f.size * 1.12)
    for ln in lines:
        draw.text((x, y), ln, font=f, fill=fill)
        y += lh
    return y


def tracked_width(draw, s, f, tracking=0.05):
    step = int(f.size * tracking)
    return sum(draw.textlength(ch, font=f) + step for ch in s) - step


def draw_tracked(draw, x, y, s, f, fill, tracking=0.05):
    """Draw all-caps text with letter tracking (em fraction)."""
    step = int(f.size * tracking)
    cx = x
    for ch in s:
        draw.text((cx, y), ch, font=f, fill=fill)
        cx += draw.textlength(ch, font=f) + step
    return cx


# --------------------------------------------------------------------- data
DATE_LINE = "Saturday 5 December 2026"

NUMBERS = [
    ("26", "FUJIAN DEAD"),
    ("8", "HOSTAGES"),
    ("62", "PAPUA DEAD"),
    ("5", "SAROV DEAD"),
    ("7,297", "S&P 500"),
    ("\u22122.37%", "NASDAQ"),
]

# Region counts recomputed for the 29 kept stories; they MUST sum to 29.
# AP 7 (1,2,8,15,31,32,36) ME 4 (4,7,17,18) EU 7 (5,6,14,16,21,22,23)
# NA 5 (3,19,26,27,35) LA 1 (30) AF 4 (9,10,11,13) GL 1 (12).
REGIONS = [
    ("ASIA-PACIFIC", 7), ("MIDDLE EAST", 4), ("EUROPE", 7),
    ("N. AMERICA", 5), ("LATIN AMERICA", 1), ("AFRICA", 4),
    ("GLOBAL", 1),
]

# UTC times are approximate reporting times (UN brief 21:00 UTC is exact).
UTC_STRIP = [
    ("02:30", "Fujian"),
    ("08:00", "Gambia"),
    ("12:30", "Chelsea"),
    ("14:00", "Doha"),
    ("19:00", "Hasan"),
    ("21:00", "UN News"),
]

# Leads: (num, kicker, art_key, headline, deck, tag, source)
# Decks are ONE line each (v1 decks wrapped to 2 lines and collided with
# the source line at the foot of every lead).
LEADS = [
    (1, "REKO DIQ \u00b7 PAKISTAN", "mine",
     "Hostages die at Reko Diq",
     "8 hostages killed; all 7 gunmen dead.",
     "CONFIRMED", "REUTERS \u00b7 AP"),
    (2, "FUJIAN \u00b7 CHINA", "tunnel",
     "Tunnel fire kills 26",
     "A truck fire kills 26 trapped in tunnel.",
     "CONFIRMED", "CCTV \u00b7 AFP"),
    (3, "FORT HOOD \u00b7 USA", "flag",
     "Hasan executed",
     "First US military execution in decades.",
     "CONFIRMED", "AP \u00b7 BBC"),
]

# Cards: (num, kicker, art_key, headline, deck, tag, source)
# art_key None = text-only card (no drawn scene): Doha and Zambia.
# 13 drawn scenes = 3 leads + 10 art cards, matching the edition's top format.
CARDS = [
    (4, "STRAIT OF HORMUZ", "jet",
     "F-16 down near Hormuz",
     "Jet down; pilot safe. Iran: friendly fire.",
     "CONFIRMED", "ABC \u00b7 AP"),
    (5, "KYIV \u00b7 UKRAINE", "kyiv",
     "Russia hits Kyiv again",
     "2 killed Fri.; 18 dead in Kyiv since 1 Dec.",
     "CONFIRMED", "REUTERS \u00b7 UN"),
    (6, "SAROV \u00b7 RUSSIA", "sarov",
     "Blast kills 5 at Sarov",
     "Blast at a nuclear-weapons centre.",
     "CONFIRMED", "REUTERS \u00b7 OFFICIALS"),
    (7, "DOHA \u00b7 MI6", None,
     "MI6 chief warns on AI",
     "Cyber disruption ahead. 600k+ Russians killed; 1.6m casualties.",
     "CLAIM", "DOHA FORUM"),
    (8, "SPACE \u00b7 CHINA", "asteroid",
     "Asteroid sampled",
     "Tianwen-2 samples Kamo\u2018oalewa; due 2027.",
     "CONFIRMED", "CNSA"),
    (9, "BANJUL \u00b7 GAMBIA", "ballot",
     "Gambians vote",
     "Marbles in drums; Barrow seeks 3rd term.",
     "CONFIRMED", "AP"),
    (10, "SOUTH KIVU \u00b7 DR CONGO", "congo",
     "Violence in Congo",
     "Families flee to Burundi; 54,000 in camps.",
     "CONFIRMED", "UNICEF \u00b7 UN"),
    (11, "TUNISIA \u00b7 MIGRANTS", "boat",
     "Migrants die off Tunisia",
     "At least 23 dead, incl. 4 children.",
     "CONFIRMED", "HORIZON"),
    (12, "MARKETS \u00b7 GLOBAL", "markets",
     "Stocks slide on AI fears",
     "S&P \u22121.47%; Nikkei \u22122.70%; Bitcoin <$41k.",
     "CONFIRMED", "REUTERS \u00b7 HORIZON"),
    (13, "ZAMBIA \u00b7 HEALTH", None,
     "$40 HIV drug in Zambia",
     "Lenacapavir ~100% effective; $40 a year.",
     "CONFIRMED", "GLOBAL FUND"),
    (14, "LONDON \u00b7 FOOTBALL", "football",
     "Chelsea rout Liverpool",
     "3\u20130 at the Bridge; United win 3\u20131.",
     "CONFIRMED", "BBC \u00b7 ONEFOOTBALL"),
    (15, "SYDNEY \u00b7 BONDI", "bondi",
     "Bondi glows with lights",
     "6,200 lights mark a year since the attack.",
     "CONFIRMED", "WAVERLEY COUNCIL"),
]

# Briefs: (num, place, text, source) — one short line each.
# v2 keeps 14 (16,17,18,19,21,22,23,26,27,30,31,32,35,36).
# CUT from v1: 20 Belgian coalition talks, 24 Bolton jailed, 25 Waltz press
# secretary, 28 Havana leaflets, 29 OECD Argentina forecast, 33 Perth
# bushfire (overlaps 32 heatwave), 34 Hemsworth event charge,
# 37 nuclear-ban treaty review, 38 WEF chair offer to Lagarde.
BRIEFS = [
    (16, "ZAPORIZHZHIA", "Strikes kill 3; drone by tree wounds 5", "KYIV POST"),
    (17, "BEIRUT", "Hezbollah opens campaign vs government", "REUTERS"),
    (18, "RIYADH", "Saudi hits back at Houthis", "OPEN CHRONICLE"),
    (19, "WASHINGTON", "Leaders fear no exit plan in US\u2013Iran war", "AP"),
    (21, "PARIS \u00b7 LONDON", "Kremlin fake call denounced", "HORIZON"),
    (22, "EUROPE", "40 states pledge shadow-fleet action", "NEWNWS"),
    (23, "DUBLIN", "Ireland women seal 2027 World Cup place", "BBC"),
    (26, "WASHINGTON", "US jobs \u22126,000; jobless rate falls to 4.0%", "BLS"),
    (27, "WASHINGTON", "Nvidia delays 10-Q; Huang evasive", "NEWS OBS."),
    (30, "LATIN AMERICA", "Cadmium in cacao may cost $4.5bn", "FAO"),
    (31, "JAYAPURA", "Papua unrest toll reaches 62", "POLICE \u00b7 AP"),
    (32, "SYDNEY", "Heatwave: 39\u00b0C, suburbs past 40\u00b0C", "BOM"),
    (35, "SAN FRANCISCO", "Cognition raises $3bn at $78bn", "NEWS OBS."),
    (36, "HANGZHOU", "Alibaba ships open Qwen4-35B", "NEWS OBS."),
]

DATE_CHECK = (
    "DATE CHECK \u2014 Left out: Spain vote (29 Nov) \u00b7 Ethiopia charter "
    "(3 Dec) \u00b7 Gaza floods (4 Dec). Not yet: Waltz 1 Jan \u00b7 Lagarde "
    "~Mar 2027 \u00b7 Tianwen-2 2027."
)

SOURCES_LINE = (
    "SOURCES: REUTERS \u00b7 AP \u00b7 AFP \u00b7 BBC \u00b7 UN \u00b7 BLS "
    "\u00b7 CNSA \u00b7 HORIZON"
)


# ------------------------------------------------------------------- scenes
# Every scene is flat vector shapes drawn in code — no photos, no faces,
# no hands, no detailed figures. Each painter gets (draw, x, y, w, h)
# and stays inside its box.

def night_skyline(draw, x, y, w, h, base, tops, lit):
    """Dark blocks with lit windows; tops are fractions of h."""
    draw.rectangle([x, y, x + w, y + h], fill=base)
    n = len(tops)
    bw = w / n
    for i, tf in enumerate(tops):
        t = max(4, int(h * tf))
        bx = x + i * bw
        draw.rectangle([bx + 1, y + h - t, bx + bw - 1, y + h], fill=INK)
        for wy in range(int(y + h - t + 3), int(y + h - 3), 7):
            for wx in range(int(bx + 3), int(bx + bw - 2), 6):
                if (wx * 7 + wy * 13) % 5 < 2:
                    draw.rectangle([wx, wy, wx + 2, wy + 2], fill=lit)


def paint_mine(draw, x, y, w, h):
    # Desert mine camp: headframe tower, tents, mountains. No people.
    draw.rectangle([x, y, x + w, y + h], fill=(214, 196, 150))
    draw.polygon([(x, y + h * 0.55), (x + w * 0.3, y + h * 0.2),
                  (x + w * 0.55, y + h * 0.55)], fill=(150, 120, 90))
    draw.polygon([(x + w * 0.55, y + h * 0.55), (x + w * 0.85, y + h * 0.3),
                  (x + w, y + h * 0.55)], fill=(130, 105, 80))
    draw.rectangle([x, y + h * 0.55, x + w, y + h], fill=(190, 160, 120))
    hx, hy = x + w * 0.5, y + h * 0.55
    draw.line([hx - 8, hy, hx - 4, y + 4], fill=INK, width=2)
    draw.line([hx + 8, hy, hx + 4, y + 4], fill=INK, width=2)
    draw.line([hx - 4, y + 4, hx + 4, y + 4], fill=INK, width=2)
    draw.ellipse([hx - 5, y + 2, hx + 5, y + 12], fill=INK)
    for tx in (0.16, 0.82):
        cx = x + w * tx
        draw.polygon([(cx - 12, y + h * 0.82), (cx, y + h * 0.62),
                      (cx + 12, y + h * 0.82)], fill=(240, 232, 214),
                     outline=(120, 100, 80))
    draw.rectangle([x, y + h - 4, x + w, y + h], fill=(120, 95, 70))


def paint_tunnel(draw, x, y, w, h):
    # Tunnel mouth, road, truck silhouette, flame. No people.
    draw.rectangle([x, y, x + w, y + h], fill=(200, 195, 180))
    ax, ay = x + w * 0.5, y + h * 0.8
    draw.rectangle([ax - 24, ay - 16, ax + 24, ay + 4], fill=(40, 36, 32))
    draw.pieslice([ax - 24, ay - 36, ax + 24, ay + 4], 180, 360,
                  fill=(40, 36, 32))
    draw.rectangle([x, y + h - 6, x + w, y + h], fill=(60, 55, 50))
    draw.line([x + w * 0.5, y + h - 6, x + w * 0.5, y + h], fill=(240, 200, 60),
              width=2)
    tx, ty = x + w * 0.5, y + h * 0.62
    draw.rectangle([tx - 14, ty - 5, tx + 14, ty + 3], fill=(150, 40, 40))
    draw.rectangle([tx + 14, ty - 2, tx + 22, ty + 3], fill=(200, 200, 200))
    for wx in (tx - 9, tx + 7, tx + 18):
        draw.ellipse([wx - 2, ty + 2, wx + 2, ty + 6], fill=INK)
    draw.polygon([(tx - 3, ty - 6), (tx, ty - 14), (tx + 3, ty - 6)],
                 fill=(240, 120, 30))


def paint_flag(draw, x, y, w, h):
    # Flag at half-mast at dusk, distant fence posts. No people, no faces.
    draw.rectangle([x, y, x + w, y + h], fill=(52, 66, 96))
    draw.rectangle([x, y + h * 0.7, x + w, y + h], fill=(60, 70, 60))
    px = x + w * 0.5
    draw.rectangle([px - 1, y + 2, px + 1, y + h * 0.72], fill=(200, 200, 200))
    draw.ellipse([px - 3, y, px + 3, y + 5], fill=(250, 210, 110))
    fx, fy = px + 2, y + h * 0.18
    fw, fh = w * 0.34, h * 0.30
    for i in range(7):
        c = (178, 34, 34) if i % 2 == 0 else WHITE
        draw.rectangle([fx, fy + i * fh / 7, fx + fw, fy + (i + 1) * fh / 7],
                       fill=c)
    draw.rectangle([fx, fy, fx + fw * 0.4, fy + fh * 0.55], fill=(24, 40, 84))
    for r in range(3):
        for c in range(3):
            draw.ellipse([fx + 3 + c * 7, fy + 3 + r * 6,
                          fx + 5 + c * 7, fy + 5 + r * 6], fill=WHITE)


def paint_jet(draw, x, y, w, h):
    # Sea, jet silhouette, parachute arc, rescue boat. No people.
    draw.rectangle([x, y, x + w, y + h], fill=(120, 170, 200))
    draw.rectangle([x, y + h * 0.55, x + w, y + h], fill=(52, 96, 128))
    jx, jy = x + w * 0.55, y + h * 0.3
    draw.polygon([(jx - 22, jy), (jx + 10, jy - 5), (jx + 22, jy),
                  (jx + 10, jy + 5)], fill=(60, 60, 66))
    draw.polygon([(jx - 6, jy - 4), (jx + 2, jy - 12), (jx + 8, jy - 4)],
                 fill=(60, 60, 66))
    draw.line([jx - 22, jy + 2, jx - 30, jy + 10], fill=(200, 200, 200),
              width=1)
    px, py = x + w * 0.25, y + h * 0.25
    draw.pieslice([px - 12, py - 12, px + 12, py + 4], 180, 360,
                  fill=(240, 120, 30))
    draw.line([px - 12, py, px - 4, py + 12], fill=(240, 120, 30), width=1)
    draw.line([px + 12, py, px + 4, py + 12], fill=(240, 120, 30), width=1)
    bx, by = x + w * 0.72, y + h * 0.72
    draw.rectangle([bx - 16, by, bx + 16, by + 7], fill=(178, 34, 34))
    draw.rectangle([bx - 4, by - 7, bx + 6, by], fill=WHITE)
    for i in range(5):
        wx = x + 4 + i * (w - 8) / 4
        draw.arc([wx - 8, y + h * 0.85, wx + 8, y + h * 0.98], 0, 180,
                 fill=(200, 220, 230))


def paint_kyiv(draw, x, y, w, h):
    # Night skyline, drone streaks, red bar. No people.
    draw.rectangle([x, y, x + w, y + h], fill=(18, 26, 48))
    night_skyline(draw, x, y + h * 0.30, w, h * 0.55, (18, 26, 48),
                  [0.7, 0.9, 0.6, 0.8, 0.7], (250, 200, 90))
    for sx, sy in [(0.2, 0.15), (0.55, 0.05), (0.8, 0.22)]:
        mx, my = x + w * sx, y + h * sy
        draw.line([mx, my, mx + 12, my + 7], fill=(240, 120, 30), width=2)
        draw.ellipse([mx - 2, my - 2, mx + 2, my + 2], fill=(250, 210, 110))
    draw.rectangle([x, y + h - 12, x + w, y + h], fill=RED)


def paint_sarov(draw, x, y, w, h):
    # Research block, blast star, smoke columns. No people.
    draw.rectangle([x, y, x + w, y + h], fill=(214, 222, 236))
    bx, by = x + w * 0.5, y + h * 0.62
    draw.rectangle([bx - 26, by - h * 0.35, bx + 26, by + h * 0.2],
                   fill=(120, 125, 135))
    for i in range(4):
        wx = bx - 20 + i * 11
        draw.rectangle([wx, by - h * 0.28, wx + 6, by - h * 0.12],
                       fill=(250, 210, 110))
    draw.rectangle([bx - 30, by + h * 0.2, bx + 30, by + h * 0.28],
                   fill=(90, 95, 105))
    cx, cy = x + w * 0.5, y + h * 0.3
    for dx, dy in [(0, -9), (7, -7), (9, 0), (7, 7), (0, 9), (-7, 7),
                   (-9, 0), (-7, -7)]:
        draw.line([cx, cy, cx + dx, cy + dy], fill=(240, 120, 30), width=2)
    draw.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(250, 210, 110))
    for sx, sy in [(0.2, 0.25), (0.8, 0.2)]:
        px, py = x + w * sx, y + h * sy
        draw.ellipse([px - 6, py - 5, px + 6, py + 5], fill=(150, 140, 125))


def paint_doha(draw, x, y, w, h):
    # Doha skyline, a gold disc, a small flag on a pole. No faces.
    draw.rectangle([x, y, x + w, y + h], fill=(36, 52, 96))
    night_skyline(draw, x, y + h * 0.45, w, h * 0.55, (36, 52, 96),
                  [0.6, 0.9, 0.5, 0.75, 0.65, 0.8], (250, 210, 110))
    cx, cy = x + w * 0.5, y + h * 0.28
    draw.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(250, 210, 110))
    px = x + w * 0.82
    draw.rectangle([px - 1, y + h * 0.15, px + 1, y + h * 0.5],
                   fill=(200, 200, 200))
    draw.polygon([(px + 1, y + h * 0.15), (px + 14, y + h * 0.22),
                  (px + 1, y + h * 0.29)], fill=(178, 34, 34))


def paint_asteroid(draw, x, y, w, h):
    # Black space, grey asteroid, probe with sampling arm, stars.
    draw.rectangle([x, y, x + w, y + h], fill=(10, 12, 24))
    for i, (sx, sy) in enumerate([(0.15, 0.2), (0.85, 0.15), (0.7, 0.7),
                                  (0.3, 0.75), (0.9, 0.5), (0.1, 0.55)]):
        px, py = x + w * sx, y + h * sy
        draw.ellipse([px - 1, py - 1, px + 1, py + 1], fill=WHITE)
    ax, ay = x + w * 0.42, y + h * 0.55
    draw.polygon([(ax - 22, ay - 6), (ax - 10, ay - 16), (ax + 12, ay - 12),
                  (ax + 22, ay + 2), (ax + 8, ay + 14), (ax - 14, ay + 12)],
                 fill=(150, 145, 135))
    draw.ellipse([ax - 6, ay - 4, ax + 2, ay + 4], fill=(110, 105, 95))
    px, py = x + w * 0.78, y + h * 0.3
    draw.rectangle([px - 8, py - 5, px + 8, py + 5], fill=(200, 200, 200))
    draw.rectangle([px - 14, py - 2, px - 8, py + 2], fill=(38, 84, 150))
    draw.rectangle([px + 8, py - 2, px + 14, py + 2], fill=(38, 84, 150))
    draw.line([px - 6, py + 5, ax + 14, ay - 8], fill=(200, 200, 200),
              width=1)
    draw.ellipse([ax + 12, ay - 10, ax + 16, ay - 6], fill=(250, 210, 110))


def paint_ballot(draw, x, y, w, h):
    # Ballot box + marble drum; flag stripes along the bottom edge.
    draw.rectangle([x, y, x + w, y + h], fill=(232, 228, 200))
    bx, by = x + w * 0.5, y + h * 0.55
    draw.rectangle([bx - 20, by - 4, bx + 20, by + 12], fill=(38, 84, 150))
    draw.rectangle([bx - 9, by - 16, bx + 9, by - 4], fill=WHITE,
                   outline=INK, width=1)
    draw.line([bx - 9, by - 10, bx + 9, by - 10], fill=INK, width=1)
    dx, dy = x + w * 0.78, y + h * 0.3
    draw.ellipse([dx - 9, dy - 9, dx + 9, dy + 9], fill=(200, 200, 200),
                 outline=INK, width=1)
    draw.ellipse([dx - 3, dy - 3, dx + 3, dy + 3], fill=RED)
    for i, c in enumerate([(34, 122, 76), (178, 34, 34), (38, 84, 150)]):
        draw.rectangle([x + 6, y + h - 12 + i * 4, x + w - 6,
                        y + h - 9 + i * 4], fill=c)


def paint_congo(draw, x, y, w, h):
    # Hills, tents, a column of small distant figures (backs, abstract).
    draw.rectangle([x, y, x + w, y + h], fill=(222, 232, 214))
    draw.polygon([(x, y + h * 0.5), (x + w * 0.4, y + h * 0.2),
                  (x + w * 0.7, y + h * 0.5)], fill=(140, 160, 120))
    draw.rectangle([x, y + h * 0.5, x + w, y + h], fill=(190, 200, 160))
    for tx in (0.22, 0.5, 0.78):
        cx = x + w * tx
        draw.polygon([(cx - 11, y + h * 0.78), (cx, y + h * 0.6),
                      (cx + 11, y + h * 0.78)], fill=WHITE,
                     outline=(34, 122, 76))
    for i in range(4):
        fx = x + w * (0.2 + i * 0.2)
        fy = y + h * 0.88
        draw.ellipse([fx - 2, fy - 7, fx + 2, fy - 3], fill=INK)
        draw.rectangle([fx - 2, fy - 3, fx + 2, fy + 2], fill=INK)
    draw.rectangle([x, y + h - 4, x + w, y + h], fill=(120, 100, 80))


def paint_boat(draw, x, y, w, h):
    # Sea, small boat, waves, life-ring. No people.
    draw.rectangle([x, y, x + w, y + h], fill=(120, 170, 200))
    draw.rectangle([x, y + h * 0.45, x + w, y + h], fill=(52, 96, 128))
    bx, by = x + w * 0.5, y + h * 0.55
    draw.polygon([(bx - 22, by), (bx + 22, by), (bx + 16, by + 8),
                  (bx - 16, by + 8)], fill=(120, 70, 50))
    draw.line([bx, by, bx, by - 12], fill=INK, width=1)
    draw.polygon([(bx, by - 12), (bx + 12, by - 2), (bx, by - 2)],
                 fill=(240, 232, 214))
    for i in range(4):
        wx = x + 6 + i * (w - 12) / 3
        draw.arc([wx - 9, y + h * 0.8, wx + 9, y + h * 0.95], 0, 180,
                 fill=(200, 220, 230))
    rx, ry = x + w * 0.82, y + h * 0.78
    draw.ellipse([rx - 7, ry - 7, rx + 7, ry + 7], fill=(240, 120, 30))
    draw.ellipse([rx - 3, ry - 3, rx + 3, ry + 3], fill=(52, 96, 128))


def paint_markets(draw, x, y, w, h):
    # Falling bars + down arrow, on pale paper.
    draw.rectangle([x, y, x + w, y + h], fill=(232, 228, 216))
    vals = [0.9, 0.75, 0.8, 0.55, 0.4]
    bw = (w - 16) / len(vals)
    for i, vf in enumerate(vals):
        bh = max(3, (h - 18) * vf)
        bx = x + 8 + i * bw
        draw.rectangle([bx + 2, y + h - 14 - bh, bx + bw - 2, y + h - 14],
                       fill=(178, 34, 34) if vf <= 0.55 else (38, 84, 150))
    draw.line([x + 10, y + 8, x + w - 10, y + h - 14], fill=RED, width=2)
    draw.polygon([(x + w - 10, y + h - 14), (x + w - 20, y + h - 15),
                  (x + w - 11, y + h - 5)], fill=RED)
    draw.rectangle([x, y + h - 12, x + w, y + h], fill=NAVY)


def paint_vial(draw, x, y, w, h):
    # Vial with liquid + cross; pale green paper.
    draw.rectangle([x, y, x + w, y + h], fill=(214, 228, 214))
    vx, vy = x + w * 0.5, y + h * 0.52
    draw.rectangle([vx - 9, vy - 12, vx + 9, vy + 12], fill=WHITE,
                   outline=INK, width=1)
    draw.rectangle([vx - 9, vy + 2, vx + 9, vy + 12], fill=(31, 120, 110))
    draw.rectangle([vx - 6, vy - 16, vx + 6, vy - 12], fill=INK)
    cx, cy = x + w * 0.8, y + h * 0.25
    draw.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=WHITE, outline=RED,
                 width=1)
    draw.rectangle([cx - 1, cy - 4, cx + 1, cy + 4], fill=RED)
    draw.rectangle([cx - 4, cy - 1, cx + 4, cy + 1], fill=RED)


def paint_football(draw, x, y, w, h):
    # Pitch stripes, goal, ball. No players.
    draw.rectangle([x, y, x + w, y + h], fill=(52, 140, 80))
    for i in range(4):
        if i % 2 == 0:
            draw.rectangle([x + i * w / 4, y, x + (i + 1) * w / 4, y + h],
                           fill=(62, 155, 90))
    draw.line([x, y + h * 0.5, x + w, y + h * 0.5], fill=WHITE, width=1)
    draw.ellipse([x + w * 0.5 - 10, y + h * 0.5 - 10, x + w * 0.5 + 10,
                  y + h * 0.5 + 10], outline=WHITE, width=1)
    gx, gy = x + w * 0.5, y + h * 0.28
    draw.line([gx - 18, gy, gx + 18, gy], fill=WHITE, width=2)
    draw.line([gx - 18, gy, gx - 18, gy + 10], fill=WHITE, width=2)
    draw.line([gx + 18, gy, gx + 18, gy + 10], fill=WHITE, width=2)
    bx, by = x + w * 0.68, y + h * 0.68
    draw.ellipse([bx - 6, by - 6, bx + 6, by + 6], fill=WHITE, outline=INK,
                 width=1)
    draw.ellipse([bx - 2, by - 2, bx + 2, by + 2], fill=INK)


def paint_bondi(draw, x, y, w, h):
    # Night beach: row of small glowing clay-pot lights, waves.
    draw.rectangle([x, y, x + w, y + h], fill=(18, 26, 48))
    draw.rectangle([x, y + h * 0.55, x + w, y + h], fill=(40, 60, 90))
    for i in range(12):
        lx = x + 6 + i * (w - 12) / 11
        ly = y + h * (0.62 + (i % 3) * 0.08)
        draw.ellipse([lx - 3, ly - 3, lx + 3, ly + 3], fill=(250, 210, 110))
        draw.ellipse([lx - 1, ly - 1, lx + 1, ly + 1], fill=(255, 240, 180))
    for i in range(3):
        wx = x + 4 + i * (w - 8) / 2
        draw.arc([wx - 10, y + h * 0.85, wx + 10, y + h * 0.98], 0, 180,
                 fill=(200, 220, 230))
    draw.ellipse([x + w * 0.8, y + h * 0.12, x + w * 0.8 + 8,
                  y + h * 0.12 + 8], fill=(240, 232, 214))


LEAD_PAINT = {"mine": paint_mine, "tunnel": paint_tunnel, "flag": paint_flag}
CARD_PAINT = {
    "jet": paint_jet, "kyiv": paint_kyiv, "sarov": paint_sarov,
    "doha": paint_doha, "asteroid": paint_asteroid, "ballot": paint_ballot,
    "congo": paint_congo, "boat": paint_boat, "markets": paint_markets,
    "vial": paint_vial, "football": paint_football, "bondi": paint_bondi,
}


# --------------------------------------------------------------------- map
# Coarse land grid, 48 cols x 20 rows (7.5 deg per cell, lat 90..-60).
# Rows are (start_col, end_col) inclusive ranges of land cells, drawn
# from a plain world outline: Americas cols 1-19, Europe/Africa 22-30,
# Asia/Oceania 30-46.
LAND = {
    0: [(17, 21), (26, 27)],
    1: [(8, 16), (17, 22), (25, 28), (30, 47)],
    2: [(1, 5), (6, 16), (17, 21), (24, 28), (29, 47)],
    3: [(1, 5), (6, 17), (21, 21), (24, 28), (29, 47)],
    4: [(6, 17), (23, 31), (32, 47)],
    5: [(7, 16), (22, 29), (30, 44)],
    6: [(7, 15), (22, 29), (30, 36), (37, 44)],
    7: [(8, 14), (22, 28), (30, 36), (37, 43)],
    8: [(8, 11), (22, 28), (30, 33), (35, 38), (39, 42)],
    9: [(9, 11), (22, 29), (35, 37), (38, 42)],
    10: [(10, 11), (22, 30), (39, 42)],
    11: [(14, 17), (23, 30), (38, 45)],
    12: [(14, 18), (24, 30), (39, 44)],
    13: [(15, 19), (25, 30), (41, 43)],
    14: [(15, 19), (25, 29), (40, 44)],
    15: [(16, 19), (26, 29), (40, 44)],
    16: [(17, 19), (26, 28), (40, 43), (46, 46)],
    17: [(17, 18), (46, 46)],
    18: [(17, 18)],
    19: [(17, 17)],
}

# Pins: (story_num, lon, lat, dx, dy) — dx/dy fan the badge off the point.
PINS = [
    (1, 65.1, 29.0, 14, -12),      # Reko Diq
    (2, 118.0, 26.0, 18, 10),      # Fujian
    (3, -97.8, 31.1, -14, 10),     # Fort Hood
    (4, 56.5, 26.6, -28, 14),     # Hormuz
    (5, 30.5, 50.45, -14, -12),    # Kyiv
    (6, 43.3, 54.9, 16, -10),      # Sarov
    (7, 51.5, 25.3, 18, 18),       # Doha
    (8, 116.4, 39.9, -16, -12),    # Beijing / CNSA
    (9, -16.6, 13.5, -16, 12),     # Banjul
    (10, 29.2, -2.5, -16, 14),     # South Kivu
    (11, 10.5, 37.0, 30, 10),      # Tunisia coast
    (12, -74.0, 40.7, 14, -12),    # New York markets
    (13, 28.3, -15.4, 26, 10),    # Lusaka
    (14, -0.1, 51.5, -16, 12),     # London
    (15, 151.3, -33.9, 16, 14),   # Bondi
]


def lonlat_to_xy(x0, y0, w, h, lon, lat):
    return (x0 + (lon + 180) / 360 * w, y0 + (90 - lat) / 180 * h)


def paint_map(draw, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=MAP_SEA,
                   outline=CREAM_LINE, width=1)
    for r, ranges in LAND.items():
        for c0, c1 in ranges:
            for c in range(c0, c1 + 1):
                cx = x + (c + 0.5) * 7.5 / 360 * w
                cy = y + (r + 0.5) * 7.5 / 180 * h
                draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=MAP_LAND)
    badges = []
    for num, lon, lat, dx, dy in PINS:
        px, py = lonlat_to_xy(x, y, w, h, lon, lat)
        bx, by = px + dx, py + dy
        draw.ellipse([px - 2, py - 2, px + 2, py + 2], fill=MAP_PIN)
        if dx or dy:
            draw.line([px, py, bx, by], fill=MAP_PIN, width=1)
        draw.ellipse([bx - 8, by - 8, bx + 8, by + 8], fill=MAP_PIN,
                     outline=WHITE, width=1)
        f = an(11)
        s = str(num)
        tw = draw.textlength(s, font=f)
        draw.text((bx - tw / 2, by - 7), s, font=f, fill=WHITE)
        badges.append((num, bx, by))
    return badges


def pin_min_separation(badges):
    """Smallest centre-to-centre distance between pin badges (px)."""
    worst = (None, None, 999.0)
    for i in range(len(badges)):
        for j in range(i + 1, len(badges)):
            d = ((badges[i][1] - badges[j][1]) ** 2 +
                 (badges[i][2] - badges[j][2]) ** 2) ** 0.5
            if d < worst[2]:
                worst = (badges[i][0], badges[j][0], d)
    return worst


# ------------------------------------------------------------------ layout
LEAD_ART_H = 34
CARD_ART_H = 22
LEAD_H = 200
CARD_H = 142


def paint_masthead(draw, y):
    draw.rectangle([0, y, W, y + 32], fill=NAVY)
    f = an(26)
    draw.text((MARGIN, y + 3), "THE WORLD IN ONE DAY", font=f, fill=WHITE)
    f2 = an(26, bold=False)
    s = "29 STORIES \u00b7 7 REGIONS \u00b7 SAT 5 DEC 2026"
    tw = draw.textlength(s, font=f2)
    draw.text((W - MARGIN - tw, y + 3), s, font=f2, fill=(200, 210, 230))
    return y + 32


def paint_date(draw, y):
    f = fit_playfair(draw, DATE_LINE, 88, W - 2 * MARGIN)
    tw = draw.textlength(DATE_LINE, font=f)
    draw.text(((W - tw) / 2, y), DATE_LINE, font=f, fill=INK)
    draw.line([MARGIN, y + f.size + 6, W - MARGIN, y + f.size + 6],
              fill=INK, width=2)
    return y + f.size + 6


def paint_numbers(draw, y):
    cell = (W - 2 * MARGIN) / len(NUMBERS)
    f_fig, f_lab = an(30), an(26)
    top = y
    for i, (fig, lab) in enumerate(NUMBERS):
        cx = MARGIN + i * cell
        tw = draw.textlength(fig, font=f_fig)
        draw.text((cx + (cell - tw) / 2, top), fig, font=f_fig,
                  fill=RED_DK if i in (0, 1, 2, 3) else INK)
        lw = tracked_width(draw, lab, f_lab, 0.04)
        draw_tracked(draw, cx + (cell - lw) / 2, top + 32, lab, f_lab, RED,
                     0.04)
        if i:
            draw.line([cx, top + 4, cx, top + 52], fill=CREAM_LINE, width=1)
    draw.line([MARGIN, top + 62, W - MARGIN, top + 62], fill=INK, width=1)
    return top + 66


def paint_regions(draw, y):
    """Proportional colour bar (counts at 26px) + one legend line (26px)."""
    total = sum(c for _, c in REGIONS)
    avail = W - 2 * MARGIN
    x = MARGIN
    f_c = an(26)
    for name, c in REGIONS:
        wseg = avail * c / total
        draw.rectangle([x, y, x + wseg - 1, y + 30], fill=REGION_COLOURS[name])
        s = str(c)
        tw = draw.textlength(s, font=f_c)
        draw.text((x + (wseg - tw) / 2, y + 2), s, font=f_c, fill=WHITE)
        x += wseg
    # Legend: region names in their bar colours, 26px, one line.
    # Segments are (text, fill); separators are a middot + one space.
    f_n = an(26, bold=False)
    segs = []
    for i, (name, c) in enumerate(REGIONS):
        if i:
            segs.append(("\u00b7 ", GREY))
        segs.append((name, REGION_COLOURS[name]))
    lx = MARGIN
    for text, fill in segs:
        draw.text((lx, y + 32), text, font=f_n, fill=fill)
        lx += draw.textlength(text, font=f_n)
    return y + 58


def paint_utc(draw, y):
    draw.rectangle([MARGIN, y, W - MARGIN, y + 32], fill=NAVY)
    cell = (W - 2 * MARGIN) / len(UTC_STRIP)
    f_t, f_l = an(26), an(26, bold=False)
    for i, (t, lab) in enumerate(UTC_STRIP):
        cx = MARGIN + i * cell + 8
        draw.text((cx, y + 3), t, font=f_t, fill=(250, 210, 110))
        tw = draw.textlength(t, font=f_t)
        draw.text((cx + tw + 6, y + 3), lab, font=f_l, fill=WHITE)
    return y + 32


def tag_chip(draw, x, y, tag):
    f = an(12)
    w = draw.textlength(tag, font=f) + 10
    draw.rectangle([x, y, x + w, y + 16], fill=TAG_FILL[tag])
    draw.text((x + 5, y + 2), tag, font=f, fill=WHITE)
    return w


def num_badge(draw, x, y, num, r=11):
    draw.ellipse([x - r, y - r, x + r, y + r], fill=RED, outline=WHITE,
                 width=2)
    f = an(13)
    s = str(num)
    tw = draw.textlength(s, font=f)
    draw.text((x - tw / 2, y - 8), s, font=f, fill=WHITE)


def paint_lead(draw, x, y, w, lead):
    num, kicker, art_key, head, deck, tag, src = lead
    draw.rectangle([x, y, x + w, y + LEAD_H], fill=CARD_BG,
                   outline=CREAM_LINE, width=1)
    LEAD_PAINT[art_key](draw, x + 1, y + 1, w - 2, LEAD_ART_H)
    num_badge(draw, x + 16, y + 16, num)
    tag_chip(draw, x + w - 92, y + 5, tag)
    cy = y + LEAD_ART_H + 8
    draw_tracked(draw, x + 8, cy, kicker, an(13), RED, 0.04)
    cy += 17
    f_h = pf_bold(44)
    for ln in wrap_text(draw, head, f_h, w - 16)[:2]:
        draw.text((x + 8, cy), ln, font=f_h, fill=INK)
        cy += 52
    f_d = nr(15)
    for ln in wrap_text(draw, deck, f_d, w - 16)[:1]:
        draw.text((x + 8, cy), ln, font=f_d, fill=(40, 40, 40))
        cy += 18
    draw.text((x + 8, y + LEAD_H - 14), src, font=an(11, bold=False),
              fill=GREY)
    return y + LEAD_H


def paint_card(draw, x, y, w, card):
    num, kicker, art_key, head, deck, tag, src = card
    draw.rectangle([x, y, x + w, y + CARD_H], fill=CARD_BG,
                   outline=CREAM_LINE, width=1)
    if art_key is None:
        # Text-only card: no scene, deck gets a third line of room.
        top = y + 6
        num_badge(draw, x + 13, y + 13, num, r=9)
        tag_chip(draw, x + w - 78, y + 5, tag)
        cy = top + 22
        draw_tracked(draw, x + 6, cy, kicker, an(11), RED, 0.03)
        cy += 14
        f_h = an(27)
        for ln in wrap_text(draw, head, f_h, w - 12)[:2]:
            draw.text((x + 6, cy), ln, font=f_h, fill=INK)
            cy += 29
        f_d = nr(13)
        for ln in wrap_text(draw, deck, f_d, w - 12)[:3]:
            draw.text((x + 6, cy), ln, font=f_d, fill=(40, 40, 40))
            cy += 15
        draw.text((x + 6, y + CARD_H - 13), src, font=an(10, bold=False),
                  fill=GREY)
        return y + CARD_H
    CARD_PAINT[art_key](draw, x + 1, y + 1, w - 2, CARD_ART_H)
    num_badge(draw, x + 13, y + 13, num, r=9)
    tag_chip(draw, x + w - 78, y + 5, tag)
    cy = y + CARD_ART_H + 6
    draw_tracked(draw, x + 6, cy, kicker, an(11), RED, 0.03)
    cy += 14
    f_h = an(27)
    for ln in wrap_text(draw, head, f_h, w - 12)[:2]:
        draw.text((x + 6, cy), ln, font=f_h, fill=INK)
        cy += 29
    f_d = nr(13)
    for ln in wrap_text(draw, deck, f_d, w - 12)[:2]:
        draw.text((x + 6, cy), ln, font=f_d, fill=(40, 40, 40))
        cy += 14
    draw.text((x + 6, y + CARD_H - 13), src, font=an(10, bold=False),
              fill=GREY)
    return y + CARD_H


def paint_map_briefs(draw, y, h):
    # Map on the left, briefs in two columns on the right.
    map_w = 330
    draw_tracked(draw, MARGIN, y, "WHERE IT HAPPENED", an(26), INK, 0.04)
    draw_tracked(draw, MARGIN + map_w + 16, y,
                 "ALSO ON SATURDAY \u2014 14 MORE", an(26), INK, 0.04)
    my = y + 32
    badges = paint_map(draw, MARGIN, my, map_w, h - 32)
    bx0 = MARGIN + map_w + 16
    col_w = (W - MARGIN - bx0 - 8) / 2
    row_h = (h - 32) / 7
    f_n, f_t = an(11), an(11, bold=False)
    for i, (num, place, text, src) in enumerate(BRIEFS):
        col = 0 if i < 7 else 1
        row = i if i < 7 else i - 7
        bx = bx0 + col * (col_w + 8)
        by = my + row * row_h
        draw.text((bx, by), str(num), font=f_n, fill=RED)
        nw = draw.textlength(str(num) + " ", font=f_n)
        draw.text((bx + nw, by), "%s \u2014 %s (%s)" % (place, text, src),
                  font=f_t, fill=INK)
    return y + h, badges


def paint_datecheck(draw, y):
    draw.rectangle([MARGIN, y, W - MARGIN, y + 66], fill=(250, 236, 220),
                   outline=RED, width=2)
    draw_lines(draw, MARGIN + 8, y + 9, DATE_CHECK, nr(22),
               W - 2 * MARGIN - 16, INK, leading=25, max_lines=2)
    return y + 66


def paint_sources(draw, y):
    draw.text((MARGIN, y), SOURCES_LINE, font=an(26, bold=False), fill=GREY)
    return y + 26


def check():
    """Measure every text fit before rendering; print FAIL lines."""
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    fails = []
    n = len(LEADS) + len(CARDS) + len(BRIEFS)
    if n != 29:
        fails.append("story count %d != 29" % n)
    if sum(c for _, c in REGIONS) != 29:
        fails.append("region sum %d != 29" % sum(c for _, c in REGIONS))
    if len([c for c in CARDS if c[2] is not None]) != 10:
        fails.append("drawn scene-cards != 10")
    mast = (d.textlength("THE WORLD IN ONE DAY", font=an(26)) +
            d.textlength("29 STORIES \u00b7 7 REGIONS \u00b7 SAT 5 DEC 2026",
                            font=an(26, bold=False)) + 8)
    if mast > W - 2 * MARGIN:
        fails.append("masthead width %d" % mast)
    f = fit_playfair(d, DATE_LINE, 88, W - 2 * MARGIN)
    print("date font size:", f.size)
    cell = (W - 2 * MARGIN) / len(NUMBERS)
    for fig, lab in NUMBERS:
        if d.textlength(fig, font=an(30)) > cell - 4:
            fails.append("numbers figure overflow: %s" % fig)
        if tracked_width(d, lab, an(26), 0.04) > cell - 4:
            fails.append("numbers label overflow: %s" % lab)
    for t, lab in UTC_STRIP:
        w = (d.textlength(t, font=an(26)) + 6 +
             d.textlength(lab, font=an(26, bold=False)))
        if w > cell - 8:
            fails.append("utc overflow: %s %s (%d)" % (t, lab, w))
    lx = MARGIN
    f_n = an(26, bold=False)
    segs = []
    for i, (name, c) in enumerate(REGIONS):
        if i:
            segs.append(("\u00b7 ", GREY))
        segs.append((name, REGION_COLOURS[name]))
    for text, fill in segs:
        lx += d.textlength(text, font=f_n)
    print("legend width:", int(lx), "avail:", W - 2 * MARGIN)
    if lx > W - MARGIN:
        fails.append("legend overflow %d" % lx)
    lw = (W - 2 * MARGIN - 20) / 3
    for num, kicker, ak, head, deck, tag, src in LEADS:
        if len(wrap_text(d, head, pf_bold(44), lw - 16)) > 2:
            fails.append("lead %d headline > 2 lines" % num)
        if len(wrap_text(d, deck, nr(15), lw - 16)) > 1:
            fails.append("lead %d deck > 1 line" % num)
    cw = (W - 2 * MARGIN - 5 * 8) / 6
    for num, kicker, ak, head, deck, tag, src in CARDS:
        if len(wrap_text(d, head, an(27), cw - 12)) > 2:
            fails.append("card %d headline > 2 lines" % num)
        maxdeck = 3 if ak is None else 2
        dl = len(wrap_text(d, deck, nr(13), cw - 12))
        if dl > maxdeck:
            fails.append("card %d deck %d lines > %d" % (num, dl, maxdeck))
        if tracked_width(d, kicker, an(11), 0.03) > cw - 12:
            fails.append("card %d kicker overflow" % num)
    bx0 = MARGIN + 330 + 16
    col_w = (W - MARGIN - bx0 - 8) / 2
    for num, place, text, src in BRIEFS:
        w = (d.textlength(str(num) + " ", font=an(11)) +
             d.textlength("%s \u2014 %s (%s)" % (place, text, src),
                             font=an(11, bold=False)))
        if w > col_w:
            fails.append("brief %d overflow %d > %d" % (num, w, col_w))
    if len(wrap_text(d, DATE_CHECK, nr(22), W - 2 * MARGIN - 16)) > 2:
        fails.append("date check > 2 lines")
    if d.textlength(SOURCES_LINE, font=an(26, bold=False)) > W - 2 * MARGIN:
        fails.append("sources overflow")
    if tracked_width(d, "WHERE IT HAPPENED", an(26), 0.04) > 330:
        fails.append("map header overflow")
    if tracked_width(d, "ALSO ON SATURDAY \u2014 14 MORE", an(26),
                     0.04) > W - MARGIN - bx0:
        fails.append("briefs header overflow")
    for fmsg in fails:
        print("CHECK FAIL:", fmsg)
    if not fails:
        print("checks: all pass")
    return fails


def build(quality=JPEG_QUALITY):
    check()
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    y = 0
    y = paint_masthead(d, y)
    y += 4
    y = paint_date(d, y)
    y += 4
    y = paint_numbers(d, y)
    y += 2
    y = paint_regions(d, y)
    y += 2
    y = paint_utc(d, y)
    y += 4
    lw = (W - 2 * MARGIN - 20) / 3
    for i, lead in enumerate(LEADS):
        paint_lead(d, MARGIN + i * (lw + 10), y, lw, lead)
    y += LEAD_H + 8
    cw = (W - 2 * MARGIN - 5 * 8) / 6
    for r in range(2):
        for c in range(6):
            paint_card(d, MARGIN + c * (cw + 8), y + r * (CARD_H + 8),
                       cw, CARDS[r * 6 + c])
    y += 2 * CARD_H + 8 + 4
    bottom = H - 8
    map_h = bottom - 6 - 66 - 4 - 26 - y
    y, badges = paint_map_briefs(d, y, map_h)
    y += 6
    y = paint_datecheck(d, y)
    y += 4
    y = paint_sources(d, y)
    print("bottom:", y, "map_h:", map_h,
          "pin_min_sep:", pin_min_separation(badges))
    print("stories:", len(LEADS) + len(CARDS) + len(BRIEFS),
          "regions sum:", sum(c for _, c in REGIONS))
    img.save(OUT, "JPEG", quality=quality, optimize=True)
    return OUT


if __name__ == "__main__":
    import sys
    q = int(sys.argv[1]) if len(sys.argv) > 1 else JPEG_QUALITY
    out = build(q)
    print("wrote", out, os.path.getsize(out), "bytes")

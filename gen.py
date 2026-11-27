#!/usr/bin/env python3
"""news-image-20261126 entry b201: newspaper front page, 37 stories.
Renders entry.png (1024x1024, <=1 MiB) with PIL at build time.
All facts from KANON-20261126.md + coordinator task (Trio A).
"""
import hashlib
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
CREAM = (247, 240, 220)
PAPER = (250, 244, 228)
NAVY = (20, 38, 74)
NAVY2 = (31, 78, 121)
RED = (179, 39, 30)
GOLD = (196, 154, 60)
GOLD_D = (146, 110, 32)
INK = (28, 28, 26)
GREY = (90, 86, 76)
TAN = (216, 190, 133)
TAN_D = (190, 162, 100)
WHITE = (255, 255, 255)
GREEN = (46, 125, 107)

FD = "/usr/share/fonts/truetype/dejavu"
SERIF_B = os.path.join(FD, "DejaVuSerif-Bold.ttf")
SERIF = os.path.join(FD, "DejaVuSerif.ttf")
SANS = os.path.join(FD, "DejaVuSans.ttf")
SANS_B = os.path.join(FD, "DejaVuSans-Bold.ttf")
SANS_O = "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf"

_cache = {}


def F(path, size):
    key = (path, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(path, size)
    return _cache[key]


def wrap(d, text, font, maxw):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_lines(d, x, y, lines, font, fill, leading):
    for ln in lines:
        d.text((x, y), ln, font=font, fill=fill)
        y += leading
    return y


def center(d, cx, y, text, font, fill):
    d.text((cx - d.textlength(text, font=font) / 2, y), text, font=font, fill=fill)


def badge(d, x, y, letter, h=13, fs=9):
    col = {"C": NAVY, "R": GOLD_D, "CL": RED}[letter]
    d.rounded_rectangle([x, y, x + 17, y + h], radius=3, fill=col)
    f = F(SANS_B, fs)
    d.text((x + 8.5 - d.textlength(letter, font=f) / 2, y + (h - fs) / 2 - 0.5),
           letter, font=f, fill=WHITE)


# ---------------- DATA ----------------
STRIP = [
    ("$93.8", "BRENT $/BBL"),
    ("+0.9%", "BRENT, THU"),
    ("$83.32", "WTI $/BBL"),
    ("103.71", "DOLLAR INDEX"),
    ("113", "DRONES AT KYIV"),
    ("5", "JETS DAMAGED"),
]

UTC = [
    ("07:45", "Bangkok blast"),
    ("07:50", "Norse halts flights"),
    ("09:30", "ONS: UK migration"),
    ("13:30", "NBC: 2025 parade airs"),
    ("15:00", "NYC wind warning"),
    ("16:00", "Spain explainer"),
]

REGIONS = [
    ("NORTH AMERICA", (31, 78, 121)),
    ("EUROPE", (46, 125, 107)),
    ("MIDDLE EAST", (179, 39, 30)),
    ("ASIA", (196, 154, 60)),
    ("GLOBAL", (91, 91, 91)),
    ("OCEANIA", (90, 110, 160)),
    ("AFRICA", (142, 107, 168)),
    ("LATIN AMERICA", (217, 122, 43)),
]
REGION_OF = {
    "NORTH AMERICA": 0, "EUROPE": 1, "MIDDLE EAST": 2, "ASIA": 3,
    "GLOBAL": 4, "OCEANIA": 5, "AFRICA": 6, "LATIN AMERICA": 7,
}

HEROES = [
    {"n": 1, "region": "NORTH AMERICA", "badge": "C", "source": "Reuters",
     "scene": "balloon",
     "head": "MACY'S 100TH PARADE POSTPONED BY STORM",
     "deck": "First weather postponement in a century; NYC gusts to 60 mph. "
             "Rescheduled Sat 28 Nov, 08:30 ET.",
     "why": "Thanksgiving's most-watched parade, halted by weather for the first time."},
    {"n": 2, "region": "MIDDLE EAST", "badge": "CL", "source": "Tasnim via Reuters",
     "scene": "tanker",
     "head": "IRGC CLAIMS TWO TANKERS HIT BY SEA MINES",
     "deck": "IRGC claims two tankers hit sea mines in the Strait; a 2M-barrel "
             "supertanker among them. Claim unverified.",
     "why": "A claim that could widen the Iran war - and lift oil prices."},
    {"n": 3, "region": "GLOBAL", "badge": "R", "source": "Reuters",
     "scene": "chart",
     "head": "MARKETS REBOUND AS TARIFF SALVO LOOKS TAMER",
     "deck": "STOXX 600 +1.6%; new US tariffs will not stack on July duties. "
             "Wall St shut for Thanksgiving.",
     "why": "The first market verdict on Trump's 14-partner tariff plan."},
]

CARDS = [
    {"n": 4, "region": "MIDDLE EAST", "badge": "C", "source": "Reuters",
     "scene": "gaza",
     "head": "ISRAEL STRIKE KILLS HAMAS EDUCATION OFFICIAL",
     "deck": "Khaled Abu Nada and his wife die in Deir al-Balah; 9 killed overnight."},
    {"n": 5, "region": "EUROPE", "badge": "C", "source": "Reuters",
     "scene": "kyiv",
     "head": "RUSSIAN MISSILE HITS KYIV MALL; 7 HURT",
     "deck": "Ballistic strike on Desnianskyi mall; 113 drones in overnight barrage."},
    {"n": 6, "region": "ASIA", "badge": "C", "source": "Reuters",
     "scene": "bogor",
     "head": "BOGOR MINE FLOOD: 13 DEAD, 13 MISSING",
     "deck": "Illegal gold mine floods 100m underground after heavy rain."},
    {"n": 7, "region": "ASIA", "badge": "R", "source": "AP",
     "scene": "kim",
     "head": "KIM TOURS NUCLEAR PLANT, URGES TACTICAL ARMS",
     "deck": "Kim inspects nuclear-material factory, urges wider tactical use."},
    {"n": 8, "region": "EUROPE", "badge": "C", "source": "ONS",
     "scene": "uk",
     "head": "UK NET MIGRATION FALLS TO 77,000",
     "deck": "Lowest since 1997 outside the pandemic, ONS figures show."},
    {"n": 9, "region": "ASIA", "badge": "R", "source": "Reuters",
     "scene": "bangkok",
     "head": "BANGKOK OIL DEPOT BLAST HURTS 7",
     "deck": "Explosion at oil depot triggers evacuation; fire out in 30 minutes."},
    {"n": 10, "region": "NORTH AMERICA", "badge": "R", "source": "Reuters",
     "scene": "gdp",
     "head": "TRUMP DEMANDS PROBE INTO GDP DATA",
     "deck": "President orders inquiry into official growth figures."},
    {"n": 11, "region": "MIDDLE EAST", "badge": "R", "source": "Reuters",
     "scene": "saudi",
     "head": "SAUDI-LED COALITION HITS 50 HOUTHI TARGETS",
     "deck": "Strikes across Sanaa, Hodeidah and Saada after Houthi attacks."},
    {"n": 12, "region": "MIDDLE EAST", "badge": "R", "source": "Reuters",
     "scene": "iraq",
     "head": "IRAQ PM CRACKS DOWN ON TWO ARMED FACTIONS",
     "deck": "Baghdad moves against two powerful militias to reassert control."},
    {"n": 13, "region": "OCEANIA", "badge": "C", "source": "Fiji MFA",
     "scene": "fiji",
     "head": "AUSTRALIA-FIJI TREATIES ENTER INTO FORCE",
     "deck": "Canberra and Suva activate new treaties in a joint statement."},
]

ALSO = [
    (14, "US, Qatar to help Venezuela clear bank arrears", "R", "Reuters", "LATIN AMERICA"),
    (15, "Schaeffler sells 6.5% of Indian unit for $330m", "R", "Reuters", "EUROPE"),
    (16, "QBE premiums up 9% in nine months", "R", "Reuters", "OCEANIA"),
    (17, "Spain heads to snap election on Sunday", "C", "Reuters", "EUROPE"),
    (18, "Longest stretch above 2C warming confirmed", "R", "Copernicus", "GLOBAL"),
    (19, "Kenya court halts US-backed Ebola facility", "C", "Reuters", "AFRICA"),
    (20, "Norse Atlantic suspends all flights", "R", "FlightGlobal", "EUROPE"),
    (21, "Germany arrests 2 Iraqis over Cologne synagogue plot", "C", "Reuters", "EUROPE"),
    (22, "Ukraine: N. Korea halts missile shipments to Russia", "R", "Reuters", "ASIA"),
    (23, "Kushner calls Putin a 'grandmaster of politics'", "R", "CNN", "NORTH AMERICA"),
    (24, "Trump says he urged Putin to halt strikes on Europe", "R", "USA Today", "NORTH AMERICA"),
    (25, "Gold falls to $3,572/oz, down 0.2% on Thursday", "C", "Reuters", "GLOBAL"),
    (26, "Philadelphia Thanksgiving parade cancelled", "R", "AP", "NORTH AMERICA"),
    (27, "OPEC+ to meet 29 Nov on 2027 output", "R", "Reuters", "MIDDLE EAST"),
    (28, "Macy's balloons inflated Wed, deflated again", "R", "AP", "NORTH AMERICA"),
    (29, "Wall St shut; S&P futures +0.5%", "R", "Reuters", "NORTH AMERICA"),
    (30, "NYC mayor Mamdani to miss Saturday parade · 25 Nov", "R", "AP", "NORTH AMERICA"),
    (31, "Eisenkot secures first Israel coalition deal - 25 Nov", "R", "Reuters", "MIDDLE EAST"),
    (32, "Merz warns Russia's ambitions go beyond Ukraine - 25 Nov", "R", "Reuters", "EUROPE"),
    (33, "Poundland enters administration; 11,000 jobs at risk - 25 Nov", "CL", "Reuters", "EUROPE"),
    (34, "Malaysia sues Google for $146m over harmful content - 25 Nov", "CL", "Reuters", "ASIA"),
    (35, "US Bitcoin funds see record $4.94bn outflows - 25 Nov", "CL", "Reuters", "GLOBAL"),
    (36, "Ukraine drones hit Savasleyka airbase; 5 jets damaged - 25 Nov", "R", "Reuters", "EUROPE"),
    (37, "UKMTO: tanker reports blast near ship off Dubai; crew safe - 25 Nov", "CL", "UKMTO", "MIDDLE EAST"),
]

DATECHECK = [
    "Shenzhou-24 launch - 25 Nov",
    "Cairo tanker fire, 31 dead - 25 Nov",
    "Cartagena hostages freed - 25 Nov",
    "Australia-Solomon Islands pact - 25 Nov",
    "UK energy prices +26% - 25 Nov",
    "Huawei found guilty - 24 Nov",
    "Nvidia shares slide 3.9% - 25 Nov",
]

# pins: story number -> (label, lon, lat)
PINS = {
    1: ("New York", -74.0, 40.7),
    2: ("Strait of Hormuz", 56.3, 26.6),
    4: ("Gaza", 34.4, 31.4),
    5: ("Kyiv", 30.5, 50.5),
    6: ("Bogor", 106.8, -6.6),
    7: ("Pyongyang", 127.0, 39.0),
    8: ("London", -0.1, 51.5),
    9: ("Bangkok", 100.5, 13.8),
    13: ("Suva", 178.4, -18.1),
}

# ---------------- SCENES (flat vector art, one per story) ----------------
def _sky(d, x, y, w, h, top, bot):
    for i in range(h):
        t = i / max(h - 1, 1)
        c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
        d.line([(x, y + i), (x + w, y + i)], fill=c)


def _sun(d, x, y, r, col=(240, 200, 90)):
    d.ellipse([x - r, y - r, x + r, y + r], fill=col)


def _cloud(d, x, y, s, col=(255, 255, 255)):
    d.ellipse([x, y, x + 26 * s, y + 12 * s], fill=col)
    d.ellipse([x + 6 * s, y - 5 * s, x + 22 * s, y + 8 * s], fill=col)


def _num_chip(d, x, y, text, fill=NAVY):
    f = F(SANS_B, 13)
    w = d.textlength(text, font=f) + 12
    d.rounded_rectangle([x, y, x + w, y + 20], radius=4, fill=fill)
    d.text((x + 6, y + 3), text, font=f, fill=WHITE)
    return w


def scene(d, kind, x, y, w, h):
    _sky(d, x, y, w, h, (168, 200, 224), (232, 228, 205))
    cx, cy = x + w // 2, y + h // 2
    if kind == "balloon":
        _sky(d, x, y, w, h, (90, 120, 170), (200, 210, 220))
        d.rectangle([x, y + h - 26, x + w, y + h], fill=(70, 70, 78))
        for bx in range(x + 8, x + w - 8, 34):
            d.rectangle([bx, y + h - 52, bx + 20, y + h - 26], fill=(52, 58, 74))
            d.rectangle([bx + 3, y + h - 62, bx + 17, y + h - 52], fill=(120, 130, 150))
        d.ellipse([cx - 52, y + 4, cx + 52, y + 52], fill=(179, 39, 30))
        d.ellipse([cx - 52, y + 4, cx - 10, y + 52], fill=(200, 70, 50))
        d.polygon([(cx - 52, y + 30), (cx + 52, y + 30), (cx, y + 62)], fill=(140, 25, 20))
        d.line([(cx - 30, y + 62), (cx - 30, y + h - 52)], fill=(60, 40, 30), width=2)
        d.line([(cx + 30, y + 62), (cx + 30, y + h - 52)], fill=(60, 40, 30), width=2)
        _cloud(d, x + 12, y + 8, 1)
        _num_chip(d, x + 6, y + h - 24, "100TH", RED)
    elif kind == "tanker":
        _sky(d, x, y, w, h, (60, 70, 90), (190, 150, 110))
        d.rectangle([x, y + h - 22, x + w, y + h], fill=(30, 60, 80))
        d.rectangle([x + 18, y + h - 52, x + w - 18, y + h - 24], fill=(120, 30, 25))
        d.rectangle([x + w - 62, y + h - 64, x + w - 30, y + h - 52], fill=(200, 200, 200))
        d.rectangle([x + 24, y + h - 64, x + 44, y + h - 52], fill=(220, 220, 220))
        for fx, fr in ((cx - 40, 9), (cx - 22, 12), (cx, 10)):
            d.ellipse([fx - fr, y + h - 64, fx + fr, y + h - 50], fill=(240, 140, 40))
            d.ellipse([fx - fr // 2, y + h - 60, fx + fr // 2, y + h - 54], fill=(250, 210, 60))
        d.ellipse([x + 10, y + 6, x + 22, y + 18], fill=(40, 40, 40))
        d.ellipse([x + 34, y + 12, x + 42, y + 20], fill=(40, 40, 40))
        _num_chip(d, x + 6, y + h - 24, "2M BARRELS", RED)
    elif kind == "chart":
        _sky(d, x, y, w, h, (210, 225, 235), (245, 240, 220))
        d.rectangle([x, y + h - 30, x + w, y + h], fill=(90, 100, 110))
        for bx in range(x + 10, x + w - 10, 26):
            d.rectangle([bx, y + h - 44, bx + 14, y + h - 30], fill=(150, 150, 140))
        pts = [(x + 8, y + h - 34), (x + w * 0.3, y + h - 48),
               (x + w * 0.5, y + h - 40), (x + w * 0.7, y + h - 62),
               (x + w - 10, y + 12)]
        d.line(pts, fill=(30, 140, 70), width=4, joint="curve")
        d.ellipse([pts[-1][0] - 5, pts[-1][1] - 5, pts[-1][0] + 5, pts[-1][1] + 5],
                  fill=(30, 140, 70))
        _num_chip(d, x + 6, y + 6, "+1.6%", (30, 140, 70))
    elif kind == "gaza":
        _sky(d, x, y, w, h, (200, 170, 130), (235, 215, 180))
        d.rectangle([x, y + h - 8, x + w, y + h], fill=(120, 100, 80))
        for bx, bh in ((x + 8, 14), (x + 34, 20), (x + 66, 12), (x + 96, 18), (x + 128, 14), (x + 158, 10)):
            d.rectangle([bx, y + h - 8 - bh, bx + 26, y + h - 8], fill=(80, 70, 60))
        d.ellipse([cx - 8, y + 2, cx + 14, y + 16], fill=(120, 110, 100))
        d.ellipse([cx + 4, y + 8, cx + 22, y + 22], fill=(150, 140, 125))
        _num_chip(d, x + 6, y + h - 24, "9 KILLED", RED)
    elif kind == "kyiv":
        _sky(d, x, y, w, h, (70, 80, 105), (180, 170, 150))
        d.rectangle([x, y + h - 8, x + w, y + h], fill=(60, 60, 70))
        d.rectangle([x + 20, y + h - 26, x + w - 20, y + h - 8], fill=(150, 140, 130))
        d.rectangle([x + 30, y + h - 22, x + 60, y + h - 12], fill=(240, 180, 60))
        d.rectangle([x + 70, y + h - 22, x + 100, y + h - 12], fill=(90, 90, 100))
        d.rectangle([x + 110, y + h - 22, x + 140, y + h - 12], fill=(240, 180, 60))
        d.ellipse([cx - 20, y + 2, cx + 4, y + 18], fill=(90, 88, 84))
        d.ellipse([cx, y + 6, cx + 22, y + 20], fill=(120, 116, 108))
        _num_chip(d, x + 6, y + h - 24, "7 HURT", RED)
    elif kind == "bogor":
        _sky(d, x, y, w, h, (120, 160, 120), (220, 225, 200))
        d.rectangle([x, y + h - 10, x + w, y + h], fill=(90, 70, 50))
        d.polygon([(x + 30, y + h - 10), (x + w - 30, y + h - 10),
                   (x + w - 60, y + 4), (x + 60, y + 4)], fill=(70, 55, 40))
        d.rectangle([x + w // 2 - 12, y + 6, x + w // 2 + 12, y + h - 10], fill=(40, 32, 26))
        d.ellipse([cx - 8, y + 8, cx + 8, y + 20], fill=(250, 200, 60))
        d.line([(x + 8, y + h - 4), (x + w - 8, y + h - 4)], fill=(120, 160, 200), width=2)
        _num_chip(d, x + 6, y + h - 24, "13 DEAD", RED)
    elif kind == "kim":
        _sky(d, x, y, w, h, (150, 160, 180), (225, 225, 215))
        d.rectangle([x, y + h - 8, x + w, y + h], fill=(90, 90, 95))
        d.rectangle([x + 16, y + 12, x + 52, y + h - 8], fill=(140, 140, 145))
        d.rectangle([x + 58, y + 18, x + 92, y + h - 8], fill=(120, 120, 128))
        d.polygon([(x + 100, y + h - 8), (x + 130, y + 4), (x + 160, y + h - 8)],
                  fill=(100, 100, 110))
        d.ellipse([cx + 30, y + 4, cx + 66, y + 30], outline=(179, 39, 30), width=3)
        d.ellipse([cx + 42, y + 14, cx + 54, y + 26], fill=(179, 39, 30))
        _num_chip(d, x + 6, y + h - 24, "NUCLEAR", NAVY)
    elif kind == "uk":
        _sky(d, x, y, w, h, (140, 175, 210), (235, 235, 225))
        _cloud(d, x + 14, y + 10, 1)
        _cloud(d, x + 110, y + 4, 1)
        d.line([(x + 20, y + h - 12), (x + w - 40, y + h - 12)], fill=(70, 70, 80), width=3)
        d.polygon([(x + 40, y + h - 12), (x + 90, y + h - 22), (x + 150, y + h - 12)],
                  fill=(200, 200, 210))
        d.rectangle([x + 96, y + h - 30, x + 104, y + h - 22], fill=(180, 180, 190))
        d.polygon([(x + 150, y + h - 12), (x + 168, y + h - 18), (x + 168, y + h - 8)],
                  fill=(160, 160, 170))
        d.line([(x + w - 46, y + 6), (x + w - 46, y + 24)], fill=RED, width=4)
        d.polygon([(x + w - 54, y + 24), (x + w - 38, y + 24), (x + w - 46, y + 32)], fill=RED)
        _num_chip(d, x + 6, y + h - 24, "77,000", NAVY)
    elif kind == "bangkok":
        _sky(d, x, y, w, h, (180, 140, 100), (235, 210, 170))
        d.rectangle([x, y + h - 8, x + w, y + h], fill=(90, 85, 75))
        for bx in (x + 12, x + 62, x + 112):
            d.ellipse([bx, y + h - 26, bx + 44, y + h - 8], fill=(170, 165, 155))
            d.rectangle([bx, y + h - 26, bx + 44, y + h - 20], fill=(140, 135, 125))
        d.ellipse([cx - 10, y + 2, cx + 10, y + 18], fill=(240, 140, 40))
        d.ellipse([cx - 4, y + 8, cx + 4, y + 16], fill=(250, 210, 60))
        d.ellipse([cx + 16, y + 6, cx + 32, y + 20], fill=(120, 112, 100))
        _num_chip(d, x + 6, y + h - 24, "7 HURT", RED)
    elif kind == "gdp":
        _sky(d, x, y, w, h, (170, 190, 215), (240, 238, 228))
        d.rectangle([x, y + h - 8, x + w, y + h], fill=(110, 115, 110))
        d.rectangle([x + 30, y + h - 28, x + 130, y + h - 8], fill=(230, 230, 225))
        d.polygon([(x + 24, y + h - 28), (x + 80, y + h - 38), (x + 136, y + h - 28)],
                  fill=(200, 200, 195))
        for px in (x + 42, x + 62, x + 82, x + 102, x + 122):
            d.rectangle([px, y + h - 24, px + 8, y + h - 8], fill=(150, 150, 145))
        d.ellipse([cx + 34, y + 2, cx + 66, y + 28], outline=NAVY, width=3)
        d.line([(cx + 60, y + 22), (cx + 74, y + 34)], fill=NAVY, width=3)
        _num_chip(d, x + 6, y + h - 24, "GDP", NAVY)
    elif kind == "saudi":
        _sky(d, x, y, w, h, (200, 170, 120), (240, 225, 200))
        d.polygon([(x, y + h), (x + 50, y + 12), (x + 110, y + h)], fill=(150, 120, 90))
        d.polygon([(x + 80, y + h), (x + 140, y + 6), (x + w, y + h)], fill=(130, 105, 78))
        d.polygon([(x + 20, y + 18), (x + 60, y + 12), (x + 44, y + 24)], fill=(70, 80, 95))
        d.polygon([(x + 120, y + 12), (x + 160, y + 6), (x + 144, y + 18)], fill=(70, 80, 95))
        d.ellipse([cx - 8, y + 22, cx + 14, y + 34], fill=(240, 140, 40))
        _num_chip(d, x + 6, y + h - 24, "50 TARGETS", RED)
    elif kind == "iraq":
        _sky(d, x, y, w, h, (190, 170, 130), (238, 228, 205))
        d.rectangle([x, y + h - 8, x + w, y + h], fill=(110, 95, 75))
        for bx, bh in ((x + 10, 14), (x + 44, 20), (x + 82, 12), (x + 116, 18), (x + 150, 10)):
            d.rectangle([bx, y + h - 8 - bh, bx + 30, y + h - 8], fill=(75, 68, 58))
        d.rectangle([x + 48, y + h - 30, x + 56, y + h - 8], fill=(75, 68, 58))
        d.ellipse([cx - 4, y + 2, cx + 18, y + 16], fill=(240, 200, 90))
        d.rectangle([cx + 3, y + 8, cx + 11, y + 14], fill=NAVY)
        _num_chip(d, x + 6, y + h - 24, "CRACKDOWN", NAVY)
    elif kind == "fiji":
        _sky(d, x, y, w, h, (140, 185, 215), (235, 240, 235))
        d.rectangle([x, y + h - 26, x + w, y + h], fill=(40, 90, 130))
        d.line([(x, y + h - 26), (x + w, y + h - 20)], fill=(255, 255, 255), width=2)
        d.line([(x, y + h - 18), (x + w, y + h - 12)], fill=(255, 255, 255), width=2)
        d.line([(x + 52, y + 6), (x + 52, y + h - 26)], fill=(60, 60, 60), width=3)
        d.line([(x + 118, y + 6), (x + 118, y + h - 26)], fill=(60, 60, 60), width=3)
        d.rectangle([x + 52, y + 6, x + 96, y + 32], fill=(0, 60, 120))
        d.rectangle([x + 118, y + 6, x + 162, y + 32], fill=(40, 120, 160))
        d.ellipse([x + 128, y + 12, x + 140, y + 24], fill=(250, 210, 60))
        _num_chip(d, x + 6, y + h - 24, "IN FORCE", NAVY)


# ---------------- MAP ----------------
CONTINENTS = [
    [(-168, 66), (-158, 58), (-140, 60), (-130, 54), (-124, 42), (-120, 34),
     (-110, 24), (-97, 16), (-90, 14), (-83, 9), (-79, 9), (-84, 16), (-90, 21),
     (-97, 26), (-93, 30), (-84, 30), (-81, 25), (-80, 32), (-76, 35), (-74, 40),
     (-70, 42), (-65, 44), (-60, 47), (-60, 52), (-64, 58), (-72, 62), (-85, 66),
     (-95, 69), (-110, 68), (-125, 70), (-140, 70), (-155, 71), (-165, 68)],
    [(-80, 9), (-77, 4), (-81, -6), (-77, -12), (-70, -23), (-72, -37),
     (-74, -50), (-70, -54), (-66, -55), (-65, -45), (-58, -34), (-48, -28),
     (-39, -17), (-35, -6), (-44, -2), (-50, 0), (-58, 6), (-68, 11), (-76, 10)],
    [(-6, 35), (-15, 27), (-17, 15), (-12, 8), (-4, 5), (6, 4), (9, 0),
     (13, -10), (16, -28), (19, -34), (26, -34), (32, -28), (40, -16),
     (42, -4), (51, 2), (51, 11), (44, 11), (38, 18), (33, 27), (30, 32),
     (20, 32), (11, 34), (5, 37)],
    [(30, 70), (40, 68), (55, 69), (68, 73), (80, 73), (100, 76), (120, 73),
     (140, 72), (158, 69), (178, 65), (170, 60), (158, 52), (142, 50),
     (138, 42), (130, 35), (126, 38), (122, 32), (118, 25), (108, 18),
     (103, 8), (98, 10), (94, 17), (89, 22), (80, 15), (76, 10), (72, 20),
     (66, 25), (58, 26), (50, 29), (44, 29), (40, 25), (36, 20), (34, 28),
     (35, 36), (30, 36), (27, 40), (23, 40), (19, 42), (22, 45), (28, 46),
     (32, 48), (38, 55), (42, 62), (48, 68)],
    [(-10, 36), (-9, 43), (-4, 48), (0, 51), (5, 53), (8, 57), (12, 60),
     (18, 60), (24, 60), (28, 65), (30, 70), (20, 70), (15, 68), (10, 62),
     (6, 58), (3, 53), (-2, 50), (-5, 46), (-9, 38)],
    [(113, -22), (114, -30), (118, -35), (124, -33), (132, -32), (138, -35),
     (145, -38), (150, -37), (153, -27), (150, -23), (146, -19), (142, -11),
     (135, -15), (130, -13), (122, -17), (113, -22)],
    [(-5, 50), (-3, 53), (-5, 56), (-2, 58), (1.5, 52.8), (1.4, 51.2)],
    [(130, 31), (133, 34), (137, 35), (140, 38), (142, 42), (144, 44),
     (141, 45), (138, 38), (134, 34), (131, 32)],
    [(109, 0), (114, -2), (117, -4), (114, -8), (108, -6), (105, -2)],
    [(95, 5), (98, 8), (100, 7), (101, 3), (103, 1), (100, -2), (96, -2)],
    # Java (pin 6 Bogor 106.8,-6.6 must sit on drawn land)
    [(105.2, -6.0), (107.0, -6.0), (109.0, -6.6), (111.0, -7.0),
     (113.0, -7.6), (114.5, -8.2), (114.5, -8.8), (112.0, -8.5),
     (109.0, -7.9), (106.5, -7.7), (105.2, -6.9)],
    # Eastern Europe / Ukraine (pin 5 Kyiv 30.5,50.5 must sit on drawn land)
    [(20, 52), (28, 54), (32, 52), (38, 55), (40, 50), (36, 47),
     (30, 46), (24, 48), (20, 50)],
    # Fiji (pin 13 Suva 178.4,-18.1 must sit on VISIBLE drawn land:
    # island drawn exaggerated, as with the UK blob, so it clearly
    # peeks out around the 18px pin instead of hiding under it)
    [(172.0, -16.0), (178.0, -15.0), (186.0, -16.5), (185.0, -19.5),
     (179.0, -20.0), (173.0, -18.5)],
]


def _in_poly(lon, lat, poly):
    inside, n = False, len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > lat) != (yj > lat)) and \
                (lon < (xj - xi) * (lat - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def draw_map(d, mx, my, mw, mh):
    d.rectangle([mx, my, mx + mw, my + mh], fill=(238, 230, 205),
                outline=NAVY, width=1)
    lon0, lon1, lat0, lat1 = -168, 192, 84, -58

    def proj(lon, lat):
        return (mx + (lon - lon0) / (lon1 - lon0) * mw,
                my + (lat0 - lat) / (lat0 - lat1) * mh)

    for poly in CONTINENTS:
        d.polygon([proj(lo, la) for lo, la in poly], fill=TAN, outline=TAN_D)
    # dotted texture on land only
    step = 7
    px, py = mx + 3, my + 3
    while py < my + mh - 3:
        while px < mx + mw - 3:
            lon = lon0 + (px - mx) / mw * (lon1 - lon0)
            lat = lat0 - (py - my) / mh * (lat0 - lat1)
            if any(_in_poly(lon, lat, poly) for poly in CONTINENTS):
                d.ellipse([px, py, px + 1, py + 1], fill=TAN_D)
            px += step
        px = mx + 3
        py += step
    pins_xy = {}
    for num, (label, lon, lat) in sorted(PINS.items()):
        x, y = proj(lon, lat)
        pins_xy[num] = (x, y)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=RED, outline=WHITE, width=2)
        f = F(SANS_B, 9)
        t = str(num)
        d.text((x - d.textlength(t, font=f) / 2, y - 6), t, font=f, fill=WHITE)
    return pins_xy

# ---------------- ASSERTS ----------------
def _all_text():
    out = []
    for h in HEROES:
        out += [h["head"], h["deck"], h["why"], h["source"], h["region"]]
    for c in CARDS:
        out += [c["head"], c["deck"], c["source"], c["region"]]
    for n, t, b, s, r in ALSO:
        out += [t, s, r]
    out += [v for v, _ in STRIP] + [l for _, l in STRIP]
    out += [t for t, _ in UTC] + [l for _, l in UTC]
    out += DATECHECK
    return out


def run_asserts(d):
    txt = _all_text()
    # Banned phrases must not appear in NEWS text (hero/card/ALSO/strip/UTC).
    # DATE CHECK is exempt: it names excluded stories precisely to say they
    # are NOT 26 Nov news, so check it separately for exact membership.
    news_txt = [t for t in txt if t not in DATECHECK]
    joined = " | ".join(news_txt)
    dc_joined = " | ".join(DATECHECK)
    assert len(HEROES) == 3 and len(CARDS) == 10 and len(ALSO) == 24
    total = 3 + 10 + 24
    assert 36 <= total <= 40, total
    nums = [h["n"] for h in HEROES] + [c["n"] for c in CARDS] + [n for n, *_ in ALSO]
    assert sorted(nums) == list(range(1, 38)), nums
    assert HEROES[1]["deck"] == ("IRGC claims two tankers hit sea mines in the Strait; "
                                  "a 2M-barrel supertanker among them. Claim unverified.")
    for bad in ["10things", "WORLD NOW", "Khasab", "Bangchak", "COP31",
                "Shenzhou", "AWACS", "WTO panel", "gas law", "drone alert",
                "Estonia", "Brazil withdraws", "Canary Islands",
                "Belarus offers", "Fashion brands", "snap election on 29 Nov",
                "stadium-size crater", "186", "161", "720", "…"]:
        assert bad not in joined, bad
    assert "UKMTO" not in HEROES[1]["deck"] and "Dubai" not in HEROES[1]["deck"]
    assert joined.count("Dubai") == 1
    assert [v for v, _ in STRIP] == ["$93.8", "+0.9%", "$83.32", "103.71", "113", "5"]
    for t, _ in UTC:
        assert re.fullmatch(r"\d{2}:\d{2}", t), t
    assert len({t for t, _ in UTC}) == 6
    assert len(DATECHECK) == 7
    assert all(("25 Nov" in s or "24 Nov" in s) for s in DATECHECK)
    dated = [(n, b) for n, t, b, s, r in ALSO if "25 Nov" in t]
    assert [n for n, _ in dated] == [30, 31, 32, 33, 34, 35, 36, 37], dated
    assert {n: b for n, b in dated} == {30: "R", 31: "R", 32: "R", 33: "CL", 34: "CL",
                                        35: "CL", 36: "R", 37: "CL"}
    for c in CARDS:
        assert "25 Nov" not in c["head"] + c["deck"]
        assert len(wrap(d, c["deck"], F(SANS, 9), 186)) <= 2
        assert len(wrap(d, c["head"], F(SANS_B, 11), 186)) <= 2
        assert c["source"] not in ("10things.news", "WORLD NOW", "10things")
    for h in HEROES:
        assert len(wrap(d, h["deck"], F(SANS, 11), 317)) <= 3
        assert len(wrap(d, h["head"], F(SERIF_B, 17), 317)) <= 2
        assert len(wrap(d, h["why"], F(SANS_O, 10), 317)) <= 2
    for n, t, b, s, r in ALSO:
        full = "%s [%s] %s" % (t, b, s)
        assert len(wrap(d, full, F(SANS, 9), 224)) <= 2, (n, full)
    for s in DATECHECK:
        assert len(wrap(d, s, F(SANS, 10), 312)) == 1
    counts = [0] * 8
    for h in HEROES:
        counts[REGION_OF[h["region"]]] += 1
    for c in CARDS:
        counts[REGION_OF[c["region"]]] += 1
    for n, t, b, s, r in ALSO:
        counts[REGION_OF[r]] += 1
    assert sum(counts) == 37, counts
    heads = [h["head"] for h in HEROES] + [c["head"] for c in CARDS] + \
            [t for _, t, _, _, _ in ALSO]
    assert len({h[:20] for h in heads}) == 37
    return counts


# ---------------- LAYOUT ----------------
def build():
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=NAVY, width=3)
    counts = run_asserts(d)

    # kicker + giant date title (largest text on page: 50px)
    center(d, W // 2, 8, "T H E   W O R L D   I N   O N E   D A Y",
           F(SANS_B, 13), NAVY)
    center(d, W // 2, 22, "THURSDAY", F(SERIF_B, 50), NAVY)
    center(d, W // 2, 74, "26 NOVEMBER 2026", F(SERIF_B, 50), RED)
    d.line([(16, 130), (1008, 130)], fill=GOLD, width=3)

    # strip of 6 big numbers
    y0, y1 = 134, 178
    cw = 992 / 6
    for i, (val, lab) in enumerate(STRIP):
        cx = 16 + cw * i + cw / 2
        col = RED if val == "+0.9%" else NAVY
        center(d, cx, y0, val, F(SANS_B, 26), col)
        center(d, cx, y0 + 28, lab, F(SANS_B, 9), GREY)
        if i:
            d.line([(16 + cw * i, y0 + 2), (16 + cw * i, y1 - 2)], fill=GOLD, width=1)

    # region bar: proportional segments, numbers inside; names line below
    bx, bw, by = 16, 992, 182
    x = bx
    for (name, col), cnt in zip(REGIONS, counts):
        seg = bw * cnt / 37
        d.rectangle([x, by, x + seg, by + 16], fill=col)
        f = F(SANS_B, 11)
        t = str(cnt)
        d.text((x + seg / 2 - d.textlength(t, font=f) / 2, by + 2), t,
               font=f, fill=WHITE)
        x += seg
    parts, px = [], 16
    total_w = 0
    segs = []
    for (name, col), cnt in zip(REGIONS, counts):
        f = F(SANS_B, 10)
        t = "%s %d" % (name, cnt)
        segs.append((t, col, d.textlength(t, font=f)))
        total_w += d.textlength(t, font=f)
    total_w += 12 * (len(segs) - 1)
    px = (W - total_w) / 2
    for t, col, tw in segs:
        d.text((px, 200), t, font=F(SANS_B, 10), fill=col)
        px += tw + 12

    # THE DAY IN UTC strip
    d.text((16, 216), "THE DAY IN UTC", font=F(SANS_B, 9), fill=NAVY)
    ux = 132
    for t, lab in UTC:
        d.text((ux, 216), t, font=F(SANS_B, 9), fill=RED)
        d.text((ux + 34, 216), lab, font=F(SANS, 9), fill=INK)
        ux += 34 + d.textlength(lab, font=F(SANS, 9)) + 14
    assert ux <= 1008, ux
    d.line([(16, 238), (1008, 238)], fill=NAVY, width=1)

    # heroes: 3 equal columns, art on top
    hx = [16, 349, 682]
    for h, x in zip(HEROES, hx):
        scene(d, h["scene"], x, 242, 325, 60)
        d.rectangle([x, 242, x + 325, 302], outline=NAVY, width=1)
        f = F(SANS_B, 11)
        d.ellipse([x + 6, 248, x + 26, 268], fill=GOLD, outline=WHITE, width=1)
        t = str(h["n"])
        d.text((x + 16 - d.textlength(t, font=f) / 2, 252), t, font=f, fill=NAVY)
        y = 306
        y = draw_lines(d, x, y, wrap(d, h["head"], F(SERIF_B, 17), 317),
                       F(SERIF_B, 17), NAVY, 18)
        y = draw_lines(d, x, y + 2, wrap(d, h["deck"], F(SANS, 11), 317),
                       F(SANS, 11), INK, 12.5)
        y = draw_lines(d, x, y + 2,
                       wrap(d, "WHY IT MATTERS: " + h["why"], F(SANS_O, 10), 317),
                       F(SANS_O, 10), GREY, 11.5)
        badge(d, x, y + 2, h["badge"])
        d.text((x + 22, y + 3), "%s  -  %s" % (h["source"], h["region"]),
               font=F(SANS, 9), fill=GREY)
    d.line([(16, 424), (1008, 424)], fill=NAVY, width=1)

    # cards: 2 rows x 5 cols, art 39px of 96px (41%)
    cxs = [16, 216, 416, 616, 816]
    cys = [430, 530]
    for i, c in enumerate(CARDS):
        x = cxs[i % 5]
        y = cys[i // 5]
        scene(d, c["scene"], x, y, 194, 39)
        d.rectangle([x, y, x + 194, y + 39], outline=NAVY, width=1)
        f = F(SANS_B, 10)
        d.ellipse([x + 4, y + 4, x + 20, y + 20], fill=GOLD, outline=WHITE, width=1)
        t = str(c["n"])
        d.text((x + 12 - d.textlength(t, font=f) / 2, y + 6), t, font=f, fill=NAVY)
        yy = draw_lines(d, x + 2, y + 41,
                        wrap(d, c["head"], F(SANS_B, 11), 186),
                        F(SANS_B, 11), NAVY, 11.5)
        yy = draw_lines(d, x + 2, yy,
                        wrap(d, c["deck"], F(SANS, 9), 186),
                        F(SANS, 9), INK, 9.5)
        badge(d, x + 2, yy + 1, c["badge"], h=11, fs=8)
        d.text((x + 22, yy + 2), c["source"], font=F(SANS, 9), fill=GREY)

    # map panel 240px tall (630..870) + right column
    d.rectangle([16, 630, 656, 870], outline=NAVY, width=1)
    d.text((22, 634), "WHERE IT HAPPENED - 9 STORIES PINNED",
           font=F(SANS_B, 11), fill=NAVY)
    pins_xy = draw_map(d, 22, 652, 628, 212)
    pxs = list(pins_xy.values())
    for i in range(len(pxs)):
        for j in range(i + 1, len(pxs)):
            dx = pxs[i][0] - pxs[j][0]
            dy = pxs[i][1] - pxs[j][1]
            assert dx * dx + dy * dy >= 20 * 20, (i, j)

    # DATE CHECK: red-border box, 7 items
    d.rectangle([664, 630, 1008, 770], outline=RED, width=2)
    d.text((676, 636), "DATE CHECK", font=F(SANS_B, 12), fill=RED)
    d.text((676, 653), "LEFT OUT ON PURPOSE - OTHER DAYS",
           font=F(SANS_B, 9), fill=GREY)
    yy = 670
    for s in DATECHECK:
        d.text((676, yy), "x", font=F(SANS_B, 10), fill=RED)
        d.text((688, yy), s, font=F(SANS, 10), fill=INK)
        yy += 13

    # HOW SURE legend
    d.rectangle([664, 776, 1008, 870], outline=NAVY, width=1)
    d.text((676, 782), "HOW SURE ARE WE?", font=F(SANS_B, 11), fill=NAVY)
    legend = [
        ("OFFICIAL", "authority statement"),
        ("CONFIRMED [C]", "2+ outlets"),
        ("REPORTED [R]", "1 outlet"),
        ("CLAIM [CL]", "one side, unverified"),
    ]
    yy = 802
    for k, v in legend:
        d.text((676, yy), k, font=F(SANS_B, 10), fill=NAVY)
        d.text((800, yy), v, font=F(SANS, 10), fill=INK)
        yy += 15

    # ALSO: 4 cols x 6 rows
    d.text((16, 874), "ALSO - MORE OF THE DAY", font=F(SANS_B, 11), fill=NAVY)
    d.line([(16, 888), (1008, 888)], fill=GOLD, width=1)
    colx = [16, 266, 516, 766]
    for idx, (n, t, b, s, r) in enumerate(ALSO):
        row, col = divmod(idx, 4)
        x = colx[col]
        y = 894 + row * 20
        d.text((x, y), str(n), font=F(SANS_B, 9), fill=NAVY)
        full = "%s [%s] %s" % (t, b, s)
        draw_lines(d, x + 20, y, wrap(d, full, F(SANS, 9), 224),
                   F(SANS, 9), INK, 9.5)

    d.text((16, 1015),
           "Sources: Reuters - AP - CNN - ONS - FlightGlobal - Copernicus - "
           "Fiji MFA - USA Today - UKMTO  |  All stories 26 Nov 2026 unless dated 25 Nov.",
           font=F(SANS, 8), fill=GREY)
    return img


def main():
    img = build()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    img.save(out, "PNG", optimize=True)
    data = open(out, "rb").read()
    assert len(data) <= 1048576, len(data)
    print("saved", out, img.size, len(data), "bytes")
    print("sha256", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()

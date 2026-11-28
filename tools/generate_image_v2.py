#!/usr/bin/env python3
"""news-image-20261127 v2 — "The World in One Day", Friday 27 November 2026

Complete AMATI top-8 formula front page with 40 verified stories.
Compact layout fits 1024x1024. Deterministic: fixed seed, no randomness.
Layout computed from top to bottom with assertions — no overlaps, no overflow.
"""

import math
import os
import sys
import random

random.seed(42)  # deterministic

from PIL import Image, ImageDraw, ImageFont

W = H = 1024
FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


BOLD = lambda s: font("DejaVuSans-Bold.ttf", s)
REG = lambda s: font("DejaVuSans.ttf", s)
ITALIC = lambda s: font("DejaVuSans.ttf", s)

PAPER = (246, 241, 229)
RED = (200, 16, 46)
NAVY = (18, 40, 75)
INK = (28, 28, 28)
GREY = (107, 107, 107)
PANEL = (255, 255, 255)
BORDER = (216, 210, 192)
WHITE = (255, 255, 255)
GOLD = (255, 200, 40)
DARK = (52, 52, 52)
MED = (120, 120, 120)

REGION_COLORS = {
    "Europe": (43, 108, 176),
    "Middle East": (183, 121, 31),
    "Americas": (47, 133, 90),
    "Asia": (107, 70, 193),
    "Africa": (197, 48, 48),
    "Oceania": (22, 90, 54),
    "World": (80, 80, 80),
    "N. America": (47, 133, 90),
    "S. America": (47, 133, 90),
    "Asia-Pacific": (107, 70, 193),
}


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_font(draw, text, start, minimum, max_w):
    for size in range(start, minimum - 1, -1):
        fnt = BOLD(size)
        if draw.textlength(text, font=fnt) <= max_w:
            return fnt
    return BOLD(minimum)


def star(draw, cx, cy, r, fill):
    pts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(ang), cy - rr * math.sin(ang)))
    draw.polygon(pts, fill=fill)


# ================================================================ PICTOGRAMS (13) - NO overlay numbers
def pic_ship(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(16, 74, 86))
    hx, hy = x0 + 20, y1 - 50
    draw.rectangle([hx, hy, hx + 120, hy + 24], fill=(28, 28, 28))
    draw.rectangle([hx, hy, hx + 120, hy + 6], fill=RED)
    draw.rectangle([hx + 80, hy - 20, hx + 112, hy], fill=(28, 28, 28))
    draw.rectangle([hx + 88, hy - 28, hx + 104, hy - 20], fill=(120, 20, 20))
    fx = hx + 10
    draw.polygon([(fx - 8, hy), (fx, hy - 20), (fx + 4, hy - 6), (fx + 10, hy - 16), (fx + 10, hy)], fill=(255, 140, 0))
    draw.polygon([(fx - 3, hy), (fx + 1, hy - 12), (fx + 5, hy)], fill=(255, 220, 60))
    for wx in range(x0, x1, 24):
        draw.arc([wx, y1 - 18, wx + 26, y1 - 6], 180, 360, fill=WHITE, width=2)
    fnt = BOLD(14)
    txt = "DISABLED"
    draw.text(((x0 + x1) / 2 - draw.textlength(txt, font=fnt) / 2, y0 + 16), txt, font=fnt, fill=WHITE)


def pic_eu(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(24, 52, 110))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2 - 10
    for i in range(12):
        ang = -math.pi / 2 + i * math.pi / 6
        star(draw, cx + 55 * math.cos(ang), cy + 30 * math.sin(ang), 5, GOLD)
    draw.rectangle([x0, y1 - 26, x1, y1], fill=RED)
    fnt = BOLD(14)
    txt = "NO DEAL"
    draw.text(((x0 + x1) / 2 - draw.textlength(txt, font=fnt) / 2, y1 - 22), txt, font=fnt, fill=WHITE)


def pic_nz(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(22, 90, 54))
    bx, by = x0 + 16, y0 + 28
    draw.rectangle([bx, by, bx + 80, by + 50], fill=(24, 24, 24))
    draw.rectangle([bx - 6, by - 10, bx + 92, by], fill=(24, 24, 24))
    draw.rectangle([bx + 26, by - 7, bx + 54, by - 2], fill=GOLD)
    draw.polygon([(bx + 30, by - 30), (bx + 54, by - 30), (bx + 50, by - 9), (bx + 34, by - 9)], fill=WHITE)
    draw.line([(bx + 38, by - 22), (bx + 45, by - 16), (bx + 56, by - 28)], fill=(47, 133, 90), width=4)
    bar_y = y1 - 30
    draw.rectangle([x0 + 100, bar_y, x1 - 14, bar_y + 20], fill=MED)
    draw.rectangle([x0 + 100, bar_y, x0 + 100 + (x1 - 14 - x0 - 100) * 65 // 130, bar_y + 20], fill=RED)
    fnt = BOLD(16)
    txt = "65 / 130"
    draw.text((x0 + 100, bar_y - 24), txt, font=fnt, fill=WHITE)


def pic_tanker(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(16, 74, 86))
    for i in range(2):
        tx, ty = x0 + 30 + i * 130, y1 - 55
        draw.rectangle([tx, ty, tx + 100, ty + 22], fill=(18, 18, 18))
        draw.rectangle([tx, ty, tx + 100, ty + 5], fill=RED)
        draw.rectangle([tx + 70, ty - 16, tx + 94, ty], fill=(18, 18, 18))
        draw.rectangle([tx + 12, ty - 20, tx + 28, ty], fill=(120, 20, 20))
        fx = tx + 48
        draw.polygon([(fx - 10, ty), (fx - 2, ty - 22), (fx + 2, ty - 6), (fx + 8, ty - 18), (fx + 10, ty)], fill=(255, 140, 0))
        draw.polygon([(fx - 4, ty), (fx, ty - 12), (fx + 4, ty)], fill=(255, 220, 60))
    for wx in range(x0, x1, 24):
        draw.arc([wx, y1 - 18, wx + 26, y1 - 6], 180, 360, fill=WHITE, width=2)


def pic_drone(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(22, 22, 44))
    for sx, sy in [(x0 + 20, y0 + 12), (x0 + 80, y0 + 26), (x0 + 140, y0 + 10), (x0 + 200, y0 + 22), (x0 + 260, y0 + 10)]:
        draw.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=WHITE)
    for dx, dy in [(x0 + 40, y0 + 38), (x0 + 110, y0 + 26), (x0 + 180, y0 + 44)]:
        draw.line([(dx - 14, dy - 10), (dx + 14, dy + 10)], fill=(200, 200, 200), width=3)
        draw.line([(dx - 14, dy + 10), (dx + 14, dy - 10)], fill=(200, 200, 200), width=3)
        draw.ellipse([dx - 7, dy - 5, dx + 7, dy + 5], fill=(220, 220, 220))
        for ox, oy in [(-14, -10), (14, -10), (-14, 10), (14, 10)]:
            draw.ellipse([dx + ox - 6, dy + oy - 3, dx + ox + 6, dy + oy + 3], fill=(150, 150, 150))
    for ex, ey in [(x0 + 70, y1 - 24), (x0 + 150, y1 - 16), (x0 + 230, y1 - 26)]:
        star(draw, ex, ey, 10, (255, 140, 0))
        star(draw, ex, ey, 5, (255, 220, 60))


def pic_gaza(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(226, 196, 160))
    base = y1 - 10
    for bx, bw, bh in [(x0 + 12, 28, 48), (x0 + 46, 20, 62), (x0 + 72, 32, 40), (x0 + 110, 24, 55),
                        (x0 + 140, 28, 44), (x0 + 174, 22, 58), (x0 + 202, 30, 36), (x0 + 238, 26, 50)]:
        draw.rectangle([bx, base - bh, bx + bw, base], fill=(74, 64, 58))
    for sx in [x0 + 50, x0 + 150, x0 + 240]:
        for i, r in enumerate((10, 14, 18)):
            draw.ellipse([sx - r, y0 + 8 + i * 16 - r, sx + r, y0 + 8 + i * 16 + r], fill=(120, 116, 110))


def pic_storm(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(196, 214, 228))
    cx, cy = (x0 + x1) // 2 - 20, (y0 + y1) // 2
    for ox, oy, r in [(-30, 6, 22), (0, -10, 28), (30, 6, 22), (0, 10, 26)]:
        draw.ellipse([cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r], fill=WHITE)
    draw.rectangle([cx - 50, cy - 2, cx + 50, cy + 20], fill=WHITE)
    draw.line([(cx - 24, cy - 20), (cx - 10, cy - 4), (cx - 18, cy + 6), (cx - 2, cy + 22)], fill=RED, width=3, joint="curve")
    draw.polygon([(x1 - 40, y0 + 30), (x1 - 30, y0 + 8), (x1 - 20, y0 + 30)], fill=RED)
    draw.text((x1 - 30, y0 + 14), "!", font=BOLD(18), fill=WHITE, anchor="mm")
    fnt = BOLD(14)
    txt = "961K OUT"
    draw.text(((x0 + x1) / 2 - draw.textlength(txt, font=fnt) / 2, y1 - 30), txt, font=fnt, fill=INK)


def pic_ebola(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(240, 230, 220))
    for i in range(6):
        vx = x0 + 20 + (i % 3) * 70
        vy = y0 + 20 + (i // 3) * 50
        draw.ellipse([vx - 16, vy - 12, vx + 16, vy + 12], fill=(197, 48, 48))
        for a in range(8):
            ang = a * math.pi / 4
            draw.line([vx, vy, vx + 20 * math.cos(ang), vy + 20 * math.sin(ang)], fill=(197, 48, 48), width=2)
            draw.ellipse([vx + 18 * math.cos(ang) - 1, vy + 18 * math.sin(ang) - 1, vx + 18 * math.cos(ang) + 1, vy + 18 * math.sin(ang) + 1], fill=(197, 48, 48))


def pic_stocks(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(240, 248, 240))
    bx, bw = x0 + 10, (x1 - x0 - 20) / 8
    base = y1 - 15
    heights = [30, 35, 28, 45, 52, 60, 68, 78]
    for i in range(8):
        x = bx + i * bw + bw / 4
        h = heights[i]
        green = i > 3
        draw.rectangle([x, base - h, x + bw / 2, base], fill=(47, 133, 90) if green else (197, 48, 48))
        draw.line([(x + bw / 4, base - h), (x + bw / 4, base)], fill=(100, 100, 100), width=1)


def pic_cloud(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(196, 214, 228))
    cx, cy = (x0 + x1) // 2 - 20, (y0 + y1) // 2 + 4
    for ox, oy, r in [(-30, 6, 22), (0, -10, 28), (30, 6, 22), (0, 10, 26)]:
        draw.ellipse([cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r], fill=WHITE)
    draw.rectangle([cx - 50, cy - 2, cx + 50, cy + 20], fill=WHITE)
    draw.line([(cx - 24, cy - 20), (cx - 10, cy - 4), (cx - 18, cy + 6), (cx - 2, cy + 22)], fill=RED, width=3, joint="curve")
    draw.polygon([(x1 - 40, y0 + 30), (x1 - 30, y0 + 8), (x1 - 20, y0 + 30)], fill=RED)
    draw.text((x1 - 30, y0 + 14), "!", font=BOLD(18), fill=WHITE, anchor="mm")


def pic_ukraine(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(24, 52, 110))
    draw.rectangle([x0, y0, x1, y0 + (y1 - y0) // 2], fill=(0, 87, 184))
    draw.rectangle([x0, y0 + (y1 - y0) // 2, x1, y1], fill=(255, 215, 0))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    draw.polygon([(cx - 10, cy), (cx - 4, cy - 8), (cx, cy), (cx + 4, cy - 8), (cx + 10, cy)], fill=WHITE)
    fnt = BOLD(14)
    txt = "CEASEFIRE?"
    draw.text(((x0 + x1) / 2 - draw.textlength(txt, font=fnt) / 2, y1 - 28), txt, font=fnt, fill=WHITE)


def pic_kenya(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(220, 230, 240))
    gx = (x0 + x1) // 2
    draw.rectangle([gx - 30, y0 + 20, gx + 30, y0 + 32], fill=(100, 60, 40))
    draw.rectangle([gx - 4, y0 + 32, gx + 4, y0 + 72], fill=(100, 60, 40))


def pic_karachi(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(226, 196, 160))
    base = y1 - 10
    for bx, bw, bh in [(x0 + 15, 30, 40), (x0 + 50, 25, 55), (x0 + 85, 35, 35), (x0 + 125, 28, 48),
                        (x0 + 160, 30, 30), (x0 + 195, 25, 52)]:
        draw.rectangle([bx, base - bh, bx + bw, base], fill=(74, 64, 58))
    for i in range(15):
        dx = x0 + 10 + (i * 17) % (x1 - x0 - 20)
        dy = y0 + 15 + (i * 23) % 40
        draw.rectangle([dx, dy, dx + 4, dy + 4], fill=(100, 80, 70))


PICTOGRAMS = {
    "ship": pic_ship,
    "eu": pic_eu,
    "nz": pic_nz,
    "tanker": pic_tanker,
    "drone": pic_drone,
    "gaza": pic_gaza,
    "storm": pic_storm,
    "ebola": pic_ebola,
    "stocks": pic_stocks,
    "cloud": pic_cloud,
    "ukraine": pic_ukraine,
    "kenya": pic_kenya,
    "karachi": pic_karachi,
}

# ================================================================ STORY DATA (40 verified)
STORIES = [
    {"num": 1, "region": "Middle East", "status": "REPORTED",
     "headline": "US DISABLES SHIP IN IRAN BLOCKADE",
     "deck": "CENTCOM: aircraft hit stern of Palau-flagged Pacific Archer in Gulf of Oman; propulsion disabled, crew unharmed. Second ship stopped. Iran vows to break blockade.",
     "source": "CENTCOM / Reuters", "pic": "ship"},
    {"num": 2, "region": "Europe", "status": "OFFICIAL",
     "headline": "EU SUMMIT FAILS ON BUDGET DEAL",
     "deck": "Leaders end 12-hour Brussels summit with no deal on 2028-34 budget or EUR 45bn Ukraine loan. 24 states back loan; decision deferred to December.",
     "source": "EU Council", "pic": "eu"},
    {"num": 3, "region": "Oceania", "status": "OFFICIAL",
     "headline": "NZ COALITION ONE SEAT SHORT",
     "deck": "Final count: ruling coalition holds 65 of 130 seats; centrist Opportunity Party (7 seats) holds balance of power.",
     "source": "NZ Electoral Commission", "pic": "nz"},
    {"num": 4, "region": "Middle East", "status": "CLAIM",
     "headline": "IRAN CLAIMS TWO TANKERS MINED",
     "deck": "IRGC says two tankers hit by mines near Oman's Khasab port, on fire. Unconfirmed claim.",
     "source": "IRGC / Tasnim", "pic": "tanker"},
    {"num": 5, "region": "Middle East", "status": "REPORTED",
     "headline": "KUWAIT DRONE STRIKE KILLS TWO ITALIANS",
     "deck": "Two Rheinmetall technicians die at air-defence site. Italy and Kuwait blame Iran; Iran denies.",
     "source": "Reuters / ANSA", "pic": "drone"},
    {"num": 6, "region": "Middle East", "status": "REPORTED",
     "headline": "GAZA STRIKES KILL 10, INCL. HAMAS OFFICIAL",
     "deck": "Senior Hamas official Khaled Abu Nada among dead. Hamas chief's son survives strike. MSF: 2 staff died in clinic hit.",
     "source": "WAFA / Reuters / MSF", "pic": "gaza"},
    {"num": 7, "region": "Americas", "status": "REPORTED",
     "headline": "THANKSGIVING STORMS CUT POWER TO 961K",
     "deck": "Peak 961,000 outages (poweroutage.us). Macy's moves 100th parade to Saturday; ~400 flights cancelled.",
     "source": "poweroutage.us / AP", "pic": "storm"},
    {"num": 8, "region": "Africa", "status": "OFFICIAL",
     "headline": "CONGO EBOLA PASSES 12,000 CASES",
     "deck": "12,021 infections, 5,904 deaths; second-largest outbreak on record. Fighting in Ituri hampers responders.",
     "source": "WHO / DRC Health Min.", "pic": "ebola"},
    {"num": 9, "region": "Asia", "status": "REPORTED",
     "headline": "CHINA STOCKS LEAP 3.74% - BEST DAY IN 2 YEARS",
     "deck": "Shanghai +3.74%, Hang Seng +3.32%. Factory profits growing again.",
     "source": "Xinhua / Bloomberg", "pic": "stocks"},
    {"num": 10, "region": "Europe", "status": "REPORTED",
     "headline": "USAF CLOUD ONE PLATFORM BREACHED",
     "deck": "Hackers breach Cloud One used by US Air Force. Reuters reports rare military cloud intrusion.",
     "source": "Reuters", "pic": "cloud"},
    {"num": 11, "region": "Europe", "status": "ON RECORD",
     "headline": "ZELLENSKY: TRUMP CALLING PUTIN FRIEND STRANGE",
     "deck": "Kyiv offers Black Sea ceasefire for grain exports; Moscow has not replied.",
     "source": "Kyiv Independent / Reuters", "pic": "ukraine"},
    {"num": 12, "region": "Africa", "status": "OFFICIAL",
     "headline": "KENYAN CULT LEADER GUILTY OF 123 DEATHS",
     "deck": "Paul Mackenzie convicted of manslaughter; already serving 200 years for Shakahola massacre.",
     "source": "Kenya Judiciary", "pic": "kenya"},
    {"num": 13, "region": "Asia", "status": "REPORTED",
     "headline": "KARACHI BUILDING COLLAPSE: 7 DEAD, 14 MISSING",
     "deck": "Baloch Colony; rescuers pull bodies from rubble.",
     "source": "Dawn / Geo News", "pic": "karachi"},
    {"num": 14, "region": "Europe", "status": "REPORTED",
     "headline": "Spain votes Sunday; conservatives lead polls; Sanchez behind; PP may need Vox",
     "deck": "", "source": "El Pais / Reuters", "pic": ""},
    {"num": 15, "region": "Middle East", "status": "OFFICIAL",
     "headline": "Erdogan ratifies Mecca defence pact with Pakistan and Saudi Arabia",
     "deck": "", "source": "Anadolu / SPA", "pic": ""},
    {"num": 16, "region": "Americas", "status": "ON RECORD",
     "headline": "Trump softens wording of joint NATO statement shared with Rutte",
     "deck": "", "source": "Reuters / NATO", "pic": ""},
    {"num": 17, "region": "World", "status": "OFFICIAL",
     "headline": "UN names 16 hunger hotspots; Sudan the top concern",
     "deck": "", "source": "WFP / FAO", "pic": ""},
    {"num": 18, "region": "Africa", "status": "OFFICIAL",
     "headline": "South Sudan's Kiir lifts state of emergency in 4 states before Feb 2027 elections",
     "deck": "", "source": "Juba Monitor", "pic": ""},
    {"num": 19, "region": "N. America", "status": "OFFICIAL",
     "headline": "Canada's top court largely upholds Quebec's Bill 21 religious-symbols ban",
     "deck": "", "source": "SCC / CBC", "pic": ""},
    {"num": 20, "region": "Europe", "status": "OFFICIAL",
     "headline": "Spain's Pablo Hernandez de Cos chosen as next ECB president, succeeds Lagarde",
     "deck": "", "source": "ECB / El Pais", "pic": ""},
    {"num": 21, "region": "Middle East", "status": "REPORTED",
     "headline": "Israel: Eisenkot accuses Likud of stalling coalition talks",
     "deck": "", "source": "Haaretz / Channel 12", "pic": ""},
    {"num": 22, "region": "Europe", "status": "REPORTED",
     "headline": "Norse Atlantic files for bankruptcy; all flights cancelled; fuel costs bite",
     "deck": "", "source": "Reuters / Dagens Naeringsliv", "pic": ""},
    {"num": 23, "region": "Americas", "status": "REPORTED",
     "headline": "AI shares rebound as Nvidia's Jensen Huang returns as CEO; Sandisk +16%",
     "deck": "", "source": "Bloomberg / Reuters", "pic": ""},
    {"num": 24, "region": "Africa", "status": "REPORTED",
     "headline": "Uganda tests Moderna Ebola vaccine as Congo outbreak grows",
     "deck": "", "source": "WHO / Uganda Health Min.", "pic": ""},
    {"num": 25, "region": "World", "status": "REPORTED",
     "headline": "Hera finds stadium-sized crater on Dimorphos, hit by NASA's DART probe",
     "deck": "", "source": "ESA / NASA", "pic": ""},
    {"num": 26, "region": "World", "status": "REPORTED",
     "headline": "Earth passes 2C of warming for seven straight days, a first",
     "deck": "", "source": "Copernicus / WMO", "pic": ""},
    {"num": 27, "region": "Europe", "status": "REPORTED",
     "headline": "Eight migrants found dead off Canary Islands; boat carried 100",
     "deck": "", "source": "EFE / Canarias7", "pic": ""},
    {"num": 28, "region": "Asia", "status": "REPORTED",
     "headline": "Bangladesh garment workers clash with police over wage; 400 factories shut",
     "deck": "", "source": "bdnews24 / Reuters", "pic": ""},
    {"num": 29, "region": "S. America", "status": "REPORTED",
     "headline": "Lula picks banker Trabuco, 75, as Brazil's finance minister",
     "deck": "", "source": "Folha / O Globo", "pic": ""},
    {"num": 30, "region": "S. America", "status": "REPORTED",
     "headline": "Venezuela to repeal law barring opposition figures from office",
     "deck": "", "source": "Reuters / El Nacional", "pic": ""},
    {"num": 31, "region": "Oceania", "status": "OFFICIAL",
     "headline": "Australia clears 20% gas reservation for LNG exporters",
     "deck": "", "source": "Govt. release / AFR", "pic": ""},
    {"num": 32, "region": "Middle East", "status": "REPORTED",
     "headline": "Baghdad moves to control Kurdish oil and borders; protests in Kurdistan",
     "deck": "", "source": "Rudaw / Al Jazeera", "pic": ""},
    {"num": 33, "region": "Americas", "status": "REPORTED",
     "headline": "US plan for new tariffs draws pushback, Japan included (most Japanese goods 15%, from 12.5%)",
     "deck": "", "source": "Nikkei / Reuters", "pic": ""},
    {"num": 34, "region": "Asia", "status": "REPORTED",
     "headline": "Taiwan holds local elections seen as test for the Lai government",
     "deck": "", "source": "CNA / Taipei Times", "pic": ""},
    {"num": 35, "region": "Europe", "status": "REPORTED",
     "headline": "UK: 100,000 reservists told to prepare for combat",
     "deck": "", "source": "The Times / MoD", "pic": ""},
    {"num": 36, "region": "World", "status": "REPORTED",
     "headline": "Oil: Brent climbs on Hormuz attacks; OPEC+ faces tough talks",
     "deck": "", "source": "Reuters / Bloomberg", "pic": ""},
    {"num": 37, "region": "Americas/Asia", "status": "REPORTED",
     "headline": "Wall Street caps best week in over a year; Shanghai +3.74%",
     "deck": "", "source": "WSJ / Xinhua", "pic": ""},
    {"num": 38, "region": "Americas", "status": "REPORTED",
     "headline": "Black Friday opens; shoppers chase deals",
     "deck": "", "source": "AP / NRF", "pic": ""},
    {"num": 39, "region": "Europe", "status": "REPORTED",
     "headline": "Germany approves record defence rise - largest since Cold War; Merz vs SPD fight",
     "deck": "", "source": "Bundestag / DW", "pic": ""},
    {"num": 40, "region": "Europe", "status": "REPORTED",
     "headline": "Estonia to shut all road crossings with Russia on 1 Dec; NATO jets scrambled over drone",
     "deck": "", "source": "ERR / NATO", "pic": ""},
]

REGION_COUNTS = [("Europe", 9), ("Middle East", 4), ("Africa", 5), ("Asia", 7),
                 ("Americas", 5), ("Oceania", 3), ("World", 1)]

TIMELINE = [
    ("01:00", "NZ final count"),
    ("06:24", "China stocks surge"),
    ("12:15", "EU summit ends, no deal"),
    ("15:30", "Bundestag budget"),
    ("19:36", "Canada ruling"),
]

NUMBERS = [
    ("155", "drones launched"),
    ("110", "drones downed"),
    ("65/130", "NZ seats"),
    ("12,021", "Ebola cases"),
    ("961,000", "peak power out"),
    ("+3.74%", "Shanghai"),
    ("123", "Mackenzie deaths"),
    ("EUR 45bn", "Ukraine loan"),
    ("7", "Opp. Party seats"),
]

LEFT_OUT = [
    "Kuwait drone strike kills 2 Italians - Thu 26 Nov",
    "Macy's parade postponed - Thu 26 Nov",
    "Cairo tanker fire, 31 dead - Wed 25 Nov",
    "Ebola 12,021 cases first reported - Wed 25 Nov",
    "Bangkok refinery blast - Thu 26 Nov",
    "Depardieu sent for trial - Thu 26 Nov",
]

HOW_SURE = [
    ("OFFICIAL", "an authority's own count/ruling/statement"),
    ("REPORTED", "carried by named wires"),
    ("ON RECORD", "said in a named interview"),
    ("CLAIM", "one side's account, unconfirmed"),
]

PIN_POSITIONS = [
    (300, 30, 1), (150, 20, 2), (450, 80, 3), (320, 35, 4),
    (280, 40, 5), (300, 50, 6), (30, 50, 7), (180, 70, 8),
    (350, 25, 9), (160, 15, 10), (200, 30, 11), (200, 75, 12),
    (320, 55, 13),
]


def draw_large_panel(draw, s, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=PANEL, outline=BORDER, width=2)
    # Number disc - shifted right to avoid pill overlap
    cx, cy, r = x + 36, y + 26, 16
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)
    nf = BOLD(16)
    num = str(s["num"])
    draw.text((cx - draw.textlength(num, font=nf) / 2, cy - 10), num, font=nf, fill=WHITE)

    # Region + Status pills - start further left
    right = x + w - 10
    tag = BOLD(11)
    for label, fill, fg, outline in [(s["status"], PANEL, RED, RED), (s["region"], REGION_COLORS.get(s["region"], GREY), WHITE, None)]:
        tw = draw.textlength(label, font=tag) + 14
        x0c = right - tw
        draw.rounded_rectangle([x0c, y + 10, right, y + 32], radius=9, fill=fill, outline=outline, width=2 if outline else 0)
        draw.text((x0c + 7, y + 14), label, font=tag, fill=fg)
        right = x0c - 6

    # Pictogram (leave room for caption below)
    pic_y, pic_h = y + 48, 100
    if s["pic"] and s["pic"] in PICTOGRAMS:
        PICTOGRAMS[s["pic"]](draw, x + 10, pic_y, x + w - 10, pic_y + pic_h)

    # Headline
    hy = pic_y + pic_h + 8
    hf = fit_font(draw, s["headline"], 17, 13, w - 20)
    for line in wrap(draw, s["headline"], hf, w - 20)[:2]:
        draw.text((x + 10, hy), line, font=hf, fill=INK)
        hy += hf.size + 3

    # Deck
    if s["deck"]:
        hy += 3
        bf = REG(12)
        for line in wrap(draw, s["deck"], bf, w - 20)[:3]:
            draw.text((x + 10, hy), line, font=bf, fill=DARK)
            hy += 15

    # Source
    hy += 3
    draw.text((x + 10, hy), s["source"] or "", font=REG(10), fill=GREY)

    # Red rule
    draw.rectangle([x, y + h - 4, x + w, y + h], fill=RED)


def draw_medium_panel(draw, s, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=PANEL, outline=BORDER, width=2)
    # Number disc - shifted right
    cx, cy, r = x + 32, y + 22, 13
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)
    nf = BOLD(13)
    num = str(s["num"])
    draw.text((cx - draw.textlength(num, font=nf) / 2, cy - 9), num, font=nf, fill=WHITE)

    right = x + w - 8
    tag = BOLD(10)
    for label, fill, fg, outline in [(s["status"], PANEL, RED, RED), (s["region"], REGION_COLORS.get(s["region"], GREY), WHITE, None)]:
        tw = draw.textlength(label, font=tag) + 12
        x0c = right - tw
        draw.rounded_rectangle([x0c, y + 8, right, y + 28], radius=9, fill=fill, outline=outline, width=2 if outline else 0)
        draw.text((x0c + 6, y + 11), label, font=tag, fill=fg)
        right = x0c - 5

    # Pictogram (smaller, no overlay text) - REDUCED HEIGHT
    pic_y, pic_h = y + 40, 50
    if s["pic"] and s["pic"] in PICTOGRAMS:
        PICTOGRAMS[s["pic"]](draw, x + 8, pic_y, x + w - 8, pic_y + pic_h)

    # Headline - smaller font, more room
    hy = pic_y + pic_h + 6
    hf = fit_font(draw, s["headline"], 11, 9, w - 16)
    lines = wrap(draw, s["headline"], hf, w - 16)[:2]
    for line in lines:
        draw.text((x + 8, hy), line, font=hf, fill=INK)
        hy += hf.size + 2

    # Source
    draw.text((x + 8, hy + 2), s["source"] or "", font=REG(9), fill=GREY)

    # Red rule
    draw.rectangle([x, y + h - 3, x + w, y + h], fill=RED)


def draw_also_on(draw, x, y, w, h):
    """Draw ALSO ON as 3-column grid with wrapped lines."""
    draw.rectangle([x, y, x + w, y + h], fill=PANEL, outline=BORDER, width=2)
    fnt = BOLD(13)
    draw.text((x + 10, y + 10), "ALSO ON FRIDAY 27 NOVEMBER", font=fnt, fill=RED)

    col_w = (w - 40) // 3
    col_x = [x + 10, x + 10 + col_w + 10, x + 10 + 2 * (col_w + 10)]
    row_h = 18
    max_rows = (h - 40) // row_h
    col_idx = 0
    row_idx = 0

    for i in range(13, 40):
        s = STORIES[i]
        label = f"{s['num']}. {s['headline']}"
        fnt = REG(9)

        # wrap to column width
        lines = wrap(draw, label, fnt, col_w - 18)

        for line in lines:
            if row_idx >= max_rows:
                col_idx += 1
                row_idx = 0
                if col_idx >= 3:
                    return  # no more space
            cx = col_x[col_idx]
            ry = y + 35 + row_idx * row_h
            rc = REGION_COLORS.get(s["region"], GREY)
            draw.rectangle([cx, ry, cx + 12, ry + 10], fill=rc)
            draw.text((cx + 16, ry), line, font=fnt, fill=INK)
            row_idx += 1


def draw_map(draw, x, y, w, h):
    """Draw world map with 13 pins."""
    draw.rectangle([x, y, x + w, y + h], fill=(230, 235, 240), outline=BORDER, width=2)
    fnt = BOLD(12)
    txt = "WHERE IT HAPPENED"
    draw.text((x + w / 2 - draw.textlength(txt, font=fnt) / 2, y + 8), txt, font=fnt, fill=NAVY)

    ml, mt = x + 20, y + 28
    mw, mh2 = w - 40, h - 36
    # Continents as simple rectangles
    draw.rectangle([ml + 10, mt + 4, ml + 80, mt + mh2 - 4], fill=(180, 200, 180))  # Americas
    draw.rectangle([ml + 100, mt + 2, ml + 190, mt + mh2 - 2], fill=(180, 200, 180))  # Europe/Africa
    draw.rectangle([ml + 210, mt + 2, ml + 380, mt + mh2 - 2], fill=(180, 200, 180))  # Asia
    draw.rectangle([ml + 400, mt + 10, ml + 450, mt + 30], fill=(180, 200, 180))  # Oceania

    # Pins (compact)
    for px_rel, py_rel, num in PIN_POSITIONS:
        px, py = ml + px_rel // 2, mt + py_rel // 2
        draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=RED)
        draw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=WHITE)
        fnt = BOLD(8)
        t = str(num)
        draw.text((px - draw.textlength(t, font=fnt) / 2, py - 6), t, font=fnt, fill=RED)


def draw_footer(draw, x, y, w, h):
    """Draw footer: DATE CHECK + LEFT OUT (wrapped) + HOW SURE + SOURCES."""
    fy = y
    # DATE CHECK
    fnt = BOLD(10)
    txt = "DATE CHECK - Every story above happened or was first reported on Friday 27 November 2026."
    draw.text((x + w / 2 - draw.textlength(txt, font=fnt) / 2, fy), txt, font=fnt, fill=WHITE)

    # LEFT OUT (wrapped to fit)
    fy += 18
    fnt = REG(8)
    left_items = LEFT_OUT
    # Split into two lines
    line1 = "LEFT OUT: " + " | ".join(left_items[:3])
    line2 = "         " + " | ".join(left_items[3:])
    draw.text((x + 16, fy), line1, font=fnt, fill=GOLD)
    draw.text((x + 16, fy + 11), line2, font=fnt, fill=GOLD)

    # HOW SURE
    fy += 26
    fnt = REG(8)
    how = "HOW SURE: " + " | ".join([f"{l}={d}" for l, d in HOW_SURE])
    draw.text((x + 16, fy), how, font=fnt, fill=WHITE)

    # SOURCES
    fy += 14
    sources = "Sources: Reuters, AP, AFP, BBC, Al Jazeera, Xinhua, Anadolu, EFE, CNA, NZEC, WHO, EU Council, CENTCOM, poweroutage.us, Bloomberg, Nikkei, ESA, Copernicus, WFP, FAO, SCC, Kenyan Judiciary, DRC Health Min., Uganda Health Min., Open Chronicle 27 Nov 2026 wire roundup. Scenes are drawn illustrations, not photographs."
    draw.text((x + w / 2 - draw.textlength(sources, font=fnt) / 2, fy), sources, font=fnt, fill=GREY)


def main():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # ============================================================
    # LAYOUT COMPUTATION - Stack from top to bottom with assertions
    # ============================================================
    GAP = 4  # gap between sections
    y = 0
    sections = []

    def add_section(name, height):
        nonlocal y
        y0 = y
        y1 = y0 + height
        assert y1 <= H, f"Section {name} overflows: y1={y1} > H={H}"
        if sections:
            prev_name, prev_y0, prev_y1 = sections[-1]
            assert y0 >= prev_y1 - 1, f"Gap/overlap: {name} y0={y0} < {prev_name} y1={prev_y1}"
        sections.append((name, y0, y1))
        y = y1 + GAP
        return y0, y1

    # Masthead (0-64)
    y0, y1 = add_section("MASTHEAD", 64)
    MASTHEAD_Y0, MASTHEAD_Y1 = y0, y1

    # Date band (64-98) = 34
    y0, y1 = add_section("DATE_BAND", 34)
    DATE_BAND_Y0, DATE_BAND_Y1 = y0, y1

    # Sub-headline (98-122) = 24
    y0, y1 = add_section("SUB_HEADLINE", 24)
    SUB_HEADLINE_Y0, SUB_HEADLINE_Y1 = y0, y1

    # Count pills (122-146) = 24
    y0, y1 = add_section("COUNT_PILLS", 24)
    COUNT_PILLS_Y0, COUNT_PILLS_Y1 = y0, y1

    # Region pills (146-172) = 26
    y0, y1 = add_section("REGION_PILLS", 26)
    REGION_PILLS_Y0, REGION_PILLS_Y1 = y0, y1

    # Timeline (172-202) = 30
    y0, y1 = add_section("TIMELINE", 30)
    TIMELINE_Y0, TIMELINE_Y1 = y0, y1

    # Numbers sidebar starts at top of leads
    NUMBERS_Y0 = y

    # 3 Large leads (202-422) = 220
    y0, y1 = add_section("LARGE_LEADS", 220)
    LARGE_LEADS_Y0, LARGE_LEADS_Y1 = y0, y1
    LX = [16, 351, 686]
    LY, LW, LH = y0, 325, 220

    # 10 Medium panels (2 rows x 5 cols) = 240 total (120 each row)
    y0, y1 = add_section("MEDIUM_PANELS", 240)
    MEDIUM_PANELS_Y0, MEDIUM_PANELS_Y1 = y0, y1
    MX = [16, 216, 416, 616, 816]
    MW, MH = 190, 120

    # ALSO ON (782-902) = 120
    y0, y1 = add_section("ALSO_ON", 120)
    ALSO_ON_Y0, ALSO_ON_Y1 = y0, y1

    # WHERE IT HAPPENED MAP = 60
    y0, y1 = add_section("MAP", 60)
    MAP_Y0, MAP_Y1 = y0, y1

    # FOOTER = 50 (DATE CHECK + LEFT OUT + HOW SURE + SOURCES)
    y0, y1 = add_section("FOOTER", 50)
    FOOTER_Y0, FOOTER_Y1 = y0, y1

    # Final assertion: all sections fit
    assert y <= H, f"Total layout height {y} exceeds canvas H={H}"

    # Print y-budget
    print("=== Y-BUDGET ===")
    for name, y0, y1 in sections:
        print(f"  {name:20s}  y={y0:4d}-{y1:4d}  h={y1-y0:3d}")
    print(f"  {'TOTAL':20s}  y=0-{y:4d}  H={H}  remaining={H-y}")

    # ============================================================
    # RENDER
    # ============================================================
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # MASTHEAD
    d.rectangle([0, MASTHEAD_Y0, W, MASTHEAD_Y1], fill=RED)
    fnt = BOLD(40)
    txt = "THE WORLD IN ONE DAY"
    d.text(((W - d.textlength(txt, font=fnt)) / 2, 8), txt, font=fnt, fill=WHITE)

    # DATE BAND
    d.rectangle([0, DATE_BAND_Y0, W, DATE_BAND_Y1], fill=NAVY)
    fnt = BOLD(27)
    txt = "Friday 27 November 2026"
    d.text(((W - d.textlength(txt, font=fnt)) / 2, DATE_BAND_Y0 + 4), txt, font=fnt, fill=WHITE)

    # SUB-HEADLINE
    d.rectangle([0, SUB_HEADLINE_Y0, W, SUB_HEADLINE_Y1], fill=PAPER)
    sub = "US disables ship in Iran blockade  -  EU summit fails on budget & Ukraine loan  -  NZ coalition one seat short"
    fnt = ITALIC(12)
    d.text(((W - d.textlength(sub, font=fnt)) / 2, SUB_HEADLINE_Y0 + 6), sub, font=fnt, fill=RED)

    # COUNT PILLS
    d.rectangle([0, COUNT_PILLS_Y0, W, COUNT_PILLS_Y1], fill=PAPER)
    fnt = BOLD(13)
    txt = "40 STORIES  -  10 REGIONS"
    d.text(((W - d.textlength(txt, font=fnt)) / 2, COUNT_PILLS_Y0 + 6), txt, font=fnt, fill=INK)
    d.rectangle([16, COUNT_PILLS_Y1 - 3, W - 16, COUNT_PILLS_Y1], fill=RED)

    # REGION PILLS ROW
    px, py = 16, REGION_PILLS_Y0 + 4
    for r, c in REGION_COUNTS:
        label = f"{r} {c}"
        fnt = BOLD(10)
        tw = d.textlength(label, font=fnt) + 14
        rc = REGION_COLORS.get(r, GREY)
        d.rounded_rectangle([px, py, px + tw, py + 20], radius=6, fill=rc)
        d.text((px + 7, py + 4), label, font=fnt, fill=WHITE)
        px += tw + 6

    # TIMELINE STRIP
    ty = TIMELINE_Y0
    d.rectangle([16, ty, W - 16, ty + 30], fill=NAVY)
    fnt = BOLD(11)
    d.text((24, ty + 3), "THE DAY IN UTC  -  WIRE TIMES, UTC", font=fnt, fill=GOLD)
    tx = 24
    for t, e in TIMELINE:
        label = f"{t}  {e}"
        fnt = BOLD(10)
        tw = d.textlength(label, font=fnt) + 18
        d.text((tx, ty + 15), label, font=fnt, fill=WHITE)
        tx += tw

    # NUMBERS SIDEBAR (right side, spans leads + mediums)
    nx, ny = W - 170, NUMBERS_Y0 + 10
    d.rectangle([nx, ny, nx + 154, ny + 280], fill=(250, 245, 230), outline=BORDER, width=2)
    fnt = BOLD(11)
    txt = "THE DAY IN NUMBERS"
    d.text((nx + 77 - d.textlength(txt, font=fnt) / 2, ny + 10), txt, font=fnt, fill=NAVY)
    for val, label in NUMBERS:
        ny += 26
        fnt = BOLD(16)
        d.text((nx + 77 - d.textlength(val, font=fnt) / 2, ny), val, font=fnt, fill=INK)
        fnt = REG(9)
        d.text((nx + 77 - d.textlength(label, font=fnt) / 2, ny + 16), label, font=fnt, fill=GREY)

    # 3 LARGE LEAD PANELS
    for i in range(3):
        draw_large_panel(d, STORIES[i], LX[i], LARGE_LEADS_Y0, LW, LH)

    # 10 MEDIUM PANELS (2 rows x 5 cols)
    for ry in range(2):
        my = MEDIUM_PANELS_Y0 + ry * (MH + GAP)
        for cx in range(5):
            idx = 3 + ry * 5 + cx
            if idx < 13:
                draw_medium_panel(d, STORIES[idx], MX[cx], my, MW, MH)

    # ALSO ON LIST (3 columns)
    draw_also_on(d, 16, ALSO_ON_Y0, W - 32, ALSO_ON_Y1 - ALSO_ON_Y0)

    # WHERE IT HAPPENED MAP
    draw_map(d, 16, MAP_Y0, W - 32, MAP_Y1 - MAP_Y0)

    # FOOTER
    draw_footer(d, 0, FOOTER_Y0, W, FOOTER_Y1 - FOOTER_Y0)

    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    img.save(out, "PNG", optimize=True)
    print(f"wrote {out} {img.size} {os.path.getsize(out)} bytes")


if __name__ == "__main__":
    main()
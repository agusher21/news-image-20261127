#!/usr/bin/env python3
"""news-image-20261127 — draw the front page for Friday 27 November 2026.

One dense newspaper front page, 1024x1024, drawn with Pillow only.
Six lead stories (numbered panels, region-tagged) + six more in an
"ALSO ON" strip + a region ribbon + a date-check footer.

Every label is true to the verified 27 Nov 2026 wire facts:
  1. EU summit fails — no 2028-34 budget deal, no EUR 45bn Ukraine loan.
  2. Hormuz escalation — Houthi missile hits Aramco Jazan refinery
     (1 worker killed); Iran claims two tankers hit by mines off Oman.
  3. Russia launches 155 drones overnight; 110 downed; NATO jets
     scrambled; Estonia air-threat warning.
  4. Hackers breach the US Air Force Cloud One service (Reuters).
  5. Gaza: Israeli strikes kill 10, incl. senior Hamas official
     Khaled Abu Nada; new offensive threatening 1m displaced.
  6. New Zealand final count: coalition 65/130, one short; the
     Opportunity Party (7 seats) is kingmaker.
Also: Congo Ebola past 12,000 cases; Karachi collapse (7 dead,
14 missing); UK 100,000 reservists told to prepare for combat;
Thanksgiving storms disrupt US power; Trump softens NATO statement
wording; Erdogan ratifies Mecca defence pact with Pakistan and
Saudi Arabia.

Deterministic: fixed layout, fixed fonts, no network, no clock.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W = H = 1024
FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


BOLD = lambda s: font("DejaVuSans-Bold.ttf", s)  # noqa: E731
REG = lambda s: font("DejaVuSans.ttf", s)  # noqa: E731

PAPER = (246, 241, 229)
RED = (200, 16, 46)
NAVY = (18, 40, 75)
INK = (28, 28, 28)
GREY = (107, 107, 107)
PANEL = (255, 255, 255)
BORDER = (216, 210, 192)
WHITE = (255, 255, 255)
GOLD = (255, 200, 40)

REGION_COLORS = {
    "Europe": (43, 108, 176),
    "Middle East": (183, 121, 31),
    "Americas": (47, 133, 90),
    "Asia-Pacific": (107, 70, 193),
    "Africa": (197, 48, 48),
}


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap; returns list of lines that fit max_w."""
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
    """Largest bold size in [minimum, start] that fits max_w on one line."""
    for size in range(start, minimum - 1, -1):
        fnt = BOLD(size)
        if draw.textlength(text, font=fnt) <= max_w:
            return fnt
    return BOLD(minimum)


def star(draw, cx, cy, r, fill):
    """Five-pointed star polygon."""
    pts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(ang), cy - rr * math.sin(ang)))
    draw.polygon(pts, fill=fill)


# ---------------------------------------------------------------- pictograms
def pic_eu(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(24, 52, 110))
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    for i in range(12):
        ang = -math.pi / 2 + i * math.pi / 6
        star(draw, cx + 62 * math.cos(ang), cy + 30 * math.sin(ang), 6, GOLD)
    draw.rectangle([x0, y1 - 26, x1, y1], fill=RED)
    fnt = BOLD(19)
    txt = "NO DEAL"
    draw.text(((x0 + x1) / 2 - draw.textlength(txt, font=fnt) / 2, y1 - 25),
              txt, font=fnt, fill=WHITE)


def pic_hormuz(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(16, 74, 86))
    # refinery towers, left: three dark stacks with glowing tops
    for tx, th in ((x0 + 16, 58), (x0 + 40, 72), (x0 + 64, 50)):
        draw.rectangle([tx, y1 - 28 - th, tx + 18, y1 - 28], fill=(28, 28, 28))
        draw.rectangle([tx, y1 - 28 - th, tx + 18, y1 - 28 - th + 5],
                       fill=(255, 140, 0))
    # big flame over the middle stack
    fx, fy = x0 + 49, y1 - 28 - 72
    draw.polygon([(fx - 14, fy + 6), (fx - 4, fy - 22), (fx + 2, fy - 4),
                  (fx + 12, fy - 18), (fx + 14, fy + 6)], fill=(255, 140, 0))
    draw.polygon([(fx - 7, fy + 6), (fx, fy - 10), (fx + 7, fy + 6)],
                 fill=(255, 220, 60))
    # tanker, right, on waves
    hx0, hy = x1 - 138, y1 - 50
    draw.rectangle([hx0, hy, hx0 + 116, hy + 22], fill=(18, 18, 18))
    draw.rectangle([hx0, hy, hx0 + 116, hy + 5], fill=(200, 16, 46))
    draw.rectangle([hx0 + 84, hy - 18, hx0 + 108, hy], fill=(18, 18, 18))
    draw.rectangle([hx0 + 10, hy - 24, hx0 + 26, hy], fill=(120, 20, 20))
    # fire plume on the tanker deck
    px = hx0 + 56
    draw.polygon([(px - 12, hy), (px - 2, hy - 26), (px + 6, hy - 8),
                  (px + 14, hy - 22), (px + 14, hy)], fill=(255, 140, 0))
    draw.polygon([(px - 5, hy), (px, hy - 14), (px + 6, hy)], fill=(255, 220, 60))
    # waves
    for wx in range(x0, x1, 26):
        draw.arc([wx, y1 - 22, wx + 26, y1 - 6], 180, 360,
                 fill=(255, 255, 255), width=2)


def pic_drones(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(22, 22, 44))
    # stars
    for sx, sy in ((x0 + 24, y0 + 14), (x0 + 90, y0 + 30), (x0 + 150, y0 + 12),
                   (x0 + 210, y0 + 26), (x0 + 260, y0 + 12)):
        draw.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=WHITE)
    # drones: clear quadcopters — body, crossed arms, rotor discs
    for dx, dy in ((x0 + 52, y0 + 46), (x0 + 122, y0 + 32), (x0 + 192, y0 + 54)):
        draw.line([(dx - 14, dy - 10), (dx + 14, dy + 10)], fill=(200, 200, 200), width=3)
        draw.line([(dx - 14, dy + 10), (dx + 14, dy - 10)], fill=(200, 200, 200), width=3)
        draw.ellipse([dx - 7, dy - 5, dx + 7, dy + 5], fill=(220, 220, 220))
        for ox, oy in ((-14, -10), (14, -10), (-14, 10), (14, 10)):
            draw.ellipse([dx + ox - 6, dy + oy - 3, dx + ox + 6, dy + oy + 3],
                         fill=(150, 150, 150))
    # explosion bursts
    for ex, ey in ((x0 + 78, y1 - 26), (x0 + 168, y1 - 18), (x0 + 248, y1 - 28)):
        star(draw, ex, ey, 12, (255, 140, 0))
        star(draw, ex, ey, 6, (255, 220, 60))
    fnt = BOLD(30)
    txt = "155"
    draw.text((x1 - 14 - draw.textlength(txt, font=fnt), y0 + 8), txt,
              font=fnt, fill=WHITE)


def pic_cloud(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(196, 214, 228))
    cx, cy = (x0 + x1) // 2 - 30, (y0 + y1) // 2 + 6
    for ox, oy, r in ((-38, 8, 26), (0, -12, 32), (38, 8, 26), (0, 12, 30)):
        draw.ellipse([cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r],
                     fill=WHITE)
    draw.rectangle([cx - 62, cy - 4, cx + 62, cy + 26], fill=WHITE)
    # crack through the cloud
    pts = [(cx - 30, cy - 26), (cx - 12, cy - 6), (cx - 24, cy + 8),
           (cx - 4, cy + 26)]
    draw.line(pts, fill=RED, width=4, joint="curve")
    # warning triangle
    tx, ty = x1 - 52, y0 + 14
    draw.polygon([(tx, ty + 34), (tx + 20, ty), (tx + 40, ty + 34)], fill=RED)
    draw.text((tx + 16, ty + 10), "!", font=BOLD(20), fill=WHITE)


def pic_gaza(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(226, 196, 160))
    base = y1 - 12
    for bx, bw, bh in ((x0 + 14, 30, 52), (x0 + 50, 22, 68), (x0 + 78, 34, 44),
                       (x0 + 118, 26, 60), (x0 + 150, 30, 48), (x0 + 186, 24, 64),
                       (x0 + 216, 32, 40), (x0 + 254, 28, 56)):
        draw.rectangle([bx, base - bh, bx + bw, base], fill=(74, 64, 58))
    # smoke columns
    for sx in (x0 + 60, x0 + 160, x0 + 250):
        for i, r in enumerate((10, 14, 18)):
            draw.ellipse([sx - r, y0 + 8 + i * 16 - r, sx + r,
                          y0 + 8 + i * 16 + r], fill=(120, 116, 110))


def pic_nz(draw, x0, y0, x1, y1):
    draw.rectangle([x0, y0, x1, y1], fill=(22, 90, 54))
    # ballot box, bigger and clearer
    bx0, by0 = x0 + 18, y0 + 34
    draw.rectangle([bx0, by0, bx0 + 84, by0 + 56], fill=(24, 24, 24))
    draw.rectangle([bx0 - 8, by0 - 12, bx0 + 92, by0], fill=(24, 24, 24))
    draw.rectangle([bx0 + 30, by0 - 9, bx0 + 54, by0 - 4], fill=GOLD)
    # white ballot paper sliding into the slot, green tick on it
    draw.polygon([(bx0 + 32, by0 - 40), (bx0 + 60, by0 - 40), (bx0 + 56, by0 - 9),
                  (bx0 + 36, by0 - 9)], fill=WHITE)
    draw.line([(bx0 + 38, by0 - 28), (bx0 + 45, by0 - 20), (bx0 + 56, by0 - 34)],
              fill=(47, 133, 90), width=4)
    # seats bar: 65 of 130
    bar_y = y1 - 34
    draw.rectangle([x0 + 118, bar_y, x1 - 14, bar_y + 22], fill=(120, 120, 120))
    draw.rectangle([x0 + 118, bar_y, x0 + 118 + (x1 - 14 - x0 - 118) // 2,
                    bar_y + 22], fill=RED)
    fnt = BOLD(24)
    txt = "65 / 130"
    draw.text((x0 + 118, bar_y - 32), txt, font=fnt, fill=WHITE)


# ------------------------------------------------------------------- stories
STORIES = [
    dict(num=1, region="Europe", status="OFFICIAL", pic=pic_eu,
         headline="EU SUMMIT: NO DEAL",
         body="Leaders end a 12-hour Brussels summit with no deal on the "
              "2028\u201334 budget or a \u20ac45bn Ukraine loan. Decision "
              "deferred to December."),
    dict(num=2, region="Middle East", status="REPORTED", pic=pic_hormuz,
         headline="HORMUZ ON FIRE",
         body="Houthi missile hits Aramco\u2019s Jazan refinery; 1 worker "
              "killed. Iran claims two tankers hit by mines off Oman and "
              "on fire. Brent ~$97.71."),
    dict(num=3, region="Europe", status="REPORTED", pic=pic_drones,
         headline="155 DRONES OVER UKRAINE",
         body="Russia launches 155 drones overnight; 110 downed. Strikes "
              "hit 27 sites, 1 killed in Zaporizhzhia. NATO jets "
              "scrambled as Estonia warns."),
    dict(num=4, region="Americas", status="REPORTED", pic=pic_cloud,
         headline="USAF CLOUD BREACHED",
         body="Hackers breach the US Air Force\u2019s Cloud One service, "
              "Reuters reports \u2014 a rare intrusion into a military "
              "cloud."),
    dict(num=5, region="Middle East", status="REPORTED", pic=pic_gaza,
         headline="GAZA: 10 KILLED",
         body="Israeli strikes kill 10 Palestinians, incl. senior Hamas "
              "official Khaled Abu Nada. Israel threatens a new offensive "
              "displacing 1m."),
    dict(num=6, region="Asia-Pacific", status="OFFICIAL", pic=pic_nz,
         headline="NZ: ONE SEAT SHORT",
         body="Final count: the ruling coalition holds 65 of 130 seats "
              "\u2014 one short of a majority. The Opportunity Party, with "
              "7, is kingmaker."),
]

ALSO = [
    "Ebola in Congo passes 12,000 cases; 5,904 dead",
    "Karachi building collapse: 7 dead, 14 missing",
    "UK: 100,000 reservists told to prepare for combat",
    "Thanksgiving storms disrupt US power supplies",
    "Trump softens wording of joint NATO statement",
    "Erdogan ratifies defence pact with Pakistan, Saudi Arabia",
]

REGIONS_LINE = ("WHERE IT HAPPENED  \u2014  EUROPE 1\u00b73    MIDDLE EAST 2\u00b75    "
                "AMERICAS 4    ASIA-PACIFIC 6    AFRICA Ebola")


def draw_panel(draw, s, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=PANEL, outline=BORDER, width=2)
    # number disc
    cx, cy, r = x + 28, y + 28, 17
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)
    num = str(s["num"])
    nf = BOLD(20)
    draw.text((cx - draw.textlength(num, font=nf) / 2, cy - 13), num,
              font=nf, fill=WHITE)
    # region + status chips, top right, laid out right-to-left
    tag = BOLD(11)
    right = x + w - 10
    for label, fill, fg, outline in (
            (s["status"], PANEL, RED, RED),
            (s["region"], REGION_COLORS[s["region"]], WHITE, None)):
        tw = draw.textlength(label, font=tag) + 14
        x0c = right - tw
        draw.rounded_rectangle([x0c, y + 10, right, y + 32], radius=9,
                               fill=fill, outline=outline, width=2)
        draw.text((x0c + 7, y + 14), label, font=tag, fill=fg)
        right = x0c - 6
    # pictogram
    s["pic"](draw, x + 10, y + 48, x + w - 10, y + 148)
    # headline
    hf = fit_font(draw, s["headline"], 21, 16, w - 20)
    draw.text((x + 10, y + 158), s["headline"], font=hf, fill=INK)
    # body
    bf = REG(14)
    lines = wrap(draw, s["body"], bf, w - 20)[:4]
    yy = y + 192
    for line in lines:
        draw.text((x + 10, yy), line, font=bf, fill=(52, 52, 52))
        yy += 19
    # thin red rule at panel bottom
    draw.rectangle([x, y + h - 4, x + w, y + h], fill=RED)


def main():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # masthead
    d.rectangle([0, 0, W, 62], fill=RED)
    fnt = BOLD(40)
    txt = "THE WORLD IN ONE DAY"
    d.text(((W - d.textlength(txt, font=fnt)) / 2, 8), txt, font=fnt, fill=WHITE)
    # date strip
    d.rectangle([0, 62, W, 98], fill=NAVY)
    fnt = BOLD(27)
    txt = "FRIDAY 27 NOVEMBER 2026"
    d.text(((W - d.textlength(txt, font=fnt)) / 2, 66), txt, font=fnt, fill=WHITE)
    # stats strip
    fnt = BOLD(16)
    txt = "12 STORIES   \u2022   5 REGIONS   \u2022   1 DAY"
    d.text(((W - d.textlength(txt, font=fnt)) / 2, 106), txt, font=fnt, fill=INK)
    d.rectangle([16, 132, W - 16, 135], fill=RED)

    # lead grid: 3 x 2
    xs = [16, 349, 682]
    ys = [140, 456]
    for i, s in enumerate(STORIES):
        draw_panel(d, s, xs[i % 3], ys[i // 3], 325, 300)

    # ALSO strip
    d.rectangle([16, 764, W - 16, 892], fill=PANEL, outline=BORDER, width=2)
    fnt = BOLD(17)
    d.text((28, 772), "ALSO ON FRIDAY 27 NOVEMBER", font=fnt, fill=RED)
    af = REG(13)
    for i, item in enumerate(ALSO):
        ax = xs[i % 3] + 12
        ay = 802 + (i // 3) * 44
        d.text((ax, ay), "\u25c6", font=BOLD(12), fill=RED)
        lines = wrap(d, item, af, 325 - 40)[:2]
        yy = ay
        for line in lines:
            d.text((ax + 16, yy), line, font=af, fill=(52, 52, 52))
            yy += 17

    # region ribbon
    d.rectangle([16, 900, W - 16, 940], fill=NAVY)
    fnt = BOLD(14)
    d.text(((W - d.textlength(REGIONS_LINE, font=fnt)) / 2, 912),
           REGIONS_LINE, font=fnt, fill=WHITE)

    # footer: date check + sources
    fnt = BOLD(13)
    txt = ("DATE CHECK \u2014 Every story above happened or was first reported "
           "on Friday 27 November 2026.")
    d.text(((W - d.textlength(txt, font=fnt)) / 2, 952), txt, font=fnt, fill=INK)
    fnt = REG(12)
    txt = "Sources: Open Chronicle; 24-hour wire roundup.  Entry for make.fun \u2014 news-image-20261127."
    d.text(((W - d.textlength(txt, font=fnt)) / 2, 974), txt, font=fnt, fill=GREY)

    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    img.save(out, "PNG", optimize=True)
    print("wrote", out, img.size, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()

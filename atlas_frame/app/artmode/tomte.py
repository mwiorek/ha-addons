"""December on The World (W1 maps): a little Swedish gråtomte hides somewhere new each day from 1 to 23 December,
and on Christmas Eve Santa waits at the North Pole with his sleigh, ready to go (user 2026-12-02, for the kids).

    python -m artmode.tomte [YEAR]        # preview sheet: every December day's spot on W1 (needs the W1 pictures)

The day is the Swedish calendar day (CET, UTC+1 all December), so the tomte moves at midnight at home and stays put
all day on every W1 map. His 23 spots are SPOTS shuffled with the year as seed: a new place every day, no repeats,
a different order each year. Each spot steps (at most 110 px) to the nearest place clear of the names, so he sits beside
the names rather than on them (the label boxes of W1's places file), and on land (tomte_land.png, made from
Natural Earth's land for the W1 view). Outside 1-24 December nothing is drawn. Only numpy and Pillow.
"""
import datetime as dt
import math
import random

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LAND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tomte_land.png")   # W1's land, 960 x 540 (4K / 4)
_LAND = []


def _land():
    """W1's land (no lakes) as a 540 x 960 bool array, 4K px / 4; None if the file is missing (no land check)."""
    if not _LAND:
        try:
            _LAND.append(np.asarray(Image.open(LAND).convert("L")) > 127)
        except OSError:
            _LAND.append(None)
    return _LAND[0]

# (lat, lon, where): open land, spread over the world; the kids hunt for him
SPOTS = [
    (72.0, -40.0, "Greenland ice"), (66.5, 20.0, "Norrland"), (66.0, 105.0, "Siberia"), (63.0, 130.0, "Yakutia"),
    (48.0, 68.0, "Kazakh steppe"), (43.5, 104.0, "Gobi"), (33.0, 87.0, "Tibet"), (19.5, 49.0, "Arabia"),
    (24.0, 26.0, "Sahara"), (26.0, 2.0, "Algerian Sahara"), (-12.0, 18.0, "Angola"),
    (-22.5, 22.0, "Kalahari"), (-6.0, 35.0, "Tanzania"), (18.0, 77.0, "Deccan"),
    (-25.0, 128.0, "Australian outback"), (-23.0, 145.0, "Queensland"), (-80.0, 30.0, "Antarctica"),
    (-47.5, -70.0, "Patagonia"), (-20.0, -67.5, "Altiplano"), (-5.0, -62.0, "Amazon"), (-12.0, -45.0, "Brazilian highlands"),
    (27.0, -106.0, "Sierra Madre"), (40.5, -100.0, "Great Plains"), (62.0, -100.0, "Canadian tundra"),
    (64.5, -152.0, "Alaska"), (54.0, -62.0, "Labrador"),
]
POLE = (84.5, 0.0)                     # Santa: just below the pole line, where W1 draws the top of the world
UTC_OFFSET_H = 1                       # Sweden in December
TOMTE_H, SANTA_W = 46, 240             # 4K px


def swedish_date(t):
    return (t + dt.timedelta(hours=UTC_OFFSET_H)).date() if t.tzinfo else (t + dt.timedelta(hours=UTC_OFFSET_H)).date()


def today(t):
    """("tomte", (lat, lon, where)) on 1-23 December, ("santa", POLE) on the 24th, else None."""
    d = swedish_date(t)
    if d.month != 12 or d.day > 24:
        return None
    if d.day == 24:
        return "santa", POLE + ("North Pole",)
    order = list(SPOTS)
    random.Random(d.year * 7919 + 12).shuffle(order)
    return "tomte", order[d.day - 1]


def _vec(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))


def _rects(pl):
    """Every lettered or drawn box of the map's places file (labels letter by letter, city names, ornaments) as
    (x0, y0, x1, y1) in 4K px."""
    out = []
    for x, y, w, h in list(pl.get("boxes") or []) + list(pl.get("ornaments") or []):
        out.append((x, y, x + w, y + h))
    for p in pl.get("places") or []:
        if p.get("box"):
            x, y, w, h = p["box"]
            out.append((x, y, x + w, y + h))
        if p.get("dot"):
            out.append((p["dot"][0] - 5, p["dot"][1] - 5, p["dot"][0] + 5, p["dot"][1] + 5))
    return np.array(out, np.float32).reshape(-1, 4)


def _free(rects, x, y, w, h, up, pad=6, reach=110, land=None):
    """The point near (x, y) where a w x h sprite, anchored `up` of its height above the point, overlaps the least
    lettering (ink area), the nearest of those, standing on land (`land`: W1's land at 4K / 4; at least 90 % of the
    sprite's box on it). (x, y) itself when no candidate is on land."""
    best = None
    for r in range(0, reach + 1, 5):
        n = max(1, int(2 * math.pi * r / 8))
        for k in range(n):
            a = 2 * math.pi * k / n
            px, py = x + r * math.cos(a), y + r * math.sin(a)
            x0, y0, x1, y1 = px - w / 2 - pad, py - h * up - pad, px + w / 2 + pad, py + h * (1 - up) + pad
            if land is not None:
                cell = land[max(0, int((py - h * up) / 4)):max(1, int((py + h * (1 - up)) / 4)),
                            max(0, int((px - w / 2) / 4)):max(1, int((px + w / 2) / 4))]
                if cell.size == 0 or cell.mean() < 0.9:
                    continue
            if len(rects):
                ow = np.clip(np.minimum(rects[:, 2], x1) - np.maximum(rects[:, 0], x0), 0, None)
                oh = np.clip(np.minimum(rects[:, 3], y1) - np.maximum(rects[:, 1], y0), 0, None)
                ink = float((ow * oh).sum())
            else:
                ink = 0.0
            score = ink + 0.5 * r
            if best is None or score < best[0]:
                best = (score, px, py)
    return (best[1], best[2]) if best else (x, y)


def _pole_spot(rects, grid, w=SANTA_W, h=110):
    """Where along the top of the world (the pole line, every longitude) Santa's sleigh fits clear of the names,
    nearest the middle of the map."""
    spots = []
    for lon in range(-175, 180, 5):
        p = grid.locate(_vec(POLE[0], lon))
        if not p:
            continue
        x, y = p[0], p[1] + 40
        x0, y0, x1, y1 = x - w / 2, y - h / 2, x + w / 2, y + h / 2
        hits = int(((rects[:, 0] < x1) & (rects[:, 2] > x0) & (rects[:, 1] < y1) & (rects[:, 3] > y0)).sum()) if len(rects) else 0
        spots.append((hits, abs(x - 1920), (x, y)))
    return min(spots)[2] if spots else None


def _ink(day):
    return tuple(int(a + (b - a) * day) for a, b in zip((235, 226, 205), (60, 42, 30)))


def _hatch(size, poly, step, angle, color, width):
    """Parallel engraved lines `step` apart at `angle` (degrees), clipped to the polygon `poly`: an RGBA layer."""
    W, H = size
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    R = int(math.hypot(W, H))
    for o in range(-R, R, max(1, int(step))):
        cx, cy = W / 2 - sa * o, H / 2 + ca * o
        d.line([(cx - ca * R, cy - sa * R), (cx + ca * R, cy + sa * R)], fill=color, width=width)
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(poly, fill=255)
    lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.split()[3]), np.asarray(m))))
    return lay


# the map's own inks (labels.py): engraving brown, paper, the country red, the range brown
T_INK, T_PAPER, T_RED, T_BROWN = (58, 40, 28), (243, 235, 214), (150, 58, 44), (84, 56, 36)
T_WOOL, T_WOOL_D, T_SKIN, T_LAMP = (168, 160, 146), (128, 120, 108), (214, 160, 130), (232, 200, 128)


def tomte_sprite(h=TOMTE_H, lantern=0.0):
    """The gråtomte as a small engraved figure in the map's inks, h px tall: grey wool coat shaded by hatching,
    the cap in the map's muted red, a paper-white beard over a round nose, and a lantern (its glow `lantern` 0..1,
    for the night side). RGBA, drawn at 8x and reduced, so the lines come out hair-thin like the map's."""
    k = 8
    S = h * k / 140.0                   # design units: 140 tall, 110 wide
    M = 16                              # margin (design units) so the lantern glow fades out inside the canvas
    Wd, Hd = int((110 + 2 * M) * S), int((140 + 2 * M) * S)
    im = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    P = lambda pts: [((px + M) * S, (py + M) * S) for px, py in pts]
    E = lambda x0, y0, x1, y1: [(x0 + M) * S, (y0 + M) * S, (x1 + M) * S, (y1 + M) * S]
    ink = T_INK + (255,)
    lw, hw = max(1, int(1.6 * S)), max(1, int(0.9 * S))      # outline, hatching
    if lantern > 0:                     # warm glow round the lantern, under everything
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse(E(62, 72, 112, 122), fill=(255, 200, 110, int(140 * lantern)))
        im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(8 * S)))
    d = ImageDraw.Draw(im)
    for i in range(5):                  # ground: a few short engraved strokes, as the map draws terrain
        y = 133 + i * 2.2
        d.line(P([(30 + i * 5, y), (82 - i * 5, y)]), fill=T_INK + (150 - i * 22,), width=hw)

    def shape(poly, fill, hatch=None, outline=True):
        nonlocal im, d
        pts = P(poly)
        d.polygon(pts, fill=fill + (255,))
        if hatch:
            im = Image.alpha_composite(im, _hatch(im.size, pts, hatch[0] * S, hatch[1], T_INK + (hatch[2],), hw))
            d = ImageDraw.Draw(im)
        if outline:
            d.line(pts + pts[:1], fill=ink, width=lw, joint="curve")

    boot = [(28, 122), (52, 122), (53, 131), (26, 131)]
    shape(boot, T_BROWN, (3.2, 0, 150))
    shape([(56, 122), (80, 122), (83, 131), (56, 131)], T_BROWN, (3.2, 0, 150))
    coat = [(32, 64), (76, 64), (88, 124), (20, 124)]
    shape(coat, T_WOOL, (4.2, 65, 110))
    shape([(20, 124), (54, 124), (52, 92), (32, 64)], T_WOOL_D, (3.0, 65, 120), outline=False)   # the shaded side
    d.line(P(coat + coat[:1]), fill=ink, width=lw, joint="curve")
    d.line(P([(54, 96), (54, 123)]), fill=ink, width=hw)
    shape([(23, 104), (85, 104), (86, 110), (22, 110)], T_BROWN)                                   # belt
    shape([(32, 70), (20, 100), (29, 104), (39, 82)], T_WOOL_D, (3.0, 65, 120))                    # arms
    shape([(74, 70), (86, 92), (79, 96), (68, 82)], T_WOOL_D, (3.0, 65, 120))
    d.ellipse(E(17, 97, 29, 107), fill=T_RED + (255,), outline=ink, width=lw)                     # mitten
    d.line(P([(84, 90), (84, 96)]), fill=ink, width=lw)                                           # lantern
    shape([(78, 97), (91, 97), (91, 112), (78, 112)], T_LAMP if lantern <= 0 else (250, 218, 140))
    d.line(P([(84.5, 97), (84.5, 112)]), fill=ink, width=hw)
    shape([(76, 97), (84.5, 91), (93, 97)], T_INK)
    beard = [(30, 50), (80, 50), (76, 76), (64, 96), (55, 102), (46, 96), (34, 76)]
    shape(beard, T_PAPER)
    for x0, x1 in ((42, 48), (50, 52), (60, 57), (68, 62)):                                       # beard strands
        d.line(P([(x0, 62), (x1 + (x1 - x0) * 0.3, 92)]), fill=T_INK + (110,), width=hw)
    cap = [(26, 54), (84, 54), (74, 22), (60, 6), (44, 2), (14, 18), (12, 30), (30, 22), (36, 40)]
    shape(cap, T_RED, (3.4, -30, 120))
    d.line(P([(44, 6), (58, 30), (62, 52)]), fill=T_INK + (160,), width=hw)                        # its fold
    d.ellipse(E(8, 25, 18, 35), fill=T_RED + (255,), outline=ink, width=lw)                       # tassel
    shape([(22, 47), (88, 47), (88, 57), (22, 57)], T_RED, (2.4, 0, 150))                          # brim
    d.ellipse(E(47, 51, 63, 65), fill=T_SKIN + (255,), outline=ink, width=lw)                     # nose
    d.arc(E(50, 54, 57, 61), 200, 300, fill=T_PAPER + (255,), width=hw)
    return im.resize((max(1, Wd // k), max(1, Hd // k)), Image.LANCZOS)


def santa_sprite(w=SANTA_W, glow=0.0):
    """Santa in his sleigh with a sack of presents and two reindeer (the first with a red nose) on a patch of snow
    by the striped pole, engraved like the tomte: the map's inks, hatched shading, hair-thin outlines. w px wide.
    glow 0..1: a warm light round the sleigh and the red nose, for the night side. RGBA, drawn at 8x and reduced."""
    k = 8
    S = w * k / 300.0                   # design units: 300 wide, 130 tall
    M = 24                              # margin (design units) so the glow fades out inside the canvas
    Wd, Hd = int((300 + 2 * M) * S), int((130 + 2 * M) * S)
    im = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
    P = lambda pts: [((px + M) * S, (py + M) * S) for px, py in pts]
    E = lambda x0, y0, x1, y1: [(x0 + M) * S, (y0 + M) * S, (x1 + M) * S, (y1 + M) * S]
    ink = T_INK + (255,)
    lw, hw = max(1, int(1.6 * S)), max(1, int(0.9 * S))
    gold, green, blue, snow = (196, 158, 84), (104, 124, 84), (82, 104, 128), (52, 74, 92)
    if glow > 0:
        g = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse(E(150, 20, 300, 130), fill=(255, 205, 120, int(110 * glow)))
        ImageDraw.Draw(g).ellipse(E(6, 52, 30, 76), fill=(255, 80, 50, int(190 * glow)))
        im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(9 * S)))
    d = ImageDraw.Draw(im)

    def shape(poly, fill, hatch=None, outline=True, ellipse=None):
        nonlocal im, d
        if ellipse:
            m = Image.new("L", im.size, 0)
            ImageDraw.Draw(m).ellipse(E(*ellipse), fill=255)
            pts = None
            d.ellipse(E(*ellipse), fill=fill + (255,))
        else:
            pts = P(poly)
            d.polygon(pts, fill=fill + (255,))
        if hatch:
            if pts is None:
                x0, y0, x1, y1 = ellipse
                pts = P([(x0 + (x1 - x0) / 2 + (x1 - x0) / 2 * math.cos(t / 16 * math.pi),
                          y0 + (y1 - y0) / 2 + (y1 - y0) / 2 * math.sin(t / 16 * math.pi)) for t in range(32)])
            im = Image.alpha_composite(im, _hatch(im.size, pts, hatch[0] * S, hatch[1], T_INK + (hatch[2],), hw))
            d = ImageDraw.Draw(im)
        if outline:
            if ellipse:
                d.ellipse(E(*ellipse), outline=ink, width=lw)
            else:
                d.line(pts + pts[:1], fill=ink, width=lw, joint="curve")

    # snow: paper with the map's water-lining, in the sea ink
    shape(None, T_PAPER, ellipse=(10, 108, 296, 128))
    for i, (x0, x1) in enumerate(((40, 266), (70, 236), (110, 196))):
        d.line(P([(x0, 113 + i * 4.5), (x1, 113 + i * 4.5)]), fill=snow + (120 - i * 25,), width=hw)
    # the pole: paper with red bands, a gilt ball and a pennant
    shape([(270, 40), (276, 40), (276, 116), (270, 116)], T_PAPER)
    for yy in range(46, 112, 12):
        shape([(270, yy), (276, yy - 4), (276, yy + 2), (270, yy + 6)], T_RED, outline=False)
    d.line(P([(270, 40), (276, 40), (276, 116), (270, 116), (270, 40)]), fill=ink, width=lw)
    shape([(276, 40), (296, 46), (276, 52)], gold, (2.6, 0, 120))
    shape(None, gold, ellipse=(268, 34, 278, 44))

    def reindeer(x, nose):
        for x0, x1 in ((6, 2), (14, 16), (36, 34), (44, 48)):              # legs
            d.line(P([(x + x0, 92), (x + x1, 112)]), fill=ink, width=lw * 2)
        shape([(x + 2, 82), (x - 6, 62), (x + 4, 58), (x + 12, 80)], T_BROWN, (3.0, 60, 130))   # neck
        shape(None, T_BROWN, (3.0, 60, 130), ellipse=(x, 74, x + 50, 98))                         # body
        shape(None, T_BROWN, ellipse=(x - 14, 54, x + 6, 68))                                     # head
        for a_ in ((-2, 56, -8, 40, -16, 36), (2, 56, 4, 38, 12, 32)):                            # antlers
            d.line(P([(x + a_[0], a_[1]), (x + a_[2], a_[3]), (x + a_[4], a_[5])]), fill=ink, width=lw)
            d.line(P([(x + a_[2], a_[3] + 6), (x + a_[2] + (a_[4] - a_[2]) * 0.9, a_[3] + 2)]), fill=ink, width=lw)
        d.ellipse(E(x - 4, 58, x - 1, 61), fill=ink)
        shape(None, (196, 60, 44) if nose else T_INK, ellipse=(x - 18, 60, x - 10, 67))
        d.line(P([(x + 50, 84), (x + 66, 86)]), fill=ink, width=hw)                               # harness
    reindeer(20, True)
    reindeer(88, False)
    d.line(P([(140, 86), (160, 88)]), fill=ink, width=hw)
    # sleigh: the map's red, hatched, with gilt runners and curl
    d.line(P([(150, 114), (258, 114)]), fill=ink, width=lw * 2)
    d.arc(E(140, 100, 160, 120), 90, 270, fill=ink, width=lw * 2)
    d.line(P([(172, 104), (172, 114)]), fill=ink, width=lw * 2)
    d.line(P([(240, 104), (240, 114)]), fill=ink, width=lw * 2)
    shape([(156, 70), (166, 104), (252, 104), (262, 62), (236, 72), (190, 72), (176, 60)], T_RED, (3.4, -30, 120))
    d.line(P([(166, 98), (250, 98)]), fill=gold + (255,), width=lw)
    shape(None, T_RED, ellipse=(150, 58, 166, 74))
    # the sack of presents behind Santa
    shape(None, T_BROWN, (3.0, 60, 130), ellipse=(222, 30, 268, 76))
    shape([(230, 22), (244, 22), (244, 36), (230, 36)], green, (2.4, 45, 110))
    shape([(246, 18), (258, 18), (258, 34), (246, 34)], blue, (2.4, -45, 110))
    d.line(P([(237, 22), (237, 36)]), fill=gold + (255,), width=hw)
    d.line(P([(252, 18), (252, 34)]), fill=gold + (255,), width=hw)
    # Santa: red coat with paper-white trim, belt, beard, hat and pompom; reins in his mitten
    shape(None, T_RED, (3.4, -30, 110), ellipse=(184, 44, 230, 92))
    shape([(186, 66), (228, 66), (228, 72), (186, 72)], T_INK, outline=False)
    d.rectangle(E(202, 65, 210, 73), outline=gold + (255,), width=hw)
    shape([(196, 58), (176, 70), (170, 78), (178, 80), (198, 68)], T_RED, (3.0, -30, 110))
    shape(None, T_PAPER, ellipse=(166, 74, 176, 84))
    d.line(P([(170, 80), (150, 86)]), fill=ink, width=hw)
    shape(None, T_SKIN, ellipse=(190, 22, 222, 50))
    shape([(188, 36), (224, 36), (218, 60), (206, 68), (194, 60)], T_PAPER)
    for x0, x1 in ((196, 199), (204, 205), (212, 210)):
        d.line(P([(x0, 46), (x1, 62)]), fill=T_INK + (110,), width=hw)
    shape(None, (200, 128, 104), ellipse=(198, 32, 206, 40))
    d.ellipse(E(198, 27, 201, 30), fill=ink)
    shape([(188, 26), (224, 26), (214, 4), (196, 2), (178, 14)], T_RED, (3.0, -30, 120))
    shape([(186, 22), (226, 22), (226, 30), (186, 30)], T_PAPER)
    shape(None, T_PAPER, ellipse=(170, 8, 182, 20))
    return im.resize((max(1, Wd // k), max(1, Hd // k)), Image.LANCZOS)


def _halo(sp, day):
    """A soft paper glow under the sprite on the day side (it reads on busy linework), a faint dark one at night."""
    a = sp.split()[3].filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3))
    col = (244, 236, 214) if day >= 0.5 else (8, 10, 18)
    h = Image.new("RGBA", sp.size, col + (0,))
    h.putalpha(a.point(lambda v: int(v * (0.75 if day >= 0.5 else 0.6))))
    return Image.alpha_composite(h, sp)


_SPOT = {}                              # (date, kind) -> (x, y): the day's spot, worked out once


def spot(t, grid, places):
    """(kind, where, x, y) for the Swedish day of t, or None. places(): the political World's places file (W1.json:
    its label and ornament boxes), the same lettering on every W1 map, so the spot is the same on all of them and
    all day long, sun or no sun."""
    what = today(t)
    if what is None:
        return None
    kind, (lat, lon, where) = what
    key = (swedish_date(t), kind)
    if key not in _SPOT:
        rects = _rects(places())
        if kind == "santa":
            at = _pole_spot(rects, grid)
        else:
            p = grid.locate(_vec(lat, lon))
            at = _free(rects, p[0], p[1], 48, TOMTE_H * 1.1, 0.8, land=_land()) if p else None
        _SPOT.clear()
        _SPOT[key] = at
    at = _SPOT[key]
    return (kind, where) + tuple(at) if at else None


def draw(pic, map_id, t, grid, dayness, places):
    """Draw today's tomte (or Santa) on a W1 picture. dayness(x, y) -> 0..1 (lantern and glow by night, a paper
    halo by day); places: see spot(). Returns (kind, where) or None."""
    if not str(map_id).startswith("W1"):
        return None
    s = spot(t, grid, places)
    if s is None:
        return None
    kind, where, x, y = s
    lit = dayness(x, y)
    sp = santa_sprite(glow=1 - lit) if kind == "santa" else tomte_sprite(lantern=1 - lit)
    sp = _halo(sp, lit)
    pic.paste(sp, (int(round(x - sp.width / 2)), int(round(y - sp.height * (0.5 if kind == "santa" else 0.85)))), sp)
    return kind, where


if __name__ == "__main__":
    import os
    import sys
    from . import render
    year = int(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today().year
    for day in range(1, 25):
        t = dt.datetime(year, 12, day, 11, 0, tzinfo=dt.timezone.utc)
        print(day, today(t))
    out = os.environ.get("OUT", ".")
    tomte_sprite(400).save(os.path.join(out, "tomte_big.png"))
    santa_sprite(900, glow=1).save(os.path.join(out, "santa_big.png"))

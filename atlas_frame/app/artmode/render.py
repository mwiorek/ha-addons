"""One Art Mode picture: a 4K map lit by the sun of a given moment, with the moon, as JPEG bytes.
Needs only numpy and Pillow, the day and night 4K JPEGs, and the map's grid (artmode/grids.py).

    python -m artmode.render R1 2026-11-16T15:30 [--mode follow|home|day|night] [-o out.jpg] [--time]

Modes: follow (each spot lit by its own sun), home (the whole map lit by the sun at home: Home
Assistant's location in the add-on, Stockholm by default), day and night (held). The moon is drawn where it is overhead, with its lit side towards the sun, and its
ground track for 12 hours either side; on maps it is not over, it stands on its arc as seen from the centre of
that map, while it is up there: along the bottom where it crosses the sky to the south (Europe), along the top where
it crosses to the north (Australia), east on the right as on the map, higher in the sky further in (sky_place).
It is drawn over any panel; input_boolean.atlas_frame_moon turns it off.
"""
import argparse
import io
import math
import os
import time

import numpy as np
from PIL import Image

from . import ephem, files

HERE = os.path.dirname(os.path.abspath(__file__))
MAPS = os.environ.get("ATLAS_MAPS", os.path.join(os.path.dirname(HERE), "renders"))
GRIDS = os.environ.get("ATLAS_GRIDS", os.path.join(HERE, "grids"))
W, H = 3840, 2160
HOME = (59.33, 18.07)                     # Stockholm, as daynight.HOME
DAY_EL, NIGHT_EL = 6.0, -10.0             # full day above +6 deg of sun, full night below -10 (into nautical twilight): mid-fade at -2 deg. Was +4/-6 until 2026-12-02 (user: the edge felt hard)
LO, SPAN = math.sin(math.radians(NIGHT_EL)), math.sin(math.radians(DAY_EL)) - math.sin(math.radians(NIGHT_EL))
MOON_R = 30                               # 4K px
INK = np.array([239, 230, 207], np.float32)       # lit moon
DARK = np.array([29, 39, 64], np.float32)         # unlit moon, the night map's sea
RIM = np.array([226, 214, 186], np.float32)       # the night map's label ink: rim and track at night
BROWN = np.array([84, 60, 42], np.float32)        # dark ink on the day map's paper: rim and track by day
CHUNK = 270                               # rows blended at a time: keeps memory near 30 MB


def _smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def _load_grid(map_id):
    """The map's grid: from the first source with a good one (artmode/files.py)."""
    for src, path in files.candidates("grids", f"{map_id}.npz", GRIDS):
        if not os.path.exists(path):
            continue
        try:
            z = np.load(path)
            if z["v"].shape[0] != 3 or z["ok"].shape != z["v"].shape[1:]:
                raise ValueError("unexpected shape")
            files.SOURCES[f"{map_id} grid"] = src
            return z
        except Exception as e:
            files.PROBLEMS.append(f"{map_id} grid from {src}: {e.__class__.__name__}")
    raise FileNotFoundError(f"no grid for {map_id}")


def _load_map(name):
    """A 4K map picture ("R1_4k") as an RGB array: from the first source (artmode/files.py) with a
    complete one of the right size, its lossless .png before its .jpg."""
    for src, path in files.picture_candidates(name, MAPS):
        if not os.path.exists(path):
            continue
        try:
            im = Image.open(path)
            im.load()
            if im.size != (W, H):
                raise ValueError(f"{im.size[0]} x {im.size[1]}, not {W} x {H}")
            files.SOURCES[name] = src
            files.KINDS[name] = os.path.splitext(path)[1][1:]
            return np.asarray(im.convert("RGB"))
        except Exception as e:
            files.PROBLEMS.append(f"{os.path.basename(path)} from {src}: {e.__class__.__name__}: {e}")
    raise FileNotFoundError(f"no picture {name}")


def _grid_of(map_id, shown):
    """The grid of `map_id`, else of the map it is drawn as (a snow id shown as its map with the snow layer)."""
    try:
        return Grid(map_id)
    except FileNotFoundError:
        return Grid(shown)


def _angle(a, b):
    """Angle (radians) between two unit vectors, from their chord: exact for the tiny angles of a city map's cells,
    where acos of the dot product rounds to nought."""
    d = np.asarray(a, np.float64) - np.asarray(b, np.float64)
    return 2.0 * math.asin(min(1.0, math.sqrt(float((d * d).sum())) / 2.0))


class Grid:
    def __init__(self, map_id):
        z = _load_grid(map_id)
        files_ = getattr(z, "files", ())
        if "lon" in files_:                          # a local map: its points as lon/lat (int16 is ~200 m, its cells
            la, lo = np.radians(z["lat"].astype(np.float64)), np.radians(z["lon"].astype(np.float64))   # ~60 m)
            self.v = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
        else:
            self.v = z["v"].astype(np.float32) / 32767   # 3 x GH x GW
        self.ok = z["ok"]
        self.gh, self.gw = self.ok.shape
        # a local map's grid also holds its land and fresh-water shares (0..255): its 1 km snow and winter water
        self.land = z["land"].astype(np.float32) / 255 if "land" in files_ else None
        self.fresh = z["fresh"].astype(np.float32) / 255 if "fresh" in files_ else None
        self.discs = z["discs"].astype(np.float64) if "discs" in files_ else None   # the polar pair (P1): its circles, 4K
        # angle between neighbouring cells across the middle: how close a point must be to count as on the map
        i0 = self.gw // 2 if self.discs is None else int(self.discs[0][0] * self.gw / W)     # its middle: a disc's
        c = self.v[:, self.gh // 2, i0 - 1:i0 + 1]
        self.cell = _angle(c[:, 0], c[:, 1])
        m = self.v[:, self.gh // 2, self.gw // 2]                 # the map's centre: where its sky is seen from
        self.centre = (math.degrees(math.asin(max(-1.0, min(1.0, float(m[2]))))),
                       math.degrees(math.atan2(float(m[1]), float(m[0]))))

    def _spacing(self, j, i):
        """Angle (radians) between this grid cell and its farthest direct neighbour: how far apart
        the samples are here. It varies a lot across a map (the World's cells are much wider at 60
        degrees than at the equator), so the on-map test uses it locally."""
        c, worst = self.v[:, j, i], 0.0
        for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            jj, ii = j + dj, i + di
            if 0 <= jj < self.gh and 0 <= ii < self.gw:
                worst = max(worst, _angle(c, self.v[:, jj, ii]))
        return worst

    def weight(self, s):
        """Day weight 0..1 on the grid for the sun direction s."""
        return _smooth((self.v[0] * s[0] + self.v[1] * s[1] + self.v[2] * s[2] - LO) / SPAN)

    def locate(self, p):
        """4K pixel (x, y) of the globe point p (unit vector), or None if it is not on this map."""
        d = self.v[0] * p[0] + self.v[1] * p[1] + self.v[2] * p[2]
        d = np.where(self.ok, d, -2)
        j, i = np.unravel_index(int(np.argmax(d)), d.shape)
        if d[j, i] < math.cos(self._spacing(j, i) * 1.5):
            return None
        return (i + 0.5) * W / self.gw, (j + 0.5) * H / self.gh


# Twilight (2026-12-02, user: the day/night edge felt hard). A straight RGB cross-fade from the warm day paper to
# the blue night sea passes through olive grey; the band is now blended in OKLab, which keeps the colour and walks
# the lightness evenly, with a faint amber-rose dusk wash at its middle (w ~0.45, sun ~ -1 deg) to tie the warm day
# to the cool night. Pixels fully day or fully night are copied as before.
TWILIGHT = np.array([214, 140, 104], np.float32)
TINT, TINT_AT, TINT_W = 0.14, 0.45, 0.24
_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]], np.float32)
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]], np.float32)
_M2i, _M1i = np.linalg.inv(_M2).astype(np.float32), np.linalg.inv(_M1).astype(np.float32)


def _oklab(rgb):
    c = rgb / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return np.cbrt(c @ _M1.T) @ _M2.T


def _rgb(lab):
    c = np.clip((lab @ _M2i.T) ** 3 @ _M1i.T, 0, 1)
    c = np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
    return c * 255.0


_TW = _oklab(TWILIGHT[None])[0]


def _sheet(discs, y0, y1):
    """The share of each 4K pixel of rows y0..y1 that lies on the sheet round the discs (1 off them, 0 on them)."""
    yy, xx = np.mgrid[y0:y1, 0:W].astype(np.float32) + 0.5
    out = np.ones(yy.shape, np.float32)
    for cx, cy, r in discs:
        out = np.minimum(out, np.clip(np.hypot(xx - cx, yy - cy) - r + 0.5, 0, 1))
    return out


def _lit(day, night, w, sheet=None):
    """day where w = 1, night where w = 0, and between them an OKLab blend with the dusk wash; w upscaled from the
    grid to 4K, in strips. sheet: (discs, day weight) of a map whose paper round its discs has a light of its own."""
    wimg = Image.fromarray(w.astype(np.float32), "F").resize((W, H), Image.BICUBIC)
    wbig = np.clip(np.asarray(wimg), 0, 1)
    out = np.empty((H, W, 3), np.uint8)
    for y in range(0, H, CHUNK):
        ws = wbig[y:y + CHUNK]
        if sheet is not None:
            off = _sheet(sheet[0], y, min(H, y + CHUNK))
            ws = ws * (1 - off) + sheet[1] * off
        o = np.where((ws >= 0.5)[..., None], day[y:y + CHUNK], night[y:y + CHUNK])
        band = (ws > 0.002) & (ws < 0.998)
        if band.any():
            t = ws[band][:, None]
            lab = _oklab(night[y:y + CHUNK][band].astype(np.float32)) * (1 - t) + \
                _oklab(day[y:y + CHUNK][band].astype(np.float32)) * t
            k = TINT * np.exp(-((t - TINT_AT) / TINT_W) ** 2)
            lab = lab + (_TW - lab) * k * np.array([0.35, 1, 1], np.float32)   # mostly hue: the lightness keeps its walk
            o[band] = np.clip(_rgb(lab) + 0.5, 0, 255).astype(np.uint8)
        out[y:y + CHUNK] = o
    return out


def _ink(day):
    """Rim and track colour for a spot that is `day` (0..1) lit: pale ink at night, brown by day."""
    return RIM * (1 - day) + BROWN * day


def _disc(img, x, y, k, angle, day):
    """Draw the moon at 4K pixel (x, y) as a phase symbol: k = lit fraction, angle = screen direction
    of the bright limb (radians, y down), day = how lit the map is there (sets the rim's ink).
    Supersampled 4x for clean edges."""
    r, ss = MOON_R, 4
    half = r + 3
    x0, y0 = int(round(x)) - half, int(round(y)) - half
    if x0 < 0 or y0 < 0 or x0 + 2 * half >= W or y0 + 2 * half >= H:
        return
    n = 2 * half * ss
    g = (np.arange(n) + 0.5) / ss - half + (int(round(x)) - x)
    gx, gy = np.meshgrid(g, (np.arange(n) + 0.5) / ss - half + (int(round(y)) - y))
    ca, sa = math.cos(angle), math.sin(angle)
    u, v = gx * ca + gy * sa, -gx * sa + gy * ca          # u points at the sun
    rr = u * u + v * v
    inside = rr <= r * r
    lit = inside & (u >= (1 - 2 * k) * np.sqrt(np.maximum(r * r - v * v, 0)))
    rim = (rr <= (r + 1.5) ** 2) & ~inside

    def down(m):
        return m.reshape(2 * half, ss, 2 * half, ss).mean((1, 3))[..., None].astype(np.float32)

    a_in, a_lit, a_rim = down(inside), down(lit), down(rim)
    patch = img[y0:y0 + 2 * half, x0:x0 + 2 * half].astype(np.float32)
    col = DARK * (a_in - a_lit) + INK * a_lit                 # colour where the disc is
    patch = patch * (1 - a_in) + col
    rim_a = 0.6 + 0.3 * day                                   # the rim carries the shape on light paper
    patch = patch * (1 - rim_a * a_rim) + rim_a * _ink(day) * a_rim
    img[y0:y0 + 2 * half, x0:x0 + 2 * half] = np.clip(patch + 0.5, 0, 255).astype(np.uint8)


def _dot(img, x, y, alpha, color, r=2.2):
    xi, yi = int(x), int(y)
    if not (4 <= xi < W - 4 and 4 <= yi < H - 4):
        return
    gy, gx = np.mgrid[yi - 3:yi + 4, xi - 3:xi + 4]
    a = (alpha * np.clip(r + 0.5 - np.hypot(gx + 0.5 - x, gy + 0.5 - y), 0, 1))[..., None]
    img[yi - 3:yi + 4, xi - 3:xi + 4] = (img[yi - 3:yi + 4, xi - 3:xi + 4] * (1 - a) + color * a).astype(np.uint8)


def sky_x(az_deg, lo=0.0, hi=1.0, side="bottom"):
    """4K x of a sky direction on the moon's arc on a map the moon is not over: east on the right and west on the
    left, as on the map itself (user 2026-11-26: a moon rising in the east, seen from the window, stands at the map's
    eastern edge). The middle is the way the moon crosses the sky: south on the bottom arc (Europe), north on the top
    arc (Australia); the arc spans 135 degrees either side of it, a direction behind that is held at the edge on its
    side. lo, hi: how far past the edges it may go (the sun, which only aims the moon's bright limb, may be off it)."""
    mid = 180.0 if side == "bottom" else 0.0
    d = (mid - az_deg + 180.0) % 360.0 - 180.0         # degrees from the middle, anticlockwise (seen from above)
    f = 0.5 + (d if side == "bottom" else -d) / 270.0  # east is anticlockwise of south, clockwise of north
    return W * (0.10 + 0.80 * min(hi, max(lo, f)))


EDGE, REACH = 0.08, 0.22         # the horizon's distance from the arc's edge, and how far in 60 degrees up takes it


def sky_side(m, centre):
    """"bottom" when the moon crosses the sky south of the map's centre (it then rises, arcs and sets over the
    southern horizon: Europe), "top" when it crosses north of it (Australia); in the tropics it changes with the
    moon's month. From its declination against the centre's latitude, so it holds for the whole night."""
    dec = math.degrees(math.asin(max(-1.0, min(1.0, float(m[2])))))
    return "bottom" if dec < centre[0] else "top"


def _sky_y(alt, side):
    """4K y of an altitude (radians) on the arc: the horizon at the map's edge on that side, higher in the sky
    further in towards the middle."""
    d = EDGE + REACH * alt / math.radians(60)
    return H * (1 - d) if side == "bottom" else H * d


def sky_place(m, s, centre):
    """(x, y, bright-limb angle) of the moon (unit vector m) on its arc as seen from `centre` (lat, lon), with the sun
    s; None while it is below the horizon there. The arc runs along the map's southern edge when the moon crosses the
    sky to the south (the bottom: Europe), along the northern edge when it crosses to the north (the top: Australia);
    east on the right either way, the moon further in from the edge the higher it stands."""
    seen = ephem.place_vec(*centre)
    alt = ephem.elevation(m, seen)
    if alt <= 0:
        return None
    side = sky_side(m, centre)
    x = sky_x(math.degrees(ephem.azimuth(m, *centre)), side=side)
    y = _sky_y(min(alt, math.radians(60)), side)
    return x, y, limb_as_seen(m, s, seen)


def limb_as_seen(m, s, place):
    """Screen angle (radians, 0 = right, pi/2 = down) of the moon's bright limb as someone at `place` sees it when
    they look at it: the sun's direction across the sky from the moon, with up the way to the zenith and right their
    right hand. The arc lays east on the right, a mirror of the southern sky as seen from the ground, so the limb is
    not aimed at the sun's place on the arc: that drew the crescent the wrong way round (user 2026-11-26)."""
    dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
    pm = dot(place, m)
    up = [place[i] - pm * m[i] for i in range(3)]                 # the zenith, across the sky from the moon
    n = math.sqrt(dot(up, up)) or 1.0
    up = [c / n for c in up]
    right = [m[1] * up[2] - m[2] * up[1], m[2] * up[0] - m[0] * up[2], m[0] * up[1] - m[1] * up[0]]   # m x up
    sm = dot(s, m)
    d = [s[i] - sm * m[i] for i in range(3)]                       # the sun, across the sky from the moon
    return math.atan2(-dot(d, up), dot(d, right))


def _toward(grid, p, q, step=0.01):
    """Screen direction (radians, y down) from globe point p towards globe point q."""
    a = grid.locate(p)
    pq = [b - (sum(x * y for x, y in zip(p, q))) * a_ for a_, b in zip(p, q)]    # q minus its part along p
    norm = math.sqrt(sum(c * c for c in pq)) or 1.0
    p2 = [a_ * math.cos(step) + c / norm * math.sin(step) for a_, c in zip(p, pq)]
    b = grid.locate(p2)
    if a is None or b is None or (a == b):
        return 0.0
    return math.atan2(b[1] - a[1], b[0] - a[0])


_BASE = []


def _moon_base():
    """The engraved moon (assets/moon.png, or ATLAS_MOON), loaded once; None if it is missing."""
    if not _BASE:
        from . import moonart
        try:
            _BASE.append(moonart.load_base())
        except (OSError, ValueError):
            _BASE.append(None)
    return _BASE[0]


def _paste_moon(pic, t, k, at, day):
    """The engraved moon at its true size and phase: dimmed (earthshine) on the night side, cut out
    and re-toned blue-white on the day side, cross-faded through twilight by the day weight under it."""
    from . import moonart
    x, y, angle = at
    base, d = _moon_base(), moonart.diameter(t)
    layers_ = []
    if day < 1:
        layers_.append((moonart.sprite(base, d, k, angle, "dimmed"), 1 - day))
    if day > 0:
        layers_.append((moonart.day_moon(base, d, k, angle, "cool"), day))
    for sp, weight in layers_:
        if weight < 1:
            a = sp.split()[3].point(lambda v, w=weight: int(v * w))
            sp.putalpha(a)
        pic.paste(sp, (int(round(x - sp.width / 2)), int(round(y - sp.height / 2))), sp)


class Context:
    """What a data layer gets to draw with (artmode/layers.py)."""

    def __init__(self, map_id, t, grid, w, data):
        self.map_id, self.t, self.grid, self.w, self.data = map_id, t, grid, w, data

    def dayness(self, x, y):
        """How lit the map is at 4K pixel (x, y), 0 night to 1 day."""
        g = self.grid
        return float(self.w[min(g.gh - 1, max(0, int(y * g.gh / H))), min(g.gw - 1, max(0, int(x * g.gw / W)))])

    def ink(self, x, y):
        """Ink colour (r, g, b) that reads on the map at (x, y): brown on day paper, pale at night."""
        return tuple(int(c) for c in _ink(self.dayness(x, y)))


LAYER_ERRORS = []                          # filled by the last render(): layers that failed and were left out


def encode(pic, kind="jpg", quality=95):
    """The picture as file bytes: "png" lossless (fast setting: the files go over the LAN, not the
    internet), or "jpg" at `quality` with full-resolution colour (4:4:4), which keeps thin coloured
    lettering and borders sharp."""
    buf = io.BytesIO()
    if kind == "png":
        pic.save(buf, "PNG", compress_level=1)
    else:
        pic.save(buf, "JPEG", quality=quality, subsampling=0)
    return buf.getvalue()


def render(map_id, t, mode="follow", quality=95, **kw):
    """JPEG bytes of render_image(...)."""
    return encode(render_image(map_id, t, mode, **kw), "jpg", quality)


def render_image(map_id, t, mode="follow", home=HOME, layers=(), data=None, moon=True, tomte=True, snow=False):
    """The picture (PIL image) of map_id at time t (aware datetime). home = (lat, lon) for the
    home-light mode and for the paper round the polar discs (P1); layers draw data on top (artmode/layers.py), each given a Context with `data`.
    moon: False leaves the moon and its ground track off (input_boolean.atlas_frame_moon).
    tomte: on The World (W1 maps), 1-24 December, the daily gråtomte and Santa on Christmas Eve (artmode/tomte.py).
    snow: lay the day's snow and ice into a map shipped as layers (artmode/stack.py); a map without a snow sheet
    shows as it is. A snow map's id (R1S) with no calibration of its own is its map with the snow layer on."""
    LAYER_ERRORS.clear()
    from . import live, stack
    if snow and stack.snow_twin(map_id):        # a local map with its snow on: its live snow map (L1 -> L1S)
        map_id, snow = stack.snow_twin(map_id), False
    shown, forced = stack.resolve(map_id)
    grid = Grid(map_id) if shown == map_id else _grid_of(map_id, shown)
    s = ephem.sun_vec(t)
    at_home = float(_smooth((math.sin(ephem.elevation(s, ephem.place_vec(*home))) - LO) / SPAN))
    wmap = sheet = None
    if mode == "follow":
        w = wmap = grid.weight(s)
        if grid.discs is not None:              # the polar pair: each pole under its own sun, the paper under home's
            sheet = (grid.discs, at_home)
            w = np.where(grid.ok, w, np.float32(at_home))
    else:
        wh = at_home if mode == "home" else 1.0 if mode == "day" else 0.0
        w = np.full((grid.gh, grid.gw), wh, np.float32)

    if live.is_live(map_id):
        live_pics = live.pictures(map_id, grid, _load_map)
    elif stack.is_stacked(shown):       # ground (+ the day's snow), labels, panel
        live_pics = stack.pictures(shown, grid, (snow or forced) and stack.has_snow(shown))
    else:
        live_pics = None

    def load(f):                        # a live map's two sheets are coloured by the hour's data (artmode/live.py)
        return live_pics[f.endswith("N_4k")] if live_pics is not None else _load_map(f)
    if w.min() >= 1:
        img = load(f"{map_id}_4k").copy()
    elif w.max() <= 0:
        img = load(f"{map_id}N_4k").copy()
    else:
        img = _lit(load(f"{map_id}_4k"), load(f"{map_id}N_4k"), w if wmap is None else wmap, sheet)

    m = ephem.moon_vec(t)
    k = ephem.lit_fraction(t)
    here = grid.locate(m) if moon else None
    moon_at = None                      # (x, y, bright-limb angle) once placed

    def dayness(x, y):
        return float(w[min(grid.gh - 1, int(y * grid.gh / H)), min(grid.gw - 1, int(x * grid.gw / W))])

    if here:
        # ground track: where the moon is overhead 12 h before and after, a dot every 20 minutes
        for minutes in range(-720, 721, 20):
            if abs(minutes) < 60:
                continue
            q = grid.locate(ephem.moon_vec(t.fromtimestamp(t.timestamp() + minutes * 60, t.tzinfo)))
            if q:
                _dot(img, q[0], q[1], 0.55, _ink(dayness(*q)))
        moon_at = (here[0], here[1], _toward(grid, m, s))
    elif moon:
        # on its arc as seen from the map's centre: along the edge it crosses the sky on, east on the right, over
        # any panel there (user 2026-11-26)
        moon_at = sky_place(m, s, grid.centre if grid.discs is None else home)   # two poles: the sky at home

    if moon_at and _moon_base() is None:     # no moon picture: the inked phase symbol
        _disc(img, moon_at[0], moon_at[1], k, moon_at[2], dayness(moon_at[0], moon_at[1]))
    pic = Image.fromarray(img)
    if tomte and str(map_id).startswith("W1"):     # December on The World: the gråtomte, Santa on the 24th
        from . import tomte as _tomte
        try:
            from . import places as _places
            _tomte.draw(pic, map_id, t, grid, dayness, lambda: _places.load("W1"))
        except Exception as e:          # a December treat never stops the map
            LAYER_ERRORS.append(f"tomte left out: {e.__class__.__name__}: {e}")
    if moon_at and _moon_base() is not None:
        _paste_moon(pic, t, k, moon_at, dayness(moon_at[0], moon_at[1]))
    if layers:
        ctx = Context(map_id, t, grid, w, data or {})
        for layer in layers:
            try:
                layer.draw(pic, ctx)
            except Exception as e:      # a broken layer is left out; the map still goes up
                LAYER_ERRORS.append(f"{getattr(layer, 'name', 'layer')} left out: {e.__class__.__name__}: {e}")
    return pic


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("map")
    a.add_argument("when", help="UTC, e.g. 2026-11-16T15:30")
    a.add_argument("--mode", default="follow", choices=["follow", "home", "day", "night"])
    a.add_argument("-o", "--out")
    a.add_argument("--time", action="store_true", help="print how long it took")
    o = a.parse_args()
    t0 = time.perf_counter()
    data = render(o.map, ephem.utc(o.when), o.mode)
    dt = time.perf_counter() - t0
    if o.out:
        open(o.out, "wb").write(data)
    print(f"{o.map} {o.when} {o.mode}: {len(data) / 1e6:.1f} MB" + (f", {dt:.2f} s" if o.time else ""))

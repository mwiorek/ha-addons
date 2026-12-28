"""The live maps, made on the Home Assistant machine with numpy and Pillow only: the temperature maps, such as The
World (temperature now), W1L, a temperature sheet coloured by the current temperature; and the snow maps, The World
(snow and ice now), W1S, and Europe (snow and ice now), R1S, the political sheet with the day's snow and ice laid
over it from NOAA's IMS chart north of the equator (artmode/snow.py; one chart a day, about 450 KB) and NOAA's
GMASI chart south of it (artmode/gmasi.py; about 6 MB, only for a map that reaches the south); each looked for
every three hours and shared by every snow map; no chart, or none for a week: no snow in that hemisphere). The snow maps carry no key: the chart's date and the day's
areas are on the sensor (status). See snow_pictures.

A map is live when its <id>.live.json is found beside its pictures (the maps folder, my maps or the built-in maps,
artmode/files.py). All live maps colour from one fetch: the data is stored per source, not per map.

Every two hours (W1L.live.json refresh_s) the 2 m air temperature (land) and the surface temperature (sea) of the
NOAA GFS model come from the PacIOOS ERDDAP server as OPeNDAP binary (.dods: a text header, then big-endian
float32), 0.5 degree, about 2 MB. The forecast step nearest the middle of the coming two hours is asked for.

The pictures are rebuilt only when the data changes. live_build.py ships, per theme, three renders of the sheet
with a constant colour X (C11: land and sea at X1; C21: land at X2; C12: sea at X2). The colour enters the render
linearly, so the sheet for any colour field is

    C11 + (X_land - X1) (C21 - C11) / (X2 - X1) + (X_sea - X1) (C12 - C11) / (X2 - X1)

with X worked out on the add-on's 960 x 540 grid and scaled up to 4K. Labels, borders and panels do not change
between the three renders, so the colour never touches the ink. The legend's places get the hour's values.

When the server cannot be reached the last data is kept; data more than stale_s old (or none at all) gives way
to the 1970-2000 means (W1L.climate.npz), and the legend says so. The data is kept in ATLAS_DATA (/data in the
add-on), so a restart does not fetch again.
"""
import io
import json
import math
import os
import time
import urllib.error
import urllib.request

import numpy as np

from . import lang
from PIL import Image, ImageDraw, ImageFont

DATA = os.environ.get("ATLAS_DATA", "/data")
RETRY_S = 20 * 60                  # after a failed fetch, try again this much later (not every push)
TIMEOUT_S = 90
CACHE = {}                         # map id -> {"key", "pics": (day, night), "info"}
STATE = {}                         # source key -> {"tried", "error", "fetched", "valid"}
SOURCE_OF = {}                     # map id -> its source key
FETCH = None                       # tests: a function(url) -> bytes in place of the network


def _find(name):
    """The first readable copy of a live map's side file (<id>.live.json, <id>.climate.npz) in the map sources."""
    from . import files
    for _, p in files.candidates("", name, files.builtin_dirs()[0]):
        if os.path.isfile(p):
            return p
    return None


def is_live(map_id):
    return _find(f"{map_id}.live.json") is not None


def meta(map_id):
    p = _find(f"{map_id}.live.json")
    if p is None:
        raise FileNotFoundError(f"{map_id}.live.json")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def is_snow(m):
    return m.get("kind") == "snow"


def source_key(m):
    """One name per data source and grid, so every live map on it shares a fetch (and its stored copy)."""
    s = m["source"]
    if is_snow(m):
        if s.get("kind") == "ims1km":               # the local maps: the 1 km chart round their own region
            return "ims1km_" + "_".join(str(int(v)) for v in s["box"])
        return "ims"
    return "gfs" if "ncep_global" in s["url"] else "src" + str(abs(hash((s["url"], s["land"], s["sea"]))) % 10 ** 8)


# --- data --------------------------------------------------------------------------
def parse_dods(raw, names):
    """{name: (array, time s)} from an ERDDAP .dods answer for GRIDs named `names`, each [time][lat][lon]."""
    i = raw.index(b"\nData:\n")
    head, body = raw[:i].decode("latin-1"), memoryview(raw)[i + 7:]
    pos = 0

    def take(dt):
        nonlocal pos
        n = int(np.frombuffer(body[pos:pos + 4], ">u4")[0])
        pos += 8                                    # the count, twice
        size = n * np.dtype(dt).itemsize
        a = np.frombuffer(body[pos:pos + size], dt)
        pos += size
        return a
    out = {}
    for name in names:
        dims = head.split(f" {name}[", 1)[1].split(";", 1)[0]
        shape = [int(d.split("=")[1].strip().rstrip("]")) for d in dims.split("[")]
        a = take(">f4").reshape(shape[-2:])
        t = take(">f8")
        take(">f8")
        take(">f8")
        out[name] = (a.astype(np.float32), float(t[0]))
    return out


def _url(m, when):
    s = m["source"]
    t = time.strftime("%Y-%m-%dT%H:00:00Z", time.gmtime(when))
    (la0, la1), (lo0, lo1) = s["lat"], s["lon"]
    q = ",".join(f"{v}%5B({t})%5D%5B({la0:g}):1:({la1:g})%5D%5B({lo0:g}):1:({lo1:g})%5D" for v in (s["land"], s["sea"]))
    return f"{s['url']}?{q}"


def _get(url):
    if FETCH is not None:
        return FETCH(url)
    req = urllib.request.Request(url, headers={"User-Agent": "atlas-frame"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        return r.read()


def fetch(map_id, now):
    """(land, sea) in deg C on the source grid and the data's valid time, from the network."""
    m = meta(map_id)
    s = m["source"]
    got = parse_dods(_get(_url(m, now + m["refresh_s"] / 2)), (s["land"], s["sea"]))
    (land, t), (sea, _) = got[s["land"]], got[s["sea"]]
    if list(land.shape) != s["grid"] or list(sea.shape) != s["grid"]:
        raise ValueError(f"grid {land.shape}, not {s['grid']}")
    k = 273.15 if s.get("units") == "K" else 0.0
    land, sea = land - k, sea - k
    for a in (land, sea):                           # fill values (land in the sea field) and holes: the nearest good
        a[~np.isfinite(a) | (a < -100) | (a > 100)] = np.nan
    return land, sea, t


def _store_path(key):
    return os.path.join(DATA, "live", f"{key}.npz")


def field(map_id, now=None):
    """(land, sea, info) to colour by: the stored live data, fetched again once it is refresh_s old; the climate
    means when there is none or it is older than stale_s. info: {"source": "live"|"climate", "valid", "note"}."""
    now = time.time() if now is None else now
    m = meta(map_id)
    key = SOURCE_OF[map_id] = source_key(m)
    st = STATE.setdefault(key, {"tried": 0.0, "error": None, "fetched": 0.0, "valid": None})
    path = _store_path(key)
    if st["valid"] is None and os.path.exists(path):         # after a restart: what was fetched before
        try:
            z = np.load(path)
            st.update(fetched=float(z["fetched"]), valid=float(z["valid"]))
        except Exception as e:
            st["error"] = f"stored data: {e.__class__.__name__}"
    due = now - st["fetched"] >= m["refresh_s"] and now - st["tried"] >= RETRY_S
    if due:
        st["tried"] = now
        try:
            land, sea, valid = fetch(map_id, now)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            np.savez(path, land=land, sea=sea, valid=valid, fetched=now)
            st.update(fetched=now, valid=valid, error=None)
            print(f"live {map_id}: GFS for {time.strftime('%Y-%m-%d %H:%MZ', time.gmtime(valid))}", flush=True)
        except Exception as e:
            st["error"] = f"{e.__class__.__name__}: {e}"[:200]
            print(f"live {map_id}: fetch failed, {st['error']}", flush=True)
    if st["valid"] is not None and abs(now - st["valid"]) <= m["stale_s"] and os.path.exists(path):
        z = np.load(path)
        return z["land"], z["sea"], {"source": "live", "valid": st["valid"], "note": st["error"]}
    z = np.load(_find(f"{map_id}.climate.npz"))
    return (z["land"].astype(np.float32), z["sea"].astype(np.float32),
            {"source": "climate", "valid": None, "note": st["error"] or "no live data yet"})


# --- snow (W1S, R1S ... R16S): one chart a day per hemisphere, shared by every snow map --------------------------------------
# North: NOAA IMS (snow.py, about 450 KB, lands about 14 UTC). South: NOAA GMASI (gmasi.py, about 6 MB, lands about
# 02:30 UTC), fetched only for a map that reaches south of the equator. Each is kept in ATLAS_DATA/live/<source>.npz.
SNOW_BACK_DAYS = 4                 # the newest chart is looked for this many days back
SNOW_CHART = {}                    # source -> {"day", "cls", ...}: the charts held in memory (IMS 38 MB, GMASI 20 MB)
SNOW_SOURCES = ("ims", "gmasi")


def _day0(t):
    return float(int(t // 86400) * 86400)


def fetch_snow(now, have=None):
    """({"cls": classes}, day start s) of the newest IMS chart newer than `have` (day start s), or None."""
    from . import snow
    for back in range(SNOW_BACK_DAYS + 1):
        day = _day0(now) - back * 86400
        if have is not None and day <= have:
            return None
        try:
            raw = _get(snow.url(day))
        except urllib.error.HTTPError as e:
            if e.code == 404:                        # not out yet: the day before
                continue
            raise
        return {"cls": snow.parse(raw)}, day
    return None


def fetch_gmasi(now, have=None):
    """({"cls", "snow_km2", "ice_km2"}, day start s) of the newest GMASI chart newer than `have`, or None. The year's
    listing is read (and last year's in the first days of January)."""
    from . import gmasi
    years = {time.gmtime(now).tm_year, time.gmtime(now - SNOW_BACK_DAYS * 86400).tm_year}
    best = None
    for y in sorted(years, reverse=True):
        try:
            got = gmasi.newest(_get(gmasi.listing_url(y)))
        except urllib.error.HTTPError as e:
            if e.code == 404:                        # a new year's directory not made yet
                continue
            raise
        if got and (best is None or got[0] > best[0]):
            best = (got[0], gmasi.listing_url(y) + got[1])
    if best is None or (have is not None and best[0] <= have):
        return None
    return gmasi.parse(_get(best[1])), best[0]


def fetch_snow1km(now, have=None, box=None):
    """({"cls": window classes, "box": box}, day start s) of the newest 1 km IMS chart newer than `have`, only the
    cells of box = (c0, r0, c1, r1) kept (artmode/snow1km.py: about 2.9 MB fetched, streamed, a few KB kept)."""
    from . import snow1km
    for back in range(SNOW_BACK_DAYS + 1):
        day = _day0(now) - back * 86400
        if have is not None and day <= have:
            return None
        try:
            raw = _get(snow1km.url(day))
        except urllib.error.HTTPError as e:
            if e.code == 404:                        # not out yet: the day before
                continue
            raise
        return {"cls": snow1km.window(raw, tuple(box)), "box": np.asarray(box, np.int64)}, day
    return None


FETCHERS = {"ims": (fetch_snow, "IMS"), "gmasi": (fetch_gmasi, "GMASI")}
# the snow layer on a stacked map (artmode/stack.py): no live.json of its own, so the snow maps' timing and source
# (live_build.py SNOW_REFRESH_S, SNOW_STALE_S); the same chart and store as every snow map
SNOW_LAYER = {"kind": "snow", "source": {"kind": "ims"}, "refresh_s": 3 * 3600, "stale_s": 7 * 86400}


def charts_date(info):
    """The day of the charts in a stacked map's picture, for its title: "27 December 2026"; both days when the north's
    and the south's differ (the southern chart lands about half a day sooner)."""
    n, s = info.get("valid"), info.get("south_valid")
    days = list(dict.fromkeys(lang.long_date(d) for d in (n, s) if d))
    if not days:
        return lang.t("No ice chart yet")
    if len(days) == 1:
        return days[0]
    return lang.t("Arctic {n} · Antarctic {s}", n=lang.long_date(n, with_year=False), s=lang.long_date(s))


def stacked_cover(map_id, grid, now=None, keep=False):
    """((snow, ice) at 4K or (None, None), info) for a stacked map with the snow layer on; the sensor's figures are
    kept for status() as a snow map's are. A hemisphere with no chart lays no snow there. keep: the newest chart is
    used however old it is (the polar map, whose title says the day)."""
    size = (3840, 2160)
    north, info = snow_field(map_id, now, keep=keep)
    south, info_s = snow_field(map_id, now, "gmasi", keep=keep) if reaches_south(grid) else (None, None)
    stamp = _snow_stamp(info) if info_s is None else _snow_stamp(info) + " · " + _snow_stamp(info_s, "GMASI")
    areas = {}
    if info_s is not None:
        areas["south"] = info_s["source"]
        areas["south_valid"] = info_s["valid"]
        if south is not None:
            areas.update(south_snow_km2=round(float(south["snow_km2"])), south_ice_km2=round(float(south["ice_km2"])))
    key = (info["source"], info["valid"], areas.get("south_valid"))
    hit = CACHE.get(map_id)
    if hit and hit.get("key") == key and "cover" in hit:
        return hit["cover"], hit["info"]
    cover = (None, None)
    if north is not None or south is not None:
        sn, ic, chart = _snow_cover(north["cls"] if north is not None else None,
                                    south["cls"] if south is not None else None, grid, size)
        cover = (sn, ic)
        if chart is not None:
            a_snow, a_ice, a_land = chart.areas()
            areas.update(snow_km2=round(a_snow), ice_km2=round(a_ice), snow_share=round(a_snow / max(a_land, 1), 3))
    full = dict(info, stamp=stamp, **areas)
    CACHE[map_id] = {"key": key, "cover": cover, "info": full}
    return cover, full


def snow_field(map_id, now=None, src="ims", keep=False):
    """(chart {"cls", ...} or None, info) of source `src` to lay the snow by: the newest chart, looked for once it is
    refresh_s since the last look; None when there is none, or the newest is older than stale_s (no snow drawn; keep: any age will do)."""
    now = time.time() if now is None else now
    m = meta(map_id) if is_live(map_id) else SNOW_LAYER     # a stacked map with its snow layer on (artmode/stack.py)
    key = src
    if src == "ims":
        key = SOURCE_OF[map_id] = source_key(m)
    st = STATE.setdefault(key, {"tried": 0.0, "error": None, "fetched": 0.0, "valid": None})
    path = _store_path(key)
    fetcher, label = FETCHERS[src]
    if key.startswith("ims1km"):                     # a local map: the 1 km chart, its region's window
        box = m["source"]["box"]
        fetcher, label = (lambda now_, have: fetch_snow1km(now_, have, box)), "IMS 1 km"
    if st["valid"] is None and os.path.exists(path):         # after a restart: the chart fetched before
        try:
            with np.load(path) as z:
                st.update(fetched=float(z["fetched"]), valid=float(z["valid"]))
        except Exception as e:
            st["error"] = f"stored data: {e.__class__.__name__}"
    due = now - st["fetched"] >= m["refresh_s"] and now - st["tried"] >= RETRY_S
    if due:
        st["tried"] = now
        try:
            got = fetcher(now, st["valid"])
            st.update(fetched=now, error=None)
            if got is not None:
                chart, day = got
                os.makedirs(os.path.dirname(path), exist_ok=True)
                np.savez_compressed(path, valid=day, fetched=now, **chart)
                SNOW_CHART[key] = dict(chart, day=day)
                st["valid"] = day
                print(f"live {map_id}: {label} snow chart of {time.strftime('%Y-%m-%d', time.gmtime(day))}", flush=True)
        except Exception as e:
            st["error"] = f"{e.__class__.__name__}: {e}"[:200]
            print(f"live {map_id}: {label} snow chart fetch failed, {st['error']}", flush=True)
    held = SNOW_CHART.get(key) or {}
    if st["valid"] is not None and (keep or now - st["valid"] <= m["stale_s"]):
        if held.get("day") != st["valid"] and os.path.exists(path):
            with np.load(path) as z:
                held = SNOW_CHART[key] = {k: z[k] for k in z.files if k not in ("valid", "fetched")}
                held["day"] = float(z["valid"])
        if held.get("day") == st["valid"]:
            return held, {"source": "live", "valid": st["valid"], "note": st["error"]}
    return None, {"source": "none", "valid": st["valid"], "note": st["error"] or "no snow chart yet"}


def _lonlat(grid):
    v = grid.v
    return np.degrees(np.arctan2(v[1], v[0])), np.degrees(np.arcsin(np.clip(v[2], -1, 1)))


def _lonlat_fine(grid, size):
    """(lon, lat) of the polar pair at picture size `size`: its directions scaled up, then turned into angles. The
    longitudes themselves cannot be scaled up there: they jump 360 degrees along the date line, across both discs."""
    x, y, z = (np.asarray(Image.fromarray(np.ascontiguousarray(a, np.float32), "F").resize(size, Image.BILINEAR))
               for a in grid.v)
    return np.degrees(np.arctan2(y, x)), np.degrees(np.arctan2(z, np.hypot(x, y)))


def reaches_south(grid):
    """Whether a map shows anything south of the equator (its southern chart is fetched only then)."""
    return bool(np.degrees(np.arcsin(np.clip(grid.v[2].min(), -1, 1))) < 1.0)


def _snow_cover(north, south, grid, size):
    """(snow, ice, IMS chart or None), the first two (H, W, 1) float32 0..1 at picture size `size` (W, H): each
    hemisphere's chart (classes, or None) read at the map's grid, the cell positions put on a half-size raster first
    (smooth: the projection), then the cover read there and scaled up. The two meet at the equator, each fading out
    over its two degrees."""
    from . import gmasi, snow
    polar = getattr(grid, "discs", None) is not None
    half = (max(1, size[0] // 2), max(1, size[1] // 2))
    up = lambda a: np.asarray(Image.fromarray(np.ascontiguousarray(a, np.float32), "F").resize(half, Image.BILINEAR))
    if polar:
        lon, lat = _lonlat_fine(grid, half)
        up = lambda a: a                                       # already at the half-size raster
    else:
        lon, lat = _lonlat(grid)
    wn = up(np.clip((lat + 1.0) / 2.0, 0, 1))
    sn = np.zeros((half[1], half[0]), np.float32)
    ic = np.zeros_like(sn)
    chart_n = None
    for cls, colrow, w, clamp in ((north, snow.colrow, wn, lambda a: np.maximum(a, 0.0)),
                                  (south, gmasi.colrow, 1 - wn, lambda a: np.minimum(a, 0.0))):
        if cls is None:
            continue
        c, r = colrow(lon, clamp(lat))
        chart = snow.Chart(cls)
        s_, i_ = chart.cover_at(up(c).astype(np.float64), up(r).astype(np.float64))
        sn += s_ * w
        ic += i_ * w
        if cls is north:
            chart_n = chart
    full = lambda a: np.asarray(Image.fromarray(np.ascontiguousarray(a, np.float32), "F").resize(size, Image.BILINEAR))[..., None]
    return full(sn), full(ic), chart_n


def _snow_stamp(info, label="IMS"):
    if info["source"] == "live":
        return lang.t("{src} chart of {d}", src=label, d=lang.utc_date(info["valid"]))
    if info.get("valid"):
        return lang.t("No {src} chart since {d}: no snow shown", src=label, d=lang.utc_date(info["valid"], with_year=False))
    return lang.t("No {src} chart yet: no snow shown", src=label)


def _mkm2(v):
    n = f"{v / 1e6:.1f}"
    return f"{n.replace('.', ',') if lang.LANG == 'sv' else n} {lang.t('million km²')}"


def draw_snow_legend(img, g, figures, stamp, fonts_dir):
    """The day's figures under the snow key's row names (as the snow key of sheets built before 0.5.15 laid them; figures: {row kind: [lines]})
    and the chart's date."""
    pic = Image.fromarray(img)
    d = ImageDraw.Draw(pic)
    ink = tuple(g["ink"])
    fv = ImageFont.truetype(os.path.join(fonts_dir, g["value_font"]), max(8, int(round(g["value_px"]))))
    fs = ImageFont.truetype(os.path.join(fonts_dir, g["place_font"]), max(8, int(round(g["stamp_px"]))))
    for row in g["rows"]:
        for i, text in enumerate(figures.get(row["kind"]) or []):
            l, t, r, b = d.textbbox((0, 0), text, font=fv)
            d.text((row["x"] - l, row["y"] + i * row.get("line", g["value_px"] * 1.3) - t), text, font=fv, fill=ink)
    bx0, by0, bx1, by1 = g["box"]
    l, t, r, b = d.textbbox((0, 0), stamp, font=fs)
    d.text((bx1 - g["stamp_pad"][0] - (r - l) - l, by1 - g["stamp_pad"][1] - (b - t) - t), stamp, font=fs, fill=ink)
    return np.asarray(pic)


def snow_pictures(map_id, grid, load, now=None):
    """(day, night) of a snow map: the political sheet with the charts' snow and ice laid over it (live_build.py's
    combined calibration: X is the cover, 0..1). North of the equator IMS; south of it GMASI, for a map that reaches
    there. A hemisphere with no chart shows no snow; the stamp says which."""
    from .layers import FONTS
    north, info = snow_field(map_id, now)
    if SOURCE_OF.get(map_id, "").startswith("ims1km"):
        return _local_snow_pictures(map_id, grid, load, north, info)
    south, info_s = (snow_field(map_id, now, "gmasi") if reaches_south(grid)
                     else (None, None))
    key = (info["source"], info["valid"]) + ((info_s["source"], info_s["valid"]) if info_s else ())
    hit = CACHE.get(map_id)
    if hit and hit["key"] == key:
        return hit["pics"]
    m = meta(map_id)
    t0 = time.time()
    stamp = _snow_stamp(info) if info_s is None else _snow_stamp(info) + " · " + _snow_stamp(info_s, "GMASI")
    pics, cover, figures, areas = [], None, {}, {}
    if info_s is not None:
        areas["south"] = info_s["source"]
        if south is not None:
            areas.update(south_snow_km2=round(float(south["snow_km2"])), south_ice_km2=round(float(south["ice_km2"])))
    any_chart = north is not None or south is not None
    for theme, stem in (("day", map_id), ("night", map_id + "N")):
        c11 = load(f"{stem}_4k")
        size = (c11.shape[1], c11.shape[0])
        if not any_chart:
            img = np.ascontiguousarray(c11[..., :3])
        else:
            if cover is None:
                sn, ic, chart = _snow_cover(north["cls"] if north is not None else None,
                                            south["cls"] if south is not None else None, grid, size)
                cover = (sn, ic)
                if chart is not None:
                    a_snow, a_ice, a_land = chart.areas()
                    areas.update(snow_km2=round(a_snow), ice_km2=round(a_ice),
                                 snow_share=round(a_snow / max(a_land, 1), 3))
                    figures = {"snow": [_mkm2(a_snow), lang.t("{p} % of the northern land", p=f"{100 * a_snow / max(a_land, 1):.0f}")],
                               "ice": [_mkm2(a_ice)]}
            x1, x2 = m["x"][theme]
            img = rebuild_combined(c11, load(f"{stem}_k_4k"), load(f"{map_id}_landw_4k"), x1, x2, *cover)
        g = (m.get("legend") or {}).get(theme)       # a key only in sheets built before 0.5.15 (user 2026-11-26: none)
        pics.append(draw_snow_legend(img, g, figures, stamp, FONTS) if g else img)
    CACHE[map_id] = {"key": key, "pics": tuple(pics),
                     "info": dict(info, stamp=stamp, seconds=round(time.time() - t0, 2), **areas)}
    print(f"live {map_id}: pictures rebuilt ({info['source']}"
          f"{', south ' + info_s['source'] if info_s else ''}) in {time.time() - t0:.1f}s", flush=True)
    return CACHE[map_id]["pics"]


def _local_snow_pictures(map_id, grid, load, chart, info):
    """(day, night) of a local snow map (L1S, L1PS ...: the city and county sheets, artmode/service.py LOCAL) on the
    1 km chart: the cover smoothed on the map's own grid (snow1km.cover_grid; lakes and sea iced apart by the grid's
    fresh-water share), and by day the winter water, open water darkened by the snow on its shores (snow1km.winter,
    the grid's land share), from the calibration's third sheet <id>_w_4k (live_build.py, form "combined" + "winter"):

        picture = C11 + x (C22 - C11) + W (1 - ice) (CW - C11)

    with x the snow (land) and ice (water) mixed by landw, as every snow map. No chart: the map as it is."""
    from . import snow1km
    key = ("1km", info["source"], info["valid"])
    hit = CACHE.get(map_id)
    if hit and hit["key"] == key:
        return hit["pics"]
    t0 = time.time()
    stamp = _snow_stamp(info, "IMS 1 km")
    pics, cover, areas = [], None, {}
    for theme, stem in (("day", map_id), ("night", map_id + "N")):
        c11 = load(f"{stem}_4k")
        size = (c11.shape[1], c11.shape[0])
        if chart is None:
            pics.append(np.ascontiguousarray(c11[..., :3]))
            continue
        if cover is None:
            win = snow1km.Window(chart["cls"], tuple(int(v) for v in chart["box"]))
            lon, lat = _lonlat(grid)
            km = grid.cell * 6371.0
            fresh, land = getattr(grid, "fresh", None), getattr(grid, "land", None)
            sn, ic = snow1km.cover_grid(win, lon, lat, grid.ok, km, fresh)
            wkm = float(meta(map_id).get("winter_km", snow1km.WINTER_KM))       # the county: 6 km
            w = (snow1km.winter(sn, land, km, wkm, float(meta(map_id).get("winter_floor", 1e-3)))
                 if land is not None else None)
            full = lambda a: np.asarray(Image.fromarray(np.ascontiguousarray(a, np.float32), "F")
                                        .resize(size, Image.BILINEAR))[..., None]
            cover = (full(sn), full(ic), None if w is None else full(w))
            a_snow, a_ice, a_land = win.areas_km2()
            areas.update(snow_km2=round(a_snow), ice_km2=round(a_ice), snow_share=round(a_snow / max(a_land, 1), 3))
        landw = load(f"{map_id}_landw_4k")
        img = rebuild_combined(c11, load(f"{stem}_k_4k"), landw, 0.0, 1.0, cover[0], cover[1])
        if cover[2] is not None and theme == "day":
            try:
                cw = load(f"{stem}_w_4k")
            except (FileNotFoundError, OSError):
                cw = None                                # a calibration without the winter sheet: none drawn
            if cw is not None:
                img = _winter(img, c11, cw, cover[1], cover[2])
        pics.append(img)
    CACHE[map_id] = {"key": key, "pics": tuple(pics), "info": dict(info, stamp=stamp, seconds=round(time.time() - t0, 2),
                                                                      **areas)}
    print(f"live {map_id}: pictures rebuilt ({info['source']}, 1 km) in {time.time() - t0:.1f}s", flush=True)
    return CACHE[map_id]["pics"]


def _winter(img, c11, cw, ice, w, rows=270):
    """img plus the winter water: W (1 - ice) (CW - C11), by bands of rows. CW differs from C11 only over water (by
    the water's share already), so no land share enters: along a coast it would only add the shore line's noise."""
    out = np.empty(img.shape, np.uint8)
    for y in range(0, img.shape[0], rows):
        sl = slice(y, y + rows)
        k = w[sl] * (1 - ice[sl])
        d = cw[sl, :, :3].astype(np.float32) - c11[sl, :, :3]
        out[sl] = np.clip(img[sl].astype(np.float32) + k * d + 0.5, 0, 255)
    return out


def _fill(a):
    """NaNs replaced by the mean of their good neighbours, repeatedly (a few cells at most: fill values, poles)."""
    a = a.copy()
    for _ in range(50):
        bad = ~np.isfinite(a)
        if not bad.any():
            break
        p = np.pad(np.where(bad, 0, a), 1, mode="edge")
        c = np.pad((~bad).astype(np.float32), 1, mode="edge")
        sums = sum(np.roll(np.roll(p, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))[1:-1, 1:-1]
        cnt = sum(np.roll(np.roll(c, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))[1:-1, 1:-1]
        a = np.where(bad & (cnt > 0), sums / np.maximum(cnt, 1), a)
    return np.nan_to_num(a)


def sample(g, lon, lat):
    """Bilinear value of a 0.5 deg grid (lat 90..-90, lon 0..359.5) at lon/lat degrees (arrays)."""
    ny, nx = g.shape
    fy = np.clip((90 - lat) / 180 * (ny - 1), 0, ny - 1)
    fx = np.mod(lon, 360) / 360 * nx
    y0 = np.floor(fy).astype(int)
    x0 = np.floor(fx).astype(int)
    y1 = np.minimum(y0 + 1, ny - 1)
    x1 = (x0 + 1) % nx
    ty, tx = fy - y0, fx - x0
    x0 %= nx
    return ((g[y0, x0] * (1 - tx) + g[y0, x1] * tx) * (1 - ty) + (g[y1, x0] * (1 - tx) + g[y1, x1] * tx) * ty)


def ramp(v, stops):
    xs = np.array([s[0] for s in stops], np.float32)
    cs = np.array([s[1] for s in stops], np.float32)
    return np.stack([np.interp(v, xs, cs[:, i]) for i in range(3)], -1)


# --- pictures ----------------------------------------------------------------------
def colour_x(m, theme, temp):
    """The X the sheet was calibrated in, per channel, for temperatures `temp`: the day tint factor (relative to
    paper_ref) or the night ramp colour."""
    c = ramp(temp, m["stops"][theme])
    return c / np.array(m["paper_ref"], np.float32) if theme == "day" else c


def rebuild(c11, c21, c12, x1, x2, xl, xs, rows=270):
    """The sheet for colour fields xl, xs (H x W x 3, float32), in strips of `rows`."""
    out = np.empty(c11.shape, np.uint8)
    d = 1.0 / (x2 - x1)
    for y in range(0, c11.shape[0], rows):
        sl = slice(y, y + rows)
        b = c11[sl].astype(np.float32)
        v = b + (xl[sl] - x1) * (c21[sl] - b) * d + (xs[sl] - x1) * (c12[sl] - b) * d
        out[sl] = np.clip(v + 0.5, 0, 255)
    return out


def rebuild_combined(c11, c22, landw, x1, x2, xl, xs, rows=270):
    """The sheet from the compact calibration (live.json "format": "combined"): the base (land and sea at X1), one
    sheet with both at X2, and each pixel's land share (0..255, from the land and sea responses at build time).
    The colour a pixel takes is the land and sea fields mixed by that share; along a coast the share mixes them as
    the render does (within 2 levels of the three-sheet form)."""
    out = np.empty(c11.shape, np.uint8)
    d = 1.0 / (x2 - x1)
    for y in range(0, c11.shape[0], rows):
        sl = slice(y, y + rows)
        b = c11[sl].astype(np.float32)
        w = landw[sl, :, :1].astype(np.float32) / 255.0
        x = (xl[sl] - x1) * w + (xs[sl] - x1) * (1 - w)
        out[sl] = np.clip(b + x * (c22[sl] - b) * d + 0.5, 0, 255)
    return out


def _upscale(a, size):
    """(gh, gw, 3) -> (H, W, 3) float32, bilinear, one channel at a time."""
    return np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(a[..., i], np.float32), "F")
                                .resize(size, Image.BILINEAR)) for i in range(3)], -1)


def _deg(v):
    return f"{v:.0f}°".replace("-", "–")       # IM Fell has no minus sign


def spread(ys, gap, lo, hi):
    """Label tops for wanted tops `ys` (sorted), at least `gap` apart, kept inside [lo, hi]."""
    out = list(ys)
    for i in range(1, len(out)):
        out[i] = max(out[i], out[i - 1] + gap)
    if out and out[-1] > hi:
        out[-1] = hi
        for i in range(len(out) - 2, -1, -1):
            out[i] = min(out[i], out[i + 1] - gap)
    if out and out[0] < lo:
        out[0] = lo
        for i in range(1, len(out)):
            out[i] = max(out[i], out[i - 1] + gap)
    return out


def _upright(d, g, places, fp, s):
    """Places on an upright key (geometry orient "v"): a dot on the bar at the value, a leader out to the name on its
    right."""
    ink, paper = tuple(g["ink"]), tuple(g["paper"])
    lo, hi, x0, x1, yt, yb = g["lo"], g["hi"], g["x0"], g["x1"], g["y_top"], g["y_bot"]
    marks = sorted((yb - (yb - yt) * (min(max(v, lo), hi) - lo) / (hi - lo), f"{name} {_deg(v)}") for name, v in places)
    sizes = []
    for _, text in marks:
        l, t, r, b = d.textbbox((0, 0), text, font=fp)
        sizes.append((l, t, r - l, b - t))
    tops = spread([y - sz[3] / 2 for (y, _), sz in zip(marks, sizes)], g["row_h"], yt - g["row_h"] * 0.5, yb)
    right = g["box"][2] - 20 * s
    for (y, text), (l, t, tw, th), ty in zip(marks, sizes, tops):
        tx = min(g["label_x"], right - tw)
        d.text((tx - l, ty - t), text, font=fp, fill=ink)
        d.line([(x1, y), (x1 + 16 * s, y), (tx - 12 * s, ty + th / 2)], fill=ink, width=g["line"], joint="curve")
        cx, r_ = (x0 + x1) / 2, g["dot"]
        d.ellipse([cx - r_, y - r_, cx + r_, y + r_], fill=ink, outline=paper, width=g["line"])


def draw_legend(img, g, places, stamp, fonts_dir):
    """The live places over the legend's bar (as w1_panels.legend_panel lays them) and the time stamp."""
    pic = Image.fromarray(img)
    d = ImageDraw.Draw(pic)
    ink, paper = tuple(g["ink"]), tuple(g["paper"])
    fp = ImageFont.truetype(os.path.join(fonts_dir, g["place_font"]), max(8, int(round(g["place_px"]))))
    fs = ImageFont.truetype(os.path.join(fonts_dir, g["place_font"]), max(8, int(round(g["stamp_px"]))))
    s = g["place_px"] / 36.0
    if g.get("orient") == "v":
        _upright(d, g, places, fp, s)
        bx0, by0, bx1, by1 = g["box"]
        l, t, r, b = d.textbbox((0, 0), stamp, font=fs)
        d.text((bx1 - g["stamp_pad"][0] - (r - l) - l, by1 - g["stamp_pad"][1] - (b - t) - t), stamp, font=fs, fill=ink)
        return np.asarray(pic)
    lo, hi, x0, x1, by, bh = g["lo"], g["hi"], g["x0"], g["x1"], g["by"], g["bh"]
    marks = sorted((x0 + (x1 - x0) * (min(max(v, lo), hi) - lo) / (hi - lo), f"{name} {_deg(v)}") for name, v in places)
    row_end = [-1e9, -1e9]
    for x, text in marks:
        l, t, r, b = d.textbbox((0, 0), text, font=fp)
        tw, th = r - l, b - t
        tx = min(max(x - tw / 2, x0 - g["edge"]), x1 + g["edge"] - tw)
        row = 0 if tx > row_end[0] + g["sep"] else 1
        row_end[row] = tx + tw
        ty = by - g["gap"] - g["row_h"] * (row + 1)
        d.text((tx - l, ty - t), text, font=fp, fill=ink)
        d.line([(x, ty + th + 4 * s), (x, by + bh * 0.5)], fill=ink, width=g["line"])
        r_ = g["dot"]
        d.ellipse([x - r_, by + bh * 0.5 - r_, x + r_, by + bh * 0.5 + r_], fill=ink, outline=paper, width=g["line"])
    bx0, by0, bx1, by1 = g["box"]
    l, t, r, b = d.textbbox((0, 0), stamp, font=fs)
    d.text((bx1 - g["stamp_pad"][0] - (r - l) - l, by1 - g["stamp_pad"][1] - (b - t) - t), stamp, font=fs, fill=ink)
    return np.asarray(pic)


def _stamp(info, m):
    if info["source"] == "live":
        return lang.t("GFS, {d}", d=lang.utc_date(info["valid"], with_year=False, with_time=True))
    return lang.t("No live data: the 1970 to 2000 average")


def pictures(map_id, grid, load, now=None):
    """(day, night) 4K RGB arrays of the live map, rebuilt only when the data changes. grid: render.Grid of the
    map; load(name): a picture as an array (render._load_map)."""
    from .layers import FONTS
    if is_snow(meta(map_id)):
        return snow_pictures(map_id, grid, load, now)
    land, sea, info = field(map_id, now)
    key = (info["source"], info["valid"])
    hit = CACHE.get(map_id)
    if hit and hit["key"] == key:
        return hit["pics"]
    m = meta(map_id)
    t0 = time.time()
    land, sea = _fill(land), _fill(sea)
    v = grid.v                                           # 3 x gh x gw unit vectors
    lat = np.degrees(np.arcsin(np.clip(v[2], -1, 1)))
    lon = np.degrees(np.arctan2(v[1], v[0]))
    tl, ts = sample(land, lon, lat), sample(sea, lon, lat)
    places = [(name, float(sample(land if kind == "land" else sea, np.array([plon]), np.array([plat]))[0]))
              for name, plon, plat, kind in m["places"]]
    stamp = _stamp(info, m)
    pics = []
    for theme, stem in (("day", map_id), ("night", map_id + "N")):
        c11 = load(f"{stem}_4k")
        size = (c11.shape[1], c11.shape[0])
        x1, x2 = m["x"][theme]
        xl = _upscale(colour_x(m, theme, tl), size)
        xs = _upscale(colour_x(m, theme, ts), size)
        if m.get("format") == "combined":               # a regional map's compact calibration (live_build.py)
            img = rebuild_combined(c11, load(f"{stem}_k_4k"), load(f"{map_id}_landw_4k"), x1, x2, xl, xs)
        else:
            img = rebuild(c11, load(f"{stem}_land_4k"), load(f"{stem}_sea_4k"), x1, x2, xl, xs)
        pics.append(draw_legend(img, m["legend"][theme], places, stamp, FONTS))
    CACHE[map_id] = {"key": key, "pics": tuple(pics), "info": dict(info, stamp=stamp, seconds=round(time.time() - t0, 2))}
    print(f"live {map_id}: pictures rebuilt from {info['source']} data in {time.time() - t0:.1f}s", flush=True)
    return CACHE[map_id]["pics"]


def status(map_id):
    """For the sensor: where the colours came from, and when."""
    c, st = CACHE.get(map_id, {}), STATE.get(SOURCE_OF.get(map_id, ""), {})
    info = c.get("info") or {}
    out = {"source": info.get("source"), "stamp": info.get("stamp"),
           "fetched": st.get("fetched") or None, "error": st.get("error")}
    out.update({k: info[k] for k in ("snow_km2", "ice_km2", "snow_share") if k in info})   # a snow map: the day's areas
    if "south" in info:                              # ... and one that reaches south of the equator: GMASI's
        gs = STATE.get("gmasi", {})
        out.update({k: info[k] for k in ("south", "south_snow_km2", "south_ice_km2") if k in info})
        out["south_error"] = gs.get("error")
    return out

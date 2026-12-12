"""NOAA IMS at 1 km (NSIDC G02156, 1 km), read only round a small map: the city maps' snow and ice (STH and STHd).

The 1 km chart is the 4 km one's grid at four times the detail: 24576 x 24576 cells of 1000 m on the same polar
stereographic projection (snow.py: WGS 84, true scale at 60 N, 80 W down, the pole in the middle), the same classes
(1 water, 2 land, 3 ice, 4 snow, 0 outside), one a day (about 2.9 MB gzipped). Whole, it is 600 MB of digits: too much
for the add-on's machine, so it is streamed and only a window round the map is kept (a few hundred cells a side).

Over Stockholm a cell is about 270 px of the 8K page: the chart says which square kilometres are white, the map's own
coast says where the land ends (snow.Chart reads land and water shares separately, and falls back to an 8 x 8 cell
average where the chart's coast and the map's disagree, as on every snow map).

numpy and the standard library only, like snow.py, so the add-on and the renderer share it.
"""
import gzip
import io
import time

import numpy as np

from . import snow as S

N = 24576
CELL = 1000.0
URL = "https://noaadata.apps.nsidc.org/NOAA/G02156/1km/{y}/ims{y}{doy:03d}_00UTC_1km_v1.3.asc.gz"
CREDIT = "U.S. National Ice Center, IMS 1 km (NSIDC G02156), doi:10.7265/N52R3PMC"
MARGIN = 24                        # cells kept round the map's box (the coarse fallback reads 8 x 8 cells)


def url(day):
    """The 1 km chart of a day (a time.struct_time or seconds since the epoch, UTC)."""
    t = time.gmtime(day) if isinstance(day, (int, float)) else day
    return URL.format(y=t.tm_year, doy=t.tm_yday)


def colrow(lon, lat):
    """Fractional (col, row) on the 1 km chart, row 0 at the top (as snow.colrow): the same grid, cells a quarter."""
    c4, r4 = S.colrow(lon, lat)
    return (c4 + 0.5) * 4 - 0.5, (r4 + 0.5) * 4 - 0.5


def bounds(lons, lats, margin=MARGIN):
    """(c0, r0, c1, r1) cells of the chart round points lon/lat (a map's edge), padded so the window's sides are a
    multiple of snow.COARSE."""
    c, r = colrow(np.asarray(lons, np.float64), np.asarray(lats, np.float64))
    k = S.COARSE
    c0, r0 = int(np.floor(c.min())) - margin, int(np.floor(r.min())) - margin
    c1, r1 = int(np.ceil(c.max())) + margin + 1, int(np.ceil(r.max())) + margin + 1
    c1 += (-(c1 - c0)) % k
    r1 += (-(r1 - r0)) % k
    return max(c0, 0), max(r0, 0), min(c1, N), min(r1, N)


def window(raw, box):
    """The class grid (uint8, rows top down) of cells box = (c0, r0, c1, r1) from the gzipped or plain chart, streamed
    line by line: only the window's rows are kept. The file's first data row is the chart's bottom row."""
    c0, r0, c1, r1 = box
    f = gzip.GzipFile(fileobj=io.BytesIO(raw)) if raw[:2] == b"\x1f\x8b" else io.BytesIO(raw)
    out = np.zeros((r1 - r0, c1 - c0), np.uint8)
    i = 0                                          # data rows read (0 = the chart's bottom row)
    for line in f:
        line = line.rstrip(b"\r\n")
        if len(line) != N:
            continue
        r = N - 1 - i                              # this row, counted from the top
        i += 1
        if r0 <= r < r1:
            out[r - r0] = np.frombuffer(line[c0:c1], np.uint8) - 48
        if r < r0:                                 # past the window (the file runs bottom to top)
            break
    if out.max() > 4:
        raise ValueError("IMS 1 km chart: a class over 4")
    if i == 0:
        raise ValueError("IMS 1 km chart: no rows")
    return out


class Window(S.Chart):
    """A window of the 1 km chart, read like snow.Chart at lon/lat."""

    def __init__(self, cls, box):
        super().__init__(cls)
        self.box = box

    def cover(self, lon, lat):
        c, r = colrow(lon, lat)
        return self.cover_at(c - self.box[0], r - self.box[1])

    def areas_km2(self):
        """(snow, ice, land) km2 in the window (cells of about 1 km2 here, far from the pole: the scale is near 1)."""
        snow, ice = int((self.cls == 4).sum()), int((self.cls == 3).sum())
        return float(snow), float(ice), float(snow + (self.cls == 2).sum())


# --- the cover on a small map, smoothed (the city maps and the add-on share this: snowlayer.cover_1km, live.py) -------
# A city's water is finer than the chart's: a canal or a lake of a few hundred metres is "land" there. So the shares
# are not read cell by cell (seams where the reading falls back to the 8-cell average) but smoothed: each share is the
# chart's snow over its land (ice over its water) under a gaussian of SIGMA_KM, the next width taken where a narrower
# one finds too few cells. Ice keeps fresh water and sea apart: a small lake takes its ice from the lakes round it
# (Malaren freezes weeks before Saltsjon), a bay from the sea.
SIGMA_KM = (0.6, 2.0, 6.0, 20.0)
WINTER_KM = 1.5                    # winter water: the snow share of the land within this (gaussian sigma)


def blur(a, sigma):
    """A gaussian of `sigma` cells, as three box blurs (cumulative sums: any width costs the same), edges held."""
    a = np.asarray(a, np.float32)
    if sigma <= 0.3:
        return a.copy()
    r = max(1, int(round((np.sqrt(12.0 * sigma * sigma / 3 + 1) - 1) / 2)))    # box radius for three passes
    for axis in (0, 1):
        n = a.shape[axis]
        rr = min(r, n - 1) if n > 1 else 0
        for _ in range(3):
            if rr == 0:
                break
            p = np.concatenate([np.repeat(np.take(a, [0], axis), rr + 1, axis), a,
                                np.repeat(np.take(a, [n - 1], axis), rr, axis)], axis)
            cs = np.cumsum(p, axis, dtype=np.float64)
            hi = np.take(cs, np.arange(2 * rr + 1, 2 * rr + 1 + n), axis)
            lo = np.take(cs, np.arange(0, n), axis)
            a = ((hi - lo) / (2 * rr + 1)).astype(np.float32)
    return a


def _smooth(part, whole, km_cell):
    """part / whole under the narrowest gaussian of SIGMA_KM that finds enough of `whole`; and where one did."""
    out = np.zeros(part.shape, np.float32)
    done = np.zeros(part.shape, bool)
    for sg in SIGMA_KM:
        gp, gw = blur(part, sg / km_cell), blur(whole, sg / km_cell)
        fit = ~done & (gw > 0.02)
        out[fit] = gp[fit] / gw[fit]
        done |= fit
    return np.clip(out, 0, 1), done


def cover_grid(chart, lon, lat, ok, km_cell, fresh=None):
    """(snow, ice) 0..1 on a grid of points lon/lat (2-D; ok: on the map) from a Window, smoothed; km_cell: the
    grid's spacing in km. fresh: the grid's fresh-water share (lakes) 0..1, to keep lake ice and sea ice apart."""
    c, r = colrow(np.where(ok, lon, 0), np.where(ok, lat, 0))
    fine, _ = chart._read(c - chart.box[0], r - chart.box[1])
    snow, _ = _smooth(fine["snow"], fine["land"], km_cell)
    if fresh is None:
        ice, _ = _smooth(fine["ice"], fine["water"], km_cell)
        return snow * ok, ice * ok
    lk = np.asarray(fresh, np.float32) >= 0.5
    ice_s, ok_s = _smooth(fine["ice"] * ~lk, fine["water"] * ~lk, km_cell)
    ice_f, ok_f = _smooth(fine["ice"] * lk, fine["water"] * lk, km_cell)
    ice_f = np.where(ok_f, ice_f, ice_s)                    # no fresh water charted: the sea's
    ice_s = np.where(ok_s, ice_s, ice_f)
    return snow * ok, np.where(lk, ice_f, ice_s) * ok


def winter(snow, land, km_cell, km=WINTER_KM, floor=1e-3):
    """0..1 per grid cell: how snowy the land round it is (the snow share of the land within `km`, gaussian), the
    weight of winter water: open water darkens by it (city_regional.winter_water), so no snow keeps the light water
    and patchy snow darkens only the water beside it."""
    land = np.asarray(land, np.float32)
    # floor: the land share below which the weight fades with the land (open sea far from any shore stays light: the
    # county sheet, 0.12); the city sheets' water is all near land (1e-3: the share alone)
    return np.clip(blur(snow * land, km / km_cell) / np.maximum(blur(land, km / km_cell), floor), 0, 1)

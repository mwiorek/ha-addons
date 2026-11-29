"""The snow and ice of the Southern Hemisphere, as NOAA's Global Multisensor Automated Snow and Ice Mapping System
(GMASI, NESDIS STAR) charts it every day. The Northern Hemisphere stays with IMS (snow.py): analysts check that one,
GMASI is fully automated. live.py reads this chart south of the equator only.

The operational chart (v1r1, about 6 MB of NetCDF-4 a day, ready by about 02:30 UTC the day after) is a 0.02 degree
latitude/longitude grid of the whole world, 9000 x 18000, row 0 at 90 N, column 0 at 180 W:

    0 open water   1 land without snow   2 snow on land   3 ice on water   100 / 110 undetermined over land / water

Kept here: the southern half at every second cell (0.04 degrees, about 4 km at the equator, as fine as IMS), its
classes turned into the IMS ones (snow.PARTS reads them the same way), one column repeated at the end so a point on
the date line has both neighbours, and the grid padded with zeros (outside the chart) to a multiple of
snow.COARSE. 2256 x 9008 bytes, 20 MB.

The file names carry the time the chart was made (..._c<YYYYMMDDhhmmss>...), so the newest is found in the year's
directory listing, not built from the date. NetCDF-4 is HDF5, read with h5py (the add-on's one dependency for this).
"""
import calendar
import io
import re

import numpy as np

from . import snow

BASE = "https://www.star.nesdis.noaa.gov/pub/smcd/emb/snow/gmasi_enterprise_2km_operational/{y}/"
NAME = re.compile(r"GMASI-Snowice-2km_v1r1_blend_s(\d{8})\d*_e\d+_c\d+\.nc")   # v1r1 only: v1r0 lost AMSR2 in 2026
CREDIT = "NOAA NESDIS STAR, Global Multisensor Automated Snow and Ice Mapping System (GMASI) 2 km, v1r1"
FULL = (9000, 18000)
STEP = 2
D = 0.02 * STEP                     # degrees per kept cell
LAT0 = -0.01                        # the first kept row's centre (row 4500 of the full grid)
LON0 = -179.99                      # the first column's centre
NY, NX = FULL[0] // 2 // STEP, FULL[1] // STEP                     # 2250 x 9000 kept, before the wrap and padding
# GMASI class -> IMS class (snow.py): water 1, land 2, ice 3, snow 4; undetermined: plain land or water; else outside
LUT = np.zeros(256, np.uint8)
for _g, _i in ((0, 1), (1, 2), (2, 4), (3, 3), (100, 2), (110, 1)):
    LUT[_g] = _i


def listing_url(year):
    return BASE.format(y=year)


def newest(html):
    """(day start s UTC, file name) of the newest v1r1 chart in a directory listing, or None."""
    best = None
    for m in NAME.finditer(html if isinstance(html, str) else html.decode("latin-1")):
        day = float(calendar.timegm((int(m[1][:4]), int(m[1][4:6]), int(m[1][6:]), 0, 0, 0)))
        if best is None or day > best[0] or (day == best[0] and m[0] > best[1]):   # a remake of a day: the later one
            best = (day, m[0])
    return best


def parse(raw):
    """{"cls": the southern class grid (uint8, as above), "snow_km2": snow on land north of 60 S (outside Antarctica:
    NOAA's own figure), "ice_km2": sea and lake ice} from a chart file's bytes."""
    import h5py
    with h5py.File(io.BytesIO(raw), "r") as f:
        v = f["SnowIceMap"]
        if v.shape != FULL:
            raise ValueError(f"GMASI chart: {v.shape}, not {FULL}")
        lat, lon = f["Latitude"], f["Longitude"]
        if abs(float(lat[FULL[0] // 2]) - LAT0) > 0.005 or abs(float(lon[0]) - LON0) > 0.005:
            raise ValueError("GMASI chart: not the grid expected (90 N, 180 W at 0.02 degrees)")
        g = v[FULL[0] // 2:][::STEP, ::STEP]               # the half read whole, then thinned (h5py's strides: slow)
        areas = {"snow_km2": float(f["SnowAreaExtentSouthernHemisphere"][()]),
                 "ice_km2": float(f["IceAreaExtentSouthernHemisphere"][()])}
    cls = LUT[g.view(np.uint8)]
    k = snow.COARSE
    out = np.zeros((-(-NY // k) * k, -(-(NX + 1) // k) * k), np.uint8)
    out[:NY, :NX] = cls
    out[:NY, NX] = cls[:, 0]                                   # the date line: 180 W again, east of 179.95 E
    return dict(areas, cls=out)


def colrow(lon, lat):
    """Fractional (col, row) on the southern chart of lon/lat degrees (arrays); north of the equator: off the grid."""
    c = np.mod(np.asarray(lon, np.float64) - LON0, 360.0) / D
    r = (LAT0 - np.asarray(lat, np.float64)) / D
    r = np.where(r < 0, np.where(r > -0.5, 0.0, -1.0), np.minimum(r, NY - 1))   # the equator's and the pole's half cell
    return c, r

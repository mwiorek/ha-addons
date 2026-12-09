"""Maps that are a series of pictures: the historical atlases. One entry in the rotation, `R1H` (Europe through
history) or `R7H` (Scandinavia through history), shows every year of its series within the map's own time: with
2 minutes per map and 10 years installed, each year stays 12 seconds, then the rotation moves on.

Each year is a map of its own to the files (artmode/files.py): R1H1397_4k.png, R1H1397N_4k.png, places/R1H1397.json,
grids/R1H1397.npz, in Swedish R1H1397_sv_4k.png and places/R1H1397_sv.json (world-map history.py `addon` writes them,
a map pack carries them). The series shows the years that are installed, oldest first; it is installed when one is.
"""

SERIES = {
    "R1H": ("Europe", [1397, 1617, 1658, 1721, 1809, 1871, 1923, 1949, 1991, 1993, 2008]),
    "R7H": ("Scandinavia", [1397, 1617, 1658, 1721, 1809, 1923, 1949, 1991]),
}
NAMES = {sid: f"{place} through history" for sid, (place, _) in SERIES.items()}
NAMES.update({f"{sid}{y}": f"{place} in {y}" for sid, (place, ys) in SERIES.items() for y in ys})
MIN_SECONDS = 10.0          # a year never shows for less: an upload to the Frame takes a few seconds


def is_series(map_id):
    return map_id in SERIES


def all_frames(series_id):
    return [f"{series_id}{y}" for y in SERIES[series_id][1]]


def frames(series_id, available):
    """The series' years whose files are installed, oldest first. `available(map id)`: as files.available."""
    return [f for f in all_frames(series_id) if available(f)]


def series_of(map_id):
    """`R1H1397` -> `R1H`; None for a map that is not a year of a series."""
    return next((sid for sid in SERIES if map_id.startswith(sid) and map_id[len(sid):].isdigit()
                 and map_id in all_frames(sid)), None)


def seconds(minutes, n):
    """How long each of `n` years shows when the series has `minutes` in the rotation."""
    return max(MIN_SECONDS, minutes * 60.0 / max(1, n))

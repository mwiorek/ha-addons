"""Maps shipped as layers (layers.py), stacked here at run time: the ground, with the day's snow laid in when the
snow layer is on, then the labels, then the map's own panel.

    <id>_ground_4k.png      RGB    everything a label edit leaves alone: relief, washes or data, rivers, borders
    <id>_snow_4k.png        RGB    the same ground with every bit of land snowed and all water iced (the snow layer
                                   lies under a data map's field: the population hot spots stay on top of it)
    <family>_landw_4k.png   L      each pixel's land share: snow goes on the land, ice on the water
    <family>_labels_4k.png  RGBA   every name, one per family and theme (R1 and R1N): R1, R1P, R1T ... share it
    <id>_panel_4k.png       RGBA   this map's own title, key or flags, scale bar and frame
    <id>.stack.json                {"labels": "<family or id>", "family": "<family>"}: which labels layer the map
                                   takes (its own when its key lies over the map, R7P), and whose land share.
                                   "live": "ice" (P1): the day's snow and ice always lie in it, whatever the snow
                                   switch says; "stamp": where and how the charts' date is written in its title

The night map's files carry its N (R1PN_ground_4k, R1N_labels_4k). Every file may come in the add-on's language
(R1_sv_labels_4k: files.localized), and from any source: a labels layer in "my maps" (editor/push_labels.py) takes
over from the pack's, so a label edit reaches the TV without a new pack.

The snow layer is the snow maps' blend (live.rebuild_combined, X the cover 0..1), on any ground that has a snow
sheet. One chart a day per hemisphere, shared with the snow maps (live.snow_field)."""
import json
import os
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import files

CACHE = {}          # stem -> {"key", "pic"}: a stacked picture, until a file or the snow chart changes


def _find(stem):
    """(source, path) of the first copy of a layer picture (.png only: the layers carry alpha), or None."""
    for src, p in files.picture_candidates(stem, files.builtin_dirs()[0]):
        if p.endswith(".png") and os.path.isfile(p):
            return src, p
    return None


def meta(map_id):
    """The map's <id>.stack.json, or None when the map is not shipped as layers."""
    for _, p in files.candidates("", f"{map_id}.stack.json", files.builtin_dirs()[0]):
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as f:
                    return json.load(f)
            except (OSError, ValueError) as e:
                files.PROBLEMS.append(f"{os.path.basename(p)}: {e.__class__.__name__}")
    return None


def is_stacked(map_id):
    """Whether the map is shipped as layers: its stack.json and both grounds (day and night)."""
    return meta(map_id) is not None and all(_find(f"{s}_ground_4k") for s in (map_id, map_id + "N"))


def has_snow(map_id):
    """Whether the map can take the snow layer: a snow sheet for both themes and the land share."""
    m = meta(map_id)
    return (m is not None and all(_find(f"{s}_snow_4k") for s in (map_id, map_id + "N"))
            and _find(f"{m.get('family', m['labels'])}_landw_4k") is not None)


def always_snow(map_id):
    """Whether the map is never drawn without the day's snow and ice (the polar map: without it the Arctic would be
    open water all year)."""
    m = meta(map_id)
    return m is not None and m.get("live") == "ice" and has_snow(map_id)


def snow_twin(map_id):
    """A map's live snow map, when the map takes no snow layer itself but `<id>S` is live and installed (the local
    maps: L1 -> L1S, L1P -> L1PS); else None. The card's snow state on such a map shows the twin."""
    from . import files, live
    twin = map_id + "S"
    if map_id.endswith("S") or has_snow(map_id) or not live.is_live(twin):
        return None
    return twin if files.available(twin) else None


def resolve(map_id):
    """(the map to draw, snow forced on): a snow map's id (R1S, W1S) with no calibration of its own (live.json) but
    its political map stacked with a snow sheet is that map with the snow layer on; a map that always carries its ice
    (P1) is itself, snow on; any other id is itself."""
    from . import live
    if map_id.endswith("S") and not live.is_live(map_id) and has_snow(map_id[:-1]):
        return map_id[:-1], True
    return map_id, always_snow(map_id)


def _load(stem, mode):
    got = _find(stem)
    if got is None:
        raise FileNotFoundError(f"no layer {stem}")
    src, p = got
    im = Image.open(p)
    im.load()
    if im.size != (3840, 2160):
        raise ValueError(f"{os.path.basename(p)}: {im.size[0]} x {im.size[1]}, not 3840 x 2160")
    files.SOURCES[stem] = src
    files.KINDS[stem] = "png"
    return im.convert(mode), os.path.getmtime(p)


def _stamp(im, st, text, night, panel=""):
    """The charts' date in the title plate, centred at st["at"][language of the panel file drawn] (4K px)."""
    at = next((xy for lg, xy in st["at"].items() if f"_{lg}_panel" in panel), st["at"]["en"])
    from .layers import FONTS
    font = ImageFont.truetype(os.path.join(FONTS, st["font"]), int(st["px"]))
    ImageDraw.Draw(im).text(tuple(at), text, font=font, fill=tuple(st["night" if night else "day"]), anchor="mm")


def pictures(map_id, grid, snow=False, now=None):
    """(day, night) RGB arrays of a stacked map; with `snow`, the day's snow and ice in its ground."""
    from . import live
    m = meta(map_id)
    fam, land = m["labels"], m.get("family", m["labels"])    # R7P: its own labels; the land share is the family's
    cover, info = None, None
    if snow:
        cover, info = live.stacked_cover(map_id, grid, now, **({"keep": True} if m.get("live") == "ice" else {}))
    pics = []
    for night in (False, True):
        sid, lid = (map_id + "N", fam + "N") if night else (map_id, fam)
        stems = [f"{sid}_ground_4k", f"{lid}_labels_4k", f"{sid}_panel_4k"]
        if cover is not None:
            stems += [f"{sid}_snow_4k", f"{land}_landw_4k"]
        key = (tuple((s, f, os.path.getmtime(f[1]) if f else None) for s in stems for f in [_find(s)]), info and (info.get("source"), info.get("valid"), info.get("south_valid")))
        hit = CACHE.get(sid)
        if hit and hit["key"] == key:
            pics.append(hit["pic"])
            continue
        t0 = time.time()
        ground = np.asarray(_load(stems[0], "RGB")[0])
        if cover is not None and cover[0] is not None:
            c22 = np.asarray(_load(stems[3], "RGB")[0])
            landw = np.asarray(_load(stems[4], "L")[0])[..., None]
            ground = live.rebuild_combined(ground, c22, landw, 0.0, 1.0, *cover[:2])
        im = Image.fromarray(np.ascontiguousarray(ground)).convert("RGBA")
        im.alpha_composite(_load(stems[1], "RGBA")[0])
        im.alpha_composite(_load(stems[2], "RGBA")[0])
        im = im.convert("RGB")
        if m.get("stamp") and info is not None:
            _stamp(im, m["stamp"], live.charts_date(info), night, os.path.basename(_find(stems[2])[1]))
        pic = np.asarray(im)
        CACHE[sid] = {"key": key, "pic": pic}
        print(f"stack {sid}: stacked{' with snow' if cover is not None else ''} in {time.time() - t0:.1f}s", flush=True)
        pics.append(pic)
    return tuple(pics)

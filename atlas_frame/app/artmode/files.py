"""Where the add-on finds a map's files. Three sources, tried in this order for each file:

    maps folder   the add-on option `maps_folder`, for example a NAS share mounted in Home Assistant
                  at /share/atlas (`atlas.py render --sync` writes there)
    my maps       the add-on's own config folder, /config/maps inside the add-on, which is
                  addon_configs/<…>_atlas_frame/maps on the Samba share: unzip a map pack there
    pack          an installed map pack (artmode/packs.py: a licensed .atlaspack dropped into
                  /share/atlas_frame/packs, unpacked by the add-on into /data/packs). All of a map's
                  files come from the newest pack whose licence lists the map (latest issue date, then
                  highest licence number), never from an older pack or one that does not list it
    template      the copies built into the add-on (only The World, W1, in the public build); a map
                  built in is never taken from a pack

A map that is not built in is shown only while an installed pack's licence covers it (`available`).

A file that is missing, unreadable or the wrong size in one source is skipped, with a note, so a
half-synced folder never breaks a push. With `maps_source: templates` only the built-in copies are
used.

Layout of the maps folder, of my maps and of an installed pack, as `atlas.py render --out` and packs.py write it:
    <id>_4k.png, <id>N_4k.png     the day and night maps, lossless (or .jpg; within a source the
                                  .png is tried first, so a lossless copy takes over from a JPEG)
    places/<id>.json              the map's places, label boxes and legend spot (artmode/places.py)
    grids/<id>.npz                the map's globe grid (artmode/grids.py)
"""
import os

EXTERNAL = os.environ.get("ATLAS_EXTERNAL", "")      # set by the service from `maps_folder`
OWN = os.environ.get("ATLAS_OWN", "/config/maps")    # my maps: the add-on's own config folder
TEMPLATES_ONLY = False                               # `maps_source: templates`: built-in copies only
SOURCES = {}            # what came from where in the last render: {"R1_4k": "maps folder", ...}
KINDS = {}              # which kind each picture was in the last render: {"R1_4k": "png", ...}
PICTURE_EXTS = (".png", ".jpg")     # lossless first
PROBLEMS = []           # files skipped in the last render, and why


def owner(name):
    """The map id a file belongs to: its name up to the first _ or . (R1P_sv_4k.png, places/R1P.json,
    R1P.live.json -> R1P). A night layer's id (R1PN_ground_4k, R1N_labels_4k) is its map's when no pack lists and the
    add-on does not carry the N id itself."""
    from . import packs
    base = os.path.basename(name)
    mid = base[:min(i for i in (base.find("_"), base.find("."), len(base)) if i >= 0)]
    if mid.endswith("N") and len(mid) > 1 and not (packs.holder(mid) or built_in(mid)) \
            and (packs.holder(mid[:-1]) or built_in(mid[:-1])):
        return mid[:-1]
    return mid


def folders(name=None):
    """[(source, folder)] of the side-loaded sources to look in for file `name`, in the order to try: the maps
    folder, my maps, then the installed packs (artmode/packs.py): for a map a pack lists, only the newest pack that
    lists it. A map the add-on carries itself comes from the add-on, never from a pack (an older pack's World does
    not hide the World an add-on update brings). Without a name: every pack, newest first."""
    if TEMPLATES_ONLY:
        return []
    from . import packs
    side = [(src, d) for src, d in (("maps folder", EXTERNAL), ("my maps", OWN)) if d]
    mid = owner(name) if name else None
    if mid and built_in(mid):
        return side
    return side + packs.folders(mid)


def localized(name):
    """The file of `name` in the add-on's language (artmode/lang.py), or None in English. The suffix goes after
    the map id: W1_4k > W1_sv_4k, W1L_k_4k > W1L_sv_k_4k, W1.json > W1_sv.json, W1L.live.json > W1L_sv.live.json."""
    from . import lang
    suf = lang.suffix()
    if not suf:
        return None
    cut = min(i for i in (name.find("_"), name.find("."), len(name)) if i >= 0)
    return name[:cut] + suf + name[cut:]


def _names(name, local):
    """`name`'s own-language file first (when `local` and the add-on is not in English), then `name`: a map not yet
    drawn in the language shows in English rather than not at all."""
    loc = localized(name) if local else None
    return [loc, name] if loc else [name]


def candidates(sub, name, builtin_dir):
    """[(source, path)] in the order to try: the maps folder, my maps, then the built-in template. A map's places
    file and its live sidecar hold names, so each source offers its own-language copy first."""
    local = sub == "places" or name.endswith(".live.json")
    out = []
    for n in _names(name, local):                      # the language first, in every source; then English
        for src, d in folders(name) + [("template", None)]:
            out.append((src, os.path.join(builtin_dir, n) if d is None
                        else os.path.join(d, sub, n) if sub else os.path.join(d, n)))
    return out


def picture_candidates(stem, builtin_dir):
    """[(source, path)] for a map picture ("R1_4k"): the language's copy (R1_sv_4k) in each source in order, then the
    English one in each; each .png before its .jpg."""
    out = []
    for n in _names(stem, True):
        for src, d in folders(stem) + [("template", builtin_dir)]:
            out += [(src, os.path.join(d, n + ext)) for ext in PICTURE_EXTS]
    return out


def builtin_dirs():
    """The built-in maps, grids and places folders (as artmode.render and artmode.places use them)."""
    here = os.path.dirname(os.path.abspath(__file__))
    return (os.environ.get("ATLAS_MAPS", os.path.join(os.path.dirname(here), "renders")),
            os.environ.get("ATLAS_GRIDS", os.path.join(here, "grids")),
            os.environ.get("ATLAS_PLACES", os.path.join(here, "places")))


def built_in(map_id):
    """Whether the add-on itself carries the map: its day picture is among the built-in maps, or the map is built
    in as layers (its stack.json there: the Worlds since 0.5.22, artmode/stack.py)."""
    maps = builtin_dirs()[0]
    return (any(os.path.isfile(os.path.join(maps, f"{map_id}_4k{ext}")) for ext in PICTURE_EXTS)
            or os.path.isfile(os.path.join(maps, f"{map_id}.stack.json")))


def available(map_id):
    """Whether a map can be shown: built in, or covered by an installed pack's licence (artmode/packs.py); and its
    day and night pictures (or its layers: artmode/stack.py), places and grid each exist in some source. Only that
    they exist; a bad one is still skipped, with a note, when it is loaded. A snow map's id (R1S) with no
    calibration of its own is available when its map is, stacked with a snow sheet (stack.resolve)."""
    from . import packs, stack
    shown, _ = stack.resolve(map_id)
    if not any(built_in(m) or packs.licensed(m) for m in {map_id, shown}):
        return False
    maps, grids, places = builtin_dirs()

    def has(sub, name, d):
        return any(os.path.isfile(p) for _, p in candidates(sub, name, d))
    need = [("places", ".json", places), ("grids", ".npz", grids)]
    pics = stack.is_stacked(shown) or \
        all(any(os.path.isfile(p) for _, p in picture_candidates(stem, maps)) for stem in (f"{shown}_4k", f"{shown}N_4k"))
    return pics and all(has(sub, map_id + ext, d) or has(sub, shown + ext, d) for sub, ext, d in need)


def reset():
    SOURCES.clear()
    KINDS.clear()
    del PROBLEMS[:]

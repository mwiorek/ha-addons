"""The words the add-on draws itself, at run time, in the chosen language (add-on option `language`).

The maps carry their own names: a Swedish map is a separate set of files (<id>_sv_4k.png,
places/<id>_sv.json, <id>_sv.live.json; files.py tries them first and falls back to English).
What is drawn over the map on every push is translated here: the weather cartouche, the home
reading, the live keys' stamps. English is the code's own text; another language looks it up in
STRINGS and keeps the English for anything it lacks.

Self-contained on purpose: the add-on has no labels/ folder, only this package.
"""
import time

LANG = "en"
LANGS = ("en", "sv")

STRINGS = {
    "sv": {
        # barometer dial and trend
        "Stormy": "Storm", "Rain": "Regn", "Change": "Ostadigt", "Fair": "Vackert", "Very Dry": "Mycket torrt",
        "falling": "fallande", "rising": "stigande", "steady": "oförändrat",
        # Beaufort's scale with the Swedish names (SMHI's older wording)
        "Calm": "Lugnt", "Light Air": "Nästan lugnt", "Light Breeze": "Lätt bris", "Gentle Breeze": "God bris",
        "Moderate Breeze": "Frisk bris", "Fresh Breeze": "Styv bris", "Strong Breeze": "Hård bris",
        "Moderate Gale": "Styv kuling", "Fresh Gale": "Hård kuling", "Strong Gale": "Halv storm",
        "Whole Gale": "Storm", "Storm": "Svår storm", "Hurricane": "Orkan",
        # the cartouche
        "Observations at {place}": "Observationer i {place}", "the Air": "Luften", "Celsius": "Celsius",
        "feels like {t}°": "känns som {t}°", "{name} from the {point}": "{name} från {point}",
        "Home": "Hemma",
        # live keys
        "million km²": "miljoner km²", "{p} % of the northern land": "{p} % av norra halvklotets land",
        "{src} chart of {d}": "{src}-karta från {d}", "No {src} chart since {d}: no snow shown":
            "Ingen {src}-karta sedan {d}: ingen snö visas",
        "No {src} chart yet: no snow shown": "Ingen {src}-karta än: ingen snö visas",
        "No ice chart yet": "Ingen iskarta än", "Arctic {n} · Antarctic {s}": "Arktis {n} · Antarktis {s}",
        "GFS, {d}": "GFS, {d}", "No live data: the 1970 to 2000 average": "Inga aktuella data: medel för 1970 till 2000",
    },
}
DAYS = {"sv": ("måndag", "tisdag", "onsdag", "torsdag", "fredag", "lördag", "söndag")}
MONTHS = {"sv": ("januari", "februari", "mars", "april", "maj", "juni", "juli", "augusti", "september",
                 "oktober", "november", "december")}
MONTHS_SHORT = {"sv": ("jan", "feb", "mar", "apr", "maj", "jun", "jul", "aug", "sep", "okt", "nov", "dec")}
# compass letters: the Swedish rose reads N, O (öster), S, V (väster); "by" is "till" (N.t.O.)
POINT_LETTERS = {"sv": {"E": "O", "W": "V", "b": "t"}}


def use(lang):
    """Set the language from the add-on option; anything unknown is English."""
    global LANG
    LANG = lang if lang in LANGS else "en"


def t(text, **kw):
    """`text` (English, as the code writes it) in the current language, with {fields} filled in."""
    s = STRINGS.get(LANG, {}).get(text, text)
    return s.format(**kw) if kw else s


def heading_date(local):
    """The cartouche's date line for an aware datetime."""
    if LANG == "sv":
        day = DAYS["sv"][local.weekday()]
        return f"{day[0].upper()}{day[1:]} den {local.day} {MONTHS['sv'][local.month - 1]}, kl. {local:%H}·{local:%M}"
    n = local.day
    nth = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{local:%A}, the {n}{nth} of {local:%B}, at {local:%H}·{local:%M}"


def point(p):
    """A compass point written the old way (W.S.W.) in the current language (V.S.V.)."""
    m = POINT_LETTERS.get(LANG)
    return "".join(m.get(c, c) for c in p) if m else p


def utc_date(secs, with_year=True, with_time=False):
    """'28 Nov 2026' / '28 nov 2026', '28 Nov 12:00 UTC': a day (and hour) of a data source."""
    g = time.gmtime(secs)
    mon = MONTHS_SHORT[LANG][g.tm_mon - 1] if LANG in MONTHS_SHORT else time.strftime("%b", g)
    out = f"{g.tm_mday} {mon}" + (f" {g.tm_year}" if with_year else "")
    return out + (time.strftime(" %H:%M UTC", g) if with_time else "")


def long_date(secs, with_year=True):
    """'27 December 2026' / '27 december 2026': the UTC day of a data source, written out for a title."""
    g = time.gmtime(secs)
    mon = MONTHS[LANG][g.tm_mon - 1] if LANG in MONTHS else time.strftime("%B", g)
    return f"{g.tm_mday} {mon}" + (f" {g.tm_year}" if with_year else "")


def suffix():
    """'' in English, else '_<lang>': inserted into a map's file names (W1_sv_4k.png, places/W1_sv.json)."""
    return "" if LANG == "en" else f"_{LANG}"

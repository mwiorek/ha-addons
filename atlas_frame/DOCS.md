# Atlas Frame (Home Assistant add-on)

Shows the atlas on The Frame's Art Mode, or on any screen that can show a picture file: one map at a
time, lit by the sun of that moment, with the moon, cut to the next map every few minutes.
Controlled from Home Assistant; reports back on `sensor.atlas_frame`.

## What it does
Every few seconds it reads its controls. While the Frame is in Art Mode it pushes the next map when
one is due, when Art Mode comes on, when you press "next map", or when you change a control. Each
push: render (about 1 s), write the picture to its output files (see Other screens), then upload,
select and delete its own previous upload on the Frame. The files are updated even while the Frame
is away. It never wakes a TV in
standby, never pushes while the TV shows anything but Art Mode, and never touches pictures it did
not upload. If the TV or a data source does not answer, it waits or leaves that layer out.

## Install
1. **Add the repository:** Settings, Add-ons, Add-on Store, the three dots, Repositories, add
   `https://github.com/mwiorek/ha-addons`.
2. **Install** "Atlas Frame" from the store. Home Assistant downloads a ready-made image, so this
   takes moments; updates appear like any other add-on's.
3. **Check the weather entity.** The add-on's Configuration option `weather_entity` defaults to
   `weather.forecast_home`, which does not exist on every system. Open Developer Tools, States,
   search "weather.", and if that name is not there, set `weather_entity` to the one you have. With a
   wrong name the weather cartouche and city weather are left out.
4. **Controls:** copy `atlas_frame_package.yaml` (in the repository's `atlas_frame` folder) to
   `config/packages/atlas_frame.yaml`, and make sure `configuration.yaml` has
   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```
   The `packages:` line goes **under your existing `homeassistant:` key**. Do not add a second
   `homeassistant:` block: that breaks the configuration. Restart Home Assistant. Without the
   package the add-on runs on defaults: follow the sun, 2 minutes, every installed map.
5. **Switch on the layers you want.** The helpers `atlas_frame_weather` (temperature and wind at
   the cities) and `atlas_frame_home_readings` (your own sensor at home) start **off**, and those
   layers only draw once they are on. The weather cartouche (`atlas_frame_legend`) and the moon
   (`atlas_frame_moon`) start on.
6. **Home sensors (optional):** in the add-on options, `home_sensors` takes your own Home Assistant
   sensors: `temperature`, `pressure`, `wind_speed`, and `wind_from` (the direction the wind blows from,
   in degrees or as N, NW, …). Any unit Home Assistant shows works (°C or °F; hPa, inHg, mmHg …; m/s,
   km/h, mph, knots): each sensor is converted from its own unit. Empty fields are fine. A sensor you set
   here is what the legend and the home dot show; the weather entity fills only the rest.
7. **Maps:** **The World** and **The World (population)** are built in; there is nothing to set up.
8. **Start** the add-on. It begins in **preview** mode: no TV needed, each picture is written to
   `/share/atlas_frame/latest.jpg` (the `share` folder on the Samba share). To watch it without
   opening the share, add a *Local File* camera or a *Picture* card pointing at that file. That
   file stays on when the Frame is set up; it is also how other TVs show the maps (Other screens).

### How to tell it is working
- The add-on's Log shows `Atlas Frame started: preview pictures in /share/atlas_frame, ...`.
- `sensor.atlas_frame` appears under Developer Tools, States. **Look at its `maps_missing`
  first**: it names chosen maps that are not installed (an empty maps folder shows up here).
- `latest.jpg` changes every few minutes, or at once when you press `input_button.atlas_frame_next`.

## When the Frame is on the wall
Not tested on a real TV yet (see the end of this page). Start in preview mode first.
1. Give the Frame a fixed IP address in the router.
2. Add-on Configuration: `tv_host` = that address, `preview_only` off. Restart the add-on.
   (`preview_only` on means: leave the Frame alone and only write the output files.)
3. Put the TV in Art Mode. The first time, the TV asks to allow "Atlas": allow it. The add-on keeps
   the permission in its own storage.
4. **Watch the first push**: the map should change while staying in Art Mode. If the TV accepts the
   upload but the picture does not change, turn on the add-on option `select_show` and restart.

## Maps
The add-on comes with **The World** (W1), **The World (population)** (W1P: the same sheet with
where people live in place of the countries' colours, by day the density as a heat, by night the
lights of the cities) and **The World (temperature)** (W1T: the mean annual temperature of land and
sea, 1970 to 2000, with the real city lights by night) and **The World (economic output)** (W1G: what
the people round each place produce, estimated from where people live and their country's GDP per person,
red in the rich city centres and blue on land with little or none; by night under dimmed city lights) and
**The World (GDP per person)** (W1C: how much each person produces, by district, 2024, at purchasing power
parity, from Kummu et al. 2025; land where nobody lives stays plain paper; by night under the city lights).
**The World (temperature now)** (W1L) is the
same sheet coloured by the current temperature: every two hours the add-on fetches the NOAA GFS model's
air temperature over land and sea surface temperature (about 2 MB, from the PacIOOS ERDDAP server at
pae-paha.pacioos.hawaii.edu, so Home Assistant needs internet access) and recolours the map once; the
pushes in between cost no more than any other map. Its legend shows the hour's values at a few places
and the model time. If the server cannot be reached the last data is kept; after 12 hours without
data the map shows the 1970 to 2000 average instead, and its legend says so.
**The World (snow and ice now)** (W1S, not built in) and the regions' snow maps, **R1S to R22S** (e.g. R1S
Europe (snow and ice now), R7S Scandinavia (snow and ice now); none built in, each shown once its files are installed) are the political maps with the day's snow on the land and ice on the sea and lakes laid over them,
from two daily NOAA charts: north of the equator the Northern Hemisphere's IMS chart (4 km, about 450 KB a day from
noaadata.apps.nsidc.org; U.S. National Ice Center, NSIDC G02156, doi:10.7265/N52R3PMC, free with credit; it comes out
early afternoon UTC), south of it the global GMASI chart (NOAA NESDIS STAR, 2 km, read at 4 km, about 6 MB a day from
www.star.nesdis.noaa.gov, public domain; it comes out about 02:30 UTC), fetched only for a map that reaches south of
the equator. The two meet at the equator. The add-on looks for new charts every three hours and lays the snow once per
chart; mountains show through the snow, and borders and names stay on top. IMS is checked by NOAA's analysts, GMASI is
fully automated, so the north stays with IMS. They keep
the political maps' own panels and insets (the World's most populous nations, Europe's flags by day and largest cities by
night) and carry no snow key; the chart's date and the day's snow and ice areas are on
`sensor.atlas_frame`. With no chart for a hemisphere, or none for a week, the map shows no snow there.

**The Polar Regions** (`P1`, not built in: shown once its map pack is installed) puts the Arctic and Antarctica side by
side and always carries the day's ice, whatever the snow switch says: one map for the whole year, with no month to choose.
The title plate gives the charts' date, and two fine lines show how far the sea ice reached at its greatest and least that
year. Each pole stands under its own sun, so in December the Arctic lies in the polar night while the midnight sun is on
Antarctica, and in June the other way round; the paper round the two discs takes the light at home. If no new chart can be
fetched the last one stays, with its own date.

Each data map carries its
own legend in the bottom-left box. **The World (land cover)** (W1U: forest, cropland, pasture, towns
and desert, blended where they share the ground) is known to the add-on but not shipped with it: it
joins the rotation once its files are installed beside the add-on. **The World (clock)** (W1Z: how far
the clock runs ahead of the sun, each time zone shaded west to east, its borders in red) likewise: it comes in three
versions for the three states of the world's clocks, W1ZW (northern winter), W1ZS (northern summer) and W1ZM (the
mixed weeks in March and around 1 November, when North America is on summer time and Europe is not). Put `W1Z` in the
rotation and the add-on shows the version that matches today's clocks; the option `clock_version` (`current`,
`winter`, `summer`, `mixed`) pins one instead. Any version that is installed can be shown; W1Z is skipped until one
is. More maps can be added beside them, without
rebuilding or updating the add-on, from either of two folders:

- **My maps:** the add-on's own folder, `addon_configs/e353e52e_atlas_frame/maps` on the Samba share
  (`/config/maps` inside the add-on; it is made on first start). Put a map's files there. The first
  part of the name comes from the repository address; look at the `addon_configs` folder on your
  share if yours differs.
- **A maps folder on the NAS:** Settings, System, Storage, Add network storage. Usage **Share**,
  a name such as `atlas`, the NAS address and folder. It appears to the add-on as `/share/atlas`;
  set the option `maps_folder: /share/atlas` and restart the add-on once.

Both take the same layout, which the atlas renderer writes:

```
R7_4k.png  R7N_4k.png     the day and night maps, 3840 x 2160, lossless (.jpg also works)
places/R7.json            the map's places, label boxes and legend spot
grids/R7.npz              the map's globe grid
```

A map joins the rotation at its next turn once all four of its files are there; until then it is
skipped. `sensor.atlas_frame` lists `maps_available`, `maps_missing` names the maps you named one
by one that are not installed, and `maps_catalog` lists every map id with its name and whether it is
built in, which pack carries it, or not installed. The same folders also **update** a map: a newer copy of a built-in or
side-loaded file is used at the map's next turn.

**Lossless maps:** the map pictures can be `.png` or `.jpg`. Use PNG: every picture the add-on
makes starts from these, so a JPEG base map's softness (colour stored at half resolution, which
blurs thin coloured lettering) is in every render after it. Within a folder the `.png` is used
before the `.jpg`, so dropping a PNG beside a JPEG upgrades that map at its next turn.
`files_from` on the sensor says which kind was used, e.g. `my maps (png)`.

For each file the add-on uses the first good copy: the maps folder, then my maps, then the built-in
one. A file that is incomplete or not 3840 x 2160 is skipped, with a note, so a half-copied map
never breaks a push; if the NAS is offline the other maps carry on. `files_from` on the sensor
shows where the map on the wall came from.

**Which clock map:** the option `clock_version` decides what `W1Z` shows: `current` (default) the version whose
clocks match today's, so it changes by itself in March, April, October and November; `winter`, `summer` or `mixed`
always that one (or today's, if that one is not installed).

**Back to the built-in maps:** set the option `maps_source: templates` and restart. Side-loaded files
are left where they are and ignored until you set it back to `auto`.


### Map packs

Further maps come as **map packs**: one `.atlaspack` file per purchase, licensed to you.

1. Copy the file, as it is (do not unzip it), into `share/atlas_frame/packs` on Home Assistant
   (over Samba: `\\homeassistant\share\atlas_frame\packs`; the folder appears once the add-on has started).
2. Within a minute the add-on checks the pack's licence, installs its maps into its own storage and
   lists the pack under `map_packs` on `sensor.atlas_frame`, with the name it is licensed to.
3. Add `pack:<pack id>` (or the pack's map ids, or `installed`) to `input_text.atlas_frame_maps` to put them in the rotation.

Delete the file to remove the pack; replace it to update it. A pack whose licence does not check out,
or whose files were changed, is not installed and is listed under `map_packs: refused` with the reason.
A map that is not built into the add-on is shown only while an installed pack's licence covers it.

**More than one pack with the same map: the newest wins.** When two installed packs both carry a map, the add-on
takes that map from the pack whose licence was issued last (its date, then the higher licence number: L0048 over
L0012), whatever the files are called; you need not remove the old pack first. All of a map's files (pictures,
names, grid, live data, layers) come from that one pack, never some from an older one. A map built into the add-on
(the Worlds) always comes from the add-on, so an old pack's World never hides the names an add-on update brings.
Your maps folder and *my maps* still come before any pack.

### Through history

Two map series show the same land under the borders and names of other years: **Europe through history** (`R1H`:
1397, 1617, 1658, 1721, 1809, 1871, 1923, 1949, 1991, 1993, 2008) and **Scandinavia through history** (`R7H`: 1397,
1617, 1658, 1721, 1809, 1923, 1949, 1991). They are not built in; they come as a map pack. In the rotation a series
counts as **one map**: when its turn comes the add-on shows every year in order, oldest first, and shares the minutes
per map between them. Two minutes over Europe's eleven years is about 11 seconds a year; the add-on never shows a year
for less than 10 seconds, so a short time with many years runs a little longer than the minutes. Then the rotation
moves on to the next map. Pressing *next* during a series skips the rest of it.

One year alone also works: `R1H1658` is Europe in 1658, shown for the full minutes. Day and night follow the sun as on
every other map. By night the lights are those an earlier age might have shown from orbit, an approximation drawn
from today's lights where people live (so no oil-field flares): none before gas lighting (up to 1809), a faint glow
over the very largest cities in 1871, the big cities in 1923, towns joining them by 1949, today's from 1991; with the language set to Swedish
the plates are in Swedish (*Europa vid Kalmarunionen*, *Svenska stormakten efter freden i Roskilde*). The pack's files
are named by year: `R1H1658_4k.png`, `R1H1658N_4k.png`, `R1H1658_sv_4k.png`, `R1H1658N_sv_4k.png`,
`places/R1H1658.json`, `places/R1H1658_sv.json`, `grids/R1H1658.npz`. `sensor.atlas_frame` shows the series on the wall
under `series` (its id, the year, how many years and the seconds per year).

The borders are drawn from Natural Earth's modern states and provinces, cut by hand where history differs, and, outside
the Nordic lands, from historical-basemaps (A. Ourednik, GPL-3.0): a picture of each age, not a surveyor's line.

### Local maps

City and county sheets, not built in, come as a map pack: **Stockholm city** (`L1`, and `L1P` its population),
**Årsta** (`L2`), **Stockholms län** (`L3`, `L3P`), **Göteborg city** (`L4`, `L4P`) and **Västra Götaland** (`L5`,
`L5P`, Göteborg's county at the Stockholms län scale), in Swedish, by day and by night with the street lights. The
rotation word `local` puts them all in; the maps card has a row for each.

Five cities abroad follow at Stockholm city's scale (28 x 16 km), so they compare: **London** (`L6`), **Paris** (`L7`),
**Copenhagen** (`L8`), **Berlin** (`L9`) and **Barcelona** (`L10`), each divided into its own boroughs, arrondissements,
bydele, Ortsteile or districts by their borders on one land colour, with its metro by its own mark. Each has its
population map too (`L6P` ... `L10P`), from its own country's census: ONS Census 2021 by LSOA (London), INSEE 2022 by
IRIS (Paris), Eurostat's 2021 census grid at 1 km (Copenhagen), Zensus 2022 on its 100 m grid (Berlin) and INE's
Censo 2021 by sección (Barcelona), each spread onto the buildings as Stockholm's is.

Their snow state (the snowflake on the card, `L1*` in a row, or `L1S` as an id) shows the day's snow and ice from the
1 km snow chart (NOAA IMS), fetched for the map's own region alone every 3 hours and kept 7 days. Lakes and the sea
freeze apart; open water turns dark winter water only where the shores round it are snowy, so a snowless day keeps
the light water and patchy snow darkens only the water beside it.

## Other screens
Every push also writes the picture (3840 x 2160) to each path in the option `output_files`, the
Frame or not. The extension picks the encoding:

| Extension | Encoding | Size |
|---|---|---|
| `.png` | lossless | about 11 MB |
| `.jpg` | JPEG at the option `jpeg_quality` (default 95), colour at full resolution | about 3.5 MB at 95 |

To compare them on a screen, list both (`latest.jpg` and `latest.png`) and switch between them in
the player. The Frame always gets the JPEG. The file is replaced in one step, so a player never reads half a picture. Default:
`/share/atlas_frame/latest.jpg`. Add or change paths to suit the screen; remove them all if only the
Frame should get the maps. A path must be a full path ending in `.jpg`; the folder is made if needed.

Where to put a file:
| Path starts with | Reached as |
|---|---|
| `/share/` | the `share` folder on the Samba share, or a NAS share added under Settings, System, Storage (usage Share) |
| `/media/` | Home Assistant's media folder: Media in the sidebar, and `media-source://media_source/local/...` for casting |
| `/config/maps/..` | not for output: that is my maps |

**A TV with a media player that loops a file** (VLC, Kodi, a Philips or Android TV's own player):
open `latest.jpg` over the Samba share and set it to repeat. It reloads the file as it changes.

**Chromecast, Google TV, DLNA and other cast targets:** add a path in the media folder, e.g.
`/media/atlas_frame/latest.jpg`, and let an automation cast each new picture. After every push
the add-on fires the event `atlas_frame_rendered` with `map_id`, `map`, `mode`, `pushed_at`,
`files`, `media_ids` (the `media-source://` ids of files in the media folder) and `tv` (whether
the Frame got it):
```yaml
automation:
  - alias: Atlas on the living-room TV
    triggers:
      - trigger: event
        event_type: atlas_frame_rendered
    conditions:
      - condition: template
        value_template: "{{ trigger.event.data.media_ids | count > 0 }}"
    actions:
      - action: media_player.play_media
        target:
          entity_id: media_player.living_room_tv
        data:
          media:
            media_content_id: "{{ trigger.event.data.media_ids[0] }}"
            media_content_type: image/jpeg
```
Add a condition on the TV's state if it should only get maps while it is idle; the add-on cannot
tell whether another TV is showing something else. The same event can drive anything else that
takes a picture: a notification, a wall tablet, an upload.

## Controls (Home Assistant helpers)
| Helper | What |
|---|---|
| `input_boolean.atlas_frame_on` | Pushing on or off |
| `input_select.atlas_frame_mode` | Follow the sun, Home light, Hold day, Hold dark |
| `input_number.atlas_frame_minutes` | Minutes per map, 1 to 30 |
| `input_text.atlas_frame_maps` | Maps in the rotation, in order: map ids and words (below), e.g. `R1,R7,R15,W1` or `installed,-R11`; maps not installed are skipped |
| `input_button.atlas_frame_next` | Next map now |
| `input_boolean.atlas_frame_legend` | The weather legend in a free corner (on by default) |
| `input_boolean.atlas_frame_moon` | The moon (on by default): off leaves it and its track off every map |
| `input_boolean.atlas_frame_snow` | The snow layer (off by default): the day's snow and ice on every map that comes with one (below); `+S` / `-S` in the rotation set it per map |
| `input_boolean.atlas_frame_weather` | Temperature and wind at each map's cities (first draft look) |
| `input_boolean.atlas_frame_home_readings` | Your own sensors at home, where home is on the map |

Map ids: P1 The Polar Regions (snow and ice now, not built in), W1 The World, W1P The World (population), W1T The World (temperature), W1L The World (temperature now), W1G The World (economic output), W1C The World (GDP per person), W1U The World (land cover, not built in), W1Z The World (clock, not built in: today's version of W1ZW, W1ZS, W1ZM), R1 Europe, R2 Asia, R3 Africa, R4 North America, R5 South America,
R6 Oceania, R7 Scandinavia, R8 Northern Africa, R9 The Middle East, R10 East Asia, R11 United
States, R12 Southern Europe, R13 Southern Africa, R14 Indian Subcontinent, R15 British Isles,
R16 Central America, R17 The Balkans, R18 Central Africa, R19 Iberian Peninsula, R20 France, R21 Germany, R22 The Alps; L1 Stockholm city, L2 Årsta, L3 Stockholms län, L4 Göteborg city, L5 Västra Götaland, L6 London city, L7 Paris city, L8 Copenhagen city, L9 Berlin city, L10 Barcelona city (local maps, not built in). Each region also comes as population (`P`), temperature (`T`) and temperature
now (`L`), e.g. `R7P` Scandinavia (population), when installed. W1S The World (snow and ice now, not
built in) and each region's snow form (`S`, R1S to R22S, e.g. `R7S` Scandinavia (snow and ice now)) show the day's
snow and ice, when installed. `maps_catalog` on `sensor.atlas_frame`
lists them all.

**Words for sets of maps**, so the list need not spell out every id. Separate with commas or spaces,
in any case; ids and words can be mixed, and the rotation keeps the order they come in, each map once.

| Word | Maps |
|---|---|
| `installed` | Every map whose files are installed now; a pack added later joins by itself |
| `all` | Every map (the clock as W1Z) |
| `world` | W1, W1P, W1T, W1L, W1S, W1G, W1C, W1U, W1Z |
| `gdp` | W1G and W1C, the two economic Worlds |
| `regions` | R1 to R22 |
| `population`, `temperature`, `live` | That form of The World and of every region (W1P, R1P … R22P) |
| `polar` | P1, both poles with the day's ice |
| `snow` | W1S, P1 and R1S to R22S, snow and ice now |
| `clock` | W1Z |
| `history` | R1H and R7H, Europe and Scandinavia through history (above) |
| `pack:<id>` | The maps of an installed map pack (its id is under `map_packs`) |
| `-<id or word>` | Leave those out, wherever they are in the list: `regions,-R11` |
| `<place>:<versions>` | A row of the matrix, as the maps card writes it: `R7:BPT` is R7, R7P and R7T (see The maps card) |

**The snow layer.** A map that comes as layers (a map pack built with them: its ground, its names and its own title
and key as separate files) can show the day's NOAA snow and ice on top of any version of it: the political map,
population, temperature. On a data map the snow lies under the data, so the cities of the population map stay on top
of the snow. On the maps card each cell has three states: tap once for in the rotation, again for **with snow** (a snowflake), again for off; the card writes a `*` after the letter (`R1:BP*T`: Europe's population with snow). `+S` on its own in the rotation, or `input_boolean.atlas_frame_snow`, turns it on for every such map; `+S` after an id or word turns it on for
those maps whatever the switch says, `-S` off: `R1P+S`, `R7:BP+S`, `population+S`, `R1-S`. A map without a snow
layer shows as it is; The Polar Regions (`P1`) always has its snow and ice, so `-S` does nothing there. W1S and R1S to R22S still work: where a pack has no snow map of its own for them, they are
their map with the snow layer on. Built in, The World (`W1`) and The World (population) (`W1P`) have it; the temperature-now maps (`L`) have no snow layer yet.

**Fixing a name.** A map that comes as layers takes its names from one file per map, shared by all its versions
(`R1_labels_4k.png`, `R1N_labels_4k.png`; `R1_sv_labels_4k.png` in Swedish). A copy in **my maps** takes over from the
pack's, so a label edit (the label editor, then `python editor/push_labels.py R1 --edits ... --to <my maps>` on the
machine that draws the maps) shows on every version of the map, and under the snow layer's names, at the next push,
with no new pack. The built-in Worlds (W1, W1P, W1T, W1G, W1C) come as layers too: `push_labels.py W1` fixes a name on all of them, aged paper, folds and stains included.

Maps that come from a word and are not installed are skipped without a note; only ids named one by one
are reported under `maps_missing`. A word or id the add-on does not know is named under `maps_unknown`.
`map_words` on the sensor repeats this table.

`sensor.atlas_frame`: the map on the wall, with mode, when it was pushed, when the next is due,
whether Art Mode is on, and the last error or note. After a push of W1L, `live` says where its
colours came from (`live` or `climate`), the model time on its legend, when it last fetched, and the
last fetch error; after W1S, P1, a region's snow map (R1S to R22S) or any map with the snow layer on, `live` is `live` or `none` (no snow shown), with the chart's date
(`stamp`: both charts' dates on a map that reaches the south), the snow and ice areas (`snow_km2`, `ice_km2`) and the
snow's share of the northern land (`snow_share`); on a map that reaches south of the equator also `south` (`live` or
`none`), the southern snow outside Antarctica and the southern sea ice (`south_snow_km2`, `south_ice_km2`, NOAA's own
figures) and `south_error`.

A dashboard card:
```yaml
type: entities
title: Atlas Frame
entities:
  - sensor.atlas_frame
  - input_boolean.atlas_frame_on
  - input_select.atlas_frame_mode
  - input_number.atlas_frame_minutes
  - input_button.atlas_frame_next
  - input_boolean.atlas_frame_weather
  - input_boolean.atlas_frame_home_readings
```

### The maps card
A card for choosing the maps without typing ids: a matrix with a row per place (The World, The Polar Regions, R1 to R22) and a
column per version (the map itself, population, temperature, temperature now, economic output,
land cover, clock, history). Each cell has three states, tap by tap: off, in the rotation, in the rotation with the snow layer
(a snowflake, on maps that can show it), and shows whether that map is installed; a row's or column's heading turns the
whole row or column on or off, so live temperature can be on for The World alone. *Only installed* hides the
places that have nothing installed.

1. The add-on puts the card in Home Assistant's `www` folder when it starts (`/local/atlas-frame-card.js`).
2. Once: **Settings, Dashboards, ⋮, Resources, Add resource**: URL `/local/atlas-frame-card.js?v=0.5.27`, type
   *JavaScript module*. Reload the browser. After that the add-on keeps the `?v=` up to date itself, so browsers load each
   new card (the card shows its version at the bottom); with dashboards in YAML mode raise it by hand.
3. Add the card to a dashboard (it is listed as *Atlas Frame maps*), or in YAML:
```yaml
type: custom:atlas-frame-card
```
It writes the rotation to `input_text.atlas_frame_maps` as matrix rows, e.g. `W1:BL R7:BPT` (W1 and W1L; R7,
R7P and R7T), so the helpers package must be installed. Rows can be typed by hand too: `B` the map, `P`
population, `T` temperature, `L` temperature now, `S` snow and ice now, `G` economic output, `U` land cover,
`Z` clock, `H` through history (`R1:BH` is R1 and the R1H series). Maps chosen
another way that have no cell (W1ZW, say) are kept when the card saves.

## Data on the map
- **The moon** (`atlas_frame_moon`, on by default): at its true phase and size. On a map it is over (The
  World, mostly) it stands where it is overhead, with its track for 12 hours either side. On a map it is
  not over, it stands on its arc as seen from the middle of that map, while it is up there: along the
  **bottom** where it crosses the sky to the south (Europe, North America, most of Asia), along the **top**
  where it crosses to the north (Australia, Southern Africa, most of South America; near the equator it
  changes with the moon's month). East is on the right, as on the map, so a moon you see rising in the
  east stands at the map's eastern edge; the edge is the horizon, and the higher it stands in the sky,
  the further in it is drawn. It is drawn over any panel there.
- **The weather legend** (`atlas_frame_legend`, on by default): an engraved cartouche in each map's
  freest corner or edge (clear of the title, flags and scale bar, covering the least lettering),
  headed "Observations at" your Home Assistant location's name (or `legend_place` in the options),
  with the local time. It shows:
  - a barometer dial with the old words (Stormy, Rain, Change, Fair, Very Dry), the pressure in hPa
    and whether it is rising, falling or steady over three hours (the add-on samples the pressure
    every 5 minutes, even with the TV off; the word appears once it has three hours of samples);
  - the air temperature and what it feels like: the weather entity's own apparent temperature if
    it has one, otherwise wind chill in the cold and the heat index in the heat, as weather
    services report it;
  - a compass rose with a fletched arrow flying downwind, longer with more feathers as the wind
    rises, the Beaufort name and point it blows from, and the speed in m/s.
  Data: the `weather_entity` option. The default, `weather.forecast_home` (Met.no), is only there on
  systems that set it up: check the name under Developer Tools, States and change the option if it
  is missing. Units are converted from whatever the entity reports. **Your home sensors win:** for each
  of temperature, pressure and wind that has a sensor under `home_sensors`, the legend shows the sensor,
  not the weather entity (a forecast model's value for your area), and *feels like* is worked out from
  it; the barometer's trend is then the sensor's own. The legend works from the sensors alone if there
  is no weather entity.
- **Weather at cities** (`atlas_frame_weather`): current temperature and wind from Open-Meteo (free,
  no key) for each map's largest labelled cities, refreshed at most every 15 minutes per map. Only
  the cities' public coordinates are sent. Figures keep off the map's lettering; a city with no
  free space nearby is left out (about 78 % of cities get one). Options, `weather_show`: any of
  temperature, pressure, wind.
- **Home readings** (`atlas_frame_home_readings`): your own sensors, set in the add-on options under
  `home_sensors`, each converted from its own unit. Drawn at home (Home Assistant's location) on maps
  that show it, with the same values as the legend.
- **Language** (`language`: `en` or `sv`): the words the add-on draws itself, the legend (Observationer i
  Stockholm, Frisk bris från S.V.), the home reading and the live keys' dates, in Swedish with `sv`.
  The maps' own lettering is part of each picture: with `sv` the add-on shows a map's Swedish files
  (`<id>_sv_4k.png`, `<id>N_sv_4k.png`, `places/<id>_sv.json`) wherever a source has them, and the
  English ones for any map not yet drawn in Swedish.
- **Adding a data type:** a source in `app/artmode/sources.py` that returns readings, and a layer
  in `app/artmode/layers.py` that draws them, then a switch here.

- **December** (The World and every World map): from 1 to 23 December a little Swedish **gråtomte** (grey coat, red
  cap, lantern) hides somewhere new on the map each day, a different place every day and the same place on every
  World map all day long; he moves at midnight Swedish time. On Christmas Eve **Santa** waits at the North Pole
  with his sleigh and reindeer, ready to go. From Christmas Day the map is as before. Regional maps are untouched.

## Troubleshooting
- **A map you added does not show:** the maps folder is empty or one of the map's four files is
  missing. `sensor.atlas_frame` lists `maps_missing`. Add the missing files (see Maps); the map joins
  at its next turn.
- **The TV does not change:** the Frame must be on and in **Art Mode**; the add-on never wakes a TV
  in standby or pushes over other content. If it is in Art Mode and the TV accepted the upload but
  the picture stays, turn on `select_show`.
- **No weather on the map:** the `weather_entity` name is wrong. Check Developer Tools, States, and
  set the option. City weather and home readings also need their helpers switched on.
- **The output file does not change:** `sensor.atlas_frame` shows `output_files` and, if one could
  not be written, the `error`. A file that fails never stops the others or the Frame.
- **Nothing happens at all:** check `atlas_frame_on` is on, and read the add-on's Log.

## Building it yourself
To change the code and run your own build, copy the `atlas_frame` folder to Home Assistant's
`/addons` folder and delete the `image:` line from its `config.yaml`. It then shows under Local
add-ons, and Home Assistant builds it from the Dockerfile. **Uninstall the store version first, or
remove your old local copy before copying a new one**: otherwise both appear in the list.

## Not yet tested
- Talking to the Frame (`artmode/frame.py`): written from the `samsungframetv` README, not run
  against a TV. The Frame Pro 2026 is not listed as tested by that library.
- The service was run end to end from `app/` against a stand-in Home Assistant, in preview mode.

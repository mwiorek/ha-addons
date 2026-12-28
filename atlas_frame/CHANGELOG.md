# Changelog

## 0.5.35
- **Population maps for the five cities abroad (map pack):** London (`L6P`), Paris (`L7P`), Copenhagen (`L8P`), Berlin (`L9P`) and Barcelona (`L10P`), drawn as Stockholm city's is: each census area's people spread onto its buildings. From each country's own census: ONS Census 2021 by LSOA, INSEE 2022 by IRIS, Eurostat's 2021 census grid at 1 km (Statistics Denmark's own areas could not be reached), Zensus 2022 on its 100 m grid and INE's Censo 2021 by sección. By day and by night, with the snow state; the maps card's *Population* column and the rotation words `local` and `population` include them, and each shows once its map pack is installed.

## 0.5.34
- **The Polar Regions (`P1`, map pack):** the Arctic and Antarctica side by side, always with the day's snow and sea ice from the two NOAA charts. One map for the whole year: the ice moves, the map stays, and the title plate gives the charts' date. Two fine lines show the sea ice at its greatest and least that year.
- **Each pole under its own sun.** Polar night over one disc and the midnight sun over the other, as it is that hour; the paper round them takes the light at home, and by night the ice is moonlit grey so the names stay readable. By day and by night, in English and Swedish.
- It has its own row on the maps card and the rotation word `polar`; `all`, `installed` and `snow` include it. It shows once its map pack is installed.

## 0.5.33
- **The newest map pack wins.** When two installed packs carry the same map, the add-on now takes it from the pack whose licence was issued last (its date, then its licence number), not from the pack whose name sorts first, so a new pack takes over without removing the old one. All of a map's files come from that one pack (a pack that does not list the map supplies none of it), and the built-in Worlds are never replaced by a pack's older copy, so 0.5.32's new World names show even with an old World pack installed. `maps_catalog` names the newest pack that carries a map.

## 0.5.32
- **Four new detail maps (map pack):** the Iberian Peninsula (`R19`, with the Azores, the Canary Islands and Madeira as insets), France (`R20`), Germany (`R21`) and the Alps (`R22`, Nice to Vienna, with 55 peaks and 81 ski resorts). Regions are drawn as border lines and named. By day and by night, in English and Swedish, with the snow layer; each shows once its map pack is installed, and is in the map list, the rotation words and the maps card.
- **The World's names** are the label editor's newest placements on the map, population, temperature, economic output and GDP-per-person versions, in English and Swedish.

## 0.5.31
- **Five cities abroad in the local maps (map pack):** London (`L6`), Paris (`L7`), Copenhagen (`L8`), Berlin (`L9`) and Barcelona (`L10`), at Stockholm city's scale, by day and by night, one land colour with each city's own boroughs, arrondissements, bydele, Ortsteile or districts drawn by their borders and named at one size, with its metro, and with live 1 km snow. They show once their pack is installed; `local` and the maps card include them.
- **Stockholm city (`L1`) and Göteborg city (`L4`) in the same style** (from a new pack): one land colour, their stadsdelsområden, stadsområden and kommuner drawn by their borders, and one type size per kind of name, by day, by night and in the snow. Their population maps (`L1P`, `L4P`) take the same names.

## 0.5.30
- **Central Africa (R18)** in the map list, the rotation words (`regions`, `population`, `temperature`, `live`, `snow`) and the card: Cameroon and Gabon to the Horn of Africa, Chad and Sudan to Zambia, with Lake Victoria and the Great Lakes whole (Northern Africa, R8, and Southern Africa, R13, each cut them). It comes by day and by night, as population, temperature and temperature now, and with the snow layer, in English and Swedish, and shows once its map pack is installed.
- **Northern Africa (R8) panned west** (from a new pack): less of the Arabian Peninsula now that Central Africa holds the Horn; its flags move to the open Atlantic.

## 0.5.29
- **Göteborg in the local maps (map pack):** Göteborg city (`L4`, with its population map `L4P`) and Västra Götaland (`L5`, `L5P`, Göteborg's county from Lysekil to Kungsbacka and the Kattegat to Vättern), at the same scales as Stockholm city and Stockholms län, by day and by night, with live 1 km snow. They show once their pack is installed; `local` and the maps card include them.

## 0.5.28
- **Local maps (L series), in a map pack:** Stockholm city (`L1`, with its population map `L1P`), Årsta (`L2`) and Stockholms län (`L3`, `L3P`), each by day and by night. They show once their pack is installed. The rotation word `local` and a row per place on the maps card put them in.
- **Live snow at 1 km on the local maps.** The snow state on a local map's cell shows the day's snow and ice from the 1 km snow chart (NOAA IMS), fetched for the region alone every 3 hours. Lakes and the sea freeze apart. Open water turns dark winter water only where the shores round it are snowy, so a snowless day keeps the light water and patchy snow darkens only the water beside it.

## 0.5.27
- **Through history.** Two new map series, in a map pack: Europe (`R1H`, eleven years from the Kalmar Union in 1397 to Kosovo in 2008) and Scandinavia (`R7H`, eight years from 1397 to 1991), the same land under the borders and names of each age, by day and by night (with the lights each age might have shown from orbit: none before gas lighting, then the largest cities first, an approximation drawn from today's), in English and Swedish. A series takes one turn in the rotation and shows all its years within that turn's minutes: 2 minutes over ten years is 12 seconds a year (never less than 10 seconds). *Next* skips the rest of the series. The rotation word `history` and a *History* column on the maps card put them in; `sensor.atlas_frame` shows the year on the wall under `series`. A single year works too (`R1H1658`).
## 0.5.26
- **The card's snow cells hold.** A tapped cell (in the rotation, with snow, off) now stays as tapped: the card reads the rotation text, which changes at once, instead of waiting for the add-on to look again; 0.5.25 could drop the snowflake back to a tick.
- **No more stale card after an update.** At start the add-on sets the card's dashboard resource to `/local/atlas-frame-card.js?v=<card version>`, so browsers and the phone app load the new card by themselves (dashboards in YAML mode: by hand). The log says what it did. The card shows its version in small print at the bottom.

## 0.5.25
- **Snow per map on the maps card.** Each cell now has three states, tap by tap: off, in the rotation, in the rotation **with snow** (an ice-white cell with a snowflake). It replaces 0.5.24's single Snow switch, which a narrow screen could hide, and the separate *Snow* column is gone. In the rotation text a `*` after a letter marks it: `R1:BP*T`. The old snow ids (`R1S`) and `+S` still work when typed.
- The dashboard card's resource is best added as `/local/atlas-frame-card.js?v=0.5.25`: raising the number after an update makes the browser load the new card.

## 0.5.24
- **A Snow switch on the maps card.** Tick *Snow* and the day's snow and ice go on every map in the rotation that can show it; the card says how many. It writes `+S` into the rotation, so no new helper is needed (`+S` on its own in `input_text.atlas_frame_maps` does the same by hand). The add-on updates the card itself; reload the dashboard (or clear the browser cache) to see the switch.
- **The Worlds without the signal flags.** The row of nautical flags along the top is gone from The World and its population, temperature and economic versions.
- **The Balkans (R17)** in the map list, the rotation words (`regions`) and the card; it shows once its map pack is installed.
- Map packs can carry a regional map whose key sits over the sea (Scandinavia, R7) as layers too, with the snow layer.

## 0.5.23
- **Fix: the Worlds were skipped in 0.5.22.** The add-on took the five built-in Worlds (W1, W1P, W1T, W1G, W1C), now shipped as layers, for maps it does not carry, so they never showed and the TV kept the last World it had. They show again, with the new names and the snow layer.

## 0.5.22
- **The built-in Worlds come as layers.** The World, its population, temperature, economic output and GDP-per-person versions now ship as a ground, one shared set of names and their own plates, with the old paper's folds, foxing, coffee rings and burn laid on each part so the stacked picture is the same aged sheet. A label fix for the World (`push_labels.py W1`) now reaches all five at the next push, with no new add-on.
- **Snow on the World.** The World and The World (population) carry the snow layer: `W1P+S` in the rotation, or the snow switch, lays the day's snow and ice under the population. `W1S` is now The World with the snow layer on.
- **The World's names** are the label editor's newest placements on every version (they were on W1S only).

## 0.5.21
- **A snow layer on any map.** A map pack can now carry a map as layers (the ground, its names, its own title and key) instead of one finished picture, and such a map can show the day's NOAA snow and ice on top of any version: population, temperature, the political map. On a data map the snow lies **under** the data, so the population's cities stay on top of a snowed Russia. New switch `input_boolean.atlas_frame_snow` (off by default; copy `atlas_frame_package.yaml` again to get it) turns it on for every map that has it; in the rotation `R1P+S` turns it on for one map and `R1P-S` off, whatever the switch says (`R7:BP+S`, `population+S` work too). `R1S` and `W1S` still work: a snow map with no files of its own is its map with the snow layer on. The temperature-now maps (`L`) have no snow layer yet.
- **Label fixes without a new pack.** A map shipped as layers takes its names from a separate file, and a copy in **my maps** (`addon_configs/<…>_atlas_frame/maps`) takes over from the pack's. A label edit in the editor reaches every version of the map (and the snow layer on it) at the next push.
- **Population at night** (from a new pack): the lights start at about 11 people per km² instead of about 80, so the countryside shows its villages at night as the day map shows them; the cities still lead.

## 0.5.20
- **December on The World**: from 1 to 23 December a little Swedish gråtomte hides somewhere new on every World map each day (a new place every day, the same all day on all of them, clear of the names and always on land); on Christmas Eve Santa waits at the North Pole with his sleigh. By night his lantern glows. Nothing changes outside 1-24 December or on the regional maps.
- **Softer twilight** in follow-the-sun: the band between day and night is blended so it keeps its colour (no grey middle), with a faint dusk glow, and is a little wider (full day above +6 degrees of sun, full night below -10; was +4 and -6).

## 0.5.19
- On every World (The World and its population, temperature, temperature now, economic output, GDP per person and snow maps) the **weather legend** now sits in the top-right corner over the population chart, scaled to the chart's height and covering it fully, instead of on the left under the title. A places file can give the legend a size (`legend_size`); the regional maps keep theirs.
- **The World (snow and ice now)**, `W1S`: rebuilt from the label editor's newest placements, in English and Swedish (with `language: sv` it now shows in Swedish), with no name under the corner panels, and without the row of signal flags along the top. Needs a new snow pack.

## 0.5.18
- **Swedish.** New option `language` (`en` or `sv`). With `sv` the built-in Worlds are shown in Swedish: The World and its population, temperature, temperature now, economic output and GDP per person maps, day and night, with Swedish names for countries, cities, seas, mountains, rivers, undersea features and currents (Ryssland, Nordatlanten, Golfströmmen), and Swedish title plate, scale bar, tables and keys (Karta över Världen, Klockan runt jorden, Befolkningstäthet).
- The add-on's own lettering follows the option too: the weather legend (*Observationer i Stockholm*, *Söndag den 21 juni, kl. 12·00*, *Frisk bris från S.V.*, the barometer words and a N/O/S/V compass), the home reading and the live keys' dates.
- A map with no Swedish files (a map pack built before this release) is shown in English, so nothing goes missing when you switch. Swedish files sit beside the English ones as `<id>_sv_4k.png`, `<id>N_sv_4k.png` and `places/<id>_sv.json`, in a pack, my maps or the maps folder alike.

## 0.5.17
- The snow maps now show the **Southern Hemisphere** too: the Andes and Patagonia, New Zealand's Southern Alps, the Australian Alps, the Drakensberg, Antarctica and its sea ice. South of the equator the snow and ice come from NOAA's daily global GMASI chart (NESDIS STAR, 2 km, read at 4 km, about 6 MB a day, out about 02:30 UTC); the north keeps the IMS chart, which NOAA's analysts check. The two meet at the equator. Only a map that reaches south of the equator fetches it (W1S, and regions such as South America or Oceania); Europe and the other northern regions never do. One chart serves every snow map.
- `sensor.atlas_frame` (`live`) on such a map: `stamp` gives both charts' dates, and `south`, `south_snow_km2` (snow outside Antarctica), `south_ice_km2` and `south_error` are new. With no southern chart, or none for a week, the map shows no snow south of the equator and says so; the north is unaffected.
- The image adds h5py (the GMASI chart is NetCDF-4). Credited in NOTICE: NOAA NESDIS STAR, GMASI, public domain.

## 0.5.16
- Every regional map can now have a snow map: **R1S to R16S** (e.g. `R7S`, Scandinavia (snow and ice now)), the region's political map with the day's NOAA IMS snow and ice laid over it, as R1S does. None is built in: each joins the rotation once its files are installed and is skipped until then, like any other map. They keep their map's own panels and insets and carry no snow key; the chart's date and the day's snow and ice areas stay on `sensor.atlas_frame` (`live`). One chart still serves every snow map. South of the equator there is no snow to show (the chart covers the Northern Hemisphere only).
- In the rotation: the ids `R1S` … `R16S`, the word `snow` (now W1S and every region's snow map), or the letter **S** in any region's matrix row (`R7:BS`). The maps card's *Snow* column has a cell for every region, and `maps_catalog` lists them all.

## 0.5.15
- The snow maps (W1S, R1S) keep the political maps' own panels: the World's most populous nations, Europe's flags by day and largest cities by night. The snow key is gone; the chart's date and the day's snow and ice areas are on `sensor.atlas_frame` (`live`: `stamp`, `snow_km2`, `ice_km2`, `snow_share`). Needs a snow pack built from the new sheets; an older pack still shows its key.
- The snow maps' data is credited in the add-on's NOTICE and in every map pack's NOTICE.txt: U.S. National Ice Center (2008), IMS Daily Northern Hemisphere Snow and Ice Analysis (NSIDC G02156, Version 1), doi:10.7265/N52R3PMC.

## 0.5.14
- The moon on the regional maps now sits where you see it. On a map it is not over, it stands on its arc along the horizon it crosses: the **bottom** edge where it crosses the sky to the south (Europe), the **top** edge where it crosses to the north (Australia). East is on the right, as on the map, and the higher it stands, the further in from the edge. Before, it stood along the top with east on the left (as if facing south), so a moon rising in the north-east was drawn in the map's north-west corner.
- Fix: the moon's lit side on the regional maps is now the side you see lit in the sky. It was aimed at where the sun fell on the moon's strip, which drew the crescent or gibbous moon the wrong way round (lit on the right for a moon whose left is lit, and the reverse).
- New switch `input_boolean.atlas_frame_moon` (on by default, also without it; copy `atlas_frame_package.yaml` again to get it): off leaves the moon and its track off every map. The moon is drawn over any panel it lands on.

## 0.5.13
- New maps: **The World (snow and ice now)**, `W1S`, and **Europe (snow and ice now)**, `R1S`: the political maps with the day's snow on the land and ice on the sea and lakes laid over them, from NOAA's daily IMS chart of the Northern Hemisphere (4 km, about 450 KB a day, via NSIDC). A new chart is looked for every three hours and laid once; one chart serves both maps. Mountains show through the snow; borders and names stay on top. The key gives the snow area, its share of the northern land, the ice area and the chart's date; with no chart for a week the map shows no snow and says so. Both come as a map pack (W1S is not built in); this release has the code that reads and colours them, so a pack with them needs 0.5.13 or later.
- In the rotation: `W1S`, `R1S`, the word `snow` for both, or the letter **S** in a matrix row (`W1:BS R1:BS`). The maps card has a *Snow* column.

## 0.5.12
- Fix: the legend's temperature now comes from your own sensor. With `home_sensors` set, the legend showed the weather entity's value (a forecast model for your area) while the home dot showed the sensor, so the two disagreed with each other and with the sensor. Now the sensors win for temperature, pressure and wind, in the legend and at the home dot alike; the weather entity fills only what you have no sensor for, and *feels like* is worked out from your sensor's temperature.
- Fix: home sensors are read in their own unit. A sensor in °F, inHg, km/h or mph was taken as °C, hPa or m/s (34.5 °F showed as 34.5°); each is now converted from its `unit_of_measurement`. A wind direction given as N, NW, … works too.
- The barometer's three-hour trend follows the pressure the legend shows (your sensor when you have one) and starts again when that changes, so it never compares two instruments.

## 0.5.11
- New built-in map: **The World (GDP per person)**, `W1C`, the per-person companion of W1G. GDP per person at purchasing power parity, by district, 2024 (Kummu et al. 2025, CC BY 4.0), from slate blue through sand to deep red; land where nobody lives stays plain paper, so empty provinces do not borrow their capital's figure. By night under the city lights. Its own legend in the bottom-left box. Ships lossless (PNG).
- In the rotation: add `W1C`, or the new word `gdp` for W1G and W1C together, or the letter **C** in a matrix row (`W1:BGC`). The maps card has a *GDP/p.* column.

## 0.5.10
- Fix: the add-on no longer stops at start when the TV does not answer. It connects to the TV on first use instead of at start, and afresh after any failure; until the TV answers, the log says *TV not answering; waiting* and the output files are still written.
- Known: on a 2026 Frame (LS03H) the TV's control API (ports 8001/8002) accepted connections but never replied, in Art Mode, in TV mode and after a power cycle, so nothing reached the TV. Check that the TV's software is up to date and allow *Atlas* when the TV asks.

## 0.5.9
- Fix: the add-on stopped at start with `No module named 'samsungtvws'`. The `samsungframetv` package installs its module as `samsungframetv`; the connection to the TV now imports it under that name.

## 0.5.8
- **The maps card**: a dashboard card that shows the rotation as a matrix, places by versions, each cell a toggle that also shows whether the map is installed. Turn a whole row or column on or off from its heading; *Only installed* hides the rest. The add-on copies the card to `/local/atlas-frame-card.js` when it starts; add it once as a dashboard resource (DOCS, The maps card).
- The add-on now maps Home Assistant's config folder, to put the card in its `www` folder.
- Matrix rows in `input_text.atlas_frame_maps`: `W1:BL R7:BPT` (W1 and W1L; R7, R7P and R7T). The whole matrix fits in the helper's 255 characters.
- `sensor.atlas_frame` lists the matrix under `maps_matrix` (versions, places, each cell's map and where it comes from).

## 0.5.7
- **Words in the rotation**: `input_text.atlas_frame_maps` takes words for sets of maps beside the ids: `installed`, `all`, `world`, `regions`, `population`, `temperature`, `live`, `clock`, `pack:<id>`, and `-<id or word>` to leave some out, e.g. `installed,-R11`. Commas or spaces, any case. A pack's maps no longer have to be typed out one by one, and the full list no longer runs into the helper's 255 characters.
- `sensor.atlas_frame` lists every map id it knows under `maps_catalog`, each with its name and whether it is built in, which pack carries it, or not installed; the words under `map_words`; and anything in the helper it did not understand under `maps_unknown` (it was dropped without a word before).
- `maps_missing` names only the maps named one by one, not every uninstalled map behind a word.

## 0.5.6
- The day/night line now sits on the real sunrise and sunset. The fade from night to day runs from the sun 6 deg below the horizon (end of civil twilight) to 4 deg above, in place of -8 to +2, which put the middle of the fade about 3 deg early: 10-20 minutes ahead of the real sunrise in most places, an hour in the far north in winter.
- **The World (economic output)**, `W1G`, toned down: land with little or no output is a quiet grey instead of slate blue, by day and by night, so the rich centres lead and the empty land no longer reads as water.

## 0.5.5
- New map id: **The World (clock)**, `W1Z`: how far the clock runs ahead of the sun, each time zone shaded from west to east, its borders in red. Not shipped with the add-on: it shows once its versions are installed, W1ZW (northern winter), W1ZS (northern summer) and W1ZM (the mixed weeks in March and around 1 November). `W1Z` in `input_text.atlas_frame_maps` shows the version that matches today's clocks.
- New option `clock_version`: `current` (default) follows today's clocks; `winter`, `summer` or `mixed` pins one version.

## 0.5.4
- **Map packs**: further maps come as one licensed `.atlaspack` file. Copy it into `share/atlas_frame/packs`; the add-on checks its licence and files, installs it into its own storage and lists it, with the licensee, under `map_packs` on `sensor.atlas_frame`. Delete the file to remove the pack.
- Maps that are not built in now need an installed pack whose licence covers them; maps copied loose into the maps folders without one are no longer shown.

## 0.5.3
- New map id: **The World (land cover)**, `W1U`. The add-on knows it but does not ship it: put its four files (`W1U_4k.png`, `W1UN_4k.png`, `places/W1U.json`, `grids/W1U.npz`) into the add-on's maps folder and add `W1U` to `input_text.atlas_frame_maps`.

## 0.5.2
- New built-in map: **The World (economic output)**, `W1G`. What the people round each place produce in a year, estimated from Natural Earth's places and each country's GDP per person, as a smooth gradient: deep red in the rich city centres, through sand, to blue on land with little or no output. By night the same colours under the real city lights, dimmed so the red still shows. Its own legend in the bottom-left box. Ships lossless (PNG). Add `W1G` to `input_text.atlas_frame_maps` to put it in the rotation.

## 0.5.1
- New built-in map: **The World (temperature)**, `W1T`. The mean annual temperature of land and sea surface (WorldClim 2.1, NOAA OI SST, 1970-2000) in place of the political colours; by night a dark tint under the real city lights. Ships lossless (PNG). Add `W1T` to `input_text.atlas_frame_maps` to put it in the rotation.
- New built-in map: **The World (temperature now)**, `W1L`. W1T's sheet coloured by the current temperature (NOAA GFS: air over land, surface over sea), fetched every two hours from the PacIOOS ERDDAP server and applied once per fetch, so the two-minute pushes cost the same as any map. The legend shows the hour's values at five places and the model time; without data for 12 hours it falls back to the 1970-2000 average and says so. `sensor.atlas_frame` reports the live data's source, time and last error. Needs internet access. Add `W1L` to `input_text.atlas_frame_maps`.
- The population and temperature Worlds carry their own legend (colour bar, scale, reference places) in the bottom-left box, in place of the table of nations.
- The World, W1, now ships lossless (PNG), and without the engraved lines along every coast.

## 0.5.0
- New built-in map: **The World (population)**, `W1P`. The same sheet with population density in place of the political colours by day, and city lights by night. Ships lossless (PNG). It joins the rotation by default; with the helpers package, add `W1P` to `input_text.atlas_frame_maps`.
- Lossless base maps: the map pictures can be `.png` (`R7_4k.png`), used before a `.jpg` in the same folder. Drop a PNG beside a map's JPEG to upgrade it. (The political World, W1, is still JPEG in this release.)
- Sharper output: JPEGs now keep colour at full resolution (4:4:4, was 4:2:0), at the new option `jpeg_quality` (default 95, was 90).
- An output file ending in `.png` is written lossless; one ending in `.jpg` as JPEG. List both to compare them.
- New option `output_files`: every push writes the picture to each of these paths, with or without the Frame, and keeps them updated while the Frame is away. For TVs that loop a file (VLC over Samba), Local File cameras and casting. Default `/share/atlas_frame/latest.jpg`, as before.
- The Frame and the files work side by side: `preview_only` now only means "leave the Frame alone".
- The add-on can write to Home Assistant's media folder (`/media`), for casting through media sources.
- New event `atlas_frame_rendered` after each push (map, files, media ids, whether the Frame got it), for automations that show the map elsewhere, e.g. `media_player.play_media`.

## 0.4.1
- New option `select_show` for the TV picture-select call (was a code setting).
- Setup guide rewritten from first-install feedback: checking `weather_entity`, the helpers that start off, the packages line, sensor units, regional maps and where map packs come from, how to tell it works, and a troubleshooting list.

## 0.4.0
- First public release, installable from the `mwiorek/ha-addons` repository. Home Assistant pulls a
  prebuilt image instead of building it.
- Built in: The World (W1). The regional maps are side-loaded: put a map's files into
  `addon_configs/…_atlas_frame/maps`, or point `maps_folder` at a NAS share. A map joins the
  rotation as soon as all four of its files are there, without a restart.
- New option `maps_source`: `auto` (side-loaded maps first) or `templates` (built-in maps only).
- `sensor.atlas_frame` reports `maps_available` and which chosen maps are not installed.

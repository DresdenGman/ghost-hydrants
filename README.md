<p align="center"><img src="figures/anim/banner.svg" alt="Ghost Hydrants: placeholder dates in public Los Angeles-area hydrant data" width="100%"></p>

# ghost-hydrants

**Placeholder dates in public Los Angeles-area fire hydrant data are fingerprints of the software pipeline, not the age of the hydrants.**

In 2012 a reader of LA County's GIS blog noticed that the county's hydrant download held "lots of entries from the
years 1899 and 1970". That file is gone and was never archived. This repository rebuilds the question from
**19 public ArcGIS layers** covering Los Angeles County, downloaded on **2026-02-21** with SHA-256 checksums.

| | |
|---|---|
| **1899-12-30**, day zero of Excel / OLE dates | **2,128 records** in 3 agencies' layers (Santa Monica install dates 93%, Monrovia maintenance dates, Alhambra check dates) |
| **1970-01-01**, day zero of Unix time | **7 records** in the whole download |
| **2999-01-01** and **year 9999** | 861 and 399 records, each confined to one or two layers |
| County Fire (102,169) and LADWP (60,372) | **no date field at all** today |
| Field check of cast-iron years | **not done yet**: a reproducible 15-hydrant sample and protocol are ready; `data/field/ground_truth.csv` is empty |

**Short answer.** 1899-12-30 is real and comes in solid blocks; 1970-01-01 has almost vanished. Each kind of
placeholder lives in one agency's layer (Cramér's V = 0.63 by layer), follows the water purveyor inside a single
city file (V = 0.91), and sits in spatial clumps (all nine join-count tests p ≤ 0.005). Two pieces of evidence inside
the databases show the placeholders are not ages: Pasadena replaced 813 of its 2999-01-01 dates with real years
(median 1950) in May 2024, and 988 of Santa Monica's "1899" hydrants carry a separate "YR" year between 1958 and 2015.

---

## Contents

1. [Where the question comes from](#1-where-the-question-comes-from)
2. [Data](#2-data)
3. [Method](#3-method)
4. [Results](#4-results), with 13 figures and 12 animated SVGs
5. [The field guide's hypothesis, checked](#5-the-field-guides-hypothesis-checked)
6. [Limitations](#6-limitations)
7. [Field check: ready, not done](#7-field-check-ready-not-done)
8. [Reproduce](#8-reproduce)
9. [Repository layout](#9-repository-layout)

<p align="center"><img src="figures/anim/repo_pipeline.svg" alt="How this repository works: GitHub Actions download, checksums, analysis, outputs" width="100%"></p>

## 1. Where the question comes from

- On 2 November 2012 a reader commented under the LA County eGIS blog post that offered the county hydrant
  download, asking why it had "lots of entries from the years 1899 and 1970". The county did not answer there.
  A 2019 comment says the download had shrunk to two fields.
- The Internet Archive holds 25 captures of that post (`data/raw/wayback/`) but **zero captures of the zip files**
  (`data/raw/wayback/cdx_zips.json`: `hydrants_lacofire.zip` and `FIRE_HYDRANTS.zip`, 0 each). A GitHub code search
  found no copy either. **The 2012 county file cannot be reproduced.** This repository asks instead: in the hydrant
  data that is public today, are these ghost years still there, where, and why?
- The field guide *Hidden Patterns You Can Find Yourself* (entry 11) proposes that 1899 and 1970 cluster by
  jurisdiction as pipeline fingerprints. It is treated here as a hypothesis to test; see section 5.

## 2. Data

Every layer was downloaded by the repository's own GitHub Actions workflow [`fetch-data`](.github/workflows/fetch-data.yml)
from ArcGIS REST endpoints on **2026-02-21**. Each layer is stored as deterministic gzip JSON. The
SHA-256 of the uncompressed JSON, layer URL, query, feature count and the layer's last-edit time are in
[`data/raw/MANIFEST.json`](data/raw/MANIFEST.json). The table shows the first 16 hex digits of each SHA-256.

| slug | Publisher (judged from the ArcGIS account and item) | Records | Date fields | SHA-256 (first 16) |
|---|---|---:|:-:|---|
| `santa_monica` | City of Santa Monica, Water Network Public / Hydrant | 1,394 | ✓ | `582311d4055614a3` |
| `pasadena_whydrant` | City of Pasadena, WHydrant (edited to 2024-09-17) | 3,464 | ✓ | `5d06393e9cfbdf54` |
| `pasadena_firegis` | City of Pasadena, FireGIS (older copy, last edited 2015-04-16) | 3,308 | ✓ | `544c32ba024550a4` |
| `monrovia` | City of Monrovia, HydrantMap | 1,192 | ✓ | `0a0e9029a83ada04` |
| `alhambra` | City of Alhambra Public Works, public view | 957 | ✓ | `864c2a6a1d29d9d2` |
| `west_covina_mark43` | West Covina hydrants, copy published by a **third-party account** | 2,914 | ✓ | `b85c0a698b161b8c` |
| `sgvwc_fuscoe` | San Gabriel Valley Water Co. hydrants, copy published by a **consulting firm** | 322 | ✓ | `fe3044d299d6d92a` |
| `malibu_wesesa` | Malibu-area hydrants, **third-party** copy | 1,057 | ✓ | `d5419ae1020d44dc` |
| `lacdpw_sma_hydrants` | LA County Public Works | 2,001 | ✓ | `9982045f2accc3d7` |
| `lacdpw_water_hydrant_public` | LA County Public Works, Water Fire Hydrant (Public View) | 24,676 | – | `99b4da91e5546fb8` |
| `lacofd_countywide` | LA County Fire Department, LACoFD_Fire_Hydrants | 102,169 | – | `e1667a9786e9e04e` |
| `ladwp_lahub` | City of Los Angeles LA Hub, Fire Hydrants (DWP) | 60,372 | – | `14b57f6917a37f71` |
| `glendale_verdugo` | City of Glendale GIS, Verdugo Wall Map | 99,856 | inspection date only, all empty | `bd67ddd44cc5d46d` |
| `smgov_hydrants_app` | Multi-agency inspection app on Santa Monica's ArcGIS account | 52,955 | year field | `bda8d22dbf761711` |
| `bnd_cities` | LA County city boundaries (as of 2022-08-31) | 365 | – | `4b9b4795afc58fac` |
| `bnd_cities_dpw` | LA County Public Works jurisdiction locator | 281 | – | `ac5a379cde8f8b87` |
| `bnd_water_systems` | California drinking-water system service areas, clipped to LA County | 283 | – | `80459996ee5e8a6f` |
| ~~`suburban_water`~~ | Excluded: coordinates fall in Pennsylvania, not local data | 1,911 | | `45eca2b1ac3a9dd0` |
| ~~`accela_2024`~~ | Excluded: Brea / La Habra, Orange County | 2,122 | | `866224f62f6302e2` |

Notes:

- The layers **overlap**: one hydrant can appear in a county layer, a city layer and an inspection app. Record counts
  cannot be added up into a number of hydrants.
- Santa Monica's open-data portal CSV export (837,544 bytes) was saved too. It also reads `1899/12/30 00:00:00+00`
  1,297 times: the placeholder reaches ordinary spreadsheet users unchanged.
- The three third-party copies were published by companies or consultants, not by the agencies. They stay in the
  analysis but are left out of the field sample.

## 3. Method

The layers store dates as milliseconds since 1970-01-01. Three exact values account for the main placeholders:

<p align="center"><img src="figures/anim/date_decoder.svg" alt="Three stored millisecond values and the dates they decode to" width="100%"></p>

The scripts run in this order (`./run_analysis.sh`):

1. **Date fingerprint scan** ([`analysis/fingerprint.py`](analysis/fingerprint.py), [`analysis/ghostdates.py`](analysis/ghostdates.py)).
   Every date and year field in every layer is classified by exact value: OLE zero 1899-12-30, Unix zero 1970-01-01,
   1900-01-01, SQL Server 1753-01-01, Windows FILETIME 1601-01-01, .NET 0001-01-01 (each within ±14 hours for time
   zones), far-future values after 2100 (such as 2999-01-01), year 9999, 1 January of a year, 1 January of a decade,
   exact dates and blanks. Fields are sorted by name into install, maintenance and system (create/edit stamps); system
   fields are counted separately to find bulk-load dates.
2. **Lineage** ([`analysis/lineage.py`](analysis/lineage.py)). The two Pasadena copies are joined on unique FACILITYID;
   the inspection app is joined to the city layers on facility code.
3. **Spatial and contingency tests** ([`analysis/spatial.py`](analysis/spatial.py)).
   - Contingency tables with chi-square and Cramér's V: placeholder class × layer, × city boundary, × water-system
     boundary (spatial join).
   - Tests inside one layer: does the placeholder follow the water purveyor, pressure zone or maker?
   - Join-count tests (esda): EPSG:3310, k = 8 nearest neighbours, 9,999 permutations, seed 12345; the figure reported
     is flagged–flagged neighbour pairs observed ÷ their mean under permutation.
4. **Santa Monica's hidden year** ([`analysis/hidden_years.py`](analysis/hidden_years.py)): `YR ####` read out of the `serial__` field.
5. **Figures** ([`analysis/figures.py`](analysis/figures.py), [`analysis/figures_more.py`](analysis/figures_more.py))
   and **animations** ([`analysis/animations.py`](analysis/animations.py)). Blue = 1899-12-30, orange = 1970-01-01,
   aqua = 2999 / 9999, dark gray = blank, gray = no placeholder, light gray = layers without dates, purple ramp = a real
   year. The three hues are a colour-blind-checked set and every class is also labelled in text.
6. **Field sample** ([`analysis/sample_field.py`](analysis/sample_field.py)), see section 7.

## 4. Results

### 4.1 How many placeholders, and where

<p align="center"><img src="figures/anim/install_years_sweep.svg" alt="Install values by year across the dated layers: spikes at 1899, 2999 and 9999" width="100%"></p>

| Placeholder | Records | Layer / field |
|---|---:|---|
| **1899-12-30** (OLE zero) | **2,128** | Santa Monica `instdate` 1,297 (93.0%); Monrovia `LastExercised`/`LastPainted` 677; Alhambra `CHECKED` 154 |
| **1970-01-01 00:00** (Unix zero) | **7** | Pasadena 2024 copy 1; West Covina copy `INSTALLDATE_RHWD` 6 |
| 1900-01-01, 1753, 1601, 0001 | 0 | – |
| 2999-01-01 | 861 | Pasadena 2015 copy 858, 2024 copy 3 |
| Year 9999 | 399 | SGVWC copy 271 of 322; Monrovia `InstallYear` 52; inspection app 76 |
| Install date blank | 1,248 | West Covina copy 798; County Public Works 331; Malibu copy 88; SGVWC copy 28; Santa Monica 3 |

![Figure 1: exact-date spikes](figures/fig1_exact_date_spikes.png)

![Figure 4: what each layer's install field holds](figures/fig4_install_field_by_layer.png)

- The current County Fire layer (102,169 records) and LADWP layer (60,372) **have no date fields at all**, and
  neither does the County Public Works public view (24,676). The county date fields the 2012 reader saw have left the public data.
- **Today's "1970" is a real year, not a placeholder.** Monrovia has 16 hydrants with the bare year 1970, against 7 in
  1969 and 21 in 1971: no spike. Those 16 sit right next to each other (join-count ratio 16.6), which looks like a
  neighbourhood built in 1970. Figure 1's third row draws it in gray with a note.
- County Public Works has a text field reading "Estimated based on watermain installation date" (1,432 records), and
  its install dates pile up on 1 January (917 at year level, 109 at decade level): a soft placeholder, dates inferred from the water main.
  Across the dated layers, 1 January holds 61% of County Public Works' real install dates, 8% of West Covina's and 3% of
  Pasadena's 2024 copy, against about 0.3% expected by chance ([`results/install_day_of_year_jan1.csv`](results/install_day_of_year_jan1.csv)).

![Figure 13: 1 January heaping](figures/fig13_jan1_heaping.png)

<p align="center"><img src="figures/anim/county_layers_build.svg" alt="The county picture built one layer at a time" width="100%"></p>

![Figure 2: county map of placeholder dates](figures/fig2_map_placeholders.png)

### 4.2 When the records were written

System stamps give away bulk loads: all 1,394 Santa Monica records were created and edited at 2025-08-25 18:12 (a
portal reload); both Pasadena copies were created on 2007-04-24 (2,862 and 2,946 records); the West Covina copy on
2010-11-30 to 12-01; County Public Works on 2015-04-29 to 05-05.

![Figure 7: bulk-load stamps](figures/fig7_bulk_load_stamps.png)

### 4.3 Placeholders follow the agency

Main analysis set: the 7 date-bearing layers (Santa Monica, Pasadena 2024 copy, Monrovia, Alhambra, West Covina copy,
County Public Works, SGVWC copy), 12,238 records with coordinates.

| Grouping | χ² | df | Cramér's V |
|---|---:|---:|---:|
| Layer | 19,607 | 24 | 0.633 |
| City boundary | 20,475 | 40 | 0.647 |
| Water-system boundary | 27,699 | 80 | 0.754 |

These three numbers are **close to circular**: each layer is essentially one city's or one purveyor's data, so
grouping by city and grouping by layer are nearly the same thing. The informative tests are **inside one layer**
([`results/within_layer_tests.json`](results/within_layer_tests.json)):

<p align="center"><img src="figures/anim/west_covina_purveyors.svg" alt="West Covina: blank install dates by water purveyor" width="100%"></p>

<p align="center"><img src="figures/anim/west_covina_map.svg" alt="West Covina map: hydrants without an install date against water purveyor boundaries" width="90%"></p>

- **West Covina copy, install date blank × water purveyor**: χ² = 2,431, V = 0.914. In the Suburban Water area only
  88 of 2,191 are blank; Azusa (281/281), Covina (41/41), Rowland (31/31) and Walnut Valley (104/104) are all blank. Same
  city, same file: the purveyor decides. This is the clearest purveyor fingerprint in the data. A test by city is not
  possible (everything is inside West Covina).
- **Monrovia, maintenance date 1899-12-30 × pressure zone**: χ² = 429, V = 0.602. Ridg_Oak 219 of 219, Mountain 68 of 329.
- **Alhambra, `CHECKED` = 1899-12-30**: all 154 are stub records (size 0, blank city; 156 stubs in the layer), V = 0.988.
  Here 1899 marks empty records.
- **Santa Monica, 1899 × maker**: V = 0.229. JONES 827 of 859, CLOW 191 of 231, blank maker 66 of 81.

![Figure 5: West Covina by purveyor](figures/fig5_west_covina_purveyors.png)

![Figure 12: install-field class by water system](figures/fig12_water_system_shares.png)

<p align="center"><img src="figures/anim/alhambra_stub_records.svg" alt="Alhambra: CHECKED 1899-12-30 and stub records are the same set" width="80%"></p>

![Figure 9: Monrovia pressure zones](figures/fig9_monrovia_zones.png)

### 4.4 Placeholders sit in clumps (join counts, k = 8, 9,999 permutations)

| Layer | Flagged class | Records | Flagged | Observed ÷ permutation mean | p |
|---|---|---:|---:|---:|---:|
| Santa Monica | real install date (not 1899) | 1,394 | 97 | 1.72 | 0.0002 |
| Pasadena 2015 copy | 2999-01-01 | 3,308 | 858 | 2.01 | 0.0001 |
| Monrovia | maintenance date 1899-12-30 | 1,192 | 677 | 1.67 | 0.0001 |
| Monrovia | year 9999 | 1,192 | 52 | 6.23 | 0.0001 |
| Monrovia | year 1970 (a real year, for comparison) | 1,192 | 16 | 16.6 | 0.0001 |
| Alhambra | `CHECKED` 1899-12-30 | 952 | 150 | 1.44 | 0.0001 |
| SGVWC copy | year 9999 | 322 | 271 | 1.02 | 0.0049 |
| West Covina copy | install date blank | 2,913 | 797 | 3.19 | 0.0001 |
| County Public Works | install date blank | 2,001 | 331 | 3.43 | 0.0001 |

<p align="center"><img src="figures/anim/monrovia_shuffle.svg" alt="Monrovia: hydrants with year 9999 at their real places vs one random shuffle" width="80%"></p>

![Figure 8: join counts](figures/fig8_join_counts.png)

Every class clusters. Clustering may simply mean the records were entered street by street in batches: it says the
placeholders come from entry batches, not that the hydrants share anything physical.

### 4.5 Placeholders can be traced, and fixed

<p align="center"><img src="figures/anim/placeholder_flow.svg" alt="Placeholder values travel from city layers into downstream copies" width="100%"></p>

- **Pasadena.** The 2015 copy has 858 hydrants at 2999-01-01; the 2024 copy has 3. Of the 813 that match on FACILITYID,
  all have a real date in the 2024 copy (754 exact, 53 year level, 6 decade level), and 697 were last edited on
  **2024-05-09** (3,208 records in the layer were edited that day). The filled-in years have quartiles 1914 / 1932 /
  **1950** / 1989 / 2023. For the other hydrants, the two copies agree on 93.2% of dates. So 2999 meant "unknown", and the city cleaned it up in 2024.
- **Inspection app.** For the Pasadena department, all 402 blank years are hydrants that were 2999 in the 2015 copy;
  where the app has a year it matches the 2024 copy 99.4% of the time. For Monrovia, the 25 hydrants at 9999 in the city
  layer are also 9999 in the app, and 6 more are 9999 in the app while the city layer has a real year. Placeholders copy downstream.

<p align="center"><img src="figures/anim/pasadena_2015_to_2024.svg" alt="Pasadena: 2015 copy with 2999-01-01 placeholders vs 2024 copy with real years" width="90%"></p>

![Figure 6: Pasadena cleanup](figures/fig6_pasadena_cleanup.png)

- **Santa Monica's second year** ([`results/hidden_years.json`](results/hidden_years.json)). Most `serial__` values read
  like `YR 1984`. Of the 1,297 hydrants dated 1899-12-30, **988** carry such a year (three impossible values, 1345, 1612
  and 1689, are dropped): earliest 1958, median **1985**, latest 2015, **none before 1950**. Among the 46 hydrants that
  have both a real install date and a YR year, the install year is not earlier than the YR year in 95.7% of cases (median
  gap 10.5 years). The layer does not say what the year is; since it is usually not later than installation it looks
  like a casting or manufacture year, but that is an inference. Either way, the "1899" hydrants are mostly from the 1970s to 1990s.

<p align="center"><img src="figures/anim/santa_monica_two_fields.svg" alt="Santa Monica: install-date field vs serial-field year" width="90%"></p>

![Figure 3: Santa Monica serial-field years](figures/fig3_santa_monica_serial_years.png)

![Figure 11: serial-field year vs install year, and by maker](figures/fig11_santa_monica_serial_years.png)

## 5. The field guide's hypothesis, checked

| The guide says | Today's data says |
|---|---|
| 1899-12-30 is a software day zero and clusters by jurisdiction | **Supported.** It appears in only 3 agencies' layers and in solid blocks inside each. But the field differs: install date in Santa Monica, maintenance date in Monrovia, check date in Alhambra. |
| 1970-01-01 is the same kind of fingerprint | **Almost absent today** (7 records). The 1970s in the 2012 county file cannot be re-checked. |
| The two zeros point to two different pipelines | Cannot be tested directly: the data show which agency and which load batch, not which software. Batch dates are in 4.2. |
| Placeholder dates are not real ages | **Supported.** Pasadena's 2024 years and Santa Monica's YR years have nothing to do with the placeholder values. |

## 6. Limitations

1. The 2012 county data were never archived, so the original observation cannot be reproduced; this repository tests today's comparable data.
2. Three layers are third-party copies and may differ from the agencies' own records.
3. Contingency tests by city or by layer are close to circular; the tests inside one layer carry the information.
4. Spatial clustering may come entirely from entry batches and says nothing physical about the hydrants.
5. When Santa Monica's 1899 values were written cannot be read from the data (the system stamps only record the 2025
   portal reload); Pasadena's migration (2007-04-24) and cleanup (2024-05-09) can be dated.
6. The meaning of Santa Monica's YR year is inferred; the layer has no field description.
7. **No field check has been done.** Every "real year" here comes from a database, not from a casting.

## 7. Field check: ready, not done

- Protocol: [`docs/field_protocol.md`](docs/field_protocol.md): what to photograph, how to read the cast year, how to record it.
- Sampling pool: the 2,211 hydrants in official layers that have a placeholder install value and coordinates (Santa
  Monica 1,297, Pasadena 2015 copy 858 + 2024 copy 4, Monrovia 52). A random permutation with seed 20261215 gives the
  first 15 in [`data/field/sample_15.csv`](data/field/sample_15.csv) (Santa Monica 9, Pasadena 5, Monrovia 1) and 10
  reserves in [`data/field/sample_reserve.csv`](data/field/sample_reserve.csv).
- Each point carries the years the databases offer for comparison: Pasadena's 2024 date and Santa Monica's YR year.
  Read the casting first, then compare.
- [`data/field/ground_truth.csv`](data/field/ground_truth.csv) **has a header row only** and is filled only with readings taken in the field.

![Figure 10: field sample map](figures/fig10_field_sample.png)

## 8. Reproduce

```bash
# 1) Download again (runs on GitHub; new data are committed to data/raw)
gh workflow run fetch-data -f step=fetch

# 2) Analyse locally (no network needed)
python3 -m pip install -r requirements.txt
./run_analysis.sh

# 3) Check that the animated SVGs render and move (headless Chromium on GitHub)
gh workflow run check-animations
```

Layer URLs and queries are in [`data/catalog/registry.json`](data/catalog/registry.json). After a new download, counts
and checksums change as the sources change; older versions stay in the git history. Rendered frames of every
animation, and a report saying whether each one moves, are in [`figures/anim/checks/`](figures/anim/checks/).

## 9. Repository layout

```
pipeline/        download code (ArcGIS REST paging, POST for long queries, Wayback lookups)
data/catalog/    layer registry
data/raw/        raw downloads (gzip JSON), MANIFEST.json, Wayback captures
analysis/        analysis, figure and animation scripts
tools/           animation render check
results/         every table and test result (csv / json / parquet)
figures/         figures 1-13; figures/anim/ animated SVGs (frames in figures/anim/checks/)
docs/            field protocol
data/field/      field sample and the empty record sheet
```

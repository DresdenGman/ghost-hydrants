<p align="center"><img src="figures/anim/banner.svg" alt="Ghost Hydrants: placeholder dates in public Los Angeles-area hydrant data" width="100%"></p>

# ghost-hydrants

**When a public hydrant record says a hydrant was installed in 1899 or in the year 2999, it is usually telling you how
the record was loaded, not how old the hydrant is.**

That is the claim this repository tests, using **19 public ArcGIS layers** for Los Angeles County downloaded on
**2026-02-21** with SHA-256 checksums. The banner above cycles through the four "ghost dates" found in them. Each one
is a value that software writes when nobody typed a date, and each one turns up in only a few agencies' files.

| | |
|---|---|
| **1899-12-30**, day zero of Excel / OLE dates | **2,128 records** in 3 agencies' layers (Santa Monica install dates 93%, Monrovia maintenance dates, Alhambra check dates) |
| **1970-01-01**, day zero of Unix time | **7 records** in the whole download |
| **2999-01-01** and **year 9999** | 861 and 399 records, each confined to one or two layers |
| County Fire (102,169) and LADWP (60,372) | **no date field at all** today |
| Field check of cast-iron years | **not done yet**: a reproducible 15-hydrant sample and protocol are ready; `data/field/ground_truth.csv` is empty |
| Street View at the 15 sample points | a hydrant is visible at or beside **12** of them (images from 2015 to 2026); no cast year is legible in any image (section 10) |

## The argument in five steps

1. **The ghost dates are real and large.** They stand out as single-day spikes that no installation history could produce (section 3).
2. **Each one belongs to an agency.** 1899-12-30 lives in three cities' files; 2999 and 9999 live in one or two each; county and LADWP files carry no dates at all (section 4).
3. **Inside one city's file, the source decides.** In West Covina the water purveyor predicts a missing date almost perfectly (Cramér's V = 0.91); in Monrovia the pressure zone does (section 5).
4. **They come in clumps, loaded in batches.** All nine clustering tests are significant, and system stamps show whole layers written on single days (section 6).
5. **They are not ages.** Pasadena replaced 813 of its 2999-01-01 dates with real years (median 1950) in 2024, and 988 of Santa Monica's "1899" hydrants carry a second year between 1958 and 2015 (section 7).

What the data cannot show is the age of the hydrants themselves. Street View shows that the hydrants behind twelve of
the sampled ghost records stand at the recorded spots in Street View images, but no image is sharp enough to read a cast year,
and the field check that would compare these records with the iron has not been carried out (section 10).

---

## Contents

1. [Where the question comes from](#1-where-the-question-comes-from)
2. [The evidence: 19 public layers](#2-the-evidence-19-public-layers)
3. [Finding 1: the ghost dates are spikes, not history](#3-finding-1-the-ghost-dates-are-spikes-not-history)
4. [Finding 2: each ghost date belongs to an agency](#4-finding-2-each-ghost-date-belongs-to-an-agency)
5. [Finding 3: inside one file, the source decides](#5-finding-3-inside-one-file-the-source-decides)
6. [Finding 4: ghost dates are loaded in batches](#6-finding-4-ghost-dates-are-loaded-in-batches)
7. [Finding 5: ghost dates are not ages](#7-finding-5-ghost-dates-are-not-ages)
8. [The field guide's hypothesis, checked](#8-the-field-guides-hypothesis-checked)
9. [Limitations](#9-limitations)
10. [Field check: ready, not done](#10-field-check-ready-not-done)
11. [Method details](#11-method-details)
12. [Reproduce](#12-reproduce) and [repository layout](#13-repository-layout)
14. [Photo credits](#14-photo-credits)

All 13 figures and 12 animated SVGs below are drawn from the downloaded layers in `data/raw/`; none uses invented data.
The 19 photographs are real images of real places: 12 Google Street View screenshots taken at the sample coordinates
and 7 archive or Wikimedia Commons photos, each credited with its source, author and licence in section 14. None is
generated or retouched; the only changes are two crops of archive photos, marked as such.

## 1. Where the question comes from

On 2 November 2012 a reader commented under the LA County eGIS blog post that offered the county hydrant download,
asking why it had "lots of entries from the years 1899 and 1970". The county did not answer there, and a 2019 comment
says the download had shrunk to two fields.

That file is gone. The Internet Archive holds 25 captures of the blog post (`data/raw/wayback/`) but **zero captures of
the zip files** (`data/raw/wayback/cdx_zips.json`: `hydrants_lacofire.zip` and `FIRE_HYDRANTS.zip`, 0 each), and a
GitHub code search found no copy. **The 2012 observation cannot be reproduced.** So this repository asks a question
that can be answered: in the hydrant data that is public today, are the ghost years still there, where are they, and
what do they mean?

#### An 1899 date is not absurd on its face, and that is what makes it dangerous

<table>
<tr>
<td width="52%"><img src="figures/photos/chs_broadway_1910_full.jpg" alt="Broadway south of 2nd Street, Los Angeles, 1910, H. Newmark Building" width="100%"></td>
<td width="48%"><img src="figures/photos/chs_broadway_1910_hydrant_detail.jpg" alt="Crop of the same 1910 photo: fire hydrant on the sidewalk at left" width="100%"></td>
</tr>
<tr>
<td><b>Broadway south of 2nd Street, Los Angeles, 1910</b> (California Historical Society, public domain).</td>
<td><b>Crop of the same photo:</b> the sidewalk hydrant the archive record mentions, beside a lamppost.</td>
</tr>
</table>

Los Angeles had street hydrants on its sidewalks well before 1910, as this archive photo of the H. Newmark Building
shows. So a hydrant "installed 1899" sounds possible, and nobody reading one record would doubt it. The question is
not whether a hydrant could be that old, but whether 1,297 hydrants in one city could all have been installed on the
same day, 30 December 1899. The rest of this repository shows they were not.

The field guide *Hidden Patterns You Can Find Yourself* (entry 11) proposes an answer: 1899 and 1970 cluster by
jurisdiction because they are fingerprints of different software pipelines. That is treated here as a hypothesis, and
section 8 scores it against the evidence.

## 2. The evidence: 19 public layers

#### The whole chain runs in the open, from download to figure

<p align="center"><img src="figures/anim/repo_pipeline.svg" alt="How this repository works: GitHub Actions download, checksums, analysis, outputs" width="100%"></p>

The repository's own GitHub Actions workflow downloads every layer from its public ArcGIS endpoint and records a
checksum, so anyone can see exactly which bytes the analysis used. The analysis scripts then run offline on those
files. Nothing in the results depends on a manual step.

#### The layers, their publishers and checksums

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

#### The ghost dates are ordinary numbers that software chose

<p align="center"><img src="figures/anim/date_decoder.svg" alt="Three stored millisecond values and the dates they decode to" width="100%"></p>

ArcGIS stores a date as milliseconds since 1970-01-01. The animation shows three raw values taken from these
downloads and what they decode to. A stored 0 becomes 1970-01-01; a stored −2,209,161,600,000 becomes 1899-12-30,
which is what Excel and other OLE-based tools write when their own date value is 0. Neither is a plausible
installation date typed by a person, which is why they work as fingerprints. The 2999 value is different: someone
chose it, most likely as a stand-in for "unknown" (an inference that section 7 supports).

## 3. Finding 1: the ghost dates are spikes, not history

#### Real install years form a smooth curve; ghost dates are single bars far above it

<p align="center"><img src="figures/anim/install_years_sweep.svg" alt="Install values by year across the dated layers: spikes at 1899, 2999 and 9999" width="100%"></p>

The animation sweeps across 14,401 install values from 8 layers, one bar per year on a log scale. From the 1920s on,
the gray bars rise and fall gently, the shape of a region that kept building. Then there are three bars that no
building history explains: 1,297 values in 1899, 861 in 2999 and 323 in 9999. The year 1970 is marked because the 2012
reader named it: it has 71 records, between 69 in 1969 and 120 in 1971, so today it shows **no spike at all**.

#### The same spikes appear at the level of a single calendar day

![Figure 1: exact-date spikes](figures/fig1_exact_date_spikes.png)

Each vertical line in panels a and b is one calendar day. A real installation day holds at most a few hundred records;
1899-12-30 holds 1,297 install dates (panel a) and 1,508 maintenance and inspection dates (panel b). 1970-01-01 holds
only 7 (orange, panel a). Panel c shows the years stored as plain numbers, where the ghost value is 9999 and a bare
1970 has 42 records against a neighbourhood average of 42. The point: 1899 is today's dominant ghost, and 1970 has
almost disappeared from public data.

| Ghost value | Records | Layer / field |
|---|---:|---|
| **1899-12-30** (OLE zero) | **2,128** | Santa Monica `instdate` 1,297 (93.0%); Monrovia `LastExercised`/`LastPainted` 677; Alhambra `CHECKED` 154 |
| **1970-01-01 00:00** (Unix zero) | **7** | Pasadena 2024 copy 1; West Covina copy `INSTALLDATE_RHWD` 6 |
| 1900-01-01, 1753, 1601, 0001 | 0 | – |
| 2999-01-01 | 861 | Pasadena 2015 copy 858, 2024 copy 3 |
| Year 9999 | 399 | SGVWC copy 271 of 322; Monrovia `InstallYear` 52; inspection app 76 |
| Install date blank | 1,248 | West Covina copy 798; County Public Works 331; Malibu copy 88; SGVWC copy 28; Santa Monica 3 |

#### A softer ghost: dates guessed to the year pile up on 1 January

![Figure 13: 1 January heaping](figures/fig13_jan1_heaping.png)

Each panel counts real install dates by day of the year; the dark bar is 1 January. If dates were exact, about 0.3%
would fall on any one day. In LA County Public Works' layer, 1,026 of 1,670 (61%) fall on 1 January, and the same layer
has a text field reading "Estimated based on watermain installation date" on 1,432 records. These are not software
zeros but a human shortcut: when only the year is known, the date becomes 1 January. It is weaker in West Covina's copy
(8%) and Pasadena's 2024 copy (3%), and absent in the Malibu copy.
([`results/install_day_of_year_jan1.csv`](results/install_day_of_year_jan1.csv))

## 4. Finding 2: each ghost date belongs to an agency

#### Each layer has its own way of saying "no date"

![Figure 4: what each layer's install field holds](figures/fig4_install_field_by_layer.png)

Each bar is one layer's install field, split by what it holds. Santa Monica says "no date" with 1899-12-30 (93% of
records). Pasadena's 2015 copy and the San Gabriel Valley Water Co. copy say it with 2999 or 9999 (26% and 84%).
West Covina's copy, the Malibu copy and County Public Works leave the field empty (27%, 8% and 17%), and about half of
County Public Works' records hold a 1 January or decade-only date. No two agencies use the same convention, which is what a pipeline
fingerprint should look like.

#### On the county map, ghost dates are islands

<p align="center"><img src="figures/anim/county_layers_build.svg" alt="The county picture built one layer at a time" width="100%"></p>

The animation adds the layers one at a time. The large County Fire, LADWP and County Public Works layers arrive first
and stay gray because they have no date fields at all. Colour appears only when the seven dated layers are added, and
it lands in a few separate patches, each filling one city or one purveyor's area. A ghost date is a property of whoever made the file, not of a neighbourhood or an era.

![Figure 2: county map of placeholder dates](figures/fig2_map_placeholders.png)

The static map shows the same result with insets. Santa Monica (top right) is almost entirely blue; Pasadena's 2015
copy is speckled aqua; Monrovia and Alhambra (bottom right) mix blue with gray. Everything else in the county, 187,217
hydrants from layers without dates, is light gray. This is also why the 2012 county question cannot be answered from
today's county file: the dates it asked about are no longer published.

These groupings are strong (Cramér's V = 0.63 by layer, 0.65 by city, 0.75 by water system) but **close to circular**:
each layer is essentially one city's or one purveyor's data, so grouping by layer and grouping by city measure almost
the same thing. The stronger evidence is inside a single file, next.

| Grouping | χ² | df | Cramér's V |
|---|---:|---:|---:|
| Layer | 19,607 | 24 | 0.633 |
| City boundary | 20,475 | 40 | 0.647 |
| Water-system boundary | 27,699 | 80 | 0.754 |

Main analysis set: the 7 date-bearing layers (Santa Monica, Pasadena 2024 copy, Monrovia, Alhambra, West Covina copy,
County Public Works, SGVWC copy), 12,238 records with coordinates.

## 5. Finding 3: inside one file, the source decides

If ghost dates mark who supplied the records, then even within one city's file they should follow the supplier. Four
files let us check this ([`results/within_layer_tests.json`](results/within_layer_tests.json)).

#### In West Covina, the water company predicts a missing date

<p align="center"><img src="figures/anim/west_covina_purveyors.svg" alt="West Covina: blank install dates by water purveyor" width="100%"></p>

One city, one file, eight water purveyors. In the Suburban Water area only 88 of 2,191 hydrants lack an install date
(4%); in the Azusa, Covina, Rowland and Walnut Valley areas every single one does. χ² = 2,431, Cramér's V = 0.914, the
clearest purveyor fingerprint in the data. The likely reading, an inference, is that the city got dated records from
one water company and undated ones from the others.

<p align="center"><img src="figures/anim/west_covina_map.svg" alt="West Covina map: hydrants without an install date against water purveyor boundaries" width="90%"></p>

The map makes the same point in space. All 2,913 mapped hydrants appear first; then the 797 without a date turn dark.
They fill the northern, eastern and southern edges of the city and stop at purveyor lines: 709 of the 722 hydrants outside the
Suburban Water area are blank. A street does not lose its records at a service boundary unless the records came from
different places.

![Figure 5: West Covina by purveyor](figures/fig5_west_covina_purveyors.png)

The static version puts the share per purveyor (a) next to the map (b) for print and for readers who prefer numbers.

#### Across the region, the water system lines up with the convention

![Figure 12: install-field class by water system](figures/fig12_water_system_shares.png)

Each row is a water system with 30 or more hydrants in the main set, and each cell is the share of its hydrants with
that kind of install value. The rows sort into blocks: Santa Monica's water division is 93% 1899-12-30; the San Gabriel
Valley Water Co. systems are 74–83% sentinel; Azusa, Covina and Walnut Valley are 100% empty; Pasadena Water and Power
is 100% clean in the 2024 copy. Few systems mix two kinds of ghost value.

#### In Monrovia, the pressure zone decides how a missing date is written

![Figure 9: Monrovia pressure zones](figures/fig9_monrovia_zones.png)

Monrovia's "last exercised" field says "never recorded" in two different ways, and which one depends on the pressure
zone. In Ridg_Oak all 219 hydrants read 1899-12-30 and none is empty; in Mountain 68 read 1899 and 261 are empty
([`results/monrovia_lastexercised_by_zone.csv`](results/monrovia_lastexercised_by_zone.csv)). χ² = 429, V = 0.602.
Same city, same field, two conventions: the zones were most likely entered by different people or loaded at different times.

#### In Alhambra, 1899 marks records that are empty

<p align="center"><img src="figures/anim/alhambra_stub_records.svg" alt="Alhambra: CHECKED 1899-12-30 and stub records are the same set" width="80%"></p>

Alhambra's layer has 152 mapped "stub" records with size 0 and no city. The animation highlights them, then the
hydrants whose `CHECKED` date reads 1899-12-30: all 150 mapped ones are among the stubs (V = 0.988). Here the ghost
date is not about a hydrant at all. It is what the software wrote into records that were created and never filled in.

A weaker link appears in Santa Monica, where the ghost date varies a little with the maker (V = 0.229: JONES 827 of
859, CLOW 191 of 231). Nearly every maker is 1899 there, so the maker cannot be the main cause.

## 6. Finding 4: ghost dates are loaded in batches

#### Every ghost class clusters on the map

![Figure 8: join counts](figures/fig8_join_counts.png)

For each layer, a join-count test counts how often a flagged hydrant's 8 nearest neighbours are also flagged, then
compares that count with 9,999 random reshuffles. A value of 1 would mean random placement. Every coloured ghost class
is above 1, from 1.02 for the SGVWC 9999s (which are 84% of that layer, so there is little room to cluster) to 6.23
for Monrovia's 9999s, all with p ≤ 0.005. Gray rows are for comparison: the bare year 1970 in Monrovia clusters most of
all (16.6), as a real neighbourhood built in one year would.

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

#### What one shuffle looks like

<p align="center"><img src="figures/anim/monrovia_shuffle.svg" alt="Monrovia: hydrants with year 9999 at their real places vs one random shuffle" width="80%"></p>

The animation shows Monrovia's 52 hydrants with year 9999 where they really are, then the same 52 scattered by one
random shuffle. In their real places they form 55.5 flagged–flagged neighbour joins; shuffled, they average 8.9. Ghost dates sit on whole
streets, which is what happens when someone enters or imports records street by street. Clustering therefore says the
ghost dates came in batches; it says nothing physical about the hydrants.

#### System stamps show whole layers written on single days

![Figure 7: bulk-load stamps](figures/fig7_bulk_load_stamps.png)

Besides the install date, each layer has hidden create and edit stamps that the software fills in automatically.
Large dots mean many records stamped on one day: both Pasadena copies were created on 2007-04-24, West Covina's copy
on 2010-12-01 (1,292 records), and all 1,394 Santa Monica records on 2025-08-25 (a portal reload). These are the
batches the clusters come from. For Santa Monica the stamps only show the latest reload, so when its 1899 values were
first written cannot be dated.

## 7. Finding 5: ghost dates are not ages

This is the decisive test of the thesis. If 1899 or 2999 were real ages, nothing inside the databases should
contradict them. Two cities provide a second answer.

#### Pasadena replaced its 2999s with real years in 2024

<p align="center"><img src="figures/anim/pasadena_2015_to_2024.svg" alt="Pasadena: 2015 copy with 2999-01-01 placeholders vs 2024 copy with real years" width="90%"></p>

The animation crossfades between two copies of the same Pasadena layer. In the 2015 copy, 858 hydrants are dated
2999-01-01. In the 2024 copy only 3 are. Of the 813 that can be matched on FACILITYID, every one now has a real date
(754 exact, 53 to the year, 6 to the decade), with a median year of **1950**. So 2999 meant "unknown", and the city
went back and filled it in.

![Figure 6: Pasadena cleanup](figures/fig6_pasadena_cleanup.png)

Panel a shows when the 2024 records were last edited: 3,208 of them on **2024-05-09**, including 697 of the 813
former 2999s, a single cleanup day. Panel b shows what the 2999s became: years spread from 1914 to 2023 (quartiles
1932, 1950, 1989). For hydrants that were never ghosts, the two copies agree on 93.2% of dates, so the change is the
cleanup, not noise.

#### Ghost dates travel into other systems

<p align="center"><img src="figures/anim/placeholder_flow.svg" alt="Placeholder values travel from city layers into downstream copies" width="100%"></p>

A multi-agency hydrant inspection app on Santa Monica's ArcGIS account holds copies of other cities' records. For
Pasadena, 456 of the 858 former 2999s can be found in the app: 402 still have a blank year, the old placeholder in a
new form. Across Pasadena's hydrants in the app, a year that is present matches the 2024 copy 99.4% of the time. For Monrovia, 25 of its 52 year-9999
hydrants are in the app and all 25 still read 9999, plus 6 more that read 9999 only in the app. A ghost date, once
written, is copied downstream and can outlive the fix.

#### Santa Monica's "1899" hydrants carry a second year from 1958 to 2015

<p align="center"><img src="figures/anim/santa_monica_two_fields.svg" alt="Santa Monica: install-date field vs serial-field year" width="90%"></p>

The animation shows Santa Monica twice: first coloured by the install-date field, where almost everything is
1899-12-30, then by a year hidden in the `serial__` field as "YR 1984" and similar. Of the 1,297 ghost-dated hydrants,
**988** carry such a year: earliest 1958, median **1985**, latest 2015, **none before 1950**
([`results/hidden_years.json`](results/hidden_years.json); three impossible values, 1345, 1612 and 1689, are dropped).

![Figure 3: Santa Monica serial-field years](figures/fig3_santa_monica_serial_years.png)

The histogram shows those 988 years. The bulk falls between the late 1970s and the mid 1990s. Whatever the YR year
means exactly, it places these hydrants in the late twentieth century, roughly 60 to 115 years after the date the
install field gives them.

![Figure 11: serial-field year vs install year, and by maker](figures/fig11_santa_monica_serial_years.png)

What is the YR year? The layer does not say. Panel a uses the 46 hydrants that have both a real install date and a YR
year: in 44 of them the YR year is not later than installation (median gap 10.5 years), which fits a casting or
manufacture year. Panel b shows the YR years by maker, and each maker has its own range (RICH around 1958, JONES around
1983, LNGBCH around 1989, CLOW around 1998), as production years would. Both points support reading YR as a casting
year, but this is an **inference** that only the field check in section 10 can confirm.

## 8. The field guide's hypothesis, checked

| The guide says | Today's data says |
|---|---|
| 1899-12-30 is a software day zero and clusters by jurisdiction | **Supported.** It appears in only 3 agencies' layers and in solid blocks inside each (sections 3–5). But the field differs: install date in Santa Monica, maintenance date in Monrovia, check date in Alhambra. |
| 1970-01-01 is the same kind of fingerprint | **Almost absent today** (7 records). The 1970s in the 2012 county file cannot be re-checked. |
| The two zeros point to two different pipelines | **Not testable directly.** The data show which agency, purveyor and load batch, not which software (sections 5–6). |
| Placeholder dates are not real ages | **Supported.** Pasadena's 2024 years and Santa Monica's YR years have nothing to do with the placeholder values (section 7). |

**Verdict.** The ghost years are fingerprints of who supplied and loaded each file. The data are strong on "who" and
"when loaded", silent on "which software", and say nothing about the age of any hydrant that has only a ghost date.

## 9. Limitations

1. The 2012 county data were never archived, so the original observation cannot be reproduced; this repository tests today's comparable data.
2. Three layers are third-party copies and may differ from the agencies' own records.
3. Contingency tests by city or by layer are close to circular; the tests inside one layer carry the information.
4. Spatial clustering may come entirely from entry batches and says nothing physical about the hydrants.
5. When Santa Monica's 1899 values were written cannot be read from the data (the system stamps only record the 2025
   portal reload); Pasadena's migration (2007-04-24) and cleanup (2024-05-09) can be dated.
6. The meaning of Santa Monica's YR year is inferred; the layer has no field description.
7. **No field check has been done.** Every "real year" here comes from a database, not from a casting.
8. The Street View images in section 10 were captured on different dates (June 2015 to November 2026) and show a
   hydrant at or near each recorded point, not that hydrant's age, maker or cast year.

## 10. Field check: ready, not done

#### Fifteen hydrants where the casting can settle the question

![Figure 10: field sample map](figures/fig10_field_sample.png)

The map shows a random sample (seed 20261215) of 15 hydrants from official layers whose install value is a ghost date:
9 in Santa Monica, 5 in Pasadena and 1 in Monrovia, with 10 reserves. For each one, the database offers a competing
answer (Pasadena's 2024 year, or Santa Monica's YR year). Reading the year cast on the hydrant would show which answer
is right, and whether the YR year is a casting year.

- Protocol: [`docs/field_protocol.md`](docs/field_protocol.md): what to photograph, how to read the cast year, how to record it.
- Sampling pool: the 2,211 hydrants in official layers that have a placeholder install value and coordinates (Santa
  Monica 1,297, Pasadena 2015 copy 858 + 2024 copy 4, Monrovia 52). The first 15 are in
  [`data/field/sample_15.csv`](data/field/sample_15.csv), the reserves in [`data/field/sample_reserve.csv`](data/field/sample_reserve.csv).
- [`data/field/ground_truth.csv`](data/field/ground_truth.csv) **has a header row only**. No hydrant has been visited
  or photographed, and the file is filled only with readings taken in the field.

#### Street View: behind twelve ghost records, a real hydrant stands in the street

<table>
<tr>
<td width="33%"><img src="figures/photos/streetview_01_santa_monica_J3-112.jpg" alt="Google Street View, 2209 La Mesa Dr, Santa Monica, Jun 2015: hydrant at sample #1 Santa Monica J3-112" width="100%"></td>
<td width="33%"><img src="figures/photos/streetview_02_pasadena_420-20.jpg" alt="Google Street View, 79 Grace Terrace, Pasadena, Dec 2020: hydrant at sample #2 Pasadena 420-20" width="100%"></td>
<td width="33%"><img src="figures/photos/streetview_04_santa_monica_B6-102.jpg" alt="Google Street View, 1406 Marine St, Santa Monica, Dec 2022: hydrant at sample #4 Santa Monica B6-102" width="100%"></td>
</tr>
<tr>
<td><b>#1 Santa Monica J3-112: the record says 1899-12-30, yet a hydrant stood here in 2015.</b> A yellow hydrant beside a utility box on the corner, within a few metres of the recorded point (14 m from the camera). Most other captures of this corner are blurred by Google at this bearing. Competing date in the data: YR 1979. Street View, 2209 La Mesa Dr, Santa Monica, image capture Jun 2015, © 2026 Google.</td>
<td><b>#2 Pasadena 420-20: the record says 2999-01-01, yet a hydrant stands here.</b> A yellow hydrant on the sidewalk, in line with the recorded point 9 m from the camera. Competing date in the data: 1924-08-28 in the 2024 copy. Street View, 79 Grace Terrace, Pasadena, image capture Dec 2020, © 2026 Google.</td>
<td><b>#4 Santa Monica B6-102: the record says 1899-12-30, yet a hydrant stands here.</b> The hydrant on the corner, within a few metres of the recorded point (13 m from the camera). Competing date in the data: YR 1990. Street View, 1406 Marine St, Santa Monica, image capture Dec 2022, © 2026 Google.</td>
</tr>
<tr>
<td width="33%"><img src="figures/photos/streetview_05_pasadena_812-18.jpg" alt="Google Street View, 1571 N Oxford Ave, Pasadena, Nov 2025: hydrant at sample #5 Pasadena 812-18" width="100%"></td>
<td width="33%"><img src="figures/photos/streetview_06_pasadena_514-17.jpg" alt="Google Street View, 808 N Oakland Ave, Pasadena, Nov 2026: hydrant at sample #6 Pasadena 514-17" width="100%"></td>
<td width="33%"><img src="figures/photos/streetview_07_pasadena_716-11.jpg" alt="Google Street View, 99 N Hill Ave, Pasadena, Nov 2025: hydrant at sample #7 Pasadena 716-11" width="100%"></td>
</tr>
<tr>
<td><b>#5 Pasadena 812-18: the record says 2999-01-01, yet a hydrant stands here.</b> A cream-painted hydrant in a rock bed, in line with the recorded point 7 m from the camera. Competing date in the data: 1923-05-01 in the 2024 copy. Street View, 1571 N Oxford Ave, Pasadena, image capture Nov 2025, © 2026 Google.</td>
<td><b>#6 Pasadena 514-17: the record says 2999-01-01, yet a hydrant stands here.</b> A hydrant in the parkway strip by a red curb, in line with the recorded point 6 m from the camera. Competing date in the data: 2000-03-31 in the 2024 copy. Street View, 808 N Oakland Ave, Pasadena, image capture Nov 2026, © 2026 Google.</td>
<td><b>#7 Pasadena 716-11: the record says 2999-01-01, yet a hydrant stands here.</b> A hydrant by the red curb across the street, in line with the recorded point 18 m from the camera. Competing date in the data: 1922-05-31 in the 2024 copy. Street View, 99 N Hill Ave, Pasadena, image capture Nov 2025, © 2026 Google.</td>
</tr>
<tr>
<td width="33%"><img src="figures/photos/streetview_09_santa_monica_E3-103.jpg" alt="Google Street View, 901 Arizona Ave, Santa Monica, Jul 2025: hydrant at sample #9 Santa Monica E3-103" width="100%"></td>
<td width="33%"><img src="figures/photos/streetview_10_santa_monica_J5-101.jpg" alt="Google Street View, 910 Franklin St, Santa Monica, Nov 2023: hydrant at sample #10 Santa Monica J5-101" width="100%"></td>
<td width="33%"><img src="figures/photos/streetview_11_santa_monica_E2-134.jpg" alt="Google Street View, 1175 2nd St, Santa Monica, Jul 2025: hydrant at sample #11 Santa Monica E2-134" width="100%"></td>
</tr>
<tr>
<td><b>#9 Santa Monica E3-103: the record says 1899-12-30, yet a hydrant stands here.</b> A yellow hydrant on the parkway behind the bins, in line with the recorded point 17 m from the camera. Competing date in the data: YR 1983. Street View, 901 Arizona Ave, Santa Monica, image capture Jul 2025, © 2026 Google.</td>
<td><b>#10 Santa Monica J5-101: the record says 1899-12-30, yet a hydrant stands here.</b> A white hydrant by the red curb, in line with the recorded point 12 m from the camera. Competing date in the data: YR 1998. Street View, 910 Franklin St, Santa Monica, image capture Nov 2023, © 2026 Google.</td>
<td><b>#11 Santa Monica E2-134: the record says 1899-12-30, yet a hydrant stands here.</b> A yellow hydrant at the corner of 2nd Street and Wilshire Boulevard, in line with the recorded point 27 m from the camera. Competing date in the data: none (no YR year). Street View, 1175 2nd St, Santa Monica, image capture Jul 2025, © 2026 Google.</td>
</tr>
<tr>
<td width="33%"><img src="figures/photos/streetview_13_pasadena_621-7.jpg" alt="Google Street View, 1419 Wentworth Ave, Pasadena, Oct 2026: hydrant at sample #13 Pasadena 621-7" width="100%"></td>
<td width="33%"><img src="figures/photos/streetview_14_pasadena_310B-7.jpg" alt="Google Street View, 2232 Glenrose Ave, Altadena, Jan 2018: hydrant at sample #14 Pasadena 310B-7" width="100%"></td>
<td width="33%"><img src="figures/photos/streetview_15_monrovia_FH-64-0003.jpg" alt="Google Street View, 964 Ridgeside Dr, Monrovia, Nov 2026: hydrant at sample #15 Monrovia FH-64-0003" width="100%"></td>
</tr>
<tr>
<td><b>#13 Pasadena 621-7: the record says 2999-01-01, yet a hydrant stands here.</b> A yellow hydrant in the grass strip, in line with the recorded point 11 m from the camera. Competing date in the data: 1956-03-06 in the 2024 copy. Street View, 1419 Wentworth Ave, Pasadena, image capture Oct 2026, © 2026 Google.</td>
<td><b>#14 Pasadena 310B-7: the record says 2999-01-01, yet a hydrant stood here in 2018.</b> A white hydrant in the brick sidewalk, in line with the recorded point 8 m from the camera. Competing date in the data: 1927-12-15 in the 2024 copy. Street View, 2232 Glenrose Ave, Altadena, image capture Jan 2018, © 2026 Google.</td>
<td><b>#15 Monrovia FH-64-0003: the record says year 9999, yet a hydrant stands here.</b> A yellow hydrant by a red curb, in line with the recorded point 19 m from the camera. Competing date in the data: none. Street View, 964 Ridgeside Dr, Monrovia, image capture Nov 2026, © 2026 Google.</td>
</tr>
</table>

To see what the sampled records point at, Google Street View was opened at the nearest panorama to each of the 15
sample coordinates and turned toward the hydrant, using the compass bearing computed from the two positions. At 12 of
the 15 points a hydrant is clearly visible at or beside the recorded spot. Each one is a physical hydrant that a
database dates to 1899, 2999 or 9999. The 1899 date cannot be true of 1,297 Santa Monica hydrants at once, and 2999
and 9999 cannot be true of any.

These screenshots are **not** a field check. The protocol (`docs/field_protocol.md`) accepts a Street View reading only
when the cast year digits are legible, and in none of these images are they. So `data/field/ground_truth.csv` stays
empty. What the images do settle is narrower: the ghost dates are attached to real hydrants in their
recorded places, not to deleted or imaginary assets.

Three points are not shown, because no hydrant could be seen clearly at the recorded spot. At #3 (F7-108) the curb in
line with the record shows no hydrant in the May 2024 or October 2017 panoramas, though parked cars cover part of it.
At #8 (C5-120) parked vehicles hide the curb in 2025, and the 2017 and 2022 panoramas show only a small yellow object
near the corner, off the recorded line. #12 (E7-139) lies inside the grounds of Santa Monica Airport, where Street View
has no imagery. Not seeing a hydrant is not proof that none is there, so these three are left open rather than guessed.
For #1 the newest panoramas are blurred by Google at the camera's bearing, so an older capture (June 2015) is shown.

#### Street View cannot read the year; the iron can

<table>
<tr>
<td width="55%"><img src="figures/photos/haer_mueller_hydrant_1958_cast.jpg" alt="Mueller fire hydrant at Edwards Air Force Base, Los Angeles County, HAER photo" width="100%"></td>
<td width="45%"><img src="figures/photos/haer_mueller_hydrant_1958_closeup.jpg" alt="Crop of the same HAER photo: 1958, FM and MUELLER cast into the hydrant body" width="100%"></td>
</tr>
<tr>
<td><b>A Mueller hydrant at Edwards Air Force Base, Los Angeles County</b> (Historic American Engineering Record, public domain).</td>
<td><b>Crop of the same photo:</b> "1958", "FM" and "MUELLER" are cast into the barrel.</td>
</tr>
</table>

This is the evidence the field check is built to collect. Makers cast the year into the barrel or bonnet, and a
close, sharp photograph reads it in seconds. A cast year is a floor, not an install date: a hydrant cast in 1958 went
into the ground in 1958 or later. Even so, that floor alone would rule out both 1899 and 2999 for every hydrant it
was read on. This photo comes from a federal survey of the Edwards sled track, not from the sample, and is shown only
to illustrate what a legible casting looks like.

#### Hydrants get knocked down and replaced, so a true date can describe iron that is gone

<p align="center"><img src="figures/photos/commons_monrovia_sheared_hydrant_2001.jpg" alt="A sheared fire hydrant gushing water at Huntington Dr and Mayflower Ave, Monrovia, April 2001" width="70%"></p>

<p align="center"><b>Huntington Drive and Mayflower Avenue, Monrovia, 14 April 2001:</b> a hydrant clipped by a car,
before the fire crew arrived (RBerteig, CC BY 2.0).</p>

Hydrants are struck by cars and replaced, and a replacement does not always get a new date in the GIS. So even where a
record holds a real install year, the iron on the corner may be younger. This is one reason the field check reads
the casting rather than trusting any database year, the Pasadena 2024 years and Santa Monica's YR years included.
Monrovia, where this happened, is also the city whose layer writes a missing year as 9999.

#### What the region's hydrants look like

<table>
<tr>
<td width="36%"><img src="figures/photos/commons_santa_monica_pier_2022.jpg" alt="Yellow fire hydrant on the Santa Monica Pier, July 2022" width="100%"></td>
<td width="64%"><img src="figures/photos/commons_downtown_la_2024_stierch.jpg" alt="Yellow fire hydrant in downtown Los Angeles at night, February 2024" width="100%"></td>
</tr>
<tr>
<td><b>Santa Monica Pier, July 2022</b> (Benoît Prieur, CC0).</td>
<td><b>Downtown Los Angeles, February 2024</b> (Sarah Stierch, CC BY 4.0).</td>
</tr>
</table>

Both show the region's usual look: a short yellow barrel with outlets on its side, the wet-barrel design common in
Southern California and the kind the field protocol expects at every sample point. They are shown for what they are, two ordinary hydrants in Santa Monica and downtown
Los Angeles. Neither is in the sample, and nothing here links either one to a database record.

## 11. Method details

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
6. **Field sample** ([`analysis/sample_field.py`](analysis/sample_field.py)), see section 10.

## 12. Reproduce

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

## 13. Repository layout

```
pipeline/        download code (ArcGIS REST paging, POST for long queries, Wayback lookups)
data/catalog/    layer registry
data/raw/        raw downloads (gzip JSON), MANIFEST.json, Wayback captures
analysis/        analysis, figure and animation scripts
tools/           animation render check
results/         every table and test result (csv / json / parquet)
figures/         figures 1-13; figures/anim/ animated SVGs (frames in figures/anim/checks/)
figures/photos/  Street View screenshots and archive / Commons photos; CREDITS.csv lists every source
docs/            field protocol
data/field/      field sample and the empty record sheet
```

## 14. Photo credits

Every photograph is listed here with its source, author and licence, and the same list is in
[`figures/photos/CREDITS.csv`](figures/photos/CREDITS.csv). Licences were read on each file's own page.

| File | What it shows | Author / source | Licence |
|---|---|---|---|
| `chs_broadway_1910_full.jpg`, `chs_broadway_1910_hydrant_detail.jpg` (crop) | Broadway south of 2nd Street, Los Angeles, 1910 | Unknown photographer; California Historical Society Collection, USC Digital Library ([record](http://digitallibrary.usc.edu/cdm/ref/collection/p15799coll65/id/1754)); via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:View_of_the_H._Newmark_Building,_on_Broadway_south_of_2nd_Street,_1910_(CHS-5104).jpg) | Public domain |
| `haer_mueller_hydrant_1958_cast.jpg`, `haer_mueller_hydrant_1958_closeup.jpg` (crop) | Mueller hydrant near Station "0", South Base Sled Track, Edwards Air Force Base | Historic American Engineering Record, National Park Service, HAER CAL,19-LANC.V,1-19 ([Library of Congress](https://www.loc.gov/pictures/item/ca2560.photos.382628p)); via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:MUELLER_FIRE_HYDRANT_NEAR_LAUNCHING_PAD_IN_STATION_%220%22._-_Edwards_Air_Force_Base,_South_Base_Sled_Track,_Edwards_Air_Force_Base,_North_of_Avenue_B,_between_100th_and_HAER_CAL,19-LANC.V,1-19.tif) | Public domain (US government work) |
| `commons_monrovia_sheared_hydrant_2001.jpg` | Sheared hydrant, Huntington Dr and Mayflower Ave, Monrovia, 14 April 2001 | RBerteig ([Flickr](https://www.flickr.com/photos/rberteig/54510724/)); via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Monrovia_Geyser_1_-_Flickr_-_RBerteig.jpg) | CC BY 2.0 |
| `commons_santa_monica_pier_2022.jpg` | Hydrant on the Santa Monica Pier, 7 July 2022 | Benoît Prieur, own work; [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Une_borne_incendie_sur_la_jetée_de_Santa_Monica_(juillet_2022).JPG) | CC0 |
| `commons_downtown_la_2024_stierch.jpg` | Hydrant in downtown Los Angeles, 5 February 2024 | Sarah Stierch, own work; [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Fire_hydrant_in_downtown_Los_Angeles_-_February_2024_-_Sarah_Stierch.jpg) | CC BY 4.0 |
| `streetview_01_santa_monica_J3-112.jpg` | Sample #1 Santa Monica J3-112, 2209 La Mesa Dr, Santa Monica | Google Street View, image capture Jun 2015; screenshot taken 2026-12-16 | © 2026 Google; Google's attribution is kept visible in the frame |
| `streetview_02_pasadena_420-20.jpg` | Sample #2 Pasadena 420-20, 79 Grace Terrace, Pasadena | Google Street View, image capture Dec 2020; screenshot taken 2026-12-16 | © 2026 Google; Google's attribution is kept visible in the frame |
| `streetview_04_santa_monica_B6-102.jpg` | Sample #4 Santa Monica B6-102, 1406 Marine St, Santa Monica | Google Street View, image capture Dec 2022; screenshot taken 2026-12-16 | © 2026 Google; Google's attribution is kept visible in the frame |
| `streetview_05_pasadena_812-18.jpg` | Sample #5 Pasadena 812-18, 1571 N Oxford Ave, Pasadena | Google Street View, image capture Nov 2025; screenshot taken 2026-12-16 | © 2026 Google; Google's attribution is kept visible in the frame |
| `streetview_06_pasadena_514-17.jpg` | Sample #6 Pasadena 514-17, 808 N Oakland Ave, Pasadena | Google Street View, image capture Nov 2026; screenshot taken 2026-12-16 | © 2026 Google; Google's attribution is kept visible in the frame |
| `streetview_07_pasadena_716-11.jpg` | Sample #7 Pasadena 716-11, 99 N Hill Ave, Pasadena | Google Street View, image capture Nov 2025; screenshot taken 2026-12-16 | © 2026 Google; Google's attribution is kept visible in the frame |
| `streetview_09_santa_monica_E3-103.jpg` | Sample #9 Santa Monica E3-103, 901 Arizona Ave, Santa Monica | Google Street View, image capture Jul 2025; screenshot taken 2026-12-16 | © 2026 Google; Google's attribution is kept visible in the frame |
| `streetview_10_santa_monica_J5-101.jpg` | Sample #10 Santa Monica J5-101, 910 Franklin St, Santa Monica | Google Street View, image capture Nov 2023; screenshot taken 2026-12-16 | © 2026 Google; Google's attribution is kept visible in the frame |
| `streetview_11_santa_monica_E2-134.jpg` | Sample #11 Santa Monica E2-134, 1175 2nd St, Santa Monica | Google Street View, image capture Jul 2025; screenshot taken 2026-12-16 | © 2026 Google; Google's attribution is kept visible in the frame |
| `streetview_13_pasadena_621-7.jpg` | Sample #13 Pasadena 621-7, 1419 Wentworth Ave, Pasadena | Google Street View, image capture Oct 2026; screenshot taken 2026-12-16 | © 2026 Google; Google's attribution is kept visible in the frame |
| `streetview_14_pasadena_310B-7.jpg` | Sample #14 Pasadena 310B-7, 2232 Glenrose Ave, Altadena | Google Street View, image capture Jan 2018; screenshot taken 2026-12-16 | © 2026 Google; Google's attribution is kept visible in the frame |
| `streetview_15_monrovia_FH-64-0003.jpg` | Sample #15 Monrovia FH-64-0003, 964 Ridgeside Dr, Monrovia | Google Street View, image capture Nov 2026; screenshot taken 2026-12-16 | © 2026 Google; Google's attribution is kept visible in the frame |

The crops are cut from the photos in the row above them and are not otherwise changed. The Street View screenshots
were taken in a web browser at the panorama nearest to each sample coordinate; the panorama ID and the bearing used
for each one are in `CREDITS.csv`, so each view can be opened again.

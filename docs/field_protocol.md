# Ground-truth protocol: paper date vs. cast-iron date

**Status: not yet carried out.** No hydrant in this repository has been visited or photographed.
`data/field/ground_truth.csv` is intentionally empty; it is filled only with your own readings.

## Why
A placeholder date (1899-12-30, 1970-01-01, 2999-01-01, year 9999) says "the record lost its date".
It does not say how old the hydrant is. The casting on the hydrant body often does:
most US wet-barrel hydrants used in Southern California carry the maker's name and a
cast year on the barrel or bonnet (for example JONES, LONG BEACH IRON WORKS, CLOW, AMERICAN-DARLING).
Comparing the two turns a database artifact into a measured error.

## Sample
`data/field/sample_15.csv` lists 15 hydrants drawn at random (seed 20261215, fixed in
`analysis/sample_field.py`) from the 2,211 records in official city layers whose install date is a
placeholder: Santa Monica 1899-12-30 (1,297), Pasadena 2015 copy 2999-01-01 (858), Pasadena current
copy (3 x 2999, 1 x 1970-01-01) and Monrovia year 9999 (52). The draw gave 9 Santa Monica,
5 Pasadena and 1 Monrovia hydrants.

For the Pasadena rows the file also gives `pasadena_2024_copy_install`: the date Pasadena's current
layer now shows for the same FACILITYID after the 2024-05-09 clean-up. The casting year
therefore tests two things at once: the placeholder, and the date that later replaced it.

Santa Monica's own layer names the makers of these hydrants (JONES 859, CLOW 231, LNGBCH = Long Beach
Iron Works 188, RICH 31), so expect those names on the castings.
Do not swap a hydrant for a more convenient one; if one is unreachable, record it as
`legible = no` with a note and take the next row of `data/field/sample_reserve.csv`.

## On site (public sidewalk only)
1. Stand on the public sidewalk. Do not touch, open, climb or turn anything on the hydrant.
2. Photograph: (a) the whole hydrant with a street sign or house number in frame,
   (b) a close-up of every raised marking on the barrel and bonnet, (c) the outlet caps.
3. Write down exactly what you read, including partial digits (`19?2`), in `bonnet_or_barrel_text`.
4. `body_casting_year` = the four-digit year only if it is fully legible; otherwise leave empty.
5. Street View is acceptable as `method = streetview` only if the year digits are readable
   in the image; record the Street View capture month in `notes`.

## What counts as a result
- Report the share of the 15 with a legible year, and the distribution of
  (casting year) for the ghost-dated records.
- A casting year is a lower bound on installation, not the installation date
  (a hydrant can be cast years before it is set, and bodies get reused).

## Two database answers to check against the casting

The sample file now carries two years that the databases themselves offer for these hydrants, so a
visit can test both at once:

- `pasadena_2024_copy_install`: for the 5 Pasadena hydrants, the real date the city wrote into its
  2024 copy of the layer in place of 2999-01-01.
- `santa_monica_serial_year`: for 7 of the 9 Santa Monica hydrants, the year written as `YR ####` in the
  layer's `serial__` field (see `analysis/hidden_years.py`). The layer does not say what this year is.
  If it matches the year cast on the body, it is a manufacture year; if not, record what the body shows.

Record the cast year you read in `body_casting_year` without looking at these columns first, then compare.

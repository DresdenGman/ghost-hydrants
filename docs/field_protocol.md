# Ground-truth protocol: paper date vs. cast-iron date

**Status: not yet carried out.** No hydrant in this repository has been visited or photographed.
`data/field/ground_truth.csv` is intentionally empty; it is filled only with your own readings.

## Why
A placeholder date (1899-12-30, 1970-01-01, 1900-01-01) says "the record lost its date".
It does not say how old the hydrant is. The casting on the hydrant body often does:
most US wet-barrel hydrants used in Southern California carry the maker's name and a
cast year on the barrel or bonnet (for example JONES, LONG BEACH IRON WORKS, CLOW, AMERICAN-DARLING).
Comparing the two turns a database artifact into a measured error.

## Sample
`data/field/sample_15.csv` lists 15 hydrants drawn at random (seed fixed in
`analysis/sample_field.py`) from the records whose install date is a placeholder.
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

---
name: figure-crosscheck
description: Compare figures marked in Markdown with exact decimal values in local CSV source tables. Use to reconcile counts, amounts, or percentages in reports, release notes, and articles when the user can identify the authoritative rows.
---

# Figure crosscheck

1. Establish which CSV and row the user regards as authoritative for each claim. Export selected source data to UTF-8 CSV if necessary and record the selection. Preserve point-in-time context and units.
2. In a review copy of the draft, put a marker after each plain numeric literal, for example `39.2% <!-- figure:margin -->`. All occurrences of a figure ID use the same source mapping. Keep two separate IDs when claims have different dates, bases, or units.
3. Build the figure map with [the format reference](references/map.md). Set an explicit decimal tolerance only if the publication rules allow rounding.
4. Resolve `scripts/figure_crosscheck.py` from this skill and run `python <script> <draft.md> <figures.json> --root <source-folder> --format json`. Report the draft line, shown and expected values, and the CSV row for each mismatch. Keep source errors distinct from inconsistent displayed values.

The checker covers declared figures and reports map entries without markers. Verify currency and other surrounding unit labels, the chosen denominator, time period, CSV export, and unmarked figures separately.

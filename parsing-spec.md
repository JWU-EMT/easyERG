# ERG Index Parsing Spec — Yellow + Blue → JSON

Parse the two ERG index sections into structured records, validate them against
each other, and write the results to files in the project folder
(`D:\Projects\erg-tool`). **Do not build search yet** — this step only produces
the parsed data and a reconciliation report.

## Inputs (PDF page indices, 0-based; printed page = index − 1)

- **Yellow — ID Number Index:** PDF pages 30–88. Sorted by UN/NA ID number.
  Format per entry: `ID No. | Guide No. | Name of Material`.
- **Blue — Name Index:** PDF pages 90–148. Sorted alphabetically by name.
  Format per entry: `Name of Material | Guide No. | ID No.`

Both sections are read row-by-row as complete entries (already confirmed — the
two visual columns are interleaved, so reading top-to-bottom gives whole entries;
there is **no column split to handle**).

## Target record shape

Both parses produce records of the same shape:

```json
{ "id_number": "1001", "guide_number": "116", "name": "Acetylene, dissolved" }
```

## Yellow parse rules (pages 30–88)

- A **new record starts** at each line matching a 4-digit ID number followed by a
  guide number, e.g. `1001 116`.
- The guide number may have a **letter suffix glued on** (e.g. `116P`).
  **Preserve the suffix** — it flags materials that need the green-table
  isolation distances. Do not strip it.
- **Subsequent lines are the material name**, continuing until the next ID line.
  Names wrap across multiple lines, sometimes mid-word, each wrap ending with a
  trailing space before the break. **Join wrapped lines into one string** and
  collapse the trailing/extra spaces.
- **Strip header noise:** the `ID No. / Guide No. / Name of Material` header
  block repeats at the top (and sometimes bottom) of every page. Drop those lines
  before parsing. Match them specifically so real data is never removed.

## Blue parse rules (pages 90–148)

This section is the **mirror** of yellow and is the harder parse — the name comes
first, then the numbers:

- An entry is **one or more name lines**, followed by a **standalone
  guide-number line**, followed by a **standalone ID-number line**.
- Treat the **numbers as the delimiters**: accumulate name lines until a line
  that is purely a guide number, then the next pure-number line is the ID, which
  completes the entry. The next non-number line begins the next name.
- **Edge case — glued guide number:** sometimes the guide number is glued to the
  end of the final name line instead of on its own line
  (e.g. `Adsorbed gas, oxidizing, n.o.s. 174`). Detect a trailing number on a
  name line and peel it off as the guide number. Scan the whole blue section for
  how often this happens and report the count.
- **Strip the same repeating header block** as noise.

## Normalization (for comparison only)

- Trim whitespace; collapse internal multiple spaces to one.
- Compare names **case-insensitively**, but keep the **original-cased** name in
  the output files.

## Output files (write to project folder)

1. `erg_yellow.json` — all yellow records.
2. `erg_blue.json` — all blue records.
3. `erg_reconciliation.json` — a report containing:
   - total record count from each parse;
   - count of `{id, guide, name}` triples that **match** across both parses;
   - list of triples present in **yellow but not blue**;
   - list of triples present in **blue but not yellow**;
   - any records where the **same ID maps to a different guide** between parses;
   - count of blue "glued guide number" edge cases handled.

Then **print a short summary**: yellow count, blue count, matched count, and the
number of discrepancies in each category.

## How to read the result (notes for the human, not instructions to execute)

- A non-zero discrepancy count is **expected on the first run** — each mismatch
  is an edge case to inspect, usually traceable to: a wrapped name that didn't
  fully reassemble, a glued-on number, or a stray header line that slipped the
  strip.
- The goal is to reconcile down to a **small, explainable remainder**, not
  necessarily a literal zero — a few entries are genuinely styled oddly in the
  source PDF.
- **Sanity gauge:** the 2024 ERG ID index runs to roughly 3,000-some material
  entries. Counts wildly off that (a few hundred, or tens of thousands) signal
  the parser is splitting or merging entries wrong — check that before reading
  the discrepancy lists.

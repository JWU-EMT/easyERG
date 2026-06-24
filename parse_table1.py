"""
Parse ERG 2024 Green Table 1 — Initial Isolation and Protective Action Distances.
PDF pages 291-334 (printed 290-333); Table 2 begins at PDF page 335.

Each row:  ID(s) -> Guide(s) -> Name(s) -> SMALL SPILL [isolate, protect day, protect night]
           -> LARGE SPILL [isolate, protect day, protect night]  OR  "Refer to Table 3".
Distances extract as a magnitude line ("30 m") followed by a parenthetical ("(100 ft)").
Bare 4-digit lines are clean row anchors.

A material's presence in Table 1 == it is a TIH (toxic-inhalation-hazard) / green-highlighted
material. Output: erg_table1.json keyed by ID number.
"""

import re, json, sys
from pathlib import Path
import fitz

sys.stdout.reconfigure(encoding="utf-8")
doc = fitz.open("ERG2024-Eng-Web-a.pdf")

T1_FIRST, T1_LAST = 291, 334  # inclusive PDF page indices

NOISE = {
    "TABLE 1 - INITIAL ISOLATION AND PROTECTIVE ACTION DISTANCES", "TABLE 1",
    "SMALL SPILLS", "LARGE SPILLS",
    "(From a small package or small leak from a large package)",
    "(From a large package or from many small packages)",
    "ID", "No.", "Guide", "Name of Material",
    "First", "ISOLATE", "in all Directions", "Then", "PROTECT",
    "persons Downwind during", "DAY", "NIGHT",
    "Meters", "(Feet)", "Kilometers (Miles) Kilometers (Miles)",
    "Kilometers", "(Miles)", "Meters (Feet)", "Kilometers (Miles)",
    '"+" means distance can be larger in certain atmospheric conditions',
}
PAGE = re.compile(r"^Page \d+$")
BARE_ID = re.compile(r"^\d{4}$")
GUIDE = re.compile(r"^(\d{1,3})[A-Z]?$")
NON_ALNUM = re.compile(r"^[^A-Za-z0-9]+$")
# A full distance cell: "150 m (500 ft)", "1.0 km (0.6 mi)", "11.0+ km (7.0+ mi)".
DIST = re.compile(r"\d+(?:\.\d+)?\+?\s*(?:m|km)\s*\(\s*\d+(?:\.\d+)?\+?\s*(?:ft|mi)\s*\)")


def is_noise(s):
    return not s or s in NOISE or bool(PAGE.match(s)) or bool(NON_ALNUM.match(s))


def is_guide(s):
    m = GUIDE.match(s)
    return bool(m) and 110 <= int(m.group(1)) <= 175


def is_value(s):
    # magnitude may carry a '+' between number and unit, e.g. "11.0+ km".
    # A value paren is a distance like "(100 ft)" — it starts with a digit, so a
    # qualifier like "(Inhalation Hazard Zone A)" is NOT a value.
    return (s.startswith("Refer")
            or bool(re.match(r"^\(\s*\d", s))
            or bool(re.match(r"^\+?\s*\d+(\.\d+)?\+?\s*(m|km|ft|mi)\b", s)))


QUALIFIER = re.compile(r"^\(.+\)$")


def assemble_names(name_lines):
    """Join wrapped name fragments, split off a parenthetical qualifier (e.g.
    'Inhalation Hazard Zone A'), and de-duplicate alias repeats."""
    label = None
    frags = []
    for ln in name_lines:
        if QUALIFIER.match(ln) and not DIST.search(ln):
            label = ln.strip("()").strip()
        else:
            frags.append(ln)
    names = []
    for f in frags:
        if names and (names[-1].endswith(",") or f[:1].islower()):
            names[-1] = collapse(names[-1] + " " + f)
        elif names and names[-1].endswith("-"):
            names[-1] = names[-1][:-1] + f
        else:
            names.append(f)
    out = []
    for nm in names:
        if nm and nm not in out:
            out.append(nm)
    return out, label


def collapse(s):
    return re.sub(r"\s+", " ", s).strip()


# Gather cleaned lines across the table.
lines = []
for pi in range(T1_FIRST, T1_LAST + 1):
    for raw in doc[pi].get_text().split("\n"):
        s = raw.strip()
        if not is_noise(s):
            lines.append(s)

table1 = {}
warnings = []
i, n = 0, len(lines)
rows = 0

while i < n:
    if not BARE_ID.match(lines[i]):
        i += 1
        continue

    ids = []
    while i < n and BARE_ID.match(lines[i]):
        ids.append(lines[i]); i += 1
    guides = []
    while i < n and is_guide(lines[i]):
        guides.append(lines[i]); i += 1

    rest = []
    while i < n and not BARE_ID.match(lines[i]):
        rest.append(lines[i]); i += 1

    # Names are the leading lines; the first distance cell may be glued to the
    # end of a name line (e.g. "Oxygen difluoride, compressed 300 m (1000 ft)").
    name_lines = []
    for line in rest:
        if is_value(line):
            break
        d = DIST.search(line)
        if d:                       # name with a glued-on distance — peel the name
            nm = collapse(line[:d.start()])
            if nm:
                name_lines.append(nm)
            break
        if line.strip():
            name_lines.append(collapse(line))
    names, label = assemble_names(name_lines)

    # Flatten the whole row region and extract distance cells in reading order.
    # (PDF text bleeds cells across the small/large column boundary, so line
    #  structure is unreliable — regex over the flattened text instead.)
    flat = collapse(" ".join(rest))
    dists = [collapse(m) for m in DIST.findall(flat)]
    refer = "Refer to Table" in flat

    if len(dists) < 3:
        warnings.append(f"ID {ids} short value block ({len(dists)}): {flat[:80]}")
        continue

    small = {"isolate": dists[0], "protect_day": dists[1], "protect_night": dists[2]}
    if refer:
        large = "Refer to Table 3"
    elif len(dists) >= 6:
        large = {"isolate": dists[3], "protect_day": dists[4], "protect_night": dists[5]}
    else:
        large = None
        warnings.append(f"ID {ids} odd large block ({len(dists)}): {dists[3:]} | {flat[:80]}")

    rows += 1
    entry = {
        "guide": guides[0] if guides else None,
        "names": names,
        "label": label,
        "small": small,
        "large": large,
    }
    # A single UN ID can have several Table 1 rows (e.g. n.o.s. entries split by
    # Inhalation Hazard Zone). Keep them all as a list; skip exact duplicates.
    for idn in dict.fromkeys(ids):
        bucket = table1.setdefault(idn, [])
        if entry not in bucket:
            bucket.append(entry)

Path("erg_table1.json").write_text(json.dumps(table1, indent=2, ensure_ascii=False), encoding="utf-8")

multi = {k: len(v) for k, v in table1.items() if len(v) > 1}
print(f"Rows parsed: {rows}   unique IDs: {len(table1)}   IDs with >1 entry: {len(multi)}")
if warnings:
    print(f"\n{len(warnings)} warning(s):")
    for w in warnings[:25]:
        print("  ", w)

print("\n=== spot checks ===")
for idn in ("1005", "1016", "1017", "1051", "1067"):
    r = table1.get(idn)
    e = r[0] if r else None
    print(idn, "->", (e["names"], f"({len(r)} entry)") if e else None)
    if e:
        print("     small:", e["small"])
        print("     large:", e["large"])
print("\nmulti-entry example 1955:", len(table1.get("1955", [])), "entries; first names:",
      table1.get("1955", [{}])[0].get("names"))

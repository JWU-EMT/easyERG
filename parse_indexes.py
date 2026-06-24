"""
Parse ERG 2024 yellow (ID-sorted) and blue (name-sorted) index sections.
Outputs: erg_yellow.json, erg_blue.json, reconciliation.txt
"""

import re, json, sys
from pathlib import Path
from collections import defaultdict
import fitz

sys.stdout.reconfigure(encoding='utf-8')

doc = fitz.open("ERG2024-Eng-Web-a.pdf")

# ── noise filter ──────────────────────────────────────────────────────────────
# Headers repeat on every page.  Lines are strip()ped before this check, so
# include both the raw ("ID ") and stripped ("ID") forms.
NOISE = {
    'ID ', 'ID', 'No.', 'Guide ', 'Guide', ' No.',
    'Name of Material', 'ERG 2024', 'ERG2024',
}
PAGE_NUM = re.compile(r'^Page \d+$')

NO_ALNUM = re.compile(r'^[^a-zA-Z0-9]+$')

def skip(line):
    # Also discard lines that are purely non-alphanumeric (e.g. "— —" marker glyphs)
    return not line or line in NOISE or bool(PAGE_NUM.match(line)) or bool(NO_ALNUM.match(line))

def clean_name(parts):
    # Strip trailing whitespace from each fragment, then join.
    # If a fragment ends with '-', the word wraps — join without space.
    chunks = [p.rstrip() for p in parts if p.strip()]
    if not chunks:
        return ''
    result = chunks[0]
    for chunk in chunks[1:]:
        result = result + chunk if result.endswith('-') else result + ' ' + chunk
    return re.sub(r'\s+', ' ', result).strip()

def norm(s):
    return ' '.join(s.casefold().split())

def is_guide(s):
    """True if s is an ERG guide number (111–174) with optional letter suffix."""
    m = re.match(r'^(\d{1,3})[A-Z]*$', s)
    return bool(m) and 110 <= int(m.group(1)) <= 175


# ── yellow parser (0-indexed pages 30–88) ────────────────────────────────────
# Columns interleaved row-by-row.  Entry starts: NNNN GGG[P] [name start]
# Continuation lines follow until next entry start.

YELLOW_ENTRY = re.compile(r'^(\d{4})\s+(\d{1,3}[A-Z]*)\s*(.*)')

def parse_yellow():
    entries = []
    cur = {'id': None, 'guide': None, 'parts': []}

    def flush():
        if cur['guide']:
            entries.append({
                'id_number': cur['id'],
                'guide_number': cur['guide'],
                'name': clean_name(cur['parts']),
            })
        cur['id'] = cur['guide'] = None
        cur['parts'] = []

    for pi in range(30, 89):
        for raw in doc[pi].get_text().split('\n'):
            line = raw.strip()
            if skip(line):
                continue

            m = YELLOW_ENTRY.match(line)
            if m:
                flush()
                cur['id']   = m.group(1)
                cur['guide'] = m.group(2)
                rest = m.group(3).strip()
                if rest:
                    cur['parts'].append(rest)
                continue

            # Special entries (no UN number — explosives by division).
            # Start with a non-alphanumeric placeholder character.
            if line and not line[0].isalnum():
                ms = re.search(r'(\d{1,3}[A-Z]*)\s*(.*)', line)
                if ms and is_guide(ms.group(1)):
                    flush()
                    cur['id']    = None
                    cur['guide'] = ms.group(1)
                    rest = ms.group(2).strip()
                    if rest:
                        cur['parts'].append(rest)
                    continue

            if cur['guide'] is not None:
                cur['parts'].append(line)

    flush()
    return entries


# ── blue parser (0-indexed pages 90–148) ─────────────────────────────────────
# Same interleaved row order; columns are Name | Guide | ID.
# Entry: 1+ name lines → guide (standalone or combined with ID) → ID.
# Edge case: guide glued to end of last name line, e.g. "...material name 174"

B_GUIDE_ID = re.compile(r'^(\d{1,3}[A-Z]*)\s+(\d{4})$')   # "129P 1089"
B_GUIDE    = re.compile(r'^(\d{1,3}[A-Z]*)$')               # "127" or "116P"
B_ID       = re.compile(r'^(\d{4})$')                        # "1088"
GLUED      = re.compile(r'^(.*\S)\s+(\d{1,3}[A-Z]*)$')     # "...name 174"

b_warnings = []

def parse_blue():
    entries = []
    parts = []
    guide = None

    def emit(id_num):
        nonlocal parts, guide
        entries.append({
            'id_number': id_num,
            'guide_number': guide,
            'name': clean_name(parts),
        })
        parts, guide = [], None

    for pi in range(90, 149):
        for raw in doc[pi].get_text().split('\n'):
            line = raw.strip()
            if skip(line):
                continue

            # PDF layout artifact: guide + id + next-entry name all on one line,
            # e.g. "131P 1251 Molten sulfur".  Split and emit the current entry.
            m_merged = re.match(r'^(\d{1,3}[A-Z]*)\s+(\d{4})\s+(.+)$', line)
            if m_merged and is_guide(m_merged.group(1)) and parts:
                guide = m_merged.group(1)
                emit(m_merged.group(2))
                parts.append(m_merged.group(3).strip())
                continue

            # Combined guide+ID line
            m = B_GUIDE_ID.match(line)
            if m and is_guide(m.group(1)):
                if parts:
                    guide = m.group(1)
                    emit(m.group(2))
                else:
                    b_warnings.append(f"guide+id '{line}' with no accumulated name")
                continue

            # Standalone guide
            m = B_GUIDE.match(line)
            if m and is_guide(m.group(1)) and not B_ID.match(line):
                if guide:
                    b_warnings.append(f"double guide: had '{guide}', saw '{line}'")
                guide = m.group(1)
                continue

            # Standalone ID — closes the entry
            m = B_ID.match(line)
            if m:
                if guide is None:
                    # Guide may be glued to end of last name line
                    if parts:
                        gm = GLUED.match(parts[-1])
                        if gm and is_guide(gm.group(2)):
                            parts[-1] = gm.group(1)
                            guide = gm.group(2)
                if guide and parts:
                    emit(m.group(1))
                else:
                    b_warnings.append(
                        f"ID {m.group(1)} with no guide; parts={parts[:2]}"
                    )
                    parts, guide = [], None
                continue

            # PDF layout artifact: name + guide + id all on one line,
            # e.g. "Methyl vinyl ketone, stabilized 131P 1251".
            # Detect by looking for guide+id embedded at the END of the line.
            m_emb = re.match(r'^(.*\S)\s+(\d{1,3}[A-Z]*)\s+(\d{4})$', line)
            if m_emb and is_guide(m_emb.group(2)):
                if guide is not None:
                    # Previous no-ID entry — flush it first
                    entries.append({'id_number': None, 'guide_number': guide,
                                    'name': clean_name(parts)})
                    parts = []
                parts.append(m_emb.group(1))
                guide = m_emb.group(2)
                emit(m_emb.group(3))
                continue

            # Normal name line.  If guide is already set it means the previous
            # entry had no UN number — emit it and start fresh with this line.
            if guide is not None:
                entries.append({
                    'id_number': None,
                    'guide_number': guide,
                    'name': clean_name(parts),
                })
                parts, guide = [line], None
            else:
                parts.append(line)

    if parts:
        b_warnings.append(f"leftover name_parts at EOF: {parts}")
    return entries


# ── parse ─────────────────────────────────────────────────────────────────────

print("Parsing yellow (pages 30–88)…")
yellow = parse_yellow()
print(f"  {len(yellow):,} entries")
print(f"  Sample [0]:   {yellow[0]}")
print(f"  Sample [4]:   {yellow[4]}")
print(f"  Sample [12]:  {yellow[12]}")

print("\nParsing blue (pages 90–148)…")
blue = parse_blue()
print(f"  {len(blue):,} entries")
print(f"  Sample [0]:   {blue[0]}")
print(f"  Sample [4]:   {blue[4]}")
print(f"  Sample [10]:  {blue[10]}")
if b_warnings:
    print(f"\n  {len(b_warnings)} parser warning(s):")
    for w in b_warnings[:20]:
        print(f"    {w}")

# ── write JSON ────────────────────────────────────────────────────────────────

Path('erg_yellow.json').write_text(json.dumps(yellow, indent=2), encoding='utf-8')
Path('erg_blue.json').write_text(json.dumps(blue, indent=2), encoding='utf-8')
print(f"\nWrote erg_yellow.json  ({len(yellow):,} records)")
print(f"Wrote erg_blue.json    ({len(blue):,} records)")


# ── reconcile ─────────────────────────────────────────────────────────────────

y_by_norm = defaultdict(list)
for e in yellow:
    y_by_norm[norm(e['name'])].append(e)

b_by_norm = defaultdict(list)
for e in blue:
    b_by_norm[norm(e['name'])].append(e)

y_norms = set(y_by_norm)
b_norms = set(b_by_norm)
yellow_only = sorted(y_norms - b_norms)
blue_only   = sorted(b_norms - y_norms)

guide_mismatches, id_mismatches = [], []
for n in sorted(y_norms & b_norms):
    for ye in y_by_norm[n]:
        for be in b_by_norm[n]:
            if ye['id_number'] != be['id_number']:
                id_mismatches.append(
                    (ye['name'], ye['id_number'], be['id_number'], ye['guide_number'])
                )
            elif ye['guide_number'] != be['guide_number']:
                guide_mismatches.append(
                    (ye['name'], ye['id_number'], ye['guide_number'], be['guide_number'])
                )


# ── report ────────────────────────────────────────────────────────────────────

R = []

def w(s=''):
    R.append(str(s))

w("ERG 2024 — YELLOW / BLUE RECONCILIATION REPORT")
w("=" * 62)
w(f"Yellow entries parsed:         {len(yellow):>6,}")
w(f"Blue entries parsed:           {len(blue):>6,}")
w()
w(f"Matched by normalized name:    {len(y_norms & b_norms):>6,}")
w(f"In yellow but not blue:        {len(yellow_only):>6,}")
w(f"In blue but not yellow:        {len(blue_only):>6,}")
w(f"Guide-number mismatches:       {len(guide_mismatches):>6,}")
w(f"ID-number mismatches:          {len(id_mismatches):>6,}")
w(f"Parser warnings (blue):        {len(b_warnings):>6,}")

if yellow_only:
    w()
    w(f"── IN YELLOW ONLY ({len(yellow_only)}) " + "-" * 36)
    for n in yellow_only:
        for e in y_by_norm[n]:
            id_str = e['id_number'] or 'NONE'
            w(f"  [{id_str:4} / {e['guide_number']:5}]  {e['name']}")

if blue_only:
    w()
    w(f"── IN BLUE ONLY ({len(blue_only)}) " + "-" * 38)
    for n in blue_only:
        for e in b_by_norm[n]:
            id_s = e['id_number'] or 'NONE'
            w(f"  [{id_s:4} / {e['guide_number']:5}]  {e['name']}")

if guide_mismatches:
    w()
    w(f"── GUIDE MISMATCHES ({len(guide_mismatches)}) " + "-" * 34)
    for name, id_, yg, bg in guide_mismatches:
        w(f"  [{id_}]  yellow={yg:5}  blue={bg:5}  →  {name}")

if id_mismatches:
    w()
    w(f"── ID MISMATCHES ({len(id_mismatches)}) " + "-" * 36)
    for name, yi, bi, guide in id_mismatches:
        w(f"  [{guide}]  yellow={yi}  blue={bi}  →  {name}")

if b_warnings:
    w()
    w("── PARSER WARNINGS " + "-" * 43)
    for ww in b_warnings:
        w(f"  {ww}")

report_text = '\n'.join(R)
Path('reconciliation.txt').write_text(report_text, encoding='utf-8')
print('\n' + report_text)

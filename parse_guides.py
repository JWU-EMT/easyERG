"""
Parse the ERG 2024 numbered guides (orange section, guides 111-174).

Each guide occupies two consecutive PDF pages:
  left  = 153 + (N-111)*2   (POTENTIAL HAZARDS / PUBLIC SAFETY / PROTECTIVE CLOTHING / EVACUATION)
  right = left + 1          (EMERGENCY RESPONSE: FIRE / SPILL OR LEAK / FIRST AID)

Output: erg_guides.json  — a list of guides, each a faithful ORDERED sequence of
type-tagged lines (section | subhead | bullet | text). This preserves the source
exactly (no lossy re-categorization) so a trained responder can verify against the
book. Search points name/ID -> guide_number -> this content.
"""

import re, json, sys
from pathlib import Path
import fitz

sys.stdout.reconfigure(encoding="utf-8")

doc = fitz.open("ERG2024-Eng-Web-a.pdf")

FIRST_GUIDE, LAST_GUIDE = 111, 174
LEFT_OF_111 = 153  # PDF page index of guide 111's left page

# The bullet glyph extracts as U+2022; some PDFs use PUA/Wingdings codepoints or
# U+FFFD. Match any of them (optionally followed by tab/space) at line start.
BULLET_RE = re.compile(r"^\s*[•●�]\s*")

# Recognized ALL-CAPS section headers that start a new section block.
SECTION_HEADERS = {
    "POTENTIAL HAZARDS", "HEALTH", "FIRE OR EXPLOSION",
    "PUBLIC SAFETY", "PROTECTIVE CLOTHING", "EVACUATION",
    "EMERGENCY RESPONSE", "FIRE", "SPILL OR LEAK", "FIRST AID",
}

PAGE_NUM = re.compile(r"^Page \d+$")


def clean(line: str) -> str:
    # Residual U+FFFD (used as smart double-quotes in extraction) -> straight quote.
    return line.replace("�", '"').strip()


def is_noise(line: str, n: int) -> bool:
    return (
        not line
        or line in ("ERG 2024", "GUIDE", "Guides (orange section)", str(n))
        or bool(PAGE_NUM.match(line))
    )


def looks_like_subhead(line: str) -> bool:
    """Title-case label (e.g. 'Small Fire', 'Fire Involving Tanks') vs prose."""
    if not line or not line[0].isupper():
        return False
    if line.endswith((".", ":", ",")):
        return False
    if line.startswith(("CAUTION", "WARNING", "NOTE", "Refer", "Note")):
        return False
    # Labels are short.
    return len(line.split()) <= 6


PAGE_LABEL = re.compile(r"^Page (\d+)$")


def parse_guide(n: int):
    left = LEFT_OF_111 + (n - FIRST_GUIDE) * 2
    raw_lines = []
    book_pages = []  # printed page numbers as labelled in the book
    for pi in (left, left + 1):
        for raw in doc[pi].get_text().split("\n"):
            mp = PAGE_LABEL.match(raw.strip())
            if mp:
                book_pages.append(int(mp.group(1)))
            raw_lines.append(raw)

    items = []  # ordered list of {"t":..., "x":...}
    title = None

    def last_type():
        return items[-1]["t"] if items else None

    for raw in raw_lines:
        is_bullet = bool(BULLET_RE.match(raw))
        line = clean(BULLET_RE.sub("", raw))

        if is_noise(line, n):
            continue

        if is_bullet:
            items.append({"t": "bullet", "x": line})
            continue

        if line in SECTION_HEADERS:
            items.append({"t": "section", "x": line})
            continue

        # Continuation of a wrapped bullet or wrapped text paragraph?
        if last_type() in ("bullet", "text"):
            prev = items[-1]["x"]
            starts_lower = line[:1].islower()
            prev_unfinished = not prev.endswith((".", ":"))
            if starts_lower or prev_unfinished:
                items[-1]["x"] = re.sub(r"\s+", " ", prev + " " + line).strip()
                continue

        if looks_like_subhead(line):
            # A subhead seen before any section header is the guide's title line.
            if not any(it["t"] == "section" for it in items) and title is None:
                title = line
                continue
            items.append({"t": "subhead", "x": line})
        else:
            items.append({"t": "text", "x": line})

    book_pages = sorted(set(book_pages))
    return {
        "guide_number": str(n),
        "title": title,
        "book_pages": book_pages,           # printed ERG page numbers (verify against the book)
        "pdf_pages": [left + 1, left + 2],  # 1-based pages if opening the digital PDF
        "items": items,
    }


guides = [parse_guide(n) for n in range(FIRST_GUIDE, LAST_GUIDE + 1)]
Path("erg_guides.json").write_text(json.dumps(guides, indent=2), encoding="utf-8")

# ── report ────────────────────────────────────────────────────────────────────
blanks = [g["guide_number"] for g in guides
          if any("Intentionally left blank" in it["x"] for it in g["items"])]
counts = {g["guide_number"]: len(g["items"]) for g in guides}
print(f"Parsed {len(guides)} guides ({FIRST_GUIDE}-{LAST_GUIDE}).")
print(f"Intentionally-blank guides: {blanks}")
print(f"Min items: {min(counts.values())}  Max items: {max(counts.values())}")
thin = {k: v for k, v in counts.items() if v < 8 and k not in blanks}
if thin:
    print(f"Unusually thin (check): {thin}")
print("\n=== GUIDE 115 (sample) ===")
g = next(x for x in guides if x["guide_number"] == "115")
print("title:", g["title"])
for it in g["items"][:14]:
    print(f"  [{it['t']:7}] {it['x'][:80]}")

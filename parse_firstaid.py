"""
Parse the ERG 2024 "General First Aid" section (printed page 150 / PDF index 151).
Many guides' FIRST AID say "Refer to the General First Aid section" — this captures
that baseline guidance so the app can surface it. Output: erg_firstaid.json.

In the PDF text, bullet markers ('•') and sub-markers ('--') are on their own lines,
with the bullet text on the following line(s).
"""
import re, json, sys
from pathlib import Path
import fitz

sys.stdout.reconfigure(encoding="utf-8")
doc = fitz.open("ERG2024-Eng-Web-a.pdf")

PI = 151  # printed page 150
NOISE = {"ERG 2024", "GENERAL FIRST AID"}
PAGE = re.compile(r"^Page \d+$")


def is_marker(s):
    # A marker line has no alphanumerics and is short ('•', '--', '−−').
    return bool(s) and not any(c.isalnum() for c in s) and len(s) <= 3


items = []
cur = None
for raw in doc[PI].get_text().split("\n"):
    s = raw.strip()
    if not s or s in NOISE or PAGE.match(s):
        continue
    if is_marker(s):
        if cur:
            items.append(cur)
        cur = {"t": "bullet" if "•" in s else "sub", "x": ""}
        continue
    if cur is None:
        continue
    cur["x"] = (cur["x"] + " " + s).strip()
if cur:
    items.append(cur)

# normalize whitespace
for it in items:
    it["x"] = re.sub(r"\s+", " ", it["x"]).strip()

firstaid = {
    "title": "General First Aid",
    "book_page": 150,
    "pdf_page": 152,
    "items": [it for it in items if it["x"]],
}
Path("erg_firstaid.json").write_text(json.dumps(firstaid, indent=2, ensure_ascii=False), encoding="utf-8")

print(f"Parsed General First Aid: {len(firstaid['items'])} items")
for it in firstaid["items"]:
    print(f"  [{it['t']:6}] {it['x'][:78]}")

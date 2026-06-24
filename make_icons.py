"""Generate PWA icons (placard-style 'ERG' mark) with PyMuPDF. Outputs PNGs at root."""
import fitz

ORANGE = (0.910, 0.510, 0.047)
WHITE  = (1, 1, 1)
BLACK  = (0.07, 0.08, 0.10)


def make(size, path, maskable=True):
    doc = fitz.open()
    page = doc.new_page(width=size, height=size)
    # Full-bleed background (safe for maskable icons).
    page.draw_rect(fitz.Rect(0, 0, size, size), fill=ORANGE, color=ORANGE)
    c = size / 2
    r = size * 0.355
    pts = [(c, c - r), (c + r, c), (c, c + r), (c - r, c), (c, c - r)]
    page.draw_polyline(pts, color=BLACK, fill=WHITE, width=size * 0.035,
                       lineJoin=1, closePath=True)
    def centered(text, fontsize, baseline_y):
        w = fitz.get_text_length(text, fontname="hebo", fontsize=fontsize)
        page.insert_text(((size - w) / 2, baseline_y), text,
                         fontsize=fontsize, fontname="hebo", color=BLACK)
    fs = size * 0.26
    centered("ERG", fs, c + fs * 0.18)
    sf = size * 0.10
    centered("2024", sf, c + fs * 0.18 + sf * 1.5)
    page.get_pixmap(matrix=fitz.Matrix(1, 1), alpha=False,
                    clip=fitz.Rect(0, 0, size, size)).save(path)
    print("wrote", path, f"{size}x{size}")


for sz, p in [(512, "icon-512.png"), (192, "icon-192.png"), (180, "apple-touch-icon.png")]:
    make(sz, p)

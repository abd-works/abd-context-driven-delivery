"""The abd.works engineering look canvases wear: dark surfaces, thin borders, mono uppercase labels, one orange accent."""

from harness.design_canvas.canvas import CardLook


MONO = "'JetBrains Mono', ui-monospace, monospace"
SANS = "'Inter', system-ui, sans-serif"
FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700'
         '&amp;family=JetBrains+Mono:wght@400;500;600;700&amp;display=swap">')

# The brand's colours a canvas draws with, by their tokens in abd-works-brand.css: the engineering theme's values, and
# DIM, the default theme's muted text, which the story panel draws a row it does not follow in.
BACKGROUND = "#0B0B0B"
SURFACE = "#111113"
BORDER = "#2A2A2A"
TEXT = "#E8E8ED"
MUTED = "#9B9BA8"
DIM = "#595A61"
ACCENT = "#E5531A"
ACCENT_SOFT = "#F2A07A"

LOOK: dict[str, CardLook] = {
    "epic": {"fill": SURFACE, "stroke": BORDER, "color": ACCENT, "size": 16, "weight": 600, "font": MONO,
             "extra": "text-transform: uppercase; letter-spacing: 0.1em; justify-content: flex-start; padding-left: 16px; "},
    "sub_epic": {"fill": ACCENT, "stroke": ACCENT, "color": BACKGROUND, "size": 13, "weight": 700, "font": MONO,
                 "extra": "text-transform: uppercase; letter-spacing: 0.06em; justify-content: flex-start; padding-left: 16px; "},
    "actor": {"fill": SURFACE, "stroke": BORDER, "color": MUTED, "size": 11, "weight": 500, "font": SANS, "extra": ""},
    "story": {"fill": SURFACE, "stroke": BORDER, "color": TEXT, "size": 12, "weight": 600, "font": SANS,
              "extra": f"box-shadow: inset 3px 0 0 {ACCENT}; "},
}

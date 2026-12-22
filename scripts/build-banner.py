"""Builds the profile banner of bakissalabs, light and dark.

Usage: python scripts/build-banner.py "SpaceGrotesk[wght].ttf"
Needs fonttools. The font is Space Grotesk (OFL, google/fonts, ofl/spacegrotesk); text is
turned into paths, so the SVGs need no font to render. Colours are the Aurore tokens of
bakissa.com (src/styles/aurora/tokens.css); the violet of the glow and of the logo tile is
never used for text, which takes its readable version, `brand_text`.
"""
import os
import sys
from xml.sax.saxutils import escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

W, H = 1280, 400
PAD = 88
OUT = os.path.join(os.path.dirname(__file__), "..", "profile")

EYEBROW = "BAKISSA \u2014 SOFTWARE STUDIO"
HEADLINE = ["Software built to last,", "and the kits behind it."]
SUBLINE = "Native apps \u00b7 developer kits \u00b7 open-source tools"

VIOLET, CYAN = "#7c5cff", "#22c7ee"
THEMES = {
    "light": dict(bg="#f7f7fb", text="#0b0b16", muted="#575769", brand_text="#5b38f0",
                  dots="#575769", border="#e2e2e8"),
    "dark": dict(bg="#06060c", text="#f4f4f8", muted="#a3a3b5", brand_text="#a993ff",
                 dots="#a3a3b5", border="#1c1c22"),
}
# The logo mark: tiles of 18 on a grid of 40, radius 4, the top right one violet.
MARK_SIZE = 176
TILES = ((0, 0), (22, 0), (0, 22), (22, 22))


class Face:
    def __init__(self, path, weight):
        self.font = instantiateVariableFont(TTFont(path), {"wght": weight})
        self.upm = self.font["head"].unitsPerEm
        self.glyphs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.hmtx = self.font["hmtx"]
        self.pairs = self._pairs()

    def _pairs(self):
        """Pair kerning from GPOS lookup type 2, formats 1 and 2."""
        table = self.font["GPOS"].table if "GPOS" in self.font else None
        subtables = []
        if table:
            for lookup in table.LookupList.Lookup:
                if lookup.LookupType == 2:
                    subtables.extend(lookup.SubTable)
        return subtables

    def kern(self, left, right):
        for st in self.pairs:
            cov = st.Coverage.glyphs
            if left not in cov:
                continue
            if st.Format == 1:
                for rec in st.PairSet[cov.index(left)].PairValueRecord:
                    if rec.SecondGlyph == right and rec.Value1:
                        return getattr(rec.Value1, "XAdvance", 0) or 0
            else:
                c1 = st.ClassDef1.classDefs.get(left, 0)
                c2 = st.ClassDef2.classDefs.get(right, 0)
                value = st.Class1Record[c1].Class2Record[c2].Value1
                if value:
                    return getattr(value, "XAdvance", 0) or 0
        return 0

    def path(self, text, size, x, baseline, tracking=0.0):
        """SVG path data of `text`, `size` px, starting at (x, baseline); tracking in em."""
        scale = size / self.upm
        missing = sorted({c for c in text if ord(c) not in self.cmap})
        if missing:
            raise SystemExit(f"glyphs missing from the font: {''.join(missing)!r}")
        names = [self.cmap[ord(c)] for c in text]
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        advance = 0.0
        for i, name in enumerate(names):
            transform = (scale, 0, 0, -scale, x + advance * scale, baseline)
            self.glyphs[name].draw(TransformPen(pen, transform))
            advance += self.hmtx[name][0]
            if i < len(names) - 1:
                advance += self.kern(name, names[i + 1]) + tracking * self.upm
        return pen.getCommands()


def mark(ink, x, y, size):
    """SVG group of the logo mark, `size` px wide, its top left corner at (x, y)."""
    rects = "".join(f'<rect x="{cx}" y="{cy}" width="18" height="18" rx="4" '
                    f'fill="{VIOLET if (cx, cy) == (22, 0) else ink}"/>' for cx, cy in TILES)
    return f'<g transform="translate({x} {y}) scale({size / 40:g})">{rects}</g>'


def banner(t, faces):
    regular, medium, semibold = faces
    eyebrow = medium.path(EYEBROW, 20, PAD, 118, tracking=0.12)
    lines = [semibold.path(line, 60, PAD, 196 + i * 70, tracking=-0.02)
             for i, line in enumerate(HEADLINE)]
    sub = regular.path(SUBLINE, 24, PAD, 326)
    title = escape(f"{EYEBROW.title()}. {' '.join(HEADLINE)} {SUBLINE}.", {'"': "&quot;"})
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{title}">
<title>{title}</title>
<defs>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="16"/></clipPath>
<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="1.5" fill="{t['dots']}"/></pattern>
<radialGradient id="fade" cx="0.85" cy="0" r="0.8" gradientTransform="translate(0.85 0) scale(1 1.25) translate(-0.85 0)">
<stop offset="0.15" stop-color="#fff"/><stop offset="0.75" stop-color="#fff" stop-opacity="0"/></radialGradient>
<mask id="dotmask"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>
<radialGradient id="glowBrand" gradientUnits="userSpaceOnUse" cx="{W * .82:.0f}" cy="{H * .3:.0f}" r="{W * .38:.0f}">
<stop offset="0" stop-color="{VIOLET}" stop-opacity="0.22"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>
<radialGradient id="glowAccent" gradientUnits="userSpaceOnUse" cx="{W * .95:.0f}" cy="{H * .85:.0f}" r="{W * .32:.0f}">
<stop offset="0" stop-color="{CYAN}" stop-opacity="0.2"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></radialGradient>
</defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="{t['bg']}"/>
<rect width="{W}" height="{H}" fill="url(#dots)" opacity="0.55" mask="url(#dotmask)"/>
<rect width="{W}" height="{H}" fill="url(#glowBrand)"/>
<rect width="{W}" height="{H}" fill="url(#glowAccent)"/>
<path fill="{t['brand_text']}" d="{eyebrow}"/>
<path fill="{t['text']}" d="{''.join(lines)}"/>
<path fill="{t['muted']}" d="{sub}"/>
{mark(t['text'], W - PAD - MARK_SIZE, (H - MARK_SIZE) // 2, MARK_SIZE)}
</g>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="15.5" fill="none" stroke="{t['border']}"/>
</svg>
"""


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    font = sys.argv[1]
    faces = (Face(font, 400), Face(font, 500), Face(font, 600))
    for name, theme in THEMES.items():
        with open(os.path.join(OUT, f"banner-{name}.svg"), "w", encoding="utf-8") as fh:
            fh.write(banner(theme, faces))


if __name__ == "__main__":
    main()

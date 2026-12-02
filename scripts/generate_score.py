"""Render the featured MuseScore arrangement in the profile's terminal palette."""

import argparse
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

from themes import THEMES


TITLE = "Người Tình Không Đến"


def title_outline(font_path: Path) -> str:
    with TTFont(font_path) as font:
        cmap = font.getBestCmap()
        missing = set(TITLE).difference(map(chr, cmap))
        if missing:
            raise ValueError(f"Font lacks title characters: {sorted(missing)}")
        glyphs = font.getGlyphSet()
        pen = SVGPathPen(glyphs)
        scale = 34 / font["head"].unitsPerEm
        x = 152.0
        for char in TITLE:
            glyph = glyphs[cmap[ord(char)]]
            glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, 79)))
            x += glyph.width * scale
        return pen.getCommands()


def render_svg(font_path: Path) -> str:
    c = THEMES["tokyonight"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="192" viewBox="0 0 860 192" role="img" aria-labelledby="score-title score-desc">
  <title id="score-title">{TITLE}</title>
  <desc id="score-desc">arr. Vu Nguyen Dan. Tình yêu là mộng thành bọt bèo vào mây khói. Tàu đêm vẫn âm u mang người tình vào thiên thu! View the score on MuseScore.</desc>
  <rect x="1" y="1" width="858" height="190" rx="12" fill="{c['base']}" stroke="{c['surface0']}"/>
  <path d="M1 34h858" stroke="{c['surface0']}"/>
  <g font-family="Consolas, monospace">
    <text x="24" y="23" fill="{c['blue']}" font-size="13">dxpawn ~ ❯</text>
    <text x="430" y="23" text-anchor="middle" fill="{c['subtext1']}" font-size="12">~/music — featured score</text>
    <g transform="translate(28 83)" aria-hidden="true">
      <path d="M0 0h92 M0 9h92 M0 18h92 M0 27h92 M0 36h92" stroke="{c['surface1']}"/>
      <path d="M30 31V2l36-9v30 M30 6l36-9" fill="none" stroke="{c['mauve']}" stroke-width="3"/>
      <g fill="{c['mauve']}"><ellipse cx="25" cy="32" rx="7" ry="4"/><ellipse cx="61" cy="24" rx="7" ry="4"/></g>
    </g>
    <path fill="{c['text']}" aria-hidden="true" d="{title_outline(font_path)}"/>
    <text x="154" y="106" fill="{c['mauve']}" font-size="15">arr. Vu Nguyen Dan</text>
    <text x="154" y="130" fill="{c['subtext1']}" font-size="14">Tình yêu là mộng thành bọt bèo vào mây khói.</text>
    <text x="154" y="149" fill="{c['subtext1']}" font-size="14">Tàu đêm vẫn âm u mang người tình vào thiên thu!</text>
    <text x="154" y="176" fill="{c['blue']}" font-size="14">View the score on MuseScore ↗</text>
  </g>
</svg>
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/pala.ttf"),
                        help="Serif font containing all precomposed Vietnamese title characters")
    output = Path(__file__).resolve().parents[1] / "assets" / "featured-score.svg"
    output.write_text(render_svg(parser.parse_args().font), encoding="utf-8")

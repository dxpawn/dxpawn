"""Render the featured score in the profile's terminal palette."""

import argparse
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

from themes import THEMES


TITLE = "Chu♡Chu♡Chu"
LYRICS = (
    "好きという気持ちで溺れそう",
    "もう抑えきれないよ",
    "Candy Heartのような甘い物",
    "どうかあなたの元へ",
)


def title_svg(font_path: Path, colors: dict[str, str]) -> str:
    with TTFont(font_path) as font:
        cmap = font.getBestCmap()
        missing = set(TITLE).difference(map(chr, cmap), {"♡"})
        if missing:
            raise ValueError(f"Font lacks title characters: {sorted(missing)}")
        glyphs = font.getGlyphSet()
        pen = SVGPathPen(glyphs)
        scale = 34 / font["head"].unitsPerEm
        x = 152.0
        hearts = []
        for char in TITLE:
            # Palatino lacks U+2661. Outline the hearts at the same cap height.
            if char == "♡":
                hearts.append(
                    f'      <path transform="translate({x:.2f} 69)" '
                    'd="M14 22C11 19 3 13 3 7A6 6 0 0 1 14 4A6 6 0 0 1 25 7C25 13 17 19 14 22Z"/>'
                )
                x += 28
                continue
            glyph = glyphs[cmap[ord(char)]]
            glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, 92)))
            x += glyph.width * scale
        return f"""    <path fill="{colors['text']}" aria-hidden="true" d="{pen.getCommands()}"/>
    <g fill="none" stroke="{colors['pink']}" stroke-width="2" stroke-linejoin="round" aria-hidden="true">
{chr(10).join(hearts)}
    </g>"""


def render_svg(font_path: Path) -> str:
    c = THEMES["tokyonight"]
    lyrics = "\n".join(
        f'      <text x="516" y="{78 + i * 28}">{escape(line)}</text>'
        for i, line in enumerate(LYRICS)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="192" viewBox="0 0 860 192" role="img" aria-labelledby="score-title score-desc">
  <title id="score-title">{escape(TITLE)}</title>
  <desc id="score-desc">arr. Vu Nguyen Dan.
{escape(chr(10).join(LYRICS))}
Watch on YouTube.</desc>
  <rect x="1" y="1" width="858" height="190" rx="12" fill="{c['base']}" stroke="{c['surface0']}"/>
  <path d="M1 34h858" stroke="{c['surface0']}"/>
  <g font-family="Consolas, monospace">
    <text x="24" y="23" fill="{c['blue']}" font-size="13">dxpawn ~ ❯</text>
    <text x="430" y="23" text-anchor="middle" fill="{c['subtext1']}" font-size="12">~/music — featured score</text>
    <g transform="translate(28 96)" aria-hidden="true">
      <path d="M0 0h92 M0 9h92 M0 18h92 M0 27h92 M0 36h92" stroke="{c['surface1']}"/>
      <path id="treble-clef" transform="translate(46 27)" fill="{c['mauve']}"
            d="M-4 5.5C-13 1-9-11 2-11C17-11 19 12 1 12
               C-9 12-16 5-16-4C-16-20 6-26 6-39
               C6-43 4-43 1-40C-4-35-4-30-3-24L5 17
               C8 32-12 33-12 22C-12 15-3 15-3 21
               C-3 24-5 26-8 25C-4 30 5 27 3 17L-5-24
               C-7-35-4-43 3-48C6-50 9-43 9-36
               C9-20-12-15-12-1C-12 14 11 14 11 2
               C11-9-6-8-6 0C-6 3-2 5-4 5.5Z"/>
    </g>
{title_svg(font_path, c)}
    <text x="154" y="119" fill="{c['mauve']}" font-size="15">arr. Vu Nguyen Dan</text>
    <text x="154" y="155" fill="{c['blue']}" font-size="14">Watch on YouTube ↗</text>
    <path d="M456 60v106" stroke="{c['surface1']}"/>
    <g xml:lang="ja" font-family="Consolas, 'Yu Gothic Medium', 'Hiragino Sans', 'Noto Sans JP', Meiryo, sans-serif" font-size="17" fill="{c['subtext1']}">
{lyrics}
    </g>
  </g>
</svg>
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/pala.ttf"),
                        help="Serif font for the title lettering")
    output = Path(__file__).resolve().parents[1] / "assets" / "featured-score.svg"
    output.write_text(render_svg(parser.parse_args().font), encoding="utf-8")

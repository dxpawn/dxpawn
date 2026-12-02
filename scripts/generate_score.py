"""Render the featured MuseScore arrangement in the profile's terminal palette."""

from pathlib import Path

from themes import THEMES


def render_svg() -> str:
    c = THEMES["tokyonight"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="192" viewBox="0 0 860 192" role="img" aria-labelledby="score-title score-desc">
  <title id="score-title">Người Tình Không Đến</title>
  <desc id="score-desc">arr. Vu Nguyen Dan. I'd be very happy if you take your time listening to it. View the score on MuseScore.</desc>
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
    <text x="152" y="79" fill="{c['text']}" font-family="Georgia, serif" font-size="34">Người Tình Không Đến</text>
    <text x="154" y="106" fill="{c['mauve']}" font-size="15">arr. Vu Nguyen Dan</text>
    <text x="154" y="139" fill="{c['subtext1']}" font-size="14">I'd be very happy if you take your time listening to it.</text>
    <text x="154" y="167" fill="{c['blue']}" font-size="14">View the score on MuseScore ↗</text>
  </g>
</svg>
"""


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[1] / "assets" / "featured-score.svg"
    output.write_text(render_svg(), encoding="utf-8")

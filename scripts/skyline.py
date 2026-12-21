"""Draw the profile's weekly skyline using the public portfolio feed. Python 3.10+."""

from collections import defaultdict
from datetime import date, timedelta
import json
from math import sqrt
from pathlib import Path
from random import Random
from urllib.request import Request, urlopen

FEED = "https://goelaarav.dpdns.org/github/data"
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "skyline.svg"


def weekly_counts(feed):
    # The worker can fall back to a partial push history or an empty year.
    # Never overwrite the last chart with either of those responses.
    if feed["user"] != "coderaarav12" or feed["source"] not in {"graphql", "contributions-api"}:
        raise ValueError("Full contribution feed unavailable")
    days = [(date.fromisoformat(d["date"]), d["count"]) for d in feed["days"]
            if d["count"] is not None][-365:]
    if len(days) != 365:
        raise ValueError("Expected a year of daily counts")
    weeks = defaultdict(int)
    for i, (day, count) in enumerate(days):
        if day != days[0][0] + timedelta(days=i) or type(count) is not int or count < 0:
            raise ValueError(f"Invalid contribution data on {day}")
        sunday = day - timedelta(days=day.isoweekday() % 7)
        weeks[sunday] += count
    return days[0][0], days[-1][0], weeks


def render(feed):
    start, end, weeks = weekly_counts(feed)
    total = sum(weeks.values())
    period = f"{start:%d %b %Y} – {end:%d %b %Y}"
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 270" width="1060" height="270">
<title>{total:,} contributions · {period}</title>
<desc>Each building represents one week, oldest on the left. Taller buildings mean more contributions.</desc>
<defs>
  <linearGradient id="sky" x2="0" y2="1">
    <stop stop-color="#141039"/><stop offset=".4" stop-color="#413785"/>
    <stop offset=".75" stop-color="#b862aa"/><stop offset="1" stop-color="#ff9768"/>
  </linearGradient>
  <linearGradient id="sea" x2="0" y2="1">
    <stop stop-color="#67428a"/><stop offset="1" stop-color="#1a1643"/>
  </linearGradient>
</defs>
<style>
  text {{ font-family: ui-monospace, Consolas, monospace }}
  @media (prefers-reduced-motion: no-preference) {{
    .glint {{ animation: shine 4s steps(4) infinite alternate }}
    .slow {{ animation-delay:-3s; animation-duration:6s }}
    @keyframes shine {{ from {{ opacity:.35 }} to {{ opacity:1 }} }}
  }}
</style>
<g shape-rendering="crispEdges">
<path fill="url(#sky)" d="M0 0H1060V216H0Z"/>
<path fill="url(#sea)" d="M0 216H1060V270H0Z"/>"""]

    # Batch rectangles by colour so even a busy year stays small.
    paths = defaultdict(list)

    def pixel(x, y, w, h, color):
        paths[color].append(f"M{x} {y}h{w}v{h}h-{w}Z")

    def layer(css=""):
        svg.append(f'<g class="{css}">')
        for color, pieces in paths.items():
            svg.append(f'<path fill="{color}" d="{"".join(pieces)}"/>')
        paths.clear()
        svg.append("</g>")

    rng = Random(12)
    for _ in range(115):
        x, y = rng.randrange(1060), rng.randrange(8, 155)
        if x > 400 or y > 90:
            pixel(x, y, 2, 2, rng.choice(["#847dc5", "#b295d8", "#ffd9ad"]))
    for x, y in [(465, 36), (741, 75), (909, 32), (342, 111), (94, 132), (1016, 104)]:
        pixel(x - 5, y, 12, 2, "#fff6c9")
        pixel(x, y - 5, 2, 12, "#fff6c9")
    layer("glint")
    svg.append('<path fill="#ffedb4" d="M986 26h-12v4h-8v6h-6v10h-4v16h4v8h6v6h8v4h18v-4h8v-6h4v-6h-6v4h-16v-4h-6v-6h-4V42h4v-8h6v-4h4Z"/>')

    # Distant clouds, a low shoreline and broken reflections.
    for _ in range(24):
        x, y = rng.randrange(-80, 1060), rng.randrange(115, 190, 4)
        width = rng.randrange(50, 156)
        pixel(x, y, width, 3, "#f78caf")
        pixel(x + 27, y - 4, width // 3, 4, "#f78caf")
    layer()
    for x in range(0, 1060, 8):
        y = rng.randrange(183, 211, 3)
        pixel(x, y, 8, 216 - y, "#784681")
    for _ in range(180):
        pixel(rng.randrange(1060), rng.randrange(220, 270, 3), rng.randrange(3, 22), 2, "#895198")
    layer()

    peak = max(weeks.values()) or 1
    for i, (week, count) in enumerate(weeks.items()):
        x = i * 20
        # A square-root scale keeps quiet weeks visible beside large spikes.
        floors = max(1, round(13 * sqrt(count / peak))) if count else 0
        y = 202 - floors * 8
        rng.seed(week.toordinal())
        pixel(x, y, 20, 216 - y, "#171334")
        pixel(x, y, 4, 216 - y, "#38275e")
        pixel(x, y, 20, 2, "#ffab95" if count else "#503672")
        if count:
            pixel(x + 4, y - 5, rng.choice([6, 12]), 5, "#261c4a")
            if floors >= 8:
                pixel(x + 8, y - 16, 2, 12, "#241941")
                pixel(x + 7, y - 18, 4, 4, "#ff8c89")
            for row in range(floors + 1):
                for col in (6, 12):
                    color = rng.choice(["#ffbe77", "#ffede3", "#ffa7a2", "#605095", "#372855"])
                    pixel(x + col, y + 6 + row * 8, 4, 4, color)
        svg.append(f'<g><title>Week of {week:%d %b %Y} · {count}</title>')
        layer()
        svg.append("</g>")

    for i, count in enumerate(weeks.values()):
        if count:
            for j in range(1 + round(9 * sqrt(count / peak))):
                pixel(i * 20 + rng.randrange(9), 219 + j * 5, rng.randrange(4, 14), 2,
                      rng.choice(["#fc967e", "#dd7da5", "#ffcc91"]))
    layer("glint slow")
    svg.append(f"""</g>
<text x="30" y="50" fill="#fff5dc" font-size="32" font-weight="bold">{total:,} contributions</text>
<text x="30" y="80" fill="#ebd6ff" font-size="19">{period}</text>
</svg>""")
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    request = Request(FEED, headers={"User-Agent": "coderaarav12-profile/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=20) as response:
        chart = render(json.load(response))
    OUTPUT.write_text(chart, encoding="utf-8", newline="\n")

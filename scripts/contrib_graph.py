"""Render the GitHub contribution calendar as red-scale SVGs (light and dark), Amir Latex at work over it."""

import datetime as dt
import json
import os
import sys
import urllib.request

from scene import STILL, THEMES, amir

USER = os.environ.get("GH_USER", "louzinio")
OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else "assets"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount weekday } }
      }
    }
  }
}
"""

SANS = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

CELL, GAP = 16, 4
STEP = CELL + GAP
LEFT, TOP = 96, 126
WIDTH, HEIGHT = 1200, 334


def fetch():
    token = os.environ["GITHUB_TOKEN"]
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        data = json.load(resp)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def level(count, peak):
    if count == 0:
        return 0
    ratio = count / peak
    return 1 if ratio <= 0.25 else 2 if ratio <= 0.5 else 3 if ratio <= 0.75 else 4


def render(cal, theme):
    t = THEMES[theme]
    weeks = cal["weeks"]
    peak = max(d["contributionCount"] for w in weeks for d in w["contributionDays"]) or 1
    total = cal["totalContributions"]

    cells, months = [], []
    last_month = None
    for wi, week in enumerate(weeks):
        x = LEFT + wi * STEP
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month and wi < len(weeks) - 2:
            if months and wi - last_label < 3:  # a month with too few weeks for its name
                months.pop()
            last_label = wi
            months.append(f'<text x="{x}" y="{TOP - 10}">{first.strftime("%b")}</text>')
            last_month = first.month
        for day in week["contributionDays"]:
            y = TOP + day["weekday"] * STEP
            n = day["contributionCount"]
            label = f'{n} contribution{"" if n == 1 else "s"} on {day["date"]}'
            cells.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" '
                         f'fill="{t["levels"][level(n, peak)]}"><title>{label}</title></rect>')

    days = "".join(f'<text x="{LEFT - 12}" y="{TOP + i * STEP + 12}" text-anchor="end">{d}</text>'
                   for i, d in [(1, "Mon"), (3, "Wed"), (5, "Fri")])
    legend_x = LEFT + 53 * STEP - 5 * STEP - GAP
    legend_y = TOP + 7 * STEP + 22
    legend = "".join(f'<rect x="{legend_x + i * STEP}" y="{legend_y}" width="{CELL}" height="{CELL}" fill="{c}"/>'
                     for i, c in enumerate(t["levels"]))
    cat, css = amir("carpenter", theme, 1.5)
    updated = dt.date.today().isoformat()

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{total} contributions in the last year">
  <style>{css}{STILL}</style>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" fill="{t["space"]}" stroke="{t["line"]}"/>
  <rect x="{LEFT}" y="46" width="3" height="20" fill="{t["accent"]}"/>
  <text x="{LEFT + 14}" y="63" font-family="{SANS}" font-size="20" fill="{t["text"]}"><tspan font-weight="600">{total}</tspan> contributions in the last year</text>
  <g font-family="{MONO}" font-size="11" fill="{t["dim"]}">
    {"".join(months)}
    {days}
    <text x="{legend_x - 10}" y="{legend_y + 12}" text-anchor="end">Less</text>
    <text x="{legend_x + 5 * STEP + 6}" y="{legend_y + 12}">More</text>
    <text x="{LEFT}" y="{legend_y + 12}">updated {updated}</text>
  </g>
  {"".join(cells)}
  {legend}
  <g transform="translate({LEFT + 53 * STEP - 110} {TOP - 24})">{cat}</g>
</svg>
'''


def main():
    cal = fetch()
    for name in THEMES:
        with open(os.path.join(OUT_DIR, f"contrib-{name}.svg"), "w", encoding="utf-8") as f:
            f.write(render(cal, name))
    print(f"{cal['totalContributions']} contributions")


if __name__ == "__main__":
    main()

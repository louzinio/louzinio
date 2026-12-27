"""What the README's drawings share: colours, pixel sprites, stars and outlined text.

A drawing is shown through <img>, so it can load nothing: sprites go in as data URIs and text as outlines.
The sprites in scripts/art are sheets of frames, played with CSS steps(); they stand still under reduced motion.
"""

import base64
import json
import math
import os
import random

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art")

THEMES = {
    "dark": dict(space="#0c0f14", line="#2c333b", rule="#434c56", text="#e6e9ed", dim="#a9b2bc", faint="#8a94a0",
                 accent="#ff5a5f", gold="#ffc83d", ok="#5fb3d9",
                 stars=("#4a5566", "#e6ecf5", "#8fc1ee", "#f2b98a"),
                 gnss=dict(G="#5fb3d9", E="#b08fd6", R="#8e96d8", C="#e08391", J="#4fbfb0", I="#d4a35a", S="#94a3b8"),
                 levels=("#1a1f26", "#4a1216", "#7f1d24", "#c22a33", "#ff5a5f")),
    "light": dict(space="#dfe9f2", line="#c3d0dc", rule="#a3b4c4", text="#14181d", dim="#3f4954", faint="#55606c",
                  accent="#c01f2b", gold="#8a5a00", ok="#0b6a9c",
                  stars=("#93a9bf", "#ffffff", "#5b86b0", "#c99a62"),
                  gnss=dict(G="#0b6a9c", E="#7c4dbd", R="#4b52b8", C="#c2364f", J="#0f8a7e", I="#94610a", S="#64748b"),
                  levels=("#cddae6", "#f5b5b9", "#ee7c84", "#d63a45", "#94131d")),
}
INK, WHITE, GOLD = "#10141c", "#f7fafc", "#ffc83d"
STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def mix(a, b, k):
    """k of colour a, the rest b."""
    pa, pb = ([int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in (a, b))
    return "#" + "".join(f"{round(x * k + y * (1 - k)):02x}" for x, y in zip(pa, pb))


def marks():
    with open(os.path.join(ART, "marks.json"), encoding="utf-8") as fh:
        return json.load(fh)


def pixels(rows, paint):
    """Rows of letters as one path per colour, a unit to the pixel, its middle at 0, 0."""
    w, h, by = max(map(len, rows)), len(rows), {}
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            n = 1
            while x + n < len(row) and row[x + n] == row[x]:
                n += 1
            if row[x] != ".":
                by.setdefault(paint[row[x]], []).append(f"M{x} {y}h{n}v1h-{n}z")
            x += n
    paths = "".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in by.items())
    return f'<g transform="translate({-w / 2:g} {-h / 2:g})" shape-rendering="crispEdges">{paths}</g>'


def satellite(colour):
    return pixels(marks()["satellite"], {"k": INK, "w": WHITE, "s": mix(WHITE, INK, 0.72), "g": GOLD, "c": colour,
                                         "e": mix(colour, WHITE, 0.55)})


def sprite(file, name, size, cols, rows, seconds, cell, feet=False):
    """A sheet of frames as (markup, css): its middle at 0, 0 (or, with `feet`, the middle of its lower edge),
    once through in `seconds`.

    Two steps() inside each other, along the row and down the rows, so no picture is thousands of pixels wide."""
    with open(os.path.join(ART, file + ".png"), "rb") as fh:
        data = base64.b64encode(fh.read()).decode()
    (fw, fh) = size
    w, h = fw * cols, fh * rows
    css = (f"@keyframes {name}x{{to{{transform:translateX(-{w}px)}}}}@keyframes {name}y{{to{{transform:translateY(-{h}px)}}}}"
           f".{name}x{{animation:{name}x {seconds / rows:g}s steps({cols}) infinite}}"
           f".{name}y{{animation:{name}y {seconds:g}s steps({rows}) infinite}}")
    body = (f'<g transform="scale({cell:g}) translate({-fw / 2:g} {-fh if feet else -fh / 2:g})"><clipPath id="{name}c"><rect width="{fw}" height="{fh}"/></clipPath>'
            f'<g clip-path="url(#{name}c)"><g class="{name}y"><g class="{name}x">'
            f'<image width="{w}" height="{h}" style="image-rendering:pixelated" href="data:image/png;base64,{data}"/></g></g></g></g>')
    return body, css


def stars(t, w, h, n, seed, clear=()):
    """Pixel stars, some of them crosses; none inside the boxes (x0, y0, x1, y1) of `clear`."""
    rnd, by = random.Random(seed), {}
    while n > 0:
        x, y, k = rnd.randrange(10, w - 10, 2), rnd.randrange(10, h - 10, 2), rnd.random()
        if any(a <= x <= c and b <= y <= d for a, b, c, d in clear):
            continue
        n -= 1
        far, near, cool, warm = t["stars"]
        colour = far if k < 0.55 else near if k < 0.8 else cool if k < 0.92 else warm
        d = f"M{x} {y}h2v2h-2z"
        if k > 0.76 and rnd.random() < 0.5:
            d += f"M{x - 2} {y}h6v2h-6zM{x} {y - 2}h2v6h-2z"
        by[colour] = by.get(colour, "") + d
    return '<g shape-rendering="crispEdges">' + "".join(f'<path fill="{c}" d="{d}"/>' for c, d in by.items()) + "</g>"


# Amir Latex as the desktop-pet skill draws him (github.com/louzinio/desktop-pet-skill), an act of one costume a sheet:
# the size of a frame, and how many of them, ten a second
CAST = {"detective": ((108, 70), 40), "carpenter": ((148, 82), 50), "umbrella": ((168, 120), 50), "wardrobe": ((156, 98), 180)}


def amir(role, theme, cell):
    """Him in a role, his feet at 0, 0. In the dark he has a light line round him, or his fur would be lost."""
    size, frames = CAST[role]
    return sprite(f"{role}-{theme}", role, size, 10, frames // 10, frames / 10, cell, feet=True)


class Type:
    """A face at a weight; text comes out as path data. Needs fonttools and brotli."""

    def __init__(self, file, weight):
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import instantiateVariableFont
        self.font = instantiateVariableFont(TTFont(os.path.join(ART, "fonts", file)), {"wght": weight})
        self.glyphs, self.cmap = self.font.getGlyphSet(), self.font.getBestCmap()
        self.upem = self.font["head"].unitsPerEm

    def width(self, text, size, track=0.0):
        return sum(self.glyphs[self.cmap[ord(c)]].width * size / self.upem + track * size for c in text)

    def draw(self, text, x, y, size, fill, track=0.0, anchor="start", extra=""):
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
        x -= {"start": 0, "middle": 0.5, "end": 1}[anchor] * self.width(text, size, track)
        k, d = size / self.upem, []
        for ch in text:
            g = self.glyphs[self.cmap[ord(ch)]]
            pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
            g.draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
            d.append(pen.getCommands())
            x += g.width * k + track * size
        return f'<path fill="{fill}"{extra} d="{"".join(d)}"/>'


def card(t, w, h, label, css, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
            f'<style>{css}{STILL}</style><clipPath id="card"><rect width="{w}" height="{h}" rx="12"/></clipPath>'
            f'<g clip-path="url(#card)"><rect width="{w}" height="{h}" fill="{t["space"]}"/>{body}</g>'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="{t["line"]}"/></svg>\n')


def polar(cx, cy, r, azimuth):
    a = math.radians(azimuth)
    return cx + r * math.sin(a), cy - r * math.cos(a)

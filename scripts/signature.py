"""Draw the README's last picture, a 12 s loop in pixel art.  pip install pillow numpy; python scripts/signature.py assets

The matrix rain is the jamming: red noise that comes down everywhere. A small antenna on the ground opens a dome against
it, the noise breaks on the dome, and in the quiet under it the signature is read out of the noise, letter by letter.
Then the dome gives way and it all starts again.
"""

import math
import os
import random
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw

from scene import THEMES, mix

OUT = sys.argv[1] if len(sys.argv) > 1 else "assets"
COLS, ROWS, CELL = 300, 104, 4
FPS, LOOP = 12, 12
MID, GROUND = 150, 92           # the antenna's column, and the row it stands on
DOME = (112, 74)                # half its width, and its height
OPEN, READ, SHUT = (1.2, 2.2), (1.9, 3.6), (10.7, 11.5)

KANA = ["##### ....# ..##. ..#.. .#...", ".#... ##### .#..# .#..# #..#.", "..#.. ##### ..#.. ##### ..#..", ".#### .#..# #...# ...#. .##..",
        ".#... .#### #..#. ...#. ..#..", "##### ....# ....# ....# #####", ".#.#. ##### .#.#. ...#. ..#..", "##... ....# ##..# ...#. ###..",
        "##### ....# ...#. ..#.# ##..#", ".#... ##### .#..# .#... ..###", "#...# #...# .#..# ...#. .##..", "..### ##.#. ##### ...#. .##..",
        "#.#.# #.#.# ....# ...#. .##..", ".###. ..... ##### ..#.. .#...", "..#.. ##### #...# ...#. .##..", "##### ..#.. ..#.. ..#.. #####",
        ".###. #...# #...# #...# .###.", "..#.. .##.. ..#.. ..#.. .###.", "#### ...#. .###. ....# ####.", "##### #.... ####. ....# ####."]
KANA = [[r.ljust(5, ".") for r in g.split()] for g in KANA]
STEP_X, STEP_Y, TAIL = 7, 7, 8

BIG = {"L": "##... ##... ##... ##... ##... ##... #####", "O": ".####. ##..## ##..## ##..## ##..## ##..## .####.",
       "U": "##..## ##..## ##..## ##..## ##..## ##..## .####.", "Z": "###### ....## ...##. ..##.. .##... ##.... ######",
       "I": "## ## ## ## ## ## ##", "N": "##...## ###..## ####.## ##.#### ##..### ##...## ##...##"}
SMALL = {"a": "..... ..... .###. ....# .#### #...# .#### ..... .....", "b": "#.... #.... ####. #...# #...# #...# ####. ..... .....",
         "d": "....# ....# .#### #...# #...# #...# .#### ..... .....", "e": "..... ..... .###. #...# ##### #.... .###. ..... .....",
         "i": "# . # # # # # . .", "l": "#. #. #. #. #. #. .# .. ..", "m": "..... ..... ##.#. #.#.# #.#.# #.#.# #.#.# ..... .....",
         "n": "..... ..... ####. #...# #...# #...# #...# ..... .....", "o": "..... ..... .###. #...# #...# #...# .###. ..... .....",
         "y": "..... ..... #...# #...# #...# .#### ....# ....# .###.", " ": "... ... ... ... ... ... ... ... ..."}
ANTENNA = ["..#.#.#..", ".#######.", "..#####..", "....#....", "....#....", "...###...", "..#.#.#..", ".#..#..#."]

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
DITHER = np.tile(BAYER, (ROWS // 4 + 1, COLS // 4 + 1))[:ROWS, :COLS]
YY, XX = np.mgrid[0:ROWS, 0:COLS]


def part(t, span):
    return max(0.0, min(1.0, (t - span[0]) / (span[1] - span[0])))


def ease(k):
    return 1 - (1 - k) ** 3


def palette(theme):
    t, dark = THEMES[theme], theme == "dark"
    space, red = t["space"], t["accent"]
    return {
        "sky": [mix(red, space, k) for k in ((0.26, 0.17, 0.09, 0) if dark else (0.34, 0.22, 0.11, 0))],
        "rain": ["#ffe9e6" if dark else "#7a0f18", red, mix(red, space, 0.62), mix(red, space, 0.36), mix(red, space, 0.2)],
        "earth": [mix("#10141c", space, 0.5), "#1a212b", "#2a3440"] if dark else ["#8fa3b5", "#a5b7c7", "#bccbd8"],
        "quiet": [mix(t["ok"], space, k) for k in (0, 0.05, 0.12, 0.2)],
        "dome": [mix(t["ok"], space, 0.5), t["ok"], "#eafaff" if dark else "#043a57"],
        "name": ["#ffffff", "#dfe7f0", "#9db0c4"] if dark else ["#35516b", "#1b3247", "#0e2031"],
        "small": t["text"], "read": t["ok"], "star": t["stars"][0], "metal": ["#f7fafc", "#8fa0b5"] if dark else ["#1b3247", "#4d6478"],
    }


def words(rnd):
    """Every letter: its cells, when it is read, and whether it is large."""
    out, order = [], []
    for text, top, chip, font in (("made by", 33, 1, SMALL), ("LOUZINIO", 48, 2, BIG), ("el nino", 69, 1, SMALL)):
        rows = [font[c].split() for c in text]
        x = MID - (sum(len(r[0]) + 1 for r in rows) - 1) * chip // 2
        for r in rows:
            cells = [(x + i * chip + u, top + j * chip + v) for j, row in enumerate(r) for i, c in enumerate(row) if c == "#" for u in range(chip) for v in range(chip)]
            if cells:
                order.append(READ[0] + 0.25 + rnd.random() * (READ[1] - READ[0] - 0.25))
                out.append((cells, order[-1], chip, (x, top, len(r[0]) * chip, len(r) * chip)))
            x += (len(r[0]) + 1) * chip
    return out


def frames(theme):
    rnd, c = random.Random(4), palette(theme)
    tones, index = [], {}

    def tone(name, i=0):
        if (name, i) not in index:
            v = c[name]
            tones.append(v if isinstance(v, str) else v[i])
            index[name, i] = len(tones) - 1
        return index[name, i]

    # what stands still: a red sky, thinner towards the ground, and two ridges
    still = np.zeros((ROWS, COLS), np.uint8)
    band = np.clip(np.floor(YY / GROUND * 3.4 + DITHER), 0, 3).astype(int)
    still[:] = np.array([tone("sky", i) for i in range(4)], np.uint8)[band]
    for _ in range(46):
        still[rnd.randrange(4, 74), rnd.randrange(COLS)] = tone("star")
    earth = np.array([tone("earth", i) for i in range(3)], np.uint8)
    away = np.clip((np.abs(np.arange(COLS) - MID) - 70) / 80, 0, 1)
    for lift, f, p, lit in ((15, 0.05, 0.4, 0.2), (8, 0.083, 2.0, 1.0)):
        crest = GROUND - np.round(away * lift * (0.75 + 0.45 * np.sin(np.arange(COLS) * f + p))).astype(int)
        below = YY >= crest
        shade = np.clip(np.floor(lit + 0.7 - (YY - crest) * 0.09 + DITHER), 0, 2).astype(int)
        still[below] = earth[shade][below]
    solid = YY >= crest  # the near ridge hides the rain

    drops = []
    for x in range(1, COLS - 4, STEP_X):
        glyphs, turns = [rnd.randrange(len(KANA)) for _ in range(40)], rnd.choice((3, 4, 4, 5))
        at = rnd.random()
        drops += [(x, glyphs, turns, at), (x, glyphs, turns, at + 0.42 + rnd.random() * 0.16)]
    letters = words(rnd)
    span = ROWS // STEP_Y + TAIL + 2

    for n in range(LOOP * FPS):
        t = n / FPS
        out = still.copy()
        size = ease(part(t, OPEN)) * (1 - part(t, SHUT) ** 2)
        a, h = DOME[0] * size, DOME[1] * size
        dist = np.hypot((XX - MID) / max(a, 0.1), (YY - GROUND) / max(h, 0.1))
        inside = (dist < 1) & (YY < GROUND) if size > 0.02 else np.zeros_like(solid)
        if size > 0.02:
            glow = np.clip(np.floor((dist - 0.45) * 4.6 + DITHER), 0, 3).astype(int)
            quiet = np.array([tone("quiet", i) for i in range(4)], np.uint8)[glow]
            out = np.where(inside & ~solid, quiet, out)

        # the rain, on its own grid; what would fall into the dome breaks on it
        hits = []
        for x, glyphs, turns, at in drops:
            head = int(((t / LOOP * turns + at) % 1) * span)
            for k in range(TAIL):
                row = head - k
                y = row * STEP_Y - 2
                if row < 0 or y >= GROUND:
                    continue
                shade = tone("rain", 0 if k == 0 else 1 if k < 3 else 2 if k < 5 else 3 if k < 7 else 4)
                for j, line in enumerate(KANA[(glyphs[row % 40] + (n // 5 if k == 0 else 0)) % len(KANA)]):
                    for i, ch in enumerate(line):
                        if ch == "#" and 0 <= y + j < ROWS and x + i < COLS and not solid[y + j, x + i]:
                            if not inside[y + j, x + i]:
                                out[y + j, x + i] = shade
            if size > 0.5 and abs(x + 2 - MID) < a - 2:
                top = GROUND - h * math.sqrt(1 - ((x + 2 - MID) / a) ** 2)
                late = head * STEP_Y + 3 - top
                if 0 <= late < 3 * STEP_Y:
                    hits.append((x + 2, top, late / STEP_Y))

        if size > 0.02:
            # the dome's own line: one pixel, dashed on its way round, bright where it is hit
            edge = inside & ~(np.roll(inside, 1, 0) & np.roll(inside, 1, 1) & np.roll(inside, -1, 1)) & ~solid
            force = np.zeros(COLS)
            for x, top, late in hits:
                force = np.maximum(force, (1 - late / 3) * np.clip(1.6 - np.abs(np.arange(COLS) - x) / 6, 0, 1))
            level = np.where(force > 0.55, 2, np.where((XX + YY + n) % 8 < 6, 1, 0))
            out = np.where(edge, np.array([tone("dome", i) for i in range(3)], np.uint8)[level], out)
            for x, top, late in hits:  # sparks, thrown up and out
                away_ = 1 if x > MID else -1
                for s in range(4):
                    spread = (s - 1.2) * 2.2
                    px, py = round(x + (spread + away_ * 2) * (0.6 + late)), round(top - 2 - (3 + s % 2 * 2) * math.sin(min(1, (late + 0.4) / 3) * math.pi))
                    if 0 <= px < COLS and 0 <= py < ROWS and not inside[py, px] and not solid[py, px]:
                        out[py, px] = tone("rain", 0 if late < 1 else 1)

        # the signature: each letter a sign that changes until it is read
        for cells, when, chip, (x, y, w, tall) in letters:
            gone = part(t, (SHUT[0] - 0.5, SHUT[0] + 0.3))
            if t < when - 0.5 or gone >= 1:
                continue
            if t < when:
                g = KANA[(n * 7 + x) % len(KANA)]
                k = 2 if chip == 2 else 1
                cells = [(x + i * k + u, y + (2 if chip == 1 else 1) + j * k + v) for j, line in enumerate(g) for i, ch in enumerate(line) if ch == "#" for u in range(k) for v in range(k)]
            for px, py in cells:
                if DITHER[py, px] < gone or not inside[py, px]:
                    continue
                if t < when:
                    out[py, px] = tone("read")
                elif chip == 1:
                    out[py, px] = tone("small")
                else:
                    down = (py - y) / tall
                    out[py, px] = tone("name", 0 if t < when + 0.1 or py - y < 2 else 2 if down * 1.4 - 0.5 > DITHER[py, px] else 1)

        # the antenna, and a light on it that beats once a second
        for j, line in enumerate(ANTENNA):
            for i, ch in enumerate(line):
                if ch == "#":
                    out[GROUND - len(ANTENNA) + j + 1, MID - 4 + i] = tone("metal", 0 if j < 3 else 1)
        if n % 12 < 2 and 0 < size:
            out[GROUND - 9, MID] = tone("dome", 2)
        yield out
    yield [int(v[i:i + 2], 16) for v in tones for i in (1, 3, 5)]


def draw(theme):
    *grids, colours = frames(theme)
    size = (COLS * CELL, ROWS * CELL)
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), 12, fill=255)
    film = []
    for grid in grids:
        im = Image.fromarray(grid, "P")
        im.putpalette(colours)
        im = im.resize(size, Image.Resampling.NEAREST).convert("RGBA")
        im.putalpha(mask)
        film.append(im)
    path = os.path.join(OUT, f"signature-{theme}.webp")
    film[0].save(path, save_all=True, append_images=film[1:], duration=round(1000 / FPS), loop=0, lossless=True, quality=60, method=3)
    return f"{path} {os.path.getsize(path) // 1024} KB"


if __name__ == "__main__":
    with Pool(2) as pool:
        print(*pool.map(draw, THEMES), sep="\n")

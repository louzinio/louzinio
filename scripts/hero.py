"""Draw the README's header and project cards.  pip install fonttools brotli; python scripts/hero.py assets

The header tells one story every 24 s: the sky is tracked, a jammer takes out the satellites in its sector, time is held
on the local clock, a null is steered at the jammer and the fix comes back. Meanwhile the Earth turns, the satellites go
round and Amir Latex, the astronaut cat, passes behind it all.
"""

import math
import os
import random
import sys

from scene import THEMES, Type, card, marks, mix, pixels, polar, satellite, sprite, stars

OUT = sys.argv[1] if len(sys.argv) > 1 else "assets"

W, H = 1280, 460
CX, CY, CELL, RADIUS = 905, 230, 5, 132
RINGS = (172, 212)
STORY = 24                      # s, one time through the story
LAP = 4 * STORY                 # s, the satellites once round
JAM, HOLD, NULL, CLEAR = 8, 11, 16, 21
SECTOR, HALF = 128, 25          # where the jammer is, and half its width, degrees
NEAR, FAR = 146, 238            # how far out its sector goes
FLEET = [("G", 0, 0), ("E", 72, 0), ("R", 144, 0), ("C", 216, 0), ("G", 288, 0),
         ("J", 30, 1), ("S", 102, 1), ("E", 174, 1), ("I", 246, 1), ("G", 318, 1)]
PHASES = [("TRACKING", "Position and time from the sky", "ok", 0, JAM), ("JAMMED", "Satellites lost in the sector", "accent", JAM, HOLD),
          ("HOLDOVER", "Time held on the local clock", "gold", HOLD, NULL), ("NULL STEERED", "Jammer cut out, fix is back", "ok", NULL, STORY)]

pixel, sans, strong = Type("pixelify-sans-latin-wght-normal.woff2", 560), Type("inter-latin-wght-normal.woff2", 440), Type("inter-latin-wght-normal.woff2", 600)


def shown(name, spans, length):
    """CSS for something seen only between these times."""
    on = "".join(f"{a / length * 100:.3f}%{{opacity:1}}{b / length * 100:.3f}%{{opacity:0}}" for a, b in spans)
    return f"@keyframes {name}{{0%{{opacity:0}}{on}100%{{opacity:0}}}}.{name}{{opacity:0;animation:{name} {length}s step-end infinite}}"


def lost(start):
    """When a satellite that starts at this azimuth is jammed, over a lap."""
    step, spans = 0.25, []
    for i in range(int(LAP / step)):
        s = i * step
        off = (start + 360 * s / LAP - SECTOR + 180) % 360 - 180
        if abs(off) < HALF and JAM + 0.5 <= s % STORY < NULL + 0.75:
            if spans and spans[-1][1] == s:
                spans[-1][1] = s + step
            else:
                spans.append([s, s + step])
    return spans


def sky(t):
    """The rings, the jammed sector and the satellites."""
    css, o = "", []
    for r in RINGS:
        o.append(f'<circle cx="{CX}" cy="{CY}" r="{r}" fill="none" stroke="{t["rule"]}"/>')
    ticks = "".join("M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*polar(CX, CY, RINGS[0], a), *polar(CX, CY, RINGS[0] - (10 if a % 30 == 0 else 5), a))
                    for a in range(0, 360, 5))
    o.append(f'<path d="{ticks}" stroke="{t["rule"]}"/>')

    # the jamming: a sector of pixels, thinner with distance, that flickers between two draws of the same noise
    rnd = random.Random(7)
    for k in (0, 1):
        d = ""
        for x in range(CX - 270, CX + 270, 5):
            for y in range(CY - 225, CY + 230, 5):
                r, a = math.hypot(x - CX, y - CY), math.degrees(math.atan2(x - CX, CY - y))
                if NEAR < r < FAR and abs((a - SECTOR + 180) % 360 - 180) < HALF and rnd.random() < 0.62 - 0.5 * (r - NEAR) / (FAR - NEAR):
                    d += f"M{x} {y}h5v5h-5z"
        o.append(f'<g class="jam"><path class="n{k}" fill="{t["accent"]}" fill-opacity="0.6" shape-rendering="crispEdges" d="{d}"/></g>')
    css += shown("jam", [(JAM, NULL)], STORY)
    css += "@keyframes n{0%{opacity:1}50%{opacity:0}}.n0,.n1{animation:n .5s step-end infinite}.n1{animation-delay:-.25s}"
    # the null: the same sector, fenced off
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = (polar(CX, CY, r, SECTOR + s * HALF) for r, s in ((NEAR, -1), (FAR, -1), (FAR, 1), (NEAR, 1)))
    o.append(f'<path class="null" fill="none" stroke="{t["ok"]}" stroke-width="2" stroke-dasharray="5 5" '
             f'd="M{ax:.1f} {ay:.1f}L{bx:.1f} {by:.1f}A{FAR} {FAR} 0 0 1 {cx:.1f} {cy:.1f}L{dx:.1f} {dy:.1f}A{NEAR} {NEAR} 0 0 0 {ax:.1f} {ay:.1f}Z"/>')
    css += shown("null", [(NULL, CLEAR)], STORY)

    # turned with the ring and turned back, so they stay upright
    css += (f"@keyframes lap{{to{{transform:rotate(360deg)}}}}.lap{{animation:lap {LAP}s linear infinite}}.up{{animation:lap {LAP}s linear infinite reverse}}")
    for i, (system, az, ring) in enumerate(FLEET):
        x, y = polar(0, 0, RINGS[ring], az)
        o.append(f'<g transform="translate({CX} {CY})"><g class="lap"><g transform="translate({x:.1f} {y:.1f})"><g class="up"><g transform="scale(3)">'
                 f'{satellite(t["gnss"][system])}<g class="s{i}">{pixels(marks()["satellite"], dict.fromkeys("kwsgce", t["accent"]))}</g></g></g></g></g></g>')
        css += shown(f"s{i}", lost(az), LAP) if lost(az) else f".s{i}{{opacity:0}}"
    # the jammer itself, on the ground
    jx, jy = polar(CX, CY, RADIUS - 4, SECTOR)
    o_top = (f'<g class="jam"><g transform="translate({jx:.0f} {jy:.0f}) scale(4)">'
             + pixels(["...k...", "..krk..", "..krk..", ".krrrk.", ".krrrk.", "krrrrrk", "kkkkkkk"], {"k": "#10141c", "r": "#ff5a5f"}) + "</g></g>")
    return o, o_top, css


def traces(t, x, y, w):
    """24 s of two signals running into the present: GNSS, which the jammer buries, and the clock, which misses nothing."""
    rnd, per = random.Random(3), w / STORY
    css = f"@keyframes run{{to{{transform:translateX(-{w}px)}}}}.run{{animation:run {STORY}s linear infinite}}"
    gnss, noise, pps = "", "", ""
    # what is drawn at u is written at the right edge at second u / per
    for lap in (0, 1):
        for i in range(w // 4):
            s = i * 4 / per
            px = lap * w + i * 4
            if JAM <= s < NULL:
                h = rnd.randrange(4, 34, 4)
                noise += f"M{px} {30 - h / 2:g}h3v{h}h-3z"
            else:
                bit = 18 if int(s * 1.5 + 0.01) % 2 else 38
                gnss += f"M{px} {bit}h4v3h-4z"
        for s in range(STORY):
            pps += f"M{lap * w + s * per:g} 56h3v24h-3z"
        pps += f"M{lap * w} 80h{w}v2h-{w}z"
    o = [f'<g transform="translate({x} {y})"><clipPath id="win"><rect y="8" width="{w}" height="80"/></clipPath><g clip-path="url(#win)"><g class="run" shape-rendering="crispEdges">'
         f'<path fill="{t["ok"]}" d="{gnss}"/><path fill="{t["accent"]}" d="{noise}"/><path fill="{t["text"]}" d="{pps}"/></g></g></g>']
    o.append(strong.draw("GNSS", x + w + 14, y + 36, 15, t["dim"]))
    o.append(strong.draw("1PPS", x + w + 14, y + 76, 15, t["dim"]))
    return o, css


def hero(theme):
    t = THEMES[theme]
    m = marks()
    o = [stars(t, W, H, 150, 11, [(CX - 160, CY - 160, CX + 160, CY + 160), (50, 60, 600, 420)])]
    o.append(f'<g transform="translate(1212 72) scale(4)">{pixels(m["moon"], m["colours"])}</g>')
    o.append(f'<g transform="translate(655 388) scale(3)">{pixels(m["planet"], m["colours"])}</g>')
    back, jammer, css = sky(t)
    o += back

    # Amir: his path round the globe, behind it, once every 48 s
    astronaut, more = sprite("amir-float", "a", (51, 51), 12, 8, 12, 1)
    css += more + "@keyframes orbit{"
    n = len(m["place"]) - 1
    turn, last = 0, None
    for i, p in enumerate(m["place"]):
        if last is not None and p["turn"] - last < -180:
            turn += 360
        last = p["turn"]
        css += (f'{i / n * 100:.2f}%{{transform:translate({CX + p["x"] * RADIUS * 1.1:.1f}px,{CY + p["y"] * RADIUS * 1.1:.1f}px) '
                f'rotate({p["turn"] + turn:.1f}deg) scale({p["size"] * RADIUS * 1.32 / 51:.3f})}}')
    first = m["place"][0]
    css += (f'}}.orbit{{animation:orbit 48s linear infinite;transform:translate({CX + first["x"] * RADIUS * 1.1:.1f}px,{CY + first["y"] * RADIUS * 1.1:.1f}px) '
            f'scale({first["size"] * RADIUS * 1.32 / 51:.3f})}}')
    o.append(f'<g class="orbit">{astronaut}</g>')

    globe, more = sprite("globe-" + theme, "g", (68, 68), 12, 10, 48, CELL)
    css += more
    o.append(f'<g transform="translate({CX} {CY})">{globe}</g>{jammer}')

    o.append(strong.draw("NAVIGATION AND TIME WARFARE", 64, 88, 16, t["accent"], 0.1))
    o.append(pixel.draw("Yonatan", 60, 160, 80, t["text"], -0.01))
    o.append(pixel.draw("Louzon", 60, 230, 80, t["text"], -0.01))
    o.append(sans.draw("Practical Engineer", 64, 270, 22, t["dim"]))
    for i, (name, note, colour, a, b) in enumerate(PHASES):
        o.append(f'<g class="p{i}">{pixel.draw(name, 64, 326, 26, t[colour], 0.02)}{sans.draw(note, 64 + pixel.width(name, 26, 0.02) + 14, 325, 17, t["dim"])}</g>')
        css += shown(f"p{i}", [(a, b)], STORY)
    css += "@media (prefers-reduced-motion:reduce){.p0{opacity:1}}"
    body, more = traces(t, 64, 334, 408)
    return card(t, W, H, "Yonatan Louzon, Practical Engineer, navigation and time warfare. A pixel Earth with satellites around it, a jammer, and Amir Latex the astronaut cat.",
                css + more, "".join(o + body))


def project(theme, title, lines, art):
    t = THEMES[theme]
    w, h = 620, 190
    css, body = "", [stars(t, w, h, 26, len(title), [(20, 20, 440, 170)])]
    if art == "cat":
        # the project itself, changing costumes; in the dark with a light line round him, or his fur would be lost
        s, css = sprite("wardrobe-" + theme, "w", (156, 98), 10, 18, 18, 2, feet=True)
        body.append(f'<g transform="translate(486 172)">{s}</g>')
    else:
        # a satellite, and its signal coming down
        body.append(f'<g transform="translate(524 74) scale(7)">{satellite(t["gnss"]["G"])}</g>')
        for i, r in enumerate((10, 20, 30)):
            body.append(f'<rect class="b{i}" shape-rendering="crispEdges" x="{524 - r}" y="{116 + i * 12}" width="{2 * r}" height="4" fill="{t["gold"]}"/>')
            css += f"@keyframes b{i}{{0%{{opacity:.25}}{i * 25}%{{opacity:1}}{i * 25 + 25}%{{opacity:.25}}}}.b{i}{{animation:b{i} 1.6s step-end infinite}}"
    body.append(pixel.draw(title, 32, 66, 36, t["text"]))
    body += [sans.draw(line, 34, 104 + i * 26, 18, t["dim"]) for i, line in enumerate(lines)]
    return card(t, w, h, title + ": " + " ".join(lines), css, "".join(body))


def main():
    for theme in THEMES:
        for name, svg in {
            "hero": hero(theme),
            "javad-logger": project(theme, "javad-logger", ["Everything a JAVAD receiver says,", "in one CSV. Windows and iPhone."], "satellite"),
            "desktop-pet-skill": project(theme, "desktop-pet-skill", ["A living pixel cat for any app.", "One line to add him."], "cat"),
        }.items():
            path = os.path.join(OUT, f"{name}-{theme}.svg")
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(svg)
            print(path, len(svg) // 1024, "KB")


if __name__ == "__main__":
    main()

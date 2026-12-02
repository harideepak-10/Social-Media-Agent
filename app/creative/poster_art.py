"""Illustrations for prompt-designed posters, drawn as SVG in code (crisp at any size, no image service needed).

Two kinds:
- decor(kind, pal, seed): a full-canvas background layer (snow, bokeh, stars, confetti, fireworks, circuit grid).
- scene(name, pal, labels, year, seed): the main illustration, drawn in its own viewBox; it scales to the space the
  layout gives it. Scenes that carry the poster's items (gift boxes, ornaments, a ring of tools) take `labels`.
Every scene is seeded, so a poster renders the same way each time."""
from __future__ import annotations

import html
import math
import random

W, H = 1080, 1350

SOFT = ' filter="url(#soft)"'
SCENES = ["circuit_tree", "sleigh_gifts", "laptop_flow", "ornaments", "fireworks_year", "rocket_calendar",
          "clock_ring", "gift_box", "glow_orb", "none"]
DECOR = ["snow", "bokeh", "stars", "confetti", "fireworks", "circuit", "lights", "none"]


def _e(s) -> str:
    return html.escape(str(s or ""))


def _wrap(text: str, max_chars: int, max_lines: int = 3) -> list[str]:
    words, lines, cur = str(text or "").split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,") + "…"
    return lines


def _text_lines(lines, x, y, size, fill, weight=700, anchor="middle", gap=1.18, family="Montserrat") -> str:
    out = []
    for i, ln in enumerate(lines):
        out.append(f'<text x="{x:.0f}" y="{y + i * size * gap:.0f}" font-family="{family}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{_e(ln)}</text>')
    return "".join(out)


# ── background decor (full canvas) ──────────────────────────────────────────
def decor(kinds: list[str], pal: dict, seed: int) -> str:
    r = random.Random(seed)
    parts = []
    for kind in kinds:
        if kind == "snow":
            for _ in range(150):
                s = r.uniform(1.5, 5.5)
                parts.append(f'<circle cx="{r.uniform(0, W):.0f}" cy="{r.uniform(0, H):.0f}" r="{s:.1f}" fill="#fff" '
                             f'opacity="{r.uniform(.25, .85):.2f}"{SOFT if s > 4.5 else ""}/>')
        elif kind == "bokeh":
            cols = [pal["accent"], pal["accent2"], "#FFFFFF"]
            for _ in range(34):
                s = r.uniform(14, 70)
                parts.append(f'<circle cx="{r.uniform(0, W):.0f}" cy="{r.uniform(0, H):.0f}" r="{s:.0f}" fill="{r.choice(cols)}" '
                             f'opacity="{r.uniform(.05, .22):.2f}" filter="url(#soft)"/>')
        elif kind == "stars":
            for _ in range(120):
                parts.append(f'<circle cx="{r.uniform(0, W):.0f}" cy="{r.uniform(0, H):.0f}" r="{r.choice([.8, 1, 1.3, 1.8])}" '
                             f'fill="#fff" opacity="{r.uniform(.25, .9):.2f}"/>')
            for _ in range(6):
                x, y, s = r.uniform(60, W - 60), r.uniform(40, H * .6), r.uniform(7, 12)
                parts.append(f'<path d="M{x} {y - s}L{x + s * .25} {y - s * .25}L{x + s} {y}L{x + s * .25} {y + s * .25}L{x} {y + s}'
                             f'L{x - s * .25} {y + s * .25}L{x - s} {y}L{x - s * .25} {y - s * .25}Z" fill="#fff" opacity=".8"/>')
        elif kind == "confetti":
            cols = [pal["accent"], pal["accent2"], "#FFFFFF", pal.get("accent3", pal["accent"])]
            for _ in range(110):
                x, y = r.uniform(0, W), r.uniform(0, H)
                if 300 < x < 780 and 380 < y < 1080 and r.random() < .75:  # keep the reading area calm
                    continue
                c, rot, s = r.choice(cols), r.uniform(0, 180), r.uniform(6, 16)
                shape = r.random()
                if shape < .45:
                    parts.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{s:.0f}" height="{s * .45:.0f}" rx="2" fill="{c}" '
                                 f'transform="rotate({rot:.0f} {x:.0f} {y:.0f})" opacity="{r.uniform(.6, 1):.2f}"/>')
                elif shape < .75:
                    parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{s * .32:.1f}" fill="{c}" opacity="{r.uniform(.6, 1):.2f}"/>')
                else:
                    parts.append(f'<path d="M{x:.0f} {y:.0f}q{s * .6:.0f} {-s * .6:.0f} {s * 1.2:.0f} 0t{s * 1.2:.0f} 0" '
                                 f'stroke="{c}" stroke-width="3" fill="none" stroke-linecap="round" opacity=".9" '
                                 f'transform="rotate({rot:.0f} {x:.0f} {y:.0f})"/>')
        elif kind == "fireworks":
            cols = [pal["accent"], pal["accent2"], "#FFFFFF", pal.get("accent3", "#FF5FD2")]
            for i, (cx, cy) in enumerate([(150, 190), (930, 150), (110, 980), (960, 1040), (540, 120)]):
                parts.append(_burst(cx + r.uniform(-30, 30), cy + r.uniform(-30, 30), r.uniform(70, 130),
                                    cols[i % len(cols)], r, opacity=.75))
        elif kind == "circuit":
            for _ in range(26):
                x, y = r.choice(range(0, W, 60)), r.choice(range(0, H, 60))
                d, cx, cy = f"M{x} {y}", x, y
                for _ in range(r.randint(2, 5)):
                    if r.random() < .5:
                        cx += r.choice([-1, 1]) * r.choice([60, 120])
                    else:
                        cy += r.choice([-1, 1]) * r.choice([60, 120])
                    d += f"L{cx} {cy}"
                parts.append(f'<path d="{d}" stroke="{pal["accent"]}" stroke-width="1.5" fill="none" opacity=".16"/>'
                             f'<circle cx="{cx}" cy="{cy}" r="4" fill="{pal["accent"]}" opacity=".35"/>')
        elif kind == "lights":
            pts = []
            for i in range(13):
                x = i * W / 12
                y = 34 + 34 * math.sin(i * math.pi / 3) ** 2
                pts.append((x, y))
            d = "M" + " ".join(f"{x:.0f} {y:.0f}" for x, y in pts)
            parts.append(f'<path d="{d}" stroke="#2B2B2B" stroke-width="2" fill="none" opacity=".7"/>')
            cols = ["#FFD166", "#EF476F", "#06D6A0", "#4CC9F0", "#FFFFFF"]
            for i, (x, y) in enumerate(pts[1:-1]):
                c = cols[i % len(cols)]
                parts.append(f'<circle cx="{x:.0f}" cy="{y + 12:.0f}" r="18" fill="{c}" opacity=".35" filter="url(#soft)"/>'
                             f'<ellipse cx="{x:.0f}" cy="{y + 12:.0f}" rx="6" ry="9" fill="{c}"/>')
    return (f'<svg class="decor" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><defs>'
            f'<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>'
            f'</defs>{"".join(parts)}</svg>')


def _burst(cx, cy, rad, color, r: random.Random, opacity=1.0) -> str:
    rays = []
    n = r.randint(28, 40)
    for i in range(n):
        a = 2 * math.pi * i / n + r.uniform(-.04, .04)
        r0, r1 = rad * r.uniform(.18, .32), rad * r.uniform(.72, 1)
        rays.append(f'<line x1="{cx + r0 * math.cos(a):.0f}" y1="{cy + r0 * math.sin(a):.0f}" '
                    f'x2="{cx + r1 * math.cos(a):.0f}" y2="{cy + r1 * math.sin(a):.0f}"/>'
                    f'<circle cx="{cx + r1 * 1.07 * math.cos(a):.0f}" cy="{cy + r1 * 1.07 * math.sin(a):.0f}" r="2.4"/>')
    return (f'<g stroke="{color}" fill="{color}" stroke-width="2" stroke-linecap="round" opacity="{opacity}">'
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{rad * .8:.0f}" opacity=".12" stroke="none" filter="url(#soft)"/>'
            f'{"".join(rays)}</g>')


# ── main illustrations ──────────────────────────────────────────────────────
def scene(name: str, pal: dict, labels: list[str] | None = None, year: str = "", seed: int = 1,
          icons: list[str] | None = None) -> tuple[str, float]:
    """(svg, aspect) – aspect = width / height of the drawing, so the layout can size its slot."""
    fn = {"circuit_tree": _circuit_tree, "sleigh_gifts": _sleigh, "laptop_flow": _laptop, "ornaments": _ornaments,
          "fireworks_year": _year, "rocket_calendar": _rocket, "clock_ring": _clock, "gift_box": _gift_box,
          "glow_orb": _orb}.get(name)
    if not fn:
        return "", 0
    return fn(pal, labels or [], year, random.Random(seed), icons or [])


def _svg(vw, vh, body, defs="") -> str:
    return (f'<svg class="art" viewBox="0 0 {vw} {vh}" preserveAspectRatio="xMidYMid meet" overflow="visible">'
            f'<defs><filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5" result="b"/>'
            f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<filter id="haze" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="26"/></filter>{defs}</defs>'
            f'{body}</svg>')


def _circuit_tree(pal, labels, year, r: random.Random, icons) -> tuple[str, float]:
    """A Christmas tree drawn from glowing circuit traces, a star on top."""
    vw, vh = 640, 600
    cx, top, base = vw / 2, 70, 520
    gold, gold2 = pal["accent"], pal["accent2"]
    def half_width(y):  # three tiers, like a classic tree
        t = (y - top) / (base - top)
        tier = min(2, int(t * 3))
        local = t * 3 - tier
        return 40 + tier * 55 + local * (120 + tier * 20)
    traces, nodes = [], []
    y = top + 40
    while y < base - 20:
        hw = half_width(y)
        for side in (-1, 1):
            x0 = cx + side * r.uniform(4, 14)
            x1 = cx + side * hw * r.uniform(.55, .98)
            yb = y + r.uniform(8, 24)
            mid = (x0 + x1) / 2
            traces.append(f"M{x0:.0f} {y:.0f}H{mid:.0f}L{mid + side * 16:.0f} {yb:.0f}H{x1:.0f}")
            nodes.append((x1, yb, r.choice([4, 5, 6])))
            if r.random() < .55:
                x2 = mid + side * r.uniform(10, 40)
                traces.append(f"M{mid:.0f} {y:.0f}V{y - r.uniform(14, 28):.0f}")
                nodes.append((mid, y - 20, 3.5))
                nodes.append((x2, yb, 3))
        y += r.uniform(30, 40)
    outline = []
    for side in (-1, 1):
        pts = [f"{cx:.0f} {top:.0f}"]
        for yy in range(int(top), int(base) + 1, 6):
            pts.append(f"{cx + side * half_width(yy):.0f} {yy}")
        outline.append("M" + " L".join(pts))
    lights = "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{s}" fill="{gold2}" filter="url(#glow)"/>' for x, y, s in nodes)
    trace_paths = "".join('<path d="%s"/>' % t for t in traces)
    outline_paths = "".join('<path d="%s" stroke-dasharray="2 10" opacity=".55"/>' % o for o in outline)
    body = (f'<ellipse cx="{cx}" cy="{(top + base) / 2}" rx="230" ry="260" fill="{gold}" opacity=".16" filter="url(#haze)"/>'
            f'<g stroke="{gold}" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#glow)">'
            f'<path d="M{cx} {top + 20}V{base + 26}"/>{trace_paths}'
            f'{outline_paths}</g>{lights}'
            f'<rect x="{cx - 70}" y="{base + 26}" width="140" height="22" rx="6" fill="none" stroke="{gold}" stroke-width="3" filter="url(#glow)"/>'
            f'<path d="M{cx} {top - 46}l12 26 28 3-21 19 6 28-25-14-25 14 6-28-21-19 28-3z" fill="{gold2}" filter="url(#glow)"/>')
    return _svg(vw, vh, body), vw / vh


def _gift(x, y, w, h, body_col, ribbon, label, ink, size=22, tilt=0.0) -> str:
    lines = _wrap(label, max(8, int(w / (size * .58))), 3)
    tag_h = 16 + len(lines) * size * 1.2
    return (f'<g transform="rotate({tilt:.1f} {x + w / 2:.0f} {y + h:.0f})">'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{body_col}"/>'
            f'<rect x="{x - 8}" y="{y - 22}" width="{w + 16}" height="30" rx="7" fill="{body_col}" style="filter:brightness(1.15)"/>'
            f'<rect x="{x + w / 2 - 11}" y="{y - 22}" width="22" height="{h + 22}" fill="{ribbon}"/>'
            f'<path d="M{x + w / 2} {y - 22}c-30 -38 -62 -18 -40 2zM{x + w / 2} {y - 22}c30 -38 62 -18 40 2z" fill="{ribbon}"/>'
            f'<rect x="{x + 12}" y="{y + h / 2 - tag_h / 2 + 10}" width="{w - 24}" height="{tag_h}" rx="8" fill="#FFFFFF" opacity=".95"/>'
            f'{_text_lines(lines, x + w / 2, y + h / 2 - tag_h / 2 + 10 + 8 + size * .95, size, ink, 800)}</g>')


def _sleigh(pal, labels, year, r, icons) -> tuple[str, float]:
    vw, vh = 920, 500
    red, gold = pal.get("accent3") or "#C8372D", pal["accent"]
    labels = (labels + ["", "", ""])[:3]
    cols = ["#1F7A4D", red, "#2B5DAB"]
    ribbons = [gold, gold, gold]
    gifts = (_gift(232, 110, 210, 210, cols[0], ribbons[0], labels[0], "#141414", 27, -3) +
             _gift(452, 60, 220, 260, cols[1], ribbons[1], labels[1], "#141414", 27, 2) +
             _gift(682, 125, 200, 195, cols[2], ribbons[2], labels[2], "#141414", 27, 4))
    sleigh = (f'<path d="M180 300 Q190 250 250 300 L860 300 Q900 300 890 350 Q870 420 780 420 L280 420 Q200 420 180 360 Z" '
              f'fill="{red}" stroke="{gold}" stroke-width="6"/>'
              f'<path d="M250 330 H850" stroke="{gold}" stroke-width="3" opacity=".7"/>'
              f'<path d="M150 470 H860 Q920 470 920 430" stroke="{gold}" stroke-width="10" fill="none" stroke-linecap="round"/>'
              f'<path d="M300 420 V470 M760 420 V470" stroke="{gold}" stroke-width="8"/>'
              f'<path d="M150 470 Q100 470 110 430" stroke="{gold}" stroke-width="10" fill="none" stroke-linecap="round"/>')
    trail = "".join(f'<path d="M{20 + i * 8} {300 + i * 38}H{150 - i * 12}" stroke="#fff" stroke-width="4" stroke-linecap="round" '
                    f'opacity="{.55 - i * .1:.2f}"/>' for i in range(4))
    sparkle = "".join(f'<circle cx="{r.uniform(10, 170):.0f}" cy="{r.uniform(250, 480):.0f}" r="{r.uniform(2, 5):.1f}" fill="{gold}" '
                      f'filter="url(#glow)"/>' for _ in range(14))
    body = (f'<ellipse cx="520" cy="300" rx="380" ry="200" fill="{gold}" opacity=".12" filter="url(#haze)"/>'
            f'{trail}{sparkle}{sleigh}{gifts}')
    return _svg(vw, vh, body), vw / vh


def _laptop(pal, labels, year, r, icons) -> tuple[str, float]:
    vw, vh = 820, 560
    ac, ac2 = pal["accent"], pal["accent2"]
    screen = (f'<rect x="150" y="60" width="520" height="330" rx="18" fill="#1B1F2A" stroke="#3A4152" stroke-width="6"/>'
              f'<rect x="168" y="78" width="484" height="294" rx="8" fill="#0F1320"/>')
    nodes = [(220, 160, "Trigger"), (380, 120, "AI"), (380, 230, "CRM"), (540, 170, "Email"), (540, 300, "Sheet")]
    links = [(0, 1), (0, 2), (1, 3), (2, 3), (2, 4)]
    lk = "".join(f'<path d="M{nodes[a][0] + 50} {nodes[a][1]} C{(nodes[a][0] + nodes[b][0]) / 2 + 25} {nodes[a][1]} '
                 f'{(nodes[a][0] + nodes[b][0]) / 2 + 25} {nodes[b][1]} {nodes[b][0] - 50} {nodes[b][1]}" stroke="{ac}" '
                 f'stroke-width="3" fill="none" opacity=".9"/>' for a, b in links)
    nd = "".join(f'<rect x="{x - 50}" y="{y - 22}" width="100" height="44" rx="10" fill="#1E2638" stroke="{ac if i % 2 else ac2}" '
                 f'stroke-width="2.5"/><circle cx="{x - 30}" cy="{y}" r="8" fill="{ac if i % 2 else ac2}"/>'
                 f'<text x="{x + 6}" y="{y + 6}" font-family="Montserrat" font-size="15" font-weight="700" fill="#E8ECF5" '
                 f'text-anchor="middle">{t}</text>' for i, (x, y, t) in enumerate(nodes))
    base = (f'<path d="M90 400 H730 L770 432 Q770 446 752 446 H68 Q50 446 50 432 Z" fill="#C9CED8"/>'
            f'<rect x="350" y="404" width="120" height="10" rx="5" fill="#9AA1AE"/>')
    desk = f'<rect x="0" y="446" width="{vw}" height="20" rx="6" fill="#6B4A32"/><rect x="0" y="466" width="{vw}" height="70" fill="#5A3D29" opacity=".6"/>'
    mug = (f'<path d="M705 350 h70 v70 q0 26 -26 26 h-18 q-26 0 -26 -26z" fill="{pal.get("accent3") or "#C8372D"}"/>'
           f'<path d="M775 366 q26 0 26 22 t-26 22" stroke="{pal.get("accent3") or "#C8372D"}" stroke-width="9" fill="none"/>'
           f'<path d="M725 330 q-12 -18 0 -34 M748 330 q-12 -18 0 -34" stroke="#fff" stroke-width="4" fill="none" opacity=".55" stroke-linecap="round"/>')
    plant = (f'<path d="M70 446 h60 l-8 -56 h-44z" fill="#B8664A"/>'
             f'<path d="M100 392 c-30 -40 -50 -70 -20 -100 M100 392 c10 -50 20 -80 50 -96 M100 392 c-5 -40 -10 -70 0 -110" '
             f'stroke="#2E7D4F" stroke-width="10" fill="none" stroke-linecap="round"/>')
    body = (f'<ellipse cx="410" cy="240" rx="360" ry="220" fill="{ac}" opacity=".14" filter="url(#haze)"/>'
            f'{desk}{plant}{screen}{lk}{nd}{base}{mug}')
    return _svg(vw, vh, body), vw / vh


def _ornaments(pal, labels, year, r, icons) -> tuple[str, float]:
    vw, vh = 900, 470
    from . import icons as icon_set
    cols = [pal.get("accent3") or "#C8372D", "#1F7A4D", pal["accent"]]
    out = []
    xs = [160, 450, 740]
    drops = [190, 250, 200]
    for i, (x, d) in enumerate(zip(xs, drops)):
        c = cols[i % 3]
        ic = (icons + ["star", "star", "star"])[i]
        g = icon_set.svg(ic, 96).replace('width="96" height="96"', f'x="{x - 48}" y="{d + 72}" width="96" height="96"')
        g = g.replace('stroke="currentColor"', 'stroke="#FFFFFF"')
        out.append(f'<path d="M{x} 0 V{d}" stroke="{pal["accent2"]}" stroke-width="3"/>'
                   f'<rect x="{x - 20}" y="{d}" width="40" height="26" rx="5" fill="{pal["accent2"]}"/>'
                   f'<circle cx="{x}" cy="{d + 120}" r="104" fill="{c}"/>'
                   f'<circle cx="{x}" cy="{d + 120}" r="104" fill="url(#shine)"/>'
                   f'<path d="M{x - 96} {d + 100} Q{x} {d + 140} {x + 96} {d + 100}" stroke="{pal["accent2"]}" stroke-width="5" fill="none" opacity=".8"/>'
                   f'{g}')
    defs = ('<radialGradient id="shine" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#fff" stop-opacity=".55"/>'
            '<stop offset=".4" stop-color="#fff" stop-opacity=".08"/><stop offset="1" stop-color="#000" stop-opacity=".25"/></radialGradient>')
    return _svg(vw, vh, "".join(out), defs), vw / vh


def _year(pal, labels, year, r, icons) -> tuple[str, float]:
    vw, vh = 900, 380
    y = year or "2027"
    defs = ('<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF4C2"/>'
            '<stop offset=".45" stop-color="#E8B64C"/><stop offset=".55" stop-color="#B8862B"/><stop offset="1" stop-color="#FFE29A"/></linearGradient>')
    bursts = "".join(_burst(x, yy, rad, c, r) for x, yy, rad, c in
                     [(140, 110, 100, pal["accent"]), (760, 90, 110, pal["accent2"]), (450, 40, 70, "#FFFFFF"),
                      (820, 290, 70, pal.get("accent3") or "#FF5FD2"), (90, 300, 60, pal["accent2"])])
    body = (f'{bursts}<text x="{vw / 2}" y="300" text-anchor="middle" font-family="Montserrat" font-weight="800" '
            f'font-size="250" letter-spacing="-8" fill="url(#gold)" stroke="#7A5512" stroke-width="2" '
            f'style="filter:drop-shadow(0 10px 24px rgba(0,0,0,.45)) drop-shadow(0 0 24px rgba(232,182,76,.35))">{_e(y)}</text>')
    return _svg(vw, vh, body, defs), vw / vh


def _rocket(pal, labels, year, r, icons) -> tuple[str, float]:
    vw, vh = 620, 640
    ac, ac2 = pal["accent"], pal["accent2"]
    y = year or "2027"
    cal = (f'<g transform="rotate(-4 300 470)"><rect x="150" y="360" width="300" height="250" rx="22" fill="#FFFFFF"/>'
           f'<rect x="150" y="360" width="300" height="70" rx="22" fill="{pal.get("accent3") or "#C8372D"}"/>'
           f'<rect x="150" y="400" width="300" height="30" fill="{pal.get("accent3") or "#C8372D"}"/>'
           f'<circle cx="215" cy="360" r="11" fill="#333"/><circle cx="385" cy="360" r="11" fill="#333"/>'
           f'<text x="300" y="412" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="34" fill="#fff" letter-spacing="6">JANUARY</text>'
           f'<text x="300" y="560" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="104" fill="#141414" letter-spacing="-3">{_e(y)}</text>'
           f'<path d="M150 590 L450 590 L450 610 Q450 610 430 610 L170 610 Q150 610 150 590Z" fill="#E3E6EC"/></g>')
    smoke = "".join(f'<circle cx="{300 + r.uniform(-60, 60):.0f}" cy="{330 + r.uniform(-20, 40):.0f}" r="{r.uniform(22, 48):.0f}" '
                    f'fill="#FFFFFF" opacity="{r.uniform(.5, .85):.2f}"/>' for _ in range(9))
    rocket = (f'<g transform="rotate(18 330 170)"><path d="M330 20 C380 70 392 150 380 250 L280 250 C268 150 280 70 330 20Z" fill="#F4F6FA"/>'
              f'<path d="M330 20 C355 45 368 75 374 100 L286 100 C292 75 305 45 330 20Z" fill="{ac}"/>'
              f'<circle cx="330" cy="150" r="30" fill="{ac2}" stroke="#C9D2E3" stroke-width="8"/>'
              f'<path d="M280 210 L238 280 L282 262Z M380 210 L422 280 L378 262Z" fill="{ac}"/>'
              f'<path d="M296 250 L364 250 L352 280 L308 280Z" fill="#9AA6BC"/>'
              f'<path d="M312 282 Q330 380 348 282Z" fill="#FFB238" filter="url(#glow)"/>'
              f'<path d="M320 282 Q330 340 340 282Z" fill="#FFF1B8"/></g>')
    stars = "".join(f'<circle cx="{r.uniform(20, 600):.0f}" cy="{r.uniform(10, 300):.0f}" r="{r.uniform(1.5, 3.5):.1f}" fill="#fff" opacity=".8"/>'
                    for _ in range(18))
    body = (f'<ellipse cx="320" cy="300" rx="260" ry="260" fill="{ac}" opacity=".18" filter="url(#haze)"/>{stars}{smoke}{cal}{rocket}')
    return _svg(vw, vh, body), vw / vh


def _clock(pal, labels, year, r, icons) -> tuple[str, float]:
    vw, vh = 900, 640
    cx, cy, R = 450, 320, 150
    ac, ac2 = pal["accent"], pal["accent2"]
    ticks = "".join(f'<line x1="{cx + (R - 18) * math.sin(a):.0f}" y1="{cy - (R - 18) * math.cos(a):.0f}" '
                    f'x2="{cx + (R - (34 if i % 3 == 0 else 26)) * math.sin(a):.0f}" y2="{cy - (R - (34 if i % 3 == 0 else 26)) * math.cos(a):.0f}" '
                    f'stroke="{ac2}" stroke-width="{6 if i % 3 == 0 else 3}" stroke-linecap="round"/>'
                    for i, a in enumerate(i * math.pi / 6 for i in range(12)))
    face = (f'<circle cx="{cx}" cy="{cy}" r="{R + 60}" fill="{ac}" opacity=".18" filter="url(#haze)"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#0B1022" stroke="{ac}" stroke-width="8" filter="url(#glow)"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{R - 10}" fill="none" stroke="{ac2}" stroke-width="2" opacity=".5"/>{ticks}'
            f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy - R + 50}" stroke="#fff" stroke-width="9" stroke-linecap="round"/>'
            f'<line x1="{cx}" y1="{cy}" x2="{cx + 4}" y2="{cy - R + 90}" stroke="{ac2}" stroke-width="13" stroke-linecap="round"/>'
            f'<circle cx="{cx}" cy="{cy}" r="12" fill="{ac2}"/>'
            f'<text x="{cx}" y="{cy + 70}" text-anchor="middle" font-family="Montserrat" font-weight="700" font-size="26" fill="{ac2}" letter-spacing="4">{_e(year or "")}</text>')
    chips = []
    n = max(1, len(labels))
    ring = R + 170
    for i, lab in enumerate(labels[:10]):
        a = 2 * math.pi * i / n - math.pi / 2
        x, y = cx + ring * math.cos(a), cy + ring * .7 * math.sin(a)
        w = max(150, len(lab) * 21 + 74)
        chips.append(f'<line x1="{cx + (R + 8) * math.cos(a):.0f}" y1="{cy + (R + 8) * math.sin(a):.0f}" x2="{x - (w / 2 - 10) * math.cos(a) * .2:.0f}" '
                     f'y2="{y:.0f}" stroke="{ac}" stroke-width="2.5" stroke-dasharray="3 7" opacity=".8"/>'
                     f'<rect x="{x - w / 2:.0f}" y="{y - 36:.0f}" width="{w:.0f}" height="72" rx="36" fill="#101831" stroke="{ac}" stroke-width="3"/>'
                     f'<circle cx="{x - w / 2 + 36:.0f}" cy="{y:.0f}" r="20" fill="{ac2}"/>'
                     f'<text x="{x - w / 2 + 36:.0f}" y="{y + 9:.0f}" text-anchor="middle" font-family="Montserrat" font-weight="800" '
                     f'font-size="24" fill="#0B1022">{_e(lab[:1].upper())}</text>'
                     f'<text x="{x - w / 2 + 66:.0f}" y="{y + 11:.0f}" font-family="Montserrat" font-weight="700" font-size="31" fill="#FFFFFF">{_e(lab)}</text>')
    return _svg(vw, vh, face + "".join(chips)), vw / vh


def _gift_box(pal, labels, year, r, icons) -> tuple[str, float]:
    vw, vh = 520, 460
    body = (f'<ellipse cx="260" cy="250" rx="230" ry="200" fill="{pal["accent"]}" opacity=".16" filter="url(#haze)"/>'
            + _gift(110, 180, 300, 240, pal.get("accent3") or "#C8372D", pal["accent"], (labels or [""])[0], "#141414", 26))
    return _svg(vw, vh, body), vw / vh


def _orb(pal, labels, year, r, icons) -> tuple[str, float]:
    vw, vh = 700, 420
    ac, ac2 = pal["accent"], pal["accent2"]
    rings = "".join(f'<ellipse cx="350" cy="210" rx="{120 + i * 46}" ry="{48 + i * 18}" fill="none" stroke="{ac if i % 2 else ac2}" '
                    f'stroke-width="2" opacity="{.7 - i * .12:.2f}" transform="rotate({-12 + i * 8} 350 210)"/>' for i in range(5))
    body = (f'<circle cx="350" cy="210" r="160" fill="{ac}" opacity=".25" filter="url(#haze)"/>{rings}'
            f'<circle cx="350" cy="210" r="70" fill="{ac}" filter="url(#glow)"/><circle cx="350" cy="210" r="70" fill="url(#orb)"/>')
    defs = (f'<radialGradient id="orb" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff" stop-opacity=".8"/>'
            f'<stop offset=".5" stop-color="{ac2}" stop-opacity=".3"/><stop offset="1" stop-color="#000" stop-opacity=".2"/></radialGradient>')
    return _svg(vw, vh, body, defs), vw / vh

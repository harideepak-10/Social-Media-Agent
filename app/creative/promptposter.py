"""Posters designed from the user's own prompt ("Create" with a written brief).

The AI reads the prompt and fills a small, strict spec – the exact texts, the kind of list, the illustration, the
colours. The poster itself is built here from designed parts (typography, glass cards, check lists, numbered steps,
before/after panels, contact strip) and code-drawn illustrations (poster_art.py), then rendered with Chromium.
So every poster has a real layout and real art, follows the prompt word for word, and no two prompts look alike."""
from __future__ import annotations

import json
import logging
import re
import shutil
from datetime import date

from PIL import Image

from .. import llm, progress, storage
from ..config import company
from . import assets, brandfix, festive, icons, poster_art, post_designer
from .catalog import ICONS

log = logging.getLogger(__name__)
W, H = 1080, 1350

ITEM_STYLES = ["cards", "list", "steps", "before_after", "on_scene", "none"]

# colour sets the AI can name instead of inventing hex codes
PALETTES = {
    "navy_gold": {"bg": "#0A1630", "bg2": "#13285A", "accent": "#E8B64C", "accent2": "#F7DA8E", "accent3": "#C8372D", "ink": "#FFFFFF"},
    "red_green_gold": {"bg": "#5A0E14", "bg2": "#8E1A22", "accent": "#E8B64C", "accent2": "#FCE6A4", "accent3": "#1F7A4D", "ink": "#FFFFFF"},
    "neon_blue_purple": {"bg": "#090B26", "bg2": "#24125A", "accent": "#4CC9F0", "accent2": "#B794F6", "accent3": "#FF5FD2", "ink": "#FFFFFF"},
    "dark_gold": {"bg": "#0E0E10", "bg2": "#1E1A14", "accent": "#D9A441", "accent2": "#F3D48A", "accent3": "#C8372D", "ink": "#FFFFFF"},
    "warm_night": {"bg": "#1B1130", "bg2": "#3A1D3D", "accent": "#FFB86B", "accent2": "#FFE3B0", "accent3": "#EF476F", "ink": "#FFFFFF"},
    "snow_white": {"bg": "#F4F7FB", "bg2": "#DCE7F3", "accent": "#C8372D", "accent2": "#1F7A4D", "accent3": "#E8B64C", "ink": "#121826"},
    "cream_red": {"bg": "#F3ECE1", "bg2": "#E8DCC8", "accent": "#C8372D", "accent2": "#141414", "accent3": "#E8B64C", "ink": "#141414"},
    "forest": {"bg": "#0D2B22", "bg2": "#154536", "accent": "#E8B64C", "accent2": "#F5E3B3", "accent3": "#C8372D", "ink": "#FFFFFF"},
}

SYSTEM = """You turn a client's poster prompt into a precise layout spec for a professional designer. You copy every
text the prompt gives WORD FOR WORD (headline, small top text, bullets, steps, button, footer, contacts, notes) –
never shorten, reword, translate or invent copy. If the prompt does not give a text, leave it empty (except captions
and hashtags, which you write). Never invent numbers, claims, phone numbers or emails."""


# ── 1. the spec ─────────────────────────────────────────────────────────────
def spec_from_prompt(prompt: str, brand: dict, uploads: int = 0) -> dict:
    p = f"""BRAND: {brand.get('name')} — {brand.get('tagline')} | {brand.get('website')}
BRAND COLOURS: {json.dumps(brand.get('brand_colors') or {})}

THE CLIENT'S POSTER PROMPT:
\"\"\"{prompt[:6000]}\"\"\"

Fill this JSON spec (all keys required, use "" or [] when the prompt gives nothing):
{{
 "eyebrow": small top text exactly as given (e.g. "Merry Christmas!"),
 "eyebrow_style": "script" for a greeting/wish (festive handwriting) or "pill" for a label,
 "headline": main headline exactly as given,
 "highlight": the 1-4 words of the headline to colour (its key benefit),
 "sub": subtext / supporting line exactly as given ("" if none),
 "items": [{{"title": "...", "text": "...", "icon": one of {ICONS}}}] – the bullets / points / checklist / steps /
          columns / icon rows / labels exactly as given. If a point reads "Title: description", put the part before
          the colon in title and the rest in text; otherwise everything in title and text "",
 "item_style": "cards" (2-3 short points shown side by side, columns), "list" (bullets, checklists, icon rows, 4+
          points), "steps" (numbered steps), "before_after" (a before vs after comparison), "on_scene" (the prompt puts
          the labels ON objects in the picture: gift boxes, ornaments, tools around a clock),
 "list_marker": "check" (checklist), "icon" (icon rows / bullets with icons), "dot" (plain bullets),
 "before": {{"title": "Before", "points": [...]}} and "after": {{"title": "After", "points": [...]}} – only for before_after,
 "scene": the illustration that matches the prompt best, one of {poster_art.SCENES}:
          circuit_tree (Christmas tree of circuit lines), sleigh_gifts (sleigh carrying 3 labelled gifts),
          laptop_flow (desk with a laptop showing workflow nodes), ornaments (3 hanging Christmas ornaments with icons),
          fireworks_year (big metallic year number with fireworks), rocket_calendar (rocket launching from a calendar
          page), clock_ring (glowing clock with tool names around it), gift_box (one gift), glow_orb (abstract tech glow),
          none (no illustration: before/after or text-led layouts),
 "decor": up to 2 background effects from {poster_art.DECOR} that the prompt asks for (snow, bokeh lights, stars,
          confetti, fireworks, circuit lines, string lights),
 "palette": one of {list(PALETTES)} matching the colours the prompt names (navy+gold -> navy_gold, red/green/gold ->
          red_green_gold, neon blue/purple -> neon_blue_purple, dark with gold -> dark_gold, warm cozy -> warm_night,
          light/white -> snow_white); "brand" when the prompt names no colours,
 "year": a year to show big if the prompt asks for one (e.g. "2027"), else "",
 "button": button / call-to-action text exactly as given,
 "note": a small note exactly as given (e.g. "We reply within 1 business day"),
 "footer": the footer line exactly as given (e.g. "Krypsos | krypsos.tech"),
 "contacts": website / email / phone exactly as given, one per entry (from a "contact strip" or footer),
 "logo": "bottom", "top" or "center" – where the prompt wants the logo (default "top"),
 "captions": {{"instagram": "...", "facebook": "...", "linkedin": "..."}} – engaging, written for the post,
 "hashtags": 8-12 hashtags
}}"""
    data = llm.complete_json(p, SYSTEM, max_tokens=3000)
    return clean_spec(data)


def clean_spec(d: dict) -> dict:
    s = {k: d.get(k) for k in ("eyebrow", "eyebrow_style", "headline", "highlight", "sub", "item_style", "list_marker",
                                "scene", "palette", "year", "button", "note", "footer", "logo")}
    s = {k: (str(v).strip() if v is not None else "") for k, v in s.items()}
    items = []
    for it in d.get("items") or []:
        if isinstance(it, str):
            it = {"title": it}
        if not isinstance(it, dict):
            continue
        title, text = str(it.get("title") or "").strip(), str(it.get("text") or "").strip()
        if not text and ": " in title and len(title.split(": ", 1)[0]) <= 40:
            title, text = title.split(": ", 1)
        title = re.sub(r"^\s*(\d+[.)]|[-•*])\s*", "", title)
        if title:
            items.append({"title": title, "text": text, "icon": it.get("icon") if it.get("icon") in ICONS else "check"})
    s["items"] = items[:8]
    s["before"] = d.get("before") if isinstance(d.get("before"), dict) else {}
    s["after"] = d.get("after") if isinstance(d.get("after"), dict) else {}
    s["decor"] = [x for x in (d.get("decor") or []) if x in poster_art.DECOR][:2]
    s["contacts"] = [str(c).strip() for c in (d.get("contacts") or []) if str(c).strip()][:4]
    if s["item_style"] not in ITEM_STYLES:
        s["item_style"] = "list" if len(items) > 3 else "cards"
    if s["item_style"] == "before_after" and not (s["before"] and s["after"]):
        s["item_style"] = "list"
    if s["scene"] not in poster_art.SCENES:
        s["scene"] = "glow_orb"
    if s["logo"] not in ("top", "bottom", "center"):
        s["logo"] = "top"
    if s["eyebrow_style"] not in ("script", "pill"):
        s["eyebrow_style"] = "pill"
    if s["list_marker"] not in ("check", "icon", "dot"):
        s["list_marker"] = "icon"
    s["captions"] = d.get("captions") if isinstance(d.get("captions"), dict) else {}
    s["hashtags"] = [str(t) for t in (d.get("hashtags") or [])][:12]
    return s


# ── 2. colours ──────────────────────────────────────────────────────────────
def _rgb(hx: str) -> tuple[int, int, int]:
    hx = hx.lstrip("#")
    return tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _lum(hx: str) -> float:
    def ch(c):
        c /= 255
        return c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
    r, g, b = _rgb(hx)
    return .2126 * ch(r) + .7152 * ch(g) + .0722 * ch(b)


def _mix(a: str, b: str, t: float) -> str:
    ra, rb = _rgb(a), _rgb(b)
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


def palette_for(spec: dict, brand: dict) -> dict:
    if spec["palette"] in PALETTES:
        pal = dict(PALETTES[spec["palette"]])
    else:  # the brand's own colours on a deep background made from its main colour
        bc = brand.get("brand_colors") or {}
        primary = str(bc.get("primary") or "#C8372D")
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", primary):
            primary = "#C8372D"
        pal = {"bg": _mix(primary, "#05060C", .86), "bg2": _mix(primary, "#05060C", .7), "accent": primary,
               "accent2": _mix(primary, "#FFFFFF", .55), "accent3": "#E8B64C", "ink": "#FFFFFF"}
    dark = _lum(pal["bg"]) < .35
    pal["dark"] = dark
    pal["muted"] = _mix(pal["ink"], pal["bg"], .3)
    pal["panel"] = "rgba(255,255,255,.08)" if dark else "rgba(255,255,255,.72)"
    pal["line"] = "rgba(255,255,255,.18)" if dark else "rgba(20,20,20,.12)"
    pal["btn_text"] = "#141414" if _lum(pal["accent"]) > .4 else "#FFFFFF"
    return pal


# ── 3. the layout ───────────────────────────────────────────────────────────
def _e(s) -> str:
    import html
    return html.escape(str(s or ""))


def _headline(text: str, hl: str) -> str:
    if hl and hl.lower() in text.lower():
        i = text.lower().index(hl.lower())
        return f'{_e(text[:i])}<span class="hi">{_e(text[i:i + len(hl)])}</span>{_e(text[i + len(hl):])}'
    return _e(text)


def _tag(tag: str, text: str, cls: str = "") -> str:
    """<tag class=cls>text</tag>, or nothing when there is no text."""
    if not text:
        return ""
    return f'<{tag}{" class=" + chr(34) + cls + chr(34) if cls else ""}>{_e(text)}</{tag}>'


def _icon(name: str, size: int) -> str:
    return icons.svg(name if name in ICONS else "check", size)


def _items_html(spec: dict, pal: dict) -> str:
    items, style = spec["items"], spec["item_style"]
    if style in ("on_scene", "none") or (not items and style != "before_after"):
        return ""
    if style == "before_after":
        def panel(p, good):
            pts = [str(x) for x in (p.get("points") or [])][:5]
            mark = _icon("check", 30) if good else '<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/></svg>'
            rows = "".join(f'<li><i>{mark}</i><span>{_e(x)}</span></li>' for x in pts)
            return (f'<div class="ba {"good" if good else "bad"}"><div class="ba-t">{_e(p.get("title") or ("After" if good else "Before"))}</div>'
                    f'<ul>{rows}</ul></div>')
        return (f'<section class="items before-after">{panel(spec["before"], False)}'
                f'<div class="ba-arrow">{_icon("bolt", 34)}</div>{panel(spec["after"], True)}</section>')
    if style == "cards":
        n = min(len(items), 3)
        cards = "".join(f'<div class="card"><div class="ic">{_icon(it["icon"], 38)}</div><b>{_e(it["title"])}</b>'
                        f'{_tag("p", it["text"])}</div>' for it in items[:3])
        return f'<section class="items cards n{n}">{cards}</section>'
    if style == "steps":
        cells = "".join(f'<div class="step"><div class="num">{i + 1}</div><div><b>{_e(it["title"])}</b>'
                        f'{_tag("p", it["text"])}</div></div>' for i, it in enumerate(items[:6]))
        return f'<section class="items steps n{min(len(items), 6)}">{cells}</section>'
    marker = spec["list_marker"]
    rows = []
    for it in items[:7]:
        m = (_icon("check", 30) if marker == "check" else _icon(it["icon"], 30) if marker == "icon" else '<span class="dot"></span>')
        rows.append(f'<li><i class="m {marker}">{m}</i><div><b>{_e(it["title"])}</b>'
                    f'{_tag("p", it["text"])}</div></li>')
    return f'<section class="items list"><ul>{"".join(rows)}</ul></section>'


def _contacts_html(spec: dict) -> str:
    parts = []
    for c in spec["contacts"]:
        ic = "mail" if "@" in c else "phone" if re.fullmatch(r"[+\d\s()-]{7,}", c) else "globe"
        parts.append(f'<span class="ct">{_icon(ic, 22)}{_e(c)}</span>')
    return "".join(parts)


def build_html(spec: dict, pal: dict, logo_file: str | None, seed: int, shot_file: str | None = None) -> str:
    labels = [it["title"] if not it["text"] or spec["scene"] == "clock_ring" else f'{it["title"]}' for it in spec["items"]]
    art_svg, aspect = poster_art.scene(spec["scene"], pal, labels if spec["item_style"] == "on_scene" else [],
                                       spec["year"], seed, [it["icon"] for it in spec["items"]])
    if spec["scene"] == "ornaments" and spec["item_style"] != "on_scene":
        art_svg, aspect = poster_art.scene("ornaments", pal, [], spec["year"], seed, [it["icon"] for it in spec["items"]])
    decor = poster_art.decor(spec["decor"], pal, seed) if spec["decor"] else ""
    year_first = spec["scene"] == "fireworks_year"
    # ornaments: the three item texts sit right under their ornament, as columns
    if spec["scene"] == "ornaments" and spec["items"]:
        spec = dict(spec, item_style="cards")
    side = spec["scene"] in ("laptop_flow", "rocket_calendar") and spec["item_style"] == "list"
    items = _items_html(spec, pal)
    eyebrow = ""
    if spec["eyebrow"]:
        eyebrow = (f'<div class="eyebrow script">{_e(spec["eyebrow"])}</div>' if spec["eyebrow_style"] == "script"
                   else f'<div class="eyebrow pill">{_e(spec["eyebrow"])}</div>')
    logo = f'<img class="logo" src="{logo_file}">' if logo_file else ""
    top_logo = logo if spec["logo"] == "top" else ""
    bottom_logo = logo if spec["logo"] in ("bottom", "center") else ""
    head = (f'{eyebrow}<h1 id="hl">{_headline(spec["headline"], spec["highlight"])}</h1>'
            f'{_tag("p", spec["sub"], "sub") if not side else ""}')
    if shot_file and spec["scene"] in ("none", "glow_orb", "laptop_flow"):  # the user's own screenshot is the picture
        art_svg = f'<img class="shot" src="{shot_file}">'
    art = f'<div id="art" class="art">{art_svg}</div>' if art_svg else '<div id="art" class="art empty"></div>'
    if side:
        middle = (f'<div class="side"><div class="side-l">{items}{_tag("p", spec["sub"], "sub")}</div>'
                  f'<div class="side-r">{art}</div></div>')
    elif year_first:
        middle = f'{items}'
        head = f'{art}{head}'
    elif not art_svg:  # text-led: the content sits in the middle of the page
        middle = f'<div class="spacer"></div>{items}<div class="spacer"></div>'
    else:
        middle = f'{art}{items}'
    cta = ""
    if spec["button"] or spec["note"]:
        cta = (f'<div class="cta">{_tag("span", (spec["button"] + " →") if spec["button"] else "", "btn")}'
               f'{_tag("span", spec["note"], "note")}</div>')
    footer_bits = _contacts_html(spec)
    foot_text = spec["footer"] if spec["footer"] and not spec["contacts"] else ""
    footer = ""
    if footer_bits or foot_text or bottom_logo:
        footer = (f'<footer class="{"centerlogo" if spec["logo"] == "center" else ""}">'
                  f'{bottom_logo if spec["logo"] == "center" else ""}'
                  f'<div class="strip">{footer_bits}{f"<span class=ft>{_e(foot_text)}</span>" if foot_text else ""}</div>'
                  f'{bottom_logo if spec["logo"] == "bottom" else ""}</footer>')
    centered = not side
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
{festive.font_css()}
*{{box-sizing:border-box;margin:0;padding:0}}
:root{{--k:1}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:{pal['bg']};color:{pal['ink']};font-family:Montserrat,'Segoe UI',Arial,sans-serif}}
.bg{{position:absolute;inset:0;background:
 radial-gradient(ellipse 70% 45% at 50% 0%,{pal['accent']}{'38' if pal['dark'] else '26'} 0%,transparent 70%),
 radial-gradient(ellipse 60% 40% at 50% 100%,{pal['accent2']}{'22' if pal['dark'] else '30'} 0%,transparent 70%),
 linear-gradient(170deg,{pal['bg']} 0%,{pal['bg2']} 100%)}}
.decor{{position:absolute;inset:0}}
#L{{position:absolute;inset:0;height:{H}px;padding:{108 if "lights" in spec["decor"] else 64}px 72px 56px;display:flex;flex-direction:column;
 align-items:{'center' if centered else 'stretch'};text-align:{'center' if centered else 'left'};gap:calc(22px * var(--k))}}
.logo{{height:56px;width:auto;object-fit:contain}}
.toprow{{width:100%;display:flex;justify-content:{'center' if centered else 'flex-start'};min-height:56px}}
.eyebrow.script{{font-family:'Great Vibes',cursive;font-size:calc(74px * var(--k));line-height:1;color:{pal['accent2']};
 text-shadow:0 0 24px {pal['accent']}66;margin-top:4px}}
.eyebrow.pill{{display:inline-block;padding:10px 26px;border-radius:99px;border:2px solid {pal['accent']};color:{pal['accent2'] if pal['dark'] else pal['accent']};
 font-weight:700;font-size:calc(24px * var(--k));letter-spacing:.14em;text-transform:uppercase}}
h1{{font-weight:800;font-size:96px;line-height:1.02;letter-spacing:-.035em;max-width:940px;text-wrap:balance}}
.hi{{background:linear-gradient(90deg,{pal['accent']},{pal['accent2']});-webkit-background-clip:text;background-clip:text;color:transparent}}
.sub{{font-size:calc(30px * var(--k));line-height:1.35;color:{pal['muted']};max-width:860px;font-weight:500}}
.art{{flex:1 1 auto;min-height:var(--artmin,430px);width:100%;display:flex;align-items:center;justify-content:center;position:relative}}
.art.empty{{flex:1 1 0;min-height:0}}
.spacer{{flex:1 1 0}}
.art svg{{width:100%;height:100%;max-height:100%}}
.art .shot{{max-width:100%;max-height:100%;object-fit:contain;border-radius:18px;border:1.5px solid {pal['line']};
 box-shadow:0 30px 70px rgba(0,0,0,.45),0 0 0 8px {pal['panel']}}}
.items{{width:100%}}
.cards{{display:grid;gap:calc(20px * var(--k))}}
.cards.n1{{grid-template-columns:1fr}}.cards.n2{{grid-template-columns:1fr 1fr}}.cards.n3{{grid-template-columns:1fr 1fr 1fr}}
.card{{background:{pal['panel']};border:1.5px solid {pal['line']};border-radius:22px;padding:calc(26px * var(--k)) 22px;
 display:flex;flex-direction:column;align-items:center;gap:12px;backdrop-filter:blur(6px);
 box-shadow:0 18px 40px rgba(0,0,0,{'.28' if pal['dark'] else '.08'})}}
.card .ic{{width:calc(70px * var(--k));height:calc(70px * var(--k));border-radius:20px;display:grid;place-items:center;
 background:linear-gradient(135deg,{pal['accent']},{pal['accent2']});color:{pal['btn_text']}}}
.card b{{font-size:calc(28px * var(--k));line-height:1.2;font-weight:700}}
.card p{{font-size:calc(22px * var(--k));line-height:1.35;color:{pal['muted']}}}
.list ul{{list-style:none;display:flex;flex-direction:column;gap:calc(16px * var(--k));
 background:{pal['panel']};border:1.5px solid {pal['line']};border-radius:26px;padding:calc(30px * var(--k)) 34px;text-align:left}}
.list li{{display:flex;align-items:center;gap:22px}}
.list .m{{flex:none;width:calc(56px * var(--k));height:calc(56px * var(--k));border-radius:16px;display:grid;place-items:center;
 background:linear-gradient(135deg,{pal['accent']},{pal['accent2']});color:{pal['btn_text']}}}
.list .m.dot .dot{{width:14px;height:14px;border-radius:50%;background:{pal['btn_text']}}}
.list b{{font-size:calc(31px * var(--k));font-weight:700;line-height:1.2}}
.list p{{font-size:calc(23px * var(--k));color:{pal['muted']};line-height:1.3;margin-top:3px}}
.steps{{display:grid;grid-template-columns:1fr 1fr;gap:calc(18px * var(--k))}}
.steps.n3{{grid-template-columns:1fr 1fr 1fr}}
.step{{display:flex;align-items:center;gap:18px;text-align:left;background:{pal['panel']};border:1.5px solid {pal['line']};
 border-radius:22px;padding:calc(24px * var(--k)) 24px}}
.step .num{{flex:none;width:calc(64px * var(--k));height:calc(64px * var(--k));border-radius:50%;display:grid;place-items:center;
 font-weight:800;font-size:calc(30px * var(--k));background:linear-gradient(135deg,{pal['accent']},{pal['accent2']});color:{pal['btn_text']};
 box-shadow:0 0 0 6px {pal['accent']}22}}
.step b{{font-size:calc(29px * var(--k));font-weight:700;line-height:1.2}}
.step p{{font-size:calc(21px * var(--k));color:{pal['muted']};margin-top:4px}}
.before-after{{display:grid;grid-template-columns:1fr 64px 1fr;align-items:stretch;gap:10px;flex:1 1 auto}}
.ba{{border-radius:26px;padding:34px 30px;text-align:left;display:flex;flex-direction:column;gap:22px}}
.ba.bad{{background:rgba(255,255,255,{'.05' if pal['dark'] else '.6'});border:1.5px solid {pal['line']}}}
.ba.good{{background:linear-gradient(160deg,{pal['accent']}2e,{pal['accent2']}14);border:2px solid {pal['accent']}}}
.ba-t{{font-size:calc(40px * var(--k));font-weight:800;letter-spacing:-.02em}}
.ba.bad .ba-t{{color:{pal['muted']}}}.ba.good .ba-t{{color:{pal['accent2'] if pal['dark'] else pal['accent']}}}
.ba ul{{list-style:none;display:flex;flex-direction:column;gap:20px}}
.ba li{{display:flex;gap:14px;align-items:flex-start;font-size:calc(29px * var(--k));line-height:1.25;font-weight:600}}
.ba.bad li{{color:{pal['muted']}}}.ba.bad i{{color:#E26D5C}}.ba.good i{{color:{pal['accent2'] if pal['dark'] else pal['accent']}}}
.ba i{{flex:none;margin-top:2px}}
.ba-arrow{{display:grid;place-items:center;color:{pal['accent']}}}
.side{{flex:1 1 auto;min-height:var(--artmin,430px);display:grid;grid-template-columns:1.05fr .95fr;gap:24px;align-items:center;min-height:0}}
.side-l{{display:flex;flex-direction:column;gap:22px}}.side-r{{height:100%;min-height:0;display:flex}}
.cta{{display:flex;flex-direction:column;align-items:center;gap:12px}}
.btn{{display:inline-block;padding:calc(22px * var(--k)) 54px;border-radius:99px;font-weight:800;font-size:calc(32px * var(--k));
 background:linear-gradient(90deg,{pal['accent']},{pal['accent2']});color:{pal['btn_text']};box-shadow:0 16px 44px {pal['accent']}55}}
.note{{font-size:calc(22px * var(--k));color:{pal['muted']}}}
footer{{width:100%;display:flex;align-items:center;justify-content:space-between;gap:20px;padding-top:calc(18px * var(--k));
 border-top:1.5px solid {pal['line']};margin-top:auto}}
footer.centerlogo{{flex-direction:column;justify-content:center}}
.strip{{display:flex;flex-wrap:wrap;gap:12px 30px;justify-content:{'center' if centered else 'flex-start'};flex:1;
 font-size:calc(24px * var(--k));font-weight:600;color:{pal['ink']}}}
footer:not(.centerlogo) .strip{{justify-content:flex-start}}
.ct{{display:inline-flex;align-items:center;gap:10px}}.ct svg{{color:{pal['accent2'] if pal['dark'] else pal['accent']}}}
.ft{{letter-spacing:.04em}}
</style></head><body>
<div class="bg"></div>{decor}
<main id="L">{f'<div class="toprow">{top_logo}</div>' if top_logo else ''}{head}{middle}{cta}{footer}</main>
<script>
const fit = () => {{
  const L = document.getElementById('L'), hl = document.getElementById('hl');
  // too big = past the bottom, two blocks overlapping, or a column taller than its box
  const over = () => {{
    if (L.scrollHeight > {H} + 1) return true;
    const kids = [...L.children].filter(e => e.offsetHeight > 0);
    for (let i = 1; i < kids.length; i++)
      if (kids[i - 1].getBoundingClientRect().bottom > kids[i].getBoundingClientRect().top + 1) return true;
    for (const e of L.querySelectorAll('.side-l, .side, .items'))
      if (e.scrollHeight > e.clientHeight + 2) return true;
    const last = kids[kids.length - 1];
    return last && last.getBoundingClientRect().bottom > {H} - 40;
  }};
  let fs = 96;
  const lines = () => hl.getBoundingClientRect().height / (fs * 1.02);
  while ((lines() > 3.2 || over()) && fs > 54) {{ fs -= 3; hl.style.fontSize = fs + 'px'; }}
  const root = document.documentElement.style;
  let k = 1, artmin = 430;
  const setK = v => {{ k = +v.toFixed(2); root.setProperty('--k', k); }};
  // too much: first let the picture give way, then shrink the text
  while (over() && artmin > 240) {{ artmin -= 30; root.setProperty('--artmin', artmin + 'px'); }}
  while (over() && k > 0.66) setK(k - 0.04);
  // room to spare: grow the text and cards (the picture keeps its minimum)
  while (!over() && k < 1.5) setK(k + 0.04);
  if (over()) setK(k - 0.04);
  document.body.dataset.fit = JSON.stringify({{fs, k, over: over()}});
}};
document.fonts.ready.then(fit);  // measure with the real fonts, not the fallback
</script></body></html>"""


# ── 4. make it ──────────────────────────────────────────────────────────────
def wants_prompt_design(plan: dict) -> bool:
    """A real design brief (not just 'focus on pricing'): long enough, or it describes the poster."""
    p = (plan.get("user_prompt") or "").strip()
    return len(p) >= 60 or bool(re.search(r"\b(poster|headline|bullet|footer|button|logo|1080|4:5)\b", p, re.I))


def generate(plan: dict, day: date, item_id: int, product: dict | None, uploads: list[dict] | None = None) -> dict:
    brand = dict(company())
    prompt = plan.get("user_prompt") or ""
    progress.report("Reading your prompt", 20)
    spec = spec_from_prompt(prompt, brand, len(uploads or []))
    spec = brandfix.fix_obj(spec)
    pal = palette_for(spec, brand)
    work = storage.work_dir("post", item_id)
    logo = assets.brand_logo(brand)
    logo_file = None
    if logo:
        shutil.copy(logo["light" if pal["dark"] else "dark"], work / "logo.png")
        logo_file = "logo.png"
    shot_file = None
    for up in uploads or []:
        if not up.get("video"):
            shutil.copy(up["path"], work / "shot1.png")
            shot_file = "shot1.png"
            break
    progress.report(f"Designing the poster ({spec['scene'].replace('_', ' ')})", 45)
    html = build_html(spec, pal, logo_file, seed=item_id or 1, shot_file=shot_file)
    preview = work / "render.png"
    issues = post_designer.render_design(html, work, preview)
    if issues:
        log.info("prompt poster #%s layout notes: %s", item_id, issues[:5])
    out = storage.poster_path(day, item_id, {"topic": spec["headline"]}, "poster")
    Image.open(preview).convert("RGB").save(out, quality=94)
    storage.poster_source_path(out).write_text(post_designer.inline_assets(html, work), encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    tags = [t if t.startswith("#") else f"#{t}" for t in spec["hashtags"]]
    design = {"headline": spec["headline"], "format": "prompt_poster", "theme": spec["palette"] or "brand",
              "scene": spec["scene"], "product": (product or {}).get("name", "")}
    return {"copy": {"captions": brandfix.fix_captions(spec["captions"]), "hashtags": tags, **design},
            "media": out, "thumb": out, "hashtags": " ".join(tags), "format": "prompt_poster",
            "theme": spec["palette"] or "brand", "script_json": json.dumps({**design, "spec": spec}, ensure_ascii=False, indent=2)}

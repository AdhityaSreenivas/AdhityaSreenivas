#!/usr/bin/env python3
"""Render newsletter-styled light/dark SVG profile cards and interactive web edition.

Palette: Ferrari Red, Warm Beige, Ink Black, Espresso Brown, Crisp White,
Olive Green, and Deep Navy Blue.

Curated profile details come from data/profile.json; live activity and language
metrics are fetched from the GitHub GraphQL API. Uses the Python standard library
only so CI requires zero extra dependencies.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

from interactive_page import build_interactive_html

ROOT = Path(__file__).resolve().parent.parent
WIDTH = 880
PAD = 32
RIGHT = WIDTH - PAD

SERIF = "Georgia, 'Times New Roman', Times, serif"
SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"
ICON_URL = "https://cdn.jsdelivr.net/npm/simple-icons@15/icons/{slug}.svg"

SANS_ADVANCE = 0.53
SERIF_ADVANCE = 0.55
MONO_ADVANCE = 0.60
FIGURE_ADVANCE = {" ": 0.28, "/": 0.38, ",": 0.28, ".": 0.28}

THEMES = {
    "light": {
        "bg": "#F5EFE4",
        "panel": "#FCF9F2",
        "panel2": "#EAE0CC",
        "border": "#CBB99D",
        "ink_rule": "#2E2219",
        "text": "#121110",
        "soft": "#332820",
        "muted": "#6D5A47",
        "red": "#D40000",
        "navy": "#173054",
        "olive": "#556B2F",
        "brown": "#6F4E37",
        "chip": "#FCF9F2",
        "chip_border": "#C5B397",
        "empty": "#E3D9C4",
        "levels": ["#BAC69F", "#90A868", "#6B8442", "#4B6029"],
        "peak": "#D40000",
        "slices": ["#D40000", "#173054", "#556B2F", "#6F4E37", "#2B4F81", "#8C694D", "#7A9350", "#121110"],
        "shade_right": 0.85,
        "shade_left": 0.70,
        "shimmer": "#FFFFFF",
        "ink_invert": "#FCF9F2",
    },
    "dark": {
        "bg": "#10131A",
        "panel": "#161E2C",
        "panel2": "#20232C",
        "border": "#443A31",
        "ink_rule": "#E8DEC8",
        "text": "#FCF9F2",
        "soft": "#E5DBC7",
        "muted": "#A99B86",
        "red": "#EF2B2D",
        "navy": "#547EB8",
        "olive": "#88AA4E",
        "brown": "#B8845C",
        "chip": "#1B2332",
        "chip_border": "#4D4237",
        "empty": "#202735",
        "levels": ["#334121", "#4A5E2D", "#68823F", "#88AA4E"],
        "peak": "#EF2B2D",
        "slices": ["#EF2B2D", "#547EB8", "#88AA4E", "#B8845C", "#E8DEC8", "#2B4F81", "#68823F", "#FCF9F2"],
        "shade_right": 0.75,
        "shade_left": 0.57,
        "shimmer": "#F5EFE4",
        "ink_invert": "#121110",
    },
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    pullRequests { totalCount }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 20) { edges { size node { name } } }
      }
    }
  }
}
"""


# --------------------------------------------------------------------------
# Data fetching & metrics
# --------------------------------------------------------------------------


def fetch_github(token: str, login: str) -> dict:
    """Fetch public profile telemetry and contribution calendar via GraphQL."""
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "adhitya-dispatch-cards",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise RuntimeError(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def fetch_icon(slug: str) -> str | None:
    """Download a single-path SVG icon from pinned simple-icons@15 CDN."""
    try:
        with urllib.request.urlopen(ICON_URL.format(slug=slug), timeout=15) as response:
            svg = response.read().decode("utf-8")
    except (urllib.error.URLError, TimeoutError) as error:
        print(f"warning: icon '{slug}' unavailable ({error}); using monogram", file=sys.stderr)
        return None
    match = re.search(r'<path[^>]*\sd="([^"]+)"', svg)
    return match.group(1) if match else None


def activity_stats(days: list[tuple[str, int]]) -> dict:
    """Compute streaks, peak day, active day count, and average velocity."""
    counts = [count for _, count in days]
    best = run = 0
    for count in counts:
        run = run + 1 if count else 0
        best = max(best, run)

    index = len(counts) - 1
    if index >= 0 and counts[index] == 0:
        index -= 1
    current = 0
    while index >= 0 and counts[index] > 0:
        current += 1
        index -= 1

    total = sum(counts)
    active = sum(1 for c in counts if c > 0)
    peak = max(counts, default=0)
    peak_date = next((d for d, c in reversed(days) if c == peak), days[-1][0] if days else "")
    return {
        "total": total,
        "active": active,
        "current": current,
        "best": best,
        "peak": peak,
        "peak_date": peak_date,
        "avg": total / max(1, len(counts)),
        "start": days[0][0] if days else "",
        "end": days[-1][0] if days else "",
    }


def language_shares(repos: list[dict]) -> list[tuple[str, float]]:
    """Aggregate normalized byte shares across non-fork public repositories."""
    totals: dict[str, int] = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            totals[name] = totals.get(name, 0) + edge["size"]
    grand = sum(totals.values()) or 1
    ordered = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    return [(name, size / grand) for name, size in ordered]


# --------------------------------------------------------------------------
# Editorial SVG primitives & synchronized CSS animation builders
# --------------------------------------------------------------------------


def text(
    x: float,
    y: float,
    value: object,
    size: float,
    fill: str,
    *,
    mono: bool = False,
    serif: bool = False,
    weight: int | None = None,
    anchor: str | None = None,
    spacing: float | None = None,
    extra: str = "",
) -> str:
    cls = "mono" if mono else ("serif" if serif else "sans")
    attrs = [
        f'x="{x:.1f}"',
        f'y="{y:.1f}"',
        f'font-size="{size}"',
        f'fill="{fill}"',
        f'class="{cls}"',
    ]
    if weight:
        attrs.append(f'font-weight="{weight}"')
    if anchor:
        attrs.append(f'text-anchor="{anchor}"')
    if spacing:
        attrs.append(f'letter-spacing="{spacing}"')
    if extra:
        attrs.append(extra)
    return f'<text {" ".join(attrs)}>{escape(str(value))}</text>'


def width_of(value: str, size: float, mono: bool = False, serif: bool = False) -> float:
    adv = MONO_ADVANCE if mono else (SERIF_ADVANCE if serif else SANS_ADVANCE)
    return len(value) * size * adv


def figure_width(value: str, size: float) -> float:
    return sum(FIGURE_ADVANCE.get(ch, 0.57) for ch in value) * size


def wrap(value: str, size: float, width: float, mono: bool = False) -> list[str]:
    limit = max(8, int(width / (size * (MONO_ADVANCE if mono else SANS_ADVANCE))))
    lines: list[str] = []
    line = ""
    for word in value.split():
        candidate = f"{line} {word}".strip()
        if len(candidate) <= limit:
            line = candidate
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def wrap_drop_cap(value: str, size: float, narrow_w: float, wide_w: float, narrow_rows: int = 2) -> tuple[str, list[str], list[str]]:
    """Split opening drop-cap character, narrow lines beside box, and full-width lines below."""
    cap = value[0]
    words = value[1:].lstrip().split()
    narrow_limit = max(8, int(narrow_w / (size * SANS_ADVANCE)))
    wide_limit = max(8, int(wide_w / (size * SANS_ADVANCE)))
    narrow: list[str] = []
    wide: list[str] = []
    line = ""
    in_narrow = True

    for word in words:
        limit = narrow_limit if in_narrow else wide_limit
        candidate = f"{line} {word}".strip()
        if len(candidate) <= limit:
            line = candidate
        else:
            if in_narrow:
                narrow.append(line)
                if len(narrow) >= narrow_rows:
                    in_narrow = False
            else:
                wide.append(line)
            line = word
    if line:
        (narrow if in_narrow else wide).append(line)
    return cap, narrow, wide


def editorial_header(t: dict, section: str, right_tag: str, accent_key: str = "red") -> str:
    """Double newspaper rule header with animated Ferrari/Olive/Navy/Brown stamp dot."""
    col = t[accent_key]
    return (
        f'<path d="M{PAD} 26H{RIGHT}" stroke="{t["ink_rule"]}" stroke-width="1.8"/>'
        f'<path d="M{PAD} 30H{RIGHT}" stroke="{t["border"]}" stroke-width="0.9"/>'
        f'<rect x="{PAD}" y="38" width="8" height="8" rx="1.5" fill="{col}">'
        '<animate attributeName="opacity" values="1;0.4;1" dur="2.6s" repeatCount="indefinite"/>'
        "</rect>"
        + text(PAD + 16, 46, section, 11.5, col, mono=True, weight=700, spacing=1.5)
        + text(RIGHT, 46, right_tag, 10.5, t["muted"], mono=True, anchor="end", spacing=1.2)
        + f'<path d="M{PAD} 56H{RIGHT}" stroke="{t["border"]}" stroke-width="0.9"/>'
    )


def shade(color: str, factor: float) -> str:
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, round(c * factor))) for c in (r, g, b)))


def pretty_date(iso: str) -> str:
    if not iso:
        return ""
    day = dt.date.fromisoformat(iso)
    return f"{day.day} {day.strftime('%b %Y')}"


def cycle_dual_css(
    name: str,
    count: int,
    step: float,
    prop: str = "opacity",
    on_val: str = "1",
    off_val: str = "0",
    fade_pct: float = 1.6,
) -> str:
    """Zero-phase-drift CSS cycle: item 0 starts active at t=0, others enter cleanly at i*step."""
    total = count * step
    on = 100.0 / count
    fade = min(fade_pct, on / 5.0)
    return (
        f"@keyframes {name}0{{"
        f"0%{{{prop}:{on_val}}}"
        f"{on - fade:.2f}%{{{prop}:{on_val}}}"
        f"{on:.2f}%{{{prop}:{off_val}}}"
        f"{100.0 - fade:.2f}%{{{prop}:{off_val}}}"
        f"100%{{{prop}:{on_val}}}}}"
        f"@keyframes {name}N{{"
        f"0%{{{prop}:{off_val}}}"
        f"{fade:.2f}%{{{prop}:{on_val}}}"
        f"{on - fade:.2f}%{{{prop}:{on_val}}}"
        f"{on:.2f}%{{{prop}:{off_val}}}"
        f"100%{{{prop}:{off_val}}}}}"
        f".{name}0{{{prop}:{on_val};animation:{name}0 {total:.2f}s ease-in-out infinite}}"
        f".{name}N{{{prop}:{off_val};animation:{name}N {total:.2f}s ease-in-out infinite}}"
        f"@media (prefers-reduced-motion:reduce){{.{name}0,.{name}N{{animation:none}}.{name}0{{{prop}:{on_val}}}}}"
    )


def document(t: dict, height: int, body: str, title: str, css: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" role="img" aria-label="{escape(title)}">'
        f"<title>{escape(title)}</title>"
        f"<style>.sans{{font-family:{SANS}}}.serif{{font-family:{SERIF}}}.mono{{font-family:{MONO}}}{css}</style>"
        f'<clipPath id="card"><rect x="1" y="1" width="{WIDTH - 2}" height="{height - 2}" rx="12"/></clipPath>'
        f'<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="12" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1.2"/>'
        f'<g clip-path="url(#card)">{body}</g>'
        "</svg>"
    )


# --------------------------------------------------------------------------
# Broadsheet Cards
# --------------------------------------------------------------------------


def card_hero(p: dict, t: dict) -> str:
    """Newspaper Broadsheet Masthead + Editorial Rotary Press Compass."""
    height = 360
    cx, cy = 724, 194
    parts = [
        "<defs>"
        f'<pattern id="papergrid" width="20" height="20" patternUnits="userSpaceOnUse">'
        f'<circle cx="2" cy="2" r="0.9" fill="{t["border"]}" fill-opacity="0.6"/></pattern>'
        f'<linearGradient id="gridFade" x1="0" x2="1">'
        f'<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset="0.45" stop-color="#fff" stop-opacity="1"/></linearGradient>'
        f'<mask id="gridMask"><rect x="400" y="64" width="480" height="{height - 64}" fill="url(#gridFade)"/></mask>'
        "</defs>",
        f'<rect x="0" y="64" width="{WIDTH}" height="{height - 64}" fill="url(#papergrid)" mask="url(#gridMask)"/>',
    ]

    # Top Broadsheet Masthead Banner
    parts.append(f'<path d="M{PAD} 22H{RIGHT}" stroke="{t["ink_rule"]}" stroke-width="2.4"/>')
    parts.append(f'<path d="M{PAD} 26H{RIGHT}" stroke="{t["border"]}" stroke-width="0.9"/>')
    parts.append(text(PAD, 45, p.get("edition", "VOL. IV · ISSUE 29"), 10.5, t["muted"], mono=True, weight=700, spacing=1.2))
    parts.append(text(WIDTH / 2, 46, p.get("masthead", "THE ADHITYA DISPATCH"), 17, t["text"], serif=True, weight=700, anchor="middle", spacing=2.6))
    badge_lbl = p.get("badge", "LIVE EDITION · EST. 2025")
    badge_w_est = width_of(badge_lbl, 10.5, mono=True) + len(badge_lbl) * 1.1
    parts.append(
        f'<circle cx="{RIGHT - badge_w_est - 10:.1f}" cy="41" r="3.5" fill="{t["red"]}">'
        '<animate attributeName="opacity" values="1;0.3;1" dur="1.6s" repeatCount="indefinite"/></circle>'
        + text(RIGHT, 45, badge_lbl, 10.5, t["red"], mono=True, weight=700, anchor="end", spacing=1.1)
    )
    parts.append(f'<path d="M{PAD} 56H{RIGHT}" stroke="{t["border"]}" stroke-width="0.9"/>')
    parts.append(f'<path d="M{PAD} 60H{RIGHT}" stroke="{t["ink_rule"]}" stroke-width="2"/>')

    # Right Column Editorial Rotary Compass & Postage Stamps
    parts.append(f'<path d="M582 76V{height - 26}" stroke="{t["border"]}" stroke-dasharray="3 4"/>')
    parts.append(
        f'<circle cx="{cx}" cy="{cy}" r="96" fill="none" stroke="{t["navy"]}" stroke-opacity="0.4" stroke-dasharray="5 7">'
        f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="26s" repeatCount="indefinite"/>'
        "</circle>"
    )
    parts.append(
        f'<circle cx="{cx}" cy="{cy}" r="66" fill="none" stroke="{t["brown"]}" stroke-opacity="0.45" stroke-dasharray="3 5">'
        f'<animateTransform attributeName="transform" type="rotate" from="360 {cx} {cy}" to="0 {cx} {cy}" dur="16s" repeatCount="indefinite"/>'
        "</circle>"
    )
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="38" fill="none" stroke="{t["olive"]}" stroke-opacity="0.4"/>')

    # Ferrari Red wax-seal ripple
    for delay in ("0s", "1.4s"):
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="22" fill="none" stroke="{t["red"]}" stroke-width="1.5" opacity="0">'
            f'<animate attributeName="r" values="22;56" dur="2.8s" begin="{delay}" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.72;0" dur="2.8s" begin="{delay}" repeatCount="indefinite"/>'
            "</circle>"
        )

    # 4 Postage-Stamp Satellites
    satellites = [
        (cx - 82, cy - 52, "IoT", t["olive"], "0s", "2.4s", -3.5),
        (cx + 82, cy - 48, "AI", t["navy"], "0.6s", "2.7s", 3.5),
        (cx - 78, cy + 58, "WEB", t["brown"], "1.2s", "2.5s", 3.5),
        (cx + 80, cy + 56, "MIC", t["red"], "1.8s", "2.9s", -3.5),
    ]
    for sx, sy, tag, col, begin, dur, dy in satellites:
        ctrl_x = (cx + sx) / 2 + (14 if sy < cy else -14)
        ctrl_y = (cy + sy) / 2 + (-14 if sx < cx else 14)
        path_d = f"M{sx} {sy} Q{ctrl_x:.1f} {ctrl_y:.1f} {cx} {cy}"
        parts.append(f'<path d="{path_d}" fill="none" stroke="{col}" stroke-opacity="0.4" stroke-width="1.3"/>')
        parts.append(
            f'<circle r="3.2" fill="{col}">'
            f'<animateMotion path="{path_d}" dur="{dur}" begin="{begin}" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" dur="{dur}" begin="{begin}" repeatCount="indefinite"/>'
            "</circle>"
        )
        parts.append(
            f'<g><animateTransform attributeName="transform" type="translate" values="0,0;0,{dy};0,0" dur="3.4s" begin="{begin}" repeatCount="indefinite"/>'
            f'<rect x="{sx - 23}" y="{sy - 13}" width="46" height="26" rx="4" fill="{t["panel"]}" stroke="{col}" stroke-width="1.4" stroke-dasharray="3 1.5"/>'
            + text(sx, sy + 4, tag, 10.5, col, mono=True, weight=700, anchor="middle")
            + "</g>"
        )

    # Ferrari Red Press Seal Center
    parts.append(
        f'<circle cx="{cx}" cy="{cy}" r="24" fill="{t["red"]}" stroke="{t["ink_rule"]}" stroke-width="1.6"/>'
        f'<circle cx="{cx}" cy="{cy}" r="20" fill="none" stroke="{t["ink_invert"]}" stroke-opacity="0.5" stroke-dasharray="2 2"/>'
        + text(cx, cy + 5, "A·S", 13.5, "#FCF9F2", serif=True, weight=700, anchor="middle")
    )

    # Bottom-right Press Ticker Bars
    eq_x0, eq_base = 640, 330
    eq_colors = [t["red"], t["navy"], t["olive"], t["brown"]]
    for i in range(14):
        bx = eq_x0 + i * 12
        col = eq_colors[i % len(eq_colors)]
        h_min = 4 + (i % 3) * 2
        h_max = 12 + ((i * 5) % 14)
        dur = 0.95 + (i % 5) * 0.2
        parts.append(
            f'<rect x="{bx}" y="{eq_base - h_min}" width="6" height="{h_min}" rx="1.5" fill="{col}" fill-opacity="0.9">'
            f'<animate attributeName="height" values="{h_min};{h_max};{h_min}" dur="{dur:.2f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="y" values="{eq_base - h_min};{eq_base - h_max};{eq_base - h_min}" dur="{dur:.2f}s" repeatCount="indefinite"/>'
            "</rect>"
        )

    # Left Broadsheet Headline & Story
    parts.append(
        f'<rect x="{PAD}" y="78" width="166" height="22" rx="3" fill="{t["red"]}"/>'
        + text(PAD + 83, 93, "FRONT PAGE PROFILE", 10, "#FCF9F2", mono=True, weight=700, anchor="middle", spacing=1.1)
    )
    parts.append(text(PAD, 146, p["name"], 44, t["text"], serif=True, weight=700, spacing=-0.5))

    step = 3.2
    role_colors = [t["red"], t["navy"], t["olive"], t["brown"]]
    parts.append(text(PAD, 184, "LEAD:", 13.5, t["muted"], mono=True, weight=700))
    for i, role in enumerate(p["roles"]):
        col = role_colors[i % len(role_colors)]
        caret_x = PAD + 52 + width_of(role, 16, mono=True) + 6
        cls = "role0" if i == 0 else "roleN"
        parts.append(
            f'<g class="{cls}" style="animation-delay:{i * step:.2f}s">'
            + text(PAD + 52, 184, role, 16, col, mono=True, weight=700)
            + f'<rect x="{caret_x:.1f}" y="170" width="8" height="17" rx="1" fill="{col}">'
            '<animate attributeName="opacity" values="1;0;1" dur="0.9s" repeatCount="indefinite"/></rect>'
            "</g>"
        )

    parts.append(text(PAD, 218, p["tagline"], 14, t["soft"]))
    parts.append(f'<path d="M{PAD} 240H560" stroke="{t["ink_rule"]}" stroke-width="1.4"/>')
    parts.append(f'<path d="M{PAD} 244H560" stroke="{t["border"]}" stroke-width="0.8"/>')

    # 3-Column Front Page Highlights
    cols = [PAD, 202, 392]
    for idx, (x, item) in enumerate(zip(cols, p["highlights"])):
        col = t[item["accent"]]
        parts.append(
            f'<g class="kpi">'
            f'<rect x="{x}" y="262" width="28" height="3.5" rx="1" fill="{col}">'
            f'<animate attributeName="width" values="28;46;28" dur="3.6s" begin="{idx * 0.9:.1f}s" repeatCount="indefinite"/>'
            "</rect>"
            + text(x, 290, item["value"], 19.5, t["text"], serif=True, weight=700)
            + text(x, 312, item["label"], 10, t["muted"], mono=True, weight=600, spacing=1.0)
            + "</g>"
        )

    css = (
        cycle_dual_css("role", len(p["roles"]), step)
        + ".kpi{transition:transform 0.2s ease}.kpi:hover{transform:translateY(-2px)}"
    )
    return document(t, height, "".join(parts), f"{p['name']} — {', '.join(p['roles'])}", css)


def card_button(t: dict, kind: str) -> str:
    """Perforated editorial press stamp / clipping button."""
    width, height = 198, 46
    meta = {
        "dresume": ("DRESUME", "red"),
        "email": ("EMAIL ME", "navy"),
        "github": ("ALL REPOS", "olive"),
        "interactive": ("LIVE HOVER", "brown"),
    }[kind]
    caption, accent_key = meta
    col = t[accent_key]

    if kind == "dresume":
        glyph = (
            f'<rect x="16" y="13" width="20" height="20" rx="3" fill="{col}" fill-opacity="0.14" stroke="{col}" stroke-width="1.5"/>'
            + text(26, 27.5, "CV", 10, col, mono=True, weight=700, anchor="middle")
        )
    elif kind == "email":
        glyph = (
            f'<rect x="16" y="15" width="20" height="15" rx="2.5" fill="none" stroke="{col}" stroke-width="1.7"/>'
            f'<path d="M17.5 16.5L26 23.5L34.5 16.5" fill="none" stroke="{col}" stroke-width="1.7" stroke-linecap="round"/>'
        )
    elif kind == "github":
        glyph = (
            f'<circle cx="26" cy="23" r="9.5" fill="{col}" fill-opacity="0.14" stroke="{col}" stroke-width="1.6"/>'
            f'<path d="M22 21.5L26 18.5L30 21.5V27H22Z" fill="none" stroke="{col}" stroke-width="1.5" stroke-linejoin="round"/>'
        )
    else:
        glyph = (
            f'<circle cx="26" cy="23" r="5" fill="{t["red"]}">'
            '<animate attributeName="r" values="4.2;5.8;4.2" dur="1.8s" repeatCount="indefinite"/></circle>'
            f'<circle cx="26" cy="23" r="6" fill="none" stroke="{t["red"]}">'
            '<animate attributeName="r" values="5;12" dur="1.8s" repeatCount="indefinite"/>'
            '<animate attributeName="opacity" values="0.8;0" dur="1.8s" repeatCount="indefinite"/></circle>'
        )

    shimmer_delay = {"dresume": "0s", "email": "1.0s", "github": "2.0s", "interactive": "3.0s"}[kind]
    css = (
        f".sans{{font-family:{SANS}}}.mono{{font-family:{MONO}}}"
        f".btn-root{{cursor:pointer;transition:transform 0.2s ease}}"
        f".btn-root:hover{{transform:translateY(-1px)}}"
        f".btn-frame{{transition:stroke 0.2s ease}}"
        f".btn-root:hover .btn-frame{{stroke:{col}}}"
        f".btn-arrow{{transition:transform 0.2s ease}}"
        f".btn-root:hover .btn-arrow{{transform:translate(2px,-2px)}}"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{caption.title()}"><title>{caption.title()}</title>'
        f"<style>{css}</style>"
        "<defs>"
        f'<linearGradient id="shine-{kind}" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{col}" stop-opacity="0"/>'
        f'<stop offset="0.5" stop-color="{col}" stop-opacity="0.22"/>'
        f'<stop offset="1" stop-color="{col}" stop-opacity="0"/>'
        "</linearGradient>"
        f'<clipPath id="pill-{kind}"><rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="8"/></clipPath>'
        "</defs>"
        '<g class="btn-root">'
        f'<rect class="btn-frame" x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="8" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1.2"/>'
        f'<rect x="3.5" y="3.5" width="{width - 7}" height="{height - 7}" rx="6" fill="none" stroke="{col}" stroke-opacity="0.35" stroke-dasharray="3 2"/>'
        f'<g clip-path="url(#pill-{kind})">'
        f'<rect x="-70" y="0" width="68" height="{height}" fill="url(#shine-{kind})">'
        f'<animate attributeName="x" values="-70;{width + 30};{width + 30}" keyTimes="0;0.38;1" dur="4.2s" begin="{shimmer_delay}" repeatCount="indefinite"/>'
        "</rect></g>"
        + glyph
        + text(46, 28, caption, 11.8, t["text"], mono=True, weight=700, spacing=1.2)
        + f'<text x="{width - 16}" y="28" font-size="14" fill="{col}" class="sans btn-arrow" text-anchor="end">↗</text>'
        "</g></svg>"
    )


def card_about(p: dict, t: dict) -> str:
    """Broadsheet Editor's Note with Drop-Cap, Pull Quote & Animated Desk Briefs."""
    parts = [editorial_header(t, "SECTION I · EDITOR'S NOTE", "DESK TELEMETRY · RESUME", "red")]

    cap, narrow, wide = wrap_drop_cap(p["about"], 15, 434, 496, narrow_rows=2)
    # Classic Framed Editorial Drop-Cap
    parts.append(
        f'<rect x="{PAD}" y="78" width="46" height="46" rx="4" fill="{t["red"]}" stroke="{t["ink_rule"]}" stroke-width="1.4"/>'
        + text(PAD + 23, 112, cap, 32, "#FCF9F2", serif=True, weight=700, anchor="middle")
    )
    y = 95
    for line in narrow:
        parts.append(text(PAD + 58, y, line, 15, t["soft"]))
        y += 24
    y = max(y, 146)
    for line in wide:
        parts.append(text(PAD, y, line, 15, t["soft"]))
        y += 24

    y += 14
    ethos_lines = wrap(p["ethos"], 13.5, 456)
    box_h = 26 + len(ethos_lines) * 20
    parts.append(
        "<defs>"
        f'<linearGradient id="ethosShine" x1="0" x2="1">'
        f'<stop offset="0" stop-color="{t["brown"]}" stop-opacity="0"/>'
        f'<stop offset="0.5" stop-color="{t["brown"]}" stop-opacity="0.16"/>'
        f'<stop offset="1" stop-color="{t["brown"]}" stop-opacity="0"/>'
        "</linearGradient>"
        f'<clipPath id="ethosClip"><rect x="{PAD}" y="{y}" width="496" height="{box_h}" rx="6"/></clipPath>'
        "</defs>"
        f'<rect x="{PAD}" y="{y}" width="496" height="{box_h}" rx="6" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1.2"/>'
        f'<g clip-path="url(#ethosClip)">'
        f'<rect x="{PAD - 140}" y="{y}" width="140" height="{box_h}" fill="url(#ethosShine)">'
        f'<animate attributeName="x" values="{PAD - 140};{PAD + 520};{PAD + 520}" keyTimes="0;0.45;1" dur="5.2s" repeatCount="indefinite"/>'
        "</rect></g>"
        f'<rect x="{PAD}" y="{y}" width="4.5" height="{box_h}" rx="1.5" fill="{t["red"]}"/>'
    )
    ey = y + 23
    for line in ethos_lines:
        parts.append(text(PAD + 18, ey, line, 13.5, t["text"], serif=True, weight=700))
        ey += 20
    left_end = y + box_h

    x0 = 582
    ry = 86
    dot_keys = ["red", "navy", "olive", "brown"]
    step = 2.8
    count = len(p["now"])
    for idx, item in enumerate(p["now"]):
        col = t[dot_keys[idx % len(dot_keys)]]
        cls = "tel0" if idx == 0 else "telN"
        row_start = ry - 13
        lines = wrap(item["value"], 13.5, RIGHT - x0)
        row_h = 20 + len(lines) * 19 + 6
        parts.append(
            f'<rect class="{cls}" style="animation-delay:{idx * step:.2f}s" '
            f'x="{x0 - 12}" y="{row_start}" width="{RIGHT - x0 + 18}" height="{row_h}" rx="6" '
            f'fill="{t["panel"]}" stroke="{col}" stroke-width="1.3"/>'
        )
        parts.append(
            f'<rect x="{x0}" y="{ry - 8}" width="7" height="7" rx="1.5" fill="{col}">'
            f'<animate attributeName="opacity" values="0.45;1;0.45" dur="{count * step:.1f}s" begin="{idx * step:.1f}s" repeatCount="indefinite"/>'
            "</rect>"
        )
        parts.append(text(x0 + 14, ry, item["label"], 11, col, mono=True, weight=700, spacing=1.3))
        ry += 19
        for line in lines:
            parts.append(text(x0, ry, line, 13.5, t["text"]))
            ry += 19
        ry += 12
    right_end = ry - 12

    height = int(max(left_end, right_end) + 28)
    parts.append(f'<path d="M554 74V{height - 26}" stroke="{t["border"]}" stroke-dasharray="3 3"/>')
    css = cycle_dual_css("tel", count, step, prop="opacity", on_val="0.95", off_val="0")
    return document(t, height, "".join(parts), f"About {p['name']}: {p['about']}", css)


def card_work(p: dict, t: dict) -> str:
    """Clock-locked Broadsheet Dispatches Index + Synchronized Spotlight Brief."""
    height = 514
    projects = p["projects"]
    count = len(projects)
    step = 4.2
    total = count * step
    accents = [t["red"], t["navy"], t["olive"], t["brown"], t["red"]]

    parts = [editorial_header(t, "SECTION II · FEATURED DISPATCHES", "CLICK LINKS BELOW FOR LIVE DEMOS & CODE ↗", "navy")]

    card_w = 468
    card_h = 66
    gap = 14
    start_y = 84
    for i, proj in enumerate(projects):
        y = start_y + i * (card_h + gap)
        col = accents[i % len(accents)]
        slide_cls = "mslide0" if i == 0 else "mslideN"
        hl_cls = "mhl0" if i == 0 else "mhlN"
        delay = f"animation-delay:{i * step:.2f}s"
        tag_preview = " · ".join(proj["tags"][:3])
        status_txt = "LIVE ↗" if proj.get("live") else "CODE ↗"

        parts.append(
            f'<g class="mwrap">'
            f'<g class="{slide_cls}" style="{delay}">'
            f'<rect class="mcard" x="{PAD}" y="{y}" width="{card_w}" height="{card_h}" rx="7" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1.2"/>'
            f'<rect class="{hl_cls}" style="{delay}" x="{PAD}" y="{y}" width="{card_w}" height="{card_h}" rx="7" fill="none" stroke="{col}" stroke-width="2"/>'
            f'<rect class="{hl_cls}" style="{delay}" x="{PAD}" y="{y}" width="5" height="{card_h}" rx="1.5" fill="{col}"/>'
            f'<rect x="{PAD + 16}" y="{y + 18}" width="32" height="30" rx="4" fill="{t["panel2"]}" stroke="{t["border"]}"/>'
            + text(PAD + 32, y + 37, f"{i + 1:02d}", 12, col, mono=True, weight=700, anchor="middle")
            + text(PAD + 60, y + 30, proj["name"], 17.5, t["text"], serif=True, weight=700)
            + text(PAD + 60, y + 49, tag_preview, 11, t["muted"], mono=True)
            + text(PAD + card_w - 18, y + 37, status_txt, 11, col, mono=True, weight=700, anchor="end")
            + "</g></g>"
        )

    parts.append(f'<path d="M536 78V{height - 28}" stroke="{t["border"]}" stroke-dasharray="3 3"/>')

    x0 = 562
    pane_w = RIGHT - x0
    parts.append(f'<rect x="{x0}" y="86" width="{pane_w}" height="4" rx="2" fill="{t["empty"]}"/>')

    for i, proj in enumerate(projects):
        col = accents[i % len(accents)]
        delay = f"animation-delay:{i * step:.2f}s"
        pbar_cls = "pbar0" if i == 0 else "pbarN"
        parts.append(
            f'<g transform="translate({x0} 86)">'
            f'<rect class="{pbar_cls}" style="{delay}" x="0" y="0" width="{pane_w}" height="4" rx="2" fill="{col}"/>'
            "</g>"
        )

        panel_cls = "panel0" if i == 0 else "panelN"
        group = [text(x0, 116, f"DISPATCH {i + 1:02d} / {count:02d}", 11.5, col, mono=True, weight=700, spacing=1.3)]
        if proj.get("live"):
            group.append(
                f'<rect x="{RIGHT - 64}" y="100" width="64" height="22" rx="4" fill="{t["red"]}"/>'
                f'<circle cx="{RIGHT - 51}" cy="111" r="3" fill="#FCF9F2">'
                '<animate attributeName="opacity" values="1;0.3;1" dur="1.5s" repeatCount="indefinite"/></circle>'
                + text(RIGHT - 12, 115, "LIVE", 10.5, "#FCF9F2", mono=True, weight=700, anchor="end")
            )
        group.append(text(x0, 156, proj["name"], 26, t["text"], serif=True, weight=700))

        metric_y = 170
        group.append(
            f'<rect x="{x0}" y="{metric_y}" width="{pane_w}" height="28" rx="5" fill="{t["panel"]}" stroke="{t["border"]}"/>'
            f'<rect x="{x0}" y="{metric_y}" width="3.5" height="28" rx="1" fill="{col}"/>'
            + text(x0 + 14, metric_y + 18, proj["metric"], 10.5, col, mono=True, weight=700)
        )

        y = 222
        for line in wrap(proj["summary"], 14, pane_w):
            group.append(text(x0, y, line, 14, t["soft"]))
            y += 22

        ty = y + 10
        tx = x0
        for tag in proj["tags"]:
            pill = width_of(tag, 11, mono=True) + 20
            if tx + pill > RIGHT:
                tx = x0
                ty += 31
            group.append(
                f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{pill:.1f}" height="24" rx="4" '
                f'fill="{t["chip"]}" stroke="{t["chip_border"]}"/>'
                + text(tx + pill / 2, ty + 16, tag, 11, t["soft"], mono=True, anchor="middle")
            )
            tx += pill + 8

        cta = "READ LIVE DEMO + SOURCE ↗" if proj.get("live") else "READ FULL SOURCE ON GITHUB ↗"
        group.append(text(x0, height - 36, cta, 11.5, col, mono=True, weight=700, spacing=1.1))
        parts.append(f'<g class="{panel_cls}" style="{delay}">{"".join(group)}</g>')

    on = 100.0 / count
    fade = 1.5
    css = (
        cycle_dual_css("panel", count, step, prop="opacity", on_val="1", off_val="0", fade_pct=fade)
        + cycle_dual_css("mhl", count, step, prop="opacity", on_val="1", off_val="0", fade_pct=fade)
        + f"@keyframes mslide0{{0%{{transform:translateX(14px)}}{on - fade:.2f}%{{transform:translateX(14px)}}{on:.2f}%{{transform:translateX(0)}}{100 - fade:.2f}%{{transform:translateX(0)}}100%{{transform:translateX(14px)}}}}"
        + f"@keyframes mslideN{{0%{{transform:translateX(0)}}{fade:.2f}%{{transform:translateX(14px)}}{on - fade:.2f}%{{transform:translateX(14px)}}{on:.2f}%{{transform:translateX(0)}}100%{{transform:translateX(0)}}}}"
        + f".mslide0{{transform:translateX(14px);animation:mslide0 {total:.2f}s ease-in-out infinite}}"
        + f".mslideN{{transform:translateX(0);animation:mslideN {total:.2f}s ease-in-out infinite}}"
        + f"@keyframes pbar{{0%{{transform:scaleX(0);opacity:1}}{on - 0.6:.2f}%{{transform:scaleX(1);opacity:1}}{on:.2f}%{{transform:scaleX(1);opacity:0}}{on + 0.02:.2f}%{{transform:scaleX(0);opacity:0}}100%{{transform:scaleX(0);opacity:0}}}}"
        + f".pbar0,.pbarN{{transform-origin:0 0;transform:scaleX(0);opacity:0;animation:pbar {total:.2f}s linear infinite}}"
        + ".mwrap{transition:transform 0.25s ease}.mwrap:hover{transform:translateX(8px)}"
        + "@media (prefers-reduced-motion:reduce){.mslide0,.mslideN,.pbar0,.pbarN{animation:none}.mslide0{transform:translateX(14px)}.pbar0{transform:scaleX(1);opacity:1}}"
    )
    names = ", ".join(pr["name"] for pr in projects)
    return document(t, height, "".join(parts), f"Featured projects: {names}", css)


def card_stage(p: dict, t: dict) -> str:
    """2x2 broadsheet feature grid with sequential spotlight lift & editorial emblems."""
    height = 324
    parts = [editorial_header(t, "SECTION III · ON STAGE, HONORS & CAMPUS PRESS", "PITCH · RESEARCH · DEBATE · THEATRE", "brown")]
    tile_w = (WIDTH - PAD * 2 - 16) / 2
    tile_h = 104
    items = p["stage"]
    count = len(items)
    step = 3.2
    total = count * step

    for i, item in enumerate(items):
        col_i, row_i = i % 2, i // 2
        x = PAD + col_i * (tile_w + 16)
        y = 78 + row_i * (tile_h + 14)
        col = t[item["accent"]]
        lift_cls = "stlift0" if i == 0 else "stliftN"
        hl_cls = "sthl0" if i == 0 else "sthlN"
        delay = f"animation-delay:{i * step:.2f}s"

        parts.append(
            f'<g class="stcard">'
            f'<g class="{lift_cls}" style="{delay}">'
            f'<rect x="{x:.1f}" y="{y}" width="{tile_w:.1f}" height="{tile_h}" rx="7" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1.2"/>'
            f'<rect class="{hl_cls}" style="{delay}" x="{x:.1f}" y="{y}" width="{tile_w:.1f}" height="{tile_h}" rx="7" fill="none" stroke="{col}" stroke-width="2"/>'
            f'<rect x="{x:.1f}" y="{y}" width="4.5" height="{tile_h}" rx="1.5" fill="{col}"/>'
            + text(x + 18, y + 25, item["kicker"], 10.5, col, mono=True, weight=700, spacing=1.2)
            + text(x + 18, y + 48, item["title"], 18, t["text"], serif=True, weight=700)
        )
        dy = y + 69
        for line in wrap(item["detail"], 12.5, tile_w - 42):
            parts.append(text(x + 18, dy, line, 12.5, t["soft"]))
            dy += 17

        ix, iy = x + tile_w - 28, y + 28
        if i == 0:
            parts.append(
                f'<circle cx="{ix}" cy="{iy}" r="4" fill="{col}"/>'
                f'<circle cx="{ix}" cy="{iy}" r="5" fill="none" stroke="{col}">'
                '<animate attributeName="r" values="5;15" dur="2.2s" repeatCount="indefinite"/>'
                '<animate attributeName="opacity" values="0.85;0" dur="2.2s" repeatCount="indefinite"/></circle>'
            )
        elif i == 1:
            star = f"M{ix} {iy - 9} L{ix + 2.5} {iy - 2.5} L{ix + 9} {iy} L{ix + 2.5} {iy + 2.5} L{ix} {iy + 9} L{ix - 2.5} {iy + 2.5} L{ix - 9} {iy} L{ix - 2.5} {iy - 2.5}Z"
            parts.append(
                f'<path d="{star}" fill="{col}">'
                f'<animateTransform attributeName="transform" type="rotate" from="0 {ix} {iy}" to="360 {ix} {iy}" dur="8s" repeatCount="indefinite"/>'
                "</path>"
            )
        elif i == 2:
            parts.append(f'<circle cx="{ix}" cy="{iy}" r="10" fill="none" stroke="{col}" stroke-opacity="0.5"/>')
            parts.append(
                f'<circle cx="{ix + 10}" cy="{iy}" r="3.2" fill="{col}">'
                f'<animateTransform attributeName="transform" type="rotate" from="0 {ix} {iy}" to="360 {ix} {iy}" dur="3.4s" repeatCount="indefinite"/>'
                "</circle>"
            )
        else:
            for b in range(4):
                bx = ix - 9 + b * 5
                parts.append(
                    f'<rect x="{bx}" y="{iy - 2}" width="3" height="6" rx="1" fill="{col}">'
                    f'<animate attributeName="height" values="4;15;4" dur="{0.8 + b * 0.18:.2f}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="y" values="{iy + 2};{iy - 9};{iy + 2}" dur="{0.8 + b * 0.18:.2f}s" repeatCount="indefinite"/>'
                    "</rect>"
                )
        parts.append("</g></g>")

    on = 100.0 / count
    fade = 2.5
    css = (
        cycle_dual_css("sthl", count, step, prop="opacity", on_val="1", off_val="0", fade_pct=fade)
        + f"@keyframes stlift0{{0%{{transform:translateY(-4px)}}{on - fade:.2f}%{{transform:translateY(-4px)}}{on:.2f}%{{transform:translateY(0)}}{100 - fade:.2f}%{{transform:translateY(0)}}100%{{transform:translateY(-4px)}}}}"
        + f"@keyframes stliftN{{0%{{transform:translateY(0)}}{fade:.2f}%{{transform:translateY(-4px)}}{on - fade:.2f}%{{transform:translateY(-4px)}}{on:.2f}%{{transform:translateY(0)}}100%{{transform:translateY(0)}}}}"
        + f".stlift0{{transform:translateY(-4px);animation:stlift0 {total:.2f}s ease-in-out infinite}}"
        + f".stliftN{{transform:translateY(0);animation:stliftN {total:.2f}s ease-in-out infinite}}"
        + ".stcard{transition:transform 0.2s ease}.stcard:hover{transform:translateY(-4px)}"
        + "@media (prefers-reduced-motion:reduce){.stlift0,.stliftN{animation:none}.stlift0{transform:none}}"
    )
    titles = "; ".join(f"{item['title']}: {item['detail']}" for item in items)
    return document(t, height, "".join(parts), f"Stage, awards and leadership: {titles}", css)


def card_stack(p: dict, t: dict, icons: dict[str, str | None]) -> str:
    """4x6 Press-Stamp tech stack grid with diagonal wave cascade & Beat coverage pills."""
    parts = [editorial_header(t, "SECTION IV · TYPESETTING & ENGINEERING STACK", "TOOLS · FRAMEWORKS · PROTOCOLS", "olive")]
    tile = 54
    x0 = 186
    cols = 6
    gap = (RIGHT - x0 - cols * tile) / (cols - 1)
    row_colors = [t["red"], t["navy"], t["olive"], t["brown"]]
    y = 82

    for r_idx, group in enumerate(p["stack"]):
        col = row_colors[r_idx % len(row_colors)]
        parts.append(text(PAD, y + 32, group["group"], 11, col, mono=True, weight=700, spacing=1.3))
        for j, item in enumerate(group["items"]):
            x = x0 + j * (tile + gap)
            delay = (r_idx + j) * 0.28
            parts.append(
                f'<g class="stile">'
                f'<g class="twave" style="animation-delay:{delay:.2f}s">'
                f'<rect x="{x:.1f}" y="{y}" width="{tile}" height="{tile}" rx="7" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="1.2"/>'
                f'<rect class="tglow" style="animation-delay:{delay:.2f}s" x="{x:.1f}" y="{y}" width="{tile}" height="{tile}" rx="7" fill="none" stroke="{col}" stroke-width="1.8"/>'
            )
            path = icons.get(item["icon"]) if item["icon"] else None
            if path:
                scale = 25 / 24
                parts.append(
                    f'<path transform="translate({x + 14.5:.1f} {y + 14.5}) scale({scale:.4f})" d="{path}" fill="{col}"/>'
                )
            else:
                parts.append(
                    text(x + tile / 2, y + tile / 2 + 5, item["name"][:3].upper(), 13, col, mono=True, weight=700, anchor="middle")
                )
            parts.append(text(x + tile / 2, y + tile + 17, item["name"], 11, t["muted"], anchor="middle"))
            parts.append("</g></g>")
        y += tile + 42

    y += 4
    parts.append(f'<path d="M{PAD} {y}H{RIGHT}" stroke="{t["border"]}" stroke-dasharray="3 3"/>')
    y += 28
    parts.append(text(PAD, y + 4, "BEAT & FOCUS", 10.5, t["muted"], mono=True, weight=700, spacing=1.2))
    x = x0
    row_y = y - 14
    for d_idx, domain in enumerate(p["domains"]):
        pill = width_of(domain, 12) + 32
        if x + pill > RIGHT:
            x = x0
            row_y += 36
        d_col = row_colors[d_idx % len(row_colors)]
        parts.append(
            f'<rect x="{x:.1f}" y="{row_y:.1f}" width="{pill:.1f}" height="27" rx="4" '
            f'fill="{t["chip"]}" stroke="{t["chip_border"]}"/>'
            f'<rect x="{x + 10:.1f}" y="{row_y + 11:.1f}" width="5" height="5" rx="1" fill="{d_col}">'
            f'<animate attributeName="opacity" values="0.45;1;0.45" dur="3.2s" begin="{d_idx * 0.25:.2f}s" repeatCount="indefinite"/>'
            "</rect>"
            + text(x + 19 + (pill - 19) / 2, row_y + 17.5, domain, 12, t["soft"], anchor="middle")
        )
        x += pill + 8

    height = int(row_y + 27 + PAD)
    css = (
        "@keyframes twave{0%,100%{transform:translateY(0)}14%{transform:translateY(-5px)}28%{transform:translateY(0)}}"
        "@keyframes tglow{0%,100%{opacity:0}14%{opacity:0.95}28%{opacity:0}}"
        ".twave{animation:twave 4.8s ease-in-out infinite}"
        ".tglow{opacity:0;animation:tglow 4.8s ease-in-out infinite}"
        ".stile{transition:transform 0.2s ease}.stile:hover{transform:translateY(-4px)}"
        "@media (prefers-reduced-motion:reduce){.twave,.tglow{animation:none}}"
    )
    names = ", ".join(item["name"] for group in p["stack"] for item in group["items"])
    return document(t, height, "".join(parts), f"Tech stack: {names}", css)


def card_activity(p: dict, t: dict, days: list[tuple[str, int]], stats: dict) -> str:
    """Isometric 3D Olive-Green contribution skyline with Ferrari Red peak beacon."""
    height = 446
    first_day = dt.date.fromisoformat(days[0][0])
    start = first_day - dt.timedelta(days=(first_day.weekday() + 1) % 7)
    cells = []
    for iso, count in days:
        offset = (dt.date.fromisoformat(iso) - start).days
        cells.append((offset // 7, offset % 7, count, iso))

    week_axis = (1.0, 0.46)
    day_axis = (-0.82, 0.42)
    tallest = 9.0
    max_count = max(count for *_, count, _ in cells) or 1
    nonzero = sorted(count for *_, count, _ in cells if count)

    def level_color(count: int) -> str:
        if count == stats["peak"] and count > 0:
            return t["peak"]
        rank = sum(1 for value in nonzero if value < count) / max(1, len(nonzero))
        return t["levels"][min(3, int(rank * 4))]

    def project(x: float, y: float, h: float) -> tuple[float, float]:
        return (x * week_axis[0] + y * day_axis[0], x * week_axis[1] + y * day_axis[1] - h)

    prisms = []
    for wx, wy, count, iso in cells:
        h = 0.18 + tallest * (count / max_count) ** 0.55 if count else 0.18
        prisms.append((wx, wy, h, count, iso))

    gap = 0.14
    points = []
    for wx, wy, h, *_ in prisms:
        for px, py in ((wx + gap, wy + gap), (wx + 1 - gap, wy + 1 - gap), (wx + 1 - gap, wy + gap), (wx + gap, wy + 1 - gap)):
            points.append(project(px, py, 0))
            points.append(project(px, py, h))

    min_x, max_x = min(x for x, _ in points), max(x for x, _ in points)
    min_y, max_y = min(y for _, y in points), max(y for _, y in points)
    box = (PAD + 4, 80, 560, 378)
    scale = min((box[2] - box[0]) / (max_x - min_x), (box[3] - box[1]) / (max_y - min_y))
    off_x = box[0] + ((box[2] - box[0]) - (max_x - min_x) * scale) / 2 - min_x * scale
    off_y = box[1] + ((box[3] - box[1]) - (max_y - min_y) * scale) / 2 - min_y * scale

    def screen_xy(x: float, y: float, h: float) -> tuple[float, float]:
        sx, sy = project(x, y, h)
        return sx * scale + off_x, sy * scale + off_y

    def screen(x: float, y: float, h: float) -> str:
        sx, sy = screen_xy(x, y, h)
        return f"{sx:.1f},{sy:.1f}"

    parts = [editorial_header(t, "SECTION V · 52-WEEK PRINT LOG", "CONTRIBUTION LEDGER · LIVE GRAPHQL", "olive")]
    order = sorted(prisms, key=lambda prism: (prism[0] * week_axis[1] + prism[1] * day_axis[1], prism[0]))
    peak_beacon = None

    for wx, wy, h, count, iso in order:
        x1, x2, y1, y2 = wx + gap, wx + 1 - gap, wy + gap, wy + 1 - gap
        top = level_color(count) if count else t["empty"]
        right_face = f"{screen(x2, y1, h)} {screen(x2, y2, h)} {screen(x2, y2, 0)} {screen(x2, y1, 0)}"
        left_face = f"{screen(x1, y2, h)} {screen(x2, y2, h)} {screen(x2, y2, 0)} {screen(x1, y2, 0)}"
        top_face = f"{screen(x1, y1, h)} {screen(x2, y1, h)} {screen(x2, y2, h)} {screen(x1, y2, h)}"
        is_peak = count > 0 and count == stats["peak"]
        if is_peak:
            peak_beacon = screen_xy((x1 + x2) / 2, (y1 + y2) / 2, h)

        if count > 0:
            delay = (wx * 0.08 + wy * 0.14) % 3.2
            parts.append(f'<g class="tower" style="animation-delay:{delay:.2f}s">')
        parts.append(f'<polygon points="{right_face}" fill="{shade(top, t["shade_right"])}"/>')
        parts.append(f'<polygon points="{left_face}" fill="{shade(top, t["shade_left"])}"/>')
        parts.append(f'<polygon points="{top_face}" fill="{top}"/>')
        if count > 0:
            parts.append("</g>")

    if peak_beacon:
        px, py = peak_beacon
        parts.append(
            f'<circle cx="{px:.1f}" cy="{py - 14:.1f}" r="3.5" fill="{t["peak"]}">'
            f'<animate attributeName="cy" values="{py - 12:.1f};{py - 20:.1f};{py - 12:.1f}" dur="2.2s" repeatCount="indefinite"/>'
            "</circle>"
            f'<circle cx="{px:.1f}" cy="{py - 14:.1f}" r="4" fill="none" stroke="{t["peak"]}" stroke-width="1.4">'
            f'<animate attributeName="r" values="4;16" dur="2.2s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.85;0" dur="2.2s" repeatCount="indefinite"/>'
            "</circle>"
        )

    x0 = 602
    parts.append(f'<path d="M578 78V370" stroke="{t["border"]}" stroke-dasharray="3 3"/>')
    parts.append(
        f'<rect x="{x0}" y="84" width="7" height="7" rx="1.5" fill="{t["red"]}"/>'
        + text(x0 + 14, 92, "LAST 12 MONTHS", 11.5, t["red"], mono=True, weight=700, spacing=1.3)
    )

    def stat(y: int, caption: str, value: str, suffix: str) -> list[str]:
        out = [text(x0, y, caption, 10.5, t["muted"], mono=True, weight=600, spacing=1.2)]
        out.append(text(x0, y + 38, value, 34, t["text"], serif=True, weight=700))
        if suffix:
            out.append(text(x0 + figure_width(value, 34) + 14, y + 38, suffix, 13.5, t["muted"]))
        return out

    parts += stat(130, "CONTRIBUTIONS", f"{stats['total']:,}", f"{stats['active']} active days")
    parts += stat(208, "STREAK  CURRENT / BEST", f"{stats['current']} / {stats['best']}", "days")
    peak_label = f"on {pretty_date(stats['peak_date'])}" if stats["peak"] else "no activity yet"
    parts += stat(286, "PEAK DAY", str(stats["peak"]), peak_label)
    parts.append(text(x0, 364, "AVG / DAY", 10.5, t["muted"], mono=True, weight=600, spacing=1.2))
    parts.append(text(x0 + 96, 364, f"{stats['avg']:.2f}", 14, t["olive"], mono=True, weight=700))

    parts.append(text(PAD, 402, f"@{p['login'].upper()}", 14.5, t["text"], serif=True, weight=700, spacing=0.6))
    parts.append(text(PAD, 426, "less", 11, t["muted"], mono=True))
    for i, color in enumerate(t["levels"] + [t["peak"]]):
        parts.append(f'<rect x="{PAD + 38 + i * 15}" y="416" width="11" height="11" rx="2" fill="{color}"/>')
    parts.append(text(PAD + 38 + 5 * 15 + 4, 426, "more", 11, t["muted"], mono=True))
    span = f"{pretty_date(stats['start'])} → {pretty_date(stats['end'])}"
    parts.append(text(RIGHT, 426, span, 11, t["muted"], mono=True, anchor="end"))

    css = (
        "@keyframes towerwave{0%,100%{transform:translateY(0);opacity:1}50%{transform:translateY(-3.5px);opacity:0.9}}"
        ".tower{animation:towerwave 3.4s ease-in-out infinite}"
        "@media (prefers-reduced-motion:reduce){.tower{animation:none}}"
    )
    title = (
        f"{stats['total']} contributions in the last 12 months across {stats['active']} active days; "
        f"current streak {stats['current']} days, best {stats['best']}"
    )
    return document(t, height, "".join(parts), title, css)


def card_languages(p: dict, t: dict, shares: list[tuple[str, float]], numbers: list[tuple[str, int]]) -> str:
    """Editorial Code Ledger Donut + Shimmering Bars + Framed Stat Boxes."""
    height = 428
    major = [(name, s) for name, s in shares if s >= 0.001]
    shown = major[:6]
    shown_names = {name for name, _ in shown}
    rest = sum(s for name, s in shares if name not in shown_names)
    if rest > 0:
        shown.append(("Other", rest))

    parts = [editorial_header(t, "SECTION VI · CODE LEDGER & ARCHIVE STATS", "LANGUAGE DISTRIBUTION", "navy")]
    cx, cy, outer, inner = 196, 232, 124, 86
    angle = -math.pi / 2
    gap = 0.016 if len(shown) > 1 else 0

    parts.append("<g>")
    for i, (_, share) in enumerate(shown):
        sweep = share * 2 * math.pi
        a0, a1 = angle + gap / 2, angle + max(sweep - gap / 2, gap)
        large = 1 if a1 - a0 > math.pi else 0
        ox0, oy0 = cx + outer * math.cos(a0), cy + outer * math.sin(a0)
        ox1, oy1 = cx + outer * math.cos(a1), cy + outer * math.sin(a1)
        ix1, iy1 = cx + inner * math.cos(a1), cy + inner * math.sin(a1)
        ix0, iy0 = cx + inner * math.cos(a0), cy + inner * math.sin(a0)
        parts.append(
            f'<path d="M{ox0:.1f} {oy0:.1f}A{outer} {outer} 0 {large} 1 {ox1:.1f} {oy1:.1f}'
            f'L{ix1:.1f} {iy1:.1f}A{inner} {inner} 0 {large} 0 {ix0:.1f} {iy0:.1f}Z" '
            f'fill="{t["slices"][i % len(t["slices"])]}"/>'
        )
        angle += sweep
    parts.append(
        f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="22s" repeatCount="indefinite"/>'
        "</g>"
    )
    parts.append(
        f'<circle cx="{cx}" cy="{cy}" r="{inner - 10}" fill="none" stroke="{t["border"]}" stroke-dasharray="3 6">'
        f'<animateTransform attributeName="transform" type="rotate" from="360 {cx} {cy}" to="0 {cx} {cy}" dur="14s" repeatCount="indefinite"/>'
        "</circle>"
    )
    parts.append(text(cx, cy + 10, str(len(shares)), 46, t["text"], serif=True, weight=700, anchor="middle"))
    parts.append(text(cx, cy + 35, "languages", 13.5, t["muted"], anchor="middle"))

    x0 = 392
    bar_x, bar_w = 560, 232
    top_share = shown[0][1] if shown else 1
    parts.append(
        "<defs>"
        f'<linearGradient id="barPulse" x1="0" x2="1">'
        f'<stop offset="0" stop-color="{t["shimmer"]}" stop-opacity="0"/>'
        f'<stop offset="0.5" stop-color="{t["shimmer"]}" stop-opacity="0.42"/>'
        f'<stop offset="1" stop-color="{t["shimmer"]}" stop-opacity="0"/>'
        "</linearGradient>"
        "</defs>"
    )
    for i, (name, share) in enumerate(shown):
        y = 100 + i * 29
        color = t["slices"][i % len(t["slices"])]
        w = max(4.0, bar_w * share / top_share)
        parts.append(f'<rect x="{x0}" y="{y - 10}" width="11" height="11" rx="2" fill="{color}"/>')
        parts.append(text(x0 + 22, y, name, 14, t["text"], weight=600))
        parts.append(f'<rect x="{bar_x}" y="{y - 7}" width="{bar_w}" height="6" rx="2" fill="{t["empty"]}"/>')
        parts.append(f'<rect x="{bar_x}" y="{y - 7}" width="{w:.1f}" height="6" rx="2" fill="{color}"/>')
        if w > 18:
            parts.append(
                f'<clipPath id="clip-bar-{i}"><rect x="{bar_x}" y="{y - 7}" width="{w:.1f}" height="6" rx="2"/></clipPath>'
                f'<g clip-path="url(#clip-bar-{i})">'
                f'<rect x="{bar_x - 36}" y="{y - 7}" width="36" height="6" fill="url(#barPulse)">'
                f'<animate attributeName="x" values="{bar_x - 36};{bar_x + w:.1f};{bar_x + w:.1f}" keyTimes="0;0.45;1" dur="3.6s" begin="{i * 0.3:.2f}s" repeatCount="indefinite"/>'
                "</rect></g>"
            )
        pct = "<0.1%" if share < 0.001 else (f"{share * 100:.1f}%" if share < 0.1 else f"{share * 100:.0f}%")
        parts.append(text(RIGHT, y, pct, 12, t["muted"], mono=True, anchor="end"))

    parts.append(text(x0, 326, f"ARCHIVE LEDGER · @{p['login'].upper()}", 10.5, t["muted"], mono=True, weight=700, spacing=1.2))
    tile_gap = 12
    tile_w = (RIGHT - x0 - tile_gap * 3) / 4
    num_colors = [t["red"], t["navy"], t["olive"], t["brown"]]
    step = 2.4
    for i, (caption, value) in enumerate(numbers):
        x = x0 + i * (tile_w + tile_gap)
        col = num_colors[i % len(num_colors)]
        hl_cls = "numhl0" if i == 0 else "numhlN"
        parts.append(
            f'<rect x="{x:.1f}" y="340" width="{tile_w:.1f}" height="58" rx="6" fill="{t["panel"]}" stroke="{t["border"]}"/>'
            f'<rect class="{hl_cls}" style="animation-delay:{i * step:.2f}s" x="{x:.1f}" y="340" width="{tile_w:.1f}" height="58" rx="6" fill="none" stroke="{col}" stroke-width="1.8"/>'
            f'<rect x="{x:.1f}" y="340" width="{tile_w:.1f}" height="3" rx="1" fill="{col}"/>'
        )
        parts.append(text(x + 14, 369, f"{value:,}", 21, t["text"], serif=True, weight=700))
        parts.append(text(x + 14, 387, caption, 9.5, t["muted"], mono=True, spacing=1.0))

    css = cycle_dual_css("numhl", len(numbers), step, prop="opacity", on_val="0.95", off_val="0")
    top = ", ".join(f"{name} {share * 100:.0f}%" for name, share in shown[:4])
    return document(t, height, "".join(parts), f"{len(shares)} languages across public repositories: {top}", css)


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------


def render_all(profile: dict, user: dict, icons: dict[str, str | None]) -> dict[str, str]:
    """Build all dark and light SVG card payloads keyed by filename."""
    days = [
        (day["date"], day["contributionCount"])
        for week in user["contributionsCollection"]["contributionCalendar"]["weeks"]
        for day in week["contributionDays"]
    ]
    stats = activity_stats(days)
    repos = user["repositories"]["nodes"]
    shares = language_shares(repos)
    numbers = [
        ("PUBLIC REPOS", user["repositories"]["totalCount"]),
        ("12M COMMITS", user["contributionsCollection"]["totalCommitContributions"]),
        ("STARS", sum(repo["stargazerCount"] for repo in repos)),
        ("FOLLOWERS", user["followers"]["totalCount"]),
    ]

    output: dict[str, str] = {}
    for theme_name, theme in THEMES.items():
        cards = {
            "hero": card_hero(profile, theme),
            "about": card_about(profile, theme),
            "work": card_work(profile, theme),
            "stage": card_stage(profile, theme),
            "stack": card_stack(profile, theme, icons),
            "activity": card_activity(profile, theme, days, stats),
            "languages": card_languages(profile, theme, shares, numbers),
            "btn-dresume": card_button(theme, "dresume"),
            "btn-email": card_button(theme, "email"),
            "btn-github": card_button(theme, "github"),
            "btn-interactive": card_button(theme, "interactive"),
        }
        for name, svg in cards.items():
            output[f"{name}-{theme_name}.svg"] = svg

    output["index.html"] = build_interactive_html(profile, days, stats, shares, numbers, icons)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="dist", help="directory to write SVG cards into")
    parser.add_argument("--data", default=str(ROOT / "data" / "profile.json"))
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN (or GH_TOKEN) is required to read live GitHub data")

    profile = json.loads(Path(args.data).read_text(encoding="utf-8"))
    user = fetch_github(token, profile["login"])
    slugs = {item["icon"] for group in profile["stack"] for item in group["items"] if item["icon"]}
    icons = {slug: fetch_icon(slug) for slug in sorted(slugs)}
    rendered = render_all(profile, user, icons)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for filename, content in rendered.items():
        (out / filename).write_text(content, encoding="utf-8")

    print(f"rendered {len(rendered)} artifacts into {out}")


if __name__ == "__main__":
    main()

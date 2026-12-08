"""Generate the interactive Broadsheet Newsletter companion site (index.html).

Uses the Ferrari Red, Warm Beige, Ink Black, Espresso Brown, Crisp White,
Olive Green, and Deep Navy Blue palette with full mouse-hover physics,
cursor spotlight glows, click-to-inspect dispatches, skill-based filtering,
expandable stage clippings, and light/dark edition toggling.
"""

from __future__ import annotations

import json
from html import escape


def build_interactive_html(
    profile: dict,
    days: list[tuple[str, int]],
    stats: dict,
    shares: list[tuple[str, float]],
    numbers: list[tuple[str, int]],
    icons: dict[str, str | None],
) -> str:
    """Build a self-contained interactive newsletter web page."""
    payload = {
        "profile": profile,
        "days": days,
        "stats": stats,
        "shares": shares,
        "numbers": numbers,
        "icons": icons,
    }
    data_json = json.dumps(payload).replace("</", "<\\/")
    name = escape(profile["name"])
    login = escape(profile["login"])

    return f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} (@{login}) — The Adhitya Dispatch</title>
<style>
  :root {{
    --bg: #EFE6D5;
    --card: #F5EFE4;
    --panel: #FCF9F2;
    --panel2: #EAE0CC;
    --chip: #FCF9F2;
    --border: #CBB99D;
    --chip-border: #C5B397;
    --rule: #2E2219;
    --text: #121110;
    --soft: #332820;
    --muted: #6D5A47;
    --red: #D40000;
    --navy: #173054;
    --olive: #556B2F;
    --brown: #6F4E37;
    --empty: #E3D9C4;
    --shadow: 0 14px 36px rgba(46, 34, 25, 0.14);
  }}
  [data-theme="dark"] {{
    --bg: #0A0D12;
    --card: #10131A;
    --panel: #161E2C;
    --panel2: #20232C;
    --chip: #1B2332;
    --border: #443A31;
    --chip-border: #4D4237;
    --rule: #E8DEC8;
    --text: #FCF9F2;
    --soft: #E5DBC7;
    --muted: #A99B86;
    --red: #EF2B2D;
    --navy: #547EB8;
    --olive: #88AA4E;
    --brown: #B8845C;
    --empty: #202735;
    --shadow: 0 18px 42px rgba(0, 0, 0, 0.45);
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif;
    line-height: 1.5;
    transition: background 0.35s ease, color 0.35s ease;
  }}
  .serif {{ font-family: Georgia, 'Times New Roman', Times, serif; }}
  .mono {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; }}
  .wrap {{
    max-width: 940px;
    margin: 0 auto;
    padding: 24px 20px 64px;
    display: flex;
    flex-direction: column;
    gap: 20px;
  }}
  .topbar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    padding: 10px 18px;
    background: var(--panel);
    border: 1.5px solid var(--border);
    border-top: 3px solid var(--red);
    border-radius: 10px;
    position: sticky;
    top: 12px;
    z-index: 30;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.08);
  }}
  .topbar-left {{ display: flex; align-items: center; gap: 10px; font-size: 12px; color: var(--red); font-weight: 700; letter-spacing: 0.1em; }}
  .pulse-dot {{
    width: 8px; height: 8px; border-radius: 2px; background: var(--red);
    box-shadow: 0 0 0 0 rgba(212, 0, 0, 0.6);
    animation: ping 2s infinite;
  }}
  @keyframes ping {{
    0% {{ box-shadow: 0 0 0 0 rgba(212, 0, 0, 0.6); }}
    70% {{ box-shadow: 0 0 0 8px rgba(212, 0, 0, 0); }}
    100% {{ box-shadow: 0 0 0 0 rgba(212, 0, 0, 0); }}
  }}
  .topbar-actions {{ display: flex; gap: 10px; align-items: center; }}
  .ctrl-btn {{
    border: 1px solid var(--border);
    background: var(--card);
    color: var(--text);
    padding: 7px 13px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    text-decoration: none;
    transition: transform 0.2s cubic-bezier(0.2, 0.8, 0.2, 1), border-color 0.2s ease, box-shadow 0.2s ease;
  }}
  .ctrl-btn:hover {{
    transform: translateY(-2px);
    border-color: var(--red);
    box-shadow: 0 6px 16px rgba(212, 0, 0, 0.12);
  }}
  .ctrl-btn:active {{ transform: scale(0.97); }}
  .card {{
    position: relative;
    background: var(--card);
    border: 1.5px solid var(--border);
    border-radius: 12px;
    padding: 26px 30px;
    overflow: hidden;
    transition: border-color 0.25s ease, box-shadow 0.25s ease;
  }}
  .card::before {{
    content: "";
    position: absolute;
    inset: 0;
    background: radial-gradient(380px circle at var(--mx, 50%) var(--my, 50%), rgba(212, 0, 0, 0.06), transparent 70%);
    opacity: 0;
    transition: opacity 0.3s ease;
    pointer-events: none;
  }}
  .card:hover::before {{ opacity: 1; }}
  .masthead-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    border-top: 2.5px solid var(--rule);
    border-bottom: 2px solid var(--rule);
    padding: 10px 0;
    margin-bottom: 20px;
  }}
  .masthead-title {{ font-size: 18px; font-weight: 700; letter-spacing: 0.14em; }}
  .sec-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    border-top: 2px solid var(--rule);
    border-bottom: 1px solid var(--border);
    padding: 8px 0;
    margin-bottom: 20px;
  }}
  .sec-title {{
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 0.12em;
    color: var(--red);
  }}
  .sec-title span.sq {{ width: 8px; height: 8px; border-radius: 1.5px; background: currentColor; }}
  .sec-meta {{ font-size: 10.5px; color: var(--muted); letter-spacing: 0.08em; }}
  /* Hero */
  .hero-grid {{ display: grid; grid-template-columns: 1.35fr 0.9fr; gap: 24px; align-items: center; }}
  .front-badge {{
    display: inline-block;
    background: var(--red);
    color: #FCF9F2;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.1em;
    padding: 4px 10px;
    border-radius: 3px;
  }}
  .hero-name {{ font-size: clamp(32px, 5vw, 44px); font-weight: 700; letter-spacing: -0.02em; margin: 12px 0 8px; }}
  .role-line {{ font-size: 16px; font-weight: 700; min-height: 28px; display: flex; align-items: center; gap: 8px; }}
  .cursor {{ display: inline-block; width: 8px; height: 17px; border-radius: 1px; animation: blink 0.9s infinite; }}
  @keyframes blink {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: 0; }} }}
  .hero-sub {{ color: var(--soft); font-size: 14px; margin: 10px 0 20px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; border-top: 2px solid var(--rule); padding-top: 16px; }}
  .kpi {{ transition: transform 0.22s ease; cursor: default; }}
  .kpi:hover {{ transform: translateY(-3px); }}
  .kpi-bar {{ width: 28px; height: 3.5px; border-radius: 1px; margin-bottom: 8px; transition: width 0.25s ease; }}
  .kpi:hover .kpi-bar {{ width: 52px; }}
  .kpi-val {{ font-size: 19px; font-weight: 700; }}
  .kpi-lbl {{ font-size: 10px; color: var(--muted); letter-spacing: 0.08em; margin-top: 2px; font-weight: 600; }}
  /* Rotary Seal Hub */
  .orbit-box {{ position: relative; height: 240px; display: flex; align-items: center; justify-content: center; border-left: 1px dashed var(--border); }}
  .ring {{ position: absolute; border-radius: 50%; pointer-events: none; }}
  .ring-1 {{ width: 196px; height: 196px; border: 1.5px dashed var(--navy); opacity: 0.45; animation: spin 26s linear infinite; }}
  .ring-2 {{ width: 136px; height: 136px; border: 1.5px dashed var(--brown); opacity: 0.5; animation: spin-rev 16s linear infinite; }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
  @keyframes spin-rev {{ to {{ transform: rotate(-360deg); }} }}
  .core {{
    width: 52px; height: 52px; border-radius: 50%;
    background: var(--red); color: #FCF9F2; border: 2px solid var(--rule);
    display: grid; place-items: center; font-weight: 700; font-size: 14px;
    cursor: pointer; transition: transform 0.25s ease, box-shadow 0.25s ease;
    z-index: 2;
  }}
  .core:hover {{ transform: scale(1.12) rotate(-6deg); box-shadow: 0 0 24px rgba(212, 0, 0, 0.35); }}
  .sat-btn {{
    position: absolute;
    padding: 5px 11px;
    border-radius: 4px;
    background: var(--panel);
    border: 1.4px dashed var(--border);
    font-size: 10.5px;
    font-weight: 700;
    cursor: pointer;
    transition: transform 0.25s cubic-bezier(0.2, 0.8, 0.2, 1), box-shadow 0.25s ease;
  }}
  .sat-btn:hover {{ transform: scale(1.14) translateY(-3px); box-shadow: var(--shadow); }}
  .sat-0 {{ top: 24px; left: 26px; color: var(--olive); border-color: var(--olive); }}
  .sat-1 {{ top: 28px; right: 26px; color: var(--navy); border-color: var(--navy); }}
  .sat-2 {{ bottom: 26px; left: 30px; color: var(--brown); border-color: var(--brown); }}
  .sat-3 {{ bottom: 28px; right: 26px; color: var(--red); border-color: var(--red); }}
  /* Press Clipping Buttons */
  .actions-row {{ display: flex; justify-content: center; gap: 14px; flex-wrap: wrap; }}
  .pill-btn {{
    position: relative;
    overflow: hidden;
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 11px 18px;
    border-radius: 8px;
    background: var(--panel);
    border: 1.4px solid var(--border);
    color: var(--text);
    text-decoration: none;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.08em;
    cursor: pointer;
    transition: transform 0.22s cubic-bezier(0.2, 0.8, 0.2, 1), border-color 0.22s ease, box-shadow 0.22s ease;
  }}
  .pill-btn:hover {{ transform: translateY(-3px); box-shadow: var(--shadow); }}
  .pill-btn:active {{ transform: translateY(0) scale(0.97); }}
  .pill-btn::after {{
    content: "";
    position: absolute;
    top: 0; left: -120%; width: 70%; height: 100%;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.22), transparent);
    transition: left 0.55s ease;
  }}
  .pill-btn:hover::after {{ left: 140%; }}
  /* About */
  .about-grid {{ display: grid; grid-template-columns: 1.25fr 0.9fr; gap: 28px; }}
  .drop-wrap {{ font-size: 15px; color: var(--soft); }}
  .drop-cap {{
    float: left;
    width: 46px; height: 46px;
    margin: 2px 12px 4px 0;
    border-radius: 4px;
    background: var(--red); color: #FCF9F2;
    border: 1.5px solid var(--rule);
    display: grid; place-items: center;
    font-size: 30px; font-weight: 700; line-height: 1;
  }}
  .ethos {{
    clear: both;
    margin-top: 18px;
    padding: 14px 16px;
    border-radius: 6px;
    background: var(--panel);
    border: 1px solid var(--border);
    border-left: 4.5px solid var(--red);
    font-weight: 700;
    font-size: 13.5px;
    transition: transform 0.2s ease;
  }}
  .ethos:hover {{ transform: translateX(4px); }}
  .tel-list {{ display: flex; flex-direction: column; gap: 10px; border-left: 1px dashed var(--border); padding-left: 20px; }}
  .tel-item {{
    padding: 10px 14px;
    border-radius: 6px;
    border: 1px solid transparent;
    transition: background 0.2s ease, border-color 0.2s ease, transform 0.2s ease;
  }}
  .tel-item:hover {{ background: var(--panel); border-color: var(--border); transform: translateX(4px); }}
  .tel-lbl {{ font-size: 11px; font-weight: 700; letter-spacing: 0.1em; margin-bottom: 2px; }}
  /* Work */
  .work-grid {{ display: grid; grid-template-columns: 1.15fr 1fr; gap: 26px; align-items: stretch; }}
  .mission-list {{ display: flex; flex-direction: column; gap: 10px; }}
  .mission-card {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 13px 16px;
    border-radius: 7px;
    background: var(--panel);
    border: 1.2px solid var(--border);
    cursor: pointer;
    text-align: left;
    color: var(--text);
    transition: transform 0.24s cubic-bezier(0.2, 0.8, 0.2, 1), border-color 0.24s ease, box-shadow 0.24s ease;
  }}
  .mission-card:hover {{ transform: translateX(8px); border-color: var(--brown); }}
  .mission-card.active {{
    transform: translateX(12px);
    border-color: var(--active-col, var(--red));
    border-left: 5px solid var(--active-col, var(--red));
    box-shadow: var(--shadow);
  }}
  .mission-card.dimmed {{ opacity: 0.38; }}
  .m-left {{ display: flex; align-items: center; gap: 12px; }}
  .m-idx {{
    width: 32px; height: 30px; border-radius: 4px;
    display: grid; place-items: center;
    background: var(--panel2); border: 1px solid var(--border);
    font-size: 12px; font-weight: 700;
  }}
  .m-name {{ font-size: 17px; font-weight: 700; }}
  .m-tags {{ font-size: 11px; color: var(--muted); }}
  .detail-pane {{
    display: flex; flex-direction: column; justify-content: space-between;
    border-left: 1px dashed var(--border); padding-left: 24px;
  }}
  .prog-track {{ height: 4px; border-radius: 2px; background: var(--empty); overflow: hidden; margin-bottom: 16px; }}
  .prog-fill {{ height: 100%; width: 0%; border-radius: 2px; transition: width 0.08s linear; }}
  .detail-title {{ font-size: 26px; font-weight: 700; margin: 8px 0 10px; }}
  .metric-pill {{
    padding: 7px 12px; border-radius: 5px; background: var(--panel); border: 1px solid var(--border);
    border-left: 3.5px solid currentColor;
    font-size: 11px; font-weight: 700; margin-bottom: 14px;
  }}
  .chip-row {{ display: flex; flex-wrap: wrap; gap: 7px; margin: 14px 0 18px; }}
  .chip {{
    padding: 4px 10px; border-radius: 4px; font-size: 11px;
    background: var(--chip); border: 1px solid var(--chip-border); color: var(--soft);
  }}
  .detail-links {{ display: flex; gap: 14px; align-items: center; flex-wrap: wrap; }}
  .detail-link {{ font-size: 12px; font-weight: 700; text-decoration: none; letter-spacing: 0.08em; }}
  .detail-link:hover {{ text-decoration: underline; }}
  /* Stage */
  .stage-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }}
  .stage-card {{
    background: var(--panel);
    border: 1.2px solid var(--border);
    border-left: 4.5px solid var(--st-col, var(--brown));
    border-radius: 7px;
    padding: 16px 18px;
    cursor: pointer;
    transition: transform 0.25s cubic-bezier(0.2, 0.8, 0.2, 1), border-color 0.25s ease, box-shadow 0.25s ease;
  }}
  .stage-card:hover {{
    transform: translateY(-5px);
    border-color: var(--st-col, var(--red));
    box-shadow: var(--shadow);
  }}
  .stage-extra {{
    max-height: 0; overflow: hidden; opacity: 0;
    transition: max-height 0.3s ease, opacity 0.3s ease, margin-top 0.3s ease;
    font-size: 12.5px; color: var(--muted);
  }}
  .stage-card.open .stage-extra {{ max-height: 120px; opacity: 1; margin-top: 10px; }}
  /* Stack */
  .stack-row {{ display: grid; grid-template-columns: 140px 1fr; gap: 14px; align-items: center; margin-bottom: 16px; }}
  .stack-tiles {{ display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 12px; }}
  .tile {{
    display: flex; flex-direction: column; align-items: center; gap: 7px;
    background: transparent; border: none; color: inherit; cursor: pointer; padding: 0;
  }}
  .tile-box {{
    width: 54px; height: 54px; border-radius: 7px;
    background: var(--panel); border: 1.2px solid var(--border);
    display: grid; place-items: center;
    transition: transform 0.22s cubic-bezier(0.2, 0.8, 0.2, 1), border-color 0.22s ease, box-shadow 0.22s ease;
  }}
  .tile:hover .tile-box {{ transform: translateY(-5px) scale(1.06); border-color: var(--t-col); box-shadow: var(--shadow); }}
  .tile.selected .tile-box {{ border-color: var(--t-col); box-shadow: 0 0 0 2px var(--t-col); }}
  .tile-lbl {{ font-size: 11px; color: var(--muted); }}
  .domain-pill {{
    display: inline-flex; align-items: center; gap: 7px;
    padding: 5px 12px; border-radius: 4px;
    background: var(--chip); border: 1px solid var(--chip-border);
    color: var(--soft); font-size: 12px; cursor: pointer;
    transition: transform 0.2s ease, border-color 0.2s ease;
  }}
  .domain-pill:hover {{ transform: translateY(-2px); border-color: var(--red); color: var(--text); }}
  /* Activity grid */
  .cal-wrap {{ display: grid; grid-template-columns: 1.45fr 0.8fr; gap: 24px; align-items: center; }}
  .cal-grid {{ display: grid; grid-template-rows: repeat(7, 1fr); grid-auto-flow: column; gap: 3px; }}
  .cal-cell {{
    width: 100%; aspect-ratio: 1; border-radius: 2px; background: var(--empty);
    transition: transform 0.15s ease;
  }}
  .cal-cell:hover {{ transform: scale(1.45); z-index: 3; outline: 1.5px solid var(--text); }}
  .toast {{
    position: fixed; bottom: 22px; left: 50%; transform: translateX(-50%) translateY(20px);
    background: var(--panel); color: var(--text); border: 1.5px solid var(--red);
    padding: 10px 18px; border-radius: 8px; font-size: 13px; font-weight: 600;
    opacity: 0; pointer-events: none; transition: opacity 0.25s ease, transform 0.25s ease; z-index: 50;
    box-shadow: var(--shadow);
  }}
  .toast.show {{ opacity: 1; transform: translateX(-50%) translateY(0); }}
  @media (max-width: 780px) {{
    .hero-grid, .about-grid, .work-grid, .stage-grid, .cal-wrap {{ grid-template-columns: 1fr; }}
    .orbit-box, .tel-list, .detail-pane {{ border-left: none; border-top: 1px dashed var(--border); padding-left: 0; padding-top: 20px; }}
    .stack-row {{ grid-template-columns: 1fr; }}
    .stack-tiles {{ grid-template-columns: repeat(3, 1fr); }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <div class="topbar">
    <div class="topbar-left mono"><span class="pulse-dot"></span> THE ADHITYA DISPATCH · INTERACTIVE EDITION</div>
    <div class="topbar-actions">
      <button id="themeBtn" class="ctrl-btn">🌙 Dark Ink Mode</button>
      <a href="https://github.com/{login}" class="ctrl-btn">GitHub Profile ↗</a>
    </div>
  </div>

  <section class="card" id="heroCard"></section>
  <div class="actions-row" id="actionsRow"></div>
  <section class="card" id="aboutCard"></section>
  <section class="card" id="workCard"></section>
  <section class="card" id="stageCard"></section>
  <section class="card" id="stackCard"></section>
  <section class="card" id="activityCard"></section>
</div>
<div class="toast" id="toast"></div>

<script>
const DATA = {data_json};
const {{ profile, days, stats, shares, numbers, icons }} = DATA;
const accents = ['var(--red)', 'var(--navy)', 'var(--olive)', 'var(--brown)', 'var(--red)'];

function toast(msg) {{
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(window.__tt);
  window.__tt = setTimeout(() => el.classList.remove('show'), 2200);
}}

document.querySelectorAll('.card').forEach(card => {{
  card.addEventListener('mousemove', e => {{
    const r = card.getBoundingClientRect();
    card.style.setProperty('--mx', (e.clientX - r.left) + 'px');
    card.style.setProperty('--my', (e.clientY - r.top) + 'px');
  }});
}});

const themeBtn = document.getElementById('themeBtn');
if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {{
  document.documentElement.setAttribute('data-theme', 'dark');
  themeBtn.textContent = '🗞️ Light Newsprint';
}}
themeBtn.addEventListener('click', () => {{
  const html = document.documentElement;
  const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  html.setAttribute('data-theme', next);
  themeBtn.textContent = next === 'dark' ? '🗞️ Light Newsprint' : '🌙 Dark Ink Mode';
}});

let roleIdx = 0;
function renderHero() {{
  const col = accents[roleIdx % accents.length];
  document.getElementById('heroCard').innerHTML = `
    <div class="masthead-bar">
      <span class="mono" style="font-size:10.5px;color:var(--muted);font-weight:700">${{profile.edition || 'VOL. IV · ISSUE 29'}}</span>
      <span class="serif masthead-title">${{profile.masthead || 'THE ADHITYA DISPATCH'}}</span>
      <span class="mono" style="font-size:10.5px;color:var(--red);font-weight:700">● ${{profile.badge}}</span>
    </div>
    <div class="hero-grid">
      <div>
        <span class="front-badge mono">FRONT PAGE PROFILE</span>
        <h1 class="hero-name serif">${{profile.name}}</h1>
        <div class="role-line mono" style="color:${{col}}">
          <span style="color:var(--muted)">LEAD:</span>
          <span>${{profile.roles[roleIdx]}}</span>
          <span class="cursor" style="background:${{col}}"></span>
        </div>
        <div class="hero-sub">${{profile.tagline}}</div>
        <div class="kpis">
          ${{profile.highlights.map(h => `
            <div class="kpi">
              <div class="kpi-bar" style="background:var(--${{h.accent}})"></div>
              <div class="kpi-val serif">${{h.value}}</div>
              <div class="kpi-lbl mono">${{h.label}}</div>
            </div>
          `).join('')}}
        </div>
      </div>
      <div class="orbit-box">
        <div class="ring ring-1"></div>
        <div class="ring ring-2"></div>
        <button class="core serif" id="coreBtn" title="Click to cycle story">A·S</button>
        ${{['IoT', 'AI', 'WEB', 'MIC'].map((tag, i) => `
          <button class="sat-btn sat-${{i}} mono" data-r="${{i}}" title="Click to switch highlight">${{tag}}</button>
        `).join('')}}
      </div>
    </div>`;
  document.getElementById('coreBtn').onclick = () => {{ roleIdx = (roleIdx + 1) % profile.roles.length; renderHero(); }};
  document.querySelectorAll('.sat-btn').forEach(b => {{
    b.onclick = () => {{ roleIdx = Number(b.dataset.r) % profile.roles.length; renderHero(); }};
  }});
}}
renderHero();
setInterval(() => {{ roleIdx = (roleIdx + 1) % profile.roles.length; renderHero(); }}, 3200);

document.getElementById('actionsRow').innerHTML = `
  <a class="pill-btn mono" href="${{profile.links.dresume}}" target="_blank" rel="noreferrer" style="border-color:var(--red)">📄 DRESUME PORTFOLIO ↗</a>
  <button class="pill-btn mono" id="copyEmailBtn" style="border-color:var(--navy)">✉️ COPY EMAIL (${{profile.links.email}})</button>
  <a class="pill-btn mono" href="${{profile.links.github}}" target="_blank" rel="noreferrer" style="border-color:var(--olive)">⚡ ALL REPOSITORIES ↗</a>
`;
document.getElementById('copyEmailBtn').onclick = async () => {{
  try {{ await navigator.clipboard.writeText(profile.links.email); toast('Copied ' + profile.links.email + ' to clipboard!'); }}
  catch {{ location.href = 'mailto:' + profile.links.email; }}
}};

document.getElementById('aboutCard').innerHTML = `
  <div class="sec-head">
    <div class="sec-title mono"><span class="sq"></span>SECTION I · EDITOR'S NOTE</div>
    <div class="sec-meta mono">DESK TELEMETRY · RESUME</div>
  </div>
  <div class="about-grid">
    <div>
      <div class="drop-wrap">
        <span class="drop-cap serif">${{profile.about[0]}}</span>${{profile.about.slice(1)}}
      </div>
      <div class="ethos serif">“${{profile.ethos}}”</div>
    </div>
    <div class="tel-list">
      ${{profile.now.map((n, i) => `
        <div class="tel-item">
          <div class="tel-lbl mono" style="color:${{accents[i % accents.length]}}">${{n.label}}</div>
          <div style="font-size:14px;">${{n.value}}</div>
        </div>
      `).join('')}}
    </div>
  </div>`;

let activeMission = 0;
let paused = false;
let elapsedMs = 0;
const STEP_MS = 4200;
let activeFilter = null;

function renderWork() {{
  const p = profile.projects[activeMission];
  const col = accents[activeMission % accents.length];
  document.getElementById('workCard').innerHTML = `
    <div class="sec-head">
      <div class="sec-title mono" style="color:var(--navy)"><span class="sq"></span>SECTION II · FEATURED DISPATCHES</div>
      <div style="display:flex;gap:8px;align-items:center;">
        ${{activeFilter ? `<button class="ctrl-btn mono" id="clearFilterBtn">Filter: ${{activeFilter}} ✕</button>` : ''}}
        <button class="ctrl-btn mono" id="pauseBtn">${{paused ? '▶ Resume' : '⏸ Pause'}}</button>
      </div>
    </div>
    <div class="work-grid">
      <div class="mission-list">
        ${{profile.projects.map((proj, i) => {{
          const c = accents[i % accents.length];
          const match = !activeFilter || proj.tags.some(t => t.toLowerCase().includes(activeFilter.toLowerCase())) || proj.summary.toLowerCase().includes(activeFilter.toLowerCase());
          return `
            <button class="mission-card ${{i === activeMission ? 'active' : ''}} ${{match ? '' : 'dimmed'}}" data-idx="${{i}}" style="--active-col:${{c}}">
              <div class="m-left">
                <div class="m-idx mono" style="color:${{c}}">0${{i + 1}}</div>
                <div>
                  <div class="m-name serif">${{proj.name}}</div>
                  <div class="m-tags mono">${{proj.tags.slice(0, 3).join(' · ')}}</div>
                </div>
              </div>
              <div class="mono" style="font-size:11px;font-weight:700;color:${{c}}">${{proj.live ? 'LIVE ↗' : 'CODE ↗'}}</div>
            </button>`;
        }}).join('')}}
      </div>
      <div class="detail-pane">
        <div>
          <div class="prog-track"><div class="prog-fill" id="progFill" style="background:${{col}};width:${{(elapsedMs / STEP_MS) * 100}}%"></div></div>
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span class="mono" style="font-size:11.5px;font-weight:700;color:${{col}}">DISPATCH 0${{activeMission + 1}} / 0${{profile.projects.length}}</span>
            ${{p.live ? `<span class="mono" style="font-size:10px;padding:3px 9px;border-radius:3px;background:var(--red);color:#FCF9F2;font-weight:700">● LIVE</span>` : ''}}
          </div>
          <h2 class="detail-title serif">${{p.name}}</h2>
          <div class="metric-pill mono" style="color:${{col}}">${{p.metric}}</div>
          <p style="color:var(--soft);font-size:14.5px;margin:0;">${{p.summary}}</p>
          <div class="chip-row">${{p.tags.map(t => `<span class="chip mono">${{t}}</span>`).join('')}}</div>
        </div>
        <div class="detail-links">
          <a class="detail-link mono" style="color:${{col}}" href="${{p.repo}}" target="_blank" rel="noreferrer">READ SOURCE ON GITHUB ↗</a>
          ${{p.live ? `<a class="detail-link mono" style="color:var(--text)" href="${{p.live}}" target="_blank" rel="noreferrer">OPEN LIVE APP ↗</a>` : ''}}
        </div>
      </div>
    </div>`;

  document.getElementById('pauseBtn').onclick = () => {{ paused = !paused; renderWork(); }};
  const cf = document.getElementById('clearFilterBtn');
  if (cf) cf.onclick = () => {{ activeFilter = null; renderWork(); renderStack(); }};
  document.querySelectorAll('.mission-card').forEach(btn => {{
    btn.onclick = () => {{ activeMission = Number(btn.dataset.idx); elapsedMs = 0; renderWork(); }};
  }});
}}
renderWork();

const workEl = document.getElementById('workCard');
workEl.addEventListener('mouseenter', () => {{ workEl.__hovering = true; }});
workEl.addEventListener('mouseleave', () => {{ workEl.__hovering = false; }});

let lastTick = performance.now();
function tickWork(now) {{
  const dt = now - lastTick;
  lastTick = now;
  if (!paused && !workEl.__hovering) {{
    elapsedMs += dt;
    if (elapsedMs >= STEP_MS) {{
      elapsedMs = 0;
      activeMission = (activeMission + 1) % profile.projects.length;
      renderWork();
    }} else {{
      const bar = document.getElementById('progFill');
      if (bar) bar.style.width = ((elapsedMs / STEP_MS) * 100).toFixed(2) + '%';
    }}
  }}
  requestAnimationFrame(tickWork);
}}
requestAnimationFrame(tickWork);

const stageNotes = [
  'Pitched directly to international founders, investors, and tech visitors at WebSummit Qatar 2026.',
  'Recognized for practical innovation out of competing teams, building momentum across SIH 2025/2026 and Zenith.',
  'Combining statistical rigor with multi-agent architectures while building a mobile-first booking product.',
  'Stage fluency translates directly into crisp technical demos, stakeholder storytelling, and team leadership.'
];
document.getElementById('stageCard').innerHTML = `
  <div class="sec-head">
    <div class="sec-title mono" style="color:var(--brown)"><span class="sq"></span>SECTION III · ON STAGE, HONORS & CAMPUS PRESS</div>
    <div class="sec-meta mono">CLICK ANY CLIPPING TO EXPAND</div>
  </div>
  <div class="stage-grid">
    ${{profile.stage.map((s, i) => `
      <div class="stage-card" style="--st-col:var(--${{s.accent}})" onclick="this.classList.toggle('open')">
        <div class="mono" style="font-size:10.5px;font-weight:700;color:var(--${{s.accent}});letter-spacing:.1em">${{s.kicker}}</div>
        <div class="serif" style="font-size:18px;font-weight:700;margin:6px 0">${{s.title}}</div>
        <div style="font-size:13.5px;color:var(--soft)">${{s.detail}}</div>
        <div class="stage-extra">${{stageNotes[i]}}</div>
      </div>
    `).join('')}}
  </div>`;

function renderStack() {{
  document.getElementById('stackCard').innerHTML = `
    <div class="sec-head">
      <div class="sec-title mono" style="color:var(--olive)"><span class="sq"></span>SECTION IV · TYPESETTING & ENGINEERING STACK</div>
      <div class="sec-meta mono">CLICK A STAMP TO FILTER DISPATCHES</div>
    </div>
    ${{profile.stack.map((g, ri) => {{
      const col = accents[ri % accents.length];
      return `
        <div class="stack-row">
          <div class="mono" style="font-size:11px;font-weight:700;color:${{col}};letter-spacing:.1em">${{g.group}}</div>
          <div class="stack-tiles">
            ${{g.items.map(item => {{
              const path = item.icon ? icons[item.icon] : null;
              const sel = activeFilter === item.name ? 'selected' : '';
              return `
                <button class="tile ${{sel}}" style="--t-col:${{col}}" data-skill="${{item.name}}">
                  <div class="tile-box">
                    ${{path ? `<svg width="24" height="24" viewBox="0 0 24 24"><path d="${{path}}" fill="${{col}}"/></svg>` : `<span class="mono" style="font-weight:700;color:${{col}}">${{item.name.slice(0,3).toUpperCase()}}</span>`}}
                  </div>
                  <span class="tile-lbl">${{item.name}}</span>
                </button>`;
            }}).join('')}}
          </div>
        </div>`;
    }}).join('')}}
    <div style="border-top:1px dashed var(--border);padding-top:16px;margin-top:8px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
      <span class="mono" style="font-size:11px;color:var(--muted);font-weight:700;margin-right:8px;">BEAT & FOCUS</span>
      ${{profile.domains.map(d => `<span class="domain-pill">${{d}}</span>`).join('')}}
    </div>`;

  document.querySelectorAll('.tile').forEach(t => {{
    t.onclick = () => {{
      const sk = t.dataset.skill;
      activeFilter = activeFilter === sk ? null : sk;
      renderStack();
      renderWork();
      if (activeFilter) toast('Highlighting dispatches using ' + sk);
    }};
  }});
}}
renderStack();

const maxC = Math.max(1, ...days.map(d => d[1]));
document.getElementById('activityCard').innerHTML = `
  <div class="sec-head">
    <div class="sec-title mono" style="color:var(--olive)"><span class="sq"></span>SECTION V · 52-WEEK PRINT LOG & LEDGER</div>
    <div class="sec-meta mono">HOVER CELLS FOR DAILY COUNTS</div>
  </div>
  <div class="cal-wrap">
    <div>
      <div class="cal-grid">
        ${{days.map(([date, count]) => {{
          let bg = 'var(--empty)';
          if (count > 0) {{
            const ratio = count / maxC;
            bg = count === stats.peak ? 'var(--red)' : (ratio > 0.65 ? '#4B6029' : ratio > 0.35 ? '#6B8442' : '#90A868');
          }}
          return `<div class="cal-cell" style="background:${{bg}}" title="${{date}}: ${{count}} contributions"></div>`;
        }}).join('')}}
      </div>
      <div class="mono" style="font-size:11px;color:var(--muted);margin-top:10px;display:flex;justify-content:space-between;">
        <span>${{stats.total}} contributions · ${{stats.active}} active days</span>
        <span>Peak: ${{stats.peak}} on ${{stats.peak_date}}</span>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:10px;">
      ${{numbers.map(([lbl, val], i) => `
        <div class="tel-item" style="background:var(--panel);border-color:var(--border);border-top:3px solid ${{accents[i % accents.length]}}">
          <div class="mono" style="font-size:10px;color:${{accents[i % accents.length]}};font-weight:700">${{lbl}}</div>
          <div class="serif" style="font-size:24px;font-weight:700;margin-top:4px">${{val}}</div>
        </div>
      `).join('')}}
    </div>
  </div>`;
</script>
</body>
</html>
"""

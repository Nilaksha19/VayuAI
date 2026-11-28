"""VAYU AI — Streamlit frontend. Uses the existing services package."""

import base64
import hashlib
import html
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import streamlit as st
from google.genai.errors import APIError
from httpx import HTTPError
from requests.exceptions import RequestException
from streamlit.errors import StreamlitAPIException

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
LOGO_PATH = BASE_DIR / "assets" / "logo.png"
HERO_PATH = BASE_DIR / "assets" / "hero.jpg"
page_icon = "🌿"
if LOGO_PATH.is_file():
    try:
        from PIL import Image

        with Image.open(LOGO_PATH) as im:
            page_icon = im.copy()
    except (OSError, ImportError, ValueError) as exc:
        logger.warning(
            "Logo unavailable: %s",
            type(exc).__name__,
        )
st.set_page_config(
    page_title="VAYU AI | Clean Air Intelligence",
    page_icon=page_icon,
    layout="wide",
    initial_sidebar_state="expanded",
)

try:
    import pandas as pd
    import plotly.graph_objects as go

    from modules.quality_logic import (
        activity_options,
        best_window,
        classify_aqi,
        emission_scenario,
        fallback_plan,
        forecast_frame,
        normalise_aqi,
        precaution,
        validate_coordinates,
    )
except ImportError:
    st.error(
        "A dashboard dependency is missing. Activate your virtual environment and install pandas and plotly."
    )
    st.stop()


CSS = """
<style>
:root { --ink:#163b32; --muted:#536c65; --green:#087f65; }
.stApp { background: radial-gradient(ellipse at 92% 8%, #c7f1e4 0%, transparent 42%), radial-gradient(ellipse at 8% 86%, #dceafc 0%, transparent 44%), #f3f8f6; background-attachment:fixed; color:var(--ink); }
[data-testid="stAppViewContainer"] { background:transparent; }
[data-testid="stHeader"] { background:rgba(243,248,246,.78); backdrop-filter:blur(14px); }
[data-testid="stSidebar"] { background:linear-gradient(155deg,#e4f4ed,#f8fcfa 80%); border-right:1px solid #cce2d8; }
.block-container { max-width:1450px; padding-top:2.5rem; padding-bottom:3rem; }
.hero { position:relative; overflow:hidden; isolation:isolate; border-radius:26px; padding:34px 38px; color:#fff; background:linear-gradient(120deg,#0c302b,#126a56,#146b75,#0b3c37); background-size:300% 300%; animation:drift 15s ease infinite; box-shadow:0 18px 50px #133d3220; margin:0 0 22px; }
.hero:before,.hero:after { content:''; position:absolute; z-index:-1; border:1px solid #ffffff35; border-radius:50%; width:300px; height:300px; right:-35px; top:-140px; animation:float 9s ease-in-out infinite; }
.hero:after { width:220px; height:220px; right:65px; top:65px; background:#ffffff09; animation-delay:-4s; }
.hero .eyebrow { font-size:.73rem; letter-spacing:.21em; font-weight:800; color:#aaf6d8; }
.hero h1 { color:white!important; font-size:clamp(2rem,5vw,3.6rem); margin:12px 0 8px; line-height:1.1; letter-spacing:-.045em; }
.hero p { color:#e1fff3; max-width:690px; margin:0; font-size:1.02rem; }
.pill { display:inline-flex; gap:8px; align-items:center; border:1px solid #ffffff55; background:#ffffff13; border-radius:99px; color:white; font-size:.75rem; padding:7px 13px; margin-top:18px; font-weight:650; }
.dot { display:inline-block; width:9px; height:9px; border-radius:50%; background:#8bffcc; animation:pulse 2.6s infinite; }
.vayu-card { background:#ffffffd9; border:1px solid #dcece5; border-radius:19px; padding:20px; margin:5px 0 12px; box-shadow:0 8px 30px #14382e09; transition:transform .24s ease, box-shadow .24s ease; animation:appear .45s ease both; overflow-wrap:anywhere; }
.vayu-card:hover { transform:translateY(-4px); box-shadow:0 14px 36px #14382e15; }
.vayu-card .kicker { color:#526d63; font-size:.72rem; letter-spacing:.11em; font-weight:800; text-transform:uppercase; }
.vayu-card .value { color:#153d33; font-weight:850; font-size:clamp(1.3rem,3vw,2.25rem); line-height:1.25; margin:8px 0; }
.vayu-card .detail { color:#4e665e; font-size:.86rem; line-height:1.55; }
[data-testid="stMetric"] { background:#fff; border:1px solid #dbeae3; padding:16px; border-radius:17px; transition:transform .2s; }
[data-testid="stMetric"]:hover { transform:translateY(-3px); }
.stButton > button,.stDownloadButton > button { border-radius:12px; min-height:44px; font-weight:650; transition:transform .18s,box-shadow .18s; }
.stButton > button:hover,.stDownloadButton > button:hover { transform:translateY(-2px); box-shadow:0 7px 16px #0a785526; }
[data-testid="stSidebar"] [role="radiogroup"] label { padding:7px 9px; border-radius:10px; transition:background .2s; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background:#ccebdd; }
@keyframes drift { 0%,100%{background-position:0% 50%}50%{background-position:100% 50%} }
@keyframes float { 0%,100%{transform:translate(0,0)}50%{transform:translate(-25px,28px)} }
@keyframes pulse { 0%,100%{box-shadow:0 0 0 0 #8bffcc55}50%{box-shadow:0 0 0 7px #8bffcc00} }
@keyframes appear { from{opacity:.4;transform:translateY(9px)}to{opacity:1;transform:translateY(0)} }
/* Stronger full-page colour treatment; override Streamlit theme surfaces. */
html, body, .stApp, [data-testid="stAppViewContainer"] {
  background-color:#c5e9dd !important;
}
.stApp, [data-testid="stAppViewContainer"] {
  background-image: radial-gradient(ellipse at 8% 15%, #74d8b5 0%, transparent 48%), radial-gradient(ellipse at 88% 17%, #8bd8e8 0%, transparent 52%), radial-gradient(ellipse at 76% 88%, #9ccab9 0%, transparent 52%), linear-gradient(125deg,#d9f5e8,#a8daca,#d4e8fa) !important;
  background-size: 160% 160% !important;
  /* Keep the large app surface static for reliable browser rendering. */
  background-attachment:fixed !important;
}
[data-testid="stMain"], section.main, [data-testid="stMainBlockContainer"], .block-container { background:transparent !important; }
[data-testid="stHeader"] { background:rgba(198,234,221,.76) !important; backdrop-filter:blur(16px); }
[data-testid="stSidebar"], [data-testid="stSidebarContent"] { background:linear-gradient(155deg,#a8ddc8,#d6f2e5 58%,#c4e9eb) !important; }
[data-testid="stSidebar"] { border-right:1px solid #70b7a1; }
.hero { background:linear-gradient(115deg,#072b29,#075d50,#087d78,#103d54); background-size:300% 300%; box-shadow:0 18px 48px #0c513d44; }
.hero:before,.hero:after { box-shadow:0 0 50px #a3ffe224, inset 0 0 45px #a3ffe21a; }
.vayu-card,[data-testid="stMetric"] { background:rgba(255,255,255,.77); border:1px solid rgba(255,255,255,.9); backdrop-filter:blur(14px); box-shadow:0 10px 30px #0c513d16; }
[data-testid="stPlotlyChart"] { background:rgba(255,255,255,.63); border:1px solid #ffffffcc; border-radius:20px; padding:10px; }
.stButton > button[kind="primary"] { background:linear-gradient(120deg,#086b54,#098b77); color:white; border:0; }
@keyframes vayuAtmosphere { 0%,100% {background-position:0% 35%} 50% {background-position:100% 75%} }
@media(prefers-reduced-motion:reduce) { .stApp,[data-testid="stAppViewContainer"] {animation:none!important;} [data-testid="stMetric"] {transition:none!important;} }
@media(max-width:640px){.hero{padding:24px 20px}.block-container{padding-top:1.5rem}.vayu-card{padding:15px}}
@media(prefers-reduced-motion:reduce){.hero,.hero:before,.hero:after,.dot,.vayu-card{animation:none!important}.vayu-card,.stButton>button,.stDownloadButton>button{transition:none!important;transform:none!important}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# Landing page and AQI atmosphere: the background photo is optional.
st.markdown(
    """<style>
.hero.home {min-height:490px;display:flex;flex-direction:column;justify-content:center;padding:clamp(24px,5vw,70px);background:radial-gradient(ellipse at 85% 15%,#6aa58c66,transparent 50%),linear-gradient(125deg,#06362f,#0b6958,#174e59);}
.hero.home h1 {font-size:clamp(2.6rem,6.5vw,5.4rem);max-width:800px;line-height:1.03;letter-spacing:-.055em;}
.hero.home p {max-width:600px;font-size:1.07rem;line-height:1.7;}
.hero.home .highlight {color:#b8f4ca;}
.hero.home .eyebrow {margin-bottom:8px;}
.vayu-brand {display:flex;align-items:center;gap:12px;color:white;font-weight:800;margin-bottom:26px;}
.vayu-brand img {width:70px;height:70px;object-fit:contain;border-radius:16px;background:white;}
.vayu-card {background:rgba(255,255,255,.68);backdrop-filter:blur(16px);border:1px solid rgba(255,255,255,.95);}
.vayu-card .value {overflow-wrap:anywhere;}
.home-feature {min-height:155px;}
.aqi-scene {position:relative;isolation:isolate;overflow:hidden;min-height:235px;border-radius:23px;padding:25px;margin-bottom:12px;color:white;box-shadow:0 10px 30px #123c3520;}
.aqi-scene .copy {position:relative;z-index:3;max-width:85%;}
.aqi-scene .reading {font-size:clamp(2.6rem,5vw,4.9rem);font-weight:850;line-height:1.15;color:white;}
.aqi-scene .quality {display:inline-block;background:#00000045;border:1px solid #ffffff35;border-radius:12px;padding:8px 12px;font-weight:700;color:white;}
.aqi-scene .sun {position:absolute;right:12%;top:12%;width:66px;height:66px;border-radius:50%;background:#fff3d1;box-shadow:0 0 42px #fff3d180;animation:float 9s ease-in-out infinite;}
.aqi-scene .building {position:absolute;bottom:0;border-radius:2px 2px 0 0;}
.aqi-scene .dust {position:absolute;border-radius:50%;background:#ffffff;opacity:.28;animation:float 7s ease-in-out infinite;pointer-events:none;}
.aqi-scene .fog {position:absolute;bottom:0;left:-25%;width:150%;height:100px;filter:blur(18px);background:linear-gradient(90deg,transparent,#ffffff70,transparent);animation:float 10s ease-in-out infinite;}
.aqi-scene .small {font-size:.78rem;color:#fff;}
@media(max-width:640px){.hero.home{min-height:360px}.aqi-scene{min-height:205px;padding:18px}}
@media(prefers-reduced-motion:reduce){.aqi-scene *,.hero.home *{animation:none!important;transition:none!important}}
</style>""",
    unsafe_allow_html=True,
)
if HERO_PATH.is_file():
    try:
        photo = base64.b64encode(HERO_PATH.read_bytes()).decode("ascii")
        st.markdown(
            f'<style>.hero.home{{background:linear-gradient(105deg,rgba(4,38,33,.90),rgba(4,38,33,.67),rgba(4,38,33,.32)),url("data:image/jpeg;base64,{photo}") center/cover no-repeat!important;animation:none}}</style>',
            unsafe_allow_html=True,
        )
    except OSError as exc:
        logger.warning("Hero background unavailable: %s", type(exc).__name__)


def navigate(target):
    """Update the navigation widget from a page button callback."""
    st.session_state["navigation"] = target


def render_scene(aqi, label, source):
    """Render an illustrative AQI skyline and a readable text alternative."""
    status, _ = classify_aqi(aqi)
    palettes = {
        "Good": ("#0e5342", "#74b99f", 1),
        "Moderate": ("#514c16", "#b4a54c", 2),
        "Unhealthy for Sensitive Groups": ("#713b1b", "#cb8652", 3),
        "Unhealthy": ("#722b2b", "#bb7474", 4),
        "Very Unhealthy": ("#42265d", "#9480a9", 5),
        "Hazardous": ("#54162d", "#ad6b83", 6),
        "Unavailable": ("#304653", "#82939b", 0),
    }
    dark, light, level = palettes[status]
    buildings = "".join(
        f'<span class="building" style="left:{i * 5}%;width:4.2%;height:{26 + (i * 37) % 95}px;background:{dark}"></span>'
        for i in range(20)
    )
    dust = "".join(
        f'<span class="dust" style="left:{(i * 37 + 7) % 100}%;top:{(i * 29 + 11) % 100}%;width:{2 + i % 4}px;height:{2 + i % 4}px;animation-delay:-{i % 7}s"></span>'
        for i in range(4 + level * 8)
    )
    number = "N/A" if aqi is None or pd.isna(aqi) else f"{aqi:.0f}"
    scene = (
        f'<div class="aqi-scene" style="background:linear-gradient(140deg,{dark},{light})">'
        f'<span class="sun" style="opacity:{max(0.18, 0.95 - level * 0.12)}"></span>{buildings}'
        f'<span class="fog" style="opacity:{level / 7}"></span>{dust}'
        f'<div class="copy"><div class="small">{html.escape(str(label))}</div><div class="reading">{number} <span style="font-size:1rem">US AQI</span></div>'
        f'<span class="quality">{html.escape(status)}</span><p class="small">{html.escape(source)}</p></div></div>'
    )
    st.markdown(scene, unsafe_allow_html=True)
    st.caption(f"{label}: US AQI {number}, {status}. {source}.")


def render_map(coords, aqi, label, demo):
    """Display the selected location and its AQI estimate on an interactive map."""
    st.subheader("Geographical intelligence")
    if coords is None:
        st.info(
            "Choose device location or search a city, then load air quality to display the map."
        )
        return
    lat, lon = coords
    theme = st.selectbox("Map style", ["Street", "Light", "Dark"], key="map_theme")
    zoom = st.slider("Map zoom", 2, 16, 10, key="map_zoom")
    styles = {
        "Street": "open-street-map",
        "Light": "carto-positron",
        "Dark": "carto-darkmatter",
    }
    status, marker_color = classify_aqi(aqi)
    reading = "N/A" if aqi is None or pd.isna(aqi) else f"{aqi:.0f}"
    tip = f"{html.escape(label)}<br>US AQI: {reading}<br>{html.escape(status)}"
    st.write(f"Map location: {label}. US AQI: {reading}. Category: {status}.")
    if hasattr(go, "Scattermap"):
        fig = go.Figure(
            go.Scattermap(
                lat=[lat],
                lon=[lon],
                mode="markers",
                marker={"size": 22, "color": marker_color},
                text=[tip],
                hovertemplate="%{text}<extra></extra>",
            )
        )
        fig.update_layout(
            map={
                "style": styles[theme],
                "center": {"lat": lat, "lon": lon},
                "zoom": zoom,
            },
            height=465,
            margin={"l": 0, "r": 0, "t": 0, "b": 0},
            uirevision=f"{lat},{lon},{theme},{zoom}",
        )
    elif hasattr(go, "Scattermapbox"):
        fig = go.Figure(
            go.Scattermapbox(
                lat=[lat],
                lon=[lon],
                mode="markers",
                marker={"size": 22, "color": marker_color},
                text=[tip],
                hovertemplate="%{text}<extra></extra>",
            )
        )
        fig.update_layout(
            mapbox={
                "style": styles[theme],
                "center": {"lat": lat, "lon": lon},
                "zoom": zoom,
            },
            height=465,
            margin={"l": 0, "r": 0, "t": 0, "b": 0},
            uirevision=f"{lat},{lon},{theme},{zoom}",
        )
    else:
        st.map(pd.DataFrame({"lat": [lat], "lon": [lon]}), zoom=zoom)
        return
    st.plotly_chart(
        fig, use_container_width=True, config={"scrollZoom": True, "displaylogo": False}
    )
    st.caption(
        (
            "Synthetic Kolkata example. "
            if demo
            else "Model estimate at the selected coordinates. "
        )
        + "Marker is not a measured pollution heatmap. Map tiles require internet access and may be requested from external providers."
    )


def category_gallery():
    """Display illustrative examples of the six US AQI categories."""
    with st.expander("Explore all six US AQI categories"):
        st.caption(
            "Illustrative examples, not separate location readings. Animated dots show categories, not measured particles."
        )
        examples = [
            (35, "0–50"),
            (85, "51–100"),
            (125, "101–150"),
            (175, "151–200"),
            (217, "201–300"),
            (350, "301+"),
        ]
        for i in range(0, len(examples), 2):
            for col, (value, band) in zip(st.columns(2), examples[i : i + 2]):
                with col:
                    render_scene(value, "AQI range: " + band, "Illustrative category")


def card(label, value, detail="", color="#153d33"):
    """Render an escaped informational card with a trusted accent colour."""
    # Escape every external or user-supplied string before inserting HTML.
    st.markdown(
        f'<div class="vayu-card"><div class="kicker">{html.escape(str(label))}</div><div class="value" style="color:{color}">{html.escape(str(value))}</div><div class="detail">{html.escape(str(detail))}</div></div>',
        unsafe_allow_html=True,
    )


@st.cache_data(ttl=900, show_spinner=False)
def search_city(city):
    """Retrieve matching cities through the cached geocoding service."""
    from services.air_quality import get_coordinates

    return get_coordinates(city)


@st.cache_data(ttl=900, show_spinner=False)
def fetch_air(lat, lon):
    """Retrieve cached outdoor air-quality estimates for a coordinate pair."""
    from services.air_quality import get_air_quality

    return get_air_quality(lat, lon)


def demo_data():
    """Return stable, explicitly synthetic readings for the current session."""
    # Synthetic data, never presented as actual conditions.
    if "demo_start" not in st.session_state:
        st.session_state.demo_start = datetime.now(
            timezone(timedelta(hours=5, minutes=30))
        ).replace(minute=0, second=0, microsecond=0, tzinfo=None)
    now = st.session_state.demo_start
    values = [
        217,
        210,
        198,
        190,
        178,
        163,
        145,
        138,
        130,
        125,
        135,
        154,
        175,
        192,
        205,
        218,
        230,
        224,
        211,
        195,
        184,
        172,
        160,
        150,
    ] * 2
    return {
        "timezone": "Asia/Kolkata",
        "current": {
            "time": now.isoformat(),
            "us_aqi": 217,
            "pm2_5": 120.1,
            "pm10": 121.5,
            "carbon_monoxide": 958.0,
            "nitrogen_dioxide": 45.6,
            "ozone": 52.0,
            "sulphur_dioxide": 31.4,
        },
        "hourly": {
            "time": [(now + timedelta(hours=i)).isoformat() for i in range(48)],
            "us_aqi": values,
            "pm2_5": [round(v * 0.52, 1) for v in values],
            "pm10": [round(v * 0.76, 1) for v in values],
        },
    }


def plot_forecast(frame, metric, hours):
    """Plot the selected forecast and provide a text and table alternative."""
    chart = go.Figure()
    rows = frame.head(hours)
    chart.add_trace(
        go.Scatter(
            x=rows["time"],
            y=rows[metric],
            mode="lines+markers",
            line={"color": "#07866a", "width": 3},
            marker={"size": 5},
            fill="tozeroy",
            fillcolor="rgba(9,150,110,.12)",
            name=metric,
            connectgaps=False,
        )
    )
    if metric == "us_aqi":
        for lo, hi, c in [
            (0, 50, "#22c55e"),
            (50, 100, "#eab308"),
            (100, 150, "#f97316"),
            (150, 200, "#ef4444"),
            (200, 300, "#9333ea"),
        ]:
            chart.add_hrect(
                y0=lo, y1=hi, fillcolor=c, opacity=0.065, line_width=0, layer="below"
            )
        chart.add_hline(y=100, line_dash="dot", line_color="#a16207")
    chart.update_layout(
        template="plotly_white",
        height=365,
        margin={"l": 15, "r": 15, "t": 12, "b": 15},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,.5)",
        hovermode="x unified",
        yaxis_title="US AQI" if metric == "us_aqi" else "µg/m³",
        xaxis_title="Local time",
        font={"color": "#163b32"},
    )
    chart.update_xaxes(rangeslider_visible=True, showgrid=False)
    st.plotly_chart(chart, use_container_width=True, config={"displaylogo": False})
    readable = rows[["time", metric]].rename(
        columns={
            "time": "Local forecast time",
            metric: {
                "us_aqi": "US AQI",
                "pm2_5": "PM2.5 (µg/m³)",
                "pm10": "PM10 (µg/m³)",
            }[metric],
        }
    )
    valid_values = rows[metric].dropna()
    if not valid_values.empty:
        st.write(
            f"Forecast range: {valid_values.min():.1f} to {valid_values.max():.1f} ({'US AQI' if metric == 'us_aqi' else 'µg/m³'})."
        )
    with st.expander("Read forecast as a data table"):
        st.dataframe(readable, hide_index=True, use_container_width=True)


PAGES = [
    "Home",
    "Overview",
    "AI Companion",
    "Smart Routine",
    "Indoor Guardian",
    "Family Shield",
    "EcoImpact",
    "Community",
    "About Us",
]
ICONS = dict(zip(PAGES, ["⌂", "◉", "✦", "◷", "⌂", "♡", "↗", "◎", "ⓘ"]))
selected = None
coords = None
location_name = "Location not selected"
source = "Open-Meteo / CAMS model estimates"
data = {}
error = None
# Native Streamlit controls keep navigation and homepage buttons in sync.
# CSS adds a floating glass treatment without requiring a custom JS router.
st.markdown(
    """<style>
.st-key-vayu_nav {
  background:rgba(245,255,250,.90); backdrop-filter:blur(20px);
  -webkit-backdrop-filter:blur(20px); border:1px solid rgba(255,255,255,.95);
  border-radius:22px; padding:12px 18px; box-shadow:0 10px 36px #064e3b20;
  position:sticky; top:3.7rem; z-index:90;
}
/* Apply stickiness to the outer layout wrapper when Streamlit uses one. */
:is([data-testid="stMainBlockContainer"], [data-testid="stVerticalBlock"]) > :is([data-testid="stLayoutWrapper"],[data-testid="stVerticalBlockBorderWrapper"]):has(> .st-key-vayu_nav),
:is([data-testid="stMainBlockContainer"], [data-testid="stVerticalBlock"]) > :is([data-testid="stLayoutWrapper"],[data-testid="stVerticalBlockBorderWrapper"]):has(> div > .st-key-vayu_nav) {
  position:sticky; top:3.7rem; z-index:90; overflow:visible;
}
.st-key-vayu_nav [role="radiogroup"] {display:flex; flex-wrap:wrap; gap:5px; align-items:center;}
.st-key-vayu_nav [role="radiogroup"] label {margin:0; padding:7px 11px; border:1px solid transparent; border-radius:999px; cursor:pointer; transition:background .2s,color .2s;}
.st-key-vayu_nav [role="radiogroup"] label > div:first-child:not(:last-child) {position:absolute;opacity:0;width:1px;height:1px;overflow:hidden;}
.st-key-vayu_nav [role="radiogroup"] label:has(input:checked) {background:#075e55; border-color:#075e55; color:#fff;}
.st-key-vayu_nav [role="radiogroup"] label:has(input:checked) p {color:#fff!important;}
.st-key-vayu_nav [role="radiogroup"] label:hover:not(:has(input:checked)) {background:#ccece1;}
.st-key-vayu_nav [role="radiogroup"] label:focus-within {outline:2px solid #0d9488; outline-offset:2px;}
.st-key-vayu_nav [role="radiogroup"] p {font-size:.84rem; font-weight:650; white-space:nowrap; margin:0;}
.nav-brand {display:flex; align-items:center; gap:10px; color:#075e55; font-size:1.18rem; font-weight:850; letter-spacing:-.03em;}
.nav-brand img {width:42px;height:42px;object-fit:contain;background:white;border-radius:10px;}
.about-creator {background:linear-gradient(120deg,#06362f,#0d7463); color:white; border-radius:24px; padding:32px; box-shadow:0 12px 30px #064e3b22;}
.about-creator h2 {color:white!important;margin:8px 0;}
.about-creator p {color:#d1fae5!important;margin:0;}
.vayu-footer {text-align:center; color:#36584e; padding:22px 10px; font-size:.85rem; line-height:1.7;}
.vayu-footer strong {color:#075e55;}
@media(max-width:768px) {.st-key-vayu_nav {padding:8px 10px;position:relative;top:auto;} .st-key-vayu_nav [role="radiogroup"] label {padding:5px 8px;} .st-key-vayu_nav [role="radiogroup"] p {font-size:.78rem;} }
@media(prefers-reduced-motion:reduce) {.st-key-vayu_nav * {transition:none!important;} }
</style>""",
    unsafe_allow_html=True,
)

if st.session_state.get("navigation") not in PAGES:
    st.session_state.navigation = "Home"
with st.container(key="vayu_nav"):
    nav_logo = ""
    if LOGO_PATH.is_file():
        try:
            nav_logo = (
                '<img alt="VAYU AI logo" src="data:image/png;base64,'
                + base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
                + '">'
            )
        except OSError as exc:
            logger.warning("Navigation logo unavailable: %s", type(exc).__name__)
    st.markdown(
        '<div class="nav-brand">' + nav_logo + "VAYU AI</div>", unsafe_allow_html=True
    )
    page = st.radio(
        "Main navigation",
        PAGES,
        key="navigation",
        horizontal=True,
        label_visibility="collapsed",
    )

with st.sidebar:
    st.markdown("## Your settings")
    st.caption("Personalise your clean-air experience.")
    with st.expander("Accessibility preferences"):
        reduce_motion = st.toggle(
            "Reduce animations and motion", key="reduce_motion", value=False
        )
        high_contrast = st.toggle(
            "High contrast and larger text", key="high_contrast", value=False
        )
        st.caption(
            "All navigation and form controls support keyboard use. Charts include text and table alternatives."
        )
    st.divider()
    st.subheader("Your environment")
    demo = st.toggle(
        "Demo mode",
        value=True,
        help="Synthetic Kolkata readings; turn off to use your actual location or search any city.",
    )
    if not demo:
        method = st.radio("Location method", ["Use Device Location", "Search Any City"])
        if method == "Use Device Location":
            st.caption(
                "Allow location access to find air quality near you. Rounded coordinates are sent to Open-Meteo when you load data."
            )
            try:
                from modules.gps import get_device_location

                gps = get_device_location()
                if isinstance(gps, dict) and gps.get("error"):
                    st.warning(str(gps["error"]))
                elif (
                    isinstance(gps, dict)
                    and gps.get("latitude") is not None
                    and gps.get("longitude") is not None
                ):
                    coords = validate_coordinates(gps["latitude"], gps["longitude"])
                    location_name = "My current location"
                    st.success("Device location detected")
            except (
                ImportError,
                ValueError,
                TypeError,
                OSError,
                RuntimeError,
                StreamlitAPIException,
            ) as exc:
                logger.warning("GPS unavailable: %s", type(exc).__name__)
                st.warning(
                    "Device location unavailable. Check browser permission and localhost/HTTPS, or use city search."
                )
        else:
            city = st.text_input("Search any city", placeholder="Delhi, London, Tokyo…")
            if st.button(
                "Search location", disabled=not city.strip(), use_container_width=True
            ):
                try:
                    with st.spinner("Finding your city…"):
                        st.session_state.city_matches = search_city(city.strip())
                    st.session_state.search_term = city.strip().casefold()
                    if not st.session_state.city_matches:
                        st.warning("No matching city found.")
                except (
                    RequestException,
                    ValueError,
                    KeyError,
                    TypeError,
                    RuntimeError,
                    ImportError,
                    OSError,
                ) as exc:
                    logger.warning("City search failed: %s", type(exc).__name__)
                    st.session_state.city_matches = []
                    st.warning("City search unavailable.")
            if st.session_state.get(
                "search_term"
            ) == city.strip().casefold() and st.session_state.get("city_matches"):
                matches = st.session_state.city_matches
                selected = st.selectbox(
                    "Confirm location",
                    matches,
                    format_func=lambda x: ", ".join(
                        str(x[k]) for k in ["name", "admin1", "country"] if x.get(k)
                    ),
                    key="confirmed_" + city.strip().casefold(),
                )
                location_name = ", ".join(
                    str(selected[k])
                    for k in ["name", "admin1", "country"]
                    if selected.get(k)
                )
                coords = validate_coordinates(
                    selected["latitude"], selected["longitude"]
                )
        if coords is not None and st.button(
            "Load / refresh local air quality", type="primary", use_container_width=True
        ):
            try:
                with st.spinner("Checking local air quality…"):
                    fetch_air.clear()
                    result = fetch_air(*coords)
                    if not isinstance(result, dict) or not result.get("current"):
                        raise ValueError("Missing current data")
                st.session_state.live_air = result
                st.session_state.live_coords = coords
                st.success("Local air quality updated.")
            except (
                RequestException,
                ValueError,
                KeyError,
                TypeError,
                RuntimeError,
                ImportError,
                OSError,
            ) as exc:
                logger.warning("Air quality retrieval failed: %s", type(exc).__name__)
                st.session_state.pop("live_air", None)
                st.session_state.pop("live_coords", None)
                st.error("Unable to retrieve data. Retry or use demo mode.")
        if coords is not None and st.session_state.get("live_coords") == coords:
            data = st.session_state.get("live_air", {})
        if not data:
            error = "Select a location and load local air quality. Other tools remain available."
    st.divider()
    st.subheader("Your lifestyle")
    lifestyle = st.selectbox(
        "Occupation",
        ["Student", "Working professional", "Homemaker", "Retired", "Other"],
    )
    transport = st.selectbox(
        "Daily transport",
        [
            "Public transport",
            "Private car",
            "Motorcycle",
            "Metro / train",
            "Walking",
            "Cycling",
            "Work from home",
        ],
    )
    household = st.multiselect(
        "Household considerations",
        ["Children", "Older adults", "Respiratory sensitivity"],
    )
    budget = st.selectbox("Budget", ["No-cost", "Low-cost", "Flexible"])
    language = st.selectbox("AI response language", ["English", "Bengali", "Hindi"])
    st.caption("Profile stays in this session unless you explicitly request AI advice.")
# Accessibility: preserve native widget semantics and avoid colour-only information.
st.markdown(
    """<style>
:where(button, input, select, textarea, a, [tabindex]):focus-visible {outline:3px solid #075e55!important;outline-offset:3px!important;}
.st-key-vayu_nav [role="radiogroup"] label {min-height:44px;display:flex;align-items:center;}
.st-key-vayu_nav [role="radiogroup"] label:focus-within {outline:3px solid #075e55;outline-offset:3px;}
.vayu-card .kicker,.vayu-card .detail {color:#28483e;}
.aqi-scene .copy {background:rgba(0,0,0,.62);padding:14px;border-radius:14px;display:table;max-width:100%;}
.hero.home h1 {overflow-wrap:anywhere;}
@media (prefers-reduced-motion: reduce) {*,*::before,*::after {animation:none!important;transition:none!important;scroll-behavior:auto!important;}}
@media(max-width:768px) {.st-key-vayu_nav {position:static!important;top:auto!important;} .st-key-vayu_nav [role="radiogroup"] p {white-space:normal;font-size:.9rem;} }
</style>""",
    unsafe_allow_html=True,
)
if reduce_motion:
    st.markdown(
        "<style>*,*::before,*::after{animation:none!important;transition:none!important;scroll-behavior:auto!important}</style>",
        unsafe_allow_html=True,
    )
if high_contrast:
    st.markdown(
        """<style>
    .stApp,[data-testid="stAppViewContainer"],[data-testid="stSidebar"],[data-testid="stSidebarContent"] {background:#f4fff9!important;color:#102b24!important;}
    .vayu-card,[data-testid="stMetric"],.st-key-vayu_nav {background:#fff!important;border:2px solid #075e55!important;backdrop-filter:none!important;}
    .vayu-card .detail,.vayu-card .kicker,.vayu-footer {color:#102b24!important;font-size:1rem;}
    .st-key-vayu_nav [role="radiogroup"] p {font-size:1rem;}
    .hero,.hero.home {background:#06362f!important;}
    </style>""",
        unsafe_allow_html=True,
    )

if demo:
    location_name = "Kolkata (synthetic demo)"
    coords = (22.5726, 88.3639)
    source = "Synthetic demonstration data — not current conditions"
    data = demo_data()

current = data.get("current", {})
aqi = normalise_aqi(current.get("us_aqi"))
status, color = classify_aqi(aqi)
frame = forecast_frame(data)
window = best_window(frame)
profile = {
    "city": location_name,
    "lifestyle": lifestyle,
    "transport": transport,
    "household": household,
    "budget": budget,
    "language": language,
}

HEADERS = {
    "Home": (
        "Breathe better. Live smarter. Act greener.",
        "Your personal companion for cleaner living.",
    ),
    "Overview": (
        "Your air. Your future.",
        "A smarter way to navigate urban pollution, one decision at a time.",
    ),
    "AI Companion": (
        "Ask a better question.",
        "Personalised, context-aware clean-air guidance with reasons and practical alternatives.",
    ),
    "Smart Routine": (
        "Make today work for you.",
        "Build a lower-exposure routine around your local forecast.",
    ),
    "Indoor Guardian": (
        "A cleaner space starts here.",
        "Assess everyday indoor pollution sources and choose practical improvements.",
    ),
    "Family Shield": (
        "Protect the people you love.",
        "Thoughtful precautions tailored to household needs.",
    ),
    "EcoImpact": (
        "Small choices. Measurable change.",
        "Explore the estimated emissions impact of your commute.",
    ),
    "Community": (
        "Better air is a shared effort.",
        "Turn clean-air habits into meaningful collective action.",
    ),
    "About Us": (
        "A cleaner future, together.",
        "Meet the idea and the creator behind VAYU AI.",
    ),
}
heading, subtitle = HEADERS[page]
if page != "Home":
    st.markdown(
        f'<div class="hero"><div class="eyebrow">{html.escape(page.upper())}</div><h1>{html.escape(heading)}</h1><p>{html.escape(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )
if demo and page in (
    "Home",
    "Overview",
    "AI Companion",
    "Smart Routine",
    "Family Shield",
    "EcoImpact",
):
    st.caption("Demo mode • Illustrative readings, not actual air quality.")
if error and page in ("Overview", "AI Companion", "Smart Routine", "Family Shield"):
    st.info("Choose your location in the sidebar to see local air quality.")

if page == "Home":
    brand = ""
    if LOGO_PATH.is_file():
        try:
            encoded = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
            brand = f'<img alt="VAYU AI logo" src="data:image/png;base64,{encoded}">'
        except OSError as exc:
            logger.warning("Homepage logo unavailable: %s", type(exc).__name__)
    st.markdown(
        f'<div class="hero home"><div class="vayu-brand">{brand} VAYU AI</div><div class="eyebrow">ENVIRONMENTAL INTELLIGENCE PLATFORM</div><h1>Breathe better.<br>Live smarter.<br><span class="highlight">Act greener.</span></h1><p>Discover the air around you. Protect your family. Make informed, sustainable choices with personalised AI and local pollution forecasts.</p></div>',
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns(3)
    c1.button(
        "Explore air intelligence →",
        on_click=navigate,
        args=("Overview",),
        type="primary",
        use_container_width=True,
    )
    c2.button(
        "Ask VAYU AI →",
        on_click=navigate,
        args=("AI Companion",),
        use_container_width=True,
    )
    c3.button(
        "Plan my day →",
        on_click=navigate,
        args=("Smart Routine",),
        use_container_width=True,
    )
    st.subheader("Your air at a glance")
    render_scene(aqi, location_name, source if data else "Air quality not loaded")
    a, b, c = st.columns(3)
    with a:
        card(
            "Local intelligence",
            "Device location",
            "Permission-based browser positioning and city search",
        )
    with b:
        card(
            "GenAI companion",
            "Personalised",
            "Advice grounded in your lifestyle and environmental context",
        )
    with c:
        card("Family first", "Practical", "Affordable indoor and outdoor precautions")
    st.subheader("Your clean-air ecosystem")
    features = [
        (
            "Overview",
            "Air intelligence",
            "Interactive pollutant charts, geographical map and forecasts",
        ),
        (
            "AI Companion",
            "AI Companion",
            "Explainable clean-air guidance tailored to your needs",
        ),
        (
            "Smart Routine",
            "Smart routine",
            "Plan essential activities using hourly forecasts",
        ),
        (
            "Indoor Guardian",
            "Indoor guardian",
            "Identify potential indoor pollution sources",
        ),
        (
            "Family Shield",
            "Family shield",
            "Protect children, older adults and sensitive individuals",
        ),
        ("EcoImpact", "EcoImpact", "Compare estimated transport emissions"),
        ("Community", "Community", "Complete green challenges and earn EcoPoints"),
    ]
    for i in range(0, len(features), 2):
        for col, (target, title, detail) in zip(st.columns(2), features[i : i + 2]):
            with col:
                st.markdown(
                    f'<div class="vayu-card home-feature"><div class="kicker">{html.escape(ICONS[target])} · EXPLORE</div><div class="value">{html.escape(title)}</div><div class="detail">{html.escape(detail)}</div></div>',
                    unsafe_allow_html=True,
                )
                st.button(
                    "Open " + title + " →",
                    key="home_" + target,
                    on_click=navigate,
                    args=(target,),
                    use_container_width=True,
                )
    st.markdown(
        '<div class="hero"><div class="eyebrow">OUR PURPOSE</div><h2 style="color:white">Small choices. Collective change.</h2><p>Cleaner living starts with understanding your environment and taking practical action.</p></div>',
        unsafe_allow_html=True,
    )
    st.button(
        "Start my clean-air journey",
        key="home_cta",
        on_click=navigate,
        args=("AI Companion",),
        type="primary",
        use_container_width=True,
    )

elif page == "Overview":
    render_scene(aqi, location_name, source if data else "Air quality not loaded")
    st.caption("Atmospheric illustration, not a measured count of particles.")
    a, b, c = st.columns(3)
    with a:
        card(
            "US Air Quality Index",
            f"{aqi:.0f}" if aqi is not None else "N/A",
            status,
            color,
        )
    with b:
        card(
            "PM2.5",
            f"{current['pm2_5']:.1f} µg/m³"
            if current.get("pm2_5") is not None
            else "N/A",
            "Fine airborne particles",
        )
    with c:
        card(
            "Lowest predicted daytime AQI",
            f"{window['us_aqi']:.0f}" if window is not None else "N/A",
            f"{window['time']:%a, %I:%M %p} · not a safety guarantee"
            if window is not None
            else "Next 24 hours unavailable",
        )
    st.subheader("Air intelligence")
    left, right = st.columns([1, 1])
    with left:
        if aqi is not None:
            top = max(500, aqi)
            gauge = go.Figure(
                go.Indicator(
                    mode="gauge+number",
                    value=aqi,
                    title={"text": "US AQI"},
                    gauge={
                        "axis": {"range": [0, top]},
                        "bar": {"color": "#153d33", "thickness": 0.22},
                        "steps": [
                            {"range": [lo, hi], "color": c}
                            for lo, hi, c in [
                                (0, 50, "#22c55e"),
                                (50, 100, "#eab308"),
                                (100, 150, "#f97316"),
                                (150, 200, "#ef4444"),
                                (200, 300, "#9333ea"),
                                (300, top, "#881337"),
                            ]
                        ],
                    },
                )
            )
            gauge.update_layout(
                height=280,
                margin={"l": 25, "r": 25, "t": 55, "b": 10},
                paper_bgcolor="rgba(0,0,0,0)",
                font={"color": "#163b32"},
            )
            st.plotly_chart(
                gauge, use_container_width=True, config={"displayModeBar": False}
            )
        else:
            st.info("AQI gauge will appear when data is available.")
    with right:
        card("Air advisory", status, precaution(aqi), color)
        st.caption(
            f"Source: {source} | Time: {current.get('time', 'Unavailable')} | Zone: {data.get('timezone', 'Unavailable')}"
        )
    st.subheader("Pollutant breakdown")
    metrics = [
        ("PM2.5", "pm2_5"),
        ("PM10", "pm10"),
        ("CO", "carbon_monoxide"),
        ("NO₂", "nitrogen_dioxide"),
        ("O₃", "ozone"),
        ("SO₂", "sulphur_dioxide"),
    ]
    for group in [metrics[:3], metrics[3:]]:
        for col, (label, key) in zip(st.columns(3), group):
            val = current.get(key)
            col.metric(f"{label} (µg/m³)", f"{val:.1f}" if val is not None else "N/A")
    st.subheader("Explore the forecast")
    x, y = st.columns(2)
    metric = x.selectbox(
        "Pollutant",
        ["us_aqi", "pm2_5", "pm10"],
        format_func=lambda x: {"us_aqi": "US AQI", "pm2_5": "PM2.5", "pm10": "PM10"}[x],
    )
    hours = y.slider("Forecast horizon (hours)", 6, 48, 24, 6)
    if not frame.empty:
        plot_forecast(frame, metric, hours)
        st.download_button(
            "Download forecast CSV",
            frame.to_csv(index=False),
            "vayu_forecast.csv",
            "text/csv",
        )
    else:
        st.info("Forecast unavailable.")
    st.caption(
        "Model estimates can differ from local monitoring stations. US AQI categories are not the Indian CPCB AQI scale."
    )
    render_map(coords, aqi, location_name, demo)
    category_gallery()

elif page == "AI Companion":
    st.write(
        "Choose a goal or ask a custom question. Every answer should explain what to do, why, an alternative and the impact."
    )
    goal = st.selectbox(
        "Your goal",
        [
            "Create a low-emission daily routine",
            "Improve indoor air quality",
            "Protect my family",
            "Find sustainable commute alternatives",
            "Plan a community clean-air initiative",
            "Ask a custom question",
        ],
    )
    question = st.text_area(
        "Additional context (optional)",
        placeholder="I commute by bus and have an elderly family member. What should we do?",
        max_chars=1500,
    )
    consent = st.checkbox(
        "I agree to send my selected profile, question and environmental context to Google Gemini. Do not include names or private medical details."
    )
    context = {
        "source": source,
        "is_synthetic_demo": demo,
        "aqi_scale": "US AQI",
        "timezone": data.get("timezone"),
        "current": current,
        "forecast": json.loads(
            frame.head(24).to_json(orient="records", date_format="iso")
        ),
        "note": "Synthetic values must be labelled as demo; absent data must not be invented.",
    }
    prompt = goal + ". " + question + ". Give a concise plan in the preferred language."
    request_key = hashlib.sha256(
        json.dumps([profile, context, prompt], sort_keys=True, default=str).encode()
    ).hexdigest()
    if "ai_cache" not in st.session_state:
        st.session_state.ai_cache = {}
    generate_clicked = st.button(
        "✦ Generate my clean-air plan",
        type="primary",
        use_container_width=True,
        disabled=not consent,
    )

    if generate_clicked and request_key not in st.session_state.ai_cache:
        with st.spinner("VAYU is analysing your environment…"):
            try:
                from services.ai_assistant import generate_advice

                answer = generate_advice(prompt, profile, context)
                if (
                    not isinstance(answer, str)
                    or not answer.strip()
                    or answer.strip() == "No response generated."
                ):
                    raise RuntimeError("Empty response")
                if len(st.session_state.ai_cache) >= 30:
                    st.session_state.ai_cache.pop(next(iter(st.session_state.ai_cache)))
                st.session_state.ai_cache[request_key] = answer
            except (
                APIError,
                HTTPError,
                RequestException,
                RuntimeError,
                ValueError,
                TypeError,
                KeyError,
                ImportError,
                OSError,
            ) as exc:
                # Do not expose API keys or raw provider responses in the logs or interface.
                logger.warning("AI service failed: %s", type(exc).__name__)
                st.warning(
                    "AI service unavailable (quota, network or provider issue). Basic rule-based guidance is available below; you can retry later."
                )
    if consent and request_key in st.session_state.ai_cache:
        answer = st.session_state.ai_cache[request_key]
        st.success("Your personalised plan is ready.")
        # Keep the on-screen plan clean; provider/model credit is retained in the downloaded original.
        display_answer = (
            answer.rsplit("\n\n---\n*Generated using ", 1)[0]
            if "\n\n---\n*Generated using " in answer
            else answer
        )
        st.markdown(display_answer)
        st.download_button(
            "Download personalised plan",
            ("DEMO DATA — not real conditions\n\n" if demo else "") + answer,
            "vayu_ai_plan.md",
            "text/markdown",
        )
    else:
        with st.expander(
            "Basic clean-air guidance — no AI request needed", expanded=True
        ):
            st.markdown(fallback_plan(aqi, profile, window))
    st.caption(
        "AI output may contain errors. English rule-based guidance remains available without sharing your profile. Do not use this app for medical diagnosis."
    )

elif page == "Smart Routine":
    st.subheader("Forecast-aware daily planner")
    st.write(
        "Compare predicted AQI in the next 24 hours within your preferred activity hours. Lower readings do not imply safe conditions."
    )
    start, end = st.slider("Preferred local hours", 0, 23, (7, 19), format="%d:00")
    options_frame = activity_options(frame, start, end)
    window = best_window(frame, start, end)
    if not options_frame.empty:
        st.dataframe(
            options_frame.nsmallest(3, "us_aqi")[["time", "us_aqi"]],
            hide_index=True,
            use_container_width=True,
        )
    a, b = st.columns(2)
    with a:
        card(
            "Lowest AQI in selected hours",
            f"{window['us_aqi']:.0f}" if window is not None else "N/A",
            f"{window['time']:%A, %I:%M %p}"
            if window is not None
            else "Forecast unavailable",
        )
    with b:
        card(
            "Outdoor guidance",
            "Limit exposure" if aqi is not None and aqi > 150 else "Check conditions",
            precaution(aqi),
        )
    activity = st.selectbox(
        "What are you planning?",
        ["Exercise", "Commute", "Shopping / errands", "Family outing"],
    )
    if window is None:
        st.info("No forecast-based time suggestion is available.")
    elif window["us_aqi"] > 150:
        st.warning(
            "Even the lowest predicted AQI in your selected hours is unhealthy. Consider postponing optional outdoor activity or choosing a cleaner indoor alternative."
        )
    else:
        st.info(
            f"If an outdoor trip is necessary, compare conditions near {window['time']:%A, %I:%M %p}. {precaution(float(window['us_aqi']))}"
        )
    options = {
        "Exercise": "Choose indoor exercise in a cleaner environment when pollution is elevated.",
        "Commute": "Combine trips, consider public transport and avoid high-traffic routes where practical.",
        "Shopping / errands": "Combine errands into one trip or use a suitable delivery option if needed.",
        "Family outing": "Choose a cleaner indoor activity on high-pollution days; account for sensitive household members.",
    }
    routine = [
        ("Morning", "Check current AQI", precaution(aqi)),
        ("Your selected activity", activity, options[activity]),
        (
            "At home",
            "Reduce indoor sources",
            "Avoid smoke and unnecessary combustion; use necessary cooking ventilation.",
        ),
        (
            "Before your next trip",
            "Review the forecast",
            "Check actual local conditions again before leaving.",
        ),
    ]
    for when, title, detail in routine:
        card(when, title, detail)
    if not frame.empty:
        plot_forecast(frame, "us_aqi", 24)
    st.download_button(
        "Download routine",
        ("Synthetic demo data\n" if demo else "")
        + "\n".join(f"{w}: {t} — {d}" for w, t, d in routine),
        "vayu_routine.txt",
        "text/plain",
    )

elif page == "Indoor Guardian":
    st.subheader("Home air source assessment")
    st.write(
        "Select sources that apply to your home. This checklist is not a sensor reading or a validated indoor air quality score."
    )
    sources = {
        "Indoor smoking": "Keep the home smoke-free; avoid exposing other household members to tobacco smoke.",
        "Incense, candles or mosquito coils": "Reduce combustion sources; consider non-burning alternatives such as window screens or bed nets.",
        "Cooking smoke": "Use an exhaust fan vented outdoors or appropriate ventilation during cooking.",
        "Dry sweeping or visible dust": "Damp-mop and wipe surfaces rather than stirring up dust.",
        "Poor ventilation or stuffiness": "Balance ventilation with outdoor conditions; maintain required fresh air and combustion safety.",
        "No particle filtration": "If affordable, use a correctly sized HEPA air cleaner; avoid ozone-generating devices.",
    }
    choices = [name for name in sources if st.checkbox(name, key="indoor_" + name)]
    card(
        "Self-reported sources selected",
        f"{len(choices)} / {len(sources)}",
        "Not a measured indoor AQI or medical risk score",
    )
    if choices:
        for name in choices:
            card(
                "Suggested action",
                name,
                sources[name]
                + " This can help reduce indoor pollution sources or exposure.",
            )
    else:
        st.info("Select any applicable sources to see tailored actions.")
    st.caption(
        "Never block required ventilation, especially around fuel-burning appliances. Carbon monoxide alarms are important where applicable."
    )

elif page == "Family Shield":
    st.subheader("Household protection plan")
    card("Current conditions", status, precaution(aqi), color)
    groups = {
        "Children": "Reduce strenuous outdoor play on unhealthy days; coordinate with schools and choose cleaner indoor activity.",
        "Older adults": "Limit prolonged outdoor exertion when pollution is elevated; arrange essential errands and check in regularly.",
        "Respiratory sensitivity": "Follow an existing clinician-provided action plan; keep prescribed medication accessible and reduce exposure during elevated pollution.",
    }
    for name in household:
        card("Household consideration", name, groups[name])
    if not household:
        st.info("Select household considerations in the sidebar to tailor this plan.")
    st.write(
        "For necessary outdoor trips, a suitable well-fitting particulate respirator can reduce particle exposure for people who can wear it safely; it does not filter all gases. Follow manufacturer guidance."
    )
    st.error(
        "Severe breathing difficulty, chest pain or other emergency symptoms require urgent medical attention."
    )

elif page == "EcoImpact":
    st.subheader("Compare your commuting choices")
    st.write(
        "Adjust the assumptions to estimate operational CO₂ emissions. This is a scenario calculator, not a measured carbon footprint."
    )
    a, b = st.columns(2)
    distance = a.slider("Round-trip distance (km)", 1, 100, 20)
    days = b.slider("Trips per week", 1, 7, 5)
    factors = {
        "Private car (solo)": 0.18,
        "Public bus": 0.08,
        "Metro / train": 0.04,
        "Carpool": 0.09,
        "Walking / cycling": 0.0,
    }
    base = a.selectbox("Baseline", list(factors), index=0)
    alternative = b.selectbox("Alternative", list(factors), index=1)
    with st.expander("Edit emission factor assumptions (kg CO₂ per passenger-km)"):
        f1 = st.number_input(
            "Baseline factor", 0.0, 2.0, float(factors[base]), 0.01, key="base_" + base
        )
        f2 = st.number_input(
            "Alternative factor",
            0.0,
            2.0,
            float(factors[alternative]),
            0.01,
            key="alt_" + alternative,
        )
        st.caption(
            "Defaults are illustrative assumptions, not verified local transport factors. Replace them with documented local values for formal reporting. Walking/cycling use zero direct operational transport emissions."
        )
    before, after, diff = emission_scenario(distance, days, f1, f2)
    a, b, c = st.columns(3)
    with a:
        card("Baseline per week", f"{before:.1f} kg CO₂", base)
    with b:
        card("Alternative per week", f"{after:.1f} kg CO₂", alternative)
    with c:
        card(
            "Weekly change",
            f"{abs(diff):.1f} kg CO₂",
            "Estimated savings" if diff >= 0 else "Estimated increase",
        )
    fig = go.Figure(
        go.Bar(
            x=["Baseline", "Alternative"],
            y=[before, after],
            marker_color=["#7b9690", "#0b896b"],
            text=[f"{before:.1f}", f"{after:.1f}"],
            textposition="outside",
        )
    )
    fig.update_layout(
        template="plotly_white",
        height=300,
        yaxis_title="kg CO₂/week",
        margin={"l": 15, "r": 15, "t": 20, "b": 15},
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True, config={"displaylogo": False})
    st.write(
        f"Text comparison: {base} {before:.1f} kg CO₂/week; {alternative} {after:.1f} kg CO₂/week."
    )
    st.caption(
        f"Formula: distance × weekly trips × emission factor. Scenario annual change at 52 identical weeks: {diff * 52:.1f} kg CO₂ saved (negative means increase). No direct conversion to local AQI or health benefit is implied."
    )
    if alternative == "Walking / cycling" and (aqi is None or aqi > 100):
        st.warning(
            "Do not choose an outdoor activity solely to save carbon when air quality is unhealthy or unknown. Check exposure guidance first."
        )

elif page == "Community":
    st.subheader("Clean-air action challenge")
    st.write(
        "Mark actions you actually completed. Points are motivational only and do not represent measured environmental savings."
    )
    actions = {
        "Avoided unnecessary indoor burning": 20,
        "Combined errands or avoided an unnecessary motorised trip": 30,
        "Shared an official air-quality advisory": 15,
        "Damp-cleaned a dusty surface": 15,
        "Discussed a cleaner commute or anti-idling action with neighbours": 20,
    }
    if "challenge_progress" not in st.session_state:
        st.session_state.challenge_progress = {}

    def remember_challenge(name, key):
        """Persist the selected challenge state across page navigation."""
        st.session_state.challenge_progress[name] = st.session_state[key]

    for name in actions:
        key = "challenge_" + name
        if key not in st.session_state:
            st.session_state[key] = st.session_state.challenge_progress.get(name, False)
        st.checkbox(name, key=key, on_change=remember_challenge, args=(name, key))
    done = [
        name for name in actions if st.session_state.challenge_progress.get(name, False)
    ]
    points = sum(actions[name] for name in done)
    a, b = st.columns(2)
    with a:
        card("Session EcoPoints", points, "Self-reported actions")
    with b:
        card(
            "Achievement",
            "Green Guardian"
            if points == 100
            else "Clean-air champion"
            if points >= 50
            else "Getting started",
            f"{len(done)} of {len(actions)} actions",
        )
    st.progress(points / 100)
    if points == 100 and st.button("Celebrate achievement", type="primary"):
        if not reduce_motion:
            st.balloons()
        else:
            st.success("Green Guardian achievement unlocked!")
    st.subheader("Community action starter kit")
    for title, detail in [
        (
            "Anti-idling campaign",
            "Encourage drivers to switch off engines when safely parked.",
        ),
        (
            "School clean-air plan",
            "Share official AQI guidance and agree on indoor alternatives to outdoor sports.",
        ),
        (
            "Neighbourhood awareness",
            "Share verified information and report relevant pollution concerns through official local channels.",
        ),
    ]:
        card("Community initiative", title, detail)
    st.download_button(
        "Download my action checklist",
        "VAYU AI — self-reported action checklist\n"
        + "\n".join(f"[{'x' if n in done else ' '}] {n}" for n in actions),
        "vayu_community_actions.txt",
        "text/plain",
    )
    st.caption(
        "Progress is stored only for this browser session. This is not a shared community leaderboard."
    )

elif page == "About Us":
    st.subheader("Our purpose")
    st.write(
        "VAYU AI is a GenAI-powered clean-air companion built to help families and communities navigate winter smog and urban air pollution. It connects local air quality estimates with practical, personalised decisions for a healthier and more sustainable everyday life."
    )
    a, b, c = st.columns(3)
    with a:
        card(
            "01 / Understand",
            "Know your air",
            "Location-based air quality, forecasts and interactive visualisations.",
        )
    with b:
        card(
            "02 / Personalise",
            "Make it relevant",
            "AI recommendations tailored to everyday routines, household needs and budget.",
        )
    with c:
        card(
            "03 / Act",
            "Build better habits",
            "Practical indoor precautions, low-emission alternatives and community challenges.",
        )
    st.markdown(
        '<div class="about-creator"><p>DESIGNED &amp; DEVELOPED BY</p><h2>Nilaksha Sinha Roy</h2><p>Creator of VAYU AI · Environmental Intelligence Platform</p></div>',
        unsafe_allow_html=True,
    )
    st.subheader("How VAYU AI works")
    st.write(
        "Device location or city search → outdoor air quality estimates → personalised guidance → practical action. The platform uses Open-Meteo / CAMS estimates, Google Gemini, and independent rule-based planning tools. Explore the methodology below for important limitations."
    )
    st.button(
        "Explore VAYU AI →",
        key="about_explore",
        on_click=navigate,
        args=("Overview",),
        type="primary",
        use_container_width=True,
    )

st.divider()
with st.expander("Data sources, methodology and limitations"):
    st.markdown(
        "- [Open-Meteo air quality documentation](https://open-meteo.com/en/docs/air-quality-api) — model-based outdoor air estimates and forecasts.\n- [AirNow AQI basics](https://www.airnow.gov/aqi/aqi-basics/) — US AQI interpretation.\n- [US EPA indoor air quality](https://www.epa.gov/indoor-air-quality-iaq) — general indoor air guidance.\n- [CPCB](https://cpcb.nic.in/) — Indian official environmental information; its AQI scale is different.\n- Gemini generates personalised language recommendations; its answers may be incorrect. The rule-based fallback, source checklist and commute calculator are separate deterministic tools.\n- No physical indoor sensor, clinical validation, guaranteed exposure reduction or measured community impact is claimed."
    )
st.markdown(
    """<div class="vayu-footer"><strong>VAYU AI</strong> · Breathe Better. Live Smarter. Act Greener.<br>Designed &amp; developed by <strong>Nilaksha Sinha Roy</strong><br>Environmental decision support, not medical advice.</div>""",
    unsafe_allow_html=True,
)

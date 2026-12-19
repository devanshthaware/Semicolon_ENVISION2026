from __future__ import annotations

import io
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="AeroGuard AI | Wildlife Intelligence", page_icon="🛫", layout="wide")

# ---------- Theme ----------
st.markdown("""
<style>
:root { --ag-bg:#0b1220; --ag-panel:#111c2e; --ag-line:#22334b; --ag-muted:#91a4bd; }
.stApp { background: radial-gradient(circle at 15% 0%, #14243b 0, #0b1220 42%, #080e19 100%); color:#edf4ff; }
.block-container { padding-top:1.35rem; max-width:1500px; }
[data-testid="stSidebar"] { background:#0c1727; border-right:1px solid #22334b; }
[data-testid="stMetric"] { background:linear-gradient(145deg,#14243a,#101b2c); border:1px solid #263a55; padding:14px 16px; border-radius:14px; }
[data-testid="stMetricLabel"] { color:#9fb1c8; }
[data-testid="stMetricValue"] { color:#f4f8ff; }
.ag-hero { padding:25px 28px; border:1px solid #263b58; border-radius:18px; background:linear-gradient(115deg,rgba(26,53,82,.95),rgba(14,27,45,.92)); margin-bottom:18px; }
.ag-kicker { color:#6ed8d0; font-size:12px; font-weight:700; letter-spacing:2px; }
.ag-title { font-size:32px; font-weight:800; margin:5px 0 3px 0; color:#f5f9ff; }
.ag-sub { color:#b2c2d7; font-size:14px; }
.ag-section { font-size:19px; font-weight:750; color:#e9f2ff; margin:8px 0 10px 0; }
.ag-note { color:#9fb1c8; font-size:12px; }
div[data-testid="stDataFrame"] { border:1px solid #263a55; border-radius:12px; overflow:hidden; }
.stTabs [data-baseweb="tab-list"] { gap:8px; }
.stTabs [data-baseweb="tab"] { background:#132238; border-radius:9px; padding:8px 14px; }
</style>
""", unsafe_allow_html=True)

# ---------- Data helpers ----------
ALIASES = {
    "date": ["incident_date", "incident date", "date", "strike_date", "incidentdate"],
    "airport": ["airport", "airport_name", "airport name", "airport_id", "airport_ident", "origin"],
    "species": ["species", "species_name", "wildlife_species", "wildlife"],
    "damage": ["damage", "damage_level", "aircraft_damage", "damage_description"],
    "fatalities": ["fatalities", "fatality", "number_of_fatalities"],
    "injuries": ["injuries", "injury", "number_of_injuries"],
    "latitude": ["latitude", "lat", "airport_latitude"],
    "longitude": ["longitude", "lon", "lng", "airport_longitude"],
    "state": ["state", "airport_state", "region"],
    "phase": ["phase_of_flight", "flight_phase", "phase"],
    "time": ["time", "incident_time", "time_of_day"],
}

def norm(s):
    return str(s).strip().lower().replace("-", "_").replace(" ", "_")

def guess_col(df, key):
    cols = {norm(c): c for c in df.columns}
    for a in ALIASES[key]:
        if norm(a) in cols:
            return cols[norm(a)]
    return None

def read_csv_file(upload):
    try:
        return pd.read_csv(upload, low_memory=False)
    except UnicodeDecodeError:
        upload.seek(0)
        return pd.read_csv(upload, encoding="latin-1", low_memory=False)

def load_inputs():
    st.sidebar.markdown("## Data workspace")
    st.sidebar.caption("Upload authentic data collected from your documented sources.")
    uploads = st.sidebar.file_uploader(
        "Upload CSV files", type=["csv"], accept_multiple_files=True,
        help="Upload the cleaned strike records, airport metadata and optional weather table."
    )
    local_dir = st.sidebar.text_input("Or local data folder", value="data/processed")
    frames = {}
    for f in uploads or []:
        try:
            frames[f.name] = read_csv_file(f)
        except Exception as e:
            st.sidebar.error(f"Could not read {f.name}: {e}")
    if not frames:
        p = Path(local_dir)
        if p.exists() and p.is_dir():
            for f in p.glob("*.csv"):
                try:
                    frames[f.name] = pd.read_csv(f, low_memory=False)
                except Exception:
                    pass
    return frames

def find_frame(frames, words):
    for name, df in frames.items():
        n = name.lower()
        if any(w in n for w in words):
            return df.copy(), name
    return None, None

def standardize(df):
    d = df.copy()
    mapping = {k: guess_col(d, k) for k in ALIASES}
    out = pd.DataFrame(index=d.index)
    for k, col in mapping.items():
        if col is not None:
            out[k] = d[col]
    # Keep original columns available for diagnostics and text exploration.
    out["_source_row"] = np.arange(len(out))
    if "date" in out:
        out["date"] = pd.to_datetime(out["date"], errors="coerce")
        out["year"] = out["date"].dt.year
        out["month"] = out["date"].dt.month
        out["season"] = out["month"].map({
            12:"Winter",1:"Winter",2:"Winter",3:"Spring",4:"Spring",5:"Spring",
            6:"Summer",7:"Summer",8:"Summer",9:"Autumn",10:"Autumn",11:"Autumn"
        })
    for c in ["fatalities", "injuries", "latitude", "longitude"]:
        if c in out:
            out[c] = pd.to_numeric(out[c], errors="coerce")
    if "airport" in out:
        out["airport"] = out["airport"].astype("string").str.strip()
    if "species" in out:
        out["species"] = out["species"].astype("string").str.strip().replace("", pd.NA)
    return out, mapping

def moneyless_risk(df):
    """Transparent descriptive index, not a calibrated collision probability."""
    d = df.copy()
    if d.empty:
        return d
    counts = d.groupby("airport", dropna=False).size().rename("strike_reports")
    if "damage" in d:
        severe = d["damage"].fillna("").astype(str).str.lower().str.contains(
            r"destroy|substantial|major|fatal|high", regex=True
        )
        severe_counts = severe.groupby(d["airport"]).sum().rename("severe_reports")
        counts = counts.to_frame().join(severe_counts, how="left").fillna(0)
    else:
        counts = counts.to_frame()
        counts["severe_reports"] = 0
    counts["count_index"] = counts["strike_reports"].rank(pct=True) * 70
    counts["severity_index"] = counts["severe_reports"].rank(pct=True) * 30
    counts["descriptive_risk_index"] = (counts["count_index"] + counts["severity_index"]).round(1)
    counts["risk_band"] = pd.cut(counts["descriptive_risk_index"], [-0.1, 33.3, 66.7, 100],
                                  labels=["Lower observed", "Moderate observed", "Higher observed"])
    return counts.sort_values("descriptive_risk_index", ascending=False).reset_index()

def fmt(n):
    return f"{int(n):,}" if pd.notna(n) else "—"

# ---------- Header ----------
st.markdown("""
<div class="ag-hero">
 <div class="ag-kicker">AVIATION SAFETY • WILDLIFE INTELLIGENCE</div>
 <div class="ag-title">AeroGuard AI</div>
 <div class="ag-sub">Airport wildlife-strike analytics, historical patterns and evidence-led prevention priorities.</div>
</div>
""", unsafe_allow_html=True)

frames = load_inputs()
if not frames:
    st.info("Upload your collected CSV files in the sidebar, or place them in `data/processed/` and run the app again.")
    st.markdown("### Expected inputs")
    st.markdown("""
    - **Wildlife strike records**: one row per reported incident. Recommended fields include incident date, airport, species and damage.
    - **Airport metadata** (optional): airport identifier/name, latitude, longitude, state/country.
    - **Weather data** (optional): airport/location, date or month, and the collected meteorological variables.

    This app does not create sample incidents. It only analyses the real records you provide.
    """)
    st.stop()

strike_raw, strike_name = find_frame(frames, ["strike", "wildlife", "faa", "incident"])
if strike_raw is None:
    strike_name, strike_raw = next(iter(frames.items()))
    strike_raw = strike_raw.copy()
st.sidebar.success(f"Primary table: {strike_name}")
data, mapping = standardize(strike_raw)

# optional airport metadata
airport_raw, airport_name = find_frame(frames, ["airport", "ourairports"])
if airport_raw is not None:
    latc, lonc = guess_col(airport_raw, "latitude"), guess_col(airport_raw, "longitude")
    idc, namec = guess_col(airport_raw, "airport"), None
    if idc and latc and lonc:
        airport_meta = airport_raw[[idc, latc, lonc]].copy()
        airport_meta.columns = ["airport", "latitude_meta", "longitude_meta"]
        airport_meta["airport"] = airport_meta["airport"].astype("string").str.strip()
        if "airport" in data:
            data = data.merge(airport_meta.drop_duplicates("airport"), on="airport", how="left")
            if "latitude" not in data: data["latitude"] = data["latitude_meta"]
            else: data["latitude"] = data["latitude"].fillna(data["latitude_meta"])
            if "longitude" not in data: data["longitude"] = data["longitude_meta"]
            else: data["longitude"] = data["longitude"].fillna(data["longitude_meta"])

# ---------- Filters ----------
st.sidebar.markdown("---")
st.sidebar.markdown("## Filters")
filtered = data.copy()
if "date" in filtered and filtered["date"].notna().any():
    min_d, max_d = filtered["date"].min().date(), filtered["date"].max().date()
    date_range = st.sidebar.date_input("Incident date range", value=(min_d, max_d), min_value=min_d, max_value=max_d)
    if isinstance(date_range, tuple) and len(date_range) == 2:
        filtered = filtered[filtered["date"].dt.date.between(date_range[0], date_range[1])]
if "airport" in filtered and filtered["airport"].notna().any():
    opts = sorted(filtered["airport"].dropna().astype(str).unique())
    chosen = st.sidebar.multiselect("Airport", opts, default=[])
    if chosen: filtered = filtered[filtered["airport"].astype(str).isin(chosen)]
if "species" in filtered and filtered["species"].notna().any():
    opts = sorted(filtered["species"].dropna().astype(str).unique())
    chosen_species = st.sidebar.multiselect("Species", opts, default=[])
    if chosen_species: filtered = filtered[filtered["species"].astype(str).isin(chosen_species)]

# ---------- Navigation ----------
page = st.sidebar.radio("Navigate", ["Overview", "Patterns & EDA", "Airport Risk", "Geographic View", "Data Quality & Sources"])

st.caption(f"Loaded **{len(strike_raw):,}** rows from `{strike_name}` • Showing **{len(filtered):,}** rows after filters.")
if "date" not in filtered or filtered["date"].notna().sum() == 0:
    st.warning("Date field was not detected. Date-based charts are hidden until the incident date column is mapped.")
if "airport" not in filtered:
    st.warning("Airport field was not detected. Airport comparisons and risk ranking need an airport identifier/name.")

# ---------- Overview ----------
if page == "Overview":
    st.markdown('<div class="ag-section">Operational snapshot</div>', unsafe_allow_html=True)
    total = len(filtered)
    airports = filtered["airport"].nunique() if "airport" in filtered else 0
    species_n = filtered["species"].nunique() if "species" in filtered else 0
    severe_n = 0
    if "damage" in filtered:
        severe_n = int(filtered["damage"].fillna("").astype(str).str.lower().str.contains(
            r"destroy|substantial|major|fatal|high", regex=True).sum())
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Reported strike records", fmt(total))
    c2.metric("Airports represented", fmt(airports))
    c3.metric("Species categories", fmt(species_n))
    c4.metric("Severe-damage descriptions", fmt(severe_n))
    left,right = st.columns([1.45,1])
    with left:
        st.markdown('<div class="ag-section">Reported strikes over time</div>', unsafe_allow_html=True)
        if "date" in filtered and filtered["date"].notna().any():
            trend = filtered.dropna(subset=["date"]).groupby(filtered["date"].dt.to_period("M")).size().reset_index(name="reports")
            trend["month"] = trend.iloc[:,0].astype(str)
            fig = px.area(trend, x="month", y="reports", template="plotly_dark")
            fig.update_traces(line_color="#52c7c2", fillcolor="rgba(82,199,194,.16)")
            fig.update_layout(height=330, margin=dict(l=8,r=8,t=15,b=8), xaxis_title="", yaxis_title="Reports")
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("No usable incident date column.")
    with right:
        st.markdown('<div class="ag-section">Most reported species</div>', unsafe_allow_html=True)
        if "species" in filtered:
            s = filtered["species"].fillna("Not recorded").value_counts().head(10).reset_index()
            s.columns = ["Species", "Reports"]
            fig = px.bar(s.sort_values("Reports"), x="Reports", y="Species", orientation="h", template="plotly_dark")
            fig.update_traces(marker_color="#79a9f5")
            fig.update_layout(height=330, margin=dict(l=8,r=8,t=15,b=8))
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("No species column detected.")
    st.markdown('<div class="ag-section">Highest observed airport report volumes</div>', unsafe_allow_html=True)
    if "airport" in filtered:
        top = filtered["airport"].value_counts().head(12).rename_axis("Airport").reset_index(name="Reported strikes")
        fig = px.bar(top, x="Airport", y="Reported strikes", template="plotly_dark")
        fig.update_traces(marker_color="#e5a84b")
        fig.update_layout(height=300, margin=dict(l=8,r=8,t=15,b=8))
        st.plotly_chart(fig, use_container_width=True)
    st.warning("These are historical report counts, not collision rates. Without aircraft movement/exposure data, airports cannot be fairly compared by operational risk.")

# ---------- Patterns ----------
elif page == "Patterns & EDA":
    st.markdown('<div class="ag-section">Temporal and ecological patterns</div>', unsafe_allow_html=True)
    a,b = st.columns(2)
    with a:
        if "month" in filtered and filtered["month"].notna().any():
            m = filtered.groupby("month").size().reindex(range(1,13), fill_value=0).reset_index(name="Reports")
            m["Month"] = m["month"].map(lambda x: pd.Timestamp(2000,x,1).strftime("%b"))
            fig = px.bar(m, x="Month", y="Reports", template="plotly_dark", title="Monthly report distribution")
            fig.update_traces(marker_color="#52c7c2")
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("Monthly analysis requires a usable date field.")
    with b:
        if "season" in filtered:
            s = filtered["season"].value_counts().reindex(["Winter","Spring","Summer","Autumn"]).fillna(0).reset_index()
            s.columns = ["Season","Reports"]
            fig = px.pie(s, names="Season", values="Reports", hole=.52, template="plotly_dark", title="Seasonal distribution")
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("Seasonal analysis requires a usable date field.")
    c,d = st.columns(2)
    with c:
        if "phase" in filtered:
            p = filtered["phase"].fillna("Not recorded").value_counts().head(12).reset_index()
            p.columns = ["Flight phase","Reports"]
            fig = px.bar(p, x="Reports", y="Flight phase", orientation="h", template="plotly_dark", title="Flight phase")
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("No flight-phase field detected.")
    with d:
        if "damage" in filtered:
            p = filtered["damage"].fillna("Not recorded").astype(str).value_counts().head(12).reset_index()
            p.columns = ["Damage description","Reports"]
            fig = px.bar(p, x="Reports", y="Damage description", orientation="h", template="plotly_dark", title="Damage descriptions")
            st.plotly_chart(fig, use_container_width=True)
        else: st.info("No damage field detected.")
    st.markdown('<div class="ag-section">Species by month heatmap</div>', unsafe_allow_html=True)
    if {"species","month"}.issubset(filtered.columns):
        heat = filtered.dropna(subset=["species","month"]).groupby(["species","month"]).size().reset_index(name="reports")
        heat = heat.sort_values("reports", ascending=False).groupby("species").head(12)
        piv = heat.pivot(index="species", columns="month", values="reports").fillna(0)
        fig = px.imshow(piv, aspect="auto", color_continuous_scale="Tealgrn", template="plotly_dark",
                        labels=dict(x="Month", y="Species", color="Reports"))
        st.plotly_chart(fig, use_container_width=True)
    else: st.info("Heatmap needs both species and incident date.")

# ---------- Airport risk ----------
elif page == "Airport Risk":
    st.markdown('<div class="ag-section">Airport-level observed reporting profile</div>', unsafe_allow_html=True)
    if "airport" not in filtered:
        st.error("Airport column is required for this page.")
    else:
        risk = moneyless_risk(filtered.dropna(subset=["airport"]))
        st.info("The index below is a descriptive prioritisation aid based on relative report volume and severe-damage descriptions in the currently filtered records. It is not a probability of collision and is not a trained predictive model.")
        if not risk.empty:
            fig = px.bar(risk.head(20).sort_values("descriptive_risk_index"), x="descriptive_risk_index", y="airport",
                         color="risk_band", orientation="h", template="plotly_dark",
                         labels={"descriptive_risk_index":"Descriptive index (0–100)","airport":"Airport","risk_band":"Observed band"})
            fig.update_layout(height=520, margin=dict(l=8,r=8,t=10,b=8))
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(risk, use_container_width=True, hide_index=True)
            csv = risk.to_csv(index=False).encode("utf-8")
            st.download_button("Download airport index CSV", csv, "aeroguard_airport_observed_index.csv", "text/csv")
        else: st.info("No airport records available after filtering.")

# ---------- Map ----------
elif page == "Geographic View":
    st.markdown('<div class="ag-section">Reported strike locations</div>', unsafe_allow_html=True)
    if {"latitude","longitude"}.issubset(filtered.columns):
        geo = filtered.dropna(subset=["latitude","longitude"]).copy()
        geo = geo[geo["latitude"].between(-90,90) & geo["longitude"].between(-180,180)]
        if not geo.empty:
            if "airport" in geo:
                points = geo.groupby(["airport","latitude","longitude"]).size().reset_index(name="reports")
                st.map(points.rename(columns={"latitude":"lat","longitude":"lon"}), size="reports", color="#52c7c2")
                st.caption("Markers represent coordinates present in the source records or matched airport metadata. They are not exact wildlife strike locations unless the source explicitly says so.")
                st.dataframe(points.sort_values("reports", ascending=False), use_container_width=True, hide_index=True)
            else:
                st.map(geo.rename(columns={"latitude":"lat","longitude":"lon"}))
        else: st.info("No valid coordinate pairs found.")
    else:
        st.info("No latitude/longitude columns were detected. Upload airport metadata with coordinates or a strike table that contains coordinates.")

# ---------- Quality & sources ----------
elif page == "Data Quality & Sources":
    st.markdown('<div class="ag-section">Dataset inventory</div>', unsafe_allow_html=True)
    inventory = []
    for name, df in frames.items():
        buf = io.BytesIO()
        df.to_csv(buf, index=False)
        inventory.append({"File":name, "Rows":len(df), "Columns":len(df.columns),
                          "Approx. in-memory CSV size (MB)":round(buf.tell()/1_000_000,3),
                          "Missing cells":int(df.isna().sum().sum()),
                          "Duplicate rows":int(df.duplicated().sum())})
    st.dataframe(pd.DataFrame(inventory), use_container_width=True, hide_index=True)
    st.caption("The size shown is a CSV serialization estimate for the loaded table, not the original downloaded file size. Use the source reference report for the original file size.")
    st.markdown('<div class="ag-section">Primary table field mapping</div>', unsafe_allow_html=True)
    mp = pd.DataFrame([{"Standard field":k,"Detected source column":v or "Not detected"} for k,v in mapping.items()])
    st.dataframe(mp, use_container_width=True, hide_index=True)
    q1,q2,q3 = st.columns(3)
    q1.metric("Missing cells", fmt(int(strike_raw.isna().sum().sum())))
    q2.metric("Duplicate rows", fmt(int(strike_raw.duplicated().sum())))
    q3.metric("Columns", fmt(len(strike_raw.columns)))
    st.markdown('<div class="ag-section">Missingness by field</div>', unsafe_allow_html=True)
    miss = strike_raw.isna().mean().mul(100).sort_values(ascending=False).head(20).reset_index()
    miss.columns = ["Field","Missing (%)"]
    fig = px.bar(miss.sort_values("Missing (%)"), x="Missing (%)", y="Field", orientation="h", template="plotly_dark")
    st.plotly_chart(fig, use_container_width=True)
    st.markdown('<div class="ag-section">Source and interpretation notes</div>', unsafe_allow_html=True)
    st.markdown("""
    - **FAA Wildlife Strike Database**: use the official FAA source and record the exact download date, file size and checksum. Reports are voluntary; under-reporting and reporting bias are possible.
    - **OurAirports**: useful for airport identifiers and coordinates. Community-maintained metadata may contain inaccuracies.
    - **NASA POWER**: optional meteorological context. Monthly gridded values are not equivalent to runway-level observations.
    - **Interpretation**: report counts are not exposure-adjusted rates. A high count can reflect traffic volume, reporting practices or airport size.
    """)
    st.markdown("**Recommended provenance fields:** source URL, retrieval timestamp (UTC), original filename, original bytes, SHA-256, licence/terms, query parameters, transformation notes.")

st.markdown("---")
st.markdown('<div class="ag-note">AeroGuard AI • PS08 prototype • Historical reporting analytics only. Validate field mappings and source provenance before presenting results.</div>', unsafe_allow_html=True)

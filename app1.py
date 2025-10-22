# app.py
# ------------------------------
# Real Estate Microburbs Dashboard (Streamlit)
# Purpose: Turn complex nested JSON (API sandbox) into an interactive, self-explanatory dashboard.
# Notes:
# - Paste your API sandbox JSON payload into the `RAW_PAYLOAD` string below or load from a file/API.
# - All comments, variables, and labels are in English.
# - This file can be run via:  streamlit run app.py
# ------------------------------

import json
import math
from datetime import datetime
from typing import Any, Dict, List

import numpy as np
import pandas as pd
import streamlit as st
import altair as alt
import pydeck as pdk

# =====================================================
# 1) Replace with your API sandbox response if needed
# =====================================================
RAW_PAYLOAD = """
{
  "results": [
    {
      "address": {"sa1":"11101120615","sal":"Belmont North","state":"NSW","street":"25 Seacroft Close"},
      "area_level": "address",
      "area_name": "25 Seacroft Close, Belmont North, NSW",
      "attributes": {
        "bathrooms": 2,"bedrooms": 4,"building_size":"None",
        "description":"Positioned on an expansive block ...",
        "garage_spaces": 2,"land_size":"973 m²"
      },
      "coordinates": {"latitude": -33.01183148, "longitude": 151.67286749},
      "gnaf_pid": "GANSW704079896",
      "listing_date": "2025-10-07",
      "price": 1250000,
      "property_type": "House"
    },
    {
      "address": {"sa1":"11101120615","sal":"Belmont North","state":"NSW","street":"1/2A John Street"},
      "area_level": "address",
      "area_name": "1/2A John Street, Belmont North, NSW",
      "attributes": {
        "bathrooms": 1,"bedrooms": 2,"building_size":"—",
        "description":"Conveniently located unit ...",
        "garage_spaces": 1,"land_size":"-"
      },
      "coordinates": {"latitude": -33.01225, "longitude": 151.6731},
      "gnaf_pid": "GANSW704071111",
      "listing_date": "2025-10-18",
      "price": 650000,
      "property_type": "Unit"
    }
  ]
}
"""

# =====================================================
# 2) Helpers
# =====================================================
def to_float_m2(val: Any) -> float:
    """Parse '973 m²', '973 sqm', '-', 'None', '—' into a float square meters value or NaN."""
    if val is None:
        return np.nan
    s = str(val).strip().lower().replace("sqm", "m2").replace("m²", "m2").replace(",", "")
    if s in {"", "-", "none", "—"}:
        return np.nan
    # extract digits
    num = "".join(ch for ch in s if (ch.isdigit() or ch=='.'))
    try:
        return float(num) if num != "" else np.nan
    except:
        return np.nan

@st.cache_data(show_spinner=False)
def load_dataframe(raw_payload: str) -> pd.DataFrame:
    data = json.loads(raw_payload)
    df = pd.json_normalize(data["results"], sep="_")
    # Rename for readability
    rename_map = {
        "address_street": "street",
        "address_sal": "suburb",
        "address_state": "state",
        "area_name": "full_address",
        "attributes_bedrooms": "bedrooms",
        "attributes_bathrooms": "bathrooms",
        "attributes_garage_spaces": "garage_spaces",
        "attributes_land_size": "land_size",
        "attributes_building_size": "building_size",
        "coordinates_latitude": "lat",
        "coordinates_longitude": "lon",
    }
    df = df.rename(columns=rename_map)
    # Derived fields
    df["land_size_m2"] = df["land_size"].apply(to_float_m2)
    df["building_size_m2"] = df["building_size"].apply(to_float_m2)
    # Types
    df["listing_date"] = pd.to_datetime(df.get("listing_date", pd.NaT), errors="coerce")
    for col in ["bedrooms", "bathrooms", "garage_spaces", "price", "lat", "lon"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    # Derived KPI
    df["price_per_m2"] = np.where(
        (df["price"].notna()) & (df["land_size_m2"].notna()) & (df["land_size_m2"] > 0),
        df["price"] / df["land_size_m2"],
        np.nan,
    )
    return df

def kpi(value, label):
    """A small helper to render a KPI number and label."""
    st.markdown(f"""
    <div style="text-align:center">
      <div style="font-size:1.6rem; font-weight:700">{value}</div>
      <div style="color:#666">{label}</div>
    </div>
    """, unsafe_allow_html=True)

def human_money(x):
    if pd.isna(x):
        return "—"
    try:
        return f"${x:,.0f}"
    except:
        return "—"

# =====================================================
# 3) Sidebar controls
# =====================================================
st.set_page_config(page_title="Microburbs Real Estate Dashboard", layout="wide")
st.title("🏡 Real Estate Microburbs Dashboard")
st.caption("Turn nested API data into interactive insights. (Demo)")

with st.sidebar:
    st.header("Filters")
    raw_input = st.toggle("Paste custom API JSON", value=False, help="Toggle to paste your sandbox response here.")
    payload_text = RAW_PAYLOAD
    if raw_input:
        payload_text = st.text_area("API JSON", value=RAW_PAYLOAD, height=240)
    df = load_dataframe(payload_text)

    suburbs = sorted(df["suburb"].dropna().unique().tolist())
    types = sorted(df["property_type"].dropna().unique().tolist())

    chosen_suburbs = st.multiselect("Suburb", suburbs, default=suburbs)
    chosen_types = st.multiselect("Property Type", types, default=types)

    min_beds, max_beds = int(df["bedrooms"].min(skipna=True) if df["bedrooms"].notna().any() else 0), int(df["bedrooms"].max(skipna=True) if df["bedrooms"].notna().any() else 5)
    beds = st.slider("Bedrooms", min_value=min_beds, max_value=max_beds, value=(min_beds, max_beds))

    price_min = int(df["price"].min(skipna=True) if df["price"].notna().any() else 0)
    price_max = int(df["price"].max(skipna=True) if df["price"].notna().any() else 2_000_000)
    price_range = st.slider("Price range (AUD)", min_value=price_min, max_value=price_max, value=(price_min, price_max), step=10000)

# Apply filters
mask = (
    df["suburb"].isin(chosen_suburbs) &
    df["property_type"].isin(chosen_types) &
    df["bedrooms"].between(beds[0], beds[1], inclusive="both") &
    df["price"].between(price_range[0], price_range[1], inclusive="both")
)
fdf = df[mask].copy()

# =====================================================
# 4) KPIs
# =====================================================
st.subheader("Key Metrics")
col1, col2, col3, col4 = st.columns(4)
with col1: kpi(len(fdf), "Listings")
with col2: kpi(human_money(fdf["price"].median()), "Median Price")
with col3: 
    med_ppm2 = fdf["price_per_m2"].median()
    kpi(f"{med_ppm2:,.0f} $/m²" if not math.isnan(med_ppm2) else "—", "Median $/m²")
with col4:
    med_beds = fdf["bedrooms"].median()
    kpi(f"{med_beds:.1f}" if not math.isnan(med_beds) else "—", "Median Beds")

st.markdown("---")

# =====================================================
# 5) Charts (Altair)
# =====================================================
left, right = st.columns((1,1))

with left:
    st.markdown("**Listings by property type**")
    chart1 = (
        alt.Chart(fdf)
        .mark_bar()
        .encode(
            x=alt.X("count():Q", title="Count"),
            y=alt.Y("property_type:N", sort='-x', title="Property Type"),
            tooltip=[alt.Tooltip("property_type"), alt.Tooltip("count():Q", title="Count")]
        )
        .properties(height=220)
    )
    st.altair_chart(chart1, use_container_width=True)

with right:
    st.markdown("**Price distribution (AUD)**")
    chart2 = (
        alt.Chart(fdf.dropna(subset=["price"]))
        .transform_bin("price_bin", field="price", bin=alt.Bin(maxbins=20))
        .mark_bar()
        .encode(
            x=alt.X("price_bin:Q", title="Price (binned)"),
            y=alt.Y("count():Q", title="Count"),
            tooltip=[alt.Tooltip("count():Q"), alt.Tooltip("price_bin:Q")]
        )
        .properties(height=220)
    )
    st.altair_chart(chart2, use_container_width=True)

st.markdown("---")

st.markdown("**Beds vs Price (scatter)**")
scatter = (
    alt.Chart(fdf.dropna(subset=["bedrooms", "price"]))
    .mark_circle(size=80, opacity=0.7)
    .encode(
        x=alt.X("bedrooms:Q", title="Bedrooms"),
        y=alt.Y("price:Q", title="Price (AUD)"),
        color=alt.Color("property_type:N", legend=alt.Legend(title="Type")),
        tooltip=["full_address","bedrooms","bathrooms","property_type","price","land_size_m2"]
    )
    .properties(height=280)
)
st.altair_chart(scatter, use_container_width=True)

# =====================================================
# 6) Map (PyDeck)
# =====================================================
st.markdown("---")
st.subheader("Map")
if {"lat","lon"}.issubset(fdf.columns) and fdf[["lat","lon"]].notna().all(axis=1).any():
    view_state = pdk.ViewState(
        latitude=float(fdf["lat"].median() if fdf["lat"].notna().any() else -33.87),
        longitude=float(fdf["lon"].median() if fdf["lon"].notna().any() else 151.21),
        zoom=11, pitch=0
    )
    layer = pdk.Layer(
        "ScatterplotLayer",
        data=fdf.dropna(subset=["lat","lon"]),
        get_position='[lon, lat]',
        get_radius=25,
        pickable=True,
    )
    tooltip = {
        "html": "<b>{full_address}</b><br/>Type: {property_type}<br/>Beds: {bedrooms}<br/>Price: {price}<br/>Land: {land_size_m2} m²",
        "style": {"backgroundColor": "steelblue", "color": "white"}
    }
    st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view_state, tooltip=tooltip))
else:
    st.info("No valid latitude/longitude found to display a map.")

# =====================================================
# 7) Data table and export
# =====================================================
st.subheader("Data")
st.dataframe(
    fdf[["full_address","suburb","property_type","bedrooms","bathrooms","garage_spaces","price","land_size_m2","price_per_m2","listing_date","lat","lon"]]
      .sort_values(["suburb","property_type","price"], ascending=[True, True, False]),
    use_container_width=True
)

csv = fdf.to_csv(index=False).encode("utf-8")
st.download_button("⬇️ Download filtered CSV", data=csv, file_name="filtered_listings.csv", mime="text/csv")

with st.expander("About this dashboard"):
    st.markdown("""
    **What this shows:**  
    - How to flatten nested API JSON into a clean DataFrame  
    - Derive interpretable metrics (e.g., price per square meter)  
    - Provide filters and KPIs to help users self-serve insights  
    - Visualize distribution, relationships, and geography  
    
    **How to adapt:** Replace the `RAW_PAYLOAD` with your real API response or wire up an HTTP request.  
    """)

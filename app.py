# app.py
# ---------------------------------------------------------
# Microburbs Real Estate Dashboard (Full Metadata Version)
# ---------------------------------------------------------
# - Accepts/pastes your API sandbox JSON
# - Normalizes nested fields and preserves key metadata:
#   sa1, gnaf_pid, area_level, area_name, address fields,
#   attributes (beds, baths, garage_spaces, land_size, building_size, description),
#   coordinates, listing_date, price, property_type.
# - Robust parsing for land/building sizes and None/"nan"/dashes.
# - Filters: suburb, property type, date range, beds/baths (incl. N/A), price,
#   keyword search across address/description.
# - Derives price_per_m2 (land) and price_per_bm2 (building).
# - KPIs, charts, map, rich table with togglable columns, CSV export, raw JSON view.
#
# Run:
#   pip install streamlit altair pandas numpy pydeck
#   streamlit run app.py
# ---------------------------------------------------------

from __future__ import annotations

import json
import math
from datetime import date
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st
import altair as alt
import pydeck as pdk
from pathlib import Path

# ============== Paste your payload here (default) ==============
# NOTE: Replaced Python 'None' with JSON 'null' to keep JSON valid.
RAW_PAYLOAD = """
{
  "results": [
    {
      "address": {
        "sa1": "11101120615",
        "sal": "Belmont North",
        "state": "NSW",
        "street": "25 Seacroft Close"
      },
      "area_level": "address",
      "area_name": "25 Seacroft Close, Belmont North, NSW",
      "attributes": {
        "bathrooms": 2,
        "bedrooms": 4,
        "building_size": "None",
        "description": "Positioned on an expansive block with lush bushland to the rear, this incredible property creates a private sanctuary accentuating effortless family living, complemented by multiple living spaces and fabulous resort-style entertaining.\n\nFramed by verdant views and flooded with natural light, open-plan living acts an enticing hub, showcasing richly toned timber floors and polished design. Offering distinct zones for living and dining, the space is centred by a gorgeous kitchen, where keen home cooks will appreciate gas cooking and quality appliances. With three bedrooms and a tastefully appointed bathroom set off to the side, the fourth bedroom and bathroom is positioned downstairs, alongside a handy second lounge room. Sure to be a standout for entertainers, the rear alfresco is an absolute delight, featuring a built-in pizza oven and a lush sweeping outlook. For the kids, the massive backyard is perfect for running around on, and could accommodate a pool, should you feel like adding on (STCA).\n\nSituated at the end of a cul-de-sac in a lovely, family-friendly neighbourhood, the setting is quiet yet convenient, thanks to its proximity to the Pacific Highway. The run into Newcastle takes about 20 minutes, while major shopping can be found nearby in Bennetts Green, Charlestown Square and Belmont. Close to lake and beach, it's also great for getting outdoors, with heaps of bushland to explore as well.\n\n- Gas kitchen with glossy white cabinetry, stone surfaces, modern appliances, breakfast bar\n- Three bedrooms on upper level, each with carpet and built-in robes\n- Spotless bathroom with shower over corner bath\n- Further family living, laundry and fourth bedroom open to alfresco\n- Workshop and under-house storage, garden shed in yard\n- Split-system AC, double enclosed carport\n- Moments to schools, Jewellstown Plaza and Tavern\n\n* This information, including but not limited to photographs (which may show boundaries), copywriting, floorplans, and site plans, has been prepared solely for the purpose of marketing this property. While all care has been taken to ensure accuracy, we do not accept any responsibility for errors, omissions, or inaccuracies. We strongly recommend that all interested parties make their own enquiries and seek independent advice, including speaking with their conveyancer regarding boundaries and, where appropriate, obtaining a surveyor's report, to verify the information provided.",
        "garage_spaces": 2,
        "land_size": "973 m²"
      },
      "coordinates": {
        "latitude": -33.01183148,
        "longitude": 151.67286749
      },
      "gnaf_pid": "GANSW704079896",
      "listing_date": "2025-10-07",
      "price": 1250000,
      "property_type": "House"
    },
    {
      "address": {
        "sa1": "11101120615",
        "sal": "Belmont North",
        "state": "NSW",
        "street": "67 Old Belmont Road"
      },
      "area_level": "address",
      "area_name": "67 Old Belmont Road, Belmont North, NSW",
      "attributes": {
        "bathrooms": 1,
        "bedrooms": 3,
        "building_size": "None",
        "description": "Full of character and warmth, this classic weatherboard cottage is the perfect opportunity for first home buyers or investors. \nSet in a sought-after Belmont North location, it offers generous living spaces, plenty of potential, and a lifestyle of comfort and convenience.\n\nKey Features:\n Three well-sized bedrooms, all with built in wardrobes\n Modern kitchen with excellent storage and functionality\n Spacious dining area\n Comfortable living area\n Large rear sunroom\n Neat bathroom with separate WC for convenience\n Large laundry with bonus storage room \n Reverse cycle air conditioning\n Double car garage with extra off-street parking\n Situated on a 556.4m block with reserve directly behind\n \nLocation & Lifestyle:\n 0.5km to Belmont North Public School\n 1.5km to Marks Oval\n 2.0km to Jewells Plaza\n 3.1km to Belmont's central shopping precinct",
        "garage_spaces": 2,
        "land_size": "556 m²"
      },
      "coordinates": {
        "latitude": -33.01649474,
        "longitude": 151.67157968
      },
      "gnaf_pid": "GANSW704073819",
      "listing_date": "2025-10-08",
      "price": 890000,
      "property_type": "House"
    },
    {
      "address": {
        "sa1": "11101120624",
        "sal": "Belmont North",
        "state": "NSW",
        "street": "17 Dulungra Avenue"
      },
      "area_level": "address",
      "area_name": "17 Dulungra Avenue, Belmont North, NSW",
      "attributes": {
        "bathrooms": 3,
        "bedrooms": 5,
        "building_size": "None",
        "description": "Expressions of Interest closes Tuesday 28th October\nThis beautifully presented five-bedroom, three-bathroom home combines generous proportions, modern finishes, and a flexible design, creating the perfect haven for growing families. With multiple living zones, a well-planned floor layout, and both indoor and outdoor spaces for relaxation and entertaining, it offers the ideal balance of lifestyle and convenience.\nAt the heart of the home is the contemporary kitchen, complete with stone benchtops, sleek appliances, a walk-in pantry, and abundant preparation space. Overlooking the open-plan dining and living areas, it creates a natural hub for family gatherings. The adjoining undercover entertaining area and fully fenced backyard can be viewed directly from the kitchen-perfect for hosting friends or keeping an eye on children at play.\nThe five bedrooms are all generously sized, including a luxurious master suite with two walk-in wardrobes and a private ensuite. Two additional bathrooms service the home, ensuring family practicality. Multiple living zones offer flexibility for relaxation, work, or play, while an elevated front balcony captures a leafy outlook, providing yet another retreat.\nEveryday comfort is assured with air conditioning, ceiling fans, and thoughtful design throughout, while ample storage is cleverly integrated across the home. A secure double garage with internal access and a large under-house storage area provide plenty of room for vehicles and equipment, with the bonus of an extra parking space at the top of the driveway. Energy efficiency and peace of mind are built in, thanks to solar panels, a security alarm system, water tank, and block-out window awnings.\nPerfectly located, you'll be approx. 500m to Floraville Public School and 3.3km to Belmont High School, with Jewells Plaza just 2.2km away and major retail options at Bennetts Green Homemakers Centre (approx. 3.5km) and Belmont Central (approx. 4.3km). Weekends are made for lifestyle, with Belmont Baths only approx. 4km away, Redhead Beach approx. 6.2km, and Warners Bay Foreshore approx. 7km.\nA true family sanctuary offering space, style, and a prime location-this is a home that will adapt with your family and deliver the lifestyle you've been searching for.\nThe information contained herein has been provided by people we believe to be reliable, however all interested parties must rely on their own enquiries.",
        "garage_spaces": 2,
        "land_size": "605 m²"
      },
      "coordinates": {
        "latitude": -33.01204354,
        "longitude": 151.66851581
      },
      "gnaf_pid": "GANSW715835616",
      "listing_date": "2025-10-08",
      "price": 1350000,
      "property_type": "House"
    },
    {
      "address": {
        "sa1": "11101120604",
        "sal": "Belmont North",
        "state": "NSW",
        "street": "5 Pinnaroo Close"
      },
      "area_level": "address",
      "area_name": "5 Pinnaroo Close, Belmont North, NSW",
      "attributes": {
        "bathrooms": 3,
        "bedrooms": 4,
        "building_size": "nan",
        "description": "This large family home offers many applications - positioned on the high side of the road enables you to take advantage of the sea breezes and lovely view to Lake Macquarie.\n\n\nFreshly painted the home is ready for you to move in and enjoy. Light-filled interiors are complemented by multiple indoor and outdoor living areas, perfect for family life and entertaining. Thoughtfully designed for family living, the homes layout flows effortlessly across levels and provides the new owner with opportunities to accommodate generations.\n\nIncluded in this lovely home:\n\tFormal entry and living space with stunning Cathedral Ceiling -\nflowing into an open plan living room and dining room all leading out to front deck with views to the lake\n\tKitchen with Caesarstone benchtops, double sink, Miele dishwasher and Electrolux oven and microwave\n\tFormal lounge\n\tMain bedroom has walk in robe, renovated ensuite and fan\n\tBedrooms 2 and 3 have built in robes and fans\n\tWalk in linen press\n\tMain bathroom features a corner spa and large shower\n\tAlfresco area and grassed back yard\n\nDownstairs\n\t4th bedroom with built in robes\n\tFamily room with split system air conditioning and a 3rd bathroom\n\tOversized double garage with storage room\n\t9m x 5m carport\n\tSolar electricity\n\nPositioned for both convenience and lifestyle, this home is just moments from local schools, shopping, the lake, and some of the regions best beaches and walking trails.  1.2 km to Jewells Primary School  2.1 km to Belmont Christian College  3.5 km to Belmont High School  Close to Jewells Shopping Centre, Redhead Beach, Lake Macquarie, the Fernleigh Track and major link roads to Newcastle and Sydney.\n\n\nDont miss your chance to secure a family home in a tightly held enclave with captivating views and room to grow.\n\nDisclaimer: We have obtained all information provided here from sources we believe to be reliable; however, we cannot guarantee its accuracy. Prospective purchasers are advised to carry out their own investigations and satisfy themselves of all aspects of such information including and without limitation, any income, rentals, dimensions, areas, zoning, inclusions and exclusions.",
        "garage_spaces": 3,
        "land_size": "768.0"
      },
      "coordinates": {
        "latitude": -33.02006063,
        "longitude": 151.6800542
      },
      "gnaf_pid": "GANSW704079805",
      "listing_date": "2025-10-13",
      "price": 1200000,
      "property_type": "House"
    },
    {
      "address": {
        "sa1": "11101120610",
        "sal": "Belmont North",
        "state": "NSW",
        "street": "30 John Fisher Road"
      },
      "area_level": "address",
      "area_name": "30 John Fisher Road, Belmont North, NSW",
      "attributes": {
        "bathrooms": 1,
        "bedrooms": 3,
        "building_size": "None",
        "description": "Welcome to 30 John Fisher Drive, Belmont North - a beautifully presented family home combining comfort, character, and convenience. Set on a 556.4m block in a quiet, well-regarded street with a leafy outlook, this residence offers a warm and inviting atmosphere with ample space for the whole family.\nKey Features:\n Three generous bedrooms, all with built-in robes\n Main bathroom plus 2nd WC off the spacious laundry\n Two large living areas, perfect for family relaxation and entertaining\n Stunning high ceilings with exposed beams in the rear living area\n Abundance of natural light throughout the home\n Ceiling fan in the main bedroom\n Split-system air conditioner in the second living space\n Spacious kitchen with ample storage and bench space\n Tandem double garage with lots of under-house storage\n Additional shed at the rear providing extra storage options\n Well-sized, low-maintenance yard ideal for families or hobby gardeners\nLocation & Lifestyle:\n Directly opposite a peaceful, scenic outlook\n 0.5km to Belmont Christian College\n 2.5km to Belmont Central Shopping Centre\n 2.5km to Belmont High School\n 4.5km to Redhead Beach\n Easy access to local parks, transport, and recreational facilities\n",
        "garage_spaces": 3,
        "land_size": "556 m²"
      },
      "coordinates": {
        "latitude": -33.02311367,
        "longitude": 151.66921469
      },
      "gnaf_pid": "GANSW704076321",
      "listing_date": "2025-10-20",
      "price": 900000,
      "property_type": "House"
    },
    {
      "address": {
        "sa1": "11101120609",
        "sal": "Belmont North",
        "state": "NSW",
        "street": "Unit 2, 1 Vincent Street"
      },
      "area_level": "address",
      "area_name": "Unit 2, 1 Vincent Street, Belmont North, NSW",
      "attributes": {
        "bathrooms": 1,
        "bedrooms": 2,
        "building_size": "None",
        "description": "Discover the epitome of comfortable retirement living in this completely renovated two-bedroom unit at the prestigious Calvary Nazareth Retirement Village. Unit 2 stands apart with its comprehensive full refurbishment, featuring a stunning brand new kitchen and luxurious brand new bathroom - ready for you to simply move in and enjoy.\nWhat sets Unit 2 apart:\nComplete full refurbishment throughout\nBrand new modern kitchen with quality fittings\nPristine new bathroom with contemporary finishes\nPremium presentation ready for immediate occupancy\nKey Features:\n2 generous bedrooms\nSpacious living area perfect for entertaining\nSingle carport for secure parking\nVisitor parking available for guests\nWelcoming community atmosphere\nPrime Location Benefits:\nJust 8 minutes to Bennetts Green Homemaker Centre\nOnly 6 minutes to Belmont Shopping Village\nEstablished retirement village with excellent amenities\nThis immaculately presented unit offers the perfect blend of modern comfort and village lifestyle. With everything brand new and move-in ready, Unit 2 represents exceptional value for discerning buyers seeking quality without compromise.\nYou may have to pay a departure fee to exit this village.",
        "garage_spaces": 1,
        "land_size": "None"
      },
      "coordinates": {
        "latitude": -33.02289234,
        "longitude": 151.66747673
      },
      "gnaf_pid": "GANSW718650493",
      "listing_date": "2025-04-29",
      "price": 599000,
      "property_type": "Unit"
    },
    {
      "address": {
        "sa1": "11101120634",
        "sal": "Belmont North",
        "state": "NSW",
        "street": "380-384 Pacific Highway"
      },
      "area_level": "address",
      "area_name": "380-384 Pacific Highway, Belmont North, NSW",
      "attributes": {
        "bathrooms": null,
        "bedrooms": null,
        "building_size": "1377.0",
        "description": "A rare strategic offering providing a prominent sought after northbound corner site location poised to capitalise on burgeoning local development.\n\n 1,377m* Site area\n\n Zone MU1: Mixed use\n\n Substantial 47.5m* Pacific Highway frontage\n\n Fenced hardstand yard\n\n Site office\n\n\nFor Sale: Expressions of Interest campaign closing 4PM Monday 27 October 2025.\nAll offers must be received by the Agent in writing by the deadline to be considered. \n\n\n\n\n*Approximately",
        "garage_spaces": null,
        "land_size": "1377.0"
      },
      "coordinates": {
        "latitude": -33.02305765,
        "longitude": 151.66381854
      },
      "gnaf_pid": "GANSW716483968",
      "listing_date": "2025-09-23",
      "price": 1800000,
      "property_type": "Unit"
    }
  ]
}
"""

# ======================= Helpers ===============================
def _to_float_m2(val: Any) -> float:
    """Parse '973 m²', '973 sqm', '1377.0', '-', 'None', '—', 'nan' to float m² or NaN."""
    if val is None:
        return np.nan
    s = str(val).strip().lower()
    if s in {"", "-", "none", "—", "nan"}:
        return np.nan
    # Normalize units
    s = s.replace("sqm", "m2").replace("m²", "m2").replace(",", "")
    # Keep digits and decimal points only
    num = "".join(ch for ch in s if (ch.isdigit() or ch == "."))
    try:
        return float(num) if num != "" else np.nan
    except Exception:
        return np.nan

@st.cache_data(show_spinner=False)
def load_dataframe(raw_payload: str) -> pd.DataFrame:
    # Robust parse with explicit error message
    try:
        data = json.loads(raw_payload)
    except json.JSONDecodeError as e:
        raise ValueError(
            "JSON parsing failed. Most likely there are raw line breaks inside quoted strings "
            "or invalid tokens. Make sure strings use \\n for newlines and values use JSON 'null' "
            "instead of Python 'None'."
        ) from e

    if "results" not in data or not isinstance(data["results"], list):
        return pd.DataFrame()

    df = pd.json_normalize(data["results"], sep="_")

    # Rename for readability (preserve SA1, etc.)
    rename_map = {
        "address_street": "street",
        "address_sal": "suburb",
        "address_state": "state",
        "address_sa1": "sa1",
        "area_name": "full_address",
        "attributes_bedrooms": "bedrooms",
        "attributes_bathrooms": "bathrooms",
        "attributes_garage_spaces": "garage_spaces",
        "attributes_land_size": "land_size",
        "attributes_building_size": "building_size",
        "attributes_description": "description",
        "coordinates_latitude": "lat",
        "coordinates_longitude": "lon",
    }
    df = df.rename(columns=rename_map)

    # Derived numeric sizes
    df["land_size_m2"] = df.get("land_size", np.nan).apply(_to_float_m2)
    df["building_size_m2"] = df.get("building_size", np.nan).apply(_to_float_m2)

    # Types and coercion
    if "listing_date" in df.columns:
        df["listing_date"] = pd.to_datetime(df["listing_date"], errors="coerce", utc=True).dt.date
    for col in ["bedrooms", "bathrooms", "garage_spaces", "price", "lat", "lon"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Metrics
    df["price_per_m2"] = np.where(
        (df.get("price").notna()) & (df["land_size_m2"].notna()) & (df["land_size_m2"] > 0),
        df["price"] / df["land_size_m2"],
        np.nan,
    )
    df["price_per_bm2"] = np.where(
        (df.get("price").notna()) & (df["building_size_m2"].notna()) & (df["building_size_m2"] > 0),
        df["price"] / df["building_size_m2"],
        np.nan,
    )

    # Clean up strings (strip)
    for c in ["street", "suburb", "state", "full_address", "property_type", "area_level", "gnaf_pid", "description", "sa1"]:
        if c in df.columns:
            df[c] = df[c].astype(str).str.strip()

    return df

def human_money(x):
    if pd.isna(x):
        return "—"
    try:
        return f"${x:,.0f}"
    except Exception:
        return "—"

def kpi(value, label):
    st.markdown(
        f"""
        <div style="text-align:center">
          <div style="font-size:1.5rem; font-weight:700">{value}</div>
          <div style="color:#666">{label}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ======================= App Layout ============================
st.set_page_config(page_title="Microburbs Real Estate Dashboard", layout="wide")
st.title("🏡 Microburbs Real Estate Dashboard")
st.caption("Integrate nested API data → derive metrics → filter → visualize → explain.")

# Optional: prefer reading from local data.json if present
DATA_FILE = Path("data.json")
if DATA_FILE.exists():
    try:
        RAW_PAYLOAD = DATA_FILE.read_text(encoding="utf-8")
    except Exception:
        pass

with st.sidebar:
    st.header("Data Source")

    # ① Upload file (recommended)
    uploaded = st.file_uploader("Upload JSON file (recommended)", type=["json"])

    # ② Or paste
    use_custom = st.toggle("Paste custom API JSON", value=False, help="Toggle to paste your sandbox response.")
    payload_text = RAW_PAYLOAD

    if uploaded is not None:
        try:
            payload_text = uploaded.read().decode("utf-8")
        except Exception as e:
            st.error(f"Failed to read uploaded file: {e}")

    if use_custom:
        payload_text = st.text_area("API JSON", value=payload_text, height=280)

    # Robust load with friendly error
    try:
        df = load_dataframe(payload_text)
    except Exception as e:
        st.error(
            "❌ Failed to parse JSON.\n\n"
            "Common causes:\n"
            "- Raw line breaks inside quoted strings (use \\n instead)\n"
            "- Using Python 'None' instead of JSON 'null'\n\n"
            "✅ Fix: Upload a proper JSON file or paste an already-escaped JSON."
        )
        st.exception(e)
        df = pd.DataFrame()

    st.divider()
    st.header("Filters")

    # Suburb and type
    suburbs = sorted([s for s in df.get("suburb", pd.Series(dtype=str)).dropna().unique().tolist()])
    types = sorted([t for t in df.get("property_type", pd.Series(dtype=str)).dropna().unique().tolist()])

    chosen_suburbs = st.multiselect("Suburb", suburbs, default=suburbs or [])
    chosen_types = st.multiselect("Property Type", types, default=types or [])

    # Date range
    if "listing_date" in df.columns and df["listing_date"].notna().any():
        dmin = df["listing_date"].min()
        dmax = df["listing_date"].max()
        start_date, end_date = st.date_input("Listing date range", (dmin, dmax))
    else:
        start_date, end_date = None, None

    # Bedrooms / Bathrooms (include NA toggle)
    col_b, col_ba = st.columns(2)
    with col_b:
        if "bedrooms" in df.columns and df["bedrooms"].notna().any():
            bmin = int(df["bedrooms"].min())
            bmax = int(df["bedrooms"].max())
        else:
            bmin, bmax = 0, 6
        beds = st.slider("Bedrooms", min_value=bmin, max_value=bmax, value=(bmin, bmax))
        include_na_beds = st.checkbox("Include N/A beds", value=True)

    with col_ba:
        if "bathrooms" in df.columns and df["bathrooms"].notna().any():
            mmin = int(df["bathrooms"].min())
            mmax = int(df["bathrooms"].max())
        else:
            mmin, mmax = 0, 6
        baths = st.slider("Bathrooms", min_value=mmin, max_value=mmax, value=(mmin, mmax))
        include_na_baths = st.checkbox("Include N/A baths", value=True)

    # Price
    if "price" in df.columns and df["price"].notna().any():
        pmin = int(df["price"].min())
        pmax = int(df["price"].max())
    else:
        pmin, pmax = 0, 2_000_000
    price_range = st.slider("Price (AUD)", min_value=pmin, max_value=pmax, value=(pmin, pmax), step=10_000)

    # Keyword search
    keyword = st.text_input("Keyword search (address/description)", value="").strip().lower()

# Build mask
mask = pd.Series(True, index=df.index)

if "suburb" in df.columns and chosen_suburbs:
    mask &= df["suburb"].isin(chosen_suburbs)
if "property_type" in df.columns and chosen_types:
    mask &= df["property_type"].isin(chosen_types)

if start_date and end_date and "listing_date" in df.columns:
    mask &= df["listing_date"].between(start_date, end_date, inclusive="both")

# Bedrooms
if "bedrooms" in df.columns:
    cond_b = df["bedrooms"].between(beds[0], beds[1], inclusive="both")
    if include_na_beds:
        cond_b = cond_b | df["bedrooms"].isna()
    mask &= cond_b

# Bathrooms
if "bathrooms" in df.columns:
    cond_m = df["bathrooms"].between(baths[0], baths[1], inclusive="both")
    if include_na_baths:
        cond_m = cond_m | df["bathrooms"].isna()
    mask &= cond_m

# Price
if "price" in df.columns:
    mask &= df["price"].between(price_range[0], price_range[1], inclusive="both")

# Keyword filter across address/description
if keyword:
    addr = df.get("full_address", pd.Series([""] * len(df))).astype(str).str.lower()
    desc = df.get("description", pd.Series([""] * len(df))).astype(str).str.lower()
    street = df.get("street", pd.Series([""] * len(df))).astype(str).str.lower()
    mask &= (addr.str.contains(keyword) | desc.str.contains(keyword) | street.str.contains(keyword))

fdf = df[mask].copy()

# ======================= KPIs ===============================
st.subheader("Key Metrics")
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi(len(fdf), "Listings")
with c2:
    kpi(human_money(fdf.get("price", pd.Series(dtype=float)).median()), "Median Price")
with c3:
    med_ppm2 = fdf.get("price_per_m2", pd.Series(dtype=float)).median()
    kpi(f"{med_ppm2:,.0f} $/m²" if not (pd.isna(med_ppm2) or isinstance(med_ppm2, float) and math.isnan(med_ppm2)) else "—", "Median $/m² (land)")
with c4:
    med_pb = fdf.get("price_per_bm2", pd.Series(dtype=float)).median()
    kpi(f"{med_pb:,.0f} $/m²" if not (pd.isna(med_pb) or isinstance(med_pb, float) and math.isnan(med_pb)) else "—", "Median $/m² (building)")
with c5:
    med_beds = fdf.get("bedrooms", pd.Series(dtype=float)).median()
    kpi(f"{med_beds:.1f}" if not (pd.isna(med_beds) or isinstance(med_beds, float) and math.isnan(med_beds)) else "—", "Median Beds")

st.markdown("> **Reading guide**: Use filters to narrow listings. KPIs summarize the filtered subset. $/m² uses land size; building $/m² uses building size when available.")

st.markdown("---")

# ======================= Charts =============================
left, right = st.columns((1, 1))
with left:
    st.markdown("**Listings by property type**")
    if not fdf.empty and "property_type" in fdf.columns:
        chart1 = (
            alt.Chart(fdf)
            .mark_bar()
            .encode(
                x=alt.X("count():Q", title="Count"),
                y=alt.Y("property_type:N", sort="-x", title="Property Type"),
                tooltip=[alt.Tooltip("property_type"), alt.Tooltip("count():Q", title="Count")],
            )
            .properties(height=220)
        )
        st.altair_chart(chart1, use_container_width=True)
    else:
        st.info("No property type data.")

with right:
    st.markdown("**Price distribution (AUD)**")
    if "price" in fdf.columns and fdf["price"].notna().any():
        chart2 = (
            alt.Chart(fdf.dropna(subset=["price"]))
            .transform_bin("price_bin", field="price", bin=alt.Bin(maxbins=20))
            .mark_bar()
            .encode(
                x=alt.X("price_bin:Q", title="Price (binned)"),
                y=alt.Y("count():Q", title="Count"),
                tooltip=[alt.Tooltip("count():Q"), alt.Tooltip("price_bin:Q")],
            )
            .properties(height=220)
        )
        st.altair_chart(chart2, use_container_width=True)
    else:
        st.info("No price data to plot.")

st.markdown("**Beds vs Price (scatter)**")
if {"bedrooms", "price"}.issubset(fdf.columns) and fdf[["bedrooms", "price"]].notna().all(axis=1).any():
    scatter = (
        alt.Chart(fdf.dropna(subset=["bedrooms", "price"]))
        .mark_circle(size=80, opacity=0.7)
        .encode(
            x=alt.X("bedrooms:Q", title="Bedrooms"),
            y=alt.Y("price:Q", title="Price (AUD)"),
            color=alt.Color("property_type:N", legend=alt.Legend(title="Type")),
            tooltip=["full_address", "bedrooms", "bathrooms", "property_type", "price", "land_size_m2", "price_per_m2"],
        )
        .properties(height=280)
    )
    st.altair_chart(scatter, use_container_width=True)
else:
    st.info("Not enough bedrooms/price data for scatter plot.")

st.markdown("---")

# ======================= Map ================================
st.subheader("Map")
if {"lat", "lon"}.issubset(fdf.columns) and fdf[["lat", "lon"]].notna().all(axis=1).any():
    view_state = pdk.ViewState(
        latitude=float(fdf["lat"].median() if fdf["lat"].notna().any() else -33.87),
        longitude=float(fdf["lon"].median() if fdf["lon"].notna().any() else 151.21),
        zoom=12,
        pitch=0,
    )
    layer = pdk.Layer(
        "ScatterplotLayer",
        data=fdf.dropna(subset=["lat", "lon"]),
        get_position="[lon, lat]",
        get_radius=30,
        pickable=True,
    )
    tooltip = {
        "html": "<b>{full_address}</b><br/>Type: {property_type}<br/>Beds: {bedrooms}<br/>Baths: {bathrooms}<br/>Price: {price}<br/>Land: {land_size_m2} m²",
        "style": {"backgroundColor": "steelblue", "color": "white"},
    }
    st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view_state, tooltip=tooltip))
else:
    st.info("No valid latitude/longitude to display a map.")

st.markdown("---")

# ======================= Data Table =========================
st.subheader("Data")
# Column toggles so reviewers can see ALL metadata if desired
all_columns = [
    "full_address", "street", "suburb", "state", "area_level", "sa1", "gnaf_pid",
    "property_type", "listing_date", "price",
    "bedrooms", "bathrooms", "garage_spaces",
    "land_size", "building_size", "land_size_m2", "building_size_m2",
    "price_per_m2", "price_per_bm2",
    "lat", "lon", "description"
]
present_cols = [c for c in all_columns if c in fdf.columns]

with st.expander("Choose columns to display", expanded=True):
    default_cols = [c for c in present_cols if c != "description"]
    show_cols = st.multiselect("Columns", options=present_cols, default=default_cols)

if show_cols:
    st.dataframe(
        fdf[show_cols].sort_values(["suburb", "property_type", "price"], ascending=[True, True, False]),
        use_container_width=True,
        hide_index=True,
    )
else:
    st.warning("Select at least one column.")

csv = fdf[present_cols].to_csv(index=False).encode("utf-8")
st.download_button("⬇️ Download filtered CSV", data=csv, file_name="filtered_listings.csv", mime="text/csv")

# ======================= Raw JSON & About ===================
with st.expander("View raw JSON"):
    st.code(RAW_PAYLOAD, language="json")

with st.expander("About this dashboard"):
    st.markdown(
        """
**How this works**
- Normalizes nested JSON with `pandas.json_normalize`.
- Parses area strings (`m²`, `sqm`, `1377.0`, `None`) → numeric m².
- Derives **price per m² (land)** and **price per m² (building)**.
- Lets you filter by **suburb, property type, dates, beds/baths (incl. N/A), price**, and **keywords**.
- Visualizes distribution, relationships, and location; exports CSV.

**Adapting to other payloads**
- Upload a new sandbox JSON in the sidebar or replace `RAW_PAYLOAD` above.
- Add/rename fields in `rename_map` to keep column names consistent.
- Extend metrics (e.g., days on market, price-to-bedroom ratio) if your payload provides them.
"""
    )

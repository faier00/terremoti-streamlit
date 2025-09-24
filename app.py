import requests
import pandas as pd
import plotly.express as px
import streamlit as st
from datetime import datetime

# URL ufficiale USGS: ultimi 30 giorni (tutti i terremoti)
USGS_MONTH_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_month.geojson"


@st.cache_data(ttl=3600)  # cache per 1 ora
def fetch_usgs_geojson(url=USGS_MONTH_URL):
    r = requests.get(url, timeout=15)
    r.raise_for_status()
    return r.json()


def geojson_to_dataframe(geojson):
    features = geojson.get("features", [])
    rows = []
    for f in features:
        props = f.get("properties", {})
        geom = f.get("geometry", {})
        coords = geom.get("coordinates", [None, None, None])
        lon, lat, depth = coords[0], coords[1], coords[2]
        mag = props.get("mag")
        place = props.get("place")
        time_ms = props.get("time")
        time_iso = None
        if time_ms:
            try:
                time_iso = datetime.utcfromtimestamp(
                    time_ms/1000).strftime("%Y-%m-%d %H:%M:%S UTC")
            except Exception:
                time_iso = None
        rows.append({
            "longitude": lon,
            "latitude": lat,
            "depth_km": depth,
            "magnitude": mag,
            "place": place,
            "time": time_iso
        })
    df = pd.DataFrame(rows)
    return df.dropna(subset=["longitude", "latitude", "magnitude"])


def make_map(df, min_mag=0.0):
    df = df[df["magnitude"] >= min_mag]
    if df.empty:
        return None

    df["size"] = (df["magnitude"].clip(lower=0) ** 2) * 2

    fig = px.scatter_geo(
        df,
        lon="longitude",
        lat="latitude",
        hover_name="place",
        hover_data={"magnitude": True, "depth_km": True, "time": True},
        size="size",
        size_max=25,
        color="magnitude",
        color_continuous_scale="Viridis",
        projection="natural earth",
        title=f"Terremoti ultimi 30 giorni (mag ≥ {min_mag})"
    )
    fig.update_layout(margin={"r": 0, "t": 40, "l": 0, "b": 0})
    return fig


# ------------------ STREAMLIT APP ------------------
st.set_page_config(page_title="Mappa Terremoti", page_icon="🌍", layout="wide")

st.title("🌍 Mappa globale dei terremoti - ultimi 30 giorni")
st.markdown("Dati aggiornati automaticamente dal feed USGS.")

# Input utente
min_mag = st.slider("Seleziona magnitudo minima", 0.0, 7.0, 2.5, 0.1)

# Scarica dati
with st.spinner("Scarico i dati dai server USGS..."):
    geojson = fetch_usgs_geojson()
    df = geojson_to_dataframe(geojson)

st.success(f"Caricati {len(df)} eventi sismici.")

# Mappa
fig = make_map(df, min_mag=min_mag)
if fig:
    st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("Nessun terremoto trovato con la magnitudo selezionata.")

# Tabella opzionale
with st.expander("📊 Mostra dati tabellari"):
    st.dataframe(df[["time", "place", "magnitude", "depth_km", "latitude",
                 "longitude"]].sort_values(by="time", ascending=False))

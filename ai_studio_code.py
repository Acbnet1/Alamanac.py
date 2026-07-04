import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime, date, timedelta

# --- API CREDENTIALS ---
NOAA_TOKEN = "dLKfEiuZSHWipqhJDHFHqZdrEUubiupi"

# --- PAGE CONFIG ---
st.set_page_config(page_title="Pro Digital Almanac", page_icon="🚜", layout="wide")

# --- STYLE ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Libre+Baskerville:wght@400;700&display=swap');
    .main { background-color: #FDF9F3; }
    h1, h2, h3, p { font-family: 'Libre+Baskerville', serif; color: #2E4A31; }
    .stButton>button { background-color: #2E4A31; color: white; border-radius: 5px; width: 100%; }
    </style>
    """, unsafe_allow_html=True)

def get_moon_phase(d):
    diff = d - date(2001, 1, 1)
    lunation = (diff.days % 29.53059) / 29.53059
    if lunation < 0.05 or lunation > 0.95: return "🌑 New Moon", "Plant roots."
    if lunation < 0.50: return "🌓 Waxing", "Plant above-ground."
    if lunation < 0.75: return "🌕 Full Moon", "Harvest only."
    return "🌘 Waning", "Weed and Mulch."

@st.cache_data(ttl=3600)
def get_noaa_data(station_id, target_date, units):
    all_data = []
    doy = target_date.timetuple().tm_yday
    u_param = 'standard' if units == "Imperial (°F)" else 'metric'
    for year in range(datetime.now().year - 5, datetime.now().year):
        url = f"https://www.ncdc.noaa.gov/cdo-web/api/v2/data"
        params = {'datasetid': 'GHCND', 'stationid': station_id, 
                  'startdate': f"{year}-01-01", 'enddate': f"{year}-12-31", 
                  'limit': 1000, 'units': u_param}
        r = requests.get(url, params=params, headers={'token': NOAA_TOKEN})
        if r.status_code == 200:
            df = pd.DataFrame(r.json().get('results', []))
            if not df.empty:
                df['date'] = pd.to_datetime(df['date'])
                all_data.append(df[df['date'].dt.dayofyear == doy])
    return pd.concat(all_data).pivot_table(index='date', columns='datatype', values='value').reset_index() if all_data else None

st.title("🌾 Pro Digital Farmer's Almanac")
with st.sidebar:
    st.title("Farmer's Controls")
    unit_system = st.radio("System", ["Imperial (°F)", "Metric (°C)"])
    station = st.text_input("Station ID", "GHCND:USW00014732")
    target_date = st.date_input("Prediction Date", date.today() + timedelta(days=7))
    crop = st.selectbox("Tracking", ["Corn", "Tomatoes", "Potatoes", "Wheat"])
    frost_limit = st.slider("Frost Threshold", 25, 45, 32 if unit_system == "Imperial (°F)" else 0)

data = get_noaa_data(station, target_date, unit_system)
if data is not None:
    avg_min = data['TMIN'].mean()
    if avg_min <= frost_limit: st.error(f"⚠️ Frost Danger for {crop}!")
    else: st.success(f"✅ Historically safe for {crop}")
    
    col1, col2, col3 = st.columns(3)
    moon, advice = get_moon_phase(target_date)
    col1.metric("Moon Phase", moon)
    col2.metric("Avg Max", f"{data['TMAX'].mean():.1f}°")
    col3.metric("Rain Prob.", f"{(data['PRCP']>0).mean()*100:.0f}%")
    st.plotly_chart(px.line(data, x='date', y=['TMAX', 'TMIN'], title="5-Year History"), use_container_width=True)
else:
    st.warning("Enter a valid Station ID and ensure your NOAA Token is active.")
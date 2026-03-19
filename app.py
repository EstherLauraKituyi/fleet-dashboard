import streamlit as st
import pandas as pd
import plotly.express as px
import psycopg2

# --- 1. PAGE CONFIG ---
st.set_page_config(page_title="Fleet Telematics Pro", layout="wide")

# --- 2. DATABASE CONNECTION & DATA LOADING ---
@st.cache_resource
def init_connection():
    return psycopg2.connect(**st.secrets["postgres"])

conn = init_connection()

@st.cache_data
def load_data_from_sql():
    query = "SELECT * FROM fleet_telematics;"
    return pd.read_sql_query(query, conn)

try:
    df = load_data_from_sql()
    # We convert timestamp here to ensure it's a datetime object for the charts
    df['timestamp'] = pd.to_datetime(df['timestamp'])
except Exception as e:
    st.error(f"Error: {e}")
    st.stop()

# --- 3. SIDEBAR ---
st.sidebar.header("Dashboard Filters")
selected_driver = st.sidebar.multiselect(
    "Select Driver(s):",
    options=df["driver_name"].unique(),
    default=df["driver_name"].unique()[:3]
)

filtered_df = df[df["driver_name"].isin(selected_driver)].copy()

# --- 4. MAIN HEADER & KPIs ---
st.title("🚛 Fleet Performance & Safety Analytics")

st.subheader("Key Metrics")
col1, col2, col3, col4 = st.columns(4)

total_dist = filtered_df["total_odometer_km"].max() - filtered_df["total_odometer_km"].min() if not filtered_df.empty else 0
avg_speed = filtered_df["speed_kmh"].mean() if not filtered_df.empty else 0
total_risk = filtered_df["safety_penalty_score"].sum()
overload_count = filtered_df["is_overloaded"].sum()

col1.metric("Distance Covered", f"{total_dist:,.1f} km")
col2.metric("Avg Speed", f"{avg_speed:.1f} km/h")
col3.metric("Total Risk Points", int(total_risk))
col4.metric("Overload Events", int(overload_count))

st.divider()

# --- 5. VISUALIZATIONS ROW 1 ---
row1_left, row1_right = st.columns(2)
with row1_left:
    st.subheader("Driver Risk Profile")
    fig_risk = px.bar(
        filtered_df.groupby("driver_name")["safety_penalty_score"].sum().reset_index(),
        x="driver_name", y="safety_penalty_score",
        color="safety_penalty_score", color_continuous_scale="Reds"
    )
    st.plotly_chart(fig_risk, width="stretch")

with row1_right:
    st.subheader("Real-Time Fleet Map")
    st.map(filtered_df, latitude="latitude", longitude="longitude")

# --- 6. ADVANCED ANALYTICS ---
st.divider()
st.header("🔬 Advanced Fleet Insights")
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Safety Violations by Hour")
    filtered_df['hour'] = filtered_df['timestamp'].dt.hour
    hourly_risk = filtered_df.groupby('hour')['safety_penalty_score'].sum().reset_index()
    fig_hour = px.line(hourly_risk, x='hour', y='safety_penalty_score', markers=True)
    st.plotly_chart(fig_hour, width="stretch")

with col_right:
    st.subheader("Fuel vs. Load Correlation")
    fig_scatter = px.scatter(
        filtered_df, x="obd_fuel_level_pct", y="total_odometer_km",
        color="is_overloaded", size="speed_kmh"
    )
    st.plotly_chart(fig_scatter, width="stretch")

# --- 7. THE LEADERBOARD (The Competition Layer) ---
st.divider()
st.header("🏆 Driver Performance Leaderboard")

def assign_grade(score):
    if score < 5: return "A 🌟 (Elite)"
    elif score < 12: return "B ✅ (Good)"
    elif score < 25: return "C ⚠️ (Average)"
    else: return "D 🚨 (High Risk)"

# Calculate stats per driver
leaderboard = df.groupby('driver_name')['safety_penalty_score'].mean().reset_index()
leaderboard.columns = ['Driver', 'Avg Safety Score']
leaderboard['Grade'] = leaderboard['Avg Safety Score'].apply(assign_grade)
leaderboard = leaderboard.sort_values(by='Avg Safety Score')

st.table(leaderboard.style.format({"Avg Safety Score": "{:.2f}"}))

# -RAW TELEMATICS LOGS (The Audit Layer) ---
st.divider()
with st.expander("📂 View Raw Telematics Logs (Audit Table)"):
    st.write("This table contains the raw sensor data for the selected drivers.")
    st.dataframe(filtered_df.sort_values(by="timestamp", ascending=False))
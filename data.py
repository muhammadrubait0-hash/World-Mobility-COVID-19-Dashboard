import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="World Mobility & COVID-19 Dashboard",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ---------------- CUSTOM DESIGN ----------------
st.markdown("""
<style>
    /* Main background */
    .stApp {
        background-color: #0b1220;
        color: #ffffff !important;
        font-family: Arial, sans-serif;
    }

    /* All headings */
    h1, h2, h3, h4 {
        color: #ffffff !important;
        font-weight: 800 !important;
    }

    /* Normal text */
    p, label, li {
        color: #ffffff !important;
        font-weight: 600 !important;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #111c2f;
    }

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span {
        color: #ffffff !important;
        font-weight: 700 !important;
    }

    /* KPI Cards */
    [data-testid="stMetric"] {
        background: linear-gradient(135deg, #17263d, #132033);
        border: 1px solid #3b5270;
        padding: 22px;
        border-radius: 14px;
    }

    [data-testid="stMetricLabel"] {
        color: #ffffff !important;
        font-weight: 800 !important;
    }

    [data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-weight: 900 !important;
    }

    /* Hero section */
    .hero {
        padding: 24px 28px;
        border-radius: 18px;
        background: linear-gradient(110deg, #142b49, #164e63);
        border: 1px solid #315879;
        margin-bottom: 20px;
    }

    .hero h1 {
        color: #ffffff !important;
        font-weight: 900 !important;
    }

    .hero p {
        color: #ffffff !important;
        font-weight: 700 !important;
    }

    /* Tabs */
    button[data-baseweb="tab"] {
        color: #ffffff !important;
        font-weight: 800 !important;
    }

    /* Select boxes */
    div[data-baseweb="select"] * {
        color: #ffffff !important;
    }

    /* Captions */
    [data-testid="stCaptionContainer"] {
        color: #dbeafe !important;
        font-weight: 600 !important;
    }
</style>
""", unsafe_allow_html=True)


# ---------------- HELPERS ----------------
def style_chart(fig):
    """Same dark look and fonts for every chart."""
    fig.update_layout(
        font=dict(family="Arial", size=14, color="#FFFFFF"),
        title_font=dict(family="Arial", size=21, color="#FFFFFF"),
        legend=dict(font=dict(size=13, color="#FFFFFF")),
        xaxis=dict(
            tickfont=dict(size=12, color="#FFFFFF"),
            title_font=dict(size=14, color="#FFFFFF"),
            gridcolor="#34445A"
        ),
        yaxis=dict(
            tickfont=dict(size=12, color="#FFFFFF"),
            title_font=dict(size=14, color="#FFFFFF"),
            gridcolor="#34445A"
        ),
        paper_bgcolor="#111C2F",
        plot_bgcolor="#111C2F"
    )
    return fig


def show_chart(fig):
    """Works on both new and old Streamlit versions."""
    fig = style_chart(fig)
    try:
        st.plotly_chart(fig, width="stretch")
    except TypeError:
        st.plotly_chart(fig, use_container_width=True)


def show_table(data, **kwargs):
    """Works on both new and old Streamlit versions."""
    try:
        st.dataframe(data, width="stretch", **kwargs)
    except TypeError:
        st.dataframe(data, use_container_width=True, **kwargs)


# ---------------- LOAD DATA ----------------
@st.cache_data
def load_data(file):
    data = pd.read_csv(file)
    data["DATE_VAL"] = pd.to_datetime(
        data["DATE_VAL"], format="%d-%m-%y", errors="coerce"
    )

    numeric_cols = data.select_dtypes(include="number").columns
    data[numeric_cols] = data[numeric_cols].apply(
        pd.to_numeric, errors="coerce"
    )
    return data


st.sidebar.title("🌍 Global Analytics")
st.sidebar.caption("World mobility and COVID-19")

default_file = Path(__file__).parent / "world_mobility_with_covid_infection_count.csv"

uploaded_file = st.sidebar.file_uploader(
    "Upload your dataset (CSV)", type=["csv"]
)

try:
    if uploaded_file is not None:
        df = load_data(uploaded_file)
    elif default_file.exists():
        df = load_data(default_file)
    else:
        st.error(
            "Dataset file nahi mili. CSV ko data.py ke same folder mein rakhein "
            "ya sidebar se upload karein."
        )
        st.stop()
except Exception as e:
    st.error(f"CSV load nahi ho saki: {e}")
    st.stop()

required_columns = [
    "COUNTRY_REGION", "DATE_VAL", "COVID_CONFIRMED",
    "COVID_RECOVERED", "COVID_DEATHS"
]
missing_columns = [col for col in required_columns if col not in df.columns]
if missing_columns:
    st.error(f"Dataset mein required columns missing hain: {missing_columns}")
    st.stop()

df = df.dropna(subset=["COUNTRY_REGION", "DATE_VAL"]).copy()
if df.empty:
    st.error("Dataset mein valid country/date records nahi mile.")
    st.stop()

# ---------------- SIDEBAR FILTERS ----------------
st.sidebar.markdown("---")
st.sidebar.subheader("🔎 Dashboard Filters")

countries = sorted(df["COUNTRY_REGION"].dropna().unique().tolist())
selected_country = st.sidebar.selectbox(
    "Select country",
    ["All Countries"] + countries
)

min_date = df["DATE_VAL"].min().date()
max_date = df["DATE_VAL"].max().date()

selected_dates = st.sidebar.date_input(
    "Select date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if isinstance(selected_dates, (tuple, list)):
    if len(selected_dates) == 2:
        start_date, end_date = selected_dates
    elif len(selected_dates) == 1:
        start_date = end_date = selected_dates[0]
    else:
        start_date, end_date = min_date, max_date
else:
    start_date = end_date = selected_dates

filtered = df[
    (df["DATE_VAL"].dt.date >= start_date) &
    (df["DATE_VAL"].dt.date <= end_date)
].copy()

if selected_country != "All Countries":
    filtered = filtered[filtered["COUNTRY_REGION"] == selected_country]

if filtered.empty:
    st.warning("Selected filters ke liye koi data available nahi hai.")
    st.stop()

# Each country's latest available row within the selected date range
latest_by_country = (
    filtered.sort_values("DATE_VAL")
    .groupby("COUNTRY_REGION", as_index=False)
    .tail(1)
)


def safe_sum(column):
    if column not in latest_by_country.columns:
        return 0
    return latest_by_country[column].fillna(0).sum()


confirmed = safe_sum("COVID_CONFIRMED")
recovered = safe_sum("COVID_RECOVERED")
deaths = safe_sum("COVID_DEATHS")
active = max(confirmed - recovered - deaths, 0)
latest_date = filtered["DATE_VAL"].max()

# ---------------- HEADER ----------------
st.markdown("""
<div class="hero">
    <h1>🌍 World Mobility & COVID-19 Analytics</h1>
    <p>Explore global mobility patterns, COVID-19 cases, recoveries and deaths
    through an interactive data dashboard.</p>
</div>
""", unsafe_allow_html=True)

st.caption(
    f"Showing {filtered['COUNTRY_REGION'].nunique()} countries | "
    f"{start_date:%d %b %Y} – {end_date:%d %b %Y} | "
    f"Latest selected record: {latest_date:%d %b %Y}"
)

# ---------------- KPI CARDS ----------------
k1, k2, k3, k4 = st.columns(4)
k1.metric("Confirmed Cases", f"{confirmed:,.0f}")
k2.metric("Recovered", f"{recovered:,.0f}")
k3.metric("Deaths", f"{deaths:,.0f}")
k4.metric("Estimated Active", f"{active:,.0f}")

st.markdown("---")

# ---------------- CHART DATA ----------------
has_new_cases = "COVID_CNTY_NEW_CASES" in filtered.columns

agg_columns = ["COVID_CONFIRMED", "COVID_RECOVERED", "COVID_DEATHS"]
if has_new_cases:
    agg_columns.append("COVID_CNTY_NEW_CASES")

daily = (
    filtered.groupby("DATE_VAL", as_index=False)[agg_columns]
    .sum()
    .sort_values("DATE_VAL")
)

# ---------------- MAIN TABS ----------------
tab_overview, tab_covid, tab_mobility, tab_countries, tab_data = st.tabs([
    "📊 Overview", "🦠 COVID-19 Analysis", "🚶 Mobility Analysis",
    "🌐 Country Comparison", "📁 Dataset"
])

# ---------------- OVERVIEW ----------------
with tab_overview:
    st.subheader("COVID-19 Trend Overview")
    trend = daily.melt(
        id_vars="DATE_VAL",
        value_vars=["COVID_CONFIRMED", "COVID_RECOVERED", "COVID_DEATHS"],
        var_name="Metric",
        value_name="Cases"
    )
    trend["Metric"] = trend["Metric"].replace({
        "COVID_CONFIRMED": "Confirmed",
        "COVID_RECOVERED": "Recovered",
        "COVID_DEATHS": "Deaths"
    })
    fig = px.line(
        trend, x="DATE_VAL", y="Cases", color="Metric",
        markers=True, template="plotly_dark",
        title="Reported cumulative counts across selected countries"
    )
    fig.update_layout(legend_title_text="")
    show_chart(fig)

    left, right = st.columns(2)

    with left:
        st.subheader("Latest status distribution")
        status = pd.DataFrame({
            "Status": ["Recovered", "Deaths", "Estimated Active"],
            "Count": [recovered, deaths, active]
        })
        fig_status = px.pie(
            status, names="Status", values="Count", hole=0.58,
            template="plotly_dark", title="Selected countries"
        )
        show_chart(fig_status)

    with right:
        st.subheader("New cases reported")
        if has_new_cases:
            new_cases = daily[["DATE_VAL", "COVID_CNTY_NEW_CASES"]]
            fig_new = px.bar(
                new_cases, x="DATE_VAL", y="COVID_CNTY_NEW_CASES",
                template="plotly_dark",
                title="Daily new cases (selected countries combined)"
            )
            show_chart(fig_new)
        else:
            st.info("New cases column dataset mein nahi mila.")

# ---------------- COVID ANALYSIS ----------------
with tab_covid:
    st.subheader("COVID-19 Case Trends")

    metric_labels = {
        "COVID_CONFIRMED": "Confirmed cases",
        "COVID_RECOVERED": "Recovered cases",
        "COVID_DEATHS": "Deaths",
        "COVID_CNTY_NEW_CASES": "New cases"
    }
    metric_options = [m for m in metric_labels if m in filtered.columns]

    metric_choice = st.selectbox(
        "Choose metric",
        metric_options,
        format_func=lambda x: metric_labels[x]
    )
    covid_trend = filtered.groupby("DATE_VAL", as_index=False)[
        metric_choice
    ].sum()
    fig_covid = px.area(
        covid_trend, x="DATE_VAL", y=metric_choice,
        template="plotly_dark",
        title=f"{metric_labels[metric_choice]} over time"
    )
    show_chart(fig_covid)

    st.info(
        "Note: Confirmed, recovered and death figures are cumulative country-level "
        "values in this dataset. The chart sums the selected countries for each date."
    )

# ---------------- MOBILITY ----------------
with tab_mobility:
    st.subheader("Mobility Trends")
    mobility_columns = {
        "RETAIL_AND_RECREATION_PCT": "Retail & Recreation",
        "GROCERY_AND_PHARMACY_PCT": "Grocery & Pharmacy",
        "PARKS_PCT": "Parks",
        "TRANSIT_STATIONS_PCT": "Transit Stations",
        "WORKPLACES_PCT": "Workplaces",
        "RESIDENTIAL_PCT": "Residential"
    }
    available_mobility = {
        col: label for col, label in mobility_columns.items()
        if col in filtered.columns
    }

    if available_mobility:
        mobility = filtered.groupby("DATE_VAL", as_index=False)[
            list(available_mobility.keys())
        ].mean()
        mobility_long = mobility.melt(
            id_vars="DATE_VAL",
            var_name="Location Type",
            value_name="Change (%)"
        )
        mobility_long["Location Type"] = mobility_long["Location Type"].map(
            available_mobility
        )
        fig_mobility = px.line(
            mobility_long, x="DATE_VAL", y="Change (%)",
            color="Location Type", template="plotly_dark",
            title="Average mobility change over time", markers=False
        )
        fig_mobility.add_hline(y=0, line_dash="dash", opacity=0.6)
        show_chart(fig_mobility)

        avg_mobility = (
            filtered[list(available_mobility.keys())].mean()
            .rename(index=available_mobility)
            .sort_values()
            .reset_index()
        )
        avg_mobility.columns = ["Location Type", "Average Change (%)"]
        fig_bar = px.bar(
            avg_mobility, x="Average Change (%)", y="Location Type",
            orientation="h", template="plotly_dark",
            title="Average mobility change by category"
        )
        show_chart(fig_bar)
    else:
        st.warning("Mobility columns dataset mein nahi milin.")

# ---------------- COUNTRY COMPARISON ----------------
with tab_countries:
    st.subheader("Country Comparison")
    country_summary = (
        latest_by_country[[
            "COUNTRY_REGION", "COVID_CONFIRMED",
            "COVID_RECOVERED", "COVID_DEATHS"
        ]]
        .sort_values("COVID_CONFIRMED", ascending=False)
    )

    # Slider sirf tab dikhao jab 5 se zyada countries hon (warna Streamlit crash karta hai)
    max_n = min(30, len(country_summary))
    if max_n > 5:
        top_n = st.slider(
            "Number of countries to display",
            min_value=5, max_value=max_n, value=min(10, max_n)
        )
    else:
        top_n = max_n

    top_countries = country_summary.head(top_n)
    fig_country = px.bar(
        top_countries, x="COUNTRY_REGION", y="COVID_CONFIRMED",
        color="COVID_CONFIRMED", template="plotly_dark",
        title=f"Top {top_n} countries by confirmed cases"
    )
    fig_country.update_layout(
        xaxis_title="Country", yaxis_title="Confirmed cases"
    )
    show_chart(fig_country)

    show_table(
        country_summary.rename(columns={
            "COUNTRY_REGION": "Country",
            "COVID_CONFIRMED": "Confirmed",
            "COVID_RECOVERED": "Recovered",
            "COVID_DEATHS": "Deaths"
        }),
        hide_index=True
    )

# ---------------- DATASET ----------------
with tab_data:
    st.subheader("Dataset Explorer")
    st.write(f"Rows: **{len(filtered):,}** | Columns: **{len(filtered.columns)}**")
    show_table(filtered, height=420)

    missing = filtered.isna().sum().reset_index()
    missing.columns = ["Column", "Missing Values"]
    missing = missing[missing["Missing Values"] > 0].sort_values(
        "Missing Values", ascending=False
    )
    with st.expander("View missing values"):
        if missing.empty:
            st.success("No missing values in the filtered data.")
        else:
            show_table(missing, hide_index=True)

    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download filtered dataset",
        data=csv_bytes,
        file_name="filtered_world_mobility_covid_data.csv",
        mime="text/csv"
    )

# ---------------- FOOTER ----------------
st.markdown("---")
st.caption(
    "World Mobility & COVID-19 Dashboard | Built with Python, Streamlit, "
    "Pandas and Plotly"
)
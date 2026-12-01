import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="Dashboard Suhu Maksimum Australia",
    page_icon="🌡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------- TAMPILAN --------------------
st.markdown("""
<style>
    .stApp { background: #f5f7fb; color: #172033; }
    [data-testid="stSidebar"] { background: #eaf0f8; border-right: 1px solid #d7e0ec; }
    [data-testid="stSidebar"] * { color: #172033 !important; }
    h1, h2, h3 { color: #172b4d; }
    div[data-testid="stMetric"] {
        background: #ffffff; border: 1px solid #e1e8f0;
        padding: 15px 16px; border-radius: 12px;
        box-shadow: 0 2px 8px rgba(20,40,70,.04);
    }
    div[data-testid="stMetric"] label { color: #52627a !important; }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] { color: #163a63 !important; }
    .intro { color: #52627a; font-size: 1rem; }
    .small-note { color: #52627a; font-size: .88rem; }
</style>
""", unsafe_allow_html=True)

st.title("🌡️ Dashboard Eksplorasi dan Analisis Data Suhu Maksimum Australia")
st.markdown(
    '<p class="intro">Eksplorasi pola suhu maksimum rata-rata di berbagai stasiun pengamatan Australia '
    'berdasarkan data tahun 1975–2019.</p>', unsafe_allow_html=True
)

# -------------------- MEMUAT DATA --------------------
DATA_FILE = Path(__file__).resolve().parent / "AustralianAverageMaxTemp.csv"

@st.cache_data
def load_data(source):
    data = pd.read_csv(source)
    data.columns = data.columns.str.strip().str.lower()
    return data

try:
    if DATA_FILE.is_file():
        raw_df = load_data(str(DATA_FILE))
    else:
        uploaded = st.file_uploader("Unggah AustralianAverageMaxTemp.csv", type=["csv"])
        if uploaded is None:
            st.info("Letakkan file CSV di folder yang sama dengan app.py, atau unggah melalui tombol di atas.")
            st.stop()
        raw_df = load_data(uploaded)
except Exception as exc:
    st.error(f"Dataset gagal dibaca: {exc}")
    st.stop()

required = ["lat", "long", "elev", "name", "year", "temp"]
missing_cols = [c for c in required if c not in raw_df.columns]
if missing_cols:
    st.error(f"Kolom wajib tidak ditemukan: {missing_cols}. Kolom tersedia: {raw_df.columns.tolist()}")
    st.stop()

df = raw_df.copy()
for col in ["lat", "long", "elev", "year", "temp"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")
df["name"] = df["name"].astype("string").str.strip()
df = df.dropna(subset=["name", "year", "temp"]).copy()
df = df[(df["temp"] > 0) & (df["year"] > 0)].copy()
df["year"] = df["year"].astype(int)

if df.empty:
    st.error("Tidak ada data valid yang dapat dianalisis.")
    st.stop()

# -------------------- SIDEBAR --------------------
st.sidebar.title("🔎 Panel Analisis")
st.sidebar.caption("Atur filter untuk memperbarui seluruh visualisasi.")
min_year, max_year = int(df.year.min()), int(df.year.max())
selected_years = st.sidebar.slider(
    "Rentang tahun", min_value=min_year, max_value=max_year,
    value=(min_year, max_year), step=1
)
stations = sorted(df["name"].dropna().unique().tolist())
selected_stations = st.sidebar.multiselect(
    "Stasiun pengamatan", options=stations,
    default=[], placeholder="Semua stasiun"
)
filtered_df = df[df["year"].between(*selected_years)].copy()
if selected_stations:
    filtered_df = filtered_df[filtered_df["name"].isin(selected_stations)].copy()

st.sidebar.divider()
st.sidebar.subheader("Filter aktif")
st.sidebar.markdown(f"**Periode:** {selected_years[0]}–{selected_years[1]}")
st.sidebar.markdown(f"**Stasiun:** {len(selected_stations) if selected_stations else 'Semua'}")
st.sidebar.metric("Data terpilih", f"{len(filtered_df):,} baris")
st.sidebar.caption(f"Dari total {len(df):,} baris data valid.")
with st.sidebar.expander("Panduan singkat"):
    st.write("1. Geser rentang tahun untuk memilih periode.")
    st.write("2. Pilih satu atau beberapa stasiun, atau kosongkan untuk melihat semuanya.")
    st.write("3. Buka tab untuk melihat ringkasan, data, tren, stasiun, dan kualitas data.")
    st.write("4. Unduh data hasil filter melalui tab Eksplorasi Data.")
st.sidebar.caption("Sumber: AustralianAverageMaxTemp.csv")

if filtered_df.empty:
    st.warning("Tidak ada data yang sesuai dengan filter. Silakan ubah rentang tahun atau pilihan stasiun.")
    st.stop()

# -------------------- TAB DASHBOARD --------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Ringkasan", "🔍 Eksplorasi Data", "📈 Tren Suhu",
    "📍 Analisis Stasiun", "🧹 Kualitas Data"
])

with tab1:
    st.subheader("Ringkasan Dataset")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Pengamatan", f"{len(filtered_df):,}")
    c2.metric("Jumlah Stasiun", f"{filtered_df['name'].nunique():,}")
    c3.metric("Rata-rata Suhu", f"{filtered_df['temp'].mean():.2f} °C")
    c4.metric("Suhu Tertinggi", f"{filtered_df['temp'].max():.2f} °C")
    st.divider()
    left, right = st.columns([1, 1])
    with left:
        st.markdown("### Statistik Deskriptif Suhu")
        stats = filtered_df["temp"].describe().to_frame(name="Suhu (°C)")
        st.dataframe(stats.round(2), use_container_width=True)
    with right:
        st.markdown("### Contoh Data Pengamatan")
        st.dataframe(filtered_df.head(10), use_container_width=True, hide_index=True)
    st.caption("Satuan suhu menggunakan derajat Celsius (°C). Statistik mengikuti filter aktif.")

with tab2:
    st.subheader("Eksplorasi Dataset")
    a, b = st.columns(2)
    a.metric("Jumlah Baris Dataset", f"{len(df):,}")
    b.metric("Jumlah Kolom", f"{df.shape[1]}")
    st.markdown("### Informasi Kolom")
    info = pd.DataFrame({
        "Nama Kolom": df.columns,
        "Tipe Data": df.dtypes.astype(str).values,
        "Data Terisi": df.notna().sum().values,
        "Data Kosong": df.isna().sum().values
    })
    st.dataframe(info, use_container_width=True, hide_index=True)
    st.markdown("### Distribusi Suhu Maksimum")
    hist = px.histogram(
        filtered_df, x="temp", nbins=25,
        labels={"temp": "Suhu maksimum (°C)", "count": "Jumlah pengamatan"},
        title="Histogram Distribusi Suhu"
    )
    hist.update_layout(bargap=0.08, template="plotly_white", height=380)
    st.plotly_chart(hist, use_container_width=True)
    st.markdown("### Data Setelah Filter")
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)
    st.download_button(
        "⬇️ Unduh Data Hasil Filter",
        data=filtered_df.to_csv(index=False).encode("utf-8"),
        file_name="data_suhu_australia.csv",
        mime="text/csv"
    )

with tab3:
    st.subheader("Analisis Tren Suhu Maksimum")
    yearly = (filtered_df.groupby("year", as_index=False)["temp"]
              .mean().sort_values("year"))
    st.markdown("### Perubahan Rata-rata Suhu Berdasarkan Tahun")
    if not yearly.empty:
        trend = px.line(
            yearly, x="year", y="temp", markers=True,
            labels={"year": "Tahun", "temp": "Rata-rata suhu (°C)"},
            title="Rata-rata Suhu Maksimum Tahunan"
        )
        trend.update_layout(template="plotly_white", height=400)
        st.plotly_chart(trend, use_container_width=True)

        st.markdown("### Moving Average")
        window = st.slider("Jendela Moving Average (tahun)", 2, 10, 5)
        yearly["moving_average"] = yearly["temp"].rolling(window=window, min_periods=1).mean()
        ma = px.line(
            yearly, x="year", y=["temp", "moving_average"],
            labels={"year": "Tahun", "value": "Suhu (°C)", "variable": "Garis"},
            title=f"Tren Tahunan dan Moving Average {window} Tahun"
        )
        ma.for_each_trace(lambda trace: trace.update(
            name="Rata-rata tahunan" if trace.name == "temp" else f"Moving average ({window} tahun)"
        ))
        ma.update_layout(template="plotly_white", height=400, legend_title_text="")
        st.plotly_chart(ma, use_container_width=True)
    else:
        st.info("Belum cukup data untuk menampilkan tren.")
    st.markdown("### Tabel Rata-rata Suhu Tahunan")
    yearly_table = yearly[["year", "temp"]].rename(
        columns={"year": "Tahun", "temp": "Rata-rata Suhu (°C)"}
    )
    st.dataframe(yearly_table.round(2), use_container_width=True, hide_index=True)
    if len(yearly) >= 2:
        first_temp, last_temp = yearly.iloc[0]["temp"], yearly.iloc[-1]["temp"]
        diff = last_temp - first_temp
        x1, x2, x3 = st.columns(3)
        x1.metric("Suhu Tahun Awal", f"{first_temp:.2f} °C")
        x2.metric("Suhu Tahun Akhir", f"{last_temp:.2f} °C")
        x3.metric("Selisih Suhu", f"{diff:+.2f} °C")
        st.caption("Selisih membandingkan rata-rata pada tahun pertama dan terakhir dalam rentang filter.")

with tab4:
    st.subheader("Perbandingan Suhu Antarstasiun")
    station_analysis = (filtered_df.groupby("name")
        .agg(Rata_rata_Suhu=("temp", "mean"),
             Suhu_Terendah=("temp", "min"),
             Suhu_Tertinggi=("temp", "max"),
             Jumlah_Pengamatan=("temp", "count"))
        .sort_values("Rata_rata_Suhu", ascending=False))
    st.markdown("### 10 Stasiun dengan Rata-rata Suhu Tertinggi")
    top = station_analysis.head(10).reset_index()
    top_chart = px.bar(top, x="Rata_rata_Suhu", y="name", orientation="h",
                       labels={"Rata_rata_Suhu": "Suhu (°C)", "name": "Stasiun"},
                       title="Stasiun Terpanas (10 Teratas)")
    top_chart.update_layout(template="plotly_white", yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(top_chart, use_container_width=True)
    st.dataframe(top.set_index("name").round(2), use_container_width=True)
    st.markdown("### 10 Stasiun dengan Rata-rata Suhu Terendah")
    bottom = station_analysis.tail(10).sort_values("Rata_rata_Suhu").reset_index()
    bottom_chart = px.bar(bottom, x="Rata_rata_Suhu", y="name", orientation="h",
                          labels={"Rata_rata_Suhu": "Suhu (°C)", "name": "Stasiun"},
                          title="Stasiun Terendah (10 Terbawah)")
    bottom_chart.update_layout(template="plotly_white", yaxis={"categoryorder": "total descending"})
    st.plotly_chart(bottom_chart, use_container_width=True)
    st.dataframe(bottom.set_index("name").round(2), use_container_width=True)
    st.markdown("### Perbandingan Seluruh Stasiun")
    st.dataframe(station_analysis.round(2), use_container_width=True)

with tab5:
    st.subheader("Pemeriksaan Kualitas Dataset")
    q1, q2, q3 = st.columns(3)
    q1.metric("Data Kosong", f"{raw_df.isna().sum().sum():,}")
    q2.metric("Data Duplikat", f"{raw_df.duplicated().sum():,}")
    q3.metric("Jumlah Stasiun Valid", f"{df['name'].nunique():,}")
    st.markdown("### Data Kosong per Kolom (Dataset Asli)")
    missing = raw_df.isna().sum()
    missing = missing[missing > 0].sort_values(ascending=False)
    if not missing.empty:
        st.bar_chart(missing, horizontal=True)
    else:
        st.success("Tidak ditemukan data kosong pada dataset asli.")
    st.markdown("### Deteksi Suhu Ekstrem")
    q_low, q_high = df["temp"].quantile([0.25, 0.75])
    iqr = q_high - q_low
    lower, upper = q_low - 1.5 * iqr, q_high + 1.5 * iqr
    outliers = df[(df["temp"] < lower) | (df["temp"] > upper)]
    d1, d2, d3 = st.columns(3)
    d1.metric("Batas Bawah IQR", f"{lower:.2f} °C")
    d2.metric("Batas Atas IQR", f"{upper:.2f} °C")
    d3.metric("Jumlah Suhu Ekstrem", f"{len(outliers):,}")
    st.caption("Metode IQR menandai nilai yang jauh dari sebaran umum. Nilai ekstrem tidak selalu berarti data salah.")
    st.markdown("### Kesimpulan Kualitas Data")
    st.write(f"- Jumlah baris dataset asli: {len(raw_df):,}.")
    st.write(f"- Jumlah baris valid untuk analisis: {len(df):,}.")
    st.write(f"- Jumlah kolom: {raw_df.shape[1]}.")
    st.write(f"- Jumlah data kosong: {raw_df.isna().sum().sum():,}.")
    st.write(f"- Jumlah baris duplikat: {raw_df.duplicated().sum():,}.")
    st.write(f"- Jumlah nilai suhu ekstrem berdasarkan IQR: {len(outliers):,}.")

# -------------------- KESIMPULAN OTOMATIS --------------------
st.divider()
st.header("📝 Kesimpulan Analisis")
avg, high, low = filtered_df["temp"].mean(), filtered_df["temp"].max(), filtered_df["temp"].min()
st.write(f"Berdasarkan data dan filter yang dipilih, rata-rata suhu maksimum adalah **{avg:.2f} °C**.")
st.write(f"Suhu tertinggi yang tercatat adalah **{high:.2f} °C**, sedangkan suhu terendah adalah **{low:.2f} °C**.")
station_means = filtered_df.groupby("name")["temp"].mean()
if not station_means.empty:
    st.write(f"Stasiun dengan rata-rata suhu tertinggi adalah **{station_means.idxmax()}** ({station_means.max():.2f} °C), "
             f"sedangkan terendah adalah **{station_means.idxmin()}** ({station_means.min():.2f} °C).")
annual_means = filtered_df.groupby("year")["temp"].mean().sort_index()
if len(annual_means) >= 2:
    change = annual_means.iloc[-1] - annual_means.iloc[0]
    trend_word = "meningkat" if change > 0 else ("menurun" if change < 0 else "relatif tidak berubah")
    st.write(f"Perbandingan tahun awal dan akhir menunjukkan rata-rata suhu **{trend_word}** sebesar **{abs(change):.2f} °C**.")
st.info("Kesimpulan bersifat deskriptif dan mengikuti filter aktif; hasil ini tidak secara langsung membuktikan penyebab perubahan suhu.")
st.caption("Dashboard Eksplorasi Suhu Maksimum Australia | Python, Pandas, Plotly, dan Streamlit")

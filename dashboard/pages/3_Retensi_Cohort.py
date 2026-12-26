from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st

try:
    st.set_page_config(
        page_title="Retensi Cohort & Rekomendasi | BizPulse",
        page_icon="📈",
        layout="wide",
    )
except Exception:
    pass

# Resolve path ke root repositori -> data/clean/superstore_clean.csv
ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT_DIR / "data" / "clean" / "superstore_clean.csv"


@st.cache_data
def load_clean_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(r"[^a-z0-9]+", "_", regex=True)
        .str.strip("_")
    )
    df["order_date"] = pd.to_datetime(df["order_date"], format="mixed")
    return df


def compute_cohort_matrix(orders_df: pd.DataFrame, freq: str = "Q"):
    data = orders_df.copy()
    data["order_period"] = data["order_date"].dt.to_period(freq)
    data["cohort_period"] = data.groupby("customer_id")["order_period"].transform("min")

    if freq == "Q":
        data["cohort_index"] = (
            (data["order_period"].dt.year - data["cohort_period"].dt.year) * 4
            + (data["order_period"].dt.quarter - data["cohort_period"].dt.quarter)
        )
    else:
        data["cohort_index"] = (
            (data["order_period"].dt.year - data["cohort_period"].dt.year) * 12
            + (data["order_period"].dt.month - data["cohort_period"].dt.month)
        )

    cohort_counts = (
        data.groupby(["cohort_period", "cohort_index"])["customer_id"]
        .nunique()
        .unstack(fill_value=0)
    )
    cohort_sizes = cohort_counts.iloc[:, 0]
    retention_pct = cohort_counts.divide(cohort_sizes, axis=0) * 100

    # Lengkapi indeks periode yang tidak memiliki transaksi dan mask masa depan.
    last_period = data["order_period"].max()
    columns = range((last_period - cohort_counts.index.min()).n + 1)
    cohort_counts = cohort_counts.reindex(columns=columns, fill_value=0)
    retention_pct = cohort_counts.divide(cohort_sizes, axis=0) * 100
    valid_mask = pd.DataFrame(
        [[cohort + int(offset) > last_period for offset in columns]
         for cohort in retention_pct.index],
        index=retention_pct.index, columns=retention_pct.columns,
    )

    return cohort_counts, retention_pct, valid_mask


# --- HEADER ---
st.title("📈 Analisis Retensi Cohort & Rekomendasi Strategis (RQ3)")
st.markdown(
    "Evaluasi tingkat retensi pelanggan berdasarkan waktu akuisisi pertama, perilaku pembelian ulang (*repeat order*), "
    "serta rekomendasi strategi peningkatan pendapatan pelanggan."
)

if not DATA_PATH.exists():
    st.error(
        f"File `{DATA_PATH}` tidak ditemukan. Jalankan `notebooks/01_wrangling.ipynb` terlebih dahulu "
        "untuk menghasilkan `data/clean/superstore_clean.csv`."
    )
    st.stop()

df = load_clean_data(DATA_PATH)
segment_path = ROOT_DIR / "data" / "clean" / "customer_segments.csv"
if not segment_path.exists():
    st.error("Data segmentasi RFM-PD belum tersedia.")
    st.stop()
segment_map = pd.read_csv(segment_path, usecols=["Customer ID", "Segmen"]).rename(
    columns={"Customer ID": "customer_id", "Segmen": "rfmpd"}
)
df = df.merge(segment_map, on="customer_id", how="left", validate="many_to_one")
df["rfmpd"] = df["rfmpd"].fillna("Belum tersegmentasi")
st.caption("Cohort dihitung dari transaksi dalam cakupan filter; segmen RFM-PD menggunakan label historis penuh, bukan prediksi churn.")

# --- SIDEBAR FILTER ---
st.sidebar.header("Filter Analisis Retensi")
segments = sorted(df["segment"].dropna().unique().tolist())
selected_segments = st.sidebar.multiselect("Tipe Pelanggan", segments, default=segments)

rfmpd_options = sorted(df["rfmpd"].unique())
selected_rfmpd = st.sidebar.multiselect("Segmen RFM-PD", rfmpd_options, default=rfmpd_options)

regions = sorted(df["region"].dropna().unique().tolist())
selected_regions = st.sidebar.multiselect("Wilayah (Region)", regions, default=regions)

cohort_granularity = st.sidebar.radio(
    "Granularitas Cohort",
    options=["Kuartalan (Quarterly)", "Bulanan (Monthly)"],
    index=0,
    help="Cohort Kuartalan lebih disarankan untuk melihat pola belanja B2B/Office Supplies.",
)
freq_code = "Q" if "Kuartalan" in cohort_granularity else "M"

filtered_df = df[
    (df["segment"].isin(selected_segments)) & (df["region"].isin(selected_regions)) & df["rfmpd"].isin(selected_rfmpd)
].copy()

if filtered_df.empty:
    st.warning("Tidak ada data untuk kombinasi filter yang dipilih. Silakan pilih minimal satu segmen dan wilayah.")
    st.stop()

# Agregasi ke level Order ID
orders = (
    filtered_df.groupby(["order_id", "customer_id", "order_date", "rfmpd"], as_index=False)
    .agg(
        total_sales=("sales", "sum"),
        total_profit=("profit", "sum"),
    )
    .sort_values(["customer_id", "order_date"])
    .reset_index(drop=True)
)

customer_summary = (
    orders.groupby(["customer_id", "rfmpd"], as_index=False)
    .agg(
        first_order=("order_date", "min"),
        last_order=("order_date", "max"),
        total_orders=("order_id", "nunique"),
        total_revenue=("total_sales", "sum"),
        total_profit=("total_profit", "sum"),
    )
)
customer_summary["is_repeat"] = customer_summary["total_orders"] > 1

orders["days_since_prev"] = orders.groupby("customer_id")["order_date"].diff().dt.days
repeat_gaps = orders["days_since_prev"].dropna()

# --- KPI CARDS ---
total_customers = len(customer_summary)
repeat_rate = (customer_summary["is_repeat"].sum() / total_customers) * 100 if total_customers else 0
avg_revenue = customer_summary["total_revenue"].mean() if total_customers else 0
median_gap = repeat_gaps.median() if not repeat_gaps.empty else 0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Pelanggan Unik", f"{total_customers:,}")
col2.metric("Repeat Purchase Rate", f"{repeat_rate:.1f}%")
col3.metric("Rata-rata Pendapatan Historis", f"${avg_revenue:,.2f}")
col4.metric("Median Jarak Repeat Order", f"{median_gap:.0f} Hari")

st.divider()

# --- HEATMAP COHORT ---
st.subheader(f"Matriks Retensi Pelanggan — {cohort_granularity}")
_, retention_pct, valid_mask = compute_cohort_matrix(orders, freq=freq_code)

if freq_code == "M" and len(retention_pct) > 18:
    st.caption("Menampilkan 18 cohort bulan terakhir agar visualisasi tetap terbaca jelas.")
    retention_pct = retention_pct.iloc[-18:, :18]
    valid_mask = valid_mask.iloc[-18:, :18]

fig_height = max(5, len(retention_pct) * 0.45)
fig, ax = plt.subplots(figsize=(13, fig_height))
sns.heatmap(
    retention_pct,
    mask=valid_mask,
    annot=(freq_code == "Q"),
    fmt=".1f",
    cmap="YlGnBu",
    vmin=0,
    vmax=100,
    linewidths=0.4,
    cbar_kws={"label": "Retention Rate (%)"},
    ax=ax,
)
ax.set_xlabel(f"Periode ke-N Sejak Order Pertama ({'Kuartal' if freq_code == 'Q' else 'Bulan'})")
ax.set_ylabel("Cohort Akuisisi")
plt.tight_layout()
st.pyplot(fig)
plt.close(fig)

st.divider()

# --- SEGMENT & INTERVAL BREAKDOWN ---
left_col, right_col = st.columns(2)

with left_col:
    st.subheader("Performa Retensi & Pendapatan per Segmen RFM-PD")
    seg_df = (
        customer_summary.groupby("rfmpd", as_index=False)
        .agg(
            Pelanggan=("customer_id", "nunique"),
            Repeat_Rate=("is_repeat", lambda x: x.mean() * 100),
            Avg_Orders=("total_orders", "mean"),
            Avg_Revenue=("total_revenue", "mean"),
        )
    )
    # Indikator risiko sederhana, bukan probabilitas churn tervalidasi.
    cutoff = df["order_date"].max()
    customer_summary["at_risk"] = (cutoff - customer_summary["last_order"]).dt.days > 1.5 * median_gap if median_gap > 0 else np.nan
    risk = customer_summary.groupby("rfmpd")["at_risk"].mean().mul(100)
    seg_df["Indikator_Risiko (%)"] = seg_df["rfmpd"].map(risk)
    st.dataframe(seg_df.round(2), hide_index=True)
    st.caption("Risiko: jeda sejak order terakhir dalam filter > 1,5× median repeat order; bukan model churn tervalidasi.")
    fig_seg, ax_seg = plt.subplots(figsize=(6.5, 4.2))
    sns.barplot(data=seg_df, x="rfmpd", y="Avg_Revenue", hue="rfmpd", palette="Blues_d", legend=False, ax=ax_seg)
    for c in ax_seg.containers:
        ax_seg.bar_label(c, fmt="$%.0f", padding=3, fontweight="bold")
    ax_seg.set_xlabel("Segmen RFM-PD")
    ax_seg.tick_params(axis="x", labelrotation=25)
    ax_seg.set_ylabel("Rata-rata Pendapatan ($)")
    ax_seg.set_ylim(0, seg_df["Avg_Revenue"].max() * 1.18)
    plt.tight_layout()
    st.pyplot(fig_seg)
    plt.close(fig_seg)

with right_col:
    st.subheader("Distribusi Jarak Waktu Repeat Order")
    if not repeat_gaps.empty:
        fig_gap, ax_gap = plt.subplots(figsize=(6.5, 4.2))
        sns.histplot(repeat_gaps, bins=25, kde=True, color="#1f77b4", ax=ax_gap)
        ax_gap.axvline(median_gap, color="crimson", linestyle="--", linewidth=2, label=f"Median: {median_gap:.0f} hari")
        ax_gap.set_xlabel("Selisih Hari Antar Transaksi")
        ax_gap.set_ylabel("Jumlah Transaksi")
        ax_gap.legend()
        plt.tight_layout()
        st.pyplot(fig_gap)
        plt.close(fig_gap)
    else:
        st.info("Data repeat order tidak mencukupi untuk menampilkan distribusi jarak hari.")

st.divider()

# --- REKOMENDASI BISNIS ---
st.subheader("💡 Rekomendasi Strategis Berbasis Data (RQ3)")
rec_col1, rec_col2 = st.columns(2)

with rec_col1:
    if median_gap > 0:
        st.info(
        f"**1. Otomasi Pengingat Restock (Golden Window ~{max(14, int(median_gap - 14))} Hari)**\n\n"
        f"Dengan median jarak pembelian ulang **{median_gap:.0f} hari**, kampanye email/promo otomatis sebaiknya dikirim "
        "sebelum titik median tersebut untuk mendorong *repeat order*; uji efektivitas kampanye terlebih dahulu."
    )
    st.info(
        "**2. Cross-Selling Kategori Margin Tinggi**\n\n"
        "Arahkan pelanggan baru yang awalnya membeli produk berfrekuensi tinggi (*Office Supplies*) "
        "ke paket bundel *Technology* dan *Furniture* pada transaksi ke-2 guna meningkatkan pendapatan pelanggan."
    )

with rec_col2:
    st.success(
        "**3. Program Loyalitas Spesifik Segmen**\n\n"
        "Terapkan kontrak pengadaan berkala (*quarterly bulk discount*) untuk segmen **Corporate** dan **Home Office**, "
        "serta kampanye musiman menjelang **Q4** untuk memaksimalkan lonjakan retensi akhir tahun."
    )
    if median_gap > 0:
        st.warning(
        f"**4. Intervensi Pelanggan Berisiko Churn (>{int(median_gap * 1.5)} Hari)**\n\n"
        "Gunakan indikator ini sebagai penyaringan awal, bukan kepastian churn. "
        "Pertimbangkan profit pelanggan sebelum menawarkan voucher."
    )

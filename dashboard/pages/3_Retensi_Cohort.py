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

    # Mask sel di luar rentang waktu akhir dataset agar tidak terbaca 0% palsu
    valid_mask = pd.DataFrame(False, index=retention_pct.index, columns=retention_pct.columns)
    for i in range(len(retention_pct.index)):
        max_col = len(retention_pct.columns) - i
        if max_col < len(retention_pct.columns):
            valid_mask.iloc[i, max_col:] = True

    return cohort_counts, retention_pct, valid_mask


# --- HEADER ---
st.title("📈 Analisis Retensi Cohort & Rekomendasi Strategis (RQ3)")
st.markdown(
    "Evaluasi tingkat retensi pelanggan berdasarkan waktu akuisisi pertama, perilaku pembelian ulang (*repeat order*), "
    "serta rekomendasi strategi peningkatan *Customer Lifetime Value* (CLV)."
)

if not DATA_PATH.exists():
    st.error(
        f"File `{DATA_PATH}` tidak ditemukan. Jalankan `notebooks/01_wrangling.ipynb` terlebih dahulu "
        "untuk menghasilkan `data/clean/superstore_clean.csv`."
    )
    st.stop()

df = load_clean_data(DATA_PATH)

# --- SIDEBAR FILTER ---
st.sidebar.header("Filter Analisis Retensi")
segments = sorted(df["segment"].dropna().unique().tolist())
selected_segments = st.sidebar.multiselect("Segmen Pelanggan", segments, default=segments)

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
    (df["segment"].isin(selected_segments)) & (df["region"].isin(selected_regions))
].copy()

if filtered_df.empty:
    st.warning("Tidak ada data untuk kombinasi filter yang dipilih. Silakan pilih minimal satu segmen dan wilayah.")
    st.stop()

# Agregasi ke level Order ID
orders = (
    filtered_df.groupby(["order_id", "customer_id", "order_date", "segment", "region"], as_index=False)
    .agg(
        total_sales=("sales", "sum"),
        total_profit=("profit", "sum"),
    )
    .sort_values(["customer_id", "order_date"])
    .reset_index(drop=True)
)

customer_summary = (
    orders.groupby(["customer_id", "segment"], as_index=False)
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
avg_clv = customer_summary["total_revenue"].mean() if total_customers else 0
median_gap = repeat_gaps.median() if not repeat_gaps.empty else 0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Pelanggan Unik", f"{total_customers:,}")
col2.metric("Repeat Purchase Rate", f"{repeat_rate:.1f}%")
col3.metric("Rata-rata CLV (Revenue)", f"${avg_clv:,.2f}")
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
    vmax=60,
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
    st.subheader("Performa Retensi & CLV per Segmen")
    seg_df = (
        customer_summary.groupby("segment", as_index=False)
        .agg(
            Pelanggan=("customer_id", "nunique"),
            Repeat_Rate=("is_repeat", lambda x: x.mean() * 100),
            Avg_Orders=("total_orders", "mean"),
            Avg_CLV=("total_revenue", "mean"),
        )
    )
    fig_seg, ax_seg = plt.subplots(figsize=(6.5, 4.2))
    sns.barplot(data=seg_df, x="segment", y="Avg_CLV", palette="Blues_d", ax=ax_seg)
    for c in ax_seg.containers:
        ax_seg.bar_label(c, fmt="$%.0f", padding=3, fontweight="bold")
    ax_seg.set_xlabel("Segmen")
    ax_seg.set_ylabel("Rata-rata CLV ($)")
    ax_seg.set_ylim(0, seg_df["Avg_CLV"].max() * 1.18)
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
    st.info(
        f"**1. Otomasi Pengingat Restock (Golden Window ~{max(14, int(median_gap - 14))} Hari)**\n\n"
        f"Dengan median jarak pembelian ulang **{median_gap:.0f} hari**, kampanye email/promo otomatis sebaiknya dikirim "
        "2 minggu sebelum titik median tersebut untuk mendorong *repeat order* produk *Office Supplies*."
    )
    st.info(
        "**2. Cross-Selling Kategori Margin Tinggi**\n\n"
        "Arahkan pelanggan baru yang awalnya membeli produk berfrekuensi tinggi (*Office Supplies*) "
        "ke paket bundel *Technology* dan *Furniture* pada transaksi ke-2 guna mendongkrak CLV."
    )

with rec_col2:
    st.success(
        "**3. Program Loyalitas Spesifik Segmen**\n\n"
        "Terapkan kontrak pengadaan berkala (*quarterly bulk discount*) untuk segmen **Corporate** dan **Home Office**, "
        "serta kampanye musiman menjelang **Q4** untuk memaksimalkan lonjakan retensi akhir tahun."
    )
    st.warning(
        f"**4. Intervensi Pelanggan Berisiko Churn (>{int(median_gap * 1.5)} Hari)**\n\n"
        "Pelanggan yang belum bertransaksi kembali melewati 1,5x median interval masuk kategori *At-Risk* "
        "dan perlu ditargetkan dengan voucher reaktivasi berbatas waktu."
    )

import streamlit as st

from utils import data_notice, load_data, sidebar_filters

st.set_page_config(page_title="BizPulse Analytics", page_icon="📊", layout="wide")

st.title("📊 BizPulse Analytics")
st.markdown(
    "Dasbor untuk melihat **pelanggan mana yang benar-benar menguntungkan**, "
    "**kapan pelanggan mulai berhenti belanja**, dan **aksi apa yang tepat** untuk tiap segmen."
)
data_notice()

df = sidebar_filters(load_data())

if df.empty:
    st.info("Tidak ada data untuk kombinasi filter ini.")
    st.stop()

sales = df["Sales"].sum()
profit = df["Profit"].sum()

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Penjualan", f"${sales:,.0f}")
c2.metric("Total Profit", f"${profit:,.0f}")
c3.metric("Margin Profit", f"{profit / sales:.1%}" if sales else "-")
c4.metric("Jumlah Pesanan", f"{df['Order ID'].nunique():,}")
c5.metric("Jumlah Pelanggan", f"{df['Customer ID'].nunique():,}")

st.divider()
st.subheader("Isi dasbor")
st.markdown(
    """
| Halaman | Isi |
|---|---|
| **1 · Sales & Profitability** | Tren penjualan dan profit, kategori, wilayah, subkategori yang merugi |
| **2 · Segmentasi Pelanggan** | Segmen RFM-PD hasil K-Means beserta profilnya |
| **3 · Retensi Cohort** | Heatmap retensi per kuartal dan segmen yang berisiko churn |
| **4 · Prediksi Segmen** | Prediksi segmen pelanggan baru dan rekomendasi aksinya |
"""
)

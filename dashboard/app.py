import streamlit as st
import plotly.express as px

from utils import data_notice, load_data, sidebar_filters


st.set_page_config(
    page_title="BizPulse Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def format_currency(value: float) -> str:
    """Format nilai ke mata uang USD."""
    return f"${value:,.2f}"


def main() -> None:
    st.title("📊 BizPulse Analytics")
    st.markdown(
        """
        **Business Performance & Customer Insights**

        Dasbor analitik untuk memahami kinerja penjualan, profitabilitas produk,
        segmentasi pelanggan, dan retensi cohort.
        """
    )

    data_notice()

    try:
        source_df = load_data()
    except FileNotFoundError:
        st.error(
            "Dataset tidak ditemukan. Pastikan file tersedia di "
            "`data/clean/superstore_clean.csv` atau `data/raw/superstore_raw.csv`."
        )
        st.stop()
    except Exception as exc:
        st.error(f"Data gagal dimuat: {exc}")
        st.stop()

    required_columns = {
        "Order Date", "Order ID", "Customer ID", "Sales", "Profit",
        "Region", "Segment", "Category",
    }
    missing_columns = required_columns.difference(source_df.columns)
    if missing_columns:
        st.error(
            "Dataset belum memiliki kolom wajib berikut: "
            + ", ".join(sorted(missing_columns))
        )
        st.stop()

    df = sidebar_filters(source_df)

    st.subheader("Ringkasan kinerja")
    if df.empty:
        st.warning("Tidak ada transaksi untuk kombinasi filter yang dipilih.")
        st.info(
            "Coba perluas periode atau pilih kembali filter wilayah, "
            "tipe pelanggan, dan kategori."
        )
        st.stop()

    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Profit"].sum())
    profit_margin = total_profit / total_sales if total_sales else 0.0
    total_orders = int(df["Order ID"].nunique())
    total_customers = int(df["Customer ID"].nunique())

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total Penjualan", format_currency(total_sales))
    col2.metric("Total Profit", format_currency(total_profit))
    col3.metric("Margin Profit", f"{profit_margin:.1%}")
    col4.metric("Jumlah Pesanan", f"{total_orders:,}")
    col5.metric("Jumlah Pelanggan", f"{total_customers:,}")

    st.caption(
        f"Menampilkan {len(df):,} baris transaksi dari "
        f"{df['Order Date'].min():%d %b %Y} sampai "
        f"{df['Order Date'].max():%d %b %Y} setelah filter diterapkan."
    )

    st.divider()
    st.subheader("Tren penjualan dan profit")

    monthly = (
        df.assign(Periode=df["Order Date"].dt.to_period("M").dt.to_timestamp())
        .groupby("Periode", as_index=False)
        .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
        .sort_values("Periode")
    )

    if monthly.empty:
        st.info("Belum ada data untuk ditampilkan pada grafik.")
    else:
        metric_choice = st.radio(
            "Pilih metrik grafik",
            options=["Sales", "Profit"],
            format_func=lambda value: "Penjualan" if value == "Sales" else "Profit",
            horizontal=True,
        )
        fig = px.line(
            monthly,
            x="Periode",
            y=metric_choice,
            markers=True,
            labels={
                "Periode": "Bulan",
                "Sales": "Penjualan (USD)",
                "Profit": "Profit (USD)",
            },
            title=(
                "Tren bulanan penjualan"
                if metric_choice == "Sales"
                else "Tren bulanan profit"
            ),
        )
        fig.update_layout(
            hovermode="x unified",
            margin=dict(l=10, r=10, t=55, b=10),
        )
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("Navigasi modul")
    st.markdown(
        """
        Gunakan menu halaman pada sidebar untuk membuka modul analisis:

        - **1 · Sales & Profitability** — tren penjualan, profit, dan profitabilitas produk.
        - **2 · Segmentasi Pelanggan** — profil pelanggan berdasarkan RFM-PD dan K-Means.
        - **3 · Retensi Cohort** — pola retensi pelanggan dari waktu ke waktu.
        - **4 · Prediksi Segmen** — prediksi segmen pelanggan baru dan rekomendasi aksi.
        """
    )

    with st.expander("Tentang dataset dan batasan analisis"):
        st.write(
            "Dataset Superstore merupakan data contoh transaksi ritel Amerika Serikat "
            "periode 2014–2017, bukan data perusahaan riil. Hasil analisis bersifat "
            "ilustratif dan perlu ditafsirkan sesuai keterbatasan dataset."
        )


if __name__ == "__main__":
    main()


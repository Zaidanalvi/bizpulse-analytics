
import streamlit as st
import pandas as pd
import plotly.express as px

from utils import ROOT, data_notice, load_data, sidebar_filters


# =========================================================
# KONFIGURASI HALAMAN
# =========================================================

st.set_page_config(
    page_title="BizPulse Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# KONFIGURASI WARNA
# =========================================================

PRIMARY_COLOR = "#27877D"
SECONDARY_COLOR = "#537FA8"

SEGMENT_COLORS = {
    "Champions": "#27877D",
    "Loyal Pemburu Diskon": "#537FA8",
    "Potensial Hemat Diskon": "#D5A44E",
    "Berisiko & Merugi": "#C66F65",
}


# =========================================================
# CUSTOM STYLE
# =========================================================

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }

        div[data-testid="stMetric"] {
            border: 1px solid rgba(128, 128, 128, 0.20);
            padding: 16px;
            border-radius: 12px;
        }

        div[data-testid="stMetricValue"] {
            font-size: 1.7rem;
            font-weight: 600;
        }

        .hero-section {
            background: linear-gradient(
                120deg, #173F4F, #27877D
            );
            padding: 32px;
            border-radius: 16px;
            color: white;
            margin-bottom: 20px;
        }

        .hero-section h1 {
            color: white;
            margin-bottom: 8px;
            font-size: 2.3rem;
        }

        .hero-section p {
            color: #E3F0EF;
            font-size: 1rem;
            line-height: 1.7;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# FUNGSI PENDUKUNG
# =========================================================

def format_currency(value: float) -> str:
    """Mengubah nilai numerik ke format mata uang USD."""
    return f"${value:,.2f}"


def configure_chart(fig):
    """Menyeragamkan tampilan grafik."""
    fig.update_layout(
        margin=dict(l=15, r=15, t=50, b=15),
        hoverlabel=dict(
            font_size=12
        ),
        legend_title_text="",
    )

    return fig


@st.cache_data
def load_customer_segments():
    """Memuat hasil segmentasi pelanggan dari model tim."""

    path = ROOT / "data" / "clean" / "customer_segments.csv"

    return pd.read_csv(path)


# =========================================================
# HALAMAN UTAMA
# =========================================================

def main() -> None:

    # -----------------------------------------------------
    # HEADER
    # -----------------------------------------------------

    st.markdown(
        """
        <div class="hero-section">
            <h1>📊 BizPulse Analytics</h1>
            <p>
                Business Performance & Customer Insights
            </p>
            <p>
                Pahami kinerja bisnis, kenali karakteristik
                pelanggan, dan tentukan strategi pemasaran
                berdasarkan data penjualan, profitabilitas,
                segmentasi, serta retensi pelanggan.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    data_notice()

    # -----------------------------------------------------
    # MEMUAT DATA
    # -----------------------------------------------------

    try:
        source_df = load_data()

    except FileNotFoundError:
        st.error(
            "Dataset tidak ditemukan. Pastikan dataset "
            "tersedia di folder data/clean atau data/raw."
        )
        st.stop()

    except Exception as exc:
        st.error(f"Data gagal dimuat: {exc}")
        st.stop()

    required_columns = {
        "Order Date",
        "Order ID",
        "Customer ID",
        "Sales",
        "Profit",
        "Region",
        "Segment",
        "Category",
    }

    missing_columns = required_columns.difference(
        source_df.columns
    )

    if missing_columns:
        st.error(
            "Kolom yang dibutuhkan belum tersedia: "
            + ", ".join(sorted(missing_columns))
        )
        st.stop()

    # Menggunakan filter asli dari utils.py
    df = sidebar_filters(source_df)

    if df.empty:
        st.warning(
            "Tidak ada transaksi yang sesuai "
            "dengan filter yang dipilih."
        )

        st.info(
            "Silakan sesuaikan periode, wilayah, "
            "tipe pelanggan, atau kategori produk."
        )

        st.stop()

    # -----------------------------------------------------
    # RINGKASAN KINERJA BISNIS
    # -----------------------------------------------------

    st.subheader("Ringkasan Kinerja Bisnis")

    st.caption(
        "Indikator utama untuk memahami kondisi bisnis "
        "berdasarkan filter yang dipilih."
    )

    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Profit"].sum())

    profit_margin = (
        total_profit / total_sales
        if total_sales != 0
        else 0.0
    )

    total_orders = int(df["Order ID"].nunique())
    total_customers = int(df["Customer ID"].nunique())

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric(
        "Total Penjualan",
        format_currency(total_sales),
    )

    col2.metric(
        "Total Profit",
        format_currency(total_profit),
    )

    col3.metric(
        "Margin Profit",
        f"{profit_margin:.2%}",
    )

    col4.metric(
        "Jumlah Pesanan",
        f"{total_orders:,}",
    )

    col5.metric(
        "Jumlah Pelanggan",
        f"{total_customers:,}",
    )

    st.caption(
        f"Menampilkan {len(df):,} baris transaksi "
        f"dari {df['Order Date'].min():%d %b %Y} "
        f"sampai {df['Order Date'].max():%d %b %Y} "
        "setelah filter diterapkan."
    )

    st.divider()

    # -----------------------------------------------------
    # TREN PENJUALAN DAN PROFIT
    # -----------------------------------------------------

    st.subheader("Tren Penjualan dan Profit")

    st.caption(
        "Pantau perubahan penjualan dan keuntungan "
        "bisnis dari waktu ke waktu."
    )

    monthly = (
        df.assign(
            Periode=df["Order Date"]
            .dt.to_period("M")
            .dt.to_timestamp()
        )
        .groupby("Periode", as_index=False)
        .agg(
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
        )
        .sort_values("Periode")
    )

    metric_choice = st.radio(
        "Pilih metrik yang ingin ditampilkan",
        options=["Sales", "Profit"],
        format_func=lambda value: (
            "Penjualan" if value == "Sales" else "Profit"
        ),
        horizontal=True,
    )

    chart_color = (
        SECONDARY_COLOR
        if metric_choice == "Sales"
        else PRIMARY_COLOR
    )

    fig_trend = px.line(
        monthly,
        x="Periode",
        y=metric_choice,
        markers=True,
        color_discrete_sequence=[chart_color],
        labels={
            "Periode": "Periode",
            "Sales": "Penjualan (USD)",
            "Profit": "Profit (USD)",
        },
        title=(
            "Tren Penjualan Bulanan"
            if metric_choice == "Sales"
            else "Tren Profit Bulanan"
        ),
    )

    fig_trend.update_traces(
        line=dict(width=3),
        marker=dict(size=6),
    )

    fig_trend.update_layout(
        hovermode="x unified",
    )

    st.plotly_chart(
        configure_chart(fig_trend),
        use_container_width=True,
    )

    st.divider()

    # -----------------------------------------------------
    # PROFITABILITAS PRODUK DAN WILAYAH
    # -----------------------------------------------------

    st.subheader("Kinerja Produk dan Wilayah")

    st.caption(
        "Perbandingan kontribusi penjualan dan profit "
        "berdasarkan kategori produk serta wilayah."
    )

    category_summary = (
        df.groupby("Category", as_index=False)
        .agg(
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
        )
        .sort_values("Sales", ascending=False)
    )

    region_summary = (
        df.groupby("Region", as_index=False)
        .agg(
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
        )
        .sort_values("Profit", ascending=False)
    )

    left, right = st.columns(2)

    with left:

        fig_category = px.bar(
            category_summary,
            x="Category",
            y=["Sales", "Profit"],
            barmode="group",
            color_discrete_sequence=[
                SECONDARY_COLOR,
                PRIMARY_COLOR,
            ],
            title="Penjualan dan Profit per Kategori",
            labels={
                "Category": "Kategori",
                "value": "Nilai (USD)",
                "variable": "Metrik",
            },
        )

        fig_category.for_each_trace(
            lambda trace: trace.update(
                name={
                    "Sales": "Penjualan",
                    "Profit": "Profit",
                }.get(trace.name, trace.name)
            )
        )

        st.plotly_chart(
            configure_chart(fig_category),
            use_container_width=True,
        )

    with right:

        fig_region = px.bar(
            region_summary,
            x="Region",
            y="Profit",
            color_discrete_sequence=[PRIMARY_COLOR],
            title="Profit Berdasarkan Wilayah",
            labels={
                "Region": "Wilayah",
                "Profit": "Profit (USD)",
            },
        )

        st.plotly_chart(
            configure_chart(fig_region),
            use_container_width=True,
        )

    # -----------------------------------------------------
    # INSIGHT BISNIS
    # -----------------------------------------------------

    st.subheader("Insight Bisnis")

    best_category = category_summary.loc[
        category_summary["Profit"].idxmax()
    ]

    best_region = region_summary.loc[
        region_summary["Profit"].idxmax()
    ]

    loss_categories = category_summary[
        category_summary["Profit"] < 0
    ]

    insight1, insight2 = st.columns(2)

    with insight1:

        with st.container(border=True):

            st.markdown("**Kategori dengan Profit Tertinggi**")

            st.markdown(
                f"### {best_category['Category']}"
            )

            st.write(
                "Menghasilkan profit sebesar "
                f"**{format_currency(best_category['Profit'])}** "
                "pada cakupan filter yang dipilih."
            )

    with insight2:

        with st.container(border=True):

            st.markdown("**Wilayah dengan Profit Tertinggi**")

            st.markdown(
                f"### {best_region['Region']}"
            )

            st.write(
                "Menghasilkan profit sebesar "
                f"**{format_currency(best_region['Profit'])}** "
                "pada cakupan filter yang dipilih."
            )

    if not loss_categories.empty:

        category_names = ", ".join(
            loss_categories["Category"].astype(str)
        )

        st.warning(
            f"Kategori dengan total profit negatif: "
            f"{category_names}. "
            "Evaluasi kembali diskon, biaya, dan "
            "profitabilitas produk pada kategori tersebut."
        )

    else:

        st.info(
            "Tidak ditemukan kategori dengan total profit "
            "negatif pada cakupan filter ini. Namun, beberapa "
            "produk atau subkategori masih mungkin merugi."
        )

    st.divider()

    # -----------------------------------------------------
    # RINGKASAN SEGMENTASI PELANGGAN
    # -----------------------------------------------------

    st.subheader("Ringkasan Segmentasi Pelanggan")

    st.caption(
        "Segmentasi pelanggan menggunakan metode RFM-PD "
        "dan algoritma K-Means yang dikembangkan oleh tim."
    )

    try:

        customers = load_customer_segments()

        segment_required = {
            "Customer ID",
            "Segmen",
            "Monetary",
            "Profit",
        }

        if not segment_required.issubset(customers.columns):
            raise ValueError(
                "Kolom data segmentasi belum lengkap."
            )

        # Memilih pelanggan yang bertransaksi
        # pada cakupan filter yang dipilih.
        customer_view = customers[
            customers["Customer ID"].isin(
                df["Customer ID"].unique()
            )
        ].copy()

        if customer_view.empty:

            st.info(
                "Tidak ada hasil segmentasi pelanggan "
                "untuk filter yang dipilih."
            )

        else:

            segment_summary = (
                customer_view
                .groupby("Segmen", as_index=False)
                .agg(
                    Pelanggan=("Customer ID", "nunique"),
                    Penjualan=("Monetary", "sum"),
                    Profit=("Profit", "sum"),
                )
            )

            st.caption(
                "Pelanggan dipilih berdasarkan filter transaksi. "
                "Label segmen, penjualan, dan profit pada bagian "
                "ini tetap menggunakan profil historis penuh "
                "yang tersimpan dalam hasil segmentasi."
            )

            seg_col1, seg_col2 = st.columns(2)

            with seg_col1:

                fig_segment = px.pie(
                    segment_summary,
                    names="Segmen",
                    values="Pelanggan",
                    color="Segmen",
                    color_discrete_map=SEGMENT_COLORS,
                    hole=0.55,
                    title="Distribusi Segmen Pelanggan",
                )

                fig_segment.update_traces(
                    textposition="inside",
                    textinfo="percent",
                )

                st.plotly_chart(
                    configure_chart(fig_segment),
                    use_container_width=True,
                )

            with seg_col2:

                fig_segment_profit = px.bar(
                    segment_summary.sort_values("Profit"),
                    x="Profit",
                    y="Segmen",
                    orientation="h",
                    color="Segmen",
                    color_discrete_map=SEGMENT_COLORS,
                    title="Kontribusi Profit Historis per Segmen",
                    labels={
                        "Profit": "Profit (USD)",
                        "Segmen": "Segmen Pelanggan",
                    },
                )

                fig_segment_profit.update_layout(
                    showlegend=False,
                )

                st.plotly_chart(
                    configure_chart(fig_segment_profit),
                    use_container_width=True,
                )

            top_segment = segment_summary.loc[
                segment_summary["Profit"].idxmax()
            ]

            largest_segment = segment_summary.loc[
                segment_summary["Pelanggan"].idxmax()
            ]

            st.info(
                f"Segmen dengan jumlah pelanggan terbanyak "
                f"adalah **{largest_segment['Segmen']}** "
                f"({int(largest_segment['Pelanggan'])} pelanggan). "
                f"Sementara itu, segmen dengan total profit "
                f"historis tertinggi adalah "
                f"**{top_segment['Segmen']}** dengan profit "
                f"sebesar "
                f"**{format_currency(top_segment['Profit'])}**."
            )

    except Exception as exc:

        st.warning(
            f"Ringkasan segmentasi belum dapat "
            f"ditampilkan: {exc}"
        )

    st.divider()

    # -----------------------------------------------------
    # NAVIGASI MODUL
    # -----------------------------------------------------

    st.subheader("Jelajahi Modul Analisis")

    st.caption(
        "Pilih modul sesuai informasi bisnis "
        "yang ingin kamu ketahui."
    )

    module1, module2 = st.columns(2)

    with module1:

        with st.container(border=True):

            st.markdown("### 📈 Sales & Profitability")

            st.write(
                "Analisis tren penjualan, profitabilitas "
                "produk, kontribusi wilayah, diskon, "
                "serta pertumbuhan MoM dan YoY."
            )

            st.page_link(
                "pages/1_Sales_Profitability.py",
                label="Buka Sales & Profitability",
                icon="📈",
            )

    with module2:

        with st.container(border=True):

            st.markdown("### 👥 Segmentasi Pelanggan")

            st.write(
                "Kenali karakteristik pelanggan berdasarkan "
                "Recency, Frequency, Monetary, Profit, "
                "dan Discount menggunakan K-Means."
            )

            st.page_link(
                "pages/2_Segmentasi_Pelanggan.py",
                label="Buka Segmentasi Pelanggan",
                icon="👥",
            )

    module3, module4 = st.columns(2)

    with module3:

        with st.container(border=True):

            st.markdown("### 🔄 Retensi Cohort")

            st.write(
                "Pantau tingkat retensi pelanggan, pola "
                "pembelian kembali, dan indikator risiko "
                "churn berdasarkan periode serta segmen."
            )

            st.page_link(
                "pages/3_Retensi_Cohort.py",
                label="Buka Retensi Cohort",
                icon="🔄",
            )

    with module4:

        with st.container(border=True):

            st.markdown("### 🎯 Prediksi Segmen")

            st.write(
                "Identifikasi segmen pelanggan menggunakan "
                "model K-Means melalui input manual atau "
                "unggah CSV, disertai rekomendasi pemasaran."
            )

            st.page_link(
                "pages/4_Prediksi_Segmen.py",
                label="Buka Prediksi Segmen",
                icon="🎯",
            )

    st.divider()

    # -----------------------------------------------------
    # INFORMASI PROYEK
    # -----------------------------------------------------

    with st.expander("Tentang BizPulse Analytics"):

        st.markdown(
            """
            **BizPulse Analytics** merupakan proyek analisis
            data yang dikembangkan untuk membantu memahami
            kinerja bisnis ritel melalui pendekatan berbasis
            data.

            Dashboard ini mengintegrasikan empat modul utama:

            - Sales & Product Profitability
            - Customer Segmentation
            - Retention & Cohort Analysis
            - Segment Prediction & Recommendation

            Analisis diharapkan dapat membantu menentukan
            prioritas pelanggan, mengevaluasi profitabilitas,
            dan menyusun strategi pemasaran yang lebih tepat.
            """
        )

    with st.expander("Sumber Data dan Batasan Analisis"):

        st.markdown(
            """
            - **Dataset:** Superstore Dataset (Kaggle).
            - **Periode:** 2014–2017.
            - **Wilayah:** Amerika Serikat.
            - **Mata uang:** USD.
            - **Metode segmentasi:** RFM-PD dan K-Means.
            - **Metode retensi:** Cohort Analysis.

            Dataset merupakan data contoh transaksi ritel,
            bukan data perusahaan riil.

            Segmentasi pelanggan menggambarkan karakteristik
            historis berdasarkan data yang tersedia.

            Indikator risiko churn bukan hasil model prediksi
            churn yang telah tervalidasi.

            Prediksi segmen membutuhkan informasi perilaku
            transaksi pelanggan sesuai fitur RFM-PD.
            """
        )

    # -----------------------------------------------------
    # FOOTER
    # -----------------------------------------------------

    st.divider()

    st.markdown(
        """
        <div style="
            text-align: center;
            color: #89949E;
            font-size: 13px;
            padding: 10px;
        ">
            BizPulse Analytics · DB16-G004
            <br>
            Dicoding Bootcamp Batch 16 · Capstone Project
            <br>
            Business Performance & Customer Insights
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()

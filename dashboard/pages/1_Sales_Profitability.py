"""
BizPulse Analytics — Halaman 1: Sales & Product Profitability
PIC Modul 1: Immanuel Alfredo Manahan (B26B16D018) — Tim DB16-G004

Lokasi penempatan di repositori:
    dashboard/pages/1_Sales_Profitability.py

Terhubung langsung dengan `dashboard/utils.py` (`data_notice`, `load_data`, `sidebar_filters`).
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from utils import data_notice, load_data, sidebar_filters


st.set_page_config(
    page_title="Sales & Profitability — BizPulse Analytics",
    page_icon="📈",
    layout="wide",
)

st.title("📈 1 · Sales & Product Profitability")
st.caption(
    "Evaluasi tren penjualan dan profit per kategori/wilayah (2014–2017), "
    "identifikasi subkategori merugi, analisis Pareto, serta dampak diskon terhadap laba."
)
data_notice()

# --- 1. Muat & Filter Data (terpusat dari dashboard/utils.py) ---
source_df = load_data()
df = sidebar_filters(source_df)

if df.empty:
    st.info("Tidak ada data yang sesuai dengan kombinasi filter di sidebar.")
    st.stop()

df = df.copy()
df["Year"] = df["Order Date"].dt.year

# --- 2. Baris KPI Utama (dengan Delta YoY / MoM) ---
total_sales = df["Sales"].sum()
total_profit = df["Profit"].sum()
profit_margin = (total_profit / total_sales * 100) if total_sales != 0 else 0.0
avg_discount = df["Discount"].mean() * 100
total_orders = df["Order ID"].nunique()

# Gunakan hanya periode kalender lengkap agar perbandingan setara.
# Batas filter dibaca dari sidebar, bukan tanggal transaksi terakhir kategori tertentu.
start_date = df["Order Date"].min().normalize()
end_date = df["Order Date"].max().normalize()
# Konservatif: periode tepi yang tidak tercakup penuh oleh tanggal transaksi diabaikan.

def complete_periods(freq):
    periods = pd.period_range(start_date, end_date, freq=freq)
    return [p for p in periods if p.start_time.normalize() >= start_date
            and p.end_time.normalize() <= end_date]

def growth(current, previous):
    return (current - previous) / abs(previous) * 100 if previous != 0 else np.nan

sales_delta, profit_delta = None, None
for freq, label in [("Y", "YoY"), ("M", "MoM")]:
    periods = complete_periods(freq)
    if len(periods) >= 2:
        prev, curr = periods[-2:]
        totals = df.groupby(df["Order Date"].dt.to_period(freq))[["Sales", "Profit"]].sum()
        totals = totals.reindex([prev, curr], fill_value=0)
        for metric in ["Sales", "Profit"]:
            value = growth(totals.loc[curr, metric], totals.loc[prev, metric])
            delta = f"{value:+.1f}% {label} ({curr} vs {prev})" if pd.notna(value) else None
            if metric == "Sales":
                sales_delta = delta
            else:
                profit_delta = delta
        break
st.caption("KPI mengikuti filter. Delta hanya membandingkan dua periode kalender lengkap terakhir; periode parsial tidak dibandingkan.")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Penjualan", f"${total_sales:,.0f}", sales_delta)
c2.metric("Total Profit", f"${total_profit:,.0f}", profit_delta)
c3.metric("Margin Profit", f"{profit_margin:.1f}%")
c4.metric("Rata-rata Diskon", f"{avg_discount:.1f}%")
c5.metric("Total Pesanan", f"{total_orders:,}")

# --- 3. Visualisasi Interaktif dalam 3 Tab ---
tab1, tab2, tab3 = st.tabs(
    [
        "Tren Penjualan & Profit",
        "Profitabilitas & Pareto",
        "Dampak Diskon terhadap Profit",
    ]
)

# TAB 1: Tren Penjualan & Profit (Bulanan / Kuartalan + Breakdown)
with tab1:
    opt1, opt2 = st.columns(2)
    granularity = opt1.radio(
        "Granularitas Waktu",
        ["Bulanan", "Kuartalan"],
        horizontal=True,
    )
    breakdown = opt2.selectbox(
        "Pecah Berdasarkan",
        ["Total", "Category", "Region"],
    )
    freq = "MS" if granularity == "Bulanan" else "QS"

    if breakdown == "Total":
        trend = (
            df.set_index("Order Date")
            .resample(freq)[["Sales", "Profit"]]
            .sum()
            .reset_index()
        )
        fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
        fig_trend.add_trace(
            go.Scatter(
                x=trend["Order Date"],
                y=trend["Sales"],
                name="Sales",
                mode="lines+markers",
                line=dict(color="#1F77B4"),
            ),
            secondary_y=False,
        )
        fig_trend.add_trace(
            go.Scatter(
                x=trend["Order Date"],
                y=trend["Profit"],
                name="Profit",
                mode="lines+markers",
                line=dict(color="#2CA02C"),
            ),
            secondary_y=True,
        )
        fig_trend.update_yaxes(title_text="Sales (USD)", secondary_y=False)
        fig_trend.update_yaxes(title_text="Profit (USD)", secondary_y=True)
        fig_trend.update_layout(
            title=f"Tren Penjualan dan Profit ({granularity})",
            hovermode="x unified",
            legend_title_text="",
        )
        st.plotly_chart(fig_trend, width="stretch")
    else:
        metric_choice = st.radio("Metrik", ["Sales", "Profit"], horizontal=True)
        trend_grp = (
            df.groupby([pd.Grouper(key="Order Date", freq=freq), breakdown], as_index=False)[
                metric_choice
            ]
            .sum()
            .sort_values("Order Date")
        )
        fig_grp = px.line(
            trend_grp,
            x="Order Date",
            y=metric_choice,
            color=breakdown,
            markers=True,
            title=f"Tren {metric_choice} per {breakdown} ({granularity})",
        )
        fig_grp.update_layout(
            hovermode="x unified",
            yaxis_title="USD",
            xaxis_title="",
            legend_title_text=breakdown,
        )
        st.plotly_chart(fig_grp, width="stretch")

    # Ringkasan Penjualan & Profit per Wilayah dan Kategori
    col_cat, col_reg = st.columns(2)
    with col_cat:
        cat_df = (
            df.groupby("Category", as_index=False)[["Sales", "Profit"]]
            .sum()
            .sort_values("Profit", ascending=False)
        )
        fig_cat = px.bar(
            cat_df,
            x="Category",
            y=["Sales", "Profit"],
            barmode="group",
            title="Penjualan vs Profit per Kategori",
        )
        fig_cat.update_layout(yaxis_title="USD", xaxis_title="", legend_title_text="")
        st.plotly_chart(fig_cat, width="stretch")

    with col_reg:
        reg_df = (
            df.groupby("Region", as_index=False)[["Sales", "Profit"]]
            .sum()
            .sort_values("Profit", ascending=False)
        )
        fig_reg = px.bar(
            reg_df,
            x="Region",
            y=["Sales", "Profit"],
            barmode="group",
            title="Penjualan vs Profit per Wilayah",
        )
        fig_reg.update_layout(yaxis_title="USD", xaxis_title="", legend_title_text="")
        st.plotly_chart(fig_reg, width="stretch")

    # Tabel Pertumbuhan Tahunan (YoY)
    yoy_df = (
        df.groupby("Year", as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Year")
    )
    yoy_df["Margin (%)"] = np.where(
        yoy_df["Sales"] != 0, yoy_df["Profit"] / yoy_df["Sales"] * 100, 0.0
    )
    complete_years = {p.year for p in complete_periods("Y")}
    comparable = yoy_df["Year"].isin(complete_years) & (yoy_df["Year"] - 1).isin(complete_years) & yoy_df["Year"].diff().eq(1)
    for metric in ["Sales", "Profit"]:
        previous = yoy_df[metric].shift()
        yoy_df[f"{metric} YoY (%)"] = ((yoy_df[metric] - previous) / previous.abs().replace(0, np.nan) * 100).where(comparable)

    with st.expander("Lihat Ringkasan Pertumbuhan Tahunan (YoY)"):
        st.caption("Tanda – berarti periode tidak lengkap, tidak berurutan, atau nilai pembanding nol.")
        st.dataframe(
            yoy_df.style.format(
                {
                    "Sales": "${:,.2f}",
                    "Profit": "${:,.2f}",
                    "Margin (%)": "{:.1f}%",
                    "Sales YoY (%)": "{:+.1f}%",
                    "Profit YoY (%)": "{:+.1f}%",
                },
                na_rep="-",
            ),
            width="stretch",
            hide_index=True,
        )

# TAB 2: Profitabilitas Subkategori & Analisis Pareto
with tab2:
    sub_df = (
        df.groupby("Sub-Category", as_index=False)
        .agg(
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Avg_Discount=("Discount", "mean"),
            Orders=("Order ID", "nunique"),
        )
        .sort_values("Profit", ascending=True)
    )
    sub_df["Margin (%)"] = np.where(
        sub_df["Sales"] != 0, sub_df["Profit"] / sub_df["Sales"] * 100, 0.0
    )
    sub_df["Status"] = np.where(sub_df["Profit"] < 0, "Merugi", "Untung")

    fig_sub = px.bar(
        sub_df,
        x="Profit",
        y="Sub-Category",
        orientation="h",
        color="Status",
        color_discrete_map={"Merugi": "#E74C3C", "Untung": "#2E86C1"},
        hover_data={
            "Sales": ":$,.2f",
            "Margin (%)": ":.1f",
            "Avg_Discount": ":.1%",
            "Orders": ":,",
        },
        title="Profitabilitas per Subkategori Produk",
    )
    fig_sub.add_vline(x=0, line_dash="dash", line_color="gray")
    fig_sub.update_layout(xaxis_title="Profit (USD)", yaxis_title="", legend_title_text="Status")
    st.plotly_chart(fig_sub, width="stretch")

    # Analisis Pareto (Kontribusi Penjualan Kumulatif per Subkategori)
    pareto_df = (
        df.groupby("Sub-Category", as_index=False)["Sales"]
        .sum()
        .sort_values("Sales", ascending=False)
    )
    total_pareto_sales = pareto_df["Sales"].sum()
    pareto_df["CumPct"] = (
        pareto_df["Sales"].cumsum() / total_pareto_sales * 100
        if total_pareto_sales != 0
        else 0.0
    )

    fig_pareto = make_subplots(specs=[[{"secondary_y": True}]])
    fig_pareto.add_trace(
        go.Bar(
            x=pareto_df["Sub-Category"],
            y=pareto_df["Sales"],
            name="Total Sales",
            marker_color="#3498DB",
        ),
        secondary_y=False,
    )
    fig_pareto.add_trace(
        go.Scatter(
            x=pareto_df["Sub-Category"],
            y=pareto_df["CumPct"],
            name="Kumulatif (%)",
            mode="lines+markers",
            line=dict(color="#E67E22"),
        ),
        secondary_y=True,
    )
    fig_pareto.add_hline(y=80, line_dash="dot", line_color="red", secondary_y=True)
    fig_pareto.update_yaxes(title_text="Sales (USD)", secondary_y=False)
    fig_pareto.update_yaxes(
        title_text="Persentase Kumulatif (%)", range=[0, 105], secondary_y=True
    )
    fig_pareto.update_layout(
        title="Analisis Pareto Kontribusi Penjualan per Subkategori",
        hovermode="x unified",
        legend_title_text="",
    )
    st.plotly_chart(fig_pareto, width="stretch")

    loss_table = sub_df[sub_df["Profit"] < 0][
        ["Sub-Category", "Sales", "Profit", "Margin (%)", "Avg_Discount", "Orders"]
    ]
    if not loss_table.empty:
        st.subheader("Daftar Subkategori Merugi")
        st.dataframe(
            loss_table.style.format(
                {
                    "Sales": "${:,.2f}",
                    "Profit": "${:,.2f}",
                    "Margin (%)": "{:.1f}%",
                    "Avg_Discount": "{:.1%}",
                    "Orders": "{:,}",
                }
            ),
            width="stretch",
            hide_index=True,
        )

# TAB 3: Hubungan Diskon dengan Profit
with tab3:
    disc_df = df.copy()
    disc_df["Discount Bucket"] = pd.cut(
        disc_df["Discount"],
        bins=[-0.01, 0.0, 0.2, 0.4, 1.0],
        labels=["0% (Tanpa Diskon)", ">0–20%", ">20–40%", ">40%"],
    )
    bucket_summary = (
        disc_df.groupby("Discount Bucket", observed=False, as_index=False)
        .agg(
            Baris_Produk=("Profit", "count"),
            Avg_Profit=("Profit", "mean"),
            Total_Profit=("Profit", "sum"),
        )
    )

    fig_bucket = px.bar(
        bucket_summary,
        x="Discount Bucket",
        y="Avg_Profit",
        color="Avg_Profit",
        color_continuous_scale="RdYlGn",
        hover_data={"Baris_Produk": ":,", "Total_Profit": ":$,.2f"},
        title="Rata-rata Profit per Kelompok Tingkat Diskon",
        labels={"Avg_Profit": "Rata-rata Profit (USD)"},
    )
    fig_bucket.add_hline(y=0, line_dash="dash", line_color="gray")
    st.plotly_chart(fig_bucket, width="stretch")

    fig_scatter = px.scatter(
        df,
        x="Discount",
        y="Profit",
        color="Category",
        opacity=0.6,
        hover_data=["Sub-Category", "Sales", "Region"],
        title="Sebaran Diskon vs Profit per Baris Produk",
    )
    fig_scatter.add_hline(y=0, line_dash="dash", line_color="gray")
    fig_scatter.update_layout(xaxis_title="Diskon", yaxis_title="Profit (USD)")
    st.plotly_chart(fig_scatter, width="stretch")

# --- 4. Ringkasan Insight Otomatis (RQ 1) ---
loss_subs = sub_df.loc[sub_df["Profit"] < 0, "Sub-Category"].tolist()
top_sub_row = sub_df.iloc[-1]
corr_val = df["Discount"].corr(df["Profit"])
corr_text = f"{corr_val:.2f}" if pd.notna(corr_val) else "N/A"

st.subheader("Ringkasan Insight Modul 1")
st.markdown(
    f"- **Kontributor profit tertinggi:** `{top_sub_row['Sub-Category']}` "
    f"(${top_sub_row['Profit']:,.2f}, margin {top_sub_row['Margin (%)']:.1f}%).\n"
    f"- **Subkategori merugi:** "
    f"{', '.join(loss_subs) if loss_subs else 'Tidak ada pada kombinasi filter saat ini'}.\n"
    f"- **Korelasi diskon–profit:** `r = {corr_text}` "
    f"(margin keseluruhan `{profit_margin:.1f}%` dengan rata-rata diskon `{avg_discount:.1f}%`)."
)

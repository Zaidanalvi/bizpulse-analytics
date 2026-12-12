import plotly.express as px
import streamlit as st

from utils import data_notice, load_data, sidebar_filters

st.set_page_config(page_title="Sales & Product Profitability · BizPulse", layout="wide")
st.title("📈 Sales & Product Profitability")
data_notice()

df = sidebar_filters(load_data())

st.info("Halaman ini sedang dikembangkan · PIC: **Immanuel** · menjawab **RQ1**")
st.markdown("""**Yang akan ditampilkan di halaman ini:**

- [ ] KPI per periode dengan perbandingan MoM/YoY\n- [ ] Tren penjualan dan profit bulanan\n- [ ] Penjualan dan profit per kategori dan wilayah\n- [ ] Subkategori yang merugi\n- [ ] Hubungan tingkat diskon dengan profit\n- [ ] Analisis Pareto kontribusi pendapatan
""")

# contoh pola grafik, silakan diganti atau dikembangkan
st.subheader("Contoh: tren penjualan dan profit bulanan")
monthly = (
    df.set_index("Order Date")
    .resample("MS")[["Sales", "Profit"]]
    .sum()
    .reset_index()
)
fig = px.line(monthly, x="Order Date", y=["Sales", "Profit"], markers=True)
fig.update_layout(legend_title_text="", yaxis_title="USD", xaxis_title="")
st.plotly_chart(fig, width="stretch")

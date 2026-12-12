import streamlit as st

from utils import data_notice, load_data, sidebar_filters

st.set_page_config(page_title="Retensi Cohort · BizPulse", layout="wide")
st.title("🔁 Retensi Cohort")
data_notice()

df = sidebar_filters(load_data())

st.info("Halaman ini sedang dikembangkan · PIC: **Rafi** · menjawab **RQ3**")
st.markdown("""**Yang akan ditampilkan di halaman ini:**

- [ ] Heatmap retensi per kuartal pembelian pertama\n- [ ] Jumlah pelanggan di setiap cohort\n- [ ] Kurva retensi per segmen\n- [ ] Rekomendasi aksi per segmen
""")

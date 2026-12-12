import streamlit as st

from utils import data_notice, load_data, sidebar_filters

st.set_page_config(page_title="Prediksi Segmen Pelanggan Baru · BizPulse", layout="wide")
st.title("🎯 Prediksi Segmen Pelanggan Baru")
data_notice()

df = sidebar_filters(load_data())

st.info("Halaman ini sedang dikembangkan · PIC: **Zein & Alvi** · menjawab **RQ4**")
st.markdown("""**Yang akan ditampilkan di halaman ini:**

- [ ] Form input manual (Recency, Frequency, Monetary, Profit, Diskon)\n- [ ] Unggah CSV + templat CSV yang bisa diunduh\n- [ ] Validasi kolom dan tipe data\n- [ ] Prediksi segmen memakai pipeline di folder models/\n- [ ] Rekomendasi aksi untuk segmen hasil prediksi\n- [ ] Unduh hasil prediksi (CSV)
""")

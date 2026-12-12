import streamlit as st

from utils import data_notice, load_data, sidebar_filters

st.set_page_config(page_title="Segmentasi Pelanggan (RFM-PD) · BizPulse", layout="wide")
st.title("🧩 Segmentasi Pelanggan (RFM-PD)")
data_notice()

df = sidebar_filters(load_data())

st.info("Halaman ini sedang dikembangkan · PIC: **Alvi** · menjawab **RQ2**")
st.markdown("""**Yang akan ditampilkan di halaman ini:**

- [ ] Tabel pelanggan beserta segmennya (dari notebook 03)\n- [ ] Ringkasan jumlah pelanggan, omzet, dan profit per segmen\n- [ ] Snake plot karakteristik segmen\n- [ ] Komposisi segmen per tipe pelanggan dan wilayah\n- [ ] Tombol unduh hasil segmentasi (CSV)
""")

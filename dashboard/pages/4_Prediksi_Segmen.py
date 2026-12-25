import json
import joblib
import numpy as np
import pandas as pd
import streamlit as st
from utils import MODEL_DIR, ROOT, data_notice

st.set_page_config(page_title='Prediksi Segmen · BizPulse',layout='wide')
st.title('🎯 Prediksi Segmen Pelanggan Baru')
data_notice()
st.markdown('Identifikasi kelompok pelanggan dari riwayat transaksi menggunakan pipeline K-Means yang sudah dilatih.')
st.caption('Prediksi adalah penempatan ke klaster, bukan ramalan perilaku masa depan. Pelanggan tanpa riwayat transaksi belum dapat dinilai. Gunakan periode observasi yang sebanding dengan data pelatihan.')
@st.cache_resource
def load_pipeline():
    return joblib.load(MODEL_DIR / 'segmentation_pipeline.joblib')
try:
    info = json.loads((MODEL_DIR / 'segment_info.json').read_text(encoding='utf-8'))
    model = load_pipeline()
    features = info['fitur']
    reference = pd.read_csv(ROOT / 'data/clean/customer_segments.csv')
except Exception as exc:
    st.error(f'Model atau data gagal dimuat: {exc}')
    st.stop()

def predict(data):
    if data.empty:
        raise ValueError('CSV tidak berisi data.')
    missing = set(features)-set(data.columns)
    if missing:
        raise ValueError('Kolom wajib belum tersedia: '+', '.join(sorted(missing)))
    x = data[features].apply(pd.to_numeric,errors='coerce')
    invalid = ~np.isfinite(x).all(axis=1) | (x.Recency<0) | (x.Frequency<1) | (x.Monetary<=0) | (~x.AvgDiscount.between(0,1)) | (x.Frequency%1!=0) | (x.Recency%1!=0)
    if invalid.any():
        raise ValueError('Data tidak valid pada baris CSV: '+', '.join(map(str,np.flatnonzero(invalid.to_numpy())[:20]+2))+'. Gunakan angka valid, hari/pesanan bulat, omzet positif, diskon 0–1.')
    result = data.copy()
    result['Segmen'] = [info['nama_segmen'][str(int(k))] for k in model.predict(x)]
    result['Rekomendasi'] = result.Segmen.map(info['rekomendasi'])
    result['Di luar rentang data latih'] = ((x<reference[features].min()) | (x>reference[features].max())).any(axis=1)
    return result

def show_result(result, key):
    if result['Di luar rentang data latih'].any():
        st.warning('Sebagian nilai berada di luar rentang data historis. Interpretasikan hasil dengan hati-hati.')
    if len(result)==1:
        st.success('Segmen: '+result.Segmen.iloc[0])
        st.info(result.Rekomendasi.iloc[0])
    else:
        st.bar_chart(result.Segmen.value_counts())
    st.dataframe(result,hide_index=True,use_container_width=True)
    st.download_button('Unduh hasil prediksi (CSV)',result.to_csv(index=False).encode('utf-8-sig'),'hasil_prediksi.csv','text/csv',key=key)

manual,batch = st.tabs(['Input manual','Unggah CSV'])
with manual:
    with st.form('manual_prediction'):
        a,b = st.columns(2)
        r = a.number_input('Recency (hari sejak transaksi terakhir)',min_value=0,value=20,step=1)
        f = b.number_input('Frequency (jumlah pesanan unik)',min_value=1,value=9,step=1)
        m = a.number_input('Monetary (total pembelian, USD)',min_value=.01,value=7000.0)
        p = b.number_input('Profit (total keuntungan, USD)',value=1800.0)
        d = st.number_input('Rata-rata diskon (%)',min_value=0.0,max_value=100.0,value=5.0,step=1.0)
        submitted = st.form_submit_button('Prediksi segmen',type='primary')
    if submitted:
        try:
            st.session_state['manual_result'] = predict(pd.DataFrame([[r,f,m,p,d/100]],columns=features))
        except Exception as exc:
            st.session_state.pop('manual_result',None)
            st.error(f'Prediksi gagal: {exc}')
    if 'manual_result' in st.session_state:
        show_result(st.session_state['manual_result'],'download_manual')
with batch:
    st.write('Satu baris per pelanggan. AvgDiscount menggunakan desimal (0.20 = 20%). Customer ID opsional. Contoh pada templat adalah data ilustratif dari notebook 03.')
    template = pd.DataFrame([[20,9,7000,1800,.05],[300,3,1500,-400,.35]],columns=features)
    st.download_button('Unduh templat CSV',template.to_csv(index=False),'template_prediksi.csv','text/csv')
    uploaded = st.file_uploader('Pilih CSV',type=['csv'])
    if uploaded is not None:
        try:
            data = pd.read_csv(uploaded)
            st.dataframe(data.head(),hide_index=True)
            result = predict(data)
            show_result(result,'download_batch')
        except Exception as exc:
            st.error(f'CSV atau prediksi gagal: {exc}')

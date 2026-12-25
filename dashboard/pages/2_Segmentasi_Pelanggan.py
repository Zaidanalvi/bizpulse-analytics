import json
import pandas as pd
import plotly.express as px
import streamlit as st
from utils import ROOT, MODEL_DIR, data_notice, load_data, sidebar_filters

st.set_page_config(page_title='Segmentasi Pelanggan · BizPulse', layout='wide')
st.title('🧩 Segmentasi Pelanggan (RFM-PD)')
data_notice()
st.markdown('Kenali pelanggan berdasarkan aktivitas belanja, keuntungan, dan diskon.')
try:
    customers = pd.read_csv(ROOT / 'data/clean/customer_segments.csv')
    info = json.loads((MODEL_DIR / 'segment_info.json').read_text(encoding='utf-8'))
    df = sidebar_filters(load_data())
except Exception as exc:
    st.error(f'Data gagal dimuat: {exc}')
    st.stop()
features = info['fitur']
colors = {'Champions':'#27877D','Loyal Pemburu Diskon':'#537FA8','Potensial Hemat Diskon':'#D5A44E','Berisiko & Merugi':'#C66F65'}
st.caption('Filter transaksi memilih pelanggan yang pernah bertransaksi dalam cakupan tersebut. Profil RFM-PD, segmen, omzet dan profit tetap berdasarkan riwayat penuh 2014–2017, bukan dihitung ulang per filter.')
selected = st.multiselect('Segmen RFM-PD', sorted(customers.Segmen.unique()), default=sorted(customers.Segmen.unique()))
view = customers[customers['Customer ID'].isin(df['Customer ID']) & customers.Segmen.isin(selected)].copy()
if view.empty:
    st.warning('Tidak ada pelanggan untuk filter ini.')
    st.stop()
a,b,c,d = st.columns(4)
a.metric('Pelanggan', f'{len(view):,}')
b.metric('Segmen', view.Segmen.nunique())
c.metric('Total omzet', f'${view.Monetary.sum():,.2f}')
d.metric('Total profit', f'${view.Profit.sum():,.2f}')
summary = view.groupby('Segmen', as_index=False).agg(Pelanggan=('Customer ID','size'), Omzet=('Monetary','sum'), Profit=('Profit','sum'), Rata_diskon=('AvgDiscount','mean'), Pelanggan_rugi=('Profit',lambda s: (s<0).sum()))
summary['Margin (%)'] = 100*summary.Profit/summary.Omzet
summary['Diskon (%)'] = 100*summary.Rata_diskon
st.subheader('Distribusi dan profitabilitas')
a,b = st.columns(2)
a.plotly_chart(px.pie(summary, names='Segmen', values='Pelanggan', hole=.55, color='Segmen', color_discrete_map=colors), use_container_width=True)
b.plotly_chart(px.bar(summary, x='Segmen', y=['Omzet','Profit'], barmode='group', color_discrete_sequence=['#537FA8','#27877D'], labels={'value':'USD','variable':'Metrik'}), use_container_width=True)
st.dataframe(summary.drop(columns='Rata_diskon').round(2), hide_index=True, use_container_width=True)
st.subheader('Karakteristik setiap segmen')
z = (view[features]-customers[features].mean())/customers[features].std().replace(0,1)
z['Segmen'] = view.Segmen
snake = z.groupby('Segmen').mean().reset_index().melt(id_vars='Segmen',var_name='Variabel',value_name='Z-score')
fig = px.line(snake,x='Variabel',y='Z-score',color='Segmen',markers=True,color_discrete_map=colors)
fig.add_hline(y=0,line_dash='dash',line_color='gray')
st.plotly_chart(fig,use_container_width=True)
st.caption('Nilai di atas nol berarti lebih tinggi dari rata-rata seluruh pelanggan. Recency tinggi berarti lebih lama tidak berbelanja.')
a,b = st.columns(2)
for col, field, label in [(a,'Segment','Tipe pelanggan'),(b,'Region','Wilayah utama pelanggan')]:
    composition = view.groupby([field,'Segmen']).size().reset_index(name='Pelanggan')
    col.plotly_chart(px.bar(composition,x=field,y='Pelanggan',color='Segmen',title=label,color_discrete_map=colors),use_container_width=True)
with st.expander('Evaluasi model (notebook 03, seluruh pelanggan)'):
    st.dataframe(pd.DataFrame({'Metode':['RFM','RFM-PD'],'Silhouette':[.251,.208],'Davies-Bouldin':[1.180,1.426]}),hide_index=True)
    st.caption('Nilai tersimpan pada notebook 03 untuk k=4. Silhouette lebih tinggi dan DBI lebih rendah lebih baik. RFM dasar unggul pada kedua metrik; RFM-PD menambah konteks profit dan diskon untuk keputusan bisnis.')
st.subheader('Rekomendasi pemasaran')
for seg in summary.Segmen:
    with st.expander(seg):
        st.write(info['rekomendasi'][seg])
st.subheader('Detail pelanggan')
st.dataframe(view.round(4),hide_index=True,use_container_width=True)
st.download_button('Unduh hasil segmentasi (CSV)',view.to_csv(index=False).encode('utf-8-sig'),'customer_segments_filtered.csv','text/csv')

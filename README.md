# BizPulse Analytics

**Segmentasi Pelanggan Berbasis Profit dan Analisis Retensi Cohort pada Dasbor Interaktif Streamlit untuk Prioritas Keputusan Ritel**

Capstone Project Dicoding Bootcamp Batch 16 · Tema: *Business Performance & Customer Insights* · Grup **DB16-G004**

---

## Tentang Proyek

Banyak usaha ritel menilai pelanggan dari besarnya nilai belanja. Padahal, nilai belanja yang besar belum tentu menguntungkan: pelanggan yang hanya membeli saat diskon besar bisa menghasilkan profit kecil, bahkan merugi.

BizPulse Analytics membantu pemilik usaha dan manajer pemasaran ritel menjawab tiga pertanyaan:

1. Pelanggan mana yang benar-benar menguntungkan?
2. Kapan pelanggan mulai berhenti berbelanja?
3. Aksi apa yang tepat untuk setiap kelompok pelanggan?

Proyek ini mengembangkan segmentasi RFM dengan menambahkan variabel **Profit** dan **Diskon** (RFM-PD), lalu mengelompokkan pelanggan menggunakan **K-Means**.

### Research Question

| No | Pertanyaan | Notebook |
|----|------------|----------|
| RQ1 | Bagaimana tren penjualan dan profit per kategori dan wilayah selama 2014–2017, dan subkategori mana yang justru merugi? | `02_eda` |
| RQ2 | Apakah RFM-PD menghasilkan segmen yang lebih bermakna dibanding RFM dasar (Silhouette, Davies-Bouldin, profil profit)? | `03_segmentation` |
| RQ3 | Pada kuartal ke berapa retensi pelanggan turun paling tajam, dan segmen mana yang paling berisiko churn? | `04_cohort` |
| RQ4 | Bagaimana mengintegrasikan model K-Means ke dasbor agar pengguna dapat memprediksi segmen pelanggan baru? | `dashboard/` |

---

## Struktur Repositori

```
bizpulse-analytics/
├── data/
│   ├── raw/superstore_raw.csv      # data asli dari Kaggle, jangan diubah
│   └── clean/                      # hasil notebook 01, dipakai semua notebook lain
├── notebooks/
│   ├── 01_wrangling.ipynb          # gathering, assessing, cleaning
│   ├── 02_eda.ipynb                # EDA dan explanatory analysis (RQ1)
│   ├── 03_segmentation.ipynb       # feature engineering + K-Means (RQ2)
│   └── 04_cohort.ipynb             # retensi cohort + rekomendasi (RQ3)
├── dashboard/
│   ├── app.py                      # halaman utama Streamlit
│   ├── utils.py                    # fungsi bersama (load data, dll.)
│   └── pages/                      # satu file per modul
├── models/                         # pipeline .joblib hasil notebook 03
├── requirements.txt
└── README.md
```

---

## Pembagian Tugas

| Anggota | Bagian | File utama |
|---------|--------|------------|
| Zaidan Alvi Zulfan Pramudya (PM) | Wrangling, Segmentasi & ML | `01_wrangling`, `03_segmentation`, `models/` |
| Immanuel Alfredo Manahan | Sales & Product Profitability | `02_eda`, `dashboard/pages/1_*` |
| Rafi Geraldy Krisnugraha | Retensi & Cohort, Rekomendasi | `04_cohort`, `dashboard/pages/3_*` |
| Zein Fathurahman Ainul Abdullah | Integrasi Dasbor & Deploy | `dashboard/`, `requirements.txt` |

### Aturan Kerja

1. **Edit hanya file milik bagianmu.** Notebook `.ipynb` sangat mudah bentrok kalau diedit dua orang sekaligus.
2. **Selalu `git pull` sebelum `git push`.**
3. Jangan mengubah `data/raw/`. Semua notebook membaca dari `data/clean/`.
4. Tulis pesan commit yang jelas, misalnya `eda: tambah tren profit per wilayah`.
5. Laporan harian di grup pukul 21.00: sudah apa, besok apa, kendala apa.

> **Catatan akhir:** keempat notebook akan digabung menjadi satu notebook final sebelum pengumpulan Final Deliverable.

---

## Cara Menjalankan

```bash
git clone https://github.com/<username>/bizpulse-analytics.git
cd bizpulse-analytics
pip install -r requirements.txt

# jalankan notebook 01 dulu untuk membuat data/clean/superstore_clean.csv
streamlit run dashboard/app.py
```

Untuk deploy di Streamlit Community Cloud, isi **Main file path** dengan `dashboard/app.py`.

---

## Dataset

**Superstore Dataset** (Kaggle) — 9.994 baris transaksi ritel di Amerika Serikat periode 2014–2017, berisi data pesanan, pelanggan, tipe pelanggan (Consumer/Corporate/Home Office), wilayah, kategori produk, penjualan, kuantitas, diskon, dan profit.

- Sumber: https://www.kaggle.com/datasets/vivek468/superstore-dataset-final
- Nama file asli: `Sample - Superstore.csv` (encoding `latin1`)
- **Status: data contoh (sample dataset), bukan data perusahaan riil.** Hasil analisis bersifat ilustratif.

---

## Referensi

[1] C. Rungruang, P. Riyapan, A. Intarasit, K. Chuarkham, and J. Muangprathub, "RFM model customer segmentation based on hierarchical approach using FCA," *Expert Systems with Applications*, vol. 237, p. 121449, Mar. 2024, doi: 10.1016/j.eswa.2023.121449.

[2] T. Ho, S. Nguyen, H. Nguyen, N. Nguyen, D.-S. Man, and T.-G. Le, "An extended RFM model for customer behaviour and demographic analysis in retail industry," *Business Systems Research*, vol. 14, no. 1, pp. 26–53, 2023, doi: 10.2478/bsrj-2023-0002.

[3] R. Masoud and S. Basahel, "The effects of digital transformation on firm performance: The role of customer experience and IT innovation," *Digital*, vol. 3, no. 2, pp. 109–126, Apr. 2023, doi: 10.3390/digital3020008.

[4] Q.-R. Liu, J.-M. Liu, and Z.-P. He, "Digital transformation ambidexterity and business performance," *Journal of Enterprise Information Management*, vol. 36, no. 5, pp. 1402–1420, Aug. 2023, doi: 10.1108/JEIM-08-2022-0280.

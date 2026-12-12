from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
CLEAN_PATH = ROOT / "data" / "clean" / "superstore_clean.csv"
RAW_PATH = ROOT / "data" / "raw" / "superstore_raw.csv"
MODEL_DIR = ROOT / "models"


@st.cache_data
def load_data() -> pd.DataFrame:
    """Baca data bersih. Selama notebook 01 belum selesai, pakai data mentah dulu."""
    if CLEAN_PATH.exists():
        df = pd.read_csv(CLEAN_PATH)
    else:
        df = pd.read_csv(RAW_PATH, encoding="latin1")
    df["Order Date"] = pd.to_datetime(df["Order Date"])
    df["Ship Date"] = pd.to_datetime(df["Ship Date"])
    return df


def data_notice():
    if not CLEAN_PATH.exists():
        st.warning(
            "Data bersih belum tersedia, jadi dasbor sementara memakai data mentah. "
            "Jalankan notebook `01_wrangling` untuk membuat `data/clean/superstore_clean.csv`."
        )
    st.caption(
        "Sumber data: Superstore Dataset (Kaggle), transaksi ritel AS 2014–2017. "
        "Data contoh, bukan data perusahaan riil."
    )


def sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Filter global yang dipakai di beberapa halaman."""
    st.sidebar.header("Filter")
    min_d, max_d = df["Order Date"].min().date(), df["Order Date"].max().date()
    period = st.sidebar.date_input("Periode", (min_d, max_d), min_value=min_d, max_value=max_d)
    # saat user baru klik tanggal awal, nilainya masih satu tanggal
    start, end = period if len(period) == 2 else (min_d, max_d)
    regions = st.sidebar.multiselect("Wilayah", sorted(df["Region"].unique()), default=sorted(df["Region"].unique()))
    segments = st.sidebar.multiselect("Tipe pelanggan", sorted(df["Segment"].unique()), default=sorted(df["Segment"].unique()))
    categories = st.sidebar.multiselect("Kategori", sorted(df["Category"].unique()), default=sorted(df["Category"].unique()))

    mask = (
        df["Order Date"].dt.date.between(start, end)
        & df["Region"].isin(regions)
        & df["Segment"].isin(segments)
        & df["Category"].isin(categories)
    )
    return df[mask]

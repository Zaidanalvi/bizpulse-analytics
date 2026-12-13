from pathlib import Path
from typing import Iterable

import pandas as pd
import streamlit as st

# ROOT menunjuk ke folder utama repository, bukan folder dashboard.
ROOT = Path(__file__).resolve().parent.parent
CLEAN_PATH = ROOT / "data" / "clean" / "superstore_clean.csv"
# Nama alternatif ini didukung agar file hasil cleaning sebelumnya tetap terbaca.
CLEAN_PATH_ALTERNATIVE = ROOT / "data" / "clean" / "superstore_cleaned.csv"
RAW_PATH = ROOT / "data" / "raw" / "superstore_raw.csv"
MODEL_DIR = ROOT / "models"

REQUIRED_COLUMNS = {
    "Order ID",
    "Order Date",
    "Ship Date",
    "Customer ID",
    "Region",
    "Segment",
    "Category",
    "Sales",
    "Profit",
}


def _read_csv_safely(path: Path) -> pd.DataFrame:
    """Membaca CSV dengan encoding umum yang mungkin digunakan dataset."""
    encoding_errors = []
    for encoding in ("utf-8-sig", "cp1252", "latin1"):
        try:
            return pd.read_csv(path, encoding=encoding)
        except UnicodeDecodeError as exc:
            encoding_errors.append(f"{encoding}: {exc}")

    raise ValueError(
        "Encoding CSV tidak dapat dikenali. Detail: " + " | ".join(encoding_errors)
    )


def _parse_date_column(series: pd.Series) -> pd.Series:
    """Mendukung tanggal mentah MM/DD/YYYY dan tanggal bersih YYYY-MM-DD."""
    parsed = pd.to_datetime(series, format="%m/%d/%Y", errors="coerce")
    remaining = parsed.isna() & series.notna()
    if remaining.any():
        parsed.loc[remaining] = pd.to_datetime(
            series.loc[remaining], format="%Y-%m-%d", errors="coerce"
        )
    return parsed


def _find_data_path() -> Path:
    """Memilih dataset bersih jika tersedia, jika tidak memakai dataset mentah."""
    for candidate in (CLEAN_PATH, CLEAN_PATH_ALTERNATIVE, RAW_PATH):
        if candidate.exists():
            return candidate

    raise FileNotFoundError(
        "Dataset tidak ditemukan. Pastikan file tersedia di salah satu lokasi berikut: "
        "data/clean/superstore_clean.csv, "
        "data/clean/superstore_cleaned.csv, atau data/raw/superstore_raw.csv."
    )


@st.cache_data(show_spinner="Memuat dataset Superstore...")
def load_data() -> pd.DataFrame:
    """Memuat dataset, memvalidasi kolom, dan menyiapkan tipe data tanggal."""
    data_path = _find_data_path()
    df = _read_csv_safely(data_path)

    missing_columns = REQUIRED_COLUMNS.difference(df.columns)
    if missing_columns:
        missing_text = ", ".join(sorted(missing_columns))
        raise ValueError(f"Kolom wajib tidak ditemukan dalam dataset: {missing_text}")

    for column in ("Order Date", "Ship Date"):
        df[column] = _parse_date_column(df[column])
        if df[column].isna().any():
            invalid_count = int(df[column].isna().sum())
            raise ValueError(
                f"Terdapat {invalid_count} tanggal tidak valid pada kolom '{column}'."
            )

    # Kolom numerik utama dipastikan numerik agar agregasi KPI tidak gagal.
    for column in ("Sales", "Profit"):
        df[column] = pd.to_numeric(df[column], errors="coerce")
        if df[column].isna().any():
            raise ValueError(f"Kolom '{column}' memiliki nilai kosong atau non-numerik.")

    return df


def data_notice() -> None:
    """Menampilkan sumber data yang sedang digunakan pada dashboard."""
    if CLEAN_PATH.exists() or CLEAN_PATH_ALTERNATIVE.exists():
        st.success("Dashboard menggunakan dataset yang sudah dibersihkan.")
    else:
        st.warning(
            "Dataset bersih belum tersedia. Dashboard sementara menggunakan "
            "data mentah dari `data/raw/superstore_raw.csv`."
        )

    st.caption(
        "Sumber data: Superstore Dataset (Kaggle), transaksi ritel AS 2014–2017. "
        "Data ini merupakan dataset contoh, bukan data perusahaan riil."
    )


def _normalize_date_range(period, min_date, max_date):
    """Menormalkan keluaran st.date_input menjadi pasangan tanggal (awal, akhir)."""
    if isinstance(period, (tuple, list)):
        if len(period) == 2 and period[0] and period[1]:
            start, end = period
        elif len(period) == 1 and period[0]:
            start = end = period[0]
        else:
            start, end = min_date, max_date
    else:
        # Streamlit dapat mengembalikan satu objek date sebelum rentang lengkap dipilih.
        start = end = period if period else min_date

    if start > end:
        start, end = end, start
    return start, end


def sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Menerapkan filter tanggal, wilayah, segmen pelanggan, dan kategori."""
    if df.empty:
        return df.copy()

    st.sidebar.header("Filter")

    min_date = df["Order Date"].min().date()
    max_date = df["Order Date"].max().date()
    selected_period = st.sidebar.date_input(
        "Periode",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    start_date, end_date = _normalize_date_range(
        selected_period, min_date, max_date
    )

    filter_options = {
        "Region": "Wilayah",
        "Segment": "Tipe pelanggan",
        "Category": "Kategori",
    }
    selected_values = {}
    for column, label in filter_options.items():
        options = sorted(df[column].dropna().unique().tolist())
        selected_values[column] = st.sidebar.multiselect(
            label,
            options=options,
            default=options,
        )

    date_mask = df["Order Date"].dt.date.between(start_date, end_date)
    mask = date_mask
    for column, values in selected_values.items():
        mask &= df[column].isin(values)

    return df.loc[mask].copy()

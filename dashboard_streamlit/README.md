# Dashboard Penjualan Kedai Kopi UMKM

Dashboard interaktif (Streamlit + Plotly) untuk UAS Visualisasi Data.

## Isi folder

| File | Fungsi |
|---|---|
| `app.py` | Kode dashboard |
| `requirements.txt` | Daftar library yang dibutuhkan |
| `data/transactions_dashboard.csv.gz` | Data transaksi hasil preprocessing (dikompres) |
| `data/items_dashboard.csv.gz` | Data per item hasil preprocessing (dikompres) |

## Fitur

- 5 kartu KPI: total pendapatan, jumlah transaksi, transaksi per hari, rata-rata nilai transaksi, porsi transaksi 2 item
- Kotak Insight Utama yang dihitung ulang mengikuti filter
- Filter interaktif: outlet, rentang tanggal, kategori menu, pilihan satuan waktu (hari/minggu/bulan), ukuran (pendapatan/transaksi), outlet untuk heatmap, jumlah menu teratas
- 4 tab visualisasi: Tren Penjualan, Pola Waktu, Perbandingan Outlet, Menu & Varian
- Rekomendasi berbasis data

## Menjalankan di komputer sendiri

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy gratis ke Streamlit Community Cloud

1. Buat akun GitHub, lalu buat repository baru (misalnya `dashboard-kedai-kopi`), pilih **Public**.
2. Upload semua isi folder ini (termasuk folder `data/`) ke repository tersebut.
3. Buka https://share.streamlit.io dan masuk dengan akun GitHub.
4. Klik **Create app** → pilih repository, branch `main`, main file `app.py` → **Deploy**.
5. Tunggu beberapa menit sampai dashboard tampil, lalu salin link-nya untuk laporan dan presentasi.

## Sumber data

Engel, M. M., Gaol, F. L., Kurniawan, A., & Budiharto, W. (2026). *Anonymous Transactional Dataset* (Version 2) [Data set]. Mendeley Data. https://doi.org/10.17632/kcgf45y24m.2 — Lisensi CC BY 4.0

"""
Dashboard Penjualan UMKM F&B (Kedai Kopi) Indonesia
UAS Visualisasi Data — Tahap 5

Menjalankan di komputer sendiri:
    pip install -r requirements.txt
    streamlit run app.py
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ------------------------------------------------------------------
# Pengaturan halaman & konstanta
# ------------------------------------------------------------------
st.set_page_config(page_title='Dashboard Penjualan Kedai Kopi', page_icon='☕', layout='wide')

WARNA_OUTLET = {'SHOP001': '#1F4E79', 'SHOP002': '#E07B39', 'SHOP003': '#3A9D8F'}
URUTAN_HARI = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu']
AWAL_RAMADAN, IDUL_FITRI = pd.Timestamp('2025-03-01'), pd.Timestamp('2025-03-31')


def rupiah(x):
    return f'Rp{x:,.0f}'.replace(',', '.')


def rupiah_ringkas(x):
    if x >= 1e9:
        return f'Rp{x/1e9:,.2f} M'.replace('.', ',')
    if x >= 1e6:
        return f'Rp{x/1e6:,.1f} jt'.replace('.', ',')
    return rupiah(x)


def angka(x):
    return f'{x:,.0f}'.replace(',', '.')


RANGKAIAN_LEBARAN = pd.date_range('2025-03-28', '2025-04-07')
BLN = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']


def dampak_libur(data):
    """Selisih transaksi tiap hari libur dibanding rata-rata hari yang sama (±21 hari) yang bukan hari libur."""
    h = data.groupby('Date').agg(Transaksi=('ReceiptNumber', 'count'), HariLibur=('HariLibur', 'first'),
                                 JenisLibur=('JenisLibur', 'first'))
    h['NoHari'] = h.index.dayofweek
    biasa = h[(h['JenisLibur'] == 'Hari biasa') & ~h.index.isin(RANGKAIAN_LEBARAN)]
    libur = h[h['JenisLibur'] != 'Hari biasa'].copy()
    if libur.empty:
        return libur
    libur['Pembanding'] = [biasa[(abs((biasa.index - t).days) <= 21) & (biasa['NoHari'] == t.dayofweek)]
                           ['Transaksi'].mean() for t in libur.index]
    libur = libur.dropna(subset=['Pembanding'])
    libur['Selisih'] = libur['Transaksi'] / libur['Pembanding'] - 1
    libur['Periode'] = ['Januari–Mei' if t.month <= 5 else 'Juni–September' for t in libur.index]
    libur['Label'] = [f"{t.day:02d} {BLN[t.month - 1]} · {n}" for t, n in zip(libur.index, libur['HariLibur'])]
    return libur


# ------------------------------------------------------------------
# Memuat data (disimpan di cache agar tidak dibaca ulang setiap klik)
# ------------------------------------------------------------------
@st.cache_data
def muat_data():
    trx = pd.read_csv('data/transactions_dashboard.csv.gz', parse_dates=['Date', 'DateTime'])
    items = pd.read_csv('data/items_dashboard.csv.gz', parse_dates=['Date'])
    return trx, items


trx_all, items_all = muat_data()

# ------------------------------------------------------------------
# Sidebar: filter interaktif
# ------------------------------------------------------------------
st.sidebar.header('Filter Data')

outlet_dipilih = st.sidebar.multiselect(
    'Outlet', options=sorted(trx_all['Outlet'].unique()), default=sorted(trx_all['Outlet'].unique()))

tgl_min, tgl_max = trx_all['Date'].min().date(), trx_all['Date'].max().date()
rentang = st.sidebar.date_input('Rentang tanggal', value=(tgl_min, tgl_max),
                                min_value=tgl_min, max_value=tgl_max)

kategori_dipilih = st.sidebar.multiselect(
    'Kategori menu (untuk bagian Menu)', options=sorted(items_all['Category'].unique()),
    default=sorted(items_all['Category'].unique()))

st.sidebar.markdown('---')
st.sidebar.caption(
    'Sumber data: Engel, M. M., Gaol, F. L., Kurniawan, A., & Budiharto, W. (2026). '
    '*Anonymous Transactional Dataset* (Version 2). Mendeley Data. '
    'https://doi.org/10.17632/kcgf45y24m.2 (CC BY 4.0)')

# Validasi input filter
if not outlet_dipilih:
    st.warning('Pilih minimal satu outlet di sidebar.')
    st.stop()
if not isinstance(rentang, (list, tuple)) or len(rentang) != 2:
    st.info('Pilih tanggal awal dan tanggal akhir di sidebar.')
    st.stop()

awal, akhir = pd.Timestamp(rentang[0]), pd.Timestamp(rentang[1])
trx = trx_all[trx_all['Outlet'].isin(outlet_dipilih) & trx_all['Date'].between(awal, akhir)]
items = items_all[items_all['Outlet'].isin(outlet_dipilih) & items_all['Date'].between(awal, akhir)]
items_kat = items[items['Category'].isin(kategori_dipilih)]

if trx.empty:
    st.warning('Tidak ada transaksi untuk kombinasi filter ini.')
    st.stop()

trx_bayar = trx[trx['IsRedeem'] == 0]
jumlah_hari = trx['Date'].nunique()

# ------------------------------------------------------------------
# Judul & KPI
# ------------------------------------------------------------------
st.title('☕ Dashboard Penjualan Kedai Kopi UMKM')
st.caption(f"Periode {awal:%d %b %Y} – {akhir:%d %b %Y} · Outlet: {', '.join(outlet_dipilih)}")

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric('Total Pendapatan', rupiah_ringkas(trx['TotalAmount'].sum()),
          help=f"Nilai lengkap: {rupiah(trx['TotalAmount'].sum())} (M = miliar)")
k2.metric('Jumlah Transaksi', angka(len(trx)))
k3.metric('Transaksi per Hari', angka(len(trx) / jumlah_hari))
k4.metric('Rata-rata Nilai Transaksi', rupiah(trx_bayar['TotalAmount'].mean()) if len(trx_bayar) else '-',
          help='Tidak termasuk transaksi penukaran poin loyalitas (Rp0)')
k5.metric('Transaksi Berisi 2 Item', f"{(trx['TotalItem'] == 2).mean():.1%}".replace('.', ','))

# ------------------------------------------------------------------
# Insight utama (dihitung ulang mengikuti filter)
# ------------------------------------------------------------------
per_jam = trx.groupby('Jam').size()
per_outlet = trx.groupby('Outlet')['TotalAmount'].sum().sort_values(ascending=False)
per_kat = items.groupby('Category')['ItemRevenue'].sum().sort_values(ascending=False)
jam_ramai = per_jam.idxmax()

insight = [
    f"**Jam tersibuk** adalah pukul **{jam_ramai:02d}.00** ({angka(per_jam.max())} transaksi). "
    f"Transaksi pukul 17.00–22.00 mencapai **{trx['Jam'].between(17, 22).mean():.0%}** dari total.",
    f"**{per_outlet.index[0]}** menyumbang **{per_outlet.iloc[0] / per_outlet.sum():.0%}** pendapatan "
    f"pada filter ini.",
    f"Kategori **{per_kat.index[0]}** menjadi penyumbang pendapatan terbesar "
    f"(**{per_kat.iloc[0] / per_kat.sum():.0%}**), sedangkan Snacks hanya "
    f"**{per_kat.get('Snacks', 0) / per_kat.sum():.0%}**.",
]
harian_bln = trx.groupby(trx['Date'].dt.month).agg(n=('ReceiptNumber', 'count'), h=('Date', 'nunique'))
if {3, 4}.issubset(harian_bln.index):
    mar = harian_bln.loc[3, 'n'] / harian_bln.loc[3, 'h']
    apr = harian_bln.loc[4, 'n'] / harian_bln.loc[4, 'h']
    teks = f"Setelah Lebaran, transaksi per hari di April berubah **{apr / mar - 1:+.0%}** dibanding Maret"
    if len(outlet_dipilih) > 1:
        ob = (trx[trx['Date'].dt.month.isin([3, 4])]
                 .groupby(['Outlet', trx['Date'].dt.month])
                 .agg(n=('ReceiptNumber', 'count'), h=('Date', 'nunique')))
        ob = (ob['n'] / ob['h']).unstack()
        ubah = (ob[4] / ob[3] - 1).sort_values()
        teks += (f", dengan penurunan terbesar di **{ubah.index[0]} ({ubah.iloc[0]:+.0%})** "
                 f"dan terkecil di **{ubah.index[-1]} ({ubah.iloc[-1]:+.0%})**")
    insight.append(teks + '.')

libur_filter = dampak_libur(trx)
if not libur_filter.empty:
    per_periode = libur_filter.groupby('Periode')['Selisih'].mean()
    teks = ', '.join(f"**{p}** rata-rata **{v:+.0%}**" for p, v in per_periode.items())
    insight.append(f"Jumlah transaksi pada hari libur dibanding hari biasa: {teks}.")

with st.container(border=True):
    st.subheader('💡 Insight Utama')
    for teks in insight:
        st.markdown(f'- {teks}')

# ------------------------------------------------------------------
# Tab visualisasi
# ------------------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs(['📈 Tren Penjualan', '🕒 Pola Waktu', '🏪 Perbandingan Outlet', '🍵 Menu & Varian'])

# ---------------- Tab 1: Tren ----------------
with tab1:
    c1, c2 = st.columns(2)
    satuan = c1.radio('Tampilkan per', ['Hari', 'Minggu', 'Bulan'], index=1, horizontal=True)
    ukuran = c2.radio('Ukuran', ['Pendapatan', 'Jumlah transaksi'], horizontal=True)

    frek = {'Hari': 'D', 'Minggu': 'W-MON', 'Bulan': 'MS'}[satuan]
    tren = (trx.groupby(['Outlet', pd.Grouper(key='Date', freq=frek)])
               .agg(Pendapatan=('TotalAmount', 'sum'), **{'Jumlah transaksi': ('ReceiptNumber', 'count')},
                    JumlahHari=('Date', 'nunique'))
               .reset_index())
    if satuan == 'Minggu':
        # Minggu yang datanya tidak lengkap 7 hari (awal/akhir periode) dibuang agar tidak menyesatkan
        tren = tren[tren['JumlahHari'] == 7]
    fig = px.line(tren, x='Date', y=ukuran, color='Outlet', markers=satuan != 'Hari',
                  color_discrete_map=WARNA_OUTLET,
                  labels={'Date': 'Tanggal', 'Pendapatan': 'Pendapatan (Rp)'},
                  title=f'{ukuran} per {satuan.lower()} per outlet')
    if awal <= IDUL_FITRI and akhir >= AWAL_RAMADAN:
        fig.add_vrect(x0=AWAL_RAMADAN, x1=IDUL_FITRI - pd.Timedelta(days=1), fillcolor='#F2C94C',
                      opacity=0.2, line_width=0, annotation_text='Ramadan', annotation_position='top left')
    if satuan == 'Hari':
        for tgl in trx.loc[trx['JenisLibur'] != 'Hari biasa', 'Date'].unique():
            fig.add_vline(x=tgl, line_dash='dot', line_color='#C0392B', opacity=0.45)
    fig.update_layout(hovermode='x unified', template='plotly_white', height=450, legend_title='Outlet')
    st.plotly_chart(fig)
    catatan = ' Tampilan mingguan hanya memakai minggu yang datanya lengkap 7 hari.' if satuan == 'Minggu' else ''
    if satuan == 'Hari':
        catatan += ' Garis titik merah = hari libur nasional atau cuti bersama.'
    st.caption('Area kuning = bulan Ramadan (1–30 Maret 2025). Penurunan tajam terjadi mulai awal April, '
               'setelah Idul Fitri, lalu penjualan memuncak pada Juni–Juli.' + catatan)

    st.markdown('##### Dampak hari libur nasional dan cuti bersama')
    if libur_filter.empty:
        st.info('Tidak ada hari libur nasional atau cuti bersama dalam rentang tanggal yang dipilih.')
    else:
        d = libur_filter.sort_index()
        fig = px.bar(d, x='Selisih', y='Label', orientation='h', color='Periode',
                     color_discrete_map={'Januari–Mei': '#C0392B', 'Juni–September': '#2E8B57'},
                     hover_data={'Transaksi': True, 'Pembanding': ':.0f', 'Label': False},
                     labels={'Selisih': 'Selisih transaksi dibanding hari biasa', 'Label': ''},
                     title='Selisih jumlah transaksi pada hari libur dibanding hari biasa')
        fig.update_layout(xaxis_tickformat='+.0%', template='plotly_white', height=max(350, 24 * len(d) + 120),
                          yaxis=dict(autorange='reversed'), legend_title='Periode')
        st.plotly_chart(fig)
        st.caption('Pembanding = rata-rata transaksi pada hari yang sama dalam seminggu, maksimal 3 minggu '
                   'sebelum/sesudahnya, yang bukan hari libur. Tahun Baru dan Natal berada di luar rentang data.')

# ---------------- Tab 2: Pola waktu ----------------
with tab2:
    pilihan_hm = st.selectbox('Outlet untuk heatmap', ['Semua outlet terpilih'] + outlet_dipilih)
    data_hm = trx if pilihan_hm == 'Semua outlet terpilih' else trx[trx['Outlet'] == pilihan_hm]
    pivot = (data_hm.pivot_table(index='Hari', columns='Jam', values='ReceiptNumber', aggfunc='count')
                    .reindex(URUTAN_HARI).fillna(0))
    fig = px.imshow(pivot, text_auto=True, aspect='auto', color_continuous_scale='YlOrBr',
                    labels=dict(x='Jam (mulai pukul)', y='', color='Transaksi'),
                    title=f'Jumlah transaksi per hari dan jam — {pilihan_hm}')
    fig.update_layout(height=430, template='plotly_white')
    st.plotly_chart(fig)

    periode = (trx.groupby(['Outlet', 'PeriodeWaktu']).size().reset_index(name='Transaksi'))
    periode['Porsi'] = periode['Transaksi'] / periode.groupby('Outlet')['Transaksi'].transform('sum')
    fig = px.bar(periode, x='Outlet', y='Porsi', color='PeriodeWaktu', text_auto='.0%',
                 category_orders={'PeriodeWaktu': ['Pagi (07-10)', 'Siang (11-14)', 'Sore (15-17)', 'Malam (18-22)']},
                 color_discrete_sequence=['#F2C94C', '#F2994A', '#EB5757', '#2D3E50'],
                 title='Komposisi transaksi per periode waktu')
    fig.update_layout(yaxis_tickformat='.0%', template='plotly_white', height=400, legend_title='Periode')
    st.plotly_chart(fig)
    st.caption('Jam 17.00–22.00 adalah jam tersibuk di semua outlet. SHOP003 sepi di pagi hari dibanding outlet lain.')

# ---------------- Tab 3: Outlet ----------------
with tab3:
    ringkas = (trx.groupby('Outlet')
                  .agg(Pendapatan=('TotalAmount', 'sum'), Transaksi=('ReceiptNumber', 'count'),
                       Hari=('Date', 'nunique'))
                  .reset_index())
    ringkas['Transaksi per hari'] = ringkas['Transaksi'] / ringkas['Hari']
    ringkas['Rata-rata nilai transaksi'] = ringkas['Outlet'].map(trx_bayar.groupby('Outlet')['TotalAmount'].mean())

    c1, c2 = st.columns([3, 2])
    fig = px.bar(ringkas, x='Outlet', y='Pendapatan', color='Outlet', color_discrete_map=WARNA_OUTLET,
                 text=ringkas['Pendapatan'].map(rupiah), title='Total pendapatan per outlet')
    fig.update_layout(showlegend=False, template='plotly_white', height=420, yaxis_title='Pendapatan (Rp)')
    c1.plotly_chart(fig)

    fig = px.pie(ringkas, names='Outlet', values='Transaksi', hole=0.5, color='Outlet',
                 color_discrete_map=WARNA_OUTLET, title='Porsi jumlah transaksi')
    fig.update_layout(height=420)
    c2.plotly_chart(fig)

    harian = (trx.groupby(['Outlet', 'Date'])
                 .agg(Transaksi=('ReceiptNumber', 'count'), Pendapatan=('TotalAmount', 'sum'))
                 .reset_index())
    fig = px.scatter(harian, x='Transaksi', y='Pendapatan', color='Outlet', opacity=0.6,
                     color_discrete_map=WARNA_OUTLET, hover_data={'Date': '|%d %b %Y'},
                     labels={'Transaksi': 'Transaksi per hari', 'Pendapatan': 'Pendapatan per hari (Rp)'},
                     title='Transaksi harian vs pendapatan harian')
    fig.update_layout(template='plotly_white', height=430)
    st.plotly_chart(fig)

    tabel = ringkas[['Outlet', 'Pendapatan', 'Transaksi', 'Transaksi per hari', 'Rata-rata nilai transaksi']].copy()
    tabel['Pendapatan'] = tabel['Pendapatan'].map(rupiah)
    tabel['Rata-rata nilai transaksi'] = tabel['Rata-rata nilai transaksi'].map(rupiah)
    tabel['Transaksi'] = tabel['Transaksi'].map(angka)
    tabel['Transaksi per hari'] = tabel['Transaksi per hari'].map(angka)
    st.dataframe(tabel, hide_index=True)
    st.caption('Rata-rata nilai transaksi hampir sama di semua outlet, jadi perbedaan pendapatan '
               'ditentukan oleh jumlah pengunjung.')

# ---------------- Tab 4: Menu ----------------
with tab4:
    if items_kat.empty:
        st.info('Pilih minimal satu kategori menu di sidebar.')
    else:
        st.caption('Bagian ini mengikuti filter kategori menu di sidebar.')
        c1, c2 = st.columns(2)
        kat = items_kat.groupby('Category')['ItemRevenue'].sum().reset_index()
        fig = px.pie(kat, names='Category', values='ItemRevenue', hole=0.45,
                     color_discrete_sequence=px.colors.qualitative.Set2,
                     title='Porsi pendapatan per kategori')
        fig.update_layout(height=420)
        c1.plotly_chart(fig)

        top_n = c2.slider('Jumlah menu teratas', 5, 20, 10)
        menu = (items_kat.groupby(['ItemKey', 'Category'])['ItemRevenue'].sum()
                         .reset_index().nlargest(top_n, 'ItemRevenue'))
        fig = px.bar(menu.sort_values('ItemRevenue'), x='ItemRevenue', y='ItemKey', color='Category',
                     orientation='h', color_discrete_sequence=px.colors.qualitative.Set2,
                     labels={'ItemRevenue': 'Pendapatan (Rp)', 'ItemKey': ''},
                     title=f'{top_n} menu dengan pendapatan tertinggi')
        fig.update_layout(height=420, template='plotly_white')
        c2.plotly_chart(fig)

        c3, c4 = st.columns(2)
        varian = pd.concat([
            items_kat[items_kat['JenisBiji'] != 'Tidak ditentukan']
                .groupby('JenisBiji')['ItemRevenue'].sum().rename_axis('Pilihan').reset_index().assign(Jenis='Biji kopi'),
            items_kat[items_kat['Suhu'] != 'Tidak ditentukan']
                .groupby('Suhu')['ItemRevenue'].sum().rename_axis('Pilihan').reset_index().assign(Jenis='Suhu sajian'),
        ])
        if not varian.empty:
            varian['Porsi'] = varian['ItemRevenue'] / varian.groupby('Jenis')['ItemRevenue'].transform('sum')
            fig = px.bar(varian, x='Porsi', y='Jenis', color='Pilihan', orientation='h', text_auto='.0%',
                         color_discrete_sequence=['#6F4E37', '#C49A6C', '#D9534F', '#4A90C2'],
                         title='Porsi pendapatan berdasarkan varian')
            fig.update_layout(xaxis_tickformat='.0%', height=360, template='plotly_white', yaxis_title='')
            c3.plotly_chart(fig)

        fig = px.histogram(trx_bayar, x='TotalAmount', nbins=30, color_discrete_sequence=['#1F4E79'],
                           labels={'TotalAmount': 'Nilai transaksi (Rp)'},
                           title='Sebaran nilai transaksi berbayar')
        fig.update_layout(height=360, template='plotly_white', yaxis_title='Jumlah transaksi', bargap=0.05)
        c4.plotly_chart(fig)

        st.caption('Catatan: jumlah terjual per menu dalam dataset ini hampir seragam (kemungkinan efek '
                   'anonimisasi), sehingga peringkat menu sebaiknya dibaca sebagai gambaran umum.')

# ------------------------------------------------------------------
# Rekomendasi
# ------------------------------------------------------------------
with st.expander('📋 Rekomendasi berdasarkan analisis', expanded=False):
    st.markdown("""
1. **Atur shift mengikuti jam, bukan hari.** Tambah barista dan stok bahan pada pukul 17.00–22.00.
2. **Sesuaikan operasional hari libur dengan musimnya.** Kurangi stok dan jam kerja (terutama SHOP003) saat Lebaran dan libur panjang Januari–Mei, lalu siapkan promo saat pelanggan kembali; tambah stok dan tenaga saat hari libur dan libur sekolah Juni–September.
3. **Naikkan nilai belanja per transaksi.** Buat paket bundling minuman + snack dan lakukan *upselling* di kasir, karena sebagian besar pelanggan hanya membeli 1 item.
4. **Strategi per outlet.** Promo pagi khusus SHOP003 dan pemasaran lokal untuk menambah kunjungan SHOP002.
5. **Tonjolkan Menu Gedhe**, yang memberi pendapatan per menu tertinggi.
""")

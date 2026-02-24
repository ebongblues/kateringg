# Kateringg

Aplikasi web manajemen bisnis katering terpadu untuk membantu operasional end-to-end:
- Manajemen menu dan pricing
- Pengelolaan pesanan dan penjadwalan
- Produksi dapur dan persiapan
- Keuangan dan faktur
- Inventaris dan stok bahan
- Laporan dan analitik bisnis

## Menjalankan aplikasi

### 1. Install dependency
```bash
pip install -r requirements.txt
```

### 2. Jalankan server
```bash
python app.py
```

Aplikasi akan berjalan di:
- `http://localhost:5000`

## Modul yang tersedia

1. **Dashboard**: ringkasan KPI, pesanan terbaru, dan alert stok minimum.
2. **Menu & Pricing**: tambah menu, kategori, harga jual, dan HPP.
3. **Pesanan**: input order, penjadwalan event, status pesanan, auto-generate invoice.
4. **Produksi**: work order dapur dari pesanan aktif + estimasi biaya produksi.
5. **Keuangan**: pencatatan pembayaran invoice (DP/pelunasan) dan status lunas.
6. **Inventaris**: update stok bahan baku dan warning restok.
7. **Laporan**: omzet, COGS, margin, dan menu terlaris.

## Catatan teknis
- Database menggunakan SQLite (`kateringg.db`).
- Saat pertama kali dijalankan, aplikasi membuat tabel dan data awal otomatis.
- Cocok sebagai pondasi MVP sebelum dikembangkan ke arsitektur production (auth, RBAC, API, dan integrasi payment).

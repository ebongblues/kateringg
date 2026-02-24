from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
import html
import sqlite3

DB_FILE = "kateringg.db"


def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS menus (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            cost REAL NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            event_date TEXT NOT NULL,
            status TEXT NOT NULL,
            menu_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            notes TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(menu_id) REFERENCES menus(id)
        );

        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            paid_amount REAL NOT NULL DEFAULT 0,
            payment_status TEXT NOT NULL,
            issued_at TEXT NOT NULL,
            FOREIGN KEY(order_id) REFERENCES orders(id)
        );

        CREATE TABLE IF NOT EXISTS ingredients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            unit TEXT NOT NULL,
            stock REAL NOT NULL,
            min_stock REAL NOT NULL
        );
        """
    )

    if cur.execute("SELECT COUNT(*) FROM menus").fetchone()[0] == 0:
        now = datetime.now().isoformat()
        cur.executemany(
            "INSERT INTO menus(name, category, price, cost, active, created_at) VALUES(?,?,?,?,1,?)",
            [
                ("Nasi Box Ayam Bakar", "Paket", 35000, 22000, now),
                ("Nasi Box Rendang", "Paket", 40000, 26000, now),
                ("Snack Box Premium", "Add-on", 20000, 11000, now),
            ],
        )

    if cur.execute("SELECT COUNT(*) FROM ingredients").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO ingredients(name, unit, stock, min_stock) VALUES(?,?,?,?)",
            [("Beras", "kg", 80, 30), ("Ayam", "kg", 35, 15), ("Daging", "kg", 20, 10), ("Box Makanan", "pcs", 500, 200)],
        )

    conn.commit()
    conn.close()


def conn():
    c = sqlite3.connect(DB_FILE)
    c.row_factory = sqlite3.Row
    return c


def esc(s):
    return html.escape(str(s))


def layout(title, body):
    nav = """
    <nav>
      <a href='/dashboard'>Dashboard</a>
      <a href='/menus'>Menu & Pricing</a>
      <a href='/orders'>Pesanan</a>
      <a href='/production'>Produksi</a>
      <a href='/finance'>Keuangan</a>
      <a href='/inventory'>Inventaris</a>
      <a href='/reports'>Laporan</a>
    </nav>
    """
    style = """
    <style>
    body{font-family:Arial;margin:0;background:#f5f7fb;color:#1f2937}header{background:#0f766e;color:#fff;padding:12px 20px}
    nav{background:#134e4a;padding:8px 12px}nav a{color:#d1fae5;text-decoration:none;margin-right:8px}
    main{padding:16px 20px}.cards{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
    .card{background:#fff;border-radius:8px;padding:10px;box-shadow:0 1px 4px rgba(0,0,0,.08)}
    table{width:100%;background:#fff;border-collapse:collapse;margin:12px 0}th,td{padding:8px;border-bottom:1px solid #e2e8f0;text-align:left}
    form{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:8px}input,select,button{padding:8px}
    button{background:#0f766e;color:#fff;border:none}.warn{color:#b45309;font-weight:bold}
    </style>
    """
    return f"<!doctype html><html><head><title>{esc(title)}</title>{style}</head><body><header><h1>Kateringg</h1><p>Sistem Manajemen Bisnis Katering</p></header>{nav}<main>{body}</main></body></html>"


class Handler(BaseHTTPRequestHandler):
    def send_html(self, text, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(text.encode("utf-8"))

    def redirect(self, path):
        self.send_response(303)
        self.send_header("Location", path)
        self.end_headers()

    def parse_post(self):
        length = int(self.headers.get("Content-Length", 0))
        data = self.rfile.read(length).decode("utf-8")
        return {k: v[0] for k, v in parse_qs(data).items()}

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            self.redirect("/dashboard")
        elif path == "/dashboard":
            self.dashboard()
        elif path == "/menus":
            self.menus()
        elif path == "/orders":
            self.orders()
        elif path == "/production":
            self.production()
        elif path == "/finance":
            self.finance()
        elif path == "/inventory":
            self.inventory()
        elif path == "/reports":
            self.reports()
        else:
            self.send_html("Not found", 404)

    def do_POST(self):
        path = urlparse(self.path).path
        data = self.parse_post()
        c = conn()
        if path == "/menus":
            c.execute("INSERT INTO menus(name, category, price, cost, active, created_at) VALUES(?,?,?,?,1,?)", (data["name"], data["category"], float(data["price"]), float(data["cost"]), datetime.now().isoformat()))
            c.commit(); c.close(); self.redirect("/menus"); return
        if path == "/orders":
            menu = c.execute("SELECT * FROM menus WHERE id=?", (int(data["menu_id"]),)).fetchone()
            cur = c.execute("INSERT INTO orders(customer_name, event_date, status, menu_id, quantity, notes, created_at) VALUES(?,?,?,?,?,?,?)", (data["customer_name"], data["event_date"], data["status"], int(data["menu_id"]), int(data["quantity"]), data.get("notes", ""), datetime.now().isoformat()))
            c.execute("INSERT INTO invoices(order_id, amount, paid_amount, payment_status, issued_at) VALUES(?,?,?,?,?)", (cur.lastrowid, menu["price"] * int(data["quantity"]), 0, "Belum Lunas", datetime.now().isoformat()))
            c.commit(); c.close(); self.redirect("/orders"); return
        if path == "/finance":
            inv = c.execute("SELECT * FROM invoices WHERE id=?", (int(data["invoice_id"]),)).fetchone()
            paid = inv["paid_amount"] + float(data["payment"])
            status = "Lunas" if paid >= inv["amount"] else "Belum Lunas"
            c.execute("UPDATE invoices SET paid_amount=?, payment_status=? WHERE id=?", (paid, status, int(data["invoice_id"])))
            c.commit(); c.close(); self.redirect("/finance"); return
        if path == "/inventory":
            c.execute("UPDATE ingredients SET stock=stock+? WHERE id=?", (float(data["delta"]), int(data["ingredient_id"])))
            c.commit(); c.close(); self.redirect("/inventory"); return
        c.close(); self.send_html("Invalid", 400)

    def dashboard(self):
        c = conn()
        summary = {
            "menu": c.execute("SELECT COUNT(*) FROM menus WHERE active=1").fetchone()[0],
            "order": c.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
            "pending": c.execute("SELECT COUNT(*) FROM orders WHERE status!='Selesai'").fetchone()[0],
            "revenue": c.execute("SELECT COALESCE(SUM(amount),0) FROM invoices").fetchone()[0],
            "paid": c.execute("SELECT COALESCE(SUM(paid_amount),0) FROM invoices").fetchone()[0],
        }
        low = c.execute("SELECT * FROM ingredients WHERE stock<=min_stock").fetchall()
        latest = c.execute("SELECT o.*,m.name menu_name FROM orders o JOIN menus m ON m.id=o.menu_id ORDER BY o.id DESC LIMIT 8").fetchall()
        c.close()
        cards = "".join([f"<div class='card'><strong>{v if not isinstance(v,float) else 'Rp '+format(v,',.0f')}</strong><span>{k}</span></div>" for k, v in {"Menu Aktif":summary['menu'],"Total Pesanan":summary['order'],"Pesanan Berjalan":summary['pending'],"Nilai Invoice":summary['revenue'],"Pembayaran Masuk":summary['paid']}.items()])
        low_rows = "".join([f"<tr><td>{esc(r['name'])}</td><td>{r['stock']} {esc(r['unit'])}</td><td>{r['min_stock']} {esc(r['unit'])}</td></tr>" for r in low]) or "<tr><td colspan='3'>Tidak ada stok kritis.</td></tr>"
        order_rows = "".join([f"<tr><td>{esc(o['customer_name'])}</td><td>{o['event_date']}</td><td>{esc(o['menu_name'])}</td><td>{o['quantity']}</td><td>{esc(o['status'])}</td></tr>" for o in latest]) or "<tr><td colspan='5'>Belum ada pesanan.</td></tr>"
        body = f"<h2>Dashboard</h2><div class='cards'>{cards}</div><h3>Alert Stok Minimum</h3><table><tr><th>Bahan</th><th>Stok</th><th>Minimum</th></tr>{low_rows}</table><h3>Pesanan Terbaru</h3><table><tr><th>Pelanggan</th><th>Tanggal</th><th>Menu</th><th>Porsi</th><th>Status</th></tr>{order_rows}</table>"
        self.send_html(layout("Dashboard", body))

    def menus(self):
        c = conn(); menus = c.execute("SELECT * FROM menus ORDER BY id DESC").fetchall(); c.close()
        rows = "".join([f"<tr><td>{esc(m['name'])}</td><td>{esc(m['category'])}</td><td>Rp {m['price']:,.0f}</td><td>Rp {m['cost']:,.0f}</td><td>Rp {m['price']-m['cost']:,.0f}</td></tr>" for m in menus])
        body = f"<h2>Manajemen Menu & Pricing</h2><form method='post' action='/menus'><input name='name' placeholder='Nama menu' required><input name='category' placeholder='Kategori' required><input type='number' name='price' step='0.01' placeholder='Harga' required><input type='number' name='cost' step='0.01' placeholder='HPP' required><button>Tambah Menu</button></form><table><tr><th>Nama</th><th>Kategori</th><th>Harga</th><th>HPP</th><th>Margin</th></tr>{rows}</table>"
        self.send_html(layout("Menu", body))

    def orders(self):
        c = conn(); menus = c.execute("SELECT * FROM menus WHERE active=1").fetchall(); rows = c.execute("SELECT o.*,m.name menu_name,i.amount,i.payment_status FROM orders o JOIN menus m ON m.id=o.menu_id LEFT JOIN invoices i ON i.order_id=o.id ORDER BY o.id DESC").fetchall(); c.close()
        opts = "".join([f"<option value='{m['id']}'>{esc(m['name'])}</option>" for m in menus])
        trs = "".join([f"<tr><td>{esc(r['customer_name'])}</td><td>{r['event_date']}</td><td>{esc(r['menu_name'])}</td><td>{r['quantity']}</td><td>{esc(r['status'])}</td><td>Rp {(r['amount'] or 0):,.0f}</td><td>{esc(r['payment_status'] or '-')}</td></tr>" for r in rows])
        body = f"<h2>Pengelolaan Pesanan & Penjadwalan</h2><form method='post' action='/orders'><input name='customer_name' placeholder='Nama pelanggan' required><input type='date' name='event_date' required><select name='menu_id' required><option value=''>Pilih menu</option>{opts}</select><input type='number' name='quantity' min='1' placeholder='Porsi' required><select name='status'><option>Dikonfirmasi</option><option>Diproses</option><option>Siap Kirim</option><option>Selesai</option></select><input name='notes' placeholder='Catatan'><button>Tambah Pesanan</button></form><table><tr><th>Pelanggan</th><th>Tanggal</th><th>Menu</th><th>Porsi</th><th>Status</th><th>Nilai</th><th>Pembayaran</th></tr>{trs}</table>"
        self.send_html(layout("Pesanan", body))

    def production(self):
        c = conn(); rows = c.execute("SELECT event_date,m.name menu_name,SUM(o.quantity) total_porsi,SUM(o.quantity*m.cost) estimasi_biaya FROM orders o JOIN menus m ON m.id=o.menu_id WHERE o.status IN ('Dikonfirmasi','Diproses','Siap Kirim') GROUP BY event_date,m.name ORDER BY event_date").fetchall(); c.close()
        trs = "".join([f"<tr><td>{r['event_date']}</td><td>{esc(r['menu_name'])}</td><td>{r['total_porsi']}</td><td>Rp {r['estimasi_biaya']:,.0f}</td></tr>" for r in rows]) or "<tr><td colspan='4'>Belum ada rencana produksi.</td></tr>"
        self.send_html(layout("Produksi", f"<h2>Produksi Dapur & Persiapan</h2><table><tr><th>Tanggal</th><th>Menu</th><th>Total Porsi</th><th>Estimasi Biaya</th></tr>{trs}</table>"))

    def finance(self):
        c = conn(); inv = c.execute("SELECT i.*,o.customer_name FROM invoices i JOIN orders o ON o.id=i.order_id ORDER BY i.id DESC").fetchall(); c.close()
        opts = "".join([f"<option value='{r['id']}'>#{r['id']} - {esc(r['customer_name'])} (Rp {r['amount']:,.0f})</option>" for r in inv])
        trs = "".join([f"<tr><td>#{r['id']}</td><td>{esc(r['customer_name'])}</td><td>Rp {r['amount']:,.0f}</td><td>Rp {r['paid_amount']:,.0f}</td><td>Rp {r['amount']-r['paid_amount']:,.0f}</td><td>{esc(r['payment_status'])}</td></tr>" for r in inv])
        self.send_html(layout("Keuangan", f"<h2>Keuangan & Faktur</h2><form method='post' action='/finance'><select name='invoice_id' required><option value=''>Pilih invoice</option>{opts}</select><input type='number' step='0.01' name='payment' placeholder='Nominal pembayaran' required><button>Catat Pembayaran</button></form><table><tr><th>Invoice</th><th>Pelanggan</th><th>Nilai</th><th>Terbayar</th><th>Sisa</th><th>Status</th></tr>{trs}</table>"))

    def inventory(self):
        c = conn(); items = c.execute("SELECT * FROM ingredients ORDER BY name").fetchall(); c.close()
        opts = "".join([f"<option value='{r['id']}'>{esc(r['name'])} (stok: {r['stock']} {esc(r['unit'])})</option>" for r in items])
        trs = "".join([f"<tr><td>{esc(r['name'])}</td><td>{r['stock']} {esc(r['unit'])}</td><td>{r['min_stock']} {esc(r['unit'])}</td><td>{'<span class=warn>Perlu Restok</span>' if r['stock']<=r['min_stock'] else 'Aman'}</td></tr>" for r in items])
        self.send_html(layout("Inventaris", f"<h2>Inventaris & Stok Bahan</h2><form method='post' action='/inventory'><select name='ingredient_id' required><option value=''>Pilih bahan</option>{opts}</select><input type='number' step='0.01' name='delta' placeholder='Perubahan stok (+/-)' required><button>Update Stok</button></form><table><tr><th>Bahan</th><th>Stok</th><th>Min</th><th>Status</th></tr>{trs}</table>"))

    def reports(self):
        c = conn(); t = c.execute("SELECT COALESCE(SUM(i.amount),0) omzet,COALESCE(SUM(m.cost*o.quantity),0) cogs,COALESCE(SUM(i.amount),0)-COALESCE(SUM(m.cost*o.quantity),0) margin FROM invoices i JOIN orders o ON o.id=i.order_id JOIN menus m ON m.id=o.menu_id").fetchone(); top = c.execute("SELECT m.name,SUM(o.quantity) total_porsi,SUM(i.amount) total_pendapatan FROM orders o JOIN menus m ON m.id=o.menu_id JOIN invoices i ON i.order_id=o.id GROUP BY m.name ORDER BY total_porsi DESC LIMIT 5").fetchall(); c.close()
        trs = "".join([f"<tr><td>{esc(r['name'])}</td><td>{r['total_porsi']}</td><td>Rp {r['total_pendapatan']:,.0f}</td></tr>" for r in top]) or "<tr><td colspan='3'>Belum ada data penjualan.</td></tr>"
        body = f"<h2>Laporan & Analitik Bisnis</h2><div class='cards'><div class='card'><strong>Rp {t['omzet']:,.0f}</strong><span>Omzet</span></div><div class='card'><strong>Rp {t['cogs']:,.0f}</strong><span>COGS</span></div><div class='card'><strong>Rp {t['margin']:,.0f}</strong><span>Margin</span></div></div><table><tr><th>Menu</th><th>Total Porsi</th><th>Total Pendapatan</th></tr>{trs}</table>"
        self.send_html(layout("Laporan", body))


if __name__ == "__main__":
    init_db()
    server = HTTPServer(("0.0.0.0", 5000), Handler)
    print("Server running at http://localhost:5000")
    server.serve_forever()

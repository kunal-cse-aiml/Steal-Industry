from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    render_template_string,
    request,
)
from flask_cors import CORS  # type: ignore
from flask_sqlalchemy import SQLAlchemy  # type: ignore
from datetime import datetime
import json

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'sher-bahadur-steel-gold-2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///sbsteel.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
CORS(app)

# Built-in admin page so `/admin` never 500s.
ADMIN_HTML = """
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Admin Dashboard</title>
    <style>
      body { font-family: system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif; margin: 24px; }
      .grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin: 16px 0 24px; }
      .card { border: 1px solid #e5e7eb; border-radius: 12px; padding: 14px; background: #fff; }
      .muted { color: #6b7280; font-size: 12px; }
      table { width: 100%; border-collapse: collapse; }
      th, td { border-bottom: 1px solid #f1f5f9; padding: 10px 8px; text-align: left; }
      th { background: #f8fafc; font-size: 12px; color: #334155; }
      .pill { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 12px; background: #eef2ff; }
    </style>
  </head>
  <body>
    <h1>Admin Dashboard</h1>
    <div class="muted">Live stats from backend API</div>

    <div class="grid">
      <div class="card"><div class="muted">Total Orders</div><div id="totalOrders" style="font-size:28px;font-weight:700;">-</div></div>
      <div class="card"><div class="muted">Total Products</div><div id="totalProducts" style="font-size:28px;font-weight:700;">-</div></div>
      <div class="card"><div class="muted">Pending Orders</div><div id="pendingOrders" style="font-size:28px;font-weight:700;">-</div></div>
    </div>

    <h2 style="margin:0 0 10px;">Recent Orders</h2>
    <div class="card">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Customer</th>
            <th>Phone</th>
            <th>Total</th>
            <th>Status</th>
            <th>Created</th>
          </tr>
        </thead>
        <tbody id="ordersBody">
          <tr><td colspan="6" class="muted">Loading…</td></tr>
        </tbody>
      </table>
    </div>

    <script>
      async function load() {
        const stats = await fetch("/api/admin/stats").then(r => r.json());
        document.getElementById("totalOrders").textContent = stats.totalOrders ?? "-";
        document.getElementById("totalProducts").textContent = stats.totalProducts ?? "-";
        document.getElementById("pendingOrders").textContent = stats.pendingOrders ?? "-";

        const orders = await fetch("/api/admin/orders").then(r => r.json());
        const tbody = document.getElementById("ordersBody");
        tbody.innerHTML = "";
        if (!Array.isArray(orders) || orders.length === 0) {
          tbody.innerHTML = '<tr><td colspan="6" class="muted">No orders yet.</td></tr>';
          return;
        }
        for (const o of orders) {
          const tr = document.createElement("tr");
          tr.innerHTML = `
            <td>${o.id ?? ""}</td>
            <td>${o.customer_name ?? ""}</td>
            <td>${o.customer_phone ?? ""}</td>
            <td>${o.total_amount ?? ""}</td>
            <td><span class="pill">${o.status ?? ""}</span></td>
            <td>${o.created_at ?? ""}</td>
          `;
          tbody.appendChild(tr);
        }
      }
      load().catch(() => {
        const tbody = document.getElementById("ordersBody");
        tbody.innerHTML = '<tr><td colspan="6" class="muted">Failed to load admin data.</td></tr>';
      });
    </script>
  </body>
</html>
"""

# Database
db = SQLAlchemy(app)

# Models
class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50), unique=True, nullable=False)
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(200))
    description = db.Column(db.Text)
    category = db.Column(db.String(20), default='galvanized')
    stock = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100))
    customer_email = db.Column(db.String(100))
    customer_phone = db.Column(db.String(20))
    items = db.Column(db.Text)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    subject = db.Column(db.String(100))
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Create tables
with app.app_context():
    db.create_all()
    
    # Seed sample products (runs once)
    if Product.query.count() == 0:
        products = [
            Product(name="Galvanized Steel Pipe 1\"", type="gpipe1", price=450, category="galvanized"),
            Product(name="Seamless Steel Pipe 2\"", type="sspipe2", price=780, category="seamless"),
            Product(name="Welded Steel Pipe 3\"", type="wpipe3", price=320, category="welded"),
            Product(name="GI Pipe Heavy 4\"", type="gipipe4", price=580, category="galvanized"),
            Product(name="MS Pipe 6\"", type="mspipe6", price=920, category="welded"),
        ]
        for p in products:
            db.session.add(p)
        db.session.commit()
        print("✅ Sample products added!")

# ========== API ROUTES ==========
@app.route('/api/products')
def get_products():
    products = Product.query.all()
    return jsonify([{
        'id': p.id, 'name': p.name, 'type': p.type, 
        'price': p.price, 'image': p.image or '/static/images/pipe.jpg'
    } for p in products])

@app.route('/api/orders', methods=['POST'])
def create_order():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({'success': False, 'message': 'Invalid JSON payload'}), 400
    order = Order(
        customer_name=data.get('customerName', 'Guest'),
        customer_email=data.get('customerEmail', ''),
        customer_phone=data.get('customerPhone', ''),
        items=json.dumps(data.get('items', [])),
        total_amount=float(data.get('totalAmount', 0)),
        status='pending'
    )
    db.session.add(order)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Order created!', 'orderId': order.id})

@app.route('/api/contact', methods=['POST'])
def submit_contact():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({'success': False, 'message': 'Invalid JSON payload'}), 400
    if not data.get('name') or not data.get('email') or not data.get('message'):
        return jsonify({'success': False, 'message': 'name, email, and message are required'}), 400
    contact = Contact(
        name=data['name'], email=data['email'],
        phone=data.get('phone', ''), subject=data.get('subject', ''),
        message=data['message']
    )
    db.session.add(contact)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Message sent!'})

@app.route('/api/admin/stats')
def admin_stats():
    return jsonify({
        'totalOrders': Order.query.count(),
        'totalProducts': Product.query.count(),
        'pendingOrders': Order.query.filter_by(status='pending').count()
    })

@app.route('/api/admin/orders')
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).limit(20).all()
    return jsonify([{
        'id': o.id, 'customer_name': o.customer_name, 
        'customer_phone': o.customer_phone,
        'total_amount': float(o.total_amount),
        'status': o.status,
        'created_at': o.created_at.strftime('%d/%m/%Y %H:%M')
    } for o in orders])

# ========== ADMIN DASHBOARD ==========
@app.route('/admin')
def admin_dashboard():
    return render_template_string(ADMIN_HTML) # type: ignore

# ========== FRONTEND PAGES ==========
@app.route('/')
@app.route('/index.html')
def home():
    return render_template("home.html")  # type: ignore

@app.route('/admin.html')
def admin_page():
    return redirect('/admin') # type: ignore

if __name__ == '__main__':
    print("🚀 Sher Bahadur Steel Backend Starting...")
    print("🌐 Frontend: http://localhost:5000")
    print("👨‍💼 Admin:   http://localhost:5000/admin")
    app.run(debug=True, port=5000)

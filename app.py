import os
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = 'medicine-finder-key-777'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///medicine_finder.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False) # 'customer', 'pharmacist', 'admin'
    pharmacy_id = db.Column(db.Integer, db.ForeignKey('pharmacy.id'), nullable=True)

class Pharmacy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    address = db.Column(db.String(200), nullable=False)
    contact = db.Column(db.String(20), nullable=False)
    lat = db.Column(db.Float, nullable=False)
    lng = db.Column(db.Float, nullable=False)
    inventories = db.relationship('Inventory', backref='pharmacy', lazy=True)

class Medicine(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    generic = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    inventories = db.relationship('Inventory', backref='medicine', lazy=True)

class Inventory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pharmacy_id = db.Column(db.Integer, db.ForeignKey('pharmacy.id'), nullable=False)
    medicine_id = db.Column(db.Integer, db.ForeignKey('medicine.id'), nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    price = db.Column(db.Float, nullable=False, default=0.0)

class AlertRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_email = db.Column(db.String(120), nullable=False)
    medicine_name = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending') # 'pending', 'notified'

# Seed Demo Data
def seed_data():
    if Pharmacy.query.first() is None:
        p1 = Pharmacy(name="Campus Wellness Rx", address="Student Union Building, Floor 1", contact="555-0199", lat=40.7128, lng=-74.0060)
        p2 = Pharmacy(name="Metro Care Pharmacy", address="456 University Avenue", contact="555-0144", lat=40.7150, lng=-74.0090)
        p3 = Pharmacy(name="Downtown Community Health", address="789 Broadway St", contact="555-0182", lat=40.7110, lng=-74.0030)
        
        db.session.add_all([p1, p2, p3])
        db.session.commit()

        m1 = Medicine(name="Paracetamol", generic="Acetaminophen", category="Analgesic")
        m2 = Medicine(name="Ibuprofen", generic="Advil / Motrin", category="Anti-inflammatory")
        m3 = Medicine(name="Amoxicillin", generic="Amoxil", category="Antibiotic")
        m4 = Medicine(name="Metformin", generic="Glucophage", category="Antidiabetic")
        m5 = Medicine(name="Atorvastatin", generic="Lipitor", category="Cardiovascular")

        db.session.add_all([m1, m2, m3, m4, m5])
        db.session.commit()

        # Seed inventories
        db.session.add_all([
            Inventory(pharmacy_id=p1.id, medicine_id=m1.id, stock=50, price=4.99),
            Inventory(pharmacy_id=p1.id, medicine_id=m2.id, stock=0, price=6.50),  # Out of stock for alert demo
            Inventory(pharmacy_id=p1.id, medicine_id=m3.id, stock=15, price=12.99),
            Inventory(pharmacy_id=p2.id, medicine_id=m1.id, stock=20, price=5.25),
            Inventory(pharmacy_id=p2.id, medicine_id=m2.id, stock=35, price=5.99),
            Inventory(pharmacy_id=p2.id, medicine_id=m4.id, stock=40, price=18.50),
            Inventory(pharmacy_id=p3.id, medicine_id=m1.id, stock=10, price=4.50),
            Inventory(pharmacy_id=p3.id, medicine_id=m3.id, stock=0, price=14.00),   # Out of stock
            Inventory(pharmacy_id=p3.id, medicine_id=m5.id, stock=25, price=22.00)
        ])
        
        # Seed Pharmacist Account
        pw_hash = generate_password_hash("pharmacist123")
        user = User(username="campus_pharmacist", password_hash=pw_hash, role="pharmacist", pharmacy_id=p1.id)
        db.session.add(user)
        db.session.commit()

# Routes
@app.route('/')
def index():
    medicines = Medicine.query.all()
    return render_template('index.html', medicines=medicines)

@app.route('/search', methods=['GET'])
def search_medicine():
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({'error': 'Empty search query.'}), 400

    meds = Medicine.query.filter(
        (Medicine.name.like(f'%{query}%')) | (Medicine.generic.like(f'%{query}%'))
    ).all()

    results = []
    # User simulated coordinates (representing campus center)
    user_lat, user_lng = 40.7128, -74.0060

    for med in meds:
        pharmacy_stocks = []
        for inv in med.inventories:
            # Simple Euclidean distance representation (scaled to miles/km)
            dist = round(100.0 * ((inv.pharmacy.lat - user_lat)**2 + (inv.pharmacy.lng - user_lng)**2)**0.5, 2)
            pharmacy_stocks.append({
                'pharmacy_name': inv.pharmacy.name,
                'address': inv.pharmacy.address,
                'contact': inv.pharmacy.contact,
                'stock': inv.stock,
                'price': inv.price,
                'distance_km': dist
            })
        
        results.append({
            'medicine_id': med.id,
            'name': med.name,
            'generic': med.generic,
            'category': med.category,
            'stocks': pharmacy_stocks
        })

    return jsonify({'results': results})

# Availability Alert registration
@app.route('/alert', methods=['POST'])
def register_alert():
    email = request.form.get('email', '').strip()
    med_name = request.form.get('medicine_name', '').strip()

    if not email or not med_name:
        return jsonify({'error': 'Missing email or medicine name.'}), 400

    alert = AlertRequest(user_email=email, medicine_name=med_name, status='pending')
    db.session.add(alert)
    db.session.commit()

    return jsonify({'success': True})

# Pharmacist Auth & Dashboard
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['role'] = user.role
            session['pharmacy_id'] = user.pharmacy_id
            return redirect(url_for('pharmacist_dashboard'))
        return render_template('login.html', error="Invalid username or password credentials.")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
def pharmacist_dashboard():
    if 'user_id' not in session or session['role'] != 'pharmacist':
        return redirect(url_for('login'))

    pharmacy = Pharmacy.query.get(session['pharmacy_id'])
    
    # Get all medicines to allow adding new stock
    all_meds = Medicine.query.all()
    
    # Get pharmacist inventory
    inventory = Inventory.query.filter_by(pharmacy_id=pharmacy.id).all()
    
    # Get pending alerts matching out of stock medicines
    pending_alerts = AlertRequest.query.filter_by(status='pending').all()

    return render_template('dashboard.html', pharmacy=pharmacy, inventory=inventory, all_meds=all_meds, alerts=pending_alerts)

@app.route('/inventory/update', methods=['POST'])
def update_inventory():
    if 'user_id' not in session or session['role'] != 'pharmacist':
        return jsonify({'error': 'Unauthorized.'}), 403

    try:
        inv_id = int(request.form.get('inventory_id', 0))
        new_stock = int(request.form.get('stock', 0))
        new_price = float(request.form.get('price', 0.0))
    except ValueError:
        return jsonify({'error': 'Invalid numeric entries.'}), 400

    inv = Inventory.query.get(inv_id)
    if not inv or inv.pharmacy_id != session['pharmacy_id']:
        return jsonify({'error': 'Unauthorized inventory access.'}), 403

    old_stock = inv.stock
    inv.stock = new_stock
    inv.price = new_price
    db.session.commit()

    # Trigger alerts if restocked (transitioning from 0 to > 0)
    notifications_sent = 0
    if old_stock == 0 and new_stock > 0:
        matching_alerts = AlertRequest.query.filter_by(medicine_name=inv.medicine.name, status='pending').all()
        for alert in matching_alerts:
            alert.status = 'notified'
            notifications_sent += 1
        db.session.commit()

    return jsonify({
        'success': True,
        'notifications_sent': notifications_sent
    })

@app.route('/inventory/add', methods=['POST'])
def add_inventory():
    if 'user_id' not in session or session['role'] != 'pharmacist':
        return jsonify({'error': 'Unauthorized.'}), 403

    try:
        med_id = int(request.form.get('medicine_id', 0))
        stock = int(request.form.get('stock', 0))
        price = float(request.form.get('price', 0.0))
    except ValueError:
        return jsonify({'error': 'Invalid parameters.'}), 400

    pharmacy_id = session['pharmacy_id']
    
    # Check if inventory record already exists
    existing = Inventory.query.filter_by(pharmacy_id=pharmacy_id, medicine_id=med_id).first()
    if existing:
        existing.stock = stock
        existing.price = price
    else:
        new_inv = Inventory(pharmacy_id=pharmacy_id, medicine_id=med_id, stock=stock, price=price)
        db.session.add(new_inv)
    
    db.session.commit()
    return redirect(url_for('pharmacist_dashboard'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_data()
    app.run(debug=True, port=5021)

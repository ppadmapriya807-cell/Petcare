# ============================================
# app.py - Main Flask Application
# Pet Care & Lost Pet Management System
# ============================================

from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import pymysql
import os
from datetime import datetime
from functools import wraps

# ============================================
# APP CONFIGURATION
# ============================================
app = Flask(__name__)
app.secret_key = 'petcare_secret_key_2024_change_in_production'

UPLOAD_FOLDER = os.path.join('static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB max upload

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ============================================
# DATABASE CONNECTION
# ============================================
def get_db():
    """Create and return a database connection."""
    return pymysql.connect(
        host='localhost',
        user='root',            # Change to your MySQL username
        password='1210',        # Change to your MySQL password
        database='petcare_db',
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )

# ============================================
# HELPER FUNCTIONS
# ============================================
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_image(file):
    """Save uploaded image and return filename."""
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
        filename = timestamp + filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        return filename
    return None

# ============================================
# DECORATORS
# ============================================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in.', 'warning')
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

# ============================================
# ROUTES - AUTHENTICATION
# ============================================

@app.route('/')
def home():
    """Landing page with stats and recent pets."""
    db = get_db()
    cur = db.cursor()

    cur.execute("SELECT COUNT(*) as count FROM lost_pets WHERE status='lost'")
    lost_count = cur.fetchone()['count']

    cur.execute("SELECT COUNT(*) as count FROM found_pets WHERE status='found'")
    found_count = cur.fetchone()['count']

    cur.execute("SELECT COUNT(*) as count FROM users WHERE role='user'")
    user_count = cur.fetchone()['count']

    cur.execute("SELECT COUNT(*) as count FROM lost_pets WHERE status='reunited'")
    reunited_count = cur.fetchone()['count']

    cur.execute("SELECT * FROM lost_pets ORDER BY created_at DESC LIMIT 3")
    recent_lost = cur.fetchall()

    cur.execute("SELECT * FROM found_pets ORDER BY created_at DESC LIMIT 3")
    recent_found = cur.fetchall()

    db.close()
    return render_template('home.html',
                           lost_count=lost_count,
                           found_count=found_count,
                           user_count=user_count,
                           reunited_count=reunited_count,
                           recent_lost=recent_lost,
                           recent_found=recent_found)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('home'))
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        phone = request.form.get('phone', '').strip()

        if not name or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('register.html')

        hashed_password = generate_password_hash(password)

        try:
            db = get_db()
            cur = db.cursor()
            cur.execute(
                "INSERT INTO users (name, email, password, phone) VALUES (%s, %s, %s, %s)",
                (name, email, hashed_password, phone)
            )
            db.close()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except pymysql.err.IntegrityError:
            flash('Email already registered.', 'danger')
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('home'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Email and password required.', 'danger')
            return render_template('login.html')

        try:
            db = get_db()
            cur = db.cursor()
            cur.execute("SELECT * FROM users WHERE email = %s", (email,))
            user = cur.fetchone()
            db.close()

            if user and check_password_hash(user['password'], password):
                session['user_id'] = user['id']
                session['user_name'] = user['name']
                session['role'] = user['role']
                flash(f"Welcome back, {user['name']}!", 'success')
                if user['role'] == 'admin':
                    return redirect(url_for('admin_dashboard'))
                return redirect(url_for('home'))
            else:
                flash('Invalid email or password.', 'danger')
        except Exception as e:
            flash(f'Login error: {str(e)}', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

# ============================================
# ROUTES - LOST PETS
# ============================================

@app.route('/lost-pets')
def lost_pets():
    search = request.args.get('search', '').strip()
    pet_type = request.args.get('type', '').strip()

    db = get_db()
    cur = db.cursor()

    query = "SELECT lp.*, u.name as reporter_name FROM lost_pets lp JOIN users u ON lp.user_id = u.id WHERE lp.status = 'lost'"
    params = []

    if search:
        query += " AND (lp.pet_name LIKE %s OR lp.location LIKE %s OR lp.color LIKE %s OR lp.breed LIKE %s)"
        params.extend([f'%{search}%'] * 4)

    if pet_type:
        query += " AND lp.pet_type = %s"
        params.append(pet_type)

    query += " ORDER BY lp.created_at DESC"
    cur.execute(query, params)
    pets = cur.fetchall()
    db.close()

    return render_template('lost_pets.html', pets=pets, search=search, pet_type=pet_type)

@app.route('/lost-pets/add', methods=['GET', 'POST'])
@login_required
def add_lost_pet():
    if request.method == 'POST':
        pet_name = request.form.get('pet_name', '').strip()
        pet_type = request.form.get('pet_type', '').strip()
        breed = request.form.get('breed', '').strip()
        color = request.form.get('color', '').strip()
        location = request.form.get('location', '').strip()
        contact = request.form.get('contact', '').strip()
        description = request.form.get('description', '').strip()
        date_lost = request.form.get('date_lost', '')

        if not all([pet_name, pet_type, color, location, contact, date_lost]):
            flash('Please fill all required fields.', 'danger')
            return render_template('add_lost_pet.html')

        image_filename = None
        if 'image' in request.files:
            image_filename = save_image(request.files['image'])

        try:
            db = get_db()
            cur = db.cursor()
            cur.execute(
                """INSERT INTO lost_pets (user_id, pet_name, pet_type, breed, color, location, contact, description, image, date_lost)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (session['user_id'], pet_name, pet_type, breed, color, location, contact, description, image_filename, date_lost)
            )
            db.close()
            flash('Lost pet report submitted! We hope you find your pet soon.', 'success')
            return redirect(url_for('lost_pets'))
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')

    return render_template('add_lost_pet.html')

@app.route('/lost-pets/<int:pet_id>')
def lost_pet_detail(pet_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("""SELECT lp.*, u.name as reporter_name, u.email as reporter_email
                   FROM lost_pets lp JOIN users u ON lp.user_id = u.id
                   WHERE lp.id = %s""", (pet_id,))
    pet = cur.fetchone()
    db.close()
    if not pet:
        flash('Pet not found.', 'danger')
        return redirect(url_for('lost_pets'))
    return render_template('pet_detail.html', pet=pet, pet_type='lost')

# ============================================
# ROUTES - FOUND PETS
# ============================================

@app.route('/found-pets')
def found_pets():
    search = request.args.get('search', '').strip()
    pet_type = request.args.get('type', '').strip()

    db = get_db()
    cur = db.cursor()

    query = "SELECT fp.*, u.name as reporter_name FROM found_pets fp JOIN users u ON fp.user_id = u.id WHERE fp.status = 'found'"
    params = []

    if search:
        query += " AND (fp.pet_name LIKE %s OR fp.location LIKE %s OR fp.color LIKE %s OR fp.breed LIKE %s)"
        params.extend([f'%{search}%'] * 4)

    if pet_type:
        query += " AND fp.pet_type = %s"
        params.append(pet_type)

    query += " ORDER BY fp.created_at DESC"
    cur.execute(query, params)
    pets = cur.fetchall()
    db.close()

    return render_template('found_pets.html', pets=pets, search=search, pet_type=pet_type)

@app.route('/found-pets/add', methods=['GET', 'POST'])
@login_required
def add_found_pet():
    if request.method == 'POST':
        pet_name = request.form.get('pet_name', 'Unknown').strip()
        pet_type = request.form.get('pet_type', '').strip()
        breed = request.form.get('breed', '').strip()
        color = request.form.get('color', '').strip()
        location = request.form.get('location', '').strip()
        contact = request.form.get('contact', '').strip()
        description = request.form.get('description', '').strip()
        date_found = request.form.get('date_found', '')

        if not all([pet_type, color, location, contact, date_found]):
            flash('Please fill all required fields.', 'danger')
            return render_template('add_found_pet.html')

        image_filename = None
        if 'image' in request.files:
            image_filename = save_image(request.files['image'])

        try:
            db = get_db()
            cur = db.cursor()
            cur.execute(
                """INSERT INTO found_pets (user_id, pet_name, pet_type, breed, color, location, contact, description, image, date_found)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (session['user_id'], pet_name, pet_type, breed, color, location, contact, description, image_filename, date_found)
            )
            db.close()
            flash('Found pet report submitted! Thank you for helping.', 'success')
            return redirect(url_for('found_pets'))
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')

    return render_template('add_found_pet.html')

@app.route('/found-pets/<int:pet_id>')
def found_pet_detail(pet_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("""SELECT fp.*, u.name as reporter_name, u.email as reporter_email
                   FROM found_pets fp JOIN users u ON fp.user_id = u.id
                   WHERE fp.id = %s""", (pet_id,))
    pet = cur.fetchone()
    db.close()
    if not pet:
        flash('Pet not found.', 'danger')
        return redirect(url_for('found_pets'))
    return render_template('pet_detail.html', pet=pet, pet_type='found')

@app.route('/adopt/<int:pet_id>', methods=['POST'])
@login_required
def adopt_pet(pet_id):
    message = request.form.get('message', '').strip()
    try:
        db = get_db()
        cur = db.cursor()
        cur.execute("SELECT * FROM adoption_requests WHERE user_id=%s AND found_pet_id=%s", (session['user_id'], pet_id))
        existing = cur.fetchone()
        if existing:
            flash('You already submitted an adoption request for this pet.', 'warning')
        else:
            cur.execute(
                "INSERT INTO adoption_requests (user_id, found_pet_id, message) VALUES (%s, %s, %s)",
                (session['user_id'], pet_id, message)
            )
            flash('Adoption request submitted! We will contact you soon.', 'success')
        db.close()
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('found_pet_detail', pet_id=pet_id))

# ============================================
# ROUTES - APPOINTMENTS
# ============================================

@app.route('/appointments')
@login_required
def appointments():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM appointments WHERE user_id = %s ORDER BY appointment_date DESC", (session['user_id'],))
    appts = cur.fetchall()
    db.close()
    return render_template('appointments.html', appointments=appts)

@app.route('/appointments/book', methods=['GET', 'POST'])
@login_required
def book_appointment():
    if request.method == 'POST':
        owner_name = request.form.get('owner_name', '').strip()
        pet_name = request.form.get('pet_name', '').strip()
        pet_type = request.form.get('pet_type', '').strip()
        doctor = request.form.get('doctor', '').strip()
        appt_date = request.form.get('appointment_date', '')
        appt_time = request.form.get('appointment_time', '')
        reason = request.form.get('reason', '').strip()

        if not all([owner_name, pet_name, pet_type, doctor, appt_date, appt_time]):
            flash('Please fill all required fields.', 'danger')
            return render_template('book_appointment.html')

        try:
            db = get_db()
            cur = db.cursor()
            cur.execute(
                """INSERT INTO appointments (user_id, owner_name, pet_name, pet_type, doctor, appointment_date, appointment_time, reason)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                (session['user_id'], owner_name, pet_name, pet_type, doctor, appt_date, appt_time, reason)
            )
            db.close()
            flash('Appointment booked successfully!', 'success')
            return redirect(url_for('appointments'))
        except Exception as e:
            flash(f'Error: {str(e)}', 'danger')

    return render_template('book_appointment.html')

@app.route('/appointments/cancel/<int:appt_id>')
@login_required
def cancel_appointment(appt_id):
    try:
        db = get_db()
        cur = db.cursor()
        cur.execute("UPDATE appointments SET status='cancelled' WHERE id=%s AND user_id=%s", (appt_id, session['user_id']))
        db.close()
        flash('Appointment cancelled.', 'info')
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('appointments'))

# ============================================
# ROUTES - ADMIN DASHBOARD
# ============================================

@app.route('/admin')
@admin_required
def admin_dashboard():
    db = get_db()
    cur = db.cursor()

    cur.execute("SELECT COUNT(*) as count FROM users WHERE role='user'")
    user_count = cur.fetchone()['count']

    cur.execute("SELECT COUNT(*) as count FROM lost_pets")
    lost_count = cur.fetchone()['count']

    cur.execute("SELECT COUNT(*) as count FROM found_pets")
    found_count = cur.fetchone()['count']

    cur.execute("SELECT COUNT(*) as count FROM appointments")
    appt_count = cur.fetchone()['count']

    cur.execute("SELECT COUNT(*) as count FROM adoption_requests WHERE status='pending'")
    pending_adoptions = cur.fetchone()['count']

    cur.execute("SELECT * FROM users WHERE role='user' ORDER BY created_at DESC LIMIT 10")
    recent_users = cur.fetchall()

    cur.execute("""SELECT ar.*, u.name as user_name, u.email as user_email,
                   fp.pet_name, fp.pet_type, fp.location
                   FROM adoption_requests ar
                   JOIN users u ON ar.user_id = u.id
                   JOIN found_pets fp ON ar.found_pet_id = fp.id
                   ORDER BY ar.created_at DESC LIMIT 10""")
    adoption_requests = cur.fetchall()

    cur.execute("SELECT * FROM appointments ORDER BY created_at DESC LIMIT 10")
    recent_appointments = cur.fetchall()

    db.close()
    return render_template('admin_dashboard.html',
                           user_count=user_count,
                           lost_count=lost_count,
                           found_count=found_count,
                           appt_count=appt_count,
                           pending_adoptions=pending_adoptions,
                           recent_users=recent_users,
                           adoption_requests=adoption_requests,
                           recent_appointments=recent_appointments)

@app.route('/admin/users')
@admin_required
def admin_users():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM users ORDER BY created_at DESC")
    users = cur.fetchall()
    db.close()
    return render_template('admin_users.html', users=users)

@app.route('/admin/adoption/<int:req_id>/<action>')
@admin_required
def handle_adoption(req_id, action):
    if action not in ['approve', 'reject']:
        flash('Invalid action.', 'danger')
        return redirect(url_for('admin_dashboard'))
    status = 'approved' if action == 'approve' else 'rejected'
    try:
        db = get_db()
        cur = db.cursor()
        cur.execute("UPDATE adoption_requests SET status=%s WHERE id=%s", (status, req_id))
        if status == 'approved':
            cur.execute("SELECT found_pet_id FROM adoption_requests WHERE id=%s", (req_id,))
            row = cur.fetchone()
            if row:
                cur.execute("UPDATE found_pets SET status='adopted' WHERE id=%s", (row['found_pet_id'],))
        db.close()
        flash(f'Adoption request {status}.', 'success')
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/appointments')
@admin_required
def admin_appointments():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT a.*, u.name as user_name FROM appointments a JOIN users u ON a.user_id = u.id ORDER BY a.created_at DESC")
    appointments = cur.fetchall()
    db.close()
    return render_template('admin_appointments.html', appointments=appointments)

@app.route('/admin/appointment/<int:appt_id>/<action>')
@admin_required
def handle_appointment(appt_id, action):
    if action not in ['confirm', 'cancel', 'complete']:
        flash('Invalid action.', 'danger')
        return redirect(url_for('admin_appointments'))
    status_map = {'confirm': 'confirmed', 'cancel': 'cancelled', 'complete': 'completed'}
    try:
        db = get_db()
        cur = db.cursor()
        cur.execute("UPDATE appointments SET status=%s WHERE id=%s", (status_map[action], appt_id))
        db.close()
        flash(f'Appointment {status_map[action]}.', 'success')
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('admin_appointments'))

@app.route('/admin/create', methods=['GET', 'POST'])
def create_admin():
    """One-time route to create admin - disable after first use!"""
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT COUNT(*) as count FROM users WHERE role='admin'")
    count = cur.fetchone()['count']
    if count > 0:
        db.close()
        flash('Admin already exists.', 'warning')
        return redirect(url_for('login'))

    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        hashed = generate_password_hash(password)
        cur.execute("INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, 'admin')", (name, email, hashed))
        db.close()
        flash('Admin account created!', 'success')
        return redirect(url_for('login'))
    db.close()
    return render_template('create_admin.html')

# ============================================
# USER DASHBOARD / PROFILE
# ============================================
            

# ============================================
# ERROR HANDLERS
# ============================================

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404

# =====
@app.route('/dashboard')
@login_required
def user_dashboard():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM lost_pets WHERE user_id=%s ORDER BY created_at DESC", (session['user_id'],))
    my_lost = cur.fetchall()
    cur.execute("SELECT * FROM found_pets WHERE user_id=%s ORDER BY created_at DESC", (session['user_id'],))
    my_found = cur.fetchall()
   
    cur.execute("SELECT * FROM appointments WHERE user_id=%s ORDER BY created_at DESC", (session['user_id'],))
    my_appts = cur.fetchall()

# ✅ FIX ADDED HERE
    for appt in my_appts:
        if appt['appointment_time']:
            total_seconds = appt['appointment_time'].seconds
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60

            from datetime import time
            t = time(hours, minutes)
            appt['formatted_time'] = t.strftime('%I:%M %p')
    else:
        appt['formatted_time'] = '-'
    cur.execute("""SELECT ar.*, fp.pet_name, fp.pet_type FROM adoption_requests ar
                   JOIN found_pets fp ON ar.found_pet_id = fp.id
                   WHERE ar.user_id=%s ORDER BY ar.created_at DESC""", (session['user_id'],))
    my_adoptions = cur.fetchall()
    db.close()
    return render_template('user_dashboard.html',
                           my_lost=my_lost,
                           my_found=my_found,
                           my_appts=my_appts,
                           my_adoptions=my_adoptions
    )
@app.errorhandler(413)
def too_large(e):
    flash('File too large. Maximum size is 5MB.', 'danger')
    return redirect(request.url)
# RUN APP
# ============================================
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

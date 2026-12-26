import re
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from modules.db import get_db

auth_bp = Blueprint('auth', __name__)

NAME_REGEX = re.compile(r'^[A-Za-z\s]{2,50}$')
EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$')
PHONE_REGEX = re.compile(r'^[6-9][0-9]{9}$')
ADDRESS_REGEX = re.compile(r'^(?=.*[A-Za-z])[A-Za-z0-9\s,.\-/#]{10,200}$')

def redirect_by_role(role):
    mapping = {
        'patient': 'patient.dashboard',
        'pharmacy': 'pharmacy.dashboard',
        'blood_bank': 'blood_bank.dashboard',
        'hospital': 'hospital.dashboard',
        'admin': 'admin.dashboard'
    }
    return redirect(url_for(mapping.get(role, 'index')))

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        phone = request.form.get('phone', '').strip()
        role = request.form.get('role', 'patient')
        city = request.form.get('city', 'Bengaluru').strip()
        address = request.form.get('address', '').strip()
        org_name = request.form.get('org_name', '').strip() or full_name
        license_no = request.form.get('license_no', '').strip() or 'PENDING-VERIFY'

        if not full_name or not email or not password or role not in ('patient', 'pharmacy', 'blood_bank', 'hospital'):
            flash('Please fill in all required fields.', 'danger')
            return render_template('register.html')

        if not NAME_REGEX.match(full_name):
            flash('Invalid name: use only letters and spaces (2–50 characters).', 'danger')
            return render_template('register.html')

        if not EMAIL_REGEX.match(email):
            flash('Invalid email: please enter a valid email address (e.g. name@gmail.com).', 'danger')
            return render_template('register.html')

        if not PHONE_REGEX.match(phone):
            flash('Invalid phone number: enter a valid 10-digit mobile number starting with 6, 7, 8, or 9.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Invalid password: must be at least 6 characters long.', 'danger')
            return render_template('register.html')

        if not ADDRESS_REGEX.match(address):
            flash('Invalid address: please enter a complete address (at least 10 characters).', 'danger')
            return render_template('register.html')

        pw_hash = generate_password_hash(password)
        is_approved = 1 if role == 'patient' else 0

        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM users WHERE email=%s", (email,))
                if cur.fetchone():
                    flash('An account with this email already exists.', 'warning')
                    return render_template('register.html')

                cur.execute(
                    """INSERT INTO users (full_name, email, password_hash, phone, role, city, address, is_approved)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (full_name, email, pw_hash, phone, role, city, address, is_approved)
                )
                user_id = cur.lastrowid

                if role == 'pharmacy':
                    cur.execute(
                        "INSERT INTO pharmacies (user_id, pharmacy_name, license_no, city, address, phone) VALUES (%s,%s,%s,%s,%s,%s)",
                        (user_id, org_name, license_no, city, address, phone)
                    )
                elif role == 'blood_bank':
                    cur.execute(
                        "INSERT INTO blood_banks (user_id, blood_bank_name, license_no, city, address, phone) VALUES (%s,%s,%s,%s,%s,%s)",
                        (user_id, org_name, license_no, city, address, phone)
                    )
                elif role == 'hospital':
                    cur.execute(
                        "INSERT INTO hospitals (user_id, hospital_name, registration_no, emergency_contact, city, address) VALUES (%s,%s,%s,%s,%s,%s)",
                        (user_id, org_name, license_no, phone, city, address)
                    )
            conn.commit()
            if is_approved:
                flash('Registration successful! Please log in.', 'success')
            else:
                flash('Registration submitted! An admin will approve your provider account shortly.', 'info')
            return redirect(url_for('auth.login'))
        except Exception as e:
            conn.rollback()
            flash(f'Registration failed: {e}', 'danger')
        finally:
            conn.close()
    return render_template('register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not EMAIL_REGEX.match(email):
            flash('Invalid email format.', 'danger')
            return render_template('login.html')

        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM users WHERE email=%s", (email,))
                user = cur.fetchone()
        finally:
            conn.close()

        if not user or not check_password_hash(user['password_hash'], password):
            flash('Invalid email or password.', 'danger')
            return render_template('login.html')
        if not user['is_active']:
            flash('Your account has been deactivated by admin.', 'danger')
            return render_template('login.html')
        if not user['is_approved']:
            flash('Your provider account is pending admin approval.', 'warning')
            return render_template('login.html')

        session['user_id'] = user['id']
        session['full_name'] = user['full_name']
        session['role'] = user['role']
        session['city'] = user['city']
        flash(f"Welcome back, {user['full_name']}!", 'success')
        return redirect_by_role(user['role'])
    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))
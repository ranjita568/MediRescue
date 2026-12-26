from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from modules.db import get_db, login_required, role_required, create_notification, generate_code
import os
from werkzeug.utils import secure_filename
from flask import current_app

patient_bp = Blueprint('patient', __name__, url_prefix='/patient')

@patient_bp.route('/dashboard')
@login_required
@role_required('patient')
def dashboard():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("""SELECT mr.*, m.name AS med_name, p.pharmacy_name
                           FROM medicine_requests mr
                           LEFT JOIN medicines m ON mr.medicine_id = m.id
                           LEFT JOIN pharmacies p ON mr.pharmacy_id = p.id
                           WHERE mr.requester_id=%s ORDER BY mr.created_at DESC""", (session['user_id'],))
            med_requests = cur.fetchall()

            cur.execute("""SELECT br.*, bb.blood_bank_name
                           FROM blood_requests br
                           JOIN blood_banks bb ON br.blood_bank_id = bb.id
                           WHERE br.requester_id=%s ORDER BY br.created_at DESC""", (session['user_id'],))
            blood_requests = cur.fetchall()

            cur.execute("SELECT * FROM notifications WHERE user_id=%s ORDER BY created_at DESC LIMIT 10", (session['user_id'],))
            notifications = cur.fetchall()
            cur.execute("UPDATE notifications SET is_read=1 WHERE user_id=%s", (session['user_id'],))
        conn.commit()
    finally:
        conn.close()
    return render_template('patient/dashboard.html', med_requests=med_requests, blood_requests=blood_requests, notifications=notifications)

@patient_bp.route('/marketplace')
def marketplace():
    q = request.args.get('q', '').strip()
    category = request.args.get('category', '').strip()
    city = request.args.get('city', '').strip()
    rare = request.args.get('rare', '')
    in_stock = request.args.get('in_stock', '')

    sql = """SELECT pi.id AS inv_id, pi.price, pi.stock_qty, pi.availability_status, pi.updated_at,
                     m.id AS medicine_id, m.name, m.generic_name, m.category, m.description, m.requires_prescription, m.is_rare,
                     p.id AS pharmacy_id, p.pharmacy_name, p.city, p.address, p.delivery_available, p.is_24x7
              FROM pharmacy_inventory pi
              JOIN medicines m ON pi.medicine_id = m.id
              JOIN pharmacies p ON pi.pharmacy_id = p.id
              JOIN users u ON p.user_id = u.id
              WHERE u.is_approved=1"""
    params = []
    if q:
        sql += " AND (m.name LIKE %s OR m.generic_name LIKE %s OR p.pharmacy_name LIKE %s)"
        params.extend([f'%{q}%', f'%{q}%', f'%{q}%'])
    if category:
        sql += " AND m.category=%s"
        params.append(category)
    if city:
        sql += " AND p.city=%s"
        params.append(city)
    if rare == '1':
        sql += " AND m.is_rare=1"
    if in_stock == '1':
        sql += " AND pi.stock_qty > 0"
    sql += " ORDER BY m.is_rare DESC, pi.stock_qty DESC"

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            listings = cur.fetchall()
            cur.execute("SELECT DISTINCT category FROM medicines ORDER BY category")
            categories = [r['category'] for r in cur.fetchall()]
            cur.execute("SELECT DISTINCT city FROM pharmacies ORDER BY city")
            cities = [r['city'] for r in cur.fetchall()]
    finally:
        conn.close()
    return render_template('patient/marketplace.html', listings=listings, categories=categories, cities=cities, q=q, category=category, city=city, rare=rare, in_stock=in_stock)

@patient_bp.route('/blood-search')
def blood_search():
    group = request.args.get('blood_group', '').strip()
    component = request.args.get('component', '').strip()
    city = request.args.get('city', '').strip()

    sql = """SELECT bi.*, bb.blood_bank_name, bb.city, bb.address, bb.is_24x7
              FROM blood_inventory bi
              JOIN blood_banks bb ON bi.blood_bank_id = bb.id
              JOIN users u ON bb.user_id = u.id
              WHERE u.is_approved=1 AND bi.units_available > 0"""
    params = []
    if group:
        sql += " AND bi.blood_group=%s"
        params.append(group)
    if component:
        sql += " AND bi.component=%s"
        params.append(component)
    if city:
        sql += " AND bb.city=%s"
        params.append(city)
    sql += " ORDER BY bi.units_available DESC"

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            stocks = cur.fetchall()
            cur.execute("SELECT DISTINCT city FROM blood_banks ORDER BY city")
            cities = [r['city'] for r in cur.fetchall()]
    finally:
        conn.close()
    return render_template('patient/blood_search.html', stocks=stocks, cities=cities, group=group, component=component, city=city)

@patient_bp.route('/request-medicine/<int:inv_id>', methods=['POST'])
@login_required
def request_medicine(inv_id):
    qty = max(1, int(request.form.get('quantity', 1)))
    fulfillment = request.form.get('fulfillment_type', 'Home Delivery')
    delivery_address = request.form.get('delivery_address', '').strip()
    hospital_name = request.form.get('hospital_name', '').strip()
    urgency = request.form.get('urgency', 'Normal')
    notes = request.form.get('notes', '').strip()

    filename = None
    file = request.files.get('prescription')
    if file and file.filename:
        ext = file.filename.rsplit('.', 1)[-1].lower()
        if ext in current_app.config['ALLOWED_EXTENSIONS']:
            filename = secure_filename(f"{generate_code('RX')}.{ext}")
            file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("""SELECT pi.*, p.user_id AS pharm_user_id, m.name AS med_name
                           FROM pharmacy_inventory pi
                           JOIN pharmacies p ON pi.pharmacy_id = p.id
                           JOIN medicines m ON pi.medicine_id = m.id
                           WHERE pi.id=%s""", (inv_id,))
            inv = cur.fetchone()
            if not inv:
                flash('Listing not found.', 'danger')
                return redirect(url_for('patient.marketplace'))

            total = float(inv['price']) * qty
            code = generate_code('MR')
            cur.execute("""INSERT INTO medicine_requests
                (request_code, requester_id, pharmacy_id, medicine_id, quantity, total_price, fulfillment_type, delivery_address, hospital_name, prescription_file, urgency, notes, status)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'Pending')""",
                (code, session['user_id'], inv['pharmacy_id'], inv['medicine_id'], qty, total, fulfillment, delivery_address, hospital_name, filename, urgency, notes))
            req_id = cur.lastrowid

            cur.execute("INSERT INTO request_tracking (request_type, request_id, status, remarks, updated_by) VALUES ('medicine', %s, 'Pending', 'Request submitted.', %s)",
                        (req_id, session['user_id']))
            create_notification(cur, inv['pharm_user_id'], 'New Medicine Request', f"Order {code} for {qty}x {inv['med_name']} ({urgency}).", '/pharmacy/requests')
        conn.commit()
        flash(f'Request {code} submitted successfully!', 'success')
        return redirect(url_for('patient.track', req_type='medicine', req_id=req_id))
    except Exception as e:
        conn.rollback()
        flash(f'Error submitting request: {e}', 'danger')
        return redirect(url_for('patient.marketplace'))
    finally:
        conn.close()

@patient_bp.route('/rare-request', methods=['GET', 'POST'])
@login_required
def rare_request():
    if request.method == 'POST':
        med_name = request.form.get('medicine_name', '').strip()
        qty = max(1, int(request.form.get('quantity', 1)))
        urgency = request.form.get('urgency', 'Urgent')
        notes = request.form.get('notes', '').strip()
        code = generate_code('RR')
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute("""INSERT INTO medicine_requests
                    (request_code, requester_id, medicine_name_custom, quantity, is_rare_request, urgency, notes, status)
                    VALUES (%s,%s,%s,%s,1,%s,%s,'Pending')""",
                    (code, session['user_id'], med_name, qty, urgency, notes))
                req_id = cur.lastrowid
                cur.execute("INSERT INTO request_tracking (request_type, request_id, status, remarks, updated_by) VALUES ('medicine', %s, 'Pending', 'Rare medicine request broadcasted to pharmacies.', %s)",
                            (req_id, session['user_id']))
            conn.commit()
            flash(f'Rare medicine request {code} posted to pharmacies!', 'success')
            return redirect(url_for('patient.track', req_type='medicine', req_id=req_id))
        finally:
            conn.close()
    return render_template('patient/rare_request.html')

@patient_bp.route('/request-blood/<int:inv_id>', methods=['POST'])
@login_required
def request_blood(inv_id):
    units = max(1, int(request.form.get('units_requested', 1)))
    patient_name = request.form.get('patient_name', '').strip() or session.get('full_name')
    hospital_name = request.form.get('hospital_name', '').strip() or 'Self / To be confirmed'
    urgency = request.form.get('urgency', 'Urgent')
    notes = request.form.get('notes', '').strip()

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("""SELECT bi.*, bb.user_id AS bb_user_id
                           FROM blood_inventory bi
                           JOIN blood_banks bb ON bi.blood_bank_id = bb.id
                           WHERE bi.id=%s""", (inv_id,))
            inv = cur.fetchone()
            if not inv:
                flash('Blood stock entry not found.', 'danger')
                return redirect(url_for('patient.blood_search'))

            code = generate_code('BL')
            cur.execute("""INSERT INTO blood_requests
                (request_code, requester_id, blood_bank_id, blood_group, component, units_requested, patient_name, hospital_name, urgency, notes, status)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'Pending')""",
                (code, session['user_id'], inv['blood_bank_id'], inv['blood_group'], inv['component'], units, patient_name, hospital_name, urgency, notes))
            req_id = cur.lastrowid
            cur.execute("INSERT INTO request_tracking (request_type, request_id, status, remarks, updated_by) VALUES ('blood', %s, 'Pending', 'Blood request submitted.', %s)",
                        (req_id, session['user_id']))
            create_notification(cur, inv['bb_user_id'], 'New Blood Request', f"{code}: {units} unit(s) {inv['blood_group']} {inv['component']} ({urgency}).", '/blood-bank/requests')
        conn.commit()
        flash(f'Blood request {code} submitted!', 'success')
        return redirect(url_for('patient.track', req_type='blood', req_id=req_id))
    finally:
        conn.close()

@patient_bp.route('/track/<req_type>/<int:req_id>')
@login_required
def track(req_type, req_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if req_type == 'medicine':
                cur.execute("""SELECT mr.*, m.name AS med_name, p.pharmacy_name, p.address AS provider_address,p.phone AS provider_phone
                               FROM medicine_requests mr
                               LEFT JOIN medicines m ON mr.medicine_id = m.id
                               LEFT JOIN pharmacies p ON mr.pharmacy_id = p.id
                               WHERE mr.id=%s""", (req_id,))
            else:
                cur.execute("""SELECT br.*, bb.blood_bank_name AS provider_name, bb.address AS provider_address,bb.phone AS provider_phone
                               FROM blood_requests br
                               JOIN blood_banks bb ON br.blood_bank_id = bb.id
                               WHERE br.id=%s""", (req_id,))
            req = cur.fetchone()
            cur.execute("SELECT * FROM request_tracking WHERE request_type=%s AND request_id=%s ORDER BY created_at ASC", (req_type, req_id))
            history = cur.fetchall()
    finally:
        conn.close()
    if not req:
        flash('Request not found.', 'danger')
        return redirect(url_for('index'))
    return render_template('patient/track.html', req=req, req_type=req_type, history=history)

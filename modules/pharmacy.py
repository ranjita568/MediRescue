from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from modules.db import get_db, login_required, role_required, create_notification

pharmacy_bp = Blueprint('pharmacy', __name__, url_prefix='/pharmacy')

def get_pharmacy_id(cur):
    cur.execute("SELECT id FROM pharmacies WHERE user_id=%s", (session['user_id'],))
    row = cur.fetchone()
    return row['id'] if row else None

@pharmacy_bp.route('/dashboard')
@login_required
@role_required('pharmacy')
def dashboard():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            pid = get_pharmacy_id(cur)
            cur.execute("SELECT COUNT(*) AS cnt FROM pharmacy_inventory WHERE pharmacy_id=%s", (pid,))
            total_meds = cur.fetchone()['cnt']
            cur.execute("SELECT COUNT(*) AS cnt FROM pharmacy_inventory WHERE pharmacy_id=%s AND stock_qty <= 5", (pid,))
            low_stock = cur.fetchone()['cnt']
            cur.execute("SELECT COUNT(*) AS cnt FROM medicine_requests WHERE pharmacy_id=%s AND status='Pending'", (pid,))
            pending = cur.fetchone()['cnt']
            cur.execute("SELECT COUNT(*) AS cnt FROM medicine_requests WHERE is_rare_request=1 AND status='Pending'", ())
            rare_open = cur.fetchone()['cnt']
            cur.execute("""SELECT mr.*, u.full_name AS requester_name, m.name AS med_name
                           FROM medicine_requests mr
                           JOIN users u ON mr.requester_id = u.id
                           LEFT JOIN medicines m ON mr.medicine_id = m.id
                           WHERE mr.pharmacy_id=%s OR (mr.is_rare_request=1 AND mr.pharmacy_id IS NULL)
                           ORDER BY mr.created_at DESC LIMIT 8""", (pid,))
            recent = cur.fetchall()
    finally:
        conn.close()
    return render_template('pharmacy/dashboard.html', total_meds=total_meds, low_stock=low_stock, pending=pending, rare_open=rare_open, recent=recent)

@pharmacy_bp.route('/inventory', methods=['GET', 'POST'])
@login_required
@role_required('pharmacy')
def inventory():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            pid = get_pharmacy_id(cur)
            if request.method == 'POST':
                action = request.form.get('action')
                if action == 'add':
                    name = request.form.get('name', '').strip()
                    category = request.form.get('category', 'General').strip()
                    price = float(request.form.get('price', 0))
                    qty = int(request.form.get('stock_qty', 0))
                    rx = 1 if request.form.get('requires_prescription') else 0
                    rare = 1 if request.form.get('is_rare') else 0
                    cur.execute("SELECT id FROM medicines WHERE name=%s", (name,))
                    m = cur.fetchone()
                    if m:
                        mid = m['id']
                    else:
                        cur.execute("INSERT INTO medicines (name, category, requires_prescription, is_rare) VALUES (%s,%s,%s,%s)", (name, category, rx, rare))
                        mid = cur.lastrowid
                    status = 'Out of Stock' if qty == 0 else ('Low Stock' if qty <= 5 else 'In Stock')
                    cur.execute("""INSERT INTO pharmacy_inventory (pharmacy_id, medicine_id, price, stock_qty, availability_status)
                                   VALUES (%s,%s,%s,%s,%s)
                                   ON DUPLICATE KEY UPDATE price=VALUES(price), stock_qty=VALUES(stock_qty), availability_status=VALUES(availability_status)""",
                                (pid, mid, price, qty, status))
                    conn.commit()
                    flash('Medicine saved to inventory.', 'success')
                elif action == 'update':
                    inv_id = int(request.form.get('inv_id'))
                    price = float(request.form.get('price', 0))
                    qty = int(request.form.get('stock_qty', 0))
                    status = 'Out of Stock' if qty == 0 else ('Low Stock' if qty <= 5 else 'In Stock')
                    cur.execute("UPDATE pharmacy_inventory SET price=%s, stock_qty=%s, availability_status=%s WHERE id=%s AND pharmacy_id=%s",
                                (price, qty, status, inv_id, pid))
                    conn.commit()
                    flash('Stock & price updated!', 'success')
                elif action == 'delete':
                    inv_id = int(request.form.get('inv_id'))
                    cur.execute("DELETE FROM pharmacy_inventory WHERE id=%s AND pharmacy_id=%s", (inv_id, pid))
                    conn.commit()
                    flash('Item removed from inventory.', 'info')

            cur.execute("""SELECT pi.*, m.name, m.category, m.is_rare, m.requires_prescription
                           FROM pharmacy_inventory pi
                           JOIN medicines m ON pi.medicine_id = m.id
                           WHERE pi.pharmacy_id=%s ORDER BY m.name""", (pid,))
            items = cur.fetchall()
    finally:
        conn.close()
    return render_template('pharmacy/inventory.html', items=items)

@pharmacy_bp.route('/requests', methods=['GET', 'POST'])
@login_required
@role_required('pharmacy')
def requests_view():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            pid = get_pharmacy_id(cur)
            if request.method == 'POST':
                req_id = int(request.form.get('req_id'))
                new_status = request.form.get('status')
                remarks = request.form.get('remarks', '').strip() or f'Status updated to {new_status}'
                verify_rx = 1 if request.form.get('prescription_verified') else 0

                cur.execute("SELECT * FROM medicine_requests WHERE id=%s", (req_id,))
                req = cur.fetchone()
                if req:
                    if req['pharmacy_id'] is None and req['is_rare_request']:
                        cur.execute("UPDATE medicine_requests SET pharmacy_id=%s WHERE id=%s", (pid, req_id))
                    cur.execute("UPDATE medicine_requests SET status=%s, prescription_verified=GREATEST(prescription_verified,%s) WHERE id=%s",
                                (new_status, verify_rx, req_id))
                    if new_status == 'Accepted' and req['medicine_id'] and req['status'] == 'Pending':
                        cur.execute("UPDATE pharmacy_inventory SET stock_qty = GREATEST(0, stock_qty - %s) WHERE pharmacy_id=%s AND medicine_id=%s",
                                    (req['quantity'], pid, req['medicine_id']))
                    cur.execute("INSERT INTO request_tracking (request_type, request_id, status, remarks, updated_by) VALUES ('medicine',%s,%s,%s,%s)",
                                (req_id, new_status, remarks, session['user_id']))
                    create_notification(cur, req['requester_id'], f'Order {req["request_code"]} Updated', f'Your request is now: {new_status}.', f'/patient/track/medicine/{req_id}')
                    conn.commit()
                    flash(f'Request updated to {new_status}.', 'success')

            cur.execute("""SELECT mr.*, u.full_name AS requester_name, u.phone, m.name AS med_name
                           FROM medicine_requests mr
                           JOIN users u ON mr.requester_id = u.id
                           LEFT JOIN medicines m ON mr.medicine_id = m.id
                           WHERE mr.pharmacy_id=%s OR (mr.is_rare_request=1 AND mr.pharmacy_id IS NULL)
                           ORDER BY mr.created_at DESC""", (pid,))
            reqs = cur.fetchall()
    finally:
        conn.close()
    return render_template('pharmacy/requests.html', reqs=reqs)

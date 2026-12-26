from flask import Blueprint, render_template, request, session, flash
from modules.db import get_db, login_required, role_required, create_notification

bb_bp = Blueprint('blood_bank', __name__, url_prefix='/blood-bank')

def get_bb_id(cur):
    cur.execute("SELECT id FROM blood_banks WHERE user_id=%s", (session['user_id'],))
    row = cur.fetchone()
    return row['id'] if row else None

@bb_bp.route('/dashboard')
@login_required
@role_required('blood_bank')
def dashboard():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            bb_id = get_bb_id(cur)
            cur.execute("SELECT COALESCE(SUM(units_available),0) AS total FROM blood_inventory WHERE blood_bank_id=%s", (bb_id,))
            total_units = cur.fetchone()['total']
            cur.execute("SELECT COUNT(*) AS cnt FROM blood_requests WHERE blood_bank_id=%s AND status='Pending'", (bb_id,))
            pending = cur.fetchone()['cnt']
            cur.execute("SELECT blood_group, SUM(units_available) AS units FROM blood_inventory WHERE blood_bank_id=%s GROUP BY blood_group", (bb_id,))
            by_group = cur.fetchall()
    finally:
        conn.close()
    return render_template('blood_bank/dashboard.html', total_units=total_units, pending=pending, by_group=by_group)

@bb_bp.route('/inventory', methods=['GET', 'POST'])
@login_required
@role_required('blood_bank')
def inventory():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            bb_id = get_bb_id(cur)
            if request.method == 'POST':
                group = request.form.get('blood_group')
                comp = request.form.get('component')
                units = max(0, int(request.form.get('units_available', 0)))
                price = float(request.form.get('price_per_unit', 0))
                cur.execute("""INSERT INTO blood_inventory (blood_bank_id, blood_group, component, units_available, price_per_unit)
                               VALUES (%s,%s,%s,%s,%s)
                               ON DUPLICATE KEY UPDATE units_available=VALUES(units_available), price_per_unit=VALUES(price_per_unit)""",
                            (bb_id, group, comp, units, price))
                conn.commit()
                flash('Blood inventory updated!', 'success')
            cur.execute("SELECT * FROM blood_inventory WHERE blood_bank_id=%s ORDER BY blood_group, component", (bb_id,))
            items = cur.fetchall()
    finally:
        conn.close()
    return render_template('blood_bank/inventory.html', items=items)

@bb_bp.route('/requests', methods=['GET', 'POST'])
@login_required
@role_required('blood_bank')
def requests_view():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            bb_id = get_bb_id(cur)
            if request.method == 'POST':
                req_id = int(request.form.get('req_id'))
                status = request.form.get('status')
                remarks = request.form.get('remarks', '').strip() or f'Updated to {status}'
                cur.execute("SELECT * FROM blood_requests WHERE id=%s AND blood_bank_id=%s", (req_id, bb_id))
                req = cur.fetchone()
                if req:
                    cur.execute("UPDATE blood_requests SET status=%s WHERE id=%s", (status, req_id))
                    if status == 'Completed' and req['status'] != 'Completed':
                        cur.execute("UPDATE blood_inventory SET units_available = GREATEST(0, units_available - %s) WHERE blood_bank_id=%s AND blood_group=%s AND component=%s",
                                    (req['units_requested'], bb_id, req['blood_group'], req['component']))
                    cur.execute("INSERT INTO request_tracking (request_type, request_id, status, remarks, updated_by) VALUES ('blood',%s,%s,%s,%s)",
                                (req_id, status, remarks, session['user_id']))
                    create_notification(cur, req['requester_id'], f'Blood Request {req["request_code"]}', f'Status updated to: {status}.', f'/patient/track/blood/{req_id}')
                    conn.commit()
                    flash(f'Blood request marked as {status}.', 'success')
            cur.execute("""SELECT br.*, u.full_name AS requester_name, u.phone
                           FROM blood_requests br
                           JOIN users u ON br.requester_id = u.id
                           WHERE br.blood_bank_id=%s ORDER BY br.created_at DESC""", (bb_id,))
            reqs = cur.fetchall()
    finally:
        conn.close()
    return render_template('blood_bank/requests.html', reqs=reqs)

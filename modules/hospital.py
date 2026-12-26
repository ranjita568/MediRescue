from flask import Blueprint, render_template, session
from modules.db import get_db, login_required, role_required

hospital_bp = Blueprint('hospital', __name__, url_prefix='/hospital')

@hospital_bp.route('/dashboard')
@login_required
@role_required('hospital')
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
    finally:
        conn.close()
    return render_template('hospital/dashboard.html', med_requests=med_requests, blood_requests=blood_requests)

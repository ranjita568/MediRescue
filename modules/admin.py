from flask import Blueprint, render_template, request, flash, jsonify
from modules.db import get_db, login_required, role_required

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
@login_required
@role_required('admin')
def dashboard():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            stats = {}
            for key, sql in [
                ('users', "SELECT COUNT(*) AS c FROM users"),
                ('pharmacies', "SELECT COUNT(*) AS c FROM pharmacies"),
                ('blood_banks', "SELECT COUNT(*) AS c FROM blood_banks"),
                ('hospitals', "SELECT COUNT(*) AS c FROM hospitals"),
                ('medicines', "SELECT COUNT(*) AS c FROM medicines"),
                ('med_requests', "SELECT COUNT(*) AS c FROM medicine_requests"),
                ('blood_requests', "SELECT COUNT(*) AS c FROM blood_requests"),
                ('pending', "SELECT (SELECT COUNT(*) FROM medicine_requests WHERE status='Pending') + (SELECT COUNT(*) FROM blood_requests WHERE status='Pending') AS c"),
            ]:
                cur.execute(sql)
                stats[key] = cur.fetchone()['c']

            cur.execute("SELECT * FROM users ORDER BY is_approved ASC, created_at DESC")
            users = cur.fetchall()

            cur.execute("SELECT blood_group, SUM(units_available) AS units FROM blood_inventory GROUP BY blood_group ORDER BY blood_group")
            blood_chart = cur.fetchall()

            cur.execute("SELECT status, COUNT(*) AS cnt FROM medicine_requests GROUP BY status")
            req_chart = cur.fetchall()
    finally:
        conn.close()
    return render_template('admin/dashboard.html', stats=stats, users=users, blood_chart=blood_chart, req_chart=req_chart)

@admin_bp.route('/users/action', methods=['POST'])
@login_required
@role_required('admin')
def user_action():
    user_id = int(request.form.get('user_id'))
    action = request.form.get('action')
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if action == 'approve':
                cur.execute("UPDATE users SET is_approved=1 WHERE id=%s", (user_id,))
                flash('Provider account approved.', 'success')
            elif action == 'toggle_active':
                cur.execute("UPDATE users SET is_active = NOT is_active WHERE id=%s", (user_id,))
                flash('User status updated.', 'info')
        conn.commit()
    finally:
        conn.close()
    return render_template('admin/redirect.html')

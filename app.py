from flask import Flask, render_template, session
from config import Config
from modules.db import get_db
from modules.authentication import auth_bp
from modules.medicines import patient_bp
from modules.pharmacy import pharmacy_bp
from modules.blood_bank import bb_bp
from modules.hospital import hospital_bp
from modules.admin import admin_bp
import os

app = Flask(__name__)
app.config.from_object(Config)
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

app.register_blueprint(auth_bp)
app.register_blueprint(patient_bp)
app.register_blueprint(pharmacy_bp)
app.register_blueprint(bb_bp)
app.register_blueprint(hospital_bp)
app.register_blueprint(admin_bp)

@app.context_processor
def inject_unread():
    if 'user_id' in session:
        try:
            conn = get_db()
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS c FROM notifications WHERE user_id=%s AND is_read=0", (session['user_id'],))
                count = cur.fetchone()['c']
            conn.close()
            return {'unread_count': count}
        except Exception:
            return {'unread_count': 0}
    return {'unread_count': 0}

@app.route('/')
def index():
    try:
        conn = get_db()
        with conn.cursor() as cur:
            cur.execute("""SELECT pi.id AS inv_id, pi.price, pi.stock_qty, pi.availability_status,
                                  m.name, m.category, m.is_rare, m.requires_prescription,
                                  p.pharmacy_name, p.city
                           FROM pharmacy_inventory pi
                           JOIN medicines m ON pi.medicine_id = m.id
                           JOIN pharmacies p ON pi.pharmacy_id = p.id
                           WHERE pi.stock_qty > 0
                           ORDER BY m.is_rare DESC LIMIT 6""")
            featured_meds = cur.fetchall()
            cur.execute("""SELECT bi.blood_group, SUM(bi.units_available) AS total_units
                           FROM blood_inventory bi
                           GROUP BY bi.blood_group ORDER BY bi.blood_group""")
            blood_summary = cur.fetchall()
        conn.close()
    except Exception:
        featured_meds, blood_summary = [], []
    return render_template('index.html', featured_meds=featured_meds, blood_summary=blood_summary)

if __name__ == '__main__':
    app.run(debug=True, port=5000)

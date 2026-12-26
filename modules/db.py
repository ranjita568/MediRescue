import pymysql
from flask import current_app
from functools import wraps
from flask import session, redirect, url_for, flash
import uuid

def get_db():
    return pymysql.connect(
        host=current_app.config['MYSQL_HOST'],
        user=current_app.config['MYSQL_USER'],
        password=current_app.config['MYSQL_PASSWORD'],
        database=current_app.config['MYSQL_DB'],
        port=current_app.config['MYSQL_PORT'],
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False
    )

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in first.', 'warning')
                return redirect(url_for('auth.login'))
            if session.get('role') not in roles:
                flash('You do not have permission to access that page.', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated
    return decorator

def create_notification(cur, user_id, title, message, link='#'):
    cur.execute(
        """INSERT INTO notifications (user_id, title, message, link)
           VALUES (%s, %s, %s, %s)""",
        (user_id, title, message, link)
    )

def generate_code(prefix):
    return f"{prefix}-2026-{uuid.uuid4().hex[:5].upper()}"

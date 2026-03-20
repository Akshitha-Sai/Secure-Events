from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user
from extensions import db
from models import User, BlockedIP
from functools import wraps
from datetime import datetime, timedelta
from utils import hash_ip, monitor_signup_submit

bp = Blueprint('auth', __name__)

MAX_FAILED_ATTEMPTS = 3
BLOCK_DURATION_MINUTES = 5


def get_remaining_seconds(blocked_at):
    if not blocked_at:
        return BLOCK_DURATION_MINUTES * 60

    expiry_time = blocked_at + timedelta(minutes=BLOCK_DURATION_MINUTES)
    remaining = int((expiry_time - datetime.utcnow()).total_seconds())

    return max(0, remaining)


def student_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.is_authenticated and current_user.is_admin():
            flash('Admin accounts cannot use student features.', 'warning')
            return redirect(url_for('admin.dashboard'))
        return f(*args, **kwargs)
    return decorated_function


def get_client_ip():
    ip = request.headers.get('X-Forwarded-For', request.remote_addr or '127.0.0.1')
    if ip and ',' in ip:
        ip = ip.split(',')[0].strip()
    return ip


def handle_failed_login(ip_hash, reason):
    entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()

    if entry:
        entry.attempt_count += 1

        if entry.attempt_count == 1:
            entry.status = 'blacklisted'
        elif entry.attempt_count >= MAX_FAILED_ATTEMPTS:
            entry.status = 'blocked'
            entry.blocked_at = datetime.utcnow()

        db.session.commit()
    else:
        new_entry = BlockedIP(
            ip_hash=ip_hash,
            reason=reason,
            status='blacklisted',
            attempt_count=1
        )
        db.session.add(new_entry)
        db.session.commit()


def is_ip_blocked(ip_hash):
    entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()

    if not entry:
        return False

    if entry.status != 'blocked':
        return False

    expiry = entry.blocked_at + timedelta(minutes=BLOCK_DURATION_MINUTES)

    if datetime.utcnow() > expiry:
        db.session.delete(entry)
        db.session.commit()
        return False

    return True


@bp.route('/login', methods=['GET', 'POST'])
@student_required
def login():
    client_ip = get_client_ip()
    ip_hash = hash_ip(client_ip)

    if is_ip_blocked(ip_hash):
        entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()
        remaining_seconds = get_remaining_seconds(entry.blocked_at if entry else None)

        return render_template(
            'blocked.html',
            reason='Your IP is temporarily blocked due to suspicious login-related activity.',
            block_minutes=BLOCK_DURATION_MINUTES,
            remaining_seconds=remaining_seconds
        ), 429

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Email and password are required.', 'danger')
            return redirect(url_for('auth.login'))

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password) and not user.is_admin():
            login_user(user, remember=request.form.get('remember', False))

            blocked_entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()
            if blocked_entry:
                db.session.delete(blocked_entry)
                db.session.commit()

            next_page = request.args.get('next')
            if next_page and next_page.startswith('/'):
                return redirect(next_page)

            return redirect(url_for('student.home'))

        handle_failed_login(ip_hash, 'Multiple failed student login attempts')
        flash('Invalid email or password.', 'danger')

    return render_template('auth/login.html')


@bp.route('/register', methods=['GET', 'POST'])
@student_required
def register():
    client_ip = get_client_ip()
    ip_hash = hash_ip(client_ip)

    if is_ip_blocked(ip_hash):
        entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()
        remaining_seconds = get_remaining_seconds(entry.blocked_at if entry else None)

        return render_template(
            'blocked.html',
            reason='Your IP is temporarily blocked due to suspicious signup-related activity.',
            block_minutes=BLOCK_DURATION_MINUTES,
            remaining_seconds=remaining_seconds
        ), 429

    if request.method == 'POST':
        honeypot = request.form.get('website', '').strip()
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if honeypot:
            blocked_entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()
            reason = 'Bot-like signup detected through honeypot field'

            if blocked_entry:
                blocked_entry.status = 'blocked'
                blocked_entry.reason = reason
                blocked_entry.blocked_at = datetime.utcnow()
                blocked_entry.attempt_count = max((blocked_entry.attempt_count or 0) + 1, 1)
            else:
                blocked_entry = BlockedIP(
                    ip_hash=ip_hash,
                    reason=reason,
                    status='blocked',
                    attempt_count=1,
                    blocked_at=datetime.utcnow()
                )
                db.session.add(blocked_entry)

            db.session.commit()

            remaining_seconds = get_remaining_seconds(blocked_entry.blocked_at)
            return render_template(
                'blocked.html',
                reason='Bot-like form activity was detected during signup.',
                block_minutes=BLOCK_DURATION_MINUTES,
                remaining_seconds=remaining_seconds
            ), 429

        allowed = monitor_signup_submit(
            ip_address=client_ip,
            endpoint='/register'
        )

        if not allowed:
            blocked_entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()
            remaining_seconds = get_remaining_seconds(
                blocked_entry.blocked_at if blocked_entry else None
            )

            return render_template(
                'blocked.html',
                reason='Too many signup attempts were detected from your IP address.',
                block_minutes=BLOCK_DURATION_MINUTES,
                remaining_seconds=remaining_seconds
            ), 429

        if not all([name, email, password, confirm_password]):
            flash('All fields are required.', 'danger')
            return redirect(url_for('auth.register'))

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('auth.register'))

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return redirect(url_for('auth.register'))

        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return redirect(url_for('auth.register'))

        user = User(name=name, email=email, role='student')
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


@bp.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    client_ip = get_client_ip()
    ip_hash = hash_ip(client_ip)

    if is_ip_blocked(ip_hash):
        entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()
        remaining_seconds = get_remaining_seconds(entry.blocked_at if entry else None)

        return render_template(
            'blocked.html',
            reason='Your IP is temporarily blocked due to suspicious admin-login activity.',
            block_minutes=BLOCK_DURATION_MINUTES,
            remaining_seconds=remaining_seconds
        ), 429

    if current_user.is_authenticated and current_user.is_admin():
        return redirect(url_for('admin.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Email and password are required.', 'danger')
            return redirect(url_for('auth.admin_login'))

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password) and user.is_admin():
            login_user(user, remember=request.form.get('remember', False))

            blocked_entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()
            if blocked_entry:
                db.session.delete(blocked_entry)
                db.session.commit()

            return redirect(url_for('admin.dashboard'))

        handle_failed_login(ip_hash, 'Multiple failed admin login attempts')
        flash('Invalid admin credentials.', 'danger')

    return render_template('auth/admin_login.html')


@bp.route('/logout')
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
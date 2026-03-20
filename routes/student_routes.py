from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from extensions import db, mail
from models import Event, Registration, BlockedIP
from flask_mail import Message
from utils import hash_ip, monitor_registration_submit
from datetime import datetime, timedelta

bp = Blueprint('student', __name__, url_prefix='/student')

BLOCK_DURATION_MINUTES = 5


def get_remaining_seconds(blocked_at, duration_minutes=BLOCK_DURATION_MINUTES):
    if not blocked_at:
        return duration_minutes * 60

    expiry_time = blocked_at + timedelta(minutes=duration_minutes)
    remaining = int((expiry_time - datetime.utcnow()).total_seconds())
    return max(0, remaining)


def get_client_ip():
    ip_address = request.headers.get('X-Forwarded-For', request.remote_addr or '127.0.0.1')
    if ',' in ip_address:
        ip_address = ip_address.split(',')[0].strip()
    return ip_address


def get_event_category(event):
    category_keywords = {
        'hackathon': ['hackathon', 'code', 'coding', 'ctf', 'debug', 'programming'],
        'workshop': ['workshop', 'bootcamp', 'training', 'session', 'hands-on'],
        'techtalk': ['talk', 'seminar', 'speaker', 'lecture', 'conference', 'tech talk'],
        'cultural': ['dance', 'music', 'singing', 'art', 'cultural', 'festival', 'drama']
    }

    title_lower = (event.title or '').lower()
    desc_lower = (event.description or '').lower()
    combined = f"{title_lower} {desc_lower}"

    category = 'fun'
    for cat, keywords in category_keywords.items():
        for kw in keywords:
            if kw in combined:
                category = cat
                break

    return category


def get_event_image_path(event):
    category = get_event_category(event)

    image_counts = {
        'hackathon': 3,
        'workshop': 3,
        'techtalk': 2,
        'cultural': 2,
        'fun': 2
    }

    count = image_counts.get(category, 1)
    idx = (event.id % count) + 1 if count > 0 else 1
    return f"images/events/{category}/{category}_{idx}.png"


@bp.route('/')
@bp.route('/home')
@login_required
def home():
    if current_user.is_admin():
        flash('Admin accounts cannot access student features.', 'warning')
        return redirect(url_for('admin.dashboard'))

    now = datetime.utcnow()
    events = Event.query.filter(
        Event.event_date >= now.date()
    ).order_by(Event.event_date).all()

    registered_event_ids = [r.event_id for r in current_user.registrations.all()]

    return render_template(
        'student/home.html',
        events=events,
        registered_event_ids=registered_event_ids
    )


@bp.route('/events')
@login_required
def events():
    if current_user.is_admin():
        return redirect(url_for('admin.dashboard'))

    now = datetime.utcnow()
    page = request.args.get('page', 1, type=int)

    events = Event.query.filter(
        Event.event_date >= now.date()
    ).order_by(Event.event_date).paginate(page=page, per_page=12)

    registered_event_ids = [r.event_id for r in current_user.registrations.all()]

    return render_template(
        'student/events.html',
        events=events,
        registered_event_ids=registered_event_ids
    )


@bp.route('/register/<int:event_id>', methods=['GET', 'POST'])
@login_required
def register_event(event_id):
    if current_user.is_admin():
        return redirect(url_for('admin.dashboard'))

    event = Event.query.get_or_404(event_id)

    existing = Registration.query.filter_by(
        user_id=current_user.id,
        event_id=event_id
    ).first()

    if existing:
        flash('You are already registered for this event.', 'info')
        return redirect(url_for('student.home'))

    if not event.is_registration_open():
        flash('Registration for this event has closed.', 'danger')
        return redirect(url_for('student.home'))

    if request.method == 'POST':
        client_ip = get_client_ip()

        allowed = monitor_registration_submit(
            ip_address=client_ip,
            endpoint=f"/student/register/{event_id}"
        )

        if not allowed:
            blocked_entry = BlockedIP.query.filter_by(ip_hash=hash_ip(client_ip)).first()

            remaining_seconds = get_remaining_seconds(
                blocked_entry.blocked_at if blocked_entry else None
            )

            return render_template(
                'blocked.html',
                reason='Too many event registration attempts were detected from your IP address.',
                block_minutes=BLOCK_DURATION_MINUTES,
                remaining_seconds=remaining_seconds
            ), 429

        access_code = Registration.generate_access_code()

        registration = Registration(
            user_id=current_user.id,
            event_id=event_id,
            access_code=access_code,
            ip_hash=hash_ip(client_ip)
        )

        db.session.add(registration)
        db.session.commit()

        send_registration_confirmation(current_user, event, access_code)

        return redirect(url_for('student.registration_success', registration_id=registration.id))

    event_image_path = get_event_image_path(event)
    return render_template(
        'student/register_event.html',
        event=event,
        event_image_path=event_image_path
    )


@bp.route('/registration-success/<int:registration_id>')
@login_required
def registration_success(registration_id):
    registration = Registration.query.get_or_404(registration_id)

    if current_user.is_admin():
        return redirect(url_for('admin.dashboard'))

    if registration.user_id != current_user.id:
        flash('You are not allowed to view this registration.', 'danger')
        return redirect(url_for('student.my_registrations'))

    event_image_path = get_event_image_path(registration.event)

    return render_template(
        'student/registration_success.html',
        registration=registration,
        event=registration.event,
        event_image_path=event_image_path
    )


@bp.route('/my-registrations')
@login_required
def my_registrations():
    if current_user.is_admin():
        return redirect(url_for('admin.dashboard'))

    registrations = current_user.registrations.order_by(
        Registration.registered_at.desc()
    ).all()

    return render_template('student/my_registrations.html', registrations=registrations)


@bp.route('/profile')
@login_required
def profile():
    if current_user.is_admin():
        return redirect(url_for('admin.dashboard'))

    return render_template('student/profile.html', user=current_user)


def send_registration_confirmation(user, event, access_code):
    try:
        msg = Message(
            subject=f'Registration Confirmed: {event.title}',
            recipients=[user.email]
        )

        msg.html = f"""
        <h2>Event Registration Successful</h2>

        <p>Hello <b>{user.name}</b>,</p>

        <p>You have successfully registered for the event:</p>

        <ul>
            <li><b>Event:</b> {event.title}</li>
            <li><b>Date:</b> {event.event_date}</li>
            <li><b>Time:</b> {event.event_time}</li>
            <li><b>Venue:</b> {event.venue}</li>
        </ul>

        <h3>Your Entry Code</h3>

        <h2 style="color:blue">{access_code}</h2>

        <p>Please show this code at the event entrance.</p>

        <br>

        <p>Thank you,<br>
        Campus Event Management System</p>
        """

        mail.send(msg)

    except Exception as e:
        print("EMAIL ERROR:", str(e))
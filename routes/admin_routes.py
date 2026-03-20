from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from flask_login import login_required, current_user
from extensions import db
from models import User, Event, Registration, BlockedIP, AttackLog
from utils import admin_required, get_security_snapshot
from datetime import datetime, timedelta
from sqlalchemy import func, or_
import csv
import io

bp = Blueprint('admin', __name__, url_prefix='/admin')


def classify_reason(reason):
    reason_lower = (reason or "").lower()

    if "honeypot" in reason_lower or "bot" in reason_lower:
        return "Bot Detection"
    if "signup" in reason_lower or "account creation" in reason_lower or "register page" in reason_lower:
        return "Signup Abuse"
    if "login" in reason_lower:
        return "Login Abuse"
    if "registration" in reason_lower:
        return "Event Registration Abuse"
    if "adaptive defense" in reason_lower or "traffic" in reason_lower or "flood" in reason_lower:
        return "Traffic Flood"
    return "General Suspicious Activity"


@bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    total_students = User.query.filter_by(role='student').count()
    total_events = Event.query.count()
    total_registrations = Registration.query.count()

    total_requests = AttackLog.query.count()
    total_flagged = AttackLog.query.filter_by(flagged=True).count()

    blocked_ips = BlockedIP.query.filter_by(status='blocked').count()
    blacklisted_ips = BlockedIP.query.filter_by(status='blacklisted').count()

    most_attacked = db.session.query(
        AttackLog.endpoint,
        func.count(AttackLog.id).label('count')
    ).group_by(
        AttackLog.endpoint
    ).order_by(
        func.count(AttackLog.id).desc()
    ).first()

    recent_attacks = AttackLog.query.filter_by(flagged=True) \
        .order_by(AttackLog.timestamp.desc()).limit(10).all()

    recent_registrations = Registration.query \
        .order_by(Registration.registered_at.desc()).limit(5).all()

    recent_blocked_entries = BlockedIP.query \
        .order_by(BlockedIP.blocked_at.desc()).limit(5).all()

    security_alerts = []
    for item in recent_blocked_entries:
        security_alerts.append({
            "category": classify_reason(item.reason),
            "reason": item.reason,
            "status": item.status,
            "fingerprint": item.ip_hash[:12],
            "timestamp": item.blocked_at
        })

    category_counts = {
        "Bot Detection": 0,
        "Signup Abuse": 0,
        "Login Abuse": 0,
        "Event Registration Abuse": 0,
        "Traffic Flood": 0,
        "General Suspicious Activity": 0
    }

    for alert in security_alerts:
        if alert["category"] in category_counts:
            category_counts[alert["category"]] += 1

    stats = {
        'total_students': total_students,
        'total_events': total_events,
        'total_registrations': total_registrations,
        'total_requests': total_requests,
        'total_flagged': total_flagged,
        'blocked_ips': blocked_ips,
        'blacklisted_ips': blacklisted_ips,
        'most_attacked': most_attacked.endpoint if most_attacked else 'N/A'
    }

    return render_template(
        'admin/dashboard.html',
        stats=stats,
        recent_attacks=recent_attacks,
        recent_registrations=recent_registrations,
        security_alerts=security_alerts,
        category_counts=category_counts
    )


@bp.route('/events', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_events():
    if request.method == 'POST':
        action = request.form.get('action', 'create')

        if action == 'create':
            title = request.form.get('title', '').strip()
            description = request.form.get('description', '').strip()
            event_date = request.form.get('event_date')
            event_time = request.form.get('event_time')
            venue = request.form.get('venue', '').strip()
            club_name = request.form.get('club_name', '').strip()
            deadline = request.form.get('deadline')

            if not all([title, event_date, event_time, venue, club_name, deadline]):
                flash('All fields are required.', 'danger')
                return redirect(url_for('admin.manage_events'))

            try:
                event = Event(
                    title=title,
                    description=description,
                    event_date=datetime.strptime(event_date, '%Y-%m-%d').date(),
                    event_time=datetime.strptime(event_time, '%H:%M').time(),
                    venue=venue,
                    club_name=club_name,
                    deadline=datetime.strptime(deadline, '%Y-%m-%dT%H:%M'),
                    created_by=current_user.id
                )
                db.session.add(event)
                db.session.commit()
                flash('Event created successfully!', 'success')

            except Exception as e:
                db.session.rollback()
                flash(f'Error creating event: {str(e)}', 'danger')

        elif action == 'delete':
            event_id = request.form.get('event_id', type=int)
            event = Event.query.get_or_404(event_id)
            db.session.delete(event)
            db.session.commit()
            flash('Event deleted successfully!', 'success')

    events = Event.query.order_by(Event.event_date.desc()).all()
    return render_template('admin/events.html', events=events)

@bp.route('/registrations')
@login_required
@admin_required
def view_registrations():
    """View all event registrations"""

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()

    query = Registration.query.join(User, Registration.user_id == User.id).join(Event, Registration.event_id == Event.id)

    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (User.name.ilike(search_term)) |
            (User.email.ilike(search_term)) |
            (Event.title.ilike(search_term)) |
            (Event.club_name.ilike(search_term)) |
            (Event.venue.ilike(search_term)) |
            (Registration.access_code.ilike(search_term))
        )

    registrations = query.order_by(
        Registration.registered_at.desc()
    ).paginate(page=page, per_page=20, error_out=False)

    return render_template(
        'admin/registrations.html',
        registrations=registrations,
        search=search
    )

@bp.route('/registrations/export')
@login_required
@admin_required
def export_registrations():
    search = request.args.get('search', '').strip()

    query = Registration.query.join(User, Registration.user_id == User.id).join(Event, Registration.event_id == Event.id)

    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (User.name.ilike(search_term)) |
            (User.email.ilike(search_term)) |
            (Event.title.ilike(search_term)) |
            (Event.club_name.ilike(search_term)) |
            (Event.venue.ilike(search_term)) |
            (Registration.access_code.ilike(search_term))
        )

    registrations = query.order_by(Registration.registered_at.desc()).all()

    import csv
    import io
    from flask import Response

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Student Name",
        "Student Email",
        "Event Title",
        "Club Name",
        "Venue",
        "Event Date",
        "Event Time",
        "Access Code",
        "Registered At"
    ])

    for registration in registrations:
        writer.writerow([
            registration.user.name,
            registration.user.email,
            registration.event.title,
            registration.event.club_name,
            registration.event.venue,
            registration.event.event_date.strftime('%Y-%m-%d') if registration.event.event_date else '',
            registration.event.event_time.strftime('%H:%M:%S') if registration.event.event_time else '',
            registration.access_code,
            registration.registered_at.strftime('%Y-%m-%d %H:%M:%S') if registration.registered_at else ''
        ])

    csv_data = output.getvalue()
    output.close()

    filename = "registrations_export.csv" if not search else "registrations_filtered_export.csv"

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@bp.route('/students')
@login_required
@admin_required
def view_students():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')

    query = User.query.filter_by(role='student')

    if search:
        query = query.filter(
            (User.name.ilike(f'%{search}%')) |
            (User.email.ilike(f'%{search}%'))
        )

    students = query.order_by(
        User.created_at.desc()
    ).paginate(page=page, per_page=20)

    return render_template(
        'admin/students.html',
        students=students,
        search=search
    )


@bp.route('/ddos-monitoring')
@login_required
@admin_required
def ddos_monitoring():
    page = request.args.get('page', 1, type=int)

    last_24h = datetime.utcnow() - timedelta(hours=24)

    attacks = AttackLog.query.filter(
        AttackLog.flagged == True,
        AttackLog.timestamp >= last_24h
    ).order_by(
        AttackLog.timestamp.desc()
    ).paginate(page=page, per_page=20)

    blocked_ips = BlockedIP.query.filter_by(status='blocked') \
        .order_by(BlockedIP.blocked_at.desc()).all()

    blacklisted_ips = BlockedIP.query.filter_by(status='blacklisted') \
        .order_by(BlockedIP.blocked_at.desc()).all()

    attacks_24h = AttackLog.query.filter(
        AttackLog.flagged == True,
        AttackLog.timestamp >= last_24h
    ).count()

    total_requests_24h = AttackLog.query.filter(
        AttackLog.timestamp >= last_24h
    ).count()

    stats = {
        'attacks_24h': attacks_24h,
        'total_requests_24h': total_requests_24h,
        'blocked_ips': len(blocked_ips),
        'blacklisted_ips': len(blacklisted_ips)
    }

    endpoint_stats = db.session.query(
        AttackLog.endpoint,
        func.count(AttackLog.id).label('count')
    ).filter(
        AttackLog.timestamp >= last_24h
    ).group_by(
        AttackLog.endpoint
    ).order_by(
        func.count(AttackLog.id).desc()
    ).limit(5).all()

    endpoint_labels = [e.endpoint for e in endpoint_stats]
    endpoint_counts = [e.count for e in endpoint_stats]

    top_ips = db.session.query(
        AttackLog.ip_hash,
        func.count(AttackLog.id).label('count')
    ).filter(
        AttackLog.timestamp >= last_24h
    ).group_by(
        AttackLog.ip_hash
    ).order_by(
        func.count(AttackLog.id).desc()
    ).limit(5).all()

    ip_labels = [ip.ip_hash[:8] for ip in top_ips]
    ip_counts = [ip.count for ip in top_ips]

    return render_template(
        'admin/ddos_monitoring.html',
        attacks=attacks,
        blocked_ips=blocked_ips,
        blacklisted_ips=blacklisted_ips,
        stats=stats,
        endpoint_labels=endpoint_labels,
        endpoint_counts=endpoint_counts,
        ip_labels=ip_labels,
        ip_counts=ip_counts
    )


@bp.route('/threat-response', methods=['GET', 'POST'])
@login_required
@admin_required
def threat_response():
    if request.method == 'POST':
        action = request.form.get('action', '').strip()

        if action == 'activate_safe_mode':
            flash('Safe Mode activated. The system is now in a more cautious protection state.', 'warning')
            return redirect(url_for('admin.threat_response'))

        if action == 'activate_defense_mode':
            flash('Defense Mode activated. Apply stricter traffic controls in your demo response flow.', 'danger')
            return redirect(url_for('admin.threat_response'))

        if action == 'activate_normal_mode':
            flash('System returned to Normal Mode.', 'success')
            return redirect(url_for('admin.threat_response'))

        if action == 'activate_cooldown':
            cooldown_until = datetime.utcnow() + timedelta(minutes=10)

            existing = BlockedIP.query.filter_by(ip_hash="SYSTEM_COOLDOWN").first()
            if existing:
                existing.status = "blocked"
                existing.reason = "System cooldown activated by admin"
                existing.blocked_at = cooldown_until
                existing.attempt_count = 1
            else:
                cooldown_entry = BlockedIP(
                    ip_hash="SYSTEM_COOLDOWN",
                    reason="System cooldown activated by admin",
                    status="blocked",
                    attempt_count=1,
                    blocked_at=cooldown_until
                )
                db.session.add(cooldown_entry)

            db.session.commit()
            flash('10-minute system cooldown activated successfully.', 'warning')
            return redirect(url_for('admin.threat_response'))

        if action == 'enable_strict_rate_limit':
            flash('Strict rate limit enabled for demo response flow.', 'warning')
            return redirect(url_for('admin.threat_response'))

        if action == 'manual_block':
            manual_ip_hash = request.form.get('manual_ip_hash', '').strip()

            if not manual_ip_hash:
                flash('Fingerprint is required to block.', 'danger')
                return redirect(url_for('admin.threat_response'))

            existing = BlockedIP.query.filter_by(ip_hash=manual_ip_hash).first()
            if existing:
                existing.status = 'blocked'
                existing.reason = 'Manually blocked by admin from Threat Response Center'
                existing.blocked_at = datetime.utcnow()
                existing.attempt_count = max((existing.attempt_count or 0), 1)
            else:
                entry = BlockedIP(
                    ip_hash=manual_ip_hash,
                    reason='Manually blocked by admin from Threat Response Center',
                    status='blocked',
                    attempt_count=1,
                    blocked_at=datetime.utcnow()
                )
                db.session.add(entry)

            db.session.commit()
            flash('Fingerprint blocked successfully.', 'success')
            return redirect(url_for('admin.threat_response'))

        if action == 'reset_suspicious_counters':
            AttackLog.query.delete()
            db.session.commit()
            flash('All suspicious activity counters and attack logs have been reset.', 'success')
            return redirect(url_for('admin.threat_response'))

        if action == 'unblock_all_temporary':
            BlockedIP.query.delete()
            db.session.commit()
            flash('All blocked and blacklisted sources have been cleared.', 'success')
            return redirect(url_for('admin.threat_response'))

    snapshot = get_security_snapshot()

    total_incidents_today = AttackLog.query.filter(
        AttackLog.flagged == True,
        AttackLog.timestamp >= (datetime.utcnow() - timedelta(hours=24))
    ).count()

    blocked_sources_count = BlockedIP.query.filter(
        BlockedIP.status.in_(["blocked", "blacklisted"])
    ).count()

    recent_incidents_raw = AttackLog.query.filter(
        AttackLog.flagged == True
    ).order_by(
        AttackLog.timestamp.desc()
    ).limit(8).all()

    recent_incidents = []
    for item in recent_incidents_raw:
        recent_incidents.append({
            "endpoint": item.endpoint,
            "request_count": item.request_count,
            "timestamp": item.timestamp,
            "category": classify_reason(item.endpoint or "")
        })

    response_cards = [
        {
            "title": "Login Abuse",
            "description": "Repeated login failures or abusive login attempts detected in a short time.",
            "icon": "fas fa-user-lock"
        },
        {
            "title": "Signup Abuse",
            "description": "Repeated account creation attempts or register page refresh abuse.",
            "icon": "fas fa-user-plus"
        },
        {
            "title": "Event Registration Spam",
            "description": "Repeated event registration actions from the same source.",
            "icon": "fas fa-ticket-alt"
        },
        {
            "title": "Traffic Flood",
            "description": "High request bursts causing suspicious traffic spikes or flood behavior.",
            "icon": "fas fa-water"
        }
    ]

    return render_template(
        'admin/threat_response.html',
        snapshot=snapshot,
        total_incidents_today=total_incidents_today,
        blocked_sources_count=blocked_sources_count,
        recent_incidents=recent_incidents,
        response_cards=response_cards
    )


@bp.route('/blocked-ips', methods=['GET', 'POST'])
@login_required
@admin_required
def blocked_ips():
    if request.method == 'POST':
        action = request.form.get('action')
        ip_id = request.form.get('ip_id', type=int)

        if action == 'unblock':
            blocked_ip = BlockedIP.query.get_or_404(ip_id)
            ip_hash = blocked_ip.ip_hash

            AttackLog.query.filter_by(ip_hash=ip_hash).delete()

            db.session.delete(blocked_ip)
            db.session.commit()
            flash('IP unblocked and related attack logs cleared successfully!', 'success')

    page = request.args.get('page', 1, type=int)
    blocked_ips_list = BlockedIP.query.order_by(
        BlockedIP.blocked_at.desc()
    ).paginate(page=page, per_page=20)

    return render_template(
        'admin/blocked_ips.html',
        blocked_ips=blocked_ips_list
    )
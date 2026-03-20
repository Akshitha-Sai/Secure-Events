import hashlib
from functools import wraps
from flask import redirect, url_for, current_app
from flask_login import current_user
from flask_mail import Message
from extensions import db, mail
from models import BlockedIP, AttackLog, User
from datetime import datetime, timedelta
from sqlalchemy import func

# Simple in-memory cooldown for demo alerts
LAST_ALERT_SENT = {
    "safe": None,
    "defense": None
}

AUTH_REFRESH_LIMIT = 5
AUTH_REFRESH_WINDOW_SECONDS = 60
BLOCK_DURATION_MINUTES = 5

SYSTEM_COOLDOWN_KEY = "SYSTEM_COOLDOWN"
MANUAL_BLOCK_REASON_PREFIX = "Manually blocked by admin"


def utcnow():
    return datetime.utcnow()


def hash_ip(ip_address):
    return hashlib.sha256(ip_address.encode()).hexdigest()


def is_manual_or_system_entry(blocked_entry):
    if not blocked_entry:
        return False

    if blocked_entry.ip_hash == SYSTEM_COOLDOWN_KEY:
        return True

    reason = (blocked_entry.reason or "").strip()
    if reason.startswith(MANUAL_BLOCK_REASON_PREFIX):
        return True

    return False


def clear_expired_block(blocked_entry):
    """
    Returns True if IP is still blocked.
    Returns False if block expired and was removed.
    """
    if not blocked_entry or blocked_entry.status != "blocked":
        return False

    # system cooldown uses blocked_at as cooldown END time
    if blocked_entry.ip_hash == SYSTEM_COOLDOWN_KEY:
        if utcnow() >= blocked_entry.blocked_at:
            db.session.delete(blocked_entry)
            db.session.commit()
            return False
        return True

    blocked_at = blocked_entry.blocked_at
    expiry_time = blocked_at + timedelta(minutes=BLOCK_DURATION_MINUTES)

    if utcnow() > expiry_time:
        db.session.delete(blocked_entry)
        db.session.commit()
        return False

    return True


def check_ip_blocked(ip_address):
    ip_hash = hash_ip(ip_address)
    blocked = BlockedIP.query.filter_by(ip_hash=ip_hash).first()

    if not blocked:
        return False

    if blocked.status == "blocked":
        return clear_expired_block(blocked)

    return False


def monitor_auth_refresh(ip_address, endpoint):
    """
    If login/register page is refreshed more than 5 times in 60 seconds,
    block the IP for 5 minutes.
    """
    ip_hash = hash_ip(ip_address)

    blocked_entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()

    if blocked_entry and blocked_entry.status == "blocked":
        if clear_expired_block(blocked_entry):
            return False
        blocked_entry = None

    window_start = utcnow() - timedelta(seconds=AUTH_REFRESH_WINDOW_SECONDS)

    refresh_count = AttackLog.query.filter(
        AttackLog.ip_hash == ip_hash,
        AttackLog.endpoint == endpoint,
        AttackLog.timestamp >= window_start
    ).count()

    current_count = refresh_count + 1
    flagged = current_count > AUTH_REFRESH_LIMIT

    log_entry = AttackLog(
        ip_hash=ip_hash,
        endpoint=endpoint,
        request_count=1,
        flagged=flagged,
        timestamp=utcnow()
    )
    db.session.add(log_entry)
    db.session.commit()

    if current_count > AUTH_REFRESH_LIMIT:
        reason = f"Exceeded {AUTH_REFRESH_LIMIT} refreshes in {AUTH_REFRESH_WINDOW_SECONDS} seconds on {endpoint}"

        if blocked_entry:
            blocked_entry.status = "blocked"
            blocked_entry.reason = reason
            blocked_entry.blocked_at = utcnow()
            blocked_entry.attempt_count = max((blocked_entry.attempt_count or 0) + 1, 1)
        else:
            blocked_entry = BlockedIP(
                ip_hash=ip_hash,
                reason=reason,
                status="blocked",
                attempt_count=1,
                blocked_at=utcnow()
            )
            db.session.add(blocked_entry)

        db.session.commit()
        return False

    return True


def monitor_signup_submit(ip_address, endpoint):
    """
    Strict protection for account creation attempts.
    If same IP submits signup too many times in a short time,
    block temporarily.
    """
    ip_hash = hash_ip(ip_address)

    blocked_entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()

    if blocked_entry and blocked_entry.status == "blocked":
        if clear_expired_block(blocked_entry):
            return False
        blocked_entry = None

    window_start = utcnow() - timedelta(seconds=60)

    submit_count = AttackLog.query.filter(
        AttackLog.ip_hash == ip_hash,
        AttackLog.endpoint == endpoint,
        AttackLog.timestamp >= window_start
    ).count()

    current_count = submit_count + 1
    flagged = current_count > 3

    log_entry = AttackLog(
        ip_hash=ip_hash,
        endpoint=endpoint,
        request_count=1,
        flagged=flagged,
        timestamp=utcnow()
    )
    db.session.add(log_entry)
    db.session.commit()

    if current_count > 3:
        reason = f"Too many signup attempts on {endpoint} within 60 seconds"

        if blocked_entry:
            blocked_entry.status = "blocked"
            blocked_entry.reason = reason
            blocked_entry.blocked_at = utcnow()
            blocked_entry.attempt_count = max((blocked_entry.attempt_count or 0) + 1, 1)
        else:
            blocked_entry = BlockedIP(
                ip_hash=ip_hash,
                reason=reason,
                status="blocked",
                attempt_count=1,
                blocked_at=utcnow()
            )
            db.session.add(blocked_entry)

        db.session.commit()
        return False

    return True


def monitor_registration_submit(ip_address, endpoint):
    """
    Strict protection for registration form submissions.
    If same IP submits registration too many times in a short time,
    block temporarily.
    """
    ip_hash = hash_ip(ip_address)

    blocked_entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()

    if blocked_entry and blocked_entry.status == "blocked":
        if clear_expired_block(blocked_entry):
            return False
        blocked_entry = None

    window_start = utcnow() - timedelta(seconds=60)

    submit_count = AttackLog.query.filter(
        AttackLog.ip_hash == ip_hash,
        AttackLog.endpoint == endpoint,
        AttackLog.timestamp >= window_start
    ).count()

    current_count = submit_count + 1
    flagged = current_count > 3

    log_entry = AttackLog(
        ip_hash=ip_hash,
        endpoint=endpoint,
        request_count=1,
        flagged=flagged,
        timestamp=utcnow()
    )
    db.session.add(log_entry)
    db.session.commit()

    if current_count > 3:
        reason = f"Too many registration attempts on {endpoint} within 60 seconds"

        if blocked_entry:
            blocked_entry.status = "blocked"
            blocked_entry.reason = reason
            blocked_entry.blocked_at = utcnow()
            blocked_entry.attempt_count = max((blocked_entry.attempt_count or 0) + 1, 1)
        else:
            blocked_entry = BlockedIP(
                ip_hash=ip_hash,
                reason=reason,
                status="blocked",
                attempt_count=1,
                blocked_at=utcnow()
            )
            db.session.add(blocked_entry)

        db.session.commit()
        return False

    return True


def get_live_blocked_ips_count():
    """
    Count only real attack-related blocked or blacklisted entries.
    Ignore:
    - admin manual blocks
    - system cooldown
    """
    entries = BlockedIP.query.filter(
        BlockedIP.status.in_(["blocked", "blacklisted"])
    ).all()

    count = 0
    for entry in entries:
        if is_manual_or_system_entry(entry):
            continue
        count += 1

    return count


def get_defense_mode(total_requests, flagged_requests, blocked_ips_count):
    if total_requests <= 0:
        return "normal"

    flagged_ratio = (flagged_requests / total_requests) * 100

    if flagged_ratio >= 35 or blocked_ips_count >= 5 or flagged_requests >= 25:
        return "defense"

    if flagged_ratio >= 15 or blocked_ips_count >= 2 or flagged_requests >= 10:
        return "safe"

    return "normal"


def get_system_status_from_mode(mode, flagged_requests):
    if mode == "defense":
        return "under_attack"

    if mode == "safe" or flagged_requests > 0:
        return "suspicious"

    return "healthy"


def calculate_security_level(total_requests, flagged_requests, blocked_ips_count):
    if total_requests <= 0:
        return 100

    flagged_ratio = (flagged_requests / total_requests) * 100

    score = 100
    score -= int(flagged_ratio * 1.3)
    score -= blocked_ips_count * 6

    if score < 5:
        score = 5

    if score > 100:
        score = 100

    return score


def get_security_snapshot():
    last_24h = utcnow() - timedelta(hours=24)

    total_requests = AttackLog.query.filter(
        AttackLog.timestamp >= last_24h
    ).count()

    flagged_requests = AttackLog.query.filter(
        AttackLog.flagged == True,
        AttackLog.timestamp >= last_24h
    ).count()

    blocked_ips_count = get_live_blocked_ips_count()

    defense_mode = get_defense_mode(
        total_requests=total_requests,
        flagged_requests=flagged_requests,
        blocked_ips_count=blocked_ips_count
    )

    system_status = get_system_status_from_mode(
        mode=defense_mode,
        flagged_requests=flagged_requests
    )

    security_level = calculate_security_level(
        total_requests=total_requests,
        flagged_requests=flagged_requests,
        blocked_ips_count=blocked_ips_count
    )

    flagged_ratio = round(
        (flagged_requests / total_requests * 100) if total_requests > 0 else 0,
        2
    )

    return {
        "system_status": system_status,
        "defense_mode": defense_mode,
        "security_level": security_level,
        "total_requests_24h": total_requests,
        "flagged_requests_24h": flagged_requests,
        "blocked_ips": blocked_ips_count,
        "flagged_ratio": flagged_ratio
    }


def get_mode_thresholds():
    snapshot = get_security_snapshot()
    mode = snapshot["defense_mode"]

    if mode == "defense":
        return {
            "mode": "defense",
            "warning_threshold": 8,
            "ddos_threshold": 16
        }

    if mode == "safe":
        return {
            "mode": "safe",
            "warning_threshold": 12,
            "ddos_threshold": 24
        }

    return {
        "mode": "normal",
        "warning_threshold": 20,
        "ddos_threshold": 35
    }


def get_alert_recipients():
    explicit_recipient = current_app.config.get("MAIL_ALERT_RECIPIENT")
    if explicit_recipient:
        return [explicit_recipient]

    admin_emails = [
        admin.email
        for admin in User.query.filter_by(role="admin").all()
        if admin.email
    ]
    return admin_emails


def should_send_admin_alert(level, cooldown_seconds=180):
    now = utcnow()
    last_sent = LAST_ALERT_SENT.get(level)

    if last_sent is None:
        LAST_ALERT_SENT[level] = now
        return True

    if (now - last_sent).total_seconds() >= cooldown_seconds:
        LAST_ALERT_SENT[level] = now
        return True

    return False


def send_admin_security_alert(level, endpoint, ip_hash, request_count, reason):
    recipients = get_alert_recipients()
    if not recipients:
        return

    if not should_send_admin_alert(level):
        return

    snapshot = get_security_snapshot()

    try:
        msg = Message(
            subject=f"[Security Alert] {level.upper()} mode triggered",
            recipients=recipients
        )

        msg.html = f"""
        <h2>Security Alert Notification</h2>

        <p><b>Alert Level:</b> {level.upper()}</p>
        <p><b>System Status:</b> {snapshot['system_status'].replace('_', ' ').title()}</p>
        <p><b>Defense Mode:</b> {snapshot['defense_mode'].title()}</p>
        <p><b>Security Level:</b> {snapshot['security_level']}%</p>

        <hr>

        <p><b>Endpoint:</b> {endpoint}</p>
        <p><b>IP Hash:</b> {ip_hash[:16]}...</p>
        <p><b>Observed Request Count:</b> {request_count}</p>
        <p><b>Reason:</b> {reason}</p>

        <hr>

        <p><b>Total Requests (24h):</b> {snapshot['total_requests_24h']}</p>
        <p><b>Flagged Requests (24h):</b> {snapshot['flagged_requests_24h']}</p>
        <p><b>Blocked IPs:</b> {snapshot['blocked_ips']}</p>
        <p><b>Flagged Ratio:</b> {snapshot['flagged_ratio']}%</p>

        <br>
        <p>Campus Event Management Security Monitor</p>
        """

        mail.send(msg)
        print(f"ADMIN ALERT EMAIL SENT: {level.upper()} -> {recipients}")

    except Exception as e:
        print("ADMIN ALERT EMAIL ERROR:", str(e))


def log_request(ip_address, endpoint, method="GET"):
    """
    Log request and detect suspicious traffic using adaptive thresholds
    """
    if current_user.is_authenticated and current_user.is_admin():
        return True

    ip_hash = hash_ip(ip_address)

    blocked_entry = BlockedIP.query.filter_by(ip_hash=ip_hash).first()

    if blocked_entry and blocked_entry.status == "blocked":
        if clear_expired_block(blocked_entry):
            return False
        blocked_entry = None

    one_minute_ago = utcnow() - timedelta(minutes=1)

    recent_logs = AttackLog.query.filter(
        AttackLog.ip_hash == ip_hash,
        AttackLog.timestamp > one_minute_ago
    ).count()

    request_count = recent_logs + 1

    thresholds = get_mode_thresholds()
    warning_threshold = thresholds["warning_threshold"]
    ddos_threshold = thresholds["ddos_threshold"]
    current_mode = thresholds["mode"]

    flagged = request_count >= warning_threshold

    if request_count >= ddos_threshold:
        if blocked_entry:
            blocked_entry.attempt_count += 1
            blocked_entry.reason = (
                f"Adaptive defense triggered on {endpoint} "
                f"({current_mode} mode)"
            )
            blocked_entry.blocked_at = utcnow()

            if blocked_entry.attempt_count >= 2 or current_mode == "defense":
                blocked_entry.status = "blocked"
            else:
                blocked_entry.status = "blacklisted"

            db.session.commit()

            send_admin_security_alert(
                level=current_mode,
                endpoint=endpoint,
                ip_hash=ip_hash,
                request_count=request_count,
                reason=blocked_entry.reason
            )
        else:
            suspicious = BlockedIP(
                ip_hash=ip_hash,
                reason=f"Adaptive defense flagged traffic on {endpoint} ({current_mode} mode)",
                status="blacklisted",
                attempt_count=1,
                blocked_at=utcnow()
            )

            db.session.add(suspicious)
            db.session.commit()

            send_admin_security_alert(
                level=current_mode,
                endpoint=endpoint,
                ip_hash=ip_hash,
                request_count=request_count,
                reason=suspicious.reason
            )

        return False

    log_entry = AttackLog(
        ip_hash=ip_hash,
        endpoint=endpoint,
        request_count=1,
        flagged=flagged,
        timestamp=utcnow()
    )

    db.session.add(log_entry)
    db.session.commit()

    snapshot = get_security_snapshot()
    if flagged and snapshot["defense_mode"] in ("safe", "defense"):
        send_admin_security_alert(
            level=snapshot["defense_mode"],
            endpoint=endpoint,
            ip_hash=ip_hash,
            request_count=request_count,
            reason=f"Flagged request pattern detected on {endpoint}"
        )

    return True


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            return redirect(url_for("auth.admin_login"))
        return f(*args, **kwargs)
    return decorated_function


def detect_phishing(url):
    indicators = {
        "suspicious": 0,
        "reasons": []
    }

    import re

    ip_pattern = r"\d{1,3}(\.\d{1,3}){3}"

    if re.search(ip_pattern, url):
        indicators["suspicious"] += 2
        indicators["reasons"].append("Contains IP address")

    if "@" in url:
        indicators["suspicious"] += 2
        indicators["reasons"].append("Contains @ symbol")

    if url.count(".") > 3:
        indicators["suspicious"] += 1
        indicators["reasons"].append("Multiple subdomains")

    suspicious_keywords = [
        "verify",
        "confirm",
        "update",
        "login",
        "secure",
        "account"
    ]

    url_lower = url.lower()

    for word in suspicious_keywords:
        if word in url_lower:
            indicators["suspicious"] += 0.5

    if not url.startswith("https://"):
        indicators["suspicious"] += 0.5
        indicators["reasons"].append("No HTTPS")

    if indicators["suspicious"] >= 2:
        return "suspicious", indicators["reasons"]

    return "safe", indicators["reasons"]


def get_ip_risk_score(total_hits, flagged_hits, is_blocked=False):
    score = 100
    score -= flagged_hits * 12
    score -= max(total_hits - flagged_hits, 0) * 2

    if is_blocked:
        score -= 20

    if score < 0:
        score = 0

    if score > 100:
        score = 100

    return score


def get_risk_label(score):
    if score >= 80:
        return "safe"
    if score >= 60:
        return "slightly_suspicious"
    if score >= 40:
        return "highly_suspicious"
    if score >= 20:
        return "danger"
    return "alert"


def get_top_suspicious_actors(limit=5):
    last_24h = utcnow() - timedelta(hours=24)

    actor_rows = db.session.query(
        AttackLog.ip_hash,
        func.count(AttackLog.id).label("total_hits"),
        func.sum(
            db.case((AttackLog.flagged == True, 1), else_=0)
        ).label("flagged_hits")
    ).filter(
        AttackLog.timestamp >= last_24h
    ).group_by(
        AttackLog.ip_hash
    ).order_by(
        func.sum(db.case((AttackLog.flagged == True, 1), else_=0)).desc(),
        func.count(AttackLog.id).desc()
    ).limit(limit).all()

    blocked_map = {
        item.ip_hash: item
        for item in BlockedIP.query.filter(
            BlockedIP.status.in_(["blocked", "blacklisted"])
        ).all()
        if not is_manual_or_system_entry(item)
    }

    actors = []

    for row in actor_rows:
        ip_hash = row.ip_hash
        total_hits = int(row.total_hits or 0)
        flagged_hits = int(row.flagged_hits or 0)
        blocked_entry = blocked_map.get(ip_hash)
        is_blocked = blocked_entry is not None

        score = get_ip_risk_score(
            total_hits=total_hits,
            flagged_hits=flagged_hits,
            is_blocked=is_blocked
        )

        actors.append({
            "ip_hash": ip_hash,
            "short_ip": ip_hash[:12],
            "total_hits": total_hits,
            "flagged_hits": flagged_hits,
            "score": score,
            "risk_label": get_risk_label(score),
            "status": blocked_entry.status if blocked_entry else "active",
            "reason": blocked_entry.reason if blocked_entry else "Monitored traffic pattern"
        })

    return actors
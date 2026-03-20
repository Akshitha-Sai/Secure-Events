from flask import Blueprint, jsonify
from flask_login import login_required, current_user
from extensions import db
from models import AttackLog, BlockedIP, PhishingURL
from utils import admin_required, get_security_snapshot, get_top_suspicious_actors
from datetime import datetime, timedelta
from sqlalchemy import func

bp = Blueprint('api', __name__, url_prefix='/api')

@bp.route("/live-stats")
def live_stats():

    last_minute = datetime.utcnow() - timedelta(minutes=1)

    requests_last_minute = AttackLog.query.filter(
        AttackLog.timestamp >= last_minute
    ).count()

    flagged_last_minute = AttackLog.query.filter(
        AttackLog.flagged == True,
        AttackLog.timestamp >= last_minute
    ).count()

    return jsonify({
        "requests_last_minute": requests_last_minute,
        "flagged_last_minute": flagged_last_minute
    })

@bp.route('/traffic-data')
@login_required
@admin_required
def traffic_data():
    """Get traffic data for the last 60 minutes"""
    now = datetime.utcnow()
    data = []
    
    for i in range(59, -1, -1):
        timestamp = now - timedelta(minutes=i)
        minute_start = timestamp.replace(second=0, microsecond=0)
        minute_end = minute_start + timedelta(minutes=1)
        
        count = AttackLog.query.filter(
            AttackLog.timestamp >= minute_start,
            AttackLog.timestamp < minute_end
        ).count()
        
        data.append({
            'time': minute_start.strftime('%H:%M'),
            'requests': count,
            'timestamp': minute_start.isoformat()
        })
    
    return jsonify(data)

@bp.route('/ddos-stats')
@login_required
@admin_required
def ddos_stats():
    """Get DDoS statistics"""
    last_24h = datetime.utcnow() - timedelta(hours=24)
    
    # Count requests in last 24 hours
    total_requests = AttackLog.query.filter(AttackLog.timestamp >= last_24h).count()
    
    # Count flagged attacks
    flagged_attacks = AttackLog.query.filter(
        AttackLog.flagged == True,
        AttackLog.timestamp >= last_24h
    ).count()
    
    # Count blocked IPs
    blocked_ips_count = BlockedIP.query.count()
    
    return jsonify({
        'total_requests_24h': total_requests,
        'flagged_attacks_24h': flagged_attacks,
        'blocked_ips': blocked_ips_count,
        'percentage_flagged': round((flagged_attacks / total_requests * 100) if total_requests > 0 else 0, 2)
    })

@bp.route('/phishing-stats')
@login_required
@admin_required
def phishing_stats():
    """Get phishing detection statistics"""
    safe_count = PhishingURL.query.filter_by(detected_as='safe').count()
    suspicious_count = PhishingURL.query.filter_by(detected_as='suspicious').count()
    
    return jsonify({
        'safe': safe_count,
        'suspicious': suspicious_count,
        'total': safe_count + suspicious_count
    })

@bp.route('/request-timeline')
@login_required
@admin_required
def request_timeline():
    """Get request timeline data for charts"""
    now = datetime.utcnow()
    data = {}
    
    for hour in range(23, -1, -1):
        hour_time = now - timedelta(hours=hour)
        hour_start = hour_time.replace(minute=0, second=0, microsecond=0)
        hour_end = hour_start + timedelta(hours=1)
        
        normal_requests = AttackLog.query.filter(
            AttackLog.flagged == False,
            AttackLog.timestamp >= hour_start,
            AttackLog.timestamp < hour_end
        ).count()
        
        suspicious_requests = AttackLog.query.filter(
            AttackLog.flagged == True,
            AttackLog.timestamp >= hour_start,
            AttackLog.timestamp < hour_end
        ).count()
        
        key = hour_start.strftime('%H:%M')
        data[key] = {
            'normal': normal_requests,
            'suspicious': suspicious_requests
        }
    
    return jsonify(data)

@bp.route('/hourly-flagged')
@login_required
@admin_required
def hourly_flagged():
    """Get flagged request counts for each of the last 24 hours"""
    now = datetime.utcnow()
    data = []

    for hour in range(23, -1, -1):
        hour_time = now - timedelta(hours=hour)
        hour_start = hour_time.replace(minute=0, second=0, microsecond=0)
        hour_end = hour_start + timedelta(hours=1)

        flagged_count = AttackLog.query.filter(
            AttackLog.flagged == True,
            AttackLog.timestamp >= hour_start,
            AttackLog.timestamp < hour_end
        ).count()

        data.append({
            'time': hour_start.strftime('%H:%M'),
            'flagged': flagged_count
        })

    return jsonify(data)


@bp.route('/traffic-classification')
@login_required
@admin_required
def traffic_classification():
    """Get traffic classification breakdown for the last 24 hours"""
    last_24h = datetime.utcnow() - timedelta(hours=24)

    safe_requests = AttackLog.query.filter(
        AttackLog.flagged == False,
        AttackLog.timestamp >= last_24h
    ).count()

    suspicious_requests = AttackLog.query.filter(
        AttackLog.flagged == True,
        AttackLog.timestamp >= last_24h
    ).count()

    blocked_requests = BlockedIP.query.filter(
        BlockedIP.status.in_(['blocked', 'blacklisted'])
    ).count()

    return jsonify({
        'safe': safe_requests,
        'suspicious': suspicious_requests,
        'blocked': blocked_requests
    })

@bp.route('/system-status')
@login_required
@admin_required
def system_status():
    """Get current system intelligence snapshot"""
    snapshot = get_security_snapshot()
    return jsonify(snapshot)


@bp.route('/suspicious-actors-summary')
@login_required
@admin_required
def suspicious_actors_summary():
    """Get top suspicious actors for admin dashboard"""
    actors = get_top_suspicious_actors(limit=5)
    return jsonify(actors)
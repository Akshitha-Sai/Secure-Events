import os
from dotenv import load_dotenv
from flask import Flask, request, render_template
from config import config
from extensions import db, login_manager, mail
from models import BlockedIP
from utils import hash_ip, log_request, monitor_auth_refresh, clear_expired_block
from datetime import datetime, timedelta

load_dotenv()

BLOCK_DURATION_MINUTES = 5
COOLDOWN_DURATION_MINUTES = 10
SYSTEM_COOLDOWN_KEY = "SYSTEM_COOLDOWN"


def get_remaining_seconds_from_start(blocked_at, duration_minutes=BLOCK_DURATION_MINUTES):
    if not blocked_at:
        return duration_minutes * 60

    expiry_time = blocked_at + timedelta(minutes=duration_minutes)
    remaining = int((expiry_time - datetime.utcnow()).total_seconds())
    return max(0, remaining)


def get_remaining_seconds_from_end(end_time):
    if not end_time:
        return 0

    remaining = int((end_time - datetime.utcnow()).total_seconds())
    return max(0, remaining)


def is_system_cooldown_active():
    cooldown_entry = BlockedIP.query.filter_by(ip_hash=SYSTEM_COOLDOWN_KEY).first()

    if not cooldown_entry:
        return False, 0

    if cooldown_entry.status != "blocked":
        return False, 0

    cooldown_end = cooldown_entry.blocked_at

    if datetime.utcnow() >= cooldown_end:
        db.session.delete(cooldown_entry)
        db.session.commit()
        return False, 0

    return True, get_remaining_seconds_from_end(cooldown_end)

def get_remaining_seconds(blocked_at, duration_minutes=BLOCK_DURATION_MINUTES):
    if not blocked_at:
        return duration_minutes * 60

    expiry_time = blocked_at + timedelta(minutes=duration_minutes)
    remaining = int((expiry_time - datetime.utcnow()).total_seconds())

    return max(0, remaining)

def create_app(config_name=None):
    if config_name is None:
        config_name = os.getenv("ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config[config_name])

    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)

    from routes import auth_routes, student_routes, admin_routes, api_routes
    app.register_blueprint(auth_routes.bp)
    app.register_blueprint(student_routes.bp)
    app.register_blueprint(admin_routes.bp)
    app.register_blueprint(api_routes.bp)

    @app.route("/")
    def home():
        return render_template("home.html")

    @app.before_request
    def monitor_requests():
        forwarded_ip = request.headers.get("X-Forwarded-For")

        if forwarded_ip:
            client_ip = forwarded_ip.split(",")[0].strip()
        else:
            client_ip = request.remote_addr

        if not client_ip:
            return

        request_path = request.path or ""

        # -----------------------------------
        # ALWAYS ALLOW STATIC FILES
        # -----------------------------------
        if request_path.startswith("/static") or request_path == "/favicon.ico":
            return

        # -----------------------------------
        # ALWAYS ALLOW ADMIN ROUTES
        # -----------------------------------
        ADMIN_ALLOWED_PATHS = [
            "/admin/login",
            "/admin/dashboard",
            "/admin/ddos-monitoring",
            "/admin/threat-response",
            "/admin/blocked-ips",
            "/admin/events",
            "/admin/students",
            "/admin/registrations",
            "/api",
            "/logout",
        ]

        if any(request_path.startswith(path) for path in ADMIN_ALLOWED_PATHS):
            return

        # -----------------------------------
        # SYSTEM COOLDOWN CHECK
        # -----------------------------------
        cooldown_active, cooldown_remaining = is_system_cooldown_active()

        COOLDOWN_PROTECTED_PATHS = [
            "/login",
            "/register",
            "/student",
        ]

        if cooldown_active and any(request_path.startswith(path) for path in COOLDOWN_PROTECTED_PATHS):
            return render_template(
                "blocked.html",
                reason="System is temporarily paused by admin due to high traffic mitigation. Please try again after cooldown ends.",
                block_minutes=COOLDOWN_DURATION_MINUTES,
                remaining_seconds=cooldown_remaining
            ), 429

        # -----------------------------------
        # OPTIONAL LOCALHOST BYPASS
        # only skip general traffic logging,
        # not cooldown / not admin controls
        # -----------------------------------
        skip_general_monitoring = (
            config_name == "development"
            and client_ip in ("127.0.0.1", "::1")
            and not forwarded_ip
        )

        ip_hash = hash_ip(client_ip)
        blocked = BlockedIP.query.filter_by(ip_hash=ip_hash).first()

        # -----------------------------------
        # NORMAL BLOCK CHECK
        # -----------------------------------
        if blocked and blocked.status == "blocked" and blocked.ip_hash != SYSTEM_COOLDOWN_KEY:
            still_blocked = clear_expired_block(blocked)

            if still_blocked:
                remaining_seconds = get_remaining_seconds_from_start(
                    blocked.blocked_at,
                    BLOCK_DURATION_MINUTES
                )
                return render_template(
                    "blocked.html",
                    reason="Too many repeated requests were detected from your IP address.",
                    block_minutes=BLOCK_DURATION_MINUTES,
                    remaining_seconds=remaining_seconds
                ), 429

        # -----------------------------------
        # AUTH REFRESH PROTECTION
        # -----------------------------------
        AUTH_REFRESH_PATHS = ["/login", "/register"]

        if request_path in AUTH_REFRESH_PATHS and request.method == "GET":
            allowed = monitor_auth_refresh(client_ip, request_path)

            if not allowed:
                latest_block = BlockedIP.query.filter_by(ip_hash=ip_hash).first()
                remaining_seconds = get_remaining_seconds_from_start(
                    latest_block.blocked_at if latest_block else None,
                    BLOCK_DURATION_MINUTES
                )

                return render_template(
                    "blocked.html",
                    reason="You refreshed the login or register page too many times within a short time.",
                    block_minutes=BLOCK_DURATION_MINUTES,
                    remaining_seconds=remaining_seconds
                ), 429

            return

        # -----------------------------------
        # GENERAL TRAFFIC MONITOR
        # -----------------------------------
        if skip_general_monitoring:
            return

        allowed = log_request(client_ip, request_path, request.method)

        if not allowed:
            latest_block = BlockedIP.query.filter_by(ip_hash=ip_hash).first()
            remaining_seconds = get_remaining_seconds_from_start(
                latest_block.blocked_at if latest_block else None,
                BLOCK_DURATION_MINUTES
            )

            return render_template(
                "blocked.html",
                reason="The security monitor detected unusually high request activity.",
                block_minutes=BLOCK_DURATION_MINUTES,
                remaining_seconds=remaining_seconds
            ), 429

    @app.errorhandler(404)
    def not_found(error):
        return {"error": "Page not found"}, 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return {"error": "Internal server error"}, 500

    @app.context_processor
    def inject_user():
        from flask_login import current_user
        return {"current_user": current_user}

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
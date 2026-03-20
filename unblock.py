from app import create_app
from extensions import db
from models import BlockedIP, AttackLog

app = create_app()

with app.app_context():
    blocked_count = BlockedIP.query.delete()
    attack_log_count = AttackLog.query.delete()
    db.session.commit()

    print(f"Removed {blocked_count} blocked IP entries")
    print(f"Removed {attack_log_count} attack log entries")
from extensions import db, login_manager
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from datetime import datetime, timedelta, timezone
import random


class User(UserMixin, db.Model):
    """User model for both students and admin"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False,
        index=True
    )

    password_hash = db.Column(db.String(255), nullable=False)

    role = db.Column(
        db.String(20),
        nullable=False,
        default='student'
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    registrations = db.relationship(
        'Registration',
        backref='user',
        lazy='dynamic',
        cascade='all, delete-orphan'
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role == 'admin'

    def __repr__(self):
        return f'<User {self.name}>'


class Event(db.Model):
    """Event model"""
    __tablename__ = 'events'

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(200), nullable=False)

    description = db.Column(db.Text)

    event_date = db.Column(db.Date, nullable=False)

    event_time = db.Column(db.Time, nullable=False)

    venue = db.Column(db.String(200), nullable=False)

    club_name = db.Column(db.String(100), nullable=False)

    deadline = db.Column(db.DateTime, nullable=False)

    created_by = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    admin = db.relationship('User', backref='created_events')

    registrations = db.relationship(
        'Registration',
        backref='event',
        lazy='dynamic',
        cascade='all, delete-orphan'
    )

    def is_registration_open(self):
        now = datetime.now(timezone.utc)

        deadline = self.deadline

        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)

        return now < deadline

    def registration_count(self):
        return self.registrations.count()

    def __repr__(self):
        return f'<Event {self.title}>'


class Registration(db.Model):
    """Event registration model"""
    __tablename__ = 'registrations'

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False
    )

    event_id = db.Column(
        db.Integer,
        db.ForeignKey('events.id'),
        nullable=False
    )

    access_code = db.Column(
        db.String(20),
        unique=True,
        nullable=False,
        index=True
    )

    registered_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    ip_hash = db.Column(db.String(64))

    __table_args__ = (
        db.UniqueConstraint(
            'user_id',
            'event_id',
            name='unique_user_event'
        ),
    )

    @staticmethod
    def generate_access_code():
        """Generate unique EVT code"""

        while True:
            number = random.randint(100000, 999999)
            code = f"EVT-{number}"

            existing = Registration.query.filter_by(access_code=code).first()
            if not existing:
                return code

    def __repr__(self):
        return f'<Registration {self.access_code}>'


class AttackLog(db.Model):
    """Suspicious traffic logs"""

    __tablename__ = 'attack_logs'

    id = db.Column(db.Integer, primary_key=True)

    ip_hash = db.Column(
        db.String(64),
        nullable=False,
        index=True
    )

    endpoint = db.Column(
        db.String(200),
        nullable=False
    )

    request_count = db.Column(
        db.Integer,
        default=1
    )

    flagged = db.Column(
        db.Boolean,
        default=False
    )

    timestamp = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        index=True
    )

    def __repr__(self):
        return f'<AttackLog {self.ip_hash}>'

class BlockedIP(db.Model):
    """Suspicious and blocked IP addresses"""

    __tablename__ = 'blocked_ips'

    id = db.Column(db.Integer, primary_key=True)

    ip_hash = db.Column(
        db.String(64),
        unique=True,
        nullable=False,
        index=True
    )

    reason = db.Column(
        db.String(200),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        default='blacklisted'
    )

    attempt_count = db.Column(
        db.Integer,
        default=1
    )

    blocked_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    def is_expired(self):
        expiry_time = self.blocked_at + timedelta(minutes=10)
        return datetime.now(timezone.utc) > expiry_time

    def is_blocked(self):
        return self.status == "blocked"

    def __repr__(self):
        return f'<BlockedIP {self.ip_hash} - {self.status}>'


class PhishingURL(db.Model):
    """Phishing URL detection"""

    __tablename__ = 'phishing_urls'

    id = db.Column(db.Integer, primary_key=True)

    url = db.Column(
        db.String(500),
        nullable=False
    )

    detected_as = db.Column(
        db.String(20),
        nullable=False
    )

    checked_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        index=True
    )

    def __repr__(self):
        return f'<PhishingURL {self.url}>'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


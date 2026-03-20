#!/usr/bin/env python3
"""
Script to initialize database and create admin user
Supports both interactive local setup and env-based deployment setup
"""
import os
import sys
from app import create_app
from extensions import db
from models import User
from dotenv import load_dotenv

load_dotenv()


def init_database():
    """Initialize database tables"""
    app = create_app()

    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        print("✓ Database tables created successfully")


def create_admin_user():
    """Create admin user"""
    app = create_app()

    with app.app_context():
        # env-based admin creation first
        env_name = os.getenv("ADMIN_NAME", "Admin").strip()
        env_email = os.getenv("ADMIN_EMAIL", "").strip()
        env_password = os.getenv("ADMIN_PASSWORD", "").strip()

        if env_email and env_password:
            existing_admin = User.query.filter_by(email=env_email).first()
            if existing_admin:
                print(f"✓ Admin already exists: {env_email}")
                return

            admin_user = User(name=env_name, email=env_email, role="admin")
            admin_user.set_password(env_password)

            db.session.add(admin_user)
            db.session.commit()

            print("✓ Admin user created from environment variables")
            print(f"  Email: {env_email}")
            print("  Login at: /admin/login")
            return

        # fallback interactive local creation
        admin = User.query.filter_by(role='admin').first()
        if admin:
            print("✗ Admin user already exists")
            return

        print("\n--- Create Admin User ---")
        name = input("Admin name (default: Admin): ").strip() or "Admin"
        email = input("Admin email (default: admin@campusevents.com): ").strip() or "admin@campusevents.com"
        password = input("Admin password: ").strip()

        if not password:
            print("✗ Password cannot be empty")
            return

        if len(password) < 6:
            print("✗ Password must be at least 6 characters")
            return

        admin_user = User(name=name, email=email, role='admin')
        admin_user.set_password(password)

        db.session.add(admin_user)
        db.session.commit()

        print("✓ Admin user created successfully!")
        print(f"  Email: {email}")
        print("  Login at: /admin/login")


def add_sample_events():
    """Add sample events for testing"""
    app = create_app()

    with app.app_context():
        from models import Event
        from datetime import datetime, timedelta

        if Event.query.count() > 0:
            print("✗ Sample events already exist")
            return

        admin = User.query.filter_by(role='admin').first()
        if not admin:
            print("✗ No admin user found. Create admin first.")
            return

        print("\nAdding sample events...")

        now = datetime.utcnow()

        events = [
            Event(
                title="Tech Summit 2024",
                description="Annual technology summit featuring industry leaders and innovative projects",
                event_date=(now + timedelta(days=7)).date(),
                event_time=now.time(),
                venue="Main Auditorium",
                club_name="Tech Club",
                deadline=now + timedelta(days=5),
                created_by=admin.id
            ),
            Event(
                title="Cultural Festival",
                description="Celebrate campus culture with music, dance, and food",
                event_date=(now + timedelta(days=14)).date(),
                event_time=now.time(),
                venue="Campus Grounds",
                club_name="Cultural Club",
                deadline=now + timedelta(days=10),
                created_by=admin.id
            ),
            Event(
                title="Science Expo",
                description="Showcase of student science projects and research",
                event_date=(now + timedelta(days=21)).date(),
                event_time=now.time(),
                venue="Science Building",
                club_name="Science Club",
                deadline=now + timedelta(days=15),
                created_by=admin.id
            ),
        ]

        for event in events:
            db.session.add(event)

        db.session.commit()
        print(f"✓ Added {len(events)} sample events")


def main():
    print("=" * 50)
    print("Campus Events - Database Initialization")
    print("=" * 50)

    if len(sys.argv) > 1:
        command = sys.argv[1]
    else:
        print("\nAvailable commands:")
        print("  python create_admin.py init      - Initialize database")
        print("  python create_admin.py admin     - Create admin user")
        print("  python create_admin.py sample    - Add sample events")
        print("  python create_admin.py all       - Do all of the above")

        command = input("\nEnter command: ").strip().lower()

    if command == 'init' or command == 'all':
        init_database()

    if command == 'admin' or command == 'all':
        create_admin_user()

    if command == 'sample' or command == 'all':
        add_sample_events()

    print("\n" + "=" * 50)
    print("Setup complete!")
    print("=" * 50)


if __name__ == '__main__':
    main()
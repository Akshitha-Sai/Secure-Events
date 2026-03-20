#!/bin/bash
set -e

echo "Initializing database..."
python create_admin.py init

echo "Creating admin user if not exists..."
python create_admin.py admin

echo "Starting application..."
gunicorn "app:create_app()"
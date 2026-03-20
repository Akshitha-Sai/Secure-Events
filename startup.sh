#!/bin/bash
set -e

# Initialize database
python create_admin.py init

# Run the application
gunicorn app:create_app()

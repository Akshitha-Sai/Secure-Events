# Quick Start Guide - Campus Events System

Get the application running in 5 minutes!

## Prerequisites
- Python 3.10+
- PostgreSQL 12+
- pip

## Step 1: Setup Environment

```bash
# Clone or extract project
cd event-system

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Configure Database

```bash
# Create PostgreSQL database
createdb event_system

# Create .env file
cp .env.example .env

# Edit .env - Update DATABASE_URL:
# DATABASE_URL=postgresql://postgres:your_password@localhost:5432/event_system
```

## Step 3: Initialize Database

```bash
# This will:
# 1. Create all tables
# 2. Prompt you to create admin user
# 3. Add sample events

python create_admin.py all

# Or step by step:
python create_admin.py init      # Create tables
python create_admin.py admin     # Create admin user
python create_admin.py sample    # Add sample events
```

## Step 4: Run Application

```bash
python app.py
```

Application will start at: **http://localhost:5000**

## Step 5: Login & Explore

### Student Access
- **URL**: http://localhost:5000/register
- Create a student account
- Browse and register for events
- Check email for access codes

### Admin Access
- **URL**: http://localhost:5000/admin/login
- Use credentials created in Step 3
- Manage events, view registrations, monitor DDoS attacks

## Default Credentials (After Step 3)
- **Admin Email**: admin@campusevents.com
- **Admin Password**: (what you entered during setup)

## Common Issues & Solutions

### "Connection refused" - PostgreSQL
```bash
# Ensure PostgreSQL is running
# macOS: brew services start postgresql
# Windows: Start PostgreSQL service
# Linux: sudo service postgresql start
```

### "ModuleNotFoundError"
```bash
# Make sure virtual environment is activated
source venv/bin/activate  # or Windows command above

# Reinstall dependencies
pip install -r requirements.txt
```

### "Database does not exist"
```bash
# Create database
createdb event_system

# Re-run initialization
python create_admin.py all
```

### Port 5000 Already in Use
```bash
# Change port in app.py last line:
# app.run(debug=True, host='0.0.0.0', port=5001)
```

## Email Configuration (Optional)

To enable email notifications:

1. Set up Gmail app password
2. Update `.env`:
   ```
   MAIL_USERNAME=your-email@gmail.com
   MAIL_PASSWORD=your-app-password
   ```

## Testing DDoS Detection

```bash
# Install Selenium (optional)
pip install selenium webdriver-manager

# Run tests
python selenium_test.py --test all
```

## Project Structure

```
event-system/
├── app.py              # Main app
├── models.py           # Database models
├── routes/             # Route handlers
├── templates/          # HTML templates
├── static/             # CSS, JS
├── create_admin.py     # Setup script
└── requirements.txt    # Dependencies
```

## Key Features

✓ **Student Portal** - Register, browse events, get access codes
✓ **Admin Dashboard** - Manage events and users
✓ **Security** - DDoS detection, phishing URL analysis
✓ **Professional UI** - Modern, responsive design
✓ **Email Notifications** - Confirmation emails for registrations

## Next Steps

1. **Customize**: Edit CSS in `static/css/`
2. **Add Events**: Use admin panel at `/admin/events`
3. **Monitor Security**: Check DDoS dashboard at `/admin/ddos-monitoring`
4. **Deploy**: Follow README.md for production deployment

## Support

For detailed information, see: **README.md**

Enjoy your Campus Events System! 🎉

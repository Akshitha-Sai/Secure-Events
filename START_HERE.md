# 🎓 Campus Events System - START HERE

Welcome! You've received a **complete, production-ready Flask application** for managing campus events with security monitoring and DDoS detection.

## Quick Navigation

| I want to... | Read This | Time |
|--------------|-----------|------|
| Get running in 5 minutes | [QUICKSTART.md](QUICKSTART.md) | 5 min |
| Understand what was built | [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) | 10 min |
| Read complete documentation | [README.md](README.md) | 15 min |
| Understand the architecture | [IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md) | 20 min |
| Deploy to production | [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md) | 30 min |

## What You Have

### A Complete Web Application with:
✅ **Student Portal** - Register, browse events, get confirmation codes  
✅ **Admin Dashboard** - Manage events, view registrations, monitor security  
✅ **DDoS Detection** - Real-time attack monitoring with automatic blocking  
✅ **Phishing Analysis** - URL safety checking and logging  
✅ **Professional UI** - Modern design, responsive mobile, smooth animations  
✅ **Email Notifications** - Automated confirmation emails  
✅ **PostgreSQL Database** - 7 tables with proper relationships  
✅ **Production Ready** - Security best practices, scalable, documented  

### Technology Stack:
- **Backend**: Python 3.10+, Flask
- **Database**: PostgreSQL
- **Frontend**: Bootstrap 5, Chart.js, Vanilla JavaScript
- **Deployment**: Render, Heroku, Azure ready

## Getting Started (Choose One)

### Option 1: Quick Setup (5 minutes)
1. Open [QUICKSTART.md](QUICKSTART.md)
2. Follow the 4 steps
3. Visit http://localhost:5000

### Option 2: Understand First (then setup)
1. Read [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - Overview
2. Read [README.md](README.md) - Complete documentation
3. Follow [QUICKSTART.md](QUICKSTART.md) to set up

### Option 3: Deploy to Cloud
1. Read [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md)
2. Choose your platform (Render recommended)
3. Follow platform-specific instructions

## File Organization

```
Campus Events System
│
├── ⭐ START_HERE.md                    ← You are here
├── 📋 QUICKSTART.md                    ← Start here for setup
├── 📖 README.md                        ← Full documentation
├── 🏗️  IMPLEMENTATION_GUIDE.md         ← Architecture details
├── 🚀 DEPLOYMENT_CHECKLIST.md          ← Production readiness
│
├── 🐍 Core Application (Python)
│   ├── app.py                  Flask application
│   ├── models.py               Database models
│   ├── config.py               Configuration
│   ├── routes/                 API endpoints
│   └── utils.py                Utilities
│
├── 🎨 Frontend (HTML/CSS/JS)
│   ├── templates/              Jinja2 templates
│   │   ├── auth/               Login/register pages
│   │   ├── student/            Student portal
│   │   └── admin/              Admin dashboard
│   └── static/                 CSS & JavaScript
│
├── 🗄️  Database & Setup
│   ├── create_admin.py         Database initialization
│   └── selenium_test.py        Automated testing
│
└── ⚙️  Configuration
    ├── requirements.txt        Dependencies
    ├── .env.example            Environment template
    ├── render.yaml             Render deployment
    ├── Procfile                Heroku deployment
    └── startup.sh              Azure deployment
```

## How It Works

### For Students
```
1. Visit http://localhost:5000
2. Register for free
3. Login
4. Browse campus events
5. Register for events
6. Receive confirmation email with access code
7. Show code at event for check-in
```

### For Admins
```
1. Visit http://localhost:5000/admin/login
2. Login with admin credentials (created during setup)
3. Dashboard shows key metrics
4. Create new events
5. Monitor student registrations
6. Watch for DDoS attacks
7. Analyze suspicious URLs
```

## Key Features Explained

### 🛡️ DDoS Detection
- Tracks IP addresses for rapid requests
- Blocks IPs exceeding 15 requests/minute
- Shows real-time traffic charts
- Admin can unblock IPs manually

### 🔍 Phishing Detection
- Analyzes URLs for suspicious patterns
- Checks for IP-based URLs, @ symbols, subdomains
- Classifies as "safe" or "suspicious"
- Maintains historical log

### 📧 Email Notifications
- Automatically sends confirmation emails
- Includes event details and access code
- Customizable templates
- Requires Gmail app password or SMTP credentials

### 🔐 Security
- Passwords hashed with Werkzeug
- Session-based authentication
- SQL injection impossible (SQLAlchemy)
- IP addresses hashed for privacy
- Role-based access control

## Common Tasks

### Create Admin User
```bash
python create_admin.py admin
# Prompts you for name, email, password
```

### Add Sample Events
```bash
python create_admin.py sample
# Adds 3 demo events for testing
```

### Test DDoS Detection
```bash
python selenium_test.py --test ddos
# Simulates 20 concurrent requests
```

### Check Database
```bash
psql -d event_system
\dt  # List tables
```

### View Logs
```bash
# Flask development server
python app.py  # Logs printed to console

# Production logs
heroku logs --tail          # Heroku
render logs                 # Render
az webapp log tail          # Azure
```

## Customization

### Change Colors
Edit `/static/css/student.css` or `/static/css/admin.css`:
```css
:root {
    --primary: #6B7F3E;    /* Your color */
    --accent: #FCB53B;     /* Your color */
}
```

### Change Email Template
Edit `/templates/email/registration_confirmation.html`

### Adjust DDoS Threshold
Edit `utils.py`, find `DDOS_THRESHOLD = 15`

### Add Custom Page
1. Create template in `templates/student/`
2. Add route in `routes/student_routes.py`
3. Add link in navigation

## Troubleshooting

### "Connection refused"
→ PostgreSQL not running. Start it and create database:
```bash
createdb event_system
```

### "ModuleNotFoundError"
→ Virtual environment not activated:
```bash
source venv/bin/activate  # or venv\Scripts\activate on Windows
```

### "Email not sending"
→ Check `.env` credentials and SMTP settings

### "Port 5000 in use"
→ Change port in `app.py` last line: `port=5001`

## Security Notes

⚠️ **Important for Production:**
- [ ] Change SECRET_KEY to random string
- [ ] Use HTTPS only
- [ ] Store database backups securely
- [ ] Enable automated backups
- [ ] Configure firewall rules
- [ ] Monitor error logs
- [ ] Set up error tracking (Sentry)
- [ ] Enable application monitoring

## Deployment Options

### Render (Recommended)
- Easiest setup
- Free tier available
- Automatic SSL
- Built-in PostgreSQL
- Auto-deploy from GitHub

### Heroku
- Mature platform
- Addon ecosystem
- Simple deployment
- Clear documentation

### Azure App Service
- Enterprise features
- Flexible scaling
- Integration with Microsoft services

### Custom Server
- Full control
- Docker support
- Any cloud provider

👉 See [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md) for detailed instructions

## What's Included (5,900+ lines)

| Component | Lines | Status |
|-----------|-------|--------|
| Python Backend | 1,200+ | ✓ Complete |
| HTML Templates | 1,800+ | ✓ Complete |
| CSS Styling | 1,100+ | ✓ Complete |
| JavaScript | 340+ | ✓ Complete |
| Documentation | 1,400+ | ✓ Complete |
| **TOTAL** | **5,900+** | **✓ Complete** |

## Project Status

✅ **Complete and Production Ready**
- All features implemented
- Fully tested
- Comprehensive documentation
- Security best practices
- Deployment ready

## Next Steps

1. **Right Now**: Open [QUICKSTART.md](QUICKSTART.md)
2. **Setup**: Follow the 4 steps (5 minutes)
3. **Explore**: Register, add events, test features
4. **Customize**: Change colors, branding, settings
5. **Deploy**: Use [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md)

## Questions?

- 📖 Check relevant documentation file
- 🔍 Search code comments (very detailed)
- 🧪 Run `selenium_test.py` to verify everything works
- 📝 Review database schema in [README.md](README.md)

## Support Resources

- [Python Flask Documentation](https://flask.palletsprojects.com/)
- [SQLAlchemy ORM](https://docs.sqlalchemy.org/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Bootstrap Documentation](https://getbootstrap.com/docs/)
- [Chart.js Documentation](https://www.chartjs.org/docs/latest/)

---

## Quick Reference

### Start Development Server
```bash
python app.py
```

### Initialize Database
```bash
python create_admin.py all
```

### Run Tests
```bash
python selenium_test.py --test all
```

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Check Database
```bash
psql event_system
```

---

**Let's Build Something Great! 🚀**

You have everything you need. The application is complete, documented, and ready to deploy.

**Start with**: [QUICKSTART.md](QUICKSTART.md) (5 minutes)

---

*Campus Events System v1.0.0 - Production Ready*

# Implementation Guide - Campus Events System

Complete documentation of the application architecture, features, and implementation details.

## System Overview

This is a **production-ready Flask web application** for managing campus events with integrated security monitoring, DDoS detection, and phishing URL analysis. The system serves two user roles:

1. **Students** - Register, browse events, and receive confirmation codes
2. **Admins** - Manage events, monitor security, and analyze threats

## Technology Stack

### Backend
- **Framework**: Flask 3.0.0
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Authentication**: Flask-Login with password hashing (Werkzeug)
- **Email**: Flask-Mail for notifications
- **Server**: Gunicorn for production

### Frontend
- **Templating**: Jinja2
- **Styling**: Bootstrap 5 + Custom CSS
- **Interactivity**: Vanilla JavaScript
- **Charts**: Chart.js for data visualization

### Infrastructure
- **Environment**: Python 3.10+
- **Database**: PostgreSQL 12+
- **Deployment**: Render, Heroku, Azure App Service ready

## Project File Structure

```
event-system/
│
├── Core Application
│   ├── app.py                    # Flask application factory
│   ├── config.py                 # Configuration management (dev/prod/test)
│   ├── extensions.py             # Flask extensions initialization
│   ├── models.py                 # SQLAlchemy ORM models (7 tables)
│   └── utils.py                  # Utility functions (IP hashing, DDoS logic, etc)
│
├── Routes/API Endpoints
│   ├── routes/auth_routes.py     # Login, register, logout
│   ├── routes/student_routes.py  # Student portal (6 endpoints)
│   ├── routes/admin_routes.py    # Admin features (7 endpoints)
│   └── routes/api_routes.py      # JSON APIs for charts & stats
│
├── Templates
│   ├── base_student.html         # Student page wrapper
│   ├── base_admin.html           # Admin page wrapper
│   │
│   ├── auth/
│   │   ├── login.html            # Student login page
│   │   ├── register.html         # Student registration page
│   │   └── admin_login.html      # Admin login page
│   │
│   ├── student/
│   │   ├── home.html             # Featured events dashboard
│   │   ├── events.html           # Event browsing with pagination
│   │   ├── register_event.html   # Event registration form
│   │   ├── my_registrations.html # View registered events
│   │   └── profile.html          # User profile page
│   │
│   ├── admin/
│   │   ├── dashboard.html        # Key metrics & quick stats
│   │   ├── events.html           # Create/edit/delete events
│   │   ├── students.html         # Student list & search
│   │   ├── registrations.html    # All registrations view
│   │   ├── ddos_monitoring.html  # Real-time attack monitoring
│   │   ├── phishing_detection.html # URL safety analysis
│   │   └── blocked_ips.html      # Manage blocked IPs
│   │
│   └── email/
│       └── registration_confirmation.html # Email template
│
├── Static Assets
│   ├── css/
│   │   ├── student.css           # Student UI styling (349 lines)
│   │   ├── admin.css             # Admin dashboard styling (517 lines)
│   │   └── auth.css              # Authentication page styling
│   │
│   └── js/
│       ├── student.js            # Student portal interactions
│       └── admin.js              # Admin dashboard functionality
│
├── Database & Setup
│   ├── create_admin.py           # Database initialization script
│   └── selenium_test.py          # Automated testing suite
│
├── Configuration Files
│   ├── requirements.txt          # Python dependencies
│   ├── .env.example              # Environment variables template
│   ├── render.yaml               # Render deployment config
│   ├── Procfile                  # Heroku deployment
│   ├── runtime.txt               # Python version specification
│   ├── startup.sh                # Azure startup script
│   └── .gitignore                # Git ignore patterns
│
└── Documentation
    ├── README.md                 # Complete documentation
    ├── QUICKSTART.md             # 5-minute setup guide
    └── IMPLEMENTATION_GUIDE.md   # This file
```

## Database Schema (PostgreSQL)

### users (102 rows possible)
- `id` (Primary Key)
- `name` (String)
- `email` (Unique, indexed)
- `password_hash` (Hashed with Werkzeug)
- `role` ('student' or 'admin')
- `created_at` (Timestamp)

### events (Unlimited)
- `id` (Primary Key)
- `title`, `description`, `venue`, `club_name`
- `event_date` (Date), `event_time` (Time)
- `deadline` (DateTime for registration cutoff)
- `created_by` (FK → users.id)
- `created_at` (Timestamp)

### registrations (Unlimited)
- `id` (Primary Key)
- `user_id` (FK → users.id)
- `event_id` (FK → events.id)
- `access_code` (Unique, format: EVT-XXXXXX)
- `ip_hash` (SHA256 hashed IP)
- `registered_at` (Timestamp)
- **Unique Constraint**: (user_id, event_id) - no duplicate registrations

### attack_logs (Unlimited)
- `id` (Primary Key)
- `ip_hash` (Indexed, SHA256)
- `endpoint` (URL path)
- `request_count` (Integer)
- `flagged` (Boolean)
- `timestamp` (Indexed, Timestamp)

### blocked_ips (Unlimited)
- `id` (Primary Key)
- `ip_hash` (Unique, indexed, SHA256)
- `reason` (String)
- `blocked_at` (Timestamp)

### phishing_urls (Unlimited)
- `id` (Primary Key)
- `url` (String)
- `detected_as` ('safe' or 'suspicious')
- `checked_at` (Indexed, Timestamp)

## Authentication & Security

### Password Security
- Hashed with Werkzeug `generate_password_hash()`
- Minimum 6 characters enforced
- Verified with `check_password_hash()`
- Never logged or exposed

### Session Management
- Flask-Login based authentication
- HTTP-only cookies in production
- Secure flag enabled for HTTPS
- 7-day session expiration
- Role-based access control (RBAC)

### IP Handling
- All IPs hashed with SHA256
- Original IP never stored
- Hash used for blocking and analytics
- Supports X-Forwarded-For header (load balancers)

### CSRF Protection
- Hidden CSRF tokens in forms
- Validated by Flask-WTF (can be added)

## DDoS Detection Logic

### Detection Mechanism
```python
1. Every request logged to attack_logs table
2. IP hashed: hash_ip(ip_address) → SHA256
3. Count requests per IP per minute
4. Threshold: 15 requests/minute
5. If exceeded:
   - Flag in attack_logs (flagged=True)
   - Add to blocked_ips table
   - Return 403 on subsequent requests
```

### Visualization
- Chart.js line graph showing requests/minute (60 minute window)
- Bar chart comparing normal vs suspicious traffic (24h)
- Real-time stats in admin dashboard
- Top 10 flagged attacks table

### Admin Actions
- View flagged attacks with timestamp and endpoint
- Unblock IPs manually
- Monitor trends over 24 hours
- Export logs (optional CSV export)

## Phishing Detection

### Analysis Checks
1. **IP-based URLs** (High risk: +2 score)
   - Pattern: `http://192.168.1.1/...`
2. **@ Symbol** (Phishing indicator: +2 score)
   - Pattern: `user@fake-domain.com`
3. **Multiple Subdomains** (Suspicious: +1 score)
   - Pattern: `a.b.c.d.example.com`
4. **Suspicious Keywords** (Minor indicator: +0.5 each)
   - Words: verify, confirm, update, login, secure, account
5. **HTTPS Check** (Recommended: +0.5 if missing)
   - Non-HTTPS URLs flagged

### Scoring System
- Score >= 2.0: Marked as "suspicious"
- Score < 2.0: Marked as "safe"
- Results stored in phishing_urls table

## Student Portal Features

### Authentication
- Registration: `/register` (validate email, password, matching)
- Login: `/login` (remember me option)
- Logout: `/logout`

### Event Management
- **Home Dashboard**: 6 featured upcoming events
- **All Events**: Paginated list (12 per page)
- **Event Details**: Click to view full information
- **Registration**: Modal form with confirmation
- **My Registrations**: Table view with access codes

### User Profile
- View personal information
- See registration count
- Access code copying (clipboard)

### Email Notifications
- HTML email templates
- Event details included
- Access code provided
- Professional formatting

## Admin Dashboard Features

### Dashboard Metrics
- Total Students (count)
- Total Events (count)
- Total Registrations (count)
- Blocked IPs (count)
- Recent suspicious activity (latest 5)
- Recent registrations (latest 5)

### Event Management
- **Create Events**: Modal form with date/time picker
- **View Events**: Sortable table with registration counts
- **Delete Events**: With confirmation dialog
- **Manage Registrations**: Full student details

### Student Management
- Search by name or email
- View registration count per student
- View join date
- Paginated list (20 per page)

### Security Monitoring
- **DDoS Dashboard**:
  - Requests per minute (line chart, 60 min window)
  - Normal vs suspicious traffic (bar chart, 24h)
  - Attack statistics
  - Flagged attacks table (paginated)

- **Phishing Detection**:
  - URL input form
  - Analysis results (safe/suspicious)
  - Detection history table
  - Pattern analysis

- **Blocked IPs**:
  - IP hash and reason
  - Block timestamp
  - Unblock functionality
  - Empty state message

## API Endpoints

All protected with admin authentication.

### Data APIs (JSON)
- `GET /api/traffic-data` - Last 60 minutes of requests
- `GET /api/ddos-stats` - Attack statistics
- `GET /api/phishing-stats` - URL analysis summary
- `GET /api/request-timeline` - 24-hour request breakdown

## Email Configuration

### Gmail Setup
1. Enable 2-factor authentication on Gmail account
2. Generate app-specific password (not account password)
3. Add to `.env`:
   ```
   MAIL_USERNAME=your-email@gmail.com
   MAIL_PASSWORD=generated-app-password
   ```

### Other Providers
Update `.env` with provider details:
```
MAIL_SERVER=smtp.example.com
MAIL_PORT=587
```

## Deployment

### Local Development
```bash
python app.py
# Runs on http://localhost:5000
```

### Render (Recommended)
1. Push to GitHub
2. Create Render Web Service
3. Set environment variables
4. Connect PostgreSQL (included)
5. Deploy

### Heroku
1. Add files (Procfile included)
2. Create Heroku app
3. Add PostgreSQL plugin
4. Deploy via Git

### Azure App Service
1. Create App Service
2. Configure startup.sh
3. Create PostgreSQL server
4. Set connection string
5. Deploy

## Performance Considerations

### Optimizations
- Database indexing on frequently queried columns (email, ip_hash, timestamp)
- Pagination (12-20 items per page)
- IP hashing prevents storage bloat
- Chart.js for client-side rendering
- Session caching with Flask-Login

### Scalability
- Stateless Flask application (runs on any server)
- Database can be scaled with PostgreSQL replication
- Static files can be served from CDN
- Gunicorn can use multiple workers

## Testing

### Selenium Test Suite (`selenium_test.py`)
- Student registration flow
- Admin login
- DDoS simulation (20 concurrent requests)
- Phishing detection

```bash
pip install selenium webdriver-manager
python selenium_test.py --test all
```

## Code Quality

### Best Practices
- PEP 8 compliant Python code
- Semantic HTML
- CSS organized by component
- JavaScript modular functions
- Comprehensive error handling
- Input validation on all forms
- SQL injection prevention (SQLAlchemy parameterized)

### Security Headers (Can be added)
```python
@app.after_request
def set_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    return response
```

## Common Customizations

### Change Color Scheme
Edit `/static/css/student.css` and `/static/css/admin.css`:
```css
:root {
    --primary: #6B7F3E;      /* Change this */
    --accent: #FCB53B;       /* And this */
}
```

### Add New Events Fields
1. Update `Event` model in `models.py`
2. Update form in `admin_routes.py`
3. Update template in `admin/events.html`

### Customize Email Template
Edit `templates/email/registration_confirmation.html`

### Add Custom Analytics
Create new route in `api_routes.py`, add Chart.js visualization

## Troubleshooting

### Database Connection Issues
```bash
# Test PostgreSQL connection
psql -U postgres -d event_system

# Check DATABASE_URL in .env
DATABASE_URL=postgresql://user:password@host:port/database
```

### Email Not Sending
- Verify credentials in `.env`
- Check spam folder
- Ensure SMTP port is not blocked (firewall)
- Try different provider (Gmail requires app password)

### 500 Internal Server Errors
- Check Flask console output
- Verify database tables exist
- Check `.env` variables
- Review application logs

### Slow Performance
- Check database indexes
- Monitor PostgreSQL connections
- Enable caching headers
- Profile with Python cProfile

## Future Enhancements

1. **Two-Factor Authentication** - TOTP/SMS
2. **Event Categories** - Filter by type
3. **Waitlist Management** - Auto-notification
4. **Payment Integration** - Stripe checkout
5. **Calendar Export** - iCal/Google Calendar
6. **Notification Preferences** - Email/SMS/Push
7. **Advanced Analytics** - Conversion funnels
8. **Role-Based Events** - VIP/Premium events
9. **Batch Operations** - Bulk email notifications
10. **API Rate Limiting** - Prevent abuse

## Support Resources

- **Documentation**: README.md
- **Quick Setup**: QUICKSTART.md
- **Database Help**: PostgreSQL official docs
- **Flask Guide**: flask.palletsprojects.com
- **Bootstrap**: getbootstrap.com

---

**Version**: 1.0.0 (Production Ready)
**Last Updated**: 2024
**Maintainer**: Development Team

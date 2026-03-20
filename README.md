# Campus Events - Event Management & Security System

A production-ready Flask web application for managing campus events with integrated DDoS detection, phishing URL detection, and comprehensive security monitoring.

## Features

### Student Portal
- User registration and authentication
- Browse and search upcoming events
- Register for events with automatic access code generation
- View registration history
- Email confirmation notifications
- Clean, modern, responsive UI

### Admin Control Center
- Secure admin authentication
- Dashboard with key metrics
- Create, edit, and delete events
- View student registrations and profiles
- DDoS attack detection and monitoring
- Phishing URL detection and analysis
- IP blocking and management
- Real-time traffic charts
- Comprehensive logging and analytics

### Security Features
- IP-based DDoS detection (threshold: 15 requests/minute)
- Automatic IP blocking and logging
- Phishing URL analysis with pattern detection
- Password hashing with Werkzeug
- Session-based authentication
- CSRF protection
- Role-based access control
- Secure database architecture

## Tech Stack

- **Backend**: Python 3.10+, Flask
- **Database**: PostgreSQL (SQLAlchemy ORM)
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Charts**: Chart.js
- **Email**: Flask-Mail
- **Security**: Werkzeug, Flask-Login

## Installation & Setup

### Prerequisites
- Python 3.10 or higher
- PostgreSQL 12 or higher
- pip (Python package manager)

### 1. Clone Repository
```bash
git clone <repository-url>
cd event-system
```

### 2. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
```bash
cp .env.example .env
```

Edit `.env` with your configuration:
```env
ENV=development
SECRET_KEY=your-secret-key-here
DATABASE_URL=postgresql://user:password@localhost:5432/event_system
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
```

### 5. Create PostgreSQL Database
```bash
createdb event_system
```

### 6. Initialize Database
```bash
python create_admin.py all
```

This will:
- Create database tables
- Prompt you to create admin user
- Add sample events for testing

### 7. Run Application
```bash
python app.py
```

Application will be available at `http://localhost:5000`

## Usage

### Student Features
1. Register at `/register`
2. Login at `/login`
3. Browse events at `/student/events`
4. Register for events and receive access codes via email
5. View registrations at `/student/my-registrations`

### Admin Features
1. Login at `/admin/login` (default: admin@campusevents.com)
2. **Dashboard**: View statistics and recent activity
3. **Events**: Create, edit, and manage events
4. **Students**: View registered students and search
5. **Registrations**: View all event registrations
6. **DDoS Monitoring**: Monitor traffic and blocked IPs
7. **Phishing Detection**: Analyze URLs for safety
8. **Blocked IPs**: Manage IP blocking

## API Endpoints

### Protected Admin Endpoints
- `GET /api/traffic-data` - Last 60 minutes of traffic
- `GET /api/ddos-stats` - DDoS statistics
- `GET /api/phishing-stats` - Phishing detection stats
- `GET /api/request-timeline` - 24-hour request timeline

## Database Schema

### Users Table
- User ID, Name, Email, Password Hash, Role, Timestamp

### Events Table
- Event ID, Title, Description, Date, Time, Venue, Club Name, Deadline, Creator ID

### Registrations Table
- Registration ID, User ID, Event ID, Access Code, IP Hash, Timestamp

### Attack Logs Table
- Log ID, IP Hash, Endpoint, Request Count, Flagged Flag, Timestamp

### Blocked IPs Table
- Block ID, IP Hash, Reason, Blocked At

### Phishing URLs Table
- URL ID, URL, Detection Result, Timestamp

## DDoS Detection Logic

The system monitors request patterns and:
1. Logs every request with IP hash
2. Counts requests per IP per minute
3. Flags IPs exceeding 15 requests/minute
4. Automatically blocks flagged IPs
5. Admin can review and unblock IPs
6. Traffic visualization in admin dashboard

## Phishing Detection

URL analysis checks for:
- IP-based URLs (high risk)
- @ symbol presence (phishing indicator)
- Multiple subdomains
- Suspicious keywords
- Lack of HTTPS

## Email Configuration

### Gmail Setup
1. Enable 2-factor authentication
2. Generate app password
3. Use app password in `.env` MAIL_PASSWORD

### Other Email Providers
Update MAIL_SERVER and MAIL_PORT in `.env`

## Deployment

### Render (Recommended)
1. Push code to GitHub
2. Create new Render Web Service
3. Set environment variables
4. Connect PostgreSQL database
5. Deploy

### Azure App Service
1. Create App Service
2. Configure PostgreSQL server
3. Set environment variables
4. Deploy via Git or ZIP

### Environment Variables (Production)
```env
ENV=production
SECRET_KEY=<strong-random-key>
DATABASE_URL=postgresql://<user>:<password>@<host>:<port>/<db>
MAIL_USERNAME=<email>
MAIL_PASSWORD=<password>
```

## Project Structure

```
event-system/
├── app.py                 # Main Flask application
├── config.py             # Configuration management
├── models.py             # Database models
├── extensions.py         # Flask extensions
├── utils.py              # Utility functions
├── create_admin.py       # Database initialization
├── routes/
│   ├── auth_routes.py    # Authentication
│   ├── student_routes.py # Student portal
│   ├── admin_routes.py   # Admin features
│   └── api_routes.py     # API endpoints
├── templates/
│   ├── base_student.html # Student base template
│   ├── base_admin.html   # Admin base template
│   ├── auth/             # Login/register templates
│   ├── student/          # Student pages
│   ├── admin/            # Admin pages
│   └── email/            # Email templates
├── static/
│   ├── css/              # Stylesheets
│   └── js/               # JavaScript files
├── requirements.txt      # Python dependencies
├── .env.example         # Environment template
└── README.md            # This file
```

## Security Best Practices

1. **Password Security**
   - Minimum 6 characters
   - Hashed with Werkzeug
   - Never logged or exposed

2. **Session Management**
   - HTTP-only cookies
   - Secure flag in production
   - 7-day expiration

3. **Database Security**
   - Parameterized queries (SQLAlchemy)
   - No hardcoded credentials
   - IP hashing for privacy

4. **Access Control**
   - Role-based permissions
   - Admin-only endpoints protected
   - Student-only features secured

## Troubleshooting

### Database Connection Error
```bash
# Check PostgreSQL is running
psql -U postgres -d event_system
```

### Email Not Sending
- Verify MAIL credentials in `.env`
- Check firewall/ISP blocking SMTP
- Use Gmail app password (not account password)

### 500 Internal Server Error
- Check Flask logs: `python app.py` output
- Verify database is initialized
- Check `.env` variables are set

## Support & Contributing

For issues or improvements, please contact the development team.

## License

This project is proprietary and confidential.

## Version

Version 1.0.0 - Production Ready

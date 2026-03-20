# Deployment Checklist - Campus Events System

Complete checklist for deploying to production environments.

## Pre-Deployment

### Code Review
- [ ] All routes protected with authentication
- [ ] Admin routes use `@admin_required` decorator
- [ ] No hardcoded credentials in code
- [ ] All `.env` variables documented
- [ ] Error handlers implemented (404, 500)
- [ ] CSRF tokens in all forms
- [ ] Input validation on all endpoints

### Testing
- [ ] Unit tests pass
- [ ] Selenium tests successful
- [ ] DDoS detection working
- [ ] Phishing detection working
- [ ] Email notifications sending
- [ ] All database operations verified

### Security Review
- [ ] Passwords hashed with Werkzeug
- [ ] IPs hashed before storage
- [ ] SQL injection impossible (SQLAlchemy)
- [ ] XSS prevented (Jinja2 escaping)
- [ ] HTTPS enforced (production)
- [ ] Session cookies secure
- [ ] Sensitive data not logged

### Documentation
- [ ] README.md complete
- [ ] QUICKSTART.md accurate
- [ ] IMPLEMENTATION_GUIDE.md updated
- [ ] Environment variables documented
- [ ] Database schema documented

## Environment Setup

### Local Environment Variables
```
□ Copy .env.example to .env
□ Update DATABASE_URL
□ Set SECRET_KEY (random string)
□ Configure MAIL_* variables
□ Test with `python app.py`
```

### Production Environment Variables
```
□ ENV=production
□ SECRET_KEY=<strong-random-key>
□ DATABASE_URL=postgresql://<prod-user>:<prod-pass>@<prod-host>:<port>/<db>
□ MAIL_SERVER=<production-smtp>
□ MAIL_PORT=<smtp-port>
□ MAIL_USERNAME=<production-email>
□ MAIL_PASSWORD=<production-password>
```

## Database Setup

### PostgreSQL Preparation
- [ ] PostgreSQL 12+ installed
- [ ] Database created: `createdb event_system`
- [ ] Database user created with proper permissions
- [ ] Backup strategy planned
- [ ] Connection pooling configured (PgBouncer/RDS Proxy)

### Database Initialization
```bash
□ Run: python create_admin.py init
□ Create admin user: python create_admin.py admin
□ Add sample data (optional): python create_admin.py sample
□ Verify tables created: psql -d event_system -c "\dt"
□ Check constraints: psql -d event_system -c "\d events"
```

### Production Database
- [ ] Automated backups enabled (daily minimum)
- [ ] Point-in-time recovery configured
- [ ] Read replicas set up (if scaling)
- [ ] Slow query logging enabled
- [ ] Connection limits configured
- [ ] SSL/TLS enabled for connections

## Deployment Platform Specific

### Render.com Deployment

1. **Create Web Service**
   - [ ] Connect GitHub repository
   - [ ] Select Python runtime
   - [ ] Set build command: `pip install -r requirements.txt`
   - [ ] Set start command: `gunicorn app:create_app()`

2. **Create PostgreSQL Database**
   - [ ] Create Render PostgreSQL database
   - [ ] Copy DATABASE_URL

3. **Set Environment Variables**
   - [ ] Copy all variables from Production Environment section above
   - [ ] DATABASE_URL from PostgreSQL service
   - [ ] SECRET_KEY (generate with `openssl rand -hex 32`)
   - [ ] MAIL variables

4. **Deploy**
   - [ ] Push to GitHub (triggers auto-deploy)
   - [ ] Check build logs
   - [ ] Verify database initialization
   - [ ] Test all routes

### Heroku Deployment

1. **Install & Login**
   ```bash
   □ heroku login
   □ heroku create event-system-prod
   ```

2. **Add PostgreSQL**
   ```bash
   □ heroku addons:create heroku-postgresql:standard-0 -a event-system-prod
   □ heroku config -a event-system-prod  (note DATABASE_URL)
   ```

3. **Set Config Variables**
   ```bash
   □ heroku config:set SECRET_KEY=<random> -a event-system-prod
   □ heroku config:set ENV=production -a event-system-prod
   □ heroku config:set MAIL_USERNAME=<email> -a event-system-prod
   □ heroku config:set MAIL_PASSWORD=<password> -a event-system-prod
   ```

4. **Deploy**
   ```bash
   □ git push heroku main
   □ heroku logs --tail -a event-system-prod
   ```

5. **Initialize Database**
   ```bash
   □ heroku run python create_admin.py init -a event-system-prod
   □ heroku run python create_admin.py admin -a event-system-prod
   ```

### Azure App Service Deployment

1. **Create App Service**
   - [ ] Create Resource Group
   - [ ] Create App Service (Linux, Python 3.11)
   - [ ] Create PostgreSQL Server
   - [ ] Create App Service Plan

2. **Configure Application**
   - [ ] Upload/deploy code
   - [ ] Set Startup Command: `sh startup.sh`
   - [ ] Enable HTTPs Only

3. **Configure Database**
   - [ ] Create PostgreSQL database
   - [ ] Create database user
   - [ ] Configure firewall rules
   - [ ] Get connection string

4. **Set Environment Variables**
   - [ ] App Settings: Set all variables
   - [ ] Connection Strings: PostgreSQL URL
   - [ ] App Settings > "Always On" = enabled

5. **Deploy & Test**
   - [ ] Deploy application
   - [ ] Check Application Insights logs
   - [ ] Initialize database
   - [ ] Test endpoints

## Post-Deployment Verification

### Functionality Tests
- [ ] Student registration works
- [ ] Student login works
- [ ] Event listing displays correctly
- [ ] Event registration creates access code
- [ ] Admin login works
- [ ] Admin can create events
- [ ] DDoS detection logs requests
- [ ] Email notifications send (check logs)

### Security Tests
- [ ] HTTPS enforced (non-HTTPS redirects)
- [ ] Session cookies are secure
- [ ] Admin endpoints require authentication
- [ ] Student data is isolated
- [ ] Passwords not exposed in logs
- [ ] SQL injection attempts fail safely

### Performance Tests
- [ ] Page load time < 2 seconds
- [ ] Database queries optimized
- [ ] Static assets cached
- [ ] Chart.js renders smoothly
- [ ] Search/filter functions fast

### Monitoring Setup
- [ ] Application logs configured
- [ ] Error tracking enabled (Sentry)
- [ ] Performance monitoring active (New Relic/DataDog)
- [ ] Uptime monitoring configured
- [ ] Email alerts configured
- [ ] Database monitoring enabled

## SSL/HTTPS Configuration

### Certificate Setup
- [ ] Domain registered
- [ ] DNS configured
- [ ] SSL certificate obtained (Let's Encrypt)
- [ ] Certificate installed
- [ ] Certificate auto-renewal configured
- [ ] HTTPS forced in Flask

```python
# Add to app.py
@app.before_request
def before_request():
    if os.getenv('ENV') == 'production':
        if not request.is_secure and not request.headers.get('X-Forwarded-Proto') == 'https':
            return redirect(request.url.replace('http://', 'https://', 1), code=301)
```

## Email Configuration Verification

### Gmail Setup
- [ ] 2-Factor authentication enabled
- [ ] App password generated (16 characters)
- [ ] MAIL_USERNAME = your-email@gmail.com
- [ ] MAIL_PASSWORD = 16-character app password
- [ ] Test email sent successfully

### Domain Email Setup
- [ ] SPF record configured
- [ ] DKIM record configured
- [ ] DMARC record configured
- [ ] SMTP credentials verified
- [ ] Email deliverability tested (check spam folder)

## Backup & Disaster Recovery

### Database Backups
- [ ] Automated daily backups enabled
- [ ] Backup retention: 30 days
- [ ] Test restore procedure
- [ ] Backup storage location secure
- [ ] Backup logs monitored

### Application Backups
- [ ] Code backed up in Git repository
- [ ] Deployment configuration version controlled
- [ ] Environment variables documented (securely)
- [ ] Database schema documented

### Disaster Recovery Plan
- [ ] Recovery Time Objective (RTO) defined: _____ minutes
- [ ] Recovery Point Objective (RPO) defined: _____ hours
- [ ] Failover procedure documented
- [ ] Test failover completed
- [ ] Team trained on recovery

## Monitoring & Maintenance

### Daily Checks
- [ ] Application uptime > 99%
- [ ] Error rate < 1%
- [ ] Response time < 2 seconds
- [ ] Database connection pool healthy
- [ ] Email delivery functioning

### Weekly Tasks
- [ ] Review application logs
- [ ] Check for error spikes
- [ ] Verify backup completion
- [ ] Monitor disk/memory usage
- [ ] Check database size growth

### Monthly Tasks
- [ ] Security audit log review
- [ ] Database optimization (VACUUM, ANALYZE)
- [ ] Update dependencies (with testing)
- [ ] Review access logs
- [ ] Performance baseline check

### Security Updates
- [ ] Subscribe to Flask security updates
- [ ] Subscribe to PostgreSQL updates
- [ ] Enable automatic OS patching
- [ ] Review Python version updates
- [ ] Test updates in staging first

## Scaling Preparation

### Horizontal Scaling
- [ ] Application is stateless
- [ ] Session data in database (shared)
- [ ] Static files on CDN
- [ ] Load balancer configured
- [ ] Health checks set up

### Vertical Scaling
- [ ] Database indexes optimized
- [ ] Query performance monitored
- [ ] Connection pooling configured
- [ ] Caching implemented (if needed)
- [ ] Resource limits monitored

## Performance Optimization

### Before Production
- [ ] Minified CSS/JavaScript
- [ ] Image optimization
- [ ] Database indexes created
- [ ] Query optimization completed
- [ ] Caching headers configured
- [ ] Compression enabled (gzip)

### Ongoing
- [ ] Monitor Core Web Vitals
- [ ] Track API response times
- [ ] Database slow query log reviewed
- [ ] Memory/CPU usage monitored
- [ ] Uptime reported (SLA: 99.5%+)

## Compliance & Security

### Data Protection
- [ ] GDPR compliance reviewed (if applicable)
- [ ] Data retention policy enforced
- [ ] User data encryption in transit
- [ ] Sensitive data encrypted at rest
- [ ] IP hashing properly implemented

### Compliance Checklist
- [ ] Privacy policy displayed
- [ ] Terms of service agreed
- [ ] Data deletion procedure documented
- [ ] Export data functionality available
- [ ] Audit logs maintained

## Handover Documentation

### For Operations Team
- [ ] Runbook created (troubleshooting guide)
- [ ] Access credentials documented (securely)
- [ ] Escalation procedure defined
- [ ] On-call rotation scheduled
- [ ] Alert response procedures documented

### For Developers
- [ ] Code deployment procedure
- [ ] Database migration procedure
- [ ] Rollback procedure
- [ ] Configuration management documented
- [ ] Testing checklist before deploy

## Sign-Off

| Item | Owner | Date | Status |
|------|-------|------|--------|
| Code Review | | | |
| Security Review | | | |
| Testing Complete | | | |
| Database Ready | | | |
| Environment Setup | | | |
| Deployment Testing | | | |
| Monitoring Active | | | |
| Documentation Complete | | | |
| **APPROVED FOR PRODUCTION** | | | |

---

## Quick Deployment Commands

### Render
```bash
git push origin main  # Auto-deploys
```

### Heroku
```bash
git push heroku main
heroku logs --tail
```

### Azure
```bash
git push azure main
az webapp log tail --resource-group <rg> --name <app-name>
```

## Emergency Contacts

- **Platform Support**: [Render|Heroku|Azure] support
- **Database**: PostgreSQL documentation
- **Application**: Development team
- **Security**: Security team on-call

## Post-Launch Support (30 days)

- [ ] Daily uptime checks
- [ ] Weekly error log review
- [ ] Monitor for performance degradation
- [ ] Support user issues
- [ ] Collect feedback
- [ ] Plan maintenance window (if needed)
- [ ] Document lessons learned

---

**Deployment Date**: _______________
**Deployed By**: _______________
**Production URL**: _______________
**Support Contact**: _______________


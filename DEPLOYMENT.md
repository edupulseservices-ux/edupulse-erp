# EduPulse ERP - Deployment Guide

## Production Deployment

### Prerequisites
- Python 3.8+
- PostgreSQL 12+
- Nginx or Apache (optional, for reverse proxy)
- SSL certificate (for HTTPS)

### Step 1: Server Setup

#### Ubuntu/Debian Server
```bash
# Update system
sudo apt-get update
sudo apt-get upgrade -y

# Install Python and dependencies
sudo apt-get install -y python3 python3-pip python3-venv postgresql postgresql-contrib nginx

# Start PostgreSQL
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

#### Create Application User
```bash
# Create dedicated user for the application
sudo useradd -m -s /bin/bash edupulse
sudo su - edupulse
```

### Step 2: Application Setup

```bash
# Clone/extract application
cd /home/edupulse
wget https://your-domain.com/edupulse_erp_complete.zip
unzip edupulse_erp_complete.zip
cd edupulse_erp_standalone

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install gunicorn

# Create database
sudo -u postgres psql -c "CREATE DATABASE edupulse_erp;"
sudo -u postgres psql -c "CREATE USER edupulse WITH PASSWORD 'strong_password';"
sudo -u postgres psql -c "ALTER ROLE edupulse SET client_encoding TO 'utf8';"
sudo -u postgres psql -c "ALTER ROLE edupulse SET default_transaction_isolation TO 'read committed';"
sudo -u postgres psql -c "ALTER ROLE edupulse SET default_transaction_deferrable TO on;"
sudo -u postgres psql -c "ALTER ROLE edupulse SET default_transaction_read_committed TO on;"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE edupulse_erp TO edupulse;"
```

### Step 3: Environment Configuration

```bash
# Create .env file
cat > .env << EOF
DATABASE_URL=postgresql://edupulse:strong_password@localhost:5432/edupulse_erp
FLASK_ENV=production
FLASK_DEBUG=False
SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
JWT_SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
PORT=5000
EOF

# Secure .env file
chmod 600 .env
```

### Step 4: Systemd Service

Create `/etc/systemd/system/edupulse.service`:

```ini
[Unit]
Description=EduPulse ERP Application
After=network.target postgresql.service

[Service]
User=edupulse
WorkingDirectory=/home/edupulse/edupulse_erp_standalone
Environment="PATH=/home/edupulse/edupulse_erp_standalone/venv/bin"
ExecStart=/home/edupulse/edupulse_erp_standalone/venv/bin/gunicorn \
    --workers 4 \
    --worker-class sync \
    --bind 127.0.0.1:5000 \
    --timeout 120 \
    --access-logfile /var/log/edupulse/access.log \
    --error-logfile /var/log/edupulse/error.log \
    app:app

Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start service:
```bash
sudo mkdir -p /var/log/edupulse
sudo chown edupulse:edupulse /var/log/edupulse
sudo systemctl daemon-reload
sudo systemctl enable edupulse
sudo systemctl start edupulse
sudo systemctl status edupulse
```

### Step 5: Nginx Configuration

Create `/etc/nginx/sites-available/edupulse`:

```nginx
upstream edupulse_app {
    server 127.0.0.1:5000;
}

server {
    listen 80;
    server_name your-domain.com www.your-domain.com;

    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com www.your-domain.com;

    # SSL Configuration
    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # Security Headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;

    # Logging
    access_log /var/log/nginx/edupulse_access.log;
    error_log /var/log/nginx/edupulse_error.log;

    # Client upload size
    client_max_body_size 50M;

    # Proxy settings
    location / {
        proxy_pass http://edupulse_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_redirect off;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Static files
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # Deny access to sensitive files
    location ~ /\. {
        deny all;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/edupulse /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Step 6: SSL Certificate (Let's Encrypt)

```bash
# Install Certbot
sudo apt-get install -y certbot python3-certbot-nginx

# Get certificate
sudo certbot certonly --nginx -d your-domain.com -d www.your-domain.com

# Auto-renewal
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

### Step 7: Database Backups

Create backup script `/home/edupulse/backup.sh`:

```bash
#!/bin/bash

BACKUP_DIR="/backups/edupulse"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/edupulse_erp_$DATE.sql"

mkdir -p $BACKUP_DIR

# Backup database
pg_dump -U edupulse edupulse_erp > $BACKUP_FILE

# Compress
gzip $BACKUP_FILE

# Keep only last 30 days
find $BACKUP_DIR -name "*.sql.gz" -mtime +30 -delete

echo "Backup completed: $BACKUP_FILE.gz"
```

Make executable and add to crontab:
```bash
chmod +x /home/edupulse/backup.sh

# Add to crontab (daily at 2 AM)
crontab -e
# Add line: 0 2 * * * /home/edupulse/backup.sh
```

### Step 8: Monitoring & Logging

#### Application Logs
```bash
# View logs
sudo journalctl -u edupulse -f

# View Nginx logs
sudo tail -f /var/log/nginx/edupulse_access.log
sudo tail -f /var/log/nginx/edupulse_error.log
```

#### Health Check
```bash
# Create monitoring script
curl -s https://your-domain.com/api/health | grep -q "healthy" && echo "OK" || echo "ERROR"
```

### Step 9: Performance Optimization

#### Database Connection Pooling
Add to `app.py`:
```python
from psycopg2 import pool

db_pool = pool.SimpleConnectionPool(
    1, 20,
    database="edupulse_erp",
    user="edupulse",
    password="strong_password",
    host="localhost"
)
```

#### Caching with Redis
```bash
# Install Redis
sudo apt-get install -y redis-server

# Add to requirements.txt
pip install redis

# Configure in app.py
from flask_caching import Cache
cache = Cache(app, config={'CACHE_TYPE': 'redis'})
```

#### Database Indexes
```sql
CREATE INDEX idx_students_user_id ON students(user_id);
CREATE INDEX idx_students_class_id ON students(class_id);
CREATE INDEX idx_attendance_student_id ON attendance(student_id);
CREATE INDEX idx_attendance_date ON attendance(attendance_date);
CREATE INDEX idx_fees_student_id ON fees(student_id);
CREATE INDEX idx_fees_status ON fees(status);
CREATE INDEX idx_grades_student_id ON grades(student_id);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
```

### Step 10: Security Hardening

#### Firewall Configuration
```bash
# UFW (Ubuntu Firewall)
sudo ufw enable
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw status
```

#### Fail2Ban
```bash
# Install
sudo apt-get install -y fail2ban

# Configure
sudo cp /etc/fail2ban/jail.conf /etc/fail2ban/jail.local

# Start
sudo systemctl enable fail2ban
sudo systemctl start fail2ban
```

#### Regular Updates
```bash
# Create update script
sudo apt-get update
sudo apt-get upgrade -y
pip install --upgrade -r requirements.txt
```

## Docker Deployment

### Dockerfile
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Copy application
COPY . .

# Create non-root user
RUN useradd -m -u 1000 edupulse && chown -R edupulse:edupulse /app
USER edupulse

EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

### Docker Compose
```yaml
version: '3.8'

services:
  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: edupulse_erp
      POSTGRES_USER: edupulse
      POSTGRES_PASSWORD: strong_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  app:
    build: .
    environment:
      DATABASE_URL: postgresql://edupulse:strong_password@db:5432/edupulse_erp
      FLASK_ENV: production
      FLASK_DEBUG: "False"
      SECRET_KEY: ${SECRET_KEY}
      JWT_SECRET_KEY: ${JWT_SECRET_KEY}
    ports:
      - "5000:5000"
    depends_on:
      - db
    volumes:
      - ./logs:/app/logs

volumes:
  postgres_data:
```

Deploy:
```bash
docker-compose up -d
```

## Troubleshooting

### Application won't start
```bash
# Check logs
sudo journalctl -u edupulse -n 50

# Check database connection
psql -U edupulse -d edupulse_erp -c "SELECT 1"

# Check port
sudo netstat -tlnp | grep 5000
```

### High memory usage
```bash
# Restart application
sudo systemctl restart edupulse

# Check process
ps aux | grep gunicorn
```

### Database issues
```bash
# Check database size
sudo -u postgres psql -c "SELECT pg_size_pretty(pg_database_size('edupulse_erp'));"

# Vacuum database
sudo -u postgres psql -d edupulse_erp -c "VACUUM ANALYZE;"
```

## Monitoring Checklist

- [ ] Application running (systemctl status edupulse)
- [ ] Database accessible
- [ ] SSL certificate valid (certbot certificates)
- [ ] Backups running (check backup directory)
- [ ] Logs monitored
- [ ] Firewall configured
- [ ] Performance acceptable
- [ ] Security updates applied

## Support

For deployment issues, check:
1. Application logs: `/var/log/edupulse/`
2. Nginx logs: `/var/log/nginx/`
3. PostgreSQL logs: `/var/log/postgresql/`
4. System logs: `journalctl -xe`

# EduPulse ERP - Complete Setup Guide

## Quick Start (5 minutes)

### 1. Prerequisites Check
```bash
python3 --version  # Should be 3.8+
psql --version     # Should be 12+
```

### 2. Setup
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create database
createdb edupulse_erp

# Configure environment
cp .env.example .env
# Edit .env with your database credentials

# Run application
python app.py
```

### 3. Access Application
Open browser: `http://localhost:5000`

### 4. Create Admin User
```bash
# Register with admin role
- Username: admin
- Email: admin@school.com
- Password: secure_password
- Role: admin
```

## Database Setup

### PostgreSQL Installation

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install postgresql postgresql-contrib
sudo systemctl start postgresql
```

**macOS:**
```bash
brew install postgresql
brew services start postgresql
```

**Windows:**
Download from: https://www.postgresql.org/download/windows/

### Create Database
```bash
sudo -u postgres psql
CREATE DATABASE edupulse_erp;
\q
```

## Configuration

### Environment Variables (.env)
```
DATABASE_URL=postgresql://postgres:password@localhost:5432/edupulse_erp
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your-super-secret-key-change-this
JWT_SECRET_KEY=your-jwt-secret-key-change-this
PORT=5000
```

## Running the Application

### Development Mode
```bash
python app.py
```

### Production Mode with Gunicorn
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## Testing the API

### Using cURL

**1. Register User**
```bash
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "student1",
    "email": "student1@school.com",
    "password": "password123",
    "first_name": "John",
    "last_name": "Doe",
    "role": "student"
  }'
```

**2. Login**
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "student1",
    "password": "password123"
  }'
```

**3. Get Current User**
```bash
curl -X GET http://localhost:5000/api/auth/me \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

**4. Get Students**
```bash
curl -X GET http://localhost:5000/api/students \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

## Troubleshooting

### Issue: "Database connection error"
**Solution:**
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Verify connection string in .env
# Test connection
psql postgresql://postgres:password@localhost:5432/edupulse_erp
```

### Issue: "Port 5000 already in use"
**Solution:**
```bash
# Find process using port 5000
lsof -i :5000

# Kill the process
kill -9 <PID>
```

### Issue: "ModuleNotFoundError"
**Solution:**
```bash
# Activate virtual environment
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

## Performance Tips

1. **Enable Connection Pooling**
   - Add to requirements.txt: `psycopg2-pool`

2. **Add Database Indexes**
   ```sql
   CREATE INDEX idx_students_user_id ON students(user_id);
   CREATE INDEX idx_attendance_student_id ON attendance(student_id);
   CREATE INDEX idx_fees_student_id ON fees(student_id);
   ```

3. **Enable Query Caching**
   - Install Redis: `sudo apt-get install redis-server`
   - Add to requirements.txt: `redis`

## Security Checklist

- [ ] Change SECRET_KEY and JWT_SECRET_KEY
- [ ] Use strong database password
- [ ] Enable HTTPS in production
- [ ] Set FLASK_DEBUG=False in production
- [ ] Use environment variables for all secrets
- [ ] Implement rate limiting
- [ ] Enable CORS only for trusted domains
- [ ] Regular security updates

## Backup & Recovery

### Backup Database
```bash
pg_dump edupulse_erp > backup.sql
```

### Restore Database
```bash
createdb edupulse_erp_restored
psql edupulse_erp_restored < backup.sql
```

## Next Steps

1. Customize the UI to match your school branding
2. Add more modules as needed
3. Integrate with external systems (SMS, Email)
4. Set up monitoring and logging
5. Deploy to production server
6. Train staff and students
7. Migrate existing data

## Support Resources

- Documentation: See README.md
- API Docs: See API Documentation section in README.md
- Database Schema: See Database Schema section in README.md
- Troubleshooting: See Troubleshooting section in README.md

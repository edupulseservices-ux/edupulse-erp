# EduPulse ERP - School Management System

A comprehensive, production-ready Enterprise Resource Planning (ERP) system for schools, built with pure HTML, CSS, JavaScript frontend and Python Flask backend with PostgreSQL database.

## Features

### Core Modules
- **Student Information System (SIS)**: Complete student profiles, demographics, and academic history
- **Admissions Management**: Online portal with document verification and enrollment
- **Academic Management**: Curriculum planning, class scheduling, and subject management
- **Learning Management System (LMS)**: Content delivery, assignments, and collaborative tools
- **Assessment & Grading**: Online examinations, automated grading, and performance analytics
- **Attendance Management**: Real-time tracking with RFID/Biometric integration ready
- **Fee Management**: Online payment processing, invoicing, and flexible payment plans
- **Financial Accounting**: General ledger, accounts payable/receivable, and reporting
- **HR & Payroll**: Employee management, payroll processing, and leave management
- **Library Management**: Digital catalog, circulation management, and e-book integration
- **Transport Management**: GPS tracking (simulated), route optimization
- **Communication**: Secure messaging, discussion forums, and event calendars
- **Analytics & Reporting**: Predictive analytics and automated compliance reports

### Design Highlights
- **Architectural Blueprint Aesthetic**: Deep royal blue (#0a1f3f) background with faint grid pattern
- **Technical Precision**: CAD-style rectangular frames and dimension markers
- **Gold Accents**: Professional gold color (#d4af37) for highlights and emphasis
- **Responsive Design**: Fully functional on desktop, tablet, and mobile devices
- **Professional UI**: Clean, structured visual hierarchy with technical precision

### Security Features
- JWT-based authentication with secure token management
- Password hashing using bcrypt
- CORS protection for API endpoints
- SQL injection prevention through parameterized queries
- XSS protection in frontend rendering
- Role-based access control (RBAC)
- Audit logging for critical operations

## Technical Stack

| Component | Technology |
|-----------|-----------|
| **Frontend** | HTML5, CSS3, Vanilla JavaScript |
| **Backend** | Python 3.8+, Flask 2.3+ |
| **Database** | PostgreSQL 12+ |
| **Authentication** | JWT (JSON Web Tokens) |
| **Password Security** | bcrypt |
| **API Communication** | RESTful JSON API |
| **Server** | Flask development/production ready |

## Project Structure

```
edupulse_erp_standalone/
├── app.py                          # Flask backend application
├── requirements.txt                # Python dependencies
├── README.md                       # This file
├── public/
│   ├── index.html                 # Main HTML file
│   ├── css/
│   │   ├── style.css              # Main stylesheet
│   │   └── blueprint.css          # Blueprint aesthetic styles
│   └── js/
│       ├── app.js                 # Main application logic
│       └── api.js                 # API client module
└── .env.example                   # Environment variables template
```

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- PostgreSQL 12 or higher
- pip (Python package manager)

### Step 1: Clone or Extract Project
```bash
cd edupulse_erp_standalone
```

### Step 2: Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Database

Create a PostgreSQL database:
```bash
createdb edupulse_erp
```

### Step 5: Set Environment Variables
Copy `.env.example` to `.env` and update values:
```bash
cp .env.example .env
```

Edit `.env` with your configuration:
```
DATABASE_URL=postgresql://postgres:password@localhost:5432/edupulse_erp
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your-secret-key-here-change-in-production
JWT_SECRET_KEY=your-jwt-secret-key-here-change-in-production
```

### Step 6: Run Application
```bash
python app.py
```

The application will start on `http://localhost:5000`

## API Documentation

### Authentication Endpoints

#### Register User
```
POST /api/auth/register
Content-Type: application/json

{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "secure_password",
  "first_name": "John",
  "last_name": "Doe",
  "role": "student"
}
```

#### Login
```
POST /api/auth/login
Content-Type: application/json

{
  "username": "john_doe",
  "password": "secure_password"
}

Response:
{
  "token": "eyJhbGciOiJIUzI1NiIs...",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "role": "student"
  }
}
```

#### Get Current User
```
GET /api/auth/me
Authorization: Bearer <token>
```

### Student Endpoints

#### Get All Students
```
GET /api/students
Authorization: Bearer <token>
```

#### Get Student by ID
```
GET /api/students/<id>
Authorization: Bearer <token>
```

### Attendance Endpoints

#### Get Attendance Records
```
GET /api/attendance?date=2024-02-05&class_id=1
Authorization: Bearer <token>
```

#### Mark Attendance
```
POST /api/attendance
Authorization: Bearer <token>
Content-Type: application/json

{
  "student_id": 1,
  "class_id": 1,
  "date": "2024-02-05",
  "status": "present",
  "remarks": "On time"
}
```

### Fees Endpoints

#### Get Fees Records
```
GET /api/fees?student_id=1&status=pending
Authorization: Bearer <token>
```

#### Create Fee Record
```
POST /api/fees
Authorization: Bearer <token>
Content-Type: application/json

{
  "student_id": 1,
  "amount": 5000,
  "due_date": "2024-03-31"
}
```

### Grades Endpoints

#### Get Grades
```
GET /api/grades?student_id=1
Authorization: Bearer <token>
```

#### Create Grade Record
```
POST /api/grades
Authorization: Bearer <token>
Content-Type: application/json

{
  "student_id": 1,
  "assignment_id": 1,
  "obtained_marks": 85,
  "feedback": "Excellent work!"
}
```

## Database Schema

### Users Table
```sql
CREATE TABLE users (
  id SERIAL PRIMARY KEY,
  username VARCHAR(100) UNIQUE NOT NULL,
  email VARCHAR(255) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(50) NOT NULL DEFAULT 'student',
  first_name VARCHAR(100),
  last_name VARCHAR(100),
  phone VARCHAR(20),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Students Table
```sql
CREATE TABLE students (
  id SERIAL PRIMARY KEY,
  user_id INTEGER UNIQUE REFERENCES users(id),
  enrollment_no VARCHAR(50) UNIQUE NOT NULL,
  class_id INTEGER,
  section VARCHAR(10),
  roll_no INTEGER,
  date_of_birth DATE,
  gender VARCHAR(10),
  blood_group VARCHAR(5),
  address TEXT,
  parent_phone VARCHAR(20),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## User Roles

| Role | Permissions |
|------|------------|
| **Admin** | Full system access, user management, reports |
| **Teacher** | Class management, grading, attendance marking |
| **Student** | View own grades, attendance, assignments |
| **Parent** | View child's progress, attendance, fees |

## Deployment

### Production Deployment with Gunicorn

```bash
# Install Gunicorn
pip install gunicorn

# Run with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Using Nginx as Reverse Proxy

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Docker Deployment

Create `Dockerfile`:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FLASK_APP=app.py
ENV FLASK_ENV=production

EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

Build and run:
```bash
docker build -t edupulse-erp .
docker run -p 5000:5000 -e DATABASE_URL=postgresql://... edupulse-erp
```

## Configuration

### Environment Variables
- `DATABASE_URL`: PostgreSQL connection string
- `FLASK_ENV`: Set to 'production' for production
- `FLASK_DEBUG`: Set to False in production
- `SECRET_KEY`: Secret key for session management
- `JWT_SECRET_KEY`: Secret key for JWT tokens
- `PORT`: Port number (default: 5000)

## Testing

### Manual Testing
1. Register a new user account
2. Login with credentials
3. Navigate through different modules
4. Test CRUD operations on students, attendance, fees, and grades
5. Verify role-based access control

### API Testing with cURL

```bash
# Register
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"test","email":"test@example.com","password":"test123"}'

# Login
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"test123"}'

# Get students
curl -X GET http://localhost:5000/api/students \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Troubleshooting

### Database Connection Error
- Verify PostgreSQL is running
- Check DATABASE_URL in .env file
- Ensure database exists: `createdb edupulse_erp`

### Port Already in Use
```bash
# Find and kill process on port 5000
lsof -i :5000
kill -9 <PID>
```

### CORS Issues
- Ensure CORS is enabled in app.py
- Check browser console for specific errors

### Authentication Issues
- Verify JWT_SECRET_KEY is set in .env
- Check token format in Authorization header
- Ensure token hasn't expired

## Performance Optimization

1. **Database Indexing**: Add indexes on frequently queried columns
2. **Caching**: Implement Redis for session management
3. **API Rate Limiting**: Add rate limiting to prevent abuse
4. **Pagination**: Implement pagination for large datasets
5. **Compression**: Enable gzip compression for responses

## Security Best Practices

1. Always use HTTPS in production
2. Keep dependencies updated
3. Use strong SECRET_KEY and JWT_SECRET_KEY
4. Implement rate limiting
5. Add request validation
6. Use environment variables for sensitive data
7. Implement audit logging
8. Regular security audits

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

This project is licensed under the MIT License - see LICENSE file for details.

## Support

For issues, questions, or suggestions:
1. Check existing documentation
2. Review API documentation
3. Check troubleshooting section
4. Contact development team

## Roadmap

- [ ] AI-powered tutoring system
- [ ] Mobile app (iOS/Android)
- [ ] Advanced analytics dashboard
- [ ] Biometric attendance integration
- [ ] Video conferencing integration
- [ ] Advanced reporting system
- [ ] Blockchain-based certificates
- [ ] Multi-language support

## Version History

### v1.0.0 (2024-02-05)
- Initial release
- Core modules implemented
- Authentication system
- Database schema
- API endpoints
- Frontend UI with blueprint aesthetic

---

**EduPulse ERP** - Empowering Education with Technology

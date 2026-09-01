# EduPulse ERP - API Reference

## Base URL
```
http://localhost:5000/api
```

## Authentication

All protected endpoints require a JWT token in the Authorization header:
```
Authorization: Bearer <token>
```

## Response Format

All responses are in JSON format:
```json
{
  "message": "Success message",
  "data": {},
  "token": "JWT token (if applicable)"
}
```

## Error Handling

Error responses include HTTP status codes and error messages:
```json
{
  "message": "Error description"
}
```

### HTTP Status Codes
- `200`: OK - Request successful
- `201`: Created - Resource created successfully
- `400`: Bad Request - Invalid input
- `401`: Unauthorized - Missing or invalid token
- `403`: Forbidden - Insufficient permissions
- `404`: Not Found - Resource not found
- `500`: Internal Server Error - Server error

---

## Authentication Endpoints

### Register User
Register a new user account.

**Endpoint:** `POST /auth/register`

**Request Body:**
```json
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "secure_password",
  "first_name": "John",
  "last_name": "Doe",
  "role": "student"
}
```

**Response (201):**
```json
{
  "message": "User registered successfully",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "role": "student"
  }
}
```

**Roles:**
- `student`: Student user
- `teacher`: Teacher/instructor
- `parent`: Parent/guardian
- `admin`: Administrator

---

### Login
Authenticate user and receive JWT token.

**Endpoint:** `POST /auth/login`

**Request Body:**
```json
{
  "username": "john_doe",
  "password": "secure_password"
}
```

**Response (200):**
```json
{
  "message": "Login successful",
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "role": "student"
  }
}
```

---

### Get Current User
Get information about the authenticated user.

**Endpoint:** `GET /auth/me`

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com",
    "role": "student",
    "first_name": "John",
    "last_name": "Doe"
  }
}
```

---

## Student Endpoints

### Get All Students
Retrieve list of all students.

**Endpoint:** `GET /students`

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "students": [
    {
      "id": 1,
      "user_id": 2,
      "enrollment_no": "STU001",
      "class_id": 1,
      "section": "A",
      "roll_no": 1,
      "date_of_birth": "2008-05-15",
      "gender": "M",
      "blood_group": "O+",
      "address": "123 Main St",
      "parent_phone": "9876543210",
      "first_name": "John",
      "last_name": "Doe",
      "email": "john@example.com",
      "class_name": "10A"
    }
  ]
}
```

---

### Get Student by ID
Retrieve specific student information.

**Endpoint:** `GET /students/<id>`

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "student": {
    "id": 1,
    "user_id": 2,
    "enrollment_no": "STU001",
    "class_id": 1,
    "section": "A",
    "roll_no": 1,
    "date_of_birth": "2008-05-15",
    "gender": "M",
    "blood_group": "O+",
    "address": "123 Main St",
    "parent_phone": "9876543210",
    "first_name": "John",
    "last_name": "Doe",
    "email": "john@example.com",
    "class_name": "10A"
  }
}
```

---

## Attendance Endpoints

### Get Attendance Records
Retrieve attendance records with optional filters.

**Endpoint:** `GET /attendance`

**Query Parameters:**
- `date` (optional): Filter by date (YYYY-MM-DD)
- `class_id` (optional): Filter by class ID

**Headers:**
```
Authorization: Bearer <token>
```

**Example:**
```
GET /attendance?date=2024-02-05&class_id=1
```

**Response (200):**
```json
{
  "attendance": [
    {
      "id": 1,
      "student_id": 1,
      "class_id": 1,
      "attendance_date": "2024-02-05",
      "status": "present",
      "remarks": "On time",
      "enrollment_no": "STU001",
      "first_name": "John",
      "last_name": "Doe",
      "class_name": "10A"
    }
  ]
}
```

**Status Values:**
- `present`: Student present
- `absent`: Student absent
- `late`: Student late
- `leave`: Student on leave

---

### Mark Attendance
Create new attendance record.

**Endpoint:** `POST /attendance`

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "student_id": 1,
  "class_id": 1,
  "date": "2024-02-05",
  "status": "present",
  "remarks": "On time"
}
```

**Response (201):**
```json
{
  "message": "Attendance marked",
  "id": 1
}
```

---

## Fees Endpoints

### Get Fees Records
Retrieve fee records with optional filters.

**Endpoint:** `GET /fees`

**Query Parameters:**
- `student_id` (optional): Filter by student ID
- `status` (optional): Filter by status (pending, paid)

**Headers:**
```
Authorization: Bearer <token>
```

**Example:**
```
GET /fees?student_id=1&status=pending
```

**Response (200):**
```json
{
  "fees": [
    {
      "id": 1,
      "student_id": 1,
      "amount": 5000.00,
      "due_date": "2024-03-31",
      "paid_date": null,
      "status": "pending",
      "payment_method": null,
      "transaction_id": null,
      "enrollment_no": "STU001",
      "first_name": "John",
      "last_name": "Doe"
    }
  ]
}
```

---

### Create Fee Record
Create new fee record.

**Endpoint:** `POST /fees`

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "student_id": 1,
  "amount": 5000,
  "due_date": "2024-03-31"
}
```

**Response (201):**
```json
{
  "message": "Fee record created",
  "id": 1
}
```

---

### Update Fee Record
Update existing fee record.

**Endpoint:** `PUT /fees/<id>`

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "status": "paid",
  "paid_date": "2024-02-05",
  "payment_method": "online",
  "transaction_id": "TXN123456"
}
```

**Response (200):**
```json
{
  "message": "Fee record updated"
}
```

---

### Delete Fee Record
Delete fee record.

**Endpoint:** `DELETE /fees/<id>`

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "message": "Fee record deleted"
}
```

---

## Grades Endpoints

### Get Grades
Retrieve grade records with optional filters.

**Endpoint:** `GET /grades`

**Query Parameters:**
- `student_id` (optional): Filter by student ID
- `assignment_id` (optional): Filter by assignment ID

**Headers:**
```
Authorization: Bearer <token>
```

**Example:**
```
GET /grades?student_id=1
```

**Response (200):**
```json
{
  "grades": [
    {
      "id": 1,
      "student_id": 1,
      "assignment_id": 1,
      "obtained_marks": 85,
      "feedback": "Excellent work!",
      "graded_at": "2024-02-05T10:30:00",
      "enrollment_no": "STU001",
      "first_name": "John",
      "last_name": "Doe",
      "assignment_title": "Math Assignment 1"
    }
  ]
}
```

---

### Create Grade Record
Create new grade record.

**Endpoint:** `POST /grades`

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "student_id": 1,
  "assignment_id": 1,
  "obtained_marks": 85,
  "feedback": "Excellent work!"
}
```

**Response (201):**
```json
{
  "message": "Grade record created",
  "id": 1
}
```

---

### Update Grade Record
Update existing grade record.

**Endpoint:** `PUT /grades/<id>`

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "obtained_marks": 90,
  "feedback": "Outstanding performance!"
}
```

**Response (200):**
```json
{
  "message": "Grade record updated"
}
```

---

### Delete Grade Record
Delete grade record.

**Endpoint:** `DELETE /grades/<id>`

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "message": "Grade record deleted"
}
```

---

## Health Check

### Check API Health
Verify API is running.

**Endpoint:** `GET /health`

**Response (200):**
```json
{
  "status": "healthy",
  "message": "EduPulse ERP API is running"
}
```

---

## Rate Limiting

Currently, there is no rate limiting implemented. It's recommended to add rate limiting in production using middleware like `Flask-Limiter`.

## CORS Policy

CORS is enabled for all origins in development. In production, restrict to specific domains:

```python
CORS(app, resources={
    r"/api/*": {
        "origins": ["https://yourdomain.com"],
        "methods": ["GET", "POST", "PUT", "DELETE"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})
```

## Pagination

Pagination is not currently implemented. For large datasets, consider adding:

```python
@app.route('/api/students', methods=['GET'])
def get_students():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    # Implement pagination logic
```

## Filtering & Searching

Implement advanced filtering:

```python
@app.route('/api/students', methods=['GET'])
def get_students():
    search = request.args.get('search', '')
    class_id = request.args.get('class_id', type=int)
    # Implement filtering logic
```

---

## Example Workflows

### Complete User Registration & Login Flow

1. Register user:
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

2. Login:
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "student1",
    "password": "password123"
  }'
```

3. Use token to access protected resources:
```bash
curl -X GET http://localhost:5000/api/students \
  -H "Authorization: Bearer <token_from_login>"
```

---

## Changelog

### v1.0.0 (2024-02-05)
- Initial API release
- Authentication endpoints
- Student management
- Attendance tracking
- Fee management
- Grade management

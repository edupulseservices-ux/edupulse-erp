/**
 * EduPulse ERP - API Client
 * Handles all backend API communications
 */

class APIClient {
    constructor(baseURL = '/api') {
        this.baseURL = baseURL;
        this.token = localStorage.getItem('token');
    }

    /**
     * Set authentication token
     */
    setToken(token) {
        this.token = token;
        localStorage.setItem('token', token);
    }

    /**
     * Get authentication token
     */
    getToken() {
        return this.token;
    }

    /**
     * Clear authentication token
     */
    clearToken() {
        this.token = null;
        localStorage.removeItem('token');
    }

    /**
     * Make HTTP request
     */
    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers,
        };

        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }

        try {
            const response = await fetch(url, {
                ...options,
                headers,
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.message || `HTTP ${response.status}`);
            }

            return data;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }

    /**
     * GET request
     */
    get(endpoint, options = {}) {
        return this.request(endpoint, {
            ...options,
            method: 'GET',
        });
    }

    /**
     * POST request
     */
    post(endpoint, data, options = {}) {
        return this.request(endpoint, {
            ...options,
            method: 'POST',
            body: JSON.stringify(data),
        });
    }

    /**
     * PUT request
     */
    put(endpoint, data, options = {}) {
        return this.request(endpoint, {
            ...options,
            method: 'PUT',
            body: JSON.stringify(data),
        });
    }

    /**
     * DELETE request
     */
    delete(endpoint, options = {}) {
        return this.request(endpoint, {
            ...options,
            method: 'DELETE',
        });
    }

    // ========================================================================
    // Authentication Endpoints
    // ========================================================================

    /**
     * Register new user
     */
    async register(userData) {
        return this.post('/auth/register', userData);
    }

    /**
     * Login user
     */
    async login(username, password) {
        const response = await this.post('/auth/login', { username, password });
        if (response.token) {
            this.setToken(response.token);
        }
        return response;
    }

    /**
     * Get current user
     */
    async getCurrentUser() {
        return this.get('/auth/me');
    }

    /**
     * Logout user
     */
    logout() {
        this.clearToken();
    }

    // ========================================================================
    // Student Endpoints
    // ========================================================================

    /**
     * Get all students
     */
    async getStudents() {
        return this.get('/students');
    }

    /**
     * Get student by ID
     */
    async getStudent(studentId) {
        return this.get(`/students/${studentId}`);
    }

    /**
     * Create new student
     */
    async createStudent(studentData) {
        return this.post('/students', studentData);
    }

    /**
     * Update student
     */
    async updateStudent(studentId, studentData) {
        return this.put(`/students/${studentId}`, studentData);
    }

    /**
     * Delete student
     */
    async deleteStudent(studentId) {
        return this.delete(`/students/${studentId}`);
    }

    // ========================================================================
    // Attendance Endpoints
    // ========================================================================

    /**
     * Get attendance records
     */
    async getAttendance(filters = {}) {
        const params = new URLSearchParams(filters);
        return this.get(`/attendance?${params.toString()}`);
    }

    /**
     * Mark attendance
     */
    async markAttendance(attendanceData) {
        return this.post('/attendance', attendanceData);
    }

    /**
     * Update attendance
     */
    async updateAttendance(attendanceId, attendanceData) {
        return this.put(`/attendance/${attendanceId}`, attendanceData);
    }

    // ========================================================================
    // Fees Endpoints
    // ========================================================================

    /**
     * Get fees records
     */
    async getFees(filters = {}) {
        const params = new URLSearchParams(filters);
        return this.get(`/fees?${params.toString()}`);
    }

    /**
     * Create fee record
     */
    async createFee(feeData) {
        return this.post('/fees', feeData);
    }

    /**
     * Update fee record
     */
    async updateFee(feeId, feeData) {
        return this.put(`/fees/${feeId}`, feeData);
    }

    /**
     * Delete fee record
     */
    async deleteFee(feeId) {
        return this.delete(`/fees/${feeId}`);
    }

    // ========================================================================
    // Grades Endpoints
    // ========================================================================

    /**
     * Get grades
     */
    async getGrades(filters = {}) {
        const params = new URLSearchParams(filters);
        return this.get(`/grades?${params.toString()}`);
    }

    /**
     * Create grade record
     */
    async createGrade(gradeData) {
        return this.post('/grades', gradeData);
    }

    /**
     * Update grade record
     */
    async updateGrade(gradeId, gradeData) {
        return this.put(`/grades/${gradeId}`, gradeData);
    }

    /**
     * Delete grade record
     */
    async deleteGrade(gradeId) {
        return this.delete(`/grades/${gradeId}`);
    }

    // ========================================================================
    // Health Check
    // ========================================================================

    /**
     * Health check
     */
    async healthCheck() {
        return this.get('/health');
    }
}

// Create global API client instance
const api = new APIClient();

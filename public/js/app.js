/**
 * EduPulse ERP - Main Application
 * Frontend logic and UI management
 */

class EduPulseApp {
    constructor() {
        this.currentUser = null;
        this.currentPage = 'dashboard';
        this.init();
    }

    /**
     * Initialize application
     */
    init() {
        this.setupEventListeners();
        this.checkAuth();
    }

    /**
     * Setup all event listeners
     */
    setupEventListeners() {
        // Navigation
        document.querySelectorAll('.nav-link').forEach(link => {
            link.addEventListener('click', (e) => this.handleNavigation(e));
        });

        // User dropdown
        const userBtn = document.getElementById('userBtn');
        const userDropdown = document.getElementById('userDropdown');
        userBtn.addEventListener('click', () => {
            userBtn.classList.toggle('active');
            userDropdown.classList.toggle('active');
        });

        document.getElementById('logoutBtn').addEventListener('click', (e) => {
            e.preventDefault();
            this.logout();
        });

        // Login/Register toggle
        document.getElementById('registerToggle').addEventListener('click', (e) => {
            e.preventDefault();
            this.switchPage('registerPage');
        });

        document.getElementById('loginToggle').addEventListener('click', (e) => {
            e.preventDefault();
            this.switchPage('loginPage');
        });

        // Login form
        document.getElementById('loginForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.handleLogin();
        });

        // Register form
        document.getElementById('registerForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.handleRegister();
        });

        // Action buttons
        document.getElementById('addStudentBtn')?.addEventListener('click', () => {
            this.showModal('Add Student');
        });

        document.getElementById('markAttendanceBtn')?.addEventListener('click', () => {
            this.showModal('Mark Attendance');
        });

        document.getElementById('addFeeBtn')?.addEventListener('click', () => {
            this.showModal('Add Fee');
        });

        document.getElementById('addGradeBtn')?.addEventListener('click', () => {
            this.showModal('Add Grade');
        });

        // Search and filters
        document.getElementById('studentSearch')?.addEventListener('input', (e) => {
            this.filterStudents(e.target.value);
        });

        document.getElementById('attendanceDate')?.addEventListener('change', () => {
            this.loadAttendance();
        });

        document.getElementById('classFilter')?.addEventListener('change', () => {
            this.loadAttendance();
        });

        document.getElementById('feeStatusFilter')?.addEventListener('change', () => {
            this.loadFees();
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', (e) => {
            const userBtn = document.getElementById('userBtn');
            const userDropdown = document.getElementById('userDropdown');
            if (!userBtn.contains(e.target) && !userDropdown.contains(e.target)) {
                userBtn.classList.remove('active');
                userDropdown.classList.remove('active');
            }
        });
    }

    /**
     * Check authentication status
     */
    async checkAuth() {
        const token = api.getToken();
        if (token) {
            try {
                const response = await api.getCurrentUser();
                this.currentUser = response.user;
                this.showAuthenticatedUI();
                this.loadDashboard();
            } catch (error) {
                console.error('Auth check failed:', error);
                this.showLoginUI();
            }
        } else {
            this.showLoginUI();
        }
    }

    /**
     * Show login UI
     */
    showLoginUI() {
        this.switchPage('loginPage');
        document.querySelector('.navbar').style.display = 'none';
    }

    /**
     * Show authenticated UI
     */
    showAuthenticatedUI() {
        document.querySelector('.navbar').style.display = 'block';
        document.getElementById('userName').textContent = this.currentUser.username;
        this.switchPage('dashboardPage');
    }

    /**
     * Handle navigation
     */
    handleNavigation(e) {
        e.preventDefault();
        const page = e.target.dataset.page;
        
        // Update active nav link
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
        });
        e.target.classList.add('active');

        // Load page
        switch (page) {
            case 'dashboard':
                this.loadDashboard();
                break;
            case 'students':
                this.loadStudents();
                break;
            case 'attendance':
                this.loadAttendance();
                break;
            case 'fees':
                this.loadFees();
                break;
            case 'grades':
                this.loadGrades();
                break;
            case 'reports':
                this.switchPage('reportsPage');
                break;
        }
    }

    /**
     * Switch page
     */
    switchPage(pageName) {
        document.querySelectorAll('.page').forEach(page => {
            page.classList.remove('active');
        });
        document.getElementById(pageName).classList.add('active');
    }

    /**
     * Handle login
     */
    async handleLogin() {
        const username = document.getElementById('username').value;
        const password = document.getElementById('password').value;

        if (!username || !password) {
            this.showToast('Please enter username and password', 'error');
            return;
        }

        try {
            const response = await api.login(username, password);
            this.currentUser = response.user;
            this.showToast('Login successful', 'success');
            this.showAuthenticatedUI();
            this.loadDashboard();
        } catch (error) {
            this.showToast(error.message || 'Login failed', 'error');
        }
    }

    /**
     * Handle registration
     */
    async handleRegister() {
        const userData = {
            username: document.getElementById('regUsername').value,
            email: document.getElementById('regEmail').value,
            first_name: document.getElementById('regFirstName').value,
            last_name: document.getElementById('regLastName').value,
            password: document.getElementById('regPassword').value,
            role: document.getElementById('regRole').value,
        };

        if (!userData.username || !userData.email || !userData.password) {
            this.showToast('Please fill all required fields', 'error');
            return;
        }

        try {
            await api.register(userData);
            this.showToast('Registration successful. Please login.', 'success');
            this.switchPage('loginPage');
        } catch (error) {
            this.showToast(error.message || 'Registration failed', 'error');
        }
    }

    /**
     * Handle logout
     */
    logout() {
        api.logout();
        this.currentUser = null;
        this.showToast('Logged out successfully', 'success');
        this.showLoginUI();
    }

    /**
     * Load dashboard
     */
    async loadDashboard() {
        this.switchPage('dashboardPage');
        
        try {
            // Load students count
            const studentsResponse = await api.getStudents();
            document.getElementById('totalStudents').textContent = studentsResponse.students.length;

            // Load fees data
            const feesResponse = await api.getFees({ status: 'pending' });
            document.getElementById('pendingFees').textContent = feesResponse.fees.length;

            // Load grades data
            const gradesResponse = await api.getGrades();
            if (gradesResponse.grades.length > 0) {
                const avgMarks = gradesResponse.grades.reduce((sum, g) => sum + (g.obtained_marks || 0), 0) / gradesResponse.grades.length;
                document.getElementById('avgPerformance').textContent = Math.round(avgMarks) + '%';
            }

            // Load recent activities
            this.loadRecentActivities();
        } catch (error) {
            console.error('Dashboard load error:', error);
        }
    }

    /**
     * Load students
     */
    async loadStudents() {
        this.switchPage('studentsPage');
        
        try {
            const response = await api.getStudents();
            this.renderStudentsTable(response.students);
        } catch (error) {
            this.showToast('Failed to load students', 'error');
        }
    }

    /**
     * Render students table
     */
    renderStudentsTable(students) {
        const tbody = document.getElementById('studentsList');
        
        if (students.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No students found</td></tr>';
            return;
        }

        tbody.innerHTML = students.map(student => `
            <tr>
                <td>${student.enrollment_no}</td>
                <td>${student.first_name} ${student.last_name}</td>
                <td>${student.email}</td>
                <td>${student.class_name || 'N/A'}</td>
                <td>
                    <button class="btn btn-secondary" onclick="app.editStudent(${student.id})">Edit</button>
                    <button class="btn btn-secondary" onclick="app.deleteStudent(${student.id})">Delete</button>
                </td>
            </tr>
        `).join('');
    }

    /**
     * Filter students
     */
    filterStudents(searchTerm) {
        const rows = document.querySelectorAll('#studentsList tr');
        rows.forEach(row => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(searchTerm.toLowerCase()) ? '' : 'none';
        });
    }

    /**
     * Load attendance
     */
    async loadAttendance() {
        this.switchPage('attendancePage');
        
        try {
            const filters = {};
            const dateInput = document.getElementById('attendanceDate')?.value;
            if (dateInput) filters.date = dateInput;

            const response = await api.getAttendance(filters);
            this.renderAttendanceTable(response.attendance);
        } catch (error) {
            this.showToast('Failed to load attendance', 'error');
        }
    }

    /**
     * Render attendance table
     */
    renderAttendanceTable(attendance) {
        const tbody = document.getElementById('attendanceList');
        
        if (attendance.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No attendance records</td></tr>';
            return;
        }

        tbody.innerHTML = attendance.map(record => `
            <tr>
                <td>${record.attendance_date}</td>
                <td>${record.first_name} ${record.last_name}</td>
                <td>${record.class_name}</td>
                <td><span class="blueprint-badge">${record.status}</span></td>
                <td>
                    <button class="btn btn-secondary" onclick="app.editAttendance(${record.id})">Edit</button>
                </td>
            </tr>
        `).join('');
    }

    /**
     * Load fees
     */
    async loadFees() {
        this.switchPage('feesPage');
        
        try {
            const filters = {};
            const statusFilter = document.getElementById('feeStatusFilter')?.value;
            if (statusFilter) filters.status = statusFilter;

            const response = await api.getFees(filters);
            this.renderFeesTable(response.fees);
        } catch (error) {
            this.showToast('Failed to load fees', 'error');
        }
    }

    /**
     * Render fees table
     */
    renderFeesTable(fees) {
        const tbody = document.getElementById('feesList');
        
        if (fees.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No fee records</td></tr>';
            return;
        }

        tbody.innerHTML = fees.map(fee => `
            <tr>
                <td>${fee.first_name} ${fee.last_name}</td>
                <td>₹${fee.amount}</td>
                <td>${fee.due_date}</td>
                <td><span class="blueprint-badge">${fee.status}</span></td>
                <td>
                    <button class="btn btn-secondary" onclick="app.editFee(${fee.id})">Edit</button>
                    <button class="btn btn-secondary" onclick="app.deleteFee(${fee.id})">Delete</button>
                </td>
            </tr>
        `).join('');
    }

    /**
     * Load grades
     */
    async loadGrades() {
        this.switchPage('gradesPage');
        
        try {
            const response = await api.getGrades();
            this.renderGradesTable(response.grades);
        } catch (error) {
            this.showToast('Failed to load grades', 'error');
        }
    }

    /**
     * Render grades table
     */
    renderGradesTable(grades) {
        const tbody = document.getElementById('gradesList');
        
        if (grades.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No grades recorded</td></tr>';
            return;
        }

        tbody.innerHTML = grades.map(grade => `
            <tr>
                <td>${grade.first_name} ${grade.last_name}</td>
                <td>${grade.assignment_title}</td>
                <td>${grade.obtained_marks}</td>
                <td>${grade.feedback || 'N/A'}</td>
                <td>
                    <button class="btn btn-secondary" onclick="app.editGrade(${grade.id})">Edit</button>
                </td>
            </tr>
        `).join('');
    }

    /**
     * Load recent activities
     */
    async loadRecentActivities() {
        const activitiesList = document.getElementById('recentActivities');
        
        try {
            // Simulate recent activities
            const activities = [
                { time: new Date().toLocaleTimeString(), message: 'New student registered' },
                { time: new Date(Date.now() - 3600000).toLocaleTimeString(), message: 'Attendance marked for Class 10A' },
                { time: new Date(Date.now() - 7200000).toLocaleTimeString(), message: 'Fee payment received from 5 students' },
            ];

            if (activities.length === 0) {
                activitiesList.innerHTML = '<p class="empty-state">No recent activities</p>';
                return;
            }

            activitiesList.innerHTML = activities.map(activity => `
                <div class="activity-item">
                    <div class="activity-time">${activity.time}</div>
                    <div class="activity-message">${activity.message}</div>
                </div>
            `).join('');
        } catch (error) {
            console.error('Load activities error:', error);
        }
    }

    /**
     * Show modal
     */
    showModal(title) {
        this.showToast(`${title} - Feature coming soon`, 'info');
    }

    /**
     * Edit student
     */
    editStudent(studentId) {
        this.showToast('Edit student - Feature coming soon', 'info');
    }

    /**
     * Delete student
     */
    deleteStudent(studentId) {
        if (confirm('Are you sure you want to delete this student?')) {
            this.showToast('Delete student - Feature coming soon', 'info');
        }
    }

    /**
     * Edit attendance
     */
    editAttendance(attendanceId) {
        this.showToast('Edit attendance - Feature coming soon', 'info');
    }

    /**
     * Edit fee
     */
    editFee(feeId) {
        this.showToast('Edit fee - Feature coming soon', 'info');
    }

    /**
     * Delete fee
     */
    deleteFee(feeId) {
        if (confirm('Are you sure you want to delete this fee record?')) {
            this.showToast('Delete fee - Feature coming soon', 'info');
        }
    }

    /**
     * Edit grade
     */
    editGrade(gradeId) {
        this.showToast('Edit grade - Feature coming soon', 'info');
    }

    /**
     * Show toast notification
     */
    showToast(message, type = 'info') {
        const toast = document.getElementById('toast');
        toast.textContent = message;
        toast.className = `toast show ${type}`;
        
        setTimeout(() => {
            toast.classList.remove('show');
        }, 3000);
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new EduPulseApp();
});

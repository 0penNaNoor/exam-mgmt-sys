const { createApp } = Vue;

createApp({
    data() {
        return {
            currentUser: null,
            authToken: localStorage.getItem('emp_token') || '',
            authMode: 'login',
            loading: false,

            // Role-based sub-navigation
            adminSubTab: 'all',
            examinerSubTab: 'all',
            studentSubTab: 'all',

            globalSearch: '',
            searchDropdownOpen: false,

            alertMessage: '',
            alertType: 'secondary',

            // Admin state
            stats: {},
            courses: [],
            examinations: [],
            examiners: [],
            adminBookings: [],
            adminSlotsList: [],
            adminHistory: [],
            adminStudents: [],
            selectedExamFilter: null,
            adminSlotExamFilter: null,

            courseForm: { id: null, course_code: '', name: '', description: '', department: '', isActive: true },
            examForm: {
                id: null,
                course_id: '',
                name: '',
                exam_type: 'Viva',
                duration: 30,
                max_marks: 100,
                slot_creation_start: '',
                slot_creation_end: '',
                booking_start: '',
                booking_end: '',
                status: 'Draft',
                instructions: '',
                examiner_ids: []
            },
            currentExamRubrics: null,
            rubricsList: [],
            newRubric: { criterion_name: '', max_marks: '', weightage: 1.0, description: '' },
            adminRescheduleSlotForm: { id: null, examination_name: '', examiner_name: '', date: '', start_time: '', end_time: '' },
            examinerSubmitting: false,
            examinerForm: { id: null, name: '', email: '', password: '', phone: '', department: '', is_active: true },
            
            rescheduleTarget: null,
            availableRescheduleSlots: [],
            newRescheduleSlotId: '',

            reassignTarget: null,
            reassignNewExaminerId: '',

            selectedExaminerForSlots: null,
            selectedExaminerSlotsList: [],

            // Examiner state
            examinerStats: {},
            examinerAssignedExams: [],
            examinerSlots: [],
            examinerBookings: [],
            slotForm: { id: null, examination_id: null, exam_name: '', date: '', start_time: '', end_time: '', capacity: 1, meeting_link: '' },
            evaluationData: null,
            rubricMarksMap: {},
            manualTotalMarks: 0,
            evaluationRemarks: '',

            // Student state
            studentStats: {},
            studentAvailableExams: [],
            studentBookingsList: [],
            studentResultsList: [],
            selectedExamForSlots: null,
            examSlotsForStudent: [],
            profileForm: { name: '', email: '', phone: '', department: '' },
            exportLoading: false,

            // Student filtering
            studentCourseFilter: '',
            studentStatusFilter: '',
            studentDateFilter: '',
            hideBookedExams: false,

            loginForm: { email: '', password: '' },
            registerForm: { name: '', email: '', password: '', phone: '', department: '' }
        };
    },

    computed: {
        targetReassignDepartment() {
            if (!this.reassignTarget) return '';
            if (this.reassignTarget.course_department) return this.reassignTarget.course_department;
            const examId = this.reassignTarget.examination_id;
            const examName = this.reassignTarget.examination_name;
            const exam = this.examinations.find(e => (examId && e.id === examId) || (examName && e.name === examName));
            if (exam) {
                if (exam.course_department) return exam.course_department;
                const c = this.courses.find(course => course.id === exam.course_id || course.course_code === exam.course_code);
                if (c && c.department) return c.department;
            }
            if (this.reassignTarget.course_code) {
                const c = this.courses.find(course => course.course_code === this.reassignTarget.course_code);
                if (c && c.department) return c.department;
            }
            if (this.reassignTarget.examiner_id) {
                const ex = this.examiners.find(e => e.id === this.reassignTarget.examiner_id);
                if (ex && ex.department) return ex.department;
            }
            return '';
        },
        eligibleExaminersForReassign() {
            if (!this.reassignTarget) return [];
            const targetDept = (this.targetReassignDepartment || '').trim().toUpperCase();
            if (!targetDept) return [];
            return this.examiners.filter(ex => {
                if (!ex.is_active || !ex.department) return false;
                if (this.reassignTarget.examiner_id && ex.id === this.reassignTarget.examiner_id) return false;
                return this.matchDept(ex.department, targetDept);
            });
        },
        filteredAdminStudents() {
            if (!this.globalSearch) return this.adminStudents;
            const q = this.globalSearch.toLowerCase();
            return this.adminStudents.filter(s =>
                (s.name && s.name.toLowerCase().includes(q)) ||
                (s.email && s.email.toLowerCase().includes(q)) ||
                (s.department && s.department.toLowerCase().includes(q)) ||
                (s.phone && s.phone.includes(q))
            );
        },
        selectedCourseDepartment() {
            if (!this.examForm.course_id) return '';
            const c = this.courses.find(x => x.id === this.examForm.course_id);
            return c ? (c.department || '') : '';
        },
        availableExaminersForExam() {
            if (!this.examForm.course_id) return [];
            const dept = (this.selectedCourseDepartment || '').trim().toUpperCase();
            if (!dept) return this.examiners.filter(ex => ex.is_active);
            return this.examiners.filter(ex => {
                if (!ex.is_active || !ex.department) return false;
                const exDept = ex.department.trim().toUpperCase();
                return exDept === dept || exDept.includes(dept) || dept.includes(exDept);
            });
        },
        activeExaminers() {
            return this.examiners.filter(e => e.is_active);
        },
        rubricTotalMarks() {
            return this.rubricsList.reduce((acc, r) => acc + (parseFloat(r.max_marks) || 0), 0);
        },
        filteredCourses() {
            if (!this.globalSearch) return this.courses;
            const q = this.globalSearch.toLowerCase();
            return this.courses.filter(c => 
                (c.course_code && c.course_code.toLowerCase().includes(q)) || 
                (c.name && c.name.toLowerCase().includes(q)) ||
                (c.department && c.department.toLowerCase().includes(q))
            );
        },
        filteredExaminations() {
            if (!this.globalSearch) return this.examinations;
            const q = this.globalSearch.toLowerCase();
            return this.examinations.filter(e => 
                (e.name && e.name.toLowerCase().includes(q)) || 
                (e.course_code && e.course_code.toLowerCase().includes(q)) || 
                (e.exam_type && e.exam_type.toLowerCase().includes(q))
            );
        },
        filteredExaminers() {
            if (!this.globalSearch) return this.examiners;
            const q = this.globalSearch.toLowerCase();
            return this.examiners.filter(e => 
                (e.name && e.name.toLowerCase().includes(q)) || 
                (e.email && e.email.toLowerCase().includes(q)) || 
                (e.department && e.department.toLowerCase().includes(q))
            );
        },
        filteredAdminBookings() {
            let list = this.adminBookings;
            if (this.selectedExamFilter) {
                list = list.filter(b => b.examination_id === this.selectedExamFilter);
            }
            if (!this.globalSearch) return list;
            const q = this.globalSearch.toLowerCase();
            return list.filter(b => 
                (b.student_name && b.student_name.toLowerCase().includes(q)) || 
                (b.examination_name && b.examination_name.toLowerCase().includes(q)) ||
                (b.examiner_name && b.examiner_name.toLowerCase().includes(q))
            );
        },
        filteredAdminSlots() {
            let list = this.adminSlotsList.filter(s => {
                if (s.examination_status === 'Completed' || s.status === 'Completed') return false;
                if (s.bookings && s.bookings.length > 0 && s.bookings.every(b => b.status === 'Completed')) return false;
                return true;
            });
            if (this.adminSlotExamFilter) {
                list = list.filter(s => s.examination_id === this.adminSlotExamFilter);
            }
            if (!this.globalSearch) return list;
            const q = this.globalSearch.toLowerCase();
            return list.filter(s => 
                (s.examiner_name && s.examiner_name.toLowerCase().includes(q)) || 
                (s.examination_name && s.examination_name.toLowerCase().includes(q)) ||
                (s.course_code && s.course_code.toLowerCase().includes(q)) ||
                (s.date && s.date.includes(q))
            );
        },
        filteredAdminHistory() {
            if (!this.globalSearch) return this.adminHistory;
            const q = this.globalSearch.toLowerCase();
            return this.adminHistory.filter(h => 
                (h.student_name && h.student_name.toLowerCase().includes(q)) || 
                (h.examination_name && h.examination_name.toLowerCase().includes(q)) ||
                (h.examiner_name && h.examiner_name.toLowerCase().includes(q))
            );
        },
        filteredExaminerAssignedExams() {
            if (!this.globalSearch) return this.examinerAssignedExams;
            const q = this.globalSearch.toLowerCase();
            return this.examinerAssignedExams.filter(e =>
                (e.name && e.name.toLowerCase().includes(q)) ||
                (e.course_code && e.course_code.toLowerCase().includes(q)) ||
                (e.exam_type && e.exam_type.toLowerCase().includes(q))
            );
        },
        filteredExaminerSlots() {
            if (!this.globalSearch) return this.examinerSlots;
            const q = this.globalSearch.toLowerCase();
            return this.examinerSlots.filter(s =>
                (s.examination_name && s.examination_name.toLowerCase().includes(q)) ||
                (s.date && s.date.includes(q))
            );
        },
        filteredExaminerBookings() {
            if (!this.globalSearch) return this.examinerBookings;
            const q = this.globalSearch.toLowerCase();
            return this.examinerBookings.filter(b =>
                (b.student_name && b.student_name.toLowerCase().includes(q)) ||
                (b.examination_name && b.examination_name.toLowerCase().includes(q))
            );
        },
        filteredStudentAvailableExams() {
            let list = this.studentAvailableExams;
            if (this.hideBookedExams) {
                list = list.filter(e => !this.isExamBooked(e.id));
            }
            if (this.studentCourseFilter) {
                list = list.filter(e => e.course_id === this.studentCourseFilter || e.course_code === this.studentCourseFilter);
            }
            if (this.studentStatusFilter) {
                if (this.studentStatusFilter === 'Open') {
                    list = list.filter(e => e.is_booking_open);
                } else if (this.studentStatusFilter === 'Closed') {
                    list = list.filter(e => !e.is_booking_open);
                } else if (this.studentStatusFilter === 'Booked') {
                    list = list.filter(e => this.isExamBooked(e.id));
                } else if (this.studentStatusFilter === 'Unbooked') {
                    list = list.filter(e => !this.isExamBooked(e.id) && e.is_booking_open);
                } else {
                    list = list.filter(e => e.status === this.studentStatusFilter);
                }
            }
            if (this.studentDateFilter) {
                list = list.filter(e => {
                    if (e.booking_start && e.booking_end) {
                        return this.studentDateFilter >= e.booking_start && this.studentDateFilter <= e.booking_end;
                    }
                    return true;
                });
            }
            if (!this.globalSearch) return list;
            const q = this.globalSearch.toLowerCase();
            return list.filter(e =>
                (e.name && e.name.toLowerCase().includes(q)) ||
                (e.course_code && e.course_code.toLowerCase().includes(q)) ||
                (e.course_name && e.course_name.toLowerCase().includes(q)) ||
                (e.exam_type && e.exam_type.toLowerCase().includes(q))
            );
        },
        filteredStudentBookingsList() {
            if (!this.globalSearch) return this.studentBookingsList;
            const q = this.globalSearch.toLowerCase();
            return this.studentBookingsList.filter(b =>
                (b.examination_name && b.examination_name.toLowerCase().includes(q)) ||
                (b.status && b.status.toLowerCase().includes(q)) ||
                (b.examiner_name && b.examiner_name.toLowerCase().includes(q))
            );
        },
        filteredStudentResultsList() {
            if (!this.globalSearch) return this.studentResultsList;
            const q = this.globalSearch.toLowerCase();
            return this.studentResultsList.filter(r =>
                (r.examination_name && r.examination_name.toLowerCase().includes(q)) ||
                (r.course_code && r.course_code.toLowerCase().includes(q))
            );
        },
        filteredExamSlotsForStudent() {
            if (!this.globalSearch) return this.examSlotsForStudent;
            const q = this.globalSearch.toLowerCase();
            return this.examSlotsForStudent.filter(s =>
                (s.examiner_name && s.examiner_name.toLowerCase().includes(q)) ||
                (s.date && s.date.includes(q)) ||
                (s.start_time && s.start_time.includes(q))
            );
        }
,
        liveSearchResults() {
            if (!this.globalSearch || !this.globalSearch.trim()) return [];
            const q = this.globalSearch.trim().toLowerCase();
            const results = [];

            // Courses
            if (this.courses && this.courses.length) {
                for (const c of this.courses) {
                    if ((c.course_code && c.course_code.toLowerCase().includes(q)) || 
                        (c.name && c.name.toLowerCase().includes(q)) ||
                        (c.department && c.department.toLowerCase().includes(q))) {
                        results.push({
                            type: 'Course',
                            badgeClass: 'badge bg-info text-dark',
                            title: `${c.course_code}: ${c.name}`,
                            subtitle: `Department: ${c.department || 'N/A'}`,
                            item: c,
                            category: 'course'
                        });
                    }
                }
            }

            // Examinations
            const examList = (this.currentUser && this.currentUser.role === 'examiner') 
                ? this.examinerAssignedExams 
                : ((this.currentUser && this.currentUser.role === 'student') ? this.studentAvailableExams : this.examinations);
            
            if (examList && examList.length) {
                for (const e of examList) {
                    if ((e.name && e.name.toLowerCase().includes(q)) ||
                        (e.course_code && e.course_code.toLowerCase().includes(q)) ||
                        (e.course_name && e.course_name.toLowerCase().includes(q)) ||
                        (e.exam_type && e.exam_type.toLowerCase().includes(q))) {
                        results.push({
                            type: 'Examination',
                            badgeClass: 'badge bg-primary',
                            title: `${e.name} (${e.course_code || 'Exam'})`,
                            subtitle: `Type: ${e.exam_type || 'Viva'} | Max Marks: ${e.max_marks || 100}`,
                            item: e,
                            category: 'exam'
                        });
                    }
                }
            }

            // Examiners
            if (this.examiners && this.examiners.length) {
                for (const ex of this.examiners) {
                    if ((ex.name && ex.name.toLowerCase().includes(q)) ||
                        (ex.email && ex.email.toLowerCase().includes(q)) ||
                        (ex.department && ex.department.toLowerCase().includes(q))) {
                        results.push({
                            type: 'Examiner',
                            badgeClass: 'badge bg-secondary',
                            title: `${ex.name}`,
                            subtitle: `Email: ${ex.email} | Dept: ${ex.department || 'N/A'} | Status: ${ex.is_active ? 'Active' : 'Inactive'}`,
                            item: ex,
                            category: 'examiner'
                        });
                    }
                }
            }

            // Bookings / Slots
            if (this.currentUser && this.currentUser.role === 'examiner' && this.examinerBookings) {
                for (const b of this.examinerBookings) {
                    if ((b.student_name && b.student_name.toLowerCase().includes(q)) ||
                        (b.examination_name && b.examination_name.toLowerCase().includes(q))) {
                        results.push({
                            type: 'Student Booking',
                            badgeClass: 'badge bg-warning text-dark',
                            title: `Student: ${b.student_name}`,
                            subtitle: `Exam: ${b.examination_name} | Slot #${b.slot_id} | Status: ${b.is_evaluated ? 'Evaluated' : 'Pending'}`,
                            item: b,
                            category: 'examiner_booking'
                        });
                    }
                }
            } else if (this.currentUser && this.currentUser.role === 'student' && this.studentBookingsList) {
                for (const b of this.studentBookingsList) {
                    if ((b.examination_name && b.examination_name.toLowerCase().includes(q)) ||
                        (b.course_name && b.course_name.toLowerCase().includes(q)) ||
                        (b.examiner_name && b.examiner_name.toLowerCase().includes(q))) {
                        results.push({
                            type: 'My Booking',
                            badgeClass: 'badge bg-success',
                            title: `${b.examination_name || 'Exam'}`,
                            subtitle: `Date: ${b.slot_date || b.booking_date} | Examiner: ${b.examiner_name} | Status: ${b.status}`,
                            item: b,
                            category: 'student_booking'
                        });
                    }
                }
            } else if (this.currentUser && this.currentUser.role === 'admin' && this.adminBookings) {
                for (const b of this.adminBookings) {
                    if ((b.student_name && b.student_name.toLowerCase().includes(q)) ||
                        (b.examination_name && b.examination_name.toLowerCase().includes(q)) ||
                        (b.examiner_name && b.examiner_name.toLowerCase().includes(q))) {
                        results.push({
                            type: 'Booking',
                            badgeClass: 'badge bg-warning text-dark',
                            title: `Booking #${b.id}: ${b.student_name}`,
                            subtitle: `Exam: ${b.examination_name} | Examiner: ${b.examiner_name} | Status: ${b.status}`,
                            item: b,
                            category: 'admin_booking'
                        });
                    }
                }
            }

            return results.slice(0, 15);
        },
    },

    mounted() {
        if (this.authToken) {
            this.checkSession();
        }
    },

    methods: {
        isExamBooked(examId) {
            if (!this.studentBookingsList || !examId) return false;
            return this.studentBookingsList.some(b => b.examination_id === examId && b.status !== 'Cancelled');
        },
        getExamBooking(examId) {
            if (!this.studentBookingsList || !examId) return null;
            return this.studentBookingsList.find(b => b.examination_id === examId && b.status !== 'Cancelled');
        },
        matchDept(d1, d2) {
            if (!d1 || !d2) return false;
            const a = d1.trim().toUpperCase();
            const b = d2.trim().toUpperCase();
            if (a === b || a.includes(b) || b.includes(a)) return true;
            const aliases = {
                'CSE': ['COMPUTER', 'CS', 'CSE'],
                'EEE': ['ELECTRICAL', 'EEE'],
                'ECE': ['ELECTRONICS', 'ECE'],
                'CIVIL': ['CIVIL'],
                'MECH': ['MECHANICAL', 'MECH'],
                'IT': ['INFORMATION TECHNOLOGY', 'IT']
            };
            for (const [key, list] of Object.entries(aliases)) {
                const matchA = (a === key || list.some(x => a.includes(x)));
                const matchB = (b === key || list.some(x => b.includes(x)));
                if (matchA && matchB) return true;
            }
            return false;
        },
        async fetchAdminStudents() {
            try {
                const res = await this.apiFetch('/api/admin/students');
                this.adminStudents = res.students || [];
            } catch (e) {}
        },
        openAdminRescheduleSlotModal(slot) {
            this.adminRescheduleSlotForm = {
                id: slot.id,
                examination_name: slot.examination_name || '',
                examiner_name: slot.examiner_name || '',
                date: slot.date || '',
                start_time: slot.start_time || '',
                end_time: slot.end_time || ''
            };
            this.getModal('adminSlotRescheduleModal')?.show();
        },

        async submitAdminRescheduleSlot() {
            try {
                if (!this.adminRescheduleSlotForm.date || !this.adminRescheduleSlotForm.start_time || !this.adminRescheduleSlotForm.end_time) {
                    this.showAlert('Please fill in slot date, start time, and end time.', 'danger');
                    return;
                }
                await this.apiFetch(`/api/admin/slots/${this.adminRescheduleSlotForm.id}/reschedule`, {
                    method: 'POST',
                    body: {
                        date: this.adminRescheduleSlotForm.date,
                        start_time: this.adminRescheduleSlotForm.start_time,
                        end_time: this.adminRescheduleSlotForm.end_time
                    }
                });
                this.showAlert('Examination slot rescheduled successfully.', 'success');
                this.getModal('adminSlotRescheduleModal')?.hide();
                await this.fetchAdminSlots();
                await this.fetchAdminBookings();
            } catch (e) {
                this.showAlert(e.message || 'Failed to reschedule slot.', 'danger');
            }
        },
        selectSearchResult(res) {
            this.searchDropdownOpen = false;
            if (!this.currentUser) return;
            if (this.currentUser.role === 'admin') {
                if (res.category === 'course') {
                    this.adminSubTab = 'courses';
                    this.$nextTick(() => {
                        const el = document.getElementById('courses-section');
                        if (el) el.scrollIntoView({ behavior: 'smooth' });
                    });
                } else if (res.category === 'exam') {
                    this.adminSubTab = 'examinations';
                    this.$nextTick(() => {
                        const el = document.getElementById('examinations-section');
                        if (el) el.scrollIntoView({ behavior: 'smooth' });
                    });
                } else if (res.category === 'examiner') {
                    this.adminSubTab = 'examiners';
                    this.$nextTick(() => {
                        const el = document.getElementById('examiners-section');
                        if (el) el.scrollIntoView({ behavior: 'smooth' });
                    });
                } else if (res.category === 'admin_booking') {
                    this.adminSubTab = 'bookings';
                    this.$nextTick(() => {
                        const el = document.getElementById('bookings-section');
                        if (el) el.scrollIntoView({ behavior: 'smooth' });
                    });
                }
            } else if (this.currentUser.role === 'examiner') {
                if (res.category === 'exam') {
                    this.examinerSubTab = 'assigned';
                    this.$nextTick(() => {
                        const el = document.getElementById('assigned-exams-section');
                        if (el) el.scrollIntoView({ behavior: 'smooth' });
                    });
                } else if (res.category === 'examiner_booking') {
                    this.examinerSubTab = 'evaluations';
                    this.$nextTick(() => {
                        const el = document.getElementById('examiner-evaluations-section');
                        if (el) el.scrollIntoView({ behavior: 'smooth' });
                        this.openEvaluationModal(res.item);
                    });
                }
            } else if (this.currentUser.role === 'student') {
                if (res.category === 'exam') {
                    this.studentSubTab = 'exams';
                    this.$nextTick(() => {
                        const el = document.getElementById('available-exams-section');
                        if (el) el.scrollIntoView({ behavior: 'smooth' });
                        if (res.item.is_eligible) {
                            this.viewExamSlots(res.item);
                        }
                    });
                } else if (res.category === 'course') {
                    this.studentSubTab = 'exams';
                    this.studentCourseFilter = res.item.id;
                    this.$nextTick(() => {
                        const el = document.getElementById('available-exams-section');
                        if (el) el.scrollIntoView({ behavior: 'smooth' });
                    });
                } else if (res.category === 'student_booking') {
                    this.studentSubTab = 'bookings';
                    this.$nextTick(() => {
                        const el = document.getElementById('my-bookings-section');
                        if (el) el.scrollIntoView({ behavior: 'smooth' });
                    });
                }
            }
        },

        closeSearchDropdownWithDelay() {
            setTimeout(() => {
                this.searchDropdownOpen = false;
            }, 250);
        },

        showAlert(msg, type = 'success') {
            this.alertMessage = msg;
            this.alertType = type;
            window.scrollTo({ top: 0, behavior: 'smooth' });
            setTimeout(() => {
                if (this.alertMessage === msg) this.alertMessage = '';
            }, 6000);
        },

        getModal(id) {
            const el = document.getElementById(id);
            if (!el) return null;
            return bootstrap.Modal.getOrCreateInstance(el);
        },

        getStatusBadgeClass(status) {
            switch (status) {
                case 'Booking Open':
                case 'Available':
                case 'Booked':
                case 'Completed':
                    return 'badge bg-success';
                case 'Slot Creation':
                case 'Pending':
                    return 'badge bg-warning text-dark';
                case 'Full':
                case 'Closed':
                case 'Cancelled':
                    return 'badge bg-danger';
                default:
                    return 'badge bg-secondary';
            }
        },

        async apiFetch(url, options = {}) {
            options.headers = options.headers || {};
            if (this.authToken) {
                options.headers['Authorization'] = `Bearer ${this.authToken}`;
            }
            if (options.body && typeof options.body === 'object') {
                options.headers['Content-Type'] = 'application/json';
                options.body = JSON.stringify(options.body);
            }

            try {
                const response = await fetch(url, options);
                const data = await response.json();
                if (!response.ok) {
                    throw new Error(data.error || 'Server request failed');
                }
                return data;
            } catch (err) {
                this.showAlert(err.message, 'danger');
                throw err;
            }
        },

        async handleLogin() {
            this.loading = true;
            try {
                const res = await this.apiFetch('/api/auth/login', {
                    method: 'POST',
                    body: this.loginForm
                });
                this.authToken = res.token;
                localStorage.setItem('emp_token', res.token);
                this.currentUser = res.user;
                this.showAlert(`Welcome back, ${res.user.name}!`, 'success');
                this.loadRoleData();
            } catch (e) {
            } finally {
                this.loading = false;
            }
        },

        async handleRegister() {
            this.loading = true;
            try {
                const res = await this.apiFetch('/api/auth/register', {
                    method: 'POST',
                    body: this.registerForm
                });
                this.authToken = res.token;
                localStorage.setItem('emp_token', res.token);
                this.currentUser = res.user;
                this.showAlert('Registration successful! Welcome to the portal.', 'success');
                this.loadRoleData();
            } catch (e) {
            } finally {
                this.loading = false;
            }
        },

        async checkSession() {
            try {
                const res = await this.apiFetch('/api/auth/me');
                this.currentUser = res.user;
                this.loadRoleData();
            } catch (e) {
                this.handleLogout();
            }
        },

        async handleLogout() {
            try {
                await this.apiFetch('/api/auth/logout', { method: 'POST' });
            } catch (e) {}
            this.authToken = '';
            localStorage.removeItem('emp_token');
            this.currentUser = null;
            this.authMode = 'login';
            this.adminSubTab = 'all';
            this.examinerSubTab = 'all';
            this.studentSubTab = 'all';
            this.showAlert('You have been signed out.', 'secondary');
        },

        loadRoleData() {
            if (!this.currentUser) return;
            if (this.currentUser.role === 'admin') {
                this.adminSubTab = 'all';
                this.fetchAdminStats();
                this.fetchAdminStudents();
                this.fetchCourses();
                this.fetchExaminations();
                this.fetchExaminers();
                this.fetchAdminBookings();
                this.fetchAdminSlots();
                this.fetchAdminHistory();
                this.renderCharts();
            } else if (this.currentUser.role === 'examiner') {
                this.examinerSubTab = 'all';
                this.fetchExaminerDashboard();
                this.fetchExaminerAssignedExams();
                this.fetchExaminerSlots();
                this.fetchExaminerBookings();
            } else if (this.currentUser.role === 'student') {
                this.studentSubTab = 'all';
                this.fetchStudentDashboard();
                this.fetchStudentExams();
                this.fetchStudentBookings();
                this.fetchStudentResults();
            }
        },

        // --- Admin Functions ---
        async fetchAdminStats() {
            try {
                const res = await this.apiFetch('/api/admin/stats');
                this.stats = res;
            } catch (e) {}
        },

        async fetchCourses() {
            try {
                const res = await this.apiFetch('/api/courses');
                this.courses = res.courses || [];
            } catch (e) {}
        },

        async fetchExaminations() {
            try {
                const res = await this.apiFetch('/api/examinations');
                this.examinations = res.examinations || [];
            } catch (e) {}
        },

        async fetchExaminers() {
            try {
                const res = await this.apiFetch('/api/examiners');
                this.examiners = res.examiners || [];
            } catch (e) {}
        },

        async fetchAdminBookings() {
            try {
                let url = '/api/admin/bookings';
                if (this.selectedExamFilter) url += `?exam_id=${this.selectedExamFilter}`;
                const res = await this.apiFetch(url);
                this.adminBookings = res.bookings || [];
            } catch (e) {}
        },

        async fetchAdminSlots() {
            try {
                let url = '/api/admin/slots';
                if (this.adminSlotExamFilter) url += `?exam_id=${this.adminSlotExamFilter}`;
                const res = await this.apiFetch(url);
                this.adminSlotsList = res.slots || [];
            } catch (e) {}
        },

        async fetchAdminHistory() {
            try {
                const res = await this.apiFetch('/api/admin/history');
                this.adminHistory = res.history || [];
            } catch (e) {}
        },

        openCourseModal(c = null) {
            if (c) {
                this.courseForm = { 
                    id: c.id, 
                    course_code: c.course_code, 
                    name: c.name, 
                    description: c.description, 
                    department: c.department || '', 
                    isActive: c.status === 'active' 
                };
            } else {
                this.courseForm = { id: null, course_code: '', name: '', description: '', department: '', isActive: true };
            }
            this.getModal('courseModal')?.show();
        },

        async saveCourse() {
            const payload = {
                course_code: this.courseForm.course_code,
                name: this.courseForm.name,
                description: this.courseForm.description,
                department: this.courseForm.department,
                status: this.courseForm.isActive ? 'active' : 'inactive'
            };
            try {
                if (this.courseForm.id) {
                    await this.apiFetch(`/api/courses/${this.courseForm.id}`, { method: 'PUT', body: payload });
                    this.showAlert('Course updated successfully.');
                } else {
                    await this.apiFetch('/api/courses', { method: 'POST', body: payload });
                    this.showAlert('Course created successfully.');
                }
                this.getModal('courseModal')?.hide();
                await this.fetchCourses();
                await this.fetchAdminStats();
                this.fetchAdminStudents();
            } catch (e) {}
        },

        async deleteCourse(id) {
            if (!confirm('Are you sure you want to delete this course? All associated exams will also be removed.')) return;
            try {
                await this.apiFetch(`/api/courses/${id}`, { method: 'DELETE' });
                this.showAlert('Course deleted.');
                await this.fetchCourses();
                await this.fetchAdminStats();
                this.fetchAdminStudents();
            } catch (e) {}
        },

        openExamModal(e = null) {
            if (e) {
                this.examForm = {
                    id: e.id,
                    course_id: e.course_id,
                    name: e.name,
                    exam_type: e.exam_type,
                    duration: e.duration,
                    max_marks: e.max_marks,
                    slot_creation_start: e.slot_creation_start || '',
                    slot_creation_end: e.slot_creation_end || '',
                    booking_start: e.booking_start || '',
                    booking_end: e.booking_end || '',
                    status: e.status,
                    instructions: e.instructions || '',
                    examiner_ids: e.assigned_examiners ? e.assigned_examiners.map(x => x.id) : []
                };
            } else {
                this.examForm = {
                    id: null,
                    course_id: this.courses.length ? this.courses[0].id : '',
                    name: '',
                    exam_type: 'Viva',
                    duration: 30,
                    max_marks: 100,
                    slot_creation_start: '',
                    slot_creation_end: '',
                    booking_start: '',
                    booking_end: '',
                    status: 'Draft',
                    instructions: '',
                    examiner_ids: []
                };
            }
            this.getModal('examModal')?.show();
        },

        async saveExam() {
            try {
                if (this.examForm.id) {
                    await this.apiFetch(`/api/examinations/${this.examForm.id}`, { method: 'PUT', body: this.examForm });
                    this.showAlert('Examination updated successfully.');
                } else {
                    await this.apiFetch('/api/examinations', { method: 'POST', body: this.examForm });
                    this.showAlert('Examination created successfully.');
                }
                this.getModal('examModal')?.hide();
                await this.fetchExaminations();
                await this.fetchAdminStats();
                this.fetchAdminStudents();
            } catch (e) {}
        },

        async deleteExam(id) {
            if (!confirm('Are you sure you want to delete this examination?')) return;
            try {
                await this.apiFetch(`/api/examinations/${id}`, { method: 'DELETE' });
                this.showAlert('Examination removed.');
                await this.fetchExaminations();
                await this.fetchAdminStats();
                this.fetchAdminStudents();
            } catch (e) {}
        },

        async togglePublishResults(e) {
            const newPublish = !e.results_published;
            try {
                await this.apiFetch(`/api/examinations/${e.id}/publish-results`, {
                    method: 'POST',
                    body: { publish: newPublish }
                });
                this.showAlert(`Results for ${e.name} are now ${newPublish ? 'Published' : 'Unpublished'}.`);
                await this.fetchExaminations();
            } catch (e) {}
        },

        async setExamStatus(examId, status) {
            if (!confirm(`Are you sure you want to change examination status to '${status}'?`)) return;
            try {
                const res = await this.apiFetch(`/api/examinations/${examId}/status`, {
                    method: 'POST',
                    body: { status }
                });
                this.showAlert(res.message || `Status updated to ${status}.`);
                await this.fetchExaminations();
                await this.fetchAdminStats();
                this.fetchAdminStudents();
            } catch (e) {}
        },

        async openRubricsModal(e) {
            this.currentExamRubrics = e;
            this.newRubric = { criterion_name: '', max_marks: '', weightage: 1.0, description: '' };
            await this.loadRubrics(e.id);
            this.getModal('rubricsModal')?.show();
        },

        async loadRubrics(examId) {
            try {
                const res = await this.apiFetch(`/api/examinations/${examId}/rubrics`);
                this.rubricsList = res.rubrics || [];
            } catch (e) {}
        },

        async addRubricCriterion() {
            if (!this.currentExamRubrics) return;
            try {
                await this.apiFetch(`/api/examinations/${this.currentExamRubrics.id}/rubrics`, {
                    method: 'POST',
                    body: this.newRubric
                });
                this.showAlert('Rubric criterion added successfully.');
                this.newRubric = { criterion_name: '', max_marks: '', weightage: 1.0, description: '' };
                await this.loadRubrics(this.currentExamRubrics.id);
                await this.fetchExaminations();
            } catch (e) {}
        },

        async deleteRubric(rubricId) {
            if (!confirm('Are you sure you want to delete this rubric criterion?')) return;
            try {
                await this.apiFetch(`/api/rubrics/${rubricId}`, { method: 'DELETE' });
                this.showAlert('Rubric criterion deleted.');
                await this.loadRubrics(this.currentExamRubrics.id);
                await this.fetchExaminations();
            } catch (e) {}
        },

        openExaminerModal(ex = null) {
            if (ex) {
                this.examinerForm = {
                    id: ex.id,
                    name: ex.name,
                    email: ex.email,
                    password: '',
                    phone: ex.phone || ex.examiner_profile?.contact_details || '',
                    department: ex.department || '',
                    is_active: ex.is_active
                };
            } else {
                this.examinerForm = { id: null, name: '', email: '', password: 'examiner123', phone: '', department: '', is_active: true };
            }
            this.getModal('examinerModal')?.show();
        },

        async saveExaminer() {
            if (this.examinerSubmitting) return;
            this.examinerSubmitting = true;
            try {
                if (this.examinerForm.id) {
                    await this.apiFetch(`/api/examiners/${this.examinerForm.id}`, { method: 'PUT', body: this.examinerForm });
                    this.showAlert('Examiner details updated.');
                } else {
                    await this.apiFetch('/api/examiners', { method: 'POST', body: this.examinerForm });
                    this.showAlert('New examiner created and credentials sent.');
                }
                this.getModal('examinerModal')?.hide();
                this.globalSearch = '';
                await this.fetchExaminers();
                await this.fetchAdminStats();
                this.fetchAdminStudents();
            } catch (e) {
            } finally {
                this.examinerSubmitting = false;
            }
        },

        async toggleExaminerStatus(id) {
            try {
                const res = await this.apiFetch(`/api/examiners/${id}/toggle-status`, { method: 'POST' });
                this.showAlert(res.message || 'Examiner status updated.');
                this.globalSearch = '';
                await this.fetchExaminers();
                await this.fetchAdminStats();
                this.fetchAdminStudents();
            } catch (e) {}
        },

        async deactivateExaminer(id) {
            if (!confirm('Deactivate this examiner account?')) return;
            try {
                await this.apiFetch(`/api/examiners/${id}`, { method: 'DELETE' });
                this.showAlert('Examiner deactivated.');
                this.globalSearch = '';
                await this.fetchExaminers();
                await this.fetchAdminStats();
                this.fetchAdminStudents();
            } catch (e) {}
        },

        viewExaminerSlots(ex) {
            this.selectedExaminerForSlots = ex;
            this.selectedExaminerSlotsList = this.adminSlotsList.filter(s => s.examiner_id === ex.id);
            this.getModal('examinerSlotsModal')?.show();
        },

        async openRescheduleModal(booking) {
            this.rescheduleTarget = booking;
            this.newRescheduleSlotId = '';
            try {
                const res = await this.apiFetch(`/api/student/examinations/${booking.examination_id}/slots`);
                const targetDept = booking.course_department || '';
                this.availableRescheduleSlots = (res.slots || []).filter(s => {
                    if (s.available_seats <= 0 || s.id === booking.slot_id) return false;
                    if (s.status === 'Completed' || s.examination_status === 'Completed') return false;
                    if (targetDept && s.examiner_department) {
                        return this.matchDept(s.examiner_department, targetDept);
                    }
                    return true;
                });
                this.getModal('rescheduleModal')?.show();
            } catch (e) {}
        },

        async submitReschedule() {
            if (!this.rescheduleTarget || !this.newRescheduleSlotId) return;
            try {
                await this.apiFetch(`/api/admin/bookings/${this.rescheduleTarget.id}/reschedule`, {
                    method: 'POST',
                    body: { new_slot_id: this.newRescheduleSlotId }
                });
                this.showAlert('Booking rescheduled successfully.');
                this.getModal('rescheduleModal')?.hide();
                await this.fetchAdminBookings();
                await this.fetchAdminSlots();
                await this.fetchAdminStats();
                this.fetchAdminStudents();
            } catch (e) {}
        },

        openReassignExaminerModal(target) {
            this.reassignTarget = target;
            this.reassignNewExaminerId = '';
            this.getModal('reassignModal')?.show();
        },

        async submitReassignExaminer() {
            if (!this.reassignTarget || !this.reassignNewExaminerId) return;
            const slotId = this.reassignTarget.slot_id || this.reassignTarget.id;
            try {
                await this.apiFetch(`/api/admin/slots/${slotId}/reassign-examiner`, {
                    method: 'POST',
                    body: { new_examiner_id: this.reassignNewExaminerId }
                });
                this.showAlert('Examiner reassigned successfully.');
                this.getModal('reassignModal')?.hide();
                await this.fetchAdminBookings();
                await this.fetchAdminSlots();
            } catch (e) {}
        },

        async runDailyReminders() {
            this.loading = true;
            try {
                const res = await this.apiFetch('/api/tasks/run-reminders', { method: 'POST' });
                this.showAlert(`Reminders completed: ${res.result?.reminders_sent || 0} reminders sent.`);
            } catch (e) {} finally {
                this.loading = false;
            }
        },

        async runMonthlyReport() {
            this.loading = true;
            try {
                await this.apiFetch('/api/tasks/run-monthly-report', { method: 'POST' });
                this.showAlert('Monthly report generated and emailed to Administrator.');
            } catch (e) {} finally {
                this.loading = false;
            }
        },

        // --- Examiner Functions ---
        async fetchExaminerDashboard() {
            try {
                const res = await this.apiFetch('/api/examiner/dashboard');
                this.examinerStats = res;
            } catch (e) {}
        },

        async fetchExaminerAssignedExams() {
            try {
                const res = await this.apiFetch('/api/examiner/assigned-exams');
                this.examinerAssignedExams = res.examinations || [];
            } catch (e) {}
        },

        async fetchExaminerSlots() {
            try {
                const res = await this.apiFetch('/api/examiner/slots');
                this.examinerSlots = res.slots || [];
            } catch (e) {}
        },

        async fetchExaminerBookings() {
            try {
                const res = await this.apiFetch('/api/examiner/bookings');
                this.examinerBookings = res.bookings || [];
            } catch (e) {}
        },

        openCreateSlotModal(exam = null) {
            let defaultExamId = null;
            let defaultExamName = '';
            if (exam) {
                defaultExamId = exam.id;
                defaultExamName = exam.name;
            } else if (this.examinerAssignedExams && this.examinerAssignedExams.length > 0) {
                const openExam = this.examinerAssignedExams.find(e => e.is_slot_creation_open) || this.examinerAssignedExams[0];
                defaultExamId = openExam.id;
                defaultExamName = openExam.name;
            }
            const todayStr = new Date().toISOString().split('T')[0];
            this.slotForm = {
                id: null,
                examination_id: defaultExamId,
                exam_name: defaultExamName,
                date: todayStr,
                start_time: '10:00',
                end_time: '10:30',
                capacity: 1,
                meeting_link: ''
            };
            this.getModal('slotModal')?.show();
        },

        openEditSlotModal(slot) {
            this.slotForm = {
                id: slot.id,
                examination_id: slot.examination_id,
                exam_name: slot.examination_name,
                date: slot.date,
                start_time: slot.start_time,
                end_time: slot.end_time,
                capacity: slot.capacity,
                meeting_link: slot.meeting_link
            };
            this.getModal('slotModal')?.show();
        },

        async saveSlot() {
            if (!this.slotForm.examination_id) {
                this.showAlert('Please select an examination.', 'danger');
                return;
            }
            try {
                if (this.slotForm.id) {
                    await this.apiFetch(`/api/examiner/slots/${this.slotForm.id}`, { method: 'PUT', body: this.slotForm });
                    this.showAlert('Slot updated successfully.');
                } else {
                    await this.apiFetch('/api/examiner/slots', { method: 'POST', body: this.slotForm });
                    this.showAlert('Slot created successfully.');
                }
                this.getModal('slotModal')?.hide();
                await this.fetchExaminerSlots();
                await this.fetchExaminerDashboard();
            } catch (e) {}
        },

        async deleteExaminerSlot(slotId) {
            if (!confirm('Are you sure you want to remove this slot?')) return;
            try {
                await this.apiFetch(`/api/examiner/slots/${slotId}`, { method: 'DELETE' });
                this.showAlert('Slot removed successfully.');
                await this.fetchExaminerSlots();
                await this.fetchExaminerDashboard();
            } catch (e) {}
        },

        async openEvaluationModal(booking) {
            try {
                const res = await this.apiFetch(`/api/examiner/evaluation/${booking.id}`);
                this.evaluationData = res;
                this.rubricMarksMap = {};
                this.manualTotalMarks = 0;
                this.evaluationRemarks = '';

                if (res.evaluation) {
                    this.manualTotalMarks = res.evaluation.total_marks;
                    this.evaluationRemarks = res.evaluation.remarks || '';
                    if (res.evaluation.rubric_scores) {
                        res.evaluation.rubric_scores.forEach(rs => {
                            this.rubricMarksMap[rs.rubric_id] = rs.marks_awarded;
                        });
                    }
                }
                this.getModal('evaluationModal')?.show();
            } catch (e) {}
        },

        async submitEvaluationForm() {
            if (!this.evaluationData) return;
            const bookingId = this.evaluationData.booking.id;
            const rubricScores = [];
            for (const r of this.evaluationData.rubrics) {
                rubricScores.push({
                    rubric_id: r.id,
                    marks_awarded: parseFloat(this.rubricMarksMap[r.id] || 0)
                });
            }

            const payload = {
                remarks: this.evaluationRemarks,
                rubric_scores: rubricScores,
                total_marks: parseFloat(this.manualTotalMarks || 0)
            };

            try {
                await this.apiFetch(`/api/examiner/evaluation/${bookingId}`, {
                    method: 'POST',
                    body: payload
                });
                this.showAlert('Evaluation saved and marks recorded successfully.');
                this.getModal('evaluationModal')?.hide();
                await this.fetchExaminerBookings();
                await this.fetchExaminerDashboard();
            } catch (e) {}
        },

        // --- Student Functions ---
        async fetchStudentDashboard() {
            try {
                const res = await this.apiFetch('/api/student/dashboard');
                this.studentStats = res;
            } catch (e) {}
        },

        async fetchStudentExams() {
            try {
                const res = await this.apiFetch('/api/student/examinations');
                this.studentAvailableExams = res.examinations || [];
            } catch (e) {}
        },

        async fetchStudentBookings() {
            try {
                const res = await this.apiFetch('/api/student/bookings');
                this.studentBookingsList = res.bookings || [];
            } catch (e) {}
        },

        async fetchStudentResults() {
            try {
                const res = await this.apiFetch('/api/student/results');
                this.studentResultsList = res.results || [];
            } catch (e) {}
        },

        async viewAvailableSlotsForExam(exam) {
            this.selectedExamForSlots = exam;
            try {
                const res = await this.apiFetch(`/api/student/examinations/${exam.id}/slots`);
                this.examSlotsForStudent = res.slots || [];
                this.getModal('studentSlotsModal')?.show();
            } catch (e) {}
        },

        async confirmBookSlot(slot) {
            if (!confirm(`Confirm booking for ${this.selectedExamForSlots?.name} on ${slot.date} (${slot.start_time} - ${slot.end_time})?`)) return;
            try {
                await this.apiFetch('/api/student/book-slot', {
                    method: 'POST',
                    body: { slot_id: slot.id }
                });
                this.showAlert('Examination slot booked successfully!', 'success');
                this.getModal('studentSlotsModal')?.hide();
                await this.fetchStudentBookings();
                await this.fetchStudentDashboard();
                await this.fetchStudentExams();
            } catch (e) {}
        },

        async cancelBooking(booking) {
            if (!confirm(`Cancel booking for ${booking.examination_name} on ${booking.exam_date}?`)) return;
            try {
                await this.apiFetch(`/api/student/cancel-booking/${booking.id}`, { method: 'POST' });
                this.showAlert('Booking cancelled.');
                await this.fetchStudentBookings();
                await this.fetchStudentDashboard();
                await this.fetchStudentExams();
            } catch (e) {}
        },

        openProfileModal() {
            if (this.currentUser) {
                this.profileForm = {
                    name: this.currentUser.name,
                    email: this.currentUser.email,
                    phone: this.currentUser.phone || '',
                    department: this.currentUser.department || ''
                };
                this.getModal('profileModal')?.show();
            }
        },

        async updateProfile() {
            try {
                const res = await this.apiFetch('/api/student/profile', {
                    method: 'PUT',
                    body: this.profileForm
                });
                this.currentUser.name = res.profile.name;
                this.currentUser.phone = res.profile.phone;
                this.currentUser.department = res.profile.department;
                this.showAlert('Profile updated successfully.');
                this.getModal('profileModal')?.hide();
                await this.fetchStudentExams();
                await this.fetchStudentExams();
            } catch (e) {}
        },

        async triggerCsvExport() {
            this.exportLoading = true;
            try {
                const headers = {};
                if (this.authToken) {
                    headers['Authorization'] = `Bearer ${this.authToken}`;
                }
                const response = await fetch('/api/student/export-csv-direct', { headers });
                if (!response.ok) {
                    throw new Error('Failed to download CSV export');
                }
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `student_${this.currentUser.id}_exam_history_${new Date().toISOString().slice(0, 10)}.csv`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                window.URL.revokeObjectURL(url);
                this.showAlert('Examination history successfully exported as CSV!', 'success');
            } catch (err) {
                this.showAlert(err.message || 'CSV export failed. Please try again.', 'danger');
            } finally {
                this.exportLoading = false;
            }
        },

        renderCharts() {
            this.$nextTick(() => {
                if (typeof Chart === 'undefined') return;

                const ctx1 = document.getElementById('examCapacityChart');
                if (ctx1 && this.stats) {
                    const existingChart1 = Chart.getChart(ctx1);
                    if (existingChart1) existingChart1.destroy();

                    new Chart(ctx1, {
                        type: 'bar',
                        data: {
                            labels: ['Courses', 'Examinations', 'Slots', 'Bookings'],
                            datasets: [{
                                label: 'System Overview Count',
                                data: [
                                    this.stats.courses_count || 0,
                                    this.stats.examinations_count || 0,
                                    this.stats.slots_count || 0,
                                    this.stats.bookings_count || 0
                                ],
                                backgroundColor: ['#198754', '#212529', '#ffc107', '#0dcaf0']
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false,
                            plugins: { legend: { display: false } },
                            scales: { y: { beginAtZero: true } }
                        }
                    });
                }

                const ctx2 = document.getElementById('resultsDistributionChart');
                if (ctx2 && this.stats) {
                    const existingChart2 = Chart.getChart(ctx2);
                    if (existingChart2) existingChart2.destroy();

                    new Chart(ctx2, {
                        type: 'doughnut',
                        data: {
                            labels: ['Completed Bookings', 'Pending Bookings'],
                            datasets: [{
                                data: [
                                    this.stats.completed_bookings_count || 0,
                                    Math.max(0, (this.stats.bookings_count || 0) - (this.stats.completed_bookings_count || 0))
                                ],
                                backgroundColor: ['#198754', '#dee2e6']
                            }]
                        },
                        options: {
                            responsive: true,
                            maintainAspectRatio: false
                        }
                    });
                }
            });
        }
    }
}).mount('#app');

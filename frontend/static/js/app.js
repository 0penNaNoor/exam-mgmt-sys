const { createApp } = Vue;

createApp({
    data() {
        return {
            currentUser: null,
            authToken: localStorage.getItem('emp_token') || '',
            authMode: 'login',
            loading: false,

            // Role-based sub-navigation
            alertMessage: '',
            alertType: 'secondary',

            loginForm: { email: '', password: '' },
            registerForm: { name: '', email: '', password: '', phone: '', department: '' }
        };
    },
    mounted() {
        if (this.authToken) {
            this.checkSession();
        }
    },

    methods: {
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
        },

    }
}).mount('#app');

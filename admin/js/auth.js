/**
 * August PresseSpiegel CMS - Authentication Handler
 */

class Auth {
    constructor() {
        this.user = null;
    }

    /**
     * Check if user is authenticated
     */
    isAuthenticated() {
        return !!localStorage.getItem('access_token');
    }

    /**
     * Require authentication - redirect to login if not authenticated
     */
    async requireAuth() {
        if (!this.isAuthenticated()) {
            window.location.href = '/admin/login.html';
            return false;
        }

        try {
            this.user = await api.getCurrentUser();
            return true;
        } catch (error) {
            if (error.status === 401) {
                window.location.href = '/admin/login.html';
                return false;
            }
            throw error;
        }
    }

    /**
     * Require admin role
     */
    async requireAdmin() {
        await this.requireAuth();
        if (this.user && this.user.role !== 'admin') {
            alert('Admin access required');
            window.location.href = '/admin/';
            return false;
        }
        return true;
    }

    /**
     * Get current user
     */
    getUser() {
        return this.user;
    }

    /**
     * Check if current user is admin
     */
    isAdmin() {
        return this.user && this.user.role === 'admin';
    }

    /**
     * Login
     */
    async login(username, password) {
        await api.login(username, password);
        this.user = await api.getCurrentUser();
        return this.user;
    }

    /**
     * Logout
     */
    async logout() {
        await api.logout();
        this.user = null;
        window.location.href = '/admin/login.html';
    }

    /**
     * Update header with user info
     */
    updateHeader() {
        const userNameEl = document.getElementById('user-name');
        const logoutBtn = document.getElementById('logout-btn');

        if (userNameEl && this.user) {
            userNameEl.textContent = this.user.display_name || this.user.username;
        }

        if (logoutBtn) {
            logoutBtn.addEventListener('click', (e) => {
                e.preventDefault();
                this.logout();
            });
        }
    }
}

// Global instance
const auth = new Auth();

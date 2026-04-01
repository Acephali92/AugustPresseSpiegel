/**
 * August PresseSpiegel CMS - Main App Logic
 * Enhanced with Design System v2.0
 */

// ==============================================
// Utility Functions
// ==============================================

const utils = {
    /**
     * Format date for display
     */
    formatDate(dateString) {
        if (!dateString) return '-';
        const date = new Date(dateString);
        return date.toLocaleDateString('de-DE', {
            day: '2-digit',
            month: '2-digit',
            year: 'numeric',
        });
    },

    /**
     * Format date with time
     */
    formatDateTime(dateString) {
        if (!dateString) return '-';
        const date = new Date(dateString);
        return date.toLocaleDateString('de-DE', {
            day: '2-digit',
            month: '2-digit',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
        });
    },

    /**
     * Format file size
     */
    formatFileSize(bytes) {
        if (!bytes) return '-';
        const units = ['B', 'KB', 'MB', 'GB'];
        let size = bytes;
        let unit = 0;
        while (size >= 1024 && unit < units.length - 1) {
            size /= 1024;
            unit++;
        }
        return `${size.toFixed(1)} ${units[unit]}`;
    },

    /**
     * Get status badge HTML
     */
    getStatusBadge(status) {
        const badges = {
            draft: '<span class="badge badge-draft">Entwurf</span>',
            review: '<span class="badge badge-review">Review</span>',
            published: '<span class="badge badge-published">Veröffentlicht</span>',
        };
        return badges[status] || status;
    },

    /**
     * Get role badge HTML
     */
    getRoleBadge(role) {
        const badges = {
            admin: '<span class="badge badge-admin">Admin</span>',
            author: '<span class="badge badge-author">Autor</span>',
        };
        return badges[role] || role;
    },

    /**
     * Show alert message (legacy support)
     */
    showAlert(message, type = 'success') {
        // Use toast system if available
        if (window.toast) {
            toast.show(message, type);
            return;
        }

        // Fallback to inline alert
        const container = document.getElementById('alert-container');
        if (!container) return;

        const alert = document.createElement('div');
        alert.className = `alert alert-${type}`;
        alert.textContent = message;

        container.innerHTML = '';
        container.appendChild(alert);

        setTimeout(() => {
            alert.remove();
        }, 5000);
    },

    /**
     * Escape HTML
     */
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    },

    /**
     * Generate slug from title
     */
    generateSlug(title) {
        return title
            .toLowerCase()
            .replace(/ä/g, 'ae')
            .replace(/ö/g, 'oe')
            .replace(/ü/g, 'ue')
            .replace(/ß/g, 'ss')
            .replace(/[^a-z0-9]+/g, '-')
            .replace(/^-|-$/g, '')
            .substring(0, 100);
    },

    /**
     * Debounce function
     */
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    /**
     * Throttle function
     */
    throttle(func, limit) {
        let inThrottle;
        return function(...args) {
            if (!inThrottle) {
                func.apply(this, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    },
};

// ==============================================
// Toast Notification System
// ==============================================

const toast = {
    container: null,

    init() {
        // Create toast container if it doesn't exist
        if (!document.querySelector('.toast-container')) {
            this.container = document.createElement('div');
            this.container.className = 'toast-container';
            document.body.appendChild(this.container);
        } else {
            this.container = document.querySelector('.toast-container');
        }
    },

    show(message, type = 'success', duration = 5000) {
        if (!this.container) this.init();

        const toastEl = document.createElement('div');
        toastEl.className = `toast toast-${type}`;

        const icon = this.getIcon(type);

        toastEl.innerHTML = `
            ${icon}
            <div class="toast-content">${utils.escapeHtml(message)}</div>
            <button class="toast-close" aria-label="Schließen">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <line x1="18" y1="6" x2="6" y2="18"></line>
                    <line x1="6" y1="6" x2="18" y2="18"></line>
                </svg>
            </button>
        `;

        // Close button handler
        toastEl.querySelector('.toast-close').addEventListener('click', () => {
            this.dismiss(toastEl);
        });

        this.container.appendChild(toastEl);

        // Auto dismiss
        if (duration > 0) {
            setTimeout(() => {
                this.dismiss(toastEl);
            }, duration);
        }

        return toastEl;
    },

    dismiss(toastEl) {
        if (!toastEl || !toastEl.parentNode) return;

        toastEl.classList.add('toast-out');
        setTimeout(() => {
            if (toastEl.parentNode) {
                toastEl.remove();
            }
        }, 200);
    },

    getIcon(type) {
        const icons = {
            success: `<svg class="toast-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path>
                <polyline points="22 4 12 14.01 9 11.01"></polyline>
            </svg>`,
            error: `<svg class="toast-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"></circle>
                <line x1="15" y1="9" x2="9" y2="15"></line>
                <line x1="9" y1="9" x2="15" y2="15"></line>
            </svg>`,
            warning: `<svg class="toast-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>
                <line x1="12" y1="9" x2="12" y2="13"></line>
                <line x1="12" y1="17" x2="12.01" y2="17"></line>
            </svg>`,
            info: `<svg class="toast-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"></circle>
                <line x1="12" y1="16" x2="12" y2="12"></line>
                <line x1="12" y1="8" x2="12.01" y2="8"></line>
            </svg>`,
        };
        return icons[type] || icons.info;
    },

    success(message, duration) {
        return this.show(message, 'success', duration);
    },

    error(message, duration) {
        return this.show(message, 'error', duration);
    },

    warning(message, duration) {
        return this.show(message, 'warning', duration);
    },

    info(message, duration) {
        return this.show(message, 'info', duration);
    },
};

// ==============================================
// Mobile Navigation
// ==============================================

const mobileNav = {
    sidebar: null,
    overlay: null,
    toggle: null,
    isOpen: false,

    init() {
        this.sidebar = document.querySelector('.admin-sidebar');
        this.toggle = document.querySelector('.admin-menu-toggle');

        if (!this.sidebar) return;

        // Create overlay if it doesn't exist
        this.overlay = document.querySelector('.admin-sidebar-overlay');
        if (!this.overlay) {
            this.overlay = document.createElement('div');
            this.overlay.className = 'admin-sidebar-overlay';
            document.body.appendChild(this.overlay);
        }

        this.bindEvents();
    },

    bindEvents() {
        // Toggle button click
        if (this.toggle) {
            this.toggle.addEventListener('click', (e) => {
                e.stopPropagation();
                this.toggle();
            });
        }

        // Overlay click closes sidebar
        if (this.overlay) {
            this.overlay.addEventListener('click', () => {
                this.close();
            });
        }

        // Close on escape key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.isOpen) {
                this.close();
            }
        });

        // Close on window resize if becomes desktop
        window.addEventListener('resize', utils.throttle(() => {
            if (window.innerWidth > 768 && this.isOpen) {
                this.close();
            }
        }, 100));

        // Close when clicking a nav link on mobile
        if (this.sidebar) {
            this.sidebar.querySelectorAll('.admin-nav-link').forEach(link => {
                link.addEventListener('click', () => {
                    if (window.innerWidth <= 768) {
                        this.close();
                    }
                });
            });
        }
    },

    toggle() {
        if (this.isOpen) {
            this.close();
        } else {
            this.open();
        }
    },

    open() {
        if (!this.sidebar) return;

        this.isOpen = true;
        this.sidebar.classList.add('open');
        this.overlay.classList.add('active');
        document.body.style.overflow = 'hidden';

        // Update toggle icon
        if (this.toggle) {
            this.toggle.setAttribute('aria-expanded', 'true');
        }
    },

    close() {
        if (!this.sidebar) return;

        this.isOpen = false;
        this.sidebar.classList.remove('open');
        this.overlay.classList.remove('active');
        document.body.style.overflow = '';

        // Update toggle icon
        if (this.toggle) {
            this.toggle.setAttribute('aria-expanded', 'false');
        }
    },
};

// ==============================================
// Navigation Active State
// ==============================================

function setActiveNav() {
    const currentPath = window.location.pathname;
    document.querySelectorAll('.admin-nav-link').forEach(link => {
        link.classList.remove('active');
        const href = link.getAttribute('href');
        if (href === '/admin/' && currentPath === '/admin/') {
            link.classList.add('active');
        } else if (href !== '/admin/' && currentPath.startsWith(href)) {
            link.classList.add('active');
        }
    });
}

// ==============================================
// Modal Helpers
// ==============================================

const modal = {
    open(modalId) {
        const modalEl = document.getElementById(modalId);
        if (!modalEl) return;

        modalEl.classList.remove('hidden');
        modalEl.classList.add('active');
        document.body.style.overflow = 'hidden';

        // Focus first focusable element
        const focusable = modalEl.querySelector('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])');
        if (focusable) {
            setTimeout(() => focusable.focus(), 100);
        }
    },

    close(modalId) {
        const modalEl = document.getElementById(modalId);
        if (!modalEl) return;

        modalEl.classList.add('hidden');
        modalEl.classList.remove('active');
        document.body.style.overflow = '';
    },

    // Close modal when clicking backdrop
    initBackdrops() {
        document.querySelectorAll('.modal-backdrop').forEach(backdrop => {
            backdrop.addEventListener('click', () => {
                const modalEl = backdrop.closest('.modal');
                if (modalEl) {
                    modalEl.classList.add('hidden');
                    modalEl.classList.remove('active');
                    document.body.style.overflow = '';
                }
            });
        });
    },
};

// ==============================================
// Keyboard Shortcuts
// ==============================================

function initKeyboardShortcuts() {
    document.addEventListener('keydown', (e) => {
        // Close modal on Escape
        if (e.key === 'Escape') {
            const openModal = document.querySelector('.modal:not(.hidden)');
            if (openModal) {
                openModal.classList.add('hidden');
                openModal.classList.remove('active');
                document.body.style.overflow = '';
            }
        }
    });
}

// ==============================================
// Page Load Animations
// ==============================================

function initPageAnimations() {
    // Add entrance animation class to main content
    const main = document.querySelector('.admin-main');
    if (main) {
        main.style.opacity = '0';
        main.style.transform = 'translateY(10px)';
        main.style.transition = 'opacity 0.3s ease, transform 0.3s ease';

        requestAnimationFrame(() => {
            main.style.opacity = '1';
            main.style.transform = 'translateY(0)';
        });
    }
}

// ==============================================
// Responsive Table Helpers
// ==============================================

function initResponsiveTables() {
    // Wrap tables for horizontal scroll on mobile
    document.querySelectorAll('.table:not(.table-container .table)').forEach(table => {
        if (!table.parentElement.classList.contains('table-container')) {
            const wrapper = document.createElement('div');
            wrapper.className = 'table-container';
            table.parentNode.insertBefore(wrapper, table);
            wrapper.appendChild(table);
        }
    });
}

// ==============================================
// Form Enhancement
// ==============================================

function initFormEnhancements() {
    // Auto-resize textareas
    document.querySelectorAll('textarea.form-textarea').forEach(textarea => {
        textarea.addEventListener('input', function() {
            this.style.height = 'auto';
            this.style.height = Math.min(this.scrollHeight, 500) + 'px';
        });
    });

    // Add loading state to forms on submit
    document.querySelectorAll('form').forEach(form => {
        form.addEventListener('submit', function() {
            const submitBtn = this.querySelector('[type="submit"]');
            if (submitBtn && !submitBtn.classList.contains('btn-loading')) {
                submitBtn.classList.add('btn-loading');
            }
        });
    });
}

// ==============================================
// Initialize Application
// ==============================================

document.addEventListener('DOMContentLoaded', () => {
    // Core functionality
    setActiveNav();
    toast.init();
    mobileNav.init();
    modal.initBackdrops();

    // Enhancements
    initKeyboardShortcuts();
    initPageAnimations();
    initResponsiveTables();
    initFormEnhancements();
});

// Export for global access
window.utils = utils;
window.toast = toast;
window.mobileNav = mobileNav;
window.modal = modal;

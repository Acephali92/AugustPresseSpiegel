/**
 * August PresseSpiegel CMS - Media Library Manager
 *
 * Handles media grid display with search, filter,
 * sorting, lazy loading, and pagination.
 */

class MediaLibraryManager {
    constructor(options = {}) {
        // DOM elements
        this.gridContainer = null;
        this.searchInput = null;
        this.typeFilter = null;
        this.sortSelect = null;
        this.paginationInfo = null;
        this.prevBtn = null;
        this.nextBtn = null;

        // State
        this.currentPage = 1;
        this.pageSize = options.pageSize || 24;
        this.totalPages = 1;
        this.totalItems = 0;
        this.isLoading = false;

        // Callbacks
        this.onSelect = options.onSelect || (() => {});

        // Lazy loading
        this.intersectionObserver = null;

        // Placeholder image for lazy loading
        this.placeholderSrc = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1 1'%3E%3Crect fill='%23e5e7eb' width='1' height='1'/%3E%3C/svg%3E";
    }

    /**
     * Initialize the library manager
     */
    init(gridId, searchId, typeFilterId, sortSelectId) {
        this.gridContainer = document.getElementById(gridId);
        this.searchInput = document.getElementById(searchId);
        this.typeFilter = document.getElementById(typeFilterId);
        this.sortSelect = document.getElementById(sortSelectId);
        this.paginationInfo = document.getElementById('pagination-info');
        this.prevBtn = document.getElementById('prev-page');
        this.nextBtn = document.getElementById('next-page');

        this.setupSearch();
        this.setupFilters();
        this.setupPagination();
        this.setupLazyLoading();
    }

    /**
     * Setup search input with debounce
     */
    setupSearch() {
        if (!this.searchInput) return;

        this.searchInput.addEventListener('input', utils.debounce(() => {
            this.currentPage = 1;
            this.loadMedia();
        }, 300));

        // Handle Enter key
        this.searchInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                this.currentPage = 1;
                this.loadMedia();
            }
        });
    }

    /**
     * Setup filter dropdowns
     */
    setupFilters() {
        [this.typeFilter, this.sortSelect].forEach(el => {
            if (el) {
                el.addEventListener('change', () => {
                    this.currentPage = 1;
                    this.loadMedia();
                });
            }
        });
    }

    /**
     * Setup pagination buttons
     */
    setupPagination() {
        if (this.prevBtn) {
            this.prevBtn.addEventListener('click', () => this.goToPage('prev'));
        }
        if (this.nextBtn) {
            this.nextBtn.addEventListener('click', () => this.goToPage('next'));
        }
    }

    /**
     * Setup intersection observer for lazy loading
     */
    setupLazyLoading() {
        if (!('IntersectionObserver' in window)) {
            // Fallback: load all images immediately
            return;
        }

        this.intersectionObserver = new IntersectionObserver(
            (entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        const img = entry.target;
                        if (img.dataset.src) {
                            img.src = img.dataset.src;
                            img.removeAttribute('data-src');
                            img.classList.remove('lazy-image');
                            this.intersectionObserver.unobserve(img);
                        }
                    }
                });
            },
            {
                rootMargin: '50px',
                threshold: 0.1
            }
        );
    }

    /**
     * Load media from API
     */
    async loadMedia() {
        if (!this.gridContainer || this.isLoading) return;

        this.isLoading = true;
        this.gridContainer.innerHTML = '<div class="loading"></div>';

        try {
            const params = this.buildParams();
            const response = await api.getMedia(params);

            this.totalPages = response.pages;
            this.totalItems = response.total;

            this.renderGrid(response.items);
            this.updatePagination();
        } catch (error) {
            this.gridContainer.innerHTML = `
                <p class="text-muted text-center">
                    Fehler beim Laden: ${utils.escapeHtml(error.message)}
                </p>
            `;
        } finally {
            this.isLoading = false;
        }
    }

    /**
     * Build API query parameters
     */
    buildParams() {
        const params = {
            page: this.currentPage,
            page_size: this.pageSize,
        };

        // Search
        if (this.searchInput && this.searchInput.value.trim()) {
            params.search = this.searchInput.value.trim();
        }

        // File type filter
        if (this.typeFilter && this.typeFilter.value) {
            params.file_type = this.typeFilter.value;
        }

        // Sort
        if (this.sortSelect && this.sortSelect.value) {
            const [sortBy, sortOrder] = this.sortSelect.value.split(':');
            params.sort_by = sortBy;
            params.sort_order = sortOrder;
        }

        return params;
    }

    /**
     * Render media grid
     */
    renderGrid(items) {
        if (!this.gridContainer) return;

        if (items.length === 0) {
            this.gridContainer.innerHTML = `
                <p class="text-muted text-center">Keine Medien gefunden</p>
            `;
            return;
        }

        this.gridContainer.innerHTML = items.map(item => this.renderGridItem(item)).join('');

        // Setup lazy loading for new images
        if (this.intersectionObserver) {
            this.gridContainer.querySelectorAll('.lazy-image').forEach(img => {
                this.intersectionObserver.observe(img);
            });
        } else {
            // Fallback: load all images
            this.gridContainer.querySelectorAll('.lazy-image').forEach(img => {
                if (img.dataset.src) {
                    img.src = img.dataset.src;
                }
            });
        }
    }

    /**
     * Render a single grid item
     */
    renderGridItem(item) {
        const thumbnailUrl = item.thumbnail_url || item.url;
        const altText = utils.escapeHtml(item.alt_text || item.filename || '');
        const dimensions = item.width && item.height
            ? `<span class="dimension-badge">${item.width}x${item.height}</span>`
            : '';
        const fileSize = item.file_size
            ? `<span class="size-badge">${utils.formatFileSize(item.file_size)}</span>`
            : '';

        return `
            <div class="media-item" data-id="${item.id}" onclick="mediaPage.selectItem(${item.id})">
                <img
                    class="lazy-image"
                    data-src="${thumbnailUrl}"
                    src="${this.placeholderSrc}"
                    alt="${altText}"
                >
                <div class="media-item-overlay">
                    <span class="media-item-details">Details</span>
                </div>
                <div class="media-item-badge">
                    ${dimensions}
                    ${fileSize}
                </div>
            </div>
        `;
    }

    /**
     * Update pagination UI
     */
    updatePagination() {
        if (this.paginationInfo) {
            this.paginationInfo.textContent = `Seite ${this.currentPage} von ${this.totalPages} (${this.totalItems} Dateien)`;
        }

        if (this.prevBtn) {
            this.prevBtn.disabled = this.currentPage <= 1;
        }

        if (this.nextBtn) {
            this.nextBtn.disabled = this.currentPage >= this.totalPages;
        }
    }

    /**
     * Navigate to page
     */
    goToPage(direction) {
        if (direction === 'prev' && this.currentPage > 1) {
            this.currentPage--;
            this.loadMedia();
        } else if (direction === 'next' && this.currentPage < this.totalPages) {
            this.currentPage++;
            this.loadMedia();
        }
    }

    /**
     * Reset to first page and reload
     */
    refresh() {
        this.currentPage = 1;
        this.loadMedia();
    }

    /**
     * Clear search and filters
     */
    clearFilters() {
        if (this.searchInput) {
            this.searchInput.value = '';
        }
        if (this.typeFilter) {
            this.typeFilter.value = '';
        }
        if (this.sortSelect) {
            this.sortSelect.value = 'created_at:desc';
        }
        this.refresh();
    }
}

// Export for use
window.MediaLibraryManager = MediaLibraryManager;

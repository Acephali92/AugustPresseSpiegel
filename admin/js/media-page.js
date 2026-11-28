/**
 * August PresseSpiegel CMS - Media Page Controller
 *
 * Coordinates upload manager and library manager,
 * handles modals and user interactions.
 */

const mediaPage = {
    // Managers
    uploadManager: null,
    libraryManager: null,

    // State
    selectedMedia: null,
    mediaToDelete: null,

    /**
     * Initialize the media page
     */
    async init() {
        // Check authentication
        if (!await auth.requireAuth()) return;
        auth.updateHeader();

        // Hide admin section for non-admins
        if (!auth.isAdmin()) {
            const adminSection = document.getElementById('admin-section');
            if (adminSection) {
                adminSection.classList.add('hidden');
            }
        }

        // Initialize upload manager
        this.uploadManager = new MediaUploadManager({
            onUploadComplete: () => {
                this.libraryManager.refresh();
                // Refresh stats after upload
                this.loadStats();
            },
            maxFileSize: 10 * 1024 * 1024, // 10MB
        });
        this.uploadManager.init('drop-zone', 'file-upload', 'upload-progress');

        // Initialize library manager
        this.libraryManager = new MediaLibraryManager({
            pageSize: 24,
        });
        this.libraryManager.init('media-grid', 'search-input', 'type-filter', 'sort-select');

        // Load initial media
        await this.libraryManager.loadMedia();

        // Load stats for admins
        await this.loadStats();

        // Setup keyboard shortcuts
        this.setupKeyboardShortcuts();
    },

    /**
     * Load media statistics (admin only)
     */
    async loadStats() {
        if (!auth.isAdmin()) return;

        try {
            const stats = await api.getMediaStats();
            this.renderStats(stats);
        } catch (error) {
            // Stats are optional, don't show error
            console.warn('Could not load media stats:', error);
        }
    },

    /**
     * Render statistics widget
     */
    renderStats(stats) {
        const container = document.getElementById('media-stats');
        if (!container) return;

        container.classList.remove('hidden');
        container.innerHTML = `
            <div class="stat-item">
                <span class="stat-value">${stats.total_files}</span>
                <span class="stat-label">Dateien</span>
            </div>
            <div class="stat-item">
                <span class="stat-value">${utils.formatFileSize(stats.total_size)}</span>
                <span class="stat-label">Speicher</span>
            </div>
            <div class="stat-item">
                <span class="stat-value">${stats.total_images}</span>
                <span class="stat-label">Bilder</span>
            </div>
        `;
    },

    /**
     * Setup keyboard shortcuts
     */
    setupKeyboardShortcuts() {
        document.addEventListener('keydown', (e) => {
            // Escape closes modals
            if (e.key === 'Escape') {
                if (!document.getElementById('delete-modal').classList.contains('hidden')) {
                    this.closeDeleteModal();
                } else if (!document.getElementById('media-modal').classList.contains('hidden')) {
                    this.closeModal();
                }
            }
        });
    },

    /**
     * Select a media item and show details
     */
    async selectItem(id) {
        try {
            const media = await api.getMediaById(id);
            this.selectedMedia = media;
            this.showMediaModal(media);
        } catch (error) {
            utils.showAlert('Fehler: ' + error.message, 'error');
        }
    },

    /**
     * Show media detail modal
     */
    showMediaModal(media) {
        const modalBody = document.getElementById('modal-body');
        if (!modalBody) return;

        const altText = utils.escapeHtml(media.alt_text || '');
        const caption = utils.escapeHtml(media.caption || '');
        const filename = utils.escapeHtml(media.original_name || media.filename);
        const markdown = `![${media.alt_text || media.filename}](${media.url})`;

        modalBody.innerHTML = `
            <div class="media-detail-preview">
                <img src="${media.url}" alt="${altText}">
            </div>

            <div class="media-detail-urls">
                <div class="form-group">
                    <label class="form-label">URL kopieren</label>
                    <div class="url-copy-group">
                        <input type="text" class="form-input" value="${media.url}" readonly id="url-original">
                        <button type="button" class="btn btn-secondary btn-sm" onclick="mediaPage.copyToClipboard('url-original', 'URL')">
                            Kopieren
                        </button>
                    </div>
                </div>

                <div class="form-group">
                    <label class="form-label">Markdown kopieren</label>
                    <div class="url-copy-group">
                        <input type="text" class="form-input" value="${utils.escapeHtml(markdown)}" readonly id="url-markdown">
                        <button type="button" class="btn btn-secondary btn-sm" onclick="mediaPage.copyToClipboard('url-markdown', 'Markdown')">
                            Kopieren
                        </button>
                    </div>
                </div>

                ${media.webp_url ? `
                <div class="form-group">
                    <label class="form-label">WebP URL</label>
                    <div class="url-copy-group">
                        <input type="text" class="form-input" value="${media.webp_url}" readonly id="url-webp">
                        <button type="button" class="btn btn-secondary btn-sm" onclick="mediaPage.copyToClipboard('url-webp', 'WebP URL')">
                            Kopieren
                        </button>
                    </div>
                </div>
                ` : ''}
            </div>

            <div class="media-detail-form">
                <div class="form-group">
                    <label class="form-label" for="modal-alt">Alt-Text</label>
                    <input type="text" id="modal-alt" class="form-input"
                           value="${altText}"
                           placeholder="Beschreibung für Barrierefreiheit">
                </div>

                <div class="form-group">
                    <label class="form-label" for="modal-caption">Beschriftung</label>
                    <textarea id="modal-caption" class="form-textarea" rows="2"
                              placeholder="Optionale Bildunterschrift">${caption}</textarea>
                </div>
            </div>

            <div class="media-detail-meta">
                <div class="meta-item">
                    <span class="meta-label">Dateiname</span>
                    <span class="meta-value">${filename}</span>
                </div>
                <div class="meta-item">
                    <span class="meta-label">Dateigröße</span>
                    <span class="meta-value">${utils.formatFileSize(media.file_size)}</span>
                </div>
                ${media.width && media.height ? `
                <div class="meta-item">
                    <span class="meta-label">Abmessungen</span>
                    <span class="meta-value">${media.width} x ${media.height} px</span>
                </div>
                ` : ''}
                <div class="meta-item">
                    <span class="meta-label">Dateityp</span>
                    <span class="meta-value">${media.file_type || '-'}</span>
                </div>
                <div class="meta-item">
                    <span class="meta-label">Hochgeladen</span>
                    <span class="meta-value">${utils.formatDateTime(media.created_at)}</span>
                </div>
            </div>

            <div class="media-detail-actions">
                <button type="button" onclick="mediaPage.saveMedia()" class="btn btn-primary">
                    Speichern
                </button>
                <button type="button" onclick="mediaPage.showDeleteModal()" class="btn btn-danger">
                    Löschen
                </button>
            </div>
        `;

        document.getElementById('media-modal').classList.remove('hidden');
    },

    /**
     * Close media detail modal
     */
    closeModal() {
        document.getElementById('media-modal').classList.add('hidden');
        this.selectedMedia = null;
    },

    /**
     * Save media metadata
     */
    async saveMedia() {
        if (!this.selectedMedia) return;

        const altText = document.getElementById('modal-alt').value;
        const caption = document.getElementById('modal-caption').value;

        try {
            await api.updateMedia(this.selectedMedia.id, {
                alt_text: altText,
                caption: caption,
            });
            utils.showAlert('Gespeichert');
            this.closeModal();
            // Refresh to show updated alt text in grid
            this.libraryManager.loadMedia();
        } catch (error) {
            utils.showAlert('Fehler: ' + error.message, 'error');
        }
    },

    /**
     * Show delete confirmation modal
     */
    showDeleteModal() {
        if (!this.selectedMedia) return;

        this.mediaToDelete = this.selectedMedia;

        const filenameEl = document.getElementById('delete-filename');
        if (filenameEl) {
            filenameEl.textContent = this.selectedMedia.original_name || this.selectedMedia.filename;
        }

        document.getElementById('delete-modal').classList.remove('hidden');
    },

    /**
     * Close delete confirmation modal
     */
    closeDeleteModal() {
        document.getElementById('delete-modal').classList.add('hidden');
        this.mediaToDelete = null;
    },

    /**
     * Confirm and execute delete
     */
    async confirmDelete() {
        if (!this.mediaToDelete) return;

        try {
            await api.deleteMedia(this.mediaToDelete.id);
            utils.showAlert('Datei gelöscht');
            this.closeDeleteModal();
            this.closeModal();
            await this.libraryManager.loadMedia();
            // Refresh stats after deletion
            await this.loadStats();
        } catch (error) {
            utils.showAlert('Fehler: ' + error.message, 'error');
        }
    },

    /**
     * Copy text to clipboard
     */
    async copyToClipboard(inputId, label = 'Text') {
        const input = document.getElementById(inputId);
        if (!input) return;

        try {
            // Try modern clipboard API first
            await navigator.clipboard.writeText(input.value);
            utils.showAlert(`${label} kopiert!`);
        } catch {
            // Fallback for older browsers
            input.select();
            input.setSelectionRange(0, 99999); // For mobile
            try {
                document.execCommand('copy');
                utils.showAlert(`${label} kopiert!`);
            } catch {
                utils.showAlert('Kopieren fehlgeschlagen', 'error');
            }
        }
    },
};

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    mediaPage.init();
});

// Export for global access
window.mediaPage = mediaPage;

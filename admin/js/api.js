/**
 * August PresseSpiegel CMS - API Client
 */

const API_BASE = '/api';

class ApiClient {
    constructor() {
        this.accessToken = localStorage.getItem('access_token');
        this.refreshToken = localStorage.getItem('refresh_token');
    }

    /**
     * Make an authenticated API request
     */
    async request(endpoint, options = {}) {
        const url = `${API_BASE}${endpoint}`;

        const headers = {
            'Content-Type': 'application/json',
            ...options.headers,
        };

        if (this.accessToken) {
            headers['Authorization'] = `Bearer ${this.accessToken}`;
        }

        const config = {
            ...options,
            headers,
        };

        if (options.body && typeof options.body === 'object' && !(options.body instanceof FormData)) {
            config.body = JSON.stringify(options.body);
        }

        try {
            let response = await fetch(url, config);

            // Try to refresh token if unauthorized
            if (response.status === 401 && this.refreshToken) {
                const refreshed = await this.refreshAccessToken();
                if (refreshed) {
                    headers['Authorization'] = `Bearer ${this.accessToken}`;
                    response = await fetch(url, { ...config, headers });
                }
            }

            if (!response.ok) {
                const error = await response.json().catch(() => ({}));
                throw new ApiError(response.status, error.detail || 'Request failed');
            }

            if (response.status === 204) {
                return null;
            }

            return await response.json();
        } catch (error) {
            if (error instanceof ApiError) {
                throw error;
            }
            throw new ApiError(0, error.message || 'Network error');
        }
    }

    /**
     * Refresh the access token
     */
    async refreshAccessToken() {
        try {
            const response = await fetch(`${API_BASE}/auth/refresh`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ refresh_token: this.refreshToken }),
            });

            if (!response.ok) {
                this.clearTokens();
                return false;
            }

            const data = await response.json();
            this.setTokens(data.access_token, data.refresh_token);
            return true;
        } catch {
            this.clearTokens();
            return false;
        }
    }

    /**
     * Store tokens
     */
    setTokens(accessToken, refreshToken) {
        this.accessToken = accessToken;
        this.refreshToken = refreshToken;
        localStorage.setItem('access_token', accessToken);
        localStorage.setItem('refresh_token', refreshToken);
    }

    /**
     * Clear tokens (logout)
     */
    clearTokens() {
        this.accessToken = null;
        this.refreshToken = null;
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
    }

    // Auth endpoints
    async login(username, password) {
        const data = await this.request('/auth/login', {
            method: 'POST',
            body: { username, password },
        });
        this.setTokens(data.access_token, data.refresh_token);
        return data;
    }

    async logout() {
        try {
            await this.request('/auth/logout', { method: 'POST' });
        } finally {
            this.clearTokens();
        }
    }

    async getCurrentUser() {
        return this.request('/auth/me');
    }

    async updateProfile(data) {
        return this.request('/auth/me', {
            method: 'PUT',
            body: data,
        });
    }

    // User endpoints
    async getUsers() {
        return this.request('/users');
    }

    async createUser(data) {
        return this.request('/users', {
            method: 'POST',
            body: data,
        });
    }

    async updateUser(id, data) {
        return this.request(`/users/${id}`, {
            method: 'PUT',
            body: data,
        });
    }

    async deleteUser(id) {
        return this.request(`/users/${id}`, { method: 'DELETE' });
    }

    // Article endpoints
    async getArticles(params = {}) {
        const query = new URLSearchParams(params).toString();
        return this.request(`/articles${query ? `?${query}` : ''}`);
    }

    async getArticle(id) {
        return this.request(`/articles/${id}`);
    }

    async createArticle(data) {
        return this.request('/articles', {
            method: 'POST',
            body: data,
        });
    }

    async updateArticle(id, data) {
        return this.request(`/articles/${id}`, {
            method: 'PUT',
            body: data,
        });
    }

    async deleteArticle(id) {
        return this.request(`/articles/${id}`, { method: 'DELETE' });
    }

    async publishArticle(id) {
        return this.request(`/articles/${id}/publish`, { method: 'POST' });
    }

    async unpublishArticle(id) {
        return this.request(`/articles/${id}/unpublish`, { method: 'POST' });
    }

    // Module endpoints
    async addModule(articleId, data) {
        return this.request(`/articles/${articleId}/modules`, {
            method: 'POST',
            body: data,
        });
    }

    async updateModule(articleId, moduleId, data) {
        return this.request(`/articles/${articleId}/modules/${moduleId}`, {
            method: 'PUT',
            body: data,
        });
    }

    async deleteModule(articleId, moduleId) {
        return this.request(`/articles/${articleId}/modules/${moduleId}`, {
            method: 'DELETE',
        });
    }

    // Media endpoints
    async getMedia(params = {}) {
        const query = new URLSearchParams(params).toString();
        return this.request(`/media/${query ? `?${query}` : ''}`);
    }

    async uploadMedia(file, altText = '', caption = '') {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('alt_text', altText);
        formData.append('caption', caption);

        return this.request('/media/upload', {
            method: 'POST',
            headers: {}, // Let browser set Content-Type for FormData
            body: formData,
        });
    }

    async updateMedia(id, data) {
        return this.request(`/media/${id}`, {
            method: 'PUT',
            body: data,
        });
    }

    async deleteMedia(id) {
        return this.request(`/media/${id}`, { method: 'DELETE' });
    }

    /**
     * Get single media by ID
     */
    async getMediaById(id) {
        return this.request(`/media/${id}`);
    }

    /**
     * Upload media with progress callback (uses XHR for progress events)
     */
    uploadMediaWithProgress(file, altText = '', caption = '', onProgress = () => {}) {
        return new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();
            const formData = new FormData();
            formData.append('file', file);
            formData.append('alt_text', altText);
            formData.append('caption', caption);

            xhr.upload.addEventListener('progress', (e) => {
                if (e.lengthComputable) {
                    const percent = Math.round((e.loaded / e.total) * 100);
                    onProgress(percent, e.loaded, e.total);
                }
            });

            xhr.addEventListener('load', () => {
                if (xhr.status >= 200 && xhr.status < 300) {
                    resolve(JSON.parse(xhr.responseText));
                } else {
                    try {
                        const error = JSON.parse(xhr.responseText);
                        reject(new ApiError(xhr.status, error.detail || 'Upload fehlgeschlagen'));
                    } catch {
                        reject(new ApiError(xhr.status, 'Upload fehlgeschlagen'));
                    }
                }
            });

            xhr.addEventListener('error', () => {
                reject(new ApiError(0, 'Netzwerkfehler'));
            });

            xhr.addEventListener('abort', () => {
                reject(new ApiError(0, 'Upload abgebrochen'));
            });

            xhr.open('POST', `${API_BASE}/media/upload`);
            if (this.accessToken) {
                xhr.setRequestHeader('Authorization', `Bearer ${this.accessToken}`);
            }
            xhr.send(formData);

            // Return xhr for potential abort
            xhr._resolve = resolve;
            xhr._reject = reject;
        });
    }

    /**
     * Check for duplicate file before uploading
     */
    async checkDuplicate(sha256) {
        return this.request(`/media/check-duplicate?sha256=${sha256}`);
    }

    /**
     * Get media statistics (admin only)
     */
    async getMediaStats() {
        return this.request('/media/stats/summary');
    }

    // Generator endpoints
    async buildSite() {
        return this.request('/generator/build', { method: 'POST' });
    }

    async buildArticle(id) {
        return this.request(`/generator/build/${id}`, { method: 'POST' });
    }

    async getBuildStatus() {
        return this.request('/generator/status');
    }
}

class ApiError extends Error {
    constructor(status, message) {
        super(message);
        this.status = status;
        this.name = 'ApiError';
    }
}

// Global instance
const api = new ApiClient();

# Architecture Overview

This document describes the technical architecture of the August PresseSpiegel CMS.

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                         Client                              │
├─────────────────────┬───────────────────────────────────────┤
│    Admin Panel      │          Static Website               │
│    (JavaScript)     │          (Pure HTML/CSS)              │
└─────────┬───────────┴───────────────────────────────────────┘
          │
          │ HTTP/REST
          ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                          │
├─────────────────────────────────────────────────────────────┤
│  Routers  │  Services  │  Models  │  Utils                  │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    SQLite Database                          │
└─────────────────────────────────────────────────────────────┘
```

## Design Principles

### Privacy by Design
- No external resources on the public website
- No JavaScript on the public website
- No tracking, cookies, or analytics
- Content Security Policy headers

### Separation of Concerns
- Admin panel uses JavaScript (for rich editing)
- Public website is pure HTML/CSS
- Backend provides API and static generation

### Static Site Generation
- Content is authored in the CMS
- Static HTML is generated for the public site
- No database queries at runtime for visitors

## Backend Architecture

### Technology Stack
- **Framework**: FastAPI (Python)
- **Database**: SQLAlchemy with SQLite
- **Authentication**: JWT tokens
- **Templating**: Jinja2
- **Markdown**: Python-Markdown

### Directory Structure

```
cms/
├── __init__.py
├── main.py              # FastAPI application entry
├── config.py            # Configuration management
├── database.py          # Database setup
├── models/              # SQLAlchemy models
│   ├── user.py          # User, Session, AuditLog
│   ├── article.py       # Article, AnalysisModule
│   ├── media.py         # Media
│   └── settings.py      # Settings
├── schemas/             # Pydantic schemas (validation)
│   ├── user.py
│   ├── article.py
│   └── media.py
├── routers/             # API route handlers
│   ├── auth.py          # Authentication
│   ├── users.py         # User management
│   ├── articles.py      # Article CRUD
│   ├── media.py         # Media management
│   └── generator.py     # Static site generation
├── services/            # Business logic
│   ├── auth.py          # Auth helpers
│   ├── generator.py     # Site generator
│   └── media.py         # File handling
└── utils/               # Utilities
    ├── security.py      # JWT, password hashing
    └── slugify.py       # URL slug generation
```

### Request Flow

1. **Request arrives** at FastAPI
2. **Authentication** via JWT middleware
3. **Validation** via Pydantic schemas
4. **Business logic** in service layer
5. **Database** operations via SQLAlchemy
6. **Response** serialization via Pydantic

### Authentication Flow

```
1. POST /auth/login
   ├── Validate credentials
   ├── Create access token (15 min)
   ├── Create refresh token (7 days)
   ├── Store session in database
   └── Return tokens

2. Subsequent requests
   ├── Extract token from Authorization header
   ├── Validate JWT signature
   ├── Check expiration
   ├── Load user from database
   └── Check permissions

3. Token refresh
   ├── Validate refresh token
   ├── Check session exists
   ├── Invalidate old session
   ├── Create new tokens
   └── Store new session
```

## Database Schema

### Entity Relationship

```
users
├── id (PK)
├── username (unique)
├── email (unique)
├── password_hash
├── role (admin/author)
├── display_name
├── is_active
└── timestamps

articles
├── id (PK)
├── slug (unique)
├── title
├── kicker, deck, lead_paragraph
├── body (Markdown)
├── author_id (FK → users)
├── status (draft/review/published)
├── featured, featured_position
├── category, tags (JSON)
├── meta_description
└── timestamps

article_analysis_modules
├── id (PK)
├── article_id (FK → articles)
├── module_type (analysis/telegram/sources)
├── header, title, content
└── position

media
├── id (PK)
├── filename, original_name
├── file_path, file_type, file_size
├── alt_text, caption
├── uploaded_by (FK → users)
└── created_at

sessions
├── id (PK)
├── user_id (FK → users)
├── token_hash
├── expires_at
└── created_at

audit_log
├── id (PK)
├── user_id (FK → users)
├── action, entity_type, entity_id
├── details, ip_address
└── created_at
```

## Static Site Generator

### Generation Process

```
1. Query published articles from database
2. For each article:
   ├── Convert Markdown to HTML
   ├── Process analysis modules
   ├── Render Jinja2 template
   └── Write to public/artikel/{slug}.html

3. Generate index page:
   ├── Query featured articles
   ├── Query recent articles
   └── Render to public/index.html

4. Generate archive page:
   └── Render all articles to public/archiv.html

5. Copy static assets:
   ├── CSS
   ├── Images
   ├── Uploads
   └── PWA files
```

### Template Hierarchy

```
templates/
├── base.html           # Master template
│   ├── Head (meta, CSS, structured data)
│   ├── Skip link
│   ├── Header (via partial)
│   ├── Main content (block)
│   └── Footer (via partial)
├── index.html          # Front page
├── article.html        # Article detail
├── archiv.html         # Archive listing
└── partials/
    ├── header.html     # Site header
    ├── footer.html     # Site footer
    └── article-card.html
```

## Admin Panel Architecture

### Technology
- Pure HTML5
- Vanilla JavaScript (ES6+)
- CSS3 (custom properties)

### Components

```
admin/
├── css/
│   └── admin.css       # Admin-specific styles
├── js/
│   ├── api.js          # API client wrapper
│   ├── auth.js         # Authentication handling
│   ├── app.js          # Utilities
│   └── editor.js       # Article editor (optional)
├── login.html          # Login page
├── index.html          # Dashboard
├── articles/
│   ├── index.html      # Article list
│   └── editor.html     # Article editor
├── media/
│   └── index.html      # Media library
└── users/
    └── index.html      # User management
```

### API Client Pattern

```javascript
class ApiClient {
    // Store tokens
    setTokens(access, refresh)

    // Make authenticated requests
    async request(endpoint, options)

    // Auto-refresh on 401
    async refreshAccessToken()

    // High-level methods
    async getArticles()
    async createArticle(data)
    // ...
}
```

## Security Considerations

### Password Storage
- Bcrypt hashing with cost factor 12
- Never stored in plaintext

### JWT Security
- Short access token expiry (15 minutes)
- Longer refresh token expiry (7 days)
- Refresh tokens stored in database for invalidation
- HMAC-SHA256 signature

### Authorization
- Role-based access control (RBAC)
- Admin vs Author permissions
- Article ownership checks

### Input Validation
- Pydantic schemas for all input
- SQL injection prevention via ORM
- XSS prevention via template escaping

### Content Security Policy
- No inline scripts on public site
- No external resources
- Self-hosted fonts and styles

## Scalability Considerations

### Current Limitations
- SQLite single-writer limitation
- In-memory session storage
- Synchronous file operations

### Future Improvements
- PostgreSQL for concurrent writes
- Redis for session management
- Background task queue for builds
- CDN for static assets
- Image resizing service

## Monitoring

### Audit Logging
- All destructive actions logged
- User ID, action, entity, timestamp
- IP address tracking

### Health Check
```
GET /api/health
```

Returns system status for monitoring.

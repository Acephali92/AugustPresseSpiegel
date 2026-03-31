# August PresseSpiegel

**Medienkritische Analyse deutschsprachiger Berichterstattung**

A privacy-focused, static-site-generating content management system designed for media-critical journalism and analysis. Built with Python/FastAPI, featuring a clean separation between the JavaScript-rich admin panel and the pure HTML/CSS public website.

---

## Table of Contents

- [Features](#features)
- [Technology Stack](#technology-stack)
- [Quick Start](#quick-start)
- [Project Structure](#project-structure)
- [Architecture Overview](#architecture-overview)
- [Configuration](#configuration)
- [User Guide](#user-guide)
- [API Reference](#api-reference)
- [Deployment](#deployment)
- [Security](#security)
- [Development](#development)
- [Contributing](#contributing)
- [License](#license)

---

## Features

### Privacy by Design
- **No external resources** on the public website (all fonts, styles, images self-hosted)
- **No JavaScript** required for visitors (pure HTML/CSS)
- **No tracking, cookies, or analytics** - complete privacy for readers
- **Content Security Policy** headers for enhanced security

### Static Site Generation
- Content authored via CMS with live preview
- Static HTML generated on demand
- No runtime database queries for visitors
- Fast, secure, and easily cacheable

### Powerful Admin Panel
- Clean, responsive dashboard with statistics
- Full article management with Markdown editor
- Media library for image uploads
- User management with role-based access
- One-click site generation

### Article Features
- **Markdown Editor** with live preview support
- **Analysis Modules**: Sidebar boxes for findings, summaries, and sources
- **SEO Metadata**: Kicker, deck, meta descriptions, tags
- **Featured Articles**: Position up to 6 articles on the front page
- **Publishing Workflow**: Draft → Review → Published

### Authentication & Security
- JWT-based authentication with refresh tokens
- Role-based access control (Admin vs Author)
- Bcrypt password hashing
- Audit logging for all actions
- Session management with database-backed tokens

---

## Technology Stack

### Backend
| Component | Technology |
|-----------|------------|
| Framework | FastAPI 0.109+ (Python 3.10+) |
| Database | SQLAlchemy 2.0+ with SQLite |
| Authentication | JWT (python-jose) with Bcrypt |
| Templating | Jinja2 3.1+ |
| Content | Python-Markdown 3.5+ |
| Server | Uvicorn (dev) / Gunicorn (prod) |

### Frontend
| Component | Technology |
|-----------|------------|
| Admin Panel | Vanilla JavaScript ES6+, HTML5, CSS3 |
| Public Site | Pure HTML5, CSS3 (NO JavaScript) |

### Dependencies
```
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
sqlalchemy[asyncio]>=2.0.0
aiosqlite>=0.19.0
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.4
python-multipart>=0.0.6
jinja2>=3.1.0
markdown>=3.5.0
python-slugify>=8.0.0
pillow>=10.0.0
python-dotenv>=1.0.0
```

---

## Quick Start

### Prerequisites
- Python 3.10 or higher
- pip (Python package manager)
- Git (optional)

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/AugustPresseSpiegel.git
cd AugustPresseSpiegel

# 2. Create virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your settings

# 5. Initialize database with admin user
python run.py --init

# 6. Start the server
python run.py

# Or with auto-reload for development
python run.py --reload
```

### Access Points

| Service | URL |
|---------|-----|
| Admin Panel | http://127.0.0.1:8000/admin/ |
| API Documentation | http://127.0.0.1:8000/api/docs |
| Public Website | http://127.0.0.1:8000/ |

Login with the credentials configured in your `.env` file.

---

## Project Structure

```
AugustPresseSpiegel/
├── cms/                          # Backend application
│   ├── __init__.py
│   ├── main.py                   # FastAPI entry point
│   ├── config.py                 # Settings management
│   ├── database.py               # SQLAlchemy setup
│   ├── models/                   # ORM models
│   │   ├── user.py               # User, Session, AuditLog
│   │   ├── article.py            # Article, AnalysisModule
│   │   ├── media.py              # Media uploads
│   │   └── settings.py           # Site settings
│   ├── schemas/                  # Pydantic validation
│   │   ├── user.py
│   │   ├── article.py
│   │   └── media.py
│   ├── routers/                  # API endpoints
│   │   ├── auth.py               # Authentication
│   │   ├── users.py              # User management
│   │   ├── articles.py           # Article CRUD
│   │   ├── media.py              # Media management
│   │   └── generator.py          # Static site builder
│   ├── services/                 # Business logic
│   │   ├── auth.py               # Auth helpers
│   │   ├── generator.py          # Site generator
│   │   └── media.py              # File handling
│   └── utils/                    # Utilities
│       ├── security.py           # JWT, password hashing
│       └── slugify.py            # URL slug generation
│
├── admin/                        # Admin panel (frontend)
│   ├── index.html                # Dashboard
│   ├── login.html                # Login page
│   ├── css/admin.css             # Admin styles
│   ├── js/
│   │   ├── api.js                # API client
│   │   ├── auth.js               # Auth handling
│   │   └── app.js                # Utilities
│   ├── articles/
│   │   ├── index.html            # Article list
│   │   └── editor.html           # Article editor
│   ├── media/index.html          # Media library
│   └── users/index.html          # User management
│
├── templates/                    # Jinja2 templates (public site)
│   ├── base.html                 # Master template
│   ├── index.html                # Front page
│   ├── article.html              # Article detail
│   ├── archiv.html               # Archive listing
│   └── partials/                 # Reusable components
│       ├── header.html
│       ├── footer.html
│       └── article-card.html
│
├── css/style.css                 # Public site styles
├── assets/icons/                 # Favicons, PWA icons
│
├── data/                         # Runtime data
│   ├── database.db               # SQLite database
│   └── uploads/                  # Uploaded media
│
├── public/                       # Generated static site
│   ├── index.html
│   ├── archiv.html
│   ├── artikel/                  # Individual articles
│   ├── css/, assets/, uploads/   # Static files
│   └── manifest.json, robots.txt, sitemap.xml
│
├── docs/                         # Documentation
│   ├── architecture.md           # System design
│   ├── installation.md           # Setup guide
│   ├── user-guide.md             # Usage instructions
│   ├── api.md                    # API reference
│   └── deployment.md             # Production deployment
│
├── .env                          # Configuration (not in git)
├── .env.example                  # Configuration template
├── requirements.txt              # Python dependencies
├── run.py                        # Entry point script
├── create_sample_articles.py     # Demo content generator
└── debug_login.py                # Debug utility
```

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                         Clients                              │
├─────────────────────┬───────────────────────────────────────┤
│    Admin Panel      │          Static Website               │
│    (JavaScript)     │          (Pure HTML/CSS)              │
└─────────┬───────────┴───────────────────────────────────────┘
          │ HTTP/REST API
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

### Request Flow

1. **Request arrives** at FastAPI
2. **Authentication** via JWT middleware
3. **Validation** via Pydantic schemas
4. **Business logic** in service layer
5. **Database** operations via SQLAlchemy
6. **Response** serialization via Pydantic

### Static Site Generation Process

1. Query published articles from database
2. Convert Markdown content to HTML
3. Process analysis modules
4. Render Jinja2 templates
5. Write HTML files to `public/` directory
6. Copy static assets (CSS, images, uploads)

For detailed architecture information, see [docs/architecture.md](docs/architecture.md).

---

## Configuration

### Environment Variables

Create a `.env` file based on `.env.example`:

```env
# Security (CHANGE IN PRODUCTION!)
SECRET_KEY=your-very-long-random-secret-key-minimum-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7

# Database
DATABASE_URL=sqlite:///./data/database.db

# Server
HOST=127.0.0.1
PORT=8000
DEBUG=true

# Site
SITE_URL=https://augustpressespiegel.de
SITE_NAME=August PresseSpiegel

# Initial Admin (used during --init)
ADMIN_USERNAME=admin
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=changeme123

# Upload Settings
MAX_UPLOAD_SIZE=10485760
ALLOWED_EXTENSIONS=png,jpg,jpeg,gif,webp,svg
```

### Generate Secure Secret Key

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## User Guide

### User Roles

| Role | Permissions |
|------|-------------|
| **Admin** | Full access: manage users, publish articles, generate site |
| **Author** | Create/edit own articles, upload media |

### Creating Articles

1. Navigate to **Artikel** (Articles)
2. Click **Neuer Artikel** (New Article)
3. Fill in the fields:
   - **Title**: Article headline
   - **Kicker**: Category label (e.g., "Medienanalyse")
   - **Deck**: Subtitle/summary
   - **Lead Paragraph**: Opening with drop cap
   - **Body**: Article content (Markdown)
   - **Category/Tags**: Organization
   - **Meta Description**: SEO description

4. Add **Analysis Modules** for sidebar content:
   - **analysis**: Key findings box
   - **telegram**: "Im Klartext" summary
   - **sources**: References

5. Save as draft or submit for review

### Markdown Formatting

```markdown
**Bold text**
*Italic text*
[Link text](https://example.com)

> Blockquote for citations

- Bullet list
- Another item

1. Numbered list
2. Second item

## Heading 2
### Heading 3

![Alt text](/uploads/image.jpg)
```

### Publishing (Admin only)

1. Review the article
2. Click **Veröffentlichen** (Publish)
3. Click **Website generieren** (Generate Website)
4. The article is now live

### Media Library

- Upload images via **Medien** (Media)
- Supported formats: PNG, JPG, JPEG, GIF, WebP, SVG
- Maximum size: 10MB
- Add alt text for accessibility

For complete user documentation, see [docs/user-guide.md](docs/user-guide.md).

---

## API Reference

### Base URL
```
http://localhost:8000/api
```

### Authentication

```http
POST /api/auth/login
Content-Type: application/json

{
    "username": "admin",
    "password": "yourpassword"
}
```

Response:
```json
{
    "access_token": "eyJ...",
    "refresh_token": "eyJ...",
    "token_type": "bearer"
}
```

Use the access token in subsequent requests:
```http
Authorization: Bearer eyJ...
```

### Key Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/login` | Login and get tokens |
| `POST` | `/api/auth/refresh` | Refresh access token |
| `GET` | `/api/auth/me` | Get current user |
| `GET` | `/api/articles` | List articles |
| `POST` | `/api/articles` | Create article |
| `PUT` | `/api/articles/{id}` | Update article |
| `DELETE` | `/api/articles/{id}` | Delete article |
| `POST` | `/api/articles/{id}/publish` | Publish article |
| `GET` | `/api/media` | List media |
| `POST` | `/api/media/upload` | Upload file |
| `POST` | `/api/generator/build` | Build static site |
| `GET` | `/api/generator/status` | Build status |

### Interactive Documentation

When running with `DEBUG=true`:
- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc

For complete API documentation, see [docs/api.md](docs/api.md).

---

## Deployment

### Production Requirements

- Linux server (Ubuntu 22.04 LTS recommended)
- Python 3.10+
- Nginx (reverse proxy)
- SSL certificate (Let's Encrypt)

### Quick Production Setup

```bash
# Install dependencies
sudo apt update
sudo apt install python3 python3-pip python3-venv nginx -y

# Create application user
sudo useradd -m -s /bin/bash pressespiegel
sudo mkdir -p /var/www/pressespiegel

# Deploy application
sudo su - pressespiegel
git clone https://github.com/yourusername/AugustPresseSpiegel.git /var/www/pressespiegel/app
cd /var/www/pressespiegel/app

# Setup environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt gunicorn

# Configure production settings
cp .env.example .env
# Edit .env: set SECRET_KEY, DEBUG=false, SITE_URL

# Initialize database
python run.py --init
```

### Systemd Service

Create `/etc/systemd/system/pressespiegel.service`:

```ini
[Unit]
Description=August PresseSpiegel CMS
After=network.target

[Service]
User=pressespiegel
Group=pressespiegel
WorkingDirectory=/var/www/pressespiegel/app
Environment="PATH=/var/www/pressespiegel/app/venv/bin"
ExecStart=/var/www/pressespiegel/app/venv/bin/gunicorn \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 127.0.0.1:8000 \
    cms.main:app
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable pressespiegel
sudo systemctl start pressespiegel
```

### Nginx Configuration

```nginx
server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # Static site
    location / {
        root /var/www/pressespiegel/app/public;
        try_files $uri $uri/ =404;
    }

    # Admin panel
    location /admin {
        alias /var/www/pressespiegel/app/admin;
    }

    # API
    location /api {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # Uploads
    location /uploads {
        alias /var/www/pressespiegel/app/data/uploads;
        expires 30d;
    }
}
```

For complete deployment instructions, see [docs/deployment.md](docs/deployment.md).

---

## Security

### Built-in Security Measures

| Aspect | Implementation |
|--------|----------------|
| Password Storage | Bcrypt with cost factor 12 |
| JWT Tokens | HS256 signature, 15-min access token expiry |
| Token Storage | Refresh tokens hashed in database |
| Session Management | Database-backed for invalidation |
| RBAC | Admin vs Author role permissions |
| Input Validation | Pydantic schemas on all inputs |
| SQL Injection | SQLAlchemy ORM (parameterized queries) |
| XSS Prevention | Jinja2 auto-escaping, CSP headers |
| Audit Logging | All actions tracked with IP address |

### Production Security Checklist

- [ ] Generate strong `SECRET_KEY` (minimum 32 characters)
- [ ] Set `DEBUG=false`
- [ ] Enable HTTPS with valid SSL certificate
- [ ] Change default admin password immediately
- [ ] Configure firewall (only ports 80, 443, 22)
- [ ] Set up regular database backups
- [ ] Enable log monitoring
- [ ] Consider adding rate limiting

---

## Development

### Running in Development Mode

```bash
# Activate virtual environment
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Start with auto-reload
python run.py --reload

# Custom host/port
python run.py --host 0.0.0.0 --port 8001
```

### Creating Sample Content

```bash
python create_sample_articles.py
```

This generates demonstration articles with analysis modules.

### Database Operations

```bash
# Initialize/reset database
python run.py --init

# Reset database (delete and reinitialize)
rm data/database.db
python run.py --init
```

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest
```

### Code Structure Conventions

- **Models**: SQLAlchemy ORM in `cms/models/`
- **Schemas**: Pydantic validation in `cms/schemas/`
- **Routers**: API endpoints in `cms/routers/`
- **Services**: Business logic in `cms/services/`
- **Utilities**: Helpers in `cms/utils/`

---

## Database Schema

### Entity Relationships

```
users (1) ─────< (N) articles
  │                    │
  │                    └──< (N) article_analysis_modules
  │
  └────< (N) media
  │
  └────< (N) sessions
  │
  └────< (N) audit_log
```

### Tables

| Table | Purpose |
|-------|---------|
| `users` | User accounts (admin/author) |
| `articles` | Article content and metadata |
| `article_analysis_modules` | Sidebar boxes (analysis, telegram, sources) |
| `media` | Uploaded files |
| `sessions` | JWT refresh tokens |
| `audit_log` | Action logging |

For detailed schema information, see [docs/architecture.md](docs/architecture.md).

---

## Utility Scripts

### run.py

Main entry point with command-line options:

```bash
python run.py              # Start server
python run.py --init       # Initialize database
python run.py --reload     # Development mode with auto-reload
python run.py --host HOST  # Custom host binding
python run.py --port PORT  # Custom port
```

### create_sample_articles.py

Generates demonstration content:

```bash
python create_sample_articles.py
```

Creates 3 sample articles about media analysis with analysis modules, publishes them, and generates the static site.

### debug_login.py

Test authentication flow:

```bash
python debug_login.py
```

---

## Troubleshooting

### Common Issues

**"Module not found" errors**
```bash
# Ensure virtual environment is activated
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
```

**Database errors**
```bash
# Reset the database
rm data/database.db
python run.py --init
```

**Port already in use**
```bash
# Use different port
python run.py --port 8001
```

**Static site not updating**
```bash
# Regenerate via admin panel or API
curl -X POST http://localhost:8000/api/generator/build \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## Documentation

| Document | Description |
|----------|-------------|
| [docs/architecture.md](docs/architecture.md) | System design and technical architecture |
| [docs/installation.md](docs/installation.md) | Setup and installation guide |
| [docs/user-guide.md](docs/user-guide.md) | Usage instructions for editors |
| [docs/api.md](docs/api.md) | Complete API reference |
| [docs/deployment.md](docs/deployment.md) | Production deployment guide |

---

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 for Python code
- Use type hints where appropriate
- Write docstrings for public functions
- Add tests for new features
- Update documentation as needed

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- Authentication via [python-jose](https://github.com/mpdavis/python-jose)
- Markdown processing by [Python-Markdown](https://python-markdown.github.io/)
- Templating with [Jinja2](https://jinja.palletsprojects.com/)

---

**August PresseSpiegel** - Privacy-focused media-critical journalism platform.

*Für eine kritische Auseinandersetzung mit deutschsprachiger Berichterstattung.*

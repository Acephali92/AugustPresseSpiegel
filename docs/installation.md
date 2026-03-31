# Installation Guide

This guide covers how to set up the August PresseSpiegel CMS on your local machine or server.

## Requirements

- Python 3.10 or higher
- pip (Python package manager)
- Git (optional, for version control)

## Quick Start

### 1. Clone or Download the Project

```bash
git clone https://github.com/yourusername/AugustPresseSpiegel.git
cd AugustPresseSpiegel
```

### 2. Create a Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Copy the example environment file and edit it:

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```env
# Security - CHANGE THESE IN PRODUCTION!
SECRET_KEY=your-secret-key-here-at-least-32-chars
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
```

### 5. Initialize the Database

```bash
python run.py --init
```

This creates:
- Database tables
- Initial admin user (credentials from `.env`)

### 6. Start the Server

```bash
python run.py
```

Or with auto-reload for development:

```bash
python run.py --reload
```

### 7. Access the CMS

- **Admin Panel**: http://127.0.0.1:8000/admin/
- **API Docs**: http://127.0.0.1:8000/api/docs
- **Website**: http://127.0.0.1:8000/

Login with the admin credentials from your `.env` file.

## Directory Structure After Setup

```
AugustPresseSpiegel/
├── cms/                  # Backend code
├── admin/                # Admin panel
├── templates/            # Jinja2 templates
├── public/               # Generated static site
├── data/
│   ├── database.db       # SQLite database
│   └── uploads/          # Uploaded media
├── docs/                 # Documentation
├── requirements.txt
├── .env                  # Your configuration
└── run.py
```

## Troubleshooting

### "Module not found" errors

Make sure your virtual environment is activated:

```bash
# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate
```

### Database errors

Delete the database and reinitialize:

```bash
rm data/database.db
python run.py --init
```

### Port already in use

Change the port in `.env` or use a different port:

```bash
python run.py --port 8001
```

## Next Steps

1. Change the default admin password immediately
2. Create additional users via the admin panel
3. Write your first article
4. Generate the static site

See [User Guide](user-guide.md) for detailed usage instructions.

# Deployment Guide

This guide covers deploying the August PresseSpiegel CMS to a production server.

## Prerequisites

- Linux server (Ubuntu 22.04 LTS recommended)
- Python 3.10+
- Nginx or another reverse proxy
- Domain name with SSL certificate

## Option 1: Direct Deployment

### 1. Server Setup

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python
sudo apt install python3 python3-pip python3-venv -y

# Install Nginx
sudo apt install nginx -y
```

### 2. Create Application User

```bash
sudo useradd -m -s /bin/bash pressespiegel
sudo mkdir -p /var/www/pressespiegel
sudo chown pressespiegel:pressespiegel /var/www/pressespiegel
```

### 3. Deploy Application

```bash
# Switch to app user
sudo su - pressespiegel

# Clone repository
git clone https://github.com/yourusername/AugustPresseSpiegel.git /var/www/pressespiegel/app
cd /var/www/pressespiegel/app

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install gunicorn

# Configure environment
cp .env.example .env
nano .env  # Edit with production settings
```

### 4. Production Environment

Edit `.env`:

```env
# IMPORTANT: Generate a secure secret key
SECRET_KEY=your-very-long-random-secret-key-here

# Disable debug mode
DEBUG=false

# Production URL
SITE_URL=https://yourdomain.com

# Server binding
HOST=127.0.0.1
PORT=8000
```

Generate a secure secret key:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

### 5. Initialize Database

```bash
python run.py --init
```

### 6. Create Systemd Service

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
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable pressespiegel
sudo systemctl start pressespiegel
```

### 7. Configure Nginx

Create `/etc/nginx/sites-available/pressespiegel`:

```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    # SSL Configuration (use certbot for Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Static site (generated files)
    location / {
        root /var/www/pressespiegel/app/public;
        try_files $uri $uri/ =404;
        expires 1h;
    }

    # Admin panel and API
    location /admin {
        alias /var/www/pressespiegel/app/admin;
        try_files $uri $uri/ /admin/index.html;
    }

    location /api {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /uploads {
        alias /var/www/pressespiegel/app/data/uploads;
        expires 30d;
    }

    # Error pages
    error_page 404 /404.html;
}
```

Enable site:

```bash
sudo ln -s /etc/nginx/sites-available/pressespiegel /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 8. SSL with Let's Encrypt

```bash
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

## Option 2: Docker Deployment

### Dockerfile

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Copy application
COPY . .

# Create directories
RUN mkdir -p data/uploads public

# Set environment
ENV HOST=0.0.0.0
ENV PORT=8000

EXPOSE 8000

CMD ["gunicorn", "--workers", "4", "--worker-class", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000", "cms.main:app"]
```

### docker-compose.yml

```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
      - ./public:/app/public
    environment:
      - SECRET_KEY=${SECRET_KEY}
      - DEBUG=false
      - SITE_URL=https://yourdomain.com
    restart: always

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf
      - ./public:/var/www/public:ro
      - ./admin:/var/www/admin:ro
      - /etc/letsencrypt:/etc/letsencrypt:ro
    depends_on:
      - app
    restart: always
```

## Backup Strategy

### Database Backup

```bash
#!/bin/bash
# /var/www/pressespiegel/backup.sh

BACKUP_DIR="/var/backups/pressespiegel"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# Backup database
cp /var/www/pressespiegel/app/data/database.db \
   $BACKUP_DIR/database_$DATE.db

# Backup uploads
tar -czf $BACKUP_DIR/uploads_$DATE.tar.gz \
   /var/www/pressespiegel/app/data/uploads

# Keep last 30 days
find $BACKUP_DIR -mtime +30 -delete
```

Add to cron:

```bash
crontab -e
# Add:
0 2 * * * /var/www/pressespiegel/backup.sh
```

### Restore from Backup

```bash
# Stop service
sudo systemctl stop pressespiegel

# Restore database
cp /var/backups/pressespiegel/database_YYYYMMDD.db \
   /var/www/pressespiegel/app/data/database.db

# Restore uploads
tar -xzf /var/backups/pressespiegel/uploads_YYYYMMDD.tar.gz -C /

# Start service
sudo systemctl start pressespiegel
```

## Maintenance

### Update Application

```bash
cd /var/www/pressespiegel/app
sudo su - pressespiegel

git pull origin main
source venv/bin/activate
pip install -r requirements.txt

sudo systemctl restart pressespiegel
```

### View Logs

```bash
# Application logs
sudo journalctl -u pressespiegel -f

# Nginx logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

### Monitor Service

```bash
# Check status
sudo systemctl status pressespiegel

# Restart if needed
sudo systemctl restart pressespiegel
```

## Performance Tuning

### Gunicorn Workers

Adjust workers based on CPU cores:

```
workers = (2 * CPU_CORES) + 1
```

### Nginx Caching

Add caching for static files:

```nginx
location ~* \.(css|js|png|jpg|jpeg|gif|ico|svg|woff|woff2)$ {
    expires 30d;
    add_header Cache-Control "public, immutable";
}
```

### Database

For high traffic, consider:
- Switching to PostgreSQL
- Adding connection pooling
- Regular VACUUM operations

## Security Checklist

- [ ] Strong SECRET_KEY generated
- [ ] DEBUG=false in production
- [ ] SSL/TLS enabled (HTTPS only)
- [ ] Firewall configured (only 80, 443, 22 open)
- [ ] Admin password changed from default
- [ ] Regular backups scheduled
- [ ] System updates automated
- [ ] Log monitoring configured

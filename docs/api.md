# API Documentation

The August PresseSpiegel CMS provides a RESTful API for all operations.

## Base URL

```
http://localhost:8000/api
```

## Authentication

The API uses JWT (JSON Web Tokens) for authentication.

### Login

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

### Using Tokens

Include the access token in the Authorization header:

```http
GET /api/articles
Authorization: Bearer eyJ...
```

### Token Refresh

```http
POST /api/auth/refresh
Content-Type: application/json

{
    "refresh_token": "eyJ..."
}
```

### Logout

```http
POST /api/auth/logout
Authorization: Bearer eyJ...
```

## User Endpoints

### Get Current User

```http
GET /api/auth/me
Authorization: Bearer eyJ...
```

### Update Profile

```http
PUT /api/auth/me
Authorization: Bearer eyJ...
Content-Type: application/json

{
    "display_name": "New Name",
    "email": "new@example.com"
}
```

### Change Password

```http
PUT /api/auth/me/password
Authorization: Bearer eyJ...
Content-Type: application/json

{
    "current_password": "oldpass",
    "new_password": "newpass123"
}
```

## User Management (Admin only)

### List Users

```http
GET /api/users
Authorization: Bearer eyJ...
```

### Create User

```http
POST /api/users
Authorization: Bearer eyJ...
Content-Type: application/json

{
    "username": "newuser",
    "email": "user@example.com",
    "password": "password123",
    "role": "author",
    "display_name": "New User"
}
```

### Update User

```http
PUT /api/users/{id}
Authorization: Bearer eyJ...
Content-Type: application/json

{
    "role": "admin",
    "is_active": true
}
```

### Deactivate User

```http
DELETE /api/users/{id}
Authorization: Bearer eyJ...
```

## Article Endpoints

### List Articles

```http
GET /api/articles?page=1&page_size=20&status_filter=published
Authorization: Bearer eyJ...
```

Query parameters:
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20, max: 100)
- `status_filter`: draft, review, or published
- `category`: Filter by category
- `featured`: true or false
- `author_id`: Filter by author (admin only)

Response:
```json
{
    "items": [...],
    "total": 42,
    "page": 1,
    "page_size": 20,
    "pages": 3
}
```

### Get Article

```http
GET /api/articles/{id}
Authorization: Bearer eyJ...
```

### Create Article

```http
POST /api/articles
Authorization: Bearer eyJ...
Content-Type: application/json

{
    "title": "Article Title",
    "body": "Article content in Markdown...",
    "kicker": "Medienanalyse",
    "deck": "Subtitle here",
    "lead_paragraph": "Opening paragraph...",
    "slug": "article-title",
    "category": "Medienanalyse",
    "tags": ["media", "analysis"],
    "meta_description": "SEO description",
    "featured": true,
    "featured_position": 1
}
```

### Update Article

```http
PUT /api/articles/{id}
Authorization: Bearer eyJ...
Content-Type: application/json

{
    "title": "Updated Title",
    "body": "Updated content..."
}
```

### Delete Article

```http
DELETE /api/articles/{id}
Authorization: Bearer eyJ...
```

### Publish Article (Admin only)

```http
POST /api/articles/{id}/publish
Authorization: Bearer eyJ...
```

### Unpublish Article (Admin only)

```http
POST /api/articles/{id}/unpublish
Authorization: Bearer eyJ...
```

## Analysis Modules

### Add Module

```http
POST /api/articles/{article_id}/modules
Authorization: Bearer eyJ...
Content-Type: application/json

{
    "module_type": "analysis",
    "header": "Im Klartext",
    "title": "Key Finding",
    "content": "Module content in Markdown...",
    "position": 0
}
```

Module types: `analysis`, `telegram`, `sources`

### Update Module

```http
PUT /api/articles/{article_id}/modules/{module_id}
Authorization: Bearer eyJ...
Content-Type: application/json

{
    "content": "Updated content..."
}
```

### Delete Module

```http
DELETE /api/articles/{article_id}/modules/{module_id}
Authorization: Bearer eyJ...
```

## Media Endpoints

### List Media

```http
GET /api/media?page=1&page_size=24
Authorization: Bearer eyJ...
```

### Upload Media

```http
POST /api/media/upload
Authorization: Bearer eyJ...
Content-Type: multipart/form-data

file: (binary)
alt_text: "Image description"
caption: "Optional caption"
```

### Update Media

```http
PUT /api/media/{id}
Authorization: Bearer eyJ...
Content-Type: application/json

{
    "alt_text": "Updated description",
    "caption": "Updated caption"
}
```

### Delete Media

```http
DELETE /api/media/{id}
Authorization: Bearer eyJ...
```

## Generator Endpoints (Admin only)

### Build Entire Site

```http
POST /api/generator/build
Authorization: Bearer eyJ...
```

Response:
```json
{
    "status": "success",
    "articles_built": 10,
    "pages_built": ["index.html", "archiv.html"],
    "errors": null
}
```

### Build Single Article

```http
POST /api/generator/build/{article_id}
Authorization: Bearer eyJ...
```

### Get Build Status

```http
GET /api/generator/status
Authorization: Bearer eyJ...
```

Response:
```json
{
    "total_articles": 15,
    "published_articles": 10,
    "public_directory_exists": true,
    "article_files_count": 10,
    "sync_needed": false
}
```

### Preview Article

```http
GET /api/generator/preview/{article_id}
Authorization: Bearer eyJ...
```

Returns rendered HTML for preview.

## Error Responses

All errors follow this format:

```json
{
    "detail": "Error message here"
}
```

HTTP Status Codes:
- `400` - Bad Request (validation error)
- `401` - Unauthorized (invalid/expired token)
- `403` - Forbidden (insufficient permissions)
- `404` - Not Found
- `500` - Internal Server Error

## Rate Limiting

Currently no rate limiting is implemented. Consider adding rate limiting for production deployments.

## Interactive Documentation

When running with `DEBUG=true`, interactive API documentation is available at:

- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc

# User Guide

This guide explains how to use the August PresseSpiegel CMS for content management.

## Roles

### Admin
- Full access to all features
- Can create, edit, and delete any article
- Can publish and unpublish articles
- Can manage users
- Can generate the static site

### Author
- Can create new articles
- Can edit their own articles
- Can upload media
- Cannot publish articles (requires admin approval)
- Cannot manage users

## Dashboard

The dashboard shows:
- **Statistics**: Total articles, published articles, drafts
- **Build Status** (Admin only): Whether the static site is up-to-date
- **Quick Actions**: Create article, generate site, view website
- **Recent Articles**: Last 5 modified articles

## Managing Articles

### Creating an Article

1. Click "Neuer Artikel" (New Article)
2. Fill in the required fields:
   - **Title**: The article headline
   - **Body**: Article content in Markdown format

3. Optional fields:
   - **Kicker**: Category label above the headline (e.g., "Medienanalyse")
   - **Slug**: URL-friendly identifier (auto-generated from title)
   - **Deck**: Subtitle or summary
   - **Lead Paragraph**: Opening paragraph with drop cap
   - **Category**: Article category
   - **Tags**: Comma-separated keywords
   - **Meta Description**: SEO description (max 300 chars)

4. Featured article settings:
   - Check "Featured-Artikel" to show on front page
   - Select position 1-6 (1 is the main headline)

5. Click "Speichern" to save as draft

### Markdown Formatting

The article body uses Markdown:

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
```

### Analysis Modules

Articles can have sidebar modules for additional context:

1. Click "Modul hinzufügen" (Add Module)
2. Choose module type:
   - **analysis**: Analysis box with findings
   - **telegram**: "Telegram" style summary box
   - **sources**: Source citations

3. Fill in:
   - **Header**: Small label (e.g., "Im Klartext")
   - **Title**: Module headline
   - **Content**: Module body (Markdown supported)

### Publishing (Admin only)

1. Save the article
2. Click "Veröffentlichen" (Publish)
3. The article status changes to "Veröffentlicht"
4. Generate the static site to make it live

### Unpublishing

Admins can click "Zurückziehen" (Unpublish) to revert an article to draft status.

## Media Library

### Uploading Images

1. Go to "Medien" (Media)
2. Click "Datei hochladen" (Upload File)
3. Select an image file (PNG, JPG, GIF, WebP, SVG)

Supported formats: PNG, JPG, JPEG, GIF, WebP, SVG
Maximum size: 10MB

### Using Images in Articles

1. Upload the image
2. Click on the image in the library
3. Copy the URL
4. In your article body, use Markdown:

```markdown
![Alt text](/uploads/filename.jpg)
```

### Managing Images

Click on any image to:
- View details
- Edit alt text and caption
- Copy URL
- Delete the image

## User Management (Admin only)

### Creating Users

1. Go to "Benutzer" (Users)
2. Click "Neuer Benutzer" (New User)
3. Fill in:
   - Username (at least 3 characters)
   - Email
   - Display Name (shown in articles)
   - Role (Author or Admin)
   - Password (at least 8 characters)

### Editing Users

1. Click "Bearbeiten" (Edit) next to the user
2. Update fields as needed
3. Click "Speichern" (Save)

### Deactivating Users

1. Click "Deaktivieren" (Deactivate)
2. The user can no longer log in
3. Their articles remain in the system

## Generating the Static Site

The CMS generates a static HTML website from your content.

### Full Build (Admin only)

1. Go to Dashboard
2. Click "Website generieren" (Generate Website)
3. Wait for the build to complete
4. The static files are in the `public/` directory

### Build Status

The dashboard shows whether the site is "Aktuell" (Current) or "Sync nötig" (Sync Needed).

### What Gets Generated

- `public/index.html` - Front page with featured articles
- `public/archiv.html` - Archive of all published articles
- `public/artikel/*.html` - Individual article pages
- `public/css/` - Stylesheets
- `public/assets/` - Images and icons
- `public/uploads/` - Uploaded media

## Tips

### Writing Style

- Use clear, descriptive headlines
- Keep kickers short (one or two words)
- Write a compelling deck (subtitle)
- Use the lead paragraph for the most important point

### SEO

- Fill in meta descriptions for important articles
- Use descriptive alt text for images
- Choose relevant tags and categories

### Organization

- Use consistent categories
- Tag articles with relevant keywords
- Position featured articles strategically

## Keyboard Shortcuts

The editor supports standard keyboard shortcuts:
- `Ctrl+S` / `Cmd+S` - Save (in browser forms)
- `Tab` - Move to next field
- `Shift+Tab` - Move to previous field

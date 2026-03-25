# PWA Icons

This folder should contain the following icon files for full PWA support:

## Required Icons

| File | Size | Purpose |
|------|------|---------|
| `favicon.svg` | any | Modern browsers, scalable |
| `icon-192.png` | 192x192 | PWA icon, Android |
| `icon-512.png` | 512x512 | PWA splash screen, Android |
| `apple-touch-icon.png` | 180x180 | iOS home screen |

## Design Guidelines

- Use the paper color (#F7F5F0) as background
- Use the ink color (#1A1A1A) for the "A" letter
- Use the accent color (#8B0000) for decorative elements
- Keep the design simple and recognizable at small sizes

## Creating PNG Icons

You can convert the SVG favicon to PNG using tools like:

1. **Inkscape** (free): `inkscape favicon.svg -w 512 -h 512 -o icon-512.png`
2. **ImageMagick**: `convert -background none favicon.svg -resize 512x512 icon-512.png`
3. **Online tools**: realfavicongenerator.net, favicon.io

## Current Status

- [x] favicon.svg - Created
- [ ] icon-192.png - To be generated from SVG
- [ ] icon-512.png - To be generated from SVG
- [ ] apple-touch-icon.png - To be generated from SVG

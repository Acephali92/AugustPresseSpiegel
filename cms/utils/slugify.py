"""
URL slug generation utilities.
"""

from slugify import slugify


def generate_slug(text: str, max_length: int = 100) -> str:
    """
    Generate a URL-safe slug from text.

    Handles German umlauts and special characters.
    """
    # German umlaut replacements
    replacements = [
        ("ä", "ae"),
        ("ö", "oe"),
        ("ü", "ue"),
        ("ß", "ss"),
        ("Ä", "Ae"),
        ("Ö", "Oe"),
        ("Ü", "Ue"),
    ]

    result = text
    for old, new in replacements:
        result = result.replace(old, new)

    # Generate slug
    slug = slugify(result, max_length=max_length, lowercase=True)

    return slug

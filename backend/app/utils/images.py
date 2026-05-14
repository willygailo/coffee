from __future__ import annotations

from functools import lru_cache
import hashlib
import re
from html import escape
from pathlib import Path
from urllib.parse import quote

from flask import current_app, url_for
from werkzeug.utils import secure_filename

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg"}
MENU_IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg")
MENU_IMAGE_SLUG_ALIASES = {
    "gin-and-tonic": "blueberry-smoothie",
    "san-miguel-pale-pilsen": "green-tea",
    "whiskey-sour": "chocolate-shake",
    "red-wine-sangria": "strawberry-shake",
    "mojito": "mango-shake",
    "red-horse-beer": "milk-tea",
    "heineken-beer": "thai-tea",
    "margarita": "banana-shake",
}

PLACEHOLDER_PALETTES = [
    ("#5B3A29", "#C07C4F", "#F6E5CF", "#FFF8F1"),
    ("#204E5C", "#3C8DAD", "#D8F0F8", "#F7FCFE"),
    ("#425B2B", "#84A059", "#E7F1D7", "#FAFDF4"),
    ("#7D3F3F", "#D16D5B", "#F9DDD4", "#FFF7F4"),
    ("#3D3558", "#7A5EA8", "#E7DDF8", "#FAF8FE"),
]

def _normalize_image_value(image_value: str | None) -> str:
    return (image_value or "").strip()


def _is_remote_image(image_value: str) -> bool:
    lowered = image_value.lower()
    return lowered.startswith(("http://", "https://", "//", "data:"))


def is_remote_image_value(image_value: str | None) -> bool:
    normalized = _normalize_image_value(image_value)
    return bool(normalized) and _is_remote_image(normalized)


def _static_candidates(image_value: str) -> list[str]:
    normalized = image_value.replace("\\", "/").lstrip("/")
    if normalized.startswith("static/"):
        normalized = normalized[7:]

    candidates: list[str] = []
    suffix = Path(normalized).suffix.lower()

    if normalized.startswith("images/"):
        candidates.append(normalized)
    elif suffix in ALLOWED_IMAGE_EXTENSIONS:
        candidates.extend(
            [
                f"images/menu/{Path(normalized).name}",
                f"images/{Path(normalized).name}",
                normalized,
            ]
        )
    else:
        candidates.extend([f"images/menu/{normalized}", f"images/{normalized}"])

    # Preserve order while removing duplicates.
    return list(dict.fromkeys(candidate for candidate in candidates if candidate))


@lru_cache(maxsize=4096)
def _static_file_exists(static_folder: str, candidate: str) -> bool:
    return (Path(static_folder) / candidate).is_file()


@lru_cache(maxsize=2048)
def _resolve_static_candidate_path(static_folder: str, image_value: str) -> str | None:
    for candidate in _static_candidates(image_value):
        if _static_file_exists(static_folder, candidate):
            return candidate
    return None


def _stringify_item_name(item_or_name) -> str:
    if isinstance(item_or_name, str):
        return item_or_name.strip() or "Menu Item"
    return (getattr(item_or_name, "name", "") or "Menu Item").strip()


def _stringify_category_name(item_or_name, category_name: str | None = None) -> str:
    if category_name:
        return category_name.strip()

    if isinstance(item_or_name, str):
        return ""

    category = getattr(item_or_name, "category", None)
    if category and getattr(category, "name", None):
        return category.name.strip()

    return ""


def _slugify_item_name(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower())
    return slug.strip("-")


def find_named_menu_image_path(item_or_name) -> str | None:
    item_name = _stringify_item_name(item_or_name)
    slug = _slugify_item_name(item_name)
    if not slug:
        return None

    return _find_named_menu_image_path_by_slug(current_app.static_folder, slug)


def resolve_menu_image_storage_path(
    image_value: str | None = None, item_or_name=None
) -> str | None:
    raw_image = _normalize_image_value(image_value)
    if raw_image and not _is_remote_image(raw_image):
        static_candidate = _resolve_static_candidate_path(
            current_app.static_folder, raw_image
        )
        if static_candidate:
            return static_candidate

    if item_or_name is not None:
        return find_named_menu_image_path(item_or_name)

    return None


@lru_cache(maxsize=2048)
def _find_named_menu_image_path_by_slug(static_folder: str, slug: str) -> str | None:
    slugs_to_try: list[str] = []
    current_slug = slug
    seen_slugs: set[str] = set()

    while current_slug and current_slug not in seen_slugs:
        slugs_to_try.append(current_slug)
        seen_slugs.add(current_slug)
        current_slug = MENU_IMAGE_SLUG_ALIASES.get(current_slug)

    for current_slug in slugs_to_try:
        for extension in MENU_IMAGE_EXTENSIONS:
            candidate = f"images/menu/{current_slug}{extension}"
            if _static_file_exists(static_folder, candidate):
                return candidate
    return None


def _wrap_placeholder_lines(name: str) -> list[str]:
    words = name.split()
    if len(words) <= 2:
        return [name]

    midpoint = max(1, len(words) // 2)
    return [" ".join(words[:midpoint]), " ".join(words[midpoint:])]


def placeholder_menu_image(item_or_name, category_name: str | None = None) -> str:
    item_name = _stringify_item_name(item_or_name)
    category = _stringify_category_name(item_or_name, category_name) or "House Special"

    digest = hashlib.sha256(f"{category}:{item_name}".encode("utf-8")).hexdigest()
    palette = PLACEHOLDER_PALETTES[int(digest[:2], 16) % len(PLACEHOLDER_PALETTES)]
    dark, accent, soft, light = palette
    initials = "".join(part[0] for part in item_name.split()[:2]).upper() or "MI"
    name_lines = _wrap_placeholder_lines(item_name[:34])

    text_y = 220 if len(name_lines) == 1 else 200
    svg_parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 420" role="img" aria-label="Menu placeholder">',
        "<defs>",
        '<linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">',
        f'<stop offset="0%" stop-color="{dark}"/>',
        f'<stop offset="100%" stop-color="{accent}"/>',
        "</linearGradient>",
        "</defs>",
        '<rect width="640" height="420" rx="32" fill="url(#g)"/>',
        f'<circle cx="520" cy="84" r="116" fill="{soft}" opacity="0.2"/>',
        f'<circle cx="120" cy="352" r="138" fill="{light}" opacity="0.12"/>',
        f'<rect x="42" y="42" width="184" height="42" rx="21" fill="{light}" opacity="0.9"/>',
        f'<text x="62" y="69" font-family="Arial, sans-serif" font-size="18" font-weight="700" fill="{dark}">{escape(category.upper()[:20])}</text>',
        f'<text x="48" y="{text_y}" font-family="Arial, sans-serif" font-size="48" font-weight="700" fill="{light}">{escape(name_lines[0])}</text>',
    ]

    if len(name_lines) > 1:
        svg_parts.append(
            f'<text x="48" y="{text_y + 56}" font-family="Arial, sans-serif" font-size="48" font-weight="700" fill="{light}">{escape(name_lines[1])}</text>'
        )

    svg_parts.extend(
        [
            f'<text x="50" y="356" font-family="Arial, sans-serif" font-size="132" font-weight="700" fill="{light}" opacity="0.18">{escape(initials[:2])}</text>',
            "</svg>",
        ]
    )
    svg = "".join(svg_parts)
    return f"data:image/svg+xml;charset=UTF-8,{quote(svg)}"


def resolve_menu_image(item) -> str:
    if item is None:
        return placeholder_menu_image("Menu Item")

    local_image_path = resolve_menu_image_storage_path(getattr(item, "image", ""), item)
    if local_image_path:
        return url_for("static", filename=local_image_path)

    return placeholder_menu_image(item)


def save_uploaded_menu_image(image_file) -> str | None:
    if not image_file or not getattr(image_file, "filename", ""):
        return None

    filename = secure_filename(image_file.filename)
    if not filename:
        return None

    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        allowed = ", ".join(ext.replace(".", "").upper() for ext in sorted(ALLOWED_IMAGE_EXTENSIONS))
        raise ValueError(f"Only {allowed} files are allowed.")

    upload_dir = Path(current_app.static_folder) / "images" / "menu"
    upload_dir.mkdir(parents=True, exist_ok=True)

    stem = Path(filename).stem
    candidate = filename
    counter = 1
    while (upload_dir / candidate).exists():
        candidate = f"{stem}-{counter}{extension}"
        counter += 1

    image_file.save(upload_dir / candidate)
    _static_file_exists.cache_clear()
    _resolve_static_candidate_path.cache_clear()
    _find_named_menu_image_path_by_slug.cache_clear()
    return f"images/menu/{candidate}"

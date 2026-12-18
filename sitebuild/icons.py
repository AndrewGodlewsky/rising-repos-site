"""Give crawlers and browsers a stable address for each size of the site's mark (ADR 0013)."""

import json
from functools import cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

INK, GREEN = "#1b1a16", "#5cc896"
# The outline of the bar's rising line on a 32 px square, including the mitres of its 4 px stroke.
# Both the SVG and the smaller copies take their points from this one outline.
ARROW = (
    (4, 26),
    (12.828, 26),
    (24, 14.828),
    (24, 22),
    (28, 22),
    (28, 8),
    (14, 8),
    (14, 12),
    (21.172, 12),
    (11.172, 22),
    (4, 22),
)


def _mark(*, home: bool) -> Image.Image:
    """Draw large once for each shape. Phones crop the square themselves, so give the arrow room inside a circle."""
    image = Image.new("RGB", (1024, 1024), INK) if home else Image.new("RGBA", (1024, 1024))
    draw = ImageDraw.Draw(image)
    if not home:
        draw.rounded_rectangle((0, 0, 1023, 1023), radius=192, fill=INK)
    scale = 26 if home else 32
    draw.polygon([(512 + (x - 16) * scale, 512 + (y - 16) * scale) for x, y in ARROW], fill=GREEN)
    return image


@cache
def _files() -> dict[str, bytes]:
    """The files are the same for every board day and every build in this process."""
    points = " ".join(f"{x},{y}" for x, y in ARROW)
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        f'<rect width="32" height="32" rx="6" fill="{INK}"/>'
        f'<polygon points="{points}" fill="{GREEN}"/></svg>\n'
    )
    small, home = _mark(home=False), _mark(home=True)
    ico = BytesIO()
    small.save(ico, "ICO", sizes=[(16, 16), (32, 32), (48, 48)], bitmap_format="bmp")
    files = {"favicon.svg": svg.encode(), "favicon.ico": ico.getvalue()}
    for name, size, source in (
        ("favicon-96x96.png", 96, small),
        ("apple-touch-icon.png", 180, home),
        ("icon-192.png", 192, small),
        ("icon-512.png", 512, small),
        ("icon-maskable-512.png", 512, home),
    ):
        png = BytesIO()
        source.resize((size, size), Image.Resampling.LANCZOS).save(png, "PNG")
        files[name] = png.getvalue()
    manifest = {
        "name": "Rising Repos",
        "short_name": "Rising Repos",
        "start_url": "/",
        "display": "browser",
        "icons": [
            {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    files["site.webmanifest"] = (json.dumps(manifest, indent=2) + "\n").encode()
    return files


def write(out: Path) -> None:
    for name, content in _files().items():
        (out / name).write_bytes(content)

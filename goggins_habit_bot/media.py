from __future__ import annotations

import random
from pathlib import Path

SUPPORTED_IMAGE_EXTENSIONS: tuple[str, ...] = (
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".gif",
)


def pick_random_image(directory: Path) -> Path | None:
    """Return a random image file from the provided directory."""

    if not directory.exists() or not directory.is_dir():
        return None

    image_files = [
        item
        for item in directory.iterdir()
        if item.is_file() and item.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
    ]
    if not image_files:
        return None

    return random.choice(image_files)

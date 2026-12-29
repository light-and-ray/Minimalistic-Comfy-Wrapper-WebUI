"""Optional single-file helper for remote ComfyUI hosts. Requires only Pillow."""
import argparse
import base64
import hashlib
import io
import json
import tempfile
from pathlib import Path

from PIL import Image, ImageOps

CATALOG = "mcww-examples.json"
THUMB_SIZE = 160
MAX_CATALOG = 4 * 1024 * 1024
MAX_IMAGE = 32 * 1024 * 1024
MAX_COUNT = 128
FORMATS = ("PNG", "JPEG", "WEBP", "GIF", "BMP", "TIFF")


def catalogName(name: str) -> bool:
    return (not name.startswith(".") and not any(c in name for c in ("/", "\\", ":", "\0", ".."))
            and Image.registered_extensions().get(Path(name).suffix.lower()) in FORMATS)


def readImage(file, thumbnail=False, formats=None):
    with Image.open(file, formats=formats) as source:
        if thumbnail:
            source.thumbnail((THUMB_SIZE, THUMB_SIZE))
        image = ImageOps.exif_transpose(source)
        if image.mode not in ("RGB", "RGBA", "L"):
            image = image.convert("RGBA")
        return image


def buildCatalog(folder: Path) -> bytes:
    folder = folder.resolve(strict=True)
    images = []
    for path in sorted(folder.iterdir(), key=lambda p: (p.name.casefold(), p.name)):
        if not catalogName(path.name):
            continue
        try:
            if path.resolve() != path or not path.is_file() or path.stat().st_size > MAX_IMAGE:
                continue
            data = path.read_bytes()
            preview = readImage(io.BytesIO(data), thumbnail=True, formats=FORMATS)
            preview.info.clear()
            buffer = io.BytesIO()
            preview.save(buffer, format="PNG")
        except (OSError, ValueError, RuntimeError, SyntaxError, Image.DecompressionBombError):
            continue
        images.append({
            "name": path.name,
            "sha256": hashlib.sha256(data).hexdigest(),
            "preview": base64.b64encode(buffer.getvalue()).decode("ascii"),
        })
        if len(images) > MAX_COUNT:
            raise ValueError("Too many examples. Split this folder into smaller groups.")
    catalog = json.dumps({"mcww": 1, "images": images}, ensure_ascii=False).encode("utf-8")
    if len(catalog) > MAX_CATALOG:
        raise ValueError("Catalog exceeds 4 MiB. Split this folder into smaller groups.")
    return catalog


def writeCatalog(folder: Path):
    folder = folder.resolve(strict=True)
    target = folder / CATALOG
    if target.is_symlink():
        raise ValueError(f"Refusing to replace a symbolic link at {target}.")
    if target.exists():
        if not target.is_file() or target.stat().st_size > MAX_CATALOG:
            raise ValueError(f"Refusing to replace {target}.")
        existing = json.loads(target.read_bytes())
        if not isinstance(existing, dict) or existing.get("mcww") != 1 or "images" not in existing:
            raise ValueError(f"Refusing to replace {target}. Move the unrelated file first.")
    data = buildCatalog(folder)
    # Never leave a partially written catalog for a concurrent workflow refresh.
    temp = tempfile.NamedTemporaryFile(dir=folder, delete=False)
    path = Path(temp.name)
    try:
        with temp:
            temp.write(data)
        path.replace(target)
    finally:
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Publish previews for a remote MCWW image picker")
    parser.add_argument("folder", type=Path, help="A curated ComfyUI input/examples subdirectory")
    folder = parser.parse_args().folder
    try:
        writeCatalog(folder)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Published {folder / CATALOG}. Refresh workflows in MCWW to load the previews.")

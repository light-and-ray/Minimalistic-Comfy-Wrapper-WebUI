"""Read only published examples through ComfyUI's existing input file endpoint."""
import base64
import hashlib
import io
import json
from dataclasses import dataclass
from functools import lru_cache

import requests
from PIL import Image

from mcww import opts
from mcww.comfy.comfyUtils import getHttpComfyPathUrl
from mcww.comfy.exampleCatalog import (
    CATALOG, FORMATS, MAX_CATALOG, MAX_COUNT, MAX_IMAGE, THUMB_SIZE, catalogName, readImage,
)


def _fetch(folder: str, name: str, limit: int) -> bytes | None:
    params = {"type": "input", "subfolder": f"examples/{folder}", "filename": name}
    try:
        with requests.get(getHttpComfyPathUrl("/view"), params=params, stream=True,
                          timeout=opts.REQUESTS_TIMEOUT_NORMAL, allow_redirects=False) as response:
            if response.status_code != 200:
                return None
            buf = io.BytesIO()
            for chunk in response.iter_content(64 * 1024):
                if buf.tell() + len(chunk) > limit:
                    return None
                buf.write(chunk)
            return buf.getvalue()
    except (requests.RequestException, ValueError):
        # Do not surface a request URL containing the ComfyUI login token.
        return None


@dataclass(frozen=True)
class RemoteExample:
    folder: str
    name: str
    digest: str

    def load(self):
        data = _fetch(self.folder, self.name, MAX_IMAGE)
        if not data or hashlib.sha256(data).hexdigest() != self.digest:
            return None
        return readImage(io.BytesIO(data), formats=FORMATS)


@lru_cache(maxsize=8)
def getRemoteExamples(folder: str) -> list[tuple[RemoteExample, Image.Image]]:
    data = _fetch(folder, CATALOG, MAX_CATALOG)
    if not data:
        return []
    try:
        catalog = json.loads(data)
    except (ValueError, RecursionError):
        return []
    if not isinstance(catalog, dict) or catalog.get("mcww") != 1:
        return []
    records = catalog.get("images")
    if not isinstance(records, list) or len(records) > MAX_COUNT:
        return []

    examples = []
    for record in records:
        try:
            name, digest, preview = record["name"], record["sha256"], record["preview"]
            if not all(isinstance(s, str) for s in (name, digest, preview)):
                continue
            if not catalogName(name) or len(digest) != 64:
                continue
            with Image.open(io.BytesIO(base64.b64decode(preview, validate=True)), formats=["PNG"]) as image:
                if max(image.size) <= THUMB_SIZE:
                    examples.append((RemoteExample(folder, name, digest), image.copy()))
        except (KeyError, TypeError, ValueError, OSError, SyntaxError, Image.DecompressionBombError):
            continue
    return examples

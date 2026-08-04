"""Generate a fintech image through Infrai and archive it on local disk."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from openai import OpenAI


def build_image_client() -> OpenAI:
    """Build the official client with bounded retries for rate limits."""
    return OpenAI(
        base_url="https://api.infrai.cc/v1",
        api_key=os.environ["INFRAI_API_KEY"],
        max_retries=4,
        timeout=60.0,
    )


def generate_and_archive(
    prompt: str,
    destination: Path,
    filename: str = "fintech-dashboard.png",
    *,
    client: Any | None = None,
) -> Path:
    """Generate one PNG and archive it with a small reproducibility manifest."""
    if Path(filename).name != filename or not filename.endswith(".png"):
        raise ValueError("filename must be a plain .png filename")

    destination.mkdir(parents=True, exist_ok=True)
    image_path = destination / filename
    manifest_path = destination / f"{filename}.json"
    request_id = hashlib.sha256(f"{prompt}\0{filename}".encode()).hexdigest()

    if _archive_matches(manifest_path, image_path, request_id):
        return image_path

    image_client = client or build_image_client()
    # The SDK sends POST /v1/images/generations; its retry policy honors Retry-After.
    response = image_client.images.generate(
        model="auto",
        prompt=prompt,
        size="1024x1024",
        response_format="b64_json",
        extra_headers={"Idempotency-Key": request_id},
    )
    encoded_image = response.data[0].b64_json
    if not encoded_image:
        raise RuntimeError("Image generation returned no base64 image data")

    _atomic_write(image_path, base64.b64decode(encoded_image, validate=True))
    manifest = {
        "filename": filename,
        "model": "auto",
        "prompt": prompt,
        "request_id": request_id,
    }
    _atomic_write(
        manifest_path,
        (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode(),
    )
    return image_path


def _archive_matches(manifest_path: Path, image_path: Path, request_id: str) -> bool:
    if not manifest_path.is_file() or not image_path.is_file():
        return False
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return manifest.get("request_id") == request_id


def _atomic_write(path: Path, content: bytes) -> None:
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)

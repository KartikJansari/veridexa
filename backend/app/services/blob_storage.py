"""Vercel Blob storage adapter with seamless local-disk fallback."""

from typing import Optional
import httpx
from app.core.config import settings

VERCEL_BLOB_API = "https://blob.vercel-storage.com"


def is_blob_enabled() -> bool:
    return bool(settings.BLOB_READ_WRITE_TOKEN)


def upload_blob(pathname: str, data: bytes, content_type: str = "application/octet-stream") -> str:
    """Uploads raw bytes to Vercel Blob and returns the resulting blob URL."""
    token = settings.BLOB_READ_WRITE_TOKEN
    if not token:
        raise RuntimeError("BLOB_READ_WRITE_TOKEN is not configured")

    clean_path = pathname.lstrip("/")
    headers = {
        "Authorization": f"Bearer {token}",
        "x-api-version": "7",
        "x-content-type": content_type,
        "x-add-random-suffix": "0",
    }
    resp = httpx.put(
        f"{VERCEL_BLOB_API}/{clean_path}",
        content=data,
        headers=headers,
        timeout=60.0,
    )
    resp.raise_for_status()
    payload = resp.json()
    return payload["url"]


def download_blob(url: str) -> bytes:
    """Downloads raw bytes from a public or private Vercel Blob URL."""
    token: Optional[str] = settings.BLOB_READ_WRITE_TOKEN
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    resp = httpx.get(url, headers=headers, follow_redirects=True, timeout=60.0)
    resp.raise_for_status()
    return resp.content


def delete_blob(url: str) -> None:
    """Deletes a file from Vercel Blob (best-effort)."""
    token = settings.BLOB_READ_WRITE_TOKEN
    if not token or not url.startswith("http"):
        return
    try:
        httpx.post(
            f"{VERCEL_BLOB_API}/delete",
            json={"urls": [url]},
            headers={
                "Authorization": f"Bearer {token}",
                "x-api-version": "7",
                "Content-Type": "application/json",
            },
            timeout=15.0,
        )
    except Exception:
        pass

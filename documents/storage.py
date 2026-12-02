"""File storage. Production uses a PRIVATE Supabase Storage bucket (Render's disk is wiped on every
deploy). If SUPABASE_URL / SUPABASE_SERVICE_KEY are not set, files go to ./uploads for local development."""
from pathlib import Path

from django.conf import settings


class StorageError(Exception):
    pass


def use_supabase():
    return bool(settings.SUPABASE_URL and settings.SUPABASE_SERVICE_KEY)


def _bucket():
    from supabase import create_client
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY).storage.from_(settings.SUPABASE_BUCKET)


def local_path(path):
    return Path(settings.LOCAL_UPLOAD_DIR) / path


def save(path, data, content_type):
    try:
        if use_supabase():
            _bucket().upload(path, data, {"content-type": content_type or "application/octet-stream"})
        else:
            full = local_path(path)
            full.parent.mkdir(parents=True, exist_ok=True)
            full.write_bytes(data)
    except Exception as exc:                      # network / permission / bucket problems
        raise StorageError(f"File upload failed: {exc}") from exc


def signed_url(path, expires=60):
    """Short-lived download link (Supabase only). Returns None in local mode."""
    if not use_supabase():
        return None
    try:
        res = _bucket().create_signed_url(path, expires)
    except Exception as exc:
        raise StorageError(f"Could not create download link: {exc}") from exc
    url = res.get("signedURL") or res.get("signedUrl")
    if url and not url.startswith("http"):
        url = settings.SUPABASE_URL.rstrip("/") + "/storage/v1" + (url if url.startswith("/") else "/" + url)
    return url

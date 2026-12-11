import re
from functools import lru_cache
from urllib.parse import parse_qs, urlparse


class GoogleDriveHelper:
    """Normalize public Drive share links to image-oriented thumbnail URLs."""

    @staticmethod
    @lru_cache(maxsize=512)
    def normalize_gdrive_url(url: str) -> str:
        if not isinstance(url, str):
            return ""
        value = url.strip().strip('"').strip("'")
        if not value:
            return ""
        if value.startswith("//"):
            value = "https:" + value
        if not value.lower().startswith(("http://", "https://")):
            return value

        parsed = urlparse(value)
        host = (parsed.hostname or "").lower()
        if host not in {"drive.google.com", "docs.google.com", "drive.usercontent.google.com"}:
            return value

        file_id = None
        patterns = (
            r"/file/d/([A-Za-z0-9_-]+)",
            r"/document/d/([A-Za-z0-9_-]+)",
            r"/spreadsheets/d/([A-Za-z0-9_-]+)",
            r"/presentation/d/([A-Za-z0-9_-]+)",
            r"/d/([A-Za-z0-9_-]+)",
        )
        for pattern in patterns:
            match = re.search(pattern, parsed.path)
            if match:
                file_id = match.group(1)
                break
        if not file_id:
            params = parse_qs(parsed.query)
            file_id = (params.get("id") or [None])[0]
        if not file_id:
            return value

        # Drive's thumbnail endpoint is intended for image embedding and avoids
        # the HTML preview page returned by /file/d/.../view links.
        return f"https://drive.google.com/thumbnail?id={file_id}&sz=w1600"

    @staticmethod
    def image_fallback_urls(url: str):
        normalized = GoogleDriveHelper.normalize_gdrive_url(url)
        if not normalized:
            return []
        parsed = urlparse(normalized)
        if parsed.hostname == "drive.google.com":
            file_id = (parse_qs(parsed.query).get("id") or [None])[0]
            if file_id:
                return [
                    normalized,
                    f"https://lh3.googleusercontent.com/d/{file_id}",
                    f"https://drive.google.com/uc?export=view&id={file_id}",
                ]
        return [normalized]

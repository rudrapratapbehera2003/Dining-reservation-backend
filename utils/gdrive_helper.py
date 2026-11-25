import re
from functools import lru_cache


class GoogleDriveHelper:
    @staticmethod
    @lru_cache(maxsize=256)
    def normalize_gdrive_url(url: str) -> str:
        """
        Converts standard Google Drive sharing URLs into direct media stream links
        and caches the result in-memory to protect against rate limits.
        """
        if not url or not isinstance(url, str) or "drive.google.com" not in url:
            return url

        file_id = None

        # Match /file/d/FILE_ID/
        match_file_d = re.search(r'/file/d/([a-zA-Z0-9_-]+)', url)
        if match_file_d:
            file_id = match_file_d.group(1)
        else:
            # Match ?id=FILE_ID or &id=FILE_ID
            match_id = re.search(r'[?&]id=([a-zA-Z0-9_-]+)', url)
            if match_id:
                file_id = match_id.group(1)

        if file_id:
            # Transform into direct downloadable/viewable link format
            return f"https://drive.google.com/uc?export=view&id={file_id}"

        return url
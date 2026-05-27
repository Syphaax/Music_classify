import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class NeteaseHttpError(RuntimeError):
    pass


class NeteaseHttpClient:
    def __init__(self, base_url: str, timeout_seconds: float):
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def get_json(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = self._url(path, params or {})
        request = Request(url, method="GET")
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                body = response.read().decode("utf-8")
        except HTTPError as error:
            raise NeteaseHttpError(f"HTTP {error.code} for {url}") from error
        except URLError as error:
            raise NeteaseHttpError(f"Could not connect to NetEase API service: {error}") from error

        decoded = json.loads(body)
        if not isinstance(decoded, dict):
            raise NeteaseHttpError(f"Expected JSON object from {url}")
        return decoded

    def _url(self, path: str, params: dict[str, Any]) -> str:
        normalized_path = path if path.startswith("/") else f"/{path}"
        if not params:
            return f"{self.base_url}{normalized_path}"
        return f"{self.base_url}{normalized_path}?{urlencode(params)}"

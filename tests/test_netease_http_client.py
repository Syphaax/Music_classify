import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from music_classify.netease_http import NeteaseHttpClient, NeteaseHttpError


class JsonHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/ok?timestamp=1":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"code": 200, "value": "yes"}).encode())
            return
        if self.path == "/bad-status?timestamp=1":
            self.send_response(503)
            self.end_headers()
            self.wfile.write(b"unavailable")
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        return


@pytest.fixture
def server():
    httpd = HTTPServer(("127.0.0.1", 0), JsonHandler)
    thread = Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}"
    finally:
        httpd.shutdown()
        thread.join()


def test_get_json_returns_decoded_payload(server):
    client = NeteaseHttpClient(server, timeout_seconds=2)

    assert client.get_json("/ok", {"timestamp": 1}) == {"code": 200, "value": "yes"}


def test_get_json_raises_for_http_error(server):
    client = NeteaseHttpClient(server, timeout_seconds=2)

    with pytest.raises(NeteaseHttpError, match="HTTP 503"):
        client.get_json("/bad-status", {"timestamp": 1})

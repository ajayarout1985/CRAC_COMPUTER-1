"""Loopback-only static server and API proxy for the local Windows package."""

from __future__ import annotations

import argparse
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

API_ORIGIN = "http://127.0.0.1:8000"
MAX_REQUEST_BYTES = 32 * 1024 * 1024


class LocalAppHandler(BaseHTTPRequestHandler):
    server_version = "CRACLocal"
    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:
        self._dispatch()

    def do_HEAD(self) -> None:
        self._dispatch()

    def do_POST(self) -> None:
        self._dispatch()

    def do_PUT(self) -> None:
        self._dispatch()

    def do_PATCH(self) -> None:
        self._dispatch()

    def do_DELETE(self) -> None:
        self._dispatch()

    def do_OPTIONS(self) -> None:
        self._dispatch()

    def _dispatch(self) -> None:
        request_path = urlsplit(self.path).path
        if request_path == "/__local_health":
            body = b"ok"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
            return

        if request_path == "/api" or request_path.startswith("/api/"):
            self._proxy_api()
            return

        if self.command not in ("GET", "HEAD"):
            self.send_error(405)
            return
        self._serve_frontend(request_path)

    def _proxy_api(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_error(400, "Invalid Content-Length")
            return
        if length < 0 or length > MAX_REQUEST_BYTES:
            self.send_error(413, "Request body is too large")
            return

        body = self.rfile.read(length) if length else None
        headers = {
            name: value
            for name, value in self.headers.items()
            if name.lower()
            in {
                "accept",
                "authorization",
                "content-type",
                "cookie",
                "x-csrf-token",
            }
        }
        request = Request(
            self.server.api_origin + self.path,
            data=body,
            headers=headers,
            method=self.command,
        )
        try:
            response = urlopen(request, timeout=60)
        except HTTPError as error:
            response = error
        except (URLError, TimeoutError, OSError):
            self.send_error(502, "The local API is unavailable")
            return

        with response:
            response_body = response.read(MAX_REQUEST_BYTES + 1)
            if len(response_body) > MAX_REQUEST_BYTES:
                self.send_error(502, "The local API response is too large")
                return
            self.send_response(response.status)
            for name, value in response.headers.items():
                if name.lower() in {
                    "cache-control",
                    "content-disposition",
                    "content-type",
                    "etag",
                    "last-modified",
                    "location",
                    "www-authenticate",
                }:
                    self.send_header(name, value)
            for value in response.headers.get_all("Set-Cookie", []):
                self.send_header("Set-Cookie", value)
            self.send_header("Content-Length", str(len(response_body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(response_body)

    def _serve_frontend(self, request_path: str) -> None:
        root = self.server.frontend_root
        try:
            relative_path = unquote(request_path).lstrip("/")
            candidate = (root / relative_path).resolve()
            candidate.relative_to(root)
        except (OSError, ValueError):
            self.send_error(404)
            return

        if candidate.is_dir():
            candidate = candidate / "index.html"
        if not candidate.is_file() and not Path(request_path).suffix:
            candidate = root / "index.html"
        if not candidate.is_file():
            self.send_error(404)
            return

        try:
            content = candidate.read_bytes()
        except OSError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header(
            "Content-Type", mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        )
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache" if candidate.name == "index.html" else "public, max-age=3600")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(content)

    def log_message(self, format: str, *args: object) -> None:
        status = args[1] if len(args) > 1 else "-"
        print(f"{self.address_string()} - {self.command} {status}")


class LocalHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        address: tuple[str, int],
        frontend_root: Path,
        api_origin: str = API_ORIGIN,
    ) -> None:
        self.frontend_root = frontend_root.resolve()
        self.api_origin = api_origin
        super().__init__(address, LocalAppHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the local CRAC COMPUTER frontend.")
    parser.add_argument("--root", required=True, type=Path, help="Built Angular browser directory")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=4200, type=int)
    parser.add_argument("--api-port", default=8000, type=int)
    args = parser.parse_args()
    if args.host not in ("127.0.0.1", "localhost"):
        parser.error("The local server must bind to loopback.")
    if not 0 < args.port < 65536 or not 0 < args.api_port < 65536:
        parser.error("The local server and API ports must be between 1 and 65535.")
    if not (args.root / "index.html").is_file():
        parser.error(f"No built Angular index.html exists in {args.root}")

    server = LocalHTTPServer(
        (args.host, args.port),
        args.root,
        f"http://127.0.0.1:{args.api_port}",
    )
    print(f"CRAC COMPUTER local frontend listening on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

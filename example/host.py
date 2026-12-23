"""A tiny app that uses the package as the real one will: python example/host.py <folder or .zip>"""

import base64
import json
import mimetypes
import sys
import tempfile
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import dicom_viewer

HERE = Path(__file__).resolve().parent
PORT = 8770
# The rules of the real app. Do not relax them here: ask in an issue.
POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; "
          "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")

TYPES = {".js": "text/javascript", ".css": "text/css"}  # Windows may guess these wrong


def make_handler(folder, scan):
    files = {instance.sha256: folder / instance.path
             for study in scan.studies for series in study.series for instance in series.instances}
    assets = dicom_viewer.viewer_assets().resolve()

    def respond(path, query):
        """Return the body, its type and extra headers. KeyError and FileNotFoundError become 404."""
        if path == "/":
            return (HERE / "host.html").read_bytes(), "text/html; charset=utf-8", {}
        if path in ("/host.js", "/host.css"):
            return (HERE / path[1:]).read_bytes(), TYPES[Path(path).suffix], {}
        if path.startswith("/some/folder/"):
            file = (assets / path.removeprefix("/some/folder/")).resolve()
            if not file.is_relative_to(assets) or not file.is_file():
                raise FileNotFoundError(path)
            kind = TYPES.get(file.suffix) or mimetypes.guess_type(file)[0]
            return file.read_bytes(), kind or "application/octet-stream", {}
        if path == "/api/studies":
            return json.dumps(asdict(scan)).encode(), "application/json", {}
        if path.startswith("/api/thumbnail/"):
            return dicom_viewer.thumbnail(files[path.split("/")[3]], 128), "image/png", {}
        if path.startswith("/api/frame/"):
            _, _, _, sha256, index = path.split("/")
            fields = asdict(dicom_viewer.frame(files[sha256], int(index)))
            pixels = fields.pop("pixels")
            return pixels, "application/octet-stream", {"X-Frame": json.dumps(fields)}
        if path == "/api/export":
            chosen = json.loads(parse_qs(query)["selection"][0])
            png, description = dicom_viewer.export(
                files[chosen["sha256"]], chosen["index"], center=chosen["center"], width=chosen["width"],
                crop=tuple(chosen["crop"]) if chosen["crop"] else None, max_side=1024)
            body = {"png": base64.b64encode(png).decode(), "description": description}
            return json.dumps(body).encode(), "application/json", {}
        raise FileNotFoundError(path)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            address = urlsplit(self.path)
            status, extra = 200, {}
            if self.headers.get("Host") not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
                status, body, kind = 403, b"forbidden", "text/plain"
            else:
                try:
                    body, kind, extra = respond(unquote(address.path), address.query)
                except (KeyError, FileNotFoundError):
                    status, body, kind = 404, b"not found", "text/plain"
                except dicom_viewer.DicomError as error:
                    status, body, kind = 422, error.reason.encode(), "text/plain"
            self.send_response(status)
            for name, value in {"Content-Type": kind, "Content-Length": str(len(body)), "Cache-Control": "no-store",
                                "Content-Security-Policy": POLICY, "X-Content-Type-Options": "nosniff", **extra}.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return Handler


def main(source):
    with tempfile.TemporaryDirectory() as temporary:
        folder = source
        if source.is_file():
            folder = Path(temporary)
            dicom_viewer.extract_zip(source, folder)
        server = ThreadingHTTPServer(("127.0.0.1", PORT), make_handler(folder, dicom_viewer.scan(folder)))
        print(f"Open http://127.0.0.1:{PORT}  (Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))

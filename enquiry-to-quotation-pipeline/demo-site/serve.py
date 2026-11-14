"""Static file server for the demo site.

Plain `python -m http.server` sends `Content-Type: text/html` with no
charset at all, so browsers fall back to guessing the encoding - and
silently misrender every non-ASCII byte in these UTF-8-saved files.
This subclass forces `charset=utf-8` onto every text response.
"""
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler

TEXT_TYPES = ("text/html", "text/css", "text/javascript", "application/javascript", "text/plain")


class Utf8Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def guess_type(self, path):
        ctype = super().guess_type(path)
        base = ctype.split(";")[0].strip()
        if base in TEXT_TYPES and "charset" not in ctype:
            return base + "; charset=utf-8"
        return ctype


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    HTTPServer(("", port), Utf8Handler).serve_forever()

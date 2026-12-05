#!/usr/bin/env python3
"""Local HTTP server for the LDC1612 Coaxial Sensor 3D CAD Web Viewer."""

from __future__ import annotations

import argparse
import functools
import http.server
import mimetypes
import socketserver
import threading
import webbrowser
from pathlib import Path


class CADRequestHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "application/javascript; charset=utf-8",
        ".mjs": "application/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".html": "text/html; charset=utf-8",
        ".glb": "model/gltf-binary",
        ".gltf": "model/gltf+json",
        ".stl": "model/stl",
        ".json": "application/json; charset=utf-8",
        ".svg": "image/svg+xml",
    }

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


class ReusableTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the LDC1612 3D Sensor Web Viewer.")
    parser.add_argument("--port", type=int, default=8765, help="Port to bind (default: 8765)")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface (default: 127.0.0.1)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser")
    args = parser.parse_args()

    mimetypes.init()
    root_dir = Path(__file__).resolve().parent
    handler = functools.partial(CADRequestHandler, directory=str(root_dir))

    url = f"http://{args.host}:{args.port}/viewer/"
    print(f"Serving {root_dir} at {url}")

    with ReusableTCPServer((args.host, args.port), handler) as httpd:
        if not args.no_browser:
            threading.Timer(0.4, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


if __name__ == "__main__":
    main()

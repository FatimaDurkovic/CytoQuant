"""Serve the CytoQuant site locally without browser caching (so edits and new results show immediately).

Usage: .venv\\Scripts\\python.exe site/build/serve.py [port]   ->   http://localhost:8610
Bound to 127.0.0.1 only: not reachable from other devices on the network.
"""
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class NoCache(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8610
    root = Path(__file__).resolve().parents[1]
    srv = ThreadingHTTPServer(("127.0.0.1", port), partial(NoCache, directory=str(root)))
    print(f"CytoQuant site: http://localhost:{port}  (Ctrl+C to stop)", flush=True)
    srv.serve_forever()

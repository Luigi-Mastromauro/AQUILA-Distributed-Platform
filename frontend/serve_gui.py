#!/usr/bin/env python3
"""
Serve the built GUI (npm run build -> build/) with the single-page-app fallback,
so /jobs and /cluster can be reloaded. Python 3.6+, standard library only.

    python3 serve_gui.py [--host 127.0.0.1] [--port 3000]
"""
import argparse
import http.server
import os
import socketserver

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build")


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        rel = path.split("?", 1)[0].split("#", 1)[0].lstrip("/")
        full = os.path.realpath(os.path.join(ROOT, rel))
        if not full.startswith(os.path.realpath(ROOT)) or not os.path.isfile(full):
            return os.path.join(ROOT, "index.html")
        return full

    def log_message(self, *args):
        pass


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Serve the Aquila GUI")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3000)
    args = parser.parse_args()
    if not os.path.exists(os.path.join(ROOT, "index.html")):
        raise SystemExit("build/ not found: run `npm run build` first")
    print("Aquila GUI on http://%s:%d" % (args.host, args.port))
    Server((args.host, args.port), Handler).serve_forever()

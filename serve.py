#!/usr/bin/env python3
"""
Dev server for Tracks viewer - serves static files from viewer/ directory,
plus /samples/NAME.jsonl from samples/, on the port in .env.dev (default: 4020)
"""

import os
import re
import sys
import http.server
import socketserver
from pathlib import Path

def load_env_file(path):
    """Load environment variables from a simple .env file"""
    env_vars = {}
    if not path.exists():
        return env_vars
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, value = line.split("=", 1)
                env_vars[key.strip()] = value.strip()
    return env_vars

# Load environment from .env.dev
env_file = Path(__file__).parent / ".env.dev"
env_vars = load_env_file(env_file)

# Get configuration
port = int(os.getenv("PORT") or env_vars.get("PORT") or "4020")
hostname = os.getenv("HOSTNAME", "tracks.local")
viewer_dir = Path(__file__).resolve().parent / "viewer"
samples_dir = viewer_dir.parent / "samples"

# Change to viewer directory
os.chdir(viewer_dir)

class QuietHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        # Suppress default log messages
        pass

    def translate_path(self, path):
        # Only exact sample files leave viewer/; the raw path is not percent-decoded.
        match = re.fullmatch(r"/samples/([A-Za-z0-9._-]+\.jsonl)", self.path.split("?", 1)[0])
        if match and (samples_dir / match.group(1)).is_file():
            return str(samples_dir / match.group(1))
        return super().translate_path(path)

# Create server
handler = QuietHTTPRequestHandler
with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
    print(f"http://localhost:{port}")
    print(f"(also http://{hostname}:{port} if that name points here)")
    sys.stdout.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.", file=sys.stderr)
        sys.exit(0)

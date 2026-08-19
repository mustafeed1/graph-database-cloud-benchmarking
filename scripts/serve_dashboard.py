"""
Web Dashboard Server Launcher.
Usage: python scripts/serve_dashboard.py
"""

import http.server
import socketserver
import webbrowser
import os
import sys

PORT = 8000
DIRECTORY = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)


def main():
    print("=====================================================================")
    print(f"   GRAPH DATABASE CLOUD BENCHMARKING DASHBOARD SERVER")
    print("=====================================================================")
    print(f"[*] Serving dashboard at: http://localhost:{PORT}/dashboard.html")
    print("[*] Press Ctrl+C to stop server.\n")
    
    webbrowser.open(f"http://localhost:{PORT}/dashboard.html")

    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[+] Dashboard server stopped.")


if __name__ == "__main__":
    main()

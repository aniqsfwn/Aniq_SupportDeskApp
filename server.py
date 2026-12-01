"""Starts the website and the support desk together: python server.py

The website is served on port 8000 and opens in the browser; its "Open the support desk" buttons go to the
Streamlit app on port 8501. Both use HTTPS when certs/ has a certificate.
"""
import argparse
import functools
import http.server
import ssl
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "frontend" / "website"
CERT, KEY = ROOT / "certs" / "dev-cert.pem", ROOT / "certs" / "dev-key.pem"
DEFAULT_APP_URL = "http://localhost:8501"


class SiteHandler(http.server.SimpleHTTPRequestHandler):
    app_url = DEFAULT_APP_URL

    def send_head(self):
        path = Path(self.translate_path(self.path))
        if path.is_dir():
            path = path / "index.html"
        if path.suffix != ".html" or not path.is_file():
            return super().send_head()
        body = path.read_text(encoding="utf-8").replace(DEFAULT_APP_URL, self.app_url).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)
        return None

    def log_message(self, *args):
        pass


def start_site(port: int, app_url: str, https: bool) -> http.server.ThreadingHTTPServer:
    SiteHandler.app_url = app_url
    handler = functools.partial(SiteHandler, directory=str(SITE))
    server = http.server.ThreadingHTTPServer(("localhost", port), handler)
    if https:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(CERT, KEY)
        server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the website and the support desk.")
    parser.add_argument("--app-port", type=int, default=8501, help="Streamlit support desk port (default 8501)")
    parser.add_argument("--site-port", type=int, default=8000, help="website port (default 8000)")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args()

    https = CERT.exists() and KEY.exists()
    scheme = "https" if https else "http"
    app_url = f"{scheme}://localhost:{args.app_port}"
    site_url = f"{scheme}://localhost:{args.site_port}"

    command = [sys.executable, "-m", "streamlit", "run", str(ROOT / "frontend" / "app.py"),
               "--server.port", str(args.app_port), "--server.headless", "true"]
    if https:
        command += ["--server.sslCertFile", str(CERT), "--server.sslKeyFile", str(KEY)]

    try:
        site = start_site(args.site_port, app_url, https)
    except OSError:
        sys.exit(f"Port {args.site_port} is already in use. Stop the other program or use --site-port 8001.")

    app = subprocess.Popen(command, cwd=ROOT)
    print(f"Website:      {site_url}")
    print(f"Support desk: {app_url}")
    if https:
        print("The browser warns once for each address: the certificate is self-signed.")
    else:
        print("For HTTPS run: python backend/manage.py make-cert")
    print("Press Ctrl+C to stop both.")
    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, args=(site_url,)).start()

    try:
        while app.poll() is None:
            time.sleep(0.5)
        print("The support desk stopped (see the message above). Stopping the website.")
    except KeyboardInterrupt:
        app.terminate()
        try:
            app.wait(timeout=10)
        except subprocess.TimeoutExpired:
            app.kill()
        print("Stopped.")
    finally:
        site.shutdown()


if __name__ == "__main__":
    main()

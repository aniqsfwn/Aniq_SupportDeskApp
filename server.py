"""Starts the support desk: python server.py  (HTTPS when certs/ has a certificate, else HTTP)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CERT, KEY = ROOT / "certs" / "dev-cert.pem", ROOT / "certs" / "dev-key.pem"


def main() -> None:
    port = sys.argv[1] if len(sys.argv) > 1 else "8501"
    command = [sys.executable, "-m", "streamlit", "run", str(ROOT / "frontend" / "app.py"), "--server.port", port]
    if CERT.exists() and KEY.exists():
        command += ["--server.sslCertFile", str(CERT), "--server.sslKeyFile", str(KEY)]
        print(f"Open https://localhost:{port} (the browser warns once: the certificate is self-signed).")
    else:
        print(f"Open http://localhost:{port}. For HTTPS run: python backend/manage.py make-cert")
    try:
        subprocess.run(command, cwd=ROOT, check=False)
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()

"""Pornește serverul și deschide browserul numai după răspunsul health."""

import argparse
import threading
import time
import urllib.error
import urllib.request
import webbrowser

import uvicorn


def open_when_ready(url: str) -> None:
    for _ in range(60):
        try:
            # Conexiune locală directă; nu folosește proxy-urile externe.
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(url + "/health/ready", timeout=1) as response:
                if response.status == 200:
                    webbrowser.open(url)
                    return
        except (urllib.error.URLError, OSError):
            time.sleep(0.25)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if not args.no_browser:
        threading.Thread(target=open_when_ready, args=(f"http://127.0.0.1:{args.port}",), daemon=True).start()
    uvicorn.run("getfit.main:app", host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()

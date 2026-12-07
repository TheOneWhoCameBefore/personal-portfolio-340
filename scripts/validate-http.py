"""Check HTTP delivery, directory URLs and the reviewed course PDF."""
from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def load_review(filename):
    return json.loads((ROOT / "review" / filename).read_text(encoding="utf-8"))


def verify(base, url_path, relative_file):
    with urlopen(base + quote(url_path), timeout=10) as response:
        contents = response.read()
        if response.status != 200 or contents != (SITE / relative_file).read_bytes():
            raise ValueError(f"HTTP response differs from its exported file: {url_path}")
        return contents


def main():
    manifest = load_review("build-manifest.json")
    reviewed = load_review("final-pdf-validation.json")
    handler = partial(SimpleHTTPRequestHandler, directory=str(SITE))
    routes = [page.removesuffix("index.html") for page in manifest["pages"] if page.endswith("index.html")]
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}/"
        try:
            for item in manifest["pages"] + manifest["publicFiles"]:
                verify(base, item, item)
            for route in routes:
                verify(base, route, route + "index.html")
            digest = hashlib.sha256(verify(base, reviewed["pdf"], reviewed["pdf"])).hexdigest()
            if not reviewed["passed"] or digest != reviewed["sha256"]:
                raise ValueError("HTTP download differs from the reviewed course PDF")
        finally:
            server.shutdown()
            thread.join()
    print(f'HTTP verified {len(manifest["pages"])} pages, {len(routes)} directory URLs and {len(manifest["publicFiles"])} public files')
    print(f"Reviewed PDF SHA256 {digest}")


if __name__ == "__main__":
    main()

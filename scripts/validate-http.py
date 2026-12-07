import hashlib, json, threading, urllib.request
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from pathlib import Path
from urllib.parse import quote
root = Path(__file__).resolve().parents[1]
manifest = json.loads((root / 'review/build-manifest.json').read_text())
handler = partial(SimpleHTTPRequestHandler, directory=str(root / 'site'))
server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = 'http://127.0.0.1:' + str(server.server_port) + '/'
for item in manifest['pages'] + manifest['publicFiles']:
    with urllib.request.urlopen(base + quote(item)) as response:
        data = response.read()
        assert response.status == 200 and data == (root / 'site' / item).read_bytes(), item
print('HTTP verified', len(manifest['pages']), 'pages and', len(manifest['publicFiles']), 'public files')
print('PDF SHA256', hashlib.sha256(urllib.request.urlopen(base + quote('output/pdf/Joshua-Svenson-ECEN340-Final-Portfolio.pdf')).read()).hexdigest())
server.shutdown()

"""Link Access helper (Windows, standard library only). Answers ONLY the browser on this PC (127.0.0.1) with the Windows user name and computer name,
signed with the shared key, so the Productivity Tracker can check that the link is opened from the right system. Runs hidden at logon: pythonw link_helper.py
link_helper.ini (same folder):  server=https://your-site   key=xxxx   port=47653"""
import getpass, hmac, json, os, re, socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
here = os.path.dirname(os.path.abspath(__file__)); cfg = {"port": "47653"}
for line in open(os.path.join(here, "link_helper.ini"), encoding="utf-8-sig"):
    if "=" in line and not line.strip().startswith("#"): k, v = line.split("=", 1); cfg[k.strip().lower()] = v.strip()
KEY, PORT, ORIGIN = cfg["key"].encode(), int(cfg["port"]), cfg["server"].rstrip("/")
def who():
    user = (os.environ.get("USERNAME") or getpass.getuser()).replace("/", "\\").split("\\")[-1]
    return re.sub(r"\s+", "", user).upper(), re.sub(r"[^A-Za-z0-9._-]", "", os.environ.get("COMPUTERNAME") or socket.gethostname()).upper()
class H(BaseHTTPRequestHandler):
    def _send(self, code, body=b"", origin=None):
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Cache-Control", "no-store")
        if origin and origin == ORIGIN:
            self.send_header("Access-Control-Allow-Origin", origin); self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS"); self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def _host_ok(self): return (self.headers.get("Host") or "").split(":")[0] in ("127.0.0.1", "localhost")      # blocks DNS-rebinding
    def do_OPTIONS(self): self._send(204 if self._host_ok() else 403, b"", self.headers.get("Origin"))
    def do_GET(self):
        origin = self.headers.get("Origin"); u = urlparse(self.path)
        if not self._host_ok() or u.path != "/proof" or (origin and origin != ORIGIN): return self._send(403)
        n = (parse_qs(u.query).get("n") or [""])[0]
        if not re.fullmatch(r"[A-Za-z0-9._~-]{8,300}", n): return self._send(400)
        user, host = who(); sig = hmac.new(KEY, ("%s|%s|%s" % (user, host, n)).encode(), "sha256").hexdigest()
        self._send(200, json.dumps({"user": user, "host": host, "sig": sig}).encode(), origin)
    def log_message(self, *a): pass
if __name__ == "__main__":
    try: ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
    except OSError: pass          # port already used: another copy of the helper is running

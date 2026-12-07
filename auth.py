#!/usr/bin/env python3
"""One-time Spotify login for the CardputerZero controller (Authorization Code + PKCE).

Run it on the CardputerZero over SSH (or on any PC with Python 3):

    python3 auth.py --client-id <YOUR_CLIENT_ID>

It prints a login URL. Open it in a browser and approve. Then either:
  * the browser lands on http://127.0.0.1:8888/callback and this script
    picks the code up by itself (works on the same machine, or through
    `ssh -L 8888:127.0.0.1:8888 user@cardputer`), or
  * the page fails to load: copy the whole URL from the address bar and
    paste it here.

The refresh token is written to ~/.config/cardify/config.json.
Standard library only.
"""

import argparse
import base64
import hashlib
import http.server
import json
import os
import secrets
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request

AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
SCOPES = [
    "user-read-playback-state",
    "user-modify-playback-state",
    "user-read-currently-playing",
    "playlist-read-private",
    "playlist-read-collaborative",
    "user-library-read",
    "user-library-modify",
]


def default_config_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "cardify", "config.json")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--client-id", help="Client ID from developer.spotify.com/dashboard")
    ap.add_argument("--port", type=int, default=8888)
    ap.add_argument("--out", default=default_config_path(), help="where to write config.json")
    args = ap.parse_args()

    client_id = args.client_id or input("Spotify Client ID: ").strip()
    if not client_id:
        sys.exit("A Client ID is required.")
    redirect = "http://127.0.0.1:%d/callback" % args.port

    verifier = secrets.token_urlsafe(64)[:128]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    url = AUTH_URL + "?" + urllib.parse.urlencode({
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": redirect,
        "code_challenge_method": "S256",
        "code_challenge": challenge,
        "state": state,
        "scope": " ".join(SCOPES),
    })

    result = {}
    done = threading.Event()

    def accept(query):
        q = urllib.parse.parse_qs(query)
        if q.get("state", [None])[0] != state:
            return "State mismatch - please start again."
        if "error" in q:
            result["error"] = q["error"][0]
        elif "code" in q:
            result["code"] = q["code"][0]
        else:
            return "No code in that URL."
        done.set()
        return None

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path != "/callback":
                self.send_error(404)
                return
            problem = accept(parsed.query)
            body = (problem or "Spotify login done. You can close this tab.").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    server = None
    try:
        server = http.server.HTTPServer(("127.0.0.1", args.port), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
    except OSError as e:
        print("(could not listen on port %d: %s - paste mode only)" % (args.port, e))

    print("\n1) In the Spotify app settings the Redirect URI must be exactly:\n   " + redirect)
    print("\n2) Open this URL in a browser and log in:\n\n" + url + "\n")
    print("3) If the browser shows 'can't connect', copy the full address-bar URL\n   and paste it below, then press Enter.\n")
    try:
        import webbrowser

        if os.environ.get("DISPLAY") or sys.platform in ("win32", "darwin"):
            webbrowser.open(url)
    except Exception:
        pass

    def read_paste():
        while not done.is_set():
            try:
                line = input("Paste redirected URL (or wait): ").strip()
            except EOFError:
                return
            if not line:
                continue
            problem = accept(urllib.parse.urlparse(line).query or line)
            if problem:
                print(problem)

    threading.Thread(target=read_paste, daemon=True).start()
    done.wait()
    if server:
        server.shutdown()
    if "error" in result:
        sys.exit("\nSpotify returned an error: " + result["error"])

    form = urllib.parse.urlencode({
        "grant_type": "authorization_code",
        "code": result["code"],
        "redirect_uri": redirect,
        "client_id": client_id,
        "code_verifier": verifier,
    }).encode()
    req = urllib.request.Request(TOKEN_URL, data=form, method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            tok = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit("\nToken exchange failed: %s %s" % (e.code, e.read().decode("utf-8", "replace")))

    cfg = {"client_id": client_id, "refresh_token": tok["refresh_token"]}
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    try:
        os.chmod(args.out, 0o600)
    except OSError:
        pass

    # quick check
    who = "?"
    try:
        req = urllib.request.Request("https://api.spotify.com/v1/me",
                                     headers={"Authorization": "Bearer " + tok["access_token"]})
        with urllib.request.urlopen(req, timeout=10) as r:
            me = json.loads(r.read().decode())
            who = "%s (%s)" % (me.get("display_name") or me.get("id"), me.get("product", "?"))
    except Exception:
        pass
    print("\nLogged in as %s.\nSaved %s\nNow start the app from the launcher, or: cardify" % (who, args.out))


if __name__ == "__main__":
    main()

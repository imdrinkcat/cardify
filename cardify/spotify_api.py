"""Minimal Spotify Web API client (stdlib only).

Uses a refresh token obtained once with auth.py (Authorization Code + PKCE),
so no client secret has to live on the device.
"""

import base64
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.spotify.com/v1"
TOKEN_URL = "https://accounts.spotify.com/api/token"
USER_AGENT = "cardify/1.0"


class SpotifyError(Exception):
    def __init__(self, status, message, reason=None):
        super().__init__("%s: %s" % (status, message))
        self.status = status
        self.message = message
        self.reason = reason or ""


def default_config_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    path = os.path.join(base, "cardify", "config.json")
    old = os.path.join(base, "cpz-spotify", "config.json")  # name used before the Cardify rename
    if not os.path.exists(path) and os.path.exists(old):
        try:
            save_config(path, load_config(old))
        except (OSError, ValueError):
            return old
    return path


def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(path, cfg):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)


def _parse_error(status, raw):
    msg, reason = raw.decode("utf-8", "replace")[:200] or "HTTP %d" % status, None
    try:
        j = json.loads(raw.decode("utf-8"))
        err = j.get("error")
        if isinstance(err, dict):
            msg = err.get("message") or msg
            reason = err.get("reason")
        elif isinstance(err, str):
            msg = j.get("error_description") or err
            reason = err
    except Exception:
        pass
    return SpotifyError(status, msg, reason)


class Spotify:
    def __init__(self, config_path=None, timeout=8):
        self.config_path = config_path or default_config_path()
        self.cfg = load_config(self.config_path)
        if not self.cfg.get("client_id") or not self.cfg.get("refresh_token"):
            raise ValueError("config needs client_id and refresh_token (run auth.py first)")
        self.timeout = timeout
        self._token = None
        self._expires = 0.0
        self._lock = threading.Lock()

    # ---------------------------------------------------------------- auth
    def _refresh(self):
        form = {
            "grant_type": "refresh_token",
            "refresh_token": self.cfg["refresh_token"],
            "client_id": self.cfg["client_id"],
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded", "User-Agent": USER_AGENT}
        if self.cfg.get("client_secret"):
            cred = "%s:%s" % (self.cfg["client_id"], self.cfg["client_secret"])
            headers["Authorization"] = "Basic " + base64.b64encode(cred.encode()).decode()
        req = urllib.request.Request(
            TOKEN_URL, data=urllib.parse.urlencode(form).encode(), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                tok = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            raise _parse_error(e.code, e.read())
        self._token = tok["access_token"]
        self._expires = time.time() + int(tok.get("expires_in", 3600)) - 60
        new_rt = tok.get("refresh_token")
        if new_rt and new_rt != self.cfg["refresh_token"]:
            # PKCE refresh tokens rotate: persist the new one or the next start fails.
            self.cfg["refresh_token"] = new_rt
            save_config(self.config_path, self.cfg)

    def token(self):
        with self._lock:
            if not self._token or time.time() >= self._expires:
                self._refresh()
            return self._token

    # ------------------------------------------------------------- request
    def request(self, method, path, params=None, body=None, _retry=2):
        url = path if path.startswith("http") else API + path
        if params:
            params = {k: v for k, v in params.items() if v is not None}
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        headers = {"Authorization": "Bearer " + self.token(), "User-Agent": USER_AGENT}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        elif method in ("PUT", "POST", "DELETE"):
            data = b""  # Spotify wants Content-Length: 0 on empty PUT/POST
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                raw = r.read()
                if r.status == 204 or not raw:
                    return None
                try:
                    return json.loads(raw.decode("utf-8"))
                except ValueError:
                    return None
        except urllib.error.HTTPError as e:
            raw = e.read()
            if e.code == 401 and _retry:
                with self._lock:
                    self._token = None
                return self.request(method, path, params, body, _retry - 1)
            if e.code == 429 and _retry:
                wait = min(float(e.headers.get("Retry-After", "1") or 1), 5.0)
                time.sleep(wait)
                return self.request(method, path, params, body, _retry - 1)
            raise _parse_error(e.code, raw)

    # ------------------------------------------------------------- player
    def player(self):
        return self.request("GET", "/me/player", {"additional_types": "track,episode"})

    def devices(self):
        r = self.request("GET", "/me/player/devices") or {}
        return r.get("devices", [])

    def play(self, device_id=None, context_uri=None, uris=None, offset_uri=None):
        body = {}
        if context_uri:
            body["context_uri"] = context_uri
        if uris:
            body["uris"] = uris
        if offset_uri:
            body["offset"] = {"uri": offset_uri}
        return self.request("PUT", "/me/player/play", {"device_id": device_id}, body or None)

    def pause(self, device_id=None):
        return self.request("PUT", "/me/player/pause", {"device_id": device_id})

    def next(self):
        return self.request("POST", "/me/player/next")

    def previous(self):
        return self.request("POST", "/me/player/previous")

    def seek(self, ms):
        return self.request("PUT", "/me/player/seek", {"position_ms": max(0, int(ms))})

    def volume(self, pct):
        return self.request("PUT", "/me/player/volume", {"volume_percent": max(0, min(100, int(pct)))})

    def shuffle(self, state):
        return self.request("PUT", "/me/player/shuffle", {"state": "true" if state else "false"})

    def repeat(self, state):
        return self.request("PUT", "/me/player/repeat", {"state": state})

    def transfer(self, device_id, play=True):
        return self.request("PUT", "/me/player", body={"device_ids": [device_id], "play": bool(play)})

    def add_to_queue(self, uri):
        return self.request("POST", "/me/player/queue", {"uri": uri})

    def queue(self):
        """{"currently_playing": item|None, "queue": [items]} (Spotify returns up to ~20)."""
        return self.request("GET", "/me/player/queue") or {}

    # ------------------------------------------------------------ library
    def playlists(self, offset=0, limit=50):
        return self.request("GET", "/me/playlists", {"limit": limit, "offset": offset}) or {}

    def search(self, q, limit=10):
        r = self.request("GET", "/search", {"q": q, "type": "track", "limit": limit}) or {}
        return (r.get("tracks") or {}).get("items", [])

    def is_saved(self, uri):
        try:
            r = self.request("GET", "/me/library/contains", {"uris": uri})
        except SpotifyError as e:
            if e.status not in (400, 404, 410):
                raise
            r = self.request("GET", "/me/tracks/contains", {"ids": uri.split(":")[-1]})
        return bool(r and r[0])

    def set_saved(self, uri, saved):
        method = "PUT" if saved else "DELETE"
        try:
            return self.request(method, "/me/library", {"uris": uri})
        except SpotifyError as e:
            if e.status not in (400, 404, 410):
                raise
            return self.request(method, "/me/tracks", {"ids": uri.split(":")[-1]})

    def fetch_bytes(self, url):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return r.read()

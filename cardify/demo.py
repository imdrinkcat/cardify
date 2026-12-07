"""Offline stand-in for Spotify, for trying the UI without an account."""

import time

from .spotify_api import SpotifyError

_TRACKS = [
    ("夜に駆ける", "YOASOBI", "THE BOOK", 261000, (230, 70, 90)),
    ("Blinding Lights", "The Weeknd", "After Hours", 200000, (200, 40, 40)),
    ("晴天", "周杰伦", "叶惠美", 269000, (60, 140, 220)),
    ("Bohemian Rhapsody", "Queen", "A Night at the Opera (2011 Remaster)", 354000, (120, 80, 170)),
    ("Levitating", "Dua Lipa", "Future Nostalgia", 203000, (40, 170, 160)),
]


def _track(i):
    name, artist, album, dur, color = _TRACKS[i % len(_TRACKS)]
    return {
        "type": "track", "id": "demo%d" % i, "uri": "spotify:track:demo%d" % i, "name": name,
        "duration_ms": dur, "artists": [{"name": artist}],
        "album": {"name": album, "images": [{"url": "demo://%d,%d,%d" % color, "width": 64}]},
    }


class DemoSpotify:
    def __init__(self):
        self.devices_ = [
            {"id": "d1", "name": "Living Room Speaker", "type": "Speaker", "is_active": True,
             "volume_percent": 45, "supports_volume": True},
            {"id": "d2", "name": "MacBook Pro", "type": "Computer", "is_active": False,
             "volume_percent": 80, "supports_volume": True},
            {"id": "d3", "name": "Pixel 9", "type": "Smartphone", "is_active": False,
             "volume_percent": 100, "supports_volume": False},
        ]
        self.i = 0
        self.playing = True
        self.pos = 83000
        self.t = time.monotonic()
        self.shuffle_ = False
        self.repeat_ = "off"
        self.saved = set()

    def _now(self):
        if self.playing:
            self.pos += int((time.monotonic() - self.t) * 1000)
        self.t = time.monotonic()
        if self.pos >= _track(self.i)["duration_ms"]:
            self.i += 1
            self.pos = 0

    def _dev(self):
        return next((d for d in self.devices_ if d["is_active"]), None)

    def player(self):
        self._now()
        dev = self._dev()
        if not dev:
            return None
        return {"device": dev, "is_playing": self.playing, "progress_ms": self.pos,
                "shuffle_state": self.shuffle_, "repeat_state": self.repeat_,
                "currently_playing_type": "track", "item": _track(self.i)}

    def devices(self):
        return list(self.devices_)

    def play(self, device_id=None, context_uri=None, uris=None, offset_uri=None):
        self._now()
        if uris or context_uri:
            self.i += 1
            self.pos = 0
        self.playing = True

    def pause(self, device_id=None):
        self._now()
        self.playing = False

    def next(self):
        self.i += 1
        self.pos = 0

    def previous(self):
        self.i = max(0, self.i - 1)
        self.pos = 0

    def seek(self, ms):
        self._now()
        self.pos = ms

    def volume(self, pct):
        d = self._dev()
        if not d["supports_volume"]:
            raise SpotifyError(403, "Cannot control device volume", "VOLUME_CONTROL_DISALLOW")
        d["volume_percent"] = pct

    def shuffle(self, state):
        self.shuffle_ = state

    def repeat(self, state):
        self.repeat_ = state

    def transfer(self, device_id, play=True):
        for d in self.devices_:
            d["is_active"] = d["id"] == device_id
        self.playing = play

    def add_to_queue(self, uri):
        pass

    def queue(self):
        self._now()
        if not self._dev():
            return {"currently_playing": None, "queue": []}
        return {"currently_playing": _track(self.i),
                "queue": [_track(self.i + k) for k in range(1, 11)]}

    def playlists(self, offset=0, limit=50):
        names = ["Discover Weekly", "Release Radar", "通勤用", "Lo-fi Beats", "Workout Mix",
                 "J-Pop Hits 2026", "Chill Evening", "Focus Flow", "华语经典", "Road Trip"]
        items = [{"name": n, "uri": "spotify:playlist:p%d" % i, "owner": {"display_name": "me"},
                  "items": {"total": 20 + i * 7}} for i, n in enumerate(names)]
        return {"items": items[offset:offset + limit], "total": len(items), "next": None}

    def search(self, q, limit=10):
        return [dict(_track(i), name="%s (%s)" % (_track(i)["name"], q)) for i in range(limit)]

    def is_saved(self, uri):
        return uri in self.saved

    def set_saved(self, uri, saved):
        (self.saved.add if saved else self.saved.discard)(uri)

    def fetch_bytes(self, url):
        import io

        from PIL import Image, ImageDraw

        r, g, b = (int(v) for v in url[7:].split(","))
        img = Image.new("RGB", (64, 64), (r, g, b))
        d = ImageDraw.Draw(img)
        for k in range(0, 64, 8):
            d.line([(0, k), (k, 0)], fill=(min(255, r + 40), min(255, g + 40), min(255, b + 40)))
        buf = io.BytesIO()
        img.save(buf, "PNG")
        return buf.getvalue()

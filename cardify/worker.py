"""Background thread: runs API calls and polls playback state.

The UI thread never blocks on the network. It submits jobs and drains
results in `drain()`, so all UI state is only touched from one thread.
"""

import io
import queue
import threading
import time


class Worker(threading.Thread):
    def __init__(self, sp, art_size=88):
        super().__init__(daemon=True)
        self.sp = sp
        self.jobs = queue.Queue()
        self.results = queue.Queue()
        self.art_size = art_size
        self.art_cache = {}  # url -> PIL image (written here, read by UI)
        self.poll_at = 0.0
        self.interval = 2.0
        self.stopped = False
        self.last_art_url = None

    # called from UI thread ------------------------------------------------
    def submit(self, fn, on_ok=None, on_err=None, repoll=True):
        self.jobs.put((fn, on_ok, on_err, repoll))

    def poll_soon(self, delay=0.0):
        self.poll_at = min(self.poll_at, time.monotonic() + delay)
        self.jobs.put(None)  # wake up

    def drain(self):
        out = []
        while True:
            try:
                out.append(self.results.get_nowait())
            except queue.Empty:
                return out

    def stop(self):
        self.stopped = True
        self.jobs.put(None)

    # worker thread ---------------------------------------------------------
    def run(self):
        while not self.stopped:
            timeout = max(0.0, self.poll_at - time.monotonic())
            try:
                job = self.jobs.get(timeout=timeout)
            except queue.Empty:
                job = None
            if self.stopped:
                return
            if job is not None:
                fn, on_ok, on_err, repoll = job
                try:
                    res = fn()
                    if on_ok:
                        self.results.put(("call", on_ok, res))
                except Exception as e:  # noqa: BLE001
                    if on_err:
                        self.results.put(("call", on_err, e))
                    else:
                        self.results.put(("error", e, None))
                if repoll:
                    self.poll_at = min(self.poll_at, time.monotonic() + 0.35)
                continue
            if time.monotonic() >= self.poll_at:
                self._poll()

    def _poll(self):
        try:
            st = self.sp.player()
            self.results.put(("state", st, time.monotonic()))
            playing = bool(st and st.get("is_playing"))
            self.interval = 1.5 if playing else 4.0
            self._maybe_fetch_art(st)
        except Exception as e:  # noqa: BLE001
            self.results.put(("poll_error", e, None))
            self.interval = 5.0
        self.poll_at = time.monotonic() + self.interval

    def _maybe_fetch_art(self, st):
        url = art_url(st)
        if not url or url in self.art_cache or url == self.last_art_url:
            return
        self.last_art_url = url
        try:
            from PIL import Image

            img = Image.open(io.BytesIO(self.sp.fetch_bytes(url))).convert("RGB")
            img = img.resize((self.art_size, self.art_size), Image.LANCZOS)
            if len(self.art_cache) > 30:
                self.art_cache.clear()
            self.art_cache[url] = img
            self.results.put(("art", url, None))
        except Exception:  # noqa: BLE001
            pass


def art_url(st):
    item = (st or {}).get("item") or {}
    images = (item.get("album") or {}).get("images") or item.get("images") or \
        (item.get("show") or {}).get("images") or []
    if not images:
        return None
    # pick the smallest image that is still >= 64px
    images = sorted(images, key=lambda i: i.get("width") or 0)
    for im in images:
        if (im.get("width") or 0) >= 64:
            return im.get("url")
    return images[-1].get("url")

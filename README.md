<div align="center">

<img src="docs/icon.png" width="88" alt="Cardify icon">

# Cardify

**A pocket Spotify remote for the M5Stack CardputerZero.**

See what's playing, skip, like, browse your queue and playlists, search,
and move playback between devices — all from a 1.9″ screen and a tiny keyboard.

[![License: MIT](https://img.shields.io/badge/license-MIT-1ed760?style=flat-square)](LICENSE)
![Platform](https://img.shields.io/badge/platform-CardputerZero-222?style=flat-square)
![Python](https://img.shields.io/badge/python-3-3776ab?style=flat-square)
![No compile](https://img.shields.io/badge/build-none%20needed-444?style=flat-square)

**English** · [简体中文](README.zh-CN.md) · [Website](https://imdrinkcat.github.io/cardify/)

<br>

<img src="docs/screens/1_player@3x.png" width="640" alt="Cardify now-playing screen">

</div>

---

## Why Cardify

The CardputerZero has no touchscreen and no arrow keys, so most apps make you memorise shortcuts.
Cardify doesn't. **Every action sits on a button drawn right above the key that triggers it.**

<p align="center"><img src="docs/keymap.png" width="720" alt="Buttons on screen line up with number keys 3 to 9"></p>

- **4 – 8** press the five buttons on screen.
- **3 / 9** — the little arrows in the corners — flip between tabs.

The button positions follow the official CardputerZero app template, so they line up with the keys just like the built-in apps.

## Features

| | |
|---|---|
| 🎵 **Now playing** | Album art, scrolling titles (Chinese and Japanese titles display correctly), progress and volume |
| 📜 **Queue** | See what's up next and jump straight to any track |
| 📂 **Playlists** | Start any of your playlists in one press |
| 🔎 **Search** | Type with the real keyboard, play from the result's album, or add it to the queue |
| 🔊 **Devices** | Move playback between your phone, laptop and speakers |
| ♥ **Library & modes** | Like, shuffle, repeat, seek ±10 s |
| 🪶 **Lightweight** | Pure Python drawing straight to the framebuffer — no compiler, no desktop environment |
| 🔐 **No secrets on the device** | PKCE login: only a refresh token is stored, never a client secret |

## Tabs

| Player | Mode | Queue |
|:---:|:---:|:---:|
| <img src="docs/screens/1_player@3x.png" width="260"> | <img src="docs/screens/2_mode@3x.png" width="260"> | <img src="docs/screens/3_queue@3x.png" width="260"> |
| ⏮ ⏯ ⏭ ♥ Queue | Shuffle · Repeat · −10s · +10s · Help | Reload · ▲ · Jump · ▼ · Page |

| Lists | Search | Devices |
|:---:|:---:|:---:|
| <img src="docs/screens/4_lists@3x.png" width="260"> | <img src="docs/screens/6_search_results@3x.png" width="260"> | <img src="docs/screens/7_devices@3x.png" width="260"> |
| Reload · ▲ · Play · ▼ · Page | Edit · ▲ · Play · ▼ · +Queue | Reload · ▲ · Use · ▼ |

## Getting started

> **You'll need** a CardputerZero on Wi-Fi with SSH enabled, and a **Spotify Premium** account
> (Spotify only allows playback control through its API for Premium users).

### 1 · Create a Spotify app (2 minutes)

1. Open the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) and click **Create app**.
2. Set the **Redirect URI** to exactly `http://127.0.0.1:8888/callback` and tick **Web API**.
3. Under **User Management**, add the e-mail of your own Spotify account.
4. Copy the **Client ID**. You won't need the client secret.

### 2 · Install on the CardputerZero

SSH in with a port forward, so the login in step 3 can finish by itself:

```sh
ssh -L 8888:127.0.0.1:8888 <user>@<cardputer-ip>
```

Then on the device:

```sh
git clone https://github.com/imdrinkcat/cardify.git
cd cardify
sudo sh install.sh
```

The installer pulls in Pillow, NumPy and a CJK font, and adds **Cardify** to the launcher.

### 3 · Log in once

```sh
cardify-auth --client-id <your-client-id>
```

Open the link it prints in your computer's browser and approve. Done — launch **Cardify** from the home screen.

**Update later:** `cd ~/cardify && git pull && sudo sh install.sh`

## Keyboard shortcuts

You never *need* these, but they're handy once you know them. The matching on-screen button lights up when you use one.

| Key | Action |
|---|---|
| `Space` | Play / pause |
| `Z` `C` | Previous / next track |
| `F` `X` | Volume up / down (also `Fn` + ↑ ↓) |
| `L` `U` `R` `M` | Like, shuffle, repeat, mute |
| `,` `.` | Seek −10 s / +10 s |
| `Q` `P` `S` `D` | Jump to Queue, Playlists, Search, Devices |
| `H` | Help |
| `Esc` | Back to Player · quit |

## Try it without a device

On any computer with Python 3 and Pillow:

```sh
python3 -m cardify --demo --sim          # a window you can drive with the keyboard
python3 -m cardify --screenshot out/     # render every screen to PNG
```

## Troubleshooting

| Symptom | Fix |
|---|---|
| Red and blue swapped | Change `Exec` in `/usr/share/APPLaunch/applications/cardify.desktop` to `/usr/local/bin/cardify --bgr` |
| Picture rotated | Add `--rotate 90` (or 180 / 270) the same way |
| Keys do nothing | Find the keyboard in `/proc/bus/input/devices` and add `export CPZ_KEYBOARD=/dev/input/eventN` to `/usr/local/bin/cardify` |
| "No active device" | Open Spotify on your phone or laptop once, then **Devices → Reload** |
| "Premium required" / 403 | Check that your account is Premium and listed under *User Management* |
| "Login expired" | Run `cardify-auth` again |
| Anything else | Look at `~/.cache/cardify.log` |

Uninstall with `sudo sh uninstall.sh` (your login is kept).

## How it works

```
cardify/
├── __main__.py     entry point and flags
├── ui.py           tabs, button bar, rendering (Pillow, 320×170)
├── worker.py       background thread: polling, API calls, album art
├── spotify_api.py  tiny Web API client (stdlib urllib, auto token refresh)
├── display.py      /dev/fb0 output (RGB565 / 32-bit, auto-rotate) + Tk simulator
├── keys.py         evdev keyboard reader (handles Fn combos)
└── demo.py         offline fake data
auth.py             one-time PKCE login → ~/.config/cardify/config.json
```

The UI thread never touches the network. Commands are queued to a worker thread and the screen updates right away while the request is sent; playback state is polled every 1.5–4 s.

## License

[MIT](LICENSE) © 2026 Zhongtian Sun

Cardify is an independent project and is not affiliated with, endorsed by or sponsored by Spotify or M5Stack.
Spotify is a trademark of Spotify AB.

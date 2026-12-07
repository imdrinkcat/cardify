#!/bin/sh
# Installs the Spotify controller on a CardputerZero.
# Usage (on the device, from this folder):  sudo ./install.sh
set -e

if [ "$(id -u)" -ne 0 ]; then
    echo "Please run with sudo: sudo ./install.sh"
    exit 1
fi

SRC="$(cd "$(dirname "$0")" && pwd)"
DEST=/opt/cardify
LAUNCHER=/usr/share/APPLaunch
USER_NAME="${SUDO_USER:-$(logname 2>/dev/null || echo pi)}"

echo "==> Checking packages (Pillow, NumPy, CJK font)"
if python3 -c "import PIL, numpy" 2>/dev/null && [ -e /usr/share/fonts/truetype/wqy/wqy-microhei.ttc ]; then
    echo "    already installed"
else
    # Clearing this hook list skips apt's PackageKit notification, which fails with
    # "Unit packagekit.service is masked" on images where PackageKit is disabled.
    NOHOOK="-o APT::Update::Post-Invoke-Success::="
    # shellcheck disable=SC2086
    apt-get $NOHOOK update || echo "    (apt-get update reported a problem; trying the install anyway)"
    # shellcheck disable=SC2086
    if ! apt-get $NOHOOK install -y --no-install-recommends python3 python3-pil python3-numpy fonts-wqy-microhei; then
        echo
        echo "Package install failed. Check the network, then run:"
        echo "    sudo apt-get install python3-pil python3-numpy fonts-wqy-microhei"
        echo "and run this script again."
        exit 1
    fi
fi

if [ -e /opt/cpz-spotify ] || [ -e "$LAUNCHER/applications/spotify.desktop" ]; then
    echo "==> Removing the old cpz-spotify install (your login is kept)"
    rm -rf /opt/cpz-spotify
    rm -f /usr/local/bin/cpz-spotify /usr/local/bin/cpz-spotify-auth
    rm -f "$LAUNCHER/applications/spotify.desktop" "$LAUNCHER/share/images/spotify_100.png"
fi

echo "==> Copying app to $DEST"
rm -rf "$DEST/cardify"
mkdir -p "$DEST"
cp -r "$SRC/cardify" "$DEST/"
cp "$SRC/auth.py" "$DEST/"
find "$DEST" -name '__pycache__' -prune -exec rm -rf {} +

cat > /usr/local/bin/cardify <<'EOF'
#!/bin/sh
# Log to ~/.cache so launcher starts can be debugged.
mkdir -p "$HOME/.cache"
cd /opt/cardify
exec python3 -m cardify "$@" 2>>"$HOME/.cache/cardify.log"
EOF
cat > /usr/local/bin/cardify-auth <<'EOF'
#!/bin/sh
exec python3 /opt/cardify/auth.py "$@"
EOF
chmod 755 /usr/local/bin/cardify /usr/local/bin/cardify-auth

if [ -d "$LAUNCHER" ]; then
    echo "==> Adding launcher entry"
    mkdir -p "$LAUNCHER/applications" "$LAUNCHER/share/images"
    python3 "$SRC/tools/make_icon.py" "$LAUNCHER/share/images/cardify_100.png"
    cp "$SRC/launcher/cardify.desktop" "$LAUNCHER/applications/cardify.desktop"
else
    echo "(APPLaunch not found at $LAUNCHER - skipping launcher entry)"
fi

echo "==> Giving $USER_NAME access to the screen and keyboard"
usermod -aG video,input "$USER_NAME" || true

echo
echo "Done."
CFG="$(getent passwd "$USER_NAME" | cut -d: -f6)/.config/cardify/config.json"
if [ ! -f "$CFG" ]; then
    echo "Next: log in once (as $USER_NAME, not root):"
    echo "    cardify-auth --client-id <YOUR_CLIENT_ID>"
fi
echo "Then open 'Cardify' from the launcher, or run: cardify"

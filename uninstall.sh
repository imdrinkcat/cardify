#!/bin/sh
# Removes the app. Your login (~/.config/cardify) is kept.
set -e
[ "$(id -u)" -eq 0 ] || { echo "Please run with sudo"; exit 1; }
rm -rf /opt/cardify
rm -f /usr/local/bin/cardify /usr/local/bin/cardify-auth
rm -f /usr/share/APPLaunch/applications/cardify.desktop /usr/share/APPLaunch/share/images/cardify_100.png
echo "Removed."

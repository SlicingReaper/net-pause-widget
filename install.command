#!/bin/bash
# NET//PAUSE installer — double-click in Finder (first time: right-click → Open), or run: bash install.command
# Safe to run again: it updates the code and never touches your config.
D="$(cd "$(dirname "$0")" && pwd)"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:$PATH"
NPD="$HOME/Library/Application Support/STUDYTERM/netpause"
pause() { [ -n "$NOPAUSE" ] || read -r -p "Press Enter to close"; }
die() { echo "✗ $*"; pause; exit 1; }
APP="$(ls -d /Applications/*bersicht.app 2>/dev/null | head -1)"
if [ -z "$APP" ]; then
  echo "… Übersicht not found, downloading it"
  curl -fL --retry 2 -o /tmp/uebersicht.zip "https://tracesof.net/uebersicht/releases/Uebersicht-1.6.82.app.zip" \
    && ditto -x -k /tmp/uebersicht.zip /Applications && rm -f /tmp/uebersicht.zip
  APP="$(ls -d /Applications/*bersicht.app 2>/dev/null | head -1)"
  [ -n "$APP" ] && xattr -dr com.apple.quarantine "$APP" 2>/dev/null
fi
[ -n "$APP" ] || die "Übersicht install failed — get it from https://tracesof.net/uebersicht/ and run this again"
[ -d "$HOME/Library/Application Support/Übersicht/widgets" ] || { open -g "$APP"; sleep 5; }
W="$(ls -d "$HOME/Library/Application Support/"*bersicht/widgets 2>/dev/null | head -1)"
[ -n "$W" ] || W="$HOME/Library/Application Support/Übersicht/widgets"; mkdir -p "$W"
python3 -c "import sys; assert sys.version_info >= (3, 8)" 2>/dev/null || die "python3 3.8+ missing — run: xcode-select --install   then run this again"
mkdir -p "$NPD/bin"
cp "$D/netpause.py" "$NPD/bin/" && python3 "$NPD/bin/netpause.py" status >/dev/null && echo "✓ netpause.py → $NPD/bin" || die "netpause.py failed"
cp "$D/netpause.jsx" "$W/" && echo "✓ netpause.jsx → $W" || die "copy failed"
echo "✓ config: $NPD/config.json  (add your own process patterns and launchd agents there)"
open -g "$APP"; sleep 1; osascript -e 'tell application id "tracesOf.Uebersicht" to refresh' 2>/dev/null
echo "== NET//PAUSE installed. Click PAUSE ALL before a match, RESUME after. If clicks fall through: Übersicht menu-bar icon → netpause.jsx → interaction on."
pause

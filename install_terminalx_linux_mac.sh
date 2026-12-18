#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TXDIR="$HOME/TerminalX"
mkdir -p "$TXDIR/tools/exploit" "$TXDIR/tools/osint" "$TXDIR/tools/utility" "$TXDIR/assets" "$TXDIR/plugins" "$TXDIR/browser_extension"

echo "========================================================================"
echo "  TerminalX v3.1 — Hybrid AI Cybersecurity, OSINT & Live Linux PTY"
echo "  Engineer & System Architecture: Rory Prayana (@roryrockinland)"
echo "========================================================================"

echo "[20%] Checking Python 3, Git, ExifTool, FFmpeg & core Linux packages..."
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update -y && sudo apt-get install -y python3 python3-pip git libimage-exiftool-perl ffmpeg aircrack-ng iw tmux xterm nmap whois dnsutils netcat-openbsd curl htop || true
elif command -v brew >/dev/null 2>&1; then
  brew install python git exiftool ffmpeg nmap || true
fi

echo "[45%] Copying TerminalX v3.1 files, tools catalog & assets to $TXDIR..."
[ -f "$SCRIPT_DIR/index.html" ] && cp -f "$SCRIPT_DIR/index.html" "$TXDIR/index.html"
[ -f "$SCRIPT_DIR/terminalx_bridge_server.py" ] && cp -f "$SCRIPT_DIR/terminalx_bridge_server.py" "$TXDIR/terminalx_bridge_server.py"
[ -f "$SCRIPT_DIR/requirements.txt" ] && cp -f "$SCRIPT_DIR/requirements.txt" "$TXDIR/requirements.txt"
[ -d "$SCRIPT_DIR/tools" ] && cp -rf "$SCRIPT_DIR/tools/." "$TXDIR/tools/"
[ -d "$SCRIPT_DIR/assets" ] && cp -rf "$SCRIPT_DIR/assets/." "$TXDIR/assets/"
[ -d "$SCRIPT_DIR/plugins" ] && cp -rf "$SCRIPT_DIR/plugins/." "$TXDIR/plugins/"
[ -d "$SCRIPT_DIR/browser_extension" ] && cp -rf "$SCRIPT_DIR/browser_extension/." "$TXDIR/browser_extension/"

echo "[75%] Installing Python OSINT & bridge dependencies..."
python3 -m pip install --user -r "$TXDIR/requirements.txt" || python3 -m pip install --user pillow exifread geopy phonenumbers requests dnspython yt-dlp mcp || true
chmod +x "$TXDIR/terminalx_bridge_server.py"

echo "[100%] Launching TerminalX v3.1 in the background at http://127.0.0.1:7788/ ..."
nohup python3 "$TXDIR/terminalx_bridge_server.py" --open > "$TXDIR/server.log" 2>&1 &

echo ""
echo "DONE! Open http://127.0.0.1:7788/ in your browser (Default language: English)."
echo "Optional Native Window Mode: python3 $TXDIR/terminalx_bridge_server.py --app"

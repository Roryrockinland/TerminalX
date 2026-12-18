<div align="center">

# TerminalX v3.1

### Hybrid AI Cybersecurity, OSINT & Live Linux PTY Web Workspace

<p>
  <a href="https://github.com/roryrockinland/TerminalX/releases">
  <img src="https://img.shields.io/badge/Version-v3.1.0-00D4FF?style=for-the-badge&logo=linux&logoColor=white" alt="Version v3.1.0" />
  </a>
  <a href="LICENSE">
  <img src="https://img.shields.io/badge/License-MIT-39FF14?style=for-the-badge&logo=open-source-initiative&logoColor=black" alt="MIT License" /></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/Platform-Windows%2011%20(WSL2)%20%7C%20Linux%20%7C%20macOS-18181F?style=for-the-badge" alt="Cross Platform" />
  <img src="https://img.shields.io/badge/Language-EN%20(Default)%20%7C%20ID-FF00E5?style=for-the-badge" alt="EN/ID Switcher" />
</p>

<p>
  <a href="https://github.com/roryrockinland"><img src="https://img.shields.io/badge/Engineer%20%26%20System%20Architecture-Rory%20Prayana%20(@roryrockinland)-111827?style=flat-square&logo=github&logoColor=white" alt="Rory Prayana" /></a>
  <img src="https://img.shields.io/badge/Powered%20by-Gemini%20Hydro-00D4FF?style=flat-square&logo=google-gemini&logoColor=00131A" alt="Powered by Gemini Hydro" />
  <img src="https://img.shields.io/badge/Powered%20by-Gemini%20Neon-FF00E5?style=flat-square&logo=google-gemini&logoColor=white" alt="Powered by Gemini Neon" />
</p>

<br />

<img src="assets/preview.jpg" alt="TerminalX v3.1 Dashboard Preview" width="100%" />

</div>

---

## Overview

**TerminalX v3.1** is a self-contained, local-first Ubuntu GNOME-styled cybersecurity and OSINT workspace served locally at `http://127.0.0.1:7788/`. Built on a pure **Python 3** backend with zero mandatory Node.js, Rust, or Docker bloat, it brings together a **Live Linux PTY (`xterm.js`)**, a **44-tool categorized Arsenal**, a **Smart Auto-Classifier Installer**, **100% silent background execution with real-time SSE progress**, and a **Custom AI Multi-Provider** engine.

---

## Key Features

* **Strict 3-Category Architecture (`tools/registry.json`):** Clean separation between **Exploit Arsenal (`tools/exploit/`)**, **OSINT Hub (`tools/osint/`)**, and **Utility & Plugins (`tools/utility/`)** across dedicated API namespaces (`/exploit/*`, `/osint/*`, `/plugins/*`).
* **Smart Auto-Classifier Installer:** Automatically inspects package names and GitHub URLs via signature catalog + keyword scoring, previews the detected category and destination path, and supports manual override before installing.
* **100% Silent Execution & Real-Time SSE Progress:** Windows launches via `start_terminalx_silent.vbs` (`pythonw.exe`) and runs every subprocess with `CREATE_NO_WINDOW` + `SW_HIDE`. Background jobs stream `0%–100%` progress and logs live over `/jobs/<id>/stream` with instant cancellation.
* **Auto-WSL2 Bootstrap (Windows 11):** Automatically checks WSL2 status and provisions `kali-linux` (with `Ubuntu` fallback) while keeping native Windows Python and OSINT modules immediately usable.
* **Hybrid Multi-Tab Workspace:** Open any tool inside an **Internal Tab (Live PTY / Form UI)** with pop-out support, directly in a **New Browser Tab (`?tool=<id>`)**, or choose **Ask Every Time**.
* **Automatic `root` Context:** Zero Root Vault or admin-login clutter — sessions initialize directly to `root@terminalx:~#` with automatic Linux `root`/`sudo` PTY routing.
* **Custom AI Multi-Provider:** Manage unlimited OpenAI-compatible profiles (`Base URL`, `Model`, `API Key`, `Fetch Models`, `Test Connection`) with built-in presets for **OpenAI, Google Gemini, Anthropic Claude, OpenRouter, DeepSeek, Groq, Mistral, Together AI, ClassAI Router, and Local AI Servers (`127.0.0.1`)**.
* **AI Safety & Normalization Layer:** Includes **Structured Output Schema (`terminalx.finding.v1`)**, **Auto-Redaction Log Pipeline** (`off` / `ai-only` / `strict`), and defensive triage prompt presets per category.
* **Bilingual Switcher (`EN` / `ID`):** Automatically defaults to **English** upon installation, with 1-click live switching between English and Bahasa Indonesia in the Top Bar or via `lang en` / `lang id`.

---

## Built-In Arsenal (44 Tools)

| Category | Directory | API Namespace | Included Tools |
| :--- | :--- | :--- | :--- |
| **Exploit Arsenal (17)** | `tools/exploit/` | `/exploit/*` | `AutoPentestX`, `nmap`, `msfconsole` (Metasploit), `airgeddon`, `aircrack-ng`, `sqlmap`, `nikto`, `gobuster`, `ffuf`, `hydra`, `nuclei`, `john`, `hashcat`, `tshark`, `searchsploit`, `responder`, `impacket` |
| **OSINT Hub (13)** | `tools/osint/` | `/osint/*` | `user-scanner`, `spiderfoot-ng`, `phonehunter`, `geosleuth`, `exiftool`, `subfinder`, `amass`, `sherlock`, `maigret`, `theharvester`, `holehe`, `omniget-mcp`, `mcp-client` |
| **Utility & Plugins (14)** | `tools/utility/` | `/plugins/*` | `pc_monitor`, `http_probe`, `port_check`, `hash_calc`, `ripgrep (rg)`, `fd`, `jq`, `yq`, `ffmpeg`, `yt-dlp`, `htop`, `tmux`, `git`, `curl` |

---

## Complete Installation Guide

### Windows 11 (Recommended — 1-Click Silent Mode + Auto-WSL2)

```powershell
git clone https://github.com/roryrockinland/TerminalX.git
cd TerminalX
.\install_terminalx_windows.bat
```

1. Verifies Python 3.10+ and installs dependencies from `requirements.txt`.
2. Copies TerminalX, `tools/`, `assets/`, `plugins/`, and `browser_extension/` to `%USERPROFILE%\TerminalX`.
3. Detects WSL2 and silently triggers `wsl --install -d kali-linux --no-launch` if WSL2 is not yet installed.
4. Starts the server silently via `start_terminalx_silent.vbs` (`pythonw.exe` — zero CMD/PowerShell pop-ups) and opens `http://127.0.0.1:7788/` in **English**.
5. If WSL2 was enabled for the first time, reboot Windows once and run `%USERPROFILE%\TerminalX\start_terminalx_silent.vbs`.

> **USB Wi-Fi Monitor Mode in WSL2 (for Airgeddon / Aircrack-ng):**
> Install [`usbipd-win`](https://github.com/dorssel/usbipd-win), run `usbipd list`, bind your adapter with `usbipd bind --busid <BUSID>`, and attach it to WSL2 via `usbipd attach --wsl --busid <BUSID>`.

### Linux & macOS (Native Terminal & Live PTY)

```bash
git clone https://github.com/roryrockinland/TerminalX.git
cd TerminalX
chmod +x install_terminalx_linux_mac.sh
./install_terminalx_linux_mac.sh
```

### Manual / Developer Launch (Any OS)

```bash
git clone https://github.com/roryrockinland/TerminalX.git
cd TerminalX
python3 -m pip install -r requirements.txt
python3 terminalx_bridge_server.py --open
```

---

## Quick Commands

| Command | Description |
| :--- | :--- |
| `lang en` / `lang id` | Switch UI language between English (default) and Bahasa Indonesia |
| `install-tool <pkg\|git-url>` | Auto-classify and install a tool silently with live SSE progress |
| `ui <tool>` / `open <tool>` | Launch a tool in your chosen workspace mode (Internal PTY or New Tab) |
| `exploit` | Open the Exploit Arsenal tab inside Tools Center |
| `nmap`, `msfconsole`, `airgeddon` | Run security tools directly from CLI or Live Linux PTY |
| `spiderfoot -s <target>` | Run CORS-free passive OSINT correlation via Python backend |
| `phonehunter <number>` | Run E.164 & carrier prefix OSINT analysis |
| `exiftool <file>` / `geosleuth <photo>` | Inspect/strip EXIF metadata or perform OSINT photo geolocation |

---

## Project Structure

```text
TerminalX/
├── README.md                         # Full GitHub documentation (English)
├── LICENSE                           # MIT License (Rory Prayana / @roryrockinland)
├── requirements.txt                  # Python dependencies
├── index.html                        # Ubuntu GNOME Web UI + Tools Center + Custom AI + xterm.js PTY
├── terminalx_bridge_server.py        # Localhost HTTP + SSE JobManager + WebSocket PTY + Auto-Classifier
├── assets/
│   └── preview.jpg                   # GitHub README preview showcase
├── tools/
│   ├── registry.json                 # Centralized 44-tool catalog
│   ├── exploit/                      # AutoPentestX, Nmap, Metasploit, Airgeddon, SQLmap, etc.
│   ├── osint/                        # user-scanner, SpiderFoot-NG, PhoneHunter, Geo-Sleuth, etc.
│   └── utility/                      # pc_monitor.py & custom Python utilities
├── plugins/                          # Backwards-compatible starter plugins
├── browser_extension/                # Chrome/Edge Manifest V3 companion
├── install_terminalx_windows.bat     # 1-Click Windows Auto-WSL2 + Silent installer
├── start_terminalx_silent.vbs        # Zero-popup Windows pythonw.exe launcher
├── start_terminalx_desktop.bat       # Optional pywebview native window launcher
└── install_terminalx_linux_mac.sh    # 1-Click Linux & macOS installer
```

---

## Credits & Architecture

<div align="center">

| Role | Attribution |
| :--- | :--- |
| **Engineer & System Architecture** | **Rory Prayana** — [@roryrockinland](https://github.com/roryrockinland) |
| **AI Intelligence Engine** | ![Gemini Hydro](https://img.shields.io/badge/Powered%20by-Gemini%20Hydro-00D4FF?style=for-the-badge&logo=google-gemini&logoColor=00131A) &nbsp; ![Gemini Neon](https://img.shields.io/badge/Powered%20by-Gemini%20Neon-FF00E5?style=for-the-badge&logo=google-gemini&logoColor=white) |

</div>

---

## Ethical Use & License

TerminalX v3.1 is built strictly for **authorized penetration testing, defensive hardening, educational labs, and legitimate OSINT research**. Never target systems, networks, or accounts without explicit written authorization.

Released under the **[MIT License](LICENSE)** — Copyright (c) 2026 **Rory Prayana (`@roryrockinland`)**.

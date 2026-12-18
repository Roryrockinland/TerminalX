#!/usr/bin/env python3
"""
TerminalX v3.1.0 — Localhost Server, Silent Background Job Manager, Live Linux PTY & Multi-Provider AI Controller
Engineer & System Architecture: Rory Prayana (@roryrockinland) | Powered by Gemini Hydro & Gemini Neon
- Serves index.html directly at http://127.0.0.1:7788/ so PC & browser UI/fonts are 100% identical.
- Runs real Python & shell commands on the user's PC, controlled directly from the browser.
- Supports dynamic plugin installation & execution (pip packages, .py URLs, Git repos, custom scripts).
- Provides CORS-free native OSINT endpoints (SpiderFoot-NG, PhoneHunter, Breach/MX/SPF/DMARC, ExifTool, Geo-Sleuth, MCP Proxy).
- Optional native desktop window mode (--app via pywebview) or automatic browser launch (--open).
"""

import argparse
import base64
import hashlib
import http.server
import importlib.util
import json
import mimetypes
import os
import platform
import re
import secrets
import shutil
import select
import socket
import struct
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

PORT = 7788
WS_PORT = 7789
HOST = "127.0.0.1"
VERSION = "3.1.0"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PLUGINS_DIR = os.path.join(BASE_DIR, "plugins")
os.makedirs(PLUGINS_DIR, exist_ok=True)


def _hidden_popen_kwargs():
    """Return kwargs to guarantee zero CMD/PowerShell popup windows on Windows."""
    kw = {}
    if platform.system() == "Windows":
        kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0  # SW_HIDE
        kw["startupinfo"] = si
    return kw

BRIDGE_TOKEN = secrets.token_hex(24)

ALLOWED_ORIGIN_PATTERNS = (
    re.compile(r"^https?://(127\.0\.0\.1|localhost)(:\d+)?$", re.I),
)

USER_AGENT = f"TerminalX-OSINT/{VERSION} (+http://127.0.0.1:{PORT})"

RELEASE_MANIFEST = {
    "version": VERSION,
    "build": 202612185,
    "packages": {
        "python3-core": platform.python_version(),
        "exiftool": "12.96",
        "geosleuth-core": "2.6.0",
        "phonehunter": "2.3.0",
        "spiderfoot-ng": "4.3.0",
        "omniget-mcp-bridge": "1.6.0",
        "mcp-client-bridge": "1.3.0",
        "osint-breach-scanner": "2.1.0",
        "plugin-manager": "1.0.0",
        "airgeddon-bridge": "1.1.0",
        "linux-pty-ws": "1.0.0",
        "linux-tools-manager": "1.1.0",
        "smart-classifier": "1.0.0",
        "background-job-manager": "1.0.0",
        "custom-ai-router": "1.0.0",
        "terminalx-bridge": VERSION,
    },
    "releaseNotesId": "TerminalX v3.1.0: Pemisahan Exploit Arsenal / OSINT Hub / Utility (44 tools termasuk AutoPentestX & user-scanner), Smart Auto-Classifier, 100% Silent Background + SSE Progress, Auto-WSL2, Auto-Root, Custom AI Multi-Provider, Auto-Redaction, dan Language Switcher EN/ID.",
    "releaseNotesEn": "TerminalX v3.1.0: Strict Exploit Arsenal / OSINT Hub / Utility separation (44 tools including AutoPentestX & user-scanner), Smart Auto-Classifier, 100% Silent Background + SSE Progress, Auto-WSL2, Auto-Root, Custom AI Multi-Provider, Auto-Redaction, and EN/ID Language Switcher (Auto-English on install).",
}

BUILTIN_PLUGIN_TEMPLATES = {
    "pc_monitor": "#!/usr/bin/env python3\n\"\"\"\nPLUGIN_NAME: pc_monitor\nPLUGIN_DESC: Monitor informasi real-time OS, CPU, Python, Disk & jaringan lokal PC.\nPLUGIN_VERSION: 1.0.0\nPLUGIN_USAGE: plugin run pc_monitor\n\"\"\"\nimport os, platform, shutil, socket, sys\n\nprint(\"=== TERMINALX PC SYSTEM MONITOR ===\")\nprint(f\"OS / Platform : {platform.system()} {platform.release()} ({platform.machine()})\")\nprint(f\"Hostname      : {socket.gethostname()}\")\nprint(f\"Python        : {platform.python_version()} ({sys.executable})\")\nprint(f\"CPU Cores     : {os.cpu_count() or 'Unknown'}\")\nprint(f\"Home Dir      : {os.path.expanduser('~')}\")\ntry:\n    total, used, free = shutil.disk_usage(os.path.expanduser(\"~\"))\n    gb = 1024 ** 3\n    print(f\"Disk Usage    : {used/gb:.1f} GB / {total/gb:.1f} GB (Free: {free/gb:.1f} GB)\")\nexcept Exception as e:\n    print(f\"Disk Usage    : N/A ({e})\")\ntry:\n    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)\n    s.connect((\"8.8.8.8\", 80))\n    print(f\"Local IP      : {s.getsockname()[0]}\")\n    s.close()\nexcept Exception:\n    print(\"Local IP      : 127.0.0.1\")\n",
    "http_probe": "#!/usr/bin/env python3\n\"\"\"\nPLUGIN_NAME: http_probe\nPLUGIN_DESC: Inspeksi cepat HTTP status, server header, redirect & keamanan TLS/HSTS/CSP situs.\nPLUGIN_VERSION: 1.0.0\nPLUGIN_USAGE: plugin run http_probe https://example.com\n\"\"\"\nimport sys, urllib.request, urllib.error\n\ntarget = sys.argv[1] if len(sys.argv) > 1 else \"https://example.com\"\nif not target.startswith((\"http://\", \"https://\")):\n    target = \"https://\" + target\n\nreq = urllib.request.Request(target, headers={\"User-Agent\": \"TerminalX-Plugin/1.0\"})\ntry:\n    with urllib.request.urlopen(req, timeout=10) as r:\n        print(f\"URL      : {r.geturl()}\")\n        print(f\"Status   : {r.status} {r.reason}\")\n        for k, v in r.headers.items():\n            if k.lower() in (\"server\", \"content-type\", \"x-powered-by\", \"strict-transport-security\", \"content-security-policy\", \"x-frame-options\", \"cf-ray\"):\n                print(f\"{k:26s}: {v}\")\nexcept urllib.error.HTTPError as e:\n    print(f\"HTTP Error {e.code}: {e.reason}\")\nexcept Exception as e:\n    print(f\"Probe Failed: {e}\")\n",
    "port_check": "#!/usr/bin/env python3\n\"\"\"\nPLUGIN_NAME: port_check\nPLUGIN_DESC: Cek port TCP umum secara aman (hanya pada host milik sendiri atau berizin).\nPLUGIN_VERSION: 1.0.0\nPLUGIN_USAGE: plugin run port_check 127.0.0.1 80,443,7788\n\"\"\"\nimport socket, sys\n\nhost = sys.argv[1] if len(sys.argv) > 1 else \"127.0.0.1\"\nports_arg = sys.argv[2] if len(sys.argv) > 2 else \"22,80,443,3000,5000,7788,8080\"\nports = [int(p.strip()) for p in ports_arg.split(\",\") if p.strip().isdigit()]\n\nprint(f\"=== TCP Port Check: {host} ===\")\nfor port in ports[:32]:\n    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n    s.settimeout(0.8)\n    res = s.connect_ex((host, port))\n    s.close()\n    status = \"OPEN\" if res == 0 else \"CLOSED\"\n    print(f\"  Port {port:<5d} : {status}\")\n",
    "hash_calc": "#!/usr/bin/env python3\n\"\"\"\nPLUGIN_NAME: hash_calc\nPLUGIN_DESC: Hitung MD5, SHA1, SHA256 dari teks atau file lokal PC.\nPLUGIN_VERSION: 1.0.0\nPLUGIN_USAGE: plugin run hash_calc <teks_atau_path_file>\n\"\"\"\nimport hashlib, os, sys\n\narg = \" \".join(sys.argv[1:]).strip()\nif not arg:\n    print(\"Usage: plugin run hash_calc <teks_atau_path_file>\")\n    sys.exit(0)\n\nif os.path.isfile(arg):\n    with open(arg, \"rb\") as f:\n        data = f.read()\n    print(f\"File   : {arg} ({len(data)} bytes)\")\nelse:\n    data = arg.encode(\"utf-8\")\n    print(f\"Text   : {arg}\")\n\nprint(\"MD5    :\", hashlib.md5(data).hexdigest())\nprint(\"SHA1   :\", hashlib.sha1(data).hexdigest())\nprint(\"SHA256 :\", hashlib.sha256(data).hexdigest())\n"
}


def is_origin_allowed(origin):
    if not origin or origin == "null":
        return True
    for pat in ALLOWED_ORIGIN_PATTERNS:
        if pat.match(origin):
            return True
    return False


def http_get_json(url, timeout=8, headers=None):
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(raw), raw
            except Exception:
                return resp.status, None, raw
    except urllib.error.HTTPError as e:
        raw = ""
        try:
            raw = e.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        parsed = None
        try:
            parsed = json.loads(raw)
        except Exception:
            pass
        return e.code, parsed, raw
    except Exception as e:
        return 0, None, str(e)


def check_installed_packages():
    py_mods = {
        "pillow": "PIL",
        "exifread": "exifread",
        "geopy": "geopy",
        "phonenumbers": "phonenumbers",
        "requests": "requests",
        "dnspython": "dns",
        "spiderfoot": "spiderfoot",
        "yt_dlp": "yt_dlp",
        "mcp": "mcp",
        "pywebview": "webview",
    }
    result = {}
    for label, mod_name in py_mods.items():
        try:
            result[label] = importlib.util.find_spec(mod_name) is not None
        except Exception:
            result[label] = False
    result["exiftool_bin"] = bool(shutil.which("exiftool"))
    result["ffmpeg_bin"] = bool(shutil.which("ffmpeg"))
    result["yt_dlp_bin"] = bool(shutil.which("yt-dlp"))
    result["git_bin"] = bool(shutil.which("git"))
    result["spiderfoot_bin"] = bool(shutil.which("spiderfoot") or shutil.which("sf.py"))
    return result


def safe_plugin_name(name):
    clean = re.sub(r"[^a-zA-Z0-9_-]", "_", str(name or "").strip())
    return clean.strip("_")[:48]


def parse_plugin_metadata(filepath):
    name = os.path.splitext(os.path.basename(filepath))[0]
    meta = {
        "name": name,
        "filename": os.path.basename(filepath),
        "path": filepath,
        "desc": "Custom Python Plugin",
        "version": "1.0.0",
        "usage": f"plugin run {name}",
        "size": os.path.getsize(filepath),
    }
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            head = f.read(1600)
        for key, field in (("PLUGIN_NAME", "name"), ("PLUGIN_DESC", "desc"), ("PLUGIN_VERSION", "version"), ("PLUGIN_USAGE", "usage")):
            m = re.search(rf"^{key}\s*:\s*(.+)$", head, re.M)
            if m:
                meta[field] = m.group(1).strip()
    except Exception:
        pass
    return meta


def list_installed_plugins():
    os.makedirs(PLUGINS_DIR, exist_ok=True)
    items = []
    for entry in sorted(os.listdir(PLUGINS_DIR)):
        full = os.path.join(PLUGINS_DIR, entry)
        if os.path.isfile(full) and entry.endswith(".py"):
            items.append(parse_plugin_metadata(full))
        elif os.path.isdir(full) and not entry.startswith(".") and entry != "__pycache__":
            main_py = os.path.join(full, "main.py")
            init_py = os.path.join(full, "__init__.py")
            items.append({
                "name": entry,
                "filename": entry + "/",
                "path": full,
                "desc": "Folder / Git Plugin Repository",
                "version": "repo",
                "usage": f"plugin run {entry}" if os.path.isfile(main_py) else f"pc-ls {full}",
                "isFolder": True,
                "hasMain": os.path.isfile(main_py) or os.path.isfile(init_py),
            })
    return items


def install_plugin_action(source, custom_name=""):
    src = str(source or "").strip()
    if not src:
        return {"ok": False, "error": "Sumber plugin kosong. Contoh: plugin install http_probe | plugin install requests | plugin install https://.../script.py | plugin install https://github.com/user/repo.git"}

    if src.lower() in BUILTIN_PLUGIN_TEMPLATES:
        pname = safe_plugin_name(custom_name or src.lower())
        dest = os.path.join(PLUGINS_DIR, pname + ".py")
        with open(dest, "w", encoding="utf-8") as f:
            f.write(BUILTIN_PLUGIN_TEMPLATES[src.lower()])
        return {"ok": True, "type": "builtin_plugin", "name": pname, "path": dest, "message": f"Plugin bawaan '{pname}' berhasil dipasang di {dest}"}

    if re.match(r"^https?://.+\.py(\?.*)?$", src, re.I):
        try:
            req = urllib.request.Request(src, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as resp:
                code = resp.read().decode("utf-8", errors="replace")
            url_base = os.path.basename(urllib.parse.urlparse(src).path)
            pname = safe_plugin_name(custom_name or os.path.splitext(url_base)[0] or "remote_plugin")
            dest = os.path.join(PLUGINS_DIR, pname + ".py")
            with open(dest, "w", encoding="utf-8") as f:
                f.write(code)
            return {"ok": True, "type": "url_plugin", "name": pname, "path": dest, "message": f"Plugin '{pname}.py' diunduh & dipasang dari {src}"}
        except Exception as e:
            return {"ok": False, "error": f"Gagal mengunduh plugin URL: {e}"}

    if src.startswith(("https://github.com/", "https://gitlab.com/", "git@")) or src.endswith(".git"):
        git_bin = shutil.which("git")
        if not git_bin:
            return {"ok": False, "error": "git belum terpasang di PC Anda. Install git atau gunakan pip/URL .py."}
        repo_base = os.path.basename(src.rstrip("/")).replace(".git", "")
        pname = safe_plugin_name(custom_name or repo_base)
        dest = os.path.join(PLUGINS_DIR, pname)
        if os.path.exists(dest):
            proc = subprocess.run([git_bin, "-C", dest, "pull"], capture_output=True, text=True, timeout=90)
            return {"ok": proc.returncode == 0, "type": "git_update", "name": pname, "path": dest, "stdout": proc.stdout, "stderr": proc.stderr}
        proc = subprocess.run([git_bin, "clone", "--depth", "1", src, dest], capture_output=True, text=True, timeout=120)
        req_txt = os.path.join(dest, "requirements.txt")
        pip_out = ""
        if proc.returncode == 0 and os.path.isfile(req_txt):
            p2 = subprocess.run([sys.executable, "-m", "pip", "install", "-r", req_txt], capture_output=True, text=True, timeout=180)
            pip_out = (p2.stdout or "") + (p2.stderr or "")
        return {
            "ok": proc.returncode == 0,
            "type": "git_plugin",
            "name": pname,
            "path": dest,
            "stdout": proc.stdout + ("\n" + pip_out if pip_out else ""),
            "stderr": proc.stderr,
            "message": f"Repo plugin '{pname}' berhasil di-clone ke {dest}" if proc.returncode == 0 else "Gagal clone repo",
        }

    pkg_tokens = [t for t in src.split() if re.match(r"^[a-zA-Z0-9._\-\[\]>=<,!~]+$", t)]
    if not pkg_tokens:
        return {"ok": False, "error": "Nama paket pip tidak valid."}
    try:
        proc = subprocess.run([sys.executable, "-m", "pip", "install"] + pkg_tokens, capture_output=True, text=True, timeout=180)
        return {
            "ok": proc.returncode == 0,
            "type": "pip_package",
            "packages": pkg_tokens,
            "stdout": proc.stdout[-4000:],
            "stderr": proc.stderr[-2000:],
            "returncode": proc.returncode,
            "installedMap": check_installed_packages(),
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def run_plugin_action(name, args_list):
    pname = safe_plugin_name(name)
    py_file = os.path.join(PLUGINS_DIR, pname + ".py")
    folder_main = os.path.join(PLUGINS_DIR, pname, "main.py")
    target = py_file if os.path.isfile(py_file) else (folder_main if os.path.isfile(folder_main) else "")
    if not target:
        return {"ok": False, "error": f"Plugin '{pname}' tidak ditemukan di {PLUGINS_DIR}. Cek dengan 'plugin list'."}
    cmd = [sys.executable, target] + [str(a) for a in (args_list or [])]
    try:
        proc = subprocess.run(cmd, cwd=os.path.dirname(target), capture_output=True, text=True, timeout=90)
        return {"ok": proc.returncode == 0, "stdout": proc.stdout, "stderr": proc.stderr, "returncode": proc.returncode, "plugin": pname}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def resolve_doh(domain, rtype):
    urls = [
        f"https://dns.google/resolve?name={urllib.parse.quote(domain)}&type={urllib.parse.quote(rtype)}",
        f"https://cloudflare-dns.com/dns-query?name={urllib.parse.quote(domain)}&type={urllib.parse.quote(rtype)}",
    ]
    for url in urls:
        code, data, _ = http_get_json(url, timeout=5, headers={"Accept": "application/dns-json"})
        if code == 200 and isinstance(data, dict):
            answers = []
            for ans in data.get("Answer") or []:
                val = ans.get("data")
                if val:
                    answers.append(str(val).strip('"'))
            return answers, ("dns.google" if "dns.google" in url else "cloudflare-dns")
    return [], "unavailable"


def inspect_ssl_cert(domain, timeout=5):
    ctx = ssl.create_default_context()
    with socket.create_connection((domain, 443), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=domain) as ssock:
            cert = ssock.getpeercert()
            issuer = dict(x[0] for x in cert.get("issuer", []))
            subject = dict(x[0] for x in cert.get("subject", []))
            sans = [v for k, v in cert.get("subjectAltName", []) if k == "DNS"]
            return {
                "subject_cn": subject.get("commonName", ""),
                "issuer": issuer.get("organizationName") or issuer.get("commonName", ""),
                "not_before": cert.get("notBefore", ""),
                "not_after": cert.get("notAfter", ""),
                "sans": sans[:20],
            }


def inspect_http_headers(domain, timeout=6):
    for scheme in ("https", "http"):
        url = f"{scheme}://{domain}"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                hdrs = {k.lower(): v for k, v in resp.headers.items()}
                return {
                    "url": resp.geturl(),
                    "status": resp.status,
                    "server": hdrs.get("server", ""),
                    "powered_by": hdrs.get("x-powered-by", ""),
                    "hsts": "strict-transport-security" in hdrs,
                    "csp": "content-security-policy" in hdrs,
                    "x_frame": hdrs.get("x-frame-options", ""),
                }
        except urllib.error.HTTPError as e:
            hdrs = {k.lower(): v for k, v in (e.headers.items() if e.headers else [])}
            return {
                "url": url,
                "status": e.code,
                "server": hdrs.get("server", ""),
                "powered_by": hdrs.get("x-powered-by", ""),
                "hsts": "strict-transport-security" in hdrs,
                "csp": "content-security-policy" in hdrs,
                "x_frame": hdrs.get("x-frame-options", ""),
            }
        except Exception:
            continue
    return None


def detect_target_type(target):
    clean = str(target or "").strip()
    if re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", clean):
        return "EMAILADDR"
    if re.match(r"^(?:\d{1,3}\.){3}\d{1,3}$", clean):
        return "IP_ADDRESS"
    if re.match(r"^AS\d+$", clean, re.I):
        return "BGP_AS_NUMBER"
    host = re.sub(r"^https?://", "", clean, flags=re.I).split("/")[0]
    if re.match(r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", host):
        return "INTERNET_NAME"
    return "USERNAME"


def run_native_breach_scan(email):
    email_clean = str(email or "").strip().lower()
    domain = email_clean.split("@", 1)[1] if "@" in email_clean else ""
    breaches = []
    breach_api_status = "UNAVAILABLE"

    code, data, _ = http_get_json(f"https://api.xposedornot.com/v1/check-email/{urllib.parse.quote(email_clean)}", timeout=8)
    if code == 200 and isinstance(data, dict):
        blist = data.get("breaches")
        if isinstance(blist, list) and len(blist) > 0:
            items = blist[0] if isinstance(blist[0], list) else blist
            for name in items:
                breaches.append({"source": str(name), "year": "XposedOrNot Public Breach DB"})
        breach_api_status = f"OK ({len(breaches)} breaches)"
    elif code == 404:
        breach_api_status = "OK (0 breaches - Clean)"
    else:
        breach_api_status = f"API_UNAVAILABLE (HTTP {code})"

    mx_records, _ = resolve_doh(domain, "MX") if domain else ([], "")
    txt_records, _ = resolve_doh(domain, "TXT") if domain else ([], "")
    dmarc_records, _ = resolve_doh(f"_dmarc.{domain}", "TXT") if domain else ([], "")
    spf = [t for t in txt_records if "v=spf1" in t.lower()]
    dmarc = [t for t in dmarc_records if "v=dmarc1" in t.lower()]

    gravatar_info = None
    ehash = hashlib.sha256(email_clean.encode("utf-8")).hexdigest()
    g_code, g_data, _ = http_get_json(f"https://gravatar.com/{ehash}.json", timeout=5)
    if g_code == 200 and isinstance(g_data, dict) and g_data.get("entry"):
        entry = g_data["entry"][0]
        gravatar_info = {
            "displayName": entry.get("displayName", ""),
            "profileUrl": entry.get("profileUrl", f"https://gravatar.com/{ehash}"),
            "thumbnailUrl": entry.get("thumbnailUrl", ""),
        }

    github_accounts = []
    gh_code, gh_data, _ = http_get_json(f"https://api.github.com/search/users?q={urllib.parse.quote(email_clean)}+in:email", timeout=5)
    if gh_code == 200 and isinstance(gh_data, dict):
        for item in (gh_data.get("items") or [])[:5]:
            if item.get("html_url"):
                github_accounts.append(item["html_url"])

    return {
        "email": email_clean,
        "domain": domain,
        "breaches": breaches,
        "breach_api_status": breach_api_status,
        "mx": mx_records[:6],
        "spf": spf[:2],
        "dmarc": dmarc[:2],
        "gravatar": gravatar_info,
        "github_accounts": github_accounts,
        "engine": "Native Python Breach & Footprint Engine (No-CORS)",
    }


def run_native_spiderfoot(target_raw, selected_modules):
    target = re.sub(r"^https?://", "", str(target_raw or "").strip(), flags=re.I).split("/")[0]
    target_type = detect_target_type(target)
    mods = set(selected_modules or ["all"])
    want_all = "all" in mods

    events = []
    module_status = {}

    def add_ev(mod, ev_type, val, src):
        events.append({
            "module": mod,
            "type": ev_type,
            "data": str(val),
            "source": src,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })

    add_ev("sfp_core", target_type, target, "User Input")

    domain = ""
    ip_addr = ""
    if target_type == "INTERNET_NAME":
        domain = target.lower()
    elif target_type == "EMAILADDR":
        domain = target.split("@", 1)[1].lower()
        add_ev("sfp_email_osint", "DOMAIN_NAME", domain, "Email Domain Extraction")
    elif target_type == "IP_ADDRESS":
        ip_addr = target

    if domain and (want_all or "sfp_dnsresolve" in mods):
        dns_hits = 0
        for rtype in ("A", "AAAA", "MX", "NS", "TXT", "CNAME"):
            ans_list, src = resolve_doh(domain, rtype)
            for val in ans_list:
                add_ev("sfp_dnsresolve", f"DNS_{rtype}_RECORD", val, f"{src} (DoH)")
                dns_hits += 1
                if rtype == "A" and not ip_addr and re.match(r"^(?:\d{1,3}\.){3}\d{1,3}$", val):
                    ip_addr = val
        dmarc_ans, dmarc_src = resolve_doh(f"_dmarc.{domain}", "TXT")
        for val in dmarc_ans:
            add_ev("sfp_dnsresolve", "DNS_DMARC_RECORD", val, f"{dmarc_src} (DoH)")
            dns_hits += 1
        if not ip_addr:
            try:
                ip_addr = socket.gethostbyname(domain)
                add_ev("sfp_dnsresolve", "DNS_A_RECORD", ip_addr, "Local OS Resolver")
                dns_hits += 1
            except Exception:
                pass
        module_status["sfp_dnsresolve"] = f"OK ({dns_hits})" if dns_hits else "EMPTY"

    if domain and (want_all or "sfp_ssl" in mods):
        try:
            cert = inspect_ssl_cert(domain, timeout=5)
            add_ev("sfp_ssl", "SSL_CERTIFICATE_ISSUED", f"CN={cert['subject_cn']} | Issuer={cert['issuer']} | Exp={cert['not_after']}", "TLS Handshake (443)")
            for san in cert["sans"][:12]:
                clean_san = san.lstrip("*.")
                if clean_san and clean_san != domain:
                    add_ev("sfp_ssl", "SSL_CERTIFICATE_SAN", clean_san, "TLS SAN")
            module_status["sfp_ssl"] = f"OK ({len(cert['sans'])} SANs)"
        except Exception as e:
            module_status["sfp_ssl"] = f"SKIP ({type(e).__name__})"

    if domain and (want_all or "sfp_headers" in mods):
        hdr = inspect_http_headers(domain, timeout=5)
        if hdr:
            sec_flags = ["HSTS:YES" if hdr["hsts"] else "HSTS:NO", "CSP:YES" if hdr["csp"] else "CSP:NO"]
            if hdr["x_frame"]:
                sec_flags.append(f"XFO:{hdr['x_frame']}")
            srv = hdr["server"] or "Hidden"
            add_ev("sfp_headers", "WEBSERVER_HTTPHEADERS", f"HTTP {hdr['status']} | Server: {srv} | {' | '.join(sec_flags)}", hdr["url"])
            if hdr["powered_by"]:
                add_ev("sfp_headers", "WEBSERVER_TECHNOLOGY", hdr["powered_by"], hdr["url"])
            module_status["sfp_headers"] = f"OK (HTTP {hdr['status']})"
        else:
            module_status["sfp_headers"] = "UNREACHABLE"

    if domain and (want_all or "sfp_crt" in mods):
        subs = set()
        code, crt_data, _ = http_get_json(f"https://crt.sh/?q=%25.{urllib.parse.quote(domain)}&output=json", timeout=9)
        if code == 200 and isinstance(crt_data, list):
            for item in crt_data[:200]:
                for name in str(item.get("name_value", "")).split("\n"):
                    csub = name.strip().lower().lstrip("*.")
                    if csub and csub.endswith("." + domain) and csub != domain and " " not in csub:
                        subs.add(csub)
            src_crt = "crt.sh Transparency Logs"
        else:
            ht_code, _, ht_raw = http_get_json(f"https://api.hackertarget.com/hostsearch/?q={urllib.parse.quote(domain)}", timeout=6)
            src_crt = "hackertarget.com (Fallback)"
            if ht_code == 200 and ht_raw and "error" not in ht_raw.lower() and "API count" not in ht_raw:
                for line in ht_raw.splitlines()[:40]:
                    parts = line.split(",")
                    if parts and parts[0].strip().lower().endswith("." + domain):
                        subs.add(parts[0].strip().lower())
        for s in sorted(subs)[:24]:
            add_ev("sfp_crt", "AFFILIATE_INTERNET_NAME", s, src_crt)
        module_status["sfp_crt"] = f"OK ({len(subs)})" if subs else ("EMPTY" if code == 200 else f"LIMIT ({code})")

    if domain and (want_all or "sfp_rdap" in mods):
        code, rdap, _ = http_get_json(f"https://rdap.org/domain/{urllib.parse.quote(domain)}", timeout=7)
        if code == 200 and isinstance(rdap, dict):
            hits = 0
            if isinstance(rdap.get("status"), list) and rdap["status"]:
                add_ev("sfp_rdap", "DOMAIN_STATUS", ", ".join(rdap["status"]), "rdap.org")
                hits += 1
            for ev in rdap.get("events") or []:
                if ev.get("eventAction") and ev.get("eventDate"):
                    add_ev("sfp_rdap", f"RDAP_{str(ev['eventAction']).upper().replace(' ', '_')}", ev["eventDate"], "rdap.org")
                    hits += 1
            for ent in rdap.get("entities") or []:
                if "registrar" in (ent.get("roles") or []):
                    vcard = ent.get("vcardArray")
                    if isinstance(vcard, list) and len(vcard) > 1 and isinstance(vcard[1], list):
                        for v in vcard[1]:
                            if isinstance(v, list) and len(v) >= 4 and v[0] == "fn":
                                add_ev("sfp_rdap", "DOMAIN_REGISTRAR", v[3], "rdap.org")
                                hits += 1
            module_status["sfp_rdap"] = f"OK ({hits})"
        else:
            module_status["sfp_rdap"] = f"UNAVAILABLE ({code})"

    if ip_addr and (want_all or "sfp_geoip" in mods):
        try:
            rev_host = socket.gethostbyaddr(ip_addr)[0]
            add_ev("sfp_geoip", "REVERSE_DNS_PTR", rev_host, "Local PTR")
        except Exception:
            pass
        code, g, _ = http_get_json(f"https://ipwho.is/{urllib.parse.quote(ip_addr)}", timeout=6)
        if code == 200 and isinstance(g, dict) and g.get("success") is not False:
            conn = g.get("connection") or {}
            asn = conn.get("asn", "")
            org = conn.get("org") or conn.get("isp") or ""
            if asn or org:
                add_ev("sfp_geoip", "BGP_AS_OWNER", f"AS{asn} {org}".strip(), "ipwho.is")
            loc = ", ".join(filter(None, [g.get("city"), g.get("region"), g.get("country")]))
            if loc:
                add_ev("sfp_geoip", "PHYSICAL_COORDINATES", f"{loc} ({g.get('latitude')}, {g.get('longitude')})", "ipwho.is")
            module_status["sfp_geoip"] = "OK (ipwho.is)"
        else:
            code2, g2, _ = http_get_json(f"https://ipapi.co/{urllib.parse.quote(ip_addr)}/json/", timeout=6)
            if code2 == 200 and isinstance(g2, dict) and not g2.get("error"):
                add_ev("sfp_geoip", "BGP_AS_OWNER", f"{g2.get('asn', '')} {g2.get('org', '')}".strip(), "ipapi.co")
                add_ev("sfp_geoip", "PHYSICAL_COORDINATES", f"{g2.get('city', '')}, {g2.get('region', '')}, {g2.get('country_name', '')} ({g2.get('latitude')}, {g2.get('longitude')})", "ipapi.co")
                module_status["sfp_geoip"] = "OK (ipapi.co)"
            else:
                module_status["sfp_geoip"] = f"UNAVAILABLE ({code}/{code2})"

    if target_type == "EMAILADDR" and (want_all or "sfp_email_osint" in mods):
        br = run_native_breach_scan(target)
        for b in br.get("breaches", []):
            add_ev("sfp_email_osint", "EMAILADDR_COMPROMISED", f"{target} [Breach: {b['source']}]", b["year"])
        if br.get("gravatar"):
            add_ev("sfp_email_osint", "SOCIAL_MEDIA", f"Gravatar: {br['gravatar'].get('profileUrl', '')} ({br['gravatar'].get('displayName', '')})", "Gravatar Public API")
        for gh in br.get("github_accounts", []):
            add_ev("sfp_email_osint", "SOCIAL_MEDIA", f"GitHub: {gh}", "GitHub Public Search")
        module_status["sfp_email_osint"] = br.get("breach_api_status", "OK")

    if target_type == "USERNAME" and (want_all or "sfp_social" in mods):
        found_social = 0
        c1, gh, _ = http_get_json(f"https://api.github.com/users/{urllib.parse.quote(target)}", timeout=5)
        if c1 == 200 and isinstance(gh, dict) and gh.get("html_url"):
            add_ev("sfp_social", "SOCIAL_MEDIA", f"GitHub: {gh['html_url']} (Name: {gh.get('name') or '-'}, Repos: {gh.get('public_repos', 0)}, Followers: {gh.get('followers', 0)})", "GitHub API")
            if gh.get("blog"):
                add_ev("sfp_social", "URL_WEB_FRAMEWORK", gh["blog"], "GitHub Profile")
            if gh.get("location"):
                add_ev("sfp_social", "GEOINFO", gh["location"], "GitHub Profile")
            found_social += 1
        c2, gl, _ = http_get_json(f"https://gitlab.com/api/v4/users?username={urllib.parse.quote(target)}", timeout=5)
        if c2 == 200 and isinstance(gl, list) and len(gl) > 0:
            u = gl[0]
            add_ev("sfp_social", "SOCIAL_MEDIA", f"GitLab: {u.get('web_url')} (Name: {u.get('name') or '-'})", "GitLab API")
            found_social += 1
        c3, hn, _ = http_get_json(f"https://hacker-news.firebaseio.com/v0/user/{urllib.parse.quote(target)}.json", timeout=5)
        if c3 == 200 and isinstance(hn, dict) and hn.get("id"):
            add_ev("sfp_social", "SOCIAL_MEDIA", f"HackerNews: https://news.ycombinator.com/user?id={hn['id']} (Karma: {hn.get('karma', 0)})", "HackerNews API")
            found_social += 1
        c4, rd, _ = http_get_json(f"https://www.reddit.com/user/{urllib.parse.quote(target)}/about.json", timeout=5)
        if c4 == 200 and isinstance(rd, dict) and rd.get("data", {}).get("name"):
            rdata = rd["data"]
            add_ev("sfp_social", "SOCIAL_MEDIA", f"Reddit: https://reddit.com/u/{rdata['name']} (Karma: {rdata.get('total_karma', 0)})", "Reddit JSON")
            found_social += 1
        c5, kb, _ = http_get_json(f"https://keybase.io/_/api/1.0/user/lookup.json?usernames={urllib.parse.quote(target)}", timeout=5)
        if c5 == 200 and isinstance(kb, dict) and kb.get("them") and kb["them"][0]:
            add_ev("sfp_social", "SOCIAL_MEDIA", f"Keybase: https://keybase.io/{target}", "Keybase API")
            found_social += 1
        module_status["sfp_social"] = f"OK ({found_social} profiles)"

    return {
        "target": target,
        "targetType": target_type,
        "events": events,
        "moduleStatus": module_status,
        "engine": "TerminalX Native Python OSINT Engine (No-CORS)",
    }


def run_native_phone_lookup(raw_number):
    cleaned = str(raw_number or "").strip()
    try:
        import phonenumbers
        from phonenumbers import carrier, geocoder, timezone

        default_region = "ID" if cleaned.startswith("0") else None
        parsed = phonenumbers.parse(cleaned, default_region)
        is_valid = phonenumbers.is_valid_number(parsed)
        is_possible = phonenumbers.is_possible_number(parsed)
        e164 = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
        intl = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
        nat = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL)
        c_name = carrier.name_for_number(parsed, "en") or ""
        geo_en = geocoder.description_for_number(parsed, "en") or ""
        tzs = list(timezone.time_zones_for_number(parsed) or [])
        iso = phonenumbers.region_code_for_number(parsed) or "INTL"
        ntype_map = {
            0: "Fixed Line (Landline)", 1: "Mobile GSM/LTE", 2: "Fixed Line or Mobile",
            3: "Toll Free", 4: "Premium Rate", 5: "Shared Cost", 6: "VoIP",
            7: "Personal Number", 8: "Pager", 9: "UAN / Enterprise", 10: "Voicemail",
        }
        ntype = ntype_map.get(int(phonenumbers.number_type(parsed)), "Unknown")
        return {
            "available": True,
            "engine": "python-phonenumbers (Google libphonenumber)",
            "valid": bool(is_valid),
            "possible": bool(is_possible),
            "e164": e164,
            "international": intl,
            "national": nat,
            "countryCode": f"+{parsed.country_code}",
            "iso": iso,
            "carrier": c_name,
            "region": geo_en,
            "timezones": tzs,
            "lineType": ntype,
        }
    except ImportError:
        return {"available": False, "engine": "fallback"}
    except Exception as e:
        return {"available": True, "engine": "python-phonenumbers", "valid": False, "error": str(e)}


def run_native_exif(data):
    filepath = data.get("filepath") or ""
    filename = data.get("filename") or (os.path.basename(filepath) if filepath else "target.bin")
    b64 = data.get("base64") or ""

    tmp_created = False
    if filepath and os.path.isfile(os.path.expanduser(filepath)):
        tmp_path = os.path.expanduser(filepath)
    elif b64:
        raw_bytes = base64.b64decode(b64)
        suffix = os.path.splitext(filename)[1] or ".bin"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(raw_bytes)
            tmp_path = tmp.name
        tmp_created = True
    else:
        return {"ok": False, "error": "Missing filepath or base64 payload"}

    tags = {}
    engine = "none"
    exiftool_bin = shutil.which("exiftool")
    try:
        if exiftool_bin:
            proc = subprocess.run([exiftool_bin, "-j", "-n", tmp_path], capture_output=True, text=True, timeout=15)
            if proc.returncode == 0 and proc.stdout.strip():
                arr = json.loads(proc.stdout)
                if isinstance(arr, list) and arr:
                    for k, v in arr[0].items():
                        if k != "SourceFile":
                            tags[str(k)] = str(v)
                    engine = "native-exiftool-cli"
        if not tags:
            try:
                import exifread
                with open(tmp_path, "rb") as fh:
                    etags = exifread.process_file(fh, details=False)
                for k, v in etags.items():
                    tags[str(k)] = str(v)
                if tags:
                    engine = "python-exifread"
            except Exception:
                pass
        if not tags:
            try:
                from PIL import Image, ExifTags
                with Image.open(tmp_path) as im:
                    tags["Image Width"] = str(im.width)
                    tags["Image Height"] = str(im.height)
                    tags["File Type"] = str(im.format or "IMAGE")
                    tags["Color Mode"] = str(im.mode)
                    ex = im.getexif()
                    if ex:
                        for tid, val in ex.items():
                            tname = ExifTags.TAGS.get(tid, str(tid))
                            tags[str(tname)] = str(val)[:200]
                engine = "python-pillow"
            except Exception:
                pass
    finally:
        if tmp_created:
            try:
                os.unlink(tmp_path)
            except Exception:
                pass

    return {"ok": bool(tags), "engine": engine, "tags": tags}


def run_native_geo(data):
    mode = data.get("mode", "reverse")
    if mode == "reverse":
        lat = data.get("lat")
        lon = data.get("lon")
        url = f"https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat={urllib.parse.quote(str(lat))}&lon={urllib.parse.quote(str(lon))}"
        code, res, _ = http_get_json(url, timeout=8)
        return {"ok": code == 200 and isinstance(res, dict), "status": code, "data": res}
    q = data.get("q", "")
    url = f"https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&q={urllib.parse.quote(str(q))}"
    code, res, _ = http_get_json(url, timeout=8)
    return {"ok": code == 200 and isinstance(res, list), "status": code, "data": res}


def run_mcp_proxy(data):
    url = str(data.get("url") or "").strip()
    if not re.match(r"^https?://", url, re.I):
        return 400, {"error": "Invalid MCP endpoint URL"}
    payload = data.get("payload") or {}
    extra_headers = data.get("headers") or {}
    req_headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": USER_AGENT,
    }
    for k, v in extra_headers.items():
        if k.lower() in ("authorization", "mcp-session-id"):
            req_headers[k] = str(v)
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=req_headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            sid = resp.headers.get("Mcp-Session-Id") or resp.headers.get("mcp-session-id") or ""
            ctype = resp.headers.get("Content-Type", "")
            return 200, {"status": resp.status, "contentType": ctype, "sessionId": sid, "body": raw}
    except urllib.error.HTTPError as e:
        raw = ""
        try:
            raw = e.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        return 200, {"status": e.code, "contentType": "text/plain", "sessionId": "", "body": raw or str(e)}
    except Exception as e:
        return 502, {"error": str(e)}


def run_pc_fs_action(data):
    action = data.get("action", "list")
    raw_path = data.get("path") or os.path.expanduser("~")
    target = os.path.abspath(os.path.expanduser(raw_path))
    if action == "list":
        if not os.path.isdir(target):
            return {"ok": False, "error": f"Direktori tidak ditemukan: {target}"}
        entries = []
        try:
            for name in sorted(os.listdir(target))[:250]:
                full = os.path.join(target, name)
                is_dir = os.path.isdir(full)
                size = 0
                if not is_dir:
                    try:
                        size = os.path.getsize(full)
                    except Exception:
                        pass
                entries.append({"name": name, "isDir": is_dir, "size": size})
        except Exception as e:
            return {"ok": False, "error": str(e)}
        return {"ok": True, "path": target, "entries": entries}

    if action == "read_base64":
        if not os.path.isfile(target):
            return {"ok": False, "error": f"File tidak ditemukan: {target}"}
        if os.path.getsize(target) > 15 * 1024 * 1024:
            return {"ok": False, "error": "File terlalu besar (>15MB) untuk dibaca ke browser"}
        with open(target, "rb") as f:
            raw = f.read()
        ctype, _ = mimetypes.guess_type(target)
        return {
            "ok": True,
            "name": os.path.basename(target),
            "directory": os.path.dirname(target),
            "mime": ctype or "application/octet-stream",
            "size": len(raw),
            "lastModified": int(os.path.getmtime(target) * 1000),
            "base64": base64.b64encode(raw).decode("ascii"),
        }

    if action == "read_text":
        if not os.path.isfile(target):
            return {"ok": False, "error": f"File tidak ditemukan: {target}"}
        with open(target, "r", encoding="utf-8", errors="replace") as f:
            txt = f.read(200000)
        return {"ok": True, "path": target, "text": txt}

    return {"ok": False, "error": f"Aksi tidak dikenal: {action}"}



AIRGEDDON_REPO = "https://github.com/v1s1t0r1sh3r3/airgeddon.git"
AIRGEDDON_DIR = os.path.join(PLUGINS_DIR, "airgeddon")


def _detect_wsl_distros():
    if platform.system() != "Windows":
        return []
    wsl_bin = shutil.which("wsl")
    if not wsl_bin:
        return []
    try:
        proc = subprocess.run([wsl_bin, "-l", "-q"], capture_output=True, timeout=5, **_hidden_popen_kwargs())
        raw = proc.stdout.decode("utf-16-le", errors="ignore")
        if not raw.strip():
            raw = proc.stdout.decode("utf-8", errors="ignore")
        distros = [line.strip().replace("\x00", "") for line in raw.splitlines() if line.strip().replace("\x00", "")]
        return distros
    except Exception:
        return []


def _check_airgeddon_deps_linux():
    essential = ["bash", "iw", "ip", "awk", "sed", "grep", "aircrack-ng", "airodump-ng", "aireplay-ng", "airmon-ng"]
    optional = ["tmux", "xterm", "hostapd", "dnsmasq", "reaver", "bully", "wash", "hcxdumptool", "hcxpcapngtool", "hashcat", "crunch", "ettercap", "bettercap", "lighttpd", "isc-dhcp-server", "tshark"]
    return {
        "essential": {cmd: bool(shutil.which(cmd)) for cmd in essential},
        "optional": {cmd: bool(shutil.which(cmd)) for cmd in optional},
    }


def _list_wifi_interfaces():
    sys_name = platform.system()
    if sys_name == "Linux":
        if shutil.which("iw"):
            try:
                proc = subprocess.run(["iw", "dev"], capture_output=True, text=True, timeout=5)
                ifaces = re.findall(r"Interface\s+(\S+)", proc.stdout or "")
                return ifaces
            except Exception:
                pass
        try:
            return [n for n in os.listdir("/sys/class/net") if os.path.isdir(f"/sys/class/net/{n}/wireless")]
        except Exception:
            return []
    if sys_name == "Windows":
        try:
            proc = subprocess.run(["netsh", "wlan", "show", "interfaces"], capture_output=True, text=True, timeout=6, **_hidden_popen_kwargs())
            names = re.findall(r"^\s*Name\s*:\s*(.+)$", proc.stdout or "", re.M)
            return [n.strip() for n in names]
        except Exception:
            return []
    return []


def run_airgeddon_status():
    sys_name = platform.system()
    script_path = os.path.join(AIRGEDDON_DIR, "airgeddon.sh")
    installed = os.path.isfile(script_path)
    wsl_distros = _detect_wsl_distros() if sys_name == "Windows" else []
    deps = _check_airgeddon_deps_linux() if sys_name == "Linux" else {"essential": {}, "optional": {}}
    ifaces = _list_wifi_interfaces()

    if sys_name == "Linux":
        missing_ess = [k for k, v in deps["essential"].items() if not v]
        can_run_native = installed and len(missing_ess) == 0
        compat_note = (
            "Linux Native terdeteksi! Airgeddon dapat dijalankan di jendela terminal interaktif (root/sudo)."
            if can_run_native
            else (
                "Linux Native terdeteksi. Jalankan 'airgeddon install' atau pasang dependensi yang kurang: " + ", ".join(missing_ess)
                if missing_ess
                else "Linux Native terdeteksi. Jalankan 'airgeddon install' untuk mengunduh Airgeddon."
            )
        )
    elif sys_name == "Windows":
        can_run_native = False
        compat_note = (
            f"Windows terdeteksi. Airgeddon adalah script Linux murni. WSL terdeteksi ({', '.join(wsl_distros)}): Anda dapat meng-clone & meluncurkannya ke konsol WSL (tetapi monitor mode Wi-Fi butuh adapter USB Wi-Fi + usbipd-win atau Linux VM). Untuk scan Wi-Fi pasif langsung di browser, gunakan 'airgeddon wifi-scan'."
            if wsl_distros
            else "Windows terdeteksi (tanpa WSL). Airgeddon adalah script Linux murni yang membutuhkan kernel Wi-Fi Linux (nl80211/aircrack-ng) & Monitor Mode. Anda tetap bisa meng-clone repositorinya di sini, memakai 'airgeddon wifi-scan' untuk scan pasif BSSID di Windows, atau menjalankannya via Kali/Ubuntu Linux VM / WSL2 + usbipd-win."
        )
    else:
        can_run_native = False
        compat_note = f"{sys_name} terdeteksi. Airgeddon dirancang khusus untuk Linux (Debian/Ubuntu/Kali/Arch). Jalankan di Linux VM dengan adapter USB Wi-Fi yang mendukung monitor mode."

    return {
        "ok": True,
        "os": f"{sys_name} {platform.release()}",
        "platform": sys_name,
        "installed": installed,
        "installPath": AIRGEDDON_DIR,
        "scriptPath": script_path if installed else "",
        "gitAvailable": bool(shutil.which("git")),
        "wslDistros": wsl_distros,
        "wifiInterfaces": ifaces,
        "dependencies": deps,
        "canRunNative": can_run_native,
        "compatNote": compat_note,
    }


def run_airgeddon_install(install_deps=False):
    git_bin = shutil.which("git")
    if not git_bin:
        return {"ok": False, "error": "git belum terpasang di PC Anda. Install git terlebih dahulu (Windows: winget install Git.Git | Linux: sudo apt install git)."}

    os.makedirs(PLUGINS_DIR, exist_ok=True)
    logs = []
    if os.path.isdir(os.path.join(AIRGEDDON_DIR, ".git")):
        proc = subprocess.run([git_bin, "-C", AIRGEDDON_DIR, "pull"], capture_output=True, text=True, timeout=120)
        logs.append("[git pull]\n" + (proc.stdout or "") + (proc.stderr or ""))
        ok = proc.returncode == 0
    else:
        if os.path.exists(AIRGEDDON_DIR):
            shutil.rmtree(AIRGEDDON_DIR, ignore_errors=True)
        proc = subprocess.run([git_bin, "clone", "--depth", "1", AIRGEDDON_REPO, AIRGEDDON_DIR], capture_output=True, text=True, timeout=180)
        logs.append("[git clone]\n" + (proc.stdout or "") + (proc.stderr or ""))
        ok = proc.returncode == 0

    script_path = os.path.join(AIRGEDDON_DIR, "airgeddon.sh")
    if ok and os.path.isfile(script_path):
        try:
            os.chmod(script_path, 0o755)
        except Exception:
            pass

    if ok and install_deps and platform.system() == "Linux":
        if shutil.which("apt-get"):
            cmd = "apt-get update -y && apt-get install -y aircrack-ng iw tmux xterm hostapd dnsmasq wash reaver bully hcxdumptool hashcat"
            if os.geteuid() != 0 and shutil.which("sudo"):
                cmd = "sudo -n " + cmd
            p2 = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=240)
            logs.append("[apt deps]\n" + (p2.stdout or "")[-2000:] + (p2.stderr or "")[-1000:])

    st = run_airgeddon_status()
    return {
        "ok": ok and os.path.isfile(script_path),
        "message": f"Airgeddon terpasang di {AIRGEDDON_DIR}" if ok else "Gagal mengunduh Airgeddon",
        "log": "\n".join(logs).strip(),
        "status": st,
    }


def run_airgeddon_launch():
    script_path = os.path.join(AIRGEDDON_DIR, "airgeddon.sh")
    if not os.path.isfile(script_path):
        return {"ok": False, "error": "Airgeddon belum terpasang. Jalankan 'airgeddon install' terlebih dahulu."}

    sys_name = platform.system()
    if sys_name == "Linux":
        run_cmd = f'cd "{AIRGEDDON_DIR}" && sudo bash "{script_path}"; echo ""; read -p "Tekan Enter untuk menutup..."'
        terminals = [
            ("gnome-terminal", ["gnome-terminal", "--", "bash", "-c", run_cmd]),
            ("konsole", ["konsole", "-e", "bash", "-c", run_cmd]),
            ("xfce4-terminal", ["xfce4-terminal", "-e", f"bash -c '{run_cmd}'"]),
            ("xterm", ["xterm", "-title", "Airgeddon - TerminalX", "-e", "bash", "-c", run_cmd]),
            ("x-terminal-emulator", ["x-terminal-emulator", "-e", "bash", "-c", run_cmd]),
        ]
        if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
            for tname, cmd_args in terminals:
                if shutil.which(tname):
                    try:
                        subprocess.Popen(cmd_args, start_new_session=True)
                        return {"ok": True, "mode": tname, "message": f"Airgeddon diluncurkan di jendela terminal interaktif ({tname}). Masukkan password sudo di jendela tersebut jika diminta."}
                    except Exception:
                        continue
        if shutil.which("tmux"):
            try:
                subprocess.Popen(["tmux", "new-session", "-d", "-s", "airgeddon", f"cd '{AIRGEDDON_DIR}' && sudo bash '{script_path}'"], start_new_session=True)
                return {"ok": True, "mode": "tmux", "message": "Airgeddon dijalankan pada sesi tmux 'airgeddon'. Buka terminal PC Anda dan jalankan: tmux attach -t airgeddon"}
            except Exception as e:
                return {"ok": False, "error": f"Gagal menjalankan via tmux: {e}"}
        return {
            "ok": False,
            "error": "Tidak ditemukan terminal desktop (DISPLAY/xterm/gnome-terminal) atau tmux. Jalankan manual di terminal Linux Anda: sudo bash " + script_path,
        }

    if sys_name == "Windows":
        distros = _detect_wsl_distros()
        if not distros:
            return {
                "ok": False,
                "error": "Airgeddon tidak dapat berjalan native di Windows karena membutuhkan kernel Wi-Fi Linux (nl80211/aircrack-ng). Pasang WSL2 (wsl --install) + usbipd-win dengan USB Wi-Fi adapter monitor mode, atau jalankan di Kali/Ubuntu Linux VM. Untuk scan Wi-Fi pasif di Windows, gunakan perintah: airgeddon wifi-scan",
            }
        # Convert Windows path to WSL path cleanly inside WSL
        drive = script_path[0].lower()
        rest = script_path[2:].replace("\\", "/")
        wsl_script = f"/mnt/{drive}{rest}"
        wsl_dir = os.path.dirname(wsl_script)
        try:
            subprocess.Popen(
                ["cmd", "/c", "start", "Airgeddon (WSL Linux)", "wsl", "-u", "root", "bash", "-lc", f"cd '{wsl_dir}' && bash '{wsl_script}'; exec bash"],
                creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
            )
            return {
                "ok": True,
                "mode": "wsl",
                "message": f"Airgeddon diluncurkan di jendela WSL ({distros[0]}). Catatan: untuk audit Wi-Fi nyata di WSL2, pastikan adapter USB Wi-Fi sudah di-attach lewat usbipd-win.",
            }
        except Exception as e:
            return {"ok": False, "error": f"Gagal membuka jendela WSL: {e}"}

    return {"ok": False, "error": f"Peluncuran Airgeddon tidak didukung langsung pada OS {sys_name}. Jalankan di Linux."}


def run_passive_wifi_scan():
    sys_name = platform.system()
    networks = []
    raw_out = ""

    if sys_name == "Windows":
        try:
            proc = subprocess.run(["netsh", "wlan", "show", "networks", "mode=bssid"], capture_output=True, text=True, timeout=10, **_hidden_popen_kwargs())
            raw_out = proc.stdout or ""
            cur_ssid = ""
            cur_auth = ""
            cur_enc = ""
            cur_item = None
            for line in raw_out.splitlines():
                m_ssid = re.match(r"^\s*SSID\s+\d+\s*:\s*(.*)$", line)
                if m_ssid:
                    cur_ssid = m_ssid.group(1).strip() or "<Hidden SSID>"
                    cur_auth = ""
                    cur_enc = ""
                    cur_item = None
                    continue
                m_auth = re.match(r"^\s*Authentication\s*:\s*(.*)$", line)
                if m_auth:
                    cur_auth = m_auth.group(1).strip()
                    continue
                m_enc = re.match(r"^\s*Encryption\s*:\s*(.*)$", line)
                if m_enc:
                    cur_enc = m_enc.group(1).strip()
                    continue
                m_bssid = re.match(r"^\s*BSSID\s+\d+\s*:\s*(.*)$", line)
                if m_bssid:
                    cur_item = {
                        "ssid": cur_ssid,
                        "bssid": m_bssid.group(1).strip(),
                        "signal": "",
                        "channel": "",
                        "security": f"{cur_auth} / {cur_enc}".strip(" /"),
                    }
                    networks.append(cur_item)
                    continue
                if cur_item is not None:
                    m_sig = re.match(r"^\s*Signal\s*:\s*(.*)$", line)
                    if m_sig:
                        cur_item["signal"] = m_sig.group(1).strip()
                    m_ch = re.match(r"^\s*Channel\s*:\s*(.*)$", line)
                    if m_ch:
                        cur_item["channel"] = m_ch.group(1).strip()
            return {"ok": True, "platform": "Windows (netsh wlan)", "networks": networks, "raw": raw_out[:3000]}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    if sys_name == "Linux":
        if shutil.which("nmcli"):
            try:
                proc = subprocess.run(["nmcli", "-t", "-f", "SSID,BSSID,CHAN,SIGNAL,SECURITY", "dev", "wifi", "list"], capture_output=True, text=True, timeout=10)
                raw_out = proc.stdout or ""
                for line in raw_out.splitlines():
                    # nmcli escapes colons in BSSID as \:
                    parts = re.split(r"(?<!\\):", line)
                    if len(parts) >= 5:
                        networks.append({
                            "ssid": parts[0] or "<Hidden SSID>",
                            "bssid": parts[1].replace("\\:", ":"),
                            "channel": parts[2],
                            "signal": parts[3] + "%",
                            "security": parts[4] or "OPEN",
                        })
                return {"ok": True, "platform": "Linux (nmcli)", "networks": networks, "raw": raw_out[:3000]}
            except Exception as e:
                return {"ok": False, "error": str(e)}
        if shutil.which("iwlist"):
            try:
                ifaces = _list_wifi_interfaces()
                iface = ifaces[0] if ifaces else "wlan0"
                proc = subprocess.run(["iwlist", iface, "scan"], capture_output=True, text=True, timeout=10)
                raw_out = proc.stdout or ""
                cells = raw_out.split("Cell ")
                for cell in cells[1:]:
                    m_mac = re.search(r"Address:\s*([0-9A-Fa-f:]{17})", cell)
                    m_ess = re.search(r'ESSID:"([^"]*)"', cell)
                    m_ch = re.search(r"Channel:(\d+)", cell)
                    m_sig = re.search(r"Signal level=([^\s]+)", cell)
                    if m_mac:
                        networks.append({
                            "ssid": (m_ess.group(1) if m_ess else "") or "<Hidden SSID>",
                            "bssid": m_mac.group(1),
                            "channel": m_ch.group(1) if m_ch else "-",
                            "signal": m_sig.group(1) if m_sig else "-",
                            "security": "WPA/WPA2" if ("WPA" in cell or "IEEE 802.11i" in cell) else ("WEP/ENC" if "Encryption key:on" in cell else "OPEN"),
                        })
                return {"ok": True, "platform": f"Linux (iwlist {iface})", "networks": networks, "raw": raw_out[:3000]}
            except Exception as e:
                return {"ok": False, "error": str(e)}
        return {"ok": False, "error": "Adapter Wi-Fi atau utilitas nmcli/iwlist tidak tersedia di lingkungan Linux ini."}

    return {"ok": False, "error": f"Passive Wi-Fi scan belum didukung untuk OS {sys_name}."}



# ============================================================================
# LINUX SECURITY TOOLS INSPECTOR & EXECUTOR (NATIVE LINUX / WSL2 / WINDOWS)
# ============================================================================
LINUX_TOOL_LIST = [
    {"id": "nmap", "pkg": "nmap", "desc": "Network discovery, port & service vulnerability scanner"},
    {"id": "msfconsole", "pkg": "metasploit-framework", "desc": "Metasploit Framework interactive exploitation console"},
    {"id": "aircrack-ng", "pkg": "aircrack-ng", "desc": "Wi-Fi WEP/WPA auditing & packet capture suite"},
    {"id": "airgeddon", "pkg": "airgeddon", "desc": "Multi-use Wi-Fi auditing TUI framework (plugins/airgeddon)"},
    {"id": "sqlmap", "pkg": "sqlmap", "desc": "Automated SQL injection detection & database testing"},
    {"id": "nikto", "pkg": "nikto", "desc": "Web server scanner for misconfigurations & outdated software"},
    {"id": "hydra", "pkg": "hydra", "desc": "Network logon authentication testing tool"},
    {"id": "gobuster", "pkg": "gobuster", "desc": "Fast directory, DNS & vhost brute-force enumerator"},
    {"id": "john", "pkg": "john", "desc": "John the Ripper password hash auditing tool"},
    {"id": "hashcat", "pkg": "hashcat", "desc": "GPU-accelerated password recovery & hash auditor"},
    {"id": "tshark", "pkg": "tshark", "desc": "Wireshark CLI network protocol analyzer"},
    {"id": "whois", "pkg": "whois", "desc": "WHOIS domain & IP registration lookup"},
    {"id": "dig", "pkg": "dnsutils", "desc": "DNS lookup utility (A/MX/TXT/NS/AXFR)"},
    {"id": "nc", "pkg": "netcat-openbsd", "desc": "Netcat TCP/UDP networking Swiss Army knife"},
    {"id": "tmux", "pkg": "tmux", "desc": "Terminal multiplexer for multi-pane Linux tools"},
    {"id": "htop", "pkg": "htop", "desc": "Interactive Linux process & resource monitor"},
    {"id": "git", "pkg": "git", "desc": "Git VCS for cloning Linux/OSINT tools"},
    {"id": "curl", "pkg": "curl", "desc": "HTTP/HTTPS command-line transfer tool"},
]


def _has_pywinpty():
    try:
        return importlib.util.find_spec("winpty") is not None
    except Exception:
        return False


def run_linux_tools_status():
    sys_name = platform.system()
    wsl_distros = _detect_wsl_distros() if sys_name == "Windows" else []
    tools_map = {}

    if sys_name in ("Linux", "Darwin"):
        env_mode = "linux-native" if sys_name == "Linux" else "macos-native"
        for item in LINUX_TOOL_LIST:
            tid = item["id"]
            if tid == "airgeddon":
                found = bool(shutil.which("airgeddon") or os.path.isfile(os.path.join(AIRGEDDON_DIR, "airgeddon.sh")))
            else:
                found = bool(shutil.which(tid))
            tools_map[tid] = found
    elif sys_name == "Windows" and wsl_distros:
        env_mode = "windows-wsl"
        # Batch check all tools inside WSL in one fast call
        check_cmds = " ; ".join([f'command -v {it["id"]} >/dev/null 2>&1 && echo "{it["id"]}:1" || echo "{it["id"]}:0"' for it in LINUX_TOOL_LIST])
        try:
            proc = subprocess.run(["wsl", "bash", "-lc", check_cmds], capture_output=True, text=True, timeout=10, **_hidden_popen_kwargs())
            for line in (proc.stdout or "").splitlines():
                if ":" in line:
                    k, v = line.strip().split(":", 1)
                    tools_map[k] = (v.strip() == "1")
        except Exception:
            pass
        # Also allow airgeddon cloned into plugins/airgeddon or native Windows nmap/git/curl
        if os.path.isfile(os.path.join(AIRGEDDON_DIR, "airgeddon.sh")):
            tools_map["airgeddon"] = True
        for win_ok in ("nmap", "git", "curl"):
            if not tools_map.get(win_ok) and shutil.which(win_ok):
                tools_map[win_ok] = True
    else:
        env_mode = "windows-no-wsl"
        for item in LINUX_TOOL_LIST:
            tid = item["id"]
            if tid == "airgeddon":
                tools_map[tid] = os.path.isfile(os.path.join(AIRGEDDON_DIR, "airgeddon.sh"))
            else:
                tools_map[tid] = bool(shutil.which(tid))

    items_out = []
    for item in LINUX_TOOL_LIST:
        items_out.append({
            "id": item["id"],
            "pkg": item["pkg"],
            "desc": item["desc"],
            "installed": bool(tools_map.get(item["id"], False)),
        })

    return {
        "ok": True,
        "os": f"{sys_name} {platform.release()}",
        "platform": sys_name,
        "envMode": env_mode,
        "wslDistros": wsl_distros,
        "pywinpty": _has_pywinpty(),
        "wsPort": CURRENT_WS_PORT,
        "tools": items_out,
        "airgeddonPath": AIRGEDDON_DIR,
    }


def run_nmap_command(args_str):
    clean_args = str(args_str or "").strip()
    sys_name = platform.system()
    # Prefer native nmap if present, otherwise WSL nmap on Windows
    if shutil.which("nmap"):
        cmd = f"nmap {clean_args}".strip()
        try:
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120, **_hidden_popen_kwargs())
            return {"ok": proc.returncode == 0, "engine": f"{sys_name} Native nmap", "stdout": proc.stdout, "stderr": proc.stderr, "returncode": proc.returncode}
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "Nmap scan melewati timeout 120 detik. Jalankan di tab Live Linux PTY untuk scan jangka panjang."}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    if sys_name == "Windows" and _detect_wsl_distros():
        try:
            proc = subprocess.run(["wsl", "bash", "-lc", f"nmap {clean_args}".strip()], capture_output=True, text=True, timeout=120, **_hidden_popen_kwargs())
            return {"ok": proc.returncode == 0, "engine": "Windows WSL Linux nmap", "stdout": proc.stdout, "stderr": proc.stderr, "returncode": proc.returncode}
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": "Nmap di WSL timeout (120s). Gunakan Live Linux PTY untuk scan besar."}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    return {
        "ok": False,
        "error": "nmap belum terpasang di PC/WSL Anda. Buka Live Linux PTY atau ketik 'linux-tools' untuk menginstal nmap (Linux/WSL: sudo apt install -y nmap | Windows: winget install Insecure.Nmap).",
    }


# ============================================================================
# PURE-PYTHON RFC 6455 WEBSOCKET PTY SERVER (ZERO EXTERNAL WS DEPENDENCIES)
# ============================================================================
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
CURRENT_WS_PORT = WS_PORT


def _ws_send_frame(conn, payload_bytes, opcode=0x1):
    try:
        header = bytearray()
        header.append(0x80 | (opcode & 0x0F))
        length = len(payload_bytes)
        if length < 126:
            header.append(length)
        elif length < 65536:
            header.append(126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(127)
            header.extend(struct.pack("!Q", length))
        conn.sendall(bytes(header) + payload_bytes)
        return True
    except Exception:
        return False


def _ws_recv_exact(conn, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = conn.recv(n - len(buf))
        if not chunk:
            return None
        buf.extend(chunk)
    return bytes(buf)


def _ws_read_frame(conn):
    hdr = _ws_recv_exact(conn, 2)
    if not hdr:
        return None, None
    b1, b2 = hdr[0], hdr[1]
    opcode = b1 & 0x0F
    masked = bool(b2 & 0x80)
    length = b2 & 0x7F
    if length == 126:
        ext = _ws_recv_exact(conn, 2)
        if not ext:
            return None, None
        length = struct.unpack("!H", ext)[0]
    elif length == 127:
        ext = _ws_recv_exact(conn, 8)
        if not ext:
            return None, None
        length = struct.unpack("!Q", ext)[0]
    mask_key = _ws_recv_exact(conn, 4) if masked else b""
    if masked and not mask_key:
        return None, None
    payload = _ws_recv_exact(conn, length) if length > 0 else b""
    if payload is None:
        return None, None
    if masked and length > 0:
        payload = bytes(payload[i] ^ mask_key[i % 4] for i in range(length))
    return opcode, payload


class InteractivePtySession:
    """Cross-platform interactive PTY wrapper: Native Unix PTY, Windows ConPTY (pywinpty), WSL Linux PTY, or Pipe fallback."""

    def __init__(self, shell_mode="linux", cols=110, rows=30, init_cmd="", distro=""):
        self.shell_mode = (shell_mode or "linux").lower()
        self.cols = max(40, min(300, int(cols or 110)))
        self.rows = max(12, min(120, int(rows or 30)))
        self.init_cmd = str(init_cmd or "").strip()
        self.distro = str(distro or "").strip()
        self.closed = False
        self.backend = "unknown"
        self.master_fd = None
        self.proc = None
        self.winpty_proc = None

    def start(self):
        sys_name = platform.system()
        if sys_name in ("Linux", "Darwin"):
            self._start_unix_pty()
        elif sys_name == "Windows":
            self._start_windows_pty()
        else:
            self._start_pipe_fallback(["/bin/sh"])

    def _start_unix_pty(self):
        import fcntl
        import pty
        import termios

        master_fd, slave_fd = pty.openpty()
        winsize = struct.pack("HHHH", self.rows, self.cols, 0, 0)
        try:
            fcntl.ioctl(slave_fd, termios.TIOCSWINSZ, winsize)
        except Exception:
            pass

        env = os.environ.copy()
        env["TERM"] = "xterm-256color"
        env["COLORTERM"] = "truecolor"
        env["COLUMNS"] = str(self.cols)
        env["LINES"] = str(self.rows)

        shell_bin = shutil.which("bash") or os.environ.get("SHELL") or "/bin/sh"
        if self.shell_mode in ("linux", "linux-root") and os.geteuid() != 0 and shutil.which("sudo"):
            argv = ["sudo", "-i"]
        else:
            argv = [shell_bin, "-i"]

        cwd = BASE_DIR if os.path.isdir(BASE_DIR) else os.path.expanduser("~")
        self.proc = subprocess.Popen(
            argv,
            stdin=slave_fd,
            stdout=slave_fd,
            stderr=slave_fd,
            cwd=cwd,
            env=env,
            start_new_session=True,
            close_fds=True,
        )
        os.close(slave_fd)
        self.master_fd = master_fd
        self.backend = "unix-pty"

        if self.init_cmd:
            threading.Timer(0.35, lambda: self.write((self.init_cmd + "\n").encode("utf-8"))).start()

    def _start_windows_pty(self):
        wsl_distros = _detect_wsl_distros()
        want_linux = self.shell_mode in ("linux", "linux-root")
        has_winpty = _has_pywinpty()

        if want_linux and wsl_distros:
            wsl_args = ["wsl.exe"]
            if self.distro:
                wsl_args.extend(["-d", self.distro])
            if self.shell_mode in ("linux", "linux-root"):
                wsl_args.extend(["-u", "root"])
            if has_winpty:
                try:
                    import winpty
                    cmd_str = " ".join(wsl_args)
                    self.winpty_proc = winpty.PtyProcess.spawn(cmd_str, dimensions=(self.rows, self.cols))
                    self.backend = "windows-conpty-wsl"
                    if self.init_cmd:
                        threading.Timer(0.6, lambda: self.write((self.init_cmd + "\r").encode("utf-8"))).start()
                    return
                except Exception:
                    pass
            # Fallback without pywinpty: spawn a real Linux PTY inside WSL!
            py_pty_bootstrap = "import os, pty; os.environ['TERM']='xterm-256color'; pty.spawn(['/bin/bash', '-i'])"
            full_cmd = wsl_args + ["--", "python3", "-c", py_pty_bootstrap]
            self._start_pipe_fallback(full_cmd)
            self.backend = "windows-wsl-python-pty"
            if self.init_cmd:
                threading.Timer(0.6, lambda: self.write((self.init_cmd + "\n").encode("utf-8"))).start()
            return

        # Windows PowerShell / CMD (or Linux requested when WSL is not installed)
        ps_bin = shutil.which("powershell.exe") or shutil.which("pwsh.exe") or "cmd.exe"
        if has_winpty:
            try:
                import winpty
                self.winpty_proc = winpty.PtyProcess.spawn(ps_bin, dimensions=(self.rows, self.cols))
                self.backend = "windows-conpty-ps"
                if want_linux and not wsl_distros:
                    msg = (
                        'Write-Host "`n[INFO] WSL2 (Ubuntu/Kali Linux) belum terpasang di Windows ini." -ForegroundColor Yellow; '
                        'Write-Host "Untuk menjalankan Metasploit, Airgeddon, & semua tool Linux asli, jalankan (Admin):" -ForegroundColor Cyan; '
                        'Write-Host "  wsl --install -d kali-linux   (atau: wsl --install -d Ubuntu)`n" -ForegroundColor Green\r'
                    )
                    threading.Timer(0.5, lambda: self.write(msg.encode("utf-8"))).start()
                elif self.init_cmd:
                    threading.Timer(0.5, lambda: self.write((self.init_cmd + "\r").encode("utf-8"))).start()
                return
            except Exception:
                pass

        self._start_pipe_fallback([ps_bin, "-NoLogo"])
        self.backend = "windows-pipe"
        if self.init_cmd:
            threading.Timer(0.5, lambda: self.write((self.init_cmd + "\n").encode("utf-8"))).start()

    def _start_pipe_fallback(self, argv):
        self.proc = subprocess.Popen(
            argv,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=0,
        )
        self.backend = "pipe"

    def read_chunk(self):
        if self.closed:
            return b""
        if self.backend == "unix-pty" and self.master_fd is not None:
            try:
                rlist, _, _ = select.select([self.master_fd], [], [], 0.25)
                if not rlist:
                    return None  # timeout, still alive
                data = os.read(self.master_fd, 4096)
                return data
            except OSError:
                return b""
        if self.winpty_proc is not None:
            try:
                if not self.winpty_proc.isalive():
                    return b""
                data = self.winpty_proc.read(4096)
                return data.encode("utf-8", errors="replace") if isinstance(data, str) else data
            except EOFError:
                return b""
            except Exception:
                time.sleep(0.05)
                return None
        if self.proc is not None and self.proc.stdout is not None:
            try:
                data = self.proc.stdout.read(1024)
                return data
            except Exception:
                return b""
        return b""

    def write(self, data_bytes):
        if self.closed or not data_bytes:
            return
        try:
            if self.backend == "unix-pty" and self.master_fd is not None:
                os.write(self.master_fd, data_bytes)
            elif self.winpty_proc is not None:
                self.winpty_proc.write(data_bytes.decode("utf-8", errors="replace"))
            elif self.proc is not None and self.proc.stdin is not None:
                self.proc.stdin.write(data_bytes)
                self.proc.stdin.flush()
        except Exception:
            pass

    def resize(self, cols, rows):
        self.cols = max(40, min(300, int(cols or self.cols)))
        self.rows = max(12, min(120, int(rows or self.rows)))
        try:
            if self.backend == "unix-pty" and self.master_fd is not None:
                import fcntl, termios
                winsize = struct.pack("HHHH", self.rows, self.cols, 0, 0)
                fcntl.ioctl(self.master_fd, termios.TIOCSWINSZ, winsize)
            elif self.winpty_proc is not None:
                self.winpty_proc.setwinsize(self.rows, self.cols)
        except Exception:
            pass

    def is_alive(self):
        if self.closed:
            return False
        if self.winpty_proc is not None:
            try:
                return bool(self.winpty_proc.isalive())
            except Exception:
                return False
        if self.proc is not None:
            return self.proc.poll() is None
        return False

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            if self.master_fd is not None:
                os.close(self.master_fd)
        except Exception:
            pass
        try:
            if self.winpty_proc is not None and self.winpty_proc.isalive():
                self.winpty_proc.terminate()
        except Exception:
            pass
        try:
            if self.proc is not None and self.proc.poll() is None:
                self.proc.terminate()
        except Exception:
            pass


def _handle_ws_pty_client(conn, addr):
    session = None
    try:
        conn.settimeout(5.0)
        raw_req = b""
        while b"\r\n\r\n" not in raw_req and len(raw_req) < 8192:
            chunk = conn.recv(2048)
            if not chunk:
                return
            raw_req += chunk
        header_text = raw_req.decode("utf-8", errors="replace")
        lines = header_text.split("\r\n")
        if not lines:
            return
        parts = lines[0].split(" ")
        if len(parts) < 2:
            return
        parsed_url = urllib.parse.urlparse(parts[1])
        qs = urllib.parse.parse_qs(parsed_url.query)

        hdrs = {}
        for ln in lines[1:]:
            if ":" in ln:
                k, v = ln.split(":", 1)
                hdrs[k.strip().lower()] = v.strip()

        origin = hdrs.get("origin", "")
        token = (qs.get("token") or [""])[0]
        ws_key = hdrs.get("sec-websocket-key", "")

        if not is_origin_allowed(origin) or token != BRIDGE_TOKEN or not ws_key:
            conn.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            return

        accept_key = base64.b64encode(hashlib.sha1((ws_key + WS_GUID).encode("ascii")).digest()).decode("ascii")
        handshake = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {accept_key}\r\n\r\n"
        )
        conn.sendall(handshake.encode("ascii"))
        conn.settimeout(None)

        shell_mode = (qs.get("shell") or ["linux"])[0]
        cols = int((qs.get("cols") or ["110"])[0])
        rows = int((qs.get("rows") or ["30"])[0])
        init_cmd = (qs.get("cmd") or [""])[0]
        distro = (qs.get("distro") or [""])[0]

        session = InteractivePtySession(shell_mode=shell_mode, cols=cols, rows=rows, init_cmd=init_cmd, distro=distro)
        session.start()

        banner = (
            f"\x1b[1;32m[TerminalX Live PTY v{VERSION}]\x1b[0m "
            f"Backend: \x1b[36m{session.backend}\x1b[0m | Mode: \x1b[33m{shell_mode}\x1b[0m | "
            f"OS: {platform.system()} {platform.release()}\r\n"
        )
        _ws_send_frame(conn, banner.encode("utf-8"), opcode=0x1)

        stop_evt = threading.Event()

        def reader_loop():
            while not stop_evt.is_set() and not session.closed:
                data = session.read_chunk()
                if data is None:
                    if not session.is_alive():
                        break
                    continue
                if data == b"":
                    break
                if not _ws_send_frame(conn, data, opcode=0x1):
                    break
            _ws_send_frame(conn, b"\r\n\x1b[1;33m[PTY Session Ended]\x1b[0m\r\n", opcode=0x1)
            stop_evt.set()
            try:
                conn.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass

        rt = threading.Thread(target=reader_loop, daemon=True)
        rt.start()

        while not stop_evt.is_set():
            opcode, payload = _ws_read_frame(conn)
            if opcode is None or opcode == 0x8:
                break
            if opcode == 0x9:  # ping -> pong
                _ws_send_frame(conn, payload, opcode=0xA)
                continue
            if opcode in (0x1, 0x2) and payload:
                text = payload.decode("utf-8", errors="replace")
                if text.startswith("{") and '"type"' in text:
                    try:
                        msg = json.loads(text)
                        mtype = msg.get("type")
                        if mtype == "input":
                            session.write(str(msg.get("data", "")).encode("utf-8"))
                            continue
                        if mtype == "resize":
                            session.resize(msg.get("cols", 110), msg.get("rows", 30))
                            continue
                    except Exception:
                        pass
                session.write(payload)
    except Exception:
        pass
    finally:
        if session is not None:
            session.close()
        try:
            conn.close()
        except Exception:
            pass


def start_ws_pty_server_background(ws_port):
    global CURRENT_WS_PORT
    CURRENT_WS_PORT = ws_port
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((HOST, ws_port))
    sock.listen(16)

    def accept_loop():
        while True:
            try:
                conn, addr = sock.accept()
                threading.Thread(target=_handle_ws_pty_client, args=(conn, addr), daemon=True).start()
            except OSError:
                break
            except Exception:
                continue

    t = threading.Thread(target=accept_loop, daemon=True)
    t.start()
    return sock



# ============================================================================
# TERMINALX v3.1: SILENT SUBPROCESS, TOOL REGISTRY, AUTO-CLASSIFIER & JOB MANAGER
# ============================================================================
TOOLS_DIR = os.path.join(BASE_DIR, "tools")
REGISTRY_PATH = os.path.join(TOOLS_DIR, "registry.json")
for _cat in ("exploit", "osint", "utility"):
    os.makedirs(os.path.join(TOOLS_DIR, _cat), exist_ok=True)





def load_tools_registry():
    if os.path.isfile(REGISTRY_PATH):
        try:
            with open(REGISTRY_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"version": VERSION, "categories": {}, "tools": []}


def save_tools_registry(reg):
    os.makedirs(TOOLS_DIR, exist_ok=True)
    with open(REGISTRY_PATH, "w", encoding="utf-8") as f:
        json.dump(reg, f, indent=2, ensure_ascii=False)


def _check_tool_installed(item, wsl_distros=None):
    tid = str(item.get("id") or "")
    cat = str(item.get("category") or "utility")
    local_dir = os.path.join(TOOLS_DIR, cat, tid)
    if os.path.isdir(local_dir) or os.path.isfile(os.path.join(TOOLS_DIR, cat, tid + ".py")):
        return True
    if tid == "airgeddon" and os.path.isfile(os.path.join(PLUGINS_DIR, "airgeddon", "airgeddon.sh")):
        return True
    if item.get("installType") == "builtin":
        if tid in ("pc_monitor", "http_probe", "port_check", "hash_calc"):
            return os.path.isfile(os.path.join(PLUGINS_DIR, tid + ".py")) or os.path.isfile(os.path.join(TOOLS_DIR, "utility", tid + ".py"))
        return True
    bin_name = str(item.get("cmd") or tid).split()[0]
    if shutil.which(bin_name):
        return True
    if platform.system() == "Windows" and wsl_distros:
        try:
            p = subprocess.run(
                ["wsl", "bash", "-lc", f"command -v {bin_name} >/dev/null 2>&1 && echo 1 || echo 0"],
                capture_output=True, text=True, timeout=4, **_hidden_popen_kwargs()
            )
            return p.stdout.strip() == "1"
        except Exception:
            pass
    return False


def get_tools_catalog():
    reg = load_tools_registry()
    wsl_distros = _detect_wsl_distros() if platform.system() == "Windows" else []
    tools = reg.get("tools") or []
    grouped = {"exploit": [], "osint": [], "utility": []}
    for it in tools:
        entry = dict(it)
        entry["installed"] = _check_tool_installed(it, wsl_distros)
        cat = entry.get("category", "utility")
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append(entry)
    return {
        "ok": True,
        "version": VERSION,
        "os": f"{platform.system()} {platform.release()}",
        "wslDistros": wsl_distros,
        "categories": reg.get("categories") or {},
        "grouped": grouped,
        "tools": [t for lst in grouped.values() for t in lst],
    }


EXPLOIT_KEYWORDS = (
    "exploit", "payload", "pentest", "injection", "sqlmap", "metasploit", "msf",
    "airgeddon", "aircrack", "wifite", "wifi", "wpa", "evil-twin", "deauth",
    "bruteforce", "brute-force", "hydra", "nikto", "gobuster", "ffuf", "nuclei",
    "nmap", "john", "hashcat", "tshark", "searchsploit", "responder", "impacket", "autopentestx",
    "c2", "shellcode", "privesc", "privilege", "crack", "fuzz"
)
OSINT_KEYWORDS = (
    "osint", "footprint", "sherlock", "maigret", "harvester", "holehe", "amass",
    "subfinder", "spiderfoot", "phonehunter", "geosleuth", "exif", "metadata",
    "breach", "whois", "dork", "geolocat", "social", "recon", "enum", "email", "user-scanner"
)


def classify_tool_source(source):
    src = str(source or "").strip()
    low = src.lower()
    # Extract clean name
    if src.endswith(".git") or "github.com/" in low or "gitlab.com/" in low:
        name = os.path.basename(src.rstrip("/")).replace(".git", "")
        install_type = "git"
    elif re.match(r"^https?://.+\.py(\?.*)?$", src, re.I):
        name = os.path.splitext(os.path.basename(urllib.parse.urlparse(src).path))[0]
        install_type = "url_py"
    else:
        base_pkg = src.split()[0].split("[")[0]
        name = re.sub(r"[^a-zA-Z0-9._-]", "", base_pkg)
        install_type = "pip" if name in ("user-scanner", "sherlock-project", "maigret", "holehe", "requests", "yt-dlp", "pywebview", "pywinpty") else "apt"

    # Layer 1: Registry match
    reg = load_tools_registry()
    for it in (reg.get("tools") or []):
        if it.get("id", "").lower() == name.lower() or it.get("pkg", "").lower() == name.lower():
            return {
                "ok": True,
                "name": it["id"],
                "category": it["category"],
                "sub": it.get("sub", "general"),
                "installType": it.get("installType", install_type),
                "targetDir": f"tools/{it['category']}/{it['id']}",
                "reason": "Cocok dengan Signature Catalog TerminalX",
            }

    # Layer 2: Keyword scoring
    e_score = sum(1 for k in EXPLOIT_KEYWORDS if k in low)
    o_score = sum(1 for k in OSINT_KEYWORDS if k in low)
    if e_score > o_score and e_score > 0:
        cat, reason = "exploit", "Terdeteksi kata kunci keamanan/exploit/audit"
    elif o_score > e_score and o_score > 0:
        cat, reason = "osint", "Terdeteksi kata kunci OSINT/recon/metadata"
    else:
        cat, reason = "utility", "Default kategori utilitas/plugin umum"

    return {
        "ok": True,
        "name": safe_plugin_name(name) or "custom_tool",
        "category": cat,
        "sub": "custom",
        "installType": install_type,
        "targetDir": f"tools/{cat}/{safe_plugin_name(name) or 'custom_tool'}",
        "reason": reason,
    }


class JobManager:
    """In-memory background job runner with unbuffered line capture & SSE progress."""

    def __init__(self):
        self._jobs = {}
        self._lock = threading.Lock()

    def create_job(self, title, category="utility", cmd_list=None, shell_cmd=None, cwd=None, on_done=None):
        jid = "job_" + secrets.token_hex(6)
        job = {
            "id": jid,
            "title": title,
            "category": category,
            "status": "running",
            "progress": 5,
            "stage": "Memulai proses di background...",
            "logs": [],
            "startedAt": time.time(),
            "finishedAt": None,
            "returncode": None,
            "proc": None,
        }
        with self._lock:
            self._jobs[jid] = job

        def _parse_progress(line, cur):
            m = re.search(r"(\d{1,3})%", line)
            if m:
                val = int(m.group(1))
                if 0 <= val <= 100:
                    return max(cur, val)
            low = line.lower()
            if "collecting" in low or "reading package lists" in low:
                return max(cur, 20)
            if "downloading" in low or "get:" in low or "cloning into" in low:
                return max(cur, 45)
            if "unpacking" in low or "installing collected" in low:
                return max(cur, 75)
            if "setting up" in low or "resolving deltas" in low:
                return max(cur, 90)
            if "successfully installed" in low:
                return 100
            return min(95, cur + 1)

        def _runner():
            try:
                kw = _hidden_popen_kwargs()
                if shell_cmd is not None:
                    proc = subprocess.Popen(
                        shell_cmd, shell=True, cwd=cwd or BASE_DIR,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, bufsize=1, **kw
                    )
                else:
                    proc = subprocess.Popen(
                        cmd_list, cwd=cwd or BASE_DIR,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, bufsize=1, **kw
                    )
                job["proc"] = proc
                if proc.stdout:
                    for raw_line in proc.stdout:
                        line = raw_line.rstrip("\r\n")
                        if line:
                            with self._lock:
                                job["logs"].append(line)
                                if len(job["logs"]) > 500:
                                    job["logs"] = job["logs"][-500:]
                                job["progress"] = _parse_progress(line, job["progress"])
                                job["stage"] = line[:120]
                proc.wait()
                rc = proc.returncode
                with self._lock:
                    job["returncode"] = rc
                    if job["status"] != "cancelled":
                        job["status"] = "done" if rc == 0 else "error"
                        job["progress"] = 100 if rc == 0 else job["progress"]
                        job["stage"] = "Selesai" if rc == 0 else f"Gagal (exit {rc})"
                    job["finishedAt"] = time.time()
                if on_done and rc == 0:
                    try:
                        on_done()
                    except Exception:
                        pass
            except Exception as e:
                with self._lock:
                    job["status"] = "error"
                    job["stage"] = str(e)
                    job["logs"].append(f"[ERROR] {e}")
                    job["finishedAt"] = time.time()

        threading.Thread(target=_runner, daemon=True).start()
        return self.get_job(jid)

    def get_job(self, jid):
        with self._lock:
            j = self._jobs.get(jid)
            if not j:
                return None
            return {
                "id": j["id"],
                "title": j["title"],
                "category": j["category"],
                "status": j["status"],
                "progress": j["progress"],
                "stage": j["stage"],
                "logs": list(j["logs"][-120:]),
                "startedAt": j["startedAt"],
                "finishedAt": j["finishedAt"],
                "returncode": j["returncode"],
            }

    def list_jobs(self):
        with self._lock:
            ids = list(reversed(list(self._jobs.keys())))[:20]
        return [self.get_job(i) for i in ids if i in self._jobs]

    def cancel_job(self, jid):
        with self._lock:
            j = self._jobs.get(jid)
            if not j:
                return False
            j["status"] = "cancelled"
            j["stage"] = "Dibatalkan oleh user"
            p = j.get("proc")
        if p and p.poll() is None:
            try:
                p.terminate()
            except Exception:
                pass
        return True


JOB_MANAGER = JobManager()


def start_tool_install_job(source, category=None, custom_name=""):
    cls = classify_tool_source(source)
    cat = category if category in ("exploit", "osint", "utility") else cls["category"]
    name = safe_plugin_name(custom_name or cls["name"]) or "custom_tool"
    target_dir = os.path.join(TOOLS_DIR, cat, name)
    os.makedirs(os.path.join(TOOLS_DIR, cat), exist_ok=True)
    itype = cls["installType"]

    def _register():
        reg = load_tools_registry()
        tools = reg.get("tools") or []
        if not any(t.get("id") == name for t in tools):
            tools.append({
                "id": name,
                "name": name,
                "category": cat,
                "sub": cls.get("sub", "custom"),
                "pkg": source,
                "installType": itype,
                "uiMode": "interactive" if cat == "exploit" else "batch",
                "cmd": f"bash tools/{cat}/{name}/{name}.sh" if itype == "git" else name,
                "desc": f"Tool terinstal dari {source}",
            })
            reg["tools"] = tools
            save_tools_registry(reg)

    if source.startswith(("https://github.com/", "https://gitlab.com/")) or source.endswith(".git"):
        git_bin = shutil.which("git")
        if not git_bin:
            return {"ok": False, "error": "Git is not installed on your machine."}
        if os.path.isdir(os.path.join(target_dir, ".git")):
            cmd_list = [git_bin, "-C", target_dir, "pull", "--progress"]
        else:
            cmd_list = [git_bin, "clone", "--depth", "1", "--progress", source, target_dir]

        def _post_git():
            req_txt = os.path.join(target_dir, "requirements.txt")
            if os.path.isfile(req_txt):
                try:
                    subprocess.run([sys.executable, "-m", "pip", "install", "-r", req_txt], capture_output=True, text=True, timeout=180, **_hidden_popen_kwargs())
                except Exception:
                    pass
            _register()

        job = JOB_MANAGER.create_job(f"Install {name} ({cat})", category=cat, cmd_list=cmd_list, on_done=_post_git)
        return {"ok": True, "job": job, "category": cat, "name": name}

    if itype == "pip":
        cmd_list = [sys.executable, "-m", "pip", "install", "--progress-bar", "off", source]
        job = JOB_MANAGER.create_job(f"pip install {source}", category=cat, cmd_list=cmd_list, on_done=_register)
        return {"ok": True, "job": job, "category": cat, "name": name}

    if name == "msfconsole" or source == "metasploit-framework":
        sh = "if command -v apt-get >/dev/null 2>&1 && apt-cache show metasploit-framework >/dev/null 2>&1; then apt-get update -y && apt-get install -y metasploit-framework; else curl -fsSL https://raw.githubusercontent.com/rapid7/metasploit-omnibus/master/config/templates/metasploit-framework-wrappers/msfupdate.erb > /tmp/msfinstall && chmod 755 /tmp/msfinstall && /tmp/msfinstall; fi"
        if platform.system() == "Windows":
            cmd_list = ["wsl", "-u", "root", "bash", "-lc", sh]
            job = JOB_MANAGER.create_job("Install Metasploit (WSL)", category="exploit", cmd_list=cmd_list, on_done=_register)
        else:
            job = JOB_MANAGER.create_job("Install Metasploit", category="exploit", shell_cmd=sh, on_done=_register)
        return {"ok": True, "job": job, "category": "exploit", "name": "msfconsole"}

    # Default Linux/WSL apt-get silent install
    if platform.system() == "Windows":
        if not _detect_wsl_distros():
            return {"ok": False, "error": "WSL2 belum terpasang. Aktifkan WSL2 terlebih dahulu di Tools Center."}
        cmd_list = ["wsl", "-u", "root", "bash", "-lc", f"DEBIAN_FRONTEND=noninteractive apt-get update -y && apt-get install -y {name}"]
        job = JOB_MANAGER.create_job(f"apt install {name} (WSL)", category=cat, cmd_list=cmd_list, on_done=_register)
    else:
        prefix = "" if os.geteuid() == 0 else "sudo -n "
        job = JOB_MANAGER.create_job(f"apt install {name}", category=cat, shell_cmd=f"{prefix}DEBIAN_FRONTEND=noninteractive apt-get update -y && {prefix}apt-get install -y {name}", on_done=_register)
    return {"ok": True, "job": job, "category": cat, "name": name}



def redact_sensitive_log(text, mode="ai-only"):
    if mode == "off" or not text:
        return text or ""
    out = re.sub(r"sk-[a-zA-Z0-9_-]{12,}", "[REDACTED_KEY]", str(text))
    out = re.sub(r"Bearer\s+[A-Za-z0-9._-]+", "Bearer [REDACTED_TOKEN]", out, flags=re.I)
    out = re.sub(r"([A-Za-z]:\\Users\\|/home/)[^\s\"'/]+", r"\1[REDACTED_USER]", out)
    if mode == "strict":
        out = re.sub(r"\b(?:10|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b", "[REDACTED_PRIVATE_IP]", out)
    return out

def run_custom_ai_proxy(data):
    """Proxy OpenAI-compatible chat/models requests from localhost to avoid CORS."""
    base_url = str(data.get("baseUrl") or "").rstrip("/")
    api_key = str(data.get("apiKey") or "").strip()
    action = str(data.get("action") or "chat").lower()
    if not re.match(r"^https?://", base_url, re.I):
        return 400, {"ok": False, "error": "Base URL harus diawali http:// atau https://"}

    headers = {"User-Agent": USER_AGENT, "Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    if action == "models":
        url = base_url + ("/models" if base_url.endswith("/v1") else "/v1/models") if "/v1" not in base_url else base_url + "/models"
        code, parsed, raw = http_get_json(url, timeout=10, headers=headers)
        models = []
        if isinstance(parsed, dict) and isinstance(parsed.get("data"), list):
            models = [str(m.get("id")) for m in parsed["data"] if isinstance(m, dict) and m.get("id")]
        return 200, {"ok": code == 200, "status": code, "models": models, "error": "" if code == 200 else raw[:300]}

    # Chat completions with automatic log redaction
    redact_mode = str(data.get("redactMode") or "ai-only").lower()
    raw_msgs = data.get("messages") or [{"role": "user", "content": str(data.get("prompt") or "Hello")}]
    clean_msgs = []
    for m in raw_msgs:
        if isinstance(m, dict):
            clean_msgs.append({
                "role": str(m.get("role") or "user"),
                "content": redact_sensitive_log(m.get("content", ""), redact_mode),
            })
    url = base_url + "/chat/completions" if base_url.endswith(("/v1", "/openai/v1", "/api/v1")) else base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": str(data.get("model") or "gpt-4o-mini"),
        "messages": clean_msgs or [{"role": "user", "content": "Hello"}],
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            j = json.loads(raw)
            content = j.get("choices", [{}])[0].get("message", {}).get("content", "")
            return 200, {"ok": True, "reply": content, "raw": j}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace") if e.fp else str(e)
        return 200, {"ok": False, "error": f"HTTP {e.code}: {raw[:300]}"}
    except Exception as e:
        return 200, {"ok": False, "error": str(e)}

class TerminalXHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _cors(self):
        origin = self.headers.get("Origin")
        if origin and is_origin_allowed(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        elif not origin:
            self.send_header("Access-Control-Allow-Origin", f"http://{HOST}:{PORT}")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-TerminalX-Token")

    def _require_allowed_origin(self):
        origin = self.headers.get("Origin")
        if origin and not is_origin_allowed(origin):
            self._json(403, {"error": "Origin blocked by TerminalX Localhost security policy"})
            return False
        return True

    def _require_token(self):
        if not self._require_allowed_origin():
            return False
        tok = self.headers.get("X-TerminalX-Token", "")
        if tok != BRIDGE_TOKEN:
            self._json(401, {"error": "Invalid or missing X-TerminalX-Token"})
            return False
        return True

    def do_OPTIONS(self):
        if not self._require_allowed_origin():
            return
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _serve_file(self, filepath, inject_token=False):
        if not os.path.isfile(filepath):
            self._json(404, {"error": "index.html not found next to terminalx_bridge_server.py"})
            return
        ctype, _ = mimetypes.guess_type(filepath)
        ctype = ctype or "application/octet-stream"
        with open(filepath, "rb") as f:
            content = f.read()
        if inject_token and filepath.lower().endswith(".html"):
            marker = b"<head>"
            token_script = (
                f'<head><script>window.__TERMINALX_BRIDGE_TOKEN__="{BRIDGE_TOKEN}";'
                f'window.__TERMINALX_SERVER_HOSTED__=true;</script>'
            ).encode("utf-8")
            content = content.replace(marker, token_script, 1)
            ctype = "text/html; charset=utf-8"
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            self._serve_file(os.path.join(BASE_DIR, "index.html"), inject_token=True)
            return

        if path == "/terminalx-manifest.json":
            self._json(200, RELEASE_MANIFEST)
            return

        if path == "/health":
            if not self._require_allowed_origin():
                return
            self._json(200, {
                "status": "ok",
                "version": VERSION,
                "os": f"{platform.system()} {platform.release()}",
                "python": f"Python {platform.python_version()}",
                "pythonExecutable": sys.executable,
                "home": os.path.expanduser("~"),
                "baseDir": BASE_DIR,
                "pluginsDir": PLUGINS_DIR,
                "token": BRIDGE_TOKEN,
                "packages": check_installed_packages(),
                "plugins": list_installed_plugins(),
                "builtinCatalog": list(BUILTIN_PLUGIN_TEMPLATES.keys()),
                "wsPort": CURRENT_WS_PORT,
                "ptySupported": True,
                "wslDistros": _detect_wsl_distros() if platform.system() == "Windows" else [],
                "latestManifest": RELEASE_MANIFEST,
            })
            return

        if path == "/tools/catalog":
            if not self._require_allowed_origin():
                return
            self._json(200, get_tools_catalog())
            return

        if path == "/jobs/list":
            if not self._require_allowed_origin():
                return
            self._json(200, {"ok": True, "jobs": JOB_MANAGER.list_jobs()})
            return

        if path.startswith("/jobs/") and path.endswith("/stream"):
            jid = path.split("/")[2]
            if not self._require_allowed_origin():
                return
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.close_connection = True
            self.end_headers()
            try:
                for _ in range(300):
                    j = JOB_MANAGER.get_job(jid)
                    if not j:
                        self.wfile.write(b"event: error\ndata: {}\n\n")
                        self.wfile.flush()
                        break
                    self.wfile.write(f"data: {json.dumps(j, ensure_ascii=False)}\n\n".encode("utf-8"))
                    self.wfile.flush()
                    if j["status"] in ("done", "error", "cancelled"):
                        break
                    time.sleep(0.25)
            except Exception:
                pass
            return

        if path.startswith("/jobs/"):
            jid = path.split("/")[2]
            j = JOB_MANAGER.get_job(jid)
            self._json(200 if j else 404, {"ok": bool(j), "job": j})
            return

        if path == "/plugins/list":
            if not self._require_allowed_origin():
                return
            self._json(200, {
                "ok": True,
                "pluginsDir": PLUGINS_DIR,
                "plugins": list_installed_plugins(),
                "builtinCatalog": list(BUILTIN_PLUGIN_TEMPLATES.keys()),
            })
            return

        if path == "/osint/check-packages":
            if not self._require_allowed_origin():
                return
            self._json(200, {"packages": check_installed_packages()})
            return

        if path.startswith("/assets/"):
            rel = os.path.normpath(path.lstrip("/"))
            full = os.path.abspath(os.path.join(BASE_DIR, rel))
            if full.startswith(os.path.abspath(os.path.join(BASE_DIR, "assets"))) and os.path.isfile(full):
                self._serve_file(full)
                return

        self._json(404, {"error": "Not found"})

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if not self._require_token():
            return

        length = int(self.headers.get("Content-Length", 0))
        if length > 25 * 1024 * 1024:
            self._json(413, {"error": "Payload too large"})
            return
        raw = self.rfile.read(length).decode("utf-8", errors="replace") if length else "{}"
        try:
            data = json.loads(raw)
        except Exception:
            self._json(400, {"error": "Invalid JSON body"})
            return

        if path == "/exec":
            cmd = data.get("cmd", "")
            cwd = os.path.expanduser(data.get("cwd") or "~")
            if not os.path.isdir(cwd):
                cwd = os.path.expanduser("~")
            try:
                proc = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=90, **_hidden_popen_kwargs())
                self._json(200, {"stdout": proc.stdout, "stderr": proc.stderr, "returncode": proc.returncode, "cwd": cwd})
            except Exception as e:
                self._json(500, {"error": str(e)})
            return

        if path == "/python":
            code = data.get("code", "")
            cwd = os.path.expanduser(data.get("cwd") or "~")
            if not os.path.isdir(cwd):
                cwd = os.path.expanduser("~")
            try:
                proc = subprocess.run([sys.executable, "-c", code], cwd=cwd, capture_output=True, text=True, timeout=90, **_hidden_popen_kwargs())
                self._json(200, {"stdout": proc.stdout, "stderr": proc.stderr, "returncode": proc.returncode})
            except Exception as e:
                self._json(500, {"error": str(e)})
            return

        if path == "/pip":
            action = data.get("action", "install")
            pkgs = data.get("packages") or []
            if isinstance(pkgs, str):
                pkgs = pkgs.split()
            clean_pkgs = [p for p in pkgs if re.match(r"^[a-zA-Z0-9._\-\[\]>=<,!~]+$", p)]
            if action not in ("install", "uninstall", "list", "show"):
                self._json(400, {"error": "Unsupported pip action"})
                return
            cmd = [sys.executable, "-m", "pip", action]
            if action == "uninstall":
                cmd.append("-y")
            cmd.extend(clean_pkgs)
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, **_hidden_popen_kwargs())
                self._json(200, {
                    "ok": proc.returncode == 0,
                    "stdout": proc.stdout[-6000:],
                    "stderr": proc.stderr[-3000:],
                    "returncode": proc.returncode,
                    "packages": check_installed_packages(),
                })
            except Exception as e:
                self._json(500, {"error": str(e)})
            return

        if path == "/pc/fs":
            self._json(200, run_pc_fs_action(data))
            return

        if path == "/plugins/install":
            self._json(200, install_plugin_action(data.get("source", ""), data.get("name", "")))
            return

        if path == "/plugins/create":
            pname = safe_plugin_name(data.get("name", ""))
            if not pname:
                self._json(400, {"error": "Nama plugin tidak valid"})
                return
            code = data.get("code")
            if code is None:
                code = (
                    f'#!/usr/bin/env python3\n'
                    f'"""\n'
                    f'PLUGIN_NAME: {pname}\n'
                    f'PLUGIN_DESC: Plugin Python kustom TerminalX\n'
                    f'PLUGIN_VERSION: 1.0.0\n'
                    f'PLUGIN_USAGE: plugin run {pname} [args]\n'
                    f'"""\n'
                    f'import sys\n\n'
                    f'print(f"[Plugin {pname}] Berjalan di Python PC! Args: {{sys.argv[1:]}}")\n'
                )
            dest = os.path.join(PLUGINS_DIR, pname + ".py")
            with open(dest, "w", encoding="utf-8") as f:
                f.write(code)
            self._json(200, {"ok": True, "name": pname, "path": dest, "code": code})
            return

        if path == "/plugins/read":
            pname = safe_plugin_name(data.get("name", ""))
            dest = os.path.join(PLUGINS_DIR, pname + ".py")
            if not os.path.isfile(dest):
                self._json(404, {"ok": False, "error": f"Plugin '{pname}.py' tidak ditemukan"})
                return
            with open(dest, "r", encoding="utf-8", errors="replace") as f:
                self._json(200, {"ok": True, "name": pname, "path": dest, "code": f.read()})
            return

        if path == "/plugins/run":
            self._json(200, run_plugin_action(data.get("name", ""), data.get("args") or []))
            return

        if path == "/plugins/remove":
            pname = safe_plugin_name(data.get("name", ""))
            py_dest = os.path.join(PLUGINS_DIR, pname + ".py")
            dir_dest = os.path.join(PLUGINS_DIR, pname)
            if os.path.isfile(py_dest):
                os.unlink(py_dest)
                self._json(200, {"ok": True, "message": f"Plugin '{pname}.py' dihapus."})
                return
            if os.path.isdir(dir_dest):
                shutil.rmtree(dir_dest, ignore_errors=True)
                self._json(200, {"ok": True, "message": f"Folder plugin '{pname}/' dihapus."})
                return
            self._json(404, {"ok": False, "error": f"Plugin '{pname}' tidak ditemukan."})
            return

        if path == "/osint/spiderfoot":
            self._json(200, run_native_spiderfoot(data.get("target", ""), data.get("modules") or ["all"]))
            return

        if path == "/osint/breach":
            self._json(200, run_native_breach_scan(data.get("email", "")))
            return

        if path == "/osint/phone":
            self._json(200, run_native_phone_lookup(data.get("number", "")))
            return

        if path == "/osint/exif":
            self._json(200, run_native_exif(data))
            return

        if path == "/osint/geo":
            self._json(200, run_native_geo(data))
            return

        if path == "/tools/classify":
            self._json(200, classify_tool_source(data.get("source", "")))
            return

        if path == "/tools/install":
            res = start_tool_install_job(
                str(data.get("source") or "").strip(),
                category=data.get("category"),
                custom_name=str(data.get("name") or "").strip(),
            )
            self._json(200, res)
            return

        if path == "/tools/run":
            cmd_str = str(data.get("cmd") or "").strip()
            cat = str(data.get("category") or "utility")
            if not cmd_str:
                self._json(400, {"ok": False, "error": "Perintah kosong."})
                return
            if platform.system() == "Windows" and cat in ("exploit", "osint") and _detect_wsl_distros() and not shutil.which(cmd_str.split()[0]):
                job = JOB_MANAGER.create_job(f"Run {cmd_str[:40]} (WSL)", category=cat, cmd_list=["wsl", "bash", "-lc", cmd_str])
            else:
                job = JOB_MANAGER.create_job(f"Run {cmd_str[:40]}", category=cat, shell_cmd=cmd_str)
            self._json(200, {"ok": True, "job": job})
            return

        if path == "/jobs/cancel":
            ok = JOB_MANAGER.cancel_job(str(data.get("id") or ""))
            self._json(200, {"ok": ok})
            return

        if path == "/ai/custom-proxy":
            code, res = run_custom_ai_proxy(data)
            self._json(code, res)
            return

        if path == "/exploit/airgeddon":
            action = str(data.get("action") or "status").lower()
            if action == "status":
                self._json(200, run_airgeddon_status())
            elif action == "install":
                self._json(200, start_tool_install_job("https://github.com/v1s1t0r1sh3r3/airgeddon.git", category="exploit", custom_name="airgeddon"))
            elif action in ("launch", "run", "start"):
                self._json(200, {"ok": True, "mode": "pty", "message": "Gunakan Live Linux PTY di tab browser (tanpa jendela eksternal)."})
            elif action in ("wifi-scan", "wifi_scan", "scan"):
                self._json(200, run_passive_wifi_scan())
            else:
                self._json(400, {"ok": False, "error": f"Unknown airgeddon action: {action}"})
            return

        if path == "/exploit/nmap":
            self._json(200, run_nmap_command(data.get("args", "")))
            return

        if path == "/osint/linux-tools":
            action = str(data.get("action") or "status").lower()
            if action == "status":
                self._json(200, run_linux_tools_status())
            else:
                self._json(400, {"ok": False, "error": f"Unknown linux-tools action: {action}"})
            return

        if path == "/osint/nmap":
            self._json(200, run_nmap_command(data.get("args", "")))
            return

        if path == "/osint/airgeddon":
            action = str(data.get("action") or "status").lower()
            if action == "status":
                self._json(200, run_airgeddon_status())
            elif action == "install":
                self._json(200, run_airgeddon_install(bool(data.get("installDeps", False))))
            elif action in ("launch", "run", "start"):
                self._json(200, run_airgeddon_launch())
            elif action in ("wifi-scan", "wifi_scan", "scan"):
                self._json(200, run_passive_wifi_scan())
            else:
                self._json(400, {"ok": False, "error": f"Unknown airgeddon action: {action}"})
            return

        if path == "/osint/mcp-proxy":
            code, res = run_mcp_proxy(data)
            self._json(code, res)
            return

        self._json(404, {"error": "Not found"})


def ensure_default_starter_plugin():
    starter = os.path.join(PLUGINS_DIR, "pc_monitor.py")
    if not os.path.isfile(starter):
        with open(starter, "w", encoding="utf-8") as f:
            f.write(BUILTIN_PLUGIN_TEMPLATES["pc_monitor"])


def start_server_background(port, ws_port=None):
    wsp = ws_port or (port + 1)
    start_ws_pty_server_background(wsp)
    server = http.server.ThreadingHTTPServer((HOST, port), TerminalXHandler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server


def main():
    ensure_default_starter_plugin()
    parser = argparse.ArgumentParser(description="TerminalX Localhost Server, Full PC Python Controller & OSINT Bridge")
    parser.add_argument("--port", type=int, default=PORT, help="Port number (default: 7788)")
    parser.add_argument("--open", action="store_true", help="Automatically open TerminalX in default browser")
    parser.add_argument("--app", action="store_true", help="Open TerminalX inside a native desktop window (requires pywebview)")
    args = parser.parse_args()

    url = f"http://{HOST}:{args.port}/"
    if args.app:
        server = start_server_background(args.port)
        try:
            import webview
            print(f"[TerminalX Desktop v{VERSION}] Running at {url} (Native WebView Window)")
            webview.create_window("TerminalX — Ubuntu Linux Bash & AI Workspace", url, width=1280, height=820, min_size=(900, 600), background_color="#180614")
            webview.start()
            server.shutdown()
            return
        except ImportError:
            print("[TerminalX] pywebview belum terpasang (install: pip install pywebview). Membuka di browser...")
            webbrowser.open(url)
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                server.shutdown()
            return

    ws_port = args.port + 1
    ws_sock = start_ws_pty_server_background(ws_port)
    server = http.server.ThreadingHTTPServer((HOST, args.port), TerminalXHandler)
    print(f"[TerminalX Bridge v{VERSION}] HTTP UI  : {url}")
    print(f"[TerminalX Bridge v{VERSION}] Live PTY : ws://{HOST}:{ws_port}/pty")
    print(f"[TerminalX Bridge] Plugins folder: {PLUGINS_DIR}")
    if args.open:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[TerminalX Bridge] Shutting down...")
        server.shutdown()


if __name__ == "__main__":
    main()

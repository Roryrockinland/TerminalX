#!/usr/bin/env python3
"""
PLUGIN_NAME: pc_monitor
PLUGIN_DESC: Monitor informasi real-time OS, CPU, Python, Disk & jaringan lokal PC.
PLUGIN_VERSION: 1.0.0
PLUGIN_USAGE: plugin run pc_monitor
"""
import os, platform, shutil, socket, sys

print("=== TERMINALX PC SYSTEM MONITOR ===")
print(f"OS / Platform : {platform.system()} {platform.release()} ({platform.machine()})")
print(f"Hostname      : {socket.gethostname()}")
print(f"Python        : {platform.python_version()} ({sys.executable})")
print(f"CPU Cores     : {os.cpu_count() or 'Unknown'}")
print(f"Home Dir      : {os.path.expanduser('~')}")
try:
    total, used, free = shutil.disk_usage(os.path.expanduser("~"))
    gb = 1024 ** 3
    print(f"Disk Usage    : {used/gb:.1f} GB / {total/gb:.1f} GB (Free: {free/gb:.1f} GB)")
except Exception as e:
    print(f"Disk Usage    : N/A ({e})")
try:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))
    print(f"Local IP      : {s.getsockname()[0]}")
    s.close()
except Exception:
    print("Local IP      : 127.0.0.1")

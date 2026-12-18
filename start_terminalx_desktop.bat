@echo off
title TerminalX v3.1 Desktop App Mode
cd /d "%~dp0"
start "" /b pythonw "%~dp0terminalx_bridge_server.py" --app

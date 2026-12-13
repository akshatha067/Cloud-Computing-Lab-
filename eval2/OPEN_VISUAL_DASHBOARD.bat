@echo off
title Kubernetes DaemonSet Live Dashboard
echo Starting Live Visual Dashboard on http://localhost:8080 ...
start http://localhost:8080
python "%~dp0dashboard.py"
pause

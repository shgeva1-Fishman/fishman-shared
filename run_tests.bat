@echo off
title Run pytest — fishman_shared
echo Running pytest suite...
"C:\Projects\dashboard-web\venv\Scripts\python.exe" -m pytest "%~dp0\tests" --tb=short
pause

@echo off
cd /d "%~dp0"
py hearthbook.py
if errorlevel 1 (
  echo.
  echo Start fehlgeschlagen. Bitte Python 3 von python.org installieren und erneut versuchen.
  pause
)

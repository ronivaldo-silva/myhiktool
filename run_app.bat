@echo off
call .venv\Scripts\activate.bat
flet run main.py --w --port 8400
pause

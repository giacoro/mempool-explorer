@echo off
rem Double-click to start Mempool Explorer (needs Python 3 from python.org)
cd /d "%~dp0"
where pyw >nul 2>nul && (start "" pyw mempool_explorer.py & exit /b)
where pythonw >nul 2>nul && (start "" pythonw mempool_explorer.py & exit /b)
echo Python 3 is not installed. Get it from https://www.python.org/downloads/
pause

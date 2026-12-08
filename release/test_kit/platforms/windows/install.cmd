@echo off
setlocal
py -3.12 --version >nul 2>&1
if not errorlevel 1 goto py312
py -3 --version >nul 2>&1
if not errorlevel 1 goto py3
python --version >nul 2>&1
if not errorlevel 1 goto python
echo Python was not found. Install 64-bit Python 3.12, then try again.
exit /b 1
:py312
py -3.12 "%~dp0..\..\install.py" %*
exit /b %errorlevel%
:py3
py -3 "%~dp0..\..\install.py" %*
exit /b %errorlevel%
:python
python "%~dp0..\..\install.py" %*
exit /b %errorlevel%

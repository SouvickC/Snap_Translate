@echo off
:: Navigate to the script's folder
cd /d "%~dp0"

:: Start the program using 'pythonw' (hides the console) 
:: from your specific 'openui' environment path.
start "" "C:\Users\Lenovo\miniconda3\envs\openui\pythonw.exe" translate_screenshot.py

@echo off
rem Started by Windows Task Scheduler every weekday at 15:00 UK time.
rem Runs the live trader without asking for YES, and adds everything it prints to momentum\auto_run_log.txt.
rem The live trader itself makes sure it only trades once a month, and only while the US market is open.

rem Go to the folder this file is in (the main trading-bot folder), so Python can find all the files.
cd /d "%~dp0"

echo ===== %date% %time% =====>> momentum\auto_run_log.txt
python momentum\live_trader.py --auto >> momentum\auto_run_log.txt 2>&1

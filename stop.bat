@echo off
echo Stopping all Python processes...
powershell -C "Get-Process python* | Stop-Process -Force"
echo Done.
pause

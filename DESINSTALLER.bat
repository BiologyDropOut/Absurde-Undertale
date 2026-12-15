@echo off
REM Lance desinstaller.ps1 (la fenetre reste ouverte a la fin pour lire les messages)
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { & '%~dp0installer\desinstaller.ps1' } catch { Write-Host ('ERREUR : ' + $_.Exception.Message) -ForegroundColor Red }"
echo.
pause

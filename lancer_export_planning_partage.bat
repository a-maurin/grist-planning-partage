@echo off
chcp 65001 >nul
cd /d "%~dp0"
python export_planning_partage.py
if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERREUR] L'export du planning a rencontre une erreur.
    pause
)

@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

cd /d "%~dp0"

echo ======================================================================
echo   Compilation de l'export portable du planning partage (onedir)
echo ======================================================================
echo.

set "PYTHON_CMD=python"
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_CMD=.venv\Scripts\python.exe"
) else if exist "venv\Scripts\python.exe" (
    set "PYTHON_CMD=venv\Scripts\python.exe"
) else (
    where python >nul 2>&1
    if %ERRORLEVEL% neq 0 (
        echo [ERREUR] Python n'est pas installe ou n'est pas dans le PATH Windows.
        pause
        exit /b 1
    )
)

echo [1/3] Verification des dependances Python (%PYTHON_CMD%)...
"%PYTHON_CMD%" -c "import PyInstaller, requests, openpyxl, truststore" >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERREUR] Une ou plusieurs dependances manquent ^(PyInstaller, requests, openpyxl, truststore^).
    echo Executez la commande suivante sans droits administrateur :
    echo     "%PYTHON_CMD%" -m pip install --user pyinstaller requests openpyxl truststore
    pause
    exit /b 1
)

echo [2/3] Nettoyage et compilation PyInstaller --onedir...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

"%PYTHON_CMD%" -m PyInstaller --clean --noconfirm Export_Planning_partage.spec
if %ERRORLEVEL% neq 0 (
    echo [ERREUR] La compilation PyInstaller a echoue.
    pause
    exit /b 1
)

if not exist "dist\Export_Planning_partage\Export_Planning_partage.exe" (
    echo [ERREUR] L'executable attendu est introuvable dans dist\Export_Planning_partage.
    pause
    exit /b 1
)

echo [3/3] Integration de LISEZ-MOI.txt et creation de l'archive ZIP...
if exist "LISEZ-MOI.txt" (
    copy /y "LISEZ-MOI.txt" "dist\Export_Planning_partage\LISEZ-MOI.txt" >nul
)

"%PYTHON_CMD%" -c "import os, zipfile; src='dist/Export_Planning_partage'; tmp='Export_Planning_partage_portable.tmp.zip'; dst='Export_Planning_partage_portable.zip'; zf=zipfile.ZipFile(tmp, 'w', compression=zipfile.ZIP_DEFLATED); [zf.write(os.path.join(r, f), os.path.relpath(os.path.join(r, f), 'dist')) for r, _, fs in os.walk(src) for f in fs]; zf.close(); os.replace(tmp, dst); sz=os.path.getsize(dst); assert sz > 0; mb=sz/1048576; print(f'Archive generee : {dst} ({mb:.2f} Mo)'); mb > 20 and print('[AVERTISSEMENT] Taille de l\'archive superieure a 20 Mo.')"
if %ERRORLEVEL% neq 0 (
    echo [ERREUR] La creation de Export_Planning_partage_portable.zip a echoue.
    if exist "Export_Planning_partage_portable.tmp.zip" del /f /q "Export_Planning_partage_portable.tmp.zip"
    pause
    exit /b 1
)

echo.
echo Compilation terminee avec succes.
echo Livrable pret a diffuser : %~dp0Export_Planning_partage_portable.zip
echo.
pause

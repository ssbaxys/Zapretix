@echo off
chcp 65001 >nul
cd /d "%~dp0.."
set ROOT=%CD%
set DIST=%ROOT%\dist
set PAYLOAD=%DIST%\payload
set PY=python

echo [0/5] Ensure binaries...
if not exist "%ROOT%\exe\winws2.exe" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%\installer\fetch_binaries.ps1"
  if errorlevel 1 exit /b 1
)

echo [1/5] Cleaning dist...
if exist "%DIST%" rmdir /s /q "%DIST%"
mkdir "%DIST%" 2>nul
mkdir "%PAYLOAD%" 2>nul

echo [2/5] Building Zapretix.exe (GUI)...
%PY% -m PyInstaller --noconfirm --clean --windowed --onefile ^
  --name Zapretix ^
  --paths "%ROOT%\gui" ^
  --distpath "%DIST%" ^
  --workpath "%ROOT%\build\gui" ^
  --specpath "%ROOT%\build" ^
  "%ROOT%\gui\app.py"
if errorlevel 1 exit /b 1

echo [3/5] Preparing payload...
for %%D in (exe lua bin lists presets windivert.filter utils .service gui) do (
  if exist "%ROOT%\%%D" xcopy /E /I /Y "%ROOT%\%%D" "%PAYLOAD%\%%D\" >nul
)
copy /Y "%ROOT%\service.bat" "%PAYLOAD%\" >nul
copy /Y "%ROOT%\zapretix-console.bat" "%PAYLOAD%\" >nul
copy /Y "%ROOT%\README.md" "%PAYLOAD%\" >nul
copy /Y "%DIST%\Zapretix.exe" "%PAYLOAD%\Zapretix.exe" >nul

echo [4/5] Building Portable_ZapretixSetup.exe...
%PY% -m PyInstaller --noconfirm --clean --windowed --onefile ^
  --name Portable_ZapretixSetup ^
  --add-data "%PAYLOAD%;payload" ^
  --distpath "%DIST%" ^
  --workpath "%ROOT%\build\portable" ^
  --specpath "%ROOT%\build" ^
  "%ROOT%\installer\portable_setup.py"
if errorlevel 1 exit /b 1

echo [5/5] Done.
echo.
echo   %DIST%\Zapretix.exe
echo   %DIST%\Portable_ZapretixSetup.exe
echo.

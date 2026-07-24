@echo off
%SystemRoot%\System32\chcp.com 65001 >nul 2>&1
:: Zapretix Quick Launch — select preset and run winws2
:: Full management: service.bat

setlocal EnableDelayedExpansion

set "SYS32=%SystemRoot%\System32"
set "PS_EXE=%SYS32%\WindowsPowerShell\v1.0\powershell.exe"

set "BASE_DIR=%~dp0"
if "%BASE_DIR:~-1%"=="\" set "BASE_DIR=%BASE_DIR:~0,-1%"

set "PRESETS_DIR=%BASE_DIR%\presets"
set "WINWS2_EXE=%BASE_DIR%\exe\winws2.exe"
set "ACTIVE_PRESET=%BASE_DIR%\utils\preset-active.txt"
set "STATE_FILE=%BASE_DIR%\utils\current_preset.txt"
set "BUILD_PS1=%BASE_DIR%\utils\build_active_preset.ps1"

%SYS32%\net.exe session >nul 2>&1
if %errorlevel% neq 0 (
    %PS_EXE% -NoProfile -Command "Start-Process '%~f0' -Verb RunAs"
    exit /b
)

title Zapretix Quick Launch

:menu
cls
echo.
echo   ZAPRETIX QUICK LAUNCH
echo   ========================================

if exist "%STATE_FILE%" (
    set /p CURRENT_PRESET=<"%STATE_FILE%"
    echo   Current: !CURRENT_PRESET!
) else (
    set "CURRENT_PRESET="
    echo   Current: none
)

%SYS32%\tasklist.exe /FI "IMAGENAME eq winws2.exe" 2>nul | %SYS32%\find.exe /I "winws2.exe" >nul
if %errorlevel% equ 0 (echo   winws2: RUNNING) else (echo   winws2: STOPPED)

echo.

set "count=0"
for %%F in ("%PRESETS_DIR%\*.txt") do (
    set "fname=%%~nF"
    if /i not "!fname!"=="" (
        set /a count+=1
        set "preset[!count!]=%%~nF"
        set "m=  "
        if defined CURRENT_PRESET if /i "!fname!"=="!CURRENT_PRESET!" set "m=> "
        if !count! lss 10 (echo  !m! !count!. %%~nF) else (echo  !m!!count!. %%~nF)
    )
)

echo.
echo   [S] Stop   [R] Restart   [M] service.bat   [Q] Quit
echo.
set "c="
set /p "c=  Choice (1-!count!): "

if /i "!c!"=="q" goto :eof
if /i "!c!"=="m" (start "" "%BASE_DIR%\service.bat" & goto :eof)
if /i "!c!"=="s" (
    %SYS32%\taskkill.exe /F /IM winws2.exe >nul 2>&1
    for %%s in (WinDivert WinDivert14) do (
        %SYS32%\sc.exe query "%%s" >nul 2>&1 && (
            %SYS32%\net.exe stop "%%s" >nul 2>&1
            %SYS32%\sc.exe delete "%%s" >nul 2>&1
        )
    )
    %SYS32%\timeout.exe /t 1 /nobreak >nul
    goto menu
)
if /i "!c!"=="r" (
    %SYS32%\taskkill.exe /F /IM winws2.exe >nul 2>&1
    %SYS32%\timeout.exe /t 1 /nobreak >nul
    for %%s in (WinDivert WinDivert14) do (
        %SYS32%\sc.exe query "%%s" >nul 2>&1 && (
            %SYS32%\net.exe stop "%%s" >nul 2>&1
            %SYS32%\sc.exe delete "%%s" >nul 2>&1
        )
    )
    if exist "%STATE_FILE%" (
        set /p RP=<"%STATE_FILE%"
        call :launch_preset "!RP!"
    )
    goto menu
)

set "valid=0"
for /l %%i in (1,1,!count!) do (if "!c!"=="%%i" set "valid=1")
if "!valid!"=="0" goto menu

set "SEL_NAME=!preset[%c%]!"
call :launch_preset "!SEL_NAME!"
goto menu

:launch_preset
set "PNAME=%~1"
%SYS32%\taskkill.exe /F /IM winws2.exe >nul 2>&1
%SYS32%\timeout.exe /t 1 /nobreak >nul
for %%s in (WinDivert WinDivert14) do (
    %SYS32%\sc.exe query "%%s" >nul 2>&1 && (
        %SYS32%\net.exe stop "%%s" >nul 2>&1
        %SYS32%\sc.exe delete "%%s" >nul 2>&1
    )
)
%PS_EXE% -NoProfile -ExecutionPolicy Bypass -File "%BUILD_PS1%" -PresetName "!PNAME!" -Root "%BASE_DIR%"
if errorlevel 1 (
    echo Failed to build active preset.
    pause
    exit /b 1
)
start "" /D "%BASE_DIR%" /MIN "%WINWS2_EXE%" @"%ACTIVE_PRESET%"
%SYS32%\timeout.exe /t 2 /nobreak >nul
exit /b 0

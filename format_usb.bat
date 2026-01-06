@echo off
REM Format USB stick script for Windows
REM Run as Administrator

echo.
echo ========================================
echo USB Stick Formatter
echo ========================================
echo.

set /p DRIVE="Enter USB drive letter (E, F, etc.): "

if "%DRIVE%"=="" (
    echo ERROR: No drive letter specified
    pause
    exit /b 1
)

REM Add colon if not present
if not "%DRIVE:~-1%"==":" (
    set "DRIVE=%DRIVE%:"
)

echo.
echo WARNING: This will erase all data on %DRIVE%
echo Drive will be formatted as FAT32 (compatible with Linux/Mac)
echo.

set /p CONFIRM="Are you sure? (yes/no): "

if /i not "%CONFIRM%"=="yes" (
    echo Cancelled.
    exit /b 0
)

echo.
echo Formatting %DRIVE% as FAT32...
echo This may take a few minutes...
echo.

REM Format the drive
format %DRIVE% /FS:FAT32 /Q /V:TACOS

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo SUCCESS: Drive formatted!
    echo Drive: %DRIVE%
    echo File system: FAT32
    echo Label: TACOS
    echo ========================================
    echo.
    echo You can now run: python3 prepare_usb.py
) else (
    echo.
    echo ERROR: Format failed
    echo Make sure:
    echo  1. You ran this as Administrator
    echo  2. No programs have files open on %DRIVE%
    echo  3. USB stick is not write-protected
)

pause

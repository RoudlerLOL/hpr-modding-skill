@echo off
setlocal
title HPR car modding skill - installer
set "SRC=%~dp0plugins\hpr-modding\skills\hpr-car-modding"

echo.
echo  ==========================================================
echo    HPR car modding skill - installer
echo  ==========================================================
echo.

if not exist "%SRC%\SKILL.md" (
  echo  ERROR: the skill files were not found next to this installer.
  echo  Unzip the whole download first, then double-click install.bat
  echo  inside the unzipped folder. Running it from inside the ZIP does not work.
  echo.
  pause
  exit /b 1
)

echo  Which AI app do you use?
echo.
echo    1 = Claude Code  (the Claude desktop app or the "claude" terminal app)
echo    2 = Codex        (OpenAI)
echo    3 = Both
echo.
set "CHOICE="
set /p "CHOICE=  Type 1, 2 or 3 and press Enter: "

if "%CHOICE%"=="1" goto claude
if "%CHOICE%"=="2" goto codex
if "%CHOICE%"=="3" goto claude
echo.
echo  That wasn't 1, 2 or 3. Nothing was installed. Run the installer again.
echo.
pause
exit /b 1

:claude
call :copy "%USERPROFILE%\.claude\skills\hpr-car-modding" "Claude Code"
if "%CHOICE%"=="3" goto codex
goto done

:codex
call :copy "%USERPROFILE%\.agents\skills\hpr-car-modding" "Codex"
call :copy "%USERPROFILE%\.codex\skills\hpr-car-modding" "Codex, older versions"
goto done

:copy
set "DST=%~1"
if not exist "%DST%\SKILL.md" goto docopy
echo.
echo  The skill is already installed for %~2 at:
echo    %DST%
set "YN="
set /p "YN=  Replace it with this version? Type Y and press Enter (anything else skips): "
if /i not "%YN%"=="Y" echo  Skipped %~2.
if /i not "%YN%"=="Y" goto :eof
rmdir /s /q "%DST%"
:docopy
xcopy "%SRC%" "%DST%\" /E /I /Y /Q >nul
if exist "%DST%\SKILL.md" echo  Installed for %~2.
if not exist "%DST%\SKILL.md" echo  ERROR: could not copy the files for %~2.
goto :eof

:done
echo.
echo  ==========================================================
echo    Done. Close your AI app completely and open it again.
echo    Then just ask it about modding a car for NFS Hot Pursuit
echo    Remastered, and it will use the skill on its own.
echo  ==========================================================
echo.
pause
exit /b 0

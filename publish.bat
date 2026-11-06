@echo off
rem Publish a folder or file to the "Gemini AI Videos" GitHub repo (native Windows).
rem Usage: publish.bat "<path to folder or file>" ["<folder name in repo>"] ["<commit message>"]
rem Example: publish.bat "C:\Users\rocks\Documents\my-new-video" my-new-video
setlocal

set "REPO_DIR=C:\Users\rocks\Documents\Gemini AI Videos"
set "REPO_NAME=Gemini-AI-Videos"
set "OWNER=roni-kid"

if "%~1"=="" (
  echo Usage: publish.bat "path\to\folder_or_file" ["name in repo"] ["commit message"]
  exit /b 1
)

set "SRC=%~1"
set "NAME=%~2"
if "%NAME%"=="" for %%I in ("%SRC%") do set "NAME=%%~nxI"
set "MSG=%~3"
if "%MSG%"=="" set "MSG=Add %NAME%"

if not exist "%SRC%" (
  echo Source not found: %SRC%
  exit /b 1
)

cd /d "%REPO_DIR%" || exit /b 1
if not exist ".git" git init -b main

rem Copy into its own folder inside the repo (skip if already inside it)
if exist "%SRC%\*" (
  if /I not "%SRC%"=="%REPO_DIR%\%NAME%" xcopy "%SRC%" "%REPO_DIR%\%NAME%\" /E /I /Y /Q >nul
) else (
  if not exist "%REPO_DIR%\%NAME%" mkdir "%REPO_DIR%\%NAME%"
  copy /Y "%SRC%" "%REPO_DIR%\%NAME%\" >nul
)

git add .
git diff --cached --quiet
if errorlevel 1 (
  git commit -m "%MSG%" || exit /b 1
) else (
  echo Nothing new to commit.
)

git remote get-url origin >nul 2>&1
if errorlevel 1 (
  gh repo view %OWNER%/%REPO_NAME% >nul 2>&1
  if errorlevel 1 (
    gh repo create %REPO_NAME% --public --source . --push || exit /b 1
    echo Published: https://github.com/%OWNER%/%REPO_NAME%
    exit /b 0
  )
  git remote add origin https://github.com/%OWNER%/%REPO_NAME%.git
)

git push -u origin main || exit /b 1
echo Published: https://github.com/%OWNER%/%REPO_NAME%
endlocal

@echo off
title Push to GitHub
color 0B

echo.
echo ================================================
echo    Push LoL Analytics Dashboard to GitHub
echo ================================================
echo.

REM Check if git is installed
where git >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Git is not installed!
    echo Please install Git from: https://git-scm.com/download/win
    echo.
    pause
    exit /b 1
)

REM Navigate to project directory
cd /d %~dp0

echo Step 1: Checking Git status...
echo.

REM Check if git repo is initialized
if not exist .git (
    echo Initializing Git repository...
    git init
    echo.
)

REM Check if .env is properly ignored
if exist .env (
    echo [OK] .env file found - it will be protected by .gitignore
) else (
    echo [WARNING] .env file not found - make sure you have your API key configured
)
echo.

echo Step 2: Staging files...
echo.

REM Add all files (respecting .gitignore)
git add .

REM Show what will be committed
echo Files to be committed:
git status --short
echo.

echo Step 3: Committing changes...
echo.

REM Commit with message
set /p COMMIT_MSG="Enter commit message (or press Enter for default): "
if "%COMMIT_MSG%"=="" (
    set COMMIT_MSG=Add Streamlit dashboard with ML-powered analytics
)

git commit -m "%COMMIT_MSG%"
echo.

echo Step 4: Setting up remote repository...
echo.

REM Check if remote exists
git remote -v | findstr origin >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo You need to create a GitHub repository first!
    echo.
    echo Instructions:
    echo 1. Go to https://github.com/new
    echo 2. Create a new repository (e.g., "lol-analytics-dashboard")
    echo 3. DO NOT initialize with README, .gitignore, or license
    echo 4. Copy the repository URL
    echo.
    set /p REPO_URL="Paste your GitHub repository URL: "
    
    if "!REPO_URL!"=="" (
        echo ERROR: Repository URL is required!
        pause
        exit /b 1
    )
    
    git remote add origin !REPO_URL!
    echo Remote 'origin' added successfully!
    echo.
) else (
    echo Remote repository already configured:
    git remote -v
    echo.
)

echo Step 5: Pushing to GitHub...
echo.

REM Get current branch name
for /f "tokens=*" %%i in ('git branch --show-current') do set BRANCH=%%i

REM Push to GitHub
git push -u origin %BRANCH%

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ================================================
    echo SUCCESS! Your code is now on GitHub!
    echo ================================================
    echo.
    echo Next steps:
    echo 1. Go to your GitHub repository
    echo 2. Edit the README if needed
    echo 3. Share the link with others!
    echo.
    echo NOTE: Your .env file with API key was NOT uploaded (protected by .gitignore)
    echo.
) else (
    echo.
    echo ================================================
    echo ERROR: Push failed!
    echo ================================================
    echo.
    echo Common solutions:
    echo 1. Make sure you're logged in to Git
    echo    Run: git config --global user.name "Your Name"
    echo    Run: git config --global user.email "your@email.com"
    echo.
    echo 2. If the repository already exists remotely:
    echo    Run: git pull origin main --rebase
    echo    Then try pushing again
    echo.
    echo 3. Authentication issues:
    echo    You may need to use a Personal Access Token instead of password
    echo    Generate one at: https://github.com/settings/tokens
    echo.
)

pause

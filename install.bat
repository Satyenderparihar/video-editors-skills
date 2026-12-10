@echo off
set "REPO_DIR=%~dp0"
set "SKILLS_DIR=%USERPROFILE%\.gemini\config\skills"

if not exist "%SKILLS_DIR%" mkdir "%SKILLS_DIR%"
xcopy /E /I /Y "%REPO_DIR%skills\video-editor" "%SKILLS_DIR%\video-editor" >nul

echo Installed 'video-editor' skill to %SKILLS_DIR%\video-editor
pause

@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m api.launch --gemini-free
) else (
  python -m api.launch --gemini-free
)
endlocal

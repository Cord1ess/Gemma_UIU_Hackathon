# Nirnoy engine — run from repo root
Set-Location "$PSScriptRoot\backend"
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000

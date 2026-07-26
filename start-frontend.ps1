# Nirnoy UI — run from repo root. Dev server proxies /api to 127.0.0.1:8000
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')
Set-Location "$PSScriptRoot\frontend"
npm run dev

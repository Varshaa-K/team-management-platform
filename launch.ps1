param([string]$Root)

Set-Location $Root
New-Item -ItemType Directory -Force .run, logs | Out-Null

$envFile = Join-Path $Root ".env"
if (Test-Path $envFile) {
    foreach ($line in Get-Content $envFile) {
        if ($line -match '^\s*([^#=]+?)\s*=\s*(.*?)\s*$') {
            $key = $Matches[1].Trim()
            $value = $Matches[2].Trim()
            if ($value.Length -ge 2 -and
                (($value.StartsWith('"') -and $value.EndsWith('"')) -or
                 ($value.StartsWith("'") -and $value.EndsWith("'")))) {
                $value = $value.Substring(1, $value.Length - 2)
            }
            Set-Item -Path "Env:$key" -Value $value
        }
    }
}

if (-not $env:DATABASE_URL) {
    throw "DATABASE_URL is required. Configure PostgreSQL in .env."
}
if ($env:DATABASE_URL -notmatch '^postgresql(\+psycopg2)?://') {
    throw "This application requires a PostgreSQL DATABASE_URL."
}
if (-not $env:JWT_SECRET) { $env:JWT_SECRET = "change-this-secret-in-production" }
if (-not $env:ACCESS_TOKEN_EXPIRE_MINUTES) { $env:ACCESS_TOKEN_EXPIRE_MINUTES = "480" }
if (-not $env:FRONTEND_URL) { $env:FRONTEND_URL = "http://localhost:3000" }
if (-not $env:NEXT_PUBLIC_API_URL) { $env:NEXT_PUBLIC_API_URL = "http://localhost:8000" }

$backend = Start-Process -FilePath "$Root\.venv\Scripts\python.exe" `
  -ArgumentList @("-m","uvicorn","app.main:app","--app-dir","backend","--host","0.0.0.0","--port","8000") `
  -WorkingDirectory $Root `
  -RedirectStandardOutput "$Root\logs\backend.log" `
  -RedirectStandardError "$Root\logs\backend-error.log" `
  -PassThru
$backend.Id | Set-Content "$Root\.run\backend.pid"

$frontend = Start-Process -FilePath "C:\Program Files\nodejs\npm.cmd" `
  -ArgumentList @("run","dev","--","--hostname","0.0.0.0","--port","3000") `
  -WorkingDirectory "$Root\frontend" `
  -RedirectStandardOutput "$Root\logs\frontend.log" `
  -RedirectStandardError "$Root\logs\frontend-error.log" `
  -PassThru
$frontend.Id | Set-Content "$Root\.run\frontend.pid"

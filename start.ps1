# Loads .env (if present), then starts Claude Code in this folder.
Set-Location -Path $PSScriptRoot
if (Test-Path -Path '.env') {
  Get-Content -Path '.env' | Where-Object { $_ -match '^\s*[A-Za-z_][A-Za-z0-9_]*\s*=' } | ForEach-Object {
    $parts = $_ -split '=', 2
    $name = $parts[0].Trim()
    $value = $parts[1].Trim().Trim('"')
    if ($value -ne '') { Set-Item -Path "Env:$name" -Value $value }
  }
}
claude @args

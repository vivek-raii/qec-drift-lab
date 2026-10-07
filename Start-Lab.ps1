param([int]$Port = 8765, [string]$PythonPath = 'python')
$ErrorActionPreference = 'Stop'
Write-Host "Open http://127.0.0.1:$Port/ to view the local QEC Drift Lab. Press Ctrl+C to stop."
& $PythonPath -m http.server $Port --bind 127.0.0.1 --directory (Join-Path $PSScriptRoot 'web')

[CmdletBinding()]
param([string]$PythonPath = 'C:\Program Files\KiCad\9.0\bin\python.exe')
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $PythonPath)) { throw 'Pass -PythonPath with a Python 3.9+ executable.' }
& $PythonPath -B (Join-Path $PSScriptRoot 'validate.py')
if ($LASTEXITCODE -ne 0) { throw 'Static portfolio validation failed. See review/final-static-validation.json.' }

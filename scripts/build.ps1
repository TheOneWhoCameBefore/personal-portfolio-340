[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
& python -B (Join-Path $PSScriptRoot 'build-site.py')
if ($LASTEXITCODE -ne 0) { throw 'Site build failed.' }

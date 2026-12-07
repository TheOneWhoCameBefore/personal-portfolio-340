[CmdletBinding()]
param([switch]$Pdf, [switch]$FileAccess)
$ErrorActionPreference = 'Stop'
$taskRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$runtimePath = (Join-Path C:\Users\joshu\AppData\Local 'Programs\Microsoft VS Code\Code.exe')
if (-not (Test-Path -LiteralPath $runtimePath)) { throw 'Existing VS Code JavaScript runtime not found; use Node 22+ to run scripts/browser-check.mjs.' }
[IO.Directory]::CreateDirectory((Join-Path $taskRoot 'review')) | Out-Null
$priorElectronFlag = $env:ELECTRON_RUN_AS_NODE
try {
  $env:ELECTRON_RUN_AS_NODE = '1'
  $scriptArguments = '"' + (Join-Path $PSScriptRoot 'browser-check.mjs') + '"'
  if ($Pdf) { $scriptArguments += ' --pdf' }
  if ($FileAccess) { $scriptArguments += ' --file-only' }
  $operationName = if ($Pdf) { 'final-pdf' } elseif ($FileAccess) { 'final-file-access' } else { 'final-browser' }
  $logPath = Join-Path $taskRoot ('review/' + $operationName + '-run.txt')
  $errorPath = Join-Path $taskRoot ('review/' + $operationName + '-errors.txt')
  $browserTask = Start-Process -FilePath $runtimePath -ArgumentList $scriptArguments -WindowStyle Hidden -PassThru -Wait -RedirectStandardOutput $logPath -RedirectStandardError $errorPath
  Get-Content -LiteralPath $logPath -Encoding UTF8
  if ((Get-Item -LiteralPath $errorPath).Length -gt 0) { Get-Content -LiteralPath $errorPath -Encoding UTF8 | Write-Warning }
  if ($browserTask.ExitCode -ne 0) { throw "Browser operation failed with exit code $($browserTask.ExitCode)." }
} finally { $env:ELECTRON_RUN_AS_NODE = $priorElectronFlag }

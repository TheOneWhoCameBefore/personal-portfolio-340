[CmdletBinding()]
param(
    [string]$InputPdf,
    [string]$OutputDirectory,
    [switch]$IncludeOcr,
    [string]$OcrOutputPath
)

$ErrorActionPreference = 'Stop'

function Resolve-PortfolioPdfCanonicalPath {
    param([Parameter(Mandatory = $true)][string]$PathValue)

    $fullPath = [System.IO.Path]::GetFullPath($PathValue)
    if (-not $fullPath.StartsWith('\\')) {
        $driveRoot = [System.IO.Path]::GetPathRoot($fullPath)
        $driveName = $driveRoot.TrimEnd('\').TrimEnd(':')
        $driveInfo = Get-PSDrive -Name $driveName -PSProvider FileSystem -ErrorAction SilentlyContinue
        if ($null -ne $driveInfo -and -not [string]::IsNullOrWhiteSpace($driveInfo.DisplayRoot)) {
            $fullPath = Join-Path $driveInfo.DisplayRoot $fullPath.Substring($driveRoot.Length)
        }
    }
    return [System.IO.Path]::GetFullPath($fullPath).TrimEnd('\')
}

$workspaceRoot = Resolve-PortfolioPdfCanonicalPath (Split-Path -Parent $PSScriptRoot)

function Assert-PortfolioPdfWorkspacePath {
    param([Parameter(Mandatory = $true)][string]$PathValue)

    $canonicalPath = Resolve-PortfolioPdfCanonicalPath $PathValue
    $rootPrefix = $workspaceRoot + '\'
    if (-not $canonicalPath.StartsWith($rootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw ('Path must be a child of the portfolio workspace: ' + $canonicalPath)
    }

    $relativePath = $canonicalPath.Substring($rootPrefix.Length)
    $pathCursor = $workspaceRoot
    foreach ($pathPart in $relativePath.Split('\')) {
        if ([string]::IsNullOrWhiteSpace($pathPart)) { continue }
        $pathCursor = Join-Path $pathCursor $pathPart
        if (Test-Path -LiteralPath $pathCursor) {
            $existingItem = Get-Item -LiteralPath $pathCursor -Force
            if (($existingItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw ('Reparse paths are not allowed for PDF QA output: ' + $pathCursor)
            }
        }
    }
    return $canonicalPath
}

if ([string]::IsNullOrWhiteSpace($InputPdf)) { $InputPdf = Join-Path $workspaceRoot 'output\pdf\Joshua-Svenson-Checkpoint-2.pdf' }
if ([string]::IsNullOrWhiteSpace($OutputDirectory)) { $OutputDirectory = Join-Path $workspaceRoot 'review\screenshots\pdf' }
if ([string]::IsNullOrWhiteSpace($OcrOutputPath)) { $OcrOutputPath = Join-Path $workspaceRoot 'review\pdf-text.json' }
$resolvedInput = Assert-PortfolioPdfWorkspacePath $InputPdf
$resolvedOutput = Assert-PortfolioPdfWorkspacePath $OutputDirectory
if (-not (Test-Path -LiteralPath $resolvedInput -PathType Leaf)) {
    throw ('Input PDF does not exist: ' + $resolvedInput)
}
if ([System.IO.Path]::GetExtension($resolvedInput) -ne '.pdf') {
    throw 'InputPdf must identify a PDF file.'
}
$resolvedOcrOutput = $null
if ($IncludeOcr) {
    $resolvedOcrOutput = Assert-PortfolioPdfWorkspacePath $OcrOutputPath
}

Add-Type -AssemblyName System.Runtime.WindowsRuntime
$storageFileType = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$pdfDocumentType = [Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
$memoryStreamType = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
$dataReaderType = [Windows.Storage.Streams.DataReader, Windows.Storage.Streams, ContentType = WindowsRuntime]
$renderOptionsType = [Windows.Data.Pdf.PdfPageRenderOptions, Windows.Data.Pdf, ContentType = WindowsRuntime]
$bitmapEncoderType = [Windows.Graphics.Imaging.BitmapEncoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]

$script:PortfolioPdfOperationTaskMethod = [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object {
        $_.Name -eq 'AsTask' -and
        $_.IsGenericMethodDefinition -and
        $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1'
    } | Select-Object -First 1

$script:PortfolioPdfActionTaskMethod = [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object {
        $_.Name -eq 'AsTask' -and
        -not $_.IsGenericMethod -and
        $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'
    } | Select-Object -First 1

if ($null -eq $script:PortfolioPdfOperationTaskMethod -or $null -eq $script:PortfolioPdfActionTaskMethod) {
    throw 'Required Windows Runtime async adapters are unavailable.'
}

function Wait-PortfolioPdfOperation {
    param($OperationValue, [Type]$ResultType)

    $operationTask = $script:PortfolioPdfOperationTaskMethod.MakeGenericMethod($ResultType).Invoke($null, @($OperationValue))
    return $operationTask.GetAwaiter().GetResult()
}

function Wait-PortfolioPdfAction {
    param($ActionValue)

    $actionTask = $script:PortfolioPdfActionTaskMethod.Invoke($null, @($ActionValue))
    $null = $actionTask.GetAwaiter().GetResult()
}

$sourceFile = Wait-PortfolioPdfOperation ($storageFileType::GetFileFromPathAsync($resolvedInput)) $storageFileType
$pdfDocument = Wait-PortfolioPdfOperation ($pdfDocumentType::LoadFromFileAsync($sourceFile)) $pdfDocumentType
$renderOptions = New-Object Windows.Data.Pdf.PdfPageRenderOptions
$renderOptions.DestinationWidth = 1100
$renderOptions.BitmapEncoderId = $bitmapEncoderType::PngEncoderId

$ocrEngine = $null
if ($IncludeOcr) {
    $bitmapDecoderType = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
    $softwareBitmapType = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
    $ocrEngineType = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
    $ocrResultType = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType = WindowsRuntime]
    $ocrEngine = $ocrEngineType::TryCreateFromUserProfileLanguages()
    if ($null -eq $ocrEngine) {
        throw 'No installed OCR language engine is available. Omit -IncludeOcr to render PNGs only.'
    }
}

$null = New-Item -ItemType Directory -Path $resolvedOutput -Force
$pageRecords = New-Object 'System.Collections.Generic.List[object]'
$pagePaths = New-Object 'System.Collections.Generic.List[string]'

for ($pageIndex = 0; $pageIndex -lt $pdfDocument.PageCount; $pageIndex++) {
    $pageNumber = $pageIndex + 1
    $pagePath = Assert-PortfolioPdfWorkspacePath (Join-Path $resolvedOutput ('page-{0:D3}.png' -f $pageNumber))
    $pdfPage = $pdfDocument.GetPage($pageIndex)
    $memoryStream = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
    try {
        Wait-PortfolioPdfAction ($pdfPage.RenderToStreamAsync($memoryStream, $renderOptions))
        $pageText = $null
        if ($IncludeOcr) {
            $memoryStream.Seek(0)
            $decoder = Wait-PortfolioPdfOperation ($bitmapDecoderType::CreateAsync($memoryStream)) $bitmapDecoderType
            $softwareBitmap = Wait-PortfolioPdfOperation ($decoder.GetSoftwareBitmapAsync()) $softwareBitmapType
            try {
                $ocrResult = Wait-PortfolioPdfOperation ($ocrEngine.RecognizeAsync($softwareBitmap)) $ocrResultType
                $pageText = $ocrResult.Text
            }
            finally {
                $softwareBitmap.Dispose()
            }
        }

        if ($memoryStream.Size -gt [uint32]::MaxValue) {
            throw ('Rendered page is too large: ' + $pageNumber)
        }
        $dataReader = New-Object Windows.Storage.Streams.DataReader ($memoryStream.GetInputStreamAt(0))
        try {
            $loadedCount = Wait-PortfolioPdfOperation ($dataReader.LoadAsync([uint32]$memoryStream.Size)) ([uint32])
            $pageBytes = New-Object byte[] ([int]$loadedCount)
            $dataReader.ReadBytes($pageBytes)
            [System.IO.File]::WriteAllBytes($pagePath, $pageBytes)
            $null = $dataReader.DetachStream()
        }
        finally {
            $dataReader.Dispose()
        }

        $pagePaths.Add($pagePath)
        $pageRecords.Add([pscustomobject]@{
            page = $pageNumber
            image = $pagePath
            text = $pageText
        })
    }
    finally {
        $memoryStream.Dispose()
        $pdfPage.Dispose()
    }
}

if ($IncludeOcr) {
    $ocrParent = Assert-PortfolioPdfWorkspacePath (Split-Path -Parent $resolvedOcrOutput)
    $null = New-Item -ItemType Directory -Path $ocrParent -Force
    $ocrReport = [pscustomobject]@{
        inputPdf = $resolvedInput
        pageCount = [int]$pdfDocument.PageCount
        method = 'Windows PDF rendering and OCR; text may contain recognition errors'
        pages = $pageRecords.ToArray()
    }
    $reportJson = ConvertTo-Json -InputObject $ocrReport -Depth 6
    $utf8Encoding = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($resolvedOcrOutput, $reportJson + [Environment]::NewLine, $utf8Encoding)
}

Write-Output ('Rendered PDF pages: ' + $pdfDocument.PageCount)
foreach ($renderedPath in $pagePaths) {
    Write-Output $renderedPath
}
if ($IncludeOcr) {
    Write-Output ('OCR report: ' + $resolvedOcrOutput)
}

[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$rootPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$sitePath = Join-Path $rootPath 'site'
$utf8 = New-Object System.Text.UTF8Encoding($false)
function EncodeText($value) { return [Net.WebUtility]::HtmlEncode([string]$value) }
function Para($value) { return '<p>' + (EncodeText $value) + '</p>' }
function ListHtml($values) { return '<ul>' + (($values | ForEach-Object { '<li>' + (EncodeText $_) + '</li>' }) -join '') + '</ul>' }
function ReadJson($path) { return Get-Content -LiteralPath (Join-Path $rootPath $path) -Raw -Encoding UTF8 | ConvertFrom-Json }
function WriteUtf8($path, $text) { [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($path)) | Out-Null; [IO.File]::WriteAllText($path, $text, $utf8) }
function SafeOutput($relative) {
    $path = [IO.Path]::GetFullPath((Join-Path $sitePath $relative))
    if (-not $path.StartsWith($sitePath + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { throw "Invalid output: $relative" }
    return $path
}
$ownerProfile = ReadJson 'content/profile.json'
$artifacts = ReadJson 'content/artifacts.json'
$reflection = ReadJson 'content/reflections.json'
$submission = ReadJson 'content/final-submission.json'
if ($artifacts.Count -ne 4 -or @($artifacts.id | Select-Object -Unique).Count -ne 4) { throw 'Expected four distinct selected artifacts.' }
foreach ($artifact in $artifacts) {
    if ($artifact.id -notmatch '^[a-z0-9-]+$') { throw 'Unsafe artifact ID.' }
    foreach ($field in @('title','problem','contribution','result','demonstrates')) { if ([string]::IsNullOrWhiteSpace($artifact.$field)) { throw "Missing $field for $($artifact.id)" } }
}
$publicFiles = @('assets/styles.css','assets/favicon.svg','assets/submission.css',$submission.cover.src)
foreach ($artifact in $artifacts) {
    $publicFiles += @($artifact.media.src) + @($artifact.evidence.path)
    if ($artifact.secondaryMedia) { $publicFiles += @($artifact.secondaryMedia.src) }
}
$publicFiles = @($publicFiles | Sort-Object -Unique)
[IO.Directory]::CreateDirectory($sitePath) | Out-Null
# Remove stale copies of formerly allowlisted assets from the generated site.
$oldManifestPath = Join-Path $rootPath 'review/build-manifest.json'
if (Test-Path -LiteralPath $oldManifestPath) {
    $previous = ReadJson 'review/build-manifest.json'
    foreach ($relative in $previous.publicFiles) {
        if ($relative -notin $publicFiles) {
            $oldTarget = SafeOutput $relative
            if (Test-Path -LiteralPath $oldTarget -PathType Leaf) {
                Remove-Item -LiteralPath $oldTarget
            }
        }
    }
}
foreach ($relative in $publicFiles) {
    $normalized = ([string]$relative).Replace('\','/')
    if ($normalized -notmatch '^assets/[a-zA-Z0-9_./-]+$' -or $normalized -match '(^|/)\.\.(/|$)') { throw "Invalid public asset path: $relative" }
    $source = Join-Path $rootPath $relative
    $target = SafeOutput $relative
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw "Public asset missing: $relative" }
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target)) | Out-Null
    Copy-Item -LiteralPath $source -Destination $target -Force
}
$layout = Get-Content -LiteralPath (Join-Path $rootPath 'templates/layout.html') -Raw -Encoding UTF8
function Page($path, $title, $description, $base, $body, $courseCurrent = $false) {
    $current = if ($courseCurrent) { ' aria-current="page"' } else { '' }
    $html = $layout.Replace('{{TITLE}}',(EncodeText $title)).Replace('{{DESCRIPTION}}',(EncodeText $description)).Replace('{{BASE}}',$base).Replace('{{COURSE_CURRENT}}',$current).Replace('{{BODY}}',$body)
    if ($html -match '\{\{[A-Z_]+\}\}') { throw "Unresolved template token in $path" }
    WriteUtf8 (SafeOutput $path) $html
}
function WorkRows($base) {
    return (($artifacts | ForEach-Object {
        $a = $_
        '<a class="work-row" href="' + $base + 'artifacts/' + (EncodeText $a.id) + '/index.html"><span class="work-number">' + ('{0:D2}' -f [int]$a.number) + '</span><img class="work-thumb" src="' + $base + (EncodeText $a.media.src) + '" alt="" loading="lazy" width="160" height="103"><div><h3>' + (EncodeText $a.title) + '</h3><p>' + (EncodeText $a.summary) + '</p><div class="meta">' + (EncodeText $a.milestone) + ' &nbsp;/&nbsp; FALL 2026</div></div><span class="row-arrow" aria-hidden="true">&#8599;</span></a>'
    }) -join '')
}
function AiDisclosure() { return '<div class="disclosure"><strong>AI disclosure</strong><p>' + (EncodeText $reflection.ai.disclosure) + '</p></div>' }
$homeBody = @'
<div class="container">
<section class="hero" aria-labelledby="home-title">
<div><p class="eyebrow"><span class="dot"></span>BYU / COMPUTER ENGINEERING STUDENT</p><h1 id="home-title">Joshua<br>Svenson.</h1><p class="intro-copy">{{INTRO}}</p><div class="actions"><a class="button" href="ecen340/index.html">Explore my work <span aria-hidden="true">&#8599;</span></a><a class="text-link" href="ecen340/index.html#design-journey">Read the Design Journey</a></div><div class="hero-meta"><span>Expected graduation 2028</span><span>Systems engineering interest</span></div></div>
<figure class="hero-figure"><img src="{{COVER_SRC}}" alt="{{COVER_ALT}}" fetchpriority="high"><figcaption>{{COVER_CAPTION}}</figcaption></figure>
</section>
<section class="work-section" id="work" aria-labelledby="work-title"><div class="section-top"><div><p class="eyebrow">Selected engineering work</p><h2 id="work-title">Circuit design projects</h2></div><a class="section-link" href="ecen340/index.html">View the EC EN 340 collection &#8599;</a></div><div class="work-list">{{WORK}}</div></section>
</div>
<section class="about-section" id="about" aria-labelledby="about-title"><div class="container about-grid"><div><p class="eyebrow">About</p><h2 id="about-title">About me</h2></div><div class="about-copy"><p>{{ABOUT}}</p><dl class="fact-list"><div class="fact-row"><dt>Education</dt><dd>Brigham Young University</dd></div><div class="fact-row"><dt>Program</dt><dd>Computer Engineering</dd></div><div class="fact-row"><dt>Graduation</dt><dd>Planned for 2028</dd></div><div class="fact-row"><dt>Direction</dt><dd>Interested in systems engineering</dd></div></dl></div></div></section>
'@
$homeBody = $homeBody.Replace('{{INTRO}}',(EncodeText $ownerProfile.introduction)).Replace('{{ABOUT}}',(EncodeText $ownerProfile.about)).Replace('{{WORK}}',(WorkRows '')).Replace('{{COVER_SRC}}',(EncodeText $submission.cover.src)).Replace('{{COVER_ALT}}',(EncodeText $submission.cover.alt)).Replace('{{COVER_CAPTION}}',(EncodeText $submission.cover.caption))
Page 'index.html' 'Joshua Svenson | Computer Engineering' 'Joshua Svenson, BYU computer engineering student. Circuit modeling, measurement, and PCB design with original engineering evidence.' '' $homeBody
$journeyParagraphs = ($reflection.paragraphs | ForEach-Object { Para $_ }) -join ''
$aimParagraphs = ($reflection.aims | ForEach-Object { '<h3>' + (EncodeText $_.name) + '</h3>' + (Para $_.paragraph) }) -join ''
$course = @'
<div class="container">
<header class="page-head"><div class="breadcrumb"><a href="../index.html">Home</a><span aria-hidden="true">/</span><span>EC EN 340</span></div><p class="eyebrow">Course collection / Fall 2026</p><h1>Electronic Circuit Design</h1><p class="intro-copy">Laser tag receiver design and testing, the PCB reroute, and transmitter LED characterization.</p><div class="course-meta"><span>Joshua Svenson</span><span>EC EN 340 / Final Portfolio</span><span>{{DATE}}</span></div></header>
<nav class="course-nav" aria-label="Collection navigation"><a href="#artifacts">Four artifacts</a><a href="#design-journey">Design Journey</a><a href="#byu-aim">BYU Aims</a><a href="#revision">Revision</a><a href="../review.html">Final portfolio for print &#8599;</a></nav>
<section class="course-artifacts" id="artifacts" aria-labelledby="artifacts-title"><p class="section-label" id="artifacts-title">Selected work</p><div class="work-list">{{WORK}}</div></section>
<section class="journey-section" id="design-journey" aria-labelledby="journey-title"><div><p class="eyebrow">Learning and reflection</p><h2 id="journey-title">Design Journey</h2></div><div class="journey-copy">{{JOURNEY}}<div class="next-step"><strong>Next step</strong><p>{{NEXT}}</p></div></div></section>
<section class="journey-section" id="byu-aim" aria-labelledby="aim-title"><div><h2 id="aim-title">BYU Aims</h2></div><div class="journey-copy">{{AIMS}}<p class="small"><a href="{{AIM_URL}}">{{AIM_SOURCE}}</a></p></div></section>
<section class="readiness-section" id="revision" aria-labelledby="revision-title"><p class="eyebrow">Review and revision</p><h2 id="revision-title">{{REVISION_TITLE}}</h2><p>{{REVISION}}</p>{{AI}}</section>
</div>
'@
$course = $course.Replace('{{WORK}}',(WorkRows '../')).Replace('{{JOURNEY}}',$journeyParagraphs).Replace('{{NEXT}}',(EncodeText $reflection.nextStep)).Replace('{{DATE}}',(EncodeText $submission.date)).Replace('{{AIMS}}',$aimParagraphs).Replace('{{AIM_URL}}',(EncodeText $reflection.aimSource.url)).Replace('{{AIM_SOURCE}}',(EncodeText $reflection.aimSource.title)).Replace('{{REVISION_TITLE}}',(EncodeText $reflection.revision.heading)).Replace('{{REVISION}}',(EncodeText $reflection.revision.paragraph)).Replace('{{AI}}',(AiDisclosure))
Page 'ecen340/index.html' 'EC EN 340 | Joshua Svenson' 'Four original EC EN 340 engineering records: receiver simulation, breadboard testing, PCB layout, and LED characterization.' '../' $course $true
for ($i = 0; $i -lt $artifacts.Count; $i++) {
    $a = $artifacts[$i]
    $links = (($a.evidence | ForEach-Object { '<li><a class="evidence-link" href="../../' + (EncodeText $_.path) + '">' + (EncodeText $_.label) + ' &#8599;</a><span class="small">' + (EncodeText $_.kind) + '</span></li>' }) -join '')
    $artifactBody = '<div class="container"><header class="page-head"><div class="breadcrumb"><a href="../../index.html">Home</a><span>/</span><a href="../../ecen340/index.html">EC EN 340</a><span>/</span><span>Artifact ' + (EncodeText $a.number) + '</span></div><p class="eyebrow">' + (EncodeText $a.milestone) + ' / FALL 2026</p><h1>' + (EncodeText $a.title) + '</h1><p class="intro-copy">' + (EncodeText $a.result) + '</p></header><div class="artifact-layout"><article class="artifact-main" aria-label="Engineering explanation"><figure class="evidence-figure"><img src="../../' + (EncodeText $a.media.src) + '" alt="' + (EncodeText $a.media.alt) + '"><figcaption>' + (EncodeText $a.media.caption) + '</figcaption></figure>'
    foreach ($pair in @(@('The problem','problem'),@('My contribution','contribution'))) {
        $artifactBody += '<section class="artifact-section"><h2>' + $pair[0] + '</h2>' + (Para $a.($pair[1])) + '</section>'
    }
    $artifactBody += '<section class="artifact-section"><h2>What I learned</h2>' + (Para $a.learning) + '</section><details><summary>Engineering approach and limitations</summary><h3>Approach</h3>' + (ListHtml $a.approach) + '<h3>Limitations</h3>' + (ListHtml $a.limitations) + '</details></article><aside class="artifact-sidebar" aria-label="Source evidence"><div class="sidebar-block"><h2>Original work &amp; evidence</h2><ul>' + $links + '</ul></div><div class="sidebar-block"><h2>Verification</h2><p>' + (EncodeText $a.verification) + '</p></div><div class="sidebar-block"><h2>Next step</h2><p>' + (EncodeText $a.nextStep) + '</p></div></aside></div><nav class="artifact-pagination" aria-label="Artifact navigation"><a href="../../ecen340/index.html">&#8592; Back to collection</a>'
    if ($i -lt $artifacts.Count - 1) { $next = $artifacts[$i + 1]; $artifactBody += '<a href="../' + (EncodeText $next.id) + '/index.html">Next: ' + (EncodeText $next.title) + ' &#8594;</a>' }
    else { $artifactBody += '<a href="../../ecen340/index.html#design-journey">Read the Design Journey &#8594;</a>' }
    $artifactBody += '</nav></div>'
    Page ('artifacts/' + $a.id + '/index.html') ($a.title + ' | Joshua Svenson') $a.summary '../../' $artifactBody
}
$submissionPython = 'C:\Program Files\KiCad\9.0\bin\python.exe'
if (-not (Test-Path -LiteralPath $submissionPython)) { throw 'Python is required to build the submission view.' }
& $submissionPython -B (Join-Path $PSScriptRoot 'build-submission.py')
if ($LASTEXITCODE -ne 0) { throw 'Submission view generation failed.' }
$manifest = [ordered]@{contentDate=$submission.dateISO; artifactIds=@($artifacts.id); publicFiles=$publicFiles; pages=@('index.html','ecen340/index.html','review.html') + @($artifacts | ForEach-Object {'artifacts/' + $_.id + '/index.html'}); source='Approved public subset; Resources and internal records excluded'; submitted=$false}
WriteUtf8 (Join-Path $rootPath 'review/build-manifest.json') ($manifest | ConvertTo-Json -Depth 8)
Write-Output "Built 7 pages and $($publicFiles.Count) allowlisted assets in $sitePath"

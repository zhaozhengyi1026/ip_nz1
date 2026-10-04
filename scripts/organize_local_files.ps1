param(
    [Parameter(Mandatory=$true)][string]$Receipt,
    [switch]$Apply
)
$ErrorActionPreference = 'Stop'
$projectRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$rootPrefix = $projectRoot.TrimEnd('\') + '\'
$receiptPath = [System.IO.Path]::GetFullPath((Join-Path $projectRoot $Receipt))
$adminPrefix = (Join-Path $projectRoot 'Temp\admin').TrimEnd('\') + '\'
if (-not $receiptPath.StartsWith($adminPrefix, [StringComparison]::OrdinalIgnoreCase)) { throw 'Receipt must be within workspace Temp/admin' }
if (Test-Path -LiteralPath $receiptPath) { throw 'Receipt already exists; refusing overwrite' }
$pairs = [System.Collections.Generic.List[object]]::new()
$annotation = Join-Path $projectRoot 'failure_review_annotations_hidden_labels.csv'
if (Test-Path -LiteralPath $annotation -PathType Leaf) {
    $pairs.Add(@{source=$annotation; target=(Join-Path $projectRoot 'data\human_reviews\incoming\failure_review_annotations_hidden_labels.csv')})
}
foreach ($origin in @('Temp','.tools')) {
    foreach ($bundle in (Get-ChildItem -LiteralPath (Join-Path $projectRoot $origin) -File -Filter '*.bundle')) {
        $filename = if ($origin -eq '.tools') { 'tools_' + $bundle.Name } else { $bundle.Name }
        $pairs.Add(@{source=$bundle.FullName; target=(Join-Path $projectRoot ('Temp\archives\git-bundles\' + $filename))})
    }
}
# Resolve and check EVERY target before the first move; only regular named files.
foreach ($pair in $pairs) {
    $pair.source = [System.IO.Path]::GetFullPath($pair.source)
    $pair.target = [System.IO.Path]::GetFullPath($pair.target)
    if (-not $pair.source.StartsWith($rootPrefix,[StringComparison]::OrdinalIgnoreCase) -or
        -not $pair.target.StartsWith($rootPrefix,[StringComparison]::OrdinalIgnoreCase)) { throw 'Move leaves project workspace' }
    if (-not (Test-Path -LiteralPath $pair.source -PathType Leaf)) { throw 'Source is not a regular file' }
    if ((Get-Item -LiteralPath $pair.source).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Links are not move candidates' }
    if (Test-Path -LiteralPath $pair.target) { throw ('Target exists: ' + $pair.target) }
    $pair.bytes = (Get-Item -LiteralPath $pair.source).Length
    $pair.sha256_before = (Get-FileHash -LiteralPath $pair.source -Algorithm SHA256).Hash.ToLowerInvariant()
    $pair.status = 'planned'
}
$failure = $null
try {
    if ($Apply) {
        foreach ($pair in $pairs) {
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $pair.target) | Out-Null
            Move-Item -LiteralPath $pair.source -Destination $pair.target
            $pair.status = 'moved'
            $pair.sha256_after = (Get-FileHash -LiteralPath $pair.target -Algorithm SHA256).Hash.ToLowerInvariant()
            if ($pair.sha256_after -ne $pair.sha256_before) { throw 'Post-move SHA mismatch' }
            $pair.status = 'moved_verified'
        }
    }
} catch {
    $failure = $_.Exception.Message
} finally {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $receiptPath) | Out-Null
    $report = @{created_at=[DateTimeOffset]::Now.ToString('o'); applied=[bool]$Apply; deleted_files=0;
        failure=$failure; moves=@($pairs.ToArray()); moved_files=@($pairs | Where-Object {$_.status -eq 'moved_verified'}).Count}
    # This is a generated migration receipt, not an edit of a source file.
    $report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $receiptPath -Encoding UTF8
    Write-Output ('Candidates: {0}; moved and SHA-verified: {1}; deleted: 0' -f $pairs.Count,$report.moved_files)
}
if ($failure) { throw $failure }

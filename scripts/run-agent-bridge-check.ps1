param(
    [string]$RepoRoot = "C:\Users\anton\Projects\agent-bridge",
    [string]$ReportPath = "C:\Users\anton\Projects\agent-bridge\.pad-backup\last-check.txt"
)
$ErrorActionPreference = "Stop"
Set-Location $RepoRoot
$pythonExe = if (Test-Path "$RepoRoot\.venv\Scripts\python.exe") { "$RepoRoot\.venv\Scripts\python.exe" } else { "python" }
$head = (git rev-parse --short HEAD).Trim()
$pytestOut = (& $pythonExe -m pytest -q 2>&1 | Out-String).Trim()
$summary = ($pytestOut -split "\r?\n")[-1].Trim()
$report = @(
    "# AGENT BRIDGE CHECK",
    "Branch: " + (git rev-parse --abbrev-ref HEAD).Trim(),
    "HEAD: $head",
    "Pytest: $summary"
) -join "`n"
Set-Content -Path $ReportPath -Value $report -Encoding UTF8
Set-Clipboard -Value $report
Write-Host $report -ForegroundColor Green

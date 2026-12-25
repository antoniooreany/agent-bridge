param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArgs
)

if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Cyan
    python -m venv .venv
}

# Fix pywinpty build on Python 3.14
$env:PYO3_USE_ABI3_FORWARD_COMPATIBILITY="1"

# Install dependencies silently
.venv\Scripts\pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "Failed to install dependencies." -ForegroundColor Red
    exit 1
}

if ($CommandArgs.Count -gt 0 -and $CommandArgs[0] -eq "test") {
    .venv\Scripts\pytest
} else {
    # Run the CLI passing all arguments
    .venv\Scripts\python -m agent_bridge.cli @CommandArgs
}

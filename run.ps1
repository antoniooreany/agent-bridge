param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArgs
)

if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Cyan
    python -m venv .venv
}

# Install dependencies silently
.venv\Scripts\pip install -q -r requirements.txt

if ($CommandArgs.Count -gt 0 -and $CommandArgs[0] -eq "test") {
    .venv\Scripts\pytest
} else {
    # Run the CLI passing all arguments
    .venv\Scripts\python -m agent_bridge.cli @CommandArgs
}

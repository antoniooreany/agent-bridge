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

# Run the CLI passing all arguments
.venv\Scripts\python -m agent_bridge.cli @CommandArgs

[CmdletBinding()]
param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
& $Python scripts/generate_demo.py
exit $LASTEXITCODE

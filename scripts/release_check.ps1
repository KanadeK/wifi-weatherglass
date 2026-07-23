[CmdletBinding()]
param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
& $Python scripts/release_check.py
exit $LASTEXITCODE

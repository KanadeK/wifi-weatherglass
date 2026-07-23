[CmdletBinding()]
param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"

& $Python scripts/verify.py
exit $LASTEXITCODE

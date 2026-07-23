[CmdletBinding()]
param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
& $Python scripts/package_release.py
exit $LASTEXITCODE

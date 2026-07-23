[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CollectorArguments
)

$ErrorActionPreference = "Stop"
$Python = if ($env:WIFI_WEATHERGLASS_PYTHON) {
    $env:WIFI_WEATHERGLASS_PYTHON
} else {
    "python"
}

& $Python -m wifi_weatherglass.cli collect @CollectorArguments
exit $LASTEXITCODE

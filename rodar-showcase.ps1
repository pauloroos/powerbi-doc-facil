$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

$env:PBDOC_UI_QUERY = "mock=site"
try {
    & (Join-Path $projectRoot "rodar-local.ps1")
} finally {
    Remove-Item Env:PBDOC_UI_QUERY -ErrorAction SilentlyContinue
}

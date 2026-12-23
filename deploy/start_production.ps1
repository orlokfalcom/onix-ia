# ONIX v6.0 — Script Oficial de Inicialização em Produção (Windows)
param(
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8765,
    [switch]$Strict,
    [switch]$BackupOnStart = $true
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

Write-Host "[ONIX v6.0] Executando preflight de produção..." -ForegroundColor Cyan
$argsList = @("onix\run_production.py", "--host", $BindHost, "--port", "$Port")
if ($Strict) { $argsList += "--strict" }
if ($BackupOnStart) { $argsList += "--backup-on-start" }

& py -3 @argsList
exit $LASTEXITCODE

# Stores one key for one Agent without showing it on screen.
#
# You run this yourself, in a PowerShell window, so the key is typed by you and seen by nobody else:
#
#   pwsh "<this repository>\joybot-engine\set-agent-key.ps1" -Agent frank -Name AGENTMAIL_API_KEY -DataFolder "<the data folder>"
#
# It asks for the key with hidden typing and hands it to Hermes's own command, which keeps it
# in that Agent's key file the way Hermes keeps every key. Nothing is printed but "Saved".
[CmdletBinding()]
param(
    # The Agent's id as the engine knows it: default (Stella), frank, shema, ...
    [Parameter(Mandatory = $true)][string]$Agent,
    # The key's name, in capitals, as the tool that uses it expects it.
    [Parameter(Mandatory = $true)][ValidatePattern('^[A-Z][A-Z0-9_]{2,63}$')][string]$Name,
    # The data folder. The one this window is already set to unless another is given.
    [string]$DataFolder = $env:HERMES_HOME
)
$ErrorActionPreference = 'Stop'
if (-not $DataFolder) { throw 'Give the data folder with -DataFolder, or set HERMES_HOME first.' }

$fork = Split-Path $PSScriptRoot -Parent
$env:HERMES_HOME = $DataFolder
$env:HERMES_RUNTIME_DIR = Join-Path $DataFolder 'tools'
Set-Location $fork
. .\activate.ps1 *> $null

$typed = Read-Host "Paste the $Name for $Agent and press Enter (it will not be shown)" -AsSecureString
$key = [System.Net.NetworkCredential]::new('', $typed).Password.Trim()

if (-not $key) {
    Write-Host 'Nothing was typed. Nothing was saved.'
    exit 1
}

$who = if ($Agent -eq 'default') { @() } else { @('--profile', $Agent) }
# Hermes prints where it saved, never the key. Its output is dropped all the same.
& python -m hermes_cli.main @who config set $Name $key *> $null
$saved = $LASTEXITCODE -eq 0
$key = $null
$typed = $null

if ($saved) {
    Write-Host "Saved for $Agent."
} else {
    Write-Host "Hermes did not accept it. Nothing was saved for $Agent."
    exit 1
}

<#
load_env.ps1 — copy %USERPROFILE%\.yamato_env into project .env (Windows PowerShell)
Usage:
  .\scripts\load_env.ps1        # copy C:\Users\You\.yamato_env -> .\.env
  .\scripts\load_env.ps1 -Init  # create %USERPROFILE%\.yamato_env from .env.example for editing
#>
param(
    [switch]$Init
)

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Definition | Split-Path -Parent
$HomeEnv = Join-Path $env:USERPROFILE ".yamato_env"
$TargetEnv = Join-Path $ProjectRoot ".env"
$ExampleEnv = Join-Path $ProjectRoot ".env.example"

function Create-Interactive {
    if (Test-Path $HomeEnv) {
        Write-Host "$HomeEnv already exists. Opening for editing..."
        notepad $HomeEnv
        return
    }
    if (Test-Path $ExampleEnv) {
        Write-Host "Creating $HomeEnv from $ExampleEnv (please fill real values)"
        Copy-Item $ExampleEnv $HomeEnv
        notepad $HomeEnv
    } else {
        Write-Host "No $ExampleEnv found. Creating empty $HomeEnv"
        New-Item -Path $HomeEnv -ItemType File -Force | Out-Null
        notepad $HomeEnv
    }
}

if ($Init) {
    Create-Interactive
    return
}

if (-not (Test-Path $HomeEnv)) {
    Write-Host "No $HomeEnv found. Create it interactively with:`n  .\scripts\load_env.ps1 -Init" -ForegroundColor Yellow
    exit 2
}

Copy-Item -Path $HomeEnv -Destination $TargetEnv -Force
# Try to make file readable only by owner (best-effort on Windows)
try { icacls $TargetEnv /inheritance:r /grant:r "$($env:USERNAME):(R,W)" } catch {}
Write-Host "Copied $HomeEnv -> $TargetEnv"

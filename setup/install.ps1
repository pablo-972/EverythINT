# Installs EvINT on Windows: the Python environment, Ollama and the models of
# ai.toml. Safe to run again: it skips what is already done.
$ErrorActionPreference = "Stop"

$RootPath = Split-Path -Parent $PSScriptRoot
$VenvPath = Join-Path $RootPath ".venv"
$VenvPython = Join-Path $VenvPath "Scripts\python.exe"
$WorkPath = Join-Path $RootPath ".evint"
$DownloadPath = Join-Path $WorkPath "downloads"
$OllamaLogPath = Join-Path $WorkPath "logs\ollama.log"

$PythonVersion = "3.12"
$OllamaInstallerUrl = "https://ollama.com/download/OllamaSetup.exe"
$OllamaUrl = "http://localhost:11434"
# Where the installer puts it, for this session: PATH is not reloaded.
$OllamaFolder = Join-Path $env:LOCALAPPDATA "Programs\Ollama"
# Seconds to wait for Ollama after starting it.
$OllamaWait = 30


function Main {
    Set-Location $RootPath

    Test-Python
    New-Venv
    Install-Requirements
    Install-Ollama
    Start-Ollama
    Install-Models

    Write-Host "done: activate it with '.venv\Scripts\Activate.ps1'"
}


function Test-Python {
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
        Fail "python not found: install Python $PythonVersion or later"
    }

    python -c "import sys; sys.exit(sys.version_info < (3, 12))"
    if ($LASTEXITCODE -ne 0) {
        Fail "python is older than $PythonVersion"
    }
}

function New-Venv {
    if (Test-Path $VenvPython) {
        Write-Host "virtual environment: already in .venv"
        return
    }

    Write-Host "virtual environment: creating .venv"
    python -m venv $VenvPath
    Assert-Success "cannot create .venv"
}

function Install-Requirements {
    Write-Host "dependencies: installing requirements.txt"
    & $VenvPython -m pip install --quiet --upgrade pip
    Assert-Success "cannot upgrade pip"
    & $VenvPython -m pip install --quiet -r requirements.txt
    Assert-Success "cannot install requirements.txt"
}

function Install-Ollama {
    Add-OllamaToPath
    if (Get-Command ollama -ErrorAction SilentlyContinue) {
        Write-Host "ollama: already installed"
        return
    }

    Write-Host "ollama: installing it, with the official installer"
    New-Item -ItemType Directory -Force -Path $DownloadPath | Out-Null
    $installer = Join-Path $DownloadPath "OllamaSetup.exe"
    Get-File $OllamaInstallerUrl $installer
    Start-Process -FilePath $installer -Wait

    Add-OllamaToPath
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        Fail "ollama is not installed: run the installer again"
    }
}

function Start-Ollama {
    if (Test-OllamaRunning) {
        Write-Host "ollama: already running"
        return
    }

    Write-Host "ollama: starting it, with its log in .evint\logs\ollama.log"
    New-Item -ItemType Directory -Force -Path (Split-Path $OllamaLogPath) | Out-Null
    Start-Process -FilePath ollama -ArgumentList "serve" -WindowStyle Hidden `
        -RedirectStandardError $OllamaLogPath

    $waited = 0
    while (-not (Test-OllamaRunning)) {
        if ($waited -ge $OllamaWait) {
            Fail "ollama did not start in $OllamaWait seconds: see its log"
        }
        Start-Sleep -Seconds 1
        $waited++
    }
}

function Install-Models {
    Write-Host "models: pulling those of ai.toml"
    & $VenvPython main.py models pull
    Assert-Success "cannot pull the models"
}


# Into a .part file first, so that a cut download is never used.
function Get-File($Url, $Target) {
    $part = "$Target.part"
    Invoke-WebRequest -Uri $Url -OutFile $part -UseBasicParsing
    Move-Item -Force $part $Target
}

function Add-OllamaToPath {
    if ((Test-Path $OllamaFolder) -and ($env:PATH -notlike "*$OllamaFolder*")) {
        $env:PATH = "$OllamaFolder;$env:PATH"
    }
}

function Test-OllamaRunning {
    try {
        Invoke-WebRequest -Uri $OllamaUrl -UseBasicParsing -TimeoutSec 2 | Out-Null
        return $true
    }
    catch {
        return $false
    }
}

# Programs do not stop the script when they fail: their exit code says it.
function Assert-Success($Message) {
    if ($LASTEXITCODE -ne 0) {
        Fail $Message
    }
}

function Fail($Message) {
    Write-Host "error: $Message" -ForegroundColor Red
    exit 1
}


Main

# Installs EvINT on Windows: the Python environment, subfinder, Chromium,
# Ollama and the models of ai.toml. Safe to run again: it skips what is
# already done.
$ErrorActionPreference = "Stop"


# --- Configuration ---------------------------------------------------------

$RootPath = Split-Path -Parent $PSScriptRoot
$WorkPath = Join-Path $RootPath ".evint"
# Only while it installs: removed at the end.
$DownloadPath = Join-Path $WorkPath "downloads"
$BinPath = Join-Path $WorkPath "bin"
# The files each program writes go in its folder here, not in the profile.
$ToolsPath = Join-Path $WorkPath "tools"

$PythonVersion = "3.12"
$VenvPath = Join-Path $RootPath ".venv"
$VenvPython = Join-Path $VenvPath "Scripts\python.exe"

# Also in deploy/Dockerfile.evint and setup/install.sh.
$SubfinderVersion = "2.17.0"
$SubfinderUrl = "https://github.com/projectdiscovery/subfinder/releases/download/v$SubfinderVersion"
$SubfinderPath = Join-Path $BinPath "subfinder.exe"
$SubfinderHome = Join-Path $ToolsPath "subfinder"

# Not in the profile. Its version is the one of the Playwright installed.
$BrowsersPath = Join-Path $WorkPath "browsers"

$OllamaInstallerUrl = "https://ollama.com/download/OllamaSetup.exe"
$OllamaUrl = "http://localhost:11434"
$OllamaLogPath = Join-Path $WorkPath "logs\ollama.log"
# Where the installer puts it, for this session: PATH is not reloaded.
$OllamaFolder = Join-Path $env:LOCALAPPDATA "Programs\Ollama"
# Seconds to wait for Ollama after starting it.
$OllamaWait = 30


# --- Main ------------------------------------------------------------------

function Main {
    Set-Location $RootPath

    Test-Python
    New-Venv
    Install-Requirements
    Install-Subfinder
    Install-Chromium
    Install-Ollama
    Start-Ollama
    Install-Models
    Remove-Downloads

    Write-Host "done: activate it with '.venv\Scripts\Activate.ps1'"
}


# --- Python ----------------------------------------------------------------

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


# --- Subfinder -------------------------------------------------------------

function Install-Subfinder {
    if (Test-Subfinder) {
        Write-Host "subfinder: already installed, version $SubfinderVersion"
        return
    }

    Write-Host "subfinder: installing version $SubfinderVersion in .evint\bin"
    $arch = Get-Architecture
    $archiveName = "subfinder_${SubfinderVersion}_windows_$arch.zip"
    $checksumsName = "subfinder_${SubfinderVersion}_checksums.txt"
    $archive = Join-Path $DownloadPath $archiveName
    $checksums = Join-Path $DownloadPath $checksumsName
    $unpacked = Join-Path $DownloadPath "subfinder_$SubfinderVersion"

    New-Item -ItemType Directory -Force -Path $DownloadPath, $BinPath | Out-Null
    Get-File "$SubfinderUrl/$archiveName" $archive
    Get-File "$SubfinderUrl/$checksumsName" $checksums
    Assert-Checksum $archive $checksums

    Expand-Archive -Path $archive -DestinationPath $unpacked -Force
    $part = "$SubfinderPath.part"
    Copy-Item -Force (Join-Path $unpacked "subfinder.exe") $part
    Move-Item -Force $part $SubfinderPath
}

function Test-Subfinder {
    if (-not (Test-Path $SubfinderPath)) {
        return $false
    }

    $output = Invoke-Subfinder "-version"
    return $output -like "*v$SubfinderVersion*"
}

# With its files in .evint\tools\subfinder, not in the profile folder: it
# adds its own name to APPDATA.
# Its output as text.
function Invoke-Subfinder {
    New-Item -ItemType Directory -Force -Path $SubfinderHome | Out-Null
    $saved = $env:USERPROFILE, $env:APPDATA
    $env:USERPROFILE = $SubfinderHome
    $env:APPDATA = $ToolsPath
    # It logs to stderr, which would stop the script.
    $ErrorActionPreference = "Continue"
    try {
        return & $SubfinderPath @args 2>&1 | Out-String
    }
    finally {
        $env:USERPROFILE, $env:APPDATA = $saved
    }
}

# As the releases of Go name it.
function Get-Architecture {
    switch ($env:PROCESSOR_ARCHITECTURE) {
        "AMD64" { return "amd64" }
        "ARM64" { return "arm64" }
        default { Fail "no subfinder for $env:PROCESSOR_ARCHITECTURE" }
    }
}


# --- Chromium --------------------------------------------------------------

# With its window: Playwright skips it if it is already there.
function Install-Chromium {
    Write-Host "chromium: installing it in .evint\browsers"
    $saved = $env:PLAYWRIGHT_BROWSERS_PATH
    $env:PLAYWRIGHT_BROWSERS_PATH = $BrowsersPath
    try {
        & $VenvPython -m playwright install --no-shell chromium
        Assert-Success "cannot install Chromium"
    }
    finally {
        $env:PLAYWRIGHT_BROWSERS_PATH = $saved
    }
}


# --- Ollama ----------------------------------------------------------------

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

function Test-OllamaRunning {
    try {
        Invoke-WebRequest -Uri $OllamaUrl -UseBasicParsing -TimeoutSec 2 | Out-Null
        return $true
    }
    catch {
        return $false
    }
}

function Add-OllamaToPath {
    if ((Test-Path $OllamaFolder) -and ($env:PATH -notlike "*$OllamaFolder*")) {
        $env:PATH = "$OllamaFolder;$env:PATH"
    }
}


# --- Models ----------------------------------------------------------------

function Install-Models {
    Write-Host "models: pulling those of ai.toml"
    & $VenvPython main.py models pull
    Assert-Success "cannot pull the models"
}


# --- Downloads -------------------------------------------------------------

# Into a .part file first, so that a cut download is never used.
function Get-File($Url, $Target) {
    $part = "$Target.part"
    Invoke-WebRequest -Uri $Url -OutFile $part -UseBasicParsing
    Move-Item -Force $part $Target
}

# The file against the checksums of its release.
function Assert-Checksum($File, $Checksums) {
    $name = Split-Path -Leaf $File
    $expected = $null
    foreach ($line in Get-Content $Checksums) {
        $hash, $lineName = $line -split "\s+", 2
        if ($lineName -eq $name) {
            $expected = $hash
        }
    }
    if (-not $expected) {
        Fail "no checksum of $name in $(Split-Path -Leaf $Checksums)"
    }

    # -ne ignores case: Get-FileHash writes it in capitals.
    $actual = (Get-FileHash -Algorithm SHA256 $File).Hash
    if ($actual -ne $expected) {
        Fail "wrong checksum of ${name}: download it again"
    }
}

function Remove-Downloads {
    if (-not (Test-Path $DownloadPath)) {
        return
    }

    Write-Host "downloads: removing .evint\downloads, no longer needed"
    Remove-Item -Recurse -Force $DownloadPath
}


# --- Errors ----------------------------------------------------------------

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

param(
    [string]$Version = "1.0.0",
    [switch]$SkipFrontend,
    [switch]$SkipInstaller
)

$ErrorActionPreference = "Stop"

$OasRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$DistRoot = Join-Path $OasRoot "dist"
$StageDir = Join-Path $DistRoot "OAS"
$VenvPython = Join-Path $OasRoot ".venv\Scripts\python.exe"
$IconPath = Join-Path $OasRoot "deploy\launcher\logo.ico"

function Invoke-Robocopy {
    param(
        [string]$Source,
        [string]$Destination,
        [string[]]$ExtraArgs = @()
    )
    if (-not (Test-Path $Source)) {
        throw "Source directory not found: $Source"
    }
    New-Item -ItemType Directory -Force -Path $Destination | Out-Null
    $argsList = @($Source, $Destination, "/E", "/NFL", "/NDL", "/NJH", "/NJS", "/NC", "/NS", "/NP", "/R:2", "/W:1") + $ExtraArgs
    & robocopy @argsList | Out-Null
    if ($LASTEXITCODE -ge 8) {
        throw "robocopy failed ($LASTEXITCODE): $Source -> $Destination"
    }
}

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " OAS Desktop & Installer Build Pipeline " -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "OAS Root : $OasRoot"
Write-Host "Version  : $Version"

# 1. Build Vue frontend
if (-not $SkipFrontend) {
    Write-Host "`n[1/5] Building Vue frontend -> module/server/web/ui ..." -ForegroundColor Yellow
    Push-Location (Join-Path $OasRoot "frontend")
    try {
        if (-not (Test-Path "node_modules")) {
            npm install
            if ($LASTEXITCODE -ne 0) { throw "npm install failed" }
        }
        npm run build
        if ($LASTEXITCODE -ne 0) { throw "npm run build failed" }
    } finally {
        Pop-Location
    }
} else {
    Write-Host "`n[1/5] Skipped frontend build (-SkipFrontend)" -ForegroundColor DarkGray
}

# 2. Prepare clean staging dir
Write-Host "`n[2/5] Preparing staging directory: $StageDir ..." -ForegroundColor Yellow
if (Test-Path $StageDir) {
    Remove-Item -Recurse -Force $StageDir
}
New-Item -ItemType Directory -Force -Path $StageDir | Out-Null

# 3. Compile native OAS.exe launcher via built-in .NET csc.exe
Write-Host "`n[3/5] Compiling native launcher OAS.exe ..." -ForegroundColor Yellow
$CscExe = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (-not (Test-Path $CscExe)) {
    throw "csc.exe not found at $CscExe"
}
$LauncherCs = Join-Path $PSScriptRoot "launcher\OASLauncher.cs"
$LauncherExe = Join-Path $StageDir "OAS.exe"
$CscArgs = @(
    "/nologo",
    "/optimize+",
    "/target:winexe",
    "/platform:x64",
    "/reference:System.Windows.Forms.dll",
    "/out:$LauncherExe"
)
if (Test-Path $IconPath) {
    $CscArgs += "/win32icon:$IconPath"
}
$CscArgs += $LauncherCs
& $CscExe @CscArgs
if ($LASTEXITCODE -ne 0) { throw "csc.exe failed compiling OAS.exe" }
Write-Host "Built: $LauncherExe"

# 4. Assemble standalone Python runtime + OAS app files
Write-Host "`n[4/5] Assembling standalone Python runtime & OAS assets ..." -ForegroundColor Yellow
if (-not (Test-Path $VenvPython)) {
    throw "Virtualenv python not found: $VenvPython"
}
$BasePrefix = (& $VenvPython -c "import sys; print(sys.base_prefix)").Trim()
$SitePackages = Join-Path $OasRoot ".venv\Lib\site-packages"
$RuntimeDir = Join-Path $StageDir "runtime"

Write-Host "  - Copying base Python runtime from: $BasePrefix"
Invoke-Robocopy $BasePrefix $RuntimeDir @("/XD", "tcl", "Tools", "Doc", "include", "libs", "test", "__pycache__", "site-packages")

Write-Host "  - Copying venv site-packages ..."
Invoke-Robocopy $SitePackages (Join-Path $RuntimeDir "Lib\site-packages") @("/XD", "__pycache__", "tests", "test", "pip", "pip-*", "_pytest", "pytest", "pytest-*")

Write-Host "  - Copying OAS application code & assets ..."
foreach ($entryFile in @("desktop_app.py", "server.py", "script.py", "LICENSE")) {
    $srcFile = Join-Path $OasRoot $entryFile
    if (Test-Path $srcFile) {
        Copy-Item -Path $srcFile -Destination $StageDir -Force
    }
}

# Copy module/ (exclude legacy PySide6/QML module/gui to keep bundle clean)
Invoke-Robocopy (Join-Path $OasRoot "module") (Join-Path $StageDir "module") @("/XD", "__pycache__", "gui")
Invoke-Robocopy (Join-Path $OasRoot "tasks") (Join-Path $StageDir "tasks") @("/XD", "__pycache__")
Invoke-Robocopy (Join-Path $OasRoot "assets") (Join-Path $StageDir "assets")
Invoke-Robocopy (Join-Path $OasRoot "bin") (Join-Path $StageDir "bin")
Invoke-Robocopy (Join-Path $OasRoot "deploy") (Join-Path $StageDir "deploy") @("/XD", "__pycache__", "docker")
Invoke-Robocopy (Join-Path $OasRoot "dev_tools") (Join-Path $StageDir "dev_tools") @("/XD", "__pycache__", "debug_tools")

# Copy sanitized config templates (never copy personal user configs)
$StageConfig = Join-Path $StageDir "config"
New-Item -ItemType Directory -Force -Path $StageConfig | Out-Null
Copy-Item (Join-Path $OasRoot "config\template.json") (Join-Path $StageConfig "template.json") -Force
Copy-Item (Join-Path $PSScriptRoot "deploy.release.yaml") (Join-Path $StageConfig "deploy.yaml") -Force
$FindJadeDir = Join-Path $OasRoot "config\findjade"
if (Test-Path $FindJadeDir) {
    Invoke-Robocopy $FindJadeDir (Join-Path $StageConfig "findjade")
}

New-Item -ItemType Directory -Force -Path (Join-Path $StageDir "log") | Out-Null

# Optional debug console helper script
$DebugBat = @"
@echo off
cd /d "%~dp0"
set OAS_WORK_DIR=%~dp0
set PYTHONNOUSERSITE=1
set PYTHONUTF8=1
"%~dp0runtime\python.exe" "%~dp0desktop_app.py" %*
pause
"@
Set-Content -Path (Join-Path $StageDir "OAS-Debug.bat") -Value $DebugBat -Encoding ASCII

# Smoke test portable runtime isolation
Write-Host "  - Verifying portable runtime imports ..."
$env:OAS_WORK_DIR = $StageDir
$env:PYTHONNOUSERSITE = "1"
$env:PYTHONUTF8 = "1"
$StagePython = Join-Path $RuntimeDir "python.exe"
Push-Location $StageDir
try {
    & $StagePython -c "import sys, script, webview, pystray, module.server.app; print('Portable runtime OK:', sys.executable)"
    if ($LASTEXITCODE -ne 0) { throw "Portable runtime import verification failed!" }
} finally {
    Pop-Location
    Remove-Item Env:OAS_WORK_DIR -ErrorAction SilentlyContinue
    Remove-Item Env:PYTHONNOUSERSITE -ErrorAction SilentlyContinue
    Remove-Item Env:PYTHONUTF8 -ErrorAction SilentlyContinue
}

# Remove files created during smoke-test import so installer stays pristine
$SmokeOas1 = Join-Path $StageConfig "oas1.json"
if (Test-Path $SmokeOas1) { Remove-Item -Force $SmokeOas1 }
Get-ChildItem -Path (Join-Path $StageDir "log") -Force -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

# 5. Build Inno Setup installer
if (-not $SkipInstaller) {
    Write-Host "`n[5/5] Compiling Inno Setup installer (OAS-Setup-$Version.exe) ..." -ForegroundColor Yellow
    $IsccCandidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"),
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        "C:\Program Files\Inno Setup 6\ISCC.exe"
    )
    $IsccExe = $IsccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $IsccExe) {
        $cmd = Get-Command iscc -ErrorAction SilentlyContinue
        if ($cmd) { $IsccExe = $cmd.Source }
    }
    if (-not $IsccExe) {
        Write-Warning "ISCC.exe (Inno Setup 6) not found. Portable build is ready at: $StageDir"
    } else {
        $IssPath = Join-Path $PSScriptRoot "installer.iss"
        & $IsccExe "/DMyAppVersion=$Version" $IssPath
        if ($LASTEXITCODE -ne 0) { throw "ISCC.exe failed ($LASTEXITCODE)" }
        $SetupExe = Join-Path $DistRoot "OAS-Setup-$Version.exe"
        if (Test-Path $SetupExe) {
            $sizeMb = [math]::Round((Get-Item $SetupExe).Length / 1MB, 1)
            Write-Host "`nSUCCESS! Installer created: $SetupExe ($sizeMb MB)" -ForegroundColor Green
        }
    }
} else {
    Write-Host "`n[5/5] Skipped installer compilation (-SkipInstaller)" -ForegroundColor DarkGray
}

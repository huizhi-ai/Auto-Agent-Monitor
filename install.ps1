param(
  [string]$InstallDir = "$env:LOCALAPPDATA\agent-usage",
  [string]$BinDir = "$env:LOCALAPPDATA\agent-usage\bin",
  [string]$RepoUrl = "https://github.com/huizhi-ai/agent-usage.git",
  [string]$ZipUrl = "https://github.com/huizhi-ai/agent-usage/archive/refs/heads/main.zip",
  [switch]$Local,
  [switch]$Uninstall
)

$ErrorActionPreference = "Stop"

if ($Uninstall) {
  if (Test-Path "$BinDir\agent-usage.cmd") { Remove-Item -Force "$BinDir\agent-usage.cmd" }
  if (Test-Path $InstallDir) { Remove-Item -Recurse -Force $InstallDir }
  Write-Host "Removed $BinDir\agent-usage.cmd and $InstallDir"
  exit 0
}

function Find-Python {
  foreach ($cand in @("python", "python3", "py")) {
    $cmd = Get-Command $cand -ErrorAction SilentlyContinue
    if (-not $cmd) { continue }
    try {
      $argsCheck = if ($cand -eq "py") { @("-3", "-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)") } else { @("-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)") }
      & $cmd.Source @argsCheck 2>$null
      if ($LASTEXITCODE -eq 0) {
        if ($cand -eq "py") {
          $exe = (& $cmd.Source -3 -c "import sys; print(sys.executable)").Trim()
          return $exe
        }
        return $cmd.Source
      }
    } catch {}
  }
  throw "Python >= 3.9 is required (https://www.python.org/downloads/)."
}

$PythonExe = Find-Python
$ScriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
$LocalSrc = ""
if ($Local -or (Test-Path (Join-Path $ScriptDir "src\agent_usage\__init__.py"))) {
  if (Test-Path (Join-Path $ScriptDir "src\agent_usage\__init__.py")) {
    $LocalSrc = $ScriptDir
  } elseif (Test-Path (Join-Path (Get-Location).Path "src\agent_usage\__init__.py")) {
    $LocalSrc = (Get-Location).Path
  } else {
    throw "-Local specified, but src\agent_usage\__init__.py was not found."
  }
}

$TmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("agent-usage-inst-" + [System.Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $TmpDir | Out-Null

try {
  $Stage = Join-Path $TmpDir "staged"
  New-Item -ItemType Directory -Force -Path $Stage | Out-Null

  if ($LocalSrc) {
    Write-Host "Installing agent-usage from local source: $LocalSrc"
    Copy-Item -Recurse -Force (Join-Path $LocalSrc "src") (Join-Path $Stage "src")
    foreach ($extra in @("LICENSE", "README.md", "README.zh-CN.md", "SKILL.md", "llms.txt", "pyproject.toml")) {
      $ep = Join-Path $LocalSrc $extra
      if (Test-Path $ep) { Copy-Item -Force $ep (Join-Path $Stage $extra) }
    }
  } else {
    $Fetched = $false
    $GitCmd = Get-Command git -ErrorAction SilentlyContinue
    if ($GitCmd) {
      Write-Host "Downloading agent-usage via git..."
      $CloneDir = Join-Path $TmpDir "repo"
      & $GitCmd.Source clone --depth 1 $RepoUrl $CloneDir 2>$null
      if ($LASTEXITCODE -eq 0 -and (Test-Path (Join-Path $CloneDir "src\agent_usage\__init__.py"))) {
        Copy-Item -Recurse -Force (Join-Path $CloneDir "src") (Join-Path $Stage "src")
        $Fetched = $true
      }
    }
    if (-not $Fetched) {
      Write-Host "Downloading agent-usage archive..."
      $ZipPath = Join-Path $TmpDir "repo.zip"
      $UnzipDir = Join-Path $TmpDir "unzipped"
      Invoke-WebRequest -Uri $ZipUrl -OutFile $ZipPath -UseBasicParsing
      Expand-Archive -Path $ZipPath -DestinationPath $UnzipDir -Force
      $Extracted = Get-ChildItem -Directory $UnzipDir | Select-Object -First 1
      if ($null -eq $Extracted -or -not (Test-Path (Join-Path $Extracted.FullName "src\agent_usage\__init__.py"))) {
        throw "Failed to extract valid agent-usage archive."
      }
      Copy-Item -Recurse -Force (Join-Path $Extracted.FullName "src") (Join-Path $Stage "src")
    }
  }

  $TargetSrc = Join-Path $InstallDir "src"
  New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
  if (Test-Path $TargetSrc) { Remove-Item -Recurse -Force $TargetSrc }
  Copy-Item -Recurse -Force (Join-Path $Stage "src") $TargetSrc

  New-Item -ItemType Directory -Force -Path $BinDir | Out-Null
  $Launcher = Join-Path $BinDir "agent-usage.cmd"
  $CmdBody = "@echo off`r`nset PYTHONPATH=$TargetSrc;%PYTHONPATH%`r`n`"$PythonExe`" -m agent_usage %*`r`n"
  Set-Content -Path $Launcher -Value $CmdBody -Encoding ASCII

  $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
  if (-not $UserPath) { $UserPath = "" }
  if ($UserPath -notlike "*$BinDir*") {
    $NewPath = if ($UserPath.Trim()) { "$UserPath;$BinDir" } else { $BinDir }
    [Environment]::SetEnvironmentVariable("Path", $NewPath, "User")
    Write-Host "Added $BinDir to User PATH (restart terminal to use 'agent-usage' everywhere)."
  }

  $Ver = & $Launcher --version
  Write-Host "Installed $Ver -> $Launcher"
  Write-Host "Run: agent-usage --demo (or agent-usage)"
} finally {
  if (Test-Path $TmpDir) { Remove-Item -Recurse -Force $TmpDir }
}

[CmdletBinding()]
param([string]$PythonExecutable)

$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$venvPython = Join-Path $projectRoot '.venv/Scripts/python.exe'

function Invoke-Checked {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Executable exited with code $LASTEXITCODE."
    }
}

if (-not (Test-Path -LiteralPath $venvPython)) {
    if ($PythonExecutable) {
        Invoke-Checked $PythonExecutable @('-m', 'venv', (Join-Path $projectRoot '.venv'))
    } else {
        $localPython = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python313/python.exe'
        if (Test-Path -LiteralPath $localPython) {
            Invoke-Checked $localPython @('-m', 'venv', (Join-Path $projectRoot '.venv'))
        } elseif (Get-Command py -ErrorAction SilentlyContinue) {
            Invoke-Checked 'py' @('-3.13', '-m', 'venv', (Join-Path $projectRoot '.venv'))
        } else {
            Invoke-Checked 'python' @('-m', 'venv', (Join-Path $projectRoot '.venv'))
        }
    }
}

$version = & $venvPython -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")'
if ($LASTEXITCODE -ne 0 -or $version -ne '3.13') {
    throw 'The dependency lock targets Python 3.13 on Windows. Use that interpreter for .venv.'
}
Invoke-Checked $venvPython @('-m', 'pip', 'install', '--requirement', (Join-Path $projectRoot 'requirements.txt'))
# Recover on machines where Windows Application Control blocks SQLAlchemy's optional binary.
& $venvPython -c 'import sqlalchemy' 2>$null
if ($LASTEXITCODE -ne 0) {
    $pin = Get-Content -LiteralPath (Join-Path $projectRoot 'requirements.txt') |
        Where-Object { $_ -match '^SQLAlchemy==' } | Select-Object -First 1
    if (-not $pin) { throw 'SQLAlchemy is missing from requirements.txt.' }
    $oldDisable = $env:DISABLE_SQLALCHEMY_CEXT
    $env:DISABLE_SQLALCHEMY_CEXT = '1'
    try {
        Invoke-Checked $venvPython @('-m', 'pip', 'install', '--force-reinstall', '--no-deps', '--no-binary', 'SQLAlchemy', $pin)
        Invoke-Checked $venvPython @('-c', 'import sqlalchemy')
    } finally {
        $env:DISABLE_SQLALCHEMY_CEXT = $oldDisable
    }
}
Invoke-Checked $venvPython @('-m', 'pip', 'check')
Write-Host "Environment ready. Python: $venvPython"

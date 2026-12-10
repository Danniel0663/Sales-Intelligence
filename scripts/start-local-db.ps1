[CmdletBinding()]
param(
    [string]$PostgresBin = (Join-Path $env:LOCALAPPDATA 'SalesIntelligence/PostgreSQL/pgsql/bin')
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$postgresHome = Join-Path $env:LOCALAPPDATA 'SalesIntelligence/PostgreSQL'
$cluster = Join-Path $postgresHome 'warehouse-data'
$log = Join-Path $postgresHome 'warehouse.log'
$envPath = Join-Path $projectRoot '.env'
$python = Join-Path $projectRoot '.venv/Scripts/python.exe'

function Invoke-Checked {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Executable exited with code $LASTEXITCODE."
    }
}

if (-not (Test-Path -LiteralPath (Join-Path $PostgresBin 'pg_ctl.exe'))) {
    throw 'Set -PostgresBin to the bin directory of a PostgreSQL 17 installation.'
}
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Run setup.ps1 first to create the project Python environment.'
}
New-Item -ItemType Directory -Force -Path $postgresHome | Out-Null
if (-not (Test-Path -LiteralPath $envPath)) {
    $password = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
    $template = [IO.File]::ReadAllText((Join-Path $projectRoot '.env.example'))
    $tuned = [regex]::Replace($template, '(?m)^POSTGRES_PASSWORD=[^\r\n]*', "POSTGRES_PASSWORD=$password")
    [IO.File]::WriteAllText($envPath, $tuned, [Text.UTF8Encoding]::new($false))
}
$config = & $python -c 'import json, sys; from dotenv import dotenv_values; print(json.dumps(dotenv_values(sys.argv[1])))' $envPath | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or -not $config.POSTGRES_PASSWORD) {
    throw 'The local .env file needs a POSTGRES_PASSWORD.'
}
if ($config.POSTGRES_HOST -ne '127.0.0.1') {
    throw 'The native development cluster listens on 127.0.0.1. Set POSTGRES_HOST accordingly.'
}
$port = [int]$config.POSTGRES_PORT
if (-not (Test-Path -LiteralPath (Join-Path $cluster 'PG_VERSION'))) {
    $passwordFile = [IO.Path]::GetTempFileName()
    try {
        [IO.File]::WriteAllText($passwordFile, "$($config.POSTGRES_PASSWORD)$([char]10)",
            [Text.UTF8Encoding]::new($false))
        Invoke-Checked (Join-Path $PostgresBin 'initdb.exe') @(
            '-D', $cluster, '-U', $config.POSTGRES_USER, '--auth=scram-sha-256',
            '--locale=C', '--encoding=UTF8', "--pwfile=$passwordFile"
        )
    } finally {
        Remove-Item -LiteralPath $passwordFile
    }
}
$pgCtl = Join-Path $PostgresBin 'pg_ctl.exe'
& $pgCtl status -D $cluster | Out-Null
if ($LASTEXITCODE -ne 0) {
    Invoke-Checked $pgCtl @('start', '-D', $cluster, '-l', $log, '-o', "-h 127.0.0.1 -p $port", '-w')
}
$psql = Join-Path $PostgresBin 'psql.exe'
$oldPassword = $env:PGPASSWORD
$env:PGPASSWORD = $config.POSTGRES_PASSWORD
try {
    $common = @('-h', '127.0.0.1', '-p', "$port", '-U', $config.POSTGRES_USER)
    & $psql @common '-d' $config.POSTGRES_DB '-w' '-tAc' 'SELECT 1' 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Invoke-Checked (Join-Path $PostgresBin 'createdb.exe') ($common + @('-w', '--', $config.POSTGRES_DB))
    }
    Invoke-Checked $psql ($common + @('-d', $config.POSTGRES_DB, '-w', '-tAc', 'SELECT current_database()'))
} finally {
    $env:PGPASSWORD = $oldPassword
}

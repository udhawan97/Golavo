# Destructive only inside a fresh disposable GitHub-hosted Windows VM.
# Never run against a user's desktop or a self-hosted runner.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:GITHUB_ACTIONS -ne 'true' -or
    $env:GITHUB_REPOSITORY -ne 'udhawan97/Golavo' -or !$IsWindows -or
    $env:INSTALLER -notin @('msi','nsis') -or $env:GOLAVO_DISPOSABLE_INSTALL -ne '1') {
    throw 'A disposable Windows acceptance job is required'
}
$staged = $env:GITHUB_EVENT_NAME -eq 'workflow_dispatch'
if ($staged) {
    if ($env:GITHUB_WORKFLOW_REF -cne 'udhawan97/Golavo/.github/workflows/release.yml@refs/heads/main' -or
        $env:GITHUB_RUN_ATTEMPT -ne '1' -or $env:GITHUB_REF -ne 'refs/heads/main' -or
        $env:GOLAVO_STAGED_VERSION -cnotmatch '^\d+\.\d+\.\d+$' -or
        $env:GOLAVO_STAGED_DIGEST -cnotmatch '^[a-f0-9]{64}$' -or
        $env:GOLAVO_STAGED_ID -notmatch '^[1-9]\d*$') {
        throw 'Invalid staged install context'
    }
    $source = Get-Content -LiteralPath 'desktop/src-tauri/tauri.conf.json' -Raw | ConvertFrom-Json
    $latest = Invoke-RestMethod -Uri 'https://github.com/udhawan97/Golavo/releases/latest/download/latest.json' -TimeoutSec 60
    if ($latest.version -cne '0.20.0' -or $source.version -cne $env:GOLAVO_STAGED_VERSION -or
        [version]$source.version -le [version]$latest.version) {
        throw 'Check source version and refresh the pinned previous installers before release'
    }
    Write-Host "Testing run $env:GITHUB_RUN_ID source $env:GITHUB_SHA artifact $env:GOLAVO_STAGED_ID $env:INSTALLER"
} elseif ($env:GITHUB_EVENT_NAME -ne 'pull_request') {
    throw 'Expected historical PR drill or stable Release dispatch'
}
$msi = $env:INSTALLER -eq 'msi'
$profileRoot = Join-Path $env:LOCALAPPDATA 'com.golavo.app'
$target = if ($msi) { Join-Path $env:ProgramFiles 'Golavo' } else { Join-Path $env:LOCALAPPDATA 'Golavo' }
$sidecar = Join-Path $target 'golavo-sidecar.exe'
$ledger = Join-Path $profileRoot 'ledger'
$ready = Join-Path $profileRoot 'launched-ok'
$marker = Join-Path $ledger 'ci-preservation.txt'
$probe = (Resolve-Path 'desktop/src-tauri/target/debug/examples/verify_windows_updater.exe').Path
$scratch = Join-Path $env:RUNNER_TEMP ('golavo-' + [guid]::NewGuid())
foreach ($path in @($profileRoot, "$env:LOCALAPPDATA\Golavo", "$env:ProgramFiles\Golavo", $scratch)) {
    if (Test-Path -LiteralPath $path) { throw "Expected unused fixture location $path" }
}
New-Item -ItemType Directory -Path $scratch | Out-Null
Set-Location $scratch
$env:GOLAVO_NO_RESEARCH = '1'
$fixture = [guid]::NewGuid().ToString()
$suffix = if ($msi) { '_x64_en-US.msi' } else { '_x64-setup.exe' }
$inputDir = New-Item -ItemType Directory -Path (Join-Path $scratch 'input')
$oldVersion = '0.19.0'
$newVersion = '0.20.0'
$env:GOLAVO_PROBE_MODE = 'historical'
$oldHash = if ($msi) { '1621db82d8ba7c1147c574a132fb1338a67f4b6a8b93796d01e733a6ac763b05' } else {
    '5d898872f90a18f77a379abd7c302057525965cd7c4c99424f3db7395041d511'
}
$newHash = if ($msi) { '89c6408d5d4393b9797966485aee7837fa405e15d1c0ff4484e9224ec28bf25c' } else {
    'd2dc0bea6049cce019a2807a6441d4aff768affa0c165bb486b2e21e4803fade'
}

if ($staged) {
    $env:GOLAVO_PROBE_MODE = 'staged'
    $oldVersion = $newVersion
    $newVersion = $env:GOLAVO_STAGED_VERSION
    $oldHash = $newHash
    $newHash = $env:GOLAVO_STAGED_DIGEST
    $archive = Join-Path $env:RUNNER_TEMP 'golavo-candidate'
    $payload = "Golavo_$newVersion$suffix"
    foreach ($name in @('latest.json', $payload, "$payload.sig")) {
        $item = Get-Item -LiteralPath (Join-Path $archive $name)
        if ($item.PSIsContainer -or $item.LinkType) { throw 'Expected a regular staged file' }
        Copy-Item -LiteralPath $item.FullName -Destination $inputDir.FullName
    }
    if ((Get-FileHash -LiteralPath (Join-Path $inputDir.FullName $payload)).Hash -ne $newHash) {
        throw 'Downloaded artifact does not match the assembled installer'
    }
}
$old = Join-Path $scratch "Golavo_$oldVersion$suffix"
$new = Join-Path $scratch "Golavo_$newVersion$suffix"

function Wait-ForCondition([string]$Description, [scriptblock]$Check) {
    $end = [datetime]::UtcNow.AddMinutes(3)
    do {
        if (& $Check) { return }
        Start-Sleep -Milliseconds 500
    } while ([datetime]::UtcNow -lt $end)
    throw "Timed out waiting for $Description"
}

function Invoke-Probe([string]$Step, [int]$Expected = 0) {
    $env:PROBE_STEP = $Step
    $p = Start-Process -FilePath $probe -WorkingDirectory $scratch -NoNewWindow -PassThru
    if (!$p.WaitForExit(240000)) {
        $p.Kill($true)
        throw "$Step probe timed out"
    }
    if ($p.ExitCode -ne $Expected) { throw "$Step failed. Exit code $($p.ExitCode)" }
}

function Invoke-Installer([string]$File, [string]$Parameters) {
    $p = Start-Process -FilePath $File -ArgumentList $Parameters -PassThru
    if (!$p.WaitForExit(180000) -or $p.ExitCode -ne 0) { throw "Installer failed with $($p.ExitCode)" }
}

function Install-PreviousVersion {
    if ((Get-FileHash -LiteralPath $old).Hash -ne $oldHash) { throw 'Unexpected prior payload' }
    if ($msi) { Invoke-Installer 'msiexec.exe' ('/i "' + $old + '" /qn /norestart') }
    else { Invoke-Installer $old '/S' }
}

function Get-InstalledApplication {
    foreach ($name in @('golavo-desktop.exe','Golavo.exe')) {
        $path = Join-Path $target $name
        if (Test-Path -LiteralPath $path -PathType Leaf) { return Get-Item -LiteralPath $path }
    }
}

function Assert-Ledger {
    if ([IO.File]::ReadAllText($marker) -ne $fixture) { throw 'Synthetic ledger changed' }
}

function Assert-Installed([string]$Version, [string]$Phase) {
    Wait-ForCondition "$Version after $Phase" {
        $app = Get-InstalledApplication
        $app -and ($app.VersionInfo.ProductVersion -match ('^' + [regex]::Escape($Version) + '(\.0)?$')) -and
            (Test-Path -LiteralPath $sidecar -PathType Leaf)
    }
    Assert-Ledger
    $output = Join-Path $scratch "version-$Phase.txt"
    $versionProbe = Start-Process -FilePath $sidecar -ArgumentList '--version' -PassThru `
        -RedirectStandardOutput $output -NoNewWindow
    if (!$versionProbe.WaitForExit(45000) -or $versionProbe.ExitCode -ne 0) {
        throw "Installed sidecar version probe failed after $Phase"
    }
    $versionProbe.WaitForExit() # Flush the redirected output after the bounded wait.
    $reported = (Get-Content -LiteralPath $output -Raw).Trim()
    if ($reported -ne $Version) {
        throw "Unexpected sidecar version $reported"
    }
    & $sidecar --smoke
    if ($LASTEXITCODE -ne 0) { throw "Installed sidecar failed after $Phase" }
    Assert-Ledger
    Write-Host "$env:INSTALLER $Phase passed for $Version, real sidecar and synthetic ledger intact"
}

function Test-Launch([string]$Phase, [bool]$ExpectRestart) {
    if (!$ExpectRestart) { Start-Process -FilePath (Get-InstalledApplication).FullName }
    Wait-ForCondition "new launch marker after $Phase" { Test-Path -LiteralPath $ready -PathType Leaf }
    $exe = (Get-InstalledApplication).FullName
    $running = @(Get-Process -Name 'golavo-desktop','Golavo' -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -eq $exe })
    if ($running.Count -ne 1) { throw "Expected one running app after $Phase" }
    Assert-Ledger
    $p = $running[0]
    Wait-ForCondition 'application window' { $p.Refresh(); $p.MainWindowHandle -ne 0 }
    if (!$p.CloseMainWindow() -or !$p.WaitForExit(45000)) { throw 'App failed to close cleanly' }
    Move-Item -LiteralPath $ready -Destination (Join-Path $scratch $Phase)
    Assert-Ledger
    Write-Host "$Phase reached application readiness and clean exit"
}

function Get-InstalledHashes {
    @((Get-FileHash -LiteralPath (Get-InstalledApplication).FullName).Hash,
      (Get-FileHash -LiteralPath $sidecar).Hash) -join '/'
}

function Test-Upgrade([string]$Phase) {
    $baseline = Get-InstalledHashes
    if ($env:GOLAVO_PROBE_MODE -ne 'historical') {
        Invoke-Probe digest 73
        if ((Get-InstalledHashes) -ne $baseline) { throw 'Digest rejection changed the installation' }
        Assert-Ledger
    }
    Invoke-Probe interrupt 72
    Assert-Installed $oldVersion "$Phase-interruption"
    if ((Get-InstalledHashes) -ne $baseline) { throw 'Interrupted transfer modified the installation' }
    Invoke-Probe reject
    Assert-Installed $oldVersion "$Phase-signature-rejection"
    if ((Get-InstalledHashes) -ne $baseline) { throw 'Invalid signature modified the installation' }
    Invoke-Probe upgrade
    if ((Get-FileHash -LiteralPath $new).Hash -ne $newHash) { throw 'Unexpected updated payload' }
    # NSIS finishes after the updater exits. Require a fresh launch marker before testing the sidecar.
    Test-Launch "$Phase-automatic-restart" $true
    Assert-Installed $newVersion "$Phase-upgrade"

    # Manual binary rollback only in this job's disposable machine. Preserve application data.
    if ($msi) { Invoke-Installer 'msiexec.exe' ('/x "' + $new + '" /qn /norestart') }
    else { Invoke-Installer (Join-Path $target 'uninstall.exe') '/S' }
    Wait-ForCondition 'fixture uninstall' { !(Get-InstalledApplication) -and !(Test-Path -LiteralPath $sidecar) }
    Assert-Ledger
    Install-PreviousVersion
    Assert-Installed $oldVersion "$Phase-rollback"
    Test-Launch "$Phase-restored" $false
    if ((Get-InstalledHashes) -ne $baseline) { throw 'Rollback did not restore the installed binaries' }
    Assert-Ledger
    Write-Host "$Phase $env:INSTALLER $oldVersion -> $newVersion ($newHash) -> $oldVersion passed"
}

Invoke-Probe baseline
Install-PreviousVersion
New-Item -ItemType Directory -Path $ledger | Out-Null
[IO.File]::WriteAllText($marker, $fixture)
Assert-Installed $oldVersion 'baseline'
Test-Launch 'first-launch' $false
Test-Upgrade $env:GOLAVO_PROBE_MODE

if (!$staged) {
    # Reuse the signed historical download for the isolated loopback path, only
    # after the live historical upgrade and rollback both succeeded.
    Move-Item -LiteralPath $new -Destination $inputDir.FullName
    $env:GOLAVO_PROBE_MODE = 'rehearsal'
    Test-Upgrade 'rehearsal'
}

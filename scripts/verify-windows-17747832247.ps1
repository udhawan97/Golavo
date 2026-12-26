# Only for one fresh GitHub-hosted NSIS VM. No official acceptance forms are written.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$ref = 'refs/heads/chore/verify-windows-17747832247'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or
    $env:RUNNER_OS -ne 'Windows' -or $env:OS -ne 'Windows_NT' -or
    $env:GITHUB_REPOSITORY -cne 'udhawan97/Golavo' -or $env:GITHUB_ACTOR -cne 'udhawan97' -or
    $env:GITHUB_EVENT_NAME -ne 'push' -or $env:GITHUB_REF -cne $ref -or $env:GITHUB_RUN_ATTEMPT -ne '1' -or
    $env:GITHUB_WORKFLOW_REF -cne "udhawan97/Golavo/.github/workflows/verify-windows-17747832247.yml@$ref" -or
    $env:INSTALLER -cne 'nsis') { throw 'Wrong verification context' }

$msi = $env:INSTALLER -eq 'msi'
$expected = if ($msi) { '6ef1a64e54a44bda2980bb74303bb90bba1c4c1d149f1cd03e9670a4cf048524' }
            else { 'e179bbae29c323ae05d87e2523191ee2abaa189d9dbd1eb1dfe148ecd3ae9450' }
$suffix = if ($msi) { '_en-US.msi' } else { '-setup.exe' }
$file = Get-Item -LiteralPath "$env:RUNNER_TEMP\Golavo_0.21.0_x64$suffix"
if ($file.LinkType -or (Get-FileHash -LiteralPath $file.FullName).Hash -ne $expected) {
    throw 'Installer digest mismatch'
}
Write-Host "Verified artifact 17747832247 $env:INSTALLER $expected on $env:GITHUB_SHA"
$data = "$env:LOCALAPPDATA\com.golavo.app"
$ready = "$data\launched-ok"
$target = if ($msi) { "$env:ProgramFiles\Golavo" } else { "$env:LOCALAPPDATA\Golavo" }
$sidecar = "$target\golavo-sidecar.exe"
foreach ($path in @($data,"$env:APPDATA\com.golavo.app","$env:LOCALAPPDATA\Golavo","$env:ProgramFiles\Golavo")) {
    if (Test-Path -LiteralPath $path) { throw 'Not a clean VM' }
}
if (Get-Process -Name Golavo,golavo-desktop,golavo-sidecar -ErrorAction SilentlyContinue) {
    throw 'Unexpected existing app'
}

$env:GOLAVO_NO_RESEARCH = '1'
$env:OLLAMA_BASE_URL = 'http://127.0.0.1:11434/v1'
$env:NO_PROXY = '*'
$env:WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS = '--force-renderer-accessibility --disable-background-networking --no-proxy-server'
$webviews = @(Get-ChildItem -Path "$env:ProgramFiles\Microsoft\EdgeWebView\Application\*\msedgewebview2.exe",
    "$([Environment]::GetFolderPath('ProgramFilesX86'))\Microsoft\EdgeWebView\Application\*\msedgewebview2.exe" -File -ErrorAction SilentlyContinue)
if (!$webviews.Count) { throw 'WebView2 prerequisite missing' }
$msiexec = "$env:SystemRoot\System32\msiexec.exe"
$programs = @($file.FullName,$msiexec,"$env:SystemRoot\SysWOW64\msiexec.exe",
    "$target\golavo-desktop.exe","$target\Golavo.exe",$sidecar) + $webviews.FullName
$runtime = "$env:RUNNER_TEMP\golavo-ollama"
$ollama = "$runtime\ollama.exe"
$env:OLLAMA_MODELS = "$runtime\models"
$env:OLLAMA_HOST = '127.0.0.1:11434'
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_NOPRUNE = '1'
$env:OLLAMA_NUM_PARALLEL = '1'
$env:OLLAMA_MAX_LOADED_MODELS = '1'
$runtimeExes = @(Get-ChildItem -LiteralPath $runtime -Filter '*.exe' -File -Recurse)
if ($runtimeExes.FullName -notcontains $ollama -or
    $runtimeExes.FullName -notcontains "$runtime\lib\ollama\llama-server.exe") { throw 'Incomplete setup' }
$programs += $runtimeExes.FullName
$env:LLAMA_ARG_THREADS = [Environment]::ProcessorCount.ToString()
$env:OLLAMA_FLASH_ATTENTION = '1'
Write-Host "Requested $env:LLAMA_ARG_THREADS logical CPUs and flash attention"
$digests = @{
    'llama3.2:latest' = 'a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72'
    'gemma4:12b-it-qat' = '38044be4f923e5a55264ed7df4eaac2676651a905f735197c504045140c02bd3'
}
$script:service = $null
$script:started = $false
$script:recovered = $false
if (@(Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -eq 11434 }).Count -or
    (Get-Process -Name ollama -ErrorAction SilentlyContinue)) { throw 'Unexpected local server' }
# Reserve an unlistened loopback endpoint until the unavailable state is observed.
$reserved = [Net.Sockets.Socket]::new([Net.Sockets.AddressFamily]::InterNetwork, [Net.Sockets.SocketType]::Stream, [Net.Sockets.ProtocolType]::Tcp)
$reserved.ExclusiveAddressUse = $true
$reserved.Bind([Net.IPEndPoint]::new([Net.IPAddress]::Loopback,11434))
# Add only outbound denies. Leave the runner agent and the machine defaults alone.
if ((Get-Service MpsSvc).Status -ne 'Running' -or
    @(Get-NetFirewallProfile -PolicyStore ActiveStore | Where-Object { $_.Enabled -ne 'True' }).Count) {
    throw 'Windows Firewall not active for every profile'
}
$nonlocal = @('0.0.0.0-126.255.255.255','128.0.0.0-255.255.255.255','::2-ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff')
foreach ($program in $programs) {
    $id = 'golavo-' + [guid]::NewGuid()
    New-NetFirewallRule -Name $id -DisplayName $id -Profile Any -Direction Outbound -Action Block -Program $program -RemoteAddress $nonlocal | Out-Null
    $rule = Get-NetFirewallRule -PolicyStore ActiveStore -Name $id
    $addresses = ($rule | Get-NetFirewallAddressFilter).RemoteAddress
    if ($rule.Enabled -ne 'True' -or $rule.Action -ne 'Block' -or $rule.Direction -ne 'Outbound' -or
        ($rule | Get-NetFirewallApplicationFilter).Program -ne $program -or (Compare-Object $nonlocal $addresses)) {
        throw 'Could not verify network isolation'
    }
}
Write-Host 'Verified outbound blocks for installers, app, WebView2, engine and all Ollama executables'
if ($msi) {
    $install = Start-Process $msiexec -ArgumentList ('/i "' + $file.FullName + '" /qn /norestart') -PassThru -Wait
} else {
    $install = Start-Process $file.FullName -ArgumentList '/S' -PassThru -Wait
}
if ($install.ExitCode -ne 0) { throw 'Clean installation failed' }
$apps = @(Get-ChildItem -LiteralPath $target -File | Where-Object { $_.Name -in @('golavo-desktop.exe','Golavo.exe') })
if ($apps.Count -ne 1 -or $apps[0].VersionInfo.ProductVersion -notmatch '^0\.21\.0(\.0)?$' -or
    !(Test-Path -LiteralPath $sidecar -PathType Leaf) -or (Test-Path -LiteralPath $ready)) {
    throw 'Installed product mismatch or not a first launch'
}
Write-Host 'Clean install found v0.21.0 and packaged sidecar'

$script:incomplete = $false
$script:paired = 0
$homeLink = "Golavo $([char]0x2014) home"
$settings = "Settings $([char]0x2014) about & updates"
$matchPattern = '^Aston Villa versus Leeds United, English Premier League, (upcoming, )?26 Dec 2026\b'
function Wait-For([scriptblock]$Probe, [int]$Seconds = 20) {
    $watch = [Diagnostics.Stopwatch]::StartNew()
    do {
        $result = & $Probe
        if ($result) { return $result }
        Start-Sleep -Milliseconds 250
    } while ($watch.Elapsed.TotalSeconds -lt $Seconds)
    throw 'Required state not observed'
}
function Find-UI([string]$Name, [int]$Seconds = 20, $Root = $document) {
    # WebView2 exposes some headings and column labels in their rendered uppercase.
    $script:lookup = $Name
    $condition = [Windows.Automation.PropertyCondition]::new(
        [Windows.Automation.AutomationElement]::NameProperty, $Name,
        [Windows.Automation.PropertyConditionFlags]::IgnoreCase)
    Wait-For { $Root.FindFirst([Windows.Automation.TreeScope]::Descendants, $condition) } $Seconds
}
function Find-Matching([string]$Pattern, [string]$Type = 'Text') {
    $script:lookup = "typed control at line $($MyInvocation.ScriptLineNumber)"
    $condition = [Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::ControlTypeProperty, [Windows.Automation.ControlType]::$Type)
    Wait-For {
        foreach ($node in $document.FindAll([Windows.Automation.TreeScope]::Descendants, $condition)) {
            if ($node.Current.Name -match $Pattern) { return $node }
        }
    }
}
function Get-ProviderControl([string]$Type, [string]$Label) {
    $condition = [Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::ControlTypeProperty, [Windows.Automation.ControlType]::$Type)
    $items = @($document.FindAll([Windows.Automation.TreeScope]::Descendants, $condition) |
        Where-Object { $_.Current.Name -eq $Label })
    if ($items.Count -gt 1) { throw 'Ambiguous provider control' }
    if ($items.Count -eq 1) { return $items[0] }
}
function Select-LocalProvider {
    $script:lookup = 'AI provider menu'
    $provider = Wait-For { Get-ProviderControl ComboBox 'AI provider' }
    $watch = [Diagnostics.Stopwatch]::StartNew()
    $opens = 0
    while ($watch.Elapsed.TotalSeconds -lt 20) {
        if (!$provider.Current.IsEnabled) { throw 'Provider disabled' }
        $menu = $provider.GetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern)
        if ($menu.Current.ExpandCollapseState -eq 'Collapsed') {
            if ($opens -ge 2) { throw 'Provider menu closed twice' }
            $scroll = $null
            if ($provider.TryGetCurrentPattern([Windows.Automation.ScrollItemPattern]::Pattern, [ref]$scroll)) {
                $scroll.ScrollIntoView()
            }
            $provider.SetFocus()
            $menu.Expand()
            $opens++
            Write-Host "Provider menu expansion $opens"
        } elseif ($menu.Current.ExpandCollapseState -eq 'Expanded') {
            if (!$opens) { $opens = 1 }  # Count a menu that was already open.
            $option = Get-ProviderControl ListItem "Local $([char]0xb7) Ollama"
            if ($option -and !$option.Current.IsOffscreen -and !$provider.Current.IsOffscreen) {
                if (!$option.Current.IsEnabled -or $watch.Elapsed.TotalSeconds -ge 20) { throw 'Option unavailable' }
                $option.GetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern).Select()
                return
            }
        } else { throw 'Unexpected provider menu state' }
        Start-Sleep -Milliseconds 350
        $provider = Get-ProviderControl ComboBox 'AI provider'
        if (!$provider) { throw 'Provider control lost' }
    }
    throw 'Provider selection timed out'
}
function Press([string]$Name, $Root = $document) {
    $depthButton = $Name -in @('Fast','Deep analysis')
    $stateful = $depthButton -or $Name -in @('Show probabilities','League table','Fixtures')
    $element = if ($stateful) { Find-Matching ('^' + [regex]::Escape($Name) + '$') Button }
               else { Find-UI $Name -Root $Root }
    if (!$element.Current.IsEnabled) { throw 'Disabled control' }
    # Expandable and pressed buttons do not always support Invoke. Act just once.
    $action = $null
    if ($Name -in @('Show probabilities','What happened') -and
        $element.TryGetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern, [ref]$action)) {
        $action.Expand()
    } elseif ($stateful -and $element.TryGetCurrentPattern([Windows.Automation.TogglePattern]::Pattern, [ref]$action)) {
        if ($depthButton -and $action.Current.ToggleState -eq 'On') { return }
        if ($action.Current.ToggleState -ne 'Off') { throw 'Unexpected button state' }
        $action.Toggle()
    } else {
        $element.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
    }
}
function Test-Case([string]$Name, [scriptblock]$Probe) {
    try {
        $script:lookup = 'starting'
        & $Probe | Out-Null
        Write-Host "$Name observed at $($clock.ElapsedMilliseconds)ms since launch"
    } catch {
        $script:incomplete = $true
        Write-Host "$Name UNCONFIRMED near $script:lookup at line $($_.InvocationInfo.ScriptLineNumber) ($($_.Exception.GetBaseException().GetType().Name))"
    }
}
function Invoke-Local([string]$Route, $Body = $null) {
    $request = [Net.WebRequest]::Create("http://127.0.0.1:11434/$Route")
    $request.Proxy = $null
    $request.AllowAutoRedirect = $false
    $request.Timeout = 5000
    if ($Body) {
        $request.Method = 'POST'
        $request.ContentType = 'application/json'
        $request.Timeout = 90000
        $bytes = [Text.Encoding]::UTF8.GetBytes(($Body | ConvertTo-Json -Compress))
        $request.ContentLength = $bytes.Length
        $stream = $request.GetRequestStream()
        try { $stream.Write($bytes,0,$bytes.Length) } finally { $stream.Dispose() }
    }
    $response = $request.GetResponse()
    try {
        if ([int]$response.StatusCode -ne 200) { throw 'Unexpected service status' }
        $reader = [IO.StreamReader]::new($response.GetResponseStream())
        return ($reader.ReadToEnd() | ConvertFrom-Json)
    } finally { $response.Dispose() }
}
function Get-ModelGate {
    $listeners = @(Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -eq 11434 })
    if (!$script:service -or $script:service.HasExited -or $listeners.Count -ne 1 -or
        $listeners[0].LocalAddress -ne '127.0.0.1' -or $listeners[0].OwningProcess -ne $script:service.Id -or
        $script:service.Path -ne $ollama) { return 'blocked' }
    # The UI inventories /api/tags, the engine may substitute from /v1/models.
    foreach ($route in @('api/tags','v1/models')) {
        $json = Invoke-Local $route
        if ($route -eq 'api/tags') {
            foreach ($entry in $json.models) {
                if (!$digests.ContainsKey($entry.name) -or ($entry.digest -replace '^sha256:', '') -cne $digests[$entry.name]) {
                    return 'blocked'
                }
            }
        }
        $names = if ($route -eq 'api/tags') { $json.models.name } else { $json.data.id }
        if (@($names).Count -ne 2 -or $names -cnotcontains 'llama3.2:latest' -or
            $names -cnotcontains 'gemma4:12b-it-qat') { return 'blocked' }
    }
    return 'verified'
}
function Set-Resident([string]$Name, [int]$Context) {
    if ((Get-ModelGate) -ne 'verified' -or !$digests.ContainsKey($Name)) { throw 'Unverified model' }
    # Empty generate requests load or unload only. Never send a fixture or seed an answer.
    $watch = [Diagnostics.Stopwatch]::StartNew()
    $body = @{model=$Name; stream=$false; keep_alive=0}
    $reason = 'unload'
    if ($Context) {
        $reason = 'load'
        $body.keep_alive = '30m'
        $body.options = @{num_ctx=$Context}
    }
    $reply = Invoke-Local 'api/generate' $body
    if ($reply.done -ne $true -or $reply.done_reason -cne $reason -or $reply.model -cne $Name) {
        throw 'Unexpected load state'
    }
    if ($Context) {
        $models = (Invoke-Local 'api/ps').models
        if ($models.Count -ne 1 -or $models[0].name -cne $Name -or
            ($models[0].digest -replace '^sha256:', '') -cne $digests[$Name] -or
            $models[0].context_length -ne $Context) { throw 'Wrong resident model or context' }
    } else {
        Wait-For { (Invoke-Local 'api/ps').models.Count -eq 0 } 90 | Out-Null
    }
    Write-Host "$Name $reason context $Context verified in $($watch.ElapsedMilliseconds)ms"
}
function Test-Engine([string]$Mode) {
    $env:GOLAVO_MODEL_PROBE = Get-ModelGate
    if ($env:GOLAVO_MODEL_PROBE -ne 'verified') { throw 'Provider identity blocked' }
    & python -I -u "$PSScriptRoot\verify-windows-engine.py" $Mode | ForEach-Object { Write-Host $_ }
    if ($LASTEXITCODE -ne 0) { throw 'Installed engine check failed' }
}
function Start-LocalModels {
    if ($script:started) { throw 'Setup already attempted' }
    $script:started = $true
    $reserved.Dispose()
    $script:service = Start-Process $ollama -ArgumentList 'serve' -PassThru -WorkingDirectory $runtime -WindowStyle Hidden -RedirectStandardOutput "$runtime\stdout.log" -RedirectStandardError "$runtime\stderr.log"
    Wait-For {
        if ($script:service.HasExited) { throw 'Local server stopped' }
        try { (Get-ModelGate) -eq 'verified' } catch { $false }
    } 75 | Out-Null
    Write-Host 'Owned Ollama loopback listener and both inventory endpoints verified against pins'
}
function Test-HasLabel([string]$Name) {
    $condition = [Windows.Automation.PropertyCondition]::new(
        [Windows.Automation.AutomationElement]::NameProperty, $Name,
        [Windows.Automation.PropertyConditionFlags]::IgnoreCase)
    return $null -ne $document.FindFirst([Windows.Automation.TreeScope]::Descendants, $condition)
}
function Start-Installed {
    $script:clock = [Diagnostics.Stopwatch]::StartNew()
    $script:app = Start-Process $apps[0].FullName -PassThru
    Wait-For { $app.Refresh(); !$app.HasExited -and $app.MainWindowHandle -ne 0 -and (Test-Path -LiteralPath $ready) } 130 | Out-Null
    $script:window = [Windows.Automation.AutomationElement]::FromHandle($app.MainWindowHandle)
    if ($window.Current.ProcessId -ne $app.Id -or $app.Path -ne $apps[0].FullName) { throw 'Wrong app' }
    Write-Host "Window and launch marker at $($clock.ElapsedMilliseconds)ms"
    $isDoc = [Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::ControlTypeProperty, [Windows.Automation.ControlType]::Document)
    $script:document = Wait-For { $window.FindFirst([Windows.Automation.TreeScope]::Descendants, $isDoc) } 45
}
function Close-Installed {
    if (!$app.CloseMainWindow() -or !$app.WaitForExit(45000)) { throw 'Clean close failed' }
    if ([IO.File]::ReadAllText($marker) -ne $fixture) { throw 'Ledger marker lost' }
}

try {
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
Start-Installed
$fixture = [guid]::NewGuid().ToString()
$marker = "$data\ledger\acceptance-marker.txt"
[IO.File]::WriteAllText($marker, $fixture)
Test-Case 'Usable first window and league navigation' {
    Find-UI $settings 45
    try { $tour = Find-UI 'Skip tour' 2 } catch { $tour = $null }
    if ($tour) { Press 'Skip tour' }
    Press 'Premier League desk'
    Find-UI 'Show probabilities' 45
}
Test-Case 'Offline gameweek controls' {
    Press 'Show probabilities'
    Find-UI 'Hide probabilities'
    Press 'League table'
    $dot = [char]0xb7
    Find-UI "Win $dot Draw $dot Loss"
    Press 'Fixtures'
    Find-UI "Home $dot Draw $dot Away"
}
Test-Case 'Offline update error and dismissal' {
    Press $settings
    Press 'Check now'
    Find-UI "Couldn$([char]0x2019)t reach GitHub" 60
    Find-UI 'Try again'
    $sheet = Find-UI 'Software Update'
    Press 'Close' $sheet
    $retry = [Windows.Automation.PropertyCondition]::new(
        [Windows.Automation.AutomationElement]::NameProperty, 'Try again',
        [Windows.Automation.PropertyConditionFlags]::IgnoreCase)
    Wait-For { $null -eq $document.FindFirst([Windows.Automation.TreeScope]::Descendants, $retry) }
    Press $homeLink
    Find-UI 'Premier League desk'
}

Test-Case 'Pinned fixture and deterministic pick' {
    Press $homeLink
    # The schedule rotates after kickoff. Look up the fixture in the frozen index.
    Press 'Search matches'
    $edit = Find-Matching '^Search matches$' Edit
    $edit.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern).SetValue('Aston Villa Leeds')
    $link = Find-Matching $matchPattern Hyperlink
    $link.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
    Find-UI 'Aston Villa to win' 45
    Find-UI 'AI Analyst Read'
}
Test-Case 'Local model control' {
    Find-UI 'Aston Villa to win'
    Select-LocalProvider
    Find-Matching 'Ollama is not reachable'
    $disabled = Find-Matching '^Local AI not ready$' Button
    if ($disabled.Current.IsEnabled) { throw 'Unexpected read availability' }
    Find-UI 'Aston Villa to win'
    Write-Host 'Closed port, unreachable message, disabled read and original pick confirmed'
    $timer = [Diagnostics.Stopwatch]::StartNew()
    Start-LocalModels
    # Analyst status line precedes the separate setup guide in document order.
    $retry = Find-Matching '^Check again$' Button
    $retry.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
    Find-Matching '^Local AI ready\. 2 usable models available\.$'
    Wait-For { (Find-Matching '^Write the read$' Button).Current.IsEnabled }
    Find-UI 'Aston Villa to win'
    if ((Get-ModelGate) -ne 'verified') { throw 'Unverified recovery' }
    $script:recovered = $true
    Write-Host "Check again recovered two local models, enabled read and same pick in $($timer.ElapsedMilliseconds)ms"
}
if (!$script:recovered) { throw 'Missing readiness' }
foreach ($depth in @('Fast','Deep analysis')) {
    $fast = $depth -eq 'Fast'
    $mode = if ($fast) { 'fast' } else { 'deep' }
    $modelName = if ($fast) { 'llama3.2:latest' } else { 'gemma4:12b-it-qat' }
    $context = if ($fast) { 10240 } else { 14336 }
    Set-Resident $modelName $context
    $script:pending = $false
    $script:fresh = $false
    Test-Case "$depth installed read" {
        Press $depth
        $tier = if ($fast) { 'Basic' } else { 'Advanced' }
        $button = "$tier $([char]0xb7) model: $modelName"
        try {
            Find-Matching ('^' + [regex]::Escape($button) + '$') Button
            if ((Get-ModelGate) -ne 'verified') { throw 'Unverified model assignment' }
        } catch {
            Write-Host "$depth BLOCKED model selection or service inventory not confirmed"
            throw
        }
        $run = if ($fast) { 'Write the read' } else { 'Run deep analysis' }
        $limit = if ($fast) { 155 } else { 515 }
        $model = [regex]::Escape($modelName)
        Wait-For {
            (Find-UI $run).Current.IsEnabled -and !(Test-HasLabel 'Refresh read') -and
                !(Test-HasLabel 'At a glance') -and !(Test-HasLabel 'AI unavailable') -and
                !(Test-HasLabel 'Showing the deterministic analysis only')
        }
        $timer = [Diagnostics.Stopwatch]::StartNew()
        $script:pending = $true
        Press $run
        $script:lookup = 'read completion'
        $state = Wait-For {
            if (Test-HasLabel 'Refresh read') { return 'ready' }
            # A lost connection has the same heading as a completed fallback.
            if (Test-HasLabel 'Showing the deterministic analysis only') {
                if (Test-HasLabel 'AI output could not be verified against the sealed numbers; showing the local forecast only.') {
                    return 'output rejected'
                }
                if (Test-HasLabel 'The AI provider could not be reached or timed out; showing the local forecast only.') {
                    if (Test-HasLabel 'What happened') {
                        try { Press 'What happened' } catch { return 'provider unavailable or timed out' }
                    }
                    if (Test-HasLabel 'provider call timed out') { return 'provider timeout' }
                    return 'provider unavailable or timed out'
                }
                throw 'Unconfirmed job state'
            }
            if (Test-HasLabel 'AI unavailable') { throw 'Unconfirmed job state' }
            Start-Sleep -Milliseconds 750
        } $limit
        $elapsed = $timer.ElapsedMilliseconds
        $script:pending = $false
        Write-Host "$depth UI $state after ${elapsed}ms"
        if ($state -ne 'ready' -or $elapsed -gt $limit * 1000) { throw 'No fresh read in time' }
        Find-Matching "^ollama . $model . prompt "
        if ((Test-HasLabel 'cached') -or (Get-ModelGate) -ne 'verified') { throw 'Unverified read' }
        $script:fresh = $true
        Write-Host "$depth fresh UI read with $button after ${elapsed}ms"
        Find-UI 'The match story'
        $header = Find-UI 'At a glance'
        Find-UI 'Aston Villa to win'
        # Require the entire accessible verdict region, not an isolated mention in the story.
        $walker = [Windows.Automation.TreeWalker]::ControlViewWalker
        $region = $header
        for ($i = 0; $i -lt 5; $i++) {
            $next = $walker.GetNextSibling($region)
            if ($region.Current.Name -eq 'At a glance' -and $next -and $next.Current.Name -eq 'The match story') { break }
            $region = $walker.GetParent($region)
        }
        if ($i -eq 5) { throw 'Unverified verdict region' }
        $items = $region.FindAll([Windows.Automation.TreeScope]::Descendants,[Windows.Automation.Condition]::TrueCondition)
        $labels = @($items | ForEach-Object { $_.Current.Name } | Where-Object { $_ })
        $picks = @($labels | Where-Object { $_ -like 'Engine pick:*' })
        if ($picks.Count -ne 1 -or $picks[0] -ne 'Engine pick: Aston Villa' -or
            $labels -notcontains 'Aston Villa versus Leeds United' -or $labels -notcontains 'leading outcome' -or
            $labels -contains 'Draw' -or $labels -notcontains 'At a glance' -or
            ($labels -join '|') -notmatch '\|Engine pick\|Aston Villa\|leading outcome$') { throw 'Unverified header' }
        $script:paired++
        Write-Host "$depth paired header assertion observed, one engine pick Aston Villa before the match story"
    }
    if ($script:pending) { throw 'Ambiguous UI state. Stop further inference.' }
    if (!$script:fresh) {
        Set-Resident $modelName 0
        Set-Resident $modelName $context
    }
    Test-Case "$depth separate installed engine" { Test-Engine $mode }
    Set-Resident $modelName 0
}
Test-Case 'Cancellation after timed reads' { Test-Engine 'cancel' }

Test-Case 'Owned engine stop and visible recovery guidance' {
    Press $settings
    Find-UI 'Check now'
    $children = @(Get-CimInstance Win32_Process -Filter "Name='golavo-sidecar.exe'" | Where-Object { $_.ExecutablePath -eq $sidecar })
    $direct = @($children | Where-Object { $_.ParentProcessId -eq $app.Id })
    if ($direct.Count -ne 1) { throw 'No unique owned sidecar' }
    $workers = @($children | Where-Object { $_.ParentProcessId -eq $direct[0].ProcessId })
    if ($workers.Count -gt 1) { throw 'Unexpected process tree' }
    $child = if ($workers.Count) { $workers[0] } else { $direct[0] }
    $process = Get-Process -Id $child.ProcessId
    if ($process.Path -ne $sidecar -or $process.StartTime -lt $app.StartTime) { throw 'Unexpected worker' }
    $process.Kill()
    if (!$process.WaitForExit(10000)) { throw 'Worker did not exit' }
    Press $homeLink
    Press 'Premier League desk'
    Find-Matching 'quit and reopen Golavo'
}
Close-Installed
Move-Item -LiteralPath $ready -Destination "$env:RUNNER_TEMP\first-launch-ok"
Start-Installed
Test-Case 'Relaunch and recovery' {
    Press 'Premier League desk'
    Find-UI 'Show probabilities' 45
}
Close-Installed
Write-Host 'Closed twice with synthetic ledger marker intact'

} catch {
    $script:incomplete = $true
    Write-Host "UI check interrupted at line $($_.InvocationInfo.ScriptLineNumber) ($($_.Exception.GetType().Name))"
}
# Emit only allowlisted numeric runtime counters. Never print provider logs.
foreach ($log in @('stderr','stdout')) {
    foreach ($line in (Get-Content -LiteralPath "$runtime\$log.log" -ErrorAction SilentlyContinue)) {
        if ($line -match 'n_threads = (\d+) \(n_threads_batch = (\d+)\)') {
            Write-Host "Runtime threads $($Matches[1]) batch $($Matches[2])"
        } elseif ($line -match 'print_timing:.*?(prompt eval|eval) time =\s*([\d.]+) ms /\s*(\d+) tokens') {
            Write-Host "Runtime $($Matches[1]) $($Matches[2])ms for $($Matches[3]) tokens"
        } elseif ($line -match 'print_timing:.*prompt processing, n_tokens =\s*(\d+).*t =\s*([\d.]+) s') {
            Write-Host "Runtime prompt $($Matches[1]) tokens in $($Matches[2])s"
        } elseif ($line -match 'print_timing:.*n_gen =\s*(\d+), tg =\s*([\d.]+) t/s') {
            Write-Host "Runtime generated $($Matches[1]) tokens at $($Matches[2]) tokens/s"
        }
    }
}
if ($script:incomplete -or $script:paired -ne 2 -or (Get-ModelGate) -ne 'verified') { throw 'Incomplete supplemental checks' }
Write-Host 'Supplementary observations only. Private case review is required.'

param(
    [string]$OutputRoot = (Join-Path (Get-Location) 'artifacts\visual-qa'),
    [int[]]$CaptureAfterSeconds = @(0, 1, 3, 5, 8, 12),
    [string]$PwshPath = '',
    [switch]$AllowOlderPwsh,
    [switch]$IsolatedProfile,
    [switch]$KeepOpen,
    [switch]$UseConhost,
    [switch]$Demo
)

$ErrorActionPreference = 'Stop'
$windowsHost = ([Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT)
if (-not $windowsHost) { throw 'This fallback visual QA harness is Windows-only.' }
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class TToolsVisualQaNative {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
}
'@

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$runDir = Join-Path $OutputRoot $stamp
New-Item -ItemType Directory -Force -Path $runDir | Out-Null
$qaTitle = "TTools Visual QA $stamp"
$started = $null
$hostProcessName = if ($UseConhost) { 'pwsh' } else { 'WindowsTerminal' }
$terminalBefore = @(Get-Process -Name $hostProcessName -ErrorAction SilentlyContinue |
    Where-Object { $_.MainWindowHandle -ne 0 } |
    ForEach-Object { [pscustomobject]@{ id = $_.Id; hwnd = [int64]$_.MainWindowHandle; title = $_.MainWindowTitle; started = $_.StartTime } })

function Get-TerminalProcess {
    $candidates = Get-Process -Name WindowsTerminal,pwsh,powershell -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowHandle -ne 0 } |
        Sort-Object StartTime -Descending
    if ($candidates) { return $candidates[0] }
    return $null
}

function Activate-Terminal([System.Diagnostics.Process]$process) {
    if (-not $process -or $process.HasExited) { throw 'No terminal window is available.' }
    [TToolsVisualQaNative]::ShowWindow($process.MainWindowHandle, 9) | Out-Null
    [TToolsVisualQaNative]::SetForegroundWindow($process.MainWindowHandle) | Out-Null
    Start-Sleep -Milliseconds 250
}

function Set-QAWindowGeometry([System.Diagnostics.Process]$process, [int]$width = 1400, [int]$height = 900) {
    if (-not $process -or $process.HasExited -or $process.MainWindowHandle -eq 0) { throw 'The owned terminal window is not available for resize.' }
    # SWP_NOZORDER|SWP_NOACTIVATE; geometry is limited to the owned QA window.
    [TToolsVisualQaNative]::SetWindowPos($process.MainWindowHandle, [IntPtr]::Zero, 40, 40, $width, $height, 0x0004 -bor 0x0010) | Out-Null
    Start-Sleep -Milliseconds 400
}

function Send-LauncherSelection {
    # Windows Terminal hosts pwsh in a tab; use only the uniquely titled QA
    # window, never the newest global/user window.
    $hostProcess = $script:terminal
    if ($hostProcess) { Activate-Terminal $hostProcess }
    [System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
}

function Capture-TerminalWindow([System.Diagnostics.Process]$process, [string]$path) {
    if (-not $process -or $process.MainWindowHandle -eq 0) { throw 'The owned terminal window is not available for capture.' }
    $rect = New-Object TToolsVisualQaNative+RECT
    if (-not [TToolsVisualQaNative]::GetWindowRect($process.MainWindowHandle, [ref]$rect)) { throw 'GetWindowRect failed.' }
    $width = $rect.Right - $rect.Left
    $height = $rect.Bottom - $rect.Top
    if ($width -le 0 -or $height -le 0) { throw 'The terminal window has no captureable area.' }
    $bitmap = New-Object System.Drawing.Bitmap $width, $height
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    try { $graphics.CopyFromScreen($rect.Left, $rect.Top, 0, 0, $bitmap.Size) ; $bitmap.Save($path, [System.Drawing.Imaging.ImageFormat]::Png) }
    finally { $graphics.Dispose(); $bitmap.Dispose() }
}

function Stop-OwnedTree([int]$rootId) {
    $all = @(Get-CimInstance Win32_Process)
    $ids = [System.Collections.Generic.List[int]]::new()
    [void]$ids.Add($rootId)
    $changed = $true
    while ($changed) {
        $changed = $false
        foreach ($item in $all) {
            if ($ids.Contains([int]$item.ParentProcessId) -and -not $ids.Contains([int]$item.ProcessId)) {
                [void]$ids.Add([int]$item.ProcessId); $changed = $true
            }
        }
    }
    foreach ($id in ($ids | Sort-Object -Descending)) {
        Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
    }
}

$existing = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'ttools\.cmd|ttools\\.*launcher' }
if ($existing -and -not $IsolatedProfile) { throw 'An existing ttools session is already running; close it and rerun this harness so the captured run is unambiguous.' }
$pwsh = if ($PwshPath) { (Resolve-Path $PwshPath -ErrorAction Stop).Path } else { (Get-Command pwsh -ErrorAction Stop).Source }
$version = & $pwsh -NoLogo -NoProfile -Command '$PSVersionTable.PSVersion.ToString()'
if ([version]$version -lt [version]'7.7.0' -and -not $AllowOlderPwsh) { throw "PowerShell 7.7.0 or newer is required for this acceptance run; resolved $version at $pwsh. Use -AllowOlderPwsh only for explicitly limited fallback evidence." }
$wt = Get-Command wt.exe -ErrorAction SilentlyContinue
if (-not $wt) {
    $wtPath = Join-Path $env:LOCALAPPDATA 'Microsoft\WindowsApps\wt.exe'
    if (Test-Path $wtPath) { $wt = Get-Item $wtPath }
}
if (-not $wt) {
    $terminalPackage = Get-AppxPackage -Name Microsoft.WindowsTerminal -ErrorAction SilentlyContinue |
        Sort-Object Version -Descending | Select-Object -First 1
    if ($terminalPackage -and $terminalPackage.InstallLocation) {
        $wtPath = Join-Path $terminalPackage.InstallLocation 'wt.exe'
        if (Test-Path $wtPath) { $wt = Get-Item $wtPath }
    }
}
if (-not $wt -and -not $UseConhost) {
    $wtProcess = Get-Process -Name WindowsTerminal -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($wtProcess -and $wtProcess.Path) { $wt = Get-Item -LiteralPath $wtProcess.Path }
}
if (-not $wt -and -not $UseConhost) { throw 'Windows Terminal (wt.exe) is required for an isolated visual QA window.' }
$ttools = Get-Command ttools.cmd -ErrorAction SilentlyContinue
if (-not $ttools) { throw 'The installed ttools command is not available in the QA shell PATH.' }
$ttoolsDir = Split-Path $ttools.Source -Parent
$demoPython = $null
if ($Demo) {
    $installedState = Get-Content (Join-Path $env:LOCALAPPDATA 'ttools\state.json') -Raw | ConvertFrom-Json
    $demoPython = Join-Path $installedState.release 'apps\tspotify\venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $demoPython)) { throw 'Installed tSpotify Python runtime is unavailable for offline demo.' }
}
# Force a new top-level Windows Terminal window. Starting pwsh directly can be
# absorbed into an already-open user's tab, making screenshots and cleanup
# ambiguous.
$launchArgs = @('-w','new',$pwsh,'-NoLogo','-NoExit','-Command','ttools')
$profile = $null
$port = $null
if ($IsolatedProfile) {
    $profile = Join-Path $runDir 'isolated-profile'
    $port = Get-Random -Minimum 40000 -Maximum 50000
    New-Item -ItemType Directory -Force -Path $profile | Out-Null
    $installedState = Get-Content (Join-Path $env:LOCALAPPDATA 'ttools\state.json') -Raw | ConvertFrom-Json
    [ordered]@{
        schema_version = 1
        version = $installedState.version
        build_id = $installedState.build_id
        release = $installedState.release
        python = $installedState.python
        platform = $installedState.platform
        complete = $installedState.complete
        unsupported = @()
        options = $installedState.options
    } | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 (Join-Path $profile 'state.json')
    $qaApps = Join-Path $profile 'apps.local.json'
    $catalog = Get-Content (Join-Path $installedState.release 'apps.local.json') -Raw | ConvertFrom-Json
    $spotifyApp = $catalog.apps | Where-Object id -eq 'tspotify'
    if ($spotifyApp) { $spotifyApp.env.TSPOTIFY_INSTALL_PREFIX = (Join-Path $profile 'tspotify') }
    $catalog | ConvertTo-Json -Depth 10 | Set-Content -Encoding UTF8 $qaApps
    $overlay = Join-Path $profile 'overlay'
    Copy-Item (Join-Path $installedState.release 'ttools') $overlay -Recurse -Force
    $suitePath = Join-Path $overlay 'suite.py'
    $suiteText = Get-Content $suitePath -Raw
    $suiteText = $suiteText.Replace("os.environ['TTOOLS_CATALOG']=str(release/'apps.local.json')", "os.environ.setdefault('TTOOLS_CATALOG',str(release/'apps.local.json'))")
    $suiteText = $suiteText.Replace("json.loads((release/'apps.local.json').read_text(encoding='utf-8'))['apps']", "json.loads(Path(os.environ.get('TTOOLS_CATALOG',release/'apps.local.json')).read_text(encoding='utf-8'))['apps']")
    Set-Content -Encoding UTF8 $suitePath $suiteText
    $qaBin = Join-Path $profile 'bin'
    New-Item -ItemType Directory -Force -Path $qaBin | Out-Null
    $runnerText = Get-Content (Join-Path $env:LOCALAPPDATA 'ttools\runner.py') -Raw
    $runnerText = $runnerText.Replace("str(release/'apps.local.json')", "str(prefix/'apps.local.json')")
    $runnerText = $runnerText.Replace("sys.path.insert(0,str(release))", "sys.path.insert(0,str(prefix/'overlay')); sys.path.insert(1,str(release))")
    Set-Content -Encoding UTF8 (Join-Path $profile 'runner.py') $runnerText
    $appPython = Join-Path $installedState.release 'apps\tspotify\venv\Scripts\python.exe'
    @(
        '@echo off'
        ('if /I "%1"=="--app" if /I "%2"=="tspotify" (')
        ('  "{0}" -m tspotify --demo' -f $appPython)
        '  exit /b %errorlevel%'
        ')'
        ('"{0}" "{1}" %*' -f $installedState.python, (Join-Path $profile 'runner.py'))
    ) | Set-Content -Encoding ASCII (Join-Path $qaBin 'ttools.cmd')
    # The temporary profile is intentionally empty: no credentials or user
    # settings are copied. The distinct port also prevents backend IPC reuse.
    $startupScript = Join-Path $runDir 'isolated-start.ps1'
    @(
        "`$env:PATH = '$qaBin;$ttoolsDir;' + `$env:PATH"
        "`$env:TSPOTIFY_DATA_DIR = '$profile\data'"
        "`$env:TSPOTIFY_CACHE_DIR = '$profile\cache'"
        "`$env:TSPOTIFY_CONFIG_DIR = '$profile\config'"
        "`$env:TSPOTIFY_INSTALL_PREFIX = '$profile\tspotify'"
        "`$env:TSPOTIFY_PORT = '$port'"
        "`$env:TSPOTIFY_GOLIBRESPOT = 'qa-disabled'"
        "`$env:TTOOLS_AUTOUPDATE = '0'"
        "`$env:TTOOLS_PREFIX = '$profile'"
        "`$ready = [ordered]@{ marker = '$qaTitle'; powershell_pid = `$PID; started_utc = [DateTimeOffset]::UtcNow }"
        "`$ready | ConvertTo-Json | Set-Content -Encoding UTF8 '$runDir\startup-ready.json'"
        if ($Demo) {
            "& '$demoPython' -m tspotify --demo"
        } else {
            'ttools'
        }
    ) | Set-Content -Encoding UTF8 $startupScript
    $wtExecutable = if ($wt.PSObject.Properties['Source']) { $wt.Source } else { $wt.FullName }
    # Encode the command so WT/AppX cannot split paths or metacharacters while
    # forwarding it to the child PowerShell.
    $startupCommand = "& { . '$startupScript' }"
    $encodedStartup = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($startupCommand))
    if ($UseConhost) {
        $started = Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\conhost.exe') -ArgumentList $pwsh,'-NoLogo','-NoExit','-EncodedCommand',$encodedStartup -PassThru
    } else {
    # AppX forwarding can resolve a different pwsh.exe (or drop the encoded
    # payload) when only the command name is passed. Use the already resolved
    # executable path so the readiness marker belongs to this exact session.
    $quotedTitle = '"' + $qaTitle + '"'
    $quotedPwsh = '"' + $pwsh + '"'
    $started = Start-Process -FilePath $wtExecutable -ArgumentList '-w','new','new-tab','--title',$quotedTitle,$quotedPwsh,'-NoLogo','-NoExit','-EncodedCommand',$encodedStartup -PassThru
    }
} else {
    $wtExecutable = if ($wt.Source) { $wt.Source } else { $wt.FullName }
    $started = Start-Process -FilePath $wtExecutable -ArgumentList $launchArgs -PassThru
}
Start-Sleep -Seconds 2
$readyPath = Join-Path $runDir 'startup-ready.json'
$deadline = [DateTime]::UtcNow.AddSeconds(8)
do {
    $terminalAfter = @(Get-Process -Name $hostProcessName -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowHandle -ne 0 })
    $newWindows = @($terminalAfter | Where-Object {
        $hwnd = [int64]$_.MainWindowHandle
        -not ($terminalBefore.hwnd -contains $hwnd)
    })
    if ($newWindows.Count -eq 1 -and (Test-Path $readyPath)) { break }
    Start-Sleep -Milliseconds 250
} while ([DateTime]::UtcNow -lt $deadline)
if ($newWindows.Count -ne 1) {
    $snapshot = [pscustomobject]@{ before = $terminalBefore; after = @($terminalAfter | ForEach-Object { [pscustomobject]@{ id=$_.Id; hwnd=[int64]$_.MainWindowHandle; title=$_.MainWindowTitle; started=$_.StartTime } }); ready = (Test-Path $readyPath) }
    $snapshot | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 (Join-Path $runDir 'window-snapshot.json')
    throw "No unambiguous new Windows Terminal HWND was created; refusing input/capture. See $(Join-Path $runDir 'window-snapshot.json')."
}
$terminal = $newWindows[0]
$ready = Get-Content $readyPath -Raw | ConvertFrom-Json
if ($ready.marker -ne $qaTitle) { throw 'The readiness marker does not belong to this isolated QA launch; refusing input/capture.' }
$script:terminal = $terminal
Activate-Terminal $terminal
$captureWindow = $terminal
Set-QAWindowGeometry $captureWindow
if (-not $Demo) {
    # The launcher opens with the first application selected; Enter is the only selection action.
    Send-LauncherSelection
    Start-Sleep -Milliseconds 700
    # A second bounded send handles terminals that consume the first key while
    # transferring focus from the launcher host to its child tab.
    Send-LauncherSelection
}

$frames = [System.Collections.Generic.List[object]]::new()
$startedAt = [DateTimeOffset]::UtcNow
foreach ($offset in $CaptureAfterSeconds) {
    $elapsed = ([DateTimeOffset]::UtcNow - $startedAt).TotalSeconds
    $wait = $offset - $elapsed
    if ($wait -gt 0) { Start-Sleep -Milliseconds ([int]($wait * 1000)) }
    $file = Join-Path $runDir ('frame-{0:D2}s.png' -f $offset)
    Activate-Terminal $captureWindow
    Capture-TerminalWindow $captureWindow $file
    $frames.Add([pscustomobject]@{ offset_seconds = $offset; captured_utc = [DateTimeOffset]::UtcNow; path = $file })
}

function Capture-Action([string]$name) {
    Activate-Terminal $captureWindow
    $file = Join-Path $runDir ("action-{0}.png" -f $name)
    Capture-TerminalWindow $captureWindow $file
    $frames.Add([pscustomobject]@{ action = $name; captured_utc = [DateTimeOffset]::UtcNow; path = $file })
}

# Exercise only the owned QA window. These keys are intentionally best-effort:
# the manifest records the resulting frame even when an offline demo declines a mode.
[System.Windows.Forms.SendKeys]::SendWait('{F1}'); Start-Sleep -Milliseconds 350; Capture-Action 'f1'
[System.Windows.Forms.SendKeys]::SendWait('{ESC}'); Start-Sleep -Milliseconds 250
[System.Windows.Forms.SendKeys]::SendWait('{F3}'); Start-Sleep -Milliseconds 700; Capture-Action 'player-mode'
[System.Windows.Forms.SendKeys]::SendWait('{F3}'); Start-Sleep -Milliseconds 400; Capture-Action 'player-mode-reverse'
Set-QAWindowGeometry $captureWindow 1100 700; Capture-Action 'resize-small'
Set-QAWindowGeometry $captureWindow 1400 900; Capture-Action 'resize-restored'

$manifest = [pscustomobject]@{
    command = 'ttools'
    selection = 'Enter in launcher'
    powershell_version = $version
    acceptance_scope = if ([version]$version -ge [version]'7.7.0') { 'full' } else { 'limited-older-powershell' }
    isolated_profile = [bool]$IsolatedProfile
    isolated_port = $port
    terminal_process_id = $started.Id
    captured = $frames
    note = 'Frames require visual inspection; this script does not claim acceptance from capture alone.'
}
$manifest | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 (Join-Path $runDir 'manifest.json')
Write-Output (Join-Path $runDir 'manifest.json')

if (-not $KeepOpen -and $started -and -not $started.HasExited) {
    Stop-OwnedTree $started.Id
}

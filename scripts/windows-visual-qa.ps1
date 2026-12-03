param(
    [string]$OutputRoot = (Join-Path (Get-Location) 'artifacts\visual-qa'),
    [int[]]$CaptureAfterSeconds = @(0, 1, 3, 5, 8, 12),
    [string]$PwshPath = '',
    [switch]$KeepOpen
)

$ErrorActionPreference = 'Stop'
if (-not $IsWindows) { throw 'This fallback visual QA harness is Windows-only.' }

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class TToolsVisualQaNative {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
}
'@

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$runDir = Join-Path $OutputRoot $stamp
New-Item -ItemType Directory -Force -Path $runDir | Out-Null
$started = $null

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

function Capture-Desktop([string]$path) {
    $bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
    $bitmap = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    try { $graphics.CopyFromScreen($bounds.Left, $bounds.Top, 0, 0, $bitmap.Size) ; $bitmap.Save($path, [System.Drawing.Imaging.ImageFormat]::Png) }
    finally { $graphics.Dispose(); $bitmap.Dispose() }
}

$existing = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'ttools\.cmd|ttools\\.*launcher' }
if ($existing) { throw 'An existing ttools session is already running; close it and rerun this harness so the captured run is unambiguous.' }
$pwsh = if ($PwshPath) { (Resolve-Path $PwshPath -ErrorAction Stop).Path } else { (Get-Command pwsh -ErrorAction Stop).Source }
$version = & $pwsh -NoLogo -NoProfile -Command '$PSVersionTable.PSVersion.ToString()'
if ([version]$version -lt [version]'7.7.0') { throw "PowerShell 7.7.0 or newer is required for this acceptance run; resolved $version at $pwsh." }
$started = Start-Process -FilePath $pwsh -ArgumentList '-NoLogo','-NoExit','-Command','ttools' -PassThru
Start-Sleep -Seconds 2
$terminal = Get-TerminalProcess
if (-not $terminal) { throw 'The ordinary PowerShell ttools session did not expose a window.' }
Activate-Terminal $terminal
# The launcher opens with the first application selected; Enter is the only selection action.
[System.Windows.Forms.SendKeys]::SendWait('{ENTER}')

$frames = [System.Collections.Generic.List[object]]::new()
$startedAt = [DateTimeOffset]::UtcNow
foreach ($offset in $CaptureAfterSeconds) {
    $elapsed = ([DateTimeOffset]::UtcNow - $startedAt).TotalSeconds
    $wait = $offset - $elapsed
    if ($wait -gt 0) { Start-Sleep -Milliseconds ([int]($wait * 1000)) }
    $file = Join-Path $runDir ('frame-{0:D2}s.png' -f $offset)
    Capture-Desktop $file
    $frames.Add([pscustomobject]@{ offset_seconds = $offset; captured_utc = [DateTimeOffset]::UtcNow; path = $file })
}

$manifest = [pscustomobject]@{
    command = 'ttools'
    selection = 'Enter in launcher'
    terminal_process_id = $started.Id
    captured = $frames
    note = 'Frames require visual inspection; this script does not claim acceptance from capture alone.'
}
$manifest | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 (Join-Path $runDir 'manifest.json')
Write-Output (Join-Path $runDir 'manifest.json')

if (-not $KeepOpen -and $started -and -not $started.HasExited) {
    try { $started.CloseMainWindow() | Out-Null } catch { }
}

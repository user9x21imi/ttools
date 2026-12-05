param([string]$OutDir = (Join-Path (Get-Location) 'artifacts\visual-qa\live-installed'), [switch]$Play)
$ErrorActionPreference='Stop'
New-Item -ItemType Directory -Force $OutDir | Out-Null
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class LiveQaNative {
 [StructLayout(LayoutKind.Sequential)] public struct R { public int l,t,r,b; }
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte scan,uint flags,UIntPtr extra);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h,out R r);
 [DllImport("dwmapi.dll")] public static extern int DwmGetWindowAttribute(IntPtr h,uint a,out R r,uint n);
}
'@
$title="TTools Live QA $(Get-Date -Format yyyyMMdd-HHmmss)"
$wt='C:\Users\user\AppData\Local\Microsoft\WindowsApps\wt.exe'
if(-not (Test-Path $wt)) {
  $wt = (Get-Process WindowsTerminal -ErrorAction Stop | Select-Object -First 1 -ExpandProperty Path)
}
$encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes("`$host.UI.RawUI.WindowTitle='$title'; ttools --app tspotify"))
$p=Start-Process $wt -ArgumentList @('-w','new','new-tab','pwsh.exe','-NoLogo','-NoExit','-EncodedCommand',$encoded) -PassThru
Start-Sleep 5
$p=Get-Process WindowsTerminal -ErrorAction Stop | Where-Object {$_.MainWindowTitle -like "*$title*"} | Select-Object -First 1
if(-not $p){$p=Get-Process WindowsTerminal -ErrorAction Stop | Sort-Object StartTime -Descending | Select-Object -First 1}
$p.Refresh(); if($p.MainWindowHandle -eq 0){throw 'Windows Terminal window was not created'}
[LiveQaNative]::SetForegroundWindow($p.MainWindowHandle)|Out-Null
Start-Sleep .5
Start-Sleep 8
try { Get-Content (Join-Path $env:LOCALAPPDATA 'tspotify\go-librespot\config.yml') | Set-Content (Join-Path $OutDir 'config-during-run.yml') } catch {}
if($Play){
  try {
    $ready=$false
    for($i=0; $i -lt 45; $i++) {
      try { $probe=Invoke-RestMethod -Uri 'http://127.0.0.1:3678/status' -TimeoutSec 3; if($probe){$ready=$true; break} } catch { Start-Sleep 1 }
    }
    if(-not $ready){ throw 'native runtime status endpoint did not become ready' }
    $resume=Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:3678/player/play' -Body (@{uri='spotify:track:3MarUCbZjQkNxcvQPRPZtD'} | ConvertTo-Json) -ContentType 'application/json' -TimeoutSec 15
    $resume | ConvertTo-Json | Set-Content (Join-Path $OutDir 'resume.json')
    $status=$null
    for($i=0; $i -lt 30; $i++) {
      Start-Sleep 1
      try { $status=Invoke-RestMethod -Uri 'http://127.0.0.1:3678/status' -TimeoutSec 3 } catch { continue }
      if($status.track -and -not $status.buffering){ break }
    }
    if($status){ $status | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $OutDir 'status-after-resume.json') }
    if(-not $status.track){ throw 'native runtime did not expose a loaded track before capture' }
  } catch { $_.Exception.Message | Set-Content (Join-Path $OutDir 'resume-error.txt') }
}
$shell=New-Object -ComObject WScript.Shell
$shell.AppActivate($p.Id)|Out-Null
Start-Sleep 6
function Snap($name){
 [LiveQaNative+R]$r=New-Object LiveQaNative+R
 $ok=[LiveQaNative]::DwmGetWindowAttribute($p.MainWindowHandle,9,[ref]$r,16)
 if($ok -ne 0){[LiveQaNative]::GetWindowRect($p.MainWindowHandle,[ref]$r)|Out-Null}
 $w=$r.r-$r.l;$h=$r.b-$r.t;$b=New-Object System.Drawing.Bitmap $w,$h;$g=[Drawing.Graphics]::FromImage($b)
 try{$g.CopyFromScreen($r.l,$r.t,0,0,$b.Size);$b.Save((Join-Path $OutDir $name),[Drawing.Imaging.ImageFormat]::Png)}finally{$g.Dispose();$b.Dispose()}
}
Snap 'player-list.png'
[LiveQaNative]::SetForegroundWindow($p.MainWindowHandle)|Out-Null
$shell=New-Object -ComObject WScript.Shell
$shell.AppActivate($p.Id)|Out-Null
$shell.SendKeys('{F3}')
Start-Sleep 2
Snap 'player-mode.png'
[LiveQaNative]::SetForegroundWindow($p.MainWindowHandle)|Out-Null
$shell.AppActivate($p.Id)|Out-Null
$shell.SendKeys('{F3}')
Start-Sleep 2
Snap 'player-list-after-f3.png'
[pscustomobject]@{title=$title;pid=$p.Id;build=(Get-Content 'C:\Users\user\AppData\Local\ttools\state.json'|ConvertFrom-Json).build_id;files=@((Join-Path $OutDir 'player-list.png'),(Join-Path $OutDir 'player-mode.png'),(Join-Path $OutDir 'player-list-after-f3.png'))}|ConvertTo-Json|Set-Content (Join-Path $OutDir 'manifest.json')
Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue

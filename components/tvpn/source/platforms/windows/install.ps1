# One-time service/group setup. Run from an Administrator PowerShell.
param([string]$User = [Security.Principal.WindowsIdentity]::GetCurrent().Name, [switch]$CheckOnly, [string]$Runtime)
$ErrorActionPreference = 'Stop'
$gui = Join-Path $env:ProgramFiles 'OpenVPN\bin\openvpn-gui.exe'
$engine = Join-Path $env:ProgramFiles 'OpenVPN\bin\openvpn.exe'
$group = 'OpenVPN Administrators'
$service = Get-Service -Name OpenVPNServiceInteractive -ErrorAction SilentlyContinue
$installedGroup = Get-LocalGroup -Name $group -ErrorAction SilentlyContinue
$member = Get-LocalGroupMember -Group $group -ErrorAction SilentlyContinue | Where-Object {$_.Name -eq $User}
# An update of an already configured machine needs neither WinGet nor UAC.
if ((Test-Path -LiteralPath $gui -PathType Leaf) -and (Test-Path -LiteralPath $engine -PathType Leaf) -and $member -and $service -and $service.Status -eq 'Running') {
    Write-Host 'OpenVPN GUI, user permissions and Interactive Service are ready.'
    exit 0
}
if ($CheckOnly) { exit 2 }
$principal = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Open PowerShell as Administrator and run this script once with -User COMPUTER\username.'
}
if (-not (Test-Path -LiteralPath $gui -PathType Leaf) -or -not (Test-Path -LiteralPath $engine -PathType Leaf) -or -not $service -or -not $installedGroup) {
    # Let the unchanged upstream installer register its service and signed
    # drivers. No network access or package manager is needed on this machine.
    if (-not $Runtime) {
        # Source checkout and installed suite have different component layouts.
        $Runtime = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..\runtime\windows'))
        if (-not (Test-Path -LiteralPath $Runtime -PathType Container)) {
            $Runtime = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..\..\components\tvpn\runtime\windows'))
        }
    }
    $msi = Join-Path $Runtime 'OpenVPN-2.7.9-I002-amd64.msi'
    if (-not (Test-Path -LiteralPath $msi -PathType Leaf)) { throw 'Bundled VPN engine is missing. Repair the TTools installation.' }
    $expected = 'd050efadc6cabc4e304eb810dd7fedfc54b859d34730ab9cdcb22d61eb86ab7a'
    if ((Get-FileHash -LiteralPath $msi -Algorithm SHA256).Hash -ne $expected) { throw 'Bundled VPN engine checksum mismatch.' }
    $signature = Get-AuthenticodeSignature -LiteralPath $msi
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch '(^|,\s*)O=OpenVPN Inc\.(,|$)') {
        throw 'Bundled VPN engine signature is not valid for OpenVPN Inc.'
    }
    $log = Join-Path $env:TEMP ('ttools-openvpn-' + [guid]::NewGuid() + '.log')
    $msiArgs = @('/i',('"'+$msi+'"'),'/qn','/norestart','ADDLOCAL=OpenVPN,OpenVPN.GUI,OpenVPN.Documentation,Drivers,Drivers.OvpnDco,Drivers.TAPWindows6','/L*v',('"'+$log+'"'))
    $installed = Start-Process (Join-Path $env:SystemRoot 'System32\msiexec.exe') -WindowStyle Hidden -Wait -PassThru -ArgumentList $msiArgs
    if ($installed.ExitCode -notin @(0,3010)) { throw "Bundled VPN engine installation failed ($($installed.ExitCode)). Log: $log" }
    if ($installed.ExitCode -eq 3010) { Write-Host 'Windows requires a restart to finish VPN driver installation.' }
    if (-not (Test-Path -LiteralPath $gui -PathType Leaf)) { throw 'Bundled VPN engine did not install its GUI. Repair TTools.' }
}
if (-not (Get-LocalGroup -Name $group -ErrorAction SilentlyContinue)) { throw 'The OpenVPN Administrators group is missing. Repair the official OpenVPN installation.' }
if (-not (Get-LocalGroupMember -Group $group | Where-Object {$_.Name -eq $User})) {
    Add-LocalGroupMember -Group $group -Member $User
}
Set-Service -Name OpenVPNServiceInteractive -StartupType Automatic
Start-Service -Name OpenVPNServiceInteractive
Write-Host 'Setup complete. Sign out and back in once, then run start-windows.cmd as your normal user.'

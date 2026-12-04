param([Parameter(Mandatory=$true)][string]$Setup)
$ErrorActionPreference = 'Stop'
$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$argsList = @('-NoProfile','-File',('"'+$Setup+'"'),'-User',('"'+$user+'"'))
$process = Start-Process powershell.exe -Verb RunAs -Wait -PassThru -ArgumentList $argsList
if ($process.ExitCode -ne 0) { throw 'VPN administrator setup failed or was cancelled.' }
Write-Host 'VPN permissions may require signing out and back in once.'

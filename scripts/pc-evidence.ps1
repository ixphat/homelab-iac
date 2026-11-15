# Read-only PC baseline check for the CIS IG1 assessment (B-02). Changes nothing.
# Prints no computer name, user name or serials, so the output can go into docs/evidence-log.md.
# Run in a normal PowerShell; run as admin to also get the BitLocker line.
$ErrorActionPreference = 'SilentlyContinue'
function Show($label, $value) { '{0,-34} {1}' -f $label, $(if ($null -eq $value -or "$value" -eq '') { 'n/a' } else { $value }) }
function Reg($path, $name) { (Get-ItemProperty -Path $path -Name $name).$name }
function PowerIdx($sub, $setting) {
    # AC/DC index of a power setting in the active scheme, in seconds (0 = never)
    $out = powercfg /q SCHEME_CURRENT $sub $setting
    $ac = ($out | Select-String 'Current AC Power Setting Index: (0x[0-9a-f]+)').Matches.Groups[1].Value
    $dc = ($out | Select-String 'Current DC Power Setting Index: (0x[0-9a-f]+)').Matches.Groups[1].Value
    if ($ac) { 'AC {0} / DC {1}' -f [Convert]::ToInt32($ac, 16), [Convert]::ToInt32($dc, 16) }
}

"== PC baseline evidence, $(Get-Date -Format 'yyyy-MM-dd HH:mm zzz') =="

"`n-- OS and updates (2.2, 7.3) --"
$os = Get-CimInstance Win32_OperatingSystem
$ubr = Reg 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' 'UBR'
$disp = Reg 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' 'DisplayVersion'
Show 'OS' "$($os.Caption) $disp (build $($os.BuildNumber).$ubr)"
Show 'Windows Update service' (Get-Service wuauserv).StartType
$au = (New-Object -ComObject Microsoft.Update.AutoUpdate).Results
Show 'Last successful update search' $au.LastSearchSuccessDate
Show 'Last successful update install' $au.LastInstallationSuccessDate
$hf = Get-HotFix | Where-Object InstalledOn | Sort-Object InstalledOn -Descending | Select-Object -First 1
Show 'Newest hotfix' "$($hf.HotFixID) on $($hf.InstalledOn.ToString('yyyy-MM-dd'))"
Show 'Reboot pending' (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired')

"`n-- Defender (10.1, 10.2) --"
$mp = Get-MpComputerStatus
Show 'Antivirus enabled' $mp.AntivirusEnabled
Show 'Real-time protection' $mp.RealTimeProtectionEnabled
Show 'Tamper protection' $mp.IsTamperProtected
Show 'Engine / product version' "$($mp.AMEngineVersion) / $($mp.AMProductVersion)"
Show 'Signatures updated' $mp.AntivirusSignatureLastUpdated
Show 'Signature age (days)' $mp.AntivirusSignatureAge

"`n-- Firewall (4.5) --"
foreach ($p in Get-NetFirewallProfile) { Show "Profile $($p.Name)" "Enabled=$($p.Enabled) Inbound=$($p.DefaultInboundAction)" }

"`n-- Screen lock (4.3) --"
Show 'Display off after (s)' (PowerIdx SUB_VIDEO VIDEOIDLE)
Show 'Sleep after (s)' (PowerIdx SUB_SLEEP STANDBYIDLE)
# "If you've been away" setting: 0 = every time (display off or sleep)
Show 'Sign-in after away (s)' (Reg 'HKCU:\Control Panel\Desktop' 'DelayLockInterval')
# Modern Standby: display off = low-power sleep, so the lock applies after the display timer
$avail = ((powercfg /a | Out-String) -split 'not available')[0] # text before the "not available" list
Show 'Modern Standby (S0)' ($avail -match 'S0 Low Power Idle')
Show 'Machine inactivity limit (s)' (Reg 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System' 'InactivityTimeoutSecs')
Show 'Screen saver on / secure / (s)' ('{0} / {1} / {2}' -f (Reg 'HKCU:\Control Panel\Desktop' 'ScreenSaveActive'), (Reg 'HKCU:\Control Panel\Desktop' 'ScreenSaverIsSecure'), (Reg 'HKCU:\Control Panel\Desktop' 'ScreenSaveTimeOut'))

"`n-- Autoplay (10.3) --"
Show 'AutoPlay off (user setting)' (Reg 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\AutoplayHandlers' 'DisableAutoplay')
Show 'NoDriveTypeAutoRun (machine)' (Reg 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\Explorer' 'NoDriveTypeAutoRun')
Show 'NoDriveTypeAutoRun (user)' (Reg 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Policies\Explorer' 'NoDriveTypeAutoRun')

"`n-- Browsers (9.1) --"
$browsers = @{
    'Edge'    = "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
    'Chrome'  = "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
    'Firefox' = "$env:ProgramFiles\Mozilla Firefox\firefox.exe"
    'Brave'   = "$env:ProgramFiles\BraveSoftware\Brave-Browser\Application\brave.exe"
}
foreach ($b in $browsers.GetEnumerator() | Sort-Object Name) {
    $v = (Get-Item $b.Value).VersionInfo.ProductVersion
    if ($v) { Show $b.Name $v }
}

"`n-- Accounts and encryption (5.4, 3.6) --"
# Group SID, not IsInRole: UAC hides admin rights in a normal shell
Show 'Daily account is local admin' ([bool]((whoami /groups) -match 'S-1-5-32-544'))
$bl = Get-BitLockerVolume -MountPoint $env:SystemDrive
Show 'BitLocker on system drive' $(if ($bl) { "$($bl.VolumeStatus), protection $($bl.ProtectionStatus)" } else { 'n/a (run as admin)' })

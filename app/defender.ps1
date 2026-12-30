# On GitHub's clean Windows, with Microsoft Defender on: the zip as a finished download, each file alone, and the app installing and changing itself.
# Stops the release when Defender says anything about our files, or when it does not block the harmless test file, which means it was not looking.
param([string]$Zip, [string]$Asi, [string]$Simples)          # Simples: the zip without the app
$ErrorActionPreference = 'Continue'; $mp = 'C:\Program Files\Windows Defender\MpCmdRun.exe'; $d = "$env:RUNNER_TEMP\av"; mkdir "$d\control", "$d\zip" | Out-Null
Set-Service WinDefend -StartupType Automatic; Start-Service WinDefend; Start-Sleep 8
Get-MpPreference | % { $_.ExclusionPath } | ? { $_ } | % { Remove-MpPreference -ExclusionPath $_ }
Set-MpPreference -MAPSReporting Advanced -SubmitSamplesConsent NeverSend -DisableRealtimeMonitoring $false -DisableIOAVProtection $false -DisableBehaviorMonitoring $false -DisableArchiveScanning $false
& $mp -SignatureUpdate | Out-Null
foreach ($i in 1..20) { $s = Get-MpComputerStatus; if ($s.RealTimeProtectionEnabled -and $s.IoavProtectionEnabled) { break }; Set-MpPreference -DisableRealtimeMonitoring $false; Start-Sleep 4 }
# IAttachmentExecute is what browsers call when a download ends
Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices;
[ComImport, Guid("73db1241-1e85-4581-8e4f-a81e1d0f8c57"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IAtt {
  void SetClientTitle([MarshalAs(UnmanagedType.LPWStr)] string s); void SetClientGuid(ref Guid g); void SetLocalPath([MarshalAs(UnmanagedType.LPWStr)] string s);
  void SetFileName([MarshalAs(UnmanagedType.LPWStr)] string s); void SetSource([MarshalAs(UnmanagedType.LPWStr)] string s); void SetReferrer([MarshalAs(UnmanagedType.LPWStr)] string s);
  void CheckPolicy(); void Prompt(IntPtr h, int p, out int a); [PreserveSig] int Save();
}
[ComImport, Guid("4125dd96-e03a-4103-8f70-e0597d803b9c")] public class Att {}
public static class A { public static int Go(string f, string u) { var a = (IAtt)new Att(); var g = new Guid("11111111-2222-3333-4444-555555555555"); a.SetClientGuid(ref g); a.SetLocalPath(f); a.SetSource(u); a.SetReferrer("https://github.com/Balziere44/refuge-ptbr"); return a.Save(); } }
'@
$control = $false; $how = @()
foreach ($i in 1..5) {                                        # it can take a moment to wake up after it says it is on
  $f = "$d\control\eicar$i.zip"; curl.exe -sSLfo $f https://secure.eicar.org/eicar_com.zip; $n = (Get-Item $f -EA SilentlyContinue).Length; $c = [A]::Go($f, 'https://secure.eicar.org/eicar_com.zip'); Start-Sleep 6
  $control = $n -gt 0 -and $c -ne 0; $how += "try ${i}: $n bytes, answer 0x$($c.ToString('x8'))"; if ($control) { break }; Start-Sleep 10
}
Copy-Item $Zip "$d\zip\Refuge-PT-BR.zip"; $z = [A]::Go("$d\zip\Refuge-PT-BR.zip", 'https://github.com/Balziere44/refuge-ptbr/releases/latest/download/Refuge-PT-BR.zip')
$n2 = Split-Path $Simples -Leaf; Copy-Item $Simples "$d\zip\$n2"; $z2 = [A]::Go("$d\zip\$n2", "https://github.com/Balziere44/refuge-ptbr/releases/latest/download/$n2")
Expand-Archive "$d\zip\Refuge-PT-BR.zip" "$d\zip\x"; Expand-Archive "$d\zip\$n2" "$d\zip\y"; $scan = foreach ($f in Get-ChildItem "$d\zip" -Recurse -File) { & $mp -Scan -ScanType 3 -File $f.FullName -DisableRemediation | Out-Null; if ($LASTEXITCODE) { "$($f.Name) exit $LASTEXITCODE" } }
Set-Content "$d\any.exe" 'only its name matters here'; $t = python "$PSScriptRoot\testar_troca.py" "$d\any.exe" "$d\t" $Asi; Start-Sleep 15
$ev = @(Get-WinEvent -FilterHashtable @{LogName = 'Microsoft-Windows-Windows Defender/Operational'; Id = 1006, 1015, 1116, 1117} -EA SilentlyContinue | % { ($_.Message -split "`n" | Select-String '^\s*(Name|Path)\s*:' | % { $_.Line.Trim() }) -join ' ' } | select -Unique)
# the event log sometimes stays silent on this machine, so Defender's own list is read too
$ev += @(Get-MpThreatDetection -EA SilentlyContinue | % { "threat $($_.ThreatID) " + ($_.Resources -join ' ') })
$ours = @($ev | ? { $_ -notmatch '\\av\\control\\' }); $log = if ($ev | ? { $_ -match '\\av\\control\\' }) { 'has the test file' } else { 'SILENT, so only the answers above count' }
$o = @("Defender $($s.AntivirusSignatureVersion), real time $($s.RealTimeProtectionEnabled), test file caught: $control ($($how -join '; '))", "zip as a download: $(if ($z) { 'BLOCKED' } else { 'clean' })", "zip without the app: $(if ($z2) { 'BLOCKED' } else { 'clean' })", "$(@(Get-ChildItem "$d\zip" -Recurse -File).Count) files one by one: $(if ($scan) { $scan -join ', ' } else { 'clean' })") + $t + @("alerts about our files: $($ours.Count) (the log $log)") + $ours
$o; "::notice title=defender::" + (($o -join '%0A') -replace "`r", '')
if (!$control) { '::error::Defender was not looking'; exit 1 }
if ($z -or $z2 -or $scan -or $ours.Count -or $t[-1] -ne 'ALL OK') { '::error::see the notice above'; exit 1 }
exit 0

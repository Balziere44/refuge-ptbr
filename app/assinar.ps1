# Signs dist\versao.txt -> dist\versao.sig. The private key is made once, in ..\chave, encrypted for this Windows user (DPAPI), and is never published.
# Losing it means players must download the app again: it opens only in this Windows account.
param([Parameter(Mandatory)][string]$Arquivo)
$ErrorActionPreference = 'Stop'; Add-Type -AssemblyName System.Security
$pasta = Join-Path $PSScriptRoot '..\chave'; $cofre = Join-Path $pasta 'privada.dpapi'
if (-not (Test-Path $cofre)) {
  if (Select-String -Path "$PSScriptRoot\Nucleo.cs" -Pattern '<RSAKeyValue>' -Quiet) { throw 'The app already carries a public key, but the private one is missing.' }
  New-Item -ItemType Directory -Force $pasta | Out-Null
  $n = New-Object Security.Cryptography.RSACryptoServiceProvider 3072; $n.PersistKeyInCsp = $false
  [IO.File]::WriteAllBytes($cofre, [Security.Cryptography.ProtectedData]::Protect([Text.Encoding]::UTF8.GetBytes($n.ToXmlString($true)), $null, 'CurrentUser'))
  $cs = [IO.File]::ReadAllText("$PSScriptRoot\Nucleo.cs"); [IO.File]::WriteAllText("$PSScriptRoot\Nucleo.cs", $cs.Replace('@CHAVE@', $n.ToXmlString($false)))
}
$r = New-Object Security.Cryptography.RSACryptoServiceProvider; $r.PersistKeyInCsp = $false
$r.FromXmlString([Text.Encoding]::UTF8.GetString([Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($cofre), $null, 'CurrentUser')))
$pub = $r.ToXmlString($false); if (-not [IO.File]::ReadAllText("$PSScriptRoot\Nucleo.cs").Contains($pub)) { throw 'The public key in Nucleo.cs is not the one of this private key.' }
[IO.File]::WriteAllBytes([IO.Path]::ChangeExtension($Arquivo, '.sig'), $r.SignData([IO.File]::ReadAllBytes($Arquivo), 'SHA256'))

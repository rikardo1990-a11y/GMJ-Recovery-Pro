from pathlib import Path
import sys, zipfile, hashlib, urllib.request
base, output = map(Path, sys.argv[1:3])
# Fido is distributed unmodified, with its GPL-3.0-or-later license.
# The blob IDs were obtained from the official upstream v1.72 tag.
upstream = "https://raw.githubusercontent.com/pbatard/Fido/v1.72/"
vendor = {}
for name, sha, target in [
 ("Fido.ps1","2eded2d625c773be85942c4324c22848234611cc","payload/GMJ-Fido.ps1"),
 ("LICENSE.txt","94a9ed024d3859793618152ea559a168bbcbb5e2","payload/GMJ-Fido-LICENSE.txt"),
]:
 with urllib.request.urlopen(upstream+name, timeout=60) as response:
  body=response.read(2_000_000)
 assert hashlib.sha1(b"blob "+str(len(body)).encode()+b"\0"+body).hexdigest()==sha, "Fido upstream blob mismatch: "+name
 vendor[target]=body
resolver=r'''param([ValidateSet('10','11')][string]$Win,[ValidateSet('pt-BR','en-US','es-ES')][string]$Language,[ValidateSet('x64','x86')][string]$Architecture)
$ErrorActionPreference='Stop'
if($Win -eq '11' -and $Architecture -ne 'x64'){throw 'Windows 11 não está disponível em x86.'}
$fido=Join-Path $PSScriptRoot 'GMJ-Fido.ps1'
if(-not(Test-Path -LiteralPath $fido -PathType Leaf)){throw 'Componente Fido não encontrado. Atualize o executável GMJ.'}
# A separate Windows PowerShell process isolates Fido's exit statements.
# Only the original, bundled Fido script is used; no remote script is executed.
$lang=switch($Language){'pt-BR'{'Brazil'} 'en-US'{'^English$|^English \(United States\)$|^English \(US\)$'} 'es-ES'{'^Spanish$|^Spanish \(Spain\)$'}}
$ps=Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$psi=New-Object Diagnostics.ProcessStartInfo
$psi.FileName=$ps
$psi.Arguments='-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "'+$fido+'" -Win '+$Win+' -Rel Latest -Lang "'+$lang+'" -Arch '+$Architecture+' -PlatformArch x64 -GetUrl'
$psi.UseShellExecute=$false;$psi.CreateNoWindow=$true
$psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true
$psi.StandardOutputEncoding=[Text.Encoding]::UTF8;$psi.StandardErrorEncoding=[Text.Encoding]::UTF8
$p=New-Object Diagnostics.Process;$p.StartInfo=$psi
try{
 if(-not $p.Start()){throw 'Não foi possível iniciar Fido.'}
 $stdout=$p.StandardOutput.ReadToEndAsync();$stderr=$p.StandardError.ReadToEndAsync()
 if(-not $p.WaitForExit(150000)){try{$p.Kill()}catch{};throw 'A Microsoft não respondeu dentro do limite de consulta.'}
 $lines=$stdout.GetAwaiter().GetResult() -split '\r?\n'
 $errors=$stderr.GetAwaiter().GetResult()
 if($p.ExitCode -ne 0){throw ('Fido retornou '+$p.ExitCode+'. '+((@($lines | Where-Object {$_ -match '(?i)error|invalid|failed|unavailable|blocked'}) | Select-Object -Last 3) -join ' '))}
 $valid=@(foreach($line in $lines){
  $uri=$null
  if([Uri]::TryCreate($line.Trim(),[UriKind]::Absolute,[ref]$uri) -and $uri.Scheme -eq 'https' -and $uri.IsDefaultPort -and -not $uri.UserInfo -and $uri.DnsSafeHost -in @('software.download.prss.microsoft.com','software-static.download.prss.microsoft.com','software-download.microsoft.com','download.microsoft.com','software.download.microsoft.com') -and $uri.AbsolutePath.EndsWith('.iso',[StringComparison]::OrdinalIgnoreCase)){
   $file=[IO.Path]::GetFileName([Uri]::UnescapeDataString($uri.AbsolutePath))
   if($file -match '(?i)(?:^|[_-])(x64|x86|x32|arm64)(?:v\d+)?(?:[_.-]|$)'){
    $arch=$Matches[1].ToLowerInvariant();if($arch -eq 'x32'){$arch='x86'}
    if($arch -ne $Architecture){continue}
   }
   $uri.AbsoluteUri
  }
 })
 $valid=@($valid|Sort-Object -Unique)
 if($valid.Count -ne 1){throw 'Fido não retornou um link oficial de ISO inequívoco para a opção selecionada.'}
 [pscustomobject]@{Url=$valid[0];Hash=''}|ConvertTo-Json -Compress
}finally{$p.Dispose()}
'''
with zipfile.ZipFile(base) as z, zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')):
   s=b.decode('utf-8').replace('0.8.2','0.8.3').replace('GMJ-082-','GMJ-083-')
   if n=='payload/GMJ-IsoResolve.ps1':
    s='\ufeff'+resolver
   if n=='payload/GMJ-Prepare.ps1':
    old="'GMJ-IsoResolve.ps1','GMJ-IsoTransfer.cs'"
    assert old in s
    s=s.replace(old,"'GMJ-IsoResolve.ps1','GMJ-Fido.ps1','GMJ-Fido-LICENSE.txt','GMJ-IsoTransfer.cs'")
   if n=='payload/GMJ-IsoDownload.ps1':
    s=s.replace('O aplicativo consulta a Microsoft, baixa a ISO e registra seu SHA-256. Nenhum disco será formatado.','Consulta oficial via Fido (mesmo componente do Rufus). Se a Microsoft bloquear, utilize a alternativa manual. Nenhum disco será formatado.')
    old="catch{Info ('Não foi possível obter automaticamente a ISO. A Microsoft pode limitar a consulta. '+$_.Exception.Message);return}"
    assert old in s
    s=s.replace(old,"catch{Info ('Fido não conseguiu obter a ISO oficial. '+$_.Exception.Message+' Se a Microsoft bloquear, tente a alternativa manual na biblioteca.');return}")
   if n=='payload/LEIA-ME.txt':
    s+='\nDownload de ISO: usa Fido v1.72, de Pete Batard, sem alterações. Licença GPL-3.0 ou posterior em GMJ-Fido-LICENSE.txt. Fonte exata: https://github.com/pbatard/Fido/tree/v1.72 . O GMJ solicita somente o link e usa seu próprio transferidor. A Microsoft pode limitar o acesso. O SHA-256 local não substitui o hash oficial.\n'
   b=s.encode('utf-8')
  out.writestr(n,b)
 for n,b in vendor.items():out.writestr(n,b)
 print("Fido v1.72: original and license verified; included in source archive.")

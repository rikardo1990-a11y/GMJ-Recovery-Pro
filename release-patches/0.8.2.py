from pathlib import Path
import sys, zipfile
base=Path(sys.argv[1]); output=Path(sys.argv[2])
with zipfile.ZipFile(base) as z, zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  body=z.read(n)
  if n.endswith(('.ps1','.c','.txt','.yml')):
   s=body.decode('utf-8').replace('0.8.1','0.8.2').replace('GMJ-081-','GMJ-082-')
   if n=='payload/Gerar-WinPE.ps1':
    old='function Native([string]$command,[string[]]$argsList){& $command @argsList;if($LASTEXITCODE -ne 0){throw "$command falhou: $LASTEXITCODE"}}'
    new=r'''$dism=Join-Path $AdkRoot 'Deployment Tools\amd64\DISM\dism.exe'
if(-not(Test-Path -LiteralPath $dism -PathType Leaf)){throw "DISM do ADK ausente: $dism. Repare os componentes Deployment Tools do ADK."}
$diag=Join-Path $env:SystemDrive ('GMJ-DISM-'+[guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $diag)
$script:gmjDismStep=0
Write-Host ('DISM do ADK: '+$dism+' | Versao: '+(Get-Item -LiteralPath $dism).VersionInfo.FileVersion)
Write-Host "Registros DISM: $diag"
function Native([string]$command,[string[]]$argsList){
 $exe=$command;$logPath=$null
 if($command -eq 'dism.exe'){
  $exe=$dism;$script:gmjDismStep++
  $logPath=Join-Path $diag ('DISM-{0:D2}.log' -f $script:gmjDismStep)
  $argsList+=@("/LogPath:$logPath",'/LogLevel:4')
 }
 Write-Host ('ETAPA: '+$command+' '+($argsList -join ' '))
 & $exe @argsList
 $code=$LASTEXITCODE
 if($code -ne 0){
  Write-Host ('FALHA: '+$command+' | codigo '+$code+' | '+($argsList -join ' '))
  if($logPath -and (Test-Path -LiteralPath $logPath)){
   Write-Host "Log completo: $logPath"
   Get-Content -LiteralPath $logPath -Tail 100 -ErrorAction SilentlyContinue | Write-Host
  }
  throw "$command falhou: $code. Etapa: $($argsList -join ' '). Registros: $diag"
 }
}'''
    assert old in s
    s=s.replace(old,new).replace("'WinPE-WMI','WinPE-Scripting','WinPE-NetFX'","'WinPE-WMI','WinPE-NetFX','WinPE-Scripting'")
    s=s.replace(" Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'GMJ-IsoDownload.ps1') -Destination $app", " Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'GMJ-IsoDownload.ps1') -Destination $app\n Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'GMJ-IsoResolve.ps1') -Destination $app")
    s=s.replace("}catch{if($mounted){& dism.exe /Unmount-Image \"/MountDir:$mount\" /Discard};throw}",r'''}catch{
 $failure=$_
 if($mounted){try{Native 'dism.exe' @('/Unmount-Image',"/MountDir:$mount",'/Discard')}catch{Write-Warning ('Falha ao descartar apenas a montagem GMJ: '+$_.Exception.Message)}}
 throw $failure
}''')
   if n=='payload/GMJ-Prepare.ps1':
    s=s.replace("'GMJ-IsoDownload.ps1','GMJ-IsoTransfer.cs'","'GMJ-IsoDownload.ps1','GMJ-IsoResolve.ps1','GMJ-IsoTransfer.cs'")
    s=s.replace('O download de ISOs do Windows usa links oficiais selecionados pelo usuário.','A biblioteca consulta os links oficiais do Windows automaticamente quando disponível.')
   body=s.encode('utf-8')
  out.writestr(n,body)

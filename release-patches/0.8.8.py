from pathlib import Path
import sys,zipfile
base,output=map(Path,sys.argv[1:3])
module=r'''
# Offline boot triage. No repartitioning, formatting, boot-sector writes or
# automatic CHKDSK. A distinct physical disk is required for backup and logs.
function GMJBootDecision([bool]$safe,[int]$windowsCount,[int]$efiCount,[bool]$readable,[bool]$missing,[int]$bcdCode){
 if(-not $safe -or $windowsCount -ne 1 -or $efiCount -ne 1 -or -not $readable){return 'blocked'}
 if($missing){return 'repair'}
 if($bcdCode -ne 0){return 'review'}
 return 'no-evidence'
}
function GMJOfflineDiskWarnings($disk){
 $warnings=New-Object 'System.Collections.Generic.List[string]'
 if([string]$disk.HealthStatus -ne 'Healthy' -or $disk.IsOffline -or $disk.IsReadOnly){$warnings.Add('Estado do disco não permite reparo automático.')}
 $available=$false
 try{
  $serial=([string]$disk.SerialNumber).Trim()
  $physical=@(Get-PhysicalDisk -ErrorAction Stop|Where-Object {$serial -and ([string]$_.SerialNumber).Trim() -eq $serial -and $_.Size -eq $disk.Size})
  if($physical.Count -eq 1){
   if([string]$physical[0].HealthStatus -ne 'Healthy'){$warnings.Add('Disco físico com alerta de saúde.')}
   $r=Get-StorageReliabilityCounter -PhysicalDisk $physical[0] -ErrorAction Stop
   foreach($key in @('ReadErrorsUncorrected','WriteErrorsUncorrected','Wear')){
    if($null -ne $r.$key){
     $available=$true
     if(($key -eq 'Wear' -and [double]$r.$key -ge 90) -or ($key -ne 'Wear' -and [double]$r.$key -gt 0)){$warnings.Add($key+': '+$r.$key)}
    }
   }
  }
 }catch{}
 [pscustomobject]@{Warnings=@($warnings.ToArray());CountersAvailable=$available}
}
function GMJAssertOfflineTarget($disk,$os,$efi,[string]$letter){
 $current=SameDisk $disk
 $p=Get-Partition -DriveLetter $os.DriveLetter -ErrorAction Stop
 $q=Get-Partition -DriveLetter $letter -ErrorAction Stop
 if($p.DiskNumber -ne $current.Number -or $p.PartitionNumber -ne $os.PartitionNumber -or $p.Offset -ne $os.Offset -or $p.Size -ne $os.Size -or $q.DiskNumber -ne $current.Number -or $q.PartitionNumber -ne $efi.PartitionNumber -or $q.Offset -ne $efi.Offset -or $q.Size -ne $efi.Size -or $q.GptType -ne '{c12a7328-f81f-11d2-ba4b-00a0c93ec93b}'){throw 'O disco ou as partições mudaram. Operação interrompida.'}
 if(-not(Test-Path -LiteralPath ($os.DriveLetter+':\Windows\System32\config\SYSTEM') -PathType Leaf)){throw 'Windows offline não está acessível.'}
 if((Get-Volume -DriveLetter $letter -ErrorAction Stop).FileSystem -ne 'FAT32'){throw 'Partição EFI incompatível.'}
}
function GMJIntelligentRepair {
 if(-not $pe){Info 'Para reparar o Windows que não inicia, reinicie pelo pendrive e abra a imagem GMJ Recovery. No Windows atual, use SFC e DISM na tela Reparar Windows.';return}
 NeedPE
 $parts=@(Get-Partition -ErrorAction Stop|Where-Object {$_.DriveLetter -and ($_.DriveLetter+':') -ne $env:SystemDrive})
 $wins=@(foreach($p in $parts){if(Test-Path -LiteralPath ($p.DriveLetter+':\Windows\System32\config\SYSTEM') -PathType Leaf){$p}})
 if(-not $wins.Count){Info 'Nenhum Windows acessível. Confira a central de drivers de armazenamento e o desbloqueio legítimo do BitLocker com a chave de recuperação. Nenhum reparo foi feito.';return}
 $os=if($wins.Count -eq 1){$wins[0]}else{PickItem 'Mais de um Windows localizado: escolha o sistema' $wins {param($p) "Disco $($p.DiskNumber) | $($p.DriveLetter):\Windows"}}
 if(-not $os){return}
 $disk=Get-Disk -Number $os.DiskNumber -ErrorAction Stop
 $root=$os.DriveLetter+':\';$windir=Join-Path $root 'Windows'
 $facts=GMJOfflineDiskWarnings $disk
 $lines=New-Object 'System.Collections.Generic.List[string]'
 $lines.Add('Windows localizado: '+$windir)
 $lines.Add((DiskLabel $disk))
 $lines.Add('Saúde informada: '+$disk.HealthStatus)
 $lines.Add($(if($facts.CountersAvailable){'Contadores de desgaste/erros consultados, quando expostos.'}else{'SMART detalhado indisponível: isso não comprova que o disco está saudável.'}))
 foreach($w in $facts.Warnings){$lines.Add('ALERTA: '+$w)}
 if(Test-Path -LiteralPath (Join-Path $windir 'WinSxS\pending.xml')){$lines.Add('Alterações pendentes detectadas. Não serão revertidas automaticamente.')}
 try{
  $eventPath=Join-Path $windir 'System32\winevt\Logs\System.evtx'
  if(Test-Path -LiteralPath $eventPath){
   $ev=@(Get-WinEvent -FilterHashtable @{Path=$eventPath;ID=7,11,15,51,55,57,98,129,140,153,157;StartTime=(Get-Date).AddDays(-14)} -MaxEvents 80 -ErrorAction Stop|Where-Object {$_.ProviderName -match '^(disk|Ntfs|Microsoft-Windows-Ntfs|storahci|stornvme|storport|Microsoft-Windows-StorPort|iaStor.*|volmgr|partmgr)$'})
   if($ev.Count){$lines.Add('Eventos recentes de armazenamento: '+$ev.Count+' (podem ser de outro disco/controlador).');$facts.Warnings+=@('Histórico de armazenamento exige revisão.')}
  }
 }catch{if($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*'){$lines.Add('Histórico offline indisponível.')}}
 $efi=@(Get-Partition -DiskNumber $disk.Number -ErrorAction Stop|Where-Object {$_.GptType -eq '{c12a7328-f81f-11d2-ba4b-00a0c93ec93b}'})
 $lines.Add('Partições EFI neste disco: '+$efi.Count)
 $safe=($facts.Warnings.Count -eq 0 -and $disk.PartitionStyle -eq 'GPT' -and $disk.BusType -in @('SATA','ATA','NVMe','SAS','RAID','SCSI','Virtual','File Backed Virtual') -and $disk.SerialNumber -and $disk.UniqueId -and -not $disk.IsBoot)
 $eligible=GMJBootDecision $safe $wins.Count $efi.Count $true $true 0
 if($eligible -eq 'blocked'){
  $lines.Add('Reparo automático bloqueado: saúde, identidade, múltiplos sistemas ou estrutura de boot fora dos critérios. Para MBR/Legacy, use o reparo oficial do Windows.')
  Info ($lines -join [Environment]::NewLine);return
 }
 if(-not(Confirm (($lines -join [Environment]::NewLine)+[Environment]::NewLine+[Environment]::NewLine+'Examinar a partição EFI? Pode ser atribuída uma letra temporária. Nenhum arquivo de boot será modificado nesta etapa.'))){return}
 $dest=Folder 'Escolha uma pasta em OUTRO disco físico para relatório e eventual backup EFI.'
 if(-not $dest){return}
 $store=LocalStorage $dest;DiskDistinct $disk $store.Disk
 $part=$efi[0];$letter=[string]$part.DriveLetter;$added=$false
 $out=Join-Path $dest ('GMJ-Reparo-'+[guid]::NewGuid().ToString('N'))
 [void](New-Item -ItemType Directory -Path $out)
 $reportPath=Join-Path $out 'diagnostico.txt'
 try{
  $now=SameDisk $disk
  $live=Get-Partition -DiskNumber $now.Number -PartitionNumber $part.PartitionNumber -ErrorAction Stop
  if($live.Offset -ne $part.Offset -or $live.Size -ne $part.Size -or $live.GptType -ne $part.GptType){throw 'Partição EFI mudou.'}
  $letter=[string]$live.DriveLetter
  if($letter -notmatch '^[A-Za-z]$'){
   $letter=@('Z','Y','V','U','T','S','R'|Where-Object {-not(Get-PSDrive -Name $_ -ErrorAction SilentlyContinue) -and -not(Get-Partition -DriveLetter $_ -ErrorAction SilentlyContinue)})|Select-Object -First 1
   if(-not $letter){throw 'Sem letra temporária disponível.'}
   Add-PartitionAccessPath -DiskNumber $part.DiskNumber -PartitionNumber $part.PartitionNumber -AccessPath ($letter+':\') -ErrorAction Stop
   $added=$true
  }
  GMJAssertOfflineTarget $disk $os $part $letter
  $efiRoot=$letter+':\';[void](Get-ChildItem -LiteralPath $efiRoot -Force -ErrorAction Stop)
  $bootDir=Join-Path $efiRoot 'EFI\Microsoft\Boot'
  $bcd=Join-Path $bootDir 'BCD';$mgr=Join-Path $bootDir 'bootmgfw.efi'
  $missing=(-not(Test-Path -LiteralPath $bcd -PathType Leaf -ErrorAction Stop) -or -not(Test-Path -LiteralPath $mgr -PathType Leaf -ErrorAction Stop))
  $code=0
  if(Test-Path -LiteralPath $bcd -PathType Leaf -ErrorAction Stop){$code=RunTool 'bcdedit.exe' @('/store',$bcd,'/enum','all') (Join-Path $out 'bcd-antes.log');$lines.Add('Consulta BCD: retorno '+$code)}
  if($missing){$lines.Add('Arquivo BCD e/ou gerenciador EFI ausente.')}
  $decision=GMJBootDecision $true $wins.Count $efi.Count $true $missing $code
  $lines.Add('Resultado: '+$decision)
  [IO.File]::WriteAllLines($reportPath,$lines.ToArray())
  if($decision -eq 'review'){Info ('BCD não pôde ser consultado. Não é prova de corrupção; revise o log antes de usar o reparo EFI manual. '+$reportPath);return}
  if($decision -eq 'repair'){
   if(-not(Confirm (($lines -join [Environment]::NewLine)+[Environment]::NewLine+[Environment]::NewLine+'Reconstruir os arquivos EFI/BCD neste disco? Confirme que os arquivos pessoais estão salvos. O GMJ fará backup da estrutura EFI existente. Tenha a chave BitLocker, se aplicável.'))){return}
   GMJAssertOfflineTarget $disk $os $part $letter
   $targetNow=LocalStorage $dest;DiskDistinct $disk $targetNow.Disk
   if($targetNow.Disk.UniqueId -ne $store.Disk.UniqueId -or $targetNow.Disk.Number -ne $store.Disk.Number){throw 'Unidade de backup mudou.'}
   if(@((GMJOfflineDiskWarnings $disk).Warnings).Count){throw 'Alerta de saúde: reparo cancelado.'}
   $efiFiles=Join-Path $efiRoot 'EFI'
   if(Test-Path -LiteralPath $efiFiles -PathType Container){
    $rc=RunTool 'robocopy.exe' @($efiFiles,(Join-Path $out 'EFI-antes'),'/E','/XJ','/R:1','/W:1','/COPY:DAT') (Join-Path $out 'backup-efi.log')
    if($rc -lt 0 -or $rc -ge 8){throw 'Backup EFI incompleto. Nenhum reparo executado.'}
   }
   GMJAssertOfflineTarget $disk $os $part $letter
   $rc=RunTool 'bcdboot.exe' @($windir,'/s',($letter+':'),'/f','UEFI') (Join-Path $out 'bcdboot.log')
   $lines.Add('BCDBoot: retorno '+$rc)
   if($rc -ne 0){throw 'BCDBoot não concluiu. Consulte o relatório; backup preservado.'}
   if(-not(Test-Path -LiteralPath $mgr -PathType Leaf) -or -not(Test-Path -LiteralPath $bcd -PathType Leaf)){throw 'Arquivos esperados não encontrados após BCDBoot.'}
   $rc=RunTool 'bcdedit.exe' @('/store',$bcd,'/enum','all') (Join-Path $out 'bcd-depois.log')
   $lines.Add('Verificação BCD após reparo: retorno '+$rc)
   if($rc -ne 0){throw 'Não foi possível validar o BCD reconstruído.'}
   $lines.Add('Arquivos EFI presentes e BCD legível. Inicialização real ainda não testada. NVRAM/firmware não modificados.')
  }else{$lines.Add('Nenhuma ausência de arquivos de boot detectada; não reconstruído automaticamente.')}
  if(Confirm 'Verificar arquivos do sistema com SFC offline (sem reparar)? Pode demorar. Em caso de suspeita de falha física, cancele.'){
   GMJAssertOfflineTarget $disk $os $part $letter
   $rc=RunTool 'sfc.exe' @('/verifyonly',('/offbootdir='+$efiRoot),('/offwindir='+$windir),('/offlogfile='+(Join-Path $out 'sfc-offline.log'))) (Join-Path $out 'sfc-saida.log')
   $lines.Add('SFC verificação: retorno '+$rc+'; consulte o log para interpretar.')
   if(Confirm 'Deseja tentar reparar arquivos do Windows com SFC offline? Somente se a verificação indicar corrupção e houver backup dos arquivos pessoais.'){
    GMJAssertOfflineTarget $disk $os $part $letter
    if(@((GMJOfflineDiskWarnings $disk).Warnings).Count){throw 'Alerta de saúde: reparo cancelado.'}
    $rc=RunTool 'sfc.exe' @('/scannow',('/offbootdir='+$efiRoot),('/offwindir='+$windir),('/offlogfile='+(Join-Path $out 'sfc-reparo.log'))) (Join-Path $out 'sfc-reparo-saida.log')
    $lines.Add('SFC reparação: retorno '+$rc+'; consulte os logs. O resultado não confirma que o Windows inicia.')
   }
  }
  Info (($lines -join [Environment]::NewLine)+[Environment]::NewLine+'Relatório: '+$reportPath+[Environment]::NewLine+'Reinicie sem o pendrive para testar o sistema.')
 }catch{$lines.Add('ERRO: '+$_.Exception.Message);throw}
 finally{
  try{[IO.File]::WriteAllLines($reportPath,$lines.ToArray())}catch{}
  if($added){
   try{$q=Get-Partition -DriveLetter $letter -ErrorAction Stop;$d=Get-Disk -Number $q.DiskNumber -ErrorAction Stop;if($d.UniqueId -eq $disk.UniqueId -and $q.PartitionNumber -eq $part.PartitionNumber -and $q.Offset -eq $part.Offset){Remove-PartitionAccessPath -DiskNumber $q.DiskNumber -PartitionNumber $q.PartitionNumber -AccessPath ($letter+':\') -ErrorAction Stop}}catch{Info ('Não foi possível remover a letra temporária EFI: '+$letter)}
  }
 }
}
[void](Button $repair 'Windows não inicia - reparação inteligente' 16 325 390 {GMJIntelligentRepair})
[void](Label $repair 'Inicie pelo USB para detectar o Windows, examinar o boot e reparar EFI/BCD com backup prévio.' 16 375 780 55)
[void](Button $boot 'Diagnosticar e reparar inicialização' 16 460 390 {GMJIntelligentRepair})
'''
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.8.7','0.8.8').replace('GMJ-087-','GMJ-088-')
   if n=='payload/GMJ-Advanced.ps1':
    # Existing boot tab may contain controls at 460; locate the new button
    # on the repair page only, which has no other controls below 305.
    s+='\n'+module.replace("[void](Button $boot 'Diagnosticar e reparar inicialização' 16 460 390 {GMJIntelligentRepair})","")+'\n'
   if n=='payload/GMJ-Recovery.ps1':
    old='{$tabs.SelectedTab=$repair})'
    # Existing home card now directly opens the diagnosis in WinPE.
    lines=s.splitlines(keepends=True)
    changed=False
    for i,line in enumerate(lines):
     if 'Button $gmjStartTab' in line and 'Reparar Windows' in line and old in line:
      lines[i]=line.replace(old,'{if($pe){GMJIntelligentRepair}else{$tabs.SelectedTab=$repair}})');changed=True
    assert changed,'home repair card not found'
    s=''.join(lines)
   b=s.encode('utf-8')
  out.writestr(n,b)
print('0.8.8: offline boot diagnosis, conservative EFI repair, SFC and logs.')

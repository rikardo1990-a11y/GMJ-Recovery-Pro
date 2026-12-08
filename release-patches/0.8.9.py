from pathlib import Path
import sys,zipfile
base,output=map(Path,sys.argv[1:3])
module=r'''
# Windows image recovery: use DISM servicing only, never apply an install image.
function GMJImageField([string]$text,[string]$key){
 $m=[regex]::Match($text,'(?im)^\s*'+[regex]::Escape($key)+'\s*:\s*([^\r\n]+)')
 if($m.Success){return $m.Groups[1].Value.Trim()}
 return ''
}
function GMJRepairSourceMatch($target,$source){
 if(-not $target.Version -or -not $source.Version -or -not $target.Edition -or -not $source.Edition -or -not $target.Arch -or -not $source.Arch -or -not $target.Languages -or -not $source.Languages){return $false}
 if($target.Edition -ine $source.Edition -or $target.Arch -ine $source.Arch){return $false}
 if($target.Version.Major -ne $source.Version.Major -or $target.Version.Minor -ne $source.Version.Minor -or $target.Version.Build -ne $source.Version.Build -or $source.Version.Revision -lt $target.Version.Revision){return $false}
 foreach($lang in $target.Languages){if($lang -notin $source.Languages){return $false}}
 return $true
}
function GMJImageMeta([string]$text){
 $ver=GMJImageField $text 'Version'
 $sp=GMJImageField $text 'ServicePack Build'
 $v=$null
 if(-not [version]::TryParse($ver,[ref]$v)){return}
 if($v.Revision -lt 0){if($sp -notmatch '^\d+$'){return};$v=[version]::new($v.Major,$v.Minor,$v.Build,[int]$sp)}
 $langs=@([regex]::Matches($text,'(?im)^\s*([a-z]{2,3}-[a-z]{2,4}(?:-[a-z]{2,4})?)\s*(?:\(Default\))?\s*$')|ForEach-Object {$_.Groups[1].Value})
 $arch=(GMJImageField $text 'Architecture').ToLowerInvariant()
 if($arch -eq 'amd64'){$arch='x64'}
 [pscustomobject]@{Version=$v;Edition=(GMJImageField $text 'Edition');Arch=$arch;Languages=$langs}
}
function GMJKernelArch([string]$root){
 $stream=[IO.File]::OpenRead((Join-Path $root 'Windows\System32\ntoskrnl.exe'))
 $reader=New-Object IO.BinaryReader($stream)
 try{
  if($reader.ReadUInt16() -ne 0x5a4d){throw 'Cabeçalho do kernel inválido.'}
  $stream.Position=60;$offset=$reader.ReadUInt32()
  if($offset -gt ($stream.Length-6)){throw 'Cabeçalho PE inválido.'}
  $stream.Position=$offset
  if($reader.ReadUInt32() -ne 0x4550){throw 'Assinatura PE inválida.'}
  switch($reader.ReadUInt16()){0x8664{return 'x64'};0x14c{return 'x86'};0xaa64{return 'arm64'};default{throw 'Arquitetura não identificada.'}}
 }finally{$reader.Dispose();$stream.Dispose()}
}
function GMJReadDism([string[]]$argsList,[string]$log,[string]$scratch){
 $exe=Join-Path $env:SystemRoot 'System32\dism.exe'
 if(-not(Test-Path -LiteralPath $exe -PathType Leaf)){throw 'DISM indisponível.'}
 SetBusy $true 'Consultando metadados reais da imagem Windows...'
 try{
  $old=$ErrorActionPreference;$ErrorActionPreference='Continue'
  try{$result=@(& $exe /English @argsList "/ScratchDir:$scratch" "/LogPath:$log.dism.log" 2>&1);$code=$LASTEXITCODE}finally{$ErrorActionPreference=$old}
  $text=($result|Out-String)
  [IO.File]::WriteAllText($log,$text)
  if($code -ne 0){throw "DISM retornou $code. Consulte $log"}
  return $text
 }finally{SetBusy $false 'Consulta encerrada.'}
}
function GMJAssertImageTarget($disk,$os,$store,[string]$dest){
 $now=SameDisk $disk
 $p=Get-Partition -DriveLetter $os.DriveLetter -ErrorAction Stop
 if($p.DiskNumber -ne $now.Number -or $p.PartitionNumber -ne $os.PartitionNumber -or $p.Offset -ne $os.Offset -or $p.Size -ne $os.Size){throw 'A partição Windows mudou.'}
 if(($os.DriveLetter+':') -eq $env:SystemDrive -or -not(Test-Path -LiteralPath ($os.DriveLetter+':\Windows\System32\config\SYSTEM') -PathType Leaf)){throw 'Windows offline inacessível.'}
 $dst=LocalStorage $dest;DiskDistinct $now $dst.Disk
 if(-not $dst.Disk.UniqueId -or $dst.Disk.UniqueId -ne $store.Disk.UniqueId -or $dst.Disk.Number -ne $store.Disk.Number){throw 'Unidade de relatórios mudou.'}
 if(@((GMJOfflineDiskWarnings $now).Warnings).Count){throw 'Alerta de saúde. Faça backup antes de tentar reparar.'}
}
function GMJCheckSourcePath([string]$file,$disk){
 $source=LocalStorage ([IO.Path]::GetDirectoryName($file));DiskDistinct $disk $source.Disk
 $item=Get-Item -LiteralPath $file -ErrorAction Stop
 if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Fonte redirecionada não permitida.'}
 if($item.Extension -notin @('.iso','.wim','.esd')){throw 'Selecione ISO, WIM ou ESD.'}
 if(Test-Path -LiteralPath ($file+'.sha256') -PathType Leaf){
  $expected=([IO.File]::ReadAllText($file+'.sha256')).Trim()
  if($expected -notmatch '^[a-fA-F0-9]{64}$' -or (Hash $file) -ine $expected){throw 'SHA-256 registrado não confere.'}
 }
}
function GMJMountRepairIso([string]$file){
 if(-not(Get-Command Mount-DiskImage -ErrorAction SilentlyContinue)){throw 'Montagem ISO indisponível neste WinPE. Prepare a fonte WIM/ESD no Windows iniciado.'}
 $prior=Get-DiskImage -ImagePath $file -ErrorAction Stop
 if($prior.Attached){throw 'ISO já montada. Selecione o arquivo install.wim/esd diretamente, ou desmonte a ISO primeiro.'}
 try{
  $mounted=Mount-DiskImage -ImagePath $file -Access ReadOnly -PassThru -ErrorAction Stop
  $vols=@($mounted|Get-Volume -ErrorAction Stop|Where-Object {$_.DriveLetter})
  if($vols.Count -ne 1){throw 'A ISO não forneceu uma única unidade acessível.'}
  $dir=$vols[0].DriveLetter+':\sources'
  foreach($name in @('install.wim','install.esd')){
   $p=Join-Path $dir $name
   if(Test-Path -LiteralPath $p -PathType Leaf){return $p}
  }
  throw 'A ISO não possui install.wim ou install.esd.'
 }catch{
  try{if((Get-DiskImage -ImagePath $file -ErrorAction Stop).Attached){Dismount-DiskImage -ImagePath $file -ErrorAction Stop}}catch{}
  throw
 }
}
function GMJRepairLibraryFiles {
 $dirs=@()
 if($script:gmjPortableRoot -and $script:gmjPortableRoot -ne $PSScriptRoot){$dirs+=Join-Path $script:gmjPortableRoot 'Sistemas';$dirs+=Join-Path $script:gmjPortableRoot 'Fontes-de-reparo'}
 if($script:library){$dirs+=$script:library}
 foreach($dir in @($dirs|Sort-Object -Unique)){
  if(Test-Path -LiteralPath $dir -PathType Container){
   Get-ChildItem -LiteralPath $dir -File -ErrorAction SilentlyContinue|Where-Object {$_.Extension -in @('.iso','.wim','.esd') -and -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint)}|ForEach-Object {$_.FullName}
  }
 }
}
function GMJRepairFromImage {
 NeedPE
 $wins=@(Get-Partition -ErrorAction Stop|Where-Object {$_.DriveLetter -and ($_.DriveLetter+':') -ne $env:SystemDrive -and (Test-Path -LiteralPath ($_.DriveLetter+':\Windows\System32\config\SYSTEM') -PathType Leaf)})
 if(-not $wins.Count){Info 'Windows offline não localizado. Confira drivers e BitLocker.';return}
 $os=if($wins.Count -eq 1){$wins[0]}else{PickItem 'Selecione o Windows a recuperar' $wins {param($p) ('Disco '+$p.DiskNumber+' | '+$p.DriveLetter+':\Windows')}}
 if(-not $os){return}
 $disk=SameDisk (Get-Disk -Number $os.DiskNumber -ErrorAction Stop)
 $health=GMJOfflineDiskWarnings $disk
 if($health.Warnings.Count){throw ('Faça backup antes de reparar: '+($health.Warnings -join '; '))}
 if(-not(Confirm ("Windows localizado: "+$os.DriveLetter+':\Windows'+[Environment]::NewLine+(DiskLabel $disk)+[Environment]::NewLine+'Este assistente verifica e repara componentes do Windows, não formata nem reinstala. Confirme que já fez backup dos arquivos importantes e não há suspeita de falha física. SMART indisponível não significa disco saudável.'))){return}
 $dest=Folder 'Escolha uma pasta em outro disco físico para logs e temporários.'
 if(-not $dest){return}
 $store=LocalStorage $dest;DiskDistinct $disk $store.Disk
 if(-not $store.Disk.UniqueId -or $store.Volume.SizeRemaining -lt 4GB){throw 'A unidade de apoio deve ter identidade e pelo menos 4 GB livres.'}
 $out=Join-Path $dest ('GMJ-Recuperacao-'+[guid]::NewGuid().ToString('N'))
 [void](New-Item -ItemType Directory -Path $out)
 $scratch=Join-Path $out 'Scratch';[void](New-Item -ItemType Directory -Path $scratch)
 $root=$os.DriveLetter+':\';$lines=New-Object 'System.Collections.Generic.List[string]'
 $lines.Add('Windows: '+$root);$lines.Add((DiskLabel $disk))
 $mountedIso=$null
 try{
  GMJAssertImageTarget $disk $os $store $dest
  $editionText=GMJReadDism @("/Image:$root",'/Get-CurrentEdition') (Join-Path $out 'edicao.log') $scratch
  $intlText=GMJReadDism @("/Image:$root",'/Get-Intl') (Join-Path $out 'idioma.log') $scratch
  $version=$null
  if(-not [version]::TryParse((GMJImageField $editionText 'Image Version'),[ref]$version) -or $version.Revision -lt 0){throw 'Versão exata do Windows não pôde ser confirmada.'}
  $langs=@([regex]::Matches($intlText,'(?im)^\s*(?:Default system UI language|Installed language\(s\))\s*:\s*([a-z]{2,3}-[a-z]{2,4}(?:-[a-z]{2,4})?)\s*$')|ForEach-Object {$_.Groups[1].Value}|Sort-Object -Unique)
  $target=[pscustomobject]@{Version=$version;Edition=(GMJImageField $editionText 'Current Edition');Arch=(GMJKernelArch $root);Languages=$langs}
  if(-not $target.Edition -or -not $langs.Count){throw 'Edição ou idioma não pôde ser confirmado.'}
  $lines.Add(('Sistema: '+$target.Version+' | '+$target.Edition+' | '+$target.Arch+' | '+($langs -join ', ')))
  $code=RunTool 'dism.exe' @('/English',"/Image:$root",'/Cleanup-Image','/ScanHealth',"/ScratchDir:$scratch",('/LogPath:'+(Join-Path $out 'scan-dism.log'))) (Join-Path $out 'scan.log')
  $lines.Add('ScanHealth: '+$code)
  if($code -ne 0){throw 'Não foi possível verificar os componentes. Consulte os logs; nenhuma fonte será aplicada.'}
  $scan=Get-Content -LiteralPath (Join-Path $out 'scan.log') -Raw
  if($scan -match '(?i)No component store corruption detected'){
   Info 'DISM não encontrou corrupção no repositório de componentes. Use a verificação SFC e a reparação de boot, se necessário.';return
  }
  if($scan -notmatch '(?i)The component store is repairable'){throw 'O resultado não confirmou corrupção reparável. Consulte o relatório.'}
  $candidates=@(GMJRepairLibraryFiles|Sort-Object -Unique|Select-Object -First 30)
  if($candidates.Count){
   if(-not(Confirm ("Corrupção reparável detectada. Consultar as "+$candidates.Count+" imagens da biblioteca? Confirme que são imagens oficiais e confiáveis. Nenhuma ISO será modificada."))){return}
  }else{
   $dlg=New-Object Windows.Forms.OpenFileDialog;$dlg.Filter='Imagens Windows|*.iso;*.wim;*.esd'
   try{if($dlg.ShowDialog($f) -ne 'OK'){return};$candidates=@($dlg.FileName)}finally{$dlg.Dispose()}
   if(-not(Confirm 'Confirme que a fonte selecionada é oficial e confiável.')){return}
  }
  $match=$null;$n=0
  foreach($file in $candidates){
   $n++;$mountedIso=$null
   try{
    GMJCheckSourcePath $file $disk
    $source=$file
    if([IO.Path]::GetExtension($file) -ieq '.iso'){$source=GMJMountRepairIso $file;$mountedIso=$file}
    $summary=GMJReadDism @('/Get-ImageInfo',"/ImageFile:$source") (Join-Path $out "fonte-$n.log") $scratch
    $indexes=@([regex]::Matches($summary,'(?im)^\s*Index\s*:\s*(\d+)\s*$')|ForEach-Object {[int]$_.Groups[1].Value}|Sort-Object -Unique|Select-Object -First 30)
    foreach($index in $indexes){
     $detail=GMJReadDism @('/Get-ImageInfo',"/ImageFile:$source","/Index:$index") (Join-Path $out "fonte-$n-indice-$index.log") $scratch
     $meta=GMJImageMeta $detail
     if($meta -and (GMJRepairSourceMatch $target $meta)){$match=[pscustomobject]@{File=$file;Source=$source;Index=$index;Meta=$meta};break}
    }
   }catch{$lines.Add('Fonte indisponível: '+$file+' | '+$_.Exception.Message)}
   if($match){break}
   if($mountedIso){Dismount-DiskImage -ImagePath $mountedIso -ErrorAction Stop;$mountedIso=$null}
  }
  if(-not $match){Info ('Nenhuma fonte compatível encontrada. Use ISO com a mesma compilação, edição, arquitetura, idiomas e atualização igual ou mais recente. Se a montagem ISO não funcionar no WinPE, prepare WIM/ESD no Windows. Relatório: '+$out);return}
  $lines.Add('Fonte compatível: '+$match.File+' | índice '+$match.Index+' | '+$match.Meta.Version)
  if(-not(Confirm (($lines -join [Environment]::NewLine)+[Environment]::NewLine+'Executar DISM RestoreHealth usando apenas a fonte selecionada? Não será executado Apply-Image ou formatação.'))){return}
  GMJAssertImageTarget $disk $os $store $dest
  GMJCheckSourcePath $match.File $disk
  $sourcePath=$match.Source;$idx=$match.Index
  if([IO.Path]::GetExtension($sourcePath) -ieq '.esd'){
   if((Get-Volume -DriveLetter $store.Root[0] -ErrorAction Stop).SizeRemaining -lt 16GB){throw 'Reserve pelo menos 16 GB livres para converter ESD em WIM.'}
   $converted=Join-Path $out 'Fonte-temporaria.wim'
   $rc=RunTool 'dism.exe' @('/English','/Export-Image',"/SourceImageFile:$sourcePath","/SourceIndex:$idx","/DestinationImageFile:$converted",'/Compress:max','/CheckIntegrity',"/ScratchDir:$scratch",('/LogPath:'+(Join-Path $out 'export-dism.log'))) (Join-Path $out 'export.log')
   if($rc -ne 0){throw 'Não foi possível preparar fonte WIM.'}
   $sourcePath=$converted;$idx=1
  }
  GMJAssertImageTarget $disk $os $store $dest
  $rc=RunTool 'dism.exe' @('/English',"/Image:$root",'/Cleanup-Image','/RestoreHealth',("/Source:WIM:"+$sourcePath+':'+$idx),'/LimitAccess',"/ScratchDir:$scratch",('/LogPath:'+(Join-Path $out 'restore-dism.log'))) (Join-Path $out 'restore.log')
  $lines.Add('RestoreHealth: '+$rc)
  if($rc -notin @(0,3010)){throw 'DISM não concluiu o reparo. Consulte os logs. O Windows não foi reinstalado.'}
  if($rc -eq 3010){Info ('DISM solicitou reinicialização. Teste o Windows antes de continuar. Relatório: '+$out);return}
  GMJAssertImageTarget $disk $os $store $dest
  $rc=RunTool 'dism.exe' @('/English',"/Image:$root",'/Cleanup-Image','/ScanHealth',"/ScratchDir:$scratch",('/LogPath:'+(Join-Path $out 'check-dism.log'))) (Join-Path $out 'check.log')
  $lines.Add('ScanHealth após reparo: '+$rc)
  $verified=($rc -eq 0 -and (Get-Content -LiteralPath (Join-Path $out 'check.log') -Raw) -match '(?i)No component store corruption detected')
  $lines.Add('Verificação do repositório de componentes: '+$verified)
  Info (($lines -join [Environment]::NewLine)+[Environment]::NewLine+'Em seguida, use SFC offline e teste a inicialização. O reparo do repositório não comprova que o Windows já inicia.')
 }catch{$lines.Add('ERRO: '+$_.Exception.Message);throw}
 finally{
  try{[IO.File]::WriteAllLines((Join-Path $out 'relatorio.txt'),$lines.ToArray())}catch{}
  if($mountedIso){try{Dismount-DiskImage -ImagePath $mountedIso -ErrorAction Stop}catch{Info 'Não foi possível desmontar a ISO; nenhuma imagem foi apagada.'}}
 }
}
# Prepare WIM/ESD in normal Windows for machines whose WinPE cannot mount ISOs.
function GMJPrepareRepairSource {
 if($pe){Info 'Prepare a fonte no Windows iniciado.';return}
 $dlg=New-Object Windows.Forms.OpenFileDialog;$dlg.Filter='Imagem oficial Windows|*.iso'
 try{if($dlg.ShowDialog($f) -ne 'OK'){return};$file=$dlg.FileName}finally{$dlg.Dispose()}
 $dest=Folder 'Escolha a pasta Sistemas do USB Universal.'
 if(-not $dest){return}
 if(-not(Confirm 'Confirme que a ISO é oficial. Será copiado somente install.wim/esd, sem formatar nem alterar a ISO. A cópia ocupa vários GB.')){return}
 $source=GMJMountRepairIso $file
 try{
  $name=[IO.Path]::GetFileNameWithoutExtension($file)+'-'+[IO.Path]::GetFileName($source)
  $final=Join-Path $dest $name
  if((Test-Path -LiteralPath $final) -or (Test-Path -LiteralPath ($final+'.sha256'))){throw 'Fonte já existe. Não será sobrescrita.'}
  $storage=LocalStorage $dest
  if($storage.Volume.SizeRemaining -lt (Get-Item -LiteralPath $source).Length){throw 'Espaço insuficiente no destino.'}
  $temp=$final+'.gmj-partial-'+[guid]::NewGuid().ToString('N')
  SetBusy $true 'Copiando e conferindo fonte de recuperação...'
  try{
   [IO.File]::Copy($source,$temp,$false)
   $hash=Hash $source
   if((Hash $temp) -ne $hash){throw 'Cópia não conferiu.'}
   [IO.File]::Move($temp,$final)
   [IO.File]::WriteAllText($final+'.sha256',$hash)
  }finally{if(Test-Path -LiteralPath $temp){Remove-Item -LiteralPath $temp -Force};SetBusy $false 'Preparação encerrada.'}
  Info ('Fonte de recuperação preparada: '+$final)
 }finally{Dismount-DiskImage -ImagePath $file -ErrorAction Stop}
}
[void](Button $repair 'Recuperar Windows usando imagem ISO' 16 445 420 {GMJRepairFromImage})
[void](Label $repair 'Procura fonte compatível e usa DISM para reparar componentes, sem instalar ou formatar.' 16 495 780 55)
[void](Button $lib 'Preparar fonte de recuperação (WIM/ESD)' 16 735 390 {GMJPrepareRepairSource})
'''
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.8.8','0.8.9').replace('GMJ-088-','GMJ-089-')
   if n=='payload/GMJ-Advanced.ps1':
    assert 'function GMJIntelligentRepair' in s
    # Offer servicing after existing boot triage has finished and its mount has been released.
    anchor="  Info (($lines -join [Environment]::NewLine)+[Environment]::NewLine+'Relatório: '+$reportPath+[Environment]::NewLine+'Reinicie sem o pendrive para testar o sistema.')"
    assert anchor in s
    s=s.replace(anchor,anchor+"\n  $offerImage=$true",1)
    start=s.index('function GMJIntelligentRepair {')
    end=s.index("\n[void](Button $repair 'Windows não inicia",start)
    block=s[start:end]
    assert block.rstrip().endswith('}')
    block=block.replace('function GMJIntelligentRepair {','function GMJIntelligentRepair {\n $offerImage=$false',1)
    pos=block.rfind('}')
    block=block[:pos]+" if($offerImage -and (Confirm 'Deseja verificar também o repositório de componentes e procurar uma ISO compatível para reparação?')){GMJRepairFromImage}\n"+block[pos:]
    s=s[:start]+block+s[end:]
    s+='\n'+module+'\n'
   if n=='payload/GMJ-Recovery.ps1':
    old='{if($pe){GMJIntelligentRepair}else{$tabs.SelectedTab=$repair}}'
    assert old in s
    s=s.replace(old,'{$tabs.SelectedTab=$repair}',1)
   b=s.encode('utf-8')
  out.writestr(n,b)
print('0.8.9: matching recovery source, DISM offline, WIM/ESD preparation, verified logs.')

"""GMJ Recovery Pro 1.6.0 - funcoes novas aprovadas em 22/12/2026.

Lote que o Ricardo mandou adiantar ("ADIANTAR TODAS", 11:32) e trazer
logo ("PODE TRASER A 1.6 LOGO", 15:22). Ordem do ESCOPO.md da 1.5.0:
botoes do pendrive (4o/4p) -> Liberar espaco (4r) -> Migrar perfil (4k)
-> retomada + rollback (4l) -> metade local do login (4m).

Parte 1 (este arquivo, por enquanto): os dois botoes do pendrive na aba
Sistemas / ISO.
- "Ejetar pendrive" (4o): recusa com operacao em andamento; confirma;
  um ajudante destacado espera o aplicativo fechar e so entao ejeta a
  letra da unidade do pendrive (Shell.Application), terminando no
  estado "seguro remover" do Windows.
- "Preparar novo pendrive" (4p): clona o pendrive atual (pasta raiz do
  aplicativo) para OUTRA unidade removivel escolhida; avisa que o
  destino sera APAGADO (confirmacao forte), copia com robocopy pela
  janela de execucao (com Pausar/Parar da 1.4.0), confere o hash do
  executavel principal no destino e oferece ejetar o pendrive novo.
"""

import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

base, output = map(Path, sys.argv[1:3])


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected number of matches for ' + old[:65])
    return text.replace(old, new, 1)


# ------------------------------------------------- botoes do pendrive
def fix_main_pendrive(text):
    # Funcoes inseridas antes da RefreshLibrary da aba Sistemas / ISO.
    text = edit(text,
        "function RefreshLibrary {",
        r"""function GMJAppDriveRoot {
 $exe=[Diagnostics.Process]::GetCurrentProcess().MainModule.FileName
 return [IO.Path]::GetPathRoot($exe)
}
function GMJEjectDrive([string]$drive,[bool]$closeApp) {
 $helper=Join-Path $env:TEMP ('GMJ-Ejetar-'+[guid]::NewGuid().ToString('N')+'.ps1')
 $code='$pidToWait='+$PID+';$drive='''+$drive+''';Wait-Process -Id $pidToWait -ErrorAction SilentlyContinue;Start-Sleep -Milliseconds 900;$shell=New-Object -ComObject Shell.Application;$item=$shell.Namespace(17).ParseName($drive);if($item){$item.InvokeVerb(''Eject'')}'
 [IO.File]::WriteAllText($helper,$code,[Text.Encoding]::UTF8)
 Start-Process powershell.exe -WindowStyle Hidden -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$helper+'"'))
 if($closeApp){$f.Close()}
}
function GMJEjectPendrive {
 if($script:busy){Info 'Há uma operação em andamento. Pare ou aguarde o fim antes de ejetar o pendrive.';return}
 $drive=GMJAppDriveRoot
 $ld=Get-CimInstance Win32_LogicalDisk -Filter ("DeviceID='"+$drive.TrimEnd('\')+"'") -ErrorAction SilentlyContinue
 if(-not $ld -or $ld.DriveType -ne 2){Info 'O aplicativo não está rodando de um pendrive removível nesta sessão. A ejeção vale para o modo portátil (pendrive).';return}
 if(-not(Confirm ("Ejetar o pendrive "+$drive+"?`nO aplicativo será fechado e o Windows vai liberar a unidade para remoção segura."))){return}
 Info 'O aplicativo vai fechar agora e o pendrive será ejetado. Aguarde o aviso do Windows antes de retirar.'
 GMJEjectDrive $drive $true
}
function GMJClonePendrive {
 if($script:busy){Info 'Há uma operação em andamento. Aguarde o fim antes de preparar outro pendrive.';return}
 $srcDrive=GMJAppDriveRoot
 $exe=[Diagnostics.Process]::GetCurrentProcess().MainModule.FileName
 $srcRoot=[IO.Path]::GetDirectoryName($exe)
 $targets=@(Get-CimInstance Win32_LogicalDisk -Filter "DriveType=2" -ErrorAction Stop | Where-Object {($_.DeviceID+'\') -ne $srcDrive} | ForEach-Object {[pscustomobject]@{Letra=$_.DeviceID;Rotulo=('{0}  {1:N1} GB livres de {2:N1} GB' -f $_.DeviceID,($_.FreeSpace/1GB),($_.Size/1GB))}})
 if(-not $targets.Count){Info 'Nenhum outro pendrive removível encontrado. Conecte o pendrive novo e tente de novo.';return}
 $pick=PickItem 'Selecione o pendrive NOVO (destino da cópia)' $targets {param($t) $t.Rotulo}
 if(-not $pick){return}
 $dst=$pick.Letra+'\'
 if($dst -eq $srcDrive){Info 'O destino é o próprio pendrive atual. Operação cancelada.';return}
 if(-not(Confirm ("ATENÇÃO: TODO o conteúdo de "+$dst+" será APAGADO e substituído pela cópia deste pendrive ("+$srcDrive+").`nContinuar?"))){return}
 $typed=Ask 'Confirmação final' ("Digite APAGAR "+$pick.Letra+" para autorizar a limpeza do destino.")
 if($typed -cne ('APAGAR '+$pick.Letra)){Info 'Confirmação não confere. Nada foi apagado.';return}
 SetBusy $true 'Apagando o destino e clonando o pendrive...'
 try{
  Get-ChildItem -LiteralPath $dst -Force -ErrorAction Stop | Remove-Item -Recurse -Force -ErrorAction Stop
  $log=Join-Path $env:TEMP ('GMJ-Clonar-Pendrive-'+[guid]::NewGuid().ToString('N')+'.log')
  $code=RunTool 'robocopy.exe' @($srcRoot,$dst,'/E','/XJ','/R:1','/W:1','/COPY:DAT','/DCOPY:DAT') $log
  if($code -ge 8){throw ('Cópia terminou com erros (código '+$code+'). Log: '+$log)}
  $dstExe=Join-Path $dst ([IO.Path]::GetFileName($exe))
  if(-not(Test-Path -LiteralPath $dstExe -PathType Leaf)){throw 'O executável principal não apareceu no destino. O pendrive novo NÃO está pronto.'}
  if((Hash $exe) -ne (Hash $dstExe)){throw 'O hash do executável no destino não confere. O pendrive novo NÃO está pronto.'}
  Info ("Pendrive novo pronto e conferido por hash.`nDestino: "+$dst+"`nLog: "+$log)
  if(Confirm 'Ejetar o pendrive novo com segurança agora?'){GMJEjectDrive $dst $false}
 }finally{SetBusy $false 'Preparação do pendrive encerrada.'}
}
function RefreshLibrary {""")

    # Botoes na aba Sistemas / ISO, abaixo da fileira existente.
    text = edit(text,
        "[void](Button $lib 'Abrir pasta de sistemas' 396 440 225 {",
        """[void](Button $lib 'Ejetar pendrive' 16 560 225 {GMJEjectPendrive})
[void](Button $lib 'Preparar novo pendrive' 256 560 285 {GMJClonePendrive})
[void](Button $lib 'Abrir pasta de sistemas' 396 440 225 {""")
    return text


def fix_main_migration(text):
    # Retomada da copia (item 4l, parte do backup): destino com pasta
    # GMJ-Backup-* sem o marcador concluido.txt oferece CONTINUAR a
    # copia (o robocopy pula o que ja conferiu); copia concluida grava
    # o marcador e sai da lista de retomada.
    text = edit(text,
        " $job=Join-Path $dst ('GMJ-Backup-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+[guid]::NewGuid().ToString('N').Substring(0,6));[void](New-Item -ItemType Directory -Path $job);$data=Join-Path $job 'Arquivos';[void](New-Item -ItemType Directory -Path $data);$log=Join-Path $job 'backup.log'",
        """ $job=$null;$partials=@(Get-ChildItem -LiteralPath $dst -Directory -Filter 'GMJ-Backup-*' -ErrorAction SilentlyContinue | Where-Object {(Test-Path -LiteralPath (Join-Path $_.FullName 'Arquivos')) -and -not(Test-Path -LiteralPath (Join-Path $_.FullName 'concluido.txt'))})
 if($partials.Count){$opts=@([pscustomobject]@{Nome='- Novo backup -';Pasta=$null})+@($partials | ForEach-Object {[pscustomobject]@{Nome=('Continuar: '+$_.Name);Pasta=$_.FullName}});$pick=PickItem 'Ha backup(s) interrompido(s) neste destino. Continuar um deles?' $opts {param($o) $o.Nome};if($pick -and $pick.Pasta){$job=$pick.Pasta}}
 if(-not $job){$job=Join-Path $dst ('GMJ-Backup-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+[guid]::NewGuid().ToString('N').Substring(0,6));[void](New-Item -ItemType Directory -Path $job)}
 $data=Join-Path $job 'Arquivos';[void](New-Item -ItemType Directory -Path $data -Force);$log=Join-Path $job 'backup.log'""")
    text = edit(text,
        "SetBusy $true 'Backup em andamento. Nao desligue.';try{$code=RunTool 'robocopy.exe' @($src,$data,'/E','/XJ','/R:1','/W:1','/COPY:DAT','/DCOPY:DAT') $log;Info \"Codigo Robocopy: $code",
        "SetBusy $true 'Backup em andamento. Nao desligue.';try{$code=RunTool 'robocopy.exe' @($src,$data,'/E','/XJ','/R:1','/W:1','/COPY:DAT','/DCOPY:DAT') $log;if($code -lt 8){[IO.File]::WriteAllText((Join-Path $job 'concluido.txt'),('Concluido em '+(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')))};Info \"Codigo Robocopy: $code")

    # Migrar perfil guiado (item 4k): cria a conta local com a senha que
    # o operador define na hora (campo mascarado, nunca registrada),
    # dispara a criacao do perfil, restaura cada pasta no lugar e
    # oferece instalar os drivers exportados da origem (o Windows so
    # aplica os que combinarem com o hardware).
    text = edit(text,
        "[void](Label $backup 'Backup de arquivos nao substitui uma imagem de disco. Arquivos abertos, criptografados ou inacessiveis podem falhar. No WinPE, confira as letras das unidades; BitLocker exige a chave autorizada.' 16 150 780 85)",
        r"""[void](Button $backup 'Migrar perfil (criar usuario e restaurar)' 16 250 360 {GMJ-MigrateProfile})
function GMJ-AskPassword([string]$title,[string]$prompt){
 $dlg=New-Object Windows.Forms.Form;$dlg.Text=$title;$dlg.StartPosition='CenterParent';$dlg.ClientSize=New-Object Drawing.Size(380,178);$dlg.FormBorderStyle='FixedDialog';$dlg.MaximizeBox=$false;$dlg.MinimizeBox=$false
 $lbl=New-Object Windows.Forms.Label;$lbl.Text=$prompt;$lbl.SetBounds(16,12,348,38);$dlg.Controls.Add($lbl)
 $box=New-Object Windows.Forms.TextBox;$box.UseSystemPasswordChar=$true;$box.SetBounds(16,54,348,26);$dlg.Controls.Add($box)
 $box2=New-Object Windows.Forms.TextBox;$box2.UseSystemPasswordChar=$true;$box2.SetBounds(16,86,348,26);$dlg.Controls.Add($box2)
 $ok=New-Object Windows.Forms.Button;$ok.Text='OK';$ok.SetBounds(188,124,84,30);$ok.DialogResult='OK';$dlg.Controls.Add($ok)
 $cancel=New-Object Windows.Forms.Button;$cancel.Text='Cancelar';$cancel.SetBounds(280,124,84,30);$cancel.DialogResult='Cancel';$dlg.Controls.Add($cancel)
 $dlg.AcceptButton=$ok;$dlg.CancelButton=$cancel
 try{if($dlg.ShowDialog($f) -ne 'OK'){return $null};if($box.Text -ne $box2.Text){Info 'As senhas nao conferem.';return $null};if($box.Text.Length -lt 4){Info 'Senha muito curta (minimo 4 caracteres).';return $null};return (ConvertTo-SecureString $box.Text -AsPlainText -Force)}finally{$dlg.Dispose()}
}
function GMJ-MigrateProfile {
 if($pe){Info 'A migracao de perfil roda no Windows iniciado, nao no ambiente de boot.';return}
 NeedAdmin
 $jobRoot=Folder 'Selecione a pasta do backup (GMJ-Backup-...) ou a pasta Arquivos dele';if(-not $jobRoot){return}
 $data=if(Test-Path -LiteralPath (Join-Path $jobRoot 'Arquivos') -PathType Container){Join-Path $jobRoot 'Arquivos'}else{$jobRoot}
 $user=Ask 'Novo usuario' 'Nome do usuario a criar nesta maquina (sem espacos nem caracteres especiais):';if(-not $user){return}
 $user=$user.Trim();if($user -notmatch '^[A-Za-z0-9._-]{2,32}$'){Info 'Nome de usuario invalido.';return}
 $exists=Get-LocalUser -Name $user -ErrorAction SilentlyContinue
 $sec=$null
 if($exists){if(-not(Confirm ("O usuario "+$user+" ja existe. Restaurar os arquivos no perfil dele mesmo assim? A senha NAO sera alterada."))){return}}
 else{$sec=GMJ-AskPassword 'Senha do novo usuario' ("Defina a senha de "+$user+" nos dois campos (digite e repita):");if(-not $sec){return}}
 if(-not $exists){
  New-LocalUser -Name $user -Password $sec -FullName $user -Description 'Criado pelo GMJ Recovery (Migrar perfil)' -ErrorAction Stop | Out-Null
  $grp=Get-LocalGroup -SID 'S-1-5-32-545' -ErrorAction Stop;Add-LocalGroupMember -Group $grp -Member $user -ErrorAction SilentlyContinue
  $cred=New-Object System.Management.Automation.PSCredential($user,$sec)
  try{Start-Process -FilePath 'cmd.exe' -ArgumentList '/c','exit' -Credential $cred -WindowStyle Hidden -ErrorAction Stop | Out-Null;Start-Sleep -Seconds 3}catch{Info ('Usuario criado, mas nao foi possivel iniciar o perfil automaticamente: '+$_.Exception.Message)}
 }
 $lu=Get-LocalUser -Name $user -ErrorAction Stop;$sid=$lu.SID.Value
 $reg='HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\'+$sid
 $profile=$null;if(Test-Path $reg){$profile=(Get-ItemProperty -Path $reg -Name ProfileImagePath -ErrorAction SilentlyContinue).ProfileImagePath}
 if(-not $profile -or -not(Test-Path -LiteralPath $profile -PathType Container)){Info ("O perfil de "+$user+" ainda nao existe em disco. Faca login uma vez com esse usuario e rode a migracao de novo: a conta ja esta criada, falta so restaurar.");return}
 if(-not(Confirm ("Restaurar os arquivos de:`n"+$data+"`npara o perfil:`n"+$profile+"`nArquivos com o mesmo nome serao sobrescritos pelos do backup. Continuar?"))){return}
 $log=Join-Path $env:TEMP ('GMJ-Migrar-'+[guid]::NewGuid().ToString('N')+'.log')
 $code=RunTool 'robocopy.exe' @($data,$profile,'/E','/XJ','/R:1','/W:1','/COPY:DAT','/DCOPY:DAT') $log
 $drvNote='Drivers da origem nao localizados.'
 $drvFolders=@();foreach($cand in @($jobRoot,(Split-Path $jobRoot -Parent))){if($cand){$drvFolders+=@(Get-ChildItem -LiteralPath $cand -Directory -Filter 'GMJ-Drivers*' -ErrorAction SilentlyContinue)}}
 if($drvFolders.Count){if(Confirm ("Foram encontrados drivers exportados da maquina de origem ("+$drvFolders[0].FullName+").`nInstalar agora? O Windows so aplica os que combinarem com este hardware; os demais sao ignorados.")){$dlog=Join-Path $env:TEMP ('GMJ-Migrar-Drivers-'+[guid]::NewGuid().ToString('N')+'.log');$dcode=RunTool 'pnputil.exe' @('/add-driver',(Join-Path $drvFolders[0].FullName '*.inf'),'/subdirs','/install') $dlog;$drvNote=('Drivers: pnputil codigo '+$dcode+' | Log: '+$dlog)}}
 Info ("Migracao concluida.`nUsuario: "+$user+"`nPerfil: "+$profile+"`nRobocopy: "+$code+" | Log: "+$log+"`n"+$drvNote+"`nSenhas de contas e de programas nao viajam no backup: so os arquivos.")
}
[void](Label $backup 'Backup de arquivos nao substitui uma imagem de disco. Arquivos abertos, criptografados ou inacessiveis podem falhar. No WinPE, confira as letras das unidades; BitLocker exige a chave autorizada.' 16 150 780 85)""")
    return text


# ------------------------------------------------------ Liberar espaco
def fix_cleanup_space(text):
    # Modulo "Liberar espaco" (item 4r) no fim da aba Limpeza: ranking
    # dos maiores arquivos e pastas + linhas especiais (Lixeira, cache
    # do Windows Update, Windows.old), classificacao SEGURO / CONFERIR /
    # NUNCA MEXER (Central GMJ/Agente CPD sempre NUNCA MEXER), selecao
    # por item, exclusao pela Lixeira quando cabe e relatorio.
    text = edit(text,
        "if($pe){$cleanGrid.Enabled=$false;$cleanResult.Text='Disponível apenas no Windows instalado e iniciado. Nenhum arquivo do Windows offline será apagado.'}",
        r"""if($pe){$cleanGrid.Enabled=$false;$cleanResult.Text='Disponível apenas no Windows instalado e iniciado. Nenhum arquivo do Windows offline será apagado.'}
[void](Label $cleanTab 'Liberar espaço — maiores arquivos e pastas do disco' 16 745 740 30)
[void](Label $cleanTab 'Analise o disco, confira o ranking e exclua o que você selecionar. Itens do sistema e da Central GMJ / Agente CPD são NUNCA MEXER e o programa recusa apagar. Arquivos de usuário vão para a Lixeira (recuperáveis); caches e a Lixeira em si são removidos de vez.' 16 775 740 58)
$spaceGrid=New-Object Windows.Forms.ListView
$spaceGrid.View='Details';$spaceGrid.CheckBoxes=$true;$spaceGrid.FullRowSelect=$true;$spaceGrid.SetBounds(16,838,740,210)
[void]$spaceGrid.Columns.Add('Arquivo / pasta',430);[void]$spaceGrid.Columns.Add('Tamanho',110);[void]$spaceGrid.Columns.Add('Classe',120);$cleanTab.Controls.Add($spaceGrid)
$spaceResult=Label $cleanTab 'Clique em Analisar maiores arquivos. A varredura pode levar alguns minutos em discos cheios.' 16 1054 740 58
$script:spaceItems=$null
function GMJ-SpaceClass([string]$path){
 $p=$path.ToLowerInvariant()
 if($p.Contains('centralgmj') -or $p.Contains('central gmj') -or $p.Contains('agente cpd') -or $p.Contains('\centralgmj\')){return 'NUNCA MEXER'}
 if($p.EndsWith('\pagefile.sys') -or $p.EndsWith('\hiberfil.sys') -or $p.EndsWith('\swapfile.sys') -or $p.EndsWith('\memory.dmp')){return 'NUNCA MEXER'}
 foreach($sys in @('\windows\','\program files\','\program files (x86)\','\programdata\microsoft\')){if($p.Contains($sys)){return 'NUNCA MEXER'}}
 if($p.Contains('\temp\') -or $p.Contains('\software distribution\download') -or $p.Contains('\cache')){return 'SEGURO'}
 return 'CONFERIR'
}
function GMJ-SpaceDirSize([string]$path,[int]$cap){
 $total=0L;$visited=0;$pending=New-Object 'System.Collections.Generic.Stack[string]';$pending.Push($path)
 while($pending.Count -gt 0){$dir=$pending.Pop();try{foreach($item in (Get-ChildItem -LiteralPath $dir -Force -ErrorAction Stop)){$visited++;if($visited -gt $cap){return $total};if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){continue};if($item.PSIsContainer){$pending.Push($item.FullName)}else{$total+=$item.Length}}}catch{}}
 return $total
}
[void](Button $cleanTab 'Analisar maiores arquivos' 16 1118 235 {
 GMJ-CleanWindows;NeedAdmin
 $items=New-Object 'System.Collections.Generic.List[object]';$folders=@{};$visited=0;$limit=$false
 SetBusy $true 'Procurando os maiores arquivos...'
 try{
  foreach($drive in @(Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" -ErrorAction Stop)){
   $root=$drive.DeviceID+'\';$status.Text=('Analisando '+$root+' ...');[Windows.Forms.Application]::DoEvents()
   $pending=New-Object 'System.Collections.Generic.Stack[string]';$pending.Push($root)
   while($pending.Count -gt 0 -and -not $limit){$dir=$pending.Pop()
    try{foreach($entry in (Get-ChildItem -LiteralPath $dir -Force -ErrorAction Stop)){
     $visited++;if($visited -gt 300000){$limit=$true;break};if($visited % 2000 -eq 0){$status.Text=('Analisados '+$visited+' itens...');[Windows.Forms.Application]::DoEvents()}
     if($entry.Attributes -band [IO.FileAttributes]::ReparsePoint){continue}
     if($entry.PSIsContainer){$pending.Push($entry.FullName);continue}
     if($entry.Length -ge 50MB){
      $items.Add([pscustomobject]@{Kind='arquivo';Path=$entry.FullName;Bytes=[long]$entry.Length;Class=(GMJ-SpaceClass $entry.FullName)})
      $rel=$entry.FullName.Substring($root.Length);$seg=$rel.Split('\');if($seg.Count -ge 2){$key=$root+$seg[0]+'\'+$seg[1]}else{$key=$root+$seg[0]}
      if(-not $folders.ContainsKey($key)){$folders[$key]=0L};$folders[$key]+=$entry.Length
     }
    }}catch{}
   }
   $rb=$root+'$Recycle.Bin';if(Test-Path -LiteralPath $rb){$rbSize=GMJ-SpaceDirSize $rb 20000;if($rbSize -gt 0){$items.Add([pscustomobject]@{Kind='lixeira';Path=$rb;Bytes=$rbSize;Class='SEGURO'})}}
  }
  $wu=Join-Path $env:SystemRoot 'SoftwareDistribution\Download';if(Test-Path -LiteralPath $wu){$wuSize=GMJ-SpaceDirSize $wu 20000;if($wuSize -gt 0){$items.Add([pscustomobject]@{Kind='cachewu';Path=$wu;Bytes=$wuSize;Class='SEGURO'})}}
  $old=$env:SystemDrive+'\Windows.old';if(Test-Path -LiteralPath $old){$oldSize=GMJ-SpaceDirSize $old 50000;if($oldSize -gt 0){$items.Add([pscustomobject]@{Kind='windowsold';Path=$old;Bytes=$oldSize;Class='CONFERIR'})}}
  foreach($key in @($folders.Keys | Sort-Object {$folders[$_]} -Descending | Select-Object -First 8)){$items.Add([pscustomobject]@{Kind='pasta';Path=$key;Bytes=[long]$folders[$key];Class=(GMJ-SpaceClass $key)})}
 }finally{SetBusy $false 'Análise de espaço encerrada.'}
 $script:spaceItems=@($items | Sort-Object Bytes -Descending | Select-Object -First 80)
 $spaceGrid.Items.Clear()
 foreach($it in $script:spaceItems){$row=New-Object Windows.Forms.ListViewItem(($it.Kind.ToUpperInvariant()+': '+$it.Path));[void]$row.SubItems.Add((GMJ-CleanSize $it.Bytes));[void]$row.SubItems.Add($it.Class);$row.Checked=($it.Class -eq 'SEGURO');$row.Tag=$it;[void]$spaceGrid.Items.Add($row)}
 $spaceResult.Text=('Encontrados '+$script:spaceItems.Count+' itens (arquivos de 50 MB ou mais, maiores pastas e especiais).'+$(if($limit){' Varredura parcial: limite de itens atingido.'}else{''}))
})
[void](Button $cleanTab 'Excluir selecionados' 261 1118 235 {
 GMJ-CleanWindows;NeedAdmin;if(-not $script:spaceItems){throw 'Analise primeiro.'}
 $sel=@(foreach($row in $spaceGrid.CheckedItems){$row.Tag});if(-not $sel.Count){Info 'Nada selecionado.';return}
 $blocked=@($sel | Where-Object {$_.Class -eq 'NUNCA MEXER'});if($blocked.Count){Info ('Há '+$blocked.Count+' item(ns) NUNCA MEXER selecionados. Desmarque-os: o programa não apaga itens do sistema nem da Central GMJ / Agente CPD.');return}
 $total=($sel | Measure-Object Bytes -Sum).Sum
 if(-not(Confirm ("Excluir "+$sel.Count+" item(ns), cerca de "+(GMJ-CleanSize $total)+"?`nArquivos e pastas de usuário vão para a Lixeira. Caches, Windows Update e Windows.old são removidos de vez, sem desfazer."))){return}
 if(-not ('Microsoft.VisualBasic.FileIO.FileSystem' -as [type])){Add-Type -AssemblyName Microsoft.VisualBasic}
 $before=GMJ-CleanFree;$deleted=0;$failed=0;$freed=0L;$lines=New-Object 'System.Collections.Generic.List[string]'
 $logDir=Join-Path $script:gmjPortableRoot 'Relatorios';[void](New-Item -ItemType Directory -Path $logDir -Force);$log=Join-Path $logDir ('LiberarEspaco-'+[guid]::NewGuid().ToString('N')+'.txt')
 SetBusy $true 'Excluindo selecionados...'
 try{
  foreach($it in $sel){
   try{
    if($it.Kind -eq 'lixeira'){Clear-RecycleBin -Force -ErrorAction Stop}
    elseif($it.Kind -eq 'cachewu' -or $it.Kind -eq 'windowsold'){Remove-Item -LiteralPath $it.Path -Recurse -Force -ErrorAction Stop}
    elseif($it.Kind -eq 'pasta'){[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory($it.Path,[Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs,[Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin)}
    else{[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($it.Path,[Microsoft.VisualBasic.FileIO.UIOption]::OnlyErrorDialogs,[Microsoft.VisualBasic.FileIO.RecycleOption]::SendToRecycleBin)}
    $deleted++;$freed+=$it.Bytes;$lines.Add('EXCLUIDO: '+$it.Path+' ('+(GMJ-CleanSize $it.Bytes)+')')
   }catch{$failed++;$lines.Add('FALHOU: '+$it.Path+' | '+$_.Exception.Message)}
   $status.Text=('Excluindo '+$deleted+'/'+$sel.Count+'...');[Windows.Forms.Application]::DoEvents()
  }
 }finally{SetBusy $false 'Exclusão encerrada.'}
 $after=GMJ-CleanFree;$delta=if($before -ge 0 -and $after -ge 0){GMJ-CleanSize ($after-$before)}else{'Indisponível'}
 $summary=("Excluídos: $deleted | Falhas: $failed`r`nTamanho lógico: $(GMJ-CleanSize $freed)`r`nVariação de espaço livre em $env:SystemDrive : $delta`r`nRelatório: $log")
 @($summary;'';$lines.ToArray()) | Set-Content -LiteralPath $log -Encoding UTF8
 $spaceResult.Text=$summary;Info $summary
 $script:spaceItems=$null
})
if($pe){$spaceGrid.Enabled=$false;$spaceResult.Text='Disponível apenas no Windows instalado e iniciado.'}""")
    return text


# --------------------------------------------------------------------- main
REQUIRED = ('payload/GMJ-Recovery.ps1', 'payload/GMJ-Update.ps1', 'branding.py',
            'payload/GMJ-Cleanup.ps1')
MARKERS = {'payload/GMJ-Recovery.ps1': ('GMJEjectPendrive', 'GMJClonePendrive',
                                        'Preparar novo pendrive', 'GMJEjectDrive',
                                        'GMJ-MigrateProfile', 'concluido.txt',
                                        'Continuar: '),
           'payload/GMJ-Cleanup.ps1': ('GMJ-SpaceClass', 'LiberarEspaco', 'NUNCA MEXER')}

with ZipFile(base) as original:
    names = original.namelist()
    for req in REQUIRED:
        if req not in names:
            raise ValueError('Required entry missing from base package: ' + req)
    with ZipFile(output, 'w', ZIP_DEFLATED) as dest:
        for name in names:
            data = original.read(name)
            if name.endswith(('.ps1', '.c', '.cs', '.txt', '.yml', '.py')) and '/GMJ-Fido' not in name:
                text = data.decode('utf-8').replace('1.5.0', '1.6.0').replace('GMJ-150-', 'GMJ-160-')
                if name == 'branding.py':
                    # Native FileVersion 1.6.0.0, same pattern as before.
                    assert text.count('(1<<16)|5,0') == 2
                    text = text.replace('(1<<16)|5,0', '(1<<16)|6,0')
                elif name == 'payload/GMJ-Recovery.ps1':
                    text = fix_main_pendrive(text)
                    text = fix_main_migration(text)
                elif name == 'payload/GMJ-Cleanup.ps1':
                    text = fix_cleanup_space(text)
                data = text.encode('utf-8')
            dest.writestr(name, data)

# Final guards, re-reading the produced package.
with ZipFile(output) as check:
    update = check.read('payload/GMJ-Update.ps1').decode('utf-8')
    if update.count('centralgmj.pp.ua') != 3 or "$script:gmjVersion=[version]'1.6.0'" not in update:
        raise ValueError('Update channel or version guard failed in GMJ-Update.ps1')
    for name, markers in MARKERS.items():
        body = check.read(name).decode('utf-8')
        if '1.5.0' in body or any(body.count(m) < 1 for m in markers):
            raise ValueError('Marker/residue guard failed in ' + name)

print('1.6.0 (parte 1): botoes Ejetar pendrive e Preparar novo pendrive '
      '(clone com confirmacao forte, apagamento do destino, copia por '
      'robocopy e conferencia de hash). Update channel unchanged.')

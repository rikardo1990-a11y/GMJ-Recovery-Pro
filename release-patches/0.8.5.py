from pathlib import Path
import sys, zipfile
base, output=map(Path,sys.argv[1:3])
profile=r'''
# Change only the documented Ventoy global controls, never repartition.
function GMJMergeWin11Controls($config,[bool]$hardware,[bool]$local){
 if($null -eq $config -or $config -isnot [pscustomobject]){throw 'Configuração Ventoy inválida.'}
 $keys=@('VTOY_WIN11_BYPASS_CHECK','VTOY_WIN11_BYPASS_NRO')
 $names=@('control')+@($config.PSObject.Properties.Name | Where-Object {$_ -match '^control_.+$'})
 foreach($name in $names){
  $prop=$config.PSObject.Properties[$name]
  $items=@()
  if($prop){
   if($prop.Value -isnot [array]){throw "Configuração $name não é uma lista."}
   foreach($item in $prop.Value){
    if($item -isnot [pscustomobject] -or $item.PSObject.Properties.Count -eq 0){throw 'Entrada de controle inválida.'}
    $keep=[ordered]@{}
    foreach($p in $item.PSObject.Properties){if($p.Name -notin $keys){$keep[$p.Name]=$p.Value}}
    if($keep.Count){$items+=([pscustomobject]$keep)}
   }
  }
  $items+=([pscustomobject]@{VTOY_WIN11_BYPASS_CHECK=$(if($hardware){'1'}else{'0'})})
  $items+=([pscustomobject]@{VTOY_WIN11_BYPASS_NRO=$(if($local){'1'}else{'0'})})
  if($prop){$prop.Value=@($items)}else{$config | Add-Member -NotePropertyName $name -NotePropertyValue @($items)}
 }
 return $config
}
function GMJWin11Options {
 if($pe){throw 'Configure o USB no Windows iniciado.'}
 $choices=@(foreach($disk in @(GMJEligibleUSB)){$v=GMJVentoyData $disk;if($v){[pscustomobject]@{Disk=$disk;Root=([string]$v.Part.DriveLetter)+':\'}}})
 if(-not $choices.Count){throw 'Conecte um USB Ventoy já preparado.'}
 $selected=PickItem 'Escolha o USB para configurar o Windows 11' $choices {param($x) $x.Root+' | '+$x.Disk.FriendlyName+' | '+$x.Disk.SerialNumber}
 if(-not $selected){return}
 $d=New-Object Windows.Forms.Form;$d.Text='Opções de instalação do Windows 11';$d.ClientSize=New-Object Drawing.Size(640,340);$d.StartPosition='CenterParent';$d.Font=$f.Font;$d.FormBorderStyle='FixedDialog';$d.MaximizeBox=$false;$d.MinimizeBox=$false
 [void](Label $d ('USB: '+$selected.Root+' '+$selected.Disk.FriendlyName) 20 12 600 35)
 $hw=New-Object Windows.Forms.CheckBox;$hw.Text='Permitir instalação em PCs antigos (TPM, Secure Boot, CPU e RAM)';$hw.SetBounds(20,60,600,40);$hw.Checked=$false;$d.Controls.Add($hw)
 $local=New-Object Windows.Forms.CheckBox;$local.Text='Permitir conta local sem conta Microsoft, quando compatível';$local.SetBounds(20,105,600,40);$local.Checked=$true;$d.Controls.Add($local)
 [void](Label $d 'PCs incompatíveis podem não receber suporte ou atualizações. Não há garantia em CPUs sem instruções obrigatórias. Para conta local, desconecte a rede durante a configuração inicial. Algumas versões podem ignorar a opção. Nenhum disco será formatado.' 20 155 600 100)
 $ok=New-Object Windows.Forms.Button;$ok.Text='Salvar opções';$ok.SetBounds(360,275,125,38);$ok.DialogResult='OK';$d.Controls.Add($ok)
 $cancel=New-Object Windows.Forms.Button;$cancel.Text='Cancelar';$cancel.SetBounds(495,275,125,38);$cancel.DialogResult='Cancel';$d.Controls.Add($cancel);$d.CancelButton=$cancel
 try{if($d.ShowDialog($f) -ne 'OK'){return};$hardware=$hw.Checked;$account=$local.Checked}finally{$d.Dispose()}
 $disk=GMJMatchUSB $selected.Disk;$v=GMJVentoyData $disk
 if(-not $v -or (([string]$v.Part.DriveLetter)+':\') -ne $selected.Root){throw 'USB alterado. Selecione novamente.'}
 $folder=Join-Path $selected.Root 'ventoy';$file=Join-Path $folder 'ventoy.json'
 foreach($path in @($folder,$file)){if((Test-Path -LiteralPath $path) -and ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Caminho redirecionado não permitido.'}}
 $exists=Test-Path -LiteralPath $file -PathType Leaf
 $originalHash=$null
 if($exists){$originalHash=Hash $file;$cfg=Get-Content -LiteralPath $file -Raw -Encoding UTF8 | ConvertFrom-Json -ErrorAction Stop}else{$cfg='{}' | ConvertFrom-Json}
 $merged=GMJMergeWin11Controls $cfg $hardware $account
 $json=$merged | ConvertTo-Json -Depth 100
 [void]($json | ConvertFrom-Json -ErrorAction Stop)
 if(-not(Confirm ('Salvar opções no USB '+$selected.Root+'? A configuração anterior será preservada. As opções aplicam-se às ISOs padrão Windows 11 no Ventoy. Nenhum disco será formatado.'))){return}
 $disk=GMJMatchUSB $selected.Disk;$v=GMJVentoyData $disk
 if(-not $v -or (([string]$v.Part.DriveLetter)+':\') -ne $selected.Root){throw 'USB alterado.'}
 if($exists -and ((-not(Test-Path -LiteralPath $file -PathType Leaf)) -or (Hash $file) -ne $originalHash)){throw 'Configuração modificada durante a operação.'}
 if(-not $exists -and (Test-Path -LiteralPath $file)){throw 'Configuração criada durante a operação.'}
 [void](New-Item -ItemType Directory -Path $folder -Force)
 $temp=Join-Path $folder ('gmj-'+[guid]::NewGuid().ToString('N')+'.tmp')
 $backup=$file+'.gmj-backup-'+[guid]::NewGuid().ToString('N')
 [IO.File]::WriteAllText($temp,$json,(New-Object Text.UTF8Encoding($false)))
 try{
  if($exists){[IO.File]::Move($file,$backup)}
  try{[IO.File]::Move($temp,$file)}catch{if($exists -and -not(Test-Path -LiteralPath $file)){[IO.File]::Move($backup,$file)};throw}
 }finally{if(Test-Path -LiteralPath $temp){Remove-Item -LiteralPath $temp -Force}}
 Info ('Opções salvas. Reinicie pelo Ventoy e escolha a ISO original. Para conta local, desconecte a rede durante a configuração inicial. A instalação em hardware incompatível não é garantida.')
}
[void](Button $lib 'Opções de instalação Windows 11' 16 560 360 {GMJWin11Options})
'''
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.8.4','0.8.5').replace('GMJ-084-','GMJ-085-')
   if n=='payload/GMJ-Prepare.ps1':
    s+='\n'+profile+'\n'
   if n=='payload/GMJ-IsoDownload.ps1':
    anchor='  $proc=Start-Process -FilePath $exe -WorkingDirectory $work -PassThru'
    assert anchor in s
    s=s.replace(anchor,"  try{[Windows.Forms.Clipboard]::SetText($target)}catch{}\n"+anchor,1)
    s=s.replace('"Salve em: $target"+$nl+"Destino final: $dest"', '"Na tela Salvar como, use Ctrl+V para inserir o caminho preparado pelo GMJ."+$nl+"Salve em: $target"+$nl+"Destino final: $dest"')
    anchor=' if($transfer.Error){throw $transfer.Error}'
    assert anchor in s
    s=s.replace(anchor," if($transfer.Error){if($state.Mode -eq 'auto' -and $transfer.Error -match '(?i)conexão|link expirado'){GMJOfficialMedia $state.Win $state.Language $state.Architecture $state.Dest $transfer.Error;return};throw $transfer.Error}",1)
   b=s.encode('utf-8')
  out.writestr(n,b)
print('0.8.5: Ventoy Windows 11 options and official download fallback.')

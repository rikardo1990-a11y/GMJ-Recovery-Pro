from pathlib import Path
import sys,zipfile
base,output=map(Path,sys.argv[1:3])
profile=r'''
# Profiles use documented unattended settings only; no disk, product key,
# password, activation, automatic logon or automatic license acceptance.
function GMJProfileXml([bool]$br,[bool]$privacy,[bool]$local){
 $intl=if($br){'<component name="Microsoft-Windows-International-Core" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS"><InputLocale>0416:00010416</InputLocale><SystemLocale>pt-BR</SystemLocale><UILanguage>pt-BR</UILanguage><UserLocale>pt-BR</UserLocale></component>'}else{''}
 $oobe=''
 if($local){$oobe+='<HideOnlineAccountScreens>true</HideOnlineAccountScreens><HideWirelessSetupInOOBE>true</HideWirelessSetupInOOBE>'}
 if($privacy){$oobe+='<HideOEMRegistrationScreen>true</HideOEMRegistrationScreen><ProtectYourPC>3</ProtectYourPC>'}
 $zone=if($br){'<TimeZone>E. South America Standard Time</TimeZone>'}else{''}
 if($oobe){$oobe='<OOBE>'+$oobe+'</OOBE>'}
 return ('<?xml version="1.0" encoding="utf-8"?><unattend xmlns="urn:schemas-microsoft-com:unattend"><settings pass="oobeSystem">'+$intl+'<component name="Microsoft-Windows-Shell-Setup" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">'+$zone+$oobe+'</component></settings></unattend>')
}
function GMJMergeBootProfiles($cfg,[string]$image,[string[]]$templates){
 if($cfg -isnot [pscustomobject]){throw 'Configuração Ventoy inválida.'}
 if(@($cfg.PSObject.Properties.Name|Where-Object {$_ -match '^auto_install_'}).Count){throw 'Existem perfis específicos de BIOS/UEFI. Preserve-os e configure pelo VentoyPlugson.'}
 $prop=$cfg.PSObject.Properties['auto_install'];$entries=@()
 if($prop){
  if($prop.Value -isnot [array]){throw 'auto_install inválido.'}
  foreach($entry in $prop.Value){
   if($entry -isnot [pscustomobject]){throw 'Entrada auto_install inválida.'}
   if($entry.parent -or ([string]$entry.image -match '[*?]')){throw 'Há perfis por pasta ou padrão. Nenhuma configuração foi modificada.'}
   if([string]$entry.image -ieq $image){
    if(-not $entry.template -or @($entry.template|Where-Object {$_ -notmatch '^/ventoy/gmj-perfis/[a-f0-9]{32}/[A-Za-z0-9-]+\.xml$'}).Count){throw 'A ISO já possui um perfil personalizado externo. Nenhuma configuração foi modificada.'}
    continue
   }
   $entries+= $entry
  }
 }
 $entries+= [pscustomobject]@{image=$image;template=@($templates);autosel=0;timeout=0}
 if($prop){$prop.Value=@($entries)}else{$cfg|Add-Member -NotePropertyName auto_install -NotePropertyValue @($entries)}
 return $cfg
}
function GMJBootProfiles {
 if($pe){Info 'Configure os perfis no Windows iniciado.';return}
 $choices=@(foreach($disk in @(GMJEligibleUSB)){$v=GMJVentoyData $disk;if($v){[pscustomobject]@{Disk=$disk;Root=([string]$v.Part.DriveLetter)+':\'}}})
 if(-not $choices.Count){throw 'Conecte um USB Ventoy preparado.'}
 $selected=PickItem 'Escolha o pendrive de instalação' $choices {param($x) $x.Root+' | '+$x.Disk.FriendlyName}
 if(-not $selected){return}
 $pick=New-Object Windows.Forms.OpenFileDialog;$pick.Title='Selecione a ISO Windows 10 ou 11 x64 no USB';$pick.Filter='Imagem ISO|*.iso';$pick.InitialDirectory=$selected.Root
 try{if($pick.ShowDialog($f) -ne 'OK'){return};$iso=$pick.FileName}finally{$pick.Dispose()}
 if(-not(Test-Path -LiteralPath $iso -PathType Leaf) -or -not $iso.StartsWith($selected.Root,[StringComparison]::OrdinalIgnoreCase)){throw 'Selecione uma ISO que esteja no próprio USB.'}
 if(-not(Confirm 'Confirme que a imagem é uma ISO oficial Windows 10 ou 11 x64. Para os perfis Brasil, utilize uma ISO em português do Brasil.')){return}
 $image='/'+$iso.Substring($selected.Root.Length).Replace('\','/')
 if($image -match '[*?]'){throw 'Nome de ISO incompatível.'}
 $d=New-Object Windows.Forms.Form;$d.Text='Perfis de instalação | GMJ Recovery Pro';$d.ClientSize=New-Object Drawing.Size(700,495);$d.StartPosition='CenterParent';$d.Font=New-Object Drawing.Font('Segoe UI',10);$d.BackColor=[Drawing.Color]::White;$d.FormBorderStyle='FixedDialog';$d.MaximizeBox=$false;$d.MinimizeBox=$false
 $head=Label $d 'Escolha o que ficará disponível no boot' 22 18 655 38;$head.Font=New-Object Drawing.Font('Segoe UI',17,[Drawing.FontStyle]::Bold)
 [void](Label $d ('Sistema: '+[IO.Path]::GetFileName($iso)) 22 63 655 42)
 [void](Label $d 'A instalação sem perfil ficará disponível por padrão. Selecione os perfis adicionais:' 22 105 655 42)
 $spec=@(
 @{Name='Brasil — idioma, teclado ABNT2 e fuso de Brasília';File='Brasil';Br=$true;Privacy=$false;Local=$false},
 @{Name='Privacidade — reduzir configurações expressas e registro OEM';File='Privacidade';Br=$false;Privacy=$true;Local=$false},
 @{Name='Conta local — ocultar telas de conta online e Wi-Fi';File='Conta-local';Br=$false;Privacy=$false;Local=$true},
 @{Name='Completa — Brasil + privacidade + conta local';File='Brasil-privacidade-conta-local';Br=$true;Privacy=$true;Local=$true})
 $boxes=@();$y=150
 foreach($s in $spec){$c=New-Object Windows.Forms.CheckBox;$c.Text=$s.Name;$c.SetBounds(24,$y,650,38);$c.Checked=$true;$d.Controls.Add($c);$boxes+=,$c;$y+=43}
 [void](Label $d 'A escolha será feita antes do boot da ISO. O instalador continuará pedindo disco, edição e licença. Conta local depende da versão. Compatibilidade de PCs antigos é uma opção global do Ventoy, configurada separadamente.' 22 330 655 90)
 $save=New-Object Windows.Forms.Button;$save.Text='Criar menu de instalação';$save.SetBounds(355,440,200,38);$save.BackColor=[Drawing.Color]::FromArgb(37,99,235);$save.ForeColor=[Drawing.Color]::White;$save.FlatStyle='Flat';$save.DialogResult='OK';$d.Controls.Add($save)
 $cancel=New-Object Windows.Forms.Button;$cancel.Text='Cancelar';$cancel.SetBounds(565,440,110,38);$cancel.DialogResult='Cancel';$d.Controls.Add($cancel);$d.CancelButton=$cancel
 try{if($d.ShowDialog($f) -ne 'OK'){return};$enabled=@(for($i=0;$i -lt $spec.Count;$i++){if($boxes[$i].Checked){$spec[$i]}})}finally{$d.Dispose()}
 if(-not $enabled.Count){Info 'Selecione pelo menos um perfil.';return}
 $disk=GMJMatchUSB $selected.Disk;$v=GMJVentoyData $disk
 if(-not $v -or (([string]$v.Part.DriveLetter)+':\') -ne $selected.Root){throw 'USB alterado.'}
 $folder=Join-Path $selected.Root 'ventoy';$file=Join-Path $folder 'ventoy.json';$profileRoot=Join-Path $folder 'gmj-perfis'
 foreach($p in @($folder,$file,$profileRoot,$iso)){if((Test-Path -LiteralPath $p) -and ((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Caminho redirecionado não permitido.'}}
 $exists=Test-Path -LiteralPath $file -PathType Leaf
 $originalHash=$null
 if($exists){$originalHash=Hash $file;$cfg=Get-Content -LiteralPath $file -Raw -Encoding UTF8|ConvertFrom-Json -ErrorAction Stop}else{$cfg='{}'|ConvertFrom-Json}
 $id=[guid]::NewGuid().ToString('N')
 $templates=@(foreach($s in $enabled){'/ventoy/gmj-perfis/'+$id+'/'+$s.File+'.xml'})
 $merged=GMJMergeBootProfiles $cfg $image $templates
 $json=$merged|ConvertTo-Json -Depth 100
 [void]($json|ConvertFrom-Json -ErrorAction Stop)
 if(-not(Confirm ('Criar menu para '+$image+' no USB '+$selected.Root+'? Nenhuma ISO ou partição será alterada.'))){return}
 $disk=GMJMatchUSB $selected.Disk;$v=GMJVentoyData $disk
 if(-not $v -or (([string]$v.Part.DriveLetter)+':\') -ne $selected.Root){throw 'USB alterado.'}
 if($exists -and ((-not(Test-Path -LiteralPath $file -PathType Leaf)) -or (Hash $file) -ne $originalHash)){throw 'Configuração alterada durante a operação.'}
 if(-not $exists -and (Test-Path -LiteralPath $file)){throw 'Configuração criada durante a operação.'}
 $dir=Join-Path $profileRoot $id
 [void](New-Item -ItemType Directory -Path $dir -Force)
 $utf8=New-Object Text.UTF8Encoding($false)
 foreach($s in $enabled){$xml=GMJProfileXml $s.Br $s.Privacy $s.Local;[void]([xml]$xml);[IO.File]::WriteAllText((Join-Path $dir ($s.File+'.xml')),$xml,$utf8)}
 $temp=Join-Path $folder ('gmj-'+$id+'.tmp');$backup=$file+'.gmj-backup-'+$id
 [IO.File]::WriteAllText($temp,$json,$utf8)
 try{
  if($exists){[IO.File]::Move($file,$backup)}
  try{[IO.File]::Move($temp,$file)}catch{if($exists -and -not(Test-Path -LiteralPath $file)){[IO.File]::Move($backup,$file)};throw}
 }finally{if(Test-Path -LiteralPath $temp){Remove-Item -LiteralPath $temp -Force}}
 Info ('Menu criado com '+$enabled.Count+' perfis. Reinicie pelo USB e escolha esta ISO. O Ventoy aguardará sua escolha, sem iniciar automaticamente um perfil.')
}
[void](Button $lib 'Escolher perfis no boot' 16 615 360 {GMJBootProfiles})
[void](Label $lib 'Perfis por ISO: Brasil, privacidade e conta local. A escolha aparece antes de iniciar a instalação.' 16 665 780 55)
'''
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.8.5','0.8.6').replace('GMJ-085-','GMJ-086-')
   if n=='payload/GMJ-Prepare.ps1':
    assert "function GMJWin11Options" in s
    s=s.replace("'Opções de instalação Windows 11' 16 560 360","'Compatibilidade geral do Windows 11' 16 560 360")
    s+='\n'+profile+'\n'
   b=s.encode('utf-8')
  out.writestr(n,b)
print('0.8.6: perfis opcionais por ISO, menu sem timeout, sem configuração de disco.')

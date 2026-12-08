from pathlib import Path
import sys,zipfile
base,output=map(Path,sys.argv[1:3])
premium=r'''
# Professional UI: persistent user preferences; no change to repair commands.
$script:gmjThemes=@('Cyber Pro Dark','Clean Windows','Technician Black','Premium Glass','Automático','Alto contraste')
$script:gmjTheme='Cyber Pro Dark'
$script:gmjFavorites=@('Reparar Windows','Preparar pendrive','Saúde do HD e SSD')
$script:gmjSettingsFile=$null
if(-not $pe -and -not $SelfTest -and $env:LOCALAPPDATA){
 $script:gmjSettingsFile=Join-Path $env:LOCALAPPDATA 'GMJ-Recovery\interface.json'
 try{
  if(Test-Path -LiteralPath $script:gmjSettingsFile -PathType Leaf){
   $cfg=Get-Content -LiteralPath $script:gmjSettingsFile -Raw|ConvertFrom-Json
   if($cfg.theme -in $script:gmjThemes){$script:gmjTheme=[string]$cfg.theme}
   if($cfg.mode -eq 'technical'){$script:gmjAdvancedVisible=$true}
   if($null -ne $cfg.favorites){$script:gmjFavorites=@($cfg.favorites|Where-Object {$_ -is [string] -and $_ -in $navEntries.Name}|Select-Object -Unique -First 8)}
  }
 }catch{}
}
function GMJSaveInterface {
 if(-not $script:gmjSettingsFile){return}
 try{
  $dir=Split-Path -Parent $script:gmjSettingsFile
  [void](New-Item -ItemType Directory -Path $dir -Force)
  $mode=if($script:gmjAdvancedVisible){'technical'}else{'simple'}
  $json=@{theme=$script:gmjTheme;mode=$mode;favorites=@($script:gmjFavorites)}|ConvertTo-Json -Compress
  $tmp=Join-Path $dir ('interface-'+[guid]::NewGuid().ToString('N')+'.tmp')
  [IO.File]::WriteAllText($tmp,$json)
  try{
   if(Test-Path -LiteralPath $script:gmjSettingsFile){[IO.File]::Replace($tmp,$script:gmjSettingsFile,$null)}else{[IO.File]::Move($tmp,$script:gmjSettingsFile)}
  }finally{if(Test-Path -LiteralPath $tmp){Remove-Item -LiteralPath $tmp -Force}}
 }catch{$status.Text='Preferências aplicadas; não foi possível salvar.'}
}
function GMJPalette([string]$name){
 if($name -eq 'Automático'){
  $name='Cyber Pro Dark'
  try{if((Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize' -Name AppsUseLightTheme -ErrorAction Stop).AppsUseLightTheme -eq 1){$name='Clean Windows'}}catch{}
 }
 $hex=switch($name){
  'Clean Windows'{@('#F2F5FA','#FFFFFF','#E5EBF3','#17263D','#1D4ED8','#DAE8FF','#FFFFFF')}
  'Technician Black'{@('#111315','#202327','#181A1D','#F3F4F6','#B45309','#3A2A1C','#FFFFFF')}
  'Premium Glass'{@('#1B2038','#2D3250','#252941','#F1F2FF','#6D28D9','#423763','#FFFFFF')}
  'Alto contraste'{@('#000000','#101010','#000000','#FFFFFF','#0048B5','#303030','#FFFFFF')}
  default{@('#101827','#1E293B','#162132','#F1F5F9','#1D4ED8','#263C59','#FFFFFF')}
 }
 $colors=@($hex|ForEach-Object {[Drawing.ColorTranslator]::FromHtml($_)})
 [pscustomobject]@{Background=$colors[0];Surface=$colors[1];Nav=$colors[2];Text=$colors[3];Accent=$colors[4];Hover=$colors[5];OnAccent=$colors[6]}
}
function GMJApplyControlPalette($control,$pal){
 if($control -is [Windows.Forms.DataGridView]){
  $control.BackgroundColor=$pal.Background;$control.ForeColor=$pal.Text
  $control.DefaultCellStyle.BackColor=$pal.Surface;$control.DefaultCellStyle.ForeColor=$pal.Text
  $control.DefaultCellStyle.SelectionBackColor=$pal.Accent;$control.DefaultCellStyle.SelectionForeColor=$pal.OnAccent
  $control.AlternatingRowsDefaultCellStyle.BackColor=$pal.Nav;$control.AlternatingRowsDefaultCellStyle.ForeColor=$pal.Text
  $control.EnableHeadersVisualStyles=$false;$control.ColumnHeadersDefaultCellStyle.BackColor=$pal.Nav;$control.ColumnHeadersDefaultCellStyle.ForeColor=$pal.Text
 }elseif($control -is [Windows.Forms.Button]){
  $control.UseVisualStyleBackColor=$false
  # Preserve explicitly red destructive actions, and use a neutral card for home.
  if($control.BackColor.R -gt 140 -and $control.BackColor.G -lt 65 -and $control.BackColor.B -lt 95){$control.ForeColor=[Drawing.Color]::White}
  elseif($control.Parent -eq $flow){
   $control.BackColor=$pal.Surface;$control.ForeColor=$pal.Text;$control.FlatAppearance.BorderColor=$pal.Hover;$control.FlatAppearance.MouseOverBackColor=$pal.Hover
  }else{$control.BackColor=$pal.Accent;$control.ForeColor=$pal.OnAccent;$control.FlatAppearance.MouseOverBackColor=$pal.Accent}
 }elseif($control -is [Windows.Forms.TextBoxBase] -or $control -is [Windows.Forms.ListView] -or $control -is [Windows.Forms.ListBox] -or $control -is [Windows.Forms.ComboBox] -or $control -is [Windows.Forms.TreeView]){
  $control.BackColor=$pal.Surface;$control.ForeColor=$pal.Text
 }elseif($control -isnot [Windows.Forms.ProgressBar]){
  $control.BackColor=$pal.Background;$control.ForeColor=$pal.Text
 }
 foreach($child in $control.Controls){GMJApplyControlPalette $child $pal}
}
function GMJApplyTheme {
 $script:gmjPalette=GMJPalette $script:gmjTheme
 $p=$script:gmjPalette
 $f.SuspendLayout()
 try{
  $f.BackColor=$p.Background;$f.ForeColor=$p.Text
  $top.BackColor=$p.Nav;$top.ForeColor=$p.Text
  $status.BackColor=$p.Nav;$status.ForeColor=$p.Text
  $workspace.BackColor=$p.Background;$nav.BackColor=$p.Nav;$tabs.BackColor=$p.Background
  foreach($page in $tabs.TabPages){GMJApplyControlPalette $page $p}
  Update-GMJNavigation
 }finally{$f.ResumeLayout($true)}
}
function GMJChooseTheme {
 $choice=PickItem 'Personalizar aparência' $script:gmjThemes {param($x)$x}
 if($choice){$script:gmjTheme=[string]$choice;GMJApplyTheme;GMJSaveInterface;$status.Text='Tema: '+$script:gmjTheme}
}
function GMJFindTools([string]$term){
 $word=$term.Trim()
 if(-not $word){return}
 $navEntries|Where-Object {$_.Name.IndexOf($word,[StringComparison]::OrdinalIgnoreCase) -ge 0 -or $_.Page.Text.IndexOf($word,[StringComparison]::OrdinalIgnoreCase) -ge 0 -or @($_.Page.Controls|Where-Object {$_ -is [Windows.Forms.Button] -and $_.Text.IndexOf($word,[StringComparison]::OrdinalIgnoreCase) -ge 0}).Count -gt 0}
}
function GMJSearch {
 $query=Ask 'Buscar ferramenta' 'Digite boot, SSD, backup, Windows, driver ou outro termo.'
 if(-not $query){return}
 $found=@(GMJFindTools $query)
 if(-not $found.Count){Info 'Nenhuma ferramenta encontrada. Tente outro termo.';return}
 $choice=PickItem 'Resultados da busca' $found {param($x)$x.Name}
 if($choice){$tabs.SelectedTab=$choice.Page;Update-GMJNavigation}
}
function GMJOpenFavorites {
 $items=@($navEntries|Where-Object {$_.Name -in $script:gmjFavorites})
 if(-not $items.Count){Info 'Nenhum favorito. Use Editar favoritos.';return}
 $choice=PickItem 'Favoritos' $items {param($x)$x.Name}
 if($choice){$tabs.SelectedTab=$choice.Page;Update-GMJNavigation}
}
function GMJEditFavorites {
 $items=@($navEntries|Where-Object {$_.Page -ne $gmjStartTab})
 $choice=PickItem 'Adicionar ou remover favorito (até 8)' $items {param($x)if($x.Name -in $script:gmjFavorites){'[Fixado] '+$x.Name}else{$x.Name}}
 if(-not $choice){return}
 if($choice.Name -in $script:gmjFavorites){$script:gmjFavorites=@($script:gmjFavorites|Where-Object {$_ -ne $choice.Name})}
 else{if($script:gmjFavorites.Count -ge 8){Info 'Limite de 8 favoritos. Remova um primeiro.';return};$script:gmjFavorites+=@($choice.Name)}
 GMJSaveInterface;$status.Text=('Favoritos: '+$script:gmjFavorites.Count+' de 8')
}
function GMJToggleMode {
 $script:gmjAdvancedVisible=-not $script:gmjAdvancedVisible;Update-GMJNavigation;GMJSaveInterface
}
'''
nav=r'''
function Update-GMJNavigation {
 $p=$script:gmjPalette
 if(-not $p){$p=GMJPalette 'Cyber Pro Dark'}
 foreach($nb in $nav.Controls){
  if([object]::ReferenceEquals($nb,$gmjMore)){
   $nb.Text=if($script:gmjAdvancedVisible){'Modo técnico | voltar ao simples'}else{'Modo simples | ver avançado'}
   $nb.BackColor=$p.Hover;$nb.ForeColor=$p.Text;continue
  }
  $nb.Visible=($script:gmjAdvancedVisible -or $gmjBasicPages -contains $nb.Tag -or [object]::ReferenceEquals($nb.Tag,$tabs.SelectedTab))
  if([object]::ReferenceEquals($nb.Tag,$tabs.SelectedTab)){$nb.BackColor=$p.Accent;$nb.ForeColor=$p.OnAccent}else{$nb.BackColor=$p.Nav;$nb.ForeColor=$p.Text}
  $nb.FlatAppearance.MouseOverBackColor=if([object]::ReferenceEquals($nb.Tag,$tabs.SelectedTab)){$p.Accent}else{$p.Hover}
 }
}
'''
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.9.3','0.9.4').replace('GMJ-093-','GMJ-094-')
   if n=='payload/GMJ-Recovery.ps1':
    s=s.replace('USB Universal - piloto','Professional Edition')
    s=s.replace("'Como podemos ajudar?'","'CENTRAL DE MANUTENÇÃO | Escolha uma tarefa'")
    anchor="[void](Label $gmjStartTab 'Antes de reparar, clonar ou instalar, salve os arquivos importantes.'"
    assert anchor in s
    s=s.replace(anchor,"""[void](Button $gmjStartTab 'Buscar ferramenta' 320 355 285 {GMJSearch})
[void](Button $gmjStartTab 'Personalizar tema' 620 355 285 {GMJChooseTheme})
[void](Button $gmjStartTab 'Meus favoritos' 20 405 285 {GMJOpenFavorites})
[void](Button $gmjStartTab 'Editar favoritos' 320 405 285 {GMJEditFavorites})
[void](Button $gmjStartTab 'Modo simples / técnico' 620 405 285 {GMJToggleMode})
"""+anchor,1)
    s=s.replace("'Antes de reparar, clonar ou instalar, salve os arquivos importantes.' 20 430","'Antes de reparar, clonar ou instalar, salve os arquivos importantes.' 20 470")
    s=s.replace("$gmjStartTab,$cleanTab,$prepare,$diag,$gmjHealthTab,$backup,$repair,$advanced,$boot,$lib,$driverTab)","$gmjStartTab,$cleanTab,$prepare,$diag,$gmjHealthTab,$backup,$repair,$advanced,$boot,$lib,$driverTab,$network)")
    start=s.index('function Update-GMJNavigation {')
    end=s.index('$tabs.Add_SelectedIndexChanged',start)
    s=s[:start]+premium+'\n'+nav+'\nGMJApplyTheme\n'+s[end:]
    s=s.replace('$gmjMore.Add_Click({$script:gmjAdvancedVisible=-not $script:gmjAdvancedVisible;Update-GMJNavigation})','$gmjMore.Add_Click({if(-not $script:busy){GMJToggleMode}})')
    s=s.replace("$gmjMore.Size=New-Object Drawing.Size(206,38)","$gmjMore.Size=New-Object Drawing.Size(206,52)")
    anchor="  Select-GMJStartTab\n  if($tabs.SelectedIndex -ne 0"
    assert anchor in s
    s=s.replace(anchor,"""  foreach($themeName in $script:gmjThemes){
   $script:gmjTheme=$themeName
   GMJApplyTheme
   if($flow.BackColor.ToArgb() -ne $script:gmjPalette.Background.ToArgb()){throw 'Theme did not apply to home.'}
   if($top.ForeColor.ToArgb() -ne $script:gmjPalette.Text.ToArgb()){throw 'Theme header mismatch.'}
  }
  if(@(GMJFindTools 'boot').Count -lt 1){throw 'Search failed.'}
  if(@(GMJFindTools 'x-no-such-tool-000').Count){throw 'Unexpected search match.'}
  $script:gmjTheme='Cyber Pro Dark';GMJApplyTheme
  Write-Output 'Six palettes and search validated; existing pages retained.'
"""+anchor,1)
   b=s.encode('utf-8')
  out.writestr(n,b)
print('0.9.4: Professional UI, six themes, search, favorites, simple/technical modes.')

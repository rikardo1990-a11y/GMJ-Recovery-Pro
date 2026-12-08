from pathlib import Path
import sys,zipfile
base,output=map(Path,sys.argv[1:3])
progress=r'''
# Progress is derived from actual native process output, not elapsed-time estimates.
function GMJParseMediaProgress([string]$text){
 $marks=[regex]::Matches($text,'(?m)^GMJ_PROGRESS\|(\d+)\|(\d+)\|([^\r\n]+)')
 if(-not $marks.Count){return}
 $m=$marks[$marks.Count-1]
 $tail=$text.Substring($m.Index+$m.Length)
 $numbers=[regex]::Matches($tail,'(?m)\[[^\]\r\n]*?(\d{1,3}(?:[.,]\d+)?)\s*%[^\]\r\n]*\]')
 $percent=$null
 if($numbers.Count){
  $n=$numbers[$numbers.Count-1].Groups[1].Value.Replace(',','.')
  $value=[double]::Parse($n,[Globalization.CultureInfo]::InvariantCulture)
  if($value -ge 0 -and $value -le 100){$percent=[int][Math]::Floor($value)}
 }
 [pscustomobject]@{Step=[int]$m.Groups[1].Value;Total=[int]$m.Groups[2].Value;Name=$m.Groups[3].Value.Trim();Percent=$percent}
}
function GMJNewMediaMonitor([string]$title,[string]$log=''){
 $d=New-Object Windows.Forms.Form
 $d.Text='GMJ Recovery Pro | '+$title;$d.StartPosition='CenterParent';$d.ClientSize=New-Object Drawing.Size(790,555);$d.FormBorderStyle='FixedDialog';$d.ControlBox=$false;$d.Font=New-Object Drawing.Font('Segoe UI',10);$d.BackColor=[Drawing.Color]::White
 $heading=Label $d $title 20 18 750 42;$heading.Font=New-Object Drawing.Font('Segoe UI',17,[Drawing.FontStyle]::Bold)
 $stage=Label $d 'Iniciando...' 20 68 750 32;$stage.Font=New-Object Drawing.Font('Segoe UI',12,[Drawing.FontStyle]::Bold)
 $overall=New-Object Windows.Forms.ProgressBar;$overall.SetBounds(20,108,750,18);$overall.Maximum=1;$d.Controls.Add($overall)
 $detail=Label $d 'Aguardando registro do processo' 20 137 750 35
 $bar=New-Object Windows.Forms.ProgressBar;$bar.SetBounds(20,178,750,25);$bar.Style='Marquee';$d.Controls.Add($bar)
 $elapsed=Label $d 'Tempo decorrido: 00:00' 20 213 750 29
 $logbox=New-Object Windows.Forms.TextBox;$logbox.Multiline=$true;$logbox.ReadOnly=$true;$logbox.ScrollBars='Both';$logbox.WordWrap=$false;$logbox.BackColor=[Drawing.Color]::White;$logbox.SetBounds(20,252,750,224);$d.Controls.Add($logbox)
 $copy=New-Object Windows.Forms.Button;$copy.Text='Copiar registro';$copy.SetBounds(20,487,185,38);$d.Controls.Add($copy)
 $copy.Add_Click({try{if($log -and (Test-Path -LiteralPath $log -PathType Leaf)){[Windows.Forms.Clipboard]::SetText([IO.File]::ReadAllText($log))}elseif($logbox.Text){[Windows.Forms.Clipboard]::SetText($logbox.Text)};$copy.Text='Copiado'}catch{$copy.Text='Não foi possível copiar'}}.GetNewClosure())
 [void](Label $d 'Não desconecte o USB. O tempo e os percentuais são reais; etapas sem percentual usam uma barra animada.' 220 487 550 58)
 $m=[pscustomobject]@{Dialog=$d;Stage=$stage;Overall=$overall;Detail=$detail;Bar=$bar;Elapsed=$elapsed;LogBox=$logbox;Watch=[Diagnostics.Stopwatch]::StartNew();Log=$log}
 $d.Show($f);$d.Refresh()
 return $m
}
function GMJMediaMonitorUpdate($m){
 $m.Elapsed.Text=('Tempo decorrido: {0:hh\:mm\:ss}' -f $m.Watch.Elapsed)
 if($m.Log -and (Test-Path -LiteralPath $m.Log -PathType Leaf)){
  try{
   $raw=Get-Content -LiteralPath $m.Log -Raw -ErrorAction Stop
   if($raw){
    $p=GMJParseMediaProgress $raw
    if($p -and $p.Total -gt 0 -and $p.Step -ge 1 -and $p.Step -le $p.Total){
     $m.Stage.Text=('Etapa {0} de {1} • {2}' -f $p.Step,$p.Total,$p.Name)
     $m.Overall.Maximum=$p.Total;$m.Overall.Value=$p.Step-1
     if($null -ne $p.Percent){$m.Bar.Style='Continuous';$m.Bar.Value=$p.Percent;$m.Detail.Text=('Progresso da etapa: {0}%' -f $p.Percent)}else{$m.Bar.Style='Marquee';$m.Detail.Text='Executando etapa sem percentual disponível'}
    }
    $visible=(@($raw -split '\r?\n'|Select-Object -Last 80) -join [Environment]::NewLine)
    if($m.LogBox.Text -ne $visible){$m.LogBox.Text=$visible;$m.LogBox.SelectionStart=$m.LogBox.TextLength;$m.LogBox.ScrollToCaret()}
   }
  }catch{}
 }
 $m.Dialog.Refresh()
}
function GMJCloseMediaMonitor($m){
 if($m){$m.Dialog.Close();$m.Dialog.Dispose()}
}
function GMJCopyBootWithMonitor([string]$source,[string]$partial){
 $m=GMJNewMediaMonitor 'Copiando imagem de boot para o USB'
 $inputStream=$null;$outputStream=$null;$owned=$false;$complete=$false
 try{
  $inputStream=[IO.File]::OpenRead($source)
  $total=$inputStream.Length;if($total -le 0){throw 'Imagem de origem vazia.'}
  $outputStream=[IO.File]::Open($partial,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None);$owned=$true
  $buf=New-Object byte[] 1048576;$done=0L
  $m.Overall.Maximum=2;$m.Stage.Text='Etapa 1 de 2 • Copiar imagem';$m.Bar.Style='Continuous'
  $sha=[Security.Cryptography.SHA256]::Create()
  try{
   while(($n=$inputStream.Read($buf,0,$buf.Length)) -gt 0){
    $outputStream.Write($buf,0,$n);[void]$sha.TransformBlock($buf,0,$n,$buf,0);$done+=$n
    $m.Bar.Value=[int][Math]::Min(100,[Math]::Floor(100.0*$done/$total))
    $m.Detail.Text=('{0:N1} de {1:N1} MB • {2}%' -f ($done/1MB),($total/1MB),$m.Bar.Value)
    $m.Elapsed.Text=('Tempo decorrido: {0:hh\:mm\:ss}' -f $m.Watch.Elapsed)
    [Windows.Forms.Application]::DoEvents()
   }
   $outputStream.Flush($true);[void]$sha.TransformFinalBlock((New-Object byte[] 0),0,0)
   $expected=[BitConverter]::ToString($sha.Hash).Replace('-','')
  }finally{$sha.Dispose();$outputStream.Dispose();$outputStream=$null;$inputStream.Dispose();$inputStream=$null}
  if($done -ne $total){throw 'Cópia incompleta.'}
  $m.Overall.Value=1;$m.Stage.Text='Etapa 2 de 2 • Verificar SHA-256';$m.Bar.Value=0
  $stream=[IO.File]::OpenRead($partial);$sha=[Security.Cryptography.SHA256]::Create();$checked=0L
  try{
   while(($n=$stream.Read($buf,0,$buf.Length)) -gt 0){
    [void]$sha.TransformBlock($buf,0,$n,$buf,0);$checked+=$n
    $m.Bar.Value=[int][Math]::Min(100,[Math]::Floor(100.0*$checked/$total))
    $m.Detail.Text=('Verificando integridade: {0}%' -f $m.Bar.Value)
    $m.Elapsed.Text=('Tempo decorrido: {0:hh\:mm\:ss}' -f $m.Watch.Elapsed)
    [Windows.Forms.Application]::DoEvents()
   }
   [void]$sha.TransformFinalBlock((New-Object byte[] 0),0,0);$actual=[BitConverter]::ToString($sha.Hash).Replace('-','')
  }finally{$sha.Dispose();$stream.Dispose()}
  if($checked -ne $total -or $actual -cne $expected){throw 'Falha na integridade da cópia.'}
  $m.Overall.Value=2;$m.LogBox.Text='Cópia conferida. SHA-256: '+$actual;$complete=$true
 }finally{
  if($inputStream){$inputStream.Dispose()};if($outputStream){$outputStream.Dispose()}
  if($owned -and -not $complete -and (Test-Path -LiteralPath $partial)){Remove-Item -LiteralPath $partial -Force -ErrorAction SilentlyContinue}
  GMJCloseMediaMonitor $m
 }
}
'''
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.9.2','0.9.3').replace('GMJ-092-','GMJ-093-')
   if n=='payload/Gerar-WinPE.ps1':
    anchor='function Native([string]$command,[string[]]$argsList){'
    assert anchor in s
    s=s.replace(anchor,"""$script:gmjMediaStep=0
$script:gmjMediaTotal=4+$packages.Count+@($packages|Where-Object {Test-Path (Join-Path $oc ('en-us\\'+$_+'_en-us.cab'))}).Count+$(if($DriverFolder){1}else{0})
"""+anchor+"""
 $script:gmjMediaStep++
 $name=if($command -eq 'copype.cmd'){'Preparar arquivos WinPE'}elseif($argsList -contains '/Mount-Image'){'Montar imagem'}elseif($argsList -contains '/Add-Package'){'Instalar '+[IO.Path]::GetFileName((($argsList|Where-Object {$_ -like '/PackagePath:*'}|Select-Object -First 1).Substring(13)))}elseif($argsList -contains '/Add-Driver'){'Incluir driver selecionado'}elseif($argsList -contains '/Commit'){'Salvar imagem de recuperação'}elseif($argsList -contains '/Discard'){'Descartar montagem após falha'}else{'Gerar mídia inicializável'}
 Write-Host ('GMJ_PROGRESS|{0}|{1}|{2}' -f $script:gmjMediaStep,$script:gmjMediaTotal,$name)
""",1)
   if n=='payload/GMJ-Prepare.ps1':
    anchor='function GMJPrepareMedia('
    assert anchor in s
    s=s.replace(anchor,progress+'\n'+anchor,1)
    old=" $cmd=Join-Path $PSScriptRoot 'Build-WinPE-GUI.cmd';SetBusy $true 'Preparando mídia. Não desconecte o pendrive.'"
    assert old in s
    s=s.replace(old,old+"\n $monitor=$null;$outer=$script:gmjPrepDialog\n if($outer){$outer.Hide()}",1)
    old='  $proc=Start-Process -FilePath "$env:SystemRoot\\System32\\cmd.exe"'
    assert old in s
    s=s.replace(old,"  $monitor=GMJNewMediaMonitor 'Gerando imagem de recuperação' $log\n"+old,1)
    start=s.index('  while(-not $proc.HasExited){Start-Sleep -Milliseconds 400;try{if(Test-Path -LiteralPath $log)')
    end=s.index('\n  $proc.Refresh()',start)
    s=s[:start]+"""  while(-not $proc.HasExited){
   Start-Sleep -Milliseconds 400
   GMJMediaMonitorUpdate $monitor
   [Windows.Forms.Application]::DoEvents()
  }
  GMJMediaMonitorUpdate $monitor
  GMJCloseMediaMonitor $monitor;$monitor=$null
  if($outer){$outer.Show($f)}
"""+s[end:]
    old=" }finally{foreach($key in @('GMJ_USB_LETTER'"
    assert old in s
    s=s.replace(old," }finally{GMJCloseMediaMonitor $monitor;if($outer -and -not $outer.Visible){$outer.Show($f)};foreach($key in @('GMJ_USB_LETTER'",1)
   if n=='payload/GMJ-Update.ps1':
    old="[IO.File]::Copy($work,$partial,$false);if((Hash $partial) -cne (Hash $work)){throw 'Falha na verificação da cópia.'}"
    assert old in s
    s=s.replace(old,"GMJCopyBootWithMonitor $work $partial",1)
   b=s.encode('utf-8')
  out.writestr(n,b)
print('0.9.3: monitor de etapa e percentual real, log copiavel, copia e SHA-256 acompanhados.')

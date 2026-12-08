from pathlib import Path
import sys,zipfile
base,output=map(Path,sys.argv[1:3])
worker=r'''
$script:gmjUpdateWorker=$null
$script:gmjUpdateReady=$null
$script:gmjUpdateNext=[datetime]::MinValue
$script:gmjUpdateQuiet=$null
$script:gmjUpdateTickActive=$false
$script:gmjUpdateManual=$false
function GMJUpdateCanRestart([bool]$busy,[int]$actions,[bool]$onHome,[bool]$modal,[bool]$prep,[bool]$allowed){
 return ($allowed -and -not $busy -and $actions -eq 0 -and $onHome -and -not $modal -and -not $prep)
}
function GMJCheckUpdate([bool]$silent=$false){
 if($pe -or -not $env:GMJ_UNIVERSAL_EXE -or $script:gmjUpdateScheduled){return}
 if(-not $silent){$script:gmjUpdateManual=$true}
 if($script:gmjUpdateReady -or $script:gmjUpdateWorker){$status.Text='Atualização em andamento ou pronta. Volte ao Início.';return}
 $script:gmjUpdateNext=[datetime]::UtcNow.AddMinutes(5)
 if($silent -and -not(GMJUpdateAutoEnabled)){return}
 $ps=[PowerShell]::Create()
 $code='function GMJReleaseRequest {'+(Get-Command GMJReleaseRequest).Definition+'}'+[Environment]::NewLine+@'
 $ErrorActionPreference='Stop'
 $repo='rikardo1990-a11y/GMJ-Recovery-Pro'
 $current=[version]$args[0]
 $raw=GMJReleaseRequest "https://api.github.com/repos/$repo/releases/latest" 2097152
 $release=[Text.Encoding]::UTF8.GetString($raw)|ConvertFrom-Json
 if($release.draft -or $release.prerelease -or $release.tag_name -notmatch '^v(\d+\.\d+\.\d+)$'){throw 'Release inválida.'}
 $version=[version]$Matches[1]
 if($version -le $current){return [pscustomobject]@{Available=$false}}
 $assets=@($release.assets|Where-Object {$_.name -ceq 'GMJ-Recovery-Pro.exe' -and $_.state -eq 'uploaded'})
 if($assets.Count -ne 1){throw 'Executável único ausente.'}
 $asset=$assets[0];$url="https://github.com/$repo/releases/download/$($release.tag_name)/GMJ-Recovery-Pro.exe"
 if($asset.browser_download_url -cne $url -or $asset.digest -notmatch '^sha256:([a-fA-F0-9]{64})$' -or $asset.size -lt 4096 -or $asset.size -gt 25MB){throw 'Metadados inválidos.'}
 $expected=$Matches[1].ToLowerInvariant()
 $bytes=GMJReleaseRequest $url 26214400
 if($bytes.Length -ne [long]$asset.size -or $bytes[0] -ne 77 -or $bytes[1] -ne 90){throw 'Executável inválido.'}
 $sha=[Security.Cryptography.SHA256]::Create()
 try{$hash=[BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
 if($hash -cne $expected){throw 'SHA-256 divergente.'}
 return [pscustomobject]@{Available=$true;Version=$version.ToString();Hash=$expected;Bytes=$bytes}
'@
 try{[void]$ps.AddScript($code).AddArgument($script:gmjVersion.ToString());$handle=$ps.BeginInvoke();$script:gmjUpdateWorker=[pscustomobject]@{PS=$ps;Handle=$handle};if(-not $script:busy){$status.Text='Buscando atualização em segundo plano...'}}catch{$ps.Dispose();throw}
}
function GMJUpdatePulse {
 if($script:gmjUpdateTickActive -or $pe -or -not $env:GMJ_UNIVERSAL_EXE -or $script:gmjUpdateScheduled){return}
 $script:gmjUpdateTickActive=$true
 try{
  if($script:gmjUpdateWorker -and $script:gmjUpdateWorker.Handle.IsCompleted){
   $w=$script:gmjUpdateWorker;$script:gmjUpdateWorker=$null
   try{
    $r=@($w.PS.EndInvoke($w.Handle))
    if($w.PS.HadErrors -or $r.Count -ne 1){throw 'Consulta indisponível.'}
    if($r[0].Available){$script:gmjUpdateReady=$r[0];$script:gmjUpdateQuiet=$null}
    else{$script:gmjUpdateManual=$false;if(-not $script:busy){$status.Text='Recovery Pro atualizado.'}}
   }catch{$script:gmjUpdateManual=$false;if(-not $script:busy){$status.Text='Canal indisponível. Nova tentativa em 5 minutos.'}}finally{$w.PS.Dispose()}
  }
  if(-not $script:gmjUpdateWorker -and -not $script:gmjUpdateReady -and [datetime]::UtcNow -ge $script:gmjUpdateNext){GMJCheckUpdate $true}
  if(-not $script:gmjUpdateReady){return}
  $auto=GMJUpdateAutoEnabled
  if(-not $auto -and -not $script:gmjUpdateManual){$script:gmjUpdateReady=$null;return}
  $modal=(-not $f.Enabled -or ([Windows.Forms.Form]::ActiveForm -ne $f))
  if(-not(GMJUpdateCanRestart $script:busy $script:gmjActionDepth ($tabs.SelectedTab -eq $gmjStartTab) $modal $script:gmjPrepActive ($auto -or $script:gmjUpdateManual))){
   $script:gmjUpdateQuiet=$null
   if(-not $script:busy -and $script:gmjActionDepth -eq 0 -and -not $modal){$status.Text='Atualização pronta. Volte ao Início para reinício automático.'};return
  }
  if(-not $script:gmjUpdateQuiet){$script:gmjUpdateQuiet=[datetime]::UtcNow}
  $seconds=15-[int]([datetime]::UtcNow-$script:gmjUpdateQuiet).TotalSeconds
  if($seconds -gt 0){$status.Text=('Versão '+$script:gmjUpdateReady.Version+' verificada. Reinício em '+$seconds+' s. Abra uma tarefa para adiar.');return}
  if(-not $auto){if(-not(Confirm 'Instalar atualização verificada e reabrir automaticamente? EXE sem assinatura digital.')){$script:gmjUpdateManual=$false;$script:gmjUpdateReady=$null;return}}
  GMJInstallReadyUpdate $script:gmjUpdateReady
 }catch{$script:gmjUpdateReady=$null;$script:gmjUpdateManual=$false;$script:gmjUpdateQuiet=$null;$script:gmjUpdateNext=[datetime]::UtcNow.AddMinutes(5);if(-not $script:busy){$status.Text='Atualização adiada: '+$_.Exception.Message}}
 finally{$script:gmjUpdateTickActive=$false}
}
'''
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.8.9','0.9.1').replace('GMJ-089-','GMJ-091-')
   if n=='payload/GMJ-Update.ps1':
    old="return ((Test-Path -LiteralPath $cfg -PathType Leaf) -and [IO.File]::ReadAllText($cfg) -ceq 'ATIVADO')"
    assert old in s
    s=s.replace(old,"return ((-not(Test-Path -LiteralPath $cfg)) -or ((Test-Path -LiteralPath $cfg -PathType Leaf) -and [IO.File]::ReadAllText($cfg) -ceq 'ATIVADO'))")
    s=s.replace('A consulta ao abrir continua.','Use Verificar atualizações para consultar manualmente.').replace('A troca ocorre após encerrar o programa, sem iniciar a nova versão sozinho.','O aplicativo reinicia sozinho no Início, sem tarefa em andamento.')
    start=s.index('function GMJCheckUpdate(');end=s.index('function GMJUpdateBoot',start)
    old=s[start:end]
    body=old[old.index('  $target=GMJUpdatePlainPath'):old.index(' }catch{if(-not $silent)')]
    body=body.replace("$staged=GMJUpdatePlainPath ($target+'.novo-'+[guid]::NewGuid().ToString('N'));$oldHash=Hash $target","$folder=GMJUpdatePlainPath (Join-Path ([IO.Path]::GetDirectoryName($target)) 'GMJ-Atualizacoes');[void](New-Item -ItemType Directory -Path $folder -Force);$staged=GMJUpdatePlainPath (Join-Path $folder ('novo-'+[guid]::NewGuid().ToString('N')+'.exe.tmp'));$oldHash=Hash $target")
    a=body.index('  GMJUpdateInfo "Baixando');e=body.index('  $stream=',a)
    body=body[:a]+"  $bytes=[byte[]]$ready.Bytes\n  if($bytes.Length -lt 4096 -or $bytes.Length -gt 25MB -or $bytes[0] -ne 77 -or $bytes[1] -ne 90){throw 'Executável inválido.'}\n"+body[e:]
    body=body.replace("StartTicks=[string]$launcher.StartTime.ToUniversalTime().Ticks","StartTicks=[string]$launcher.StartTime.ToUniversalTime().Ticks;Folder=$folder")
    body=body.replace("try{\n $p=[Diagnostics.Process]","$lock=$null\ntry{\n $p=[Diagnostics.Process]")
    body=body.replace('WaitForExit(86400000)','WaitForExit(60000)')
    body=body.replace('CheckPath $d.Target;CheckPath $d.Staged','CheckPath $d.Target;CheckPath $d.Staged;CheckPath $d.Folder\n $lock=[IO.File]::Open((Join-Path $d.Folder "update.lock"),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)')
    body=body.replace("$backup=$d.Target+'.anterior-'+[guid]::NewGuid().ToString('N')+'.bak'","$backup=Join-Path $d.Folder ('anterior-'+[guid]::NewGuid().ToString('N')+'.bak')")
    msg=" Add-Type -AssemblyName System.Windows.Forms;[void][Windows.Forms.MessageBox]::Show('Atualização concluída. Abra novamente o mesmo EXE. A versão anterior foi preservada. O boot não foi alterado.','GMJ Recovery Pro')"
    assert msg in body
    body=body.replace(msg," try{Start-Process -FilePath $d.Target -WorkingDirectory ([IO.Path]::GetDirectoryName($d.Target)) -ErrorAction Stop}catch{[IO.File]::Move($d.Target,(Join-Path $d.Folder ('falha-'+[guid]::NewGuid().ToString('N')+'.bak')));[IO.File]::Move($backup,$d.Target);throw}\n try{[IO.File]::AppendAllText((Join-Path $d.Folder 'atualizacoes.log'),([datetime]::Now.ToString('s')+' - EXE verificado e reiniciado; boot separado.'+[Environment]::NewLine))}catch{}")
    oldcatch="}catch{try{Add-Type -AssemblyName System.Windows.Forms;[void][Windows.Forms.MessageBox]::Show($_.Exception.Message,'GMJ - atualização interrompida')}catch{}}"
    assert oldcatch in body
    body=body.replace(oldcatch,oldcatch+"finally{if($lock){$lock.Dispose()}}")
    oldmsg='  Info "Versão $version verificada. Feche o aplicativo normalmente para concluir a troca. A versão anterior será mantida como .bak."'
    assert oldmsg in body
    body=body.replace(oldmsg,"  $status.Text='Atualização verificada. Reiniciando automaticamente...'\n  $script:gmjUpdateReady=$null\n  $f.Close()")
    s=s[:start]+worker+'\nfunction GMJInstallReadyUpdate($ready){\n $expectedHash=[string]$ready.Hash;$version=[version]$ready.Version\n if($version -le $script:gmjVersion -or $expectedHash -notmatch \'^[a-f0-9]{64}$\'){throw \'Atualização inválida.\'}\n'+body+'\n}\n'+s[end:]
    s=s.replace('A atualização do aplicativo usa o GitHub. A imagem de boot é gerada localmente com os componentes oficiais da Microsoft.','Consulta a cada 5 minutos e reinício automático no Início. A imagem de boot continua separada.')
   if n=='payload/GMJ-Prepare.ps1':
    diagnostic="\nfunction GMJMediaFailure([string]$log,[int]$exitCode){\n $d=New-Object Windows.Forms.Form;$d.Text='Falha na criação da imagem de boot';$d.StartPosition='CenterParent';$d.ClientSize=New-Object Drawing.Size(770,500);$d.Font=New-Object Drawing.Font('Segoe UI',10);$d.BackColor=[Drawing.Color]::White;$d.MinimizeBox=$false;$d.MaximizeBox=$false\n [void](Label $d ('A criação da imagem foi interrompida. Código: '+$exitCode) 16 12 735 42)\n $contents=if(Test-Path -LiteralPath $log -PathType Leaf){@(Get-Content -LiteralPath $log -Tail 150 -ErrorAction SilentlyContinue) -join [Environment]::NewLine}else{'O processo não gerou registro.'}\n $failure=@($contents -split '\\r?\\n'|Where-Object {$_ -match '^FALHA:|^Error:|^Erro:|falhou:'}|Select-Object -Last 3) -join [Environment]::NewLine\n if(-not $failure){$failure='Consulte as últimas etapas registradas abaixo.'}\n [void](Label $d $failure 16 54 735 60)\n $t=New-Object Windows.Forms.TextBox;$t.Multiline=$true;$t.ReadOnly=$true;$t.ScrollBars='Both';$t.WordWrap=$false;$t.SetBounds(16,118,738,300);$t.Text=$contents;$d.Controls.Add($t)\n $copy=New-Object Windows.Forms.Button;$copy.Text='Copiar diagnóstico';$copy.SetBounds(16,430,190,40);$d.Controls.Add($copy)\n $copy.Add_Click({try{[Windows.Forms.Clipboard]::SetText($t.Text);$copy.Text='Copiado'}catch{[void][Windows.Forms.MessageBox]::Show($_.Exception.Message)}}.GetNewClosure())\n $open=New-Object Windows.Forms.Button;$open.Text='Abrir registro completo';$open.SetBounds(218,430,220,40);$open.Enabled=(Test-Path -LiteralPath $log -PathType Leaf);$d.Controls.Add($open)\n $open.Add_Click({Start-Process -FilePath \"$env:SystemRoot\\System32\\notepad.exe\" -ArgumentList ('\"'+$log+'\"')}.GetNewClosure())\n $close=New-Object Windows.Forms.Button;$close.Text='Fechar';$close.SetBounds(625,430,129,40);$close.DialogResult='OK';$d.Controls.Add($close);$d.CancelButton=$close\n try{[void]$d.ShowDialog($f)}finally{$d.Dispose()}\n}\n"
    anchor='function GMJPrepareMedia('
    assert anchor in s
    s=s.replace(anchor,diagnostic+'\n'+anchor,1)
    old='if($proc.ExitCode -ne 0){throw "A preparação falhou. Consulte o registro: $log"}'
    assert old in s
    s=s.replace(old,'if($proc.ExitCode -ne 0){GMJMediaFailure $log $proc.ExitCode;throw "A imagem de boot não foi criada. Registro: $log"}',1)
   if n=='payload/GMJ-Recovery.ps1':
    old='$script:busy = $false';assert old in s
    s=s.replace(old,old+'\n$script:gmjActionDepth=0',1)
    old='$b.Add_Click({try{ & $this.Tag }catch{';assert old in s
    s=s.replace(old,'$b.Add_Click({$script:gmjActionDepth++;$script:gmjUpdateQuiet=$null;try{ & $this.Tag }catch{',1)
    old="$status.Text='Operacao interrompida.'} });";assert old in s
    s=s.replace(old,"$status.Text='Operacao interrompida.'}finally{$script:gmjActionDepth--; $script:gmjUpdateQuiet=$null} });",1)
    old="$gmjUpdateTimer=New-Object Windows.Forms.Timer;$gmjUpdateTimer.Interval=2500\n $gmjUpdateTimer.Add_Tick({$gmjUpdateTimer.Stop();if(-not $script:busy){GMJCheckUpdate $true}})";assert old in s
    s=s.replace(old,"$gmjUpdateTimer=New-Object Windows.Forms.Timer;$gmjUpdateTimer.Interval=1000\n $gmjUpdateTimer.Add_Tick({GMJUpdatePulse})")
    s=s.replace("} finally {$f.Dispose()}","} finally {if($gmjUpdateTimer){$gmjUpdateTimer.Stop();$gmjUpdateTimer.Dispose()};$f.Dispose()}")
   b=s.encode('utf-8')
  out.writestr(n,b)
print('0.9.1: background release checks, safe restart and separate backup folder.')

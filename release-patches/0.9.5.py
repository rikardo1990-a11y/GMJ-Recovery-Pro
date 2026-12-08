from pathlib import Path
import sys,zipfile
base,output=map(Path,sys.argv[1:3])
diagnostic=r'''
function GMJUpdateLog([string]$message){
 $script:gmjLastUpdateMessage=($message -replace 'https?://\S+','[URL]')
 try{
  $dir=GMJUpdatePlainPath (Join-Path $script:gmjPortableRoot 'Relatorios')
  [void](New-Item -ItemType Directory -Path $dir -Force)
  $path=GMJUpdatePlainPath (Join-Path $dir 'atualizador.log')
  if((Test-Path -LiteralPath $path) -and (Get-Item -LiteralPath $path).Length -gt 256KB){
   [IO.File]::WriteAllText($path,'Registro rotacionado.'+[Environment]::NewLine)
  }
  [IO.File]::AppendAllText($path,([datetime]::Now.ToString('s')+' | '+$script:gmjVersion+' | '+$script:gmjLastUpdateMessage+[Environment]::NewLine))
 }catch{}
}
function GMJUpdateDiagnostics {
 if($pe){Info 'Atualização disponível apenas no Windows iniciado.';return}
 $state=if($script:gmjUpdateScheduled){'Substituição agendada'}elseif($script:gmjUpdateWorker){'Consultando ou baixando'}elseif($script:gmjUpdateReady){'Versão verificada, aguardando momento seguro'}else{'Sem transferência ativa'}
 $last=if($script:gmjLastUpdateMessage){$script:gmjLastUpdateMessage}else{'Nenhuma ocorrência nesta sessão.'}
 $d=New-Object Windows.Forms.Form;$d.Text='Central de atualizações';$d.StartPosition='CenterParent';$d.ClientSize=New-Object Drawing.Size(680,350);$d.Font=New-Object Drawing.Font('Segoe UI',10)
 $t=New-Object Windows.Forms.TextBox;$t.Multiline=$true;$t.ReadOnly=$true;$t.ScrollBars='Vertical';$t.SetBounds(16,16,648,250);$d.Controls.Add($t)
 $text=@('Versão instalada: '+$script:gmjVersion,'Estado: '+$state,'Último evento: '+$last,'Automático: '+(GMJUpdateAutoEnabled),'')
 try{
  $path=GMJUpdatePlainPath (Join-Path $script:gmjPortableRoot 'Relatorios\atualizador.log')
  if(Test-Path -LiteralPath $path -PathType Leaf){$text+=@(Get-Content -LiteralPath $path -Tail 20)}
 }catch{}
 $t.Text=$text -join [Environment]::NewLine
 $copy=New-Object Windows.Forms.Button;$copy.Text='Copiar diagnóstico';$copy.SetBounds(16,280,190,42);$d.Controls.Add($copy)
 $copy.Add_Click({if($t.Text){[Windows.Forms.Clipboard]::SetText($t.Text);$copy.Text='Copiado'}}.GetNewClosure())
 $check=New-Object Windows.Forms.Button;$check.Text='Verificar agora';$check.SetBounds(216,280,190,42);$check.DialogResult='Retry';$d.Controls.Add($check)
 $close=New-Object Windows.Forms.Button;$close.Text='Fechar';$close.SetBounds(520,280,144,42);$close.DialogResult='OK';$d.Controls.Add($close)
 try{$result=$d.ShowDialog($f)}finally{$d.Dispose()}
 if($result -eq 'Retry'){GMJCheckUpdate $false}
}
'''
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.9.4','0.9.5').replace('GMJ-094-','GMJ-095-')
   if n=='payload/GMJ-Update.ps1':
    anchor='function GMJCheckUpdate([bool]$silent=$false){'
    assert anchor in s
    s=s.replace(anchor,diagnostic+'\n'+anchor,1)
    s=s.replace("if($script:gmjUpdateReady -or $script:gmjUpdateWorker){$status.Text='Atualização em andamento ou pronta. Volte ao Início.';return}","if($script:gmjUpdateReady){$status.Text='Atualização verificada; aguardando reinício seguro.';return}\n if($script:gmjUpdateWorker){$status.Text='Consulta em andamento; use Diagnóstico da atualização para detalhes.';return}")
    old="if($asset.browser_download_url -cne $url -or $asset.digest -notmatch '^sha256:([a-fA-F0-9]{64})$' -or $asset.size -lt 4096 -or $asset.size -gt 25MB){throw 'Metadados inválidos.'}\n $expected=$Matches[1].ToLowerInvariant()"
    assert old in s
    s=s.replace(old,r'''if($asset.browser_download_url -cne $url -or $asset.size -lt 4096 -or $asset.size -gt 25MB){throw 'Endereço ou tamanho do executável inválido.'}
 $expected=$null
 if($asset.digest){
  if($asset.digest -notmatch '^sha256:([a-fA-F0-9]{64})$'){throw 'Digest do GitHub inválido.'}
  $expected=$Matches[1].ToLowerInvariant()
 }
 $checksums=@($release.assets|Where-Object {$_.name -ceq 'GMJ-Recovery-Pro.exe.sha256' -and $_.state -eq 'uploaded'})
 if($checksums.Count -eq 1){
  $sumUrl=$url+'.sha256'
  if($checksums[0].browser_download_url -cne $sumUrl -or $checksums[0].size -gt 4096){throw 'Arquivo de verificação inválido.'}
  $sumBytes=GMJReleaseRequest $sumUrl 4096
  $sum=[Text.Encoding]::UTF8.GetString($sumBytes).Trim()
  if($sum -notmatch '^([a-fA-F0-9]{64})\s+\*?GMJ-Recovery-Pro\.exe$'){throw 'Conteúdo SHA-256 inválido.'}
  $published=$Matches[1].ToLowerInvariant()
  if($expected -and $expected -cne $published){throw 'Os hashes publicados não coincidem.'}
  $expected=$published
 }
 if(-not $expected){throw 'Release sem verificação SHA-256.'}''')
    s=s.replace("$script:gmjUpdateNext=[datetime]::UtcNow.AddMinutes(5)\n if($silent -and -not(GMJUpdateAutoEnabled)){return}","$script:gmjUpdateNext=[datetime]::UtcNow.AddMinutes(5)\n if($silent -and -not(GMJUpdateAutoEnabled)){return}\n GMJUpdateLog 'Consultando release estável no GitHub.'",1)
    s=s.replace("if($w.PS.HadErrors -or $r.Count -ne 1){throw 'Consulta indisponível.'}","if($w.PS.HadErrors){throw ($w.PS.Streams.Error|ForEach-Object {$_.Exception.Message}|Select-Object -Last 1)}\n    if($r.Count -ne 1){throw ('Resposta inesperada do atualizador: '+$r.Count+' resultados.')}")
    s=s.replace("if($r[0].Available){$script:gmjUpdateReady=$r[0];$script:gmjUpdateQuiet=$null}","if($r[0].Available){$script:gmjUpdateReady=$r[0];$script:gmjUpdateQuiet=$null;GMJUpdateLog ('Versão '+$r[0].Version+' baixada e verificada.')}")
    old="}catch{$script:gmjUpdateManual=$false;if(-not $script:busy){$status.Text='Canal indisponível. Nova tentativa em 5 minutos.'}}"
    assert old in s
    s=s.replace(old,"}catch{$manual=$script:gmjUpdateManual;$script:gmjUpdateManual=$false;GMJUpdateLog ('Falha de consulta/download: '+$_.Exception.Message);if(-not $script:busy){$status.Text=$script:gmjLastUpdateMessage;if($manual -and $script:gmjActionDepth -eq 0 -and $f.Enabled -and [Windows.Forms.Form]::ActiveForm -eq $f){Info ($script:gmjLastUpdateMessage+[Environment]::NewLine+'Abra Diagnóstico da atualização para copiar o registro.')}}}")
    s=s.replace("($tabs.SelectedTab -eq $gmjStartTab) $modal","(($tabs.SelectedTab -eq $gmjStartTab) -or ($tabs.SelectedTab -eq $network) -or ($tabs.SelectedTab -eq $prepare)) $modal",1)
    s=s.replace("Atualização pronta. Volte ao Início para reinício automático.","Atualização pronta. Abra Início, Preparar pendrive ou Atualizações para reiniciar.")
    s=s.replace("  GMJInstallReadyUpdate $script:gmjUpdateReady","  GMJUpdateLog 'Iniciando substituição do executável.'\n  GMJInstallReadyUpdate $script:gmjUpdateReady",1)
    old="}catch{$script:gmjUpdateReady=$null;$script:gmjUpdateManual=$false;$script:gmjUpdateQuiet=$null;$script:gmjUpdateNext=[datetime]::UtcNow.AddMinutes(5);if(-not $script:busy){$status.Text='Atualização adiada: '+$_.Exception.Message}}"
    assert old in s
    s=s.replace(old,"}catch{GMJUpdateLog ('Falha na instalação: '+$_.Exception.Message);$script:gmjUpdateReady=$null;$script:gmjUpdateManual=$false;$script:gmjUpdateQuiet=$null;$script:gmjUpdateNext=[datetime]::UtcNow.AddMinutes(5);if(-not $script:busy){$status.Text=$script:gmjLastUpdateMessage}}")
    old="$p=[Diagnostics.Process]::GetProcessById([int]$d.Launcher);if([string]$p.StartTime.ToUniversalTime().Ticks -cne $d.StartTicks){throw 'Inicializador alterado'};if(-not $p.WaitForExit(60000)){throw 'Tempo de espera excedido'}"
    assert old in s
    s=s.replace(old,"$p=$null\n try{$p=[Diagnostics.Process]::GetProcessById([int]$d.Launcher)}catch [ArgumentException]{}\n if($p){try{if([string]$p.StartTime.ToUniversalTime().Ticks -cne $d.StartTicks){throw 'Inicializador alterado'};if(-not $p.WaitForExit(60000)){throw 'Tempo de espera excedido'}}finally{$p.Dispose()}}\n # The verified launcher may already have exited before the helper starts. The target and staged digests are checked below.")
    old="}catch{try{Add-Type -AssemblyName System.Windows.Forms;[void][Windows.Forms.MessageBox]::Show($_.Exception.Message,'GMJ - atualização interrompida')}catch{}}finally{if($lock){$lock.Dispose()}}"
    assert old in s
    s=s.replace(old,"}catch{try{if($lock){[IO.File]::AppendAllText((Join-Path $d.Folder 'atualizacoes.log'),([datetime]::Now.ToString('s')+' - FALHA: '+$_.Exception.Message+[Environment]::NewLine))}}catch{};try{Add-Type -AssemblyName System.Windows.Forms;[void][Windows.Forms.MessageBox]::Show($_.Exception.Message,'GMJ - atualização interrompida')}catch{}}finally{if($lock){$lock.Dispose()}}")
    s+="\n[void](Button $prepare 'Diagnóstico da atualização' 530 785 320 {GMJUpdateDiagnostics})\n"
   if n=='payload/GMJ-Recovery.ps1':
    anchor="[void](Button $gmjStartTab 'Modo simples / técnico' 620 405 285 {GMJToggleMode})"
    assert anchor in s
    s=s.replace(anchor,anchor+"\n[void](Button $gmjStartTab 'Diagnóstico da atualização' 20 450 285 {GMJUpdateDiagnostics})",1)
    s=s.replace("'Antes de reparar, clonar ou instalar, salve os arquivos importantes.' 20 470","'Antes de reparar, clonar ou instalar, salve os arquivos importantes.' 20 500")
   b=s.encode('utf-8')
  out.writestr(n,b)
print('0.9.5: update diagnosis, verified checksum alternative, safe restart from update pages, launcher exit race handled.')

from pathlib import Path
import sys,zipfile
base,output=map(Path,sys.argv[1:3])
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml','.py')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('1.0.4','1.0.5').replace('GMJ-104-','GMJ-105-')
   if n=='branding.py':s=s.replace('1<<16,4<<16','1<<16,5<<16')
   if n=='payload/GMJ-Recovery.ps1':
    a=s.index('function GMJAutoPilot{')
    e=s.index('# Ultimate foundation:',a)
    m=s[a:e]
    m=m.replace('function GMJAutoPilot{','function GMJAutoPilot([switch]$IntegrationTest){',1)
    old=" $state=[pscustomobject]@{Worker=$null;Snapshot=$null;Snapshots=$script:gmjAutoSnapshots;Closing=$false}"
    assert old in m
    m=m.replace(old,''' # Capture function bodies in the parent session before creating event closures.
 $collectorCode=(Get-Command GMJCollectAutoPilot -CommandType Function -ErrorAction Stop).Definition
 $compareAction=(Get-Command GMJAutoCompare -CommandType Function -ErrorAction Stop).ScriptBlock
 $pdfAction=(Get-Command GMJReportPdf -CommandType Function -ErrorAction Stop).ScriptBlock
 $state=[pscustomobject]@{Worker=$null;Snapshot=$null;Snapshots=$script:gmjAutoSnapshots;Clock=$null;Failure=$null}''',1)
    old="$grid.Rows.Clear();$statusLine.Text='Coletando dados reais...';"
    assert old in m
    m=m.replace(old,"$grid.Rows.Clear();$state.Snapshot=$null;$state.Failure=$null;$state.Clock=[Diagnostics.Stopwatch]::StartNew();$statusLine.Text='Coletando dados reais...';",1)
    old="try{[void]$ps.AddScript((Get-Command GMJCollectAutoPilot).Definition);$state.Worker=[pscustomobject]@{PS=$ps;Handle=$ps.BeginInvoke()}}catch{$ps.Dispose();$statusLine.Text=$_.Exception.Message;$buttons[0].Enabled=$true}"
    assert old in m
    m=m.replace(old,"try{[void]$ps.AddScript($collectorCode);$state.Worker=[pscustomobject]@{PS=$ps;Handle=$ps.BeginInvoke()}}catch{$ps.Dispose();$state.Failure=$_.Exception.Message;$statusLine.Text=$state.Failure;$buttons[0].Enabled=$true}",1)
    old=" $timer.Add_Tick({\n  if(-not $state.Worker -or -not $state.Worker.Handle.IsCompleted){return}"
    assert old in m
    m=m.replace(old,''' $poll={
  if(-not $state.Worker){return}
  if(-not $state.Worker.Handle.IsCompleted){
   $statusLine.Text=('Coletando informações do Windows... {0:N0} s | Somente leitura' -f $state.Clock.Elapsed.TotalSeconds)
   return
  }''',1)
    old="if($r.Count -ne 1){throw 'Diagnóstico não retornou uma medição válida.'}"
    assert old in m
    m=m.replace(old,"if($r.Count -ne 1 -or -not $r[0].Rows -or -not $r[0].Computer){throw 'Diagnóstico não retornou uma medição válida.'}",1)
    old="  }catch{$statusLine.Text='Falha: '+$_.Exception.Message}\n  finally{$worker.PS.Dispose();$buttons[0].Enabled=$true}\n }.GetNewClosure())"
    assert old in m
    m=m.replace(old,"  }catch{$state.Failure=$_.Exception.Message;$statusLine.Text='Falha: '+$state.Failure}\n  finally{$worker.PS.Dispose();$buttons[0].Enabled=$true}\n }.GetNewClosure()\n $timer.Add_Tick($poll)",1)
    old="$buttons[1].Add_Click({Info (GMJAutoCompare $state.Snapshots[0] $state.Snapshots[$state.Snapshots.Count-1])}.GetNewClosure())"
    assert old in m
    m=m.replace(old,"$buttons[1].Add_Click({if($state.Snapshots.Count -ge 2){$comparison=& $compareAction $state.Snapshots[0] $state.Snapshots[$state.Snapshots.Count-1];[void][Windows.Forms.MessageBox]::Show($d,$comparison,'Comparação de medições')}}.GetNewClosure())",1)
    old="  $dest=Folder 'Salvar relatório PDF do diagnóstico'\n  if(-not $dest){return}"
    assert old in m
    m=m.replace(old,'''  $picker=New-Object Windows.Forms.FolderBrowserDialog
  $picker.Description='Salvar relatório PDF do diagnóstico'
  try{if($picker.ShowDialog($d) -ne 'OK'){return};$dest=$picker.SelectedPath}finally{$picker.Dispose()}
  if(-not $dest){return}''',1)
    m=m.replace('(GMJAutoCompare $state.Snapshots[0] $state.Snapshots[$state.Snapshots.Count-1])','(& $compareAction $state.Snapshots[0] $state.Snapshots[$state.Snapshots.Count-1])')
    old="  try{GMJReportPdf $file $lines;Info ('Relatório salvo: '+$file)}catch{Info $_.Exception.Message}"
    assert old in m
    m=m.replace(old,"  try{& $pdfAction $file $lines;[void][Windows.Forms.MessageBox]::Show($d,('Relatório salvo: '+$file),'AutoPilot')}catch{[void][Windows.Forms.MessageBox]::Show($d,$_.Exception.Message,'Erro ao exportar')}",1)
    old=" $d.Add_Shown({& $start;$timer.Start()}.GetNewClosure())"
    assert old in m
    m=m.replace(old,''' $d.Add_Shown({& $start;$timer.Start()}.GetNewClosure())
 $d.Icon=$f.Icon
 $statusLine.Height=52''',1)
    old=" try{[void]$d.ShowDialog($f)}finally{$timer.Stop();$timer.Dispose();if($state.Worker){try{$state.Worker.PS.Stop()}catch{};$state.Worker.PS.Dispose()};$d.Dispose()}"
    assert old in m
    m=m.replace(old,''' try{
  if($IntegrationTest){
   # Exercise the same captured callbacks used by the real dialog.
   & $start
   $deadline=[datetime]::UtcNow.AddSeconds(120)
   while($state.Worker -and [datetime]::UtcNow -lt $deadline){& $poll;Start-Sleep -Milliseconds 100}
   if($state.Worker){throw 'AutoPilot worker timeout'}
   if($state.Failure -or -not $state.Snapshot -or $grid.Rows.Count -lt 1 -or -not $buttons[2].Enabled){throw ('AutoPilot event integration failed: '+$state.Failure)}
   $comparison=& $compareAction $state.Snapshot $state.Snapshot
   if($comparison -notmatch 'CPU:'){throw 'Captured compare failed'}
   $file=Join-Path $env:TEMP ('GMJ-integration-'+[guid]::NewGuid()+'.pdf')
   try{& $pdfAction $file @('AutoPilot integration test',$comparison);if((Get-Item -LiteralPath $file).Length -lt 100){throw 'Captured export failed'}}finally{if(Test-Path -LiteralPath $file){Remove-Item -LiteralPath $file}}
   Write-Output ('AutoPilot real background collection: '+$grid.Rows.Count+' rows; captured comparison and export passed.')
  }else{[void]$d.ShowDialog($f)}
 }finally{$timer.Stop();$timer.Dispose();if($state.Worker){try{$state.Worker.PS.Stop()}catch{};$state.Worker.PS.Dispose()};$d.Dispose()}''',1)
    s=s[:a]+m+s[e:]
    old="  if($gmjHealthGrid.Columns.Count -ne 7){throw 'Disk grid missing.'}"
    assert old in s
    s=s.replace(old,"  if($env:GMJ_TEST_AUTOPILOT -eq '1'){GMJAutoPilot -IntegrationTest}\n"+old,1)
   b=s.encode('utf-8')
  out.writestr(n,b)
print('1.0.5: captured AutoPilot event functions; real runspace integration test; no ISO rebuild.')

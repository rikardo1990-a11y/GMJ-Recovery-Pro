# Windows Desktop only. Lazily load the performance module when the operator opens it.
function GMJPerformance([switch]$IntegrationTest) {
 if($pe){Info 'Para medir os programas em uso, abra o aplicativo no Windows instalado. No modo de recuperação, confira o disco.';$tabs.SelectedTab=$gmjHealthTab;return}
 if($script:busy -or $script:gmjPrepActive){return}
 $script:busy=$true
 $clock=[Diagnostics.Stopwatch]::StartNew()
 $window=$null
 $running=$script:gmjMetricsTimer.Enabled
 $script:gmjMetricsTimer.Stop()
 try {
  if(-not ('GMJ.Performance.Window' -as [type])){
   $sources=@(foreach($name in @('Diagnosis','Windows','TempItem','Adjustments','Window')){Join-Path $PSScriptRoot ('Perf-'+$name+'.cs')})
   Add-Type -Path $sources -ReferencedAssemblies @('System.dll','System.Core.dll','System.Drawing.dll','System.Windows.Forms.dll','System.Management.dll','System.Xml.dll')
  }
  if($IntegrationTest){$window=[GMJ.Performance.Window]::new(6)}else{$window=[GMJ.Performance.Window]::new()}
  $window.Icon=$f.Icon
  $export=(Get-Command GMJReportPdf -CommandType Function -ErrorAction Stop).ScriptBlock
  $window.Add_ExportRequested({
   if(-not $window.HasResult){return}
   $picker=New-Object Windows.Forms.FolderBrowserDialog
   $picker.Description='Salvar PDF com o nome deste computador, programas, medições e ações'
   try {
    if($picker.ShowDialog($window) -ne 'OK'){return}
    $file=Join-Path $picker.SelectedPath ('GMJ-PC-Lento-'+[datetime]::Now.ToString('yyyyMMdd-HHmmss')+'-'+[guid]::NewGuid().ToString('N').Substring(0,6)+'.pdf')
    & $export $file ($window.ReportLines())
    [void][Windows.Forms.MessageBox]::Show($window,('Relatório salvo em '+$file),'PC lento')
   }catch{[void][Windows.Forms.MessageBox]::Show($window,$_.Exception.Message,'Erro ao salvar PDF')}finally{$picker.Dispose()}
  }.GetNewClosure())
  if($IntegrationTest){
   $window.Show()
   $end=[datetime]::UtcNow.AddSeconds(80)
   while(-not $window.HasResult -and [datetime]::UtcNow -lt $end){
    [Windows.Forms.Application]::DoEvents()
    if($window.StatusText -like 'Falha*'){throw $window.StatusText}
    Start-Sleep -Milliseconds 80
   }
   if(-not $window.HasResult){throw ('Performance form timeout. '+$window.StatusText)}
   foreach($width in @(720,1024)){
    $window.Width=$width
    [Windows.Forms.Application]::DoEvents()
    $buttons=@($window.Controls[0].Controls | Where-Object {$_ -is [Windows.Forms.FlowLayoutPanel]} | ForEach-Object {$_.Controls} | Where-Object {$_ -is [Windows.Forms.Button]})
    if($buttons.Count -ne 11){throw 'Performance controls missing'}
    foreach($b in $buttons){
     if($b.Right -gt $b.Parent.ClientSize.Width -or $b.Bottom -gt $b.Parent.ClientSize.Height){throw ('Performance button clipped: '+$b.Text)}
    }
   }
   $file=Join-Path $env:TEMP ('gmj-performance-'+[guid]::NewGuid()+'.pdf')
   try{
    & $export $file ($window.ReportLines())
    if((Get-Item -LiteralPath $file).Length -lt 1200){throw 'Performance PDF not generated'}
   }finally{if(Test-Path -LiteralPath $file){Remove-Item -LiteralPath $file}}
   $window.Close()
   Write-Output 'PC lento: live WinForms, compact and regular layouts, background collection and PDF passed.'
  }else{
   [void]$window.ShowDialog($f)
   GMJRecordAction 'PC lento' $window.Summary $clock.Elapsed.TotalSeconds
   if($window.Route -eq 'disk'){$tabs.SelectedTab=$gmjHealthTab}
   if($window.Route -eq 'backup'){$tabs.SelectedTab=$backup}
  }
 }finally{
  if($window){$window.Dispose()}
  if($running){$script:gmjMetricsTimer.Start()}
  $script:busy=$false
 }
}

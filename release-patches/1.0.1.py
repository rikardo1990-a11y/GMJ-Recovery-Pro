from pathlib import Path
import sys,zipfile
base,output=map(Path,sys.argv[1:3])
chart="\npublic sealed class GMJDiskChart : System.Windows.Forms.Control {\n double[] read=new double[0],write=new double[0],active=new double[0];\n public GMJDiskChart(){DoubleBuffered=true;ResizeRedraw=true;}\n public void SetSeries(double[] r,double[] w,double[] a){read=r??new double[0];write=w??new double[0];active=a??new double[0];Invalidate();}\n static bool Valid(double v){return !Double.IsNaN(v)&&!Double.IsInfinity(v)&&v>=0;}\n static void Plot(Graphics g,double[] points,RectangleF rect,double max,Color color){\n  using(var pen=new Pen(color,2.1f)){\n   PointF? old=null;\n   for(int i=0;i<points.Length;i++){\n    if(!Valid(points[i])){old=null;continue;}\n    PointF p=new PointF(rect.X+rect.Width*i/Math.Max(1,points.Length-1),rect.Bottom-rect.Height*(float)Math.Min(1,points[i]/max));\n    if(old.HasValue)g.DrawLine(pen,old.Value,p);else g.DrawEllipse(pen,p.X-2,p.Y-2,4,4);\n    old=p;\n   }\n  }\n }\n protected override void OnPaint(PaintEventArgs e){\n  var g=e.Graphics;g.Clear(BackColor);g.SmoothingMode=SmoothingMode.AntiAlias;\n  if(Width<160||Height<130)return;\n  var fg=ForeColor;Color grid=Color.FromArgb(60,fg);double max=0.1;\n  foreach(double v in read)if(Valid(v))max=Math.Max(max,v);\n  foreach(double v in write)if(Valid(v))max=Math.Max(max,v);\n  max=Math.Ceiling(max*10)/10;\n  RectangleF top=new RectangleF(65,30,Width-86,(Height-85)*.62f);\n  RectangleF bottom=new RectangleF(65,top.Bottom+30,Width-86,(Height-85)*.38f);\n  Color c1=Color.FromArgb(48,156,232),c2=Color.FromArgb(26,170,125),c3=Color.FromArgb(222,151,47);\n  using(var f=new Font(\"Segoe UI\",9f))using(var b=new SolidBrush(fg))using(var p=new Pen(grid)){\n   g.DrawString(\"Transferência  •  leitura / gravação (MiB/s)\",f,b,12,6);\n   g.DrawString(\"Atividade (%)\",f,b,12,top.Bottom+8);\n   for(int i=0;i<=4;i++){\n    float y=top.Bottom-top.Height*i/4f;g.DrawLine(p,top.Left,y,top.Right,y);g.DrawString((max*i/4).ToString(\"0.0\"),f,b,5,y-7);\n    y=bottom.Bottom-bottom.Height*i/4f;g.DrawLine(p,bottom.Left,y,bottom.Right,y);g.DrawString((25*i).ToString(),f,b,5,y-7);\n   }\n   if(read.Length==0)g.DrawString(\"Aguardando amostras reais...\",f,b,top.X+12,top.Y+15);\n  }\n  Plot(g,read,top,max,c1);Plot(g,write,top,max,c2);Plot(g,active,bottom,100,c3);\n }\n}\n"
dashboard="\nfunction GMJHealthFormat($value,[string]$unit=''){\n if($null -eq $value -or [string]$value -eq ''){return 'n/d'}\n return ([string]$value+$unit)\n}\nfunction GMJHealthSummary($samples){\n $a=@($samples|Where-Object {$null -ne $_})\n if(-not $a.Count){return 'Sem amostras válidas.'}\n $reads=@($a|Where-Object {$null -ne $_.ReadLatency}|ForEach-Object {[double]$_.ReadLatency})\n $writes=@($a|Where-Object {$null -ne $_.WriteLatency}|ForEach-Object {[double]$_.WriteLatency})\n $r=if($reads.Count){'{0:N2} ms' -f ($reads|Measure-Object -Maximum).Maximum}else{'n/d'}\n $w=if($writes.Count){'{0:N2} ms' -f ($writes|Measure-Object -Maximum).Maximum}else{'n/d'}\n $max=($a|Measure-Object -Property Active -Maximum).Maximum\n $queue=($a|Measure-Object -Property Queue -Maximum).Maximum\n return ('{0} amostras | pico de atividade: {1:N0}% | fila máxima: {2} | pico de latência L/G: {3} / {4}' -f $a.Count,$max,$queue,$r,$w)\n}\nfunction GMJNewHealthGrid($parent,[int]$x,[int]$y,[int]$width,[int]$height){\n $g=New-Object Windows.Forms.DataGridView\n $g.SetBounds($x,$y,$width,$height);$g.Anchor='Top,Left,Right'\n $g.ReadOnly=$true;$g.AllowUserToAddRows=$false;$g.AllowUserToDeleteRows=$false;$g.RowHeadersVisible=$false\n $g.AutoSizeColumnsMode='Fill';$g.SelectionMode='FullRowSelect';$g.MultiSelect=$false\n $parent.Controls.Add($g)\n return $g\n}\n$gmjHealthGrid=GMJNewHealthGrid $gmjHealthTab 16 195 780 155\nforeach($h in @('Modelo','Tipo','Capacidade','Saúde Windows','Temperatura','Desgaste','Erros não corrigidos')){[void]$gmjHealthGrid.Columns.Add($h,$h)}\nfunction GMJShowHealthRows($rows){\n $gmjHealthGrid.Rows.Clear()\n foreach($row in @($rows)){\n  if($null -eq $row){continue}\n  [void]$gmjHealthGrid.Rows.Add([object[]]@($row.Model,$row.Type,$row.Size,$row.Health,$row.Temp,$row.Wear,$row.Errors))\n }\n}\nfunction GMJNewDiskMonitor($dlg){\n $picker=New-Object Windows.Forms.ComboBox;$picker.DropDownStyle='DropDownList';$picker.SetBounds(16,62,540,30);$picker.Anchor='Top,Left,Right';$dlg.Controls.Add($picker)\n $chart=New-Object GMJDiskChart;$chart.SetBounds(16,99,848,240);$chart.Anchor='Top,Left,Right';$dlg.Controls.Add($chart)\n $legend=Label $dlg 'Azul: leitura   |   Verde: gravação   |   Laranja: atividade' 16 341 848 25\n $summary=Label $dlg 'Aguardando amostras...' 16 370 848 62\n $summary.Anchor='Top,Left,Right'\n $log=New-Object Windows.Forms.TextBox;$log.Multiline=$true;$log.ReadOnly=$true;$log.ScrollBars='Both';$log.WordWrap=$false;$log.SetBounds(16,436,848,110);$log.Anchor='Top,Left,Right';$dlg.Controls.Add($log)\n $p=$script:gmjPalette\n if($p){GMJApplyControlPalette $dlg $p;$chart.BackColor=$p.Surface;$chart.ForeColor=$p.Text}\n return [pscustomobject]@{Picker=$picker;Chart=$chart;Summary=$summary;Log=$log;LastCount=-1;LastName=''}\n}\nfunction GMJRefreshDiskMonitor($view,$state){\n $samples=@($state.Samples)\n $names=@($samples|ForEach-Object {$_.Name}|Sort-Object -Unique)\n foreach($name in $names){if(-not $view.Picker.Items.Contains($name)){[void]$view.Picker.Items.Add($name)}}\n if($view.Picker.SelectedIndex -lt 0 -and $view.Picker.Items.Count){$view.Picker.SelectedIndex=0}\n $name=[string]$view.Picker.SelectedItem\n if($view.LastCount -eq $samples.Count -and $view.LastName -eq $name){return}\n $view.LastCount=$samples.Count;$view.LastName=$name\n $selected=@($samples|Where-Object {$_.Name -eq $name})\n $view.Chart.SetSeries([double[]]@($selected|ForEach-Object {$_.Read}),[double[]]@($selected|ForEach-Object {$_.Write}),[double[]]@($selected|ForEach-Object {$_.Active}))\n if($selected.Count){\n  $last=$selected[-1]\n  $view.Summary.Text=('Disco {0} | atividade {1:N0}% | leitura {2:N2} MiB/s | gravação {3:N2} MiB/s | fila {4}' -f $name,$last.Active,$last.Read,$last.Write,$last.Queue)+[Environment]::NewLine+(GMJHealthSummary $selected)\n }\n $view.Log.Text=(@($state.Text -split '\\r?\\n'|Select-Object -Last 12)-join [Environment]::NewLine)\n $view.Log.SelectionStart=$view.Log.TextLength;$view.Log.ScrollToCaret()\n}\n"
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml','.py')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('1.0.0','1.0.1').replace('GMJ-100-','GMJ-101-')
   if n=='branding.py':s=s.replace('1<<16,0','1<<16,1<<16')
   if n=='payload/GMJ-ActionCard.cs':s+=chart
   if n=='payload/GMJ-StorageHealth.ps1':
    old="param($state,[string]$mode,[string]$file)"
    assert old in s
    s=s.replace(old,"param($state,[string]$mode,[string]$file,[string]$version)",1)
    s=s.replace("AddLine ('GMJ Recovery Pro 0.7.2 | '","AddLine ('GMJ Recovery Pro '+$version+' | '",1)
    old="     AddLine 'TB gravados:"
    assert old in s
    s=s.replace(old,'''     $errs=if($null -ne $r -and $null -ne $r.ReadErrorsUncorrected -and $null -ne $r.WriteErrorsUncorrected){[string]([decimal]$r.ReadErrorsUncorrected+[decimal]$r.WriteErrorsUncorrected)}else{'n/d'}
     $state.Rows=@($state.Rows)+@([pscustomobject]@{Model=[string]$disk.FriendlyName;Type=[string]$disk.MediaType;Size=('{0:N1} GiB' -f ($disk.Size/1GB));Health=[string]$disk.HealthStatus;Temp=(Value $r 'Temperature' ' °C');Wear=(Value $r 'Wear' '%');Errors=$errs})
'''+old,1)
    old="if($read -ge 0 -and $write -ge 0 -and $idle -ge 0){$active=[Math]::Max(0,[Math]::Min(100,100*(1-$idle/$dt)));AddLine"
    assert old in s
    s=s.replace(old,'''if($read -ge 0 -and $write -ge 0 -and $idle -ge 0){$active=[Math]::Max(0,[Math]::Min(100,100*(1-$idle/$dt)));
        $lr=Latency $a $c 'AvgDisksecPerRead';$lw=Latency $a $c 'AvgDisksecPerWrite'
        $rnum=if($lr -ne 'n/d'){[double]::Parse($lr.Replace(' ms',''),[Globalization.CultureInfo]::CurrentCulture)}else{$null}
        $wnum=if($lw -ne 'n/d'){[double]::Parse($lw.Replace(' ms',''),[Globalization.CultureInfo]::CurrentCulture)}else{$null}
        $state.Samples=@($state.Samples)+@([pscustomobject]@{Name=$name;Active=$active;Read=$read/$seconds/1MB;Write=$write/$seconds/1MB;Queue=$c.CurrentDiskQueueLength;ReadLatency=$rnum;WriteLatency=$wnum})
        AddLine''',1)
    s=s.replace(" MB/s | gravação "," MiB/s | gravação ").replace(" MB/s | fila "," MiB/s | fila ")
    old='function Start-GMJHealth('
    assert old in s
    s=s.replace(old,dashboard+'\n'+old,1)
    s=s.replace("$gmjHealthText.SetBounds(16,202,780,350)","$gmjHealthText.SetBounds(16,367,780,185)")
    s=s.replace("Text='';Status='Preparando consulta...';Cancel=$false;Failed=$false","Text='';Status='Preparando consulta...';Cancel=$false;Failed=$false;Samples=@();Rows=@()",1)
    old="$dlg.ClientSize=New-Object Drawing.Size(520,155)"
    assert old in s
    s=s.replace(old,"$dlg.ClientSize=if($mode -eq 'monitor'){New-Object Drawing.Size(880,600)}else{New-Object Drawing.Size(520,155)}",1)
    old=" $dlg.Add_FormClosing("
    assert old in s
    s=s.replace(old,''' $view=$null
 if($mode -eq 'monitor'){
  $msg.SetBounds(16,12,848,38);$bar.Visible=$false;$stop.SetBounds(755,555,108,32)
  $view=GMJNewDiskMonitor $dlg
 }
'''+old,1)
    s=s.replace(".AddArgument($mode).AddArgument($file)",".AddArgument($mode).AddArgument($file).AddArgument($script:gmjVersion.ToString())",1)
    old=";[Windows.Forms.Application]::DoEvents();Start-Sleep -Milliseconds 150}"
    assert old in s
    s=s.replace(old,";if($view){GMJRefreshDiskMonitor $view $state};[Windows.Forms.Application]::DoEvents();Start-Sleep -Milliseconds 150}",1)
    old="[void]$runner.EndInvoke($async);$gmjHealthText.Text=$state.Text;$gmjHealthStatus.Text=$state.Status"
    assert old in s
    s=s.replace(old,'''[void]$runner.EndInvoke($async)
  if($mode -eq 'scan'){GMJShowHealthRows $state.Rows}
  if($mode -eq 'monitor'){
   $state.Text += [Environment]::NewLine+'=== RESUMO POR DISCO ==='+[Environment]::NewLine
   foreach($group in @($state.Samples|Group-Object Name)){$state.Text+='Disco '+$group.Name+' | '+(GMJHealthSummary $group.Group)+[Environment]::NewLine}
   $state.Text+='Amostras de baixa carga não comprovam saúde física. Consulte o diagnóstico seguro.'+[Environment]::NewLine
   GMJRefreshDiskMonitor $view $state
   $stop.Enabled=$true;$stop.Text='Fechar'
   $stop.Add_Click({$dlg.Close()}.GetNewClosure())
   $msg.Text=$state.Status
   while($dlg.Visible){GMJRefreshDiskMonitor $view $state;[Windows.Forms.Application]::DoEvents();Start-Sleep -Milliseconds 100}
  }
  $gmjHealthText.Text=$state.Text;$gmjHealthStatus.Text=$state.Status''',1)
    s=s.replace("Monitorar por 60 s","Gráfico ao vivo (60 s)")
   if n=='payload/GMJ-Recovery.ps1':
    old="  Write-Output ('Professional shell and module cards: '+$toolButtons.Count)"
    assert old in s
    s=s.replace(old,old+'''
  if($gmjHealthGrid.Columns.Count -ne 7){throw 'Disk grid missing.'}
  if((GMJHealthSummary @()) -ne 'Sem amostras válidas.'){throw 'Empty data incorrectly assessed.'}
  $demo=@([pscustomobject]@{Active=2;Queue=0;ReadLatency=1.08;WriteLatency=$null})
  if((GMJHealthSummary $demo) -notmatch 'n/d'){throw 'Missing latency not preserved.'}
  $chartTest=New-Object GMJDiskChart
  $chartTest.Size=New-Object Drawing.Size(640,240)
  $chartTest.SetSeries([double[]]@(0.1,0.2),[double[]]@(0,0.3),[double[]]@(0,2))
  $chartBitmap=New-Object Drawing.Bitmap(640,240)
  try{$chartTest.DrawToBitmap($chartBitmap,(New-Object Drawing.Rectangle(0,0,640,240)))}finally{$chartBitmap.Dispose();$chartTest.Dispose()}
  Write-Output 'Disk table, chart drawing and missing data handling validated.'
''',1)
   b=s.encode('utf-8')
  out.writestr(n,b)
print('1.0.1: actual storage telemetry chart, model/health grid, per-disk summary, dynamic version header.')

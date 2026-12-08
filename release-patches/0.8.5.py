from pathlib import Path
import sys, zipfile
base, output=map(Path,sys.argv[1:3])
assist=r'''# Assistência restrita ao processo oficial e seus descendentes.
# Nunca clica em Avançar, aceita termos, escolhe USB ou confirma gravação.
function GMJAssistMedia($proc,[string]$target,$session){
 try {
  if(-not $session.Ready){
   Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
   $session.Ready=$true
  }
  $ids=New-Object 'System.Collections.Generic.HashSet[int]'
  [void]$ids.Add([int]$proc.Id)
  $all=@(Get-CimInstance Win32_Process -Property ProcessId,ParentProcessId -ErrorAction Stop)
  for($i=0;$i -lt 5;$i++){foreach($p in $all){if($ids.Contains([int]$p.ParentProcessId)){[void]$ids.Add([int]$p.ProcessId)}}}
  $root=[System.Windows.Automation.AutomationElement]::RootElement
  $scope=[System.Windows.Automation.TreeScope]::Children
  $cond=[System.Windows.Automation.Condition]::TrueCondition
  foreach($window in $root.FindAll($scope,$cond)){
   if(-not $ids.Contains([int]$window.Current.ProcessId)){continue}
   if($window.Current.Name -notmatch '(?i)Windows|Salvar como|Save As|Save ISO|Salvar arquivo'){continue}
   $children=$window.FindAll([System.Windows.Automation.TreeScope]::Descendants,$cond)
   foreach($el in $children){
    try{
     if(-not $el.Current.IsEnabled -or $el.Current.IsOffscreen){continue}
     if(-not $session.Iso -and $el.Current.ControlType -eq [System.Windows.Automation.ControlType]::RadioButton -and $el.Current.Name.Trim() -match '^(?i:Arquivo ISO|ISO file|Fichero ISO|Archivo ISO)$'){
      $pattern=$el.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern)
      $pattern.Select()
      if($pattern.Current.IsSelected){$session.Iso=$true;$status.Text='Arquivo ISO selecionado. Confira e clique em Avançar.'}
     }
     if($session.Iso -and -not $session.Path -and $el.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit -and $el.Current.Name.Trim() -match '^(?i:Nome do arquivo:|Nome do arquivo|File name:|File name|Nombre de archivo:|Nombre de archivo)$'){
      $pattern=$el.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern)
      if(-not $pattern.Current.IsReadOnly){
       $pattern.SetValue($target)
       if($pattern.Current.Value -eq $target){$session.Path=$true;$status.Text='Destino preenchido. Confira e clique em Salvar.'}
      }
     }
    }catch{}
   }
  }
 }catch{}
}
function GMJImportOfficialIso([string]$source,[string]$dest){
 if(-not ('GmjIsoTransfer07' -as [type])){Add-Type -Path (Join-Path $PSScriptRoot 'GMJ-IsoTransfer.cs')}
 $final=Join-Path $dest ([IO.Path]::GetFileName($source))
 $progress=New-Object Windows.Forms.Form;$progress.Text='Conferindo e copiando ISO';$progress.StartPosition='CenterParent';$progress.ClientSize=New-Object Drawing.Size(560,200);$progress.FormBorderStyle='FixedDialog';$progress.ControlBox=$false;$progress.Font=$f.Font
 $message=Label $progress 'Verificando arquivo...' 18 15 520 30
 $detail=Label $progress ([IO.Path]::GetFileName($source)) 18 48 520 30
 $bar=New-Object Windows.Forms.ProgressBar;$bar.SetBounds(18,83,520,24);$bar.Style='Marquee';$progress.Controls.Add($bar)
 $cancel=New-Object Windows.Forms.Button;$cancel.Text='Cancelar cópia';$cancel.SetBounds(350,125,188,35);$progress.Controls.Add($cancel)
 $transfer=New-Object GmjIsoTransfer07
 $cancel.Add_Click({$cancel.Enabled=$false;$transfer.Cancel()}.GetNewClosure())
 $timer=New-Object Windows.Forms.Timer;$timer.Interval=250
 $timer.Add_Tick({
  $message.Text=$transfer.Stage
  if($transfer.Total -gt 0 -and $transfer.Stage -eq 'Copiando ISO'){$bar.Style='Continuous';$bar.Value=[int][Math]::Min(100,[Math]::Floor(100.0*$transfer.Received/$transfer.Total));$detail.Text=('{0:N2} de {1:N2} GB' -f ($transfer.Received/1GB),($transfer.Total/1GB))}else{$bar.Style='Marquee'}
  if($transfer.Done){$timer.Stop();$progress.DialogResult='OK';$progress.Close()}
 }.GetNewClosure())
 SetBusy $true 'Conferindo e copiando imagem oficial...'
 try{$transfer.StartImport($source,$final);$timer.Start();[void]$progress.ShowDialog($f)}finally{$timer.Stop();$timer.Dispose();$progress.Dispose();SetBusy $false 'Importação encerrada.'}
 if($transfer.Cancelled){Info 'Cópia cancelada. A ISO original foi preservada.';return}
 if($transfer.Error){throw $transfer.Error}
 if(-not $transfer.Done -or -not(Test-Path -LiteralPath $final -PathType Leaf)){throw 'Cópia não concluída.'}
 if($script:library){RefreshLibrary}
 Info ("ISO adicionada à biblioteca:"+[Environment]::NewLine+$final+[Environment]::NewLine+"SHA-256 local: "+$transfer.ResultHash)
}
'''
cs=r'''
    public void StartImport(string source, string dest) {
        Thread t = new Thread(delegate() { Import(source,dest); }); t.IsBackground=true; t.Start();
    }
    private void Import(string source,string dest) {
        string tmp=dest+"."+Guid.NewGuid().ToString("N")+".gmj-partial";
        string side=dest+".sha256", hs=tmp+".sha256";
        bool owned=false, hashOwned=false, sideMoved=false, committed=false;
        try {
            Check();
            if(!Path.GetExtension(source).Equals(".iso",StringComparison.OrdinalIgnoreCase)) throw new IOException("Selecione uma ISO.");
            if(File.Exists(dest)||File.Exists(side)) throw new IOException("A imagem já existe. Nenhum arquivo foi sobrescrito.");
            using(FileStream input=new FileStream(source,FileMode.Open,FileAccess.Read,FileShare.Read)) {
                long len=input.Length;
                if(len<1024L*1024*1024 || !LooksIso(source)) throw new IOException("Arquivo ISO incompleto ou inválido.");
                DriveInfo di=new DriveInfo(Path.GetPathRoot(dest));
                if(di.DriveFormat.Equals("FAT32",StringComparison.OrdinalIgnoreCase)&&len>=4294967296L) throw new IOException("Use exFAT ou NTFS para esta imagem.");
                if(di.AvailableFreeSpace<len) throw new IOException("Espaço insuficiente no destino.");
                Interlocked.Exchange(ref total,len); Stage="Copiando ISO";
                using(SHA256 sha=SHA256.Create()) using(FileStream output=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None,1048576)) {
                    owned=true; byte[] buf=new byte[1048576]; int n;
                    while((n=input.Read(buf,0,buf.Length))>0) { Check();output.Write(buf,0,n);sha.TransformBlock(buf,0,n,buf,0);Interlocked.Add(ref received,n); }
                    output.Flush(true);sha.TransformFinalBlock(new byte[0],0,0);
                    ResultHash=BitConverter.ToString(sha.Hash).Replace("-","").ToLowerInvariant();
                }
                if(Received!=len) throw new IOException("Cópia incompleta.");
                Stage="Conferindo SHA-256 da cópia";
                using(SHA256 sha=SHA256.Create()) using(FileStream copy=File.OpenRead(tmp)) {
                    byte[] buf=new byte[1048576];int n;while((n=copy.Read(buf,0,buf.Length))>0){Check();sha.TransformBlock(buf,0,n,buf,0);}
                    sha.TransformFinalBlock(new byte[0],0,0);
                    if(!String.Equals(BitConverter.ToString(sha.Hash).Replace("-",""),ResultHash,StringComparison.OrdinalIgnoreCase))throw new IOException("Falha de integridade da cópia.");
                }
            }
            Check();
            using(FileStream f=new FileStream(hs,FileMode.CreateNew,FileAccess.Write,FileShare.None)){hashOwned=true;byte[] b=Encoding.ASCII.GetBytes(ResultHash);f.Write(b,0,b.Length);f.Flush(true);}
            File.Move(hs,side);sideMoved=true;File.Move(tmp,dest);committed=true;Stage="Concluído";
        } catch(Exception e){if(StopRequested)Cancelled=true;else Error=e.Message;}
        finally{if(!committed){if(owned)try{File.Delete(tmp);}catch{} if(hashOwned)try{File.Delete(hs);}catch{} if(sideMoved)try{File.Delete(side);}catch{}} Done=true;}
    }
'''
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.8.4','0.8.5').replace('GMJ-084-','GMJ-085-')
   if n=='payload/GMJ-IsoTransfer.cs':
    anchor='    private void Check()'
    assert anchor in s
    s=s.replace(anchor,cs+'\n'+anchor,1)
   if n=='payload/GMJ-IsoDownload.ps1':
    anchor='function GMJOfficialMedia('
    assert anchor in s
    s=s.replace(anchor,assist+'\n'+anchor,1)
    old=' "Salve em: $target"+$nl+"Destino final: $dest"+$nl+$nl+'
    assert old in s
    s=s.replace(old,' "O GMJ tentará selecionar Arquivo ISO e preencher o destino. Confira antes de avançar ou salvar."+$nl+"Se não preencher, cole o caminho com Ctrl+V na janela Salvar como."+$nl+"Destino temporário: $target"+$nl+"Destino final: $dest"+$nl+$nl+')
    old="  $proc=Start-Process -FilePath $exe -WorkingDirectory $work -PassThru\n  try{while(-not $proc.HasExited){Start-Sleep -Milliseconds 300;[Windows.Forms.Application]::DoEvents()}}finally{$proc.Dispose()}"
    assert old in s
    s=s.replace(old,r'''  try{[Windows.Forms.Clipboard]::SetText($target)}catch{}
  $proc=Start-Process -FilePath $exe -WorkingDirectory $work -PassThru
  $session=@{Ready=$false;Iso=$false;Path=$false}
  $watch=[Diagnostics.Stopwatch]::StartNew()
  try{
   while(-not $proc.HasExited){
    if($watch.ElapsedMilliseconds -ge 2000 -and -not $session.Path){GMJAssistMedia $proc $target $session;$watch.Restart()}
    Start-Sleep -Milliseconds 300;[Windows.Forms.Application]::DoEvents()
   }
   $proc.Refresh();$exitCode=$proc.ExitCode
  }finally{$proc.Dispose()}''')
    old=" if(-not(Confirm (\"Confirme que a ferramenta terminou com sucesso e que a ISO corresponde à versão e idioma selecionados.\"+$nl+$target+$nl+\"Copiar para: \"+$dest))){return}"
    assert old in s
    s=s.replace(old," if($exitCode -ne 0 -or -not $session.Path){if(-not(Confirm (\"Confirme que a ferramenta terminou com sucesso e que a ISO corresponde à versão e idioma selecionados.\"+$nl+$target+$nl+\"Copiar para: \"+$dest))){return}}")
    # Keep explicit confirmation for a file picked outside the expected path.
    s=s.replace(" if(-not(Test-Path -LiteralPath $target -PathType Leaf)){\n  Info", " if(-not(Test-Path -LiteralPath $target -PathType Leaf)){\n  $session.Path=$false\n  Info",1)
    start=s.index(" $partial=$final+'.gmj-partial'")
    end=s.index('\n}\nfunction Show-GMJDownload',start)
    s=s[:start]+" GMJImportOfficialIso $target $dest"+s[end:]
    s=s.replace("'Ferramenta Microsoft' 20 280 195","'Microsoft (alternativa)' 20 280 195")
    s=s.replace("Consulta oficial via Fido (mesmo componente do Rufus). Se a Microsoft bloquear, utilize a alternativa manual. Nenhum disco será formatado.","Download via Fido ou ferramenta Microsoft assistida. Nenhum disco será formatado pelo GMJ.")
    # Do not offer endless retries after a direct transfer fails.
    old=' if($transfer.Error){throw $transfer.Error}'
    # only replace the direct download occurrence (last).
    pos=s.rfind(old);assert pos>=0
    s=s[:pos]+s[pos:].replace(old," if($transfer.Error){if($state.Mode -eq 'auto'){GMJOfficialMedia $state.Win $state.Language $state.Architecture $state.Dest $transfer.Error;return};throw $transfer.Error}",1)
   b=s.encode('utf-8')
  out.writestr(n,b)
print('0.8.5: assistência ISO restrita, cópia com progresso e fallback também para falha de transferência.')

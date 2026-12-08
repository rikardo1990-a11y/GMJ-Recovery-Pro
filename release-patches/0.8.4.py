from pathlib import Path
import sys, zipfile
base, output = map(Path, sys.argv[1:3])
helper = r'''function GMJOfficialMedia([string]$version,[string]$language,[string]$architecture,[string]$dest,[string]$reason=''){
 if($pe){Info 'A ferramenta da Microsoft precisa do Windows iniciado.';return}
 if(-not $dest){$dest=Folder 'Selecione a pasta de sistemas do USB.';if(-not $dest){return}}
 if(-not(Test-Path -LiteralPath $dest -PathType Container)){throw 'Pasta de destino indisponível.'}
 $page=if($version -eq '10'){'https://www.microsoft.com/pt-br/software-download/windows10'}else{'https://www.microsoft.com/pt-br/software-download/windows11'}
 $url=if($version -eq '10'){'https://go.microsoft.com/fwlink/?LinkId=2265055'}else{'https://go.microsoft.com/fwlink/?linkid=2156295'}
 $nl=[Environment]::NewLine
 $work=Join-Path $env:LOCALAPPDATA ('GMJ-Recovery\Media-'+[guid]::NewGuid().ToString('N'))
 $target=Join-Path $work ('Windows-'+$version+'-'+$language+'-'+$architecture+'.iso')
 $instructions="Baixar e abrir a ferramenta oficial Microsoft para Windows $version ?"+$nl+$nl+
 "Na ferramenta, aceite os termos somente se concordar. Escolha criar mídia para outro computador, idioma $language, arquitetura $architecture e ARQUIVO ISO."+$nl+
 "NUNCA escolha Pen drive ou Atualizar este computador."+$nl+$nl+
 "Salve em: $target"+$nl+"Destino final: $dest"+$nl+$nl+
 "A ferramenta pode precisar de vários GB livres no disco do Windows. O GMJ não formata nenhuma unidade."
 if($reason){$instructions="Consulta direta indisponível: $reason"+$nl+$nl+$instructions}
 if(-not(Confirm $instructions)){return}
 [void](New-Item -ItemType Directory -Path $work -Force)
 $exe=Join-Path $work 'MediaCreationTool.exe'
 SetBusy $true 'Baixando ferramenta oficial Microsoft...'
 try{
  try{
   GMJFetchPackage $url $exe
   $sig=Get-AuthenticodeSignature -LiteralPath $exe
   if($sig.Status -ne 'Valid' -or -not $sig.SignerCertificate -or $sig.SignerCertificate.Subject -notmatch '(?:^|,\s*)O=Microsoft Corporation(?:,|$)'){throw 'Assinatura Microsoft inválida. A ferramenta não foi executada.'}
  }catch{
   Info ('Não foi possível baixar ou validar a ferramenta oficial. '+$_.Exception.Message+$nl+'A página oficial será aberta para download manual da ferramenta.')
   OpenLink $page;return
  }
  $status.Text='Ferramenta oficial aberta. Selecione Arquivo ISO.'
  $proc=Start-Process -FilePath $exe -WorkingDirectory $work -PassThru
  try{while(-not $proc.HasExited){Start-Sleep -Milliseconds 300;[Windows.Forms.Application]::DoEvents()}}finally{$proc.Dispose()}
 }finally{SetBusy $false 'Ferramenta Microsoft encerrada. Confira a ISO.'}
 if(-not(Test-Path -LiteralPath $target -PathType Leaf)){
  Info ('Selecione a ISO somente depois que a ferramenta da Microsoft concluir a criação. Se ainda estiver em execução, cancele esta seleção e use Adicionar ISO posteriormente.')
  $pick=New-Object Windows.Forms.OpenFileDialog;$pick.Filter='Imagem ISO|*.iso';$pick.InitialDirectory=$work
  try{if($pick.ShowDialog($f) -ne 'OK'){return};$target=$pick.FileName}finally{$pick.Dispose()}
 }
 if(-not(Confirm ("Confirme que a ferramenta terminou com sucesso e que a ISO corresponde à versão e idioma selecionados."+$nl+$target+$nl+"Copiar para: "+$dest))){return}
 $name=[IO.Path]::GetFileName($target)
 if([IO.Path]::GetExtension($target) -ine '.iso' -or (Get-Item -LiteralPath $target).Length -lt 1GB){throw 'Arquivo ISO incompleto ou inesperado.'}
 $final=Join-Path $dest $name
 if((Full ([IO.Path]::GetDirectoryName($target))) -eq (Full $dest)){
  Info 'ISO já está na pasta de destino. Use a biblioteca para conferir a imagem.'
  if($script:library){RefreshLibrary};return
 }
 if((Test-Path -LiteralPath $final) -or (Test-Path -LiteralPath ($final+'.sha256'))){throw 'A ISO ou seu hash já existe no destino. Nenhum arquivo sobrescrito.'}
 $partial=$final+'.gmj-partial'
 if(Test-Path -LiteralPath $partial){throw 'Existe uma cópia parcial anterior. Nenhum arquivo foi alterado.'}
 SetBusy $true 'Copiando e conferindo a ISO...'
 try{
  [IO.File]::Copy($target,$partial,$false)
  $h=Hash $target
  if($h -ne (Hash $partial)){throw 'Falha na conferência da cópia.'}
  [IO.File]::Move($partial,$final)
  [IO.File]::WriteAllText($final+'.sha256',$h)
 }finally{if(Test-Path -LiteralPath $partial){Remove-Item -LiteralPath $partial -Force};SetBusy $false 'Cópia encerrada.'}
 if($script:library){RefreshLibrary}
 Info ("ISO copiada para: "+$final+$nl+"SHA-256 da cópia: "+$h+$nl+"A origem foi preservada. O hash local não é um hash oficial da Microsoft.")
}
'''
with zipfile.ZipFile(base) as z, zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.8.3','0.8.4').replace('GMJ-083-','GMJ-084-')
   if n=='payload/GMJ-IsoDownload.ps1':
    s=s.replace('function Show-GMJDownload {',helper+'\nfunction Show-GMJDownload {')
    old="$manual=Button $d 'Alternativa manual' 20 280 180 {}"
    assert old in s
    s=s.replace(old,"$official=Button $d 'Ferramenta Microsoft' 20 280 195 {}\n $manual=Button $d 'Colar link manual' 225 280 195 {}")
    old="$manual.Tag={$state.Mode='manual';$d.DialogResult='OK';$d.Close()}.GetNewClosure()"
    assert old in s
    s=s.replace(old,old+"\n $official.Tag={$state.Mode='official';$state.Win=@('11','10')[$winBox.SelectedIndex];$state.Language=@('pt-BR','en-US','es-ES')[$langBox.SelectedIndex];$state.Architecture=@('x64','x86')[$archBox.SelectedIndex];$d.DialogResult='OK';$d.Close()}.GetNewClosure()")
    s=s.replace(" if($state.Mode -eq 'auto'){"," if($state.Mode -eq 'official'){GMJOfficialMedia $state.Win $state.Language $state.Architecture $state.Dest;return}\n if($state.Mode -eq 'auto'){",1)
    old="catch{Info ('Fido não conseguiu obter a ISO oficial. '+$_.Exception.Message+' Se a Microsoft bloquear, tente a alternativa manual na biblioteca.');return}"
    assert old in s
    s=s.replace(old,"catch{$state.Mode='fallback';$state.Failure=$_.Exception.Message}")
    old="SetBusy $false 'Pronto.'}\n }else{"
    assert old in s
    s=s.replace(old,"SetBusy $false 'Pronto.'}\n  if($state.Mode -eq 'fallback'){GMJOfficialMedia $state.Win $state.Language $state.Architecture $state.Dest $state.Failure;return}\n }else{")
    s=s.replace('Consulta oficial via Fido (mesmo componente do Rufus). Se falhar, utilize a alternativa manual. Nenhum disco será formatado.','Consulta via Fido; se a Microsoft rejeitar, a ferramenta oficial será oferecida. Nenhum disco será formatado pelo GMJ.')
   b=s.encode('utf-8')
  out.writestr(n,b)
print('0.8.4: fallback oficial, assinatura obrigatória, escolha ISO, cópia verificada.')

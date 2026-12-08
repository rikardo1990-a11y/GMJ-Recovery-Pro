from pathlib import Path
import sys, zipfile
base, output=map(Path,sys.argv[1:3])
select=r''' $drivers=''
 # Standard ISO creation and universal USB updates never prompt for extra drivers.
 # A dedicated media build may add one explicitly selected INF.
 if($usb){
  if($script:gmjPrepDialog){$script:gmjPrepDialog.Hide()}
  try{
   if(Confirm 'Opcional: incluir UM driver oficial x64 de armazenamento ou rede? Para a mídia padrão, escolha Não.'){
    $pick=New-Object Windows.Forms.OpenFileDialog
    $pick.Title='Selecione somente o INF do driver oficial x64'
    $pick.Filter='Driver INF|*.inf'
    $pick.CheckFileExists=$true
    try{if($pick.ShowDialog($f) -eq 'OK'){$drivers=$pick.FileName;GMJValidateBootInf $drivers}}finally{$pick.Dispose()}
   }
  }finally{if($script:gmjPrepDialog){$script:gmjPrepDialog.Show($f)}}
 }
'''
validate=r'''
function GMJValidateBootInf([string]$path){
 if([IO.Path]::GetExtension($path) -ine '.inf' -or -not(Test-Path -LiteralPath $path -PathType Leaf)){throw 'Selecione um arquivo INF individual, não uma pasta.'}
 $item=Get-Item -LiteralPath $path -Force
 if($item.Name -ieq 'autorun.inf' -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $item.Length -gt 8MB){throw 'INF inválido ou redirecionado.'}
 $text=Get-Content -LiteralPath $path -Raw -ErrorAction Stop
 $version=[regex]::Match($text,'(?ims)^\s*\[Version\]\s*\r?\n(.*?)(?=^\s*\[|\z)')
 if(-not $version.Success){throw 'INF sem seção Version.'}
 if($version.Groups[1].Value -notmatch '(?im)^\s*Class\s*=\s*(?:SCSIAdapter|HDC|Net|USB|HIDClass)\s*(?:;[^\r\n]*)?$'){throw 'Classe de driver não destinada à recuperação básica.'}
 if($text -notmatch '(?i)NTamd64'){throw 'INF sem indicação de compatibilidade amd64.'}
}
'''
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.9.1','0.9.2').replace('GMJ-091-','GMJ-092-')
   if n=='payload/GMJ-Prepare.ps1':
    start=s.index(" $drivers='';if($script:gmjPrepDialog)")
    end=s.index(" $log=Join-Path $env:TEMP",start)
    s=s[:start]+select+s[end:]
    anchor='function GMJPrepareMedia('
    assert anchor in s
    s=s.replace(anchor,validate+'\n'+anchor,1)
    s=s.replace("'GMJ_USB_LETTER','GMJ_USB_ID','GMJ_USB_SERIAL','GMJ_USB_SIZE'","'GMJ_USB_LETTER','GMJ_USB_ID','GMJ_USB_SERIAL','GMJ_USB_SIZE','GMJ_DRIVER_FOLDER'")
   if n=='payload/Gerar-WinPE.ps1':
    old=' if($DriverFolder){if(-not(Test-Path -LiteralPath $DriverFolder -PathType Container)){throw \'Pasta de drivers invalida.\'};Native \'dism.exe\' @("/Image:$mount",\'/Add-Driver\',"/Driver:$DriverFolder",\'/Recurse\')}'
    assert old in s
    s=s.replace(old,''' if($DriverFolder){
  GMJValidateBootInf $DriverFolder
  Write-Host ('Driver opcional selecionado: '+$DriverFolder)
  Native 'dism.exe' @("/Image:$mount",'/Add-Driver',"/Driver:$DriverFolder")
 }else{Write-Host 'Boot padrao: nenhum driver externo sera importado.'}''')
    anchor='$mounted=$false\ntry{'
    assert anchor in s
    s=s.replace(anchor,validate+'\nif($DriverFolder){GMJValidateBootInf $DriverFolder}\n'+anchor,1)
   b=s.encode('utf-8')
  out.writestr(n,b)
print('0.9.2: sem importacao recursiva de drivers; boot universal padrao e validacao de INF individual.')

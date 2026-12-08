from pathlib import Path
import sys,zipfile
base,output=map(Path,sys.argv[1:3])
policy=r'''
# Boot ISO and desktop executable have independent release cycles.
# Never launch a WinPE rebuild from a timer, startup or desktop update.
$script:gmjBootAutoRunning=$false
function GMJBootRebuildAllowed([bool]$explicitRequest){return $explicitRequest}
function GMJBootOptions {
 if($pe){Info 'A imagem de recuperação pode ser mantida. Atualize a ISO apenas pelo Windows iniciado.';return}
 $choice=PickItem 'Imagem de recuperação | atualização opcional' @('Manter ISO existente (recomendado)','Gerar nova ISO de recuperação') {param($v)$v}
 if($choice -eq 'Gerar nova ISO de recuperação'){
  if(Confirm 'Gerar uma nova imagem WinPE agora? Pode demorar vários minutos. O EXE pode ser atualizado sem isso. A ISO anterior será preservada.'){GMJUpdateBoot}
 }
}
'''
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml','.py')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('1.0.2','1.0.3').replace('GMJ-102-','GMJ-103-')
   if n=='branding.py':s=s.replace('1<<16,2<<16','1<<16,3<<16')
   if n=='payload/GMJ-Recovery.ps1':
    start=s.index('$script:gmjBootAutoRunning=$false')
    end=s.index('# Ultimate foundation:',start)
    s=s[:start]+policy+'\n'+s[end:]
    old='$script:gmjMetricsTimer.Add_Tick({GMJMetricPulse;GMJBootAutoPulse})'
    assert old in s
    s=s.replace(old,'$script:gmjMetricsTimer.Add_Tick({GMJMetricPulse})',1)
    old="[void](Button $gmjStartTab 'Ativar / desativar boot automático' 20 495 285 {GMJToggleBootAuto})"
    assert old in s
    s=s.replace(old,"[void](Button $gmjStartTab 'Gerenciar ISO de recuperação' 20 495 285 {GMJBootOptions})",1)
    s=s.replace("$boot+=' • desatualizada'","$boot+=' • versão anterior; atualização opcional'")
    s=s.replace("Atualização automática do boot","Atualização opcional do boot")
    assert 'GMJBootAutoPulse' not in s and 'GMJToggleBootAuto' not in s
   if n=='payload/GMJ-Update.ps1':
    old='function GMJUpdateBoot([object]$Automatic=$null) {'
    assert old in s
    s=s.replace(old,old+"\n if($null -ne $Automatic){throw 'A geração da ISO exige solicitação manual. Atualizações do EXE não geram imagens de recuperação.'}",1)
   b=s.encode('utf-8')
  out.writestr(n,b)
print('1.0.3: independent EXE and ISO release cycles; legacy boot-auto preferences ignored; no timer rebuild.')

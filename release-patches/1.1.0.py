"""Integrate the PC lento desktop module into the existing USB Universal package."""
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

base, output = map(Path, sys.argv[1:3])
src = Path(__file__).resolve().parents[1] / 'src/pc-lento'
modules = ['Diagnosis', 'Windows', 'TempItem', 'Adjustments', 'Window']
files = ['Perf-' + name + '.cs' for name in modules]


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected number of matches for ' + old[:65])
    return text.replace(old, new, 1)


def integrate(text):
    marker = "[void](Button $gmjStartTab 'AutoPilot | Diagnóstico completo'"
    card = '[void](Button $gmjStartTab "PC lento' + chr(96) + 'nAnalisar e corrigir" 620 495 285 {GMJPerformance})'
    text = edit(text, marker, card + '\n' + marker)
    text = edit(text, "$primaryOrder=@('AutoPilot", "$primaryOrder=@('PC lento','AutoPilot")
    text = edit(text, "$repair=Tab 'Reparar Windows'",
                "[void](Button $diag 'PC lento | Analisar lentidão' 406 15 300 {GMJPerformance})\n$repair=Tab 'Reparar Windows'")
    text = edit(text, "'Windows lento'{'storage'}", "'Windows lento'{if($offline){'storage'}else{'performance'}}")
    text = edit(text, "'storage'{$tabs.SelectedTab=$gmjHealthTab}", "'performance'{GMJPerformance}\n  'storage'{$tabs.SelectedTab=$gmjHealthTab}")
    marker = '# Ultimate foundation:'
    text = edit(text, marker, (src/'Open-Performance.ps1').read_text(encoding='utf-8-sig')+'\n'+marker)
    marker = "  if($env:GMJ_TEST_AUTOPILOT -eq '1'){GMJAutoPilot -IntegrationTest}"
    text = edit(text, marker, marker + """
  if((GMJRouteSymptom 'Windows lento' $false) -ne 'performance' -or (GMJRouteSymptom 'Windows lento' $true) -ne 'storage'){throw 'PC lento route error'}
  if($cards[0].Text -notlike 'PC lento*'){throw 'Missing performance home card'}
  if($env:GMJ_TEST_PERFORMANCE -eq '1'){GMJPerformance -IntegrationTest}""")
    return text


with ZipFile(base) as original, ZipFile(output,'w',ZIP_DEFLATED) as dest:
    for name in original.namelist():
        data = original.read(name)
        if name.endswith(('.ps1','.c','.cs','.txt','.yml','.py')) and '/GMJ-Fido' not in name:
            text = data.decode('utf-8').replace('1.0.5','1.1.0').replace('GMJ-105-','GMJ-110-')
            if name=='branding.py':
                assert text.count('1<<16,5<<16')==2
                text = text.replace('1<<16,5<<16','(1<<16)|1,0')
            elif name=='payload/GMJ-Recovery.ps1':
                text = integrate(text)
            elif name=='payload/GMJ-Prepare.ps1':
                extra=files+['GMJ-ActionCard.cs','GMJ-Branding.cs','GMJ-Recovery.ico']
                text=edit(text,"$files=@('GMJ-Recovery-Portable.exe'", "$files=@("+','.join(map(repr,extra))+",'GMJ-Recovery-Portable.exe'")
            elif name=='payload/GMJ-ActionCard.cs':
                text=edit(text,'if(s.Contains("repar")', '''if(s=="pc lento"){
    g.DrawArc(p,3,4,18,18,150,240);Line(g,p,12,13,17,8);g.DrawEllipse(p,10.5f,11.5f,3,3);
    Line(g,p,6,19,18,19);
   }else if(s.Contains("repar")''')
            elif name in ('payload/LEIA-ME.txt','payload/LEIA-ME-PORTATIL.txt'):
                text+='\n'+(src/'Guia.md').read_text(encoding='utf-8')
            data=text.encode('utf-8')
        dest.writestr(name,data)
    for name, path in zip(modules,files):
        dest.writestr('payload/'+path,(src/(name+'.cs')).read_text(encoding='utf-8-sig').encode('utf-8-sig'))

print('1.1.0: integrated PC lento for Windows. USB and boot update policies unchanged.')

from pathlib import Path
import sys,zipfile
base,output=map(Path,sys.argv[1:3])
home=r'''
[void](Label $gmjStartTab 'Como podemos ajudar?' 20 18 900 45)
[void](Button $gmjStartTab "Verificar HD ou SSD~NL~Saúde, temperatura e lentidão" 20 60 285 {$tabs.SelectedTab=$gmjHealthTab})
[void](Button $gmjStartTab "Salvar arquivos~NL~Backup e restauração" 320 60 285 {$tabs.SelectedTab=$backup})
[void](Button $gmjStartTab "Reparar Windows~NL~Erros e arquivos do sistema" 620 60 285 {$tabs.SelectedTab=$repair})
[void](Button $gmjStartTab "Clonar HD ou SSD~NL~Imagem e migração de discos" 20 142 285 {$tabs.SelectedTab=$advanced})
[void](Button $gmjStartTab "Instalar Windows~NL~Sistemas e perfis de instalação" 320 142 285 {$tabs.SelectedTab=$lib})
[void](Button $gmjStartTab "Baixar Windows~NL~Imagens ISO oficiais" 620 142 285 {Show-GMJDownload})
[void](Button $gmjStartTab "Disco não aparece?~NL~Central de drivers" 20 198 285 {$tabs.SelectedTab=$driverTab})
[void](Button $gmjStartTab "Limpar computador~NL~Arquivos temporários e otimização" 320 198 285 {$tabs.SelectedTab=$cleanTab})
[void](Button $gmjStartTab "Preparar pendrive~NL~Windows e boot no mesmo USB" 620 198 285 {$tabs.SelectedTab=$prepare})
[void](Label $gmjStartTab 'Mais recursos' 20 245 900 42)
[void](Button $gmjStartTab "Diagnóstico geral~NL~Hardware e informações do PC" 20 300 285 {$tabs.SelectedTab=$diag})
[void](Button $gmjStartTab "Ferramentas avançadas~NL~Comandos e manutenção" 320 300 285 {$script:gmjAdvancedVisible=$true;Update-GMJNavigation;$tabs.SelectedTab=$toolsTab})
[void](Button $gmjStartTab "Atualizar aplicativo~NL~Consultar nova versão" 620 300 285 {if($pe){Info 'Atualize pelo Windows iniciado.';return};GMJCheckUpdate $false})
[void](Button $gmjStartTab "Atualizar boot~NL~Sem formatar o USB" 20 355 285 {GMJUpdateBoot})
[void](Label $gmjStartTab 'Antes de reparar, clonar ou instalar, salve os arquivos importantes.' 20 430 900 55)
'''.replace('~NL~',chr(96)+'n')
layout=r'''
$script:gmjHomeLayoutBusy=$false
function Resize-GMJHome {
 if($script:gmjHomeLayoutBusy){return}
 $script:gmjHomeLayoutBusy=$true
 $flow.SuspendLayout()
 try{
  $usable=[Math]::Max(180,$flow.ClientSize.Width-52)
  $columns=if($usable -ge 780){3}elseif($usable -ge 520){2}else{1}
  $cardWidth=[Math]::Max(168,[Math]::Floor($usable/$columns)-12)
  foreach($c in $flow.Controls){
   if($c -is [Windows.Forms.Button]){$c.Width=$cardWidth}else{$c.Width=$usable}
  }
 }finally{$flow.ResumeLayout($true);$script:gmjHomeLayoutBusy=$false}
}
$flow.Add_SizeChanged({Resize-GMJHome})
Resize-GMJHome
'''
with zipfile.ZipFile(base) as z,zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as out:
 for n in z.namelist():
  b=z.read(n)
  if n.endswith(('.ps1','.c','.cs','.txt','.yml')) and '/GMJ-Fido' not in n:
   s=b.decode('utf-8').replace('0.8.6','0.8.7').replace('GMJ-086-','GMJ-087-')
   if n=='payload/GMJ-Recovery.ps1':
    start=s.index("[void](Label $gmjStartTab 'O que você quer fazer?'")
    end=s.index('\nif($pe){',start)
    s=s[:start]+home+s[end:]
    s=s.replace("$nav.Width=210","$nav.Width=232").replace('Drawing.Size(186,34)','Drawing.Size(206,38)').replace('Drawing.Size(186,36)','Drawing.Size(206,38)')
    s=s.replace("$top.Text = 'GMJ Recovery Pro   |   '","$top.Text = 'GMJ Recovery Pro 0.8.7   |   '")
    s=s.replace("$b.FlatStyle='Flat';$b.UseVisualStyleBackColor=$false","$b.FlatStyle='Flat';$b.FlatAppearance.BorderSize=0;$b.Cursor=[Windows.Forms.Cursors]::Hand;$b.UseVisualStyleBackColor=$false")
    s=s.replace("$flow.Padding=New-Object Windows.Forms.Padding(12)","$flow.Padding=New-Object Windows.Forms.Padding(18);$flow.BackColor=[Drawing.Color]::FromArgb(245,247,251)")
    old="$control.Size=New-Object Drawing.Size(255,76);$control.FlatAppearance.BorderSize=0;$control.BackColor=[Drawing.Color]::FromArgb(40,57,80);$control.Font=New-Object Drawing.Font('Segoe UI',12,[Drawing.FontStyle]::Bold);$control.Cursor=[Windows.Forms.Cursors]::Hand"
    assert old in s
    s=s.replace(old,"$control.Size=New-Object Drawing.Size(255,88);$control.FlatAppearance.BorderSize=1;$control.FlatAppearance.BorderColor=[Drawing.Color]::FromArgb(205,218,235);$control.FlatAppearance.MouseOverBackColor=[Drawing.Color]::FromArgb(230,239,255);$control.BackColor=[Drawing.Color]::White;$control.ForeColor=[Drawing.Color]::FromArgb(21,54,105);$control.TextAlign='MiddleLeft';$control.Padding=New-Object Windows.Forms.Padding(12,4,8,4);$control.Font=New-Object Drawing.Font('Segoe UI',11,[Drawing.FontStyle]::Regular);$control.Cursor=[Windows.Forms.Cursors]::Hand")
    s=s.replace("$control.Height=72;$flow.SetFlowBreak($control,$true)","$control.Height=44;$control.Font=New-Object Drawing.Font('Segoe UI',12,[Drawing.FontStyle]::Bold);$flow.SetFlowBreak($control,$true)")
    anchor='# Navigation by task; all existing pages remain accessible.'
    assert anchor in s
    s=s.replace(anchor,layout+'\n'+anchor,1)
    s=s.replace("@{Page=$cleanTab;Name='Limpeza e otimização'},@{Page=$prepare;Name='Preparar pendrive'},@{Page=$diag;Name='Diagnóstico'},@{Page=$gmjHealthTab;Name='Saúde do HD e SSD'},@{Page=$backup;Name='Backup de arquivos'}","@{Page=$gmjHealthTab;Name='Saúde do HD e SSD'},@{Page=$backup;Name='Salvar arquivos'},@{Page=$diag;Name='Diagnóstico geral'},@{Page=$cleanTab;Name='Limpar computador'},@{Page=$prepare;Name='Preparar pendrive'}")
    s=s.replace("Name='Biblioteca de sistemas'","Name='Windows e sistemas'").replace("Name='PXE e atualizações'","Name='Atualizações e rede PXE'")
    s=s.replace("'Menos ferramentas -'","'Ocultar avançadas -'").replace("'Mais ferramentas +'","'Ferramentas avançadas +'")
    s=s.replace("$f.PerformLayout()\n $tabs.PerformLayout()","$f.PerformLayout()\n $tabs.PerformLayout()\n Resize-GMJHome")
   if n=='payload/GMJ-Advanced.ps1':
    lines=s.splitlines(keepends=True)
    for i,l in enumerate(lines):
     if "[void](Label $network 'Atualizacoes:" in l:lines[i]="[void](Label $network 'Atualização do aplicativo: consulte o canal oficial do GMJ Recovery Pro. A troca do EXE acontece ao fechar; os dados do USB são preservados.' 16 170 950 65)\n"
     if "[void](Button $network 'Consultar release GitHub'" in l:lines[i]="[void](Button $network 'Verificar atualização' 16 240 265 {if($pe){throw 'Atualize no Windows iniciado.'};GMJCheckUpdate $false})\n[void](Button $network 'Ativar / desativar automático' 295 240 290 {GMJUpdateToggle})\n"
     if "[void](Label $network 'O pacote inclui workflow" in l:lines[i]="[void](Label $network 'Para atualizar a imagem de recuperação do USB, use o botão abaixo. O aplicativo não formata a unidade nesta operação.' 16 305 950 65)\n[void](Button $network 'Atualizar boot sem formatar' 16 380 320 {GMJUpdateBoot})\n"
    s=''.join(lines)
   b=s.encode('utf-8')
  out.writestr(n,b)
print('0.8.7: início responsivo, navegação por tarefas e atualizações em uma única área.')

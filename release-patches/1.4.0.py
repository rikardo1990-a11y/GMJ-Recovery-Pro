"""GMJ Recovery Pro 1.4.0 - saude do disco estilo CrystalDiskInfo.

Escopo aprovado pelo Ricardo em 20/12/2026 (ver DESENHO.md da 1.4.0).
A aba "Saude do HD e SSD" (payload/GMJ-StorageHealth.ps1) ja lia
Get-PhysicalDisk, Get-StorageReliabilityCounter e a previsao SMART; a
1.4.0 fecha as lacunas em camadas, tudo SOMENTE LEITURA:

- Camada A: veredito por disco Bom / Atencao / Ruim / Nao confirmado, com
  regras puras (GMJDiskVerdict). "Bom" exige dado detalhado (contadores,
  SMART ou NVMe) e nenhum alerta; sem dado, o veredito e "Nao confirmado",
  nunca "Bom". PredictFailure associado ao disco pelo InstanceName
  (serial, sufixo de indice ou instancia unica) quando possivel.
- Camada B: atributos SMART brutos ATA/SATA via
  MSStorageDriver_FailurePredictData + ...FailurePredictThresholds
  (root\\wmi): 05/C5/C6/C7 em destaque para o veredito, mais 0A/09/0C/C2 e
  vida util de SSD informada pelo fabricante (E7/E9), valor atual x limiar.
- Camada C: pagina de log SMART/Health (02h) de NVMe via
  IOCTL_STORAGE_QUERY_PROPERTY (StorageDeviceProtocolSpecificProperty +
  NVMeDataTypeLogPage): aviso critico, temperatura, reserva disponivel x
  limiar, % usado, TB lidos/gravados, ciclos, horas, desligamentos
  inseguros e erros de midia. Falha na leitura = "nao disponivel", nunca
  erro fatal. (Prova em maquina NVMe real fica para a homologacao.)
- Camada D: a trava do PC lento (Perf-Diagnosis/Perf-Windows) soma, para o
  disco do Windows, Wear, erros nao corrigidos e PredictFailure quando
  expostos: qualquer um em alerta entra no Danger e bloqueia as correcoes.
  Nada do que ja existia e afrouxado; dado ausente nao vira "saudavel"
  (a associacao so acontece com um unico disco fisico / uma unica
  instancia de previsao, para nunca atribuir o sinal ao disco errado).
- Protecao Central GMJ (regra do Ricardo, 22/12/2026): o PC lento NUNCA
  altera componentes da Central GMJ / Agente CPD. Antes de qualquer
  classificacao de acao, entrada de inicializacao ou servico cujo nome
  contenha "centralgmj", "central gmj" ou "agente cpd" (sem distinguir
  maiusculas), ou cujo caminho do alvo contenha "\\centralgmj\\", e
  marcado Protected e fica fora de TODAS as correcoes (orfa, duplicada,
  atualizador, servico Automatico -> Manual), aparecendo no relatorio
  como protegido, sem acao. (Na 1.3.0, a correcao real de 22/12/2026
  removeu "CentralGMJ_CPD_Perfil_R21" como duplicada e moveu o atalho
  "Central GMJ-Agente CPD" — nao pode se repetir.)
- Pausar/Parar na janela de execucao (pedido do Ricardo, 22/12/2026):
  a janela "GMJ Recovery Pro | Execucao" (GMJLiveCommand.Run, executor
  compartilhado de robocopy, DISM, SFC e defrag) nao tinha como pausar
  nem parar e o X era ignorado durante a execucao — ele ficou preso
  numa copia longa. A 1.4.0 adiciona Pausar/Continuar de verdade
  (NtSuspendProcess/NtResumeProcess no processo filho, com o
  cronometro parado junto e a barra refletindo a pausa), Parar com
  confirmacao (encerra o processo, marca a execucao como INTERROMPIDA
  na tela e no log — nunca como concluida — e mantem o que ja foi
  copiado, sem apagar nada) e o X durante a execucao pedindo a mesma
  confirmacao de parada.
- Selecao por item no PC lento (aprovado pelo Ricardo, 22/12/2026): a
  confirmacao das correcoes traz caixinha por item na inicializacao e
  nos servicos — o conjunto seguro de hoje vem pre-marcado, o usuario
  desmarca o que quer manter e aplica so os selecionados ("Aplicar
  selecionados", "Marcar so os seguros", "Desmarcar tudo"). Item
  protegido (Central GMJ ou da lista pessoal) aparece sem caixinha.
  O botao "Nunca mexer" por item grava nome+alvo em
  GMJ-PC-Lento-Protegidos.txt, junto do EXE (mesmo padrao do
  GMJ-PC-Lento-Desfazer.txt): o item vira protegido pessoal, sem acao,
  e a lista pode ser revista/removida na tela "Itens protegidos".
  "Desfazer ajustes" vira por item: a tela lista as acoes do diario
  com caixinhas e desfaz so as selecionadas. O relatorio reflete os
  protegidos pessoais e o historico registra so o que foi aplicado.

Padrao da cadeia: ancoras exatas com guardas que FALHAM ALTO se qualquer
trecho real diferir do esperado. Nunca afrouxar uma guarda para passar.
src/pc-lento NAO e tocado (entrada congelada da cadeia).
"""
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

base, output = map(Path, sys.argv[1:3])


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected number of matches for ' + old[:65])
    return text.replace(old, new, 1)


# --------------------------------------------------------- StorageHealth
def fix_storage_health(text):
    # Camadas A-C: funcoes auxiliares dentro do worker (veredito puro,
    # associacao de instancias SMART, tabelas de atributos/limiares,
    # codigo C# do IOCTL NVMe e o parser da pagina de log).
    text = edit(text,
        """  if($n -le 0 -or $ticks -lt 0){return 'n/d'};return ('{0:N2} ms' -f (1000*$ticks/$freq/$n))
 }
 try{""",
        r"""  if($n -le 0 -or $ticks -lt 0){return 'n/d'};return ('{0:N2} ms' -f (1000*$ticks/$freq/$n))
 }
 function GMJMatchInstance($instances,[string]$serial,[string]$deviceId){
  $list=@($instances|Where-Object {$null -ne $_})
  if(-not $list.Count){return $null}
  $s=($serial+'').Trim()
  if($s.Length -ge 4){foreach($i in $list){if(([string]$i.InstanceName) -like ('*'+$s+'*')){return $i}}}
  foreach($i in $list){if(([string]$i.InstanceName) -match '_(\d+)$' -and $Matches[1] -eq ($deviceId+'')){return $i}}
  if($list.Count -eq 1){return $list[0]}
  return $null
 }
 function GMJSmartTable($bytes){
  $t=@{}
  if($null -eq $bytes){return $t}
  $b=[byte[]]$bytes
  for($o=2;$o+12 -le $b.Length;$o+=12){
   $id=[int]$b[$o];if($id -eq 0){continue}
   $raw=0.0;for($k=0;$k -lt 6;$k++){$raw+=[double]$b[$o+5+$k]*[Math]::Pow(256,$k)}
   $t[$id]=[pscustomobject]@{Cur=[int]$b[$o+3];Worst=[int]$b[$o+4];Raw=$raw}
  }
  return $t
 }
 function GMJSmartThresholds($bytes){
  $t=@{}
  if($null -eq $bytes){return $t}
  $b=[byte[]]$bytes
  for($o=2;$o+12 -le $b.Length;$o+=12){
   $id=[int]$b[$o];if($id -eq 0){continue}
   $t[$id]=[int]$b[$o+1]
  }
  return $t
 }
 function GMJDiskVerdict($sig){
  if($sig.Health -eq 'Unhealthy'){return 'Ruim'}
  if($sig.Predict -eq $true){return 'Ruim'}
  if($null -ne $sig.Wear -and [double]$sig.Wear -ge 100){return 'Ruim'}
  if($sig.SmartFail){return 'Ruim'}
  if($null -ne $sig.NvmeCrit -and (([int]$sig.NvmeCrit -band 1) -ne 0)){return 'Ruim'}
  $warn=$false
  if($sig.Health -eq 'Warning'){$warn=$true}
  if($null -ne $sig.Wear -and [double]$sig.Wear -ge 90){$warn=$true}
  if(($null -ne $sig.ReadUnc -and [double]$sig.ReadUnc -gt 0) -or ($null -ne $sig.WriteUnc -and [double]$sig.WriteUnc -gt 0)){$warn=$true}
  if($sig.SmartWarn){$warn=$true}
  if($null -ne $sig.Temp -and $null -ne $sig.TempMax -and [double]$sig.TempMax -gt 0 -and [double]$sig.Temp -ge ([double]$sig.TempMax-5)){$warn=$true}
  if($null -ne $sig.NvmeSpare -and $null -ne $sig.NvmeSpareThr -and [double]$sig.NvmeSpare -le [double]$sig.NvmeSpareThr){$warn=$true}
  if($null -ne $sig.NvmeUsed -and [double]$sig.NvmeUsed -ge 90){$warn=$true}
  if($warn){return 'Atenção'}
  if($sig.HasDetail){return 'Bom'}
  return 'Não confirmado'
 }
 $gmjNvmeCode=@'
using System;
using System.Runtime.InteropServices;
public static class GMJNvme {
 [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
 static extern IntPtr CreateFile(string name, uint access, uint share, IntPtr sec, uint disp, uint flags, IntPtr tpl);
 [DllImport("kernel32.dll", SetLastError=true)]
 static extern bool DeviceIoControl(IntPtr h, uint code, byte[] inp, int inSize, byte[] outp, int outSize, out int returned, IntPtr ovl);
 [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
 public static byte[] HealthLog(int drive){
  IntPtr h = CreateFile("\\\\.\\PhysicalDrive"+drive, 0, 3, IntPtr.Zero, 3, 0, IntPtr.Zero);
  if(h == new IntPtr(-1)) return null;
  try {
   byte[] buf = new byte[48+512];
   BitConverter.GetBytes(50).CopyTo(buf, 0);
   BitConverter.GetBytes(0).CopyTo(buf, 4);
   BitConverter.GetBytes(3).CopyTo(buf, 8);
   BitConverter.GetBytes(2).CopyTo(buf, 12);
   BitConverter.GetBytes(2).CopyTo(buf, 16);
   BitConverter.GetBytes(0).CopyTo(buf, 20);
   BitConverter.GetBytes(48).CopyTo(buf, 24);
   BitConverter.GetBytes(512).CopyTo(buf, 28);
   int returned;
   if(!DeviceIoControl(h, 0x002D1400, buf, buf.Length, buf, buf.Length, out returned, IntPtr.Zero)) return null;
   int off = BitConverter.ToInt32(buf, 24);
   if(off < 48 || off + 512 > buf.Length) off = 48;
   byte[] log = new byte[512];
   Array.Copy(buf, off, log, 0, 512);
   return log;
  } finally { CloseHandle(h); }
 }
}
'@
 function GMJNvmeParse($log){
  if($null -eq $log -or $log.Length -lt 512){return $null}
  $u128={param($o) $v=0.0;for($k=15;$k -ge 0;$k--){$v=$v*256+[double]$log[$o+$k]};$v}
  return [pscustomobject]@{
   Crit=[int]$log[0];
   TempK=[BitConverter]::ToUInt16($log,1);
   Spare=[int]$log[3];SpareThr=[int]$log[4];Used=[int]$log[5];
   ReadTB=(&$u128 32)*512000/1e12;WriteTB=(&$u128 48)*512000/1e12;
   Cycles=[BitConverter]::ToUInt64($log,80);Hours=[BitConverter]::ToUInt64($log,88);
   Unsafe=[BitConverter]::ToUInt64($log,96);MediaErr=[BitConverter]::ToUInt64($log,104)}
 }
 try{""")

    # Instancias SMART buscadas uma vez, antes do laco de discos, para a
    # associacao por disco (Camada A/B).
    text = edit(text,
        "    if(-not $physical.Count){AddLine 'Nenhum disco físico informado pelo provedor.'}",
        """    if(-not $physical.Count){AddLine 'Nenhum disco físico informado pelo provedor.'}
    $smartStatus=@();$smartData=@();$smartThr=@()
    try{$smartStatus=@(Get-CimInstance -Namespace root/wmi -ClassName MSStorageDriver_FailurePredictStatus -OperationTimeoutSec 10 -ErrorAction Stop)}catch{}
    try{$smartData=@(Get-CimInstance -Namespace root/wmi -ClassName MSStorageDriver_FailurePredictData -OperationTimeoutSec 10 -ErrorAction Stop)}catch{}
    try{$smartThr=@(Get-CimInstance -Namespace root/wmi -ClassName MSStorageDriver_FailurePredictThresholds -OperationTimeoutSec 10 -ErrorAction Stop)}catch{}""")

    # Por disco: sinais -> veredito, linhas SMART/NVMe e vida util.
    text = edit(text,
        "     $errs=if($null -ne $r -and $null -ne $r.ReadErrorsUncorrected -and $null -ne $r.WriteErrorsUncorrected)",
        r"""     $sig=[pscustomobject]@{HasDetail=($null -ne $r);Health=[string]$disk.HealthStatus;Predict=$null;Wear=$null;ReadUnc=$null;WriteUnc=$null;Temp=$null;TempMax=$null;SmartFail=$false;SmartWarn=$false;NvmeCrit=$null;NvmeSpare=$null;NvmeSpareThr=$null;NvmeUsed=$null}
     if($null -ne $r){$sig.Wear=$r.Wear;$sig.ReadUnc=$r.ReadErrorsUncorrected;$sig.WriteUnc=$r.WriteErrorsUncorrected;$sig.Temp=$r.Temperature;$sig.TempMax=$r.TemperatureMax}
     $pf=GMJMatchInstance $smartStatus $disk.SerialNumber $disk.DeviceId
     if($null -ne $pf){$sig.Predict=[bool]$pf.PredictFailure}
     $smartLines=@();$lifeSmart=$null
     $pd=GMJMatchInstance $smartData $disk.SerialNumber $disk.DeviceId
     if($null -ne $pd){
      $sig.HasDetail=$true
      $attrs=GMJSmartTable $pd.VendorSpecific
      $pt=GMJMatchInstance $smartThr $disk.SerialNumber $disk.DeviceId
      $thrs=if($null -ne $pt){GMJSmartThresholds $pt.VendorSpecific}else{@()}
      $names=@{5='Setores realocados';197='Setores pendentes';198='Setores não corrigíveis (offline)';199='Erros CRC UltraDMA (cabo/conexão)';10='Tentativas de giro';9='Horas ligadas (SMART)';12='Ciclos de energia (SMART)';194='Temperatura (SMART)';231='Vida útil SSD (fabricante)';233='Vida útil SSD (fabricante)'}
      foreach($id in @(5,197,198,199,10,9,12,194,231,233)){
       if(-not $attrs.ContainsKey($id)){continue}
       $a=$attrs[$id];$thr=if($thrs.ContainsKey($id)){$thrs[$id]}else{0}
       $thrTxt=if($thr -gt 0){[string]$thr}else{'n/d'}
       $smartLines+=('SMART '+('{0:X2}' -f $id)+' '+$names[$id]+': atual '+$a.Cur+' · pior '+$a.Worst+' · limiar '+$thrTxt+' · bruto '+('{0:N0}' -f $a.Raw))
       if($thr -gt 0 -and $a.Cur -le $thr){$sig.SmartFail=$true}
       if($id -in @(5,197,198) -and $a.Raw -gt 0){$sig.SmartWarn=$true}
       if($id -in @(231,233)){$lifeSmart=$a.Cur}
      }
     }
     $nvme=$null
     if([string]$disk.BusType -eq 'NVMe'){
      try{
       if(-not ('GMJNvme' -as [type])){Add-Type -TypeDefinition $gmjNvmeCode -Language CSharp -ErrorAction Stop}
       $nvme=GMJNvmeParse ([GMJNvme]::HealthLog([int]$disk.DeviceId))
      }catch{$nvme=$null}
      if($null -ne $nvme){$sig.HasDetail=$true;$sig.NvmeCrit=$nvme.Crit;$sig.NvmeSpare=$nvme.Spare;$sig.NvmeSpareThr=$nvme.SpareThr;$sig.NvmeUsed=$nvme.Used}
     }
     $verdict=GMJDiskVerdict $sig
     if($verdict -in @('Atenção','Ruim')){$warnings++}
     $life='n/d'
     if($null -ne $sig.Wear -and [double]$sig.Wear -ge 0 -and [double]$sig.Wear -le 100){$life=(100-[double]$sig.Wear)+'%'}
     elseif($null -ne $nvme){$life=(100-[double]$nvme.Used)+'%'}
     elseif($null -ne $lifeSmart){$life=([string]$lifeSmart+' (fabricante)')}
     $predTxt=if($sig.Predict -eq $true){' · SMART prevê falha'}else{''}
     AddLine ('Veredito: '+$verdict+$predTxt)
     foreach($sl in $smartLines){AddLine $sl}
     if($null -ne $nvme){
      $nvmeTemp=if($nvme.TempK -gt 0){([string][Math]::Round($nvme.TempK-273.15)+' °C')}else{'n/d'}
      AddLine ('NVMe: aviso crítico '+$nvme.Crit+' · temperatura '+$nvmeTemp+' · reserva disponível '+$nvme.Spare+'% (limiar '+$nvme.SpareThr+'%) · desgaste (percentage used) '+$nvme.Used+'%')
      AddLine ('NVMe: dados lidos {0:N1} TB · gravados {1:N1} TB · ciclos de energia {2} · horas ligadas {3} · desligamentos inseguros {4} · erros de mídia {5}' -f $nvme.ReadTB,$nvme.WriteTB,$nvme.Cycles,$nvme.Hours,$nvme.Unsafe,$nvme.MediaErr)
     }
     $errs=if($null -ne $r -and $null -ne $r.ReadErrorsUncorrected -and $null -ne $r.WriteErrorsUncorrected)""")

    # Linha da tabela ganha Veredito e Vida util.
    text = edit(text,
        "Health=[string]$disk.HealthStatus;Temp=(Value $r 'Temperature' ' °C');Wear=(Value $r 'Wear' '%');Errors=$errs})",
        "Health=[string]$disk.HealthStatus;Verdict=$verdict;Temp=(Value $r 'Temperature' ' °C');Wear=(Value $r 'Wear' '%');Life=$life;Errors=$errs})")

    # A secao SMART do fim reaproveita as instancias ja consultadas.
    text = edit(text,
        "$smart=@(Get-CimInstance -Namespace root/wmi -ClassName MSStorageDriver_FailurePredictStatus -OperationTimeoutSec 10 -ErrorAction Stop)",
        "$smart=@($smartStatus)")

    # Grade: novas colunas Veredito e Vida util.
    text = edit(text,
        "foreach($h in @('Modelo','Tipo','Capacidade','Saúde Windows','Temperatura','Desgaste','Erros não corrigidos')){[void]$gmjHealthGrid.Columns.Add($h,$h)}",
        "foreach($h in @('Modelo','Tipo','Capacidade','Saúde Windows','Veredito','Temperatura','Desgaste','Vida útil','Erros não corrigidos')){[void]$gmjHealthGrid.Columns.Add($h,$h)}")
    text = edit(text,
        "[void]$gmjHealthGrid.Rows.Add([object[]]@($row.Model,$row.Type,$row.Size,$row.Health,$row.Temp,$row.Wear,$row.Errors))",
        "[void]$gmjHealthGrid.Rows.Add([object[]]@($row.Model,$row.Type,$row.Size,$row.Health,$row.Verdict,$row.Temp,$row.Wear,$row.Life,$row.Errors))")
    return text


# ---------------------------------------------------------------- Diagnosis
def fix_diagnosis(text):
    # Camada D: novos sinais detalhados do disco do Windows.
    text = edit(text,
        '        internal bool BadDisk, DiskVerified, SaverAC, Pending, TempLimit;',
        '''        internal bool BadDisk, DiskVerified, SaverAC, Pending, TempLimit;
        internal bool DiskPredictFailure;
        internal double? DiskWear;
        internal long? DiskUncErrors;''')

    # Danger soma os novos sinais; nada do que existia e afrouxado.
    text = edit(text,
        '        internal bool Danger { get { return BadDisk || StorageErrors > 0; } }',
        '''        internal bool Danger { get { return BadDisk || StorageErrors > 0 || DiskPredictFailure ||
            (DiskWear.HasValue && DiskWear.Value >= 90) || (DiskUncErrors.HasValue && DiskUncErrors.Value > 0); } }''')

    # Relatorio: secao com os sinais detalhados quando algum foi exposto.
    text = edit(text,
        '            yield return "Programas por processo. E/S inclui arquivos, rede e dispositivos. RAM residente pode ser compartilhada.";',
        '''            if (DiskPredictFailure || DiskWear.HasValue || DiskUncErrors.HasValue)
            {
                yield return "DISCO DO WINDOWS — SINAIS DETALHADOS";
                if (DiskPredictFailure) yield return "SMART prevê falha no disco do Windows. Faça backup imediato.";
                if (DiskWear.HasValue) yield return "Desgaste informado (Wear): " + Num(DiskWear,"%") + (DiskWear.Value>=90 ? " — em alerta; correções bloqueadas." : "");
                if (DiskUncErrors.HasValue) yield return "Erros não corrigidos (leitura + gravação): " + DiskUncErrors.Value + (DiskUncErrors.Value>0 ? " — em alerta; correções bloqueadas." : "");
            }
            yield return "Programas por processo. E/S inclui arquivos, rede e dispositivos. RAM residente pode ser compartilhada.";''')

    # Protecao Central GMJ (regra do Ricardo): campo Protected nas duas
    # listas; Action ja nasce excluindo protegido.
    text = edit(text,
        '''        internal string Name, Command, Target, Location, Kind, Hive, KeyPath, FilePath;
        internal bool Orphan, Duplicate, Updater;
        internal bool Action { get { return Orphan || Duplicate || Updater; } }''',
        '''        internal string Name, Command, Target, Location, Kind, Hive, KeyPath, FilePath;
        internal bool Orphan, Duplicate, Updater, Protected;
        internal bool Action { get { return !Protected && (Orphan || Duplicate || Updater); } }''')
    text = edit(text,
        '''        internal int ProcessId;
        internal double? MiB;
        internal bool Candidate;''',
        '''        internal int ProcessId;
        internal double? MiB;
        internal bool Candidate, Protected;''')

    # Funcao pura da guarda + CanFixServices e a contagem respeitando
    # Protected (a correcao manual usa os mesmos CanFix*).
    text = edit(text,
        '        internal bool CanFixServices { get { return !Danger && Services.Any(x=>x.Candidate); } }',
        '''        internal bool CanFixServices { get { return !Danger && Services.Any(x=>x.Candidate && !x.Protected); } }
        // Ricardo's rule (1.4.0): the PC-lento fixer NEVER touches Central GMJ /
        // Agente CPD components. Marked before any action classification, by
        // name or by target path, for startup entries and services alike.
        internal static bool CentralProtected(string name, string target)
        {
            string n = name ?? "";
            if (n.IndexOf("centralgmj", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("central gmj", StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("agente cpd", StringComparison.OrdinalIgnoreCase) >= 0) return true;
            string t = target ?? "";
            return t.IndexOf(@"\\centralgmj\\", StringComparison.OrdinalIgnoreCase) >= 0;
        }''')
    text = edit(text,
        '                var svcCand = Services.Count(x=>x.Candidate);',
        '                var svcCand = Services.Count(x=>x.Candidate && !x.Protected);')

    # Relatorio: itens protegidos aparecem como protegidos (sem acao),
    # para ficar visivel por que permanecem.
    text = edit(text,
        '''            if (Large.Count>0)
            {
                yield return "ARQUIVOS GRANDES — SOMENTE LISTA, NUNCA EXCLUÍDOS PELO GMJ";''',
        '''            if (StartupItems.Any(x=>x.Protected))
            {
                yield return "INICIALIZAÇÃO — PROTEGIDO (CENTRAL GMJ / AGENTE CPD — SEM AÇÃO)";
                foreach(var e in StartupItems.Where(x=>x.Protected))
                    yield return e.Name + "  ·  protegido — componente da Central GMJ/Agente CPD; o PC lento nunca altera  ·  " + e.Location;
            }
            if (Services.Any(x=>x.Protected))
            {
                yield return "SERVIÇOS — PROTEGIDO (CENTRAL GMJ / AGENTE CPD — SEM AÇÃO)";
                foreach(var v in Services.Where(x=>x.Protected))
                    yield return v.Display + "  ·  protegido — componente da Central GMJ/Agente CPD; o PC lento nunca altera";
            }
            if (Large.Count>0)
            {
                yield return "ARQUIVOS GRANDES — SOMENTE LISTA, NUNCA EXCLUÍDOS PELO GMJ";''')
    return text


# ------------------------------------------------- Diagnosis (selecao)
def fix_diagnosis_selection(text):
    # Selecao por item do PC lento (aprovado pelo Ricardo, 22/12/2026):
    # campos Selected/PersonalProtected nas duas listas, a lista pessoal
    # de protegidos (GMJ-PC-Lento-Protegidos.txt, junto do EXE, no mesmo
    # padrao do GMJ-PC-Lento-Desfazer.txt) e as secoes do relatorio.
    text = edit(text,
        '''        internal bool Orphan, Duplicate, Updater, Protected;
        internal bool Action { get { return !Protected && (Orphan || Duplicate || Updater); } }''',
        '''        internal bool Orphan, Duplicate, Updater, Protected, PersonalProtected;
        internal bool Selected;
        internal bool Action { get { return !Protected && !PersonalProtected && (Orphan || Duplicate || Updater); } }''')
    text = edit(text,
        '        internal bool Candidate, Protected;',
        '''        internal bool Candidate, Protected, PersonalProtected;
        internal bool Selected;''')
    text = edit(text,
        '''    internal sealed class LargeFile
    {
        internal string Path;
        internal long Size;
    }''',
        r'''    // Personal protection list (1.4.0): items the user marked "never
    // touch" in the fix review. Plain-text file beside the EXE, one item
    // per line: name<TAB>target. Matching is exact on the pair,
    // case-insensitive. The list can be reviewed from the PC-lento window.
    internal static class PersonalProtection
    {
        static List<string[]> cache;
        internal static string FilePath { get { return Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"GMJ-PC-Lento-Protegidos.txt"); } }
        internal static List<string[]> Entries()
        {
            if(cache!=null) return cache;
            var list=new List<string[]>();
            try
            {
                if(File.Exists(FilePath))
                    foreach(var line in File.ReadAllLines(FilePath))
                    {
                        if(String.IsNullOrWhiteSpace(line) || line.StartsWith("#")) continue;
                        var parts=line.Split('\t');
                        if(parts.Length>=2) list.Add(new[]{parts[0].Trim(),parts[1].Trim()});
                        else if(parts[0].Trim().Length>0) list.Add(new[]{parts[0].Trim(),""});
                    }
            }catch { }
            cache=list; return cache;
        }
        internal static bool IsProtected(string name,string target)
        {
            string n=(name ?? "").Trim(), t=(target ?? "").Trim();
            foreach(var r in Entries())
                if(String.Equals(r[0],n,StringComparison.OrdinalIgnoreCase) &&
                   String.Equals(r[1],t,StringComparison.OrdinalIgnoreCase)) return true;
            return false;
        }
        static void Save()
        {
            try
            {
                if(Entries().Count==0) { if(File.Exists(FilePath)) File.Delete(FilePath); return; }
                var lines=new List<string> { "# GMJ Recovery Pro - itens que o PC lento nunca altera (nome e alvo separados por TAB). Apague uma linha para desproteger." };
                foreach(var r in Entries()) lines.Add(r[0]+"\t"+r[1]);
                File.WriteAllLines(FilePath,lines.ToArray());
            }catch { }
        }
        internal static bool Add(string name,string target)
        {
            string n=(name ?? "").Trim(), t=(target ?? "").Trim();
            if(n.Length==0 || IsProtected(n,t)) return false;
            Entries().Add(new[]{n,t}); Save(); return true;
        }
        internal static void Remove(string name,string target)
        {
            string n=(name ?? "").Trim(), t=(target ?? "").Trim();
            Entries().RemoveAll(r=>String.Equals(r[0],n,StringComparison.OrdinalIgnoreCase) &&
                String.Equals(r[1],t,StringComparison.OrdinalIgnoreCase));
            Save();
        }
    }

    internal sealed class LargeFile
    {
        internal string Path;
        internal long Size;
    }''')
    text = edit(text,
        '''            if (Services.Any(x=>x.Protected))
            {
                yield return "SERVIÇOS — PROTEGIDO (CENTRAL GMJ / AGENTE CPD — SEM AÇÃO)";
                foreach(var v in Services.Where(x=>x.Protected))
                    yield return v.Display + "  ·  protegido — componente da Central GMJ/Agente CPD; o PC lento nunca altera";
            }''',
        '''            if (Services.Any(x=>x.Protected))
            {
                yield return "SERVIÇOS — PROTEGIDO (CENTRAL GMJ / AGENTE CPD — SEM AÇÃO)";
                foreach(var v in Services.Where(x=>x.Protected))
                    yield return v.Display + "  ·  protegido — componente da Central GMJ/Agente CPD; o PC lento nunca altera";
            }
            if (StartupItems.Any(x=>x.PersonalProtected && !x.Protected))
            {
                yield return "INICIALIZAÇÃO — PROTEGIDO POR VOCÊ (LISTA PESSOAL — SEM AÇÃO)";
                foreach(var e in StartupItems.Where(x=>x.PersonalProtected && !x.Protected))
                    yield return e.Name + "  ·  protegido por você (GMJ-PC-Lento-Protegidos.txt)  ·  " + e.Location;
            }
            if (Services.Any(x=>x.PersonalProtected && !x.Protected))
            {
                yield return "SERVIÇOS — PROTEGIDO POR VOCÊ (LISTA PESSOAL — SEM AÇÃO)";
                foreach(var v in Services.Where(x=>x.PersonalProtected && !x.Protected))
                    yield return v.Display + "  ·  protegido por você (GMJ-PC-Lento-Protegidos.txt)";
            }''')
    return text


# ------------------------------------------------------------------ Windows
def fix_windows(text):
    # Camada D: ao fim de Storage(), le os contadores de confiabilidade e a
    # previsao SMART do disco do Windows. Associacao conservadora: so com
    # um unico disco fisico / uma unica instancia de previsao. Qualquer
    # falha de leitura mantem os sinais como estao (ausencia != saudavel).
    text = edit(text,
        '''                "((Provider[@Name='Ntfs'] or Provider[@Name='Microsoft-Windows-Ntfs']) and EventID=55))");
        }''',
        '''                "((Provider[@Name='Ntfs'] or Provider[@Name='Microsoft-Windows-Ntfs']) and EventID=55))");
            // ---- 1.4.0: detailed signals for the Windows disk (read-only).
            try
            {
                int disks=0;
                Query(@"root\\Microsoft\\Windows\\Storage","SELECT DeviceId FROM MSFT_PhysicalDisk",
                    delegate(ManagementObject d) { disks++; });
                if(disks==1)
                    Query(@"root\\Microsoft\\Windows\\Storage","SELECT Wear,ReadErrorsUncorrected,WriteErrorsUncorrected FROM MSFT_StorageReliabilityCounter",
                        delegate(ManagementObject c) {
                            try { if(c["Wear"]!=null) s.DiskWear=Convert.ToDouble(c["Wear"]); } catch { }
                            long errs=0; bool any=false;
                            try { if(c["ReadErrorsUncorrected"]!=null) { errs+=Convert.ToInt64(c["ReadErrorsUncorrected"]); any=true; } } catch { }
                            try { if(c["WriteErrorsUncorrected"]!=null) { errs+=Convert.ToInt64(c["WriteErrorsUncorrected"]); any=true; } } catch { }
                            if(any) s.DiskUncErrors=errs;
                        });
            }catch { }
            try
            {
                int inst=0; bool fail=false;
                Query(@"root\\wmi","SELECT PredictFailure FROM MSStorageDriver_FailurePredictStatus",
                    delegate(ManagementObject p) { inst++; try { if(Convert.ToBoolean(p["PredictFailure"])) fail=true; } catch { } });
                if(inst==1 && fail) s.DiskPredictFailure=true;
            }catch { }
        }''')

    # Protecao Central GMJ (regra do Ricardo): na inicializacao, a guarda
    # roda ANTES de qualquer classificacao de acao.
    text = edit(text,
        '''        internal static void ClassifyStartup(List<StartupEntry> items)
        {
            foreach(var e in items) e.Orphan = e.Target.Length>0 && !File.Exists(e.Target);''',
        '''        internal static void ClassifyStartup(List<StartupEntry> items)
        {
            // 1.4.0 protection FIRST (Ricardo's rule): Central GMJ / Agente CPD
            // entries are marked before any action classification and stay out
            // of every fix below (orphan, duplicate, updater).
            foreach(var e in items) e.Protected = Study.CentralProtected(e.Name,e.Target);
            foreach(var e in items) { if(e.Protected) continue; e.Orphan = e.Target.Length>0 && !File.Exists(e.Target); }''')
    text = edit(text,
        '''            var seen=new Dictionary<string,StartupEntry>(StringComparer.OrdinalIgnoreCase);
            foreach(var e in items)
            {
                if(e.Target.Length==0) continue;''',
        '''            var seen=new Dictionary<string,StartupEntry>(StringComparer.OrdinalIgnoreCase);
            foreach(var e in items)
            {
                if(e.Target.Length==0 || e.Protected) continue;''')
    text = edit(text,
        '            foreach(var group in items.Where(x=>x.Target.Length>0).GroupBy(x=>Path.GetFileName(x.Target),StringComparer.OrdinalIgnoreCase))',
        '            foreach(var group in items.Where(x=>x.Target.Length>0 && !x.Protected).GroupBy(x=>Path.GetFileName(x.Target),StringComparer.OrdinalIgnoreCase))')
    text = edit(text,
        '            foreach(var e in items) if(StartupUpdater(e)) e.Updater=true;',
        '            foreach(var e in items) if(!e.Protected && StartupUpdater(e)) e.Updater=true;')

    # Servicos: protegido e marcado (nome do servico, nome de exibicao ou
    # caminho do executavel) e nunca vira candidato a Automatico -> Manual.
    text = edit(text,
        '''                    item.Path=exe;
                    item.Candidate=UpdaterServices.Contains(item.Name,StringComparer.OrdinalIgnoreCase);''',
        '''                    item.Path=exe;
                    // 1.4.0 protection (Ricardo's rule): Central GMJ / Agente CPD
                    // services are never candidates for a start-mode change.
                    item.Protected=Study.CentralProtected(item.Name,exe) || Study.CentralProtected(item.Display,exe);
                    item.Candidate=!item.Protected && UpdaterServices.Contains(item.Name,StringComparer.OrdinalIgnoreCase);''')
    return text


# ---------------------------------------------------- Windows (selecao)
def fix_windows_selection(text):
    # Selecao por item: a lista pessoal marca PersonalProtected antes de
    # qualquer classificacao de acao; Selected nasce igual ao conjunto
    # seguro de hoje (Action na inicializacao, Candidate nos servicos) e
    # a tela de confirmacao pode desmarcar antes de aplicar.
    text = edit(text,
        '            foreach(var e in items) e.Protected = Study.CentralProtected(e.Name,e.Target);',
        '''            foreach(var e in items) e.Protected = Study.CentralProtected(e.Name,e.Target);
            // 1.4.0 personal protection: items the user marked "never touch"
            // (GMJ-PC-Lento-Protegidos.txt) stay out of every fix as well.
            foreach(var e in items) if(!e.Protected) e.PersonalProtected = PersonalProtection.IsProtected(e.Name,e.Target);''')
    text = edit(text,
        '''            foreach(var e in items) if(!e.Protected && StartupUpdater(e)) e.Updater=true;
        }''',
        '''            foreach(var e in items) if(!e.Protected && StartupUpdater(e)) e.Updater=true;
            // 1.4.0 per-item selection: the safe set starts checked; the
            // review dialog may uncheck items before applying.
            foreach(var e in items) e.Selected = e.Action;
        }''')
    text = edit(text,
        '''                    item.Protected=Study.CentralProtected(item.Name,exe) || Study.CentralProtected(item.Display,exe);
                    item.Candidate=!item.Protected && UpdaterServices.Contains(item.Name,StringComparer.OrdinalIgnoreCase);''',
        '''                    item.Protected=Study.CentralProtected(item.Name,exe) || Study.CentralProtected(item.Display,exe);
                    item.PersonalProtected=!item.Protected && PersonalProtection.IsProtected(item.Name,exe);
                    item.Candidate=!item.Protected && !item.PersonalProtected && UpdaterServices.Contains(item.Name,StringComparer.OrdinalIgnoreCase);
                    item.Selected=item.Candidate;''')
    return text


# --------------------------------------------------------------- Adjustments
def fix_adjustments(text):
    # Defesa extra na aplicacao: mesmo se um Candidate chegasse marcado por
    # outro caminho, servico protegido nunca tem o inicio alterado. (Na
    # inicializacao, ApplyStartup ja usa StartupEntry.Action, que exclui
    # Protected por construcao.)
    text = edit(text,
        '            foreach(var item in s.Services.Where(x=>x.Candidate))',
        '            foreach(var item in s.Services.Where(x=>x.Candidate && !x.Protected))')
    return text


# ------------------------------------------------ Adjustments (selecao)
def fix_adjustments_selection(text):
    # A aplicacao respeita a selecao por item (Selected) nas duas frentes.
    # O desfazer ganha a versao por item (JournalEntries/JournalText/
    # UndoOne/UndoSome) sem tocar no caminho "desfazer tudo" existente.
    text = edit(text,
        '            foreach(var e in s.StartupItems.Where(x=>x.Action))',
        '            foreach(var e in s.StartupItems.Where(x=>x.Action && x.Selected))')
    text = edit(text,
        '            foreach(var item in s.Services.Where(x=>x.Candidate && !x.Protected))',
        '            foreach(var item in s.Services.Where(x=>x.Candidate && !x.Protected && x.Selected))')
    text = edit(text,
        '''            lock(gate) journal.AddRange(failed);
            SaveJournal();
        }
        readonly object gate=new object();''',
        r'''            lock(gate) journal.AddRange(failed);
            SaveJournal();
        }
        // ---- 1.4.0: per-item undo. JournalEntries hands the window a
        // snapshot (the same entry objects); UndoSome undoes only the
        // chosen ones, in reverse order, and keeps failures in the journal.
        internal List<string[]> JournalEntries()
        {
            lock(gate) return journal.ToList();
        }
        internal static string JournalText(string[] r)
        {
            if(r==null || r.Length==0) return "Ajuste";
            if(r[0]=="reg" && r.Length>=4) return "Inicialização (registro): "+r[3];
            if(r[0]=="lnk" && r.Length>=3) return "Inicialização (atalho): "+Path.GetFileName(r[2]);
            if(r[0]=="svc" && r.Length>=2) return "Serviço de atualizador: "+r[1]+" (início volta ao valor anterior)";
            return "Ajuste: "+String.Join(" ",r);
        }
        bool UndoOne(string[] r,Action<string> log)
        {
            try
            {
                if(r[0]=="reg")
                {
                    var root=r[1]=="HKLM"?Registry.LocalMachine:Registry.CurrentUser;
                    using(var key=root.OpenSubKey(r[2],true) ?? root.CreateSubKey(r[2]))
                    {
                        if(key.GetValue(r[3])==null) { key.SetValue(r[3],r[4]); log(r[3]+" · entrada de inicialização restaurada."); return true; }
                        log(r[3]+" · já existe uma entrada com esse nome; restauração ignorada."); return false;
                    }
                }
                else if(r[0]=="lnk")
                {
                    if(!File.Exists(r[2]) && File.Exists(r[1])) { File.Move(r[1],r[2]); log(Path.GetFileName(r[2])+" · atalho restaurado na inicialização."); return true; }
                    log(Path.GetFileName(r[2])+" · atalho não restaurado (destino ocupado ou cópia ausente)."); return false;
                }
                else if(r[0]=="svc")
                {
                    using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\"+r[1],true))
                    {
                        int now=Convert.ToInt32(key.GetValue("Start",3));
                        if(now==3) { key.SetValue("Start",Int32.Parse(r[2]),RegistryValueKind.DWord); log(r[1]+" · tipo de início do serviço restaurado."); return true; }
                        log(r[1]+" · o tipo de início mudou depois; restauração ignorada."); return false;
                    }
                }
            }catch { log("Não foi possível desfazer um dos ajustes. Ele segue registrado para nova tentativa."); }
            return false;
        }
        internal void UndoSome(List<string[]> chosen,Action<string> log)
        {
            if(chosen==null || chosen.Count==0) return;
            List<string[]> items;
            lock(gate) { items=journal.Where(r=>chosen.Contains(r)).ToList(); journal.RemoveAll(r=>chosen.Contains(r)); }
            if(items.Count==0) { SaveJournal(); return; }
            var failed=new List<string[]>();
            for(int i=items.Count-1;i>=0;i--) if(!UndoOne(items[i],log)) failed.Add(items[i]);
            lock(gate) journal.AddRange(failed);
            SaveJournal();
        }
        readonly object gate=new object();''')
    return text


# ------------------------------------------------------------- LiveCommand
def fix_live_command(text):
    # Janela de execucao compartilhada (robocopy/DISM/SFC/defrag):
    # Pausar/Continuar suspendendo o processo filho de verdade, Parar com
    # confirmacao marcando INTERROMPIDO (tela e log), X pedindo a parada.
    text = edit(text,
        'using System.Text.RegularExpressions;',
        '''using System.Text.RegularExpressions;
using System.Runtime.InteropServices;''')
    text = edit(text,
        'public static class GMJLiveCommand {',
        '''public static class GMJLiveCommand {
    // Suspend/resume of the child process for the Pause button (1.4.0).
    [DllImport("ntdll.dll")] private static extern int NtSuspendProcess(IntPtr processHandle);
    [DllImport("ntdll.dll")] private static extern int NtResumeProcess(IntPtr processHandle);''')
    text = edit(text,
        'string logError=null; int exitCode=-1; bool finished=false; string[] tails={"",""}; bool percentKnown=false;',
        'string logError=null; int exitCode=-1; bool finished=false; string[] tails={"",""}; bool percentKnown=false; bool paused=false,stopped=false;Action requestStop=null;')
    text = edit(text,
        '            Button copy=new Button();copy.Text="Copiar saída";copy.Width=130;copy.Height=34;copy.Click+=(s,e)=>{try{if(output.TextLength>0)Clipboard.SetText(output.Text);}catch(Exception x){MessageBox.Show(form,x.Message);}};footer.Controls.Add(copy);',
        '''            Button copy=new Button();copy.Text="Copiar saída";copy.Width=130;copy.Height=34;copy.Click+=(s,e)=>{try{if(output.TextLength>0)Clipboard.SetText(output.Text);}catch(Exception x){MessageBox.Show(form,x.Message);}};footer.Controls.Add(copy);
            Button pause=new Button();pause.Text="Pausar";pause.Width=110;pause.Height=34;footer.Controls.Add(pause);
            Button stop=new Button();stop.Text="Parar";stop.Width=110;stop.Height=34;footer.Controls.Add(stop);''')
    text = edit(text,
        '            form.FormClosing+=(s,e)=>{if(!finished)e.Cancel=true;};',
        '            form.FormClosing+=(s,e)=>{if(finished)return;e.Cancel=true;if(!stopped&&requestStop!=null)requestStop();};')
    text = edit(text,
        '            Stopwatch watch=Stopwatch.StartNew();timer.Interval=150;',
        r'''            Stopwatch watch=Stopwatch.StartNew();timer.Interval=150;
            requestStop=()=>{
                if(finished||stopped)return;
                if(MessageBox.Show(form,"Parar a execução agora? O que já foi copiado ou feito permanece, nada será apagado, e a execução ficará marcada como interrompida, não como concluída.","Parar execução",MessageBoxButtons.YesNo,MessageBoxIcon.Warning)!=DialogResult.Yes)return;
                stopped=true;pause.Enabled=false;stop.Enabled=false;
                state.Text="Interrompendo • "+tool+" • "+watch.Elapsed.ToString(@"hh\:mm\:ss");
                detail.Text="Interrompendo a ferramenta. Aguardando o encerramento do processo...";
                try{if(paused){NtResumeProcess(p.Handle);paused=false;}}catch(Exception){}
                try{if(!p.HasExited)p.Kill();}catch(Exception){}
            };
            stop.Click+=(s,e)=>requestStop();
            pause.Click+=(s,e)=>{
                if(finished||stopped)return;
                bool toPause=!paused;
                try{
                    if(toPause){if(NtSuspendProcess(p.Handle)!=0)throw new InvalidOperationException("o Windows recusou a pausa.");paused=true;watch.Stop();pause.Text="Continuar";if(progress.Style==ProgressBarStyle.Marquee)progress.MarqueeAnimationSpeed=0;state.Text="Pausado • "+tool+" • "+watch.Elapsed.ToString(@"hh\:mm\:ss");detail.Text="Execução pausada: o processo está suspenso e nada avança até você continuar.";}
                    else{if(NtResumeProcess(p.Handle)!=0)throw new InvalidOperationException("o Windows recusou a retomada.");paused=false;watch.Start();pause.Text="Pausar";if(progress.Style==ProgressBarStyle.Marquee)progress.MarqueeAnimationSpeed=35;detail.Text="Execução retomada.";}
                }catch(Exception x){MessageBox.Show(form,"Não foi possível "+(toPause?"pausar":"continuar")+" a execução: "+x.Message,"Execução",MessageBoxButtons.OK,MessageBoxIcon.Warning);}
            };''')
    text = edit(text,
        r'                state.Text="Em execução • "+tool+" • "+watch.Elapsed.ToString(@"hh\:mm\:ss");',
        r'                state.Text=(stopped?"Interrompendo":paused?"Pausado":"Em execução")+" • "+tool+" • "+watch.Elapsed.ToString(@"hh\:mm\:ss");')
    text = edit(text,
        '                    timer.Stop();watch.Stop();exitCode=p.ExitCode;finished=true;bool success=tool=="robocopy"?exitCode>=0&&exitCode<8:exitCode==0||exitCode==3010;',
        '                    timer.Stop();watch.Stop();exitCode=p.ExitCode;finished=true;bool success=!stopped&&(tool=="robocopy"?exitCode>=0&&exitCode<8:exitCode==0||exitCode==3010);')
    text = edit(text,
        r'                    string final="Finalizado • código "+exitCode+" • "+watch.Elapsed.ToString(@"hh\:mm\:ss");state.Text=final;',
        r'                    string final=(stopped?"Interrompido pelo usuário":"Finalizado")+" • código "+exitCode+" • "+watch.Elapsed.ToString(@"hh\:mm\:ss");state.Text=final;')
    text = edit(text,
        '                    detail.Text=logError!=null?"Falha no registro da saída. Consulte a mensagem.":exitCode==3010?',
        '                    detail.Text=stopped?"Execução interrompida antes do fim: NÃO foi concluída. O que já foi copiado ou feito permanece no destino; nada foi apagado.":logError!=null?"Falha no registro da saída. Consulte a mensagem.":exitCode==3010?')
    text = edit(text,
        r'                    output.AppendText("\n"+final+(logError==null?"":"\nFalha no registro: "+logError));close.Enabled=true;',
        r'                    output.AppendText("\n"+final+(logError==null?"":"\nFalha no registro: "+logError));close.Enabled=true;pause.Enabled=false;stop.Enabled=false;')
    return text


# ------------------------------------------------------- Window (selecao)
def fix_window_selection(text):
    # Janela do PC lento: o botao Desfazer abre a tela por item quando ha
    # diario; a barra de links ganha "Itens protegidos" (lista pessoal).
    text = edit(text,
        '            undo.Click+=delegate{Restore(true);};',
        '            undo.Click+=delegate{if(tuning.HasPermanent)UndoReview();else Restore(true);};')
    text = edit(text,
        '''            var backup=Btn("Salvar arquivos",false);backup.Click+=delegate{Route="backup";Close();};
            links.Controls.AddRange(new Control[]{mgr,start,storage,disk,backup});''',
        '''            var backup=Btn("Salvar arquivos",false);backup.Click+=delegate{Route="backup";Close();};
            var prot=Btn("Itens protegidos",false);prot.Click+=delegate{ShowPersonalProtection();};
            links.Controls.AddRange(new Control[]{mgr,start,storage,disk,backup,prot});''')

    # Confirmacao das correcoes: tamanho maior para as listas por item.
    text = edit(text,
        'StartPosition=FormStartPosition.CenterParent,Size=new Size(625,455),MinimumSize=new Size(480,380),',
        'StartPosition=FormStartPosition.CenterParent,Size=new Size(660,560),MinimumSize=new Size(480,380),')

    # As caixinhas agregadas de inicializacao/servicos viram listas por
    # item: acionavel = caixinha (pre-marcada pelo Selected); protegido
    # (Central GMJ ou pessoal) = rotulo sem caixinha; cada acionavel tem
    # o botao "Nunca mexer", que grava o item na lista pessoal.
    text = edit(text,
        '''                var startFix=Option("Remover "+latest.StartupItems.Count(x=>x.Action)+" entrada(s) da inicialização: órfãs, duplicadas de versão antiga (mantém a mais nova) e atualizadores conhecidos. Reversível em Desfazer ajustes.",true);
                var svcFix=Option("Passar "+latest.Services.Count(x=>x.Candidate)+" serviço(s) de atualizador de Automático para Manual, sem parar o serviço agora. Reversível em Desfazer ajustes.",true);''',
        '''                var startBoxes=new List<CheckBox>();var svcBoxes=new List<CheckBox>();
                var startRows=new List<Control>();var svcRows=new List<Control>();
                if(latest.StartupItems.Any(x=>x.Action || x.Protected || x.PersonalProtected))
                {
                    var h=Caption(11,true);h.Dock=DockStyle.None;h.Size=new Size(560,26);
                    h.Text="Inicialização — marque o que será removido:";startRows.Add(h);
                    foreach(var e in latest.StartupItems)
                    {
                        if(e.Protected || e.PersonalProtected)
                        {
                            var t=Caption(9,false);t.Dock=DockStyle.None;t.Size=new Size(560,30);
                            t.Text=e.Name+"  ·  "+(e.Protected?"protegido (Central GMJ/Agente CPD)":"protegido por você")+" — sem ação";
                            startRows.Add(t);continue;
                        }
                        if(!e.Action)continue;
                        var entry=e;
                        var row=new FlowLayoutPanel { AutoSize=true,WrapContents=false,Margin=new Padding(0) };
                        var cb=Option(entry.Name+" · "+(entry.Orphan?"órfã (programa não encontrado)":entry.Duplicate?"duplicada (versão mais nova mantida)":"atualizador conhecido")+" · "+entry.Location,entry.Selected);
                        cb.MaximumSize=new Size(400,0);
                        cb.CheckedChanged+=delegate{entry.Selected=cb.Checked;};
                        var keep=Btn("Nunca mexer",false);
                        keep.Click+=delegate{
                            if(PersonalProtection.Add(entry.Name,entry.Target))
                            { entry.PersonalProtected=true;entry.Selected=false;cb.Checked=false;cb.Enabled=false;keep.Enabled=false;
                              cb.Text=entry.Name+"  ·  protegido por você — sem ação"; }
                        };
                        row.Controls.Add(cb);row.Controls.Add(keep);startRows.Add(row);startBoxes.Add(cb);
                    }
                }
                if(latest.Services.Any(x=>x.Candidate || x.Protected || x.PersonalProtected))
                {
                    var h=Caption(11,true);h.Dock=DockStyle.None;h.Size=new Size(560,26);
                    h.Text="Serviços — marque os que passam de Automático para Manual:";svcRows.Add(h);
                    foreach(var v in latest.Services)
                    {
                        if(v.Protected || v.PersonalProtected)
                        {
                            var t=Caption(9,false);t.Dock=DockStyle.None;t.Size=new Size(560,30);
                            t.Text=v.Display+"  ·  "+(v.Protected?"protegido (Central GMJ/Agente CPD)":"protegido por você")+" — sem ação";
                            svcRows.Add(t);continue;
                        }
                        if(!v.Candidate)continue;
                        var item=v;
                        var row=new FlowLayoutPanel { AutoSize=true,WrapContents=false,Margin=new Padding(0) };
                        var cb=Option(item.Display+" · atualizador (Automático para Manual, sem parar agora)",item.Selected);
                        cb.MaximumSize=new Size(400,0);
                        cb.CheckedChanged+=delegate{item.Selected=cb.Checked;};
                        var keep=Btn("Nunca mexer",false);
                        keep.Click+=delegate{
                            if(PersonalProtection.Add(item.Name,item.Path))
                            { item.PersonalProtected=true;item.Selected=false;cb.Checked=false;cb.Enabled=false;keep.Enabled=false;
                              cb.Text=item.Display+"  ·  protegido por você — sem ação"; }
                        };
                        row.Controls.Add(cb);row.Controls.Add(keep);svcRows.Add(row);svcBoxes.Add(cb);
                    }
                }''')
    text = edit(text,
        '''                if(latest.CanFixStartup) panel.Controls.Add(startFix);
                if(latest.CanFixServices) panel.Controls.Add(svcFix);''',
        '''                foreach(var c in startRows)panel.Controls.Add(c);
                foreach(var c in svcRows)panel.Controls.Add(c);''')

    # Barra da confirmacao: "Aplicar selecionados" + marcar/desmarcar.
    text = edit(text,
        '''                var bar=Bar();bar.Dock=DockStyle.Bottom;bar.Padding=new Padding(13,5,5,12);
                var ok=Btn("Aplicar e medir",true);ok.DialogResult=DialogResult.OK;
                var back=Btn("Cancelar",false);back.DialogResult=DialogResult.Cancel;d.CancelButton=back;
                bar.Controls.Add(ok);bar.Controls.Add(back);d.Controls.Add(panel);d.Controls.Add(bar);''',
        '''                var bar=Bar();bar.Dock=DockStyle.Bottom;bar.Padding=new Padding(13,5,5,12);
                var ok=Btn("Aplicar selecionados",true);ok.DialogResult=DialogResult.OK;
                var markSafe=Btn("Marcar só os seguros",false);
                markSafe.Click+=delegate{foreach(var b in startBoxes)b.Checked=true;foreach(var b in svcBoxes)b.Checked=true;};
                var unmark=Btn("Desmarcar tudo",false);
                unmark.Click+=delegate{foreach(var b in startBoxes)b.Checked=false;foreach(var b in svcBoxes)b.Checked=false;};
                var back=Btn("Cancelar",false);back.DialogResult=DialogResult.Cancel;d.CancelButton=back;
                bar.Controls.Add(ok);bar.Controls.Add(markSafe);bar.Controls.Add(unmark);bar.Controls.Add(back);d.Controls.Add(panel);d.Controls.Add(bar);''')

    # Habilitacao do Aplicar e a chamada passam a olhar as caixinhas.
    text = edit(text,
        '''                EventHandler update=delegate { ok.Enabled=(latest.Candidates.Count>0 && priority.Checked) ||
                    (latest.ChangePlan && energy.Checked) || (latest.CanClean && files.Checked) ||
                    (latest.CanFixStartup && startFix.Checked) || (latest.CanFixServices && svcFix.Checked) ||
                    (latest.Pending && reboot.Checked); };''',
        '''                EventHandler update=delegate { ok.Enabled=(latest.Candidates.Count>0 && priority.Checked) ||
                    (latest.ChangePlan && energy.Checked) || (latest.CanClean && files.Checked) ||
                    (latest.CanFixStartup && startBoxes.Any(b=>b.Checked)) || (latest.CanFixServices && svcBoxes.Any(b=>b.Checked)) ||
                    (latest.Pending && reboot.Checked); };''')
    text = edit(text,
        '                priority.CheckedChanged+=update;energy.CheckedChanged+=update;files.CheckedChanged+=update;startFix.CheckedChanged+=update;svcFix.CheckedChanged+=update;reboot.CheckedChanged+=update;update(null,EventArgs.Empty);',
        '''                priority.CheckedChanged+=update;energy.CheckedChanged+=update;files.CheckedChanged+=update;reboot.CheckedChanged+=update;
                foreach(var b in startBoxes)b.CheckedChanged+=update;foreach(var b in svcBoxes)b.CheckedChanged+=update;update(null,EventArgs.Empty);''')
    text = edit(text,
        '''                Begin(latest.Target,new Choice { Priority=latest.Candidates.Count>0 && priority.Checked,
                    Plan=latest.ChangePlan && energy.Checked,Files=latest.CanClean && files.Checked,
                    Startup=latest.CanFixStartup && startFix.Checked,Services=latest.CanFixServices && svcFix.Checked,
                    Restart=latest.Pending && reboot.Checked });''',
        '''                Begin(latest.Target,new Choice { Priority=latest.Candidates.Count>0 && priority.Checked,
                    Plan=latest.ChangePlan && energy.Checked,Files=latest.CanClean && files.Checked,
                    Startup=latest.CanFixStartup && startBoxes.Any(b=>b.Checked),Services=latest.CanFixServices && svcBoxes.Any(b=>b.Checked),
                    Restart=latest.Pending && reboot.Checked });''')

    # Telas novas: lista pessoal de protegidos e desfazer por item.
    text = edit(text,
        '''        static CheckBox Option(string text,bool selected)
        {
            return new CheckBox { AutoSize=true,MaximumSize=new Size(555,0), Text=text,Checked=selected,UseMnemonic=false,Margin=new Padding(5,9,5,9) };
        }
        void Review()''',
        '''        static CheckBox Option(string text,bool selected)
        {
            return new CheckBox { AutoSize=true,MaximumSize=new Size(555,0), Text=text,Checked=selected,UseMnemonic=false,Margin=new Padding(5,9,5,9) };
        }
        void ShowPersonalProtection()
        {
            using(var d=new Form { Text="Itens protegidos por você",Font=Font,BackColor=Color.White,ForeColor=Ink,
                    StartPosition=FormStartPosition.CenterParent,Size=new Size(600,430),MinimumSize=new Size(460,320),
                    MinimizeBox=false,MaximizeBox=false,ShowInTaskbar=false,Icon=Icon })
            {
                var list=new ListBox { Dock=DockStyle.Fill,Font=Font,BorderStyle=BorderStyle.None };
                Action refresh=delegate {
                    list.Items.Clear();
                    foreach(var r in PersonalProtection.Entries()) list.Items.Add(r[0]+"   ·   "+r[1]);
                    if(list.Items.Count==0) list.Items.Add("Nenhum item protegido por você.");
                };
                refresh();
                var bar=Bar();bar.Dock=DockStyle.Bottom;bar.Padding=new Padding(13,5,5,12);
                var remove=Btn("Remover proteção do selecionado",false);
                remove.Click+=delegate {
                    int i=list.SelectedIndex;var es=PersonalProtection.Entries();
                    if(i<0 || i>=es.Count)return;
                    PersonalProtection.Remove(es[i][0],es[i][1]);refresh();
                    status.Text="Proteção removida. O item volta a ser avaliado na próxima análise.";
                };
                var close=Btn("Fechar",true);close.Click+=delegate{d.Close();};
                bar.Controls.Add(remove);bar.Controls.Add(close);
                d.Controls.Add(list);d.Controls.Add(bar);
                d.ShowDialog(this);
            }
        }
        void UndoReview()
        {
            var entries=tuning.JournalEntries();
            if(entries.Count==0) { Restore(true); return; }
            using(var d=new Form { Text="Desfazer ajustes",Font=Font,BackColor=Color.White,ForeColor=Ink,
                    StartPosition=FormStartPosition.CenterParent,Size=new Size(625,455),MinimumSize=new Size(480,380),
                    MinimizeBox=false,MaximizeBox=false,ShowInTaskbar=false,Icon=Icon })
            {
                var panel=new FlowLayoutPanel { Dock=DockStyle.Fill,FlowDirection=FlowDirection.TopDown,WrapContents=false,
                    AutoScroll=true,Padding=new Padding(15) };
                var header=Caption(13,true);header.Text="Desfazer o quê?";header.Dock=DockStyle.None;header.Size=new Size(400,32);
                panel.Controls.Add(header);
                var boxes=new List<CheckBox>();
                foreach(var r in entries)
                {
                    var cb=Option(Adjustments.JournalText(r),true);cb.Tag=r;panel.Controls.Add(cb);boxes.Add(cb);
                }
                var note=Caption(9,false);note.Dock=DockStyle.None;note.Size=new Size(550,52);
                note.Text="Só os itens marcados serão desfeitos. O que ficar desmarcado continua registrado e pode ser desfeito depois. Ajustes temporários (prioridade e plano de energia) e uma reinicialização agendada são encerrados como em Desfazer ajustes.";
                panel.Controls.Add(note);
                var bar=Bar();bar.Dock=DockStyle.Bottom;bar.Padding=new Padding(13,5,5,12);
                var ok=Btn("Desfazer selecionados",true);ok.DialogResult=DialogResult.OK;
                var back=Btn("Cancelar",false);back.DialogResult=DialogResult.Cancel;d.CancelButton=back;
                bar.Controls.Add(ok);bar.Controls.Add(back);d.Controls.Add(panel);d.Controls.Add(bar);
                EventHandler update=delegate { ok.Enabled=boxes.Any(b=>b.Checked); };
                foreach(var b in boxes)b.CheckedChanged+=update;update(null,EventArgs.Empty);
                if(d.ShowDialog(this)!=DialogResult.OK || !ok.Enabled)return;
                var chosen=boxes.Where(b=>b.Checked).Select(b=>(string[])b.Tag).ToList();
                tuning.Restore(true,AddLog);
                tuning.UndoSome(chosen,AddLog);
                tuning.CancelRestart(AddLog);
                consumed=true;
                if(!work.IsBusy)
                    status.Text=tuning.Active?"Há ajustes temporários ativos. Confira Antes e depois.":"Ajustes desfeitos. Confira Antes e depois.";
                RefreshReport();Buttons();
            }
        }
        void Review()''')
    return text


# ------------------------------------------------------------------ LEIA-ME
def fix_leia(text):
    text = edit(text,
        'Na inicialização, o GMJ identifica entradas cujo programa não existe mais',
        '''Desde a 1.4.0, a aba Saúde do HD e SSD mostra um veredito por disco (Bom, Atenção, Ruim ou Não confirmado) no estilo do CrystalDiskInfo, com vida útil, atributos SMART detalhados e dados completos de SSD NVMe quando o controlador expõe. Sem dado detalhado, o veredito é Não confirmado — nunca Bom por ausência de informação. Os mesmos sinais (desgaste, erros não corrigidos e previsão SMART) também bloqueiam as correções do PC lento. E o PC lento nunca altera componentes da Central GMJ/Agente CPD: entradas de inicialização e serviços protegidos aparecem no relatório marcados como protegidos e ficam fora de qualquer correção.

Na inicialização, o GMJ identifica entradas cujo programa não existe mais''')
    text = edit(text,
        'E o PC lento nunca altera componentes da Central GMJ/Agente CPD: entradas de inicialização e serviços protegidos aparecem no relatório marcados como protegidos e ficam fora de qualquer correção.',
        '''E o PC lento nunca altera componentes da Central GMJ/Agente CPD: entradas de inicialização e serviços protegidos aparecem no relatório marcados como protegidos e ficam fora de qualquer correção. A confirmação das correções do PC lento traz caixinhas item a item na inicialização e nos serviços: o conjunto seguro vem marcado, você desmarca o que quer manter e aplica só os selecionados. Em qualquer item, o botão Nunca mexer grava o item na sua lista pessoal de protegidos (arquivo GMJ-PC-Lento-Protegidos.txt, junto do programa), revista pelo botão Itens protegidos da tela do PC lento. O Desfazer ajustes também é por item: você escolhe quais ajustes desfazer.''')
    return text


def fix_main_script(text):
    # A tela do PC lento ganhou o botao "Itens protegidos" (fix_window_selection),
    # entao os botoes dos paineis de fluxo da janela principal passam de 11
    # para 12; a trava do teste de integracao acompanha a nova contagem.
    # (Sem este ajuste, o CI da 1.4.0 falhou no validate com
    # 'Performance controls missing' — run #63, 22/12/2026.)
    text = edit(text,
        "if($buttons.Count -ne 11){throw 'Performance controls missing'}",
        "if($buttons.Count -ne 12){throw 'Performance controls missing'}")
    # A grade de saude do disco ganhou as colunas Veredito e Vida util
    # (fix_storage_health: 7 -> 9 colunas); a trava acompanha.
    # (Sem este ajuste, o run #64 falhou no validate com 'Disk grid missing.')
    text = edit(text,
        "if($gmjHealthGrid.Columns.Count -ne 7){throw 'Disk grid missing.'}",
        "if($gmjHealthGrid.Columns.Count -ne 9){throw 'Disk grid missing.'}")
    return text


# --------------------------------------------------------------------- main
REQUIRED = ('payload/GMJ-Recovery.ps1', 'payload/GMJ-StorageHealth.ps1', 'payload/Perf-Diagnosis.cs',
            'payload/Perf-Windows.cs', 'payload/Perf-Adjustments.cs',
            'payload/GMJ-LiveCommand.cs', 'payload/Perf-Window.cs',
            'payload/LEIA-ME.txt', 'payload/LEIA-ME-PORTATIL.txt',
            'payload/GMJ-Update.ps1', 'branding.py')
MARKERS = {'payload/GMJ-Recovery.ps1': ('$buttons.Count -ne 12', '$gmjHealthGrid.Columns.Count -ne 9'),
           'payload/GMJ-StorageHealth.ps1': ('GMJDiskVerdict',),
           'payload/Perf-Diagnosis.cs': ('DiskPredictFailure', 'CentralProtected', 'PersonalProtection', 'GMJ-PC-Lento-Protegidos'),
           'payload/Perf-Windows.cs': ('MSFT_StorageReliabilityCounter', 'CentralProtected', 'PersonalProtected'),
           'payload/Perf-Adjustments.cs': ('!x.Protected', 'UndoSome', 'JournalText'),
           'payload/Perf-Window.cs': ('Aplicar selecionados', 'Marcar só os seguros', 'UndoReview', 'ShowPersonalProtection'),
           'payload/GMJ-LiveCommand.cs': ('NtSuspendProcess', 'NtResumeProcess', 'requestStop', 'Interrompido pelo usuário'),
           'payload/LEIA-ME.txt': ('Desde a 1.4.0',),
           'payload/LEIA-ME-PORTATIL.txt': ('Desde a 1.4.0',)}

with ZipFile(base) as original:
    names = original.namelist()
    for req in REQUIRED:
        if req not in names:
            raise ValueError('Required entry missing from base package: ' + req)
    with ZipFile(output, 'w', ZIP_DEFLATED) as dest:
        for name in names:
            data = original.read(name)
            if name.endswith(('.ps1', '.c', '.cs', '.txt', '.yml', '.py')) and '/GMJ-Fido' not in name:
                text = data.decode('utf-8').replace('1.3.0', '1.4.0').replace('GMJ-130-', 'GMJ-140-')
                if name == 'branding.py':
                    # Native FileVersion 1.4.0.0, same pattern/assert as 1.3.0.
                    assert text.count('(1<<16)|3,0') == 2
                    text = text.replace('(1<<16)|3,0', '(1<<16)|4,0')
                elif name == 'payload/GMJ-Recovery.ps1':
                    text = fix_main_script(text)
                elif name == 'payload/GMJ-StorageHealth.ps1':
                    text = fix_storage_health(text)
                elif name == 'payload/Perf-Diagnosis.cs':
                    text = fix_diagnosis(text)
                    text = fix_diagnosis_selection(text)
                elif name == 'payload/Perf-Windows.cs':
                    text = fix_windows(text)
                    text = fix_windows_selection(text)
                elif name == 'payload/Perf-Adjustments.cs':
                    text = fix_adjustments(text)
                    text = fix_adjustments_selection(text)
                elif name == 'payload/GMJ-LiveCommand.cs':
                    text = fix_live_command(text)
                elif name == 'payload/Perf-Window.cs':
                    text = fix_window_selection(text)
                elif name in ('payload/LEIA-ME.txt', 'payload/LEIA-ME-PORTATIL.txt'):
                    text = fix_leia(text)
                data = text.encode('utf-8')
            dest.writestr(name, data)

# Final guards, re-reading the produced package.
with ZipFile(output) as check:
    update = check.read('payload/GMJ-Update.ps1').decode('utf-8')
    if update.count('centralgmj.pp.ua') != 3 or "$script:gmjVersion=[version]'1.4.0'" not in update:
        raise ValueError('Update channel or version guard failed in GMJ-Update.ps1')
    for name, markers in MARKERS.items():
        body = check.read(name).decode('utf-8')
        if '1.3.0' in body or any(body.count(m) < 1 for m in markers):
            raise ValueError('Marker/residue guard failed in ' + name)

print('1.4.0: disk health verdict per disk (Bom/Atencao/Ruim/Nao confirmado), '
      'raw ATA SMART attributes with vendor thresholds, NVMe SMART/Health log '
      'via IOCTL, PC-lento lock using Wear/uncorrected errors/PredictFailure, '
      'Central GMJ / Agente CPD protection in PC-lento (startup + services), '
      'pause/stop with confirmation in the execution window (robocopy et al), '
      'per-item selection in PC-lento fixes (startup + services checkboxes, '
      'personal protection list, per-item undo). '
      'Update channel unchanged (Central GMJ).')

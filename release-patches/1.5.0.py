"""GMJ Recovery Pro 1.5.0 - backup opcional, correcoes e o lote aprovado.

Autorizado pelo Ricardo em 22/12/2026 ("PODE FAZER TUDO" as 11:49).
Escopo completo em ../ESCOPO.md. Esta parte 1 cobre:

- Grade da Saude do disco vazia (item 4s do GOAL.md): a 1.4.0 quebrou na
  maquina do Ricardo - o bloco do veredito converteu um valor de contador
  que veio como texto ("%", Seagate via USB) e a excecao abortou a
  varredura inteira antes de qualquer disco entrar na grade. Correcao:
  leitura numerica segura (GMJSafeNum: extrai o numero; sem numero =
  "nao informado", nunca quebra), isolamento por disco (erro num disco
  anota o motivo na secao dele e a varredura continua), linha da grade
  registrada disco a disco (com linha de reserva "Nao confirmado") e
  reserva via Win32_DiskDrive se o provedor Storage nao informar discos.
- Backup opcional (item 4t, regra do Ricardo de 22/12/2026 as 11:43):
  caem as travas que exigiam backup; ficam o aviso forte e o registro.
  Neste arquivo: "Reparar erros logicos" nao lanca mais erro por estado
  nao saudavel (vira confirmacao forte), a confirmacao nao exige mais
  "backup verificado", o teste de leitura e a verificacao de arquivos
  perdem a exigencia no texto, e o rotulo da aba e reescrito. O limite
  tecnico do Windows em uso/particao de sistema FICA (nao e trava de
  backup), so muda o texto.
"""

import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

base, output = map(Path, sys.argv[1:3])


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected number of matches for ' + old[:65])
    return text.replace(old, new, 1)


# --------------------------------------------------------- StorageHealth
def fix_storage_health(text):
    # Leitura numerica segura, usada em todos os valores de contador.
    text = edit(text,
        " function GMJDiskVerdict($sig){",
        r""" function GMJSafeNum($v){
  if($null -eq $v){return $null}
  if($v -is [byte] -or $v -is [int16] -or $v -is [int] -or $v -is [long] -or $v -is [uint32] -or $v -is [uint64] -or $v -is [double] -or $v -is [decimal] -or $v -is [single]){return [double]$v}
  $s=([string]$v).Trim()
  if($s -match '-?\d+([.,]\d+)?'){$n=0.0;if([double]::TryParse($Matches[0].Replace(',','.'),[Globalization.NumberStyles]::Float,[Globalization.CultureInfo]::InvariantCulture,[ref]$n)){return $n}}
  return $null
 }
 function GMJDiskVerdict($sig){""")

    # Verificacoes antigas dentro do bloco do contador: usam os valores
    # saneados em vez de converter o valor bruto do provedor.
    text = edit(text,
        "      if([string]$disk.MediaType -eq 'SSD' -and $null -ne $r.Wear -and [double]$r.Wear -ge 0 -and [double]$r.Wear -le 100){AddLine ('Vida útil estimada pelo desgaste informado: '+(100-[double]$r.Wear)+'% (não é garantia de saúde).')}\n      if(($null -ne $r.Wear -and [double]$r.Wear -ge 90) -or ($null -ne $r.ReadErrorsUncorrected -and [double]$r.ReadErrorsUncorrected -gt 0) -or ($null -ne $r.WriteErrorsUncorrected -and [double]$r.WriteErrorsUncorrected -gt 0)){$warnings++;AddLine 'ATENÇÃO: desgaste elevado ou erros não corrigidos. Faça backup e investigue.'}",
        """      $wearN=GMJSafeNum $r.Wear;$readN=GMJSafeNum $r.ReadErrorsUncorrected;$writeN=GMJSafeNum $r.WriteErrorsUncorrected
      if([string]$disk.MediaType -eq 'SSD' -and $null -ne $wearN -and $wearN -ge 0 -and $wearN -le 100){AddLine ('Vida útil estimada pelo desgaste informado: '+(100-$wearN)+'% (não é garantia de saúde).')}
      if(($null -ne $wearN -and $wearN -ge 90) -or ($null -ne $readN -and $readN -gt 0) -or ($null -ne $writeN -and $writeN -gt 0)){$warnings++;AddLine 'ATENÇÃO: desgaste elevado ou erros não corrigidos. Faça backup e investigue.'}""")

    # Sinais do veredito saneados na origem.
    text = edit(text,
        "     if($null -ne $r){$sig.Wear=$r.Wear;$sig.ReadUnc=$r.ReadErrorsUncorrected;$sig.WriteUnc=$r.WriteErrorsUncorrected;$sig.Temp=$r.Temperature;$sig.TempMax=$r.TemperatureMax}",
        "     if($null -ne $r){$sig.Wear=GMJSafeNum $r.Wear;$sig.ReadUnc=GMJSafeNum $r.ReadErrorsUncorrected;$sig.WriteUnc=GMJSafeNum $r.WriteErrorsUncorrected;$sig.Temp=GMJSafeNum $r.Temperature;$sig.TempMax=GMJSafeNum $r.TemperatureMax}")

    # Isolamento por disco: abre o try da volta e zera o estado da volta.
    text = edit(text,
        "    foreach($disk in $physical){\n     if($state.Cancel){return}",
        """    foreach($disk in $physical){
     if($state.Cancel){return}
     $rowAdded=$false;$wearN=$null;$readN=$null;$writeN=$null
     try{""")

    # Linha da grade registrada nesta volta.
    text = edit(text,
        "     $state.Rows=@($state.Rows)+@([pscustomobject]@{Model=[string]$disk.FriendlyName;Type=[string]$disk.MediaType;Size=('{0:N1} GiB' -f ($disk.Size/1GB));Health=[string]$disk.HealthStatus;Verdict=$verdict;Temp=(Value $r 'Temperature' ' °C');Wear=(Value $r 'Wear' '%');Life=$life;Errors=$errs})",
        """     $state.Rows=@($state.Rows)+@([pscustomobject]@{Model=[string]$disk.FriendlyName;Type=[string]$disk.MediaType;Size=('{0:N1} GiB' -f ($disk.Size/1GB));Health=[string]$disk.HealthStatus;Verdict=$verdict;Temp=(Value $r 'Temperature' ' °C');Wear=(Value $r 'Wear' '%');Life=$life;Errors=$errs})
     $rowAdded=$true""")

    # Total de erros nao corrigidos com os valores saneados.
    text = edit(text,
        "     $errs=if($null -ne $r -and $null -ne $r.ReadErrorsUncorrected -and $null -ne $r.WriteErrorsUncorrected){[string]([decimal]$r.ReadErrorsUncorrected+[decimal]$r.WriteErrorsUncorrected)}else{'n/d'}",
        "     $errs=if($null -ne $readN -and $null -ne $writeN){[string]($readN+$writeN)}else{'n/d'}")

    # Fecha o try da volta: erro num disco anota o motivo, garante a
    # linha de reserva dele e a varredura continua nos demais.
    text = edit(text,
        "     AddLine 'TB gravados: não fornecidos por este provedor padrão. Zeros podem representar dados não implementados pelo controlador.'\n    }\n   }catch{AddLine ('Consulta Storage indisponível: '+$_.Exception.Message)}",
        """     AddLine 'TB gravados: não fornecidos por este provedor padrão. Zeros podem representar dados não implementados pelo controlador.'
    }catch{AddLine ('Falha ao processar este disco: '+$_.Exception.Message);if(-not $rowAdded){$state.Rows=@($state.Rows)+@([pscustomobject]@{Model=[string]$disk.FriendlyName;Type=[string]$disk.MediaType;Size=('{0:N1} GiB' -f ($disk.Size/1GB));Health=[string]$disk.HealthStatus;Verdict='Não confirmado';Temp='n/d';Wear='n/d';Life='n/d';Errors='n/d'})}}
    }
   }catch{AddLine ('Consulta Storage indisponível: '+$_.Exception.Message)}""")

    # Reserva: provedor Storage sem discos -> Win32_DiskDrive preenche a
    # grade com veredito "Nao confirmado" (sem contadores de saude).
    text = edit(text,
        "    if(-not $physical.Count){AddLine 'Nenhum disco físico informado pelo provedor.'}",
        """    if(-not $physical.Count){AddLine 'Nenhum disco físico informado pelo provedor.'
     try{$cimDisks=@(Get-CimInstance -ClassName Win32_DiskDrive -OperationTimeoutSec 15 -ErrorAction Stop);foreach($cd in $cimDisks){AddLine '';AddLine ('=== '+$cd.Model+' (via Win32_DiskDrive) ===');AddLine ('Tipo: '+$cd.MediaType+' | Interface: '+$cd.InterfaceType+' | Capacidade: '+('{0:N1} GiB' -f ($cd.Size/1GB)));$state.Rows=@($state.Rows)+@([pscustomobject]@{Model=[string]$cd.Model;Type=[string]$cd.MediaType;Size=('{0:N1} GiB' -f ($cd.Size/1GB));Health='n/d';Verdict='Não confirmado';Temp='n/d';Wear='n/d';Life='n/d';Errors='n/d'})};if($cimDisks.Count){AddLine '';AddLine 'Provedor Storage indisponível: grade preenchida pela via de reserva (Win32_DiskDrive), sem contadores de saúde.'}}catch{AddLine ('Via de reserva indisponível: '+$_.Exception.Message)}}""")

    # --- Backup opcional neste arquivo (item 4t) ---
    # Teste de leitura: sai a exigencia do texto de confirmacao.
    text = edit(text,
        "{if(-not(Confirm 'Use somente após fazer backup. Este teste lê até 256 MiB de um arquivo existente, sem gravar no disco. Não utilize se o disco estiver falhando. Continuar?')){return};",
        "{if(-not(Confirm 'Este teste lê até 256 MiB de um arquivo existente, sem gravar no disco. Não utilize se o disco estiver falhando. Continuar?')){return};")

    # Verificacao de arquivos: backup vira recomendacao, nao exigencia.
    text = edit(text,
        "  if(-not(Confirm \"Verificar $target sem parâmetros de reparo? Faça backup antes se houver travamentos, desconexões ou suspeita de falha física.\")){return}",
        "  if(-not(Confirm \"Verificar $target sem parâmetros de reparo? Se houver travamentos, desconexões ou suspeita de falha física, o recomendado é fazer backup antes — mas a decisão é sua.\")){return}")

    # Limite tecnico do Windows em uso FICA; so muda o texto.
    text = edit(text,
        "  if($target -ieq $env:SystemDrive -or $part.IsBoot -or $part.IsSystem){throw 'Reparo do Windows em uso ou partição de sistema bloqueado. Use o ambiente de recuperação após o backup.'}",
        "  if($target -ieq $env:SystemDrive -or $part.IsBoot -or $part.IsSystem){throw 'Reparo do Windows em uso ou partição de sistema bloqueado. Use o ambiente de recuperação (boot).'}")

    # Estado nao saudavel: throw vira confirmacao forte (aviso, nao trava).
    text = edit(text,
        "  if([string]$disk.HealthStatus -ne 'Healthy' -or [string]$vol.HealthStatus -ne 'Healthy'){throw 'Estado não saudável ou desconhecido. Priorize o backup e a avaliação do hardware.'}",
        "  if([string]$disk.HealthStatus -ne 'Healthy' -or [string]$vol.HealthStatus -ne 'Healthy'){if(-not(Confirm \"ATENÇÃO: o estado de saúde deste disco/volume não é Healthy. O recomendado é NÃO reparar agora: faça backup e avalie o hardware. Reparar mesmo assim, por sua conta e risco?\")){return}}")

    # Confirmacao do reparo: nao exige mais "backup verificado".
    text = edit(text,
        "  if(-not(Confirm \"Reparar logicamente $target no disco $($disk.Number) - $($disk.FriendlyName)? O reparo pode alterar metadados e arquivos corrompidos. Confirme que possui backup verificado em outro disco, fechou os arquivos abertos e NÃO suspeita de defeito físico. Não prossiga em SSD/HD com travamentos ou falhas de leitura.\")){return}",
        "  if(-not(Confirm \"Reparar logicamente $target no disco $($disk.Number) - $($disk.FriendlyName)? O reparo pode alterar metadados e arquivos corrompidos. O recomendado é ter backup em outro disco (opcional, decisão sua). Confirme que fechou os arquivos abertos e NÃO suspeita de defeito físico. Não prossiga em SSD/HD com travamentos ou falhas de leitura.\")){return}")

    # Rotulo da aba reescrito.
    text = edit(text,
        "[void](Label $gmjHealthTab 'Reparo lógico somente após backup. Não execute em um disco com suspeita de defeito físico. O Windows em uso não será reparado por este botão.' 16 665 780 65)",
        "[void](Label $gmjHealthTab 'Reparo lógico altera metadados do volume: backup é recomendado, mas opcional (decisão do usuário). Não execute em um disco com suspeita de defeito físico. O Windows em uso não será reparado por este botão.' 16 665 780 65)")
    return text


# ---------------------------------------------------------- Perf (C#)
def fix_perf_diagnosis(text):
    # Danger deixa de zerar os planos de correcao (item 4t): vira aviso.
    text = edit(text,
        "        internal bool ChangePlan { get { return !Danger && CpuHigh && SaverAC; } }",
        "        internal bool ChangePlan { get { return CpuHigh && SaverAC; } }")
    text = edit(text,
        "        internal bool CanFixStartup { get { return !Danger && StartupItems.Any(x=>x.Action); } }",
        "        internal bool CanFixStartup { get { return StartupItems.Any(x=>x.Action); } }")
    text = edit(text,
        "        internal bool CanFixServices { get { return !Danger && Services.Any(x=>x.Candidate && !x.Protected); } }",
        "        internal bool CanFixServices { get { return Services.Any(x=>x.Candidate && !x.Protected); } }")
    text = edit(text,
        "        internal bool CanAct { get { return !Danger && (Candidates.Count > 0 || ChangePlan || CanClean || CanFixStartup || CanFixServices || Pending); } }",
        "        internal bool CanAct { get { return Candidates.Count > 0 || ChangePlan || CanClean || CanFixStartup || CanFixServices || Pending; } }")
    return text


def fix_perf_adjustments(text):
    # Na aplicacao, Danger fresco nao suspende mais: avisa e registra;
    # a troca de unidade continua suspendendo (medicao de outro disco).
    text = edit(text,
        "            if(fresh.Danger || s.Drive!=fresh.Drive) { log(\"As condições do disco mudaram. Correções suspensas.\");return; }",
        "            if(s.Drive!=fresh.Drive) { log(\"As condições do disco mudaram. Correções suspensas.\");return; }\n            if(fresh.Danger) log(\"AVISO DE ARMAZENAMENTO: o disco apresenta sinais de alerta. Correções aplicadas por decisão do usuário, sem exigência de backup (regra da 1.5.0).\");")
    return text


def fix_perf_window(text):
    # Status e aba: Danger nao bloqueia nem joga pra aba 0.
    text = edit(text,
        "                status.Text=latest.Danger?\"Correções bloqueadas. Confira o aviso de armazenamento.\":",
        "                status.Text=latest.Danger?\"Aviso de armazenamento ativo — correções liberadas. Confira o aviso antes de aplicar.\":")
    text = edit(text,
        "                if(correcting) { tabs.SelectedIndex=latest.Danger?0:2; if(latest.Danger) Restore(true); }",
        "                if(correcting) { tabs.SelectedIndex=2; }")
    return text


# ------------------------------------------------------------- Advanced
def fix_advanced(text):
    # Redimensionar: confirmacao sem exigir backup verificado.
    text = edit(text,
        " if(-not(Confirm \"Confirme que possui backup verificado em outro disco. Redimensionar $($p.DriveLetter): no disco $dn para $n MiB?\")){return}",
        " if(-not(Confirm \"Redimensionar $($p.DriveLetter): no disco $dn para $n MiB? O recomendado é ter backup em outro disco (opcional, decisão sua).\")){return}")
    # Reparo EFI manual: texto da confirmacao (a copia interna da EFI fica).
    text = edit(text,
        " if(-not(Confirm (\"Reconstruir EFI do disco $($disk.Number), Windows $($os.DriveLetter): ?`nConfirme o backup dos arquivos pessoais. Pode alterar o menu de boot.\"))){return}",
        " if(-not(Confirm (\"Reconstruir EFI do disco $($disk.Number), Windows $($os.DriveLetter): ?`nRecomendado ter backup dos arquivos pessoais (opcional, decisão sua). Pode alterar o menu de boot.\"))){return}")
    # Fluxo "Backup + instalar Windows": a captura FFU vira OPCIONAL.
    text = edit(text,
        " $a=SelectDisk 'Disco existente que sera salvo antes da instalacao';if(-not $a){return};$dir=Folder 'Outro disco fisico para backup FFU';if(-not $dir){return};DiskDistinct $a (LocalStorage $root).Disk\n if(-not(Confirm ('Salvar imagem integral antes de iniciar Setup? '+(DiskLabel $a)))){return};$p=CaptureFFU $a $dir;[void](ReadFFU $p)",
        " $p=$null;if(Confirm 'Deseja salvar uma imagem integral (FFU) de um disco existente antes de iniciar o Setup? Recomendado, mas opcional (decisão sua).'){$a=SelectDisk 'Disco existente que sera salvo antes da instalacao';if($a){$dir=Folder 'Outro disco fisico para backup FFU';if($dir){DiskDistinct $a (LocalStorage $root).Disk;$p=CaptureFFU $a $dir;[void](ReadFFU $p)}}}")
    text = edit(text,
        " if(-not(Confirm (\"Backup conferido por SHA-256: $p`nO Setup NAO fica restrito ao disco salvo. Desconecte outros discos internos quando possivel. Confira destino e backup antes de excluir ou formatar particoes. Abrir instalador?\"))){return}",
        " $bkTxt=if($p){\"Backup conferido por SHA-256: $p\"}else{'SEM backup prévio (decisão do usuário).'};if(-not(Confirm (\"$bkTxt`nO Setup NAO fica restrito ao disco salvo. Desconecte outros discos internos quando possivel. Confira o destino antes de excluir ou formatar particoes. Abrir instalador?\"))){return}")
    # Alertas de saude no fluxo de boot: throw vira confirmacao forte.
    text = edit(text,
        "\n   if(@((GMJOfflineDiskWarnings $disk).Warnings).Count){throw 'Alerta de saúde: reparo cancelado.'}",
        "\n   if(@((GMJOfflineDiskWarnings $disk).Warnings).Count){if(-not(Confirm 'ATENÇÃO: há alertas de saúde neste disco. O recomendado é NÃO reparar agora: faça backup e avalie o hardware. Reparar mesmo assim, por sua conta e risco?')){return}}")
    text = edit(text,
        "\n    if(@((GMJOfflineDiskWarnings $disk).Warnings).Count){throw 'Alerta de saúde: reparo cancelado.'}",
        "\n    if(@((GMJOfflineDiskWarnings $disk).Warnings).Count){if(-not(Confirm 'ATENÇÃO: há alertas de saúde neste disco. O recomendado é NÃO reparar agora: faça backup e avalie o hardware. Reparar mesmo assim, por sua conta e risco?')){return}}")
    # Assert de imagem: mantem o contrato (throw no cancelamento), mas
    # quem decide e o usuario, avisado.
    text = edit(text,
        " if(@((GMJOfflineDiskWarnings $now).Warnings).Count){throw 'Alerta de saúde. Faça backup antes de tentar reparar.'}",
        " if(@((GMJOfflineDiskWarnings $now).Warnings).Count){if(-not(Confirm 'ATENÇÃO: há alertas de saúde neste disco. O recomendado é fazer backup e avaliar o hardware antes. Continuar mesmo assim, por sua conta e risco?')){throw 'Operação cancelada pelo usuário após o alerta de saúde.'}}")
    # Reparo a partir de imagem: throw e confirmacao reescritos.
    text = edit(text,
        " if($health.Warnings.Count){throw ('Faça backup antes de reparar: '+($health.Warnings -join '; '))}",
        " if($health.Warnings.Count){if(-not(Confirm ('ATENÇÃO: alertas de saúde neste disco: '+($health.Warnings -join '; ')+'. O recomendado é fazer backup e avaliar o hardware antes. Reparar mesmo assim, por sua conta e risco?'))){return}}")
    text = edit(text,
        "Este assistente verifica e repara componentes do Windows, não formata nem reinstala. Confirme que já fez backup dos arquivos importantes e não há suspeita de falha física. SMART indisponível não significa disco saudável.",
        "Este assistente verifica e repara componentes do Windows, não formata nem reinstala. O recomendado é ter backup dos arquivos importantes (opcional, decisão sua) e não deve haver suspeita de falha física. SMART indisponível não significa disco saudável.")
    # Confirmacoes de texto: EFI/BCD guiado e SFC offline.
    text = edit(text,
        "'Reconstruir os arquivos EFI/BCD neste disco? Confirme que os arquivos pessoais estão salvos. O GMJ fará backup da estrutura EFI existente. Tenha a chave BitLocker, se aplicável.'",
        "'Reconstruir os arquivos EFI/BCD neste disco? Recomendado que os arquivos pessoais estejam salvos (opcional, decisão sua). O GMJ fará backup da estrutura EFI existente. Tenha a chave BitLocker, se aplicável.'")
    text = edit(text,
        "'Deseja tentar reparar arquivos do Windows com SFC offline? Somente se a verificação indicar corrupção e houver backup dos arquivos pessoais.'",
        "'Deseja tentar reparar arquivos do Windows com SFC offline? Somente se a verificação indicar corrupção. Backup dos arquivos pessoais é recomendado, mas opcional (decisão sua).'")
    return text


# ------------------------------------------- textos do script principal
def fix_main_texts(text):
    text = edit(text,
        "[void](Label $repair 'Use somente em discos saudaveis e depois de um backup. Em caso de falha fisica, priorize recuperar os dados.' 16 15 780 58)",
        "[void](Label $repair 'Recomendado usar em discos saudaveis e com backup dos dados (opcional, decisão sua). Em caso de falha fisica, priorize recuperar os dados.' 16 15 780 58)")
    text = edit(text,
        "if(-not(Confirm \"Reparar $root com $source ?`nConfirme backup e que a fonte corresponde a versao, arquitetura e edicao do Windows.\")){return}",
        "if(-not(Confirm \"Reparar $root com $source ?`nBackup é recomendado, mas opcional (decisão sua). Confirme que a fonte corresponde a versao, arquitetura e edicao do Windows.\")){return}")
    return text


def fix_drivers(text):
    text = edit(text,
        "if(-not(Confirm \"Incorporar o driver $p em $target? Confirme compatibilidade e backup.\")){return}",
        "if(-not(Confirm \"Incorporar o driver $p em $target? Confirme a compatibilidade. Backup é recomendado, mas opcional (decisão sua).\")){return}")
    return text


def fix_leia(text):
    text = edit(text,
        "Teste opcional de leitura de até 256 MiB de arquivo existente, sujeito a cache, não é benchmark físico; somente após backup e não em disco suspeito.",
        "Teste opcional de leitura de até 256 MiB de arquivo existente, sujeito a cache, não é benchmark físico; backup recomendado (opcional desde a 1.5.0) e não em disco suspeito.")
    return text


def fix_leia_portatil(text):
    text = edit(text,
        "Não execute testes intensivos em disco suspeito antes de backup.",
        "Não execute testes intensivos em disco suspeito; backup é recomendado, mas opcional desde a 1.5.0 (decisão do usuário).")
    return text


# ------------------------------------------------- Manutencao e rede
def fix_extras(text):
    # Pagina de ferramentas (GMJ-Extras.ps1): a rotina do botao vira a
    # funcao Invoke-GMJTool, ligada tambem ao duplo clique e ao Enter.
    text = edit(text,
        "[void](Label $toolsTab 'Selecione uma tarefa. Os comandos sao executados pelo aplicativo, com resultado e log. Alteracoes exigem confirmacao.' 16 12 850 48)",
        "[void](Label $toolsTab 'Selecione uma tarefa e execute com duplo clique, Enter ou o botao Executar selecionado. Os comandos sao executados pelo aplicativo, com resultado e log. Alteracoes exigem confirmacao.' 16 12 850 48)")
    text = edit(text,
        "[void](Button $toolsTab 'Executar selecionado' 16 450 210 {",
        "function Invoke-GMJTool {")
    text = edit(text,
        "})\n[void](Button $toolsTab 'Copiar resultado' 235 450 155 {if($toolOutput.Text){[Windows.Forms.Clipboard]::SetText($toolOutput.Text)}})",
        "}\n[void](Button $toolsTab 'Executar selecionado' 16 450 210 {Invoke-GMJTool})\n$toolList.Add_DoubleClick({Invoke-GMJTool})\n$toolList.Add_KeyDown({param($s,$e) if($e.KeyCode -eq 'Enter'){Invoke-GMJTool;$e.SuppressKeyPress=$true}})\n[void](Button $toolsTab 'Copiar resultado' 235 450 155 {if($toolOutput.Text){[Windows.Forms.Clipboard]::SetText($toolOutput.Text)}})")
    # Lista e resultado sem ancora de base: nao crescem mais por cima da
    # fileira de botoes (o "azulzinho" era o fim do botao Copiar
    # resultado, coberto pelos dois controles).
    text = edit(text,
        "$toolList.SetBounds(16,65,350,370);$toolList.Anchor='Top,Bottom,Left'",
        "$toolList.SetBounds(16,65,350,370);$toolList.Anchor='Top,Left'")
    text = edit(text,
        "$toolOutput.SetBounds(380,65,620,370);$toolOutput.Anchor='Top,Bottom,Left,Right'",
        "$toolOutput.SetBounds(380,65,620,370);$toolOutput.Anchor='Top,Left,Right'")
    return text


# --------------------------------------------------------------------- main
REQUIRED = ('payload/GMJ-StorageHealth.ps1', 'payload/GMJ-Update.ps1', 'branding.py',
            'payload/Perf-Diagnosis.cs', 'payload/Perf-Adjustments.cs', 'payload/Perf-Window.cs',
            'payload/GMJ-Advanced.ps1', 'payload/GMJ-Recovery.ps1', 'payload/GMJ-Drivers.ps1',
            'payload/GMJ-Extras.ps1',
            'payload/LEIA-ME.txt', 'payload/LEIA-ME-PORTATIL.txt')
MARKERS = {'payload/GMJ-StorageHealth.ps1': ('GMJSafeNum', 'Falha ao processar este disco',
                                             'via de reserva (Win32_DiskDrive)',
                                             'backup é recomendado, mas opcional'),
           'payload/Perf-Diagnosis.cs': ('internal bool CanAct { get { return Candidates.Count > 0',),
           'payload/Perf-Adjustments.cs': ('AVISO DE ARMAZENAMENTO', 'sem exigência de backup (regra da 1.5.0)'),
           'payload/Perf-Window.cs': ('Aviso de armazenamento ativo — correções liberadas',),
           'payload/GMJ-Advanced.ps1': ('SEM backup prévio (decisão do usuário)', 'por sua conta e risco'),
           'payload/GMJ-Recovery.ps1': ('Backup é recomendado, mas opcional (decisão sua)',),
           'payload/GMJ-Drivers.ps1': ('Backup é recomendado, mas opcional (decisão sua)',),
           'payload/GMJ-Extras.ps1': ('Invoke-GMJTool', 'Add_DoubleClick', 'Add_KeyDown'),
           'payload/LEIA-ME.txt': ('backup recomendado (opcional desde a 1.5.0)',),
           'payload/LEIA-ME-PORTATIL.txt': ('backup é recomendado, mas opcional desde a 1.5.0',)}

with ZipFile(base) as original:
    names = original.namelist()
    for req in REQUIRED:
        if req not in names:
            raise ValueError('Required entry missing from base package: ' + req)
    with ZipFile(output, 'w', ZIP_DEFLATED) as dest:
        for name in names:
            data = original.read(name)
            if name.endswith(('.ps1', '.c', '.cs', '.txt', '.yml', '.py')) and '/GMJ-Fido' not in name:
                text = data.decode('utf-8').replace('1.4.0', '1.5.0').replace('GMJ-140-', 'GMJ-150-')
                if name == 'branding.py':
                    # Native FileVersion 1.5.0.0, same pattern as 1.4.0.
                    assert text.count('(1<<16)|4,0') == 2
                    text = text.replace('(1<<16)|4,0', '(1<<16)|5,0')
                elif name == 'payload/GMJ-StorageHealth.ps1':
                    text = fix_storage_health(text)
                elif name == 'payload/Perf-Diagnosis.cs':
                    text = fix_perf_diagnosis(text)
                elif name == 'payload/Perf-Adjustments.cs':
                    text = fix_perf_adjustments(text)
                elif name == 'payload/Perf-Window.cs':
                    text = fix_perf_window(text)
                elif name == 'payload/GMJ-Advanced.ps1':
                    text = fix_advanced(text)
                elif name == 'payload/GMJ-Recovery.ps1':
                    text = fix_main_texts(text)
                elif name == 'payload/GMJ-Drivers.ps1':
                    text = fix_drivers(text)
                elif name == 'payload/GMJ-Extras.ps1':
                    text = fix_extras(text)
                elif name == 'payload/LEIA-ME.txt':
                    text = fix_leia(text)
                elif name == 'payload/LEIA-ME-PORTATIL.txt':
                    text = fix_leia_portatil(text)
                data = text.encode('utf-8')
            dest.writestr(name, data)

# Final guards, re-reading the produced package.
with ZipFile(output) as check:
    update = check.read('payload/GMJ-Update.ps1').decode('utf-8')
    if update.count('centralgmj.pp.ua') != 3 or "$script:gmjVersion=[version]'1.5.0'" not in update:
        raise ValueError('Update channel or version guard failed in GMJ-Update.ps1')
    for name, markers in MARKERS.items():
        body = check.read(name).decode('utf-8')
        if '1.4.0' in body or any(body.count(m) < 1 for m in markers):
            raise ValueError('Marker/residue guard failed in ' + name)

print('1.5.0: grade da Saude do disco a prova de valor nao '
      'numerico (GMJSafeNum), isolamento por disco, reserva Win32_DiskDrive; '
      'backup opcional em todo o app (Saude do disco, PC lento sem trava '
      'Danger, Advanced sem throws de backup, fluxo Backup+instalar com '
      'captura FFU opcional, textos de confirmacao e LEIA-ME). '
      'Update channel unchanged (Central GMJ).')

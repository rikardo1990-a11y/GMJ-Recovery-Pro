"""GMJ Recovery Pro 1.7.1 - release de correcao UNICA (ordem do
Ricardo em 26/12/2026 as 08:20, ao ver a tela na maquina da base):
"Aqui na saude Windows tudo tem que ser em portugues, nada em
ingles". A grade da Saude do HD e SSD mostrava os valores crus do
Windows em ingles: "Healthy" na coluna Saude Windows e
"Unspecified" na coluna Tipo (e o mesmo vazamento existia nas
linhas do relatorio/diagnostico).

A correcao e SO de exibicao, so em payload/GMJ-StorageHealth.ps1:

1) tres funcoes de traducao de exibicao - GMJ-HealthPT
   (Healthy->Saudavel, Warning->Atencao, Unhealthy->Ruim,
   Unknown->Desconhecido, outro valor passa intacto),
   GMJ-MediaPT (Unspecified->Nao especificado, HDD->HD, SSD->SSD,
   SCM->SCM, mais os textos da via de reserva Win32_DiskDrive:
   'Fixed hard disk media'->'Disco rigido fixo',
   'External hard disk media'->'Disco rigido externo',
   'Removable Media'->'Midia removivel', Unknown->Desconhecido;
   outro valor passa intacto) e GMJ-OpStatusPT (OperationalStatus:
   Degraded->Degradado, Predictive Failure->Falha prevista,
   Error->Erro etc.; OK fica OK). Como o worker da consulta roda
   num runspace proprio (so recebe o texto do proprio
   scriptblock), as funcoes sao definidas DUAS vezes: dentro do
   $gmjHealthWorker e no escopo do arquivo (para a lista de
   volumes do Select-GMJRepairVolume).

2) aplicacao em TODOS os pontos de exibicao de HealthStatus,
   MediaType/BusType e OperationalStatus: as celulas da grade
   (linhas das vias Storage e Win32_DiskDrive, inclusive a linha
   de reserva do catch), as linhas 'Tipo:'/'Saude Windows:'/
   'Estado:' do diagnostico, a linha-resumo 'Disco N | ...' e o
   'Estado:' da lista de volumes de verificar/reparar. De
   quebra, a mesma caca achou o booleano cru da previsao SMART
   ('Falha prevista: True/False'), que vira Sim/Nao, e a palavra
   'Healthy' dentro da MENSAGEM do Confirm de reparo, que vira
   'Saudavel' (so o texto da mensagem).

REGRA DE OURO (provada nas guardas finais): traducao SO na
exibicao. Toda comparacao interna continua com o valor original
em ingles: o $sig do veredito (Health=[string]$disk.HealthStatus
cru, GMJDiskVerdict comparando 'Unhealthy'/'Warning'), o aviso
-in @('Warning','Unhealthy'), MediaType -eq 'SSD', BusType -eq
'NVMe' e o fluxo de reparo comparando -ne 'Healthy' (disco e
volume) ficam byte a byte intactos.

Bump de versao 1.7.0 -> 1.7.1 no mesmo padrao global do patch
1.7.0 (replace de '1.7.0' e 'GMJ-170-' nos arquivos de texto,
FileVersion nativa em branding.py, $script:gmjVersion no
GMJ-Update.ps1) e manifesto de integridade regenerado sobre os
bytes finais. Desvio documentado do andaime 1.7.0: a base
1.7.0 ja CONTEM payload/GMJ-Manifesto.sha256, entao o laco
principal PULA essa entrada (ela e regravada, regenerada, ao
final) - sem isso o pacote sairia com o manifesto duplicado
(velho + novo). Nenhuma outra mudanca funcional.
"""

import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

base, output = map(Path, sys.argv[1:3])


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected number of matches for ' + old[:65])
    return text.replace(old, new, 1)


# --------------------------------- traducao de exibicao (Saude)
_PT_FUNCS_WORKER = r""" function GMJ-HealthPT($v){
  # 1.7.1: traducao SO de exibicao dos valores do Windows.
  # Comparacoes internas seguem com o valor original em ingles.
  switch([string]$v){
   'Healthy'{return 'Saudável'}
   'Warning'{return 'Atenção'}
   'Unhealthy'{return 'Ruim'}
   'Unknown'{return 'Desconhecido'}
   default{return [string]$v}
  }
 }
 function GMJ-MediaPT($v){
  switch([string]$v){
   'Unspecified'{return 'Não especificado'}
   'HDD'{return 'HD'}
   'SSD'{return 'SSD'}
   'SCM'{return 'SCM'}
   'Unknown'{return 'Desconhecido'}
   'Fixed hard disk media'{return 'Disco rígido fixo'}
   'External hard disk media'{return 'Disco rígido externo'}
   'Removable Media'{return 'Mídia removível'}
   default{return [string]$v}
  }
 }
 function GMJ-OpStatusPT($v){
  switch([string]$v){
   'OK'{return 'OK'}
   'Degraded'{return 'Degradado'}
   'Stressed'{return 'Sobrecarregado'}
   'Predictive Failure'{return 'Falha prevista'}
   'Error'{return 'Erro'}
   'Non-Recoverable Error'{return 'Erro irrecuperável'}
   'Starting'{return 'Iniciando'}
   'Stopping'{return 'Parando'}
   'Stopped'{return 'Parado'}
   'In Service'{return 'Em serviço'}
   'No Contact'{return 'Sem contato'}
   'Lost Communication'{return 'Comunicação perdida'}
   'Aborted'{return 'Interrompido'}
   'Dormant'{return 'Inativo'}
   'Completed'{return 'Concluído'}
   default{return [string]$v}
  }
 }
"""

_PT_FUNCS_FILE = r"""function GMJ-HealthPT($v){
 # 1.7.1: traducao SO de exibicao (a copia do worker esta dentro
 # do $gmjHealthWorker; esta serve a lista de volumes abaixo).
 switch([string]$v){
  'Healthy'{return 'Saudável'}
  'Warning'{return 'Atenção'}
  'Unhealthy'{return 'Ruim'}
  'Unknown'{return 'Desconhecido'}
  default{return [string]$v}
 }
}
function GMJ-MediaPT($v){
 switch([string]$v){
  'Unspecified'{return 'Não especificado'}
  'HDD'{return 'HD'}
  'SSD'{return 'SSD'}
  'SCM'{return 'SCM'}
  'Unknown'{return 'Desconhecido'}
  'Fixed hard disk media'{return 'Disco rígido fixo'}
  'External hard disk media'{return 'Disco rígido externo'}
  'Removable Media'{return 'Mídia removível'}
  default{return [string]$v}
 }
}
function GMJ-OpStatusPT($v){
 switch([string]$v){
  'OK'{return 'OK'}
  'Degraded'{return 'Degradado'}
  'Stressed'{return 'Sobrecarregado'}
  'Predictive Failure'{return 'Falha prevista'}
  'Error'{return 'Erro'}
  'Non-Recoverable Error'{return 'Erro irrecuperável'}
  'Starting'{return 'Iniciando'}
  'Stopping'{return 'Parando'}
  'Stopped'{return 'Parado'}
  'In Service'{return 'Em serviço'}
  'No Contact'{return 'Sem contato'}
  'Lost Communication'{return 'Comunicação perdida'}
  'Aborted'{return 'Interrompido'}
  'Dormant'{return 'Inativo'}
  'Completed'{return 'Concluído'}
  default{return [string]$v}
 }
}
"""


def fix_storagehealth_pt(text):
    # 1) As tres funcoes dentro do worker (ele roda em runspace
    # proprio e so enxerga o que esta no proprio scriptblock),
    # logo antes do GMJDiskVerdict que NAO e tocado.
    text = edit(text,
        " function GMJDiskVerdict($sig){",
        _PT_FUNCS_WORKER + " function GMJDiskVerdict($sig){")

    # 2) Via de reserva Win32_DiskDrive: linha 'Tipo:' e a celula
    # Type da grade. (A celula Health dessa via ja e 'n/d'.)
    text = edit(text,
        "AddLine ('Tipo: '+$cd.MediaType+' | Interface: '",
        "AddLine ('Tipo: '+(GMJ-MediaPT $cd.MediaType)+' | Interface: '")
    text = edit(text,
        "Type=[string]$cd.MediaType;",
        "Type=(GMJ-MediaPT $cd.MediaType);")

    # 3) Linhas de detalhe do diagnostico: Tipo/Conexao e
    # Saude Windows/Estado.
    text = edit(text,
        "AddLine ('Tipo: '+$disk.MediaType+' | Conexão: '+$disk.BusType+' | Capacidade: '",
        "AddLine ('Tipo: '+(GMJ-MediaPT $disk.MediaType)+' | Conexão: '+(GMJ-MediaPT $disk.BusType)+' | Capacidade: '")
    text = edit(text,
        "AddLine ('Saúde Windows: '+$disk.HealthStatus+' | Estado: '+($disk.OperationalStatus -join ', '))",
        "AddLine ('Saúde Windows: '+(GMJ-HealthPT $disk.HealthStatus)+' | Estado: '+(($disk.OperationalStatus | ForEach-Object {GMJ-OpStatusPT $_}) -join ', '))")

    # 4) Celulas da grade: linha principal e linha de reserva do
    # catch. O $sig (logo acima) segue com o valor CRU - ele e a
    # comparacao interna do veredito e nao entra nestas ancoras.
    text = edit(text,
        "Type=[string]$disk.MediaType;Size=('{0:N1} GiB' -f ($disk.Size/1GB));Health=[string]$disk.HealthStatus;Verdict=$verdict;",
        "Type=(GMJ-MediaPT $disk.MediaType);Size=('{0:N1} GiB' -f ($disk.Size/1GB));Health=(GMJ-HealthPT $disk.HealthStatus);Verdict=$verdict;")
    text = edit(text,
        "Type=[string]$disk.MediaType;Size=('{0:N1} GiB' -f ($disk.Size/1GB));Health=[string]$disk.HealthStatus;Verdict='Não confirmado';",
        "Type=(GMJ-MediaPT $disk.MediaType);Size=('{0:N1} GiB' -f ($disk.Size/1GB));Health=(GMJ-HealthPT $disk.HealthStatus);Verdict='Não confirmado';")

    # 5) Linha-resumo 'Disco N | ... | <saude>'.
    text = edit(text,
        "('{0:N1} GiB' -f ($d.Size/1GB))+' | '+$d.HealthStatus)",
        "('{0:N1} GiB' -f ($d.Size/1GB))+' | '+(GMJ-HealthPT $d.HealthStatus))")

    # 6) Booleano cru da previsao SMART vira Sim/Nao.
    text = edit(text,
        "($s.InstanceName+' | Falha prevista: '+$s.PredictFailure)",
        "($s.InstanceName+' | Falha prevista: '+(if($s.PredictFailure){'Sim'}else{'Não'}))")

    # 7) Copias no escopo do arquivo, antes do bloco de
    # verificacao/reparo (a lista de volumes usa GMJ-HealthPT).
    text = edit(text,
        "function Select-GMJRepairVolume {",
        _PT_FUNCS_FILE + "function Select-GMJRepairVolume {")

    # 8) 'Estado:' da lista de volumes de verificar/reparar.
    text = edit(text,
        "($v.Size/1GB),$v.HealthStatus)})",
        "($v.Size/1GB),(GMJ-HealthPT $v.HealthStatus))})")

    # 9) So o TEXTO da mensagem do Confirm de reparo: a palavra
    # 'Healthy' vira 'Saudável'. As comparacoes -ne 'Healthy'
    # da mesma linha NAO sao tocadas (ancora so da mensagem).
    text = edit(text,
        "o estado de saúde deste disco/volume não é Healthy.",
        "o estado de saúde deste disco/volume não está Saudável.")
    return text


REQUIRED = ('payload/GMJ-Recovery.ps1', 'payload/GMJ-Update.ps1', 'branding.py',
            'payload/GMJ-Cleanup.ps1', 'payload/Perf-Diagnosis.cs', 'payload/Perf-Windows.cs',
            'payload/Perf-Adjustments.cs', 'payload/Perf-Window.cs', 'payload/GMJ-StorageHealth.ps1')

MARKERS = {'payload/GMJ-Recovery.ps1': ('GMJProgressOpen', 'GMJProgressStep',
                                        'GMJProgressClose', 'Tempo decorrido',
                                        'GMJSelfCheck', 'GMJ-Manifesto.sha256',
                                        'GMJRequireLogin', 'GMJ-Acesso.dat', 'GMJ-Master.dat',
                                        'GMJ-Acesso-Obrigatorio.txt', 'Login desativado (interruptor ausente)',
                                        'GMJ-Historico-Maquinas', 'GMJMachineLabel',
                                        'GMJBenchVerdict', 'GMJDeliveryChecklist',
                                        'GMJGuardMode', 'Veredito de bancada',
                                        'Checklist de entrega', 'Modo guarda'),
           'payload/GMJ-Update.ps1': ('GMJReleaseDownload', 'download.parcial',
                                      'AddRange', 'GMJStartSwap', 'GMJRollbackUpdate',
                                      'GMJUpdateLatestBackup',
                                      'Voltar para a versão anterior'),
           'payload/GMJ-Cleanup.ps1': ('GMJ-SpacePrune', 'GMJ-SpaceClass',
                                        'LiberarEspaco', 'NUNCA MEXER',
                                        'GMJProgressOpen', 'GMJProgressStep',
                                        'Análise cancelada'),
           'payload/Perf-Diagnosis.cs': ('OptionalItem', 'CanFixOptional',
                                         'SERVIÇOS DISPENSÁVEIS', 'VillainRegistry',
                                         'MachineSummary', 'Nota de saúde', 'HealthScore',
                                         'CpuTemp', 'Temperatura do processador', 'Ferramentas duplicadas',
                                         'Evolução desta máquina', 'HistoryBestScore'),
           'payload/Perf-Windows.cs': ('TaskState', 'SetTaskEnabled',
                                       'Microsoft Compatibility Appraiser', 'Optional(s);',
                                       'VillainCheck', 'class Reanalysis',
                                       'GMJ-171-ReanaliseSemanal', 'Machine(s);',
                                       'Temperature(s);', 'MSAcpi_ThermalZoneTemperature', 'LibreHardwareMonitor',
                                       'Duplicates(s);', 'HistoryWrite', 'GMJ-PC-Lento-Historico',
                                       'ItemDescribe', 'CreateFromSignedFile', 'AntiVirusProduct',
                                       'CrossHistory', 'GMJ-Historico-Maquinas.txt'),
           'payload/Perf-Adjustments.cs': ('ApplyOptional', '"svcd"', '"task"', 'RunHidden',
                                            'KillVillain', 'TerminateProcess',
                                            'RemoveStartupEntry'),
           'payload/Perf-Window.cs': ('Serviços dispensáveis do Windows', 'optBoxes',
                                      'Optional=latest.CanFixOptional',
                                      'Encerrar vilão agora', 'RunWeeklySummary',
                                      'GMJ170_REANALISE', 'Reanalisar toda semana',
                                      'O que é isso?', 'Temperatura CPU', 'RunDefenderScan',
                                      'MpCmdRun', 'Receita', 'Varredura rápida do Defender',
                                      'Atendimento por', 'CrossHistory'),
           'payload/GMJ-StorageHealth.ps1': ('Testar velocidade do disco', "mode -eq 'speed'",
                                             'GMJ-Volume-', "Join-Path $script:gmjPortableRoot 'Relatorios'",
                                             'GMJHistoryAdd',
                                             'GMJ-HealthPT', 'GMJ-MediaPT', 'GMJ-OpStatusPT',
                                             'Saudável', 'Não especificado')}

TEXT_EXTS = ('.ps1', '.c', '.cs', '.txt', '.yml', '.py')

with ZipFile(base) as original:
    names = original.namelist()
    for req in REQUIRED:
        if req not in names:
            raise ValueError('Required entry missing from base package: ' + req)
    produced = {}
    with ZipFile(output, 'w', ZIP_DEFLATED) as dest:
        for name in names:
            if name == 'payload/GMJ-Manifesto.sha256':
                # Regenerado ao final sobre os bytes finais; a
                # copia velha da base nao entra (evita duplicado).
                continue
            data = original.read(name)
            if name.endswith(TEXT_EXTS) and '/GMJ-Fido' not in name:
                text = data.decode('utf-8').replace('1.7.0', '1.7.1').replace('GMJ-170-', 'GMJ-171-')
                if name == 'branding.py':
                    # Native FileVersion 1.7.1.0, same pattern as before.
                    assert text.count('(1<<16)|7,0') == 2
                    text = text.replace('(1<<16)|7,0', '(1<<16)|7,1')
                elif name == 'payload/GMJ-StorageHealth.ps1':
                    text = fix_storagehealth_pt(text)
                data = text.encode('utf-8')
            produced[name] = data
            dest.writestr(name, data)
        # Manifesto de integridade recalculado sobre os bytes
        # FINAIS de cada .ps1/.cs do payload ja transformado (o
        # EXE fica fora por desenho, como na 1.7.0).
        import hashlib
        man_names = sorted(n for n in produced if n.startswith('payload/') and (n.endswith('.ps1') or n.endswith('.cs')))
        man_lines = ['# GMJ Recovery Pro 1.7.1 - manifesto de integridade do payload (SHA-256)']
        for n in man_names:
            man_lines.append(hashlib.sha256(produced[n]).hexdigest() + '  ' + n.split('/')[-1])
        produced['payload/GMJ-Manifesto.sha256'] = ('\n'.join(man_lines) + '\n').encode('utf-8')
        dest.writestr('payload/GMJ-Manifesto.sha256', produced['payload/GMJ-Manifesto.sha256'])

# Final guards, re-reading the produced package.
with ZipFile(output) as check:
    out_names = check.namelist()
    if len(out_names) != len(set(out_names)):
        raise ValueError('Duplicate entry in produced package')
    if len(out_names) != len(names):
        raise ValueError('Entry count changed: %d -> %d' % (len(names), len(out_names)))
    update = check.read('payload/GMJ-Update.ps1').decode('utf-8')
    # Host count is 4 since 1.7.0 item 2 (same fixed allowlist
    # replicated in GMJReleaseDownload).
    if update.count('centralgmj.pp.ua') != 4 or "$script:gmjVersion=[version]'1.7.1'" not in update:
        raise ValueError('Update channel or version guard failed in GMJ-Update.ps1')
    if '.Bytes' in update or 'Bytes=$bytes' in update:
        raise ValueError('In-memory download residue in GMJ-Update.ps1')
    for name, markers in MARKERS.items():
        body = check.read(name).decode('utf-8')
        if '1.7.0' in body or any(body.count(m) < 1 for m in markers):
            raise ValueError('Marker/residue guard failed in ' + name)
    # Residuo global de versao: nenhum arquivo de texto do pacote
    # pode guardar '1.7.0' nem 'GMJ-170-'.
    for name in out_names:
        if name.endswith(TEXT_EXTS) and '/GMJ-Fido' not in name:
            body = check.read(name).decode('utf-8')
            if '1.7.0' in body or 'GMJ-170-' in body:
                raise ValueError('Version residue guard failed in ' + name)
    branding = check.read('branding.py').decode('utf-8')
    if branding.count('(1<<16)|7,1') != 2 or '(1<<16)|7,0' in branding:
        raise ValueError('Native FileVersion guard failed in branding.py')
    # 3g negative guard (herdada): a pergunta de pasta e as duas
    # travas dela nao podem voltar.
    health = check.read('payload/GMJ-StorageHealth.ps1').decode('utf-8')
    for gone in ('Escolha uma pasta de relatórios', 'Não salve o relatório no volume examinado',
                 'Escolha outro disco físico para o relatório.'):
        if gone in health:
            raise ValueError('Removed 3g text still present in GMJ-StorageHealth.ps1: ' + gone)
    # --- Guardas da 1.7.1: traducao so na exibicao. ---
    # Definicoes: 2 de cada funcao (worker + escopo do arquivo).
    for fn in ('function GMJ-HealthPT', 'function GMJ-MediaPT', 'function GMJ-OpStatusPT'):
        if health.count(fn) != 2:
            raise ValueError('Translation function definition guard failed: ' + fn)
    # Pontos de exibicao traduzidos presentes.
    for shown in ("(GMJ-HealthPT $disk.HealthStatus)", "(GMJ-MediaPT $disk.MediaType)",
                  "(GMJ-MediaPT $disk.BusType)", "(GMJ-MediaPT $cd.MediaType)",
                  "(GMJ-HealthPT $d.HealthStatus)", "(GMJ-HealthPT $v.HealthStatus)",
                  "GMJ-OpStatusPT $_", "'Sim'}else{'Não'}", "não está Saudável."):
        if shown not in health:
            raise ValueError('Translated display guard failed: ' + shown)
    # Nenhum ponto de exibicao com o valor cru.
    for raw in ("'Saúde Windows: '+$disk.HealthStatus",
                "Health=[string]$disk.HealthStatus;Verdict",
                "Type=[string]$disk.MediaType",
                "Type=[string]$cd.MediaType",
                "'Tipo: '+$cd.MediaType",
                "'Tipo: '+$disk.MediaType",
                "+$v.HealthStatus)})",
                "não é Healthy."):
        if raw in health:
            raise ValueError('Raw display value still present in GMJ-StorageHealth.ps1: ' + raw)
    # Comparacoes internas INTACTAS, com o valor original.
    for intact in ("Health=[string]$disk.HealthStatus;Predict=$null",
                   "$sig.Health -eq 'Unhealthy'", "$sig.Health -eq 'Warning'",
                   "[string]$disk.HealthStatus -in @('Warning','Unhealthy')",
                   "[string]$disk.MediaType -eq 'SSD'", "[string]$disk.BusType -eq 'NVMe'",
                   "[string]$disk.HealthStatus -ne 'Healthy'", "[string]$vol.HealthStatus -ne 'Healthy'"):
        if health.count(intact) < 1:
            raise ValueError('Internal comparison guard failed (must stay raw): ' + intact)
    # Manifesto: cobertura e hashes sobre os bytes produzidos.
    import hashlib as _hashlib
    man = check.read('payload/GMJ-Manifesto.sha256').decode('utf-8')
    entries = {}
    for line in man.splitlines():
        t = line.strip()
        if not t or t.startswith('#'):
            continue
        h, _, nm = t.partition('  ')
        entries[nm.strip()] = h.strip().lower()
    payload_scripts = sorted(n.split('/')[-1] for n in out_names
                             if n.startswith('payload/') and (n.endswith('.ps1') or n.endswith('.cs')))
    if sorted(entries) != payload_scripts:
        raise ValueError('Manifest coverage guard failed in GMJ-Manifesto.sha256')
    for nm, h in entries.items():
        if _hashlib.sha256(check.read('payload/' + nm)).hexdigest() != h:
            raise ValueError('Manifest hash guard failed for ' + nm)
    # Interruptor do login (decisao de 26/12/2026), herdado.
    recovery = check.read('payload/GMJ-Recovery.ps1').decode('utf-8')
    if recovery.count('GMJ-Acesso-Obrigatorio.txt') < 1 or 'Login desativado (interruptor ausente)' not in recovery or 'Atendimento por: (login desativado)' not in recovery:
        raise ValueError('Login switch guard failed in GMJ-Recovery.ps1')
    if any(n.split('/')[-1] == 'GMJ-Acesso-Obrigatorio.txt' for n in out_names):
        raise ValueError('Login switch file must NOT ship in the package')
    if 'GMJ-Acesso-Obrigatorio' in man:
        raise ValueError('Login switch file leaked into the integrity manifest')

print('1.7.1 (correcao unica): valores do Windows traduzidos na '
      'exibicao da Saude do HD e SSD (GMJ-HealthPT/GMJ-MediaPT/'
      'GMJ-OpStatusPT dentro do worker e no escopo do arquivo; '
      'grade, diagnostico, linha-resumo e lista de volumes), '
      'booleano da previsao SMART em Sim/Nao e a palavra Healthy '
      'fora da mensagem do Confirm de reparo. Comparacoes '
      'internas intactas com o valor original em ingles '
      '(veredito, avisos e fluxo de reparo provados nas guardas). '
      'Bump 1.7.0 -> 1.7.1 no padrao global, manifesto '
      'regenerado. Update channel unchanged.')

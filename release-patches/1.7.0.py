"""GMJ Recovery Pro 1.7.0 - lote aprovado em 22/12/2026 (ESCOPO.md).

Parte 3b: poda da varredura do modulo Liberar Espaco
(payload/GMJ-Cleanup.ps1). Observacao do Ricardo ao estrear a 1.6.0
(22/12/2026 as 19:28): a analise demorava porque a travessia ENTRAVA
em \\Windows\\, \\Program Files\\ e \\Program Files (x86)\\ inteiras e
so classificava como NUNCA MEXER no fim. A travessia passa a PODAR
essas arvores (nem empilha o diretorio), alem de $Recycle.Bin e
System Volume Information. As linhas especiais (Lixeira por unidade,
cache SoftwareDistribution\\Download, Windows.old) sao montadas FORA
da travessia, via GMJ-SpaceDirSize, e nao mudam.

Parte 3c (pedido direto do Ricardo em 26/12/2026 as 07:16, do teste
real na maquina da base): secao "Servicos dispensaveis do Windows"
na revisao de correcoes do PC lento, integrada a selecao por item
existente. Itens: DiagTrack (desativar e parar), tarefa Microsoft
Compatibility Appraiser (desabilitar), SysMain (desativar), WSearch
(desativar, com o aviso da busca mais lenta) e autostart do OneDrive
(remover a entrada Run). Pre-marcados os seguros (DiagTrack, tarefa,
OneDrive); desmarcados SysMain e WSearch. Tudo gravado no diario de
desfazer existente (GMJ-PC-Lento-Desfazer.txt) com o valor ORIGINAL:
a entrada do OneDrive reusa o registro "reg"; servicos desativados
ganham o registro "svcd" (desfazer so restaura se o inicio ainda
estiver Desativado=4, o valor que este programa gravou); a tarefa
ganha o registro "task". A trava CentralProtected passa em todos os
itens na sondagem, como nas demais listas. Nada se aplica sem o
clique em "Aplicar selecionados", como no resto do modulo.

Parte 3d (lote PC lento aprovado inteiro pelo Ricardo em 26/12/2026
as 07:20, nascido do teste real na maquina da base):
1) botao "Encerrar vilao agora" na aba Programas: encerra o maior
   consumidor de CPU medido, com confirmacao, lista de exclusao dos
   processos essenciais do Windows e as travas Central/pessoal
   conferidas sobre o caminho real do processo; no mesmo gesto
   oferece remover a entrada de inicializacao correspondente, pelo
   mecanismo de diario existente. O botao fica num Panel da propria
   aba, FORA dos FlowLayoutPanels contados pelo teste de integracao
   (a contagem da janela principal segue 12);
2) dados da maquina (CPU, nucleos logicos, RAM total, tipo do disco
   do sistema via MSFT_PhysicalDisk) no titulo da janela e no
   relatorio;
3) nota de saude 0-100 com a formula documentada no codigo e os
   motivos de cada desconto, na grade de diagnostico e no relatorio;
4) medicao pos-reinicio: tarefa unica GMJ-170-Reanalise (XML,
   ONLOGON) que relanca o aplicativo com GMJ170_REANALISE=1 e se
   apaga; a janela consome o marcador gravado e mostra o antes/depois
   no comparativo existente;
5) detetive do vilao que volta: registro GMJ-PC-Lento-Viloes.txt ao
   lado do diario; numa analise posterior, se o mesmo executavel
   estiver rodando, o diagnostico anota quem o relancou (servico,
   tarefa ou inicializacao ja sondados) ou "fonte nao identificada";
6) reanalise semanal (metade local): tarefa GMJ-170-ReanaliseSemanal
   roda o resumo silencioso via PowerShell (metodo publico estatico
   Window.RunWeeklySummary) e salva Relatorios/Reanalise-<data>.txt
   na pasta de dados. A entrega do resumo a Central e a outra metade
   e NAO entra aqui (fila da Central).

Parte 3e (ideia do Ricardo em 26/12/2026 as 07:34): temperatura do
processador na frente do diagnostico. Sondagem em WindowsProbe por
duas rotas honestas (zonas termicas ACPI em root\wmi, em decimos de
Kelvin; sensores CPU/Core/Package do OpenHardwareMonitor ou do
LibreHardwareMonitor, quando existirem). Valor plausivel (0-110 C)
ou indisponivel — nunca estimado. Cartao proprio na faixa de
metricas (a faixa passa de 4 para 5 cartoes, todos Labels: a
contagem de 12 botoes nao muda), achado no relatorio e desconto na
nota documentado na formula (>=90 C: -20; 75-89 C: -10).

Parte 3f (segundo lote do caso da base, aprovado inteiro pelo
Ricardo em 26/12/2026 as 07:36):
1) "O que e isso?": botao na aba Programas (linha selecionada) e
   botao por servico na revisao — editor, descricao, produto,
   caminho e assinatura Authenticode (CreateFromSignedFile + cadeia;
   sem assinatura ou nao verificada, diz isso, nunca inventa);
2) teste de velocidade do disco (10 s) na tela Saude do HD e SSD
   (payload/GMJ-StorageHealth.ps1, modo 'speed' do worker): leitura
   sequencial somente-leitura do volume do sistema (ou do maior
   arquivo legivel, como reserva), com as faixas honestas no texto;
3) varredura rapida do Defender: opcao DESMARCADA na revisao que
   roda MpCmdRun -Scan -ScanType 1 pela janela de execucao existente
   (GMJLiveCommand, localizada por reflexao — ela vive em outra
   assembly carregada pelo hospedeiro PowerShell; sem ela, execucao
   direta com o mesmo log) e registra o resultado no relatorio;
4) detector de ferramentas duplicadas: cruza programas em execucao,
   servicos e inicializacao nas categorias acesso remoto e nuvem de
   arquivos, e os antivirus registrados em root\SecurityCenter2;
   achado nivel "revisar", so aponta;
5) evolucao da propria maquina: historico local
   GMJ-PC-Lento-Historico.txt ao lado do diario (data, computador,
   serie do BIOS, nota, inicio, CPU); comparacao de hoje com o
   melhor registro DA MESMA serie, com "piorou desde <data>" quando
   a nota cai 20+ pontos; sem serie legivel, sem historico;
6) a "receita": pagina em linguagem simples no fim do relatorio e
   salva em Relatorios/Receita-<data>.txt a cada ReportLines.

Parte 3g (reclamacao do Ricardo em 26/12/2026 as 07:38):
Invoke-GMJVolumeCheck (GMJ-StorageHealth.ps1) nao pergunta mais a
pasta do relatorio nem trava pelo disco: some a chamada Folder
'Escolha uma pasta de relatorios...' e as duas travas dela
dependentes (salvar no volume examinado; mesmo disco fisico). O log
GMJ-Volume-<letra>-<guid>.txt vai automatico para a pasta
Relatorios do aplicativo (Join-Path $script:gmjPortableRoot
'Relatorios', o mesmo caminho de Cleanup/Update). TODAS as demais
protecoes ficam: Select-GMJRepairVolume, bloqueio de reparo no
disco do sistema/boot, Confirms de saude, REPARAR <alvo> digitado e
a reconferencia do destino antes de executar.

Parte 3 (item 4v do GOAL.md, pedido do Ricardo em 22/12/2026 as
19:23): janela de progresso reutilizavel no hospedeiro
(GMJ-Recovery.ps1: GMJProgressOpen/GMJProgressStep/
GMJProgressClose) - barra 0-100, etapa, item atual, tempo
decorrido por Timer e botao Cancelar que so SINALIZA (flag); a
operacao bombeia DoEvents a cada passo, o mesmo padrao do resto
do aplicativo, e para por conta propria com limpeza. Primeira
ligacao: a varredura de "Analisar maiores arquivos" do Liberar
Espaco (GMJ-Cleanup.ps1), com percentual ESTIMADO por contagem
rapida de diretorios ate o 2o. nivel (ja com a poda do 3b),
travado em 99% ate concluir; ao cancelar, a grade mostra o
parcial com o aviso "Analise cancelada - resultado parcial".

Parte 2 (resto do item 4l): atualizador com download retomavel e
botao de rollback (GMJ-Update.ps1). GMJReleaseDownload baixa para
GMJ-Atualizacoes\download.parcial com Range quando existe
parcial (206 anexa; 200 recomeca do zero sem erro; falha mantem
o parcial pra proxima tentativa) e o trabalhador valida o
SHA-256 sobre o ARQUIVO pronto ANTES de qualquer troca - a
validacao continua intocavel, assim como a allowlist de hosts
(que a nova funcao replica: a guarda de contagem do host no fim
deste patch sobe de 3 para 4). GMJInstallReadyUpdate passa a
mover o arquivo verificado para o staged, sem copia em memoria.
A troca em si foi extraida para GMJStartSwap e e reusada pelo
botao "Voltar para a versao anterior" (aba Preparar, ao lado dos
demais botoes de atualizacao): habilitado so quando existe
anterior-*.bak em GMJ-Atualizacoes (estado refrescado a cada
pulso do atualizador), com Confirm, pelo MESMO ajudante de troca
(que reverifica os dois hashes e preserva a versao atual como
novo .bak) e com registro nos logs de atualizacao.

Parte final (itens 9, 1 e 4-8 do ESCOPO — ultima etapa de
construcao da 1.7.0):
9) autoconferencia do pendrive: GMJ-Manifesto.sha256, gerado por
   ESTE patch sobre os bytes finais de todos os .ps1/.cs do
   payload (o EXE fica fora; ele se valida pelo atualizador). Na
   abertura, GMJSelfCheck (hospedeiro, definida logo apos Hash,
   ANTES de qualquer dot-source de payload) confere cada arquivo;
   divergente/faltando, tenta baixar o arquivo integro do canal
   (somente centralgmj.pp.ua, https, e o SHA-256 precisa conferir
   com o manifesto antes da troca); sem reparo, avisa com
   destaque, registra em Relatorios/autoconferencia.log e SEGUE
   abrindo (tecnico pode estar offline). Limite: os dois .cs
   compilados no topo do hospedeiro (GMJ-ActionCard/GMJ-Branding)
   sao conferidos em disco, mas um reparo neles so vale na
   proxima abertura — eles ja foram carregados quando a
   conferencia roda.
1) login local: tela na abertura (depois da autoconferencia,
   antes da janela principal; gate logo antes de ShowDialog,
   fora do caminho -SelfTest). Online: POST presumido em
   https://centralgmj.pp.ua/recovery/login — o endpoint e a
   metade da Central e AINDA NAO EXISTE; 200 entra e grava o
   verificador, 401/403 nega sem cair pro offline, qualquer
   outro desfecho (rede, 404, 5xx) degrada pro offline. Sucesso
   online grava GMJ-Acesso.dat ao lado do EXE: usuario + PBKDF2
   (Rfc2898DeriveBytes, sal aleatorio, 100.000 iteracoes; tenta
   SHA-256 e cai pra SHA-1 classico se o runtime nao tiver o
   construtor, registrando o ALG no arquivo) + validade de 30
   dias — NUNCA a senha. Offline: confere usuario/hash/validade
   do GMJ-Acesso.dat; sem registro ou vencido, nao entra e a
   mensagem diz que a primeira entrada de cada pendrive precisa
   ser online uma vez. Emergencia: GMJ-Master.dat (mesmo formato,
   usuario MASTER) ao lado do EXE; sem o arquivo, os campos de
   emergencia nascem desabilitados. Quem entrou vira
   $script:gmjOperator + $env:GMJ_OPERADOR: aparece na barra de
   estado, no campo Operator do GMJRecordAction e no rodape
   "Atendimento por: <QRA>" do relatorio do PC lento.
   INTERRUPTOR (decisao do Ricardo em 26/12/2026, preparacao da
   publicacao): o gate so EXIGE o login quando existe
   GMJ-Acesso-Obrigatorio.txt ao lado do EXE. O pacote 1.7.0 NAO
   inclui esse arquivo: sem ele, o app abre direto, sem tela e
   sem aviso, registrando uma linha discreta em
   Relatorios/acesso.log ("Login desativado (interruptor
   ausente) — abertura livre", com o carimbo de data/hora do
   proprio log) e a barra de estado mostra "Atendimento por:
   (login desativado)". O interruptor NAO entra no manifesto
   (nao e payload) e sera entregue pelo canal quando o endpoint
   /recovery/login existir na Central. Todo o codigo do login
   (tela, online/offline/master) permanece no pacote.
6) historico entre modulos: GMJ-Historico-Maquinas.txt na raiz
   de dados (data | serie | computador | tipo | nota |
   operador), gravado ao salvar relatorio do Diagnostico, do
   PC lento (exportacao PDF) e da Saude do disco, e pelas telas
   novas. Na abertura do Diagnostico, rotulo com o resumo e o
   botao "Historico desta maquina" (dialogo completo + etiqueta);
   no PC lento, Reanalysis.CrossHistory le o MESMO arquivo
   (DataDir) e mostra o resumo na barra de estado ao concluir a
   medicao, com as linhas no relatorio. Nao duplica o 3f.5: la e
   a evolucao DENTRO do PC lento (arquivo proprio); aqui e o
   historico ENTRE modulos.
4) veredito de bancada: dialogo com a bateria rapida (memoria
   em leitura rapida — sem teste de estresse/boot; disco pelo
   Get-PhysicalDisk; bateria pela capacidade de fabrica quando
   o hardware expoe; temperatura pelas rotas do item 3e) e a
   frase "Vale formatar" / "Formatar com ressalvas: ..." /
   "Nao vale — ...", com salvamento em Relatorios e registro
   no historico.
5) checklist de entrega: dialogo que confere Windows ativado
   (SoftwareLicensingProduct), drivers com erro
   (ConfigManagerErrorCode), rede conectada e o Agente CPD
   (somente leitura) + espaco livre; relatorio de entrega
   automatico em Relatorios com "Entregue por / Recebido por"
   em branco, e o botao da etiqueta.
7) modo guarda: dialogo simples (fonte grande, um botao) que
   roda a medicao somente-leitura existente + resumo do disco
   e mostra o codigo curto do atendimento (GMJ-XXXXXX, do hash
   do resumo) e o texto pronto pra copiar; sem nenhuma opcao
   destrutiva.
8) etiqueta da maquina: GMJMachineLabel gera a etiqueta em
   HTML (nome, serie, data, servico, resultado, tecnico) e abre
   a previa no navegador padrao pra imprimir em impressora
   comum; botoes no checklist e no historico.
Contagens do CI afetadas (ajustar as listas na publicacao):
Inicio ganha 3 cartoes (24 -> 27 fora do WinPE); a aba
Diagnostico ganha 1 botao (Historico desta maquina) e o rotulo
do resumo (rotulo nao e botao); a caixa de relatorio do
Diagnostico perde a ancora Bottom (altura fixa) pra nunca
cobrir o rotulo/botao do historico. Todo o resto fica FORA das
travessias contadas: dialogos modais proprios (botoes comuns,
nao GMJActionCard de aba), nenhum TabPage/nav novo (seguem 19
abas e 20 itens de menu), janela do PC lento segue com 12
botoes, grade da Saude segue com 9 colunas.
"""

import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

base, output = map(Path, sys.argv[1:3])


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected number of matches for ' + old[:65])
    return text.replace(old, new, 1)


# ------------------------------------------------- poda da varredura
def fix_cleanup_prune(text):
    # Funcao auxiliar inserida logo antes do botao 'Analisar maiores
    # arquivos': devolve $true quando a rota (minusculas) E ou esta sob
    # uma das arvores podadas.
    text = edit(text,
        "[void](Button $cleanTab 'Analisar maiores arquivos' 16 1118 235 {",
        r"""function GMJ-SpacePrune([string]$path){
 $p=$path.ToLowerInvariant()
 foreach($skip in @('\windows','\program files','\program files (x86)','\$recycle.bin','\system volume information')){if($p.Contains($skip+'\') -or $p.EndsWith($skip)){return $true}}
 return $false
}
[void](Button $cleanTab 'Analisar maiores arquivos' 16 1118 235 {""")

    # Poda no ponto em que a travessia empilha novos diretorios:
    # diretorio podado nem entra na pilha, entao a varredura nao desce
    # nele. Arquivos e demais diretorios seguem o fluxo original.
    text = edit(text,
        "     if($entry.PSIsContainer){$pending.Push($entry.FullName);continue}",
        "     if($entry.PSIsContainer){if(-not(GMJ-SpacePrune $entry.FullName)){$pending.Push($entry.FullName)};continue}")
    return text


# --------------------------------------- 3c: modelo (Perf-Diagnosis)
def fix_diagnosis_optional(text):
    # Nova classe de item logo apos ServiceItem: Kind decide a acao
    # ("svcd" servico a desativar, "task" tarefa a desabilitar, "reg"
    # entrada Run a remover). Safe = pre-marcado (seguro); Selected
    # acompanha o checkbox da revisao.
    text = edit(text,
        """    internal sealed class ServiceItem
    {
        internal string Name, Display, Mode, State, Path;
        internal int ProcessId;
        internal double? MiB;
        internal bool Candidate, Protected, PersonalProtected;
        internal bool Selected;
    }""",
        """    internal sealed class ServiceItem
    {
        internal string Name, Display, Mode, State, Path;
        internal int ProcessId;
        internal double? MiB;
        internal bool Candidate, Protected, PersonalProtected;
        internal bool Selected;
    }

    // 1.7.0 (item 3c): dispensable Windows items offered in the fix
    // review (telemetry service/task, SysMain, Windows Search,
    // OneDrive autostart). Available = present on this machine and
    // not already in the target state; Action mirrors the other
    // lists: never when Central-protected or personally protected.
    internal sealed class OptionalItem
    {
        internal string Id, Kind, Name, Display, Detail, Hive, KeyPath;
        internal bool Available, Protected, PersonalProtected, Safe;
        internal bool Selected;
        internal bool Action { get { return Available && !Protected && !PersonalProtected; } }
    }""")

    text = edit(text,
        "        internal readonly List<ServiceItem> Services = new List<ServiceItem>();",
        """        internal readonly List<ServiceItem> Services = new List<ServiceItem>();
        internal readonly List<OptionalItem> Optional = new List<OptionalItem>();""")

    text = edit(text,
        "        internal bool CanFixServices { get { return Services.Any(x=>x.Candidate && !x.Protected); } }",
        """        internal bool CanFixServices { get { return Services.Any(x=>x.Candidate && !x.Protected); } }
        internal bool CanFixOptional { get { return Optional.Any(x=>x.Action); } }""")

    text = edit(text,
        "        internal bool CanAct { get { return Candidates.Count > 0 || ChangePlan || CanClean || CanFixStartup || CanFixServices || Pending; } }",
        "        internal bool CanAct { get { return Candidates.Count > 0 || ChangePlan || CanClean || CanFixStartup || CanFixServices || CanFixOptional || Pending; } }")

    # Relatorio: itens dispensaveis protegidos aparecem na secao de
    # protegidos, como nas listas de inicializacao e servicos.
    text = edit(text,
        """            if (Services.Any(x=>x.Protected))
            {
                yield return "SERVIÇOS — PROTEGIDO (CENTRAL GMJ / AGENTE CPD — SEM AÇÃO)";
                foreach(var v in Services.Where(x=>x.Protected))
                    yield return v.Display + "  ·  protegido — componente da Central GMJ/Agente CPD; o PC lento nunca altera";
            }""",
        """            if (Services.Any(x=>x.Protected))
            {
                yield return "SERVIÇOS — PROTEGIDO (CENTRAL GMJ / AGENTE CPD — SEM AÇÃO)";
                foreach(var v in Services.Where(x=>x.Protected))
                    yield return v.Display + "  ·  protegido — componente da Central GMJ/Agente CPD; o PC lento nunca altera";
            }
            if (Optional.Any(x=>x.Protected))
            {
                yield return "SERVIÇOS DISPENSÁVEIS — PROTEGIDO (CENTRAL GMJ / AGENTE CPD — SEM AÇÃO)";
                foreach(var v in Optional.Where(x=>x.Protected))
                    yield return v.Display + "  ·  protegido — componente da Central GMJ/Agente CPD; o PC lento nunca altera";
            }""")
    return text


# --------------------------- 3d: vilao, maquina e nota (Perf-Diagnosis)
def fix_diagnosis_3d(text):
    # Registro de viloes encerrados + classe de retorno, logo apos
    # PersonalProtection, no mesmo estilo de arquivo texto simples.
    text = edit(text,
        """        internal static void Remove(string name,string target)
        {
            string n=(name ?? "").Trim(), t=(target ?? "").Trim();
            Entries().RemoveAll(r=>String.Equals(r[0],n,StringComparison.OrdinalIgnoreCase) &&
                String.Equals(r[1],t,StringComparison.OrdinalIgnoreCase));
            Save();
        }
    }""",
        """        internal static void Remove(string name,string target)
        {
            string n=(name ?? "").Trim(), t=(target ?? "").Trim();
            Entries().RemoveAll(r=>String.Equals(r[0],n,StringComparison.OrdinalIgnoreCase) &&
                String.Equals(r[1],t,StringComparison.OrdinalIgnoreCase));
            Save();
        }
    }

    // 1.7.0 (item 3d): a villain the user ended from the Programas
    // tab, seen running again in a later study, with the source that
    // relaunched it when one can be found in the probed services,
    // scheduled tasks or startup entries.
    internal sealed class VillainReturn
    {
        internal string Name, Path, Source;
        internal bool NameOnly;
    }

    // 1.7.0 (item 3d): registry of the villains ended by the user,
    // in a plain-text file beside the undo journal:
    // name<TAB>path<TAB>when. A later study checks whether the same
    // executable is running again (the "detective").
    internal static class VillainRegistry
    {
        internal static string FilePath { get { return Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"GMJ-PC-Lento-Viloes.txt"); } }
        internal static List<string[]> Entries()
        {
            var list=new List<string[]>();
            try
            {
                if(File.Exists(FilePath))
                    foreach(var line in File.ReadAllLines(FilePath))
                    {
                        if(String.IsNullOrWhiteSpace(line) || line.StartsWith("#")) continue;
                        var parts=line.Split('\\t');
                        for(int i=0;i<parts.Length;i++) parts[i]=parts[i].Trim();
                        if(parts.Length>=2 && parts[0].Length>0) list.Add(parts);
                        else if(parts.Length==1 && parts[0].Length>0) list.Add(new[]{parts[0],""});
                    }
            }catch { }
            return list;
        }
        internal static void Add(string name,string path)
        {
            string n=(name ?? "").Trim(), t=(path ?? "").Trim();
            if(n.Length==0) return;
            var list=Entries();
            foreach(var r in list)
                if(String.Equals(r[0],n,StringComparison.OrdinalIgnoreCase) &&
                   String.Equals(r[1],t,StringComparison.OrdinalIgnoreCase)) return;
            if(list.Count>=100) return;
            list.Add(new[]{n,t,DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss")});
            try
            {
                var lines=new List<string> { "# GMJ Recovery Pro - programas encerrados pelo PC lento (nome, caminho e data separados por TAB)." };
                foreach(var r in list) lines.Add(r[0]+"\\t"+r[1]+"\\t"+(r.Length>2?r[2]:""));
                File.WriteAllLines(FilePath,lines.ToArray());
            }catch { }
        }
    }""")

    # Campos novos do Study: retornos de vilao, motivos da nota,
    # dados da maquina e a nota em si.
    text = edit(text,
        "        internal readonly List<OptionalItem> Optional = new List<OptionalItem>();",
        """        internal readonly List<OptionalItem> Optional = new List<OptionalItem>();
        internal readonly List<VillainReturn> VillainReturns = new List<VillainReturn>();
        internal readonly List<string> HealthReasons = new List<string>();
        internal string CpuModel, SystemDiskKind;
        internal int CpuCores;
        internal double? RamTotalGiB;
        internal int? HealthScore;""")

    text = edit(text,
        '        internal static string Count(int? n) { return n.HasValue ? n.Value.ToString() : "n/d"; }',
        """        internal static string Count(int? n) { return n.HasValue ? n.Value.ToString() : "n/d"; }
        // 1.7.0 (item 3d): one-line machine summary for the window
        // header and the report. Missing data stays explicit.
        internal string MachineSummary
        {
            get
            {
                var parts=new List<string>();
                if(!String.IsNullOrEmpty(CpuModel)) parts.Add(CpuModel.Length>52?CpuModel.Substring(0,52):CpuModel);
                if(CpuCores>0) parts.Add(CpuCores+" núcleos lógicos");
                if(RamTotalGiB.HasValue) parts.Add("RAM total "+Num(RamTotalGiB," GiB"));
                parts.Add("Disco do sistema: "+(String.IsNullOrEmpty(SystemDiskKind)?"não identificado":SystemDiskKind));
                return String.Join(" · ",parts.ToArray());
            }
        }""")

    # Diagnostico: achado do vilao que voltou + nota de saude, antes
    # da ordenacao final dos achados. Formula da nota documentada.
    text = edit(text,
        "            var sorted=Findings.OrderByDescending(x=>x.Level).ToArray();",
        """            if (VillainReturns.Count>0)
                foreach(var v in VillainReturns)
                    Add(2,"Programa encerrado voltou",v.Name+" voltou a executar depois de encerrado pelo PC lento."+
                        (v.NameOnly?" (confirmado pelo nome; o caminho não pôde ser lido)":""),
                        "Relançado por: "+v.Source+". Desative a fonte (inicialização, serviço ou tarefa) para ele não voltar.");
            // ---- 1.7.0 (item 3d): health score 0-100. Formula:
            // start at 100; -30 when the average CPU is >= 85% over
            // the readings; -20 when the last measured boot took
            // >= 300 s; -20 when free RAM is under 20% (average use
            // above 80%); disk verdict: -30 on alert (Danger), -10
            // when the verdict could not be confirmed; floor at 0.
            {
                int score=100; HealthReasons.Clear();
                if (Cpu.HasValue && Cpu.Value>=85) { score-=30; HealthReasons.Add("CPU média de "+Num(Cpu,"%")+" nas leituras (-30)"); }
                if (BootSeconds.HasValue && BootSeconds.Value>=300) { score-=20; HealthReasons.Add("último início de "+Num(BootSeconds," s")+" (-20)"); }
                if (Ram.HasValue && Ram.Value>80) { score-=20; HealthReasons.Add("memória livre abaixo de 20% ("+Num(100-Ram.Value,"%")+" livre) (-20)"); }
                if (Danger) { score-=30; HealthReasons.Add("veredito do disco em alerta (-30)"); }
                else if (!DiskVerified) { score-=10; HealthReasons.Add("veredito do disco não confirmado (-10)"); }
                if (score<0) score=0;
                HealthScore=score;
                Add(score<60?1:0,"Nota de saúde da máquina",score+" de 100",
                    HealthReasons.Count>0 ? "Descontos: "+String.Join("; ",HealthReasons.ToArray())+"." :
                    "Sem descontos: CPU, início, memória e disco dentro do esperado nesta medição.");
            }
            var sorted=Findings.OrderByDescending(x=>x.Level).ToArray();""")

    # Relatorio: linha da maquina logo apos a linha de abertura.
    text = edit(text,
        '            yield return label+"  |  "+Computer+"  |  "+Started.ToString("dd/MM/yyyy HH:mm:ss")+"  |  "+Data.Count+" amostras";',
        """            yield return label+"  |  "+Computer+"  |  "+Started.ToString("dd/MM/yyyy HH:mm:ss")+"  |  "+Data.Count+" amostras";
            yield return "Máquina: "+MachineSummary;""")
    return text


# ------------------------------------------ 3c: sondagem (Perf-Windows)
def fix_windows_optional(text):
    text = edit(text,
        "Startup(s); Services(s);",
        "Startup(s); Services(s); Optional(s);")

    text = edit(text,
        "        // Listing only: bounded walk of the user profile, largest files kept.",
        r"""        // ---- 1.7.0 (item 3c): Task Scheduler state via schtasks.
        // 1 = enabled, 0 = disabled, -1 = not found / not readable.
        // The stored task XML carries <Enabled>false</Enabled> when
        // the task is disabled; anything else counts as enabled.
        internal static int TaskState(string path)
        {
            try
            {
                var psi=new ProcessStartInfo("schtasks.exe","/Query /TN \""+path+"\" /XML") { UseShellExecute=false, CreateNoWindow=true, RedirectStandardOutput=true, RedirectStandardError=true };
                using(var p=Process.Start(psi))
                {
                    string xml=p.StandardOutput.ReadToEnd().Replace("\0","");
                    if(!p.WaitForExit(15000)) { try{p.Kill();}catch{} return -1; }
                    if(p.ExitCode!=0) return -1;
                    return System.Text.RegularExpressions.Regex.IsMatch(xml,@"<Enabled>\s*false\s*</Enabled>",
                        System.Text.RegularExpressions.RegexOptions.IgnoreCase)?0:1;
                }
            }catch { return -1; }
        }
        internal static bool SetTaskEnabled(string path,bool enable)
        {
            try
            {
                var psi=new ProcessStartInfo("schtasks.exe","/Change /TN \""+path+"\" "+(enable?"/Enable":"/Disable")) { UseShellExecute=false, CreateNoWindow=true, RedirectStandardOutput=true, RedirectStandardError=true };
                using(var p=Process.Start(psi))
                {
                    p.StandardOutput.ReadToEnd();
                    if(!p.WaitForExit(15000)) { try{p.Kill();}catch{} return false; }
                    return p.ExitCode==0;
                }
            }catch { return false; }
        }
        static void OptionalService(Study s,string id,string name,string display,string detail,bool safe)
        {
            var item=new OptionalItem { Id=id, Kind="svcd", Name=name, Display=display, Detail=detail, Safe=safe, Selected=safe };
            try
            {
                using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\"+name,false))
                {
                    if(key==null) return;
                    int start=Convert.ToInt32(key.GetValue("Start",2));
                    string target=ParseTarget(Convert.ToString(key.GetValue("ImagePath")));
                    // Same Central/personal protection screen as the
                    // other lists, before anything is offered.
                    item.Protected=Study.CentralProtected(name,target) || Study.CentralProtected(display,target);
                    item.PersonalProtected=!item.Protected && PersonalProtection.IsProtected(name,target);
                    item.Available=start!=4;
                }
            }catch { return; }
            s.Optional.Add(item);
        }
        // ---- 1.7.0 (item 3c): the dispensable Windows services, the
        // compatibility telemetry task and the OneDrive autostart.
        // Read-only probe: current start type, task state and Run
        // entry only. Changes happen in Adjustments.ApplyOptional,
        // after the user confirms the review.
        internal static void Optional(Study s)
        {
            OptionalService(s,"diagtrack","DiagTrack","DiagTrack · Experiência do Usuário Conectado e Telemetria","desativar e parar o serviço de telemetria do Windows",true);
            OptionalService(s,"sysmain","SysMain","SysMain · pré-carga de programas","desativar o serviço (a pré-carga pode pesar em PC fraco)",false);
            OptionalService(s,"wsearch","WSearch","Windows Search · indexação","desativar a indexação — a busca de arquivos fica mais lenta",false);
            var task=new OptionalItem { Id="appraiser", Kind="task",
                Name=@"\Microsoft\Windows\Application Experience\Microsoft Compatibility Appraiser",
                Display="Tarefa de telemetria de compatibilidade · CompatTelRunner",
                Detail="desabilitar a tarefa agendada Microsoft Compatibility Appraiser", Safe=true, Selected=true };
            task.Protected=Study.CentralProtected(task.Name,task.Name);
            int taskState=TaskState(task.Name);
            if(taskState==1 || task.Protected) { task.Available=taskState==1; s.Optional.Add(task); }
            try
            {
                using(var key=Registry.CurrentUser.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\Run",false))
                {
                    string cmd=key==null?null:Convert.ToString(key.GetValue("OneDrive"));
                    if(!String.IsNullOrWhiteSpace(cmd))
                    {
                        string target=ParseTarget(cmd);
                        var od=new OptionalItem { Id="onedrive", Kind="reg", Name="OneDrive", Hive="HKCU",
                            KeyPath=@"SOFTWARE\Microsoft\Windows\CurrentVersion\Run",
                            Display="OneDrive · inicialização automática",
                            Detail="remover da inicialização (continua instalado e abre quando você quiser)", Safe=true, Selected=true };
                        od.Protected=Study.CentralProtected("OneDrive",target);
                        od.PersonalProtected=!od.Protected && PersonalProtection.IsProtected("OneDrive",target);
                        od.Available=true;
                        s.Optional.Add(od);
                    }
                }
            }catch { }
        }
        // Listing only: bounded walk of the user profile, largest files kept.""")
    return text


# ------------------ 3d: maquina, detetive e reagendamento (Perf-Windows)
def fix_windows_3d(text):
    # Context ganha a sondagem da maquina e o detetive, depois das
    # listas que o detetive consulta (inicializacao e servicos).
    text = edit(text,
        "            Startup(s); Services(s); Optional(s);",
        """            Startup(s); Services(s); Optional(s);
            Machine(s); VillainCheck(s);""")

    # Machine + VillainCheck + TaskSource dentro de WindowsProbe,
    # logo antes do comentario da listagem de arquivos grandes.
    text = edit(text,
        "        // Listing only: bounded walk of the user profile, largest files kept.",
        r"""        // ---- 1.7.0 (item 3d): machine data for the diagnosis
        // header and the report: CPU model, logical cores, total RAM
        // and the kind of the system disk (MSFT_PhysicalDisk
        // MediaType/BusType of the boot disk). Anything unreadable
        // stays honest ("não identificado"), never guessed.
        static void Machine(Study s)
        {
            s.CpuCores=Environment.ProcessorCount;
            try
            {
                Query(@"root\cimv2","SELECT Name FROM Win32_Processor",
                    delegate(ManagementObject o) { if(String.IsNullOrEmpty(s.CpuModel)) s.CpuModel=(Convert.ToString(o["Name"]) ?? "").Trim(); });
            }catch { }
            try
            {
                Query(@"root\cimv2","SELECT TotalPhysicalMemory FROM Win32_ComputerSystem",
                    delegate(ManagementObject o) { try { s.RamTotalGiB=Convert.ToDouble(o["TotalPhysicalMemory"])/1073741824.0; } catch { } });
            }catch { }
            try
            {
                int boot=-1;
                Query(@"root\Microsoft\Windows\Storage","SELECT Number FROM MSFT_Disk WHERE IsBoot=TRUE",
                    delegate(ManagementObject d) { try { boot=Convert.ToInt32(d["Number"]); } catch { } });
                if(boot>=0)
                    Query(@"root\Microsoft\Windows\Storage","SELECT DeviceId,MediaType,BusType FROM MSFT_PhysicalDisk",
                        delegate(ManagementObject d) {
                            try
                            {
                                if(Convert.ToInt32(d["DeviceId"])!=boot) return;
                                int mt=d["MediaType"]==null?-1:Convert.ToInt32(d["MediaType"]);
                                int bt=d["BusType"]==null?-1:Convert.ToInt32(d["BusType"]);
                                s.SystemDiskKind= bt==17 ? "NVMe" : mt==4 ? "SSD" : mt==3 ? "HD" : "não identificado";
                            }catch { }
                        });
            }catch { }
            if(String.IsNullOrEmpty(s.SystemDiskKind)) s.SystemDiskKind="não identificado";
        }
        // ---- 1.7.0 (item 3d): the detective. For every villain in
        // the registry, check whether the same executable is running
        // again; when it is, look for who relaunched it among the
        // probed startup entries, the probed services and the
        // scheduled-task files. No source found = "fonte não
        // identificada", never invented.
        static string TaskSource(string exePath,string fileName)
        {
            try
            {
                string dir=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System),"Tasks");
                if(!Directory.Exists(dir)) return null;
                foreach(var pass in new[]{exePath,fileName})
                {
                    if(String.IsNullOrEmpty(pass) || pass.Length<4) continue;
                    foreach(var f in Directory.GetFiles(dir,"*",SearchOption.AllDirectories))
                    {
                        try { if(File.ReadAllText(f).IndexOf(pass,StringComparison.OrdinalIgnoreCase)>=0)
                            return "tarefa agendada "+f.Substring(dir.Length).TrimStart(Path.DirectorySeparatorChar); } catch { }
                    }
                }
            }catch { }
            return null;
        }
        internal static void VillainCheck(Study s)
        {
            try
            {
                foreach(var reg in VillainRegistry.Entries())
                {
                    string name=reg[0], path=reg.Length>1?reg[1]:"";
                    bool running=false, nameOnly=false;
                    try
                    {
                        foreach(var p in Process.GetProcessesByName(name))
                            using(p)
                            {
                                string pp=null;
                                try { pp=p.MainModule.FileName; } catch { }
                                if(pp==null) { nameOnly=true; running=true; }
                                else if(path.Length==0 || String.Equals(pp,path,StringComparison.OrdinalIgnoreCase)) running=true;
                            }
                    }catch { }
                    if(!running) continue;
                    string source=null;
                    var se=s.StartupItems.FirstOrDefault(e=>path.Length>0 && String.Equals(e.Target,path,StringComparison.OrdinalIgnoreCase));
                    if(se!=null) source="inicialização ("+se.Location+": "+se.Name+")";
                    if(source==null)
                    {
                        var sv=s.Services.FirstOrDefault(x=>path.Length>0 && String.Equals(x.Path,path,StringComparison.OrdinalIgnoreCase));
                        if(sv!=null) source="serviço "+sv.Display;
                    }
                    if(source==null && path.Length>0) source=TaskSource(path,Path.GetFileName(path));
                    s.VillainReturns.Add(new VillainReturn { Name=name, Path=path,
                        Source=source ?? "fonte não identificada", NameOnly=nameOnly });
                }
            }catch { }
        }
        // Listing only: bounded walk of the user profile, largest files kept.""")

    # Classe Reanalysis no fim do arquivo, fora de WindowsProbe:
    # tarefas via XML (sem aspas aninhadas), marcador pos-reinicio e
    # a metade local da reanalise semanal.
    text = edit(text,
        """                s.Large.AddRange(found.OrderByDescending(x=>x.Size).Take(10));
            }catch { }
        }
    }
}""",
        r"""                s.Large.AddRange(found.OrderByDescending(x=>x.Size).Take(10));
            }catch { }
        }
    }

    // ---- 1.7.0 (item 3d): re-measurement scheduling. The one-shot
    // task (GMJ-170-Reanalise) relaunches the app at the next logon
    // with GMJ170_REANALISE=1 (via a small .cmd beside the data) and
    // deletes itself; the Window consumes the marker and shows the
    // before/after. The weekly task (GMJ-170-ReanaliseSemanal) runs
    // only the silent local half (helper PowerShell calling
    // Window.RunWeeklySummary); delivering that summary to the
    // Central is the Central queue's half and is NOT done here.
    // Tasks are created from XML to avoid nested-quote command lines.
    internal static class Reanalysis
    {
        internal const string OnceTask="GMJ-170-Reanalise";
        internal const string WeeklyTask="GMJ-170-ReanaliseSemanal";
        internal static string DataDir { get { string d=Environment.GetEnvironmentVariable("GMJ_UNIVERSAL_DATA"); return String.IsNullOrEmpty(d)?AppDomain.CurrentDomain.BaseDirectory:d; } }
        internal static string ReportDir { get { return Path.Combine(DataDir,"Relatorios"); } }
        internal static string MarkerFile { get { return Path.Combine(DataDir,"GMJ-PC-Lento-Reanalise.txt"); } }
        static string OnceCmd { get { return Path.Combine(DataDir,"GMJ-PC-Lento-Reanalise.cmd"); } }
        static string ExePath
        {
            get
            {
                string e=Environment.GetEnvironmentVariable("GMJ_UNIVERSAL_EXE");
                if(!String.IsNullOrEmpty(e) && File.Exists(e)) return e;
                string c=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"GMJ-Recovery-Pro.exe");
                return File.Exists(c)?c:null;
            }
        }
        static bool RunCmd(string file,string args,int waitMs)
        {
            try
            {
                var psi=new ProcessStartInfo(file,args) { UseShellExecute=false, CreateNoWindow=true, RedirectStandardOutput=true, RedirectStandardError=true };
                using(var p=Process.Start(psi)) { p.StandardOutput.ReadToEnd(); if(!p.WaitForExit(waitMs)) { try{p.Kill();}catch{} return false; } return p.ExitCode==0; }
            }catch { return false; }
        }
        static string XmlEsc(string t) { return (t ?? "").Replace("&","&amp;").Replace("<","&lt;").Replace(">","&gt;"); }
        static string TaskXml(string description,string triggers,string command)
        {
            return "<?xml version=\"1.0\" encoding=\"UTF-16\"?>\r\n"+
              "<Task version=\"1.2\" xmlns=\"http://schemas.microsoft.com/windows/2004/02/mit/task\">"+
              "<RegistrationInfo><Description>"+XmlEsc(description)+"</Description></RegistrationInfo>"+
              "<Triggers>"+triggers+"</Triggers>"+
              "<Principals><Principal id=\"Author\"><LogonType>InteractiveToken</LogonType><RunLevel>HighestAvailable</RunLevel></Principal></Principals>"+
              "<Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><Enabled>true</Enabled><ExecutionTimeLimit>PT0S</ExecutionTimeLimit></Settings>"+
              "<Actions Context=\"Author\"><Exec><Command>"+XmlEsc(command)+"</Command></Exec></Actions></Task>";
        }
        static bool CreateTask(string name,string xml,string fileTag)
        {
            string xmlFile=Path.Combine(DataDir,"GMJ-170-"+fileTag+".xml");
            try
            {
                Directory.CreateDirectory(DataDir);
                File.WriteAllText(xmlFile,xml,Encoding.Unicode);
                return RunCmd("schtasks.exe","/Create /TN \""+name+"\" /XML \""+xmlFile+"\" /F",20000);
            }catch { return false; }
            finally { try{File.Delete(xmlFile);}catch{} }
        }
        // One-shot post-restart re-measurement: persist the reference
        // metrics, write the launcher .cmd and create the ONLOGON
        // task. Any failure is only logged; nothing else is touched.
        internal static bool Schedule(Study s,Action<string> log)
        {
            try
            {
                Directory.CreateDirectory(DataDir);
                var inv=System.Globalization.CultureInfo.InvariantCulture;
                Func<double?,string> num=v=>v.HasValue?v.Value.ToString("R",inv):"";
                var lines=new List<string> {
                    "Finished="+s.Finished.ToString("o",inv),
                    "Cpu="+num(s.Cpu), "Ram="+num(s.Ram), "Available="+num(s.Available),
                    "Active="+num(s.Active), "Latency="+num(s.Latency), "Free="+num(s.Free),
                    "BootSeconds="+num(s.BootSeconds) };
                File.WriteAllLines(MarkerFile,lines.ToArray());
                string exe=ExePath;
                if(exe==null) { log("Reanálise após reiniciar: não foi possível localizar o GMJ-Recovery-Pro.exe; nada foi agendado."); try{File.Delete(MarkerFile);}catch{} return false; }
                File.WriteAllText(OnceCmd,"@echo off\r\nset GMJ170_REANALISE=1\r\nstart \"\" \""+exe+"\"\r\nschtasks /Delete /TN \""+OnceTask+"\" /F >nul 2>&1\r\n",Encoding.Default);
                string xml=TaskXml("GMJ Recovery Pro - reanalise do PC lento apos reiniciar (tarefa unica)",
                    "<LogonTrigger><Enabled>true</Enabled></LogonTrigger>",OnceCmd);
                if(!CreateTask(OnceTask,xml,"Reanalise")) { log("Reanálise após reiniciar: o Windows não aceitou a tarefa única; nada foi agendado."); try{File.Delete(MarkerFile);}catch{} return false; }
                log("Reanálise após reiniciar agendada: na próxima entrada, o PC lento reabre sozinho, mostra o antes/depois e a tarefa se apaga.");
                return true;
            }catch { log("Reanálise após reiniciar: não foi possível agendar."); return false; }
        }
        internal static Study LoadMarker()
        {
            try
            {
                if(!File.Exists(MarkerFile)) return null;
                var map=new Dictionary<string,string>();
                foreach(var line in File.ReadAllLines(MarkerFile))
                { int i=line.IndexOf('='); if(i>0) map[line.Substring(0,i)]=line.Substring(i+1); }
                var inv=System.Globalization.CultureInfo.InvariantCulture;
                Func<string,double?> get=delegate(string k) { string t; double v; return map.TryGetValue(k,out t) && Double.TryParse(t,System.Globalization.NumberStyles.Float,inv,out v) ? (double?)v : null; };
                var s=new Study();
                string ft; DateTime f;
                if(map.TryGetValue("Finished",out ft) && DateTime.TryParse(ft,inv,System.Globalization.DateTimeStyles.RoundtripKind,out f)) s.Finished=f;
                s.Cpu=get("Cpu"); s.Ram=get("Ram"); s.Available=get("Available"); s.Active=get("Active");
                s.Latency=get("Latency"); s.Free=get("Free"); s.BootSeconds=get("BootSeconds");
                return s;
            }catch { return null; }
        }
        internal static void ConsumeMarker()
        {
            try{File.Delete(MarkerFile);}catch{}
            try{File.Delete(OnceCmd);}catch{}
            RunCmd("schtasks.exe","/Delete /TN \""+OnceTask+"\" /F",15000);
        }
        internal static bool WeeklyEnabled() { return WindowsProbe.TaskState("\\"+WeeklyTask)>=0; }
        // Weekly silent re-analysis, local half: copy the Perf
        // sources next to a generated helper script (the payload only
        // exists extracted while the app runs) and create the weekly
        // task that runs the helper every Monday at 08:00.
        internal static bool EnableWeekly(Action<string> log)
        {
            string[] names={"Perf-Diagnosis.cs","Perf-Windows.cs","Perf-TempItem.cs","Perf-Adjustments.cs","Perf-Window.cs"};
            string srcDir=null;
            foreach(var cand in new[]{Environment.CurrentDirectory,AppDomain.CurrentDomain.BaseDirectory})
                if(File.Exists(Path.Combine(cand,names[0]))) { srcDir=cand; break; }
            if(srcDir==null) { log("Reanálise semanal: os componentes não foram localizados neste modo de execução; não foi possível ativar."); return false; }
            try
            {
                string dir=Path.Combine(DataDir,"GMJ-PC-Lento-Reanalise");
                Directory.CreateDirectory(dir);
                foreach(var n in names) File.Copy(Path.Combine(srcDir,n),Path.Combine(dir,n),true);
                string script="$ErrorActionPreference='Continue'\r\n$env:GMJ_UNIVERSAL_DATA='"+DataDir.Replace("'","''")+"'\r\n"+
                    "try{\r\n $sources=@(foreach($n in @('Diagnosis','Windows','TempItem','Adjustments','Window')){Join-Path $PSScriptRoot ('Perf-'+$n+'.cs')})\r\n"+
                    " Add-Type -Path $sources -ReferencedAssemblies @('System.dll','System.Core.dll','System.Drawing.dll','System.Windows.Forms.dll','System.Management.dll','System.Xml.dll')\r\n"+
                    " [void][GMJ.Performance.Window]::RunWeeklySummary()\r\n}catch{}\r\n";
                File.WriteAllText(Path.Combine(dir,"GMJ-PC-Lento-ReanaliseSemanal.ps1"),script,Encoding.UTF8);
                string cmd=Path.Combine(dir,"GMJ-PC-Lento-ReanaliseSemanal.cmd");
                File.WriteAllText(cmd,"@echo off\r\npowershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File \"%~dp0GMJ-PC-Lento-ReanaliseSemanal.ps1\"\r\n",Encoding.ASCII);
                var monday=DateTime.Today.AddDays(((int)DayOfWeek.Monday-(int)DateTime.Today.DayOfWeek+7)%7);
                if(monday<=DateTime.Today) monday=monday.AddDays(7);
                string trigger="<CalendarTrigger><StartBoundary>"+monday.ToString("yyyy-MM-dd")+"T08:00:00</StartBoundary><Enabled>true</Enabled>"+
                    "<ScheduleByWeek><WeeksInterval>1</WeeksInterval><DaysOfWeek><Monday /></DaysOfWeek></ScheduleByWeek></CalendarTrigger>";
                string xml=TaskXml("GMJ Recovery Pro - reanalise semanal silenciosa do PC lento",trigger,cmd);
                if(!CreateTask(WeeklyTask,xml,"ReanaliseSemanal")) { log("Reanálise semanal: o Windows não aceitou a tarefa; não foi possível ativar."); return false; }
                log("Reanálise semanal ativada: toda segunda às 08:00 o PC lento mede em silêncio e salva o resumo em Relatorios (Reanalise-<data>.txt).");
                return true;
            }catch { log("Reanálise semanal: não foi possível ativar."); return false; }
        }
        internal static void DisableWeekly(Action<string> log)
        {
            RunCmd("schtasks.exe","/Delete /TN \""+WeeklyTask+"\" /F",15000);
            log("Reanálise semanal desativada.");
        }
    }
}""")
    return text


# ----------------------------------- 3c: aplicacao/desfazer (ajustes)
def fix_adjustments_optional(text):
    # ApplyOptional + RunHidden, inseridos antes de ScheduleRestart.
    # O diario guarda o valor ORIGINAL de cada item: "svcd" (inicio
    # anterior do servico), "task" (estava habilitada) e "reg" (valor
    # Run do OneDrive, o mesmo registro das entradas de inicializacao,
    # entao o desfazer existente ja o restaura).
    text = edit(text,
        "        void ScheduleRestart(Action<string> log)",
        r"""        static bool RunHidden(string file,string args)
        {
            try
            {
                var psi=new ProcessStartInfo(file,args) { UseShellExecute=false, CreateNoWindow=true, RedirectStandardOutput=true, RedirectStandardError=true };
                using(var p=Process.Start(psi)) { p.StandardOutput.ReadToEnd(); if(!p.WaitForExit(15000)) { try{p.Kill();}catch{} return false; } return p.ExitCode==0; }
            }catch { return false; }
        }
        // 1.7.0 (item 3c): apply the confirmed dispensable-Windows
        // items. Every change journals its ORIGINAL value first, so
        // Desfazer ajustes (all or per item) restores exactly it.
        void ApplyOptional(Study s,Action<string> log)
        {
            foreach(var item in s.Optional.Where(x=>x.Action && x.Selected))
            {
                try
                {
                    if(item.Kind=="svcd")
                    {
                        bool done=false;
                        using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\"+item.Name,true))
                        {
                            if(key==null) { log(item.Display+" · serviço não encontrado."); continue; }
                            int start=Convert.ToInt32(key.GetValue("Start",2));
                            if(start==4) { log(item.Display+" · já está desativado."); continue; }
                            key.SetValue("Start",4,RegistryValueKind.DWord);
                            lock(gate) journal.Add(new[]{"svcd",item.Name,start.ToString()});
                            done=true;
                            log(item.Display+" · serviço desativado (não inicia com o Windows).");
                        }
                        if(done && item.Id=="diagtrack")
                            log(RunHidden("sc.exe","stop DiagTrack")?"DiagTrack · serviço parado agora.":
                                "DiagTrack · não foi possível parar agora; ele já não inicia no próximo início.");
                    }
                    else if(item.Kind=="task")
                    {
                        int state=WindowsProbe.TaskState(item.Name);
                        if(state==0) { log(item.Display+" · tarefa já desabilitada."); continue; }
                        if(state<0) { log(item.Display+" · tarefa não encontrada."); continue; }
                        if(!WindowsProbe.SetTaskEnabled(item.Name,false)) { log(item.Display+" · sem permissão para desabilitar a tarefa."); continue; }
                        lock(gate) journal.Add(new[]{"task",item.Name,"1"});
                        log(item.Display+" · tarefa desabilitada.");
                    }
                    else if(item.Kind=="reg")
                    {
                        var root=item.Hive=="HKLM"?Registry.LocalMachine:Registry.CurrentUser;
                        using(var key=root.OpenSubKey(item.KeyPath,true))
                        {
                            if(key==null) { log(item.Display+" · chave de inicialização não encontrada."); continue; }
                            string current=Convert.ToString(key.GetValue(item.Name));
                            if(current==null) { log(item.Display+" · entrada já removida."); continue; }
                            key.DeleteValue(item.Name,false);
                            lock(gate) journal.Add(new[]{"reg",item.Hive,item.KeyPath,item.Name,current});
                            log(item.Display+" · removido da inicialização automática.");
                        }
                    }
                }catch { log(item.Display+" · não foi possível alterar (permissão ou item em uso)."); }
            }
            SaveJournal();
        }
        void ScheduleRestart(Action<string> log)""")

    # Nomes legiveis dos novos registros na tela de desfazer por item.
    text = edit(text,
        '            if(r[0]=="svc" && r.Length>=2) return "Serviço de atualizador: "+r[1]+" (início volta ao valor anterior)";',
        """            if(r[0]=="svc" && r.Length>=2) return "Serviço de atualizador: "+r[1]+" (início volta ao valor anterior)";
            if(r[0]=="svcd" && r.Length>=2) return "Serviço do Windows desativado: "+r[1]+" (início volta ao valor anterior)";
            if(r[0]=="task" && r.Length>=2) return "Tarefa agendada desabilitada: "+Path.GetFileName(r[1])+" (volta a ficar habilitada)";""")

    # Desfazer geral (UndoPermanent): ramos "svcd" e "task" apos o
    # ramo "svc". O "svcd" so restaura se o inicio ainda for 4 (o
    # valor que este programa gravou) - nunca sobrescreve escolha
    # posterior do usuario, como no restante do diario.
    text = edit(text,
        r"""                    else if(r[0]=="svc")
                    {
                        using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\"+r[1],true))
                        {
                            int now=Convert.ToInt32(key.GetValue("Start",3));
                            if(now==3) { key.SetValue("Start",Int32.Parse(r[2]),RegistryValueKind.DWord); log(r[1]+" · tipo de início do serviço restaurado."); }
                            else { log(r[1]+" · o tipo de início mudou depois; restauração ignorada."); failed.Add(r); }
                        }
                    }""",
        r"""                    else if(r[0]=="svc")
                    {
                        using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\"+r[1],true))
                        {
                            int now=Convert.ToInt32(key.GetValue("Start",3));
                            if(now==3) { key.SetValue("Start",Int32.Parse(r[2]),RegistryValueKind.DWord); log(r[1]+" · tipo de início do serviço restaurado."); }
                            else { log(r[1]+" · o tipo de início mudou depois; restauração ignorada."); failed.Add(r); }
                        }
                    }
                    else if(r[0]=="svcd")
                    {
                        using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\"+r[1],true))
                        {
                            int now=Convert.ToInt32(key.GetValue("Start",4));
                            if(now==4) { int orig=Int32.Parse(r[2]); key.SetValue("Start",orig,RegistryValueKind.DWord); log(r[1]+" · tipo de início do serviço restaurado."); if(orig==2) RunHidden("sc.exe","start "+r[1]); }
                            else { log(r[1]+" · o tipo de início mudou depois; restauração ignorada."); failed.Add(r); }
                        }
                    }
                    else if(r[0]=="task")
                    {
                        int state=WindowsProbe.TaskState(r[1]);
                        if(state==1) { log("Tarefa de telemetria · já está habilitada."); }
                        else if(state==0 && WindowsProbe.SetTaskEnabled(r[1],true)) { log("Tarefa de telemetria · habilitada de novo."); }
                        else { log("Tarefa de telemetria · não foi possível confirmar a restauração."); failed.Add(r); }
                    }""")

    # Desfazer por item (UndoOne): os mesmos ramos, no estilo retorno.
    text = edit(text,
        r"""                else if(r[0]=="svc")
                {
                    using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\"+r[1],true))
                    {
                        int now=Convert.ToInt32(key.GetValue("Start",3));
                        if(now==3) { key.SetValue("Start",Int32.Parse(r[2]),RegistryValueKind.DWord); log(r[1]+" · tipo de início do serviço restaurado."); return true; }
                        log(r[1]+" · o tipo de início mudou depois; restauração ignorada."); return false;
                    }
                }""",
        r"""                else if(r[0]=="svc")
                {
                    using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\"+r[1],true))
                    {
                        int now=Convert.ToInt32(key.GetValue("Start",3));
                        if(now==3) { key.SetValue("Start",Int32.Parse(r[2]),RegistryValueKind.DWord); log(r[1]+" · tipo de início do serviço restaurado."); return true; }
                        log(r[1]+" · o tipo de início mudou depois; restauração ignorada."); return false;
                    }
                }
                else if(r[0]=="svcd")
                {
                    using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\"+r[1],true))
                    {
                        int now=Convert.ToInt32(key.GetValue("Start",4));
                        if(now==4) { int orig=Int32.Parse(r[2]); key.SetValue("Start",orig,RegistryValueKind.DWord); log(r[1]+" · tipo de início do serviço restaurado."); if(orig==2) RunHidden("sc.exe","start "+r[1]); return true; }
                        log(r[1]+" · o tipo de início mudou depois; restauração ignorada."); return false;
                    }
                }
                else if(r[0]=="task")
                {
                    int state=WindowsProbe.TaskState(r[1]);
                    if(state==1) { log("Tarefa de telemetria · já está habilitada."); return true; }
                    if(state==0 && WindowsProbe.SetTaskEnabled(r[1],true)) { log("Tarefa de telemetria · habilitada de novo."); return true; }
                    log("Tarefa de telemetria · não foi possível habilitar de novo."); return false;
                }""")

    # Assinatura e despacho do Apply.
    text = edit(text,
        "internal void Apply(Study s,bool priority,bool power,bool clean,bool startup,bool services,bool restart,CancellationToken token,Action<string> log)",
        "internal void Apply(Study s,bool priority,bool power,bool clean,bool startup,bool services,bool optional,bool restart,CancellationToken token,Action<string> log)")
    text = edit(text,
        "            if(services && s.CanFixServices && !token.IsCancellationRequested) ApplyServices(s,log);",
        """            if(services && s.CanFixServices && !token.IsCancellationRequested) ApplyServices(s,log);
            if(optional && s.CanFixOptional && !token.IsCancellationRequested) ApplyOptional(s,log);""")
    return text


# --------------------- 3d: encerrar vilao e remover entrada (ajustes)
def fix_adjustments_3d(text):
    text = edit(text,
        '        [DllImport("kernel32.dll")] static extern uint GetPriorityClass(SafeProcessHandle process);',
        """        [DllImport("kernel32.dll")] static extern uint GetPriorityClass(SafeProcessHandle process);
        [DllImport("kernel32.dll")] static extern bool TerminateProcess(SafeProcessHandle process,uint exitCode);""")

    # KillVillain + RemoveStartupEntry antes de ScheduleRestart (a
    # 3c ja inseriu RunHidden/ApplyOptional nesse mesmo ponto).
    text = edit(text,
        "        void ScheduleRestart(Action<string> log)",
        r"""        // ---- 1.7.0 (item 3d): end the top CPU process on demand.
        // Essential Windows processes are never offered nor ended.
        static readonly string[] VillainNever={"system","csrss","smss","wininit","winlogon","services","lsass","svchost","dwm","explorer"};
        internal static bool VillainExcluded(string name)
        {
            return VillainNever.Contains(name ?? "",StringComparer.OrdinalIgnoreCase);
        }
        // Ends the measured process NOW (the window confirmed with
        // the user first). Identity is re-verified against the
        // measured start ticks, so a reused PID is never killed; the
        // full path is resolved and both protection screens (Central
        // and personal) are applied to it before anything ends.
        internal bool KillVillain(App a,Action<string> log,out string path)
        {
            path=null;
            if(a==null) return false;
            if(a.Id<=4 || VillainExcluded(a.Name)) { log(a.Display+" · processo essencial do Windows; o PC lento não o encerra."); return false; }
            try
            {
                using(var h=Programs.OpenProcess(0x1001,false,a.Id))
                {
                    long ticks;
                    if(!Fits(h,a,out ticks)) { log(a.Display+" · o processo mudou desde a medição; analise de novo antes de encerrar."); return false; }
                    var sb=new StringBuilder(1024); int length=sb.Capacity;
                    if(QueryFullProcessImageName(h,0,sb,ref length)) path=sb.ToString();
                    if(Study.CentralProtected(a.Name,path)) { log(a.Display+" · protegido (Central GMJ/Agente CPD); sem ação."); return false; }
                    if(PersonalProtection.IsProtected(a.Name,path)) { log(a.Display+" · protegido por você; sem ação."); return false; }
                    if(!TerminateProcess(h,1)) { log(a.Display+" · não foi possível encerrar (permissão)."); return false; }
                }
                log(a.Display+" · processo encerrado agora.");
                VillainRegistry.Add(a.Name,path);
                return true;
            }catch { log(a.Display+" · não foi possível encerrar."); return false; }
        }
        // Removes ONE startup entry through the same journal records
        // as ApplyStartup, so Desfazer ajustes restores it exactly.
        internal void RemoveStartupEntry(StartupEntry e,Action<string> log)
        {
            try
            {
                if(e.Kind=="registro")
                {
                    var root=e.Hive=="HKLM"?Registry.LocalMachine:Registry.CurrentUser;
                    using(var key=root.OpenSubKey(e.KeyPath,true))
                    {
                        if(key==null) { log(e.Name+" · chave de inicialização não encontrada."); return; }
                        string current=Convert.ToString(key.GetValue(e.Name));
                        if(current==null) { log(e.Name+" · entrada já removida."); return; }
                        key.DeleteValue(e.Name,false);
                        lock(gate) journal.Add(new[]{"reg",e.Hive,e.KeyPath,e.Name,current});
                        log(e.Name+" · removida da inicialização (registrado para desfazer).");
                    }
                }
                else if(e.Kind=="pasta" && !String.IsNullOrEmpty(e.FilePath) && File.Exists(e.FilePath))
                {
                    string dir=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"GMJ-PC-Lento-Backup");
                    Directory.CreateDirectory(dir);
                    string dest=Path.Combine(dir,Path.GetFileName(e.FilePath));
                    if(File.Exists(dest)) dest=Path.Combine(dir,Guid.NewGuid().ToString("N")+"-"+Path.GetFileName(e.FilePath));
                    File.Move(e.FilePath,dest);
                    lock(gate) journal.Add(new[]{"lnk",dest,e.FilePath});
                    log(e.Name+" · atalho movido da inicialização (cópia guardada para desfazer).");
                }
            }catch { log(e.Name+" · não foi possível remover da inicialização."); }
            SaveJournal();
        }
        void ScheduleRestart(Action<string> log)""")
    return text


# --------------------------------------------- 3c: revisao (Perf-Window)
def fix_window_optional(text):
    text = edit(text,
        "        sealed class Choice { public bool Priority,Plan,Files,Startup,Services,Restart; }",
        "        sealed class Choice { public bool Priority,Plan,Files,Startup,Services,Optional,Restart; }")

    text = edit(text,
        "tuning.Apply(original,c.Priority,c.Plan,c.Files,c.Startup,c.Services,c.Restart,token,AddLog);",
        "tuning.Apply(original,c.Priority,c.Plan,c.Files,c.Startup,c.Services,c.Optional,c.Restart,token,AddLog);")

    text = edit(text,
        """                var startBoxes=new List<CheckBox>();var svcBoxes=new List<CheckBox>();
                var startRows=new List<Control>();var svcRows=new List<Control>();""",
        """                var startBoxes=new List<CheckBox>();var svcBoxes=new List<CheckBox>();var optBoxes=new List<CheckBox>();
                var startRows=new List<Control>();var svcRows=new List<Control>();var optRows=new List<Control>();""")

    # A nova secao entra na mesma revisao, depois de Servicos e antes
    # da opcao de reinicializacao, no mesmo padrao das secoes irmas.
    text = edit(text,
        '                var reboot=Option("Agendar a reinicialização do Windows em 60 minutos (há uma pendente). Dá para cancelar depois com shutdown /a.",false);',
        """                if(latest.Optional.Any(x=>x.Action || x.Protected || x.PersonalProtected))
                {
                    var h=Caption(11,true);h.Dock=DockStyle.None;h.Size=new Size(560,26);
                    h.Text="Serviços dispensáveis do Windows — marque os que serão desativados:";optRows.Add(h);
                    foreach(var v in latest.Optional)
                    {
                        if(v.Protected || v.PersonalProtected)
                        {
                            var t=Caption(9,false);t.Dock=DockStyle.None;t.Size=new Size(560,30);
                            t.Text=v.Display+"  ·  "+(v.Protected?"protegido (Central GMJ/Agente CPD)":"protegido por você")+" — sem ação";
                            optRows.Add(t);continue;
                        }
                        if(!v.Action)continue;
                        var item=v;
                        var cb=Option(item.Display+" · "+item.Detail,item.Selected);cb.Tag=item;
                        cb.CheckedChanged+=delegate{item.Selected=cb.Checked;};
                        optRows.Add(cb);optBoxes.Add(cb);
                    }
                }
                var reboot=Option("Agendar a reinicialização do Windows em 60 minutos (há uma pendente). Dá para cancelar depois com shutdown /a.",false);""")

    text = edit(text,
        "                foreach(var c in svcRows)panel.Controls.Add(c);",
        """                foreach(var c in svcRows)panel.Controls.Add(c);
                foreach(var c in optRows)panel.Controls.Add(c);""")

    text = edit(text,
        "                markSafe.Click+=delegate{foreach(var b in startBoxes)b.Checked=true;foreach(var b in svcBoxes)b.Checked=true;};",
        "                markSafe.Click+=delegate{foreach(var b in startBoxes)b.Checked=true;foreach(var b in svcBoxes)b.Checked=true;foreach(var b in optBoxes){var it=(OptionalItem)b.Tag;if(it!=null)b.Checked=it.Safe;}};")
    text = edit(text,
        "                unmark.Click+=delegate{foreach(var b in startBoxes)b.Checked=false;foreach(var b in svcBoxes)b.Checked=false;};",
        "                unmark.Click+=delegate{foreach(var b in startBoxes)b.Checked=false;foreach(var b in svcBoxes)b.Checked=false;foreach(var b in optBoxes)b.Checked=false;};")

    text = edit(text,
        """                EventHandler update=delegate { ok.Enabled=(latest.Candidates.Count>0 && priority.Checked) ||
                    (latest.ChangePlan && energy.Checked) || (latest.CanClean && files.Checked) ||
                    (latest.CanFixStartup && startBoxes.Any(b=>b.Checked)) || (latest.CanFixServices && svcBoxes.Any(b=>b.Checked)) ||
                    (latest.Pending && reboot.Checked); };""",
        """                EventHandler update=delegate { ok.Enabled=(latest.Candidates.Count>0 && priority.Checked) ||
                    (latest.ChangePlan && energy.Checked) || (latest.CanClean && files.Checked) ||
                    (latest.CanFixStartup && startBoxes.Any(b=>b.Checked)) || (latest.CanFixServices && svcBoxes.Any(b=>b.Checked)) ||
                    (latest.CanFixOptional && optBoxes.Any(b=>b.Checked)) ||
                    (latest.Pending && reboot.Checked); };""")

    text = edit(text,
        """                Begin(latest.Target,new Choice { Priority=latest.Candidates.Count>0 && priority.Checked,
                    Plan=latest.ChangePlan && energy.Checked,Files=latest.CanClean && files.Checked,
                    Startup=latest.CanFixStartup && startBoxes.Any(b=>b.Checked),Services=latest.CanFixServices && svcBoxes.Any(b=>b.Checked),
                    Restart=latest.Pending && reboot.Checked });""",
        """                Begin(latest.Target,new Choice { Priority=latest.Candidates.Count>0 && priority.Checked,
                    Plan=latest.ChangePlan && energy.Checked,Files=latest.CanClean && files.Checked,
                    Startup=latest.CanFixStartup && startBoxes.Any(b=>b.Checked),Services=latest.CanFixServices && svcBoxes.Any(b=>b.Checked),
                    Optional=latest.CanFixOptional && optBoxes.Any(b=>b.Checked),
                    Restart=latest.Pending && reboot.Checked });""")
    return text


# -------------------------------------------------- 3d: janela (Perf-Window)
def fix_window_3d(text):
    # Campos novos: o botao do vilao e a caixa da reanalise semanal
    # vivem num Panel da aba Programas (fora dos FlowLayoutPanels
    # contados pelo teste de integracao: a contagem segue 12).
    text = edit(text,
        "        readonly Adjustments tuning=new Adjustments();",
        """        readonly Adjustments tuning=new Adjustments();
        readonly Button villain=Btn("Encerrar vilão agora",true);
        readonly CheckBox weekly=new CheckBox { Text="Reanalisar toda semana (segunda, 08:00) e salvar o resumo em Relatorios",AutoSize=true,UseMnemonic=false };
        App villainApp;
        bool reanalysisLoaded,weeklyGuard;""")

    text = edit(text,
        """            var appPage=Page("  Programas  ");
            var note=Caption(9,false);note.Dock=DockStyle.Bottom;note.Height=48;
            note.Text="Maiores consumos por processo. Ordene clicando nos números do cabeçalho. E/S inclui arquivos, dispositivos e rede. A RAM residente pode ser compartilhada.";
            appPage.Controls.Add(apps);appPage.Controls.Add(note);""",
        """            var appPage=Page("  Programas  ");
            var note=Caption(9,false);note.Dock=DockStyle.Bottom;note.Height=48;
            note.Text="Maiores consumos por processo. Ordene clicando nos números do cabeçalho. E/S inclui arquivos, dispositivos e rede. A RAM residente pode ser compartilhada.";
            appPage.Controls.Add(apps);appPage.Controls.Add(note);
            var appBar=new Panel { Dock=DockStyle.Bottom,Height=84 };
            villain.Location=new Point(0,2);villain.Visible=false;
            villain.Click+=delegate{KillVillainFlow();};
            appBar.Controls.Add(villain);
            weekly.Location=new Point(0,44);
            weeklyGuard=true;weekly.Checked=Reanalysis.WeeklyEnabled();weeklyGuard=false;
            weekly.CheckedChanged+=delegate{WeeklyToggle();};
            appBar.Controls.Add(weekly);
            appPage.Controls.Add(appBar);""")

    # Consumo do marcador pos-reinicio no construtor: so quando o
    # aplicativo foi relancado pela tarefa unica (GMJ170_REANALISE=1).
    text = edit(text,
        """            FormClosed+=delegate{timer.Dispose();work.Dispose();if(cancel!=null)cancel.Dispose();};
            Buttons();""",
        """            FormClosed+=delegate{timer.Dispose();work.Dispose();if(cancel!=null)cancel.Dispose();};
            if(Environment.GetEnvironmentVariable("GMJ170_REANALISE")=="1")
            {
                var stub=Reanalysis.LoadMarker();
                if(stub!=null) { original=stub; reanalysisLoaded=true; }
                Reanalysis.ConsumeMarker();
            }
            Buttons();""")

    text = edit(text,
        "            fix.Enabled=idle && !consumed && !tuning.Active && latest!=null && latest.CanAct && !Adjustments.Stale(latest,DateTime.Now);",
        """            fix.Enabled=idle && !consumed && !tuning.Active && latest!=null && latest.CanAct && !Adjustments.Stale(latest,DateTime.Now);
            villain.Enabled=idle && villainApp!=null;""")

    # Cabecalho: dados da maquina vao para a barra de titulo.
    text = edit(text,
        "            title.Text=s.Title; title.ForeColor=s.Danger?Red:Ink;reason.Text=s.MainReason;",
        """            title.Text=s.Title; title.ForeColor=s.Danger?Red:Ink;reason.Text=s.MainReason;
            Text="PC lento   |   "+s.MachineSummary+"   |   GMJ Recovery Pro";""")

    # Vilao da medicao: maior CPU elegivel (fora os essenciais do
    # Windows e os protegidos da Central, pelo nome; o caminho real
    # e conferido de novo no clique, em Adjustments.KillVillain).
    text = edit(text,
        """            apps.ClearSelection();
            RefreshReport();""",
        """            apps.ClearSelection();
            var v=s.Apps.Where(a=>a.Id>4 && a.Cpu>=5 && !Adjustments.VillainExcluded(a.Name) && !Study.CentralProtected(a.Name,"")).OrderByDescending(a=>a.Cpu).FirstOrDefault();
            villainApp=v;
            villain.Visible=v!=null;
            if(v!=null) villain.Text="Encerrar vilão agora: "+v.Name+"  ·  CPU "+Study.Num(v.Cpu,"%");
            RefreshReport();""")

    # Complete: o marcador pos-reinicio nao pode ser sobrescrito
    # pela referencia anterior (que nesta abertura e nula).
    text = edit(text,
        "                if(!correcting && !tuning.Active) original=latest;",
        "                if(!correcting && !tuning.Active && !reanalysisLoaded) original=latest;")

    # Complete: via pos-reinicio mostra o comparativo; correcao
    # concluida oferece agendar a medicao pos-reinicio.
    text = edit(text,
        """                if(correcting) { tabs.SelectedIndex=2; }
                else tabs.SelectedIndex=0;""",
        """                if(correcting) { tabs.SelectedIndex=2; }
                else tabs.SelectedIndex=0;
                if(reanalysisLoaded) { tabs.SelectedIndex=2; status.Text="Reanálise após o reinício concluída. Compare o antes e o depois nesta aba."; reanalysisLoaded=false; }
                else if(correcting) OfferReanalysis();""")

    # Metodos novos, antes de ShowPersonalProtection.
    text = edit(text,
        "        void ShowPersonalProtection()",
        r"""        // 1.7.0 (item 3d): after a correction, offer the one-shot
        // post-restart re-measurement. Nothing is scheduled without
        // this explicit Sim.
        void OfferReanalysis()
        {
            try
            {
                if(latest==null) return;
                if(MessageBox.Show(this,"Correção aplicada. Quer medir de novo depois de reiniciar o Windows?\n\nO GMJ cria uma tarefa única (GMJ-170-Reanalise) que, na próxima entrada, reabre o PC lento direto nesta análise, mostra o antes/depois e se apaga sozinha.","Medir de novo após reiniciar",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return;
                if(Reanalysis.Schedule(latest,AddLog))
                    status.Text="Reanálise agendada: reinicie o Windows quando puder; o PC lento reabre sozinho na próxima entrada.";
                else
                    status.Text="Não foi possível agendar a reanálise. Você pode medir de novo manualmente depois de reiniciar.";
                RefreshReport();
            }catch { }
        }
        // 1.7.0 (item 3d): end the measured top CPU consumer, after
        // an explicit confirmation; in the same gesture, offer to
        // remove its startup entry through the undo journal.
        void KillVillainFlow()
        {
            var v=villainApp;
            if(v==null || latest==null) return;
            if(MessageBox.Show(this,"Encerrar agora o programa "+v.Name+" (PID "+v.Id+")?\n\nEle foi o maior consumo de CPU nesta medição ("+Study.Num(v.Cpu,"%")+" em média). Trabalho não salvo nesse programa pode se perder.","Encerrar vilão agora",MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return;
            string path;
            if(!tuning.KillVillain(v,AddLog,out path))
            { status.Text="Não foi possível encerrar o vilão. Confira Antes e depois."; RefreshReport(); Buttons(); return; }
            status.Text=v.Name+" encerrado. Faça uma nova análise para medir o efeito.";
            if(!String.IsNullOrEmpty(path))
            {
                var entries=latest.StartupItems.Where(e=>!e.Protected && !e.PersonalProtected &&
                    String.Equals(e.Target,path,StringComparison.OrdinalIgnoreCase)).ToList();
                if(entries.Count>0 && MessageBox.Show(this,"Também remover "+v.Name+" da inicialização do Windows?\n\nA remoção fica registrada e pode ser desfeita em Desfazer ajustes.","Remover da inicialização",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes)
                    foreach(var e in entries) tuning.RemoveStartupEntry(e,AddLog);
            }
            RefreshReport(); Buttons();
        }
        void WeeklyToggle()
        {
            if(weeklyGuard) return;
            if(weekly.Checked)
            {
                if(Reanalysis.EnableWeekly(AddLog))
                    status.Text="Reanálise semanal ativada: toda segunda às 08:00, com o resumo salvo em Relatorios.";
                else { weeklyGuard=true; weekly.Checked=false; weeklyGuard=false; status.Text="Não foi possível ativar a reanálise semanal. Confira Antes e depois."; }
            }
            else { Reanalysis.DisableWeekly(AddLog); status.Text="Reanálise semanal desativada."; }
            RefreshReport();
        }
        // 1.7.0 (item 3d): silent weekly re-analysis, the local
        // half. The weekly task calls this through PowerShell; it
        // never opens a window and saves the summary (health score,
        // machine data, top consumers, returned villains) to
        // Relatorios/Reanalise-<data>.txt in the data folder.
        // Delivering the summary to the Central is the other half
        // (Central queue) and is intentionally not done here.
        public static string RunWeeklySummary()
        {
            try
            {
                using(var cts=new CancellationTokenSource(TimeSpan.FromSeconds(300)))
                {
                    var s=WindowsProbe.Run(12,cts.Token,delegate(int n,string t) { });
                    var sb=new System.Text.StringBuilder();
                    sb.AppendLine("GMJ Recovery Pro 1.7.0  |  PC lento — reanálise semanal");
                    sb.AppendLine(s.Computer+"  |  "+DateTime.Now.ToString("dd/MM/yyyy HH:mm:ss"));
                    sb.AppendLine("Máquina: "+s.MachineSummary);
                    sb.AppendLine("Nota de saúde: "+(s.HealthScore.HasValue?s.HealthScore.Value+" de 100":"n/d"));
                    foreach(var r in s.HealthReasons) sb.AppendLine("  - "+r);
                    sb.AppendLine("CPU média: "+Study.Num(s.Cpu,"%")+"  ·  RAM em uso: "+Study.Num(s.Ram,"%")+"  ·  Disco ativo: "+Study.Num(s.Active,"%")+"  ·  Último início: "+Study.Num(s.BootSeconds," s"));
                    sb.AppendLine("Maiores consumos de CPU:");
                    foreach(var a in s.Apps.OrderByDescending(x=>x.Cpu).Take(5))
                        sb.AppendLine("  "+a.Name+" (PID "+a.Id+")  CPU "+Study.Num(a.Cpu,"%")+"  RAM "+Study.Num(a.MiB," MiB"));
                    foreach(var v in s.VillainReturns)
                        sb.AppendLine("Vilão que voltou: "+v.Name+" — relançado por: "+v.Source);
                    string dir=Reanalysis.ReportDir;
                    Directory.CreateDirectory(dir);
                    string file=Path.Combine(dir,"Reanalise-"+DateTime.Now.ToString("yyyyMMdd-HHmmss")+".txt");
                    File.WriteAllText(file,sb.ToString(),System.Text.Encoding.UTF8);
                    return file;
                }
            }catch { return null; }
        }
        void ShowPersonalProtection()""")
    return text


# --------------------- 3e/3f: temperatura, duplicadas, evolucao (diag.)
def fix_diagnosis_3ef(text):
    # Campos novos do Study, logo apos a nota de saude (item 3d).
    text = edit(text,
        "        internal int? HealthScore;",
        """        internal int? HealthScore;
        // 1.7.0 (item 3e): CPU temperature in Celsius when the
        // hardware exposes a plausible sensor; null = unavailable
        // on this machine (never estimated).
        internal double? CpuTemp;
        // 1.7.0 (item 3f): BIOS serial (the history key), the
        // duplicate-tool categories found, and this machine's best
        // previous record for the evolution comparison.
        internal string BiosSerial;
        internal readonly List<string> Duplicates = new List<string>();
        internal int? HistoryBestScore;
        internal double? HistoryBestBoot, HistoryBestCpu;
        internal string HistoryBestDate;
        internal bool HistoryWorse;""")

    # Desconto da temperatura na formula da nota (documentado):
    # >= 90 C tira 20; 75-89 C tira 10; indisponivel nao tira nada
    # e nao entra nos motivos.
    text = edit(text,
        """                if (Danger) { score-=30; HealthReasons.Add("veredito do disco em alerta (-30)"); }
                else if (!DiskVerified) { score-=10; HealthReasons.Add("veredito do disco não confirmado (-10)"); }""",
        """                if (Danger) { score-=30; HealthReasons.Add("veredito do disco em alerta (-30)"); }
                else if (!DiskVerified) { score-=10; HealthReasons.Add("veredito do disco não confirmado (-10)"); }
                if (CpuTemp.HasValue && CpuTemp.Value>=90) { score-=20; HealthReasons.Add("temperatura do processador em "+Num(CpuTemp," °C")+" (-20)"); }
                else if (CpuTemp.HasValue && CpuTemp.Value>=75) { score-=10; HealthReasons.Add("temperatura do processador em "+Num(CpuTemp," °C")+" (-10)"); }""")

    # Achados novos depois da nota e antes da ordenacao final:
    # temperatura (some no relatorio via Findings), ferramentas
    # duplicadas (nivel revisar) e a evolucao da propria maquina.
    text = edit(text,
        """            }
            var sorted=Findings.OrderByDescending(x=>x.Level).ToArray();""",
        """            }
            // ---- 1.7.0 (itens 3e/3f): temperature, duplicate tools
            // and this machine's own evolution as findings.
            if (CpuTemp.HasValue)
                Add(CpuTemp.Value>=90?2:CpuTemp.Value>=75?1:0,"Temperatura do processador",Num(CpuTemp," °C"),
                    CpuTemp.Value>=90 ? "Muito quente: confira cooler, poeira e pasta térmica. Calor faz o processador reduzir o clock e a máquina fica lenta." :
                    CpuTemp.Value>=75 ? "Acima do confortável sob carga: vale conferir ventilação e poeira." :
                    "Dentro do esperado nesta medição.");
            else
                Add(0,"Temperatura do processador","não disponível nesta máquina",
                    "Este hardware não expõe o sensor de temperatura ao Windows pelas vias consultadas (zonas térmicas ACPI/WMI e monitores de hardware). Nenhum número foi estimado.");
            if (Duplicates.Count>0)
                Add(1,"Ferramentas duplicadas",String.Join("; ",Duplicates.ToArray()),
                    "Duas ferramentas da mesma categoria disputam CPU e memória o tempo todo. Mantenha uma só por categoria — a decisão é sua; o GMJ só aponta.");
            if (HistoryBestScore.HasValue && HealthScore.HasValue)
            {
                string note="Nota hoje "+HealthScore.Value+" · melhor registro "+HistoryBestScore.Value+" ("+HistoryBestDate+")"+
                    " · início hoje "+Num(BootSeconds," s")+" × melhor "+Num(HistoryBestBoot," s")+
                    " · CPU hoje "+Num(Cpu,"%")+" × melhor "+Num(HistoryBestCpu,"%");
                HistoryWorse=HistoryBestScore.Value-HealthScore.Value>=20;
                if (HistoryWorse) note+=" · piorou desde "+HistoryBestDate;
                Add(HistoryWorse?1:0,"Evolução desta máquina",note,
                    HistoryWorse ? "A nota caiu 20 pontos ou mais desde o melhor registro desta mesma máquina. Compare o que mudou de lá para cá (programas novos, inicialização, disco)." :
                    "Comparação com o melhor registro anterior desta mesma máquina (mesmo número de série), gravado pelo PC lento.");
            }
            var sorted=Findings.OrderByDescending(x=>x.Level).ToArray();""")
    return text


# --------------------- 3e/3f: sondagem nova (Perf-Windows)
def fix_windows_3ef(text):
    # A cadeia de sondagem ganha temperatura, duplicadas e a
    # leitura do historico, depois da maquina (a serie vem dela).
    text = edit(text,
        """            Startup(s); Services(s); Optional(s);
            Machine(s); VillainCheck(s);""",
        """            Startup(s); Services(s); Optional(s);
            Machine(s); VillainCheck(s);
            Temperature(s); Duplicates(s); HistoryRead(s);""")

    # Serie do BIOS dentro de Machine(): e a chave do historico.
    # Series de preenchedor ("To be filled", "Default string") sao
    # tratadas como indisponiveis.
    text = edit(text,
        '            if(String.IsNullOrEmpty(s.SystemDiskKind)) s.SystemDiskKind="não identificado";',
        """            try
            {
                Query(@"root\\cimv2","SELECT SerialNumber FROM Win32_BIOS",
                    delegate(ManagementObject o) { try { string sn=(Convert.ToString(o["SerialNumber"]) ?? "").Trim();
                        if(sn.Length>0 && sn.IndexOf("To be filled",StringComparison.OrdinalIgnoreCase)<0 &&
                           sn.IndexOf("Default string",StringComparison.OrdinalIgnoreCase)<0) s.BiosSerial=sn; } catch { } });
            }catch { }
            if(String.IsNullOrEmpty(s.SystemDiskKind)) s.SystemDiskKind="não identificado";""")

    # Cada estudo concluido grava a propria linha no historico.
    text = edit(text,
        "            cancel.ThrowIfCancellationRequested();study.Finished=DateTime.Now;study.Diagnose();",
        """            cancel.ThrowIfCancellationRequested();study.Finished=DateTime.Now;study.Diagnose();
            HistoryWrite(study);""")

    # Metodos novos dentro de WindowsProbe, antes da listagem de
    # arquivos grandes.
    text = edit(text,
        "        // Listing only: bounded walk of the user profile, largest files kept.",
        r"""        // ---- 1.7.0 (item 3e): CPU temperature. Windows has no
        // single official route, so try, in order: (1) the ACPI
        // thermal zones (root\wmi; CurrentTemperature is in tenths
        // of Kelvin) and (2) the OpenHardwareMonitor /
        // LibreHardwareMonitor sensor trees, CPU/Core/Package
        // temperature sensors only. Only plausible values
        // (0-110 C) are kept; nothing is ever estimated.
        static void Temperature(Study s)
        {
            try
            {
                Query(@"root\wmi","SELECT CurrentTemperature FROM MSAcpi_ThermalZoneTemperature",
                    delegate(ManagementObject o) {
                        try { if(s.CpuTemp.HasValue) return;
                            double c=Convert.ToDouble(o["CurrentTemperature"])/10.0-273.15;
                            if(c>0 && c<=110) s.CpuTemp=c; } catch { }
                    });
            }catch { }
            if(s.CpuTemp.HasValue) return;
            foreach(var ns in new[]{@"root\OpenHardwareMonitor",@"root\LibreHardwareMonitor"})
            {
                try
                {
                    Query(ns,"SELECT Name,SensorType,Value FROM Sensor",
                        delegate(ManagementObject o) {
                            try { if(s.CpuTemp.HasValue) return;
                                if(!String.Equals(Convert.ToString(o["SensorType"]),"Temperature",StringComparison.OrdinalIgnoreCase)) return;
                                string nm=Convert.ToString(o["Name"]) ?? "";
                                if(nm.IndexOf("CPU",StringComparison.OrdinalIgnoreCase)<0 &&
                                   nm.IndexOf("Core",StringComparison.OrdinalIgnoreCase)<0 &&
                                   nm.IndexOf("Package",StringComparison.OrdinalIgnoreCase)<0) return;
                                double v=Convert.ToDouble(o["Value"]);
                                if(v>0 && v<=110) s.CpuTemp=v; } catch { }
                        });
                }catch { }
                if(s.CpuTemp.HasValue) return;
            }
        }
        // ---- 1.7.0 (item 3f): duplicate tool detector. Crosses
        // the probed running programs, services and startup
        // entries in two categories (remote access, file cloud),
        // plus the antivirus products registered in
        // root\SecurityCenter2. Two or more tools in one category
        // are listed in Study.Duplicates (Diagnose shows them at
        // the "revisar" level). It only points; nothing changes.
        static void Duplicates(Study s)
        {
            try
            {
                var hay=new List<string>();
                foreach(var a in s.Apps) hay.Add(a.Name);
                foreach(var v in s.Services) { hay.Add(v.Name); hay.Add(v.Display); hay.Add(v.Path); }
                foreach(var e in s.StartupItems) { hay.Add(e.Name); hay.Add(e.Target); }
                string all=String.Join("\n",hay.ToArray());
                // Per category: rows of { category, display, tokens separated by | }.
                string[][][] cats={
                    new[]{ new[]{"Acesso remoto","AnyDesk","anydesk"}, new[]{"Acesso remoto","TeamViewer","teamviewer"},
                           new[]{"Acesso remoto","ASUSTOR EZ Connect","aeasyconnect|ez connect|asustor"},
                           new[]{"Acesso remoto","Mesh Agent","meshagent|mesh agent"}, new[]{"Acesso remoto","RustDesk","rustdesk"},
                           new[]{"Acesso remoto","Splashtop","splashtop"}, new[]{"Acesso remoto","VNC","realvnc|tightvnc|ultravnc|winvnc"} },
                    new[]{ new[]{"Nuvem de arquivos","OneDrive","onedrive"}, new[]{"Nuvem de arquivos","Google Drive","googledrive|google drive|drivefs"},
                           new[]{"Nuvem de arquivos","Dropbox","dropbox"}, new[]{"Nuvem de arquivos","ExpanDrive","expandrive"},
                           new[]{"Nuvem de arquivos","MEGA","megasync"}, new[]{"Nuvem de arquivos","iCloud","icloud"} }
                };
                foreach(var tools in cats)
                {
                    string label=tools[0][0]; var found=new List<string>();
                    foreach(var t in tools)
                        foreach(var token in t[2].Split('|'))
                            if(all.IndexOf(token,StringComparison.OrdinalIgnoreCase)>=0) { found.Add(t[1]); break; }
                    if(found.Count>=2) s.Duplicates.Add(label+": "+String.Join(", ",found.ToArray()));
                }
                var av=new List<string>();
                try { Query(@"root\SecurityCenter2","SELECT displayName FROM AntiVirusProduct",
                    delegate(ManagementObject o) { try { string n=(Convert.ToString(o["displayName"]) ?? "").Trim();
                        if(n.Length>0 && !av.Contains(n)) av.Add(n); } catch { } }); }catch { }
                if(av.Count>=2) s.Duplicates.Add("Antivírus: "+String.Join(", ",av.ToArray()));
            }catch { }
        }
        // ---- 1.7.0 (item 3f): this machine's own evolution. Each
        // finished study appends one TAB-separated line to
        // GMJ-PC-Lento-Historico.txt beside the undo journal:
        // date, computer, BIOS serial, score, boot seconds, avg
        // CPU. The comparison only uses records with the SAME
        // serial; no readable serial, no history at all.
        internal static string HistoryFile { get { return Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"GMJ-PC-Lento-Historico.txt"); } }
        static void HistoryRead(Study s)
        {
            try
            {
                if(String.IsNullOrEmpty(s.BiosSerial) || !File.Exists(HistoryFile)) return;
                int? best=null; double? bestBoot=null,bestCpu=null; string bestDate=null;
                foreach(var line in File.ReadAllLines(HistoryFile))
                {
                    if(String.IsNullOrWhiteSpace(line) || line.StartsWith("#")) continue;
                    var p=line.Split('\t'); if(p.Length<6) continue;
                    if(!String.Equals(p[2].Trim(),s.BiosSerial,StringComparison.OrdinalIgnoreCase)) continue;
                    int sc; if(!Int32.TryParse(p[3],out sc)) continue;
                    double bt,cp; var inv=System.Globalization.CultureInfo.InvariantCulture;
                    bool hasBt=Double.TryParse(p[4],System.Globalization.NumberStyles.Float,inv,out bt);
                    bool hasCp=Double.TryParse(p[5],System.Globalization.NumberStyles.Float,inv,out cp);
                    if(!best.HasValue || sc>best.Value)
                    { best=sc; bestDate=p[0]; bestBoot=hasBt && bt>0 ? (double?)bt : null; bestCpu=hasCp ? (double?)cp : null; }
                }
                if(best.HasValue) { s.HistoryBestScore=best; s.HistoryBestDate=bestDate; s.HistoryBestBoot=bestBoot; s.HistoryBestCpu=bestCpu; }
            }catch { }
        }
        internal static void HistoryWrite(Study s)
        {
            try
            {
                if(String.IsNullOrEmpty(s.BiosSerial) || !s.HealthScore.HasValue) return;
                var inv=System.Globalization.CultureInfo.InvariantCulture;
                var lines=new List<string>();
                if(File.Exists(HistoryFile)) lines.AddRange(File.ReadAllLines(HistoryFile));
                else lines.Add("# GMJ Recovery Pro - historico do PC lento por maquina (data, computador, serie, nota, inicio s, CPU %; separados por TAB).");
                Func<double?,string> num=v=>v.HasValue?v.Value.ToString("R",inv):"";
                lines.Add(DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss")+"\t"+s.Computer+"\t"+s.BiosSerial+"\t"+s.HealthScore.Value+"\t"+num(s.BootSeconds)+"\t"+num(s.Cpu));
                if(lines.Count>201) lines.RemoveRange(1,lines.Count-201);
                File.WriteAllLines(HistoryFile,lines.ToArray());
            }catch { }
        }
        // ---- 1.7.0 (item 3f): "O que é isso?" — read-only
        // identification of a process or service executable:
        // publisher, description and product from the file
        // version block, plus the Authenticode signature when
        // one can be read (signer + chain when it builds). When
        // the signature cannot be verified, it says so.
        internal static string ItemDescribe(string display,string path,string name)
        {
            var sb=new StringBuilder();
            sb.AppendLine("Nome: "+(String.IsNullOrEmpty(display)?(name ?? ""):display));
            if(String.IsNullOrEmpty(path))
            { sb.AppendLine("Caminho: não pôde ser lido (o processo pode ter encerrado ou o acesso foi negado)."); return sb.ToString(); }
            sb.AppendLine("Caminho: "+path);
            bool any=false;
            try
            {
                var vi=FileVersionInfo.GetVersionInfo(path);
                if(!String.IsNullOrEmpty(vi.CompanyName)) { sb.AppendLine("Editor: "+vi.CompanyName); any=true; }
                if(!String.IsNullOrEmpty(vi.FileDescription)) { sb.AppendLine("Descrição: "+vi.FileDescription); any=true; }
                if(!String.IsNullOrEmpty(vi.ProductName)) { sb.AppendLine("Produto: "+vi.ProductName); any=true; }
            }catch { }
            if(!any) sb.AppendLine("Editor/descrição: o arquivo não informa.");
            sb.AppendLine(ItemSignature(path));
            return sb.ToString();
        }
        static string ItemSignature(string path)
        {
            try
            {
                var cert=System.Security.Cryptography.X509Certificates.X509Certificate.CreateFromSignedFile(path);
                string signer;
                try { signer=cert.Subject; } catch { signer="(signatário não identificado)"; }
                try
                {
                    var c2=new System.Security.Cryptography.X509Certificates.X509Certificate2(cert);
                    var chain=new System.Security.Cryptography.X509Certificates.X509Chain();
                    chain.ChainPolicy.RevocationMode=System.Security.Cryptography.X509Certificates.X509RevocationMode.NoCheck;
                    bool ok=chain.Build(c2);
                    return "Assinatura digital: presente — "+signer+" — cadeia "+(ok?"confiável.":"não confirmada neste computador.");
                }
                catch { return "Assinatura digital: presente — "+signer+" — confiança não verificada."; }
            }
            catch { return "Assinatura digital: sem assinatura (ou não foi possível verificar)."; }
        }
        // Listing only: bounded walk of the user profile, largest files kept.""")
    return text


# --------------------- 3e/3f: janela (Perf-Window)
def fix_window_3ef(text):
    # A faixa de metricas passa de 4 para 5 cartoes (todos Labels;
    # a contagem de 12 botoes da janela principal nao muda).
    text = edit(text,
        "        readonly Label[] meters=new Label[4];",
        "        readonly Label[] meters=new Label[5];")
    text = edit(text,
        "            var strip=new TableLayoutPanel { Dock=DockStyle.Fill,ColumnCount=4,RowCount=1,Margin=new Padding(0,4,0,8) };",
        "            var strip=new TableLayoutPanel { Dock=DockStyle.Fill,ColumnCount=5,RowCount=1,Margin=new Padding(0,4,0,8) };")
    text = edit(text,
        """            for(int i=0;i<4;i++)
            {
                strip.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,25));""",
        """            for(int i=0;i<5;i++)
            {
                strip.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,20));""")

    # Campos novos: o botao "O que e isso?" e a bandeira da
    # varredura do Defender apos a correcao.
    text = edit(text,
        "        bool reanalysisLoaded,weeklyGuard;",
        """        bool reanalysisLoaded,weeklyGuard;
        bool defenderAfter;
        readonly Button whatIs=Btn("O que é isso?",false);""")

    # A barra da aba Programas ganha uma terceira linha com o
    # botao "O que e isso?" (Panel proprio, fora dos
    # FlowLayoutPanels contados: a contagem segue 12).
    text = edit(text,
        "            var appBar=new Panel { Dock=DockStyle.Bottom,Height=84 };",
        "            var appBar=new Panel { Dock=DockStyle.Bottom,Height=124 };")
    text = edit(text,
        "            appBar.Controls.Add(weekly);",
        """            appBar.Controls.Add(weekly);
            whatIs.Location=new Point(0,84);
            whatIs.Click+=delegate{ShowWhatIs();};
            appBar.Controls.Add(whatIs);
            var whatHint=new Label { Location=new Point(215,88),Size=new Size(600,30),Font=new Font("Segoe UI",9f),ForeColor=Ink,UseMnemonic=false,
                Text="Selecione um programa da lista e clique em O que é isso? para ver editor, assinatura e caminho do arquivo." };
            appBar.Controls.Add(whatHint);""")

    text = edit(text,
        "            villain.Enabled=idle && villainApp!=null;",
        """            villain.Enabled=idle && villainApp!=null;
            whatIs.Enabled=idle && latest!=null;""")

    # Cartao da temperatura ao lado de CPU/RAM/Disco.
    text = edit(text,
        '            Meter(3,"Espaço livre",Study.Num(s.Free," GiB"),s.LowSpace);',
        """            Meter(3,"Espaço livre",Study.Num(s.Free," GiB"),s.LowSpace);
            Meter(4,"Temperatura CPU",s.CpuTemp.HasValue?Study.Num(s.CpuTemp," °C"):"não disponível",s.CpuTemp.HasValue && s.CpuTemp.Value>=75);""")

    text = edit(text,
        """                string[] names={"Processador","Memória","Disco ativo","Espaço livre"};
                for(int i=0;i<4;i++)meters[i].Text=names[i]+"\\nA medir";""",
        """                string[] names={"Processador","Memória","Disco ativo","Espaço livre","Temperatura"};
                for(int i=0;i<5;i++)meters[i].Text=names[i]+"\\nA medir";""")

    # A grade de programas guarda o App em cada linha (Tag), para
    # o "O que e isso?" saber de quem se trata.
    text = edit(text,
        "            foreach(var a in s.Top()) apps.Rows.Add(a.Display,a.Cpu,a.MiB,a.Io,(double)a.Seen);",
        "            foreach(var a in s.Top()) { int ri=apps.Rows.Add(a.Display,a.Cpu,a.MiB,a.Io,(double)a.Seen); apps.Rows[ri].Tag=a; }")

    # "O que e isso?" tambem por servico, na revisao (ao lado de
    # "Nunca mexer", que ja existia por linha).
    text = edit(text,
        "                        row.Controls.Add(cb);row.Controls.Add(keep);svcRows.Add(row);svcBoxes.Add(cb);",
        """                        var info=Btn("O que é isso?",false);
                        info.Click+=delegate{MessageBox.Show(d,WindowsProbe.ItemDescribe(item.Display,item.Path,item.Name),"O que é isso?",MessageBoxButtons.OK,MessageBoxIcon.Information);};
                        row.Controls.Add(cb);row.Controls.Add(keep);row.Controls.Add(info);svcRows.Add(row);svcBoxes.Add(cb);""")

    # Varredura do Defender: opcao DESMARCADA na revisao.
    text = edit(text,
        "                if(latest.Pending) panel.Controls.Add(reboot);",
        """                var defender=Option("Rodar a varredura rápida do Microsoft Defender ao final (MpCmdRun). Pode demorar alguns minutos; o resultado entra no relatório. Se o Defender estiver desativado por outra política, isso fica apenas registrado.",false);
                panel.Controls.Add(defender);
                if(latest.Pending) panel.Controls.Add(reboot);""")
    text = edit(text,
        "                    (latest.Pending && reboot.Checked); };",
        "                    (latest.Pending && reboot.Checked) || defender.Checked; };")
    text = edit(text,
        "                priority.CheckedChanged+=update;energy.CheckedChanged+=update;files.CheckedChanged+=update;reboot.CheckedChanged+=update;",
        "                priority.CheckedChanged+=update;energy.CheckedChanged+=update;files.CheckedChanged+=update;reboot.CheckedChanged+=update;defender.CheckedChanged+=update;")

    # OK da revisao: so o Defender marcado roda a varredura na
    # hora (sem ciclo de correcao); com correcoes junto, a
    # varredura roda ao fim, via bandeira consumida em Complete.
    text = edit(text,
        "                Begin(latest.Target,new Choice { Priority=latest.Candidates.Count>0 && priority.Checked,",
        """                bool anyFix=(latest.Candidates.Count>0 && priority.Checked) || (latest.ChangePlan && energy.Checked) || (latest.CanClean && files.Checked) ||
                    (latest.CanFixStartup && startBoxes.Any(b=>b.Checked)) || (latest.CanFixServices && svcBoxes.Any(b=>b.Checked)) ||
                    (latest.CanFixOptional && optBoxes.Any(b=>b.Checked)) || (latest.Pending && reboot.Checked);
                if(defender.Checked && !anyFix) { RunDefenderScan(); return; }
                defenderAfter=defender.Checked;
                Begin(latest.Target,new Choice { Priority=latest.Candidates.Count>0 && priority.Checked,""")
    text = edit(text,
        "                else if(correcting) OfferReanalysis();",
        """                else if(correcting) OfferReanalysis();
                if(defenderAfter) { defenderAfter=false; RunDefenderScan(); }""")

    # A receita entra no fim do relatorio e e salva em
    # Relatorios/Receita-<data>.txt a cada ReportLines.
    text = edit(text,
        """            if(original!=null && !Object.ReferenceEquals(original,latest)) { list.Add("");list.AddRange(original.Lines("REFERÊNCIA")); }
            return list.ToArray();""",
        """            if(original!=null && !Object.ReferenceEquals(original,latest)) { list.Add("");list.AddRange(original.Lines("REFERÊNCIA")); }
            list.Add("");list.AddRange(Receita());
            try
            {
                string dir=Reanalysis.ReportDir;Directory.CreateDirectory(dir);
                File.WriteAllLines(Path.Combine(dir,"Receita-"+latest.Started.ToString("yyyyMMdd-HHmmss")+".txt"),Receita().ToArray(),System.Text.Encoding.UTF8);
            }catch { }
            return list.ToArray();""")

    # Metodos novos, antes de ShowPersonalProtection.
    text = edit(text,
        "        void ShowPersonalProtection()",
        r"""        // 1.7.0 (item 3f): "O que é isso?" for the selected row
        // of the Programas tab. Read-only: publisher, description,
        // path and Authenticode signature of the executable.
        void ShowWhatIs()
        {
            var row=apps.CurrentRow;
            var a=row==null?null:row.Tag as App;
            if(a==null) { MessageBox.Show(this,"Selecione um programa na lista de programas e clique de novo.","O que é isso?",MessageBoxButtons.OK,MessageBoxIcon.Information); return; }
            string path=null;
            try { using(var p=Process.GetProcessById(a.Id)) { try { path=p.MainModule.FileName; } catch { } } } catch { }
            MessageBox.Show(this,WindowsProbe.ItemDescribe(a.Name,path,a.Name),"O que é isso? — "+a.Name,MessageBoxButtons.OK,MessageBoxIcon.Information);
        }
        // 1.7.0 (item 3f): quick Microsoft Defender scan, only
        // when the user checked the option in the review. Preferred
        // route: the existing execution window (GMJLiveCommand,
        // with Pause/Stop), which the PowerShell host loads in the
        // same session — it lives in another assembly, so it is
        // invoked by reflection. When it is not loaded (standalone
        // compile), MpCmdRun runs directly with the same log. The
        // outcome is recorded in Antes e depois either way; a
        // missing or policy-disabled Defender is only logged.
        void RunDefenderScan()
        {
            string exe=null;
            var cands=new List<string>();
            cands.Add(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),@"Windows Defender\MpCmdRun.exe"));
            try
            {
                string plat=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData),@"Microsoft\Windows Defender\Platform");
                if(Directory.Exists(plat))
                    foreach(var d in Directory.GetDirectories(plat).OrderByDescending(x=>x))
                    { string c=Path.Combine(d,"MpCmdRun.exe"); if(File.Exists(c)) { cands.Add(c); break; } }
            }catch { }
            foreach(var c in cands) if(File.Exists(c)) { exe=c; break; }
            if(exe==null) { AddLog("Varredura do Defender: MpCmdRun.exe não encontrado; varredura não disponível nesta máquina."); RefreshReport(); return; }
            try
            {
                string dir=Reanalysis.ReportDir; Directory.CreateDirectory(dir);
                string log=Path.Combine(dir,"Defender-"+DateTime.Now.ToString("yyyyMMdd-HHmmss")+".log");
                int code; bool viaWindow=false;
                Type t=null;
                foreach(var asm in AppDomain.CurrentDomain.GetAssemblies())
                { try { t=asm.GetType("GMJLiveCommand"); if(t!=null) break; } catch { } }
                var m=t==null?null:t.GetMethod("Run",new[]{typeof(Form),typeof(string),typeof(string[]),typeof(string)});
                if(m!=null)
                {
                    viaWindow=true;
                    code=(int)m.Invoke(null,new object[]{this,exe,new[]{"-Scan","-ScanType","1"},log});
                }
                else
                {
                    var psi=new ProcessStartInfo(exe,"-Scan -ScanType 1") { UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true };
                    using(var p=Process.Start(psi))
                    {
                        string o=p.StandardOutput.ReadToEnd(); string er=p.StandardError.ReadToEnd();
                        p.WaitForExit(); code=p.ExitCode;
                        File.WriteAllText(log,o+"\r\n"+er);
                    }
                }
                string verdict= code==0 ? "nenhuma ameaça encontrada" :
                    code==2 ? "ameaças encontradas — confira a saída registrada no log" :
                    "terminou com o código "+code+" — confira a saída registrada no log";
                AddLog("Varredura rápida do Defender: "+verdict+(viaWindow?"":" (janela de execução não estava carregada neste modo; execução direta)")+". Log: "+Path.GetFileName(log));
            }
            catch(Exception ex) { AddLog("Varredura rápida do Defender: não foi possível executar ("+ex.GetBaseException().Message+")."); }
            RefreshReport();
        }
        // 1.7.0 (item 3f): the "receita" — a plain-language page
        // for whoever uses the machine, appended to the report
        // and saved as Relatorios/Receita-<data>.txt.
        IEnumerable<string> Receita()
        {
            var s=latest;
            yield return "RECEITA DO ATENDIMENTO — PC LENTO (linguagem simples)";
            yield return "Máquina: "+s.Computer+"  ·  "+s.Started.ToString("dd/MM/yyyy HH:mm");
            yield return "Nota de saúde da máquina: "+(s.HealthScore.HasValue?s.HealthScore.Value+" de 100":"não calculada nesta medição");
            yield return "Temperatura do processador: "+(s.CpuTemp.HasValue?Study.Num(s.CpuTemp," °C"):"não disponível nesta máquina");
            yield return "O que foi verificado: processador, memória, disco, programas que abrem com o Windows e serviços em segundo plano.";
            string[] acts;
            lock(actions) acts=actions.ToArray();
            if(acts.Length==0) yield return "O que foi corrigido: nada foi alterado nesta sessão; foi só medição e orientação.";
            else { yield return "O que foi feito nesta sessão:"; foreach(var a in acts) yield return "  - "+a; }
            yield return "Orientações:";
            yield return "  - Não instale programas fora da lista combinada com o CPD.";
            yield return "  - Não desligue o antivírus (Microsoft Defender).";
            yield return "  - Reinicie o computador pelo menos uma vez por semana.";
            yield return "  - Se a nota ficar abaixo de 60 ou a máquina voltar a travar, chame o CPD e mostre esta folha.";
        }
        void ShowPersonalProtection()""")
    return text


# --------------------- 3f/3g: Saude do disco (GMJ-StorageHealth.ps1)
def fix_storagehealth_3fg(text):
    # 3g: some a pergunta da pasta do relatorio e as duas travas
    # que dependiam dela. O log vai automatico para a pasta
    # Relatorios do aplicativo (mesmo caminho de Cleanup/Update).
    # Select-GMJRepairVolume, o bloqueio do disco do sistema/boot,
    # os Confirms, o REPARAR digitado e a reconferencia do destino
    # NAO mudam.
    text = edit(text,
        """ $logdir=Folder 'Escolha uma pasta de relatórios em outro disco saudável.';if(-not $logdir){return}
 if([IO.Path]::GetPathRoot($logdir).TrimEnd('\\') -ieq $target){throw 'Não salve o relatório no volume examinado.'}
 $part=Get-Partition -DriveLetter $letter -ErrorAction Stop
 $logRoot=[IO.Path]::GetPathRoot($logdir)
 if($logRoot -match '^[A-Za-z]:\\\\$'){
  $logPart=Get-Partition -DriveLetter $logRoot.Substring(0,1) -ErrorAction Stop
  if($logPart.DiskNumber -eq $part.DiskNumber){throw 'Escolha outro disco físico para o relatório.'}
 }
 $log=Join-Path $logdir ('GMJ-Volume-'+$letter+'-'+[guid]::NewGuid().ToString('N')+'.txt')""",
        """ $part=Get-Partition -DriveLetter $letter -ErrorAction Stop
 # 1.7.0 (item 3g): o log vai automatico para a pasta Relatorios do
 # proprio aplicativo, sem perguntar pasta e sem travar pelo disco.
 $logdir=Join-Path $script:gmjPortableRoot 'Relatorios';[void](New-Item -ItemType Directory -Path $logdir -Force)
 $log=Join-Path $logdir ('GMJ-Volume-'+$letter+'-'+[guid]::NewGuid().ToString('N')+'.txt')""")

    # 3f item 2: modo 'speed' do worker — leitura sequencial de
    # ate 10 s, somente leitura, com as faixas honestas no texto.
    text = edit(text,
        "  }elseif($mode -eq 'read'){",
        r"""  }elseif($mode -eq 'speed'){
   $state.Status='Teste de velocidade de leitura (até 10 segundos)...'
   AddLine '=== Teste de velocidade de leitura (sequencial, somente leitura) ==='
   $sysDrive=[IO.Path]::GetPathRoot($env:SystemDirectory).TrimEnd('\')
   $buffer=New-Object byte[] (4MB);$total=0L;$src=''
   $stream=$null
   try{$stream=[IO.File]::Open('\\.\'+$sysDrive,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite);$src='volume '+$sysDrive+' (leitura direta)'}catch{$stream=$null}
   if($null -eq $stream){
    $cands=@()
    $dmp=Join-Path $env:SystemRoot 'MEMORY.DMP';if(Test-Path -LiteralPath $dmp){try{$cands+=Get-Item -LiteralPath $dmp}catch{}}
    foreach($dir in @((Join-Path $env:SystemRoot 'Installer'),(Join-Path $env:SystemRoot 'SoftwareDistribution\Download'))){if(Test-Path -LiteralPath $dir){$big=Get-ChildItem -LiteralPath $dir -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 1;if($big){$cands+=$big}}}
    $cands=@($cands | Where-Object {$_.Length -ge 32MB} | Sort-Object Length -Descending)
    if($cands.Count){try{$stream=[IO.File]::Open($cands[0].FullName,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite);$src='arquivo '+$cands[0].FullName}catch{$stream=$null}}
   }
   if($null -eq $stream){AddLine 'Não foi possível medir: o Windows não permitiu abrir o volume para leitura e nenhum arquivo grande legível foi encontrado. Execute o aplicativo como administrador ou use o Teste de leitura escolhendo um arquivo.'}
   else{
    try{
     $watch=[Diagnostics.Stopwatch]::StartNew();$first=$true
     while($watch.Elapsed.TotalSeconds -lt 10 -and -not $state.Cancel){$n=$stream.Read($buffer,0,$buffer.Length);if($n -le 0){break};if($first){$first=$false;$watch.Restart();continue};$total+=$n;$state.Status=('Lendo: {0:N0} MiB...' -f ($total/1MB))}
     $watch.Stop()
     $secs=[Math]::Max(0.001,$watch.Elapsed.TotalSeconds);$mbs=($total/1MB)/$secs
     AddLine ('Fonte da leitura: '+$src)
     AddLine ('Lidos: {0:N1} MiB em {1:N2} s | velocidade média {2:N1} MiB/s' -f ($total/1MB),$secs,$mbs)
    }catch{AddLine ('A leitura falhou: '+$_.Exception.Message)}
    finally{$stream.Dispose()}
    AddLine 'Faixas de referência (leitura sequencial): HD mecânico saudável ~80–160 MiB/s; abaixo de ~40 MiB/s é suspeito; SSD SATA ~400 MiB/s ou mais; NVMe bem acima disso.'
    AddLine 'Leitura com cache do Windows pode inflar o resultado em trechos recentes; o número é um sinal prático, não um benchmark de laboratório. Nada foi gravado no disco.'
    if($state.Cancel){AddLine 'Teste interrompido pelo operador.'}
   }
  }elseif($mode -eq 'read'){""")

    # 3f item 2: o botao na tela, ao lado de Copiar resultado.
    text = edit(text,
        "[void](Button $gmjHealthTab 'Copiar resultado' 16 565 185 {if($gmjHealthText.Text){[Windows.Forms.Clipboard]::SetText($gmjHealthText.Text)}})",
        """[void](Button $gmjHealthTab 'Testar velocidade do disco' 210 565 250 {Start-GMJHealth 'speed'})
[void](Button $gmjHealthTab 'Copiar resultado' 16 565 185 {if($gmjHealthText.Text){[Windows.Forms.Clipboard]::SetText($gmjHealthText.Text)}})""")
    return text


# -------------------------------------- 3: progresso (GMJ-Recovery)
def fix_recovery_progress(text):
    # Infraestrutura reutilizavel de progresso (item 3/4v), no
    # hospedeiro principal, logo apos a funcao Hash (as dot-sources
    # dos payloads vem depois, entao todas as telas podem usa-la):
    # janela modeless com barra 0-100, etapa, item atual, tempo
    # decorrido (Timer) e botao Cancelar que so SINALIZA (flag). A
    # operacao chama GMJProgressStep a cada fatia, que bombeia
    # DoEvents - o mesmo padrao do restante do aplicativo - e para
    # por conta propria quando o retorno e $false.
    text = edit(text,
        "function Hash([string]$p){$sha=[Security.Cryptography.SHA256]::Create();$s=[IO.File]::OpenRead($p);try{return ([BitConverter]::ToString($sha.ComputeHash($s))).Replace('-','').ToLowerInvariant()}finally{$s.Dispose();$sha.Dispose()}}",
        r"""function Hash([string]$p){$sha=[Security.Cryptography.SHA256]::Create();$s=[IO.File]::OpenRead($p);try{return ([BitConverter]::ToString($sha.ComputeHash($s))).Replace('-','').ToLowerInvariant()}finally{$s.Dispose();$sha.Dispose()}}
# 1.7.0 (item 3/4v): reusable progress window for long operations.
# Modeless window: the operation keeps running on the UI thread in
# slices and calls GMJProgressStep, which pumps messages (the
# DoEvents pattern used across this app) so the window paints, the
# elapsed Timer ticks and the Cancel button stays clickable.
# Cancel only SETS a flag; the operation checks the return value
# of GMJProgressStep and stops itself, with its own cleanup,
# noting the run as cancelled by the user.
$script:gmjProgress=$null
function GMJProgressOpen([string]$title){
 GMJProgressClose
 $form=New-Object Windows.Forms.Form;$form.Text=$title;$form.StartPosition='CenterParent';$form.ClientSize=New-Object Drawing.Size(560,196);$form.FormBorderStyle='FixedDialog';$form.MaximizeBox=$false;$form.MinimizeBox=$false;$form.ControlBox=$false;$form.Font=New-Object Drawing.Font('Segoe UI',10)
 $stage=New-Object Windows.Forms.Label;$stage.SetBounds(16,14,528,26);$form.Controls.Add($stage)
 $bar=New-Object Windows.Forms.ProgressBar;$bar.SetBounds(16,46,528,22);$bar.Minimum=0;$bar.Maximum=100;$bar.Style='Blocks';$form.Controls.Add($bar)
 $current=New-Object Windows.Forms.Label;$current.SetBounds(16,76,528,42);$form.Controls.Add($current)
 $elapsed=New-Object Windows.Forms.Label;$elapsed.SetBounds(16,124,250,26);$elapsed.Text='Tempo decorrido: 00:00:00';$form.Controls.Add($elapsed)
 $cancel=New-Object Windows.Forms.Button;$cancel.Text='Cancelar';$cancel.SetBounds(424,118,120,40);$cancel.Add_Click({if($script:gmjProgress){$script:gmjProgress.Cancelled=$true;$script:gmjProgress.Stage.Text='Cancelando...';$script:gmjProgress.Cancel.Enabled=$false}});$form.Controls.Add($cancel)
 $state=[pscustomobject]@{Form=$form;Bar=$bar;Stage=$stage;Current=$current;Elapsed=$elapsed;Cancel=$cancel;Watch=[Diagnostics.Stopwatch]::StartNew();Cancelled=$false;Timer=$null}
 $timer=New-Object Windows.Forms.Timer;$timer.Interval=500;$timer.Add_Tick({if($script:gmjProgress){$script:gmjProgress.Elapsed.Text=('Tempo decorrido: {0:hh\:mm\:ss}' -f $script:gmjProgress.Watch.Elapsed)}});$state.Timer=$timer
 $script:gmjProgress=$state;$timer.Start();$form.Show($f);[Windows.Forms.Application]::DoEvents()
}
function GMJProgressStep([int]$percent,[string]$stage,[string]$current){
 if(-not $script:gmjProgress){return $true}
 if($percent -lt 0){$percent=0};if($percent -gt 100){$percent=100}
 $script:gmjProgress.Bar.Value=$percent
 if($stage){$script:gmjProgress.Stage.Text=$stage}
 if($current){$script:gmjProgress.Current.Text=$current}
 [Windows.Forms.Application]::DoEvents()
 return (-not $script:gmjProgress.Cancelled)
}
function GMJProgressClose {
 if(-not $script:gmjProgress){return}
 try{$script:gmjProgress.Timer.Stop();$script:gmjProgress.Timer.Dispose()}catch{}
 try{$script:gmjProgress.Form.Close();$script:gmjProgress.Form.Dispose()}catch{}
 $script:gmjProgress=$null
}""")
    return text


# --------------------------------- 3: progresso no Liberar Espaco
def fix_cleanup_progress(text):
    # Roda DEPOIS de fix_cleanup_prune: as ancoras abaixo sao do
    # handler 'Analisar maiores arquivos' ja com a poda (3b).
    # Cabecalho: variaveis de cancelamento/estimativa, contagem
    # rapida (estimativa do percentual) e abertura da janela,
    # dentro do try pra o finally sempre fechar a janela.
    text = edit(text,
        """ $items=New-Object 'System.Collections.Generic.List[object]';$folders=@{};$visited=0;$limit=$false
 SetBusy $true 'Procurando os maiores arquivos...'
 try{
  foreach($drive in @(Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" -ErrorAction Stop)){""",
        r""" $items=New-Object 'System.Collections.Generic.List[object]';$folders=@{};$visited=0;$limit=$false;$cancelled=$false;$dirsSeen=0;$estDirs=1
 SetBusy $true 'Procurando os maiores arquivos...'
 try{
  # Percentual ESTIMADO (item 3/4v): uma contagem rapida dos
  # diretorios ate o 2o. nivel (ja com a poda do 3b) estima o
  # total de diretorios da varredura; o progresso e diretorios
  # visitados sobre essa estimativa, travado em 99% ate concluir.
  # Aproximado por desenho: a janela mostra a pasta atual e o
  # tempo decorrido, e o Cancelar sinaliza pela flag compartilhada.
  try{$estDirs=0;foreach($d0 in @(Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" -ErrorAction Stop)){$r0=$d0.DeviceID+'\';foreach($c0 in @(Get-ChildItem -LiteralPath $r0 -Force -ErrorAction SilentlyContinue)){if(-not $c0.PSIsContainer -or ($c0.Attributes -band [IO.FileAttributes]::ReparsePoint) -or (GMJ-SpacePrune $c0.FullName)){continue};$estDirs++;foreach($g0 in @(Get-ChildItem -LiteralPath $c0.FullName -Force -ErrorAction SilentlyContinue)){if($g0.PSIsContainer){$estDirs++}}}}}catch{$estDirs=0}
  if($estDirs -lt 1){$estDirs=1}
  GMJProgressOpen 'Analisando os maiores arquivos'
  foreach($drive in @(Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" -ErrorAction Stop)){""")

    # Laco principal: conta diretorios visitados e respeita o
    # cancelamento na condicao do while.
    text = edit(text,
        """   while($pending.Count -gt 0 -and -not $limit){$dir=$pending.Pop()
    try{foreach($entry in (Get-ChildItem -LiteralPath $dir -Force -ErrorAction Stop)){""",
        """   while($pending.Count -gt 0 -and -not $limit -and -not $cancelled){$dir=$pending.Pop();$dirsSeen++
    try{foreach($entry in (Get-ChildItem -LiteralPath $dir -Force -ErrorAction Stop)){""")

    # Cadencia de atualizacao da janela (era so o status a cada
    # 2000 itens; agora a cada 500 itens com percentual estimado).
    text = edit(text,
        "     $visited++;if($visited -gt 300000){$limit=$true;break};if($visited % 2000 -eq 0){$status.Text=('Analisados '+$visited+' itens...');[Windows.Forms.Application]::DoEvents()}",
        "     $visited++;if($visited -gt 300000){$limit=$true;break};if($visited % 500 -eq 0){$pct=[Math]::Min(99,[int](100*$dirsSeen/$estDirs));if(-not(GMJProgressStep $pct ('Analisando '+$root) $dir)){$cancelled=$true;break}}")

    # Cancelado no meio de uma unidade: nao processa nem a
    # Lixeira dela e nao entra na proxima unidade.
    text = edit(text,
        """    }}catch{}
   }
   $rb=$root+'$Recycle.Bin'""",
        """    }}catch{}
   }
   if($cancelled){break}
   $rb=$root+'$Recycle.Bin'""")

    # Especiais (cache do Windows Update, Windows.old e as maiores
    # pastas) so entram numa varredura nao cancelada; cancelada,
    # a grade mostra o parcial do que ja foi coletado.
    text = edit(text,
        "  $wu=Join-Path $env:SystemRoot 'SoftwareDistribution\\Download';",
        "  if(-not $cancelled){\n  $wu=Join-Path $env:SystemRoot 'SoftwareDistribution\\Download';")
    text = edit(text,
        "  foreach($key in @($folders.Keys | Sort-Object {$folders[$_]} -Descending | Select-Object -First 8)){$items.Add([pscustomobject]@{Kind='pasta';Path=$key;Bytes=[long]$folders[$key];Class=(GMJ-SpaceClass $key)})}",
        "  foreach($key in @($folders.Keys | Sort-Object {$folders[$_]} -Descending | Select-Object -First 8)){$items.Add([pscustomobject]@{Kind='pasta';Path=$key;Bytes=[long]$folders[$key];Class=(GMJ-SpaceClass $key)})}\n  }")

    # Finally: fecha a janela e registra o cancelamento no status.
    text = edit(text,
        " }finally{SetBusy $false 'Análise de espaço encerrada.'}",
        " }finally{GMJProgressClose;if($cancelled){SetBusy $false 'Análise de espaço cancelada.'}else{SetBusy $false 'Análise de espaço encerrada.'}}")

    # Texto de resultado: aviso de parcial quando cancelada.
    text = edit(text,
        " $spaceResult.Text=('Encontrados '+$script:spaceItems.Count+' itens (arquivos de 50 MB ou mais, maiores pastas e especiais).'+$(if($limit){' Varredura parcial: limite de itens atingido.'}else{''}))",
        " $spaceResult.Text=('Encontrados '+$script:spaceItems.Count+' itens (arquivos de 50 MB ou mais, maiores pastas e especiais).'+$(if($limit){' Varredura parcial: limite de itens atingido.'}else{''})+$(if($cancelled){' Análise cancelada — resultado parcial.'}else{''}))")
    return text


# --------------------------- 2: download retomavel + rollback
def fix_update_resume(text):
    # U1: GMJReleaseDownload logo apos GMJReleaseRequest. Baixa
    # para o arquivo parcial com Range quando ele existe; 200 em
    # vez de 206 recomeca do zero; falha mantem o parcial. A
    # allowlist de hosts e o UserAgent sao os mesmos da funcao
    # original (a guarda de contagem do host sobe de 3 para 4).
    text = edit(text,
        """ };throw 'Redirecionamentos em excesso.'
}""",
        r""" };throw 'Redirecionamentos em excesso.'
}
function GMJReleaseDownload([string]$url,[long]$expectedSize,[string]$partialPath,[long]$maxBytes){
 # 1.7.0 (item 2/4l): resumable download to a partial file. A
 # partial left by a failed attempt is resumed with a Range
 # request; if the server answers 200 instead of 206, the
 # download restarts from zero. The caller validates SHA-256
 # over the finished file BEFORE any swap; a failed attempt
 # KEEPS the partial for the next try.
 [Net.ServicePointManager]::SecurityProtocol=[Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
 if($expectedSize -lt 4096 -or $expectedSize -gt $maxBytes){throw 'Tamanho do executável inválido.'}
 $uri=[uri]$url
 $existing=0
 if(Test-Path -LiteralPath $partialPath -PathType Leaf){$existing=(Get-Item -LiteralPath $partialPath).Length}
 if($existing -gt $expectedSize){Remove-Item -LiteralPath $partialPath -Force;$existing=0}
 if($existing -eq $expectedSize){return $partialPath}
 for($i=0;$i -lt 6;$i++){
  if($uri.Scheme -ne 'https' -or -not $uri.IsDefaultPort -or $uri.UserInfo -or $uri.DnsSafeHost -notin @('api.github.com','github.com','release-assets.githubusercontent.com','objects.githubusercontent.com','centralgmj.pp.ua')){throw 'Servidor de atualização não autorizado.'}
  $req=[Net.HttpWebRequest]::Create($uri);$req.UserAgent='GMJ-Recovery-Pro/0.8';$req.AllowAutoRedirect=$false;$req.Timeout=8000;$req.ReadWriteTimeout=10000
  if($existing -gt 0){$req.AddRange([long]$existing)}
  $res=$req.GetResponse();try{
   $code=[int]$res.StatusCode
   if($code -in @(301,302,303,307,308)){$uri=[uri]::new($uri,$res.Headers['Location']);continue}
   $append=$false
   if($code -eq 206){if($existing -le 0){throw 'Resposta parcial inesperada.'};$append=$true}
   elseif($code -ne 200){throw 'Resposta de atualização inválida.'}
   if(-not $append){$existing=0}
   $stream=$res.GetResponseStream()
   $mode=if($append){[IO.FileMode]::Append}else{[IO.FileMode]::Create}
   $file=[IO.File]::Open($partialPath,$mode,[IO.FileAccess]::Write,[IO.FileShare]::None)
   try{
    $buf=New-Object byte[] 32768;$total=$existing
    while(($n=$stream.Read($buf,0,$buf.Length)) -gt 0){if($total+$n -gt $expectedSize){throw 'Arquivo excede o tamanho permitido.'};$file.Write($buf,0,$n);$total+=$n}
    $file.Flush($true)
   }finally{$file.Dispose();$stream.Dispose()}
   if($total -ne $expectedSize){throw 'Download incompleto; parcial mantido para a próxima tentativa.'}
   return $partialPath
  }finally{$res.Dispose()}
 };throw 'Redirecionamentos em excesso.'
}""")

    # U2: o trabalhador em segundo plano passa a conhecer tambem
    # GMJReleaseDownload (mesmo mecanismo de embutir a definicao).
    text = edit(text,
        " $code='function GMJReleaseRequest {'+(Get-Command GMJReleaseRequest).Definition+'}'+[Environment]::NewLine+@'",
        " $code='function GMJReleaseRequest {'+(Get-Command GMJReleaseRequest).Definition+'}'+[Environment]::NewLine+'function GMJReleaseDownload {'+(Get-Command GMJReleaseDownload).Definition+'}'+[Environment]::NewLine+@'")

    # U3: o trabalhador baixa para o parcial e valida o SHA-256
    # sobre o ARQUIVO pronto (cabecalho MZ + hash em fluxo), como
    # antes sobre os bytes em memoria; divergencia apaga o parcial.
    text = edit(text,
        """ $bytes=GMJReleaseRequest $url 26214400
 if($bytes.Length -ne [long]$asset.size -or $bytes[0] -ne 77 -or $bytes[1] -ne 90){throw 'Executável inválido.'}
 $sha=[Security.Cryptography.SHA256]::Create()
 try{$hash=[BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
 if($hash -cne $expected){throw 'SHA-256 divergente.'}
 return [pscustomobject]@{Available=$true;Version=$version.ToString();Hash=$expected;Bytes=$bytes}""",
        """ $updFolder=Join-Path ([IO.Path]::GetDirectoryName($env:GMJ_UNIVERSAL_EXE)) 'GMJ-Atualizacoes'
 [void](New-Item -ItemType Directory -Path $updFolder -Force)
 $partial=Join-Path $updFolder 'download.parcial'
 $downloaded=GMJReleaseDownload $url ([long]$asset.size) $partial 26214400
 $fs=[IO.File]::OpenRead($downloaded)
 try{
  $hdr=New-Object byte[] 2
  if($fs.Read($hdr,0,2) -ne 2 -or $hdr[0] -ne 77 -or $hdr[1] -ne 90){throw 'Executável inválido.'}
  $fs.Position=0
  $sha=[Security.Cryptography.SHA256]::Create()
  try{$hash=[BitConverter]::ToString($sha.ComputeHash($fs)).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
 }finally{$fs.Dispose()}
 if($hash -cne $expected){Remove-Item -LiteralPath $downloaded -Force;throw 'SHA-256 divergente.'}
 return [pscustomobject]@{Available=$true;Version=$version.ToString();Hash=$expected;Path=$downloaded}""")

    # U4: a instalacao nao recebe mais os bytes em memoria: valida
    # o arquivo baixado (tamanho e MZ) e o MOVE para o staged; a
    # conferencia do hash do staged, logo abaixo, nao muda.
    text = edit(text,
        """  $bytes=[byte[]]$ready.Bytes
  if($bytes.Length -lt 4096 -or $bytes.Length -gt 25MB -or $bytes[0] -ne 77 -or $bytes[1] -ne 90){throw 'Executável inválido.'}
  $stream=[IO.File]::Open($staged,[IO.FileMode]::CreateNew);try{$stream.Write($bytes,0,$bytes.Length);$stream.Flush($true)}finally{$stream.Dispose()}""",
        """  $source=[string]$ready.Path
  if(-not $source -or -not(Test-Path -LiteralPath $source -PathType Leaf)){throw 'Download verificado não localizado.'}
  $sourceInfo=Get-Item -LiteralPath $source
  if($sourceInfo.Length -lt 4096 -or $sourceInfo.Length -gt 25MB){throw 'Executável inválido.'}
  $probe=[IO.File]::OpenRead($source);try{$hdr=New-Object byte[] 2;if($probe.Read($hdr,0,2) -ne 2 -or $hdr[0] -ne 77 -or $hdr[1] -ne 90){throw 'Executável inválido.'}}finally{$probe.Dispose()}
  [IO.File]::Move($source,$staged)""")

    # U5a: a troca (do lancador ao $f.Close()) sai de
    # GMJInstallReadyUpdate para a nova GMJStartSwap, que passa a
    # ser o corpo seguinte com $hash no lugar de $expectedHash; o
    # ajudante embutido e o restante do corpo NAO mudam uma linha.
    text = edit(text,
        """  if($env:GMJ_LAUNCHER_PID -notmatch '^\\d+$'){throw 'Inicializador incompatível. Nenhuma substituição realizada.'}
  $launcher=[Diagnostics.Process]::GetProcessById([int]$env:GMJ_LAUNCHER_PID);if($launcher.MainModule.FileName -ine $target){throw 'O inicializador não corresponde ao EXE atual.'}
  # Pass values as encoded JSON, not as shell arguments. The helper waits for the launcher to exit.
  $data=@{Target=$target;Staged=$staged;OldHash=$oldHash;Hash=$expectedHash;Launcher=$launcher.Id;StartTicks=[string]$launcher.StartTime.ToUniversalTime().Ticks;Folder=$folder}|ConvertTo-Json -Compress""",
        """  GMJStartSwap $target $staged $oldHash $expectedHash $folder
}
function GMJStartSwap([string]$target,[string]$staged,[string]$oldHash,[string]$hash,[string]$folder){
  if($env:GMJ_LAUNCHER_PID -notmatch '^\\d+$'){throw 'Inicializador incompatível. Nenhuma substituição realizada.'}
  $launcher=[Diagnostics.Process]::GetProcessById([int]$env:GMJ_LAUNCHER_PID);if($launcher.MainModule.FileName -ine $target){throw 'O inicializador não corresponde ao EXE atual.'}
  # Pass values as encoded JSON, not as shell arguments. The helper waits for the launcher to exit.
  $data=@{Target=$target;Staged=$staged;OldHash=$oldHash;Hash=$hash;Launcher=$launcher.Id;StartTicks=[string]$launcher.StartTime.ToUniversalTime().Ticks;Folder=$folder}|ConvertTo-Json -Compress""")

    # U5b: rollback manual, logo apos GMJStartSwap (que termina no
    # $f.Close() antes de GMJUpdateBoot): localiza o .bak mais
    # recente e volta por ele com o mesmo ajudante de troca.
    text = edit(text,
        """  $f.Close()

}
function GMJUpdateBoot([object]$Automatic=$null) {""",
        r"""  $f.Close()

}
function GMJUpdateLatestBackup {
 $target=$env:GMJ_UNIVERSAL_EXE;if(-not $target){return $null}
 $folder=Join-Path ([IO.Path]::GetDirectoryName($target)) 'GMJ-Atualizacoes'
 if(-not(Test-Path -LiteralPath $folder -PathType Container)){return $null}
 $bak=@(Get-ChildItem -LiteralPath $folder -Filter 'anterior-*.bak' -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1)
 if($bak.Count -eq 1){return $bak[0]}
 return $null
}
function GMJRollbackUpdate {
 # 1.7.0 (item 2/4l): manual rollback to the newest preserved
 # anterior-*.bak, through the SAME swap helper as an update
 # (GMJStartSwap): the helper re-verifies both digests, keeps
 # the current EXE as a new .bak and relaunches. Nothing is
 # downloaded; the request is recorded in the update logs.
 if($pe -or -not $env:GMJ_UNIVERSAL_EXE -or $script:gmjUpdateScheduled){return}
 if($script:busy){Info 'Termine a tarefa atual antes de voltar de versão.';return}
 $bak=GMJUpdateLatestBackup
 if(-not $bak){Info 'Nenhuma versão anterior preservada foi encontrada.';return}
 $bakWhen=$bak | Select-Object -ExpandProperty LastWriteTime
 if(-not(Confirm ('Voltar para a versão anterior preservada ('+$bak.Name+', de '+$bakWhen+')? O aplicativo reinicia sozinho. A versão atual também fica preservada como .bak e pode ser restaurada depois.'))){return}
 $target=GMJUpdatePlainPath $env:GMJ_UNIVERSAL_EXE;if([IO.Path]::GetExtension($target) -ine '.exe'){throw 'Executável atual inválido.'}
 $folder=GMJUpdatePlainPath (Join-Path ([IO.Path]::GetDirectoryName($target)) 'GMJ-Atualizacoes')
 $oldHash=Hash $target;$bakHash=Hash $bak.FullName
 GMJUpdateLog ('Retorno manual à versão anterior solicitado: '+$bak.Name)
 try{[IO.File]::AppendAllText((Join-Path $folder 'atualizacoes.log'),([datetime]::Now.ToString('s')+' - Retorno manual à versão anterior: '+$bak.Name+[Environment]::NewLine))}catch{}
 GMJStartSwap $target $bak.FullName $oldHash $bakHash $folder
}
function GMJUpdateBoot([object]$Automatic=$null) {""")

    # U6: o pulso do atualizador refresca o estado do botao de
    # rollback (um .bak pode surgir/sumir entre pulsos).
    text = edit(text,
        """function GMJUpdatePulse {
 if($script:gmjUpdateTickActive -or $pe -or -not $env:GMJ_UNIVERSAL_EXE -or $script:gmjUpdateScheduled){return}""",
        """function GMJUpdatePulse {
 if($script:gmjUpdateTickActive -or $pe -or -not $env:GMJ_UNIVERSAL_EXE -or $script:gmjUpdateScheduled){return}
 if($script:gmjRollbackButton){try{$script:gmjRollbackButton.Enabled=($null -ne (GMJUpdateLatestBackup))}catch{}}""")

    # U7: o botao na aba Preparar, junto dos demais de atualizacao;
    # nasce habilitado so se ja existir um .bak preservado.
    text = edit(text,
        "[void](Button $prepare 'Diagnóstico da atualização' 530 785 320 {GMJUpdateDiagnostics})",
        """[void](Button $prepare 'Diagnóstico da atualização' 530 785 320 {GMJUpdateDiagnostics})
$script:gmjRollbackButton=Button $prepare 'Voltar para a versão anterior' 16 915 500 {GMJRollbackUpdate}
$script:gmjRollbackButton.Enabled=[bool](GMJUpdateLatestBackup)""")
    return text


# ------------- parte final, item 6: historico entre modulos (sondagem)
def fix_windows_final(text):
    # Metodos novos na classe Reanalysis (donos dos caminhos de
    # dados): leem o GMJ-Historico-Maquinas.txt gravado pelo
    # hospedeiro PowerShell na raiz de dados (DataDir, a mesma
    # base do diario) e devolvem o resumo e as linhas da maquina
    # atual (pela serie do BIOS ja sondada no Study).
    text = edit(text,
        '        internal static string ReportDir { get { return Path.Combine(DataDir,"Relatorios"); } }',
        '''        internal static string ReportDir { get { return Path.Combine(DataDir,"Relatorios"); } }
        // 1.7.0 (parte final, item 6): cross-module history,
        // written by the PowerShell host in
        // GMJ-Historico-Maquinas.txt (data root). Line format:
        // data | serie | computador | tipo | nota | operador.
        internal static List<string[]> CrossHistoryRows(string serial)
        {
            var rows=new List<string[]>();
            try
            {
                if(String.IsNullOrEmpty(serial)) return rows;
                string file=Path.Combine(DataDir,"GMJ-Historico-Maquinas.txt");
                if(!File.Exists(file)) return rows;
                foreach(var line in File.ReadAllLines(file))
                {
                    var p=line.Split('|');
                    if(p.Length<4) continue;
                    if(!String.Equals(p[1].Trim(),serial,StringComparison.OrdinalIgnoreCase)) continue;
                    rows.Add(p);
                }
            }catch { }
            return rows;
        }
        internal static string CrossHistory(string serial)
        {
            var rows=CrossHistoryRows(serial);
            if(rows.Count==0) return null;
            var last=rows[rows.Count-1];
            return "Esta máquina já foi atendida "+rows.Count+(rows.Count==1?" vez":" vezes")+" — último em "+last[0].Trim()+": "+last[3].Trim();
        }
        internal static List<string> CrossHistoryLines(string serial)
        {
            var rows=CrossHistoryRows(serial);
            if(rows.Count==0) return null;
            var lines=new List<string>();
            foreach(var p in rows) lines.Add(p[0].Trim()+"  ·  "+p[3].Trim()+(p.Length>=5 && p[4].Trim().Length>0?"  ·  "+p[4].Trim():""));
            return lines;
        }''')
    return text


# ------------- parte final, itens 1 e 6: rodape e historico (janela)
def fix_window_final(text):
    # Ao concluir uma medicao, o resumo do historico entre
    # modulos entra na barra de estado (a abertura do PC lento
    # mostra os atendimentos anteriores DESTA maquina).
    text = edit(text,
        """                status.Text=latest.Danger?"Aviso de armazenamento ativo — correções liberadas. Confira o aviso antes de aplicar.":
                    tuning.Active?"Ajustes temporários ativos. Use Desfazer ajustes para restaurá-los.":
                    latest.CanAct?"Há correções disponíveis. Revise o que será feito antes de aplicar.":
                    "Nenhuma correção automática indicada. Confira as orientações abaixo.";""",
        """                status.Text=latest.Danger?"Aviso de armazenamento ativo — correções liberadas. Confira o aviso antes de aplicar.":
                    tuning.Active?"Ajustes temporários ativos. Use Desfazer ajustes para restaurá-los.":
                    latest.CanAct?"Há correções disponíveis. Revise o que será feito antes de aplicar.":
                    "Nenhuma correção automática indicada. Confira as orientações abaixo.";
                string crossSummary=Reanalysis.CrossHistory(latest.BiosSerial);
                if(crossSummary!=null) status.Text+="  |  "+crossSummary;""")

    # Rodape do relatorio: quem atendeu (variavel de ambiente
    # gravada pelo login do hospedeiro) e o historico entre
    # modulos desta maquina, depois da receita.
    text = edit(text,
        '            list.Add("");list.AddRange(Receita());',
        """            list.Add("");list.AddRange(Receita());
            string op=Environment.GetEnvironmentVariable("GMJ_OPERADOR");
            if(!String.IsNullOrWhiteSpace(op)) { list.Add("");list.Add("Atendimento por: "+op.Trim()); }
            var crossLines=Reanalysis.CrossHistoryLines(latest.BiosSerial);
            if(crossLines!=null) { list.Add("");list.Add("HISTÓRICO DESTA MÁQUINA (TODOS OS MÓDULOS)");list.AddRange(crossLines); }""")
    return text


# ------------- parte final, item 6: historico ao salvar (Saude)
def fix_storagehealth_final(text):
    # Salvar o relatorio da Saude tambem registra o atendimento
    # no historico entre modulos (quando o hospedeiro esta
    # presente; em compilacao isolada, Get-Command nao acha e
    # nada muda).
    text = edit(text,
        "[IO.File]::WriteAllText($sd.FileName,$gmjHealthText.Text,[Text.Encoding]::UTF8)",
        "[IO.File]::WriteAllText($sd.FileName,$gmjHealthText.Text,[Text.Encoding]::UTF8);if(Get-Command GMJHistoryAdd -ErrorAction SilentlyContinue){GMJHistoryAdd 'Saúde do disco' ''}")
    return text


# ------------- parte final: hospedeiro (itens 9, 1, 6, 4, 5, 7, 8)
def fix_recovery_final_a(text):
    # Bloco novo logo depois de GMJProgressClose (que fica logo
    # apos Hash): todas as funcoes da parte final sao definidas
    # ANTES de qualquer dot-source de payload, e a autoconferencia
    # (item 9) e INVOCADA no fim do bloco — ou seja, roda antes de
    # GMJ-Extras/Advanced/Drivers/Prepare/Cleanup/IsoDownload/
    # StorageHealth/Update serem carregados.
    text = edit(text,
        """ try{$script:gmjProgress.Form.Close();$script:gmjProgress.Form.Dispose()}catch{}
 $script:gmjProgress=$null
}""",
        r""" try{$script:gmjProgress.Form.Close();$script:gmjProgress.Form.Dispose()}catch{}
 $script:gmjProgress=$null
}
# 1.7.0 (parte final): autoconferencia do pendrive (item 9),
# login local (item 1), historico entre modulos (item 6),
# veredito de bancada (item 4), checklist de entrega (item 5),
# modo guarda (item 7) e etiqueta (item 8). Definidos aqui, antes
# de qualquer modulo do payload ser carregado.
$script:gmjOperator=''
$script:gmjOperatorMode=''
$script:gmjSerialCache=$null
function GMJAccessDir {
 # Pasta dos arquivos de acesso: ao lado do EXE universal; sem
 # EXE (modo fontes), a raiz de dados do aplicativo.
 if($env:GMJ_UNIVERSAL_EXE){$d=Split-Path -Parent $env:GMJ_UNIVERSAL_EXE;if($d -and (Test-Path -LiteralPath $d -PathType Container)){return $d}}
 return $script:gmjPortableRoot
}
function GMJReportsDir {
 $dir=Join-Path $script:gmjPortableRoot 'Relatorios'
 try{[void](New-Item -ItemType Directory -Path $dir -Force)}catch{}
 return $dir
}
function GMJStartupLog([string]$file,[string]$message){
 try{[IO.File]::AppendAllText((Join-Path (GMJReportsDir) $file),([datetime]::Now.ToString('s')+' | '+$message+[Environment]::NewLine),[Text.Encoding]::UTF8)}catch{}
}
function GMJSelfCheckLog([string]$message){GMJStartupLog 'autoconferencia.log' $message}
function GMJSelfCheckFetch([string]$name,[string]$expected){
 # Baixa UM arquivo do payload do canal oficial (mesma allowlist
 # do atualizador: somente centralgmj.pp.ua em https) e devolve
 # os bytes SOMENTE se o SHA-256 conferir com o manifesto.
 [Net.ServicePointManager]::SecurityProtocol=[Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
 $uri=[uri]('https://centralgmj.pp.ua/recovery/'+[uri]::EscapeDataString($name))
 if($uri.Scheme -ne 'https' -or -not $uri.IsDefaultPort -or $uri.UserInfo -or $uri.DnsSafeHost -ne 'centralgmj.pp.ua'){throw 'Servidor nao autorizado.'}
 $req=[Net.HttpWebRequest]::Create($uri);$req.UserAgent='GMJ-Recovery-Pro/1.7.0';$req.AllowAutoRedirect=$false;$req.Timeout=8000;$req.ReadWriteTimeout=10000
 $res=$req.GetResponse()
 try{
  if([int]$res.StatusCode -ne 200){throw ('HTTP '+[int]$res.StatusCode)}
  $stream=$res.GetResponseStream();$mem=New-Object IO.MemoryStream
  try{$buf=New-Object byte[] 32768;while(($n=$stream.Read($buf,0,$buf.Length)) -gt 0){if($mem.Length+$n -gt 8MB){throw 'Arquivo excede o tamanho permitido.'};$mem.Write($buf,0,$n)};$bytes=$mem.ToArray()}finally{$stream.Dispose();$mem.Dispose()}
 }finally{$res.Dispose()}
 $sha=[Security.Cryptography.SHA256]::Create();try{$h=([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
 if($h -cne $expected){throw 'SHA-256 do arquivo baixado nao confere com o manifesto.'}
 return ,$bytes
}
function GMJSelfCheck {
 # Item 9: confere os .ps1/.cs do payload contra o manifesto
 # ANTES de qualquer modulo ser carregado. Divergencia: tenta
 # reparar pelo canal; sem reparo, avisa com destaque e SEGUE
 # abrindo (o tecnico pode estar offline). Nunca trava.
 if($SelfTest){return}
 $manifest=Join-Path $PSScriptRoot 'GMJ-Manifesto.sha256'
 if(-not (Test-Path -LiteralPath $manifest -PathType Leaf)){GMJSelfCheckLog 'Manifesto ausente; autoconferencia nao executada.';return}
 $bad=@()
 try{
  foreach($line in [IO.File]::ReadAllLines($manifest)){
   $t=$line.Trim();if(-not $t -or $t.StartsWith('#')){continue}
   if($t -notmatch '^([a-fA-F0-9]{64})[ \*]+(.+)$'){continue}
   $expected=$Matches[1].ToLowerInvariant();$name=$Matches[2].Trim()
   $path=Join-Path $PSScriptRoot $name
   if(-not (Test-Path -LiteralPath $path -PathType Leaf)){$bad+=@([pscustomobject]@{Name=$name;Expected=$expected;Why='faltando'});continue}
   try{$actual=Hash $path}catch{$actual=''}
   if($actual -cne $expected){$bad+=@([pscustomobject]@{Name=$name;Expected=$expected;Why='hash divergente'})}
  }
 }catch{GMJSelfCheckLog ('Falha ao ler o manifesto: '+$_.Exception.Message);return}
 if(-not $bad.Count){GMJSelfCheckLog 'Autoconferencia OK: todos os arquivos do payload conferem.';return}
 $fixed=@();$failed=@()
 foreach($item in $bad){
  $tmp=$null
  try{
   $bytes=GMJSelfCheckFetch $item.Name $item.Expected
   $dest=Join-Path $PSScriptRoot $item.Name
   $tmp=$dest+'.gmj-tmp'
   [IO.File]::WriteAllBytes($tmp,$bytes)
   if((Hash $tmp) -cne $item.Expected){throw 'Hash pos-escrita divergente.'}
   if(Test-Path -LiteralPath $dest){[IO.File]::Replace($tmp,$dest,$null)}else{[IO.File]::Move($tmp,$dest)}
   $fixed+=@($item.Name);GMJSelfCheckLog ('Reparado pelo canal: '+$item.Name+' ('+$item.Why+').')
  }catch{
   if($tmp -and (Test-Path -LiteralPath $tmp)){Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue}
   $failed+=@($item.Name);GMJSelfCheckLog ('Sem reparo: '+$item.Name+' ('+$item.Why+'): '+$_.Exception.Message)
  }
 }
 if($failed.Count){
  Info ("AUTOCONFERENCIA DO PENDRIVE`n`nEstes arquivos do aplicativo estao alterados ou faltando e NAO puderam ser reparados pelo canal (sem rede ou canal indisponivel):`n`n"+($failed -join "`n")+"`n`nO aplicativo vai abrir mesmo assim. Se algo falhar, recrie o pendrive com o kit oficial. Registro: Relatorios\autoconferencia.log")
 }else{
  Info ("AUTOCONFERENCIA DO PENDRIVE`n`nArquivos alterados foram reparados pelo canal oficial:`n`n"+($fixed -join "`n")+"`n`nRegistro: Relatorios\autoconferencia.log")
 }
}
function GMJPbkdf2([string]$password,[byte[]]$salt,[int]$iterations,[string]$alg){
 # PBKDF2 via Rfc2898DeriveBytes (100.000 iteracoes no uso).
 # Tenta o construtor com SHA-256; runtimes antigos sem ele
 # caem pro PBKDF2 classico (SHA-1) — o ALG fica gravado no
 # arquivo e a verificacao usa o mesmo.
 $kdf=$null
 if($alg -eq 'SHA256'){try{$kdf=New-Object Security.Cryptography.Rfc2898DeriveBytes($password,$salt,$iterations,[Security.Cryptography.HashAlgorithmName]::SHA256)}catch{$kdf=$null}}
 if(-not $kdf){$kdf=New-Object Security.Cryptography.Rfc2898DeriveBytes($password,$salt,$iterations)}
 try{return ,$kdf.GetBytes(32)}finally{$kdf.Dispose()}
}
function GMJAccessRead([string]$path){
 if(-not (Test-Path -LiteralPath $path -PathType Leaf)){return $null}
 $data=@{}
 try{foreach($line in [IO.File]::ReadAllLines($path)){$i=$line.IndexOf('=');if($i -gt 0){$data[$line.Substring(0,$i).Trim()]=$line.Substring($i+1).Trim()}}}catch{return $null}
 if(-not $data.ContainsKey('USUARIO') -or -not $data.ContainsKey('SALT') -or -not $data.ContainsKey('HASH')){return $null}
 return $data
}
function GMJAccessVerify($data,[string]$password){
 try{
  $salt=[Convert]::FromBase64String([string]$data['SALT'])
  $expected=[Convert]::FromBase64String([string]$data['HASH'])
  $iter=100000;if($data.ContainsKey('ITER')){$parsed=0;if([int]::TryParse([string]$data['ITER'],[ref]$parsed) -and $parsed -ge 10000){$iter=$parsed}}
  $alg=if($data.ContainsKey('ALG')){[string]$data['ALG']}else{'SHA1'}
  $actual=GMJPbkdf2 $password $salt $iter $alg
  if($actual.Length -ne $expected.Length){return $false}
  $diff=0;for($i=0;$i -lt $actual.Length;$i++){$diff=$diff -bor ($actual[$i] -bxor $expected[$i])}
  return ($diff -eq 0)
 }catch{return $false}
}
function GMJAccessWrite([string]$user,[string]$password){
 # Grava SOMENTE o verificador (PBKDF2 + sal + validade de 30
 # dias). A senha NUNCA e gravada.
 $salt=New-Object byte[] 16;$rng=[Security.Cryptography.RandomNumberGenerator]::Create();try{$rng.GetBytes($salt)}finally{$rng.Dispose()}
 $hash=GMJPbkdf2 $password $salt 100000 'SHA256'
 $lines=@('USUARIO='+$user,'ALG=SHA256','ITER=100000','SALT='+[Convert]::ToBase64String($salt),'HASH='+[Convert]::ToBase64String($hash),'VALIDADE='+(Get-Date).AddDays(30).ToString('yyyy-MM-dd'),'CRIADO='+(Get-Date).ToString('s'))
 [IO.File]::WriteAllLines((Join-Path (GMJAccessDir) 'GMJ-Acesso.dat'),$lines,[Text.Encoding]::UTF8)
}
function GMJLoginOnline([string]$user,[string]$password){
 # Devolve 'ok', 'negado' ou 'indisponivel'. O endpoint
 # /recovery/login e a metade da Central (fila da Central) e
 # ainda nao existe: 200 entra e grava o verificador; 401/403
 # nega SEM cair pro offline; qualquer outro desfecho (rede,
 # 404, 5xx, tempo) degrada pro verificador local.
 try{
  [Net.ServicePointManager]::SecurityProtocol=[Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
  $body='usuario='+[uri]::EscapeDataString($user)+'&senha='+[uri]::EscapeDataString($password)
  $r=Invoke-WebRequest -Uri 'https://centralgmj.pp.ua/recovery/login' -Method Post -Body $body -ContentType 'application/x-www-form-urlencoded' -TimeoutSec 6 -UseBasicParsing
  if([int]$r.StatusCode -eq 200){
   try{$j=$r.Content|ConvertFrom-Json;if($null -ne $j -and $j.PSObject.Properties['ok'] -and -not $j.ok){return 'negado'}}catch{}
   return 'ok'
  }
  return 'indisponivel'
 }catch{
  $resp=$_.Exception.Response
  if($resp){try{$code=[int]$resp.StatusCode;if($code -in @(401,403)){return 'negado'}}catch{}}
  return 'indisponivel'
 }
}
function GMJLoginDialog {
 $accessPath=Join-Path (GMJAccessDir) 'GMJ-Acesso.dat'
 $masterPath=Join-Path (GMJAccessDir) 'GMJ-Master.dat'
 $master=GMJAccessRead $masterPath
 $state=[pscustomobject]@{Done=$false}
 $d=New-Object Windows.Forms.Form;$d.Text='GMJ Recovery Pro | Entrar';$d.StartPosition='CenterScreen';$d.ClientSize=New-Object Drawing.Size(430,436);$d.FormBorderStyle='FixedDialog';$d.MaximizeBox=$false;$d.MinimizeBox=$false;$d.Font=New-Object Drawing.Font('Segoe UI',10)
 $title=Label $d 'Entrar no GMJ Recovery Pro' 16 12 398 28;$title.Font=New-Object Drawing.Font('Segoe UI',13,[Drawing.FontStyle]::Bold)
 [void](Label $d 'Use o mesmo usuário (QRA) e a mesma senha da Central GMJ. Sem conexão, vale o registro já gravado neste pendrive.' 16 42 398 40)
 [void](Label $d 'Usuário (QRA)' 16 86 398 22)
 $userBox=New-Object Windows.Forms.TextBox;$userBox.SetBounds(16,108,398,26);$d.Controls.Add($userBox)
 [void](Label $d 'Senha' 16 138 398 22)
 $passBox=New-Object Windows.Forms.TextBox;$passBox.UseSystemPasswordChar=$true;$passBox.SetBounds(16,160,398,26);$d.Controls.Add($passBox)
 $mode=Label $d '' 16 192 398 44
 $enter=New-Object Windows.Forms.Button;$enter.Text='Entrar';$enter.SetBounds(16,242,190,40);$d.Controls.Add($enter);$d.AcceptButton=$enter
 $cancel=New-Object Windows.Forms.Button;$cancel.Text='Cancelar';$cancel.SetBounds(224,242,190,40);$cancel.DialogResult='Cancel';$d.Controls.Add($cancel);$d.CancelButton=$cancel
 [void](Label $d 'Acesso de emergência (senha master)' 16 296 398 22)
 $masterBox=New-Object Windows.Forms.TextBox;$masterBox.UseSystemPasswordChar=$true;$masterBox.SetBounds(16,318,398,26);$d.Controls.Add($masterBox)
 $masterBtn=New-Object Windows.Forms.Button;$masterBtn.Text='Entrar com a master';$masterBtn.SetBounds(16,352,398,38);$d.Controls.Add($masterBtn)
 if(-not $master){$masterBox.Enabled=$false;$masterBtn.Enabled=$false}
 $enter.Add_Click({
  $u=$userBox.Text.Trim();$p=$passBox.Text
  if(-not $u -or -not $p){$mode.Text='Digite usuário e senha.';return}
  $mode.Text='Validando...';[Windows.Forms.Application]::DoEvents()
  $online=GMJLoginOnline $u $p
  if($online -eq 'ok'){
   try{GMJAccessWrite $u $p}catch{}
   $script:gmjOperator=$u;$script:gmjOperatorMode='online'
   $state.Done=$true;$d.DialogResult='OK';$d.Close();return
  }
  if($online -eq 'negado'){$mode.Text='Usuário ou senha não conferem (resposta da Central).';return}
  $data=GMJAccessRead $accessPath
  if(-not $data){$mode.Text='Sem conexão com a Central e este pendrive ainda não tem uma entrada registrada. A primeira entrada de cada pendrive precisa ser online, uma vez.';return}
  if([string]$data['USUARIO'] -ine $u){$mode.Text='O registro deste pendrive é de outro usuário. Entre online uma vez com o seu usuário para trocar.';return}
  $validOk=$false;$valid=[datetime]::MinValue
  if($data.ContainsKey('VALIDADE')){$validOk=[datetime]::TryParseExact([string]$data['VALIDADE'],'yyyy-MM-dd',[Globalization.CultureInfo]::InvariantCulture,[Globalization.DateTimeStyles]::None,[ref]$valid)}
  if(-not $validOk -or (Get-Date).Date -gt $valid.Date){$mode.Text='O registro offline deste pendrive venceu. Entre online uma vez para renovar.';return}
  if(-not (GMJAccessVerify $data $p)){$mode.Text='Senha não confere com o registro deste pendrive.';return}
  $script:gmjOperator=$u;$script:gmjOperatorMode=('offline — validade até '+$valid.ToString('dd/MM/yyyy'))
  $state.Done=$true;$d.DialogResult='OK';$d.Close()
 }.GetNewClosure())
 $masterBtn.Add_Click({
  $p=$masterBox.Text
  if(-not $p){$mode.Text='Digite a senha master.';return}
  if($master -and (GMJAccessVerify $master $p)){
   $script:gmjOperator='MASTER';$script:gmjOperatorMode='emergência (master)'
   $state.Done=$true;$d.DialogResult='OK';$d.Close();return
  }
  $mode.Text='Senha master não confere.'
 }.GetNewClosure())
 try{return ($d.ShowDialog() -eq 'OK' -and $state.Done)}finally{$d.Dispose()}
}
function GMJRequireLogin {
 # Item 1 (metade local) com INTERRUPTOR (decisao do Ricardo em
 # 26/12/2026): o login so e EXIGIDO quando existe o arquivo
 # GMJ-Acesso-Obrigatorio.txt ao lado do EXE (mesma pasta dos
 # .dat de acesso). Sem o interruptor — como o pacote 1.7.0 e
 # publicado — o app abre direto, sem tela e sem aviso: so uma
 # linha discreta no log de acesso. O interruptor chega pelo
 # canal quando o endpoint /recovery/login existir na Central;
 # ai o comportamento completo volta (online/offline/master,
 # sem convidado). No WinPE vale a mesma regra.
 if($SelfTest){return $true}
 $switchPath=Join-Path (GMJAccessDir) 'GMJ-Acesso-Obrigatorio.txt'
 if(-not (Test-Path -LiteralPath $switchPath -PathType Leaf)){
  GMJStartupLog 'acesso.log' 'Login desativado (interruptor ausente) — abertura livre'
  $status.Text='Pronto. Atendimento por: (login desativado).'
  return $true
 }
 $ok=$false
 try{$ok=GMJLoginDialog}catch{GMJStartupLog 'acesso.log' ('Falha inesperada no login: '+$_.Exception.Message);$ok=$false}
 if($ok){
  $env:GMJ_OPERADOR=$script:gmjOperator
  $status.Text=('Pronto. Atendimento por: '+$script:gmjOperator+' ('+$script:gmjOperatorMode+').')
  GMJStartupLog 'acesso.log' ('Login aceito: '+$script:gmjOperator+' | modo '+$script:gmjOperatorMode)
 }
 return $ok
}
function GMJMachineSerial {
 if($script:gmjSerialCache){return $script:gmjSerialCache}
 $sn=''
 try{$sn=[string](Get-CimInstance Win32_BIOS -ErrorAction Stop | Select-Object -First 1).SerialNumber}catch{}
 if($null -eq $sn){$sn=''}
 $sn=$sn.Trim()
 if($sn -match '^(To be filled.*|Default string|None|N/A|0+)$'){$sn=''}
 $script:gmjSerialCache=$sn
 return $sn
}
function GMJHistoryFile {return (Join-Path $script:gmjPortableRoot 'GMJ-Historico-Maquinas.txt')}
function GMJHistoryAdd([string]$type,[string]$note){
 # Item 6: uma linha por atendimento salvo, na raiz de dados:
 # data | serie | computador | tipo | nota | operador.
 try{
  $sn=GMJMachineSerial;if(-not $sn){$sn='n/d'}
  $clean={param($v) (([string]$v) -replace '[\|\r\n]+',' ').Trim()}
  $line='{0} | {1} | {2} | {3} | {4} | {5}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm'),(& $clean $sn),(& $clean $env:COMPUTERNAME),(& $clean $type),(& $clean $note),(& $clean $script:gmjOperator)
  [IO.File]::AppendAllText((GMJHistoryFile),($line+[Environment]::NewLine),[Text.Encoding]::UTF8)
 }catch{}
}
function GMJHistoryRecords {
 $sn=GMJMachineSerial;if(-not $sn){return @()}
 $file=GMJHistoryFile;if(-not (Test-Path -LiteralPath $file -PathType Leaf)){return @()}
 $out=@()
 try{
  foreach($line in [IO.File]::ReadAllLines($file)){
   $p=$line -split '\|'
   if($p.Count -lt 4){continue}
   if($p[1].Trim() -ine $sn){continue}
   $out+=@([pscustomobject]@{Data=$p[0].Trim();Tipo=$p[3].Trim();Nota=$(if($p.Count -ge 5){$p[4].Trim()}else{''})})
  }
 }catch{}
 return $out
}
function GMJHistorySummaryText {
 $r=@(GMJHistoryRecords);if(-not $r.Count){return $null}
 $last=$r[$r.Count-1]
 return ('Esta máquina já foi atendida '+$r.Count+$(if($r.Count -eq 1){' vez'}else{' vezes'})+' — último em '+$last.Data+': '+$last.Tipo)
}
function GMJMachineLabel([string]$service,[string]$note){
 # Item 8: etiqueta em HTML (previa no navegador padrao,
 # impressora comum). Sem depender de impressora de etiquetas.
 $sn=GMJMachineSerial;if(-not $sn){$sn='n/d'}
 $esc={param($v) [Net.WebUtility]::HtmlEncode([string]$v)}
 $html='<!DOCTYPE html><html><head><meta charset="utf-8"><title>Etiqueta GMJ</title><style>body{font-family:Segoe UI,Arial,sans-serif}.etq{border:2px solid #17263D;padding:14px 16px;width:90mm}h1{font-size:15pt;margin:0 0 6px}table{font-size:11pt}td{padding:2px 8px 2px 0}</style></head><body><div class="etq"><h1>'+(& $esc $env:COMPUTERNAME)+'</h1><table>'+
 '<tr><td><b>Série</b></td><td>'+(& $esc $sn)+'</td></tr>'+
 '<tr><td><b>Data</b></td><td>'+(Get-Date -Format 'dd/MM/yyyy HH:mm')+'</td></tr>'+
 '<tr><td><b>Serviço</b></td><td>'+(& $esc $service)+'</td></tr>'+
 $(if($note){'<tr><td><b>Resultado</b></td><td>'+(& $esc $note)+'</td></tr>'}else{''})+
 '<tr><td><b>Técnico</b></td><td>'+(& $esc $script:gmjOperator)+'</td></tr>'+
 '</table><p style="font-size:9pt">GMJ Recovery Pro — cole esta etiqueta no gabinete.</p></div></body></html>'
 $file=Join-Path $env:TEMP ('GMJ-Etiqueta-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.html')
 [IO.File]::WriteAllText($file,$html,[Text.Encoding]::UTF8)
 if($pe){Info ('Etiqueta gerada: '+$file)}else{Start-Process $file}
}
function GMJShowMachineHistory {
 $sn=GMJMachineSerial
 if(-not $sn){Info 'Não foi possível ler o número de série desta máquina; o histórico por máquina fica indisponível.';return}
 $r=@(GMJHistoryRecords)
 if(-not $r.Count){Info 'Nenhum atendimento anterior registrado para esta máquina neste pendrive.';return}
 $d=New-Object Windows.Forms.Form;$d.Text='Histórico desta máquina';$d.StartPosition='CenterParent';$d.ClientSize=New-Object Drawing.Size(720,480);$d.Font=New-Object Drawing.Font('Segoe UI',10)
 $head=Label $d ($env:COMPUTERNAME+'  ·  Série '+$sn+'  ·  '+$r.Count+' atendimento(s) neste pendrive') 16 12 688 28;$head.Font=New-Object Drawing.Font('Segoe UI',11,[Drawing.FontStyle]::Bold)
 $box=New-Object Windows.Forms.TextBox;$box.Multiline=$true;$box.ReadOnly=$true;$box.ScrollBars='Vertical';$box.SetBounds(16,46,688,360);$d.Controls.Add($box)
 $box.Text=(@($r|ForEach-Object {$_.Data+'  ·  '+$_.Tipo+$(if($_.Nota){'  ·  '+$_.Nota}else{''})}) -join [Environment]::NewLine)
 $panel=New-Object Windows.Forms.FlowLayoutPanel;$panel.Dock='Bottom';$panel.Height=48;$d.Controls.Add($panel)
 $labelBtn=New-Object Windows.Forms.Button;$labelBtn.Text='Imprimir etiqueta';$labelBtn.Width=170;$labelBtn.Height=34;$panel.Controls.Add($labelBtn)
 $last=$r[$r.Count-1]
 $labelBtn.Add_Click({GMJMachineLabel $last.Tipo $last.Nota}.GetNewClosure())
 $close=New-Object Windows.Forms.Button;$close.Text='Fechar';$close.Width=110;$close.Height=34;$close.DialogResult='Cancel';$panel.Controls.Add($close);$d.CancelButton=$close
 GMJApplyControlPalette $d $script:gmjPalette
 try{[void]$d.ShowDialog($f)}finally{$d.Dispose()}
}
function GMJCpuTemperature {
 # Mesmas rotas honestas do item 3e: zonas termicas ACPI e
 # sensores do OpenHardwareMonitor/LibreHardwareMonitor.
 # Sem valor plausivel, devolve $null (nunca estima).
 try{
  $zones=@(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction Stop)
  foreach($z in $zones){$c=[Math]::Round(($z.CurrentTemperature/10)-273.15,0);if($c -ge 20 -and $c -le 110){return [double]$c}}
 }catch{}
 foreach($ns in @('root/OpenHardwareMonitor','root/LibreHardwareMonitor')){
  try{
   $ss=@(Get-CimInstance -Namespace $ns -ClassName Sensor -ErrorAction Stop | Where-Object {$_.SensorType -eq 'Temperature' -and $_.Name -match 'CPU|Core|Package'})
   foreach($s in $ss){$v=[double]$s.Value;if($v -ge 20 -and $v -le 110){return $v}}
  }catch{}
 }
 return $null
}
function GMJBenchVerdict {
 # Item 4: bateria rapida ANTES de decidir formatar.
 $d=New-Object Windows.Forms.Form;$d.Text='Veredito de bancada';$d.StartPosition='CenterParent';$d.ClientSize=New-Object Drawing.Size(760,570);$d.Font=New-Object Drawing.Font('Segoe UI',10)
 [void](Label $d 'Bateria rápida, sem formatar nada: memória (leitura rápida), disco, bateria e temperatura. No fim, a frase de decisão.' 16 12 728 40)
 $box=New-Object Windows.Forms.TextBox;$box.Multiline=$true;$box.ReadOnly=$true;$box.ScrollBars='Vertical';$box.SetBounds(16,58,728,388);$d.Controls.Add($box)
 $panel=New-Object Windows.Forms.FlowLayoutPanel;$panel.Dock='Bottom';$panel.Height=48;$d.Controls.Add($panel)
 $run=New-Object Windows.Forms.Button;$run.Text='Executar bateria';$run.Width=180;$run.Height=34;$panel.Controls.Add($run)
 $save=New-Object Windows.Forms.Button;$save.Text='Salvar no relatório';$save.Width=180;$save.Height=34;$save.Enabled=$false;$panel.Controls.Add($save)
 $close=New-Object Windows.Forms.Button;$close.Text='Fechar';$close.Width=110;$close.Height=34;$close.DialogResult='Cancel';$panel.Controls.Add($close);$d.CancelButton=$close
 $state=[pscustomobject]@{Lines=$null;Verdict=''}
 $run.Add_Click({
  $run.Enabled=$false;$box.Text='Coletando...';[Windows.Forms.Application]::DoEvents()
  $lines=@('GMJ Recovery Pro | Veredito de bancada','Máquina: '+$env:COMPUTERNAME+'  ·  '+(Get-Date -Format 'dd/MM/yyyy HH:mm'),'')
  $warn=@();$fatal=''
  $ramTxt='n/d'
  try{$os=Get-CimInstance Win32_OperatingSystem -ErrorAction Stop;$ramGB=[Math]::Round($os.TotalVisibleMemorySize/1MB,1);$freeGB=[Math]::Round($os.FreePhysicalMemory/1MB,1);$ramTxt=($ramGB.ToString()+' GiB no total, '+$freeGB.ToString()+' GiB livres agora (leitura rápida, sem teste de estresse nem de boot)');if($ramGB -lt 3.5){$warn+=('pouca memória RAM ('+$ramGB.ToString()+' GiB) para o Windows atual')}}catch{}
  $lines+=('Memória RAM: '+$ramTxt)
  try{
   $pds=@(Get-PhysicalDisk -ErrorAction Stop)
   if(-not $pds.Count){$lines+=('Disco: nenhum disco informado pelo provedor.')}
   foreach($pd in $pds){
    $lines+=('Disco: '+$pd.FriendlyName+' | '+$pd.MediaType+' | saúde reportada: '+$pd.HealthStatus)
    if([string]$pd.HealthStatus -eq 'Unhealthy'){$fatal='disco com falha indicada ('+$pd.FriendlyName+')'}
    elseif([string]$pd.HealthStatus -eq 'Warning'){$warn+=('disco em atenção ('+$pd.FriendlyName+')')}
   }
  }catch{$lines+=('Disco: provedor de armazenamento indisponível nesta máquina.')}
  $batTxt='não detectada (desktop ou sem leitura de saúde)'
  try{
   $design=@(Get-CimInstance -Namespace root/wmi -ClassName BatteryStaticData -ErrorAction Stop)
   $full=@(Get-CimInstance -Namespace root/wmi -ClassName BatteryFullChargedCapacity -ErrorAction Stop)
   $done=$false
   foreach($dd in $design){$m=@($full|Where-Object {$_.InstanceName -eq $dd.InstanceName});if($m.Count -eq 1 -and $dd.DesignedCapacity -gt 0 -and $m[0].FullChargedCapacity -gt 0){$health=[Math]::Round(100*$m[0].FullChargedCapacity/$dd.DesignedCapacity,1);$batTxt=($health.ToString()+'% da capacidade de fábrica');$done=$true;if($health -lt 50){$warn+=('bateria desgastada ('+$health.ToString()+'% da capacidade de fábrica)')}}}
   if(-not $done){$b=@(Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue);if($b.Count){$batTxt=('presente, carga atual de '+$b[0].EstimatedChargeRemaining+'% (saúde não informada pelo hardware)')}}
  }catch{}
  $lines+=('Bateria: '+$batTxt)
  $temp=GMJCpuTemperature
  if($null -ne $temp){$lines+=('Temperatura do processador: '+$temp.ToString()+' °C');if($temp -ge 90){$warn+=('processador muito quente ('+$temp.ToString()+' °C) — confira cooler e pasta térmica')}}
  else{$lines+=('Temperatura do processador: não disponível nesta máquina')}
  $verdict=if($fatal){'Não vale formatar — '+$fatal+'. Priorize salvar os dados.'}elseif($warn.Count){'Formatar com ressalvas: '+($warn -join '; ')+'.'}else{'Vale formatar — o hardware respondeu bem na bateria rápida.'}
  $lines+=('');$lines+=('VEREDITO: '+$verdict)
  $box.Text=$lines -join [Environment]::NewLine
  $state.Lines=$lines;$state.Verdict=$verdict;$save.Enabled=$true;$run.Enabled=$true
 }.GetNewClosure())
 $save.Add_Click({
  if(-not $state.Lines){return}
  $dir=GMJReportsDir;$stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
  $txt=Join-Path $dir ('Bancada-'+$stamp+'.txt');[IO.File]::WriteAllLines($txt,[string[]]$state.Lines,[Text.Encoding]::UTF8)
  $pdf=Join-Path $dir ('Bancada-'+$stamp+'.pdf');try{GMJReportPdf $pdf ([string[]]$state.Lines)}catch{}
  GMJHistoryAdd 'Veredito de bancada' $state.Verdict
  Info ("Relatório salvo:`n"+$txt+"`n"+$pdf)
 }.GetNewClosure())
 GMJApplyControlPalette $d $script:gmjPalette
 try{[void]$d.ShowDialog($f)}finally{$d.Dispose()}
}
function GMJDeliveryChecks {
 $rows=@()
 try{
  $lic=@(Get-CimInstance SoftwareLicensingProduct -Filter "ApplicationID='55c92734-d682-4d71-983e-d6ec3f16059f' AND PartialProductKey IS NOT NULL" -ErrorAction Stop)
  if($lic.Count -and [int]$lic[0].LicenseStatus -eq 1){$rows+=@([pscustomobject]@{Item='Windows ativado';Estado='Passou';Detalhe=('Licença ativa ('+$lic[0].Name+')')})}
  elseif($lic.Count){$rows+=@([pscustomobject]@{Item='Windows ativado';Estado='Não passou';Detalhe=('Licença encontrada, mas não ativa (estado '+$lic[0].LicenseStatus+')')})}
  else{$rows+=@([pscustomobject]@{Item='Windows ativado';Estado='n/d';Detalhe='Nenhuma licença com chave parcial encontrada.'})}
 }catch{$rows+=@([pscustomobject]@{Item='Windows ativado';Estado='n/d';Detalhe='Consulta de licenciamento indisponível.'})}
 try{
  $badDev=@(Get-CimInstance Win32_PnPEntity -Filter 'ConfigManagerErrorCode <> 0' -ErrorAction Stop)
  if($badDev.Count){$rows+=@([pscustomobject]@{Item='Drivers sem erro';Estado='Não passou';Detalhe=($badDev.Count.ToString()+' dispositivo(s) com erro: '+(($badDev|Select-Object -First 3|ForEach-Object {$_.Name}) -join '; '))})}
  else{$rows+=@([pscustomobject]@{Item='Drivers sem erro';Estado='Passou';Detalhe='Nenhum dispositivo com erro.'})}
 }catch{$rows+=@([pscustomobject]@{Item='Drivers sem erro';Estado='n/d';Detalhe='Consulta de dispositivos indisponível.'})}
 try{
  $up=@(Get-NetAdapter -ErrorAction Stop | Where-Object {$_.Status -eq 'Up'})
  if($up.Count){$rows+=@([pscustomobject]@{Item='Rede conectada';Estado='Passou';Detalhe=($up.Count.ToString()+' adaptador(es) ativo(s): '+(($up|Select-Object -First 2|ForEach-Object {$_.Name}) -join '; '))})}
  else{$rows+=@([pscustomobject]@{Item='Rede conectada';Estado='Não passou';Detalhe='Nenhum adaptador de rede ativo.'})}
 }catch{
  try{$up2=@(Get-CimInstance Win32_NetworkAdapter -ErrorAction Stop | Where-Object {$_.NetConnectionStatus -eq 2});if($up2.Count){$rows+=@([pscustomobject]@{Item='Rede conectada';Estado='Passou';Detalhe='Adaptador conectado (consulta reserva).'})}else{$rows+=@([pscustomobject]@{Item='Rede conectada';Estado='Não passou';Detalhe='Nenhum adaptador conectado.'})}}catch{$rows+=@([pscustomobject]@{Item='Rede conectada';Estado='n/d';Detalhe='Consulta de rede indisponível.'})}
 }
 try{
  $svc=@(Get-Service -Name 'AgenteCPD*' -ErrorAction Stop)
  if($svc.Count){$s0=$svc[0];if($s0.Status -eq 'Running'){$rows+=@([pscustomobject]@{Item='Agente CPD';Estado='Passou';Detalhe=('Serviço '+$s0.Name+' instalado e rodando (somente leitura; nada foi alterado)')})}else{$rows+=@([pscustomobject]@{Item='Agente CPD';Estado='Não passou';Detalhe=('Serviço '+$s0.Name+' instalado, mas está '+$s0.Status)})}}
  else{$rows+=@([pscustomobject]@{Item='Agente CPD';Estado='n/d';Detalhe='Serviço do Agente CPD não localizado nesta máquina.'})}
 }catch{$rows+=@([pscustomobject]@{Item='Agente CPD';Estado='n/d';Detalhe='Consulta de serviços indisponível.'})}
 try{
  $di=New-Object IO.DriveInfo($env:SystemDrive+'\');$pct=[Math]::Round(100*$di.TotalFreeSpace/$di.TotalSize,1)
  if($pct -ge 10){$rows+=@([pscustomobject]@{Item='Espaço livre no sistema';Estado='Passou';Detalhe=($pct.ToString()+'% livres')})}
  else{$rows+=@([pscustomobject]@{Item='Espaço livre no sistema';Estado='Não passou';Detalhe=('Só '+$pct.ToString()+'% livres')})}
 }catch{$rows+=@([pscustomobject]@{Item='Espaço livre no sistema';Estado='n/d';Detalhe='Consulta de espaço indisponível.'})}
 return $rows
}
function GMJDeliveryChecklist {
 # Item 5: conferencia pos-instalacao, item por item, com o
 # relatorio "pronto pra entregar" e a etiqueta (item 8).
 $d=New-Object Windows.Forms.Form;$d.Text='Checklist de entrega';$d.StartPosition='CenterParent';$d.ClientSize=New-Object Drawing.Size(780,540);$d.Font=New-Object Drawing.Font('Segoe UI',10)
 [void](Label $d 'Confira a máquina antes de entregar. Nada é alterado: é só leitura.' 16 12 748 28)
 $grid=New-Object Windows.Forms.ListView;$grid.View='Details';$grid.FullRowSelect=$true;$grid.SetBounds(16,44,748,380);[void]$grid.Columns.Add('Item',230);[void]$grid.Columns.Add('Estado',100);[void]$grid.Columns.Add('Detalhe',400);$d.Controls.Add($grid)
 $panel=New-Object Windows.Forms.FlowLayoutPanel;$panel.Dock='Bottom';$panel.Height=48;$d.Controls.Add($panel)
 $run=New-Object Windows.Forms.Button;$run.Text='Conferir agora';$run.Width=160;$run.Height=34;$panel.Controls.Add($run)
 $reportBtn=New-Object Windows.Forms.Button;$reportBtn.Text='Gerar relatório de entrega';$reportBtn.Width=210;$reportBtn.Height=34;$reportBtn.Enabled=$false;$panel.Controls.Add($reportBtn)
 $labelBtn=New-Object Windows.Forms.Button;$labelBtn.Text='Imprimir etiqueta';$labelBtn.Width=160;$labelBtn.Height=34;$panel.Controls.Add($labelBtn)
 $close=New-Object Windows.Forms.Button;$close.Text='Fechar';$close.Width=110;$close.Height=34;$close.DialogResult='Cancel';$panel.Controls.Add($close);$d.CancelButton=$close
 $state=[pscustomobject]@{Rows=$null}
 $run.Add_Click({
  $grid.Items.Clear()
  $rows=@(GMJDeliveryChecks)
  foreach($r in $rows){$it=New-Object Windows.Forms.ListViewItem($r.Item);[void]$it.SubItems.Add($r.Estado);[void]$it.SubItems.Add($r.Detalhe);[void]$grid.Items.Add($it)}
  $state.Rows=$rows;$reportBtn.Enabled=$true
 }.GetNewClosure())
 $summary={if($state.Rows){$ok=@($state.Rows|Where-Object {$_.Estado -eq 'Passou'}).Count;($ok.ToString()+' de '+$state.Rows.Count.ToString()+' itens OK')}else{''}}
 $reportBtn.Add_Click({
  if(-not $state.Rows){return}
  $sn=GMJMachineSerial;if(-not $sn){$sn='n/d'}
  $lines=@('GMJ Recovery Pro | Checklist de entrega','Máquina: '+$env:COMPUTERNAME+'  ·  Série: '+$sn+'  ·  '+(Get-Date -Format 'dd/MM/yyyy HH:mm'),'Atendimento por: '+$script:gmjOperator,'')
  foreach($r in $state.Rows){$lines+=($r.Item+': '+$r.Estado+' — '+$r.Detalhe)}
  $lines+=('');$lines+=('Resumo: '+(& $summary));$lines+=('');$lines+=('Entregue por: ______________________________');$lines+=('Recebido por: ______________________________')
  $dir=GMJReportsDir;$stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
  $txt=Join-Path $dir ('Entrega-'+$stamp+'.txt');[IO.File]::WriteAllLines($txt,[string[]]$lines,[Text.Encoding]::UTF8)
  $pdf=Join-Path $dir ('Entrega-'+$stamp+'.pdf');try{GMJReportPdf $pdf ([string[]]$lines)}catch{}
  GMJHistoryAdd 'Checklist de entrega' (& $summary)
  Info ("Relatório de entrega salvo:`n"+$txt+"`n"+$pdf)
 }.GetNewClosure())
 $labelBtn.Add_Click({GMJMachineLabel 'Checklist de entrega' (& $summary)}.GetNewClosure())
 GMJApplyControlPalette $d $script:gmjPalette
 try{[void]$d.ShowDialog($f)}finally{$d.Dispose()}
}
function GMJGuardMode {
 # Item 7: tela simples pro guarda — um botao, medicao
 # somente-leitura, codigo curto do atendimento e o resumo
 # pronto pra copiar. Nenhuma opcao destrutiva nesta tela.
 if($pe){Info 'O modo guarda roda no Windows iniciado. No WinPE, use Saúde do HD e SSD e o Diagnóstico.';return}
 $d=New-Object Windows.Forms.Form;$d.Text='Modo guarda — diagnóstico rápido';$d.StartPosition='CenterParent';$d.ClientSize=New-Object Drawing.Size(720,620);$d.Font=New-Object Drawing.Font('Segoe UI',11)
 $title=Label $d 'Diagnóstico rápido da máquina' 20 14 680 40;$title.Font=New-Object Drawing.Font('Segoe UI',16,[Drawing.FontStyle]::Bold)
 [void](Label $d 'Toque em Iniciar diagnóstico e aguarde. Nada será alterado no computador.' 20 56 680 30)
 $go=New-Object Windows.Forms.Button;$go.Text='Iniciar diagnóstico';$go.SetBounds(20,92,680,56);$go.Font=New-Object Drawing.Font('Segoe UI',14,[Drawing.FontStyle]::Bold);$d.Controls.Add($go)
 $codeLbl=Label $d '' 20 158 680 46;$codeLbl.Font=New-Object Drawing.Font('Segoe UI',18,[Drawing.FontStyle]::Bold)
 $box=New-Object Windows.Forms.TextBox;$box.Multiline=$true;$box.ReadOnly=$true;$box.ScrollBars='Vertical';$box.SetBounds(20,208,680,300);$d.Controls.Add($box)
 $panel=New-Object Windows.Forms.FlowLayoutPanel;$panel.Dock='Bottom';$panel.Height=52;$d.Controls.Add($panel)
 $copy=New-Object Windows.Forms.Button;$copy.Text='Copiar resumo';$copy.Width=170;$copy.Height=36;$copy.Enabled=$false;$panel.Controls.Add($copy)
 $close=New-Object Windows.Forms.Button;$close.Text='Fechar';$close.Width=120;$close.Height=36;$close.DialogResult='Cancel';$panel.Controls.Add($close);$d.CancelButton=$close
 $go.Add_Click({
  $go.Enabled=$false;$codeLbl.Text='Medindo...';[Windows.Forms.Application]::DoEvents()
  $snap=$null;try{$snap=GMJCollectAutoPilot}catch{}
  $lines=@('GMJ Recovery Pro — Diagnóstico rápido (modo guarda)')
  if($snap){
   $lines+=('Máquina: '+$snap.Computer+'  ·  '+$snap.Time);$lines+=('')
   foreach($row in $snap.Rows){$lines+=($row.Area+': '+$row.Value+' ['+$row.State+']')}
  }else{$lines+=('Não foi possível coletar a medição completa desta vez.')}
  try{foreach($pd in @(Get-PhysicalDisk -ErrorAction Stop)){$lines+=('Disco: '+$pd.FriendlyName+' | '+$pd.MediaType+' | saúde: '+$pd.HealthStatus)}}catch{}
  $sha=[Security.Cryptography.SHA256]::Create();try{$digest=([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes(($lines -join "`n"))))).Replace('-','')}finally{$sha.Dispose()}
  $code='GMJ-'+$digest.Substring(0,6).ToUpperInvariant()
  $lines+=('');$lines+=('Código do atendimento: '+$code)
  $lines+=('Envie este resumo e o código ao CPD.')
  $dir=GMJReportsDir;$stamp=Get-Date -Format 'yyyyMMdd-HHmmss'
  $txt=Join-Path $dir ('ModoGuarda-'+$stamp+'.txt');[IO.File]::WriteAllLines($txt,[string[]]$lines,[Text.Encoding]::UTF8)
  try{GMJReportPdf (Join-Path $dir ('ModoGuarda-'+$stamp+'.pdf')) ([string[]]$lines)}catch{}
  GMJHistoryAdd 'Modo guarda' ('código '+$code)
  $box.Text=$lines -join [Environment]::NewLine
  $codeLbl.Text=('Código do atendimento: '+$code)
  $copy.Enabled=$true;$go.Enabled=$true
 }.GetNewClosure())
 $copy.Add_Click({if($box.Text){[Windows.Forms.Clipboard]::SetText($box.Text);$copy.Text='Copiado'}}.GetNewClosure())
 GMJApplyControlPalette $d $script:gmjPalette
 try{[void]$d.ShowDialog($f)}finally{$d.Dispose()}
}
# A autoconferencia roda AGORA: antes de qualquer modulo do
# payload ser carregado (as dot-sources vem depois, no corpo
# principal). Nunca trava a abertura.
try{GMJSelfCheck}catch{try{GMJSelfCheckLog ('Autoconferencia interrompida: '+$_.Exception.Message)}catch{}}""")
    return text


# ------------- parte final: hospedeiro (ganchos nas telas atuais)
def fix_recovery_final_b(text):
    # A caixa do relatorio do Diagnostico perde a ancora Bottom
    # (altura fixa de 400 px): assim ela nunca cobre o rotulo e
    # o botao do historico, colocados logo abaixo dela.
    text = edit(text,
        "$report.Anchor='Top,Bottom,Left,Right'",
        "$report.Anchor='Top,Left,Right'")

    # Diagnostico: salvar registra no historico entre modulos;
    # rotulo com o resumo dos atendimentos anteriores DESTA
    # maquina + botao do historico completo (item 6).
    text = edit(text,
        """$d.FileName='GMJ-Diagnostico.txt';try{if($d.ShowDialog() -eq 'OK'){[IO.File]::WriteAllText($d.FileName,$report.Text)}}finally{$d.Dispose()}})
[void](Button $diag 'PC lento | Analisar lentidão' 406 15 300 {GMJPerformance})""",
        """$d.FileName='GMJ-Diagnostico.txt';try{if($d.ShowDialog() -eq 'OK'){[IO.File]::WriteAllText($d.FileName,$report.Text);GMJHistoryAdd 'Diagnóstico geral' ''}}finally{$d.Dispose()}})
$script:gmjDiagHistoryLabel=Label $diag '' 16 484 540 24
[void](Button $diag 'Histórico desta máquina' 566 480 230 {GMJShowMachineHistory})
try{$gmjHistTxt=GMJHistorySummaryText;if($gmjHistTxt){$script:gmjDiagHistoryLabel.Text=$gmjHistTxt}}catch{}
[void](Button $diag 'PC lento | Analisar lentidão' 406 15 300 {GMJPerformance})""")

    # Inicio: tres cartoes novos (bancada, checklist, guarda).
    # Entram no fluxo de cartoes como os demais; a ordem primaria
    # existente nao muda e o SelfTest so exige minimos.
    text = edit(text,
        "[void](Button $gmjStartTab 'AutoPilot | Diagnóstico completo' 320 495 285 {GMJAutoPilot})",
        """[void](Button $gmjStartTab 'AutoPilot | Diagnóstico completo' 320 495 285 {GMJAutoPilot})
[void](Button $gmjStartTab "Veredito de bancada`nVale formatar esta máquina?" 20 540 285 {GMJBenchVerdict})
[void](Button $gmjStartTab "Checklist de entrega`nPronto para entregar" 320 540 285 {GMJDeliveryChecklist})
[void](Button $gmjStartTab "Modo guarda`nDiagnóstico rápido e código" 620 540 285 {GMJGuardMode})""")

    # PC lento: exportar o PDF registra o atendimento no
    # historico entre modulos (item 6).
    text = edit(text,
        """    & $export $file ($window.ReportLines())
    [void][Windows.Forms.MessageBox]::Show($window,('Relatório salvo em '+$file),'PC lento')""",
        """    & $export $file ($window.ReportLines())
    GMJHistoryAdd 'PC lento' ''
    [void][Windows.Forms.MessageBox]::Show($window,('Relatório salvo em '+$file),'PC lento')""")

    # O registro de acoes (Central de operacoes) ganha o campo
    # de quem esta atendendo (item 1).
    text = edit(text,
        r" $entry=[pscustomobject]@{Time=[datetime]::Now.ToString('s');Action=($name -split '[\r\n]+')[0];Result=$result;Seconds=[Math]::Round($seconds,1)}",
        r" $entry=[pscustomobject]@{Time=[datetime]::Now.ToString('s');Action=($name -split '[\r\n]+')[0];Result=$result;Seconds=[Math]::Round($seconds,1);Operator=[string]$script:gmjOperator}")

    # Gate do login: depois do caminho -SelfTest (que retorna
    # antes) e logo antes da janela principal aparecer. Com o
    # interruptor presente e sem login, o script retorna e o
    # finally fecha o formulario; sem o interruptor (pacote
    # publicado), GMJRequireLogin devolve $true direto.
    text = edit(text,
        " $gmjUpdateTimer=New-Object Windows.Forms.Timer;$gmjUpdateTimer.Interval=1000",
        """ if(-not (GMJRequireLogin)){return}
 $gmjUpdateTimer=New-Object Windows.Forms.Timer;$gmjUpdateTimer.Interval=1000""")
    return text


# --------------------------------------------------------------------- main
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
                                       'GMJ-170-ReanaliseSemanal', 'Machine(s);',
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
                                             'GMJHistoryAdd')}

with ZipFile(base) as original:
    names = original.namelist()
    for req in REQUIRED:
        if req not in names:
            raise ValueError('Required entry missing from base package: ' + req)
    produced={}
    with ZipFile(output, 'w', ZIP_DEFLATED) as dest:
        for name in names:
            data = original.read(name)
            if name.endswith(('.ps1', '.c', '.cs', '.txt', '.yml', '.py')) and '/GMJ-Fido' not in name:
                text = data.decode('utf-8').replace('1.6.0', '1.7.0').replace('GMJ-160-', 'GMJ-170-')
                if name == 'branding.py':
                    # Native FileVersion 1.7.0.0, same pattern as before.
                    assert text.count('(1<<16)|6,0') == 2
                    text = text.replace('(1<<16)|6,0', '(1<<16)|7,0')
                elif name == 'payload/GMJ-Recovery.ps1':
                    text = fix_recovery_progress(text)
                    text = fix_recovery_final_a(text)
                    text = fix_recovery_final_b(text)
                elif name == 'payload/GMJ-Update.ps1':
                    text = fix_update_resume(text)
                elif name == 'payload/GMJ-Cleanup.ps1':
                    text = fix_cleanup_prune(text)
                    text = fix_cleanup_progress(text)
                elif name == 'payload/Perf-Diagnosis.cs':
                    text = fix_diagnosis_optional(text)
                    text = fix_diagnosis_3d(text)
                    text = fix_diagnosis_3ef(text)
                elif name == 'payload/Perf-Windows.cs':
                    text = fix_windows_optional(text)
                    text = fix_windows_3d(text)
                    text = fix_windows_3ef(text)
                    text = fix_windows_final(text)
                elif name == 'payload/Perf-Adjustments.cs':
                    text = fix_adjustments_optional(text)
                    text = fix_adjustments_3d(text)
                elif name == 'payload/Perf-Window.cs':
                    text = fix_window_optional(text)
                    text = fix_window_3d(text)
                    text = fix_window_3ef(text)
                    text = fix_window_final(text)
                elif name == 'payload/GMJ-StorageHealth.ps1':
                    text = fix_storagehealth_3fg(text)
                    text = fix_storagehealth_final(text)
                data = text.encode('utf-8')
            produced[name]=data
            dest.writestr(name, data)
        # Parte final (item 9): o manifesto de integridade e
        # calculado sobre os bytes FINAIS de cada .ps1/.cs do
        # payload ja transformado (o EXE fica fora por desenho:
        # ele se valida pelo atualizador) e entra como arquivo
        # novo do pacote, ao lado dos scripts.
        import hashlib
        man_names=sorted(n for n in produced if n.startswith('payload/') and (n.endswith('.ps1') or n.endswith('.cs')))
        man_lines=['# GMJ Recovery Pro 1.7.0 - manifesto de integridade do payload (SHA-256)']
        for n in man_names:
            man_lines.append(hashlib.sha256(produced[n]).hexdigest()+'  '+n.split('/')[-1])
        produced['payload/GMJ-Manifesto.sha256']=('\n'.join(man_lines)+'\n').encode('utf-8')
        dest.writestr('payload/GMJ-Manifesto.sha256', produced['payload/GMJ-Manifesto.sha256'])

# Final guards, re-reading the produced package.
with ZipFile(output) as check:
    update = check.read('payload/GMJ-Update.ps1').decode('utf-8')
    # Host count is 4 since item 2: GMJReleaseDownload replicates
    # the same fixed allowlist (base URL, worker base, allowlist
    # of GMJReleaseRequest, allowlist of GMJReleaseDownload).
    if update.count('centralgmj.pp.ua') != 4 or "$script:gmjVersion=[version]'1.7.0'" not in update:
        raise ValueError('Update channel or version guard failed in GMJ-Update.ps1')
    if '.Bytes' in update or 'Bytes=$bytes' in update:
        raise ValueError('In-memory download residue in GMJ-Update.ps1')
    for name, markers in MARKERS.items():
        body = check.read(name).decode('utf-8')
        if '1.6.0' in body or any(body.count(m) < 1 for m in markers):
            raise ValueError('Marker/residue guard failed in ' + name)
    # 3g negative guard: the folder question and both locks that
    # depended on it must be GONE from the produced StorageHealth.
    health = check.read('payload/GMJ-StorageHealth.ps1').decode('utf-8')
    for gone in ('Escolha uma pasta de relatórios', 'Não salve o relatório no volume examinado',
                 'Escolha outro disco físico para o relatório.'):
        if gone in health:
            raise ValueError('Removed 3g text still present in GMJ-StorageHealth.ps1: ' + gone)
    # Parte final (item 9): o manifesto precisa listar TODOS os
    # .ps1/.cs do payload (e somente eles), cada um com o
    # SHA-256 dos bytes produzidos neste pacote.
    import hashlib as _hashlib
    man = check.read('payload/GMJ-Manifesto.sha256').decode('utf-8')
    entries = {}
    for line in man.splitlines():
        t = line.strip()
        if not t or t.startswith('#'):
            continue
        h, _, nm = t.partition('  ')
        entries[nm.strip()] = h.strip().lower()
    payload_scripts = sorted(n.split('/')[-1] for n in check.namelist()
                             if n.startswith('payload/') and (n.endswith('.ps1') or n.endswith('.cs')))
    if sorted(entries) != payload_scripts:
        raise ValueError('Manifest coverage guard failed in GMJ-Manifesto.sha256')
    for nm, h in entries.items():
        if _hashlib.sha256(check.read('payload/' + nm)).hexdigest() != h:
            raise ValueError('Manifest hash guard failed for ' + nm)
    # Interruptor do login (decisao do Ricardo, 26/12/2026):
    # (a) a condicao do interruptor precisa existir no gate
    # produzido, com a linha discreta de log; (b) o arquivo do
    # interruptor NAO pode estar no pacote — quem o entrega e o
    # canal, quando o endpoint /recovery/login existir; (c) o
    # manifesto segue cobrindo SOMENTE payload/*.ps1|cs (a guarda
    # de cobertura acima ja compara as duas listas; aqui fica a
    # prova explicita de que o interruptor nao entrou nele).
    recovery = check.read('payload/GMJ-Recovery.ps1').decode('utf-8')
    if recovery.count('GMJ-Acesso-Obrigatorio.txt') < 1 or 'Login desativado (interruptor ausente)' not in recovery or 'Atendimento por: (login desativado)' not in recovery:
        raise ValueError('Login switch guard failed in GMJ-Recovery.ps1')
    if any(n.split('/')[-1] == 'GMJ-Acesso-Obrigatorio.txt' for n in check.namelist()):
        raise ValueError('Login switch file must NOT ship in the package')
    if 'GMJ-Acesso-Obrigatorio' in man:
        raise ValueError('Login switch file leaked into the integrity manifest')

print('1.7.0 (partes 3b+3c+3d+3e+3f+3g+3+2): poda da varredura do Liberar '
      'Espaco, secao Servicos dispensaveis do Windows no PC lento '
      '(DiagTrack, tarefa CompatTelRunner, SysMain, WSearch, autostart '
      'OneDrive; diario de desfazer com valores originais), o lote PC '
      'lento (encerrar vilao agora, dados da maquina, nota de saude '
      '0-100, medicao pos-reinicio GMJ-170-Reanalise, detetive do '
      'vilao que volta, reanalise semanal local), temperatura da CPU '
      'na frente (ACPI/OHM-LHM, desconto na nota), o segundo lote '
      '(O que e isso?, teste de velocidade do disco, varredura rapida '
      'do Defender, detector de duplicadas, evolucao da propria '
      'maquina, a receita) e o 3g (log do volume automatico em '
      'Relatorios, sem pergunta de pasta). Item 3: janela de '
      'progresso reutilizavel (GMJProgressOpen/Step/Close) ligada '
      'na varredura do Liberar Espaco, com percentual estimado e '
      'cancelamento pela flag. Item 2: download retomavel '
      '(GMJReleaseDownload, download.parcial com Range, SHA-256 '
      'sobre o arquivo antes da troca) e rollback manual. Parte '
      'final (itens 9, 1 e 4-8): autoconferencia do pendrive com '
      'manifesto gerado sobre os bytes finais, login local '
      '(online/offline PBKDF2 + master) DESLIGADO por interruptor '
      '(GMJ-Acesso-Obrigatorio.txt ausente do pacote, decisao de '
      '26/12/2026), veredito de bancada, '
      'checklist de entrega, historico entre modulos, modo '
      'guarda e etiqueta. '
      '(GMJStartSwap reusado, botao Voltar para a versao '
      'anterior). Update channel unchanged.')

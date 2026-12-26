"""GMJ Recovery Pro 1.7.2 - PC lento completo (escopo no
ESCOPO.md da 1.7.0, itens 3i, 3j, 3k, 3l e 3m - este ultimo com
as seis ideias aprovadas em lote pelo Ricardo em 26/12/2026 as
10:57). Base: fontes 1.7.1. Conteudo, na ordem de construcao:

3l (GMJ-StorageHealth.ps1, modo 'speed'): a descoberta da letra
do sistema sai do caminho desprotegido - reservas encadeadas
(SystemDirectory -> SystemDrive -> raiz da pasta do Windows via
GetFolderPath), cada passo em try/catch e com validacao do
formato; qualquer falha cai na rota do arquivo grande; a
mensagem de falha de leitura vira texto claro em portugues, sem
excecao crua de .NET.

3i (Perf-Window.cs + Perf-Windows.cs): botao "Gerenciador de
processos" na aba Programas do PC lento abre tela propria com a
lista AO VIVO de processos (nome, PID, CPU %, RAM), atualizada a
cada 2 s por trabalhador em segundo plano, cada linha com
veredito (Pode encerrar / Cuidado / Nunca encerrar - lista de
exclusao do vilao, protecao Central, lista pessoal e o proprio
aplicativo) e o botao Encerrar reusando o KillVillain (mesma
reverificacao de identidade por ticks de inicio). "O que e
isso?" reusado. No WinPE a tela so consulta; nada e encerrado.
O botao mora na barra da aba (Panel), NAO nas barras
FlowLayoutPanel da janela - a contagem exata de 12 botoes do
teste de integracao do host fica intacta (guarda no fim).

3k (Perf-Diagnosis.cs, Perf-Windows.cs, Perf-Adjustments.cs,
Perf-Window.cs): o detector de duplicados (que so exibia
"revisar") passa a montar grupos acionaveis (acesso remoto /
nuvem / antivirus) com os itens ligados a cada ferramenta
(processos, servicos, inicializacao) e o desinstalador
registrado. Na revisao, o operador marca QUAL MANTER por grupo;
as demais sao corrigidas no mesmo ciclo: processo encerrado
(KillVillain), fora da inicializacao (RemoveStartupEntry, no
diario) e servico desativado (registro 'svcd' do diario, com
desfazer). Botao separado e mais forte "Desinstalar" roda o
desinstalador registrado, com aviso forte, FORA do Desfazer.
Protecao Central e lista pessoal valem tambem aqui (ferramenta
protegida = sem acao). Entradas da inicializacao ligadas a um
grupo ganham o rotulo na revisao da Inicializacao.

3m (seis ideias): (1) vigia de lentidao intermitente - tarefa
leve GMJ-172-Vigia (a cada 5 min) roda um ajudante que amostra
~65 s e, com CPU >= 90% em pelo menos 12 de 13 leituras, grava o
episodio com o vilao em Relatorios/Episodios-<data>.txt; a tela
do PC lento liga/desliga e lista os episodios. (2) raio-X do
boot: eventos 101-110 do log Diagnostics-Performance em volta
do ultimo evento 100 viram a lista dos maiores tempos por item;
log desligado/vazio e dito com clareza. (3) plano de energia:
com o plano Economia ativo, um item novo na secao de opcionais
oferece trocar para Alto desempenho, com o plano anterior no
diario (tipo novo 'power', com desfazer que so restaura se o
plano atual ainda for o que o GMJ pos). (4) aba Rede: processos
com conexoes TCP abertas (netstat -ano, sem LISTENING), contagem
e destinos de amostra. (5) restos de desinstalacao: atalho da
pasta de inicializacao com alvo vazio/inexistente vira orfao
tambem, e "Marcar so os seguros" passa a respeitar o Safe
(= orfao) nas entradas de inicializacao. (6) previsao do disco:
o historico por maquina ganha o 7o campo (espaco livre em GiB);
com pontos em >= 2 dias distintos e tendencia de queda, o
diagnostico projeta "neste ritmo, o espaco livre acaba em ~X
dias". Sem dados, nada e mostrado.

3j (anti-congelamento): a rota direta da varredura do Defender
(a que rodava MpCmdRun com ReadToEnd/WaitForExit NA thread da
janela, bloqueando a UI por minutos) passa a rodar assincrona,
com saida por eventos e o veredito entrando no relatorio quando
termina - a janela nao trava mais esperando a varredura. A rota
pela janela de execucao (GMJLiveCommand) fica como estava.

Regras herdadas e guardadas no fim: backup OPCIONAL em tudo;
protecao Central GMJ/Agente CPD e lista pessoal intocaveis;
nenhum texto de erro cru de .NET nas telas novas; bump de
versao 1.7.1 -> 1.7.2 no mesmo mapa global do patch 1.7.1
(texto '1.7.1' e 'GMJ-171-', FileVersion nativa em branding.py,
$script:gmjVersion no GMJ-Update.ps1) e manifesto de
integridade regenerado sobre os bytes finais.
"""

import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

base, output = map(Path, sys.argv[1:3])


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected number of matches for ' + old[:65])
    return text.replace(old, new, 1)


# ---------------- 3l: Teste de velocidade (StorageHealth) ----------------
def fix_storagehealth_speed(text):
    # A linha desprotegida que matava o teste (foto do Ricardo,
    # 26/12/2026): GetPathRoot($env:SystemDirectory) fora de
    # qualquer try/catch. Vira a descoberta com reservas
    # encadeadas, cada passo protegido e validado.
    text = edit(text,
        "   $sysDrive=[IO.Path]::GetPathRoot($env:SystemDirectory).TrimEnd('\\')\n",
        "   $sysDrive=''\n"
        "   try{$r=[IO.Path]::GetPathRoot([string]$env:SystemDirectory);if($r -match '^[A-Za-z]:\\\\$'){$sysDrive=$r.TrimEnd('\\')}}catch{}\n"
        "   if(-not $sysDrive){try{$sd=([string]$env:SystemDrive).Trim();if($sd -match '^[A-Za-z]:$'){$sysDrive=$sd}}catch{}}\n"
        "   if(-not $sysDrive){try{$r=[IO.Path]::GetPathRoot([Environment]::GetFolderPath([Environment+SpecialFolder]::Windows));if($r -match '^[A-Za-z]:\\\\$'){$sysDrive=$r.TrimEnd('\\')}}catch{}}\n")
    # A abertura direta do volume so e tentada com a letra
    # descoberta; sem ela, cai direto na rota do arquivo grande.
    text = edit(text,
        "   try{$stream=[IO.File]::Open('\\\\.\\'+$sysDrive,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite);$src='volume '+$sysDrive+' (leitura direta)'}catch{$stream=$null}\n",
        "   if($sysDrive){try{$stream=[IO.File]::Open('\\\\.\\'+$sysDrive,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite);$src='volume '+$sysDrive+' (leitura direta)'}catch{$stream=$null}}\n")
    # A rota do arquivo grande usa a raiz do Windows descoberta
    # ($env:SystemRoot com reserva pela letra) e fica toda
    # protegida: nenhuma excecao escapa do modo 'speed'.
    text = edit(text,
        "   if($null -eq $stream){\n"
        "    $cands=@()\n"
        "    $dmp=Join-Path $env:SystemRoot 'MEMORY.DMP';if(Test-Path -LiteralPath $dmp){try{$cands+=Get-Item -LiteralPath $dmp}catch{}}\n"
        "    foreach($dir in @((Join-Path $env:SystemRoot 'Installer'),(Join-Path $env:SystemRoot 'SoftwareDistribution\\Download'))){if(Test-Path -LiteralPath $dir){$big=Get-ChildItem -LiteralPath $dir -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 1;if($big){$cands+=$big}}}\n"
        "    $cands=@($cands | Where-Object {$_.Length -ge 32MB} | Sort-Object Length -Descending)\n"
        "    if($cands.Count){try{$stream=[IO.File]::Open($cands[0].FullName,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite);$src='arquivo '+$cands[0].FullName}catch{$stream=$null}}\n"
        "   }\n",
        "   if($null -eq $stream){\n"
        "    try{\n"
        "     $winRoot=if($env:SystemRoot){$env:SystemRoot}elseif($sysDrive){$sysDrive+'\\Windows'}else{''}\n"
        "     $cands=@()\n"
        "     if($winRoot){\n"
        "      $dmp=Join-Path $winRoot 'MEMORY.DMP';if(Test-Path -LiteralPath $dmp){try{$cands+=Get-Item -LiteralPath $dmp}catch{}}\n"
        "      foreach($dir in @((Join-Path $winRoot 'Installer'),(Join-Path $winRoot 'SoftwareDistribution\\Download'))){if(Test-Path -LiteralPath $dir){$big=Get-ChildItem -LiteralPath $dir -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 1;if($big){$cands+=$big}}}\n"
        "     }\n"
        "     $cands=@($cands | Where-Object {$_.Length -ge 32MB} | Sort-Object Length -Descending)\n"
        "     if($cands.Count){try{$stream=[IO.File]::Open($cands[0].FullName,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite);$src='arquivo '+$cands[0].FullName}catch{$stream=$null}}\n"
        "    }catch{$stream=$null}\n"
        "   }\n")
    # Falha de leitura: texto claro, sem a excecao crua de .NET.
    text = edit(text,
        "    }catch{AddLine ('A leitura falhou: '+$_.Exception.Message)}",
        "    }catch{AddLine 'A leitura foi interrompida por uma falha do Windows. Nenhum dado foi alterado; tente de novo ou use o Teste de leitura.'}")
    return text


# ---------------- Perf-Diagnosis.cs: modelos novos ----------------
def fix_diagnosis(text):
    # StartupEntry: grupo de duplicados da entrada e o Safe
    # explicito (item 3m.5: orfao = seguro para "Marcar so os
    # seguros").
    text = edit(text,
        "        internal string Name, Command, Target, Location, Kind, Hive, KeyPath, FilePath;\n",
        "        internal string Name, Command, Target, Location, Kind, Hive, KeyPath, FilePath;\n"
        "        internal string DupCategory;\n")
    text = edit(text,
        "        internal bool Selected;\n"
        "        internal bool Action { get { return !Protected && !PersonalProtected && (Orphan || Duplicate || Updater); } }\n",
        "        internal bool Selected;\n"
        "        internal bool Safe { get { return Orphan; } }\n"
        "        internal bool Action { get { return !Protected && !PersonalProtected && (Orphan || Duplicate || Updater); } }\n")
    # Classes dos duplicados acionaveis (item 3k), logo depois de
    # OptionalItem.
    text = edit(text,
        "        internal bool Action { get { return Available && !Protected && !PersonalProtected; } }\n"
        "    }\n",
        "        internal bool Action { get { return Available && !Protected && !PersonalProtected; } }\n"
        "    }\n"
        "\n"
        "    // 1.7.2 (item 3k): actionable duplicate tools. The 3f\n"
        "    // detector only pointed (\"revisar\"); now each found tool\n"
        "    // carries the items linked to it (running processes,\n"
        "    // services, startup entries) and its registered\n"
        "    // uninstaller, so the review can keep ONE per group and\n"
        "    // fix the others. Protection screens apply per tool:\n"
        "    // a protected tool is never touched.\n"
        "    internal sealed class DupTool\n"
        "    {\n"
        "        internal string Category, Display, Uninstall, QuietUninstall;\n"
        "        internal readonly List<App> Processes = new List<App>();\n"
        "        internal readonly List<ServiceItem> Services = new List<ServiceItem>();\n"
        "        internal readonly List<StartupEntry> Startups = new List<StartupEntry>();\n"
        "        internal bool Protected, PersonalProtected;\n"
        "        internal bool Removable { get { return !Protected && !PersonalProtected; } }\n"
        "    }\n"
        "\n"
        "    internal sealed class DupGroup\n"
        "    {\n"
        "        internal string Category;\n"
        "        internal readonly List<DupTool> Tools = new List<DupTool>();\n"
        "        internal DupTool Keep;\n"
        "        internal bool Actionable { get { return Tools.Count>=2 && Keep!=null && Tools.Any(t=>t.Removable && !Object.ReferenceEquals(t,Keep)); } }\n"
        "    }\n")
    # Campos novos do Study: grupos, raio-X do boot e previsao.
    text = edit(text,
        "        internal readonly List<string> Duplicates = new List<string>();\n",
        "        internal readonly List<string> Duplicates = new List<string>();\n"
        "        internal readonly List<DupGroup> DupGroups = new List<DupGroup>();\n"
        "        // 1.7.2 (item 3m.2): per-item boot times from the\n"
        "        // Diagnostics-Performance log; BootLogNote explains\n"
        "        // (never silently) when that log has nothing.\n"
        "        internal readonly List<string> BootSlow = new List<string>();\n"
        "        internal string BootLogNote;\n"
        "        // 1.7.2 (item 3m.6): free-space forecast from this\n"
        "        // machine's own history; null = not enough data.\n"
        "        internal double? DiskForecastDays;\n"
        "        internal string DiskForecastText;\n")
    text = edit(text,
        "        internal bool CanFixOptional { get { return Optional.Any(x=>x.Action); } }\n",
        "        internal bool CanFixOptional { get { return Optional.Any(x=>x.Action); } }\n"
        "        internal bool CanFixDuplicates { get { return DupGroups.Any(g=>g.Actionable); } }\n")
    # O achado de duplicados passa a apontar a correcao real.
    text = edit(text,
        "            if (Duplicates.Count>0)\n"
        "                Add(1,\"Ferramentas duplicadas\",String.Join(\"; \",Duplicates.ToArray()),\n"
        "                    \"Duas ferramentas da mesma categoria disputam CPU e memória o tempo todo. Mantenha uma só por categoria — a decisão é sua; o GMJ só aponta.\");\n",
        "            if (Duplicates.Count>0)\n"
        "                Add(1,\"Ferramentas duplicadas\",String.Join(\"; \",Duplicates.ToArray()),\n"
        "                    \"Duas ferramentas da mesma categoria disputam CPU e memória o tempo todo.\"+(DupGroups.Count>0?\" Em Corrigir automaticamente, marque a que FICA em cada grupo: as outras são encerradas, saem da inicialização e têm o serviço desativado — tudo registrado no Desfazer ajustes.\":\" Mantenha uma só por categoria — a decisão é sua; o GMJ só aponta.\"));\n")
    # Achados novos (raio-X do boot e previsao do disco), antes da
    # ordenacao final dos achados.
    text = edit(text,
        "            var sorted=Findings.OrderByDescending(x=>x.Level).ToArray();\n",
        "            // ---- 1.7.2 (itens 3m.2 e 3m.6): boot X-ray and\n"
        "            // the free-space forecast. A missing log or too\n"
        "            // little history is said plainly, never invented.\n"
        "            if (BootSlow.Count>0)\n"
        "                Add(1,\"Raio-X do boot\",\"Último início: \"+Num(BootSeconds,\" s\")+\" · maiores tempos por item\",\n"
        "                    String.Join(\"; \",BootSlow.ToArray())+\". São os itens que mais pesaram na abertura medida pelo Windows (log Diagnostics-Performance).\");\n"
        "            else if (BootLogNote!=null)\n"
        "                Add(0,\"Raio-X do boot\",\"detalhe por item indisponível\",\n"
        "                    \"O log de desempenho da abertura (Microsoft-Windows-Diagnostics-Performance) está desligado ou vazio nesta máquina; sem ele não dá para dizer quais itens pesaram no início.\");\n"
        "            if (DiskForecastText!=null)\n"
        "                Add(1,\"Previsão do disco\",DiskForecastText,\n"
        "                    \"Projeção simples pelo histórico de espaço livre desta máquina, gravado pelo PC lento. Arquivos grandes do usuário e a limpeza de temporários mudam o ritmo; confira também a lista de arquivos grandes.\");\n"
        "            var sorted=Findings.OrderByDescending(x=>x.Level).ToArray();\n")
    return text


# ---------------- Perf-Windows.cs: sondagens novas ----------------
def fix_windows(text):
    # O NetworkProbe (item 3m.4) usa Regex e o arquivo nao
    # importa esse namespace; sem esta linha a compilacao falha.
    text = edit(text,
        "using System.Text;\n",
        "using System.Text;\n"
        "using System.Text.RegularExpressions;\n")
    # Contexto ganha os grupos acionaveis e o raio-X do boot.
    text = edit(text,
        "            Temperature(s); Duplicates(s); HistoryRead(s);\n",
        "            Temperature(s); Duplicates(s); DuplicateGroups(s); BootDetail(s); HistoryRead(s);\n")
    # WinPE pelo registro MiniNT (a mesma chave que o host le).
    text = edit(text,
        "        static void OptionalService(Study s,string id,string name,string display,string detail,bool safe)\n",
        "        // 1.7.2 (item 3i): WinPE check for the C# side (the\n"
        "        // host reads the same MiniNT key). The process\n"
        "        // manager shows the list but ends nothing there.\n"
        "        internal static bool IsWinPE()\n"
        "        {\n"
        "            try { using(var k=Registry.LocalMachine.OpenSubKey(@\"SYSTEM\\CurrentControlSet\\Control\\MiniNT\",false)) return k!=null; }\n"
        "            catch { return false; }\n"
        "        }\n"
        "        static void OptionalService(Study s,string id,string name,string display,string detail,bool safe)\n")
    # Item 3m.5: atalho da pasta de inicializacao com alvo vazio
    # (link quebrado de programa desinstalado) tambem e orfao.
    text = edit(text,
        "            foreach(var e in items) { if(e.Protected) continue; e.Orphan = e.Target.Length>0 && !File.Exists(e.Target); }\n",
        "            foreach(var e in items) { if(e.Protected) continue; e.Orphan = (e.Target.Length>0 && !File.Exists(e.Target)) || (e.Kind==\"pasta\" && e.Target.Length==0); }\n")
    # Item 3m.3: plano de energia como item opcional permanente.
    # So o plano Economia entra; o nome vem do powercfg.
    text = edit(text,
        "                        s.Optional.Add(od);\n"
        "                    }\n"
        "                }\n"
        "            }catch { }\n"
        "        }\n",
        "                        s.Optional.Add(od);\n"
        "                    }\n"
        "                }\n"
        "            }catch { }\n"
        "            // ---- 1.7.2 (item 3m.3): the active power plan.\n"
        "            // Only the Saver plan is offered, as a permanent\n"
        "            // journaled change to High performance; the\n"
        "            // plan name shown comes from powercfg itself.\n"
        "            try\n"
        "            {\n"
        "                string planName=null; bool saver=false;\n"
        "                var psi=new ProcessStartInfo(\"powercfg.exe\",\"/getactivescheme\") { UseShellExecute=false, CreateNoWindow=true, RedirectStandardOutput=true, RedirectStandardError=true };\n"
        "                using(var p=Process.Start(psi))\n"
        "                {\n"
        "                    string o=p.StandardOutput.ReadToEnd();\n"
        "                    if(p.WaitForExit(10000))\n"
        "                    {\n"
        "                        if(o.IndexOf(\"a1841308-3541-4fab-bc81-f71556f20b4a\",StringComparison.OrdinalIgnoreCase)>=0) saver=true;\n"
        "                        int a=o.IndexOf('('), b=o.LastIndexOf(')');\n"
        "                        if(a>=0 && b>a) planName=o.Substring(a+1,b-a-1).Trim();\n"
        "                    }\n"
        "                }\n"
        "                if(saver)\n"
        "                {\n"
        "                    var pw=new OptionalItem { Id=\"powerplan\", Kind=\"power\", Name=\"powercfg\",\n"
        "                        Display=\"Plano de energia · \"+(String.IsNullOrEmpty(planName)?\"Economia\":planName),\n"
        "                        Detail=\"trocar para Alto desempenho — o plano econômico limita o processador; o plano atual fica registrado para desfazer\",\n"
        "                        Safe=false, Selected=false, Available=true };\n"
        "                    s.Optional.Add(pw);\n"
        "                }\n"
        "            }catch { }\n"
        "        }\n")
    # Historico: escrita ganha o 7o campo (espaco livre em GiB).
    text = edit(text,
        "                lines.Add(DateTime.Now.ToString(\"yyyy-MM-dd HH:mm:ss\")+\"\\t\"+s.Computer+\"\\t\"+s.BiosSerial+\"\\t\"+s.HealthScore.Value+\"\\t\"+num(s.BootSeconds)+\"\\t\"+num(s.Cpu));\n",
        "                lines.Add(DateTime.Now.ToString(\"yyyy-MM-dd HH:mm:ss\")+\"\\t\"+s.Computer+\"\\t\"+s.BiosSerial+\"\\t\"+s.HealthScore.Value+\"\\t\"+num(s.BootSeconds)+\"\\t\"+num(s.Cpu)+\"\\t\"+num(s.Free));\n")
    # Leitura: coleta os pontos de espaco livre e projeta (3m.6).
    text = edit(text,
        "                int? best=null; double? bestBoot=null,bestCpu=null; string bestDate=null;\n",
        "                int? best=null; double? bestBoot=null,bestCpu=null; string bestDate=null;\n"
        "                var freePoints=new List<KeyValuePair<DateTime,double>>();\n")
    text = edit(text,
        "                    int sc; if(!Int32.TryParse(p[3],out sc)) continue;\n",
        "                    int sc; if(!Int32.TryParse(p[3],out sc)) continue;\n"
        "                    if(p.Length>=7) { DateTime fdt; double ffv; if(DateTime.TryParse(p[0],out fdt) && Double.TryParse(p[6],System.Globalization.NumberStyles.Float,System.Globalization.CultureInfo.InvariantCulture,out ffv) && ffv>0) freePoints.Add(new KeyValuePair<DateTime,double>(fdt,ffv)); }\n")
    text = edit(text,
        "                if(best.HasValue) { s.HistoryBestScore=best; s.HistoryBestDate=bestDate; s.HistoryBestBoot=bestBoot; s.HistoryBestCpu=bestCpu; }\n",
        "                if(best.HasValue) { s.HistoryBestScore=best; s.HistoryBestDate=bestDate; s.HistoryBestBoot=bestBoot; s.HistoryBestCpu=bestCpu; }\n"
        "                // ---- 1.7.2 (item 3m.6): free-space forecast\n"
        "                // from this machine's own points (7th field,\n"
        "                // written since 1.7.2). Needs points on at\n"
        "                // least two different days and a shrinking\n"
        "                // trend; anything else shows nothing.\n"
        "                try\n"
        "                {\n"
        "                    if(s.Free.HasValue && s.Free.Value>0) freePoints.Add(new KeyValuePair<DateTime,double>(DateTime.Now,s.Free.Value));\n"
        "                    if(freePoints.Count>=2 && freePoints.Select(x=>x.Key.Date).Distinct().Count()>=2)\n"
        "                    {\n"
        "                        var first=freePoints.OrderBy(x=>x.Key).First(); var last=freePoints.OrderBy(x=>x.Key).Last();\n"
        "                        double span=(last.Key-first.Key).TotalDays;\n"
        "                        if(span>=1)\n"
        "                        {\n"
        "                            double slope=(last.Value-first.Value)/span;\n"
        "                            if(slope<0 && s.Free.HasValue)\n"
        "                            {\n"
        "                                double left=s.Free.Value/(-slope);\n"
        "                                if(left<=730) { s.DiskForecastDays=left; s.DiskForecastText=\"neste ritmo, o espaço livre acaba em ~\"+Math.Round(left)+\" dias (de \"+Study.Num(first.Value,\" GiB\")+\" em \"+first.Key.ToString(\"dd/MM/yyyy\")+\" para \"+Study.Num(s.Free,\" GiB\")+\" hoje)\"; }\n"
        "                            }\n"
        "                        }\n"
        "                    }\n"
        "                }catch { }\n")
    # Grupos acionaveis de duplicados + raio-X do boot, inseridos
    # antes do bloco da evolucao da maquina.
    text = edit(text,
        "        // ---- 1.7.2 (item 3f): this machine's own evolution.",
        _DUPGROUPS_AND_BOOTDETAIL +
        "        // ---- 1.7.2 (item 3f): this machine's own evolution.")
    # Classes novas no fim do arquivo: ProcessWatch (gerenciador),
    # NetworkProbe (aba Rede) e Watchdog (vigia).
    text = edit(text,
        "        internal static void DisableWeekly(Action<string> log)\n"
        "        {\n"
        "            RunCmd(\"schtasks.exe\",\"/Delete /TN \\\"\"+WeeklyTask+\"\\\" /F\",15000);\n"
        "            log(\"Reanálise semanal desativada.\");\n"
        "        }\n"
        "    }\n"
        "}\n",
        "        internal static void DisableWeekly(Action<string> log)\n"
        "        {\n"
        "            RunCmd(\"schtasks.exe\",\"/Delete /TN \\\"\"+WeeklyTask+\"\\\" /F\",15000);\n"
        "            log(\"Reanálise semanal desativada.\");\n"
        "        }\n"
        "    }\n"
        + _PROCESSWATCH + _NETWORKPROBE + _WATCHDOG +
        "}\n")
    return text


_DUPGROUPS_AND_BOOTDETAIL = r"""        // ---- 1.7.2 (item 3k): actionable duplicate groups.
        // Same tool tables as the Duplicates pointer, but each
        // found tool now carries its linked items (running
        // processes, services, startup entries) and the
        // registered uninstaller, so the review can keep one
        // tool per group and fix the rest. Central/personal
        // protection is computed per tool from its items.
        static bool DupMatch(string text,string tokens)
        {
            if(String.IsNullOrEmpty(text)) return false;
            foreach(var t in tokens.Split('|'))
                if(t.Length>=3 && text.IndexOf(t,StringComparison.OrdinalIgnoreCase)>=0) return true;
            return false;
        }
        static void DupUninstall(DupTool tool,string name)
        {
            if(String.IsNullOrEmpty(name)) return;
            foreach(var root in new[]{Registry.LocalMachine,Registry.CurrentUser})
            foreach(var path in new[]{@"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",@"SOFTWARE\Wow6432Node\Microsoft\Windows\CurrentVersion\Uninstall"})
            {
                try
                {
                    using(var key=root.OpenSubKey(path,false))
                    {
                        if(key==null) continue;
                        foreach(var sub in key.GetSubKeyNames())
                        {
                            try
                            {
                                using(var k=key.OpenSubKey(sub,false))
                                {
                                    if(k==null) continue;
                                    string dn=Convert.ToString(k.GetValue("DisplayName"));
                                    if(String.IsNullOrEmpty(dn) || dn.IndexOf(name,StringComparison.OrdinalIgnoreCase)<0) continue;
                                    tool.Uninstall=Convert.ToString(k.GetValue("UninstallString"));
                                    tool.QuietUninstall=Convert.ToString(k.GetValue("QuietUninstallString"));
                                    if(!String.IsNullOrWhiteSpace(tool.Uninstall)) return;
                                }
                            }catch { }
                        }
                    }
                }catch { }
            }
        }
        static void DuplicateGroups(Study s)
        {
            try
            {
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
                    var group=new DupGroup { Category=tools[0][0] };
                    foreach(var t in tools)
                    {
                        var tool=new DupTool { Category=t[0], Display=t[1] };
                        foreach(var a in s.Apps) if(DupMatch(a.Name,t[2])) tool.Processes.Add(a);
                        foreach(var v in s.Services) if(DupMatch(v.Name,t[2]) || DupMatch(v.Display,t[2]) || DupMatch(v.Path,t[2])) tool.Services.Add(v);
                        foreach(var e in s.StartupItems) if(DupMatch(e.Name,t[2]) || DupMatch(e.Target,t[2])) tool.Startups.Add(e);
                        if(tool.Processes.Count+tool.Services.Count+tool.Startups.Count==0) continue;
                        string anyPath=tool.Services.Select(v=>v.Path).FirstOrDefault() ?? tool.Startups.Select(e=>e.Target).FirstOrDefault() ?? "";
                        tool.Protected=Study.CentralProtected(tool.Display,anyPath) ||
                            (tool.Services.All(v=>v.Protected) && tool.Startups.All(e=>e.Protected) &&
                             tool.Processes.All(a=>Study.CentralProtected(a.Name,"")));
                        tool.PersonalProtected=!tool.Protected && (PersonalProtection.IsProtected(tool.Display,anyPath) ||
                            (tool.Services.Count+tool.Startups.Count>0 && tool.Services.All(v=>v.PersonalProtected || v.Protected) &&
                             tool.Startups.All(e=>e.PersonalProtected || e.Protected)));
                        DupUninstall(tool,t[1]);
                        group.Tools.Add(tool);
                    }
                    if(group.Tools.Count>=2)
                    {
                        s.DupGroups.Add(group);
                        foreach(var tool in group.Tools)
                            foreach(var e in tool.Startups)
                                if(String.IsNullOrEmpty(e.DupCategory)) e.DupCategory=group.Category;
                    }
                }
                var av=new List<string>();
                try { Query(@"root\SecurityCenter2","SELECT displayName FROM AntiVirusProduct",
                    delegate(ManagementObject o) { try { string n=(Convert.ToString(o["displayName"]) ?? "").Trim();
                        if(n.Length>0 && !av.Contains(n)) av.Add(n); } catch { } }); }catch { }
                if(av.Count>=2)
                {
                    var g=new DupGroup { Category="Antivírus" };
                    foreach(var n in av)
                    {
                        var tool=new DupTool { Category="Antivírus", Display=n };
                        tool.Protected=Study.CentralProtected(n,"");
                        DupUninstall(tool,n);
                        g.Tools.Add(tool);
                    }
                    s.DupGroups.Add(g);
                }
            }catch { }
        }
        // ---- 1.7.2 (item 3m.2): boot X-ray. Around the most
        // recent Event 100 (boot time), the 101-110 detail events
        // of the Diagnostics-Performance log name the items that
        // took the longest. A disabled or empty log is reported
        // through BootLogNote, never guessed.
        static void BootDetail(Study s)
        {
            try
            {
                DateTime? bootAt=null;
                var q100=new EventLogQuery("Microsoft-Windows-Diagnostics-Performance/Operational",PathType.LogName,"*[System[EventID=100]]") { ReverseDirection=true };
                using(var r=new EventLogReader(q100))
                using(var row=r.ReadEvent())
                {
                    if(row==null) { s.BootLogNote="vazio"; return; }
                    bootAt=row.TimeCreated;
                }
                if(bootAt==null) { s.BootLogNote="vazio"; return; }
                var from=bootAt.Value.AddMinutes(-15); var to=bootAt.Value.AddMinutes(15);
                var items=new List<KeyValuePair<string,double>>();
                var q=new EventLogQuery("Microsoft-Windows-Diagnostics-Performance/Operational",PathType.LogName,"*[System[(EventID>=101 and EventID<=110)]]") { ReverseDirection=true };
                using(var reader=new EventLogReader(q))
                {
                    int guard=0;
                    while(guard++<400)
                    {
                        using(var row=reader.ReadEvent())
                        {
                            if(row==null) break;
                            if(row.TimeCreated.HasValue && row.TimeCreated.Value<from) break;
                            if(row.TimeCreated.HasValue && row.TimeCreated.Value>to) continue;
                            var doc=new XmlDocument { XmlResolver=null };
                            doc.LoadXml(row.ToXml());
                            string name=null; double total=-1;
                            foreach(XmlNode n in doc.SelectNodes("//*[local-name()='Data']"))
                            {
                                var at=n.Attributes["Name"]; if(at==null) continue;
                                if(at.Value=="FriendlyName" && String.IsNullOrEmpty(name)) name=n.InnerText;
                                else if(at.Value=="Name" && String.IsNullOrEmpty(name)) name=n.InnerText;
                                else if(at.Value=="Path" && String.IsNullOrEmpty(name)) name=n.InnerText;
                                else if(at.Value=="TotalTime") { double v; if(Double.TryParse(n.InnerText,out v)) total=v; }
                            }
                            if(total>0) items.Add(new KeyValuePair<string,double>(String.IsNullOrEmpty(name)?("Item do evento "+row.Id):name,total));
                        }
                    }
                }
                foreach(var kv in items.OrderByDescending(x=>x.Value).Take(8))
                    s.BootSlow.Add(kv.Key+" — "+Study.Num(kv.Value/1000.0," s"));
                if(s.BootSlow.Count==0) s.BootLogNote="vazio";
            }
            catch { s.BootLogNote="indisponível"; }
        }
"""

_PROCESSWATCH = r"""
    // ---- 1.7.2 (item 3i): live process list for the process
    // manager inside the PC lento. Two Programs reads ~700 ms
    // apart give the instantaneous CPU; the verdict reuses the
    // villain exclusion list, the Central protection and the
    // personal protection list. The end action itself is
    // Adjustments.KillVillain (identity re-verified there).
    internal static class ProcessWatch
    {
        internal sealed class Row
        {
            internal App App;
            internal string Path, Verdict;
            internal bool CanEnd;
        }
        static readonly string[] CareNames={"runtimebroker","sihost","taskhostw","ctfmon","fontdrvhost","audiodg","spoolsv",
            "searchindexer","searchprotocolhost","searchfilterhost","msmpeng","nissrv","securityhealthservice","wmiprvse","dllhost","conhost"};
        internal static List<Row> Snapshot()
        {
            var list=new List<Row>();
            try
            {
                var programs=new Programs();
                programs.Read();
                Thread.Sleep(700);
                programs.Read();
                int self=Process.GetCurrentProcess().Id;
                string win=Environment.GetFolderPath(Environment.SpecialFolder.Windows);
                foreach(var a in programs.Results)
                {
                    string path=null;
                    try { using(var pr=Process.GetProcessById(a.Id)) { try { path=pr.MainModule.FileName; } catch { } } } catch { }
                    var r=new Row { App=a, Path=path };
                    if(a.Id<=4 || a.Id==self || Adjustments.VillainExcluded(a.Name) || Study.CentralProtected(a.Name,path))
                    { r.Verdict="Nunca encerrar"; r.CanEnd=false; }
                    else if(PersonalProtection.IsProtected(a.Name,path))
                    { r.Verdict="Nunca encerrar (protegido por você)"; r.CanEnd=false; }
                    else if((!String.IsNullOrEmpty(path) && path.StartsWith(win+@"\",StringComparison.OrdinalIgnoreCase)) ||
                            CareNames.Contains(a.Name,StringComparer.OrdinalIgnoreCase))
                    { r.Verdict="Cuidado"; r.CanEnd=true; }
                    else { r.Verdict="Pode encerrar"; r.CanEnd=true; }
                    list.Add(r);
                }
            }catch { }
            return list.OrderByDescending(x=>x.App.Cpu).ToList();
        }
    }
"""

_NETWORKPROBE = r"""
    // ---- 1.7.2 (item 3m.4): who is using the network. Parses
    // netstat -ano (the framework's TcpConnectionInformation
    // does not expose the PID): per process, open TCP
    // connections (LISTENING does not count) and up to three
    // remote destinations as a sample. Read-only.
    internal sealed class NetRow
    {
        internal int Pid, Conns;
        internal string Name, Remotes;
    }
    internal static class NetworkProbe
    {
        internal static List<NetRow> Read()
        {
            var map=new Dictionary<int,NetRow>();
            var remotes=new Dictionary<int,HashSet<string>>();
            try
            {
                var psi=new ProcessStartInfo("netstat.exe","-ano") { UseShellExecute=false, CreateNoWindow=true, RedirectStandardOutput=true, RedirectStandardError=true };
                using(var p=Process.Start(psi))
                {
                    string o=p.StandardOutput.ReadToEnd();
                    if(!p.WaitForExit(20000)) { try{p.Kill();}catch{} }
                    foreach(var line in o.Split('\n'))
                    {
                        var parts=line.Trim().Split(new[]{' ','\t'},StringSplitOptions.RemoveEmptyEntries);
                        if(parts.Length<5 || parts[0]!="TCP") continue;
                        if(parts[3]=="LISTENING") continue;
                        int pid; if(!Int32.TryParse(parts[4],out pid) || pid<=0) continue;
                        NetRow r;
                        if(!map.TryGetValue(pid,out r)) { r=new NetRow { Pid=pid, Name="PID "+pid }; map[pid]=r; remotes[pid]=new HashSet<string>(); }
                        r.Conns++;
                        string f=parts[2];
                        if(!f.StartsWith("127.") && !f.StartsWith("[::1]") && f!="0.0.0.0:0") remotes[pid].Add(f);
                    }
                }
                foreach(var r in map.Values)
                {
                    try { using(var pr=Process.GetProcessById(r.Pid)) r.Name=pr.ProcessName; } catch { }
                    var sample=remotes[r.Pid].Take(3).ToArray();
                    r.Remotes=sample.Length==0?"—":String.Join(", ",sample)+(remotes[r.Pid].Count>3?" …":"");
                }
            }catch { }
            return map.Values.OrderByDescending(x=>x.Conns).Take(30).ToList();
        }
    }
"""

_WATCHDOG = r"""
    // ---- 1.7.2 (item 3m.1): the intermittent-slowness
    // detective. A light scheduled task (GMJ-172-Vigia, every
    // 5 minutes) runs a generated helper that samples for
    // ~65 s; when the CPU is at or above 90% in at least 12 of
    // 13 readings (>= 60 s sustained), the episode - with the
    // top process of the window - is appended to
    // Relatorios/Episodios-<data>.txt. The PC-lento window
    // only turns the watch on/off and lists the episodes.
    internal static class Watchdog
    {
        internal const string TaskName="GMJ-172-Vigia";
        static string DataDir { get { return Reanalysis.DataDir; } }
        internal static bool Enabled() { return WindowsProbe.TaskState("\\"+TaskName)>=0; }
        internal static List<string> EpisodeFiles()
        {
            var files=new List<string>();
            try
            {
                string dir=Reanalysis.ReportDir;
                if(Directory.Exists(dir))
                    files.AddRange(Directory.GetFiles(dir,"Episodios-*.txt").OrderBy(x=>x).Take(14));
            }catch { }
            return files;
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
        internal static bool Enable(Action<string> log)
        {
            string[] names={"Perf-Diagnosis.cs","Perf-Windows.cs","Perf-TempItem.cs","Perf-Adjustments.cs","Perf-Window.cs"};
            string srcDir=null;
            foreach(var cand in new[]{Environment.CurrentDirectory,AppDomain.CurrentDomain.BaseDirectory})
                if(File.Exists(Path.Combine(cand,names[0]))) { srcDir=cand; break; }
            if(srcDir==null) { log("Vigia de lentidão: os componentes não foram localizados neste modo de execução; não foi possível ativar."); return false; }
            try
            {
                string dir=Path.Combine(DataDir,"GMJ-PC-Lento-Vigia");
                Directory.CreateDirectory(dir);
                foreach(var n in names) File.Copy(Path.Combine(srcDir,n),Path.Combine(dir,n),true);
                string script="$ErrorActionPreference='Continue'\r\n$env:GMJ_UNIVERSAL_DATA='"+DataDir.Replace("'","''")+"'\r\n"+
                    "try{\r\n $sources=@(foreach($n in @('Diagnosis','Windows','TempItem','Adjustments','Window')){Join-Path $PSScriptRoot ('Perf-'+$n+'.cs')})\r\n"+
                    " Add-Type -Path $sources -ReferencedAssemblies @('System.dll','System.Core.dll','System.Drawing.dll','System.Windows.Forms.dll','System.Management.dll','System.Xml.dll')\r\n"+
                    " [void][GMJ.Performance.Watchdog]::Sample()\r\n}catch{}\r\n";
                File.WriteAllText(Path.Combine(dir,"GMJ-PC-Lento-Vigia.ps1"),script,Encoding.UTF8);
                string cmd=Path.Combine(dir,"GMJ-PC-Lento-Vigia.cmd");
                File.WriteAllText(cmd,"@echo off\r\npowershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File \"%~dp0GMJ-PC-Lento-Vigia.ps1\"\r\n",Encoding.ASCII);
                string xml="<?xml version=\"1.0\" encoding=\"UTF-16\"?>\r\n"+
                  "<Task version=\"1.2\" xmlns=\"http://schemas.microsoft.com/windows/2004/02/mit/task\">"+
                  "<RegistrationInfo><Description>GMJ Recovery Pro - vigia de lentidao intermitente (amostra leve a cada 5 minutos)</Description></RegistrationInfo>"+
                  "<Triggers><TimeTrigger><StartBoundary>"+DateTime.Now.ToString("yyyy-MM-ddTHH:mm:ss")+"</StartBoundary><Repetition><Interval>PT5M</Interval><StopAtDurationEnd>false</StopAtDurationEnd></Repetition><Enabled>true</Enabled></TimeTrigger></Triggers>"+
                  "<Principals><Principal id=\"Author\"><LogonType>InteractiveToken</LogonType><RunLevel>HighestAvailable</RunLevel></Principal></Principals>"+
                  "<Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><Enabled>true</Enabled><ExecutionTimeLimit>PT3M</ExecutionTimeLimit></Settings>"+
                  "<Actions Context=\"Author\"><Exec><Command>"+XmlEsc(cmd)+"</Command></Exec></Actions></Task>";
                string xmlFile=Path.Combine(DataDir,"GMJ-172-Vigia.xml");
                Directory.CreateDirectory(DataDir);
                File.WriteAllText(xmlFile,xml,Encoding.Unicode);
                bool ok=RunCmd("schtasks.exe","/Create /TN \""+TaskName+"\" /XML \""+xmlFile+"\" /F",20000);
                try{File.Delete(xmlFile);}catch{}
                if(!ok) { log("Vigia de lentidão: o Windows não aceitou a tarefa; não foi possível ativar."); return false; }
                log("Vigia de lentidão ativado: a cada 5 minutos ele amostra por cerca de 1 minuto e registra o vilão dos episódios em Relatorios (Episodios-<data>.txt).");
                return true;
            }catch { log("Vigia de lentidão: não foi possível ativar."); return false; }
        }
        internal static void Disable(Action<string> log)
        {
            RunCmd("schtasks.exe","/Delete /TN \""+TaskName+"\" /F",15000);
            log("Vigia de lentidão desativado.");
        }
        // Runs inside the helper process (never opens a window).
        public static string Sample()
        {
            try
            {
                string drive=null;
                try { drive=Path.GetPathRoot(Environment.SystemDirectory).TrimEnd('\\'); } catch { }
                if(String.IsNullOrEmpty(drive)) drive="C:";
                var programs=new Programs();
                int hot=0,total=0;
                using(var c=new Counters(drive))
                {
                    c.Take(); programs.Read();
                    for(int i=0;i<13;i++)
                    {
                        Thread.Sleep(5000);
                        var s=c.Take(); programs.Read(); total++;
                        if(s.Cpu.HasValue && s.Cpu.Value>=90) hot++;
                    }
                }
                if(total==0 || hot<12) return null;
                var top=programs.Results.OrderByDescending(a=>a.Cpu).FirstOrDefault();
                string dir=Reanalysis.ReportDir;
                Directory.CreateDirectory(dir);
                string file=Path.Combine(dir,"Episodios-"+DateTime.Now.ToString("yyyyMMdd")+".txt");
                var sb=new StringBuilder();
                if(!File.Exists(file)) sb.AppendLine("# GMJ Recovery Pro - episodios de lentidao (vigia): CPU em 90% ou mais por pelo menos 60 segundos.");
                sb.AppendLine(DateTime.Now.ToString("HH:mm:ss")+" | episódio de CPU alta ("+hot+" de "+total+" leituras em 90% ou mais)"+
                    (top==null?" | maior consumo: não identificado":" | maior consumo: "+top.Name+" (PID "+top.Id+") · CPU "+Study.Num(top.Cpu,"%")+" · RAM "+Study.Num(top.MiB," MiB")));
                File.AppendAllText(file,sb.ToString(),Encoding.UTF8);
                return file;
            }catch { return null; }
        }
    }
"""


# ---------------- Perf-Adjustments.cs: aplicar ----------------
def fix_adjustments(text):
    # Novo tipo de registro do diario: 'power' (plano anterior e
    # plano posto), com texto proprio no Desfazer.
    text = edit(text,
        "            if(r[0]==\"task\" && r.Length>=2) return \"Tarefa agendada desabilitada: \"+Path.GetFileName(r[1])+\" (volta a ficar habilitada)\";\n",
        "            if(r[0]==\"task\" && r.Length>=2) return \"Tarefa agendada desabilitada: \"+Path.GetFileName(r[1])+\" (volta a ficar habilitada)\";\n"
        "            if(r[0]==\"power\") return \"Plano de energia trocado (volta ao plano anterior ao desfazer)\";\n")
    # Desfazer (tudo): ramo 'power' depois do ramo 'task'.
    text = edit(text,
        "                    else if(r[0]==\"task\")\n"
        "                    {\n"
        "                        int state=WindowsProbe.TaskState(r[1]);\n"
        "                        if(state==1) { log(\"Tarefa de telemetria · já está habilitada.\"); }\n"
        "                        else if(state==0 && WindowsProbe.SetTaskEnabled(r[1],true)) { log(\"Tarefa de telemetria · habilitada de novo.\"); }\n"
        "                        else { log(\"Tarefa de telemetria · não foi possível confirmar a restauração.\"); failed.Add(r); }\n"
        "                    }\n",
        "                    else if(r[0]==\"task\")\n"
        "                    {\n"
        "                        int state=WindowsProbe.TaskState(r[1]);\n"
        "                        if(state==1) { log(\"Tarefa de telemetria · já está habilitada.\"); }\n"
        "                        else if(state==0 && WindowsProbe.SetTaskEnabled(r[1],true)) { log(\"Tarefa de telemetria · habilitada de novo.\"); }\n"
        "                        else { log(\"Tarefa de telemetria · não foi possível confirmar a restauração.\"); failed.Add(r); }\n"
        "                    }\n"
        "                    else if(r[0]==\"power\")\n"
        "                    {\n"
        "                        Guid porig,pset; var pnow=Current();\n"
        "                        if(Guid.TryParse(r[1],out porig) && Guid.TryParse(r[2],out pset) && pnow.HasValue && pnow.Value==pset && SetPlan(porig)) log(\"Plano de energia · plano anterior restaurado.\");\n"
        "                        else { log(\"Plano de energia · o plano atual mudou depois; restauração ignorada.\"); failed.Add(r); }\n"
        "                    }\n")
    # Desfazer (por item): mesmo ramo, na variante UndoOne.
    text = edit(text,
        "                else if(r[0]==\"task\")\n"
        "                {\n"
        "                    int state=WindowsProbe.TaskState(r[1]);\n"
        "                    if(state==1) { log(\"Tarefa de telemetria · já está habilitada.\"); return true; }\n"
        "                    if(state==0 && WindowsProbe.SetTaskEnabled(r[1],true)) { log(\"Tarefa de telemetria · habilitada de novo.\"); return true; }\n"
        "                    log(\"Tarefa de telemetria · não foi possível habilitar de novo.\"); return false;\n"
        "                }\n",
        "                else if(r[0]==\"task\")\n"
        "                {\n"
        "                    int state=WindowsProbe.TaskState(r[1]);\n"
        "                    if(state==1) { log(\"Tarefa de telemetria · já está habilitada.\"); return true; }\n"
        "                    if(state==0 && WindowsProbe.SetTaskEnabled(r[1],true)) { log(\"Tarefa de telemetria · habilitada de novo.\"); return true; }\n"
        "                    log(\"Tarefa de telemetria · não foi possível habilitar de novo.\"); return false;\n"
        "                }\n"
        "                else if(r[0]==\"power\")\n"
        "                {\n"
        "                    Guid porig,pset; var pnow=Current();\n"
        "                    if(Guid.TryParse(r[1],out porig) && Guid.TryParse(r[2],out pset) && pnow.HasValue && pnow.Value==pset && SetPlan(porig)) { log(\"Plano de energia · plano anterior restaurado.\"); return true; }\n"
        "                    log(\"Plano de energia · o plano atual mudou depois; restauração ignorada.\"); return false;\n"
        "                }\n")
    # ApplyOptional: o ramo 'power' entra antes do ramo 'reg'.
    text = edit(text,
        "                    else if(item.Kind==\"reg\")\n",
        "                    else if(item.Kind==\"power\")\n"
        "                    {\n"
        "                        var cur=Current();\n"
        "                        if(!cur.HasValue) { log(item.Display+\" · não foi possível ler o plano de energia atual.\"); continue; }\n"
        "                        if(cur.Value==High) { log(item.Display+\" · o plano já é Alto desempenho.\"); continue; }\n"
        "                        if(SetPlan(High)) { lock(gate) journal.Add(new[]{\"power\",cur.Value.ToString(),High.ToString()}); log(item.Display+\" · plano trocado para Alto desempenho (o anterior fica registrado para desfazer).\"); }\n"
        "                        else log(item.Display+\" · o Windows não aceitou a troca de plano.\");\n"
        "                    }\n"
        "                    else if(item.Kind==\"reg\")\n")
    # Apply ganha a etapa dos duplicados, depois dos opcionais.
    text = edit(text,
        "        internal void Apply(Study s,bool priority,bool power,bool clean,bool startup,bool services,bool optional,bool restart,CancellationToken token,Action<string> log)\n",
        "        internal void Apply(Study s,bool priority,bool power,bool clean,bool startup,bool services,bool optional,bool duplicates,bool restart,CancellationToken token,Action<string> log)\n")
    text = edit(text,
        "            if(optional && s.CanFixOptional && !token.IsCancellationRequested) ApplyOptional(s,log);\n",
        "            if(optional && s.CanFixOptional && !token.IsCancellationRequested) ApplyOptional(s,log);\n"
        "            if(duplicates && s.CanFixDuplicates && !token.IsCancellationRequested) ApplyDuplicates(s,log);\n")
    # Os metodos novos entram antes de ScheduleRestart.
    text = edit(text,
        "        void ScheduleRestart(Action<string> log)\n",
        _APPLY_DUPLICATES + _RUN_UNINSTALLER +
        "        void ScheduleRestart(Action<string> log)\n")
    return text


_APPLY_DUPLICATES = r"""        // ---- 1.7.2 (item 3k): fix the duplicate tools the
        // operator did NOT keep. Per tool: end its processes
        // (KillVillain, identity re-verified), remove its
        // startup entries (journal, via RemoveStartupEntry) and
        // disable its services (journal type 'svcd', the same
        // record the optional-services undo already restores).
        // Protected tools never reach here (Removable screen),
        // and every step re-checks protection on its own.
        void ApplyDuplicates(Study s,Action<string> log)
        {
            foreach(var g in s.DupGroups)
            {
                if(g.Keep==null) continue;
                foreach(var tool in g.Tools)
                {
                    if(Object.ReferenceEquals(tool,g.Keep) || !tool.Removable) continue;
                    log("Duplicado ("+g.Category+"): removendo "+tool.Display+" — mantido: "+g.Keep.Display+".");
                    foreach(var a in tool.Processes.ToList()) { string p; KillVillain(a,log,out p); }
                    foreach(var e in tool.Startups.ToList()) RemoveStartupEntry(e,log);
                    foreach(var v in tool.Services.ToList())
                    {
                        try
                        {
                            using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\"+v.Name,true))
                            {
                                if(key==null) { log(v.Display+" · serviço não encontrado."); continue; }
                                int start=Convert.ToInt32(key.GetValue("Start",2));
                                if(start!=4)
                                {
                                    key.SetValue("Start",4,RegistryValueKind.DWord);
                                    lock(gate) journal.Add(new[]{"svcd",v.Name,start.ToString()});
                                    log(v.Display+" · serviço desativado (não inicia com o Windows).");
                                }
                                else log(v.Display+" · serviço já está desativado.");
                            }
                            RunHidden("sc.exe","stop "+v.Name);
                        }catch { log(v.Display+" · sem permissão para desativar o serviço."); }
                    }
                    if(tool.Processes.Count==0 && tool.Startups.Count==0 && tool.Services.Count==0)
                        log(tool.Display+" · nenhum processo, inicialização ou serviço ligado a ele foi encontrado; para remover de vez, use o botão Desinstalar na revisão.");
                }
            }
            SaveJournal();
        }
"""

_RUN_UNINSTALLER = r"""        // ---- 1.7.2 (item 3k): the stronger, separate step -
        // run the tool's own registered uninstaller. Deliberately
        // NOT journaled: an uninstall cannot be undone by
        // Desfazer ajustes, and the review says so before this
        // runs (strong warning, operator's explicit click).
        internal void RunUninstaller(DupTool tool,Action<string> log)
        {
            string raw=String.IsNullOrWhiteSpace(tool.QuietUninstall)?tool.Uninstall:tool.QuietUninstall;
            if(String.IsNullOrWhiteSpace(raw)) { log(tool.Display+" · nenhum desinstalador registrado foi encontrado."); return; }
            try
            {
                string file,args="";
                raw=raw.Trim();
                if(raw.StartsWith("\""))
                {
                    int end=raw.IndexOf('"',1);
                    if(end<0) { log(tool.Display+" · desinstalador registrado inválido."); return; }
                    file=raw.Substring(1,end-1); args=raw.Substring(end+1).Trim();
                }
                else
                {
                    int exe=raw.IndexOf(".exe",StringComparison.OrdinalIgnoreCase);
                    if(exe>=0) { file=raw.Substring(0,exe+4); args=raw.Substring(exe+4).Trim(); }
                    else { file=raw.Split(' ')[0]; args=raw.Substring(file.Length).Trim(); }
                }
                Process.Start(new ProcessStartInfo(file,args) { UseShellExecute=true });
                log(tool.Display+" · desinstalador aberto. Conclua a remoção na janela dele; este passo NÃO entra no Desfazer ajustes.");
            }catch { log(tool.Display+" · não foi possível abrir o desinstalador."); }
        }
"""


# ---------------- Perf-Window.cs: telas novas ----------------
def fix_window(text):
    # Campos novos. O botao do gerenciador mora na barra da aba
    # Programas (um Panel), fora das duas barras FlowLayoutPanel
    # cuja contagem exata (12) o teste do host confere.
    text = edit(text,
        "        readonly Button villain=Btn(\"Encerrar vilão agora\",true);\n",
        "        readonly Button villain=Btn(\"Encerrar vilão agora\",true);\n"
        "        readonly Button manager=Btn(\"Gerenciador de processos\",false);\n"
        "        readonly Button episodes=Btn(\"Episódios\",false);\n"
        "        readonly CheckBox watch=new CheckBox { Text=\"Vigia de lentidão intermitente\",AutoSize=true,UseMnemonic=false };\n"
        "        readonly DataGridView net=Grid();\n"
        "        readonly Button netRefresh=Btn(\"Atualizar rede\",false);\n"
        "        TabPage netPage;\n"
        "        bool netFilled,watchGuard;\n")
    text = edit(text,
        "        sealed class Choice { public bool Priority,Plan,Files,Startup,Services,Optional,Restart; }\n",
        "        sealed class Choice { public bool Priority,Plan,Files,Startup,Services,Optional,Duplicates,Restart; }\n")
    # Barra da aba Programas cresce e ganha gerenciador,
    # episodios e o vigia.
    text = edit(text,
        "            var appBar=new Panel { Dock=DockStyle.Bottom,Height=124 };\n",
        "            var appBar=new Panel { Dock=DockStyle.Bottom,Height=168 };\n")
    text = edit(text,
        "            whatIs.Location=new Point(0,84);\n"
        "            whatIs.Click+=delegate{ShowWhatIs();};\n"
        "            appBar.Controls.Add(whatIs);\n",
        "            whatIs.Location=new Point(0,84);\n"
        "            whatIs.Click+=delegate{ShowWhatIs();};\n"
        "            appBar.Controls.Add(whatIs);\n"
        "            manager.Location=new Point(0,124);manager.Click+=delegate{ShowProcessManager();};\n"
        "            appBar.Controls.Add(manager);\n"
        "            episodes.Location=new Point(215,124);episodes.Click+=delegate{ShowEpisodes();};\n"
        "            appBar.Controls.Add(episodes);\n"
        "            watch.Location=new Point(330,130);\n"
        "            watchGuard=true;watch.Checked=Watchdog.Enabled();watchGuard=false;\n"
        "            watch.CheckedChanged+=delegate{WatchToggle();};\n"
        "            appBar.Controls.Add(watch);\n")
    # Aba Rede (item 3m.4), preenchida sob demanda.
    text = edit(text,
        "            report.Font=new Font(\"Segoe UI\",10);Page(\"  Antes e depois  \").Controls.Add(report);\n",
        "            Col(net,\"Processo  ·  PID\",34,false);Col(net,\"Conexões TCP\",16,true);Col(net,\"Destinos (amostra)\",50,false);\n"
        "            net.Columns[1].DefaultCellStyle.Format=\"N0\";\n"
        "            netPage=Page(\"  Rede  \");\n"
        "            netPage.Controls.Add(net);\n"
        "            var netBar=new Panel { Dock=DockStyle.Bottom,Height=44 };\n"
        "            netRefresh.Location=new Point(0,2);netRefresh.Click+=delegate{FillNetwork();};\n"
        "            netBar.Controls.Add(netRefresh);\n"
        "            var netNote=new Label { Location=new Point(215,8),Size=new Size(620,30),Font=new Font(\"Segoe UI\",9f),ForeColor=Ink,UseMnemonic=false,\n"
        "                Text=\"Conexões TCP abertas por processo, lidas do netstat. Escuta (LISTENING) não conta como uso.\" };\n"
        "            netBar.Controls.Add(netNote);\n"
        "            netPage.Controls.Add(netBar);\n"
        "            tabs.SelectedIndexChanged+=delegate{ if(tabs.SelectedTab==netPage && !netFilled) FillNetwork(); };\n"
        "            report.Font=new Font(\"Segoe UI\",10);Page(\"  Antes e depois  \").Controls.Add(report);\n")
    # Collect passa a etapa dos duplicados.
    text = edit(text,
        "                    tuning.Apply(original,c.Priority,c.Plan,c.Files,c.Startup,c.Services,c.Optional,c.Restart,token,AddLog);\n",
        "                    tuning.Apply(original,c.Priority,c.Plan,c.Files,c.Startup,c.Services,c.Optional,c.Duplicates,c.Restart,token,AddLog);\n")
    text = edit(text,
        "            villain.Enabled=idle && villainApp!=null;\n",
        "            villain.Enabled=idle && villainApp!=null;\n"
        "            manager.Enabled=idle;\n")
    # Revisao da inicializacao: rotulo do grupo de duplicados e
    # Tag para o "Marcar so os seguros" (item 3m.5).
    text = edit(text,
        "                        var cb=Option(entry.Name+\" · \"+(entry.Orphan?\"órfã (programa não encontrado)\":entry.Duplicate?\"duplicada (versão mais nova mantida)\":\"atualizador conhecido\")+\" · \"+entry.Location,entry.Selected);\n"
        "                        cb.MaximumSize=new Size(400,0);\n"
        "                        cb.CheckedChanged+=delegate{entry.Selected=cb.Checked;};\n",
        "                        var cb=Option(entry.Name+\" · \"+(entry.Orphan?\"órfã (programa não encontrado)\":entry.Duplicate?\"duplicada (versão mais nova mantida)\":\"atualizador conhecido\")+\" · \"+entry.Location+(String.IsNullOrEmpty(entry.DupCategory)?\"\":\" · ferramenta duplicada (\"+entry.DupCategory+\")\"),entry.Selected);\n"
        "                        cb.MaximumSize=new Size(400,0);cb.Tag=entry;\n"
        "                        cb.CheckedChanged+=delegate{entry.Selected=cb.Checked;};\n")
    text = edit(text,
        "                markSafe.Click+=delegate{foreach(var b in startBoxes)b.Checked=true;foreach(var b in svcBoxes)b.Checked=true;foreach(var b in optBoxes){var it=(OptionalItem)b.Tag;if(it!=null)b.Checked=it.Safe;}};\n",
        "                markSafe.Click+=delegate{foreach(var b in startBoxes){var en=(StartupEntry)b.Tag;b.Checked=en!=null && en.Safe;}foreach(var b in svcBoxes)b.Checked=true;foreach(var b in optBoxes){var it=(OptionalItem)b.Tag;if(it!=null)b.Checked=it.Safe;}};\n")
    # O cabecalho dos opcionais passa a cobrir a energia tambem.
    text = edit(text,
        "                    h.Text=\"Serviços dispensáveis do Windows — marque os que serão desativados:\";optRows.Add(h);\n",
        "                    h.Text=\"Serviços dispensáveis e energia do Windows — marque o que será alterado:\";optRows.Add(h);\n")
    # Secao dos duplicados na revisao (item 3k).
    text = edit(text,
        "                var defender=Option(\"Rodar a varredura rápida do Microsoft Defender ao final",
        _REVIEW_DUPLICATES +
        "                var defender=Option(\"Rodar a varredura rápida do Microsoft Defender ao final")
    text = edit(text,
        "                panel.Controls.Add(defender);\n",
        "                foreach(var c in dupRows)panel.Controls.Add(c);\n"
        "                panel.Controls.Add(defender);\n")
    text = edit(text,
        "                    (latest.CanFixOptional && optBoxes.Any(b=>b.Checked)) ||\n"
        "                    (latest.Pending && reboot.Checked) || defender.Checked; };\n",
        "                    (latest.CanFixOptional && optBoxes.Any(b=>b.Checked)) ||\n"
        "                    (latest.DupGroups.Any(g=>g.Keep!=null && g.Actionable)) ||\n"
        "                    (latest.Pending && reboot.Checked) || defender.Checked; };\n")
    text = edit(text,
        "                    (latest.CanFixOptional && optBoxes.Any(b=>b.Checked)) || (latest.Pending && reboot.Checked);\n",
        "                    (latest.CanFixOptional && optBoxes.Any(b=>b.Checked)) || latest.DupGroups.Any(g=>g.Keep!=null && g.Actionable) || (latest.Pending && reboot.Checked);\n")
    text = edit(text,
        "                foreach(var b in startBoxes)b.CheckedChanged+=update;foreach(var b in svcBoxes)b.CheckedChanged+=update;update(null,EventArgs.Empty);\n",
        "                foreach(var b in startBoxes)b.CheckedChanged+=update;foreach(var b in svcBoxes)b.CheckedChanged+=update;foreach(var b in dupBoxes)b.CheckedChanged+=update;update(null,EventArgs.Empty);\n")
    text = edit(text,
        "                    Optional=latest.CanFixOptional && optBoxes.Any(b=>b.Checked),\n"
        "                    Restart=latest.Pending && reboot.Checked });\n",
        "                    Optional=latest.CanFixOptional && optBoxes.Any(b=>b.Checked),\n"
        "                    Duplicates=latest.DupGroups.Any(g=>g.Keep!=null && g.Actionable),\n"
        "                    Restart=latest.Pending && reboot.Checked });\n")
    # Item 3j: a rota direta do Defender deixa de bloquear a
    # thread da janela (era ReadToEnd + WaitForExit sincrono).
    text = edit(text,
        "                else\n"
        "                {\n"
        "                    var psi=new ProcessStartInfo(exe,\"-Scan -ScanType 1\") { UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true };\n"
        "                    using(var p=Process.Start(psi))\n"
        "                    {\n"
        "                        string o=p.StandardOutput.ReadToEnd(); string er=p.StandardError.ReadToEnd();\n"
        "                        p.WaitForExit(); code=p.ExitCode;\n"
        "                        File.WriteAllText(log,o+\"\\r\\n\"+er);\n"
        "                    }\n"
        "                }\n",
        "                else\n"
        "                {\n"
        "                    // 1.7.2 (item 3j): direct route is now\n"
        "                    // asynchronous - it used to block this\n"
        "                    // window's thread for the whole scan.\n"
        "                    StartDefenderDirect(exe,log); RefreshReport(); return;\n"
        "                }\n")
    # Metodos novos (Defender assincrono, aba Rede, gerenciador,
    # episodios, vigia) antes de ShowPersonalProtection.
    text = edit(text,
        "        void ShowPersonalProtection()\n",
        _WINDOW_METHODS +
        "        void ShowPersonalProtection()\n")
    return text


_REVIEW_DUPLICATES = r"""                var dupBoxes=new List<CheckBox>();var dupRows=new List<Control>();
                if(latest.DupGroups.Any(g=>g.Tools.Count>=2))
                {
                    var h=Caption(11,true);h.Dock=DockStyle.None;h.Size=new Size(560,26);
                    h.Text="Ferramentas duplicadas — marque a que FICA em cada grupo:";dupRows.Add(h);
                    foreach(var g in latest.DupGroups)
                    {
                        var group=g;
                        var gh=Caption(10,true);gh.Dock=DockStyle.None;gh.Size=new Size(560,24);
                        gh.Text=group.Category;dupRows.Add(gh);
                        var groupBoxes=new List<CheckBox>();
                        foreach(var t in group.Tools)
                        {
                            var tool=t;
                            if(tool.Protected || tool.PersonalProtected)
                            {
                                var tx=Caption(9,false);tx.Dock=DockStyle.None;tx.Size=new Size(560,30);
                                tx.Text=tool.Display+"  ·  "+(tool.Protected?"protegido (Central GMJ/Agente CPD)":"protegido por você")+" — sem ação";
                                dupRows.Add(tx);continue;
                            }
                            var row=new FlowLayoutPanel { AutoSize=true,WrapContents=false,Margin=new Padding(0) };
                            var cb=Option("Manter "+tool.Display,Object.ReferenceEquals(tool,group.Keep));
                            cb.MaximumSize=new Size(400,0);
                            cb.CheckedChanged+=delegate{
                                if(cb.Checked) { group.Keep=tool; foreach(var b in groupBoxes) if(!Object.ReferenceEquals(b,cb)) b.Checked=false; }
                                else if(Object.ReferenceEquals(group.Keep,tool)) group.Keep=null;
                            };
                            groupBoxes.Add(cb);dupBoxes.Add(cb);
                            row.Controls.Add(cb);
                            if(!String.IsNullOrWhiteSpace(tool.Uninstall))
                            {
                                var un=Btn("Desinstalar",false);
                                un.Click+=delegate{
                                    if(MessageBox.Show(d,"Desinstalar "+tool.Display+" de vez, pelo desinstalador do próprio programa?\n\nEste é o passo mais forte: NÃO entra no Desfazer ajustes e a remoção é concluída na janela do desinstalador. Backup é opcional (decisão do usuário), mas confira antes o que o programa guarda.","Desinstalar ferramenta duplicada",MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return;
                                    tuning.RunUninstaller(tool,AddLog);RefreshReport();
                                };
                                row.Controls.Add(un);
                            }
                            dupRows.Add(row);
                        }
                        var hint=Caption(9,false);hint.Dock=DockStyle.None;hint.Size=new Size(560,30);
                        hint.Text="Sem marcar nenhuma, o grupo fica como está. Nas não mantidas: processo encerrado, fora da inicialização e serviço desativado (tudo no Desfazer).";
                        dupRows.Add(hint);
                    }
                }
"""

_WINDOW_METHODS = r"""        // 1.7.2 (item 3j): direct Defender route, asynchronous.
        // The scan runs with event-driven output and the verdict
        // lands in Antes e depois when it finishes; the window
        // never sits blocked on MpCmdRun again.
        void StartDefenderDirect(string exe,string log)
        {
            try
            {
                var sb=new System.Text.StringBuilder();
                var psi=new ProcessStartInfo(exe,"-Scan -ScanType 1") { UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true };
                var p=new Process { StartInfo=psi,EnableRaisingEvents=true };
                p.OutputDataReceived+=delegate(object s,DataReceivedEventArgs e) { if(e.Data!=null) lock(sb) sb.AppendLine(e.Data); };
                p.ErrorDataReceived+=delegate(object s,DataReceivedEventArgs e) { if(e.Data!=null) lock(sb) sb.AppendLine(e.Data); };
                p.Exited+=delegate
                {
                    int code=-1; try { code=p.ExitCode; } catch { }
                    try { lock(sb) File.WriteAllText(log,sb.ToString()); } catch { }
                    try
                    {
                        BeginInvoke((MethodInvoker)delegate
                        {
                            string verdict= code==0 ? "nenhuma ameaça encontrada" :
                                code==2 ? "ameaças encontradas — confira a saída registrada no log" :
                                "terminou com o código "+code+" — confira a saída registrada no log";
                            AddLog("Varredura rápida do Defender: "+verdict+" (execução direta, sem bloquear a janela). Log: "+Path.GetFileName(log));
                            RefreshReport();
                        });
                    }catch { }
                    p.Dispose();
                };
                p.Start(); p.BeginOutputReadLine(); p.BeginErrorReadLine();
                AddLog("Varredura rápida do Defender iniciada em segundo plano; o resultado entra em Antes e depois quando terminar.");
            }
            catch(Exception ex) { AddLog("Varredura rápida do Defender: não foi possível executar ("+ex.GetBaseException().Message+")."); }
        }
        // 1.7.2 (item 3m.4): fill the Rede tab on demand.
        void FillNetwork()
        {
            netFilled=true;
            try
            {
                net.Rows.Clear();
                foreach(var r in NetworkProbe.Read())
                {
                    int i=net.Rows.Add(r.Name+"  ·  "+r.Pid,(double)r.Conns,r.Remotes);
                    net.Rows[i].Tag=r;
                }
                net.ClearSelection();
                if(net.Rows.Count==0) status.Text="Rede: nenhuma conexão TCP aberta encontrada agora.";
            }catch { status.Text="Rede: não foi possível ler as conexões agora."; }
        }
        // 1.7.2 (item 3i): the process manager. Live list
        // refreshed every 2 s by a background worker (the UI
        // thread never waits on the sampling), one verdict per
        // process and the end button reusing KillVillain.
        void ShowProcessManager()
        {
            using(var d=new Form { Text="Gerenciador de processos — PC lento",Font=Font,BackColor=Color.White,ForeColor=Ink,
                    StartPosition=FormStartPosition.CenterParent,Size=new Size(780,540),MinimumSize=new Size(560,380),
                    MinimizeBox=false,MaximizeBox=false,ShowInTaskbar=false,Icon=Icon })
            {
                var grid=Grid();grid.Dock=DockStyle.Fill;
                Col(grid,"Processo",30,false);Col(grid,"PID",10,true);Col(grid,"CPU (%)",13,true);
                Col(grid,"RAM (MiB)",13,true);Col(grid,"Veredito",34,false);
                grid.Columns[1].DefaultCellStyle.Format="N0";
                var note=Caption(9,false);note.Dock=DockStyle.Bottom;note.Height=34;
                bool pe=WindowsProbe.IsWinPE();
                note.Text=pe?"Ambiente de recuperação (WinPE): a lista é só para consulta; nada é encerrado aqui.":
                    "Atualiza a cada 2 segundos. Encerrar um programa fecha o trabalho não salvo nele.";
                var bar=Bar();bar.Dock=DockStyle.Bottom;bar.Padding=new Padding(13,5,5,12);
                var end=Btn("Encerrar processo selecionado",true);
                var what=Btn("O que é isso?",false);
                var close=Btn("Fechar",false);close.Click+=delegate{d.Close();};
                bar.Controls.Add(end);bar.Controls.Add(what);bar.Controls.Add(close);
                d.Controls.Add(grid);d.Controls.Add(note);d.Controls.Add(bar);
                var worker=new BackgroundWorker();
                bool busy=false;
                List<ProcessWatch.Row> rows=null;
                Action refresh=delegate { if(busy || d.IsDisposed) return; busy=true; worker.RunWorkerAsync(); };
                worker.DoWork+=delegate { rows=ProcessWatch.Snapshot(); };
                worker.RunWorkerCompleted+=delegate
                {
                    busy=false;
                    if(d.IsDisposed || rows==null) return;
                    int selPid=-1; long selStart=0;
                    var cur=grid.CurrentRow; var selRow=cur==null?null:cur.Tag as ProcessWatch.Row;
                    if(selRow!=null) { selPid=selRow.App.Id; selStart=selRow.App.Started; }
                    grid.Rows.Clear();
                    foreach(var r in rows)
                    {
                        int i=grid.Rows.Add(r.App.Name,(double)r.App.Id,r.App.Cpu,r.App.MiB,r.Verdict);
                        grid.Rows[i].Tag=r;
                        if(r.App.Id==selPid && r.App.Started==selStart) grid.CurrentCell=grid.Rows[i].Cells[0];
                    }
                };
                var tick=new System.Windows.Forms.Timer { Interval=2000 };
                tick.Tick+=delegate { refresh(); };
                end.Enabled=!pe;
                end.Click+=delegate
                {
                    var row=grid.CurrentRow; var r=row==null?null:row.Tag as ProcessWatch.Row;
                    if(r==null) { MessageBox.Show(d,"Selecione um processo da lista.","Gerenciador de processos",MessageBoxButtons.OK,MessageBoxIcon.Information); return; }
                    if(!r.CanEnd) { MessageBox.Show(d,r.App.Name+": "+r.Verdict+". O PC lento não encerra este processo.","Gerenciador de processos",MessageBoxButtons.OK,MessageBoxIcon.Information); return; }
                    if(MessageBox.Show(d,"Encerrar agora "+r.App.Name+" (PID "+r.App.Id+")?\n\nVeredito: "+r.Verdict+". Trabalho não salvo nesse programa pode se perder.","Encerrar processo",MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return;
                    string path;
                    bool ok=tuning.KillVillain(r.App,AddLog,out path);
                    status.Text=ok?(r.App.Name+" encerrado pelo gerenciador de processos."):"Não foi possível encerrar "+r.App.Name+". Confira Antes e depois.";
                    RefreshReport(); refresh();
                };
                what.Click+=delegate
                {
                    var row=grid.CurrentRow; var r=row==null?null:row.Tag as ProcessWatch.Row;
                    if(r==null) { MessageBox.Show(d,"Selecione um processo da lista.","O que é isso?",MessageBoxButtons.OK,MessageBoxIcon.Information); return; }
                    MessageBox.Show(d,WindowsProbe.ItemDescribe(r.App.Name,r.Path,r.App.Name),"O que é isso? — "+r.App.Name,MessageBoxButtons.OK,MessageBoxIcon.Information);
                };
                d.Shown+=delegate { refresh(); tick.Start(); };
                d.FormClosed+=delegate { tick.Stop(); tick.Dispose(); worker.Dispose(); };
                d.ShowDialog(this);
            }
        }
        // 1.7.2 (item 3m.1): episodes recorded by the watch.
        void ShowEpisodes()
        {
            using(var d=new Form { Text="Episódios de lentidão — vigia",Font=Font,BackColor=Color.White,ForeColor=Ink,
                    StartPosition=FormStartPosition.CenterParent,Size=new Size(680,460),MinimumSize=new Size(480,320),
                    MinimizeBox=false,MaximizeBox=false,ShowInTaskbar=false,Icon=Icon })
            {
                var text=new TextBox { Multiline=true,ScrollBars=ScrollBars.Both,ReadOnly=true,Dock=DockStyle.Fill,
                    BackColor=Color.White,ForeColor=Ink,BorderStyle=BorderStyle.None,Font=new Font("Segoe UI",10),WordWrap=false };
                var files=Watchdog.EpisodeFiles();
                if(files.Count==0) text.Text="Nenhum episódio registrado ainda. Com o vigia ligado, cada episódio de CPU em 90% ou mais por pelo menos 60 segundos fica registrado aqui, com o maior consumo do episódio.";
                else
                {
                    var lines=new List<string>();
                    foreach(var f in files) { lines.Add("== "+Path.GetFileName(f)+" =="); try { lines.AddRange(File.ReadAllLines(f)); } catch { } lines.Add(""); }
                    text.Lines=lines.ToArray();
                }
                var bar=Bar();bar.Dock=DockStyle.Bottom;bar.Padding=new Padding(13,5,5,12);
                var close=Btn("Fechar",true);close.Click+=delegate{d.Close();};
                bar.Controls.Add(close);
                d.Controls.Add(text);d.Controls.Add(bar);
                d.ShowDialog(this);
            }
        }
        void WatchToggle()
        {
            if(watchGuard) return;
            if(watch.Checked)
            {
                if(Watchdog.Enable(AddLog))
                    status.Text="Vigia de lentidão ativado: a cada 5 minutos ele confere a CPU e registra o vilão dos episódios em Relatorios.";
                else { watchGuard=true; watch.Checked=false; watchGuard=false; status.Text="Não foi possível ativar o vigia de lentidão. Confira Antes e depois."; }
            }
            else { Watchdog.Disable(AddLog); status.Text="Vigia de lentidão desativado."; }
            RefreshReport();
        }
"""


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
                                         'Evolução desta máquina', 'HistoryBestScore',
                                         'DupTool', 'DupGroup', 'CanFixDuplicates',
                                         'Raio-X do boot', 'Previsão do disco', 'DiskForecastText',
                                         'BootSlow', 'DupCategory'),
           'payload/Perf-Windows.cs': ('TaskState', 'SetTaskEnabled',
                                       'Microsoft Compatibility Appraiser', 'Optional(s);',
                                       'VillainCheck', 'class Reanalysis',
                                       'GMJ-172-ReanaliseSemanal', 'Machine(s);',
                                       'Temperature(s);', 'MSAcpi_ThermalZoneTemperature', 'LibreHardwareMonitor',
                                       'Duplicates(s);', 'HistoryWrite', 'GMJ-PC-Lento-Historico',
                                       'ItemDescribe', 'CreateFromSignedFile', 'AntiVirusProduct',
                                       'CrossHistory', 'GMJ-Historico-Maquinas.txt',
                                       'DuplicateGroups', 'BootDetail', 'Diagnostics-Performance',
                                       'ProcessWatch', 'NetworkProbe', 'Watchdog', 'GMJ-172-Vigia',
                                       'Episodios-', 'powercfg', 'IsWinPE', 'DiskForecast',
                                       'Pode encerrar', 'Nunca encerrar'),
           'payload/Perf-Adjustments.cs': ('ApplyOptional', '"svcd"', '"task"', 'RunHidden',
                                            'KillVillain', 'TerminateProcess',
                                            'RemoveStartupEntry',
                                            'ApplyDuplicates', 'RunUninstaller', '"power"',
                                            'plano trocado para Alto desempenho'),
           'payload/Perf-Window.cs': ('Serviços dispensáveis', 'optBoxes',
                                      'Optional=latest.CanFixOptional',
                                      'Encerrar vilão agora', 'RunWeeklySummary',
                                      'GMJ170_REANALISE', 'Reanalisar toda semana',
                                      'O que é isso?', 'Temperatura CPU', 'RunDefenderScan',
                                      'MpCmdRun', 'Receita', 'Varredura rápida do Defender',
                                      'Atendimento por', 'CrossHistory',
                                      'Gerenciador de processos',
                                      'StartDefenderDirect', 'Conexões TCP', 'FillNetwork',
                                      'Ferramentas duplicadas — marque a que FICA',
                                      'Vigia de lentidão intermitente', 'ShowEpisodes',
                                      'Duplicates=latest.DupGroups.Any'),
           'payload/GMJ-StorageHealth.ps1': ('Testar velocidade do disco', "mode -eq 'speed'",
                                             'GMJ-Volume-', "Join-Path $script:gmjPortableRoot 'Relatorios'",
                                             'GMJHistoryAdd',
                                             'GMJ-HealthPT', 'GMJ-MediaPT', 'GMJ-OpStatusPT',
                                             'Saudável', 'Não especificado',
                                             'GetFolderPath([Environment+SpecialFolder]::Windows)',
                                             'A leitura foi interrompida por uma falha do Windows')}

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
                text = data.decode('utf-8').replace('1.7.1', '1.7.2').replace('GMJ-171-', 'GMJ-172-')
                if name == 'branding.py':
                    # Native FileVersion 1.7.2.0, same pattern as before.
                    assert text.count('(1<<16)|7,1') == 2
                    text = text.replace('(1<<16)|7,1', '(1<<16)|7,2')
                elif name == 'payload/GMJ-StorageHealth.ps1':
                    text = fix_storagehealth_speed(text)
                elif name == 'payload/Perf-Diagnosis.cs':
                    text = fix_diagnosis(text)
                elif name == 'payload/Perf-Windows.cs':
                    text = fix_windows(text)
                elif name == 'payload/Perf-Adjustments.cs':
                    text = fix_adjustments(text)
                elif name == 'payload/Perf-Window.cs':
                    text = fix_window(text)
                data = text.encode('utf-8')
            produced[name] = data
            dest.writestr(name, data)
        # Manifesto de integridade recalculado sobre os bytes
        # FINAIS de cada .ps1/.cs do payload ja transformado (o
        # EXE fica fora por desenho, como nas versoes anteriores).
        import hashlib
        man_names = sorted(n for n in produced if n.startswith('payload/') and (n.endswith('.ps1') or n.endswith('.cs')))
        man_lines = ['# GMJ Recovery Pro 1.7.2 - manifesto de integridade do payload (SHA-256)']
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
    if update.count('centralgmj.pp.ua') != 4 or "$script:gmjVersion=[version]'1.7.2'" not in update:
        raise ValueError('Update channel or version guard failed in GMJ-Update.ps1')
    if '.Bytes' in update or 'Bytes=$bytes' in update:
        raise ValueError('In-memory download residue in GMJ-Update.ps1')
    for name, markers in MARKERS.items():
        body = check.read(name).decode('utf-8')
        if '1.7.1' in body or any(body.count(m) < 1 for m in markers):
            raise ValueError('Marker/residue guard failed in ' + name)
    # Residuo global de versao: nenhum arquivo de texto do pacote
    # pode guardar '1.7.1' nem 'GMJ-171-'.
    for name in out_names:
        if name.endswith(TEXT_EXTS) and '/GMJ-Fido' not in name:
            body = check.read(name).decode('utf-8')
            if '1.7.1' in body or 'GMJ-171-' in body:
                raise ValueError('Version residue guard failed in ' + name)
    branding = check.read('branding.py').decode('utf-8')
    if branding.count('(1<<16)|7,2') != 2 or '(1<<16)|7,1' in branding:
        raise ValueError('Native FileVersion guard failed in branding.py')
    # 3g negative guard (herdada): a pergunta de pasta e as duas
    # travas dela nao podem voltar.
    health = check.read('payload/GMJ-StorageHealth.ps1').decode('utf-8')
    for gone in ('Escolha uma pasta de relatórios', 'Não salve o relatório no volume examinado',
                 'Escolha outro disco físico para o relatório.'):
        if gone in health:
            raise ValueError('Removed 3g text still present in GMJ-StorageHealth.ps1: ' + gone)
    # --- Guardas da 1.7.1 (herdadas): traducao so na exibicao. ---
    for fn in ('function GMJ-HealthPT', 'function GMJ-MediaPT', 'function GMJ-OpStatusPT'):
        if health.count(fn) != 2:
            raise ValueError('Translation function definition guard failed: ' + fn)
    for shown in ("(GMJ-HealthPT $disk.HealthStatus)", "(GMJ-MediaPT $disk.MediaType)",
                  "(GMJ-MediaPT $disk.BusType)", "(GMJ-MediaPT $cd.MediaType)",
                  "(GMJ-HealthPT $d.HealthStatus)", "(GMJ-HealthPT $v.HealthStatus)",
                  "GMJ-OpStatusPT $_", "'Sim'}else{'Não'}", "não está Saudável."):
        if shown not in health:
            raise ValueError('Translated display guard failed: ' + shown)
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
    for intact in ("Health=[string]$disk.HealthStatus;Predict=$null",
                   "$sig.Health -eq 'Unhealthy'", "$sig.Health -eq 'Warning'",
                   "[string]$disk.HealthStatus -in @('Warning','Unhealthy')",
                   "[string]$disk.MediaType -eq 'SSD'", "[string]$disk.BusType -eq 'NVMe'",
                   "[string]$disk.HealthStatus -ne 'Healthy'", "[string]$vol.HealthStatus -ne 'Healthy'"):
        if health.count(intact) < 1:
            raise ValueError('Internal comparison guard failed (must stay raw): ' + intact)
    # --- Guardas da 1.7.2 (item 3l): no modo 'speed', nenhuma
    # descoberta de letra desprotegida e nenhuma mensagem crua.
    speed_at = health.index("mode -eq 'speed'")
    speed_block = health[speed_at:health.index("mode -eq 'read'", speed_at)]
    if 'GetPathRoot($env:SystemDirectory)' in speed_block:
        raise ValueError('Unguarded GetPathRoot(SystemDirectory) still in speed mode')
    if "$_.Exception.Message" in speed_block:
        raise ValueError('Raw exception message still in speed mode')
    if speed_block.count('GetPathRoot') < 2:
        raise ValueError('Chained drive discovery missing in speed mode')
    # --- Guardas da 1.7.2 (itens 3i/3j): contagem exata de 12
    # botoes das barras da janela do PC lento NAO pode mudar.
    window = check.read('payload/Perf-Window.cs').decode('utf-8')
    if 'links.Controls.AddRange(new Control[]{mgr,start,storage,disk,backup,prot});' not in window:
        raise ValueError('PC-lento links bar changed (12-button integration count)')
    if 'commands.Controls.AddRange(new Control[]{fix,quick,longer,undo,pdf,stop});' not in window:
        raise ValueError('PC-lento commands bar changed (12-button integration count)')
    if 'p.StandardOutput.ReadToEnd(); string er=p.StandardError.ReadToEnd();' in window:
        raise ValueError('Blocking Defender direct route still present in Perf-Window.cs')
    # Protecoes intactas (Central e lista pessoal) nos arquivos
    # tocados pelas acoes novas.
    diagnosis = check.read('payload/Perf-Diagnosis.cs').decode('utf-8')
    if 'internal static bool CentralProtected' not in diagnosis or 'class PersonalProtection' not in diagnosis:
        raise ValueError('Protection definitions missing in Perf-Diagnosis.cs')
    adjustments = check.read('payload/Perf-Adjustments.cs').decode('utf-8')
    if adjustments.count('CentralProtected') < 1 or adjustments.count('PersonalProtection.IsProtected') < 1:
        raise ValueError('Protection screens weakened in Perf-Adjustments.cs')
    if adjustments.count('"svcd"') < 6:
        raise ValueError('svcd journal reuse guard failed in Perf-Adjustments.cs')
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

print('1.7.2 (PC lento completo): 3l descoberta da letra do '
      'sistema com reservas encadeadas no Teste de velocidade; '
      '3i gerenciador de processos ao vivo com vereditos e '
      'Encerrar via KillVillain; 3k duplicados acionaveis '
      '(manter um por grupo; processo/inicializacao/servico no '
      'diario; Desinstalar separado); 3m vigia de episodios, '
      'raio-X do boot, plano de energia permanente no diario, '
      'aba Rede, orfaos de atalho e previsao do disco; 3j '
      'Defender direto assincrono. Bump 1.7.1 -> 1.7.2 no '
      'padrao global, manifesto regenerado. Update channel '
      'unchanged.')

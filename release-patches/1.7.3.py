"""GMJ Recovery Pro 1.7.3 - tres itens juntos (decisao do
Ricardo em 26/12/2026 as 13:23: "junto tudo em uma"), sobre a
base 1.7.2:

3n) CORRECAO do Gerenciador de processos vazio (defeito achado
    pelo Ricardo na prova da 1.7.2): Programs.Results so lista
    processo com Seen>=2, ou seja, a partir da TERCEIRA
    leitura; o ProcessWatch.Snapshot() fazia so duas leituras
    (Read + Sleep 700 + Read) e a grade vinha sempre vazia.
    Correcao: Snapshot com QUATRO leituras, Sleep(600) entre
    elas. De quebra, as regras do veredito saem do corpo do
    Snapshot para o metodo ProcessWatch.Classify (uma so fonte
    da verdade), reusado pelo item 3o sem duplicar regra.

3o) SENTINELA - congelar quem travar a CPU (ideia do Ricardo,
    desenho do Andrade): bloquear ANTES nao existe no Windows;
    o desenho congela DEPOIS de provado o abuso. O helper do
    vigia, na MESMA janela de amostragem do Watchdog.Sample()
    (14 leituras com a classe Programs), avalia o sentinela
    quando o marcador GMJ-Sentinela-Ativo.txt existe na raiz
    de dados (nome SEM versao, junto dos demais arquivos de
    estado do PC lento): processo comum (veredito "Pode
    encerrar" pelas regras do ProcessWatch.Classify) com CPU
    media >= 80% e Seen>=8 e suspenso com NtSuspendProcess
    (nao fecha, nao perde trabalho), registrado no arquivo de
    episodios do dia (linha "SENTINELA: ...") e no registro
    GMJ-Congelados.txt (pid|ticks de inicio|nome|quando), na
    mesma raiz de dados. Sistema, Central GMJ/Agente CPD,
    lista pessoal e veredito "Cuidado" NUNCA sao congelados.
    Liga/desliga: caixinha "Sentinela: congelar quem travar a
    CPU" ao lado da do Vigia, no painel da aba Programas (FORA
    das barras contadas de 12 botoes). Ligar o sentinela cria
    o marcador e garante a tarefa do vigia; desligar apaga o
    marcador e so remove a tarefa se o vigia tambem estiver
    desligado - e a logica simetrica vale no desligar do
    Vigia (com o sentinela ativo, a tarefa fica e a caixinha
    do Vigia volta a ficar marcada, com o aviso no status).
    No Gerenciador: a linha de um processo do registro mostra
    o veredito "Congelado pelo sentinela" e o novo botao
    "Descongelar selecionado" (na janela propria do
    Gerenciador, fora das barras contadas) retoma o processo
    com NtResumeProcess, reverificando PID + ticks de inicio
    contra o registro antes; sem linha congelada, aviso
    claro. Em WinPE o botao segue a regra do Encerrar
    (desabilitado) e o helper nem roda la.

3p) LIBERAR MEMORIA (ideia do Ricardo): botao "Liberar
    memoria" no painel da aba Programas (fora das barras de
    12). Mede a RAM livre antes (GlobalMemoryStatusEx),
    esvazia a lista de espera/standby via
    NtSetSystemInformation (SystemMemoryListInformation=80,
    MemoryEmptyStandbyList=4), mede depois e mostra
    "Memoria livre: X -> Y (cache de espera esvaziado)" no
    status e no log - texto honesto, sem promessa milagrosa:
    e so cache. Sem privilegio de administrador, o Windows
    recusa e a tela mostra o aviso claro, sem excecao crua.

Bump de versao 1.7.2 -> 1.7.3 no mesmo padrao global dos
patches anteriores (replace de '1.7.2' e 'GMJ-172-' nos
arquivos de texto, FileVersion nativa em branding.py,
$script:gmjVersion no GMJ-Update.ps1) e manifesto de
integridade regenerado sobre os bytes finais. A base ja
contem payload/GMJ-Manifesto.sha256, entao o laco principal
PULA essa entrada (ela e regravada, regenerada, ao final).
Backup continua OPCIONAL: nenhuma trava nova. Nenhuma
excecao crua aparece para o usuario.
"""

import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

base, output = map(Path, sys.argv[1:3])


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected number of matches for ' + old[:65])
    return text.replace(old, new, 1)


# --------------------------------- Perf-Windows.cs (3n + 3o + 3p)
_CLASSIFY = r"""        // 1.7.3 (item 3o): the verdict rules live in ONE
        // place. The process manager shows them and the
        // sentinel obeys them, so a process the manager calls
        // "Cuidado" (or worse) can never be frozen either.
        internal static string Classify(App a,string path,int self,string win,out bool canEnd)
        {
            if(a.Id<=4 || a.Id==self || Adjustments.VillainExcluded(a.Name) || Study.CentralProtected(a.Name,path))
            { canEnd=false; return "Nunca encerrar"; }
            if(PersonalProtection.IsProtected(a.Name,path))
            { canEnd=false; return "Nunca encerrar (protegido por você)"; }
            if((!String.IsNullOrEmpty(path) && path.StartsWith(win+@"\",StringComparison.OrdinalIgnoreCase)) ||
                CareNames.Contains(a.Name,StringComparer.OrdinalIgnoreCase))
            { canEnd=true; return "Cuidado"; }
            canEnd=true; return "Pode encerrar";
        }
"""

_SENTINEL = r"""    // ---- 1.7.3 (item 3o): the sentinel. While its marker
    // file exists in the data root, the watch's sampling
    // window also freezes the one kind of process that is
    // proven abusing the CPU: a common one (verdict "Pode
    // encerrar" by the very same ProcessWatch.Classify rules)
    // with average CPU at or above 80% and at least 8 samples
    // in the window. Freezing is NtSuspendProcess: the
    // process stops consuming and loses NO work; the process
    // manager can thaw it. Frozen processes are registered in
    // GMJ-Congelados.txt (data root, beside the other PC-lento
    // state files) as pid|startTicks|name|when, and each
    // freeze is also written to the day's episode file.
    // System, Central, personally protected and "Cuidado"
    // processes are NEVER frozen. In WinPE the helper never
    // runs, so nothing is frozen there.
    internal static class Sentinel
    {
        [DllImport("ntdll.dll")] static extern int NtSuspendProcess(IntPtr handle);
        [DllImport("ntdll.dll")] static extern int NtResumeProcess(IntPtr handle);
        internal static string MarkerFile { get { return Path.Combine(Reanalysis.DataDir,"GMJ-Sentinela-Ativo.txt"); } }
        internal static string FrozenFile { get { return Path.Combine(Reanalysis.DataDir,"GMJ-Congelados.txt"); } }
        internal static bool Active() { try { return File.Exists(MarkerFile); } catch { return false; } }
        internal static void SetActive(bool on,Action<string> log)
        {
            try
            {
                Directory.CreateDirectory(Reanalysis.DataDir);
                if(on)
                {
                    File.WriteAllText(MarkerFile,"Sentinela do PC lento ativado em "+DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss")+"\r\n");
                    log("Sentinela ativado: processo comum com CPU média de 80% ou mais por cerca de 1 minuto é congelado (sem fechar) e registrado.");
                }
                else { try{File.Delete(MarkerFile);}catch{} log("Sentinela desativado."); }
            }catch { log("Sentinela: não foi possível "+(on?"ativar.":"desativar.")); }
        }
        internal sealed class Frozen { internal int Id; internal long Started; internal string Name, When; }
        internal static List<Frozen> FrozenList()
        {
            var list=new List<Frozen>();
            try
            {
                if(!File.Exists(FrozenFile)) return list;
                foreach(var line in File.ReadAllLines(FrozenFile))
                {
                    var p=line.Split('|');
                    if(p.Length<4) continue;
                    int id; long started;
                    if(!Int32.TryParse(p[0],out id) || !Int64.TryParse(p[1],out started)) continue;
                    list.Add(new Frozen { Id=id, Started=started, Name=p[2], When=p[3] });
                }
            }catch { }
            return list;
        }
        static void SaveFrozen(List<Frozen> list)
        {
            try
            {
                Directory.CreateDirectory(Reanalysis.DataDir);
                if(list.Count==0) { try{File.Delete(FrozenFile);}catch{} return; }
                var lines=new List<string>();
                foreach(var f in list) lines.Add(f.Id+"|"+f.Started+"|"+f.Name+"|"+f.When);
                File.WriteAllLines(FrozenFile,lines.ToArray());
            }catch { }
        }
        internal static bool IsFrozen(int id,long started)
        {
            foreach(var f in FrozenList()) if(f.Id==id && f.Started==started) return true;
            return false;
        }
        // Suspends the process after its identity (start
        // ticks) is re-verified, exactly like
        // Adjustments.KillVillain verifies before ending one,
        // so a reused PID is never frozen by mistake.
        static bool Suspend(App a)
        {
            try
            {
                using(var h=Programs.OpenProcess(0x0800,false,a.Id))
                {
                    long started,exit,kernel,user;
                    if(h.IsInvalid || !Programs.GetProcessTimes(h,out started,out exit,out kernel,out user) || exit!=0 || started!=a.Started) return false;
                    return NtSuspendProcess(h.DangerousGetHandle())==0;
                }
            }catch { return false; }
        }
        // Called by Watchdog.Sample inside the helper process
        // with the window's Programs already read (14 reads).
        internal static void Evaluate(Programs programs)
        {
            try
            {
                int self=Process.GetCurrentProcess().Id;
                string win=Environment.GetFolderPath(Environment.SpecialFolder.Windows);
                var frozen=FrozenList();
                bool changed=false;
                // Prune entries whose process is gone (or whose
                // PID was reused by another process).
                for(int i=frozen.Count-1;i>=0;i--)
                {
                    bool alive=false;
                    try
                    {
                        using(var h=Programs.OpenProcess(0x1000,false,frozen[i].Id))
                        {
                            long st,exit,k,u;
                            alive=!h.IsInvalid && Programs.GetProcessTimes(h,out st,out exit,out k,out u) && exit==0 && st==frozen[i].Started;
                        }
                    }catch { }
                    if(!alive) { frozen.RemoveAt(i); changed=true; }
                }
                foreach(var a in programs.Results.OrderByDescending(x=>x.Cpu))
                {
                    if(a.Cpu<80 || a.Seen<8) continue;
                    if(IsFrozen(a.Id,a.Started)) continue;
                    string path=null;
                    try { using(var pr=Process.GetProcessById(a.Id)) { try { path=pr.MainModule.FileName; } catch { } } } catch { }
                    bool canEnd; string verdict=ProcessWatch.Classify(a,path,self,win,out canEnd);
                    if(verdict!="Pode encerrar") continue;
                    if(!Suspend(a)) continue;
                    frozen.Add(new Frozen { Id=a.Id, Started=a.Started, Name=a.Name, When=DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") });
                    changed=true;
                    try
                    {
                        string dir=Reanalysis.ReportDir;
                        Directory.CreateDirectory(dir);
                        string file=Path.Combine(dir,"Episodios-"+DateTime.Now.ToString("yyyyMMdd")+".txt");
                        var sb=new StringBuilder();
                        if(!File.Exists(file)) sb.AppendLine("# GMJ Recovery Pro - episodios de lentidao (vigia): CPU em 90% ou mais por pelo menos 60 segundos.");
                        sb.AppendLine(DateTime.Now.ToString("HH:mm:ss")+" | SENTINELA: "+a.Name+" (PID "+a.Id+") congelado — CPU média "+Study.Num(a.Cpu,"%")+" sustentada na janela de amostragem");
                        File.AppendAllText(file,sb.ToString(),Encoding.UTF8);
                    }catch { }
                }
                if(changed) SaveFrozen(frozen);
            }catch { }
        }
        // Thaw from the process manager: identity re-verified
        // against the registry ticks before resuming. The
        // entry leaves the registry only on a verified resume;
        // a process that no longer exists keeps an inert entry
        // that Evaluate prunes on the next window.
        internal static bool Thaw(int id,long started,Action<string> log)
        {
            var frozen=FrozenList();
            Frozen hit=null;
            foreach(var f in frozen) if(f.Id==id && f.Started==started) { hit=f; break; }
            if(hit==null) { log("Descongelar: o processo não está no registro de congelados."); return false; }
            bool ok=false;
            try
            {
                using(var h=Programs.OpenProcess(0x0800,false,id))
                {
                    long st,exit,kernel,user;
                    if(!h.IsInvalid && Programs.GetProcessTimes(h,out st,out exit,out kernel,out user) && exit==0 && st==started)
                        ok=NtResumeProcess(h.DangerousGetHandle())==0;
                }
            }catch { }
            if(ok)
            {
                frozen.Remove(hit); SaveFrozen(frozen);
                log(hit.Name+" (PID "+id+") descongelado pelo gerenciador de processos.");
                return true;
            }
            log(hit.Name+" (PID "+id+"): não foi possível descongelar (o processo mudou ou o Windows recusou).");
            return false;
        }
    }

    // ---- 1.7.3 (item 3p): free memory, the honest part
    // only. Measures the free RAM, empties the standby list
    // (pages Windows keeps cached and would reuse anyway)
    // via NtSetSystemInformation with
    // SystemMemoryListInformation (80) and the
    // MemoryEmptyStandbyList command (4), then measures
    // again. No process is touched and nothing is promised
    // beyond the cache: the caller shows the real
    // before/after numbers. Without the administrator
    // privilege the call is refused and the caller says so
    // plainly - no raw error ever reaches the user.
    internal static class MemoryFree
    {
        [StructLayout(LayoutKind.Sequential)]
        struct Memory { public uint Length, Load; public ulong Total, Available, TotalPage, FreePage, TotalVirtual, FreeVirtual, Extended; }
        [DllImport("kernel32.dll")] static extern bool GlobalMemoryStatusEx(ref Memory memory);
        [DllImport("ntdll.dll")] static extern int NtSetSystemInformation(int infoClass, IntPtr info, int length);
        static string FreeText()
        {
            var m=new Memory { Length=(uint)Marshal.SizeOf(typeof(Memory)) };
            if(!GlobalMemoryStatusEx(ref m) || m.Total==0) return null;
            return Study.Num(m.Available/1048576.0," MiB");
        }
        internal static bool Run(out string before,out string after)
        {
            before=FreeText(); after=null;
            if(before==null) return false;
            int command=4; // MemoryEmptyStandbyList
            IntPtr p=Marshal.AllocHGlobal(4);
            try
            {
                Marshal.WriteInt32(p,command);
                if(NtSetSystemInformation(80,p,4)!=0) return false;
            }
            finally { Marshal.FreeHGlobal(p); }
            after=FreeText();
            return after!=null;
        }
    }

"""


def fix_windows(text):
    # 3n) Comentario da classe: quatro leituras (o texto ja
    # chega com o bump aplicado, por isso a ancora traz 1.7.3).
    text = edit(text,
        "    // ---- 1.7.3 (item 3i): live process list for the process\n"
        "    // manager inside the PC lento. Two Programs reads ~700 ms\n"
        "    // apart give the instantaneous CPU; the verdict reuses the",
        "    // ---- 1.7.3 (item 3i): live process list for the process\n"
        "    // manager inside the PC lento. FOUR Programs reads 600 ms\n"
        "    // apart give the instantaneous CPU (item 3n: Programs.Results\n"
        "    // only lists a process from the third read on - Seen>=2 -\n"
        "    // so the original two reads always came back empty); the\n"
        "    // verdict reuses the")

    # 3o) Classify nasce ANTES do Snapshot, dentro da classe.
    text = edit(text,
        "        internal static List<Row> Snapshot()",
        _CLASSIFY + "        internal static List<Row> Snapshot()")

    # 3n) Quatro leituras com Sleep(600) entre elas.
    text = edit(text,
        "                var programs=new Programs();\n"
        "                programs.Read();\n"
        "                Thread.Sleep(700);\n"
        "                programs.Read();",
        "                var programs=new Programs();\n"
        "                programs.Read();\n"
        "                Thread.Sleep(600);\n"
        "                programs.Read();\n"
        "                Thread.Sleep(600);\n"
        "                programs.Read();\n"
        "                Thread.Sleep(600);\n"
        "                programs.Read();")

    # 3o) O corpo do Snapshot passa a usar o Classify.
    text = edit(text,
        "                    var r=new Row { App=a, Path=path };\n"
        "                    if(a.Id<=4 || a.Id==self || Adjustments.VillainExcluded(a.Name) || Study.CentralProtected(a.Name,path))\n"
        "                    { r.Verdict=\"Nunca encerrar\"; r.CanEnd=false; }\n"
        "                    else if(PersonalProtection.IsProtected(a.Name,path))\n"
        "                    { r.Verdict=\"Nunca encerrar (protegido por você)\"; r.CanEnd=false; }\n"
        "                    else if((!String.IsNullOrEmpty(path) && path.StartsWith(win+@\"\\\",StringComparison.OrdinalIgnoreCase)) ||\n"
        "                            CareNames.Contains(a.Name,StringComparer.OrdinalIgnoreCase))\n"
        "                    { r.Verdict=\"Cuidado\"; r.CanEnd=true; }\n"
        "                    else { r.Verdict=\"Pode encerrar\"; r.CanEnd=true; }",
        "                    var r=new Row { App=a, Path=path };\n"
        "                    bool canEnd; r.Verdict=Classify(a,path,self,win,out canEnd); r.CanEnd=canEnd;")

    # 3o) O Sample do vigia avalia o sentinela na mesma janela,
    # antes do desfecho do episodio (a linha do episodio e o
    # retorno seguem intactos).
    text = edit(text,
        "                if(total==0 || hot<12) return null;",
        "                // 1.7.3 (item 3o): with the sentinel marker\n"
        "                // on, the same window also freezes a common\n"
        "                // process proven at 80%+ average CPU. It\n"
        "                // never touches anything the process\n"
        "                // manager would not call \"Pode encerrar\".\n"
        "                if(Sentinel.Active()) Sentinel.Evaluate(programs);\n"
        "                if(total==0 || hot<12) return null;")

    # 3o + 3p) As classes Sentinel e MemoryFree entram logo
    # antes da classe Watchdog.
    text = edit(text,
        "    // ---- 1.7.3 (item 3m.1): the intermittent-slowness",
        _SENTINEL + "    // ---- 1.7.3 (item 3m.1): the intermittent-slowness")
    return text



# --------------------------------- Perf-Window.cs (3o na tela + 3p)
def fix_window(text):
    # Campos novos: a caixinha do sentinela, o botao Liberar
    # memoria e a guarda da caixinha (mesmo padrao do Vigia).
    text = edit(text,
        "        readonly CheckBox watch=new CheckBox { Text=\"Vigia de lentidão intermitente\",AutoSize=true,UseMnemonic=false };",
        "        readonly CheckBox watch=new CheckBox { Text=\"Vigia de lentidão intermitente\",AutoSize=true,UseMnemonic=false };\n"
        "        readonly CheckBox sentinel=new CheckBox { Text=\"Sentinela: congelar quem travar a CPU\",AutoSize=true,UseMnemonic=false };\n"
        "        readonly Button freeMem=Btn(\"Liberar memória\",false);\n"
        "        bool sentinelGuard;")

    # O painel da aba Programas cresce para caber a nova linha
    # (os controles sao posicionados um a um; as barras de 12
    # botoes da janela NAO sao este painel).
    text = edit(text,
        "            var appBar=new Panel { Dock=DockStyle.Bottom,Height=168 };",
        "            var appBar=new Panel { Dock=DockStyle.Bottom,Height=204 };")

    # Fiação: sentinela logo abaixo do Vigia (mesma coluna) e
    # Liberar memoria na nova linha, a esquerda. Estado inicial
    # lido do marcador, como o Vigia le da tarefa.
    text = edit(text,
        "            watch.Location=new Point(330,130);\n"
        "            watchGuard=true;watch.Checked=Watchdog.Enabled();watchGuard=false;\n"
        "            watch.CheckedChanged+=delegate{WatchToggle();};\n"
        "            appBar.Controls.Add(watch);",
        "            watch.Location=new Point(330,130);\n"
        "            watchGuard=true;watch.Checked=Watchdog.Enabled();watchGuard=false;\n"
        "            watch.CheckedChanged+=delegate{WatchToggle();};\n"
        "            appBar.Controls.Add(watch);\n"
        "            sentinel.Location=new Point(330,158);\n"
        "            sentinelGuard=true;sentinel.Checked=Sentinel.Active();sentinelGuard=false;\n"
        "            sentinel.CheckedChanged+=delegate{SentinelToggle();};\n"
        "            appBar.Controls.Add(sentinel);\n"
        "            freeMem.Location=new Point(0,164);freeMem.Click+=delegate{FreeMemoryFlow();};\n"
        "            appBar.Controls.Add(freeMem);")

    # Liberar memoria segue a mesma trava de ociosidade do
    # Gerenciador (nao roda no meio de uma medicao).
    text = edit(text,
        "            manager.Enabled=idle;",
        "            manager.Enabled=idle;\n"
        "            freeMem.Enabled=idle;")

    # Gerenciador: o botao Descongelar nasce ao lado do
    # Encerrar (janela propria, fora das barras contadas).
    text = edit(text,
        "                var end=Btn(\"Encerrar processo selecionado\",true);",
        "                var end=Btn(\"Encerrar processo selecionado\",true);\n"
        "                var thaw=Btn(\"Descongelar selecionado\",false);")
    text = edit(text,
        "                bar.Controls.Add(end);bar.Controls.Add(what);bar.Controls.Add(close);",
        "                bar.Controls.Add(end);bar.Controls.Add(thaw);bar.Controls.Add(what);bar.Controls.Add(close);")

    # Gerenciador: a linha de um processo do registro de
    # congelados mostra o veredito do sentinela.
    text = edit(text,
        "                        int i=grid.Rows.Add(r.App.Name,(double)r.App.Id,r.App.Cpu,r.App.MiB,r.Verdict);",
        "                        string verdict=Sentinel.IsFrozen(r.App.Id,r.App.Started)?\"Congelado pelo sentinela\":r.Verdict;\n"
        "                        int i=grid.Rows.Add(r.App.Name,(double)r.App.Id,r.App.Cpu,r.App.MiB,verdict);")

    # Gerenciador: a acao do Descongelar, com a mesma regra de
    # WinPE do Encerrar e a reverificacao dentro do Thaw.
    text = edit(text,
        "                end.Enabled=!pe;",
        "                end.Enabled=!pe;\n"
        "                thaw.Enabled=!pe;\n"
        "                thaw.Click+=delegate\n"
        "                {\n"
        "                    var row=grid.CurrentRow; var r=row==null?null:row.Tag as ProcessWatch.Row;\n"
        "                    if(r==null) { MessageBox.Show(d,\"Selecione um processo da lista.\",\"Gerenciador de processos\",MessageBoxButtons.OK,MessageBoxIcon.Information); return; }\n"
        "                    if(!Sentinel.IsFrozen(r.App.Id,r.App.Started)) { MessageBox.Show(d,r.App.Name+\" não está congelado pelo sentinela.\",\"Gerenciador de processos\",MessageBoxButtons.OK,MessageBoxIcon.Information); return; }\n"
        "                    if(MessageBox.Show(d,\"Descongelar agora \"+r.App.Name+\" (PID \"+r.App.Id+\")?\\n\\nEle volta a rodar e a consumir CPU na hora.\",\"Descongelar processo\",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return;\n"
        "                    bool ok=Sentinel.Thaw(r.App.Id,r.App.Started,AddLog);\n"
        "                    status.Text=ok?(r.App.Name+\" descongelado.\"):\"Não foi possível descongelar \"+r.App.Name+\". Confira Antes e depois.\";\n"
        "                    RefreshReport(); refresh();\n"
        "                };")

    # Vigia: desligar com o sentinela ativo NAO remove a
    # tarefa (ela e dos dois) - a caixinha volta a ficar
    # marcada e o status explica.
    text = edit(text,
        "            else { Watchdog.Disable(AddLog); status.Text=\"Vigia de lentidão desativado.\"; }",
        "            else if(Sentinel.Active()) { watchGuard=true; watch.Checked=true; watchGuard=false; status.Text=\"O vigia segue ligado enquanto o sentinela estiver ativo: a tarefa é dos dois. Desligue o sentinela para encerrar a tarefa.\"; }\n"
        "            else { Watchdog.Disable(AddLog); status.Text=\"Vigia de lentidão desativado.\"; }")

    # Os dois fluxos novos, logo antes do WatchToggle.
    text = edit(text,
        "        void WatchToggle()",
        "        void SentinelToggle()\n"
        "        {\n"
        "            if(sentinelGuard) return;\n"
        "            if(sentinel.Checked)\n"
        "            {\n"
        "                Sentinel.SetActive(true,AddLog);\n"
        "                if(!Watchdog.Enabled() && !Watchdog.Enable(AddLog))\n"
        "                {\n"
        "                    Sentinel.SetActive(false,AddLog);\n"
        "                    sentinelGuard=true; sentinel.Checked=false; sentinelGuard=false;\n"
        "                    status.Text=\"Não foi possível ativar o sentinela (o vigia não ligou). Confira Antes e depois.\";\n"
        "                    RefreshReport(); return;\n"
        "                }\n"
        "                watchGuard=true; watch.Checked=true; watchGuard=false;\n"
        "                status.Text=\"Sentinela ativado: processo comum com CPU média de 80% ou mais por cerca de 1 minuto é congelado (sem fechar) e registrado em Relatorios.\";\n"
        "            }\n"
        "            else\n"
        "            {\n"
        "                Sentinel.SetActive(false,AddLog);\n"
        "                if(!watch.Checked) { Watchdog.Disable(AddLog); status.Text=\"Sentinela desativado e vigia desligado.\"; }\n"
        "                else status.Text=\"Sentinela desativado. O vigia segue registrando os episódios.\";\n"
        "            }\n"
        "            RefreshReport();\n"
        "        }\n"
        "        void FreeMemoryFlow()\n"
        "        {\n"
        "            string before,after;\n"
        "            if(!MemoryFree.Run(out before,out after))\n"
        "            {\n"
        "                AddLog(\"Liberar memória: o Windows recusou esvaziar o cache de espera (é preciso rodar como administrador). Nenhuma outra alteração foi feita.\");\n"
        "                status.Text=\"Liberar memória: não foi possível esvaziar o cache de espera (rode como administrador). Nada foi alterado.\";\n"
        "                RefreshReport(); return;\n"
        "            }\n"
        "            AddLog(\"Liberar memória: livre de \"+before+\" para \"+after+\" — só o cache de espera foi esvaziado; nenhum programa foi fechado.\");\n"
        "            status.Text=\"Memória livre: \"+before+\" → \"+after+\" (cache de espera esvaziado).\";\n"
        "            RefreshReport();\n"
        "        }\n"
        "        void WatchToggle()")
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
                                         'Evolução desta máquina', 'HistoryBestScore',
                                         'DupTool', 'DupGroup', 'CanFixDuplicates',
                                         'Raio-X do boot', 'Previsão do disco', 'DiskForecastText',
                                         'BootSlow', 'DupCategory'),
           'payload/Perf-Windows.cs': ('TaskState', 'SetTaskEnabled',
                                       'Microsoft Compatibility Appraiser', 'Optional(s);',
                                       'VillainCheck', 'class Reanalysis',
                                       'GMJ-173-ReanaliseSemanal', 'Machine(s);',
                                       'Temperature(s);', 'MSAcpi_ThermalZoneTemperature', 'LibreHardwareMonitor',
                                       'Duplicates(s);', 'HistoryWrite', 'GMJ-PC-Lento-Historico',
                                       'ItemDescribe', 'CreateFromSignedFile', 'AntiVirusProduct',
                                       'CrossHistory', 'GMJ-Historico-Maquinas.txt',
                                       'DuplicateGroups', 'BootDetail', 'Diagnostics-Performance',
                                       'ProcessWatch', 'NetworkProbe', 'Watchdog', 'GMJ-173-Vigia',
                                       'Episodios-', 'powercfg', 'IsWinPE', 'DiskForecast',
                                       'Pode encerrar', 'Nunca encerrar',
                                       'ProcessWatch.Classify', 'class Sentinel', 'class MemoryFree',
                                       'GMJ-Sentinela-Ativo.txt', 'GMJ-Congelados.txt',
                                       'NtSuspendProcess', 'NtResumeProcess',
                                       'NtSetSystemInformation', 'SENTINELA:'),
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
                                      'Duplicates=latest.DupGroups.Any',
                                      'Sentinela: congelar quem travar a CPU', 'Liberar memória',
                                      'Descongelar selecionado', 'Congelado pelo sentinela',
                                      'SentinelToggle', 'FreeMemoryFlow'),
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
                text = data.decode('utf-8').replace('1.7.2', '1.7.3').replace('GMJ-172-', 'GMJ-173-')
                if name == 'branding.py':
                    # Native FileVersion 1.7.3.0, same pattern as before.
                    assert text.count('(1<<16)|7,2') == 2
                    text = text.replace('(1<<16)|7,2', '(1<<16)|7,3')
                elif name == 'payload/Perf-Windows.cs':
                    text = fix_windows(text)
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
        man_lines = ['# GMJ Recovery Pro 1.7.3 - manifesto de integridade do payload (SHA-256)']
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
    if update.count('centralgmj.pp.ua') != 4 or "$script:gmjVersion=[version]'1.7.3'" not in update:
        raise ValueError('Update channel or version guard failed in GMJ-Update.ps1')
    if '.Bytes' in update or 'Bytes=$bytes' in update:
        raise ValueError('In-memory download residue in GMJ-Update.ps1')
    for name, markers in MARKERS.items():
        body = check.read(name).decode('utf-8')
        if '1.7.2' in body or any(body.count(m) < 1 for m in markers):
            raise ValueError('Marker/residue guard failed in ' + name)
    # Residuo global de versao: nenhum arquivo de texto do pacote
    # pode guardar '1.7.2' nem 'GMJ-172-'.
    for name in out_names:
        if name.endswith(TEXT_EXTS) and '/GMJ-Fido' not in name:
            body = check.read(name).decode('utf-8')
            if '1.7.2' in body or 'GMJ-172-' in body:
                raise ValueError('Version residue guard failed in ' + name)
    branding = check.read('branding.py').decode('utf-8')
    if branding.count('(1<<16)|7,3') != 2 or '(1<<16)|7,2' in branding:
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
    # --- Guardas da 1.7.2 (item 3l, herdadas): no modo 'speed',
    # nenhuma descoberta de letra desprotegida e nenhuma
    # mensagem crua.
    speed_at = health.index("mode -eq 'speed'")
    speed_block = health[speed_at:health.index("mode -eq 'read'", speed_at)]
    if 'GetPathRoot($env:SystemDirectory)' in speed_block:
        raise ValueError('Unguarded GetPathRoot(SystemDirectory) still in speed mode')
    if "$_.Exception.Message" in speed_block:
        raise ValueError('Raw exception message still in speed mode')
    if speed_block.count('GetPathRoot') < 2:
        raise ValueError('Chained drive discovery missing in speed mode')
    # --- Guardas da 1.7.2 (itens 3i/3j, herdadas): contagem
    # exata de 12 botoes das barras da janela do PC lento NAO
    # pode mudar.
    window = check.read('payload/Perf-Window.cs').decode('utf-8')
    if 'links.Controls.AddRange(new Control[]{mgr,start,storage,disk,backup,prot});' not in window:
        raise ValueError('PC-lento links bar changed (12-button integration count)')
    if 'commands.Controls.AddRange(new Control[]{fix,quick,longer,undo,pdf,stop});' not in window:
        raise ValueError('PC-lento commands bar changed (12-button integration count)')
    if 'p.StandardOutput.ReadToEnd(); string er=p.StandardError.ReadToEnd();' in window:
        raise ValueError('Blocking Defender direct route still present in Perf-Window.cs')
    # Protecoes intactas (Central e lista pessoal) nos arquivos
    # tocados pelas acoes.
    diagnosis = check.read('payload/Perf-Diagnosis.cs').decode('utf-8')
    if 'internal static bool CentralProtected' not in diagnosis or 'class PersonalProtection' not in diagnosis:
        raise ValueError('Protection definitions missing in Perf-Diagnosis.cs')
    adjustments = check.read('payload/Perf-Adjustments.cs').decode('utf-8')
    if adjustments.count('CentralProtected') < 1 or adjustments.count('PersonalProtection.IsProtected') < 1:
        raise ValueError('Protection screens weakened in Perf-Adjustments.cs')
    if adjustments.count('"svcd"') < 6:
        raise ValueError('svcd journal reuse guard failed in Perf-Adjustments.cs')
    windows = check.read('payload/Perf-Windows.cs').decode('utf-8')
    if windows.count('Adjustments.VillainExcluded') < 1 or windows.count('Study.CentralProtected') < 5 or windows.count('PersonalProtection.IsProtected') < 2:
        raise ValueError('Protection screens weakened in Perf-Windows.cs')
    # A fonte unica do veredito (Classify) carrega as TRES
    # telas de protecao dentro do proprio corpo.
    cls_at = windows.index('internal static string Classify(')
    cls_block = windows[cls_at:windows.index('\n        }\n', cls_at)]
    for screen in ('Adjustments.VillainExcluded', 'Study.CentralProtected', 'PersonalProtection.IsProtected'):
        if screen not in cls_block:
            raise ValueError('Protection screen missing inside Classify: ' + screen)
    # --- Guardas da 1.7.3 (item 3n): o Snapshot le QUATRO
    # vezes, com Sleep(600) entre as leituras, e nenhuma
    # leitura dupla antiga sobra no metodo.
    snap_at = windows.index('internal static List<Row> Snapshot()')
    snap_block = windows[snap_at:windows.index('\n        }\n', snap_at)]
    if snap_block.count('programs.Read();') != 4 or snap_block.count('Thread.Sleep(600);') != 3 or 'Sleep(700)' in snap_block:
        raise ValueError('Snapshot read pattern guard failed (item 3n)')
    if windows.count('Thread.Sleep(700)') != 0:
        raise ValueError('Old 700 ms snapshot sleep still present in Perf-Windows.cs')
    # --- Guardas da 1.7.3 (item 3o): Classify e a fonte unica
    # do veredito (definido 1x, usado no Snapshot e no
    # Sentinela), e o gancho do Sample existe 1x.
    if windows.count('internal static string Classify(') != 1:
        raise ValueError('Classify must be defined exactly once in Perf-Windows.cs')
    if windows.count('Classify(a,path,self,win,out canEnd)') != 2:
        raise ValueError('Classify must be used by Snapshot and Sentinel.Evaluate')
    if windows.count('if(Sentinel.Active()) Sentinel.Evaluate(programs);') != 1:
        raise ValueError('Sentinel hook in Watchdog.Sample missing or duplicated')
    if windows.count('internal static class Sentinel') != 1 or windows.count('internal static class MemoryFree') != 1:
        raise ValueError('Sentinel/MemoryFree class definition guard failed')
    if windows.count('NtSuspendProcess') < 2 or windows.count('NtResumeProcess') < 2:
        raise ValueError('Suspend/resume P/Invoke guard failed')
    if 'verdict!="Pode encerrar"' not in windows:
        raise ValueError('Sentinel must only freeze the "Pode encerrar" verdict')
    if 'a.Cpu<80 || a.Seen<8' not in windows:
        raise ValueError('Sentinel threshold guard failed (80% / Seen>=8)')
    # Os nomes de estado do sentinela NAO levam versao.
    if 'GMJ-173-Sentinela' in windows or 'GMJ-172-Sentinela' in windows:
        raise ValueError('Sentinel state file names must stay version-free')
    # --- Guardas da 1.7.3 (itens 3o/3p na tela): painel da aba
    # Programas cresceu, barras contadas intactas (provadas
    # acima), e a janela do Gerenciador ganhou o Descongelar.
    if 'new Panel { Dock=DockStyle.Bottom,Height=204 }' not in window or 'Height=168' in window:
        raise ValueError('Programas panel height guard failed in Perf-Window.cs')
    if window.count('Btn("Descongelar selecionado",false)') != 1 or window.count('Btn("Liberar memória",false)') != 1:
        raise ValueError('New button definition guard failed in Perf-Window.cs')
    if window.count('thaw.Enabled=!pe;') != 1 or window.count('Sentinel.Thaw(') != 1:
        raise ValueError('Thaw wiring guard failed in Perf-Window.cs')
    if 'else if(Sentinel.Active())' not in window:
        raise ValueError('WatchToggle symmetric sentinel guard missing in Perf-Window.cs')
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

print('1.7.3 (correcao + sentinela + memoria): 3n gerenciador '
      'de processos volta a listar (Snapshot com 4 leituras de '
      '600 ms; Programs.Results exige a terceira); veredito '
      'fatorado em ProcessWatch.Classify, fonte unica; 3o '
      'sentinela congela (NtSuspendProcess) processo comum '
      '"Pode encerrar" com CPU media >= 80% e Seen>=8 na '
      'janela do vigia, com marcador GMJ-Sentinela-Ativo.txt, '
      'registro GMJ-Congelados.txt, linha no episodios do dia, '
      'veredito "Congelado pelo sentinela" e botao Descongelar '
      'no gerenciador (NtResumeProcess com reverificacao); '
      '3p Liberar memoria esvazia o cache de espera '
      '(NtSetSystemInformation 80/4) e mostra o antes/depois '
      'real. Bump 1.7.2 -> 1.7.3 no padrao global, manifesto '
      'regenerado. Update channel unchanged.')

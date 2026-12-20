"""GMJ Recovery Pro 1.3.0 - automacao das recomendacoes do "PC lento".

Escopo aprovado pelo Ricardo em 18/12/2026 (ver GOAL.md do projeto):
- Nivel 1 (seguro, entra no pacote de um clique): limpar caches/temporarios
  seguros (mecanismo TempItem existente); remover entradas de inicializacao
  orfas e duplicadas de versao antiga (mantem a mais nova); desativar
  atualizadores conhecidos na inicializacao (ex.: Adobe Acrobat Synchronizer)
  e passar servicos de atualizadores de Automatico para Manual (sem parar o
  servico em execucao).
- Nivel 2 (um clique): "Corrigir automaticamente" aplica o pacote inteiro com
  UMA confirmacao; cada acao nova registra seus dados de desfazer num diario
  persistente (GMJ-PC-Lento-Desfazer.txt) e o botao "Desfazer ajustes"
  restaura inicializacao e servicos, inclusive em abertura posterior.
- Nivel 3 (nunca automatico): arquivos grandes do usuario sao apenas
  listados (nenhum caminho de exclusao existe no codigo); a reinicializacao
  pendente so e agendada se o usuario marcar a opcao explicita no dialogo
  (60 minutos, cancelavel com shutdown /a ou Desfazer ajustes).
- Analise nova: servicos do Windows em segundo plano (automaticos de
  terceiros, memoria atribuida quando o processo hospeda um unico servico e
  atualizadores conhecidos) alimentando os mesmos niveis.
- Bloqueio de disco continua absoluto: Danger impede qualquer acao, e o
  Apply reconfere o disco antes de agir (comportamento existente mantido).
- So versao nos demais arquivos; o canal da Central (1.2.0) nao muda.

Padrao da cadeia: ancoras exatas com guardas que FALHAM ALTO se qualquer
trecho real diferir do esperado. Nunca afrouxar uma guarda para passar.
"""
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

base, output = map(Path, sys.argv[1:3])


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Unexpected number of matches for ' + old[:65])
    return text.replace(old, new, 1)


# ---------------------------------------------------------------- Diagnosis
def fix_diagnosis(text):
    text = edit(text, 'using System.Globalization;',
                'using System.Globalization;\nusing System.IO;')

    # New model types, inserted before Study.
    text = edit(text, '    internal sealed class Study', r'''    internal sealed class StartupEntry
    {
        internal string Name, Command, Target, Location, Kind, Hive, KeyPath, FilePath;
        internal bool Orphan, Duplicate, Updater;
        internal bool Action { get { return Orphan || Duplicate || Updater; } }
    }

    internal sealed class ServiceItem
    {
        internal string Name, Display, Mode, State, Path;
        internal int ProcessId;
        internal double? MiB;
        internal bool Candidate;
    }

    internal sealed class LargeFile
    {
        internal string Path;
        internal long Size;
    }

    internal sealed class Study''')

    # New collections on Study.
    text = edit(text,
        '        internal readonly List<App> Candidates = new List<App>();',
        '''        internal readonly List<App> Candidates = new List<App>();
        internal readonly List<StartupEntry> StartupItems = new List<StartupEntry>();
        internal readonly List<ServiceItem> Services = new List<ServiceItem>();
        internal readonly List<LargeFile> Large = new List<LargeFile>();''')

    # Extended action gates. Pending enters CanAct only so the restart
    # scheduling offer is reachable; the disk Danger gate still blocks all.
    text = edit(text,
        '        internal bool CanAct { get { return !Danger && (Candidates.Count > 0 || ChangePlan || CanClean); } }',
        '''        internal bool CanFixStartup { get { return !Danger && StartupItems.Any(x=>x.Action); } }
        internal bool CanFixServices { get { return !Danger && Services.Any(x=>x.Candidate); } }
        internal bool CanAct { get { return !Danger && (Candidates.Count > 0 || ChangePlan || CanClean || CanFixStartup || CanFixServices || Pending); } }''')

    # Startup finding: actionable wording when the tool can fix it.
    text = edit(text,
        '''            Add((BootSeconds>90 || StartupCount>=12)?1:0,"Inicialização",
                "Último início medido: " + Num(BootSeconds," s") + " · Entradas cadastradas: " + Count(StartupCount),
                "Revise no Windows o que precisa abrir com o PC. A quantidade sozinha não prova lentidão." + (String.IsNullOrEmpty(Startup)?"":" Exemplos: "+Startup+"."));''',
        '''            int orfas = StartupItems.Count(x=>x.Action && x.Orphan),
                duplicadas = StartupItems.Count(x=>x.Action && x.Duplicate && !x.Orphan),
                atualizadores = StartupItems.Count(x=>x.Action && x.Updater && !x.Orphan && !x.Duplicate);
            Add((BootSeconds>90 || StartupCount>=12 || CanFixStartup)?1:0,"Inicialização",
                "Último início medido: " + Num(BootSeconds," s") + " · Entradas cadastradas: " + Count(StartupCount),
                CanFixStartup ? ("Em Corrigir automaticamente: remover " + orfas + " órfã(s), " + duplicadas +
                    " duplicada(s) de versão antiga e desativar " + atualizadores + " atualizador(es). Reversível em Desfazer ajustes.") :
                "Revise no Windows o que precisa abrir com o PC. A quantidade sozinha não prova lentidão." + (String.IsNullOrEmpty(Startup)?"":" Exemplos: "+Startup+"."));''')

    # New findings: background services and large user files (list only).
    text = edit(text, '            Add(0,"Métricas adicionais",', r'''            if (Services.Count>0)
            {
                var svcCand = Services.Count(x=>x.Candidate);
                var topSvc = Services.Where(x=>x.MiB.HasValue).OrderByDescending(x=>x.MiB.Value).FirstOrDefault();
                Add(svcCand>0?1:0,"Serviços em segundo plano",
                    Services.Count + " serviço(s) automático(s) de terceiros" + (topSvc==null ? "" :
                        " · Maior memória atribuída: " + topSvc.Display + " (" + Num(topSvc.MiB," MiB") + ")"),
                    svcCand>0 ? "Em Corrigir automaticamente, os serviços de atualizador passam de Automático para Manual, sem parar o serviço agora. Reversível em Desfazer ajustes." :
                    "Nenhum serviço automático de terceiros com ação segura indicada. Serviços do Windows não são alterados.");
            }
            if (Large.Count>0)
                Add(1,"Arquivos grandes do usuário",
                    String.Join(", ", Large.Take(3).Select(x=>Path.GetFileName(x.Path) + " (" + Num(x.Size/1073741824.0," GiB") + ")").ToArray()) +
                        (Large.Count>3 ? " e outros " + (Large.Count-3) : ""),
                    "São arquivos seus: o GMJ nunca os exclui automaticamente. A lista completa está em Antes e depois; decida no Armazenamento do Windows.");
            Add(0,"Métricas adicionais",''')

    # Report lines: explicit sections for startup actions and large files.
    text = edit(text,
        '            yield return "Programas por processo. E/S inclui arquivos, rede e dispositivos. RAM residente pode ser compartilhada.";',
        '''            if (StartupItems.Any(x=>x.Action))
            {
                yield return "INICIALIZAÇÃO — AÇÃO DISPONÍVEL";
                foreach(var e in StartupItems.Where(x=>x.Action))
                    yield return e.Name + "  ·  " + (e.Orphan ? "órfã (programa não encontrado)" : e.Duplicate ? "duplicada (versão mais nova mantida)" : "atualizador conhecido") + "  ·  " + e.Location;
            }
            if (Large.Count>0)
            {
                yield return "ARQUIVOS GRANDES — SOMENTE LISTA, NUNCA EXCLUÍDOS PELO GMJ";
                foreach(var f in Large) yield return f.Path + "  ·  " + Num(f.Size/1073741824.0," GiB");
            }
            yield return "Programas por processo. E/S inclui arquivos, rede e dispositivos. RAM residente pode ser compartilhada.";''')
    return text


# ------------------------------------------------------------------ Windows
def fix_windows(text):
    text = edit(text, 'using System.Threading;',
                'using System.Text;\nusing System.Threading;')

    # Detailed probes run with the existing context collection.
    text = edit(text,
        '            Boot(s);\n            Adjustments.Energy(s);',
        '            Boot(s);\n            Startup(s); Services(s);\n            Adjustments.Energy(s);')

    # Large-file listing shares the temp scan gate (little space + disk OK).
    text = edit(text,
        '                TempItem.Check(study,cancel);',
        '                TempItem.Check(study,cancel);\n                LargeFiles(study,cancel);')

    # New probes appended inside WindowsProbe, before the class closes.
    text = edit(text,
        '''            cancel.ThrowIfCancellationRequested();study.Finished=DateTime.Now;study.Diagnose();
            return study;
        }
    }
}''',
        '''            cancel.ThrowIfCancellationRequested();study.Finished=DateTime.Now;study.Diagnose();
            return study;
        }

        // ---- 1.3.0: startup entries, background services, large files ----
        [ComImport, Guid("00021401-0000-0000-C000-000000000046")] class ShellLink { }
        [ComImport, Guid("000214F9-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IShellLinkW
        {
            void GetPath([Out,MarshalAs(UnmanagedType.LPWStr)] StringBuilder file,int max,IntPtr find,uint flags);
        }
        [ComImport, Guid("0000010b-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IPersistFile
        {
            void GetClassID(out Guid id);
            [PreserveSig] int IsDirty();
            void Load([MarshalAs(UnmanagedType.LPWStr)] string file,uint mode);
            void Save([MarshalAs(UnmanagedType.LPWStr)] string file,[MarshalAs(UnmanagedType.Bool)] bool remember);
            void SaveCompleted([MarshalAs(UnmanagedType.LPWStr)] string file);
            void GetCurFile([MarshalAs(UnmanagedType.LPWStr)] out string file);
        }
        static string ResolveLink(string file)
        {
            try
            {
                var link=(IShellLinkW)new ShellLink();
                ((IPersistFile)link).Load(file,0);
                var sb=new StringBuilder(1024);
                link.GetPath(sb,sb.Capacity,IntPtr.Zero,0);
                return sb.Length>0?sb.ToString():null;
            }catch { return null; }
        }
        internal static string ParseTarget(string command)
        {
            if(String.IsNullOrWhiteSpace(command)) return "";
            string c=command.Trim(), raw;
            if(c.StartsWith("\\"")) { int end=c.IndexOf('"',1); raw=end>1?c.Substring(1,end-1):c.Trim('"'); }
            else { int exe=c.IndexOf(".exe",StringComparison.OrdinalIgnoreCase); raw=exe>=0?c.Substring(0,exe+4):c.Split(' ')[0]; }
            return Environment.ExpandEnvironmentVariables(raw).Trim();
        }
        static void RunKey(Study s,RegistryKey root,string hive,string path,string label)
        {
            try
            {
                using(var key=root.OpenSubKey(path,false))
                {
                    if(key==null) return;
                    foreach(var name in key.GetValueNames())
                    {
                        string cmd=Convert.ToString(key.GetValue(name));
                        if(String.IsNullOrWhiteSpace(cmd)) continue;
                        s.StartupItems.Add(new StartupEntry { Name=name, Command=cmd, Target=ParseTarget(cmd),
                            Location=label, Kind="registro", Hive=hive, KeyPath=path });
                    }
                }
            }catch { }
        }
        static void StartupFolder(Study s,Environment.SpecialFolder folder,string label)
        {
            try
            {
                string dir=Environment.GetFolderPath(folder);
                if(String.IsNullOrEmpty(dir) || !Directory.Exists(dir)) return;
                foreach(var file in Directory.GetFiles(dir,"*.lnk"))
                {
                    string target=ResolveLink(file);
                    s.StartupItems.Add(new StartupEntry { Name=Path.GetFileNameWithoutExtension(file),
                        Command=target ?? "", Target=target ?? "", Location=label, Kind="pasta", FilePath=file });
                }
            }catch { }
        }
        static readonly string[] UpdaterNames={"Acrobat Synchronizer","Adobe Update","Java Update","Google Update","Dropbox Update","Acrobat Updater"};
        static readonly string[] UpdaterExes={"AdobeCollabSync.exe","jusched.exe","GoogleUpdate.exe","DropboxUpdate.exe","AdobeARM.exe"};
        internal static bool StartupUpdater(StartupEntry e)
        {
            string exe=Path.GetFileName(e.Target ?? "");
            if(UpdaterExes.Contains(exe,StringComparer.OrdinalIgnoreCase)) return true;
            return UpdaterNames.Any(n=>(e.Name ?? "").IndexOf(n,StringComparison.OrdinalIgnoreCase)>=0);
        }
        static string VersionKey(string target)
        {
            var dir=Path.GetFileName(Path.GetDirectoryName(target) ?? "");
            var m=System.Text.RegularExpressions.Regex.Match(dir,"^app-([0-9]+(?:\\\\.[0-9]+)*)$",
                System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            if(!m.Success) return null;
            return String.Join(".", m.Groups[1].Value.Split('.').Select(p=>p.PadLeft(6,'0')).ToArray());
        }
        // Pure classification: orphan = resolved target missing on disk;
        // duplicate = same target registered twice, or an older app-<version>
        // sibling of the same executable (the newest is never marked).
        internal static void ClassifyStartup(List<StartupEntry> items)
        {
            foreach(var e in items) e.Orphan = e.Target.Length>0 && !File.Exists(e.Target);
            var seen=new Dictionary<string,StartupEntry>(StringComparer.OrdinalIgnoreCase);
            foreach(var e in items)
            {
                if(e.Target.Length==0) continue;
                StartupEntry first;
                if(seen.TryGetValue(e.Target,out first)) e.Duplicate=true; else seen[e.Target]=e;
            }
            foreach(var group in items.Where(x=>x.Target.Length>0).GroupBy(x=>Path.GetFileName(x.Target),StringComparer.OrdinalIgnoreCase))
            {
                var versioned=group.Select(e=>new { E=e, V=VersionKey(e.Target) }).Where(x=>x.V!=null).ToList();
                if(versioned.Count<2) continue;
                var newest=versioned.OrderByDescending(x=>x.V).First().E;
                foreach(var x in versioned) if(!Object.ReferenceEquals(x.E,newest)) x.E.Duplicate=true;
            }
            foreach(var e in items) if(StartupUpdater(e)) e.Updater=true;
        }
        internal static void Startup(Study s)
        {
            RunKey(s,Registry.CurrentUser,"HKCU","SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Run","Registro (usuário)");
            RunKey(s,Registry.CurrentUser,"HKCU","SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\RunOnce","Registro (usuário, uma vez)");
            RunKey(s,Registry.LocalMachine,"HKLM","SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Run","Registro (máquina)");
            RunKey(s,Registry.LocalMachine,"HKLM","SOFTWARE\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\RunOnce","Registro (máquina, uma vez)");
            RunKey(s,Registry.LocalMachine,"HKLM","SOFTWARE\\\\Wow6432Node\\\\Microsoft\\\\Windows\\\\CurrentVersion\\\\Run","Registro (máquina, 32 bits)");
            StartupFolder(s,Environment.SpecialFolder.Startup,"Pasta de inicialização (usuário)");
            StartupFolder(s,Environment.SpecialFolder.CommonStartup,"Pasta de inicialização (máquina)");
            ClassifyStartup(s.StartupItems);
            if(!s.StartupCount.HasValue) s.StartupCount=s.StartupItems.Count;
            if(String.IsNullOrEmpty(s.Startup))
                s.Startup=String.Join(", ",s.StartupItems.Select(x=>x.Name).OrderBy(x=>x).Take(6).ToArray());
        }
        static readonly string[] UpdaterServices={"AdobeARMservice","gupdate","gupdatem","edgeupdate","edgeupdatem","dbupdate","dbupdatem"};
        internal static void Services(Study s)
        {
            try
            {
                var all=new List<ServiceItem>(); var perPid=new Dictionary<int,int>();
                Query(@"root\\cimv2","SELECT Name,DisplayName,State,StartMode,PathName,ProcessId FROM Win32_Service",
                    delegate(ManagementObject o) {
                        int pid=0; try { pid=Convert.ToInt32(o["ProcessId"]); } catch { }
                        if(pid>0) { int n; perPid[pid]=perPid.TryGetValue(pid,out n)?n+1:1; }
                        all.Add(new ServiceItem { Name=Convert.ToString(o["Name"]), Display=Convert.ToString(o["DisplayName"]),
                            State=Convert.ToString(o["State"]), Mode=Convert.ToString(o["StartMode"]),
                            Path=Convert.ToString(o["PathName"]), ProcessId=pid });
                    });
                string win=Environment.GetFolderPath(Environment.SpecialFolder.Windows);
                foreach(var item in all)
                {
                    if(item.Mode!="Auto" || String.IsNullOrWhiteSpace(item.Path)) continue;
                    string exe=ParseTarget(item.Path);
                    if(exe.Length==0 || exe.StartsWith(win+@"\\",StringComparison.OrdinalIgnoreCase)) continue;
                    item.Path=exe;
                    item.Candidate=UpdaterServices.Contains(item.Name,StringComparer.OrdinalIgnoreCase);
                    int hosted; if(item.ProcessId>0 && perPid.TryGetValue(item.ProcessId,out hosted) && hosted==1)
                        try { using(var p=Process.GetProcessById(item.ProcessId)) item.MiB=p.WorkingSet64/1048576.0; } catch { }
                    s.Services.Add(item);
                }
            }catch { }
        }
        // Listing only: bounded walk of the user profile, largest files kept.
        // Nothing in this probe deletes or moves anything.
        internal static void LargeFiles(Study s,CancellationToken cancel)
        {
            try
            {
                var found=new List<LargeFile>(); int seen=0; var sw=Stopwatch.StartNew();
                var pending=new Stack<KeyValuePair<string,int>>();
                foreach(var f in new[]{Environment.SpecialFolder.Desktop,Environment.SpecialFolder.MyDocuments,
                    Environment.SpecialFolder.MyPictures,Environment.SpecialFolder.MyVideos,Environment.SpecialFolder.MyMusic})
                { string p=Environment.GetFolderPath(f); if(p.Length>0 && Directory.Exists(p)) pending.Push(new KeyValuePair<string,int>(p,0)); }
                string profile=Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
                string dl=profile.Length>0?Path.Combine(profile,"Downloads"):"";
                if(dl.Length>0 && Directory.Exists(dl)) pending.Push(new KeyValuePair<string,int>(dl,0));
                while(pending.Count>0)
                {
                    if(cancel.IsCancellationRequested || sw.Elapsed.TotalSeconds>5 || seen>20000) break;
                    var cur=pending.Pop();
                    try
                    {
                        foreach(var file in Directory.GetFiles(cur.Key))
                        {
                            if(++seen>20000) break;
                            try { var info=new FileInfo(file);
                                if((info.Attributes&FileAttributes.ReparsePoint)==0 && info.Length>=268435456)
                                    found.Add(new LargeFile { Path=file, Size=info.Length }); } catch { }
                        }
                        if(cur.Value<4) foreach(var dir in Directory.GetDirectories(cur.Key))
                        { try { if((new DirectoryInfo(dir).Attributes&FileAttributes.ReparsePoint)==0)
                                    pending.Push(new KeyValuePair<string,int>(dir,cur.Value+1)); } catch { } }
                    }catch { }
                }
                s.Large.AddRange(found.OrderByDescending(x=>x.Size).Take(10));
            }catch { }
        }
    }
}''')
    return text


# -------------------------------------------------------------- Adjustments
def fix_adjustments(text):
    text = edit(text, 'using Microsoft.Win32.SafeHandles;',
                'using Microsoft.Win32;\nusing Microsoft.Win32.SafeHandles;')

    # Persistent undo journal for the permanent (startup/service) changes.
    text = edit(text,
        '        readonly List<App> changed=new List<App>();',
        '''        readonly List<App> changed=new List<App>();
        readonly List<string[]> journal=new List<string[]>();
        bool restartSet;
        internal bool HasPermanent { get { lock(gate) return journal.Count>0; } }
        internal bool RestartScheduled { get { lock(gate) return restartSet; } }
        internal Adjustments() { LoadJournal(); }
        static string JournalFile { get { return Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"GMJ-PC-Lento-Desfazer.txt"); } }
        void SaveJournal()
        {
            try
            {
                if(journal.Count==0) { if(File.Exists(JournalFile)) File.Delete(JournalFile); return; }
                var lines=journal.Select(r=>String.Join("\\t",r.Select(x=>Convert.ToBase64String(Encoding.UTF8.GetBytes(x ?? ""))).ToArray())).ToArray();
                File.WriteAllLines(JournalFile,lines);
            }catch { }
        }
        void LoadJournal()
        {
            try
            {
                if(!File.Exists(JournalFile)) return;
                foreach(var line in File.ReadAllLines(JournalFile))
                {
                    if(String.IsNullOrWhiteSpace(line)) continue;
                    journal.Add(line.Split('\\t').Select(x=>Encoding.UTF8.GetString(Convert.FromBase64String(x))).ToArray());
                }
            }catch { journal.Clear(); }
        }
        void ApplyStartup(Study s,CancellationToken token,Action<string> log)
        {
            foreach(var e in s.StartupItems.Where(x=>x.Action))
            {
                if(token.IsCancellationRequested) return;
                try
                {
                    if(e.Kind=="registro")
                    {
                        var root=e.Hive=="HKLM"?Registry.LocalMachine:Registry.CurrentUser;
                        using(var key=root.OpenSubKey(e.KeyPath,true))
                        {
                            if(key==null) { log(e.Name+" · chave de inicialização não encontrada."); continue; }
                            string current=Convert.ToString(key.GetValue(e.Name));
                            if(current==null) { log(e.Name+" · entrada já removida."); continue; }
                            key.DeleteValue(e.Name,false);
                            lock(gate) journal.Add(new[]{"reg",e.Hive,e.KeyPath,e.Name,current});
                            log(e.Name+" · removida da inicialização ("+(e.Orphan?"órfã":e.Duplicate?"duplicada":"atualizador")+").");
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
                }catch { log(e.Name+" · não foi possível alterar (permissão ou item em uso)."); }
            }
            SaveJournal();
        }
        void ApplyServices(Study s,Action<string> log)
        {
            foreach(var item in s.Services.Where(x=>x.Candidate))
            {
                try
                {
                    using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\\CurrentControlSet\\Services\\"+item.Name,true))
                    {
                        if(key==null) { log(item.Display+" · serviço não encontrado."); continue; }
                        int start=Convert.ToInt32(key.GetValue("Start",2));
                        if(start==3) { log(item.Display+" · já está Manual."); continue; }
                        key.SetValue("Start",3,RegistryValueKind.DWord);
                        lock(gate) journal.Add(new[]{"svc",item.Name,start.ToString()});
                        log(item.Display+" · de Automático para Manual (segue em execução agora; vale no próximo início).");
                    }
                }catch { log(item.Display+" · sem permissão para alterar o serviço."); }
            }
            SaveJournal();
        }
        void ScheduleRestart(Action<string> log)
        {
            try
            {
                var psi=new ProcessStartInfo("shutdown.exe","/r /t 3600 /c \\"Reinicialização agendada pelo GMJ Recovery Pro. Para cancelar, execute: shutdown /a\\"") { UseShellExecute=false, CreateNoWindow=true };
                using(Process.Start(psi)) { }
                lock(gate) restartSet=true;
                log("Reinicialização agendada para daqui a 60 minutos. Para cancelar: shutdown /a ou Desfazer ajustes.");
            }catch { log("Não foi possível agendar a reinicialização."); }
        }
        internal void CancelRestart(Action<string> log)
        {
            lock(gate) { if(!restartSet) return; restartSet=false; }
            try
            {
                using(Process.Start(new ProcessStartInfo("shutdown.exe","/a") { UseShellExecute=false, CreateNoWindow=true })) { }
                log("Reinicialização agendada foi cancelada.");
            }catch { log("Confira se há reinicialização agendada (shutdown /a)."); }
        }
        // Undo for the permanent changes. Never overwrite a later user choice:
        // registry values are recreated only when still absent, service start
        // types only when still at the value this program set (Manual = 3).
        internal void UndoPermanent(Action<string> log)
        {
            List<string[]> items;
            lock(gate) { items=journal.ToList(); journal.Clear(); }
            if(items.Count==0) { SaveJournal(); return; }
            var failed=new List<string[]>();
            for(int i=items.Count-1;i>=0;i--)
            {
                var r=items[i];
                try
                {
                    if(r[0]=="reg")
                    {
                        var root=r[1]=="HKLM"?Registry.LocalMachine:Registry.CurrentUser;
                        using(var key=root.OpenSubKey(r[2],true) ?? root.CreateSubKey(r[2]))
                        {
                            if(key.GetValue(r[3])==null) { key.SetValue(r[3],r[4]); log(r[3]+" · entrada de inicialização restaurada."); }
                            else { log(r[3]+" · já existe uma entrada com esse nome; restauração ignorada."); failed.Add(r); }
                        }
                    }
                    else if(r[0]=="lnk")
                    {
                        if(!File.Exists(r[2]) && File.Exists(r[1])) { File.Move(r[1],r[2]); log(Path.GetFileName(r[2])+" · atalho restaurado na inicialização."); }
                        else { log(Path.GetFileName(r[2])+" · atalho não restaurado (destino ocupado ou cópia ausente)."); failed.Add(r); }
                    }
                    else if(r[0]=="svc")
                    {
                        using(var key=Registry.LocalMachine.OpenSubKey(@"SYSTEM\\CurrentControlSet\\Services\\"+r[1],true))
                        {
                            int now=Convert.ToInt32(key.GetValue("Start",3));
                            if(now==3) { key.SetValue("Start",Int32.Parse(r[2]),RegistryValueKind.DWord); log(r[1]+" · tipo de início do serviço restaurado."); }
                            else { log(r[1]+" · o tipo de início mudou depois; restauração ignorada."); failed.Add(r); }
                        }
                    }
                }catch { failed.Add(r); log("Não foi possível desfazer um dos ajustes. Ele segue registrado para nova tentativa."); }
            }
            lock(gate) journal.AddRange(failed);
            SaveJournal();
        }''')

    # Apply: new parameters and the new action blocks, placed after the
    # existing temp clean (which already sits behind the fresh-disk check)
    # and before the CPU-only early return.
    text = edit(text,
        '        internal void Apply(Study s,bool priority,bool power,bool clean,CancellationToken token,Action<string> log)',
        '        internal void Apply(Study s,bool priority,bool power,bool clean,bool startup,bool services,bool restart,CancellationToken token,Action<string> log)')
    text = edit(text,
        '            if(!s.CpuHigh || token.IsCancellationRequested || !(priority || power)) return;',
        '''            if(startup && s.CanFixStartup && !token.IsCancellationRequested) ApplyStartup(s,token,log);
            if(services && s.CanFixServices && !token.IsCancellationRequested) ApplyServices(s,log);
            if(restart && s.Pending && !token.IsCancellationRequested) ScheduleRestart(log);
            if(!s.CpuHigh || token.IsCancellationRequested || !(priority || power)) return;''')
    return text


# ------------------------------------------------------------------- Window
def fix_window(text):
    text = edit(text,
        '        sealed class Choice { public bool Priority,Plan,Files; }',
        '        sealed class Choice { public bool Priority,Plan,Files,Startup,Services,Restart; }')

    text = edit(text,
        '                    tuning.Apply(original,c.Priority,c.Plan,c.Files,token,AddLog);',
        '                    tuning.Apply(original,c.Priority,c.Plan,c.Files,c.Startup,c.Services,c.Restart,token,AddLog);')

    text = edit(text,
        '            undo.Enabled=idle && tuning.Active;',
        '            undo.Enabled=idle && (tuning.Active || tuning.HasPermanent || tuning.RestartScheduled);')

    # Window Restore: full restore also undoes the permanent journal and a
    # scheduled restart. The periodic (all=false) path stays temporary-only.
    text = edit(text,
        '        void Restore(bool all)\n        {\n            if(!tuning.Active)return;',
        '        void Restore(bool all)\n        {\n            if(!tuning.Active && !(all && (tuning.HasPermanent || tuning.RestartScheduled)))return;')
    text = edit(text,
        '            tuning.Restore(all,AddLog);',
        '            tuning.Restore(all,AddLog);\n            if(all) { tuning.UndoPermanent(AddLog); tuning.CancelRestart(AddLog); }')

    # Closing the window restores ONLY the temporary adjustments; permanent
    # changes and a scheduled restart survive (both stay undoable later).
    text = edit(text,
        '                timer.Stop(); Restore(true);',
        '                timer.Stop(); tuning.Restore(true,AddLog);')

    # Review dialog: new package options. Level 1/2 items start checked;
    # the Level 3 restart option starts UNCHECKED (explicit opt-in only).
    text = edit(text,
        '''                var files=Option("Excluir permanentemente "+latest.Files.Count+" arquivo(s) .tmp de pelo menos 14 dias na pasta temporária do usuário ("+
                    Study.SizeText(latest.Bytes)+" estimados). A exclusão não pode ser desfeita.",false);''',
        '''                var files=Option("Excluir permanentemente "+latest.Files.Count+" arquivo(s) .tmp de pelo menos 14 dias na pasta temporária do usuário ("+
                    Study.SizeText(latest.Bytes)+" estimados). A exclusão não pode ser desfeita.",false);
                var startFix=Option("Remover "+latest.StartupItems.Count(x=>x.Action)+" entrada(s) da inicialização: órfãs, duplicadas de versão antiga (mantém a mais nova) e atualizadores conhecidos. Reversível em Desfazer ajustes.",true);
                var svcFix=Option("Passar "+latest.Services.Count(x=>x.Candidate)+" serviço(s) de atualizador de Automático para Manual, sem parar o serviço agora. Reversível em Desfazer ajustes.",true);
                var reboot=Option("Agendar a reinicialização do Windows em 60 minutos (há uma pendente). Dá para cancelar depois com shutdown /a.",false);''')
    text = edit(text,
        '                if(latest.CanClean) panel.Controls.Add(files);',
        '''                if(latest.CanClean) panel.Controls.Add(files);
                if(latest.CanFixStartup) panel.Controls.Add(startFix);
                if(latest.CanFixServices) panel.Controls.Add(svcFix);
                if(latest.Pending) panel.Controls.Add(reboot);''')
    text = edit(text,
        '                notice.Text="Prioridades e energia voltam ao normal em até 10 minutos ou ao fechar esta tela normalmente. Nenhum aplicativo será encerrado. O GMJ vai medir o PC de novo.";',
        '                notice.Text="Prioridades e energia voltam ao normal em até 10 minutos ou ao fechar esta tela normalmente. Inicialização e serviços ficam alterados até você usar Desfazer ajustes. Nenhum aplicativo será encerrado e nada será reiniciado sem a opção marcada. O GMJ vai medir o PC de novo.";')
    text = edit(text,
        '''                EventHandler update=delegate { ok.Enabled=(latest.Candidates.Count>0 && priority.Checked) ||
                    (latest.ChangePlan && energy.Checked) || (latest.CanClean && files.Checked); };''',
        '''                EventHandler update=delegate { ok.Enabled=(latest.Candidates.Count>0 && priority.Checked) ||
                    (latest.ChangePlan && energy.Checked) || (latest.CanClean && files.Checked) ||
                    (latest.CanFixStartup && startFix.Checked) || (latest.CanFixServices && svcFix.Checked) ||
                    (latest.Pending && reboot.Checked); };''')
    text = edit(text,
        '                priority.CheckedChanged+=update;energy.CheckedChanged+=update;files.CheckedChanged+=update;update(null,EventArgs.Empty);',
        '                priority.CheckedChanged+=update;energy.CheckedChanged+=update;files.CheckedChanged+=update;startFix.CheckedChanged+=update;svcFix.CheckedChanged+=update;reboot.CheckedChanged+=update;update(null,EventArgs.Empty);')
    text = edit(text,
        '                    Plan=latest.ChangePlan && energy.Checked,Files=latest.CanClean && files.Checked });',
        '''                    Plan=latest.ChangePlan && energy.Checked,Files=latest.CanClean && files.Checked,
                    Startup=latest.CanFixStartup && startFix.Checked,Services=latest.CanFixServices && svcFix.Checked,
                    Restart=latest.Pending && reboot.Checked });''')
    return text


# ------------------------------------------------------------------ LEIA-ME
GUIA_OLD_POLICY = 'O aplicativo não encerra programas, altera a inicialização, desativa serviços ou antivírus, formata o pendrive nem reinicia o Windows com essa função.'
GUIA_NEW_POLICY = ('O aplicativo não encerra programas, não desativa antivírus, não formata o pendrive e nunca reinicia o Windows sem você pedir. '
    'Desde a 1.3.0, em Corrigir automaticamente, ele pode remover entradas órfãs ou duplicadas da inicialização e passar serviços de '
    'atualizadores de Automático para Manual — sempre com a sua confirmação, registro em Antes e depois e restauração em Desfazer ajustes, '
    'inclusive em uma abertura posterior do programa. Arquivos grandes do usuário são apenas listados, nunca excluídos. A reinicialização '
    'pendente pode ser agendada por você (60 minutos, cancelável com shutdown /a); nunca é forçada.')
GUIA_NEW_PARAGRAPH = ('Na inicialização, o GMJ identifica entradas cujo programa não existe mais (órfãs), versões antigas do mesmo programa '
    '(mantém a mais nova) e atualizadores conhecidos, como o sincronizador do Adobe Acrobat. Os serviços automáticos de terceiros também são '
    'listados, e os de atualizadores conhecidos podem passar para Manual sem parar o serviço na hora.\n\n')


def fix_leia(text):
    text = edit(text, GUIA_OLD_POLICY, GUIA_NEW_POLICY)
    text = edit(text, 'A limpeza opcional exclui de forma permanente apenas arquivos .tmp',
                GUIA_NEW_PARAGRAPH + 'A limpeza opcional exclui de forma permanente apenas arquivos .tmp')
    return text


# --------------------------------------------------------------------- main
REQUIRED = ('payload/Perf-Diagnosis.cs', 'payload/Perf-Windows.cs',
            'payload/Perf-Adjustments.cs', 'payload/Perf-Window.cs',
            'payload/LEIA-ME.txt', 'payload/LEIA-ME-PORTATIL.txt',
            'payload/GMJ-Update.ps1', 'branding.py')
MARKERS = {'payload/Perf-Diagnosis.cs': 'CanFixStartup',
           'payload/Perf-Windows.cs': 'ClassifyStartup',
           'payload/Perf-Adjustments.cs': 'UndoPermanent',
           'payload/Perf-Window.cs': 'startFix',
           'payload/LEIA-ME.txt': 'Desde a 1.3.0',
           'payload/LEIA-ME-PORTATIL.txt': 'Desde a 1.3.0'}

with ZipFile(base) as original:
    names = original.namelist()
    for req in REQUIRED:
        if req not in names:
            raise ValueError('Required entry missing from base package: ' + req)
    with ZipFile(output, 'w', ZIP_DEFLATED) as dest:
        for name in names:
            data = original.read(name)
            if name.endswith(('.ps1', '.c', '.cs', '.txt', '.yml', '.py')) and '/GMJ-Fido' not in name:
                text = data.decode('utf-8').replace('1.2.0', '1.3.0').replace('GMJ-120-', 'GMJ-130-')
                if name == 'branding.py':
                    # Native FileVersion 1.3.0.0, same pattern/assert as 1.2.0.
                    assert text.count('(1<<16)|2,0') == 2
                    text = text.replace('(1<<16)|2,0', '(1<<16)|3,0')
                elif name == 'payload/Perf-Diagnosis.cs':
                    text = fix_diagnosis(text)
                elif name == 'payload/Perf-Windows.cs':
                    text = fix_windows(text)
                elif name == 'payload/Perf-Adjustments.cs':
                    text = fix_adjustments(text)
                elif name == 'payload/Perf-Window.cs':
                    text = fix_window(text)
                elif name in ('payload/LEIA-ME.txt', 'payload/LEIA-ME-PORTATIL.txt'):
                    text = fix_leia(text)
                data = text.encode('utf-8')
            dest.writestr(name, data)

# Final guards, re-reading the produced package.
with ZipFile(output) as check:
    update = check.read('payload/GMJ-Update.ps1').decode('utf-8')
    if update.count('centralgmj.pp.ua') != 3 or "$script:gmjVersion=[version]'1.3.0'" not in update:
        raise ValueError('Update channel or version guard failed in GMJ-Update.ps1')
    for name, marker in MARKERS.items():
        body = check.read(name).decode('utf-8')
        if body.count(marker) < 1 or '1.2.0' in body:
            raise ValueError('Marker/residue guard failed in ' + name)

print('1.3.0: PC lento automation (startup cleanup, updater services to Manual, '
      'large-file listing, optional restart scheduling, persistent undo journal). '
      'Update channel unchanged (Central GMJ).')

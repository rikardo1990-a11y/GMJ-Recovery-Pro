using System;
using System.Collections.Generic;
using System.Linq;
using System.Globalization;
using System.IO;

namespace GMJ.Performance
{
    // Policy is deliberately separate from the Windows probes. Missing data stays missing.
    internal sealed class Sample
    {
        internal double? Cpu, Queue, Ram, Available, Pages, Commit, Active, Latency, DiskQueue, Transfers;
    }

    internal sealed class App
    {
        internal int Id, Seen, Hot;
        internal long Started;
        internal string Name;
        internal double Cpu, MiB;
        internal double? Io;
        internal string Display { get { return Name + "  ·  " + Id; } }
    }

    internal sealed class Finding
    {
        internal readonly string Title, Evidence, Advice;
        internal readonly int Level; // 0 informational, 1 check, 2 persistent, 3 storage risk
        internal Finding(int level, string title, string evidence, string advice)
        { Level = level; Title = title; Evidence = evidence; Advice = advice; }
    }

    internal sealed class StartupEntry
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

    internal sealed class Study
    {
        internal readonly List<Sample> Data = new List<Sample>();
        internal readonly List<App> Apps = new List<App>();
        internal readonly List<Finding> Findings = new List<Finding>();
        internal readonly List<TempItem> Files = new List<TempItem>();
        internal readonly List<App> Candidates = new List<App>();
        internal readonly List<StartupEntry> StartupItems = new List<StartupEntry>();
        internal readonly List<ServiceItem> Services = new List<ServiceItem>();
        internal readonly List<LargeFile> Large = new List<LargeFile>();
        internal readonly string Computer = Environment.MachineName;
        internal readonly DateTime Started = DateTime.Now;
        internal DateTime Finished;
        internal string Drive, Storage, Startup, Power;
        internal double? Free, Size, Uptime, BootSeconds;
        internal int? StorageErrors, StartupCount, Hangs;
        internal bool BadDisk, DiskVerified, SaverAC, Pending, TempLimit;
        internal bool CpuHigh, MemoryHigh, DiskSlow, LowSpace, Incomplete;
        internal double? Cpu, Ram, Active, Latency, Available;
        internal int Target;
        internal bool Danger { get { return BadDisk || StorageErrors > 0; } }
        internal bool StorageOK { get { return DiskVerified && StorageErrors == 0 && !BadDisk; } }
        internal bool ChangePlan { get { return !Danger && CpuHigh && SaverAC; } }
        internal bool CanClean { get { return LowSpace && StorageOK && Files.Count > 0; } }
        internal bool CanFixStartup { get { return !Danger && StartupItems.Any(x=>x.Action); } }
        internal bool CanFixServices { get { return !Danger && Services.Any(x=>x.Candidate); } }
        internal bool CanAct { get { return !Danger && (Candidates.Count > 0 || ChangePlan || CanClean || CanFixStartup || CanFixServices || Pending); } }
        internal long Bytes { get { return Files.Sum(x => x.Size); } }
        internal static bool LittleSpace(double? free, double? size)
        {
            return free >= 0 && size > 0 && free <= size && (free < 5 || (free < 25 && free / size < .10));
        }
        internal static string Num(double? n, string unit)
        {
            return n.HasValue ? n.Value.ToString("N1", CultureInfo.GetCultureInfo("pt-BR")) + unit : "n/d";
        }
        internal static string Count(int? n) { return n.HasValue ? n.Value.ToString() : "n/d"; }
        internal static string SizeText(long n) { return Num(n / 1048576.0, " MiB"); }
        static bool Enough(int count, int target) { return count >= Math.Max(5, Math.Ceiling(target * .75)); }
        internal static bool Sustained(int count, int target) { return count >= Math.Max(4, Math.Ceiling(target * 2.0 / 3)); }
        static string Rate(int n, int all) { return n + " de " + all + " leituras"; }
        internal static bool BusyDisk(Sample s)
        {
            return (s.Active >= 90 && (s.DiskQueue >= 2 || s.Latency >= 25)) ||
                (s.Latency >= 50 && s.Transfers >= 5);
        }
        internal static bool LowRam(Sample s)
        {
            return s.Ram >= 92 || (s.Ram >= 85 && (s.Available < 600 || s.Commit >= 95));
        }
        static string Leader(IEnumerable<App> apps, Func<App,double> selector, string unit)
        {
            var a = apps.OrderByDescending(selector).FirstOrDefault();
            return a == null || selector(a) <= 0 ? "" : " Maior consumo medido em " + a.Name + " (" + Num(selector(a),unit) + ").";
        }
        void Add(int l, string t, string e, string a) { Findings.Add(new Finding(l,t,e,a)); }

        internal void Diagnose()
        {
            Findings.Clear();
            Candidates.Clear();
            Cpu = Data.Average(x=>x.Cpu); Ram = Data.Average(x=>x.Ram);
            Available = Data.Average(x=>x.Available); Active = Data.Average(x=>x.Active);
            Latency = Data.Average(x=>x.Latency);
            int cpu = Data.Count(x=>x.Cpu >= 85), ram = Data.Count(LowRam), disk = Data.Count(BusyDisk);
            bool cpuOK = Enough(Data.Count(x=>x.Cpu.HasValue),Target);
            bool ramOK = Enough(Data.Count(x=>x.Ram.HasValue),Target);
            bool diskOK = Enough(Data.Count(x=>x.Active.HasValue && x.DiskQueue.HasValue),Target);
            CpuHigh = cpuOK && Sustained(cpu,Target);
            MemoryHigh = ramOK && Sustained(ram,Target);
            DiskSlow = diskOK && Sustained(disk,Target);
            LowSpace = LittleSpace(Free,Size);
            Incomplete = !cpuOK || !ramOK || !diskOK || !Free.HasValue || !StorageOK;
            if (Danger)
            {
                Add(3,"Verifique o disco primeiro",(Storage ?? "Estado não informado") + " · Eventos de disco em 48 h: " + Count(StorageErrors),
                    "Salve os dados importantes e confira qual unidade gerou o alerta. As correções foram bloqueadas. O registro pode envolver outro disco.");
            }
            if (MemoryHigh && DiskSlow && Sustained(Data.Count(x=>LowRam(x) && BusyDisk(x) && x.Pages >= 100),Target))
                Add(2,"Possível paginação intensa","Pouca RAM e disco lento ao mesmo tempo",
                    "Feche abas ou aplicativos pesados após salvar o trabalho e meça de novo. Leituras de páginas também podem vir de arquivos mapeados.");
            if (CpuHigh && !Danger)
            {
                Candidates.AddRange(Apps.Where(x=>x.Cpu >= 10 && Sustained(x.Hot,Target) &&
                    Enough(x.Seen,Target) && Adjustments.Known(x.Name)).OrderByDescending(x=>x.Cpu).Take(3));
            }
            string cpuAdvice = CpuHigh ? "Veja a aba Programas. Aguarde atualizações ou verificações em curso." : "Repita a medição enquanto a lentidão ocorre.";
            if (CpuHigh && Candidates.Count>0) cpuAdvice = "É possível dar preferência a outras tarefas por até 10 minutos.";
            Add(CpuHigh?2:(!cpuOK?1:0),"Processador",Num(Cpu,"%") + " em média · Pico " + Num(Data.Max(x=>x.Cpu),"%") +
                " · 85% ou mais em " + Rate(cpu,Target), (cpuOK ? cpuAdvice : "Amostras insuficientes de CPU.")+
                Leader(Apps,x=>x.Cpu,"%"));
            Add(MemoryHigh?2:(!ramOK?1:0),"Memória RAM",Num(Ram,"%") + " em uso · " + Num(Available," MiB") +
                " disponíveis · Pressão em " + Rate(ram,Target),
                (MemoryHigh ? "Salve o trabalho e feche abas ou apps pesados. Se persistir, avalie ampliar a RAM." :
                 (!ramOK ? "Leitura incompleta." : "Sem pressão sustentada na amostra.")) + Leader(Apps,x=>x.MiB," MiB"));
            Add(DiskSlow?2:(!diskOK?1:0),"Disco do Windows " + Drive,
                Num(Active,"%") + " ativo · Espera média " + Num(Latency," ms") + " · Fila média " + Num(Data.Average(x=>x.DiskQueue),"") +
                " · Sobrecarga em " + Rate(disk,Target),
                DiskSlow ? "Confira a saúde do disco e as tarefas de cópia, sincronização e atualização. Um disco ocupado não indica sozinho defeito." :
                (diskOK ? "A atividade foi cruzada com atrasos e fila. Sem operações, a latência fica sem valor." : "Contadores de disco incompletos. Use Saúde do HD e SSD."));
            Add(LowSpace?2:(!Free.HasValue?1:0),"Espaço livre em " + Drive, Num(Free," GiB") + " de " + Num(Size," GiB"),
                !Free.HasValue ? "O Windows não informou o espaço." : !LowSpace ? "Há espaço acima do limite de alerta." :
                 (!StorageOK ? "Limpeza suspensa até confirmar o estado do disco e o histórico de erros." :
                  ("Temporários elegíveis: "+Files.Count+" ("+SizeText(Bytes)+"). "+(TempLimit?"Busca parcial. ":"")+"Revise também arquivos grandes no Armazenamento.")));
            if (!Danger)
                Add(StorageOK?0:1,"Saúde do disco",(Storage ?? "n/d") + " · Eventos de disco em 48 h: " + Count(StorageErrors),
                    StorageOK ? "O Windows não reportou alerta nos indicadores consultados. Mantenha o backup atualizado." :
                    "Não foi possível confirmar todos os indicadores. A limpeza automática fica desativada.");
            Add(SaverAC && CpuHigh?1:0,"Energia",Power ?? "n/d",SaverAC && CpuHigh ?
                "Com o PC na tomada, o plano Equilibrado pode reduzir a limitação de desempenho." : "A troca de plano só é oferecida na tomada, em Economia e com alta carga sustentada.");
            int orfas = StartupItems.Count(x=>x.Action && x.Orphan),
                duplicadas = StartupItems.Count(x=>x.Action && x.Duplicate && !x.Orphan),
                atualizadores = StartupItems.Count(x=>x.Action && x.Updater && !x.Orphan && !x.Duplicate);
            Add((BootSeconds>90 || StartupCount>=12 || CanFixStartup)?1:0,"Inicialização",
                "Último início medido: " + Num(BootSeconds," s") + " · Entradas cadastradas: " + Count(StartupCount),
                CanFixStartup ? ("Em Corrigir automaticamente: remover " + orfas + " órfã(s), " + duplicadas +
                    " duplicada(s) de versão antiga e desativar " + atualizadores + " atualizador(es). Reversível em Desfazer ajustes.") :
                "Revise no Windows o que precisa abrir com o PC. A quantidade sozinha não prova lentidão." + (String.IsNullOrEmpty(Startup)?"":" Exemplos: "+Startup+"."));
            Add(Pending?1:0,"Windows","Tempo ligado: " + Num(Uptime," h") + " · Aplicativos travados em 24 h (eventos): " + Count(Hangs),
                Pending ? "Há um pedido de reinicialização do Windows. Salve seu trabalho e reinicie quando puder." :
                "Se houver travamentos recorrentes, consulte o histórico de confiabilidade.");
            if (Services.Count>0)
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
            Add(0,"Métricas adicionais","Páginas lidas/s: " + Num(Data.Average(x=>x.Pages),"") + " · Memória comprometida: " +
                Num(Data.Average(x=>x.Commit),"%") + " · Fila de CPU: " + Num(Data.Average(x=>x.Queue),""),
                "Valores médios. n/d indica dado indisponível. A análise é local e não envia nomes de programas.");
            var sorted=Findings.OrderByDescending(x=>x.Level).ToArray();
            Findings.Clear(); Findings.AddRange(sorted);
        }
        internal string Title
        {
            get
            {
                if (Danger) return "Prioridade: proteger os arquivos";
                if (Findings.Any(x=>x.Level==2)) return "O que pode estar deixando o PC lento";
                return Incomplete ? "Análise parcial. Confira os dados disponíveis." : "Nenhum gargalo persistente nesta medição";
            }
        }
        internal string MainReason
        {
            get
            {
                if (Danger) return "Há alerta de armazenamento. Faça backup antes de tentar reparos.";
                var names = Findings.Where(x=>x.Level==2).Select(x=>x.Title).ToArray();
                if (names.Length>0) return String.Join("  •  ",names);
                return "Se o problema for intermitente, reproduza a tarefa lenta durante a análise longa.";
            }
        }
        internal IEnumerable<string> Lines(string label)
        {
            yield return label+"  |  "+Computer+"  |  "+Started.ToString("dd/MM/yyyy HH:mm:ss")+"  |  "+Data.Count+" amostras";
            yield return Title; yield return MainReason;
            foreach(var r in Findings) { yield return r.Title+" - "+r.Evidence; yield return r.Advice; }
            if (StartupItems.Any(x=>x.Action))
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
            yield return "Programas por processo. E/S inclui arquivos, rede e dispositivos. RAM residente pode ser compartilhada.";
            foreach(var a in Top())
                yield return a.Name+" (PID "+a.Id+")  CPU "+Num(a.Cpu,"%")+"   RAM "+Num(a.MiB," MiB")+"   E/S "+Num(a.Io," MiB/s");
        }
        internal IEnumerable<App> Top()
        {
            return Apps.OrderByDescending(x=>x.Cpu).Take(5).Concat(Apps.OrderByDescending(x=>x.MiB).Take(5))
                .Concat(Apps.Where(x=>x.Io>0).OrderByDescending(x=>x.Io).Take(5)).Distinct();
        }
    }
}

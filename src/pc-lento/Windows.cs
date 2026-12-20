using System;
using System.IO;
using System.Linq;
using System.Management;
using System.Collections.Generic;
using System.Diagnostics;
using System.Diagnostics.Eventing.Reader;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Xml;
using Microsoft.Win32;
using Microsoft.Win32.SafeHandles;

namespace GMJ.Performance
{
    // Use English PDH paths even on localized Windows installations.
    internal sealed class Counters : IDisposable
    {
        [StructLayout(LayoutKind.Explicit)]
        struct Value { [FieldOffset(0)] public uint Status; [FieldOffset(8)] public double Number; }
        [DllImport("pdh.dll", CharSet=CharSet.Unicode)] static extern uint PdhOpenQuery(string src, IntPtr data, out IntPtr query);
        [DllImport("pdh.dll", CharSet=CharSet.Unicode)] static extern uint PdhAddEnglishCounter(IntPtr q, string path, IntPtr data, out IntPtr c);
        [DllImport("pdh.dll")] static extern uint PdhGetFormattedCounterValue(IntPtr c, uint fmt, IntPtr type, out Value v);
        [DllImport("pdh.dll")] static extern uint PdhCollectQueryData(IntPtr q);
        [DllImport("pdh.dll")] static extern uint PdhCloseQuery(IntPtr q);

        [StructLayout(LayoutKind.Sequential)]
        struct Memory
        {
            public uint Length, Load;
            public ulong Total, Available, TotalPage, FreePage, TotalVirtual, FreeVirtual, Extended;
        }
        [DllImport("kernel32.dll")] static extern bool GlobalMemoryStatusEx(ref Memory memory);
        [DllImport("kernel32.dll")] static extern bool GetSystemTimes(out long idle, out long kernel, out long user);
        readonly Dictionary<string,IntPtr> handles = new Dictionary<string,IntPtr>();
        IntPtr query;
        long lastIdle,lastTotal;
        bool collected;
        internal Counters(string drive)
        {
            if (PdhOpenQuery(null,IntPtr.Zero,out query)!=0) { query=IntPtr.Zero; return; }
            Add("cpu", @"\Processor(_Total)\% Processor Time");
            Add("queue", @"\System\Processor Queue Length");
            Add("pages", @"\Memory\Pages Input/sec");
            Add("commit", @"\Memory\% Committed Bytes In Use");
            string d=@"\LogicalDisk(" + drive + @")\";
            Add("idle",d+"% Idle Time"); Add("delay",d+"Avg. Disk sec/Transfer");
            Add("depth",d+"Current Disk Queue Length"); Add("operations",d+"Disk Transfers/sec");
        }
        void Add(string key,string path)
        {
            IntPtr handle;
            if(PdhAddEnglishCounter(query,path,IntPtr.Zero,out handle)==0) handles[key]=handle;
        }
        double? Read(string key)
        {
            IntPtr h; Value v;
            if(!collected || !handles.TryGetValue(key,out h) || PdhGetFormattedCounterValue(h,0x200,IntPtr.Zero,out v)!=0 ||
                v.Status>1 || Double.IsNaN(v.Number) || Double.IsInfinity(v.Number) || v.Number<0) return null;
            return v.Number;
        }
        internal Sample Take()
        {
            collected = query!=IntPtr.Zero && PdhCollectQueryData(query)==0;
            var s=new Sample { Cpu=Read("cpu"), Queue=Read("queue"), Pages=Read("pages"), Commit=Read("commit"),
                Active=100-Read("idle"), DiskQueue=Read("depth"), Transfers=Read("operations") };
            if(s.Transfers>0) s.Latency=Read("delay")*1000;
            if(s.Active<0 || s.Active>100) s.Active=null;
            long idle,kernel,user;
            if(GetSystemTimes(out idle,out kernel,out user))
            {
                long total=kernel+user;
                if(!s.Cpu.HasValue && lastTotal>0 && total>lastTotal && idle>=lastIdle)
                    s.Cpu=100.0*(1.0-(idle-lastIdle)/(double)(total-lastTotal));
                lastTotal=total;lastIdle=idle;
            }
            if(s.Cpu<0 || s.Cpu>100) s.Cpu=null;
            var m=new Memory { Length=(uint)Marshal.SizeOf(typeof(Memory)) };
            if(GlobalMemoryStatusEx(ref m) && m.Total>0 && m.Available<=m.Total)
            {
                s.Ram=100.0*(m.Total-m.Available)/m.Total;
                s.Available=m.Available/1048576.0;
            }
            return s;
        }
        public void Dispose() { if(query!=IntPtr.Zero) PdhCloseQuery(query); query=IntPtr.Zero; }
    }

    internal sealed class Programs
    {
        [StructLayout(LayoutKind.Sequential)]
        struct IO { public ulong R,W,Other,ReadBytes,WriteBytes,OtherBytes; }
        [DllImport("kernel32.dll")] internal static extern SafeProcessHandle OpenProcess(uint flags, bool inherit, int id);
        [DllImport("kernel32.dll")] internal static extern bool GetProcessTimes(SafeProcessHandle h,out long start,out long exit,out long kernel,out long user);
        [DllImport("kernel32.dll")] static extern bool GetProcessIoCounters(SafeProcessHandle h,out IO data);
        sealed class Point
        {
            public long Time,Cpu;
            public ulong? Bytes;
            public App App;
            public int IoSamples;
        }
        readonly int self=Process.GetCurrentProcess().Id;
        Dictionary<int,Point> previous = new Dictionary<int,Point>();
        internal void Read()
        {
            var current=new Dictionary<int,Point>();
            foreach(var p in Process.GetProcesses())
            using(p)
            {
                try
                {
                    int pid=p.Id;
                    if(pid<=0 || pid==self) continue;
                    using(var h=OpenProcess(0x1000,false,pid))
                    {
                        long stamp,exit,kernel,user;
                        if(h.IsInvalid || !GetProcessTimes(h,out stamp,out exit,out kernel,out user) || exit!=0) continue;
                        long time=Stopwatch.GetTimestamp(), cpu=kernel+user;
                        IO io; ulong? bytes=GetProcessIoCounters(h,out io)? (ulong?)(io.ReadBytes+io.WriteBytes):null;
                        Point pt;
                        if(!previous.TryGetValue(pid,out pt) || pt.App.Started!=stamp || pt.Time>=time || pt.Cpu>cpu)
                            pt=new Point { App=new App { Id=pid, Started=stamp, Name=p.ProcessName } };
                        else
                        {
                            double elapsed=(time-pt.Time)/(double)Stopwatch.Frequency;
                            double pc=Math.Min(100,(cpu-pt.Cpu)/100000.0/elapsed/Environment.ProcessorCount);
                            var a=pt.App;
                            a.Cpu+=(pc-a.Cpu)/(++a.Seen);
                            if(pc>=8) a.Hot++;
                            if(bytes.HasValue && pt.Bytes.HasValue && bytes>=pt.Bytes)
                            {
                                double rate=(bytes.Value-pt.Bytes.Value)/1048576.0/elapsed;
                                a.Io= (a.Io??0)+(rate-(a.Io??0))/(++pt.IoSamples);
                            }
                        }
                        pt.App.MiB=p.WorkingSet64/1048576.0;
                        pt.Bytes=bytes;pt.Time=time;pt.Cpu=cpu;current[pid]=pt;
                    }
                }
                catch(Exception ex) { if(!(ex is InvalidOperationException || ex is ArgumentException || ex is System.ComponentModel.Win32Exception || ex is NotSupportedException)) throw; }
            }
            previous=current;
        }
        internal IEnumerable<App> Results { get { return previous.Values.Select(x=>x.App).Where(a=>a.Seen>=2); } }
    }

    internal static class WindowsProbe
    {
        [DllImport("kernel32.dll")] static extern ulong GetTickCount64();
        static int? EventCount(string channel,string condition)
        {
            try
            {
                int n=0;
                var q=new EventLogQuery(channel,PathType.LogName,"*[System["+condition+"]]") { ReverseDirection=true };
                using(var reader=new EventLogReader(q))
                {
                    while(n<999)
                    {
                        using(var row=reader.ReadEvent()) { if(row==null) break; n++; }
                    }
                }
                return n;
            }
            catch { return null; }
        }
        static void Boot(Study s)
        {
            try
            {
                var q=new EventLogQuery("Microsoft-Windows-Diagnostics-Performance/Operational",PathType.LogName,"*[System[EventID=100]]") { ReverseDirection=true };
                using(var reader=new EventLogReader(q))
                using(var row=reader.ReadEvent())
                {
                    if(row==null) return;
                    var doc=new XmlDocument { XmlResolver=null };doc.LoadXml(row.ToXml());
                    var n=doc.SelectSingleNode("//*[local-name()='Data' and @Name='BootTime']");
                    long ms;
                    if(n!=null && Int64.TryParse(n.InnerText,out ms) && ms>0) s.BootSeconds=ms/1000.0;
                }
            }
            catch { }
        }
        static void Query(string ns,string wql,Action<ManagementObject> visit)
        {
            var options=new EnumerationOptions { Timeout=TimeSpan.FromSeconds(4), Rewindable=false, ReturnImmediately=true };
            using(var search=new ManagementObjectSearcher(new ManagementScope(ns),new ObjectQuery(wql),options))
            using(var results=search.Get())
                foreach(ManagementObject item in results) using(item) { visit(item); }
        }
        internal static void Storage(Study s)
        {
            s.Drive=Path.GetPathRoot(Environment.SystemDirectory).TrimEnd('\\');
            try
            {
                var d=new DriveInfo(s.Drive);
                if(d.IsReady && d.DriveType==DriveType.Fixed)
                { s.Free=d.TotalFreeSpace/1073741824.0; s.Size=d.TotalSize/1073741824.0; }
            }catch { }
            try
            {
                int seen=0;
                bool ok=false;
                Query(@"root\Microsoft\Windows\Storage","SELECT HealthStatus,IsReadOnly,IsOffline,BusType FROM MSFT_Disk WHERE IsBoot=TRUE",
                    delegate(ManagementObject d) {
                        seen++;
                        int h=d["HealthStatus"]==null ? 5 : Convert.ToInt32(d["HealthStatus"]);
                        if(h==1 || h==2) s.BadDisk=true;
                        ok=h==0 && Object.Equals(d["IsReadOnly"],false) && Object.Equals(d["IsOffline"],false) &&
                           d["BusType"]!=null && Convert.ToInt32(d["BusType"])!=7;
                    });
                s.DiskVerified=seen==1 && ok;
                s.Storage=s.BadDisk?"Alerta no disco do Windows":(s.DiskVerified?"Estado normal informado pelo Windows":"Não confirmado");
            }catch { }
            s.StorageErrors=EventCount("System","TimeCreated[timediff(@SystemTime) <= 172800000] and "+
                "((Provider[@Name='disk'] and (EventID=7 or EventID=11 or EventID=51 or EventID=153 or EventID=157)) or "+
                "((Provider[@Name='stornvme'] or Provider[@Name='storahci'] or Provider[@Name='iaStorA'] or Provider[@Name='storport']) and EventID=129) or "+
                "((Provider[@Name='Ntfs'] or Provider[@Name='Microsoft-Windows-Ntfs']) and EventID=55))");
        }
        static void Context(Study s)
        {
            try
            {
                var names=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                Query(@"root\cimv2","SELECT Name FROM Win32_StartupCommand",delegate(ManagementObject obj) {
                    string n=Convert.ToString(obj["Name"]).Trim();
                    if(n.Length>0) names.Add(n.Length>45?n.Substring(0,45):n);
                });
                s.StartupCount=names.Count;s.Startup=String.Join(", ",names.OrderBy(x=>x).Take(6));
            }catch { }
            try
            {
                foreach(var path in new[]{@"SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending",
                    @"SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired"})
                    using(var key=Registry.LocalMachine.OpenSubKey(path,false)) if(key!=null) s.Pending=true;
            }catch { }
            s.Uptime=GetTickCount64()/3600000.0;
            s.Hangs=EventCount("Application","TimeCreated[timediff(@SystemTime) <= 86400000] and Provider[@Name='Application Hang'] and EventID=1002");
            Boot(s);
            Startup(s); Services(s);
            Adjustments.Energy(s);
        }

        internal static Study Run(int count,CancellationToken cancel,Action<int,string> progress)
        {
            var study=new Study{ Target=count, Drive=Path.GetPathRoot(Environment.SystemDirectory).TrimEnd('\\') };
            var programs=new Programs();
            progress(0,"Reproduza a lentidão agora. Continue usando o computador.");
            using(var c=new Counters(study.Drive))
            {
                c.Take();programs.Read();
                for(int i=1;i<=count;i++)
                {
                    if(cancel.WaitHandle.WaitOne(1000)) cancel.ThrowIfCancellationRequested();
                    study.Data.Add(c.Take());programs.Read();
                    progress(80*i/count,"Medindo CPU, memória, disco e programas     "+i+" / "+count);
                }
            }
            study.Apps.AddRange(programs.Results);
            cancel.ThrowIfCancellationRequested();progress(82,"Conferindo o disco do Windows e o histórico de erros...");
            Storage(study);
            cancel.ThrowIfCancellationRequested();progress(90,"Consultando inicialização, energia e travamentos...");
            Context(study);
            cancel.ThrowIfCancellationRequested();
            if(Study.LittleSpace(study.Free,study.Size) && study.StorageOK)
            {
                progress(96,"Calculando espaço recuperável, sem excluir arquivos...");
                TempItem.Check(study,cancel);
                LargeFiles(study,cancel);
            }
            cancel.ThrowIfCancellationRequested();study.Finished=DateTime.Now;study.Diagnose();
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
            if(c.StartsWith("\"")) { int end=c.IndexOf('"',1); raw=end>1?c.Substring(1,end-1):c.Trim('"'); }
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
            var m=System.Text.RegularExpressions.Regex.Match(dir,"^app-([0-9]+(?:\\.[0-9]+)*)$",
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
            RunKey(s,Registry.CurrentUser,"HKCU","SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run","Registro (usuário)");
            RunKey(s,Registry.CurrentUser,"HKCU","SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\RunOnce","Registro (usuário, uma vez)");
            RunKey(s,Registry.LocalMachine,"HKLM","SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run","Registro (máquina)");
            RunKey(s,Registry.LocalMachine,"HKLM","SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\RunOnce","Registro (máquina, uma vez)");
            RunKey(s,Registry.LocalMachine,"HKLM","SOFTWARE\\Wow6432Node\\Microsoft\\Windows\\CurrentVersion\\Run","Registro (máquina, 32 bits)");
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
                Query(@"root\cimv2","SELECT Name,DisplayName,State,StartMode,PathName,ProcessId FROM Win32_Service",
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
                    if(exe.Length==0 || exe.StartsWith(win+@"\",StringComparison.OrdinalIgnoreCase)) continue;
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
}

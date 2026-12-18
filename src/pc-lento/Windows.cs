using System;
using System.IO;
using System.Linq;
using System.Management;
using System.Collections.Generic;
using System.Diagnostics;
using System.Diagnostics.Eventing.Reader;
using System.Runtime.InteropServices;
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
            }
            cancel.ThrowIfCancellationRequested();study.Finished=DateTime.Now;study.Diagnose();
            return study;
        }
    }
}

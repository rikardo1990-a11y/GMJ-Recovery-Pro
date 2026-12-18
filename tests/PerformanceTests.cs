using System;
using System.Linq;
using System.Threading;
using System.IO;
using System.Diagnostics;
using System.Runtime.InteropServices;

namespace GMJ.Performance
{
    public static class PerformanceTests
    {
        static int count;
        static void Check(bool actual,string name)
        {
            if(!actual) throw new InvalidOperationException("Failed: "+name);
            count++;
        }
        static Study StudyForTest(int n)
        {
            var s=new Study { Target=12, Finished=DateTime.Now, Drive="C:", Free=120, Size=300, StorageErrors=0, DiskVerified=true };
            for(int i=0;i<12;i++)
                s.Data.Add(new Sample { Cpu=i<n?94:4, Ram=60, Available=2000, Active=5, DiskQueue=0, Transfers=0 });
            s.Apps.Add(new App { Id=100, Name="chrome", Cpu=22, MiB=408, Seen=12, Hot=n });
            s.Apps.Add(new App { Id=200, Name="MsMpEng", Cpu=43, Seen=12, Hot=12 });
            s.Diagnose();return s;
        }
        public static string Run()
        {
            count=0;
            var s=StudyForTest(1);
            Check(!s.CpuHigh && !s.CanAct,"ignore spike");
            Check(!StudyForTest(7).CpuHigh && StudyForTest(8).CpuHigh,"sustained threshold");
            s=StudyForTest(11);
            Check(s.Candidates.Count==1 && s.Candidates[0].Name=="chrome","never lower antivirus");
            Check(s.CanAct && !s.CanClean && !s.ChangePlan,"only eligible actions");
            Check(!Adjustments.Stale(s,DateTime.Now) && Adjustments.Stale(s,s.Finished.AddSeconds(121)) &&
                Adjustments.Stale(s,s.Finished.AddSeconds(-1)),"measurement expiry");
            s.SaverAC=true;s.Diagnose();Check(s.ChangePlan,"saver on AC");
            s.BadDisk=true;s.Diagnose();Check(!s.CanAct && s.Danger && s.Candidates.Count==0 && !s.ChangePlan,"storage warning");
            s.BadDisk=false;s.StorageErrors=1;s.Diagnose();Check(!s.CanAct && s.Danger,"disk events block changes");
            s=StudyForTest(0);s.Free=3;s.StorageErrors=null;s.Diagnose();
            Check(s.LowSpace && !s.StorageOK && !s.CanClean && s.Incomplete,"missing event log");
            Check(!Study.LittleSpace(130,3000) && Study.LittleSpace(7,110) && !Study.LittleSpace(null,100),"space policy");
            foreach(var d in s.Data) { d.Cpu=null;d.Ram=null;d.Active=null;d.DiskQueue=null; }
            s.Diagnose();Check(s.Cpu==null && s.Ram==null && s.Active==null && !s.CanAct && !s.DiskSlow,"missing data");
            Check(Study.Num(null,"%")=="n/d" && Study.Num(0,"%")!="n/d","real zero");
            s=StudyForTest(0);
            foreach(var d in s.Data) { d.Cpu=0;d.Active=100;d.DiskQueue=0;d.Latency=1; }
            s.Diagnose();Check(!s.DiskSlow && s.Cpu==0,"busy without latency or queue");
            foreach(var d in s.Data) { d.Ram=96; d.Pages=130; d.Transfers=20;d.Latency=65; }
            s.Diagnose();Check(s.DiskSlow && s.MemoryHigh && !s.CanAct && s.Findings[0].Title.Contains("paginação"),"correlated paging");
            foreach(var d in s.Data) d.Pages=null;
            s.Diagnose();Check(!s.Findings.Any(f=>f.Title.Contains("paginação")),"no false paging");
            foreach(string n in new[]{"explorer","MsMpEng","svchost","TrustedInstaller","lsass","dwm","SearchIndexer","setup","System","powershell","winlogon","unknown"})
                Check(!Adjustments.Known(n),"deny "+n);
            DateTime now=DateTime.UtcNow,old=now.AddDays(-20);
            Check(TempItem.Eligible("old.tmp",FileAttributes.Normal,42,old,now),"old tmp");
            foreach(var f in new[]{FileAttributes.ReparsePoint,FileAttributes.ReadOnly,FileAttributes.System,FileAttributes.Hidden,FileAttributes.Directory,FileAttributes.Encrypted})
                Check(!TempItem.Eligible("old.tmp",f,42,old,now),"exclude "+f);
            foreach(string n in new[]{"report.pdf","profile.tmp.txt","image.jpg","d:stream.tmp","old.tmp.exe","backup.zip"})
                Check(!TempItem.Eligible(n,FileAttributes.Normal,42,old,now),"wrong name "+n);
            Check(!TempItem.Eligible("new.tmp",FileAttributes.Normal,1,now.AddDays(-13),now),"protect recent");
            var cancel=new CancellationToken(true);
            bool stopped=false;
            try { WindowsProbe.Run(6,cancel,delegate{}); } catch(OperationCanceledException) { stopped=true; }
            Check(stopped,"cancel read");
            var live=WindowsProbe.Run(6,CancellationToken.None,delegate{});
            Check(live.Data.Count==6 && live.Ram>=0 && live.Ram<=100 && live.Cpu>=0 && live.Cpu<=100,"real CPU and memory");
            Check(live.Apps.Count>0 && live.Free>=0 && live.Size>0,"read processes and system disk");
            Check(live.Active.HasValue && live.Data.Any(x=>x.DiskQueue.HasValue),"disk counters");
            Check(live.StorageErrors.HasValue,"read local storage event log");
            Check(live.Lines("MEDICAO").Count()>10,"report rows");
            return "PASS: "+count+" checks, including real Windows counters (6 samples). Disk health available: "+live.DiskVerified+
                ". No real process, power scheme or user file modified.";
        }
    }
}

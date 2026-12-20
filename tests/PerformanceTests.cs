using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.IO;
using System.Diagnostics;
using System.Runtime.InteropServices;

namespace GMJ.Performance
{
    // This code is compiled only in the Windows test process. No fixtures enter the EXE.
    internal sealed partial class TempItem
    {
        static TempItem Fixture(string root,string name)
        {
            string p=Path.Combine(root,name);
            File.WriteAllText(p,"GMJ test data");
            DateTime old=DateTime.UtcNow.AddDays(-21);
            File.SetCreationTimeUtc(p,old);File.SetLastWriteTimeUtc(p,old);
            using(var h=CreateFile(p,0x80,7,IntPtr.Zero,3,0x00200000,IntPtr.Zero))
            {
                Info i;
                if(!Exact(h,p,out i)) throw new Exception("Test file did not pass handle checks");
                return new TempItem(p,i);
            }
        }
        internal static void VerifyFiles(Action<bool,string> check)
        {
            string root=Path.Combine(Environment.GetEnvironmentVariable("RUNNER_TEMP"),"gmj-sandbox-"+Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(root);
            try
            {
                var normal=Fixture(root,"normal.tmp");
                check(!normal.Remove(Path.GetDirectoryName(root)) && File.Exists(normal.path),"wrong folder");
                check(normal.Remove(root) && !File.Exists(normal.path),"delete by handle");
                var locked=Fixture(root,"locked.tmp");
                using(var file=File.Open(locked.path,FileMode.Open,FileAccess.Read,FileShare.None))
                    check(!locked.Remove(root),"exclusive lock");
                check(File.Exists(locked.path),"locked survived");
                var modified=Fixture(root,"modified.tmp");
                File.AppendAllText(modified.path,"data");
                check(!modified.Remove(root) && File.Exists(modified.path),"modified file survived");
                var replaced=Fixture(root,"replaced.tmp");
                File.Move(replaced.path,Path.Combine(root,"before.tmp"));
                Fixture(root,"replaced.tmp");
                check(!replaced.Remove(root) && File.Exists(replaced.path),"file identity preserved");
            }
            finally { Directory.Delete(root,true); }
        }
    }

    internal sealed partial class Adjustments
    {
        internal static void VerifyRestore(Action<bool,string> check)
        {
            // A dedicated short-lived process is created for this test and exits when stdin closes.
            var start=new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"sort.exe"));
            start.RedirectStandardInput=true;start.UseShellExecute=false;start.CreateNoWindow=true;
            using(var child=Process.Start(start))
            try
            {
                using(var handle=Programs.OpenProcess(0x1200,false,child.Id))
                {
                    long stamp,x,k,u;
                    if(handle.IsInvalid || !Programs.GetProcessTimes(handle,out stamp,out x,out k,out u)) throw new Exception("No test process");
                    var fixture=new App { Id=child.Id,Name=child.ProcessName,Started=stamp };
                    check(!CanAdjust(handle,fixture),"unsupported process excluded");
                    check(SetPriorityClass(handle,0x4000) && GetPriorityClass(handle)==0x4000,"controlled priority change");
                    var controller=new Adjustments();
                    fixture.Started=stamp+1;controller.changed.Add(fixture);
                    controller.Restore(true,delegate{});
                    check(GetPriorityClass(handle)==0x4000,"wrong creation stamp preserved");
                    fixture.Started=stamp;controller.changed.Add(fixture);
                    controller.Restore(true,delegate{});
                    check(!controller.Active && GetPriorityClass(handle)==0x20,"restore normal priority");
                    controller.changed.Add(fixture);
                    controller.Restore(true,delegate{});
                    check(!controller.Active && GetPriorityClass(handle)==0x20,"unrelated priority not changed");
                }
            }
            finally { child.StandardInput.Close(); child.WaitForExit(2000); }
        }
    }

    public sealed partial class Window
    {
        internal static void VerifyView(Study high,Study low,Action<bool,string> check)
        {
            using(var w=new Window())
            {
                w.original=high; w.latest=low; w.Render(); w.Buttons();
                string text=String.Join("\n",w.ReportLines());
                check(text.Contains("ANTES") && text.Contains("DEPOIS") && text.Contains("REFERÊNCIA") && text.Contains("CPU"),"comparison in report");
                check(!w.fix.Enabled && w.pdf.Enabled && w.apps.Rows.Count>=1,"no repair for a spike");
                w.latest=high; w.Render(); w.Buttons();
                check(w.fix.Enabled,"eligible correction available");
                high.BadDisk=true;high.Diagnose();w.Render();w.Buttons();
                check(!w.fix.Enabled && w.title.Text.Contains("proteger"),"disable repairs on storage alert");
            }
        }
    }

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
            // 1.3.0 pure startup classification. Fixtures are dummy files in a
            // disposable folder; no registry, service or user file is touched.
            Check(WindowsProbe.ParseTarget("\"C:\\Program Files\\App\\app.exe\" /quiet")=="C:\\Program Files\\App\\app.exe","quoted startup target");
            Check(WindowsProbe.ParseTarget("C:\\App\\app.exe /quiet")=="C:\\App\\app.exe","unquoted startup target");
            Check(WindowsProbe.ParseTarget("")=="" && WindowsProbe.ParseTarget(null)=="","empty startup target");
            Check(WindowsProbe.StartupUpdater(new StartupEntry { Name="Qualquer",Target="C:\\x\\jusched.exe" }),"updater by executable");
            Check(WindowsProbe.StartupUpdater(new StartupEntry { Name="Adobe Acrobat Synchronizer",Target="C:\\x\\outro.exe" }),"updater by name");
            Check(WindowsProbe.StartupUpdater(new StartupEntry { Name="Google Update",Target="C:\\x\\GOOGLEUPDATE.EXE" }),"updater case-insensitive");
            Check(!WindowsProbe.StartupUpdater(new StartupEntry { Name="Meu programa",Target="C:\\x\\meu.exe" }),"normal startup kept");
            string startupRoot=Path.Combine(Path.GetTempPath(),"gmj-startup-"+Guid.NewGuid().ToString("N"));
            try
            {
                Func<string,string> fixture=delegate(string rel) {
                    string p=Path.Combine(startupRoot,rel);
                    Directory.CreateDirectory(Path.GetDirectoryName(p));
                    File.WriteAllText(p,"fixture");
                    return p;
                };
                var normal=new StartupEntry { Name="Normal",Target=fixture("normal\\normal.exe") };
                var orphan=new StartupEntry { Name="Orfa",Target=Path.Combine(startupRoot,"sumiu.exe") };
                var dupFirst=new StartupEntry { Name="Dup1",Target=normal.Target };
                var oldV=new StartupEntry { Name="App antiga",Target=fixture("app-1.9.0\\app.exe") };
                var midV=new StartupEntry { Name="App media",Target=fixture("app-1.2.0\\app.exe") };
                var newV=new StartupEntry { Name="App nova",Target=fixture("app-1.10.0\\app.exe") };
                var other=new StartupEntry { Name="Outro",Target=fixture("app-1.0.0\\outro.exe") };
                var unresolved=new StartupEntry { Name="Atalho",Target="" };
                var items=new List<StartupEntry> { normal,orphan,dupFirst,oldV,midV,newV,other,unresolved };
                WindowsProbe.ClassifyStartup(items);
                Check(!normal.Action && orphan.Orphan && orphan.Action,"orphan startup entry");
                Check(!normal.Duplicate && dupFirst.Duplicate,"exact duplicate startup entry");
                Check(oldV.Duplicate && midV.Duplicate && !newV.Duplicate && !newV.Action,"newest app version kept");
                Check(!other.Duplicate && !other.Action,"different executable not grouped");
                Check(!unresolved.Action,"unresolved shortcut never marked");
            }
            finally { if(Directory.Exists(startupRoot)) Directory.Delete(startupRoot,true); }
            // 1.3.0 action gates: startup/service fixes enable the package,
            // and the storage Danger gate still blocks everything.
            // (UpdaterServices is private and candidate selection lives inside
            // the WMI probe, so the service list itself is not unit-testable
            // here; only its gate is exercised, with a hand-built candidate.)
            s=StudyForTest(0);
            s.StartupItems.Add(new StartupEntry { Name="Orfa",Target="C:\\sumiu.exe",Orphan=true });
            s.Services.Add(new ServiceItem { Name="gupdate",Display="Google Update",Candidate=true });
            s.Diagnose();
            Check(s.CanFixStartup && s.CanFixServices && s.CanAct,"startup and service gates open");
            Check(s.Findings.Any(f=>f.Title.Contains("Serviços em segundo plano")),"background services finding");
            s.BadDisk=true;s.Diagnose();
            Check(!s.CanFixStartup && !s.CanFixServices && !s.CanAct,"storage warning blocks new fixes");
            TempItem.VerifyFiles(Check);
            Adjustments.VerifyRestore(Check);
            Window.VerifyView(StudyForTest(12),StudyForTest(1),Check);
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
                ". Changes limited to temporary test files and a disposable child. No power plan, user app or user file modified.";
        }
    }
}

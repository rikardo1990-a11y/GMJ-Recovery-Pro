using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Principal;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32.SafeHandles;

namespace GMJ.Performance
{
    internal sealed class Adjustments
    {
        [DllImport("powrprof.dll")] static extern uint PowerGetActiveScheme(IntPtr root,out IntPtr scheme);
        [DllImport("powrprof.dll")] static extern uint PowerSetActiveScheme(IntPtr root,ref Guid scheme);
        [DllImport("kernel32.dll")] static extern IntPtr LocalFree(IntPtr p);
        [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out int pid);
        [DllImport("kernel32.dll")] static extern uint GetPriorityClass(SafeProcessHandle process);
        [DllImport("kernel32.dll")] static extern bool SetPriorityClass(SafeProcessHandle process,uint value);
        [DllImport("kernel32.dll",CharSet=CharSet.Unicode)]
        static extern bool QueryFullProcessImageName(SafeProcessHandle h,uint flags,StringBuilder path,ref int length);
        [DllImport("advapi32.dll")] static extern bool OpenProcessToken(SafeProcessHandle process,uint access,out IntPtr token);
        [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
        static readonly Guid Saver=new Guid("a1841308-3541-4fab-bc81-f71556f20b4a");
        static readonly Guid Balanced=new Guid("381b4222-f694-41f0-9685-ff5bb260df2e");
        static readonly Guid High=new Guid("8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c");
        static readonly string[] Allowed={"chrome","firefox","msedge","brave","opera","OneDrive","Dropbox","Teams","ms-teams",
                                          "Discord","Spotify","GoogleDriveFS","steamwebhelper","slack","Zoom"};
        readonly List<App> changed=new List<App>();
        readonly object gate=new object();
        readonly Stopwatch elapsed=new Stopwatch();
        bool changedPlan;
        internal bool Active { get { lock(gate) return changedPlan || changed.Count>0; } }
        internal static bool Known(string name) { return Allowed.Contains(name,StringComparer.OrdinalIgnoreCase); }
        internal static bool Stale(Study s,DateTime now)
        {
            return s==null || s.Computer!=Environment.MachineName || now<s.Finished || (now-s.Finished).TotalSeconds>120;
        }
        static bool OnAC { get { return SystemInformation.PowerStatus.PowerLineStatus==PowerLineStatus.Online; } }
        static Guid? Current()
        {
            IntPtr ptr;
            if(PowerGetActiveScheme(IntPtr.Zero,out ptr)!=0 || ptr==IntPtr.Zero) return null;
            try { return (Guid)Marshal.PtrToStructure(ptr,typeof(Guid)); } finally { LocalFree(ptr); }
        }
        static bool SetPlan(Guid plan) { return PowerSetActiveScheme(IntPtr.Zero,ref plan)==0 && Current()==plan; }
        internal static void Energy(Study s)
        {
            try
            {
                var id=Current();var ac=SystemInformation.PowerStatus.PowerLineStatus;
                s.SaverAC=id==Saver && ac==PowerLineStatus.Online;
                s.Power=(id==Balanced?"Equilibrado":id==Saver?"Economia":id==High?"Alto desempenho":id.HasValue?"Outro plano":"n/d")+
                    (ac==PowerLineStatus.Online?" · Na tomada":ac==PowerLineStatus.Offline?" · Na bateria":"");
            }catch { }
        }
        static string Foreground()
        {
            int id;
            if(GetWindowThreadProcessId(GetForegroundWindow(),out id)==0) return null;
            try { using(var p=Process.GetProcessById(id)) return p.ProcessName; } catch { return null; }
        }
        static bool SameUser(SafeProcessHandle h)
        {
            IntPtr t;
            if(!OpenProcessToken(h,8,out t)) return false;
            try
            {
                using(var owner=new WindowsIdentity(t))
                using(var me=WindowsIdentity.GetCurrent())
                    return owner.User!=null && !owner.IsSystem && owner.User.Equals(me.User);
            }
            finally { CloseHandle(t); }
        }
        static bool Fits(SafeProcessHandle h,App a,out long ticks)
        {
            long started,exit,kernel,user;ticks=0;
            if(h.IsInvalid || !GetProcessTimesSafe(h,out started,out exit,out kernel,out user) || exit!=0 || started!=a.Started) return false;
            ticks=kernel+user;return true;
        }
        static bool GetProcessTimesSafe(SafeProcessHandle h,out long start,out long exit,out long kernel,out long user)
        { return Programs.GetProcessTimes(h,out start,out exit,out kernel,out user); }
        static bool CanAdjust(SafeProcessHandle h,App a)
        {
            long ticks;
            if(!Known(a.Name) || !Fits(h,a,out ticks) || !SameUser(h) || GetPriorityClass(h)!=0x20) return false;
            using(var p=Process.GetProcessById(a.Id))
            using(var me=Process.GetCurrentProcess())
                if(p.Id==me.Id || p.SessionId==0 || me.SessionId!=p.SessionId || p.ProcessName!=a.Name) return false;
            var path=new StringBuilder(1024);int length=path.Capacity;
            if(!QueryFullProcessImageName(h,0,path,ref length))return false;
            string file=path.ToString();
            if(!String.Equals(Path.GetFileNameWithoutExtension(file),a.Name,StringComparison.OrdinalIgnoreCase) ||
               !file.EndsWith(".exe",StringComparison.OrdinalIgnoreCase)) return false;
            var folders=new[]{Environment.SpecialFolder.ProgramFiles,Environment.SpecialFolder.ProgramFilesX86,Environment.SpecialFolder.LocalApplicationData};
            if(!folders.Select(Environment.GetFolderPath).Any(dir=>!String.IsNullOrEmpty(dir) && file.StartsWith(dir+@"\",StringComparison.OrdinalIgnoreCase))) return false;
            string front=Foreground();
            return front!=null && !front.Equals(a.Name,StringComparison.OrdinalIgnoreCase);
        }
        // Check current load again. A busy measurement from a minute ago is not enough to change priorities.
        static HashSet<int> ConfirmPressure(Study s,CancellationToken token,out bool high)
        {
            var hot=new HashSet<int>();var before=new Dictionary<int,long>();high=false;
            using(var counter=new Counters(s.Drive))
            {
                counter.Take();
                foreach(var a in s.Candidates)
                    using(var h=Programs.OpenProcess(0x1000,false,a.Id))
                    { long t;if(Fits(h,a,out t)) before[a.Id]=t; }
                var clock=Stopwatch.StartNew();
                if(token.WaitHandle.WaitOne(1600))return hot;
                high=counter.Take().Cpu>=70;
                foreach(var a in s.Candidates)
                    using(var h=Programs.OpenProcess(0x1000,false,a.Id))
                    {
                        long ticks,n;
                        if(Fits(h,a,out ticks) && before.TryGetValue(a.Id,out n) &&
                           (ticks-n)/100000.0/clock.Elapsed.TotalSeconds/Environment.ProcessorCount>=6) hot.Add(a.Id);
                    }
            }
            return hot;
        }
        internal void Apply(Study s,bool priority,bool power,bool clean,CancellationToken token,Action<string> log)
        {
            if(Stale(s,DateTime.Now) || !s.CanAct || Active || token.IsCancellationRequested)
            { log("Medição expirada ou sem ação segura. Analise novamente.");return; }
            var fresh=new Study(); WindowsProbe.Storage(fresh);
            if(fresh.Danger || s.Drive!=fresh.Drive) { log("As condições do disco mudaram. Correções suspensas.");return; }
            if(clean && s.CanClean && !token.IsCancellationRequested)
            {
                try { log(TempItem.Clean(s,fresh,token)); } catch { log("Não foi possível concluir a limpeza dos temporários."); }
            }
            if(!s.CpuHigh || token.IsCancellationRequested || !(priority || power)) return;
            bool high;
            var hot=ConfirmPressure(s,token,out high);
            if(!high || token.IsCancellationRequested) { log("CPU sem alta carga confirmada. Nenhuma prioridade ou plano alterado.");return; }
            lock(gate)
            {
                if(token.IsCancellationRequested) return;
                elapsed.Restart();
                if(priority) foreach(var a in s.Candidates)
                {
                    bool ok=false;
                    try
                    {
                        using(var h=Programs.OpenProcess(0x1200,false,a.Id))
                            if(hot.Contains(a.Id) && CanAdjust(h,a) && SetPriorityClass(h,0x4000))
                            { changed.Add(a);ok=GetPriorityClass(h)==0x4000; }
                    }catch { }
                    log(a.Display+(ok?" · prioridade reduzida temporariamente.":" · sem ajuste confirmado (carga, foco ou permissão)."));
                }
                if(power && s.ChangePlan)
                {
                    try { if(OnAC && Current()==Saver) changedPlan=SetPlan(Balanced); } catch { }
                    log(changedPlan?"Plano Equilibrado aplicado temporariamente.":"Plano de energia sem alteração confirmada.");
                }
            }
        }
        // Never overwrite another user choice, modify a reused PID or raise a preexisting low priority.
        internal void Restore(bool all,Action<string> log)
        {
            lock(gate)
            {
                if(!Active) return;
                bool expired=elapsed.Elapsed.TotalMinutes>=10;
                string focus=Foreground();
                foreach(var a in changed.ToArray())
                {
                    if(!all && !expired && focus!=null && !String.Equals(focus,a.Name,StringComparison.OrdinalIgnoreCase)) continue;
                    try
                    {
                        using(var h=Programs.OpenProcess(0x1200,false,a.Id))
                        {
                            long t;
                            if(!Fits(h,a,out t) || GetPriorityClass(h)!=0x4000)
                                log(a.Display+" · processo encerrado, inacessível ou com prioridade diferente.");
                            else if(SetPriorityClass(h,0x20) && GetPriorityClass(h)==0x20) log(a.Display+" · prioridade normal restaurada.");
                            else { log(a.Display+" · falha ao restaurar prioridade. Confira no Gerenciador de Tarefas.");continue; }
                            changed.Remove(a);
                        }
                    }catch { log("Confira a prioridade de "+a.Display+" no Gerenciador de Tarefas."); }
                }
                if(changedPlan && (all || expired || !OnAC))
                {
                    try
                    {
                        var now=Current();
                        if(now.HasValue && now!=Balanced) { log("Plano alterado fora do programa. Escolha preservada.");changedPlan=false; }
                        else if(now==Balanced && SetPlan(Saver)) { log("Plano Economia restaurado.");changedPlan=false; }
                        else log("Confira o plano de energia. Não foi possível restaurar Economia.");
                    }catch {log("Confira a restauração do plano de energia.");}
                }
            }
        }
    }
}

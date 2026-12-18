using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Diagnostics;
using Microsoft.Win32.SafeHandles;

namespace GMJ.Performance
{
    // Direct children only. Never walk directories or use a path alone to delete.
    internal sealed partial class TempItem
    {
        [StructLayout(LayoutKind.Sequential)]
        struct Info
        {
            public uint Attr, CreatedLow, CreatedHigh, AccessLow, AccessHigh, WriteLow, WriteHigh;
            public uint Volume, SizeHigh, SizeLow, Links, IndexHigh, IndexLow;
        }
        [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)]
        static extern SafeFileHandle CreateFile(string path,uint access,uint share,IntPtr attrs,uint mode,uint flags,IntPtr template);
        [DllImport("kernel32.dll",CharSet=CharSet.Unicode)]
        static extern uint GetFinalPathNameByHandle(SafeFileHandle file,StringBuilder name,uint size,uint flags);
        [DllImport("kernel32.dll")] static extern bool GetFileInformationByHandle(SafeFileHandle file,out Info info);
        [DllImport("kernel32.dll")] static extern bool SetFileInformationByHandle(SafeFileHandle file,int kind,ref int delete,int length);

        readonly string path;
        readonly Info info;
        internal readonly long Size;
        TempItem(string p,Info i)
        { path=p;info=i;Size=Combine(i.SizeHigh,i.SizeLow); }
        static long Combine(uint hi,uint lo) { return ((long)hi<<32)|lo; }
        static readonly FileAttributes Excluded=FileAttributes.ReparsePoint|FileAttributes.Directory|FileAttributes.ReadOnly|
            FileAttributes.Hidden|FileAttributes.System|FileAttributes.Offline|FileAttributes.Encrypted;
        internal static bool Eligible(string name,FileAttributes attr,long size,DateTime stamp,DateTime now)
        {
            return (attr&Excluded)==0 && size>0 && stamp>new DateTime(2000,1,1) && stamp<=now.AddDays(-14) &&
                name.IndexOf(':')<0 && name.Length>4 && String.Equals(Path.GetExtension(name),".tmp",StringComparison.OrdinalIgnoreCase);
        }
        static string Root()
        {
            var local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            var profile=Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            if(String.IsNullOrWhiteSpace(local) || String.IsNullOrWhiteSpace(profile) ||
                !String.Equals(Path.Combine(profile,@"AppData\Local"),local,StringComparison.OrdinalIgnoreCase)) return null;
            var dir=new DirectoryInfo(Path.Combine(local,"Temp"));
            if(!dir.Root.FullName.Equals(Path.GetPathRoot(Environment.SystemDirectory),StringComparison.OrdinalIgnoreCase) ||
                new DriveInfo(dir.Root.FullName).DriveType!=DriveType.Fixed) return null;
            for(var d=dir;d!=null;d=d.Parent) if(!d.Exists || (d.Attributes&FileAttributes.ReparsePoint)!=0) return null;
            return dir.FullName;
        }
        static bool Exact(SafeFileHandle h,string expected,out Info i)
        {
            i=new Info();
            if(h.IsInvalid || !GetFileInformationByHandle(h,out i) || i.Links!=1) return false;
            var b=new StringBuilder(1024);
            uint n=GetFinalPathNameByHandle(h,b,(uint)b.Capacity,0);
            if(n==0 || n>=b.Capacity || !String.Equals(b.ToString(),@"\\?\"+expected,StringComparison.OrdinalIgnoreCase)) return false;
            var date=DateTime.FromFileTimeUtc(Combine(i.WriteHigh,i.WriteLow));
            var created=DateTime.FromFileTimeUtc(Combine(i.CreatedHigh,i.CreatedLow));
            return created<=DateTime.UtcNow.AddDays(-14) && Eligible(Path.GetFileName(expected),(FileAttributes)i.Attr,
                Combine(i.SizeHigh,i.SizeLow),date,DateTime.UtcNow);
        }
        internal static void Check(Study s,CancellationToken cancel)
        {
            try
            {
                string root=Root();if(root==null) { s.TempLimit=true;return; }
                int seen=0;var sw=Stopwatch.StartNew();
                foreach(var file in new DirectoryInfo(root).EnumerateFiles("*.tmp",SearchOption.TopDirectoryOnly))
                {
                    cancel.ThrowIfCancellationRequested();
                    if(++seen>10000 || s.Files.Count>=1500 || sw.Elapsed.TotalSeconds>5) { s.TempLimit=true;break; }
                    try
                    {
                        if(!Eligible(file.Name,file.Attributes,file.Length,file.LastWriteTimeUtc,DateTime.UtcNow)) continue;
                        using(var h=CreateFile(file.FullName,0x80,7,IntPtr.Zero,3,0x00200000,IntPtr.Zero))
                        {
                            Info i;
                            if(Exact(h,file.FullName,out i)) s.Files.Add(new TempItem(file.FullName,i));
                        }
                    }
                    catch(IOException) { s.TempLimit=true; }
                    catch(UnauthorizedAccessException) { s.TempLimit=true; }
                }
            }
            catch(OperationCanceledException) { throw; }
            catch { s.TempLimit=true; }
        }
        bool Remove(string root)
        {
            if(root==null || !String.Equals(Path.GetDirectoryName(path),root,StringComparison.OrdinalIgnoreCase)) return false;
            // OPEN_REPARSE_POINT, exclusive access, identity and last write checked on the very same handle.
            using(var h=CreateFile(path,0x10000|0x80|1,0,IntPtr.Zero,3,0x00200000,IntPtr.Zero))
            {
                Info i;
                if(!Exact(h,path,out i) || i.Volume!=info.Volume || i.IndexHigh!=info.IndexHigh || i.IndexLow!=info.IndexLow ||
                   i.WriteHigh!=info.WriteHigh || i.WriteLow!=info.WriteLow || i.Attr!=info.Attr ||
                   i.CreatedHigh!=info.CreatedHigh || i.CreatedLow!=info.CreatedLow || i.SizeHigh!=info.SizeHigh || i.SizeLow!=info.SizeLow) return false;
                int yes=1;
                return SetFileInformationByHandle(h,4,ref yes,4);
            }
        }
        internal static string Clean(Study s,Study fresh,CancellationToken cancel)
        {
            if(!s.CanClean || fresh.Drive!=s.Drive || !fresh.StorageOK || !Study.LittleSpace(fresh.Free,fresh.Size))
                return "Limpeza dispensada. Espaço suficiente ou estado do disco sem confirmação.";
            string root=Root();int removed=0;long bytes=0;
            foreach(var item in s.Files)
            {
                if(cancel.IsCancellationRequested) break;
                try { if(item.Remove(root)) { removed++;bytes+=item.Size; } } catch { }
            }
            return "Temporários excluídos: "+removed+" ("+Study.SizeText(bytes)+" lógicos). Ignorados: "+(s.Files.Count-removed)+".";
        }
    }
}

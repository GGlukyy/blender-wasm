# Q2: runs desktop Blender WITH a window on a separate, never shown Windows desktop ("blendertest"): it cannot move the user's mouse,
# take the focus or appear on screen. Usage: desk_gui.ps1 -Exe <blender.exe> -Cwd <dir> -Out <file> -Sec <timeout> -ArgLine "<args>"
param([string]$Exe, [string]$Cwd, [string]$Out, [int]$Sec = 200, [int]$Stall = 90, [string]$ArgLine)
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices; using System.Text;
public static class HD {
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] public struct SI { public int cb; public string r1; public string lpDesktop; public string lpTitle; public int x, y, w, h, cx, cy, fill, flags; public short show, r2; public IntPtr r3, hIn, hOut, hErr; }
  [StructLayout(LayoutKind.Sequential)] public struct PI { public IntPtr hProcess, hThread; public int pid, tid; }
  [StructLayout(LayoutKind.Sequential)] public struct SA { public int len; public IntPtr sd; public bool inherit; }
  [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)] public static extern IntPtr CreateDesktopW(string n, IntPtr d, IntPtr m, int f, uint a, IntPtr s);
  [DllImport("user32.dll")] public static extern bool CloseDesktop(IntPtr h);
  [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] public static extern bool CreateProcessW(string app, StringBuilder cmd, IntPtr a, IntPtr b, bool inh, uint fl, IntPtr env, string cwd, ref SI si, out PI pi);
  [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] public static extern IntPtr CreateFileW(string n, uint a, uint s, ref SA sa, uint d, uint f, IntPtr t);
  [DllImport("kernel32.dll")] public static extern uint WaitForSingleObject(IntPtr h, uint ms);
  [DllImport("kernel32.dll")] public static extern bool TerminateProcess(IntPtr h, uint c);
  [DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr h);
  public static string Run(string exe, string args, string cwd, string outf, int sec, int stall) {
    IntPtr d = CreateDesktopW("blendertest", IntPtr.Zero, IntPtr.Zero, 0, 0x10000000, IntPtr.Zero); if (d == IntPtr.Zero) return "ERR desktop " + Marshal.GetLastWin32Error();
    SA sa = new SA(); sa.len = Marshal.SizeOf(sa); sa.inherit = true;
    IntPtr f = CreateFileW(outf, 0x40000000, 3, ref sa, 2, 0x80, IntPtr.Zero);
    SI si = new SI(); si.cb = Marshal.SizeOf(si); si.lpDesktop = "winsta0\\blendertest"; si.flags = 0x100; si.hOut = f; si.hErr = f; PI pi;
    if (!CreateProcessW(null, new StringBuilder("\"" + exe + "\" " + args), IntPtr.Zero, IntPtr.Zero, true, 0x08000000, IntPtr.Zero, cwd, ref si, out pi)) return "ERR process " + Marshal.GetLastWin32Error();
    uint w = 258; long size = -1; int quiet = 0; // a crashed Blender waits in its crash dialog that nobody can see: no output for `stall` s = stop
    for (int i = 0; i < sec && w != 0 && quiet < stall; i++) { w = WaitForSingleObject(pi.hProcess, 1000); long n = new System.IO.FileInfo(outf).Length; if (n == size) quiet++; else { quiet = 0; size = n; } }
    if (w != 0) TerminateProcess(pi.hProcess, 124);
    CloseHandle(f); CloseHandle(pi.hProcess); CloseHandle(pi.hThread); CloseDesktop(d); return w == 0 ? "OK" : "TIMEOUT"; }
}
"@
$r = [HD]::Run($Exe, $ArgLine, $Cwd, $Out, $Sec, $Stall); if ($r -ne 'OK') { Write-Output "DESK_GUI $r" }

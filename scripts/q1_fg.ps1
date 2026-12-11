# Q1 (passive, never changes focus): "<foreground title>|<visible TEST Chrome windows (cmdline has enable-unsafe-webgpu)>|<1 if the foreground window is a test Chrome>"
Add-Type @"
using System; using System.Runtime.InteropServices; using System.Text;
public class Q1W { [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid); }
"@
$h = [Q1W]::GetForegroundWindow(); $s = New-Object System.Text.StringBuilder 256; [void][Q1W]::GetWindowText($h, $s, 256)
$fp = 0; [void][Q1W]::GetWindowThreadProcessId($h, [ref]$fp)
$ids = @(Get-CimInstance Win32_Process -Filter "name='chrome.exe'" | Where-Object { $_.CommandLine -like '*enable-unsafe-webgpu*' } | ForEach-Object { $_.ProcessId })
$n = @(Get-Process chrome -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 -and $ids -contains $_.Id }).Count
"$($s.ToString())|$n|$([int]($ids -contains $fp))"

# Save a picture of ONE program's window (never the whole desktop).
# Usage: powershell -File tools\capture_window.ps1 -ProcessName duckstation-qt-x64-ReleaseLTCG -Out captures\shot.png
# -ProcessId picks one exact process (needed when two DuckStations run at once, e.g. another project's).
param([string]$ProcessName = "duckstation-qt-x64-ReleaseLTCG", [Parameter(Mandatory)][string]$Out, [int]$ProcessId = 0)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class Win {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
  [DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr v);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc f, IntPtr l);
  // The process's largest visible top-level window (its "main" window can be a small pop-up, e.g. a notice).
  public static IntPtr Largest(uint want) {
    IntPtr best = IntPtr.Zero; long area = 0;
    EnumWindows(delegate(IntPtr h, IntPtr l) {
      uint pid; GetWindowThreadProcessId(h, out pid);
      if (pid == want && IsWindowVisible(h)) {
        RECT r; GetWindowRect(h, out r);
        long a = (long)(r.R - r.L) * (r.B - r.T);
        if (a > area) { area = a; best = h; }
      }
      return true;
    }, IntPtr.Zero);
    return best;
  }
}
"@
# Real pixel sizes, not the display-scaled ones (otherwise high-DPI windows come out cut off).
[void][Win]::SetProcessDpiAwarenessContext([IntPtr](-4))   # per-monitor aware v2
if ($ProcessId) { $p = Get-Process -Id $ProcessId -ErrorAction Stop }
else { $p = Get-Process -Name $ProcessName -ErrorAction Stop | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1 }
if (-not $p) { throw "no window for $ProcessName" }
$h = [Win]::Largest([uint32]$p.Id)
if ($h -eq [IntPtr]::Zero) { $h = $p.MainWindowHandle }
$r = New-Object Win+RECT
[void][Win]::GetWindowRect($h, [ref]$r)
$bmp = New-Object System.Drawing.Bitmap ($r.R - $r.L), ($r.B - $r.T)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$dc = $g.GetHdc()
[void][Win]::PrintWindow($h, $dc, 2)   # 2 = include GPU-drawn content
$g.ReleaseHdc($dc)
New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
"saved $Out"

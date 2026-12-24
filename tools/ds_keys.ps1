# Send key presses to DuckStation's window without bringing it to the front
# (posted window messages; the user's own typing is not affected).
#   powershell -File tools\ds_keys.ps1 -Keys Return,K -HoldMs 150
# Keys: names from System.Windows.Forms.Keys (Return, K, W, S, A, D, ...). Bindings: tools/ext/duckstation/settings.ini [Pad1].
# -ProcessId picks one exact process (needed when two DuckStations run at once, e.g. another project's).
param([Parameter(Mandatory)][string[]]$Keys, [int]$HoldMs = 150, [string]$ProcessName = "duckstation-qt-x64-ReleaseLTCG", [int]$ProcessId = 0)
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System; using System.Runtime.InteropServices; using System.Collections.Generic;
public static class KeyPost {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr p, EnumProc f, IntPtr l);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint c, uint t);
  public static List<IntPtr> Children(IntPtr p) {
    var r = new List<IntPtr>(); r.Add(p);
    EnumChildWindows(p, (h, l) => { r.Add(h); return true; }, IntPtr.Zero); return r;
  }
}
"@
if ($ProcessId) { $p = Get-Process -Id $ProcessId -ErrorAction Stop }
else { $p = Get-Process -Name $ProcessName -ErrorAction Stop | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1 }
$targets = [KeyPost]::Children($p.MainWindowHandle)
foreach ($k in $Keys) {
    $vk = [int][System.Windows.Forms.Keys]::$k
    $scan = [KeyPost]::MapVirtualKey($vk, 0)
    $down = [IntPtr](1 -bor ($scan -shl 16))
    $up = [IntPtr]([int64]1 -bor ($scan -shl 16) -bor (3 -shl 30))
    foreach ($h in $targets) { [void][KeyPost]::PostMessage($h, 0x100, [IntPtr]$vk, $down) }
    Start-Sleep -Milliseconds $HoldMs
    foreach ($h in $targets) { [void][KeyPost]::PostMessage($h, 0x101, [IntPtr]$vk, $up) }
    Start-Sleep -Milliseconds 100
}
"sent $($Keys -join ',') to $($targets.Count) windows"

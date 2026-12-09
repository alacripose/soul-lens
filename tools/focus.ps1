param([int]$TargetPid)
Add-Type -TypeDefinition 'using System; using System.Runtime.InteropServices; public class Win { [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n); }'
$p = Get-Process -Id $TargetPid -ErrorAction Stop
$handle = $p.MainWindowHandle
[Win]::ShowWindow($handle, 3) | Out-Null
[Win]::SetForegroundWindow($handle) | Out-Null
Start-Sleep -Milliseconds 800
Write-Output ("focused " + $p.ProcessName + " " + $handle)

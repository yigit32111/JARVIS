using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Web.Script.Serialization;
using System.Windows.Automation;

// Short-lived, read-only helper. No browser debugging port or browser profile access.
internal static class Inspector {
    delegate bool WindowCallback(IntPtr handle, IntPtr arg);
    [DllImport("user32.dll")] static extern bool EnumWindows(WindowCallback callback, IntPtr arg);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr handle);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr handle);
    [DllImport("user32.dll")] static extern int GetWindowTextLengthW(IntPtr handle);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr handle, out int pid);
    [DllImport("user32.dll")] static extern IntPtr GetWindow(IntPtr handle, uint cmd);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    static readonly HashSet<string> Browsers = new HashSet<string>(StringComparer.OrdinalIgnoreCase) {
        "chrome","msedge","firefox","brave","opera","vivaldi","arc","browser"
    };
    static readonly Stopwatch clock = Stopwatch.StartNew();
    static int left = 150;
    static void ReadTabs(AutomationElement parent, List<string> tabs, int depth, ref int nodes) {
        if (depth > 17 || left == 0 || nodes <= 0 || clock.ElapsedMilliseconds > 3500) return;
        var walker = TreeWalker.ControlViewWalker;
        for (var child = walker.GetFirstChild(parent); child != null; child = walker.GetNextSibling(child)) {
            if (--nodes < 0 || left == 0 || clock.ElapsedMilliseconds > 3500) break;
            var type = child.Current.ControlType;
            // Never descend into page content or collect URL bars, history or text fields.
            if (type == ControlType.Document || type == ControlType.Edit ||
                type == ControlType.Menu || type == ControlType.List) continue;
            if (type == ControlType.TabItem) {
                string title = child.Current.Name;
                if (!String.IsNullOrWhiteSpace(title)) {
                    tabs.Add(title.Substring(0,Math.Min(140,title.Length)));
                    left--;
                }
            } else ReadTabs(child,tabs,depth+1,ref nodes);
        }
    }
    [MTAThread]
    static void Main() {
        Console.OutputEncoding = new UTF8Encoding(false);
        var windows = new List<object>();
        var open = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { "JARVIS", "JarvisInspector", "msedgewebview2", "python" };
        var foreground = GetForegroundWindow();
        var handles = new List<IntPtr>();
        EnumWindows(delegate(IntPtr h, IntPtr arg) {
            if (IsWindowVisible(h) && GetWindow(h,4)==IntPtr.Zero && GetWindowTextLengthW(h)>0)
                handles.Add(h);
            return handles.Count < 128;
        }, IntPtr.Zero);
        foreach (var h in handles) {
            try {
                int pid;
                GetWindowThreadProcessId(h, out pid);
                string name;
                using (var p = Process.GetProcessById(pid)) name = p.ProcessName;
                if (name.Equals("JARVIS",StringComparison.OrdinalIgnoreCase)) continue;
                open.Add(name);
                bool browser = Browsers.Contains(name);
                var tabs = new List<string>();
                int nodes = 450;
                bool partial = false;
                if (browser) {
                    try { ReadTabs(AutomationElement.FromHandle(h), tabs, 0, ref nodes); }
                    catch (Exception) { partial = true; }
                    partial |= nodes <= 0 || left == 0 || clock.ElapsedMilliseconds > 3500;
                }
                windows.Add(new {name, minimized=IsIconic(h), focused=h==foreground, browser,tabs,partial});
            } catch (Exception) { /* Window closed or belongs to another security context. */ }
        }
        var background = new SortedSet<string>(StringComparer.OrdinalIgnoreCase);
        int session = Process.GetCurrentProcess().SessionId;
        string system = Environment.GetFolderPath(Environment.SpecialFolder.Windows) + "\\";
        foreach (Process p in Process.GetProcesses()) {
            using (p) {
                try {
                    if (p.SessionId != session || open.Contains(p.ProcessName)) continue;
                    if (!p.MainModule.FileName.StartsWith(system, StringComparison.OrdinalIgnoreCase))
                        background.Add(p.ProcessName);
                } catch (Exception) { /* Ignore inaccessible processes. */ }
            }
        }
        Console.WriteLine(new JavaScriptSerializer().Serialize(new {windows,background}));
    }
}

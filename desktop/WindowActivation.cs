using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

// Use Windows' restore placement, including a maximized window's previous size.
internal static class WindowActivation
{
    const int SW_RESTORE = 9;

    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr window);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr window, int command);
    [DllImport("user32.dll")] static extern bool ShowWindowAsync(IntPtr window, int command);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr window);

    internal static void Restore(Form form)
    {
        if (!form.Visible) form.Show();
        if (IsIconic(form.Handle)) ShowWindow(form.Handle, SW_RESTORE);
        form.Activate();
    }

    // Called from the new shortcut process, which can request foreground focus.
    // Never wait synchronously on the first instance's UI thread.
    internal static bool ActivateExisting(string title)
    {
        using (var self = Process.GetCurrentProcess()) {
            // A second click can arrive before the first form has been shown.
            for (int attempt = 0; attempt < 40; attempt++) {
                IntPtr handle = IntPtr.Zero;
                foreach (var other in Process.GetProcessesByName(self.ProcessName)) {
                    using (other) {
                        if (handle != IntPtr.Zero || other.Id == self.Id) continue;
                        try {
                            if (other.SessionId == self.SessionId && other.MainWindowTitle == title &&
                                String.Equals(other.MainModule.FileName, Application.ExecutablePath,
                                              StringComparison.OrdinalIgnoreCase))
                                handle = other.MainWindowHandle;
                        } catch (InvalidOperationException) { /* Already exited. */ }
                          catch (Win32Exception) { /* Inaccessible process. */ }
                    }
                }
                if (handle != IntPtr.Zero) {
                    if (IsIconic(handle)) {
                        ShowWindowAsync(handle, SW_RESTORE);
                        for (int i = 0; i < 40 && IsIconic(handle); i++) Thread.Sleep(10);
                    }
                    SetForegroundWindow(handle);
                    return !IsIconic(handle);
                }
                Thread.Sleep(50);
            }
        }
        return false;
    }
}

using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

internal sealed class Jarvis : Form
{
    readonly string root = AppDomain.CurrentDomain.BaseDirectory;
    readonly string profile;
    readonly WebView2 view = new WebView2();
    readonly Label message = new Label();
    readonly bool smoke;
    readonly NotifyIcon tray;
    Process service;
    bool closing;
    FormWindowState oldState;
    FormBorderStyle oldStyle;
    const string origin = "https://jarvis.invalid/";
    readonly SemaphoreSlim writes = new SemaphoreSlim(1, 1);

    Jarvis(bool testing)
    {
        smoke = testing;
        profile = smoke ? Path.Combine(Path.GetTempPath(), "JarvisTest-" + Guid.NewGuid().ToString("N"))
                        : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Jarvis", "Profile");
        Directory.CreateDirectory(profile);
        Text = smoke ? "JARVIS test " + Process.GetCurrentProcess().Id : "JARVIS";
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        BackColor = Color.FromArgb(9, 9, 9);
        MinimumSize = new Size(860, 680);
        Size = new Size(1360, 880);
        StartPosition = FormStartPosition.CenterScreen;
        if (smoke) Opacity = 0;
        message.Dock = DockStyle.Fill;
        message.TextAlign = ContentAlignment.MiddleCenter;
        message.ForeColor = Color.FromArgb(255, 213, 0);
        message.Font = new Font("Segoe UI", 16);
        message.Text = "J.A.R.V.I.S    /    Başlatılıyor…";
        view.Dock = DockStyle.Fill;
        view.DefaultBackgroundColor = BackColor;
        Controls.Add(view);
        Controls.Add(message);
        message.BringToFront();
        tray = new NotifyIcon { Icon = Icon, Text = "JARVIS", Visible = !smoke };
        tray.ContextMenuStrip = new ContextMenuStrip();
        tray.ContextMenuStrip.Items.Add("JARVIS'i göster", null, (s,e) => Restore());
        tray.ContextMenuStrip.Items.Add("Çıkış", null, (s,e) => Close());
        tray.MouseClick += (s,e) => { if (e.Button == MouseButtons.Left) Restore(); };
        Shown += async (s,e) => {
            try { await StartAsync(); }
            catch (Exception ex) { Failure(ex.Message); }
        };
    }

    void Restore()
    {
        if (!closing) WindowActivation.Restore(this);
    }

    void Failure(string text)
    {
        if (closing || IsDisposed) return;
        Environment.ExitCode = 1;
        if (smoke) Console.Error.WriteLine(text);
        else MessageBox.Show(this, text, "JARVIS", MessageBoxButtons.OK, MessageBoxIcon.Error);
        Close();
    }

    async Task StartAsync()
    {
        var start = new ProcessStartInfo(Path.Combine(root, "python", "python.exe"), "-I -B -X utf8 host.py") {
            WorkingDirectory = root, UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true
        };
        start.EnvironmentVariables["JARVIS_PROFILE"] = profile;
        start.StandardOutputEncoding = Encoding.UTF8;
        service = new Process { StartInfo = start };
        service.Start();
        service.ErrorDataReceived += (s,e) => { if (smoke && e.Data != null) Console.Error.WriteLine(e.Data); };
        service.BeginErrorReadLine();
        var handshake = service.StandardOutput.ReadLineAsync();
        if (await Task.WhenAny(handshake, Task.Delay(25000)) != handshake)
            throw new Exception("JARVIS servisi zamanında başlayamadı.");
        if ((await handshake) != "JARVIS_READY")
            throw new Exception("JARVIS çekirdeği açılamadı. Uygulamayı ve profil klasörünü kontrol edin.");
        service.Exited += (s,e) => {
            if (!closing && IsHandleCreated) BeginInvoke(new Action(() => Failure("JARVIS servisi kapandı.")));
        };
        service.EnableRaisingEvents = true;
        var env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(profile, "WebView"));
        await view.EnsureCoreWebView2Async(env);
        var core = view.CoreWebView2;
        core.Settings.AreDevToolsEnabled = false;
        core.Settings.AreDefaultContextMenusEnabled = false;
        core.Settings.IsPasswordAutosaveEnabled = false;
        core.Settings.IsGeneralAutofillEnabled = false;
        core.Settings.IsStatusBarEnabled = false;
        core.SetVirtualHostNameToFolderMapping("jarvis.invalid", Path.Combine(root, "ui"),
            CoreWebView2HostResourceAccessKind.Deny);
        core.NavigationStarting += (s,e) => { e.Cancel = e.Uri != origin + "index.html"; };
        core.WebMessageReceived += async (s,e) => {
            if (e.Source != origin + "index.html" || closing) return;
            var line = e.WebMessageAsJson;
            if (line.IndexOfAny(new[]{'\r','\n'}) >= 0 || line.Length > 1500000) return;
            var bytes = Encoding.UTF8.GetBytes(line + "\n");
            if (bytes.Length > 1600000) return;
            await writes.WaitAsync();
            try {
                if (!closing) {
                    var pipe = service.StandardInput.BaseStream;
                    await pipe.WriteAsync(bytes,0,bytes.Length);
                    await pipe.FlushAsync();
                }
            } catch (ObjectDisposedException) { if (!closing) Failure("Bağlantı kapandı.");
            } catch (IOException) { Failure("JARVIS çekirdeğine ulaşılamadı."); }
            finally { writes.Release(); }
        };
        core.NewWindowRequested += (s,e) => { e.Handled = true; };
        core.PermissionRequested += (s,e) => {
            if (!e.Uri.StartsWith(origin, StringComparison.Ordinal) ||
                e.PermissionKind != CoreWebView2PermissionKind.Microphone)
                e.State = CoreWebView2PermissionState.Deny;
        };
        core.ContainsFullScreenElementChanged += (s,e) => {
            if (core.ContainsFullScreenElement) {
                oldStyle = FormBorderStyle; oldState = WindowState;
                FormBorderStyle = FormBorderStyle.None;
                WindowState = FormWindowState.Maximized;
            } else { FormBorderStyle = oldStyle; WindowState = oldState; }
        };
        core.NavigationCompleted += (s,e) => {
            if (!e.IsSuccess) { Failure("Panel yüklenemedi: " + e.WebErrorStatus); return; }
            message.Visible = false;
            view.Focus();
        };
        core.Navigate(origin + "index.html");
        var pump = ReadReplies(core);
        if (smoke) await SmokeTest(core);
        await pump;
    }

    async Task ReadReplies(CoreWebView2 core)
    {
        while (!closing) {
            var line = await service.StandardOutput.ReadLineAsync();
            if (line == null || closing) return;
            if (core.Source == origin + "index.html") core.PostWebMessageAsJson(line);
        }
    }

    async Task TestWindowAsync()
    {
        // Keep the user's normal instance and profile out of this test.
        IntPtr original = Handle;
        foreach (var state in new[] { FormWindowState.Normal, FormWindowState.Maximized }) {
            WindowState = state;
            foreach (bool shortcut in new[] { false, true }) {
                WindowState = FormWindowState.Minimized;
                await Task.Delay(100);
                if (!Visible || !ShowInTaskbar || WindowState != FormWindowState.Minimized)
                    throw new Exception("Minimized window was hidden from the taskbar.");
                if (shortcut) {
                    var start = new ProcessStartInfo(Application.ExecutablePath,
                        "--smoke-test " + Process.GetCurrentProcess().Id) { UseShellExecute = false };
                    using (var app = Process.Start(start)) {
                        if (!await Task.Run(() => app.WaitForExit(6000)) || app.ExitCode != 0)
                            throw new Exception("Shortcut activation failed.");
                    }
                } else Restore();
                await Task.Delay(100);
                if (!Visible || !ShowInTaskbar || WindowState != state || Handle != original)
                    throw new Exception("Restore failed: " + state + ", shortcut=" + shortcut);
            }
        }
    }

    async Task SmokeTest(CoreWebView2 core)
    {
        for (int i = 0; i < 100; i++) {
            await Task.Delay(150);
            var ready = await core.ExecuteScriptAsync("!!(document.querySelector('.connection:not(.offline)') && document.querySelector('canvas.core') && document.querySelector('.compose'))");
            if (ready != "true") continue;
            await TestWindowAsync();
            await core.ExecuteScriptAsync("document.querySelector('.suggestions button').click()");
            for (int j=0; j<50; j++) {
                await Task.Delay(150);
                if (await core.ExecuteScriptAsync("!!document.querySelector('.turn .bubble')?.textContent.includes('CPU') && location.hostname==='jarvis.invalid' && !document.querySelector('link[rel=manifest]')") == "true") {
                    Environment.ExitCode = 0;
                    Close();
                    return;
                }
            }
            break;
        }
        Failure("WebView2 test failed " + await core.ExecuteScriptAsync(
            "JSON.stringify([location.hostname,document.readyState,!!window.chrome?.webview,document.querySelector('.connection')?.className,document.querySelectorAll('.turn').length])"));
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        closing = true;
        tray.Visible = false;
        tray.Dispose();
        view.Dispose();
        if (service != null) {
            try {
                if (!service.HasExited) {
                    service.StandardInput.Close();
                    if (!service.WaitForExit(6500)) service.Kill();
                }
            } catch (InvalidOperationException) {}
            service.Dispose();
        }
        base.OnFormClosing(e);
    }

    [STAThread]
    static void Main(string[] args)
    {
        bool testing = Array.IndexOf(args, "--smoke-test") >= 0;
        string instance = @"Local\JARVIS.Desktop.v1";
        int testId = 0;
        if (testing) {
            Environment.ExitCode = 1;
            testId = Process.GetCurrentProcess().Id;
            if (args.Length > 1 && !Int32.TryParse(args[1], out testId)) return;
            instance = @"Local\JARVIS.Desktop.Test." + testId;
        }
        bool created;
        using (var mutex = new Mutex(true, instance, out created)) {
            if (!created) {
                bool restored = WindowActivation.ActivateExisting(testing ? "JARVIS test " + testId : "JARVIS");
                if (testing) Environment.ExitCode = restored ? 0 : 1;
                else if (!restored)
                    MessageBox.Show("Pencere henüz hazır değil. Görev çubuğundaki veya bildirim alanındaki JARVIS simgesine tıklayın.", "JARVIS");
                return;
            }
            if (testing && args.Length > 1) return;
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new Jarvis(testing));
        }
    }
}

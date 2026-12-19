# Windows masaüstü uygulaması

[JARVIS 0.2.0 kurulum dosyası](https://github.com/yigit32111/JARVIS/releases/tag/v0.2.0) Windows 10/11 x64 içindir. Python 3.12 ve derlenmiş web arayüzü pakete dahildir. Modern Windows üzerinde .NET Framework 4.8 ve [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) gerekir. Başka bir tarayıcı sekmesi açılmaz.

## Kurulum ve kullanım

1. JARVIS-Setup-0.2.0-x64.exe dosyasını çalıştır. Kullanıcı hesabına kurulur. Varsayılan dizin %LOCALAPPDATA%\Programs\JARVIS. Kod imzası yoktur. GitHub sürümündeki SHA-256 dosyasıyla indirdiğin paketi karşılaştırabilirsin.
2. Başlat menüsünden JARVIS’i aç. Masaüstü kısayolu kurulumda isteğe bağlıdır. Küçültünce bildirim alanındaki simgeye çift tıklayarak geri getir. Pencereyi kapatınca veya tepsi menüsünden Çıkış’ı seçince görev sunucusu durur.
3. Ayarlar → Ses kaynağı bölümünde **Cihaz sesi** ile **Sesi dene** düğmesini kullan. Bu seçim ücretli çağrı yapmaz. Türkçe ses yoksa Windows dil ve konuşma seçeneklerinden Türkçe ses yükle. İngilizce için uygun İngilizce ses gerekir.
4. Masaüstü profili web sürümünden ayrıdır. Bulut sohbeti, Whisper ve OpenRouter seslendirmesi için anahtarını Ayarlar’dan kaydet. Ardından OpenRouter sesini seç ve onayla. Seçim hem manuel hem otomatik okumada geçerlidir. Ses denemek için kaydedilmiş bir anahtar gerekir. Bulut çağrıları onaya tabidir.
5. Uygulamalar → Yüklü uygulamalar menüsünden kaldırabilirsin. Kaldırma kişisel verileri silmez. Veriler %LOCALAPPDATA%\Jarvis\Profile içinde kalır. Uygulama kapalıyken profilin tamamını yedekle. DPAPI koruması Windows hesabına bağlıdır.

## Çalışma biçimi

WinForms kabuğu WebView2 ile aynı React ekranını kullanır. Özel FastAPI hizmeti yalnızca 127.0.0.1:18765 adresinde dinler. Başlatıcı, alt süreçten aldığı her açılışta yenilenen oturum sırrını özel WebView2 profilinde HttpOnly çereze yazar. HTTP ve WebSocket bağlantıları bu çerez olmadan reddedilir. İzin verilen yerel adresin dışına üst pencere yönlendirmeleri engellenir. Standart web uygulaması 8765 portunda bağımsız kalır.

## Kaynaktan paketleme

Gereken araçlar PowerShell 7, Node 22.12+, uv, .NET Framework derleyicisi ve internet bağlantısıdır. Betik NuGet paketlerini SHA-256 ile denetler, temiz bir geçici dizin oluşturur, bağımlılıkları kurar ve Inno Setup ile paketler.

~~~powershell
.\desktop\Build.ps1
Get-FileHash .\artifacts\JARVIS-Setup-0.2.0-x64.exe -Algorithm SHA256
~~~

Paket yalnızca seçilmiş program dosyalarından oluşur. Yerel .env, kullanıcı verileri, ses örnekleri, anahtar, Git ve test profilleri paketlenmez. Kurulu JARVIS.exe --smoke-test, ayrı bir geçici profilde ekranı açıp bir sistem komutu çalıştırır ve çıkış kodu verir. Kullanıcı hesabına veya ücretli bir sağlayıcıya bağlanmaz.

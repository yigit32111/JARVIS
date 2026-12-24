# Windows masaüstü uygulaması

[JARVIS 0.5.2 kurulum dosyası](https://github.com/yigit32111/JARVIS/releases/tag/v0.5.2) Windows 10/11 x64 içindir. Python 3.12 ve derlenmiş masaüstü arayüzü pakete dahildir. Modern Windows üzerinde .NET Framework 4.8 ve [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) gerekir. Başka bir tarayıcı sekmesi açılmaz.

## Kurulum ve kullanım

1. JARVIS-Setup-0.5.2-x64.exe dosyasını çalıştır. Kullanıcı hesabına kurulur. Varsayılan dizin %LOCALAPPDATA%\Programs\JARVIS. Kod imzası yoktur. GitHub sürümündeki SHA-256 dosyasıyla indirdiğin paketi karşılaştırabilirsin.
2. Başlat menüsünden JARVIS’i aç. Masaüstü kısayolu kurulumda isteğe bağlıdır. Küçültünce JARVIS görev çubuğunda kalır. Görev çubuğundan, Alt+Tab ile, bildirim simgesine tek tıklayarak veya kısayolu tekrar açarak aynı pencereye dön. Büyütülmüş pencere büyütülmüş olarak geri gelir. Pencereyi kapatınca veya tepsi menüsünden Çıkış’ı seçince görev işçisi durur.
3. Ayarlar → Ses kaynağı bölümünde **Cihaz sesi** ile **Sesi dene** düğmesini kullan. Bu seçim ücretli çağrı yapmaz. Türkçe ses yoksa Windows dil ve konuşma seçeneklerinden Türkçe ses yükle. İngilizce için uygun İngilizce ses gerekir.
4. Uygulama kendi Windows profilini kullanır. Bulut sohbeti, konuşma tanıma ve OpenRouter seslendirmesi için anahtarını Ayarlar’dan kaydet. İstersen OpenRouter sesini seçip kaydet. Seçim hem manuel hem otomatik okumada geçerlidir. Bulut sesini denemek için kaydedilmiş bir anahtar gerekir. Sesli sohbeti açtığında mikrofonu ilk kez kullanıyorsan Windows izin isteyebilir. Konuşma ve seslendirme çağrıları ek onay olmadan ücretli çağrı sınırını kullanır.
5. Uygulamalar → Yüklü uygulamalar menüsünden kaldırabilirsin. Kaldırma kişisel verileri silmez. Veriler %LOCALAPPDATA%\Jarvis\Profile içinde kalır. Uygulama kapalıyken profilin tamamını yedekle. DPAPI koruması Windows hesabına bağlıdır.

## OpenRouter bağlantısı

Ayarlar’da **Kayıtlı anahtarı doğrula** düğmesine bas. Bu denetim sohbet ve ses ile aynı güvenli bağlantıyı kullanır. Anahtarı kontrol ederken sohbet mesajı gönderilmez. Sertifika uyarısı alırsan Windows tarih ve saatini, internet erişimini ve Windows güncellemelerini kontrol et. Eski hata mesajları geçmişte kalır.

## Güncelleme

Bildirim alanındaki JARVIS simgesinden Çıkış’ı seçip yeni Setup’ı aynı dizine kur. Aynı uygulama kimliği ve profil dizini kullanılır. Veritabanı, kayıtlı anahtar ve masaüstü hafızası profil dizininde kalır. Ses tercihlerini yeni arayüzde yeniden seçmen gerekebilir. Eski tarayıcı profilinden otomatik veri kopyalanmaz.

## Kaynaktan paketleme

Gereken araçlar PowerShell 7, Node 22.12+, uv, .NET Framework derleyicisi ve internet bağlantısıdır. Betik NuGet paketlerini SHA-256 ile denetler, temiz bir geçici dizin oluşturur, bağımlılıkları kurar ve Inno Setup ile paketler.

~~~powershell
.\desktop\Build.ps1
Get-FileHash .\artifacts\JARVIS-Setup-0.5.2-x64.exe -Algorithm SHA256
~~~

Paket yalnızca seçilmiş program dosyalarından oluşur. Yerel .env, kullanıcı verileri, ses örnekleri, anahtar, Git ve test profilleri paketlenmez. Kurulu JARVIS.exe --smoke-test, ayrı bir geçici profilde paneli açar. Normal ve büyütülmüş pencereyi küçültüp bildirim simgesinin kullandığı işlevle ve ikinci bir işlem başlatarak geri yükler. Ardından bir sistem komutu çalıştırıp çıkış kodu verir. Kullanıcı hesabına veya ücretli bir sağlayıcıya bağlanmaz.

# JARVIS · Windows

[Windows x64 Setup indir](https://github.com/yigit32111/JARVIS/releases/download/v0.4.0/JARVIS-Setup-0.4.0-x64.exe) · [Kurulum ve güncelleme](docs/MASAUSTU.md) · [Sürüm notları](docs/DURUM.md)

JARVIS Türkçe ve İngilizce çalışan bir Windows masaüstü asistanıdır. Görev planlar, sistem ölçümlerini gösterir, hafızayı yönetir ve izinli araçları çalıştırır. Arayüz ve Python çekirdeği kurulum paketine dahildir. Uygulama kendi penceresinde açılır ve ağ portu dinlemez.

## İlk açılış

1. Setup dosyasını çalıştır. Başlat menüsünden **JARVIS**’i aç.
2. **Ayarlar → Ses kaynağı → Cihaz sesi → Sesi dene** ile Türkçe okumayı kontrol et.
3. Bulut sohbeti, Whisper veya OpenRouter seslendirmesi için [OpenRouter anahtarını](https://openrouter.ai/settings/keys) Ayarlar’dan kaydet. Anahtarı sohbete yazma.

[Araç ayarları](docs/KURULUM.md) · [Mimari ve güvenlik](docs/MIMARI.md)

## İlk denemeler

| İstek | Davranış |
| --- | --- |
| Sistem durumunu göster | Gerçek CPU, RAM, disk, pil ve varsa NVIDIA GPU verisini alır. |
| Ayarları aç | Windows Ayarları’nı açar. Ses, ekran, Bluetooth ve Wi-Fi sayfalarını da isteyebilirsin. |
| Çöp kutusunu temizle | Tüm sürücülerdeki Geri Dönüşüm Kutusu’nu kalıcı olarak boşaltmadan önce tek seferlik onay ister. |
| Müzik aç | Spotify’daki etkin oturumu devam ettirmeyi dener. Kullanılamazsa [YouTube lo-fi yayınını](https://www.youtube.com/watch?v=jfKfPfyJRdk) açar. |
| Spotify’dan müzik aç | Spotify’ı açmayı ve son parçayı oynatmayı dener. Oturum açıp bir parça seçmen gerekebilir. |
| YouTube’dan müzik aç | Lo-fi yayınını tarayıcıda açar. Tarayıcı otomatik oynatmayı engellerse Oynat’a bas. |
| Bunu hatırla: Toplantılarım salı günü | Şifreli not ekler. Hafıza panelinden düzenlenebilir. |
| Ne hatırlıyorsun? | Kayıtları listeler. |
| /sor Bir yıldız nasıl oluşur? | Aracı devreye sokmadan OpenRouter ile yanıtlar. |
| /haber | İki teknoloji RSS kaynağından erişilebilen ilkini kullanır. |
| /github fastapi/fastapi | Son beş açık depo commitini getirir. |
| İndirilenleri aç | Windows’un İndirilenler klasörünü açar. |
| Masaüstündeki Tasarımlar klasörünü aç | Adı belirtilen dizini bulup Dosya Gezgini’nde açar. |
| /klasör D:\Projeler\Yeni Klasör | Açıkça belirttiğin yerel dizini açar. |
| /aç not defteri | Windows Not Defteri’ni başlatır. |
| /web youtube uzay | Onay sonrası arama sayfası açar. |
| /kod selam.py \| Türkçe selamla | Kod önerir. Kaydetmeden önce içeriği onaya sunar. |
| /python print(sum(range(10))) | Onayla birlikte ayrı, ağsız Docker konteynerinde çalıştırır. |
| /terminal git status | Sabit komut listesiyle durum sorgular. |
| /ara not | Çalışma alanında dosya adı arar. |
| /oku not.txt | Metin dosyasını okur. |
| /hatırlat Sunumu kontrol et | Planla düğmesinden seçili saatte görev çıktısı oluşturur. |

Shift+Enter ile alt satıra geç. Aşağıdaki örnek iki aracı sırasıyla çalıştırıp tek rapor üretir. Planla menüsünde günlük tekrar seçilebilir.

```text
/sistem
/github fastapi/fastapi
/rapor
```

## Sesli sohbet

**Sesli sohbet** düğmesine bas. Windows mikrofon izni isterse ilk kullanımda izin ver. Konuşman durduktan yaklaşık 0,9 saniye sonra kayıt Whisper’a gider. JARVIS yanıtı seçilen sesle okur, ardından tekrar dinler. Görüşme sırasında her tur için ayrıca tıklaman gerekmez. JARVIS konuşurken araya girmek için ortadaki mikrofona bas.

- Görüşmeyi **F4**, **Görüşmeyi bitir** düğmesi veya dinleme sırasında “Görüşmeyi bitir” diyerek sonlandır. Sözlü bitiş komutu da Whisper ile çözümlenir. F4 kaydı göndermeden keser. Önceden gönderilen çağrıları geri almaz.
- Yaklaşık 29 saniye boyunca konuşma algılanmazsa sesli sohbet sonlanır. Pencere gizlendiğinde, bir panel açıldığında veya riskli bir adım onaya gittiğinde de görüşme durur.
- Tek komut için mikrofon düğmesine veya F4’e bas. Düğmeye tekrar basarsan kayıt gönderilir. Otomatik okumayı hoparlör simgesinden açabilirsin. Sesli sohbet bu ayardan bağımsız olarak yanıtları okur.
- Desteklenen WebView2 sürümlerinde dalga simgesi “Hey Jarvis” modunu açar. Bu mod ayrı bir konuşma tanıma servisi kullanabilir.
- Normal sohbet, ses tanıma ve seslendirme için JARVIS onay penceresi açmaz. OpenRouter üzerinden yapılan bu işlemler ücretli olabilir. Windows cihaz sesi ücretsizdir. Bulut sesi yanıtın ilk 1200 karakterini OpenRouter’a gönderir.

## Gizlilik ve sınırlar

Serbest metin OpenRouter’a gider. Sesli sohbet aynı görüşmenin son üç uygun konuşma turunu bağlam olarak kullanır. Daha eski oturumların ve tercihlerin paylaşımı varsayılan olarak kapalıdır. Klasör adını yerel olarak çözemezse JARVIS isteğini modele yorumlatabilir. Açık yollarda `/klasör` yerel çalışır. Dosya ve e-posta içerikleri modele otomatik beslenmez. Hassas metni bulut sesine okutma. **Acil durdur** kuyruğu kilitler. Kilit açıldıktan sonra duraklayan işleri tek tek sürdür.

Varsayılan model [openrouter/free](https://openrouter.ai/docs/guides/routing/routers/free-router). Varsayılan günlük ücretli çağrı sınırı 10’dur. Ayarlar’dan değiştirebilirsin. Anlamsal arama, ücretli zamanlanmış işler, dosyaya yazma ve Geri Dönüşüm Kutusu’nu boşaltma gibi işlemler onay ister. Bu sayı parasal üst sınır sağlamaz. [OpenRouter anahtarında bir harcama limiti ayarla](https://openrouter.ai/docs/api/reference/limits).

# JARVIS · Windows

[Windows x64 Setup indir](https://github.com/yigit32111/JARVIS/releases/download/v0.3.0/JARVIS-Setup-0.3.0-x64.exe) · [Kurulum ve güncelleme](docs/MASAUSTU.md) · [Sürüm notları](docs/DURUM.md)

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
| /aç not defteri | Windows uygulaması için onay ister. |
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

## Konuşma

- Mikrofon düğmesi kayıt izni ve ücret onayı ister. Tekrar basınca veya yaklaşık 29 saniye sonra kayıt Whisper’a gönderilir. Sonuç doğrudan komut olarak işlenir.
- **Seslendir** ve otomatik okuma aynı kaynağı kullanır. Cihaz sesi ücretsizdir. OpenRouter seçersen yanıtın ilk 1200 karakteri onayla buluta gönderilir. Ayarlardan dili, sesi ve otomatik okumayı değiştirebilirsin. Otomatik okuma başlangıçta kapalıdır.
- F4 boşta kaydı başlatır. Kayıt sırasında gönderimden vazgeçer, konuşurken sesi keser. Durdurulan bir dış isteğin ücreti geri alınamaz.
- WebView2 konuşma tanımayı desteklediğinde dalga düğmesi “Hey Jarvis” modunu açar. Bu mod sesi tanıma sağlayıcısına gönderebilir. Oturum biterse yeniden açmak gerekir.

## Gizlilik ve sınırlar

Serbest metin buluta gider. Sohbet geçmişi ve tercihler varsayılan olarak modele gönderilmez. Dosya ve e-posta içerikleri modele otomatik beslenmez. Hassas metni bulut sesine okutma. **Acil durdur** kuyruğu kilitler. Kilit açıldıktan sonra duraklayan işleri tek tek sürdür.

Varsayılan model [openrouter/free](https://openrouter.ai/docs/guides/routing/routers/free-router). Bulut sesi, vektör ve ücretli metin istekleri için onay ve günde toplam 10 deneme sınırı vardır. Bu sayı parasal üst sınır sağlamaz. [OpenRouter anahtarında bir harcama limiti ayarla](https://openrouter.ai/docs/api/reference/limits).

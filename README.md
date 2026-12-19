# JARVIS

OpenRouter ile çalışan, Türkçe ve İngilizce kişisel asistan. Python 3.12 ve FastAPI görevleri yürütür. React ve TypeScript arayüzü sonuçları ve sistem ölçümlerini WebSocket üzerinden izler. V3 örneğinden küreyi, sağ sohbeti, Türkçe komut kalıplarını ve F4 kısayolunu aldık. Uygulama kendi kodunu kullanır. Ollama gerekmez.

## Windows uygulaması

[Setup indir](https://github.com/yigit32111/JARVIS/releases/download/v0.2.0/JARVIS-Setup-0.2.0-x64.exe) · [Masaüstü kılavuzu](docs/MASAUSTU.md)

Ayrı pencere, bildirim alanı ve bağımsız profil kullanır. Windows x64 paketi Python ve arayüzü içerir. İlk açılışta **Ayarlar → Ses kaynağı → Cihaz sesi → Sesi dene** ile anahtarsız Türkçe okumayı kontrol edebilirsin.

## Web sürümünü başlatma

Windows’ta **Baslat.cmd** dosyasına çift tıkla. İlk kurulum Python 3.12 ve Node.js 22.12+ gerektirir. [Kontrol merkezinde](http://127.0.0.1:8765/) **Anahtar ekle** düğmesine bas. [OpenRouter anahtarını](https://openrouter.ai/settings/keys) gir ve kaydet. Ayarlar’ı yeniden açarak **Kayıtlı anahtarı doğrula** düğmesini kullanabilirsin. Anahtarını sohbete yazma.

[Windows ve Docker kurulumu](docs/KURULUM.md) · [Mimari ve güvenlik](docs/MIMARI.md) · [Doğrulama ve eksikler](docs/DURUM.md)

## İlk denemeler

| İstek | Davranış |
| --- | --- |
| Sistem durumunu göster | Gerçek CPU, RAM, disk, pil ve varsa NVIDIA GPU verisini alır. |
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
- Destekleyen tarayıcılarda dalga düğmesi “Hey Jarvis” modunu açar. Bu mod tarayıcının konuşma servisini kullanır. Tarayıcı sesi kendi sağlayıcısına gönderebilir. Oturum biterse yeniden açmak gerekir.

## Gizlilik ve sınırlar

Serbest metin buluta gider. Sohbet geçmişi ve tercihler varsayılan olarak modele gönderilmez. Dosya ve e-posta içerikleri modele otomatik beslenmez. Hassas metni bulut sesine okutma. **Acil durdur** kuyruğu kilitler. Kilit açıldıktan sonra duraklayan işleri tek tek sürdür.

Varsayılan model [openrouter/free](https://openrouter.ai/docs/guides/routing/routers/free-router). Bulut sesi, vektör ve ücretli metin istekleri için onay ve günde toplam 10 deneme sınırı vardır. Bu sayı parasal üst sınır sağlamaz. [OpenRouter anahtarında bir harcama limiti ayarla](https://openrouter.ai/docs/api/reference/limits).

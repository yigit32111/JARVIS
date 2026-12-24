# Masaüstü araç ayarları

[Setup ve güncelleme](MASAUSTU.md) için masaüstü kılavuzunu kullan.

Docker yalnızca onaylı /python komutları için isteğe bağlıdır. Docker Desktop’ı Linux konteyner modunda aç ve bir kez `docker pull python:3.12-slim` komutuyla imajı indir. Standart JARVIS kurulumu Docker gerektirmez.

## Yapılandırma

Ayar ekranında girilen anahtar masaüstü profilinde şifrelenir. Alternatif olarak uygulamayı başlatmadan önce OPENROUTER_API_KEY ortam değişkenini ayarla. Ortam değişkeni kayıtlı anahtarın önüne geçer. İsteğe bağlı değişkenleri Windows kullanıcı ortamında ayarlayıp JARVIS’i kapatıp yeniden aç. .env.example geliştiriciler için örnektir. Anahtar veya posta parolasını paylaşılan dosyalara yazma.

| Değişken | Kullanım |
| --- | --- |
| JARVIS_ROUTER_MODEL | İlk sohbet modeli. Arayüzde kaydedilen model önceliklidir. |
| JARVIS_CODE_MODEL | /kod için alternatif model. |
| JARVIS_TTS_MODEL, JARVIS_STT_MODEL | OpenRouter ses modelleri. Ses listesi Gemini seslerine göre düzenlenmiştir. |
| JARVIS_PAID_CALLS | Yerel takvim gününde izin verilen ücretli çağrı sayısı. Tanımlarsan uygulamadaki sınır alanı kilitlenir. Sıfır tüm ücretli çağrıları engeller. |
| JARVIS_TOOLS | Virgülle ayrılan izin listesi. İsteğe bağlı araç adlarını mevcut listenin sonuna ekle. Yeniden başlat. |
| JARVIS_VAULT_KEY | İlk başlatmadan önce sağlanabilen Fernet anahtarı. Sonradan değiştirmek eski veriyi erişilemez yapar. |

Windows komutlarının izinleri `settings`, `music`, `folder` ve `recycle` adlarıyla ayrı ayrı yönetilir. Dördü de varsayılan listede açıktır. Eski bir JARVIS_TOOLS listen varsa kullanmak istediklerini ekle. Bu komutları yazıyla vermek için API anahtarı gerekmez. Sesli girişte Whisper için anahtar gerekir. Bir görüşme turunda Whisper, ücretli sohbet modeli ve bulut sesi ayrı ayrı sayılır. Cihaz sesi ile ücretsiz model kullanırsan her turda yalnızca Whisper için ücretli çağrı yapılır.

Aşağıdaki isteğe bağlı araçlar varsayılan olarak kapalıdır.

- vision ile /ekran Bu pencereyi özetle komutu, onay sonrası ana ekranın tek karesini JARVIS_VISION_MODEL modeline gönderir.
- mail ile /posta komutu okunmamış en fazla sekiz ileti konusunu listeler. JARVIS_IMAP_HOST, JARVIS_IMAP_USER, JARVIS_IMAP_PASSWORD gerekir. Planlanırsa her çalıştırmada onay bekler.
- mcp için JARVIS_MCP_URL örneği http://127.0.0.1:9000/mcp ve JARVIS_MCP_TOOLS örneği lookup. Kullanım /mcp lookup {"query":"örnek"}. Yalnızca güvendiğin sunuculara izin ver. Araç sunucusu kendi yetkileriyle çalışır.

## Sorun giderme

Anahtar kaydından sonra doğrulama düğmesi bakiye limitini sorgular. Model yapılandırılmış yanıt üretemezse /sor ile doğrudan sohbeti dene. HTTP 401 anahtarı, 402 bakiyeyi, 429 hız sınırını kontrol etmen gerektiğini gösterir. Ses tanıma için mikrofon iznini ve seçili dili kontrol et.

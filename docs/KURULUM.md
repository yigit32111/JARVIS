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

Windows izinlerini `settings`, `music`, `folder`, `recycle`, `overview` ve `vision` ile ayrı ayrı yönetebilirsin. Özel bir JARVIS_TOOLS listesi kullanıyorsan pencere ve sekmeler için overview, ekran analizi için vision ekle. Görüntü analizi, mikrofon ve bulut seslendirmesi OpenRouter anahtarı gerektirir. Ses tanıma, ücretli model ve bulut sesi ayrı ayrı sayılır.

- JARVIS_STT_MODEL, Varsayılan seçiliyken kullanılan konuşma tanıma modelidir. Başlangıç değeri openai/gpt-4o-transcribe.
- JARVIS_VISION_MODEL, ekran analizi için kullanılan görüntü destekli modeldir. Başlangıç değeri openrouter/free. Model uygun değilse görüntü girişini destekleyen bir model seç.

Aşağıdaki isteğe bağlı araçlar varsayılan olarak kapalıdır.

- mail ile /posta komutu okunmamış en fazla sekiz ileti konusunu listeler. JARVIS_IMAP_HOST, JARVIS_IMAP_USER, JARVIS_IMAP_PASSWORD gerekir. Planlanırsa her çalıştırmada onay bekler.
- mcp için JARVIS_MCP_URL örneği http://127.0.0.1:9000/mcp ve JARVIS_MCP_TOOLS örneği lookup. Kullanım /mcp lookup {"query":"örnek"}. Yalnızca güvendiğin sunuculara izin ver. Araç sunucusu kendi yetkileriyle çalışır.

## Sorun giderme

Anahtar kaydından sonra doğrulama düğmesi bakiye limitini sorgular. Model yapılandırılmış yanıt üretemezse /sor ile doğrudan sohbeti dene. HTTP 401 anahtarı, 402 bakiyeyi, 429 hız sınırını kontrol etmen gerektiğini gösterir. Ses tanıma için mikrofon iznini ve seçili dili kontrol et.

# Mimari ve güvenlik

Tek kullanıcılı uygulamada bir Uvicorn işlemi ve tek kuyruk tüketicisi çalışır. Aynı SQLite dosyasını birden fazla worker ile açma.

1. React aynı kaynaktan API çağrısı yapar. WebSocket değişiklik olduğunda görev ve telemetri anlık görüntüsünü taşır. Yeniden bağlanma tarayıcıdadır.
2. FastAPI istek boyutlarını ve gövdelerini doğrular. Host, Origin ve özel istek başlığı tarayıcıdan gelen farklı kaynakları sınırlar. Kimlik doğrulama yerine geçmez. Aynı bilgisayardaki diğer uygulamalar API’ye ulaşabilir.
3. planner.py önce /komut ve kısa niyet kalıplarını çözer. Serbest metin OpenRouter’a gider. Yapılandırılmış yanıttaki en fazla dört araç Pydantic izin listesiyle doğrulanır. Model kabuk, dosya yazma, e-posta, ekran, MCP veya Python adımı üretemez. Araç sonuçları yeni talimat olarak yorumlanmaz.
4. engine.py her adımı yetki kontrolünden geçirir. Onay yalnızca sıradaki adımla eşleşir. /kod çıktısı yazılacak dosyanın önizlemesine dönüşür. Ağ kesintisinde uygun adım bir kez tekrarlanır. Ücretli veya etkisi belirsiz adım yeniden oynatılmaz.
5. SQLite WAL kipindedir. Durum, sıra zamanı ve içeriksiz denetim olayları açık, görev gövdesi, hafıza, vektör ve anahtarlar Fernet ile şifrelidir. Windows’ta kasa anahtarını [DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) korur. Linux’ta ayrı anahtar verilmezse anahtar aynı volume içinde yer alır. Tüm volume erişimi olan biri içeriği çözebilir. Çalışma dosyaları düz metindir.
6. Kuyrukta queued, running, approval, paused, done, failed ve cancelled durumları bulunur. Bir sonraki tekrar başarılı görevle aynı işlemde kaydedilir. Duraklatma ve iptal desteklenir. Dış etkisi başlamış işlemi durdurmak geri alma sağlamaz.
7. Kısa hafıza yalnızca açılırsa son üç uygun sohbeti ve dört tercihi paylaşır. Not araması yerel sözcük eşleştirmesidir. Anlamsal arama ayrı onayla OpenRouter embeddings çağrısı yapar, en yeni 32 kayıt için vektörleri saklar ve kosinüs benzerliği kullanır. Hafızadan silme sohbet kopyalarını temizlemez. Geçmiş ayrıca silinebilir.

## Araç sınırları

- Dosya alanı runtime/workspace dizinindeki izinli metin uzantılarıyla sınırlıdır. Alt klasör, bağlantı ve üst dizin geçişleri reddedilir. Yazma geçici dosyayı değiştirip okuyarak kontrol eder.
- Terminal yalnızca python --version, git --version ve git status komutlarını sabit argümanlarla kullanır. Masaüstünde Not Defteri, Paint ve Hesap Makinesi açılabilir. Tarayıcıda Google, GitHub, YouTube ve Spotify arama adresleri sabittir.
- Python çalıştırıcı her istekte yeni bir Docker konteyneri kullanır. Root yetkisi, harici ağ ve ana sistem birimleri yoktur. Bellek 128 MB, CPU yarım çekirdek, süreç sayısı 24 ve içerideki süre altı saniye ile sınırlıdır.
- Haber araçları Ars Technica ve TechCrunch RSS akışlarını, GitHub aracı yalnızca açık depoları okur. MCP yerel Streamable HTTP ve 2025-06-18 protokolünü kullanır. İzinli sunucunun uyguladığı dış işlemleri JARVIS kendi içinde sınırlandıramaz.
- Gizli bilgi filtresi yaygın anahtar biçimlerini yakalar. Her kişisel bilgiyi algılamaz. Haricî verilerin güvenilirliğini doğrulama ve içerik denetimi sınırlıdır. Plan doğrulaması, modelin verdiği yanıtın doğruluğunu garanti etmez.

## Sağlayıcı

OpenRouter [yapılandırılmış yanıt](https://openrouter.ai/docs/guides/features/structured-outputs), [ses API’leri](https://openrouter.ai/blog/announcements/announcing-audio-apis/) ve [Whisper](https://openrouter.ai/blog/tutorials/transcription-on-openrouter/) arayüzlerini kullanır. Kaydedilen ses 16 kHz tek kanallı WAV, Gemini TTS yanıtı PCM olarak istenir ve WAV kapsayıcısına yazılır. MP3 döndüren modeller de desteklenir. Cihaz sesi Windows’un yüklü seslerini kullanır. Tarayıcıdaki yedek yol yalnızca yerel sesleri seçer. Ses dosyaları kalıcı olarak saklanmaz. Transkript gönderilen görev metni olarak saklanır. Başarısız ücretli çağrılar da güvenli tarafta kalmak için günlük sayacı tüketir.

Windows uygulamasının [özel oturumu ve dağıtım işlemi](MASAUSTU.md) web sunucusundan ayrıdır.

## Kaynak düzeni

- jarvis/api.py, config.py, __main__.py uygulamayı başlatır ve HTTP sınırını tanımlar.
- engine.py, planner.py, tools.py yürütmeyi ve izinleri yönetir.
- models.py, connectors.py, desktop.py sağlayıcıları ve araçları içerir.
- store.py, vault.py, memory.py veriyi korur. metrics.py ölçüm yapar.
- frontend/src altında Core ve Telemetry görselleştirmeyi, Panels ve main kontrolleri, voice ve sound ses işlemlerini, data HTTP ve WebSocket’i yönetir.
- Yeni bir araç için önce izin ve onay kararını belirle. Uygulamasını tools.py üzerinden bağla, planner.py içinde açık komut ekle, olumsuz ve olumlu senaryoları test et.

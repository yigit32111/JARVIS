# Mimari ve güvenlik

JARVIS.exe bir WinForms penceresi, WebView2 arayüzü ve bir Python alt süreci kullanır. Her Windows oturumunda yalnızca bir normal uygulama örneği başlar.

1. WebView2 paket içindeki ui dizinini sanal jarvis.invalid adına eşler. Bu ad dışarıdan erişilemez. Masaüstü kabuğu yalnızca kendi index.html belgesinden gelen mesajları kabul eder.
2. JSON mesajları işletim sisteminin alt süreç giriş ve çıkış akışlarıyla taşınır. Python, FastAPI rotalarını httpx ASGITransport ile bellekte çağırır. HTTP sunucusu başlatılmaz. Yanıt kimliği her mesajı kendi isteğiyle eşleştirir. Görev veya ölçüm değiştiğinde arayüz güncellenir. Ses verileri bu kanalda Base64 biçiminde taşınır.
3. planner.py önce /komut ve kısa niyet kalıplarını çözer. Serbest metin OpenRouter’a gider. Yapılandırılmış yanıttaki en fazla dört araç Pydantic izin listesiyle doğrulanır. Model kabuk, dosya yazma, e-posta, MCP veya Python adımı üretemez. Ekran analizi önerebilir. Kare yakalama ve gönderme kararları kullanıcıya aittir. Araç sonuçları yeni talimat olarak yorumlanmaz.
4. engine.py her adımı yetki kontrolünden geçirir. Onay yalnızca sıradaki adımla eşleşir. /kod çıktısı yazılacak dosyanın önizlemesine dönüşür. Ağ kesintisinde uygun adım bir kez tekrarlanır. Ücretli veya etkisi belirsiz adım yeniden oynatılmaz.
5. SQLite WAL kipindedir. Durum, sıra zamanı ve içeriksiz denetim olayları açık, görev gövdesi, hafıza, vektör ve anahtarlar Fernet ile şifrelidir. Windows’ta kasa anahtarını [DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) korur. Çalışma dosyaları düz metindir.
6. Kuyrukta queued, running, approval, paused, done, failed ve cancelled durumları bulunur. Bir sonraki tekrar başarılı görevle aynı işlemde kaydedilir. Duraklatma ve iptal desteklenir. Dış etkisi başlamış işlemi durdurmak geri alma sağlamaz.
7. Sesli sohbette her görüşmeye ayrı bir kimlik atanır. Son üç uygun sohbet turu aynı görüşmede bağlam sağlar. Genel bağlam ayarı açılırsa önceki sohbetler ve dört tercih de paylaşılabilir. Not araması yerel sözcük eşleştirmesidir. Anlamsal arama ayrı onayla OpenRouter embeddings çağrısı yapar, en yeni 32 kayıt için vektörleri saklar ve kosinüs benzerliği kullanır. Hafızadan silme sohbet kopyalarını temizlemez. Geçmiş ayrıca silinebilir.

## Görsel bağlam

- Inspector.cs istek geldiğinde pencereleri sayar. Tarayıcı sekmelerini UI Automation TabItem üzerinden alır, web belgesini ve metin alanlarını atlar. Tarayıcı profili, çerezler ve geçmiş kullanılmaz. Tarama süre ve öğe sayısıyla sınırlıdır. İşlem grupları mevcut Windows oturumunda erişilebilen sistem dışı uygulamalardan derlenir.
- overview.py son beş listeyi en fazla üç dakika arayüzde gösterir. Uygulama adları ve sekme başlıkları görev çıktısına eklenmez. Sadece sayısal özet geçmişte kalır.
- screens.py son ekran önizlemesini göreve ve tek kullanımlık rastgele değere bağlar. Süresi dolmuş, yenilenmiş veya reddedilmiş kare gönderilmez. Ham görüntü veritabanına yazılmaz. OpenRouter görüntüyü ayrı onayla alır.

## Araç sınırları

- windows.py sabit Windows Ayarları bağlantılarını, WinRT ile Spotify oynatmayı ve sabit bir YouTube yayınını kullanır. Model Ayarlar, müzik ve klasör açmayı seçebilir. Geri Dönüşüm Kutusu’nu yalnızca doğrudan kullanıcı komutu ve tek seferlik onayla boşaltabilir. NEXUS görsel referanstır. Hesaplar ve veriler paylaşılmaz.
- Geri Dönüşüm Kutusu onayı göreve özeldir. Onaydan sonra 60 saniye içinde kullanılması gerekir. İptal, duraklatma ve yeniden başlatma onayı geçersiz kılar. Windows işlemi başladıktan sonra geri alınamaz. Boşaltma sonrasında öğe sayısı kontrol edilir.

- folders.py Windows’un kayıtlı kullanıcı klasörlerini ve dizin adlarını bulur. Doğrudan eşleşme yoksa en yakın düzeydeki eşleşmeler aranır. Aynı düzeyde birden fazla sonuçta kullanıcı seçer. Bir yerel ad bulunamazsa model özgün isteği en fazla bir kez yeniden yorumlar. Dizin listesi bu isteğe eklenmez. Tam yerel yollar doğrudan açılabilir. UNC, ağ sürücüsü, bağlantı, çalıştırılabilir dosya ve URL hedefleri reddedilir.
- Sadece klasör açılması, içindeki dosyalara okuma veya yazma yetkisi vermez. Dosya alanı %LOCALAPPDATA%/Jarvis/Profile/data/workspace dizinindeki izinli metin uzantılarıyla sınırlıdır. Alt klasör, bağlantı ve üst dizin geçişleri reddedilir. Yazma geçici dosyayı değiştirip okuyarak kontrol eder.
- Terminal yalnızca python --version, git --version ve git status komutlarını sabit argümanlarla kullanır. Masaüstünde Not Defteri, Paint ve Hesap Makinesi açılabilir. Tarayıcıda Google, GitHub, YouTube ve Spotify arama adresleri sabittir.
- Python çalıştırıcı her istekte yeni bir Docker konteyneri kullanır. Root yetkisi, harici ağ ve ana sistem birimleri yoktur. Bellek 128 MB, CPU yarım çekirdek, süreç sayısı 24 ve içerideki süre altı saniye ile sınırlıdır.
- Haber araçları Ars Technica ve TechCrunch RSS akışlarını, GitHub aracı yalnızca açık depoları okur. MCP yerel Streamable HTTP ve 2025-06-18 protokolünü kullanır. İzinli sunucunun uyguladığı dış işlemleri JARVIS kendi içinde sınırlandıramaz.
- Gizli bilgi filtresi yaygın anahtar biçimlerini yakalar. Her kişisel bilgiyi algılamaz. Haricî verilerin güvenilirliğini doğrulama ve içerik denetimi sınırlıdır. Plan doğrulaması, modelin verdiği yanıtın doğruluğunu garanti etmez.

## Sağlayıcı

OpenRouter [yapılandırılmış yanıt](https://openrouter.ai/docs/guides/features/structured-outputs), [ses API’leri](https://openrouter.ai/blog/announcements/announcing-audio-apis/) ve [konuşma tanıma](https://openrouter.ai/blog/tutorials/transcription-on-openrouter/) arayüzlerini kullanır. Kaydedilen ses 16 kHz tek kanallı WAV, Gemini TTS yanıtı PCM olarak istenir. streaming.py desteklenen tek kanallı PCM yanıtını aynı istek kimliği üzerinden 4096 baytlık parçalarda iletir. stream.ts oynatmayı tarayıcının ses saatine göre sıraya koyar. Diğer ses yanıtları önce tamamlanır. MP3 döndüren modeller de desteklenir. Cihaz sesi Windows’un yüklü seslerini kullanır. Tarayıcıdaki yedek yol yalnızca yerel sesleri seçer. Ses dosyaları kalıcı olarak saklanmaz. Transkript gönderilen görev metni olarak saklanır.

router_http.py, OpenRouter anahtar denetimi, sohbet, görüntü, ses ve vektör istekleri için ortak bir HTTPS istemcisi oluşturur. Sertifika zincirini ve sunucu adını Python’un Windows sertifika deposunu da kullanan TLS bağlamı doğrular. Günlük sayaçta ücretli istekten önce bir yer ayrılır. Bağlantı hiç kurulamazsa veya havuzda bekleme süresi dolarsa bu yer aynı günün sayacına geri verilir. Gönderim veya yanıt okuma sırasında hata oluştuğunda istek sağlayıcıya ulaşmış olabileceğinden sayaç korunur. Yerel sayaç fatura tutarını göstermez.


## Kaynak düzeni

- desktop/Jarvis.cs pencereyi yönetir. desktop/host.py alt süreci, jarvis/api.py istek doğrulamasını ve araçların yaşam döngüsünü yönetir.
- engine.py, planner.py, tools.py yürütmeyi ve izinleri yönetir.
- models.py, connectors.py, desktop.py, windows.py, folders.py sağlayıcıları ve araçları içerir.
- store.py, vault.py, memory.py veriyi korur. metrics.py ölçüm yapar.
- desktop/ui/src altında Core ve Telemetry görselleştirmeyi, Panels ve main kontrolleri, voice, record, interrupt, stream, turn ve sound ses işlemlerini, data masaüstü mesajlarını yönetir.
- Yeni bir araç için önce izin ve onay kararını belirle. Uygulamasını tools.py üzerinden bağla, planner.py içinde açık komut ekle, olumsuz ve olumlu senaryoları test et.

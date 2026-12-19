# Kurulum

Hazır kurulum dosyası ve masaüstü adımları için [Windows uygulaması](MASAUSTU.md) kılavuzuna bak.

## Windows

Python 3.12 ve Node.js 22.12+ ile JARVIS dizininde çalıştır. Test edilen ortam Python 3.12.10, Node 24 ve Edge.

~~~powershell
.\Kurulum.ps1 -Test
.\Baslat.cmd
~~~

Kurulum yerel .venv ortamını oluşturur. uv varsa onu, yoksa pip kullanır. Git deposunu ve kullanıcı ayarlarını değiştirmez. PowerShell betikleri kurum ilkesiyle kısıtlanmışsa aşağıdaki komutlarla elle kurabilirsin.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt -c constraints.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m jarvis --open
~~~

Uygulama yalnızca http://127.0.0.1:8765/ üzerinde dinler. Durdurmak için sunucu penceresinde Ctrl+C kullan. Çalıştırma sırasında tarayıcı sekmesi kapalı olsa da kuyruk çalışır. Bilgisayar kapalıyken görevler yürütülmez. Kullanıcı oturum açınca otomatik başlatma kurulmaz.

Windows uygulama kontrolü, ekran analizi, gerçek ana bilgisayar ölçümleri ve izole Python için Windows sunucusunu kullan. Python yürütmede Docker Desktop, Linux konteyner modu ve önceden indirilmiş python:3.12-slim imajı gerekir. İmajı bir kere edinmek için aşağıdaki komutu kullan.

~~~powershell
docker pull python:3.12-slim
~~~

## Docker ile uygulama

Windows sunucusu ile aynı portu kullandığı için ikisini aynı anda başlatma.

~~~powershell
docker compose up --build -d
docker compose ps
docker compose down
~~~

Konteyner ayrı bir SQLite veritabanını data isimli volume içinde tutar. Kullanıcı arayüzü ve API aynı adreste çalışır. Ölçümler konteynerin görebildiği sistemi yansıtır. Docker soketi ve masaüstü paylaşılmaz. Uygulama, ekran, tarayıcı, terminal, iç içe Docker ve IMAP araçları Compose profilinde kapalıdır. Mobil görünüm aynı kaynaktan sunulur. Uzak telefon erişimi için ağı açma. Bu sürümde uzak kimlik doğrulama yoktur.

## Yapılandırma

Ayar ekranında girilen anahtar sunucuda şifrelenir. Alternatif olarak sunucuyu başlatmadan önce OPENROUTER_API_KEY ortam değişkenini ayarla. Ortam değişkeni kayıtlı anahtarın önüne geçer. İsteğe bağlı ayarlar için .env.example şablonunu .env adıyla kopyalayabilirsin. Bu dosya düz metindir. Anahtar veya posta parolasını paylaşılan dosyalara yazma.

| Değişken | Kullanım |
| --- | --- |
| JARVIS_ROUTER_MODEL | İlk sohbet modeli. Arayüzde kaydedilen model önceliklidir. |
| JARVIS_CODE_MODEL | /kod için alternatif model. |
| JARVIS_TTS_MODEL, JARVIS_STT_MODEL | OpenRouter ses modelleri. Ses listesi Gemini seslerine göre düzenlenmiştir. |
| JARVIS_PAID_CALLS | Yerel takvim gününde izin verilen ücretli çağrı sayısı. Sıfır tüm ücretli çağrıları engeller. |
| JARVIS_TOOLS | Virgülle ayrılan izin listesi. İsteğe bağlı araç adlarını mevcut listenin sonuna ekle. Yeniden başlat. |
| JARVIS_VAULT_KEY | İlk başlatmadan önce sağlanabilen Fernet anahtarı. Sonradan değiştirmek eski veriyi erişilemez yapar. |

İsteğe bağlı araçlar varsayılan olarak kapalıdır.

- vision ile /ekran Bu pencereyi özetle komutu, onay sonrası ana ekranın tek karesini JARVIS_VISION_MODEL modeline gönderir.
- mail ile /posta komutu okunmamış en fazla sekiz ileti konusunu listeler. JARVIS_IMAP_HOST, JARVIS_IMAP_USER, JARVIS_IMAP_PASSWORD gerekir. Planlanırsa her çalıştırmada onay bekler.
- mcp için JARVIS_MCP_URL örneği http://127.0.0.1:9000/mcp ve JARVIS_MCP_TOOLS örneği lookup. Kullanım /mcp lookup {"query":"örnek"}. Yalnızca güvendiğin sunuculara izin ver. Araç sunucusu kendi yetkileriyle çalışır.

## Sorun giderme

Anahtar kaydından sonra doğrulama düğmesi bakiye limitini sorgular. Model yapılandırılmış yanıt üretemezse /sor ile doğrudan sohbeti dene. HTTP 401 anahtarı, 402 bakiyeyi, 429 hız sınırını kontrol etmen gerektiğini gösterir. Ses tanıma için mikrofon iznini ve seçili dili kontrol et. Masaüstü kısayolu için tarayıcının uygulamayı yükleme seçeneğini kullanabilirsin.

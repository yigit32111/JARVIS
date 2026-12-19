# Sürüm durumu

Bu sürüm geliştirme aşamasındadır. Tek kullanıcı ve aynı bilgisayarda kullanım için hazırlanmıştır. Üretim sürümü olarak değerlendirilmemelidir.

## Doğrulananlar

- Windows kurulum betiği, React üretim derlemesi ve Ruff denetimi geçti.
- Python tarafında 31 test geçti. Gerçek Docker konteynerinde ağ izolasyonu, root olmayan kullanıcı ve salt okunur dosya sistemi kontrol edildi. Görevlerin yeniden yüklenmesi, araç izinleri, plan doğrulaması, dosya yazma onayı, WebSocket ve anahtar saklama da test edildi.
- Vitest ile dört test geçti. WAV biçimi, uyandırma kalıbı, grafik ve aktif görev mantığı sınandı.
- Başsız Microsoft Edge’de üç senaryo geçti. Ekran genişlikleri 320, 390, 768, 1024 ve 1440 piksel. Sistem komutu, onay, acil durdurma, hafıza ve görev kontrolü denendi. Sentetik mikrofon ve taklit edilen ses API’leriyle kayıt, iletim, oynatma ve F4 kesmesi doğrulandı. Fiziksel mikrofon açılmadı.
- Docker Compose ile imaj derlendi. Geçici konteynerde arayüz, API ve hizmet sağlığı doğrulandı. Test konteyneri durduruldu.
- OpenRouter'ın genel kataloglarında openrouter/free, openai/whisper-1, google/gemini-3.8-flash-lite-tts ve openai/text-embedding-3-small kimlikleri kontrol edildi. Bu kontrol, sağlayıcının bir isteği kabul edeceğini garanti etmez.
- Starlette test istemcisi httpx kullanımı için kullanımdan kaldırma uyarısı veriyor. Testler geçiyor.

## Aşamalar ve kalan işler

| Aşama | Uygulanan kapsam | Henüz doğrulanmayan veya eksik |
| --- | --- | --- |
| Alpha 1 | OpenRouter yapılandırılmış planı, komut çözümü, araç sonuçları, sınırlı yeniden deneme | Gerçek anahtarla model yanıtları, karmaşık görevlerde yeniden planlama ve bağımsız doğruluk denetimi |
| Alpha 2 | Whisper istekleri, Gemini TTS, tarayıcı sesleri, F4, “Hey Jarvis” | Gerçek ses kalitesi, fiziksel mikrofon, uyandırma doğruluğu, sürekli çift yönlü akış. Whisper kaydın sonunda çalışır. |
| Alpha 3 | Sınırlı dosya, uygulama, tarayıcı, ekran, terminal ve Docker araçları | Gerçek ekran gönderimi ve uygulama açma denenmedi. GitHub yalnızca açık depo commitlerini okur. Genel tarayıcı otomasyonu ve GitHub yazma yok. |
| Alpha 4 | Şifreli notlar, tercihler, geçmiş, sözcük ve vektör arama | Gerçek embedding sonuçları, geniş veri kümesi ve yedek geri yükleme sınanmadı. |
| Beta 1 | Kalıcı tek işçi, tekrar, rapor, duraklatma, iptal ve devam | IMAP, gerçek MCP sunucusu, canlı RSS ve GitHub çağrıları sınanmadı. Posta her defasında onay gerektirir. İşletim sistemi bildirimi ve kendiliğinden başlatma yok. |
| Beta 2 | Canlı telemetri, duyarlı tasarım, tam ekran, PWA manifesti ve önbellek | Gerçek telefonda yükleme ve çevrimdışı PWA davranışı doğrulanmadı. Uzak erişim kapalı. |
| RC ve Stable | Yetki listesi, işlem günlüğü, günlük çağrı sayacı, DPAPI, Docker kısıtları | Parasal limit sağlayıcı hesabında ayarlanmalıdır. Çok kullanıcı, güvenlik incelemesi, uzun süreli yük testi ve üretim yayını yapılmadı. |

V3 bir tasarım ve etkileşim referansıdır. Apple Takvim, WhatsApp gönderimi, kamera, sosyal medya istatistikleri ve telefon tüneli eklenmedi. Yerel model çalıştırma, son kullanıcı tercihi gereği kaldırıldı.

## Yeniden test

Testler örnek veriler kullanır. Python sandbox testi için Docker Desktop açık ve python:3.12-slim hazır olmalıdır. Tarayıcı senaryoları Windows üzerinde kurulu Edge ve boş 8876 portu gerektirir.

~~~powershell
.\Kurulum.ps1 -Test
$env:JARVIS_TEST_DOCKER = '1'
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check jarvis tests
Set-Location frontend
.\node_modules\.bin\playwright.cmd test
~~~

Edge ekran görüntüleri artifacts klasörüne yazılır. Bu klasör Git’e eklenmez.

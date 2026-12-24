# JARVIS 0.5.2 · Windows x64 ön sürümü

Bu sürüm Windows’ta OpenRouter bağlantısı kurulurken yaşanan sertifika hatasını giderir. Gönderilmeden kesilen yeni bağlantı denemeleri günlük çağrı sınırından düşmez. Önceki sürümün sayaçları değişmez.

## 0.5.2 test sonuçları

- 113 Python testi ve Ruff denetimi geçti. İsteğe bağlı Docker testi atlandı. Yedi yeni test ortak bağlantı ayarlarını, sertifika hatalarını ve çağrı sayacını kapsıyor.
- TypeScript ve Windows paket derlemesi geçti. 0.5.1 üzerine güncelleme yapıldı. Kurulumdan önce ve sonra ayrı profilde pencere, WebView2 ve sistem komutu testleri geçti. Paket imzasızdır.
- Kurulu uygulamanın Python istemcisi canlı anahtar kontrolünü geçti. [OpenRouter ücretsiz yönlendiricisi](https://openrouter.ai/openrouter/free) üzerinden geçmiş eklenmeden “Selam” mesajına yanıt alındı. Yerel ücretli çağrı sayacı değişmedi. Ücretli model, konuşma tanıma ve seslendirme bu sürümde canlı denenmedi.

## 0.5.1 test sonuçları

- 0.5.0 sürümü kapalıyken aynı dizine 0.5.1 kuruldu. Kurulan dosyanın SHA-256 değeri paketteki çalıştırılabilir dosyayla eşleşti. Başka bir bilgisayarda kurulum sınanmadı. Paket imzasızdır.
- Paketleme dizininde ve güncellenmiş uygulamada ayrı profillerle Windows testleri geçti. Her çalışmada normal ve büyütülmüş durumda küçültme, görev çubuğu görünürlüğü, bildirim simgesinin geri yükleme işlevi ve kısayolun ikinci işlem üzerinden aynı pencereye dönmesi sınandı. WebView2 ardından sistem komutuna yanıt verdi.
- TypeScript ve paket derlemesi, 106 Python testi ve dokuz Vitest testi geçti. İsteğe bağlı Docker testi atlandı.

## 0.5.0 test sonuçları

- Python tarafında 106 test ve Ruff denetimi geçti. Docker Desktop çalışmadığı için isteğe bağlı konteyner testi atlandı. Starlette test istemcisinin httpx kullanımı için bir uyarı var.
- TypeScript ve üretim derlemesi, dokuz Vitest testi ve dokuz Edge senaryosu geçti. Sekme kartları, önizleme, sesli görüşme, otomatik duraklama, F4, Windows sesi ve IPC üzerinden 12 parçalı PCM akışı kontrol edildi.
- Kurulum için hazırlanan gerçek JARVIS.exe ayrı test profilinde WebView2 arayüzünü açıp sistem komutuyla CPU verisi aldı. Bu sürümde yükseltme testi yapılmadı.
- Paketin gerçek Windows okuyucusu 7 uygulama, 8 pencere, 2 sekme ve 23 arka plan işlem grubu tespit etti. İçerik kaydedilmedi. Ekran önizlemesi ve onay denetimi sahte verilerle sınandı.
- Daha önce onaylı tek OpenRouter Charon çağrısıyla 24 kHz WAV elde edildi. Bu sürümde ücretli çağrı tekrarlanmadı. Konuşma tanıma ve bulut sesi arayüz testlerinde sağlayıcı yanıtları taklit edildi.

## Aşamalar ve kalan işler

| Aşama | Uygulanan kapsam | Henüz doğrulanmayan veya eksik |
| --- | --- | --- |
| Alpha 1 | OpenRouter yapılandırılmış planı, komut çözümü, araç sonuçları, sınırlı yeniden deneme | Ücretli sohbet modeli, karmaşık görevlerde yeniden planlama ve bağımsız doğruluk denetimi |
| Alpha 2 | Sıralı sesli sohbet, GPT-4o Transcribe veya Whisper istekleri, Gemini TTS, Windows cihaz sesi, F4, “Hey Jarvis” | Fiziksel hoparlör ve mikrofon, uyandırma doğruluğu, sürekli çift yönlü akış. Konuşma tanıma kaydın sonunda çalışır. Gerçek ortamda yankı ve kelime doğruluğu ölçülmedi. |
| Alpha 3 | Klasör açma, sınırlı dosya, uygulama, tarayıcı, ekran, terminal ve Docker araçları | Gerçek ekran gönderimi ve uygulama açma denenmedi. GitHub yalnızca açık depo commitlerini okur. Genel tarayıcı otomasyonu ve GitHub yazma yok. |
| Alpha 4 | Şifreli notlar, tercihler, geçmiş, sözcük ve vektör arama | Gerçek embedding sonuçları, geniş veri kümesi ve yedek geri yükleme sınanmadı. |
| Beta 1 | Kalıcı tek işçi, tekrar, rapor, duraklatma, iptal ve devam | IMAP, gerçek MCP sunucusu, canlı RSS ve GitHub çağrıları sınanmadı. Posta her defasında onay gerektirir. İşletim sistemi bildirimi ve kendiliğinden başlatma yok. |
| Beta 2 | WebView2, canlı telemetri, duyarlı tasarım, tam ekran ve sarı çekirdek | Yalnızca Windows masaüstü desteklenir. |
| RC ve Stable | Yetki listesi, işlem günlüğü, günlük çağrı sayacı, DPAPI, Docker kısıtları | Parasal limit sağlayıcı hesabında ayarlanmalıdır. Çok kullanıcı, güvenlik incelemesi, uzun süreli yük testi ve üretim yayını yapılmadı. |

## Testleri tekrarlama

Windows x64 üzerinde Python 3.12, uv, Node.js, Edge ve bir Türkçe cihaz sesi gerekir. Önce desktop/Build.ps1 ile paketle.

~~~powershell
uv venv --python 3.12
uv pip install -r requirements-dev.txt -c constraints.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check jarvis desktop/host.py tests
Set-Location desktop/ui
npm.cmd test
$env:JARVIS_TEST_WINDOWS_TTS = '1'
.\node_modules\.bin\playwright.cmd test
~~~

Docker testini ayrıca çalıştırmak için Docker Desktop açıkken ve python:3.12-slim imajı hazırken pytest öncesinde JARVIS_TEST_DOCKER ortam değişkenini 1 yap.

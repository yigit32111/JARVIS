# JARVIS 0.4.0 · Windows x64 ön sürümü

Normal yazışma, Whisper ve seslendirme ayrı onay gerektirmiyor. Sesli sohbet konuşma sonunu algılıyor ve yanıtı okuduktan sonra dinlemeye devam ediyor. Windows klasörleri ad veya tam yolla açılabiliyor. Serbest anlatımda OpenRouter planı da klasör, ayarlar ve müzik araçlarını seçebiliyor. Günlük ücretli çağrı sınırını Ayarlar’dan değiştirebilirsin.

## Test sonuçları

- Python tarafında 90 test ve Ruff denetimi geçti. Docker Desktop çalışmadığı için isteğe bağlı konteyner testi atlandı. Starlette test istemcisinin httpx kullanımı için bir uyarı var.
- TypeScript ve üretim derlemesi, yedi Vitest testi ve Edge’de yedi senaryo geçti. Edge senaryolarının tamamı iki kez çalıştırıldı. Ekran boyutları, komut gönderimi, onay ve ret, duraklatma, acil durdurma, hafıza, Windows cihaz sesi, aynı adlı klasörler arasında seçim, günlük sınırı kaydetme, sentetik mikrofonla otomatik turlar, sesli bitirme, mikrofonun serbest bırakılması ve F4 kesmesi kontrol edildi.
- Kurulum için hazırlanan gerçek JARVIS.exe ayrı test profilinde WebView2 arayüzünü açıp sistem komutuyla CPU verisi aldı. Mevcut kurulumun üzerine yükleme ve başka bilgisayarda kurulum sınanmadı. Paket imzasızdır.
- Gerçek proje klasörü adıyla bulundu. Paketlenmiş Python çekirdeği Setup klasörünü açma isteğini Windows’a başarıyla iletti. Müzik oynatma ve kalıcı silme çağrıları testlerde taklit edildi. Gerçek dosya silinmedi.
- Daha önce onaylı tek OpenRouter Charon çağrısıyla 24 kHz WAV elde edildi. Bu sürümde ücretli çağrı tekrarlanmadı. Whisper ve bulut sesi arayüz testlerinde sağlayıcı yanıtları taklit edildi.

## Aşamalar ve kalan işler

| Aşama | Uygulanan kapsam | Henüz doğrulanmayan veya eksik |
| --- | --- | --- |
| Alpha 1 | OpenRouter yapılandırılmış planı, komut çözümü, araç sonuçları, sınırlı yeniden deneme | Gerçek anahtarla model yanıtları, karmaşık görevlerde yeniden planlama ve bağımsız doğruluk denetimi |
| Alpha 2 | Sıralı sesli sohbet, Whisper istekleri, Gemini TTS, Windows cihaz sesi, F4, “Hey Jarvis” | Fiziksel hoparlör ve mikrofon, uyandırma doğruluğu, sürekli çift yönlü akış. Whisper kaydın sonunda çalışır. |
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

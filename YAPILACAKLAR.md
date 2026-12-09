# Hough Transform Projesi — Yapılacaklar

> Teslim: Sunum + demo 13–14. haftada (finalden önceki son 2 hafta)

## Faz 0 — Hazırlık ve Teori
- [x] Python sanal ortamı kur (`python -m venv .venv`)
- [x] `pip install -r requirements.txt`
- [x] Klasör yapısı ve iskelet kodlar
- [x] Teori: `ρ = x·cosθ + y·sinθ` temsili ve neden y=mx+b kullanılmadığı
- [x] Teori: görüntü uzayı ↔ parametre uzayı (nokta → sinüs eğrisi)
- [x] Teori: akümülatör, oylama, eşik, tepe bulma
- [x] Teori: daire Hough (3B `(a,b,r)`) ve OpenCV'nin Hough Gradient yöntemi
- [x] Teori: Standart vs. Probabilistic Hough (`HoughLinesP`)
- [x] Ders bağlantısı notları: Gaussian/Sobel (4. hafta), Canny (6. hafta)
- [x] Teori notları → `report/teori_notlari.md`
- [x] Teori görselleri (ρ–θ, sinüs eğrileri) → `python -m report.figures`

## Faz 1 — Veri Seti
- [x] Sentetik görüntüleri üret: `python data/generate_synthetic.py`
- [x] Gerçek görüntüler topla → `data/real/`
  - [x] Yol şeritleri (fotoğraf + kısa dashcam videoları → `data/videos/`)
  - [x] Bina / pencere kenarları
  - [x] Madeni paralar (daire)
  - [x] Satranç tahtası
- [x] Zor durumlar: gürültü, bulanıklık, kısmi kapanma, farklı çözünürlük

## Faz 2 — Çıktı 1: OpenCV Uygulaması
- [x] Ön işleme hattı: gri → GaussianBlur → Canny (`src/common/preprocess.py`)
- [x] `cv2.HoughLines` sonuçları
- [x] `cv2.HoughLinesP` sonuçları
- [x] `cv2.HoughCircles` sonuçları
- [x] Parametre analizi: `rho`, `theta`, `threshold`, `minLineLength`, `maxLineGap`, `dp`, `minDist`, `param1`, `param2`
- [x] Girdi / kenar / tespit yan yana görseller → `results/`
- [x] Süre ölçümleri

## Faz 3 — Çıktı 2: Sıfırdan Uygulama
### Standart Hough (`src/custom_impl/hough_lines.py`)
- [x] `build_accumulator_loop` — saf Python döngü sürümü
- [x] `build_accumulator` — NumPy vektörize sürüm
- [x] `find_peaks` — eşik + non-maximum suppression
- [x] (ρ, θ) → görüntüde doğru çizimi
### Probabilistic Hough (`src/custom_impl/hough_lines_p.py`)
- [x] Rastgele nokta örnekleme + oylama
- [x] Doğru boyunca parça çıkarma, `maxLineGap` ile birleştirme
- [x] Kullanılan pikselleri akümülatörden / maskeden çıkarma
### Daire (`src/custom_impl/hough_circles.py`)
- [x] `hough_circles_gradient` — Sobel gradyanı yönünde merkez oylaması
- [x] Merkez seçimi (`param2`, `minDist`)
- [x] Her merkez için yarıçap histogramı
- [ ] (Opsiyonel) `hough_circles_3d` — klasik 3B akümülatör
### Görselleştirme
- [x] Akümülatör (Hough uzayı) ısı haritası

## Faz 4 — Kıyaslama
- [x] Doğruluk: ρ/θ hatası, merkez/yarıçap hatası (`src/compare/metrics.py`) — *(tekrar bak: `circles_noise25` ve `circles_noise50` değerleri `0`'a düşüyor, CSV'den doğrula)*
- [x] Sentetik veride precision / recall / F1 — *(tekrar bak: temiz görüntüden türetilen GT ile `recall=1.0` durumunu raporda netleştir)*
- [x] Hız: OpenCV vs. NumPy vs. saf Python (`src/compare/benchmark.py` + Streamlit benchmark)
- [x] Gürültü seviyesine göre başarı grafiği — *(tekrar bak: `noise_curve_circles.png` içinde `25–50` düşüşü)*
- [x] Aynı parametrelerle iki sürüm arası fark analizi
- [x] Tablolar + zamanlama bar grafiği
- [x] Farkların nedenleri yazısı (yuvarlama, tepe bulma, C++ optimizasyonu)

## Faz 4.5 — Uygulama: Yol Şeridi Tespiti (`src/applications/lane_detection.py`)
- [x] İskelet hat: Canny → ROI → HoughLinesP → sol/sağ ayrımı → ortalama
- [x] Sentetik yol görüntüsü (`road_noise*.png`)
- [x] Gerçek yol fotoğrafları test edildi (`yol1–3`) — *(tekrar bak: üst çizgi uzatımı açıldığında artan araç/kenar false positive'leri)*
- [x] Gerçek dashcam videolarla test (`data/videos/`) — *(tekrar bak: ilk video iyi, kuşbakışı/yoğun videolarda çapraz çizgiler fazla)*
- [x] ROI yamuğunu ve Hough parametrelerini gerçek veriye göre ayarla
- [x] Videoda kareler arası yumuşatma (`smoothing`) ayarı — *(tekrar bak: eşleştirmeli yumuşatma sonrası ilerleyen karelerin kararlılığı)*
- [x] Kendi `hough_lines_p` uygulamasıyla şerit tespiti (`--mode custom`)
- [ ] Zor durumlar: viraj, gölge, gece, silik şerit — başarısızlıkları raporla
- [x] (Bonus) Renk filtresi (HLS/HSV ile beyaz/sarı şerit maskesi) eklendi
- [ ] (Bonus) Viraj için 2. derece polinom uydurma ile kıyas

## Faz 5 — Demo
- [x] Trackbar'lı etkileşimli demo (`demo/trackbar_demo.py`) + Streamlit arayüzü (`demo/app.py`)
- [x] Şerit tespiti videosu demosu (OpenCV vs. kendi uygulama yan yana) — *(tekrar bak: demo sırasında `Frame Step` ve `Alpha` ile akıcılık testi)*
- [ ] (Bonus) Webcam ile canlı tespit
- [x] `main.py` tüm modlarda (`opencv` / `custom` / `compare`) çalışıyor

## Faz 6 — Rapor ve Sunum
- [ ] Rapor: giriş, teori, yöntem, iki uygulama, kıyas, tartışma, sonuç
- [ ] Sunum (~10–15 slayt)
- [ ] README, `requirements.txt`, temiz kod
- [ ] Demoyu farklı bir bilgisayarda prova et

## Takvim
| Hafta | İş |
|---|---|
| 1 | Faz 0 + Faz 1 |
| 2 | Faz 2 (Çıktı 1) |
| 3–4 | Faz 3 (Çıktı 2) |
| 5 | Faz 4 (Kıyaslama) + Faz 4.5 (Şerit tespiti) |
| 6 | Faz 5 + Faz 6 |

> İpucu: Önce doğru tespitini uçtan uca bitir, sonra daireye geç.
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
- [ ] Gerçek görüntüler topla → `data/real/`
  - [ ] Yol şeritleri (fotoğraf + kısa dashcam videoları → `data/videos/`)
  - [ ] Bina / pencere kenarları
  - [ ] Madeni paralar (daire)
  - [ ] Satranç tahtası
- [ ] Zor durumlar: gürültü, bulanıklık, kısmi kapanma, farklı çözünürlük

## Faz 2 — Çıktı 1: OpenCV Uygulaması
- [ ] Ön işleme hattı: gri → GaussianBlur → Canny (`src/common/preprocess.py`)
- [ ] `cv2.HoughLines` sonuçları
- [ ] `cv2.HoughLinesP` sonuçları
- [ ] `cv2.HoughCircles` sonuçları
- [ ] Parametre analizi: `rho`, `theta`, `threshold`, `minLineLength`, `maxLineGap`, `dp`, `minDist`, `param1`, `param2`
- [ ] Girdi / kenar / tespit yan yana görseller → `results/`
- [ ] Süre ölçümleri

## Faz 3 — Çıktı 2: Sıfırdan Uygulama
### Standart Hough (`src/custom_impl/hough_lines.py`)
- [ ] `build_accumulator_loop` — saf Python döngü sürümü
- [ ] `build_accumulator` — NumPy vektörize sürüm
- [ ] `find_peaks` — eşik + non-maximum suppression
- [ ] (ρ, θ) → görüntüde doğru çizimi
### Probabilistic Hough (`src/custom_impl/hough_lines_p.py`)
- [ ] Rastgele nokta örnekleme + oylama
- [ ] Doğru boyunca parça çıkarma, `maxLineGap` ile birleştirme
- [ ] Kullanılan pikselleri akümülatörden / maskeden çıkarma
### Daire (`src/custom_impl/hough_circles.py`)
- [ ] `hough_circles_gradient` — Sobel gradyanı yönünde merkez oylaması
- [ ] Merkez seçimi (`param2`, `minDist`)
- [ ] Her merkez için yarıçap histogramı
- [ ] (Opsiyonel) `hough_circles_3d` — klasik 3B akümülatör
### Görselleştirme
- [ ] Akümülatör (Hough uzayı) ısı haritası

## Faz 4 — Kıyaslama
- [ ] Doğruluk: ρ/θ hatası, merkez/yarıçap hatası (`src/compare/metrics.py`)
- [ ] Sentetik veride precision / recall / F1
- [ ] Hız: OpenCV vs. NumPy vs. saf Python (`src/compare/benchmark.py`)
- [ ] Gürültü seviyesine göre başarı grafiği
- [ ] Aynı parametrelerle iki sürüm arası fark analizi
- [ ] Tablolar + zamanlama bar grafiği
- [ ] Farkların nedenleri yazısı (yuvarlama, tepe bulma, C++ optimizasyonu)

## Faz 4.5 — Uygulama: Yol Şeridi Tespiti (`src/applications/lane_detection.py`)
- [x] İskelet hat: Canny → ROI → HoughLinesP → sol/sağ ayrımı → ortalama
- [x] Sentetik yol görüntüsü (`road_noise*.png`)
- [ ] Gerçek yol fotoğrafları ve videolarla test
- [ ] ROI yamuğunu ve Hough parametrelerini gerçek veriye göre ayarla
- [ ] Videoda kareler arası yumuşatma (`smoothing`) ayarı
- [ ] Kendi `hough_lines_p` uygulamasıyla şerit tespiti (`--mode custom`)
- [ ] Zor durumlar: viraj, gölge, gece, silik şerit — başarısızlıkları raporla
- [ ] (Bonus) Renk filtresi (HLS ile beyaz/sarı şerit maskesi) ekle
- [ ] (Bonus) Viraj için 2. derece polinom uydurma ile kıyas

## Faz 5 — Demo
- [ ] Trackbar'lı etkileşimli demo (`demo/trackbar_demo.py`)
- [ ] Şerit tespiti videosu demosu (OpenCV vs. kendi uygulama yan yana)
- [ ] (Bonus) Webcam ile canlı tespit
- [ ] `main.py` tüm modlarda (`opencv` / `custom` / `compare`) çalışıyor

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

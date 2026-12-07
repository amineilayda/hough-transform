# Hough Transform — Teori Notları

## 1. Problem
Kenar bulma (Canny) bize yalnızca **kenar piksellerini** verir; hangi piksellerin aynı doğruya veya daireye ait olduğunu söylemez. Kenarlar gürültülü, kopuk ve kısmen kapalı olabilir. Hough Transform, bu dağınık noktalardan **şekil parametrelerini** çıkarır.

Temel fikir: Görüntü uzayında bir şekli aramak yerine, **parametre uzayında oylama** yapılır.

## 2. Doğru Temsili: Neden ρ–θ?
Klasik `y = m·x + b` temsilinde dikey doğrular için `m → ∞` olur; parametre uzayı sınırsızdır.

Bunun yerine **normal (polar) temsil** kullanılır:

```
ρ = x·cos θ + y·sin θ
```

- **θ:** doğrunun normalinin x ekseniyle yaptığı açı, `[0, π)`
- **ρ:** orijinden doğruya dik uzaklık, `[-D, D]` (D = görüntü köşegeni = √(w² + h²))

Her iki parametre de **sınırlıdır**, dikey doğrular sorun çıkarmaz (θ = 0).

## 3. Görüntü Uzayı ↔ Parametre Uzayı
| Görüntü uzayı (x, y) | Parametre uzayı (ρ, θ) |
|---|---|
| Bir **nokta** | Bir **sinüs eğrisi** (o noktadan geçen tüm doğrular) |
| Bir **doğru** | Bir **nokta** |
| Aynı doğru üzerindeki **N nokta** | **Tek noktada kesişen** N sinüs eğrisi |

Dolayısıyla: eğrilerin çok sayıda kesiştiği (ρ, θ) noktası, görüntüdeki bir doğruya karşılık gelir.
Görsel için: `python -m report.figures` → `report/figures/sinusoid.png`

## 4. Akümülatör ve Oylama (Standart Hough — `cv2.HoughLines`)
1. ρ ve θ aralıklarını ayrıklaştır (ör. Δρ = 1 piksel, Δθ = 1°) → 2B dizi `A[ρ, θ] = 0`
2. Her kenar pikseli (x, y) için, her θ değerinde:
   `ρ = x·cos θ + y·sin θ` → `A[ρ_idx, θ] += 1`
3. **Eşik (threshold):** oy sayısı eşiği geçen hücreler aday doğrudur.
4. **Tepe bulma / Non-Maximum Suppression:** komşu hücreler de yüksek oy alır; yalnızca yerel maksimumlar seçilir. (OpenCV 4-komşuluk yerel maksimum kontrolü yapar.)

**Karmaşıklık:** O(N_kenar × N_θ). Bellek: O(N_ρ × N_θ).

**Çözünürlük ödünleşimi:**
- Küçük Δρ, Δθ → hassas ama oylar dağılır, gürültüye hassas, yavaş
- Büyük Δρ, Δθ → hızlı, sağlam ama yakın doğrular birleşir

## 5. Olasılıksal Hough (`cv2.HoughLinesP`)
Standart Hough sonsuz doğru (ρ, θ) döndürür; uç noktaları vermez ve tüm noktaları oylar.
**Progressive Probabilistic Hough Transform** (Matas, Galambos, Kittler, 2000):

1. Kenar noktalarını **rastgele sırayla** işle, her birinin oyunu ekle.
2. Bir hücre eşiği geçtiği anda o doğru boyunca iki yöne yürüyüp **doğru parçasını** çıkar (`maxLineGap`'ten büyük boşlukta dur).
3. Parça `minLineLength`'ten uzunsa kaydet; parçanın piksellerini **oylardan geri çıkar ve kenar haritasından sil**.

**Avantajları:** daha hızlı (tüm noktaları oylamaya gerek kalmaz), doğrudan **uç noktalar** (x1, y1, x2, y2) verir.
**Dezavantajı:** rastgele olduğu için sonuçlar çalıştırmadan çalıştırmaya biraz değişebilir.

## 6. Daire Tespiti
Daire: `(x − a)² + (y − b)² = r²` → **3 parametre** (a, b, r) → 3B akümülatör.

**Klasik yöntem:** Her kenar noktası ve her r için, merkezi olabilecek tüm (a, b) noktalarına (bir çember boyunca) oy verilir. Bellek O(W·H·R), çok yavaş.

**Hough Gradient (`cv2.HoughCircles`, `HOUGH_GRADIENT`):**
1. Canny ile kenarlar (`param1` = üst eşik), Sobel ile **gradyan yönü**.
2. Bir daire kenarında gradyan **merkeze doğru (veya tersine)** bakar. Her kenar noktası yalnızca gradyan doğrultusundaki bir çizgi boyunca (minRadius…maxRadius) oy verir → **2B merkez akümülatörü**.
3. `param2` eşiğini geçen yerel maksimumlar merkez adayı; `minDist`'ten yakın merkezler elenir.
4. Her merkez için kenar noktalarının uzaklık histogramından en iyi **r** seçilir.

`dp`: akümülatör çözünürlüğünün görüntüye oranı (dp = 2 → yarı çözünürlük).
**Kazanç:** 3B → 2B + 1B, çok daha hızlı ve az bellek. **Bedel:** gradyan gürültüsüne hassas, eşmerkezli daireleri ayırmakta zorlanır.

## 7. Ön İşleme Hattı
```
Gri tonlama → Gaussian Blur → Canny → Hough
```
- **Gaussian Blur:** gürültüyü bastırır; aksi halde Canny sahte kenarlar üretir ve akümülatör kirlenir.
- **Canny:** ince (1 piksel) ve bağlantılı kenarlar; Sobel gradyanı + NMS + histerezis eşikleme.

## 8. Parametre Özeti
| Fonksiyon | Parametre | Etkisi |
|---|---|---|
| HoughLines | `rho`, `theta` | Akümülatör çözünürlüğü |
| HoughLines | `threshold` | Bir doğru için gereken minimum oy |
| HoughLinesP | `minLineLength` | Kısa parçaları ele |
| HoughLinesP | `maxLineGap` | Aradaki boşluğu bu kadarsa birleştir |
| HoughCircles | `dp` | Akümülatör çözünürlük oranı |
| HoughCircles | `minDist` | Merkezler arası minimum uzaklık |
| HoughCircles | `param1` | Canny üst eşiği |
| HoughCircles | `param2` | Merkez akümülatör eşiği (düşük → çok yanlış tespit) |
| HoughCircles | `minRadius`, `maxRadius` | Yarıçap aralığı |

## 9. Güçlü ve Zayıf Yönler
**Güçlü:** gürültüye, kopuk kenarlara ve kısmi kapanmaya dayanıklı; birden çok şekli aynı anda bulur.
**Zayıf:** parametre sayısı arttıkça bellek/süre üstel artar; parametre (eşik, çözünürlük) seçimine hassas; yalnızca parametrik şekiller (genelleştirilmiş Hough hariç).

## 10. Ders Konularıyla Bağlantı
| Hafta | Konu | Projedeki karşılığı |
|---|---|---|
| 2 | Lineer cebir ve sayısal teknikler | ρ–θ normal temsili, ayrıklaştırma, vektörize hesaplama |
| 4 | Nokta ve komşuluk operatörleri | Gaussian blur, Sobel gradyanı |
| 5 | 2B geometrik dönüşümler | Görüntü ↔ parametre uzayı dönüşümü, şeritte perspektif |
| 6 | Öznitelik algılama | Canny kenar algılama, Hough ile şekil özniteliği |
| 12 | Nesne tespiti | Daire (para), şerit tespiti uygulamaları |

## Kaynaklar
- P. V. C. Hough, "Method and means for recognizing complex patterns", US Patent 3,069,654, 1962.
- R. O. Duda, P. E. Hart, "Use of the Hough transformation to detect lines and curves in pictures", *Comm. ACM*, 1972. (ρ–θ temsili)
- J. Matas, C. Galambos, J. Kittler, "Robust detection of lines using the progressive probabilistic Hough transform", *CVIU*, 2000.
- H. K. Yuen, J. Princen, J. Illingworth, J. Kittler, "Comparative study of Hough transform methods for circle finding", *Image and Vision Computing*, 1990. (Gradient yöntemi)
- R. Szeliski, *Computer Vision: Algorithms and Applications*, 2. baskı, 2022, Bölüm 7.4.
- OpenCV dokümantasyonu: Hough Line Transform ve Hough Circle Transform eğitimleri.

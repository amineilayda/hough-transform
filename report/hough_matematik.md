# Hough Transform'un Matematiği: Doğru ve Daire

Bu belge, Hough Transform'un doğru ve daire tespitinde matematiksel olarak nasıl çalıştığını küçük sayısal örneklerle adım adım anlatır.

- [Bölüm 1: Doğru](#bölüm-1-doğru)
- [Bölüm 2: Daire](#bölüm-2-daire)

---

# Bölüm 1: Doğru

---

## 1. Doğru iki sayıyla belirlenir

Okuldaki doğru denklemi:

**y = m·x + b**   (m: eğim, b: y eksenini kestiği yer)

Örneğin **y = 2x + 1** doğrusunu belirlemek için iki sayı yeter: **m = 2, b = 1**.

Görüntüde bu doğru yok, sadece kenar noktaları var. Elimizdeki noktalar:

**(1, 3), (2, 5), (3, 7)**

Soru şu: bu noktalar hangi (m, b) doğrusunun üzerinde?

---

## 2. Hough'un fikri: denklemi ters çevirmek

Normalde m ve b bilinir, x ve y değişir. Hough tersini yapar: **noktayı sabit tutar, m ve b'yi bilinmeyen sayar.**

(1, 3) noktası için denklemi yazalım:

3 = m·1 + b  →  **b = −m + 3**

Bu, (1, 3) noktasından geçebilecek **bütün doğruların** listesidir:

| m | b | Doğru |
|---|---|---|
| 0 | 3 | y = 3 |
| 1 | 2 | y = x + 2 |
| 2 | 1 | y = 2x + 1 |
| 3 | 0 | y = 3x |

Yani görüntüdeki **bir nokta**, (m, b) düzleminde **bir doğruya** dönüşür.

Diğer noktalar için de aynısını yapalım:

- (2, 5) → 5 = 2m + b → **b = −2m + 5**
- (3, 7) → 7 = 3m + b → **b = −3m + 7**

Bu üç doğru nerede kesişiyor? İlk ikisini eşitleyelim:

−m + 3 = −2m + 5  →  **m = 2**, **b = 1**

Üçüncü doğruyu da kontrol edelim: −3·2 + 7 = 1 ✓

**Sonuç:** Üç doğru (m = 2, b = 1) noktasında kesişiyor. Yani üç nokta da **y = 2x + 1** doğrusunun üzerinde.

> **Hough Transform'un özü:** Her noktayı parametre uzayında bir çizgiye çevir. Çizgilerin kesiştiği yer, aranan doğrudur.

---

## 3. Sorun: dikey doğru

**x = 4** gibi dikey bir doğrunun eğimi sonsuzdur (m = ∞). Sonsuz bir değeri tabloya yazamayız. Bu yüzden y = mx + b yerine başka bir gösterim kullanılır:

**ρ = x·cos θ + y·sin θ**

Anlamı şöyle: Orijinden (0, 0) doğruya **dik bir çizgi** çizilir.

- **ρ (rho):** bu dik çizginin uzunluğu, yani doğrunun orijine uzaklığı
- **θ (teta):** bu dik çizginin yatayla yaptığı açı

![ρ ve θ](figures/rho_theta.png)

Formülün kontrolü:

- **Dikey doğru x = 4:** Dik çizgi yatay olduğu için θ = 0°. Denklem x·cos0° + y·sin0° = x·1 + y·0 = x = 4 olur, yani **ρ = 4**. Sonsuzluk yok.
- **Yatay doğru y = 3:** Dik çizgi dikey olduğu için θ = 90°. Denklem x·0 + y·1 = y = 3 olur, yani **ρ = 3**.

Sınırlar:

- θ her zaman **0° ile 180°** arasındadır.
- ρ her zaman **−köşegen ile +köşegen** arasındadır. 800×600 bir görüntüde köşegen 1000 olduğu için ρ, −1000 ile +1000 arasındadır.

İkisi de sınırlı olduğu için tabloya sığar.

---

## 4. Yeni gösterimde bir nokta sinüs eğrisine dönüşür

Noktayı sabit tutup θ'yı değiştirirsek, **ρ(θ) = x·cos θ + y·sin θ** bir sinüs eğrisi çizer.

**x + y = 4** doğrusu üzerinde üç nokta alalım: **(2, 2), (4, 0), (0, 4)**.

Her biri için birkaç θ değerinde ρ'yu hesaplayalım (cos45° = sin45° ≈ 0,707):

| θ | (2, 2) için ρ | (4, 0) için ρ | (0, 4) için ρ |
|---|---|---|---|
| 0° | 2·1 + 2·0 = **2** | **4** | **0** |
| **45°** | 2·0,707 + 2·0,707 = **2,83** | 4·0,707 = **2,83** | 4·0,707 = **2,83** |
| 90° | **2** | **0** | **4** |
| 135° | −1,41 + 1,41 = **0** | **−2,83** | **2,83** |

Yalnızca **θ = 45°** satırında üç nokta **aynı ρ değerini (2,83)** veriyor. Üç eğri burada kesişiyor.

Bulunan doğru: x·cos45° + y·sin45° = 2,83 → 0,707·(x + y) = 2,83 → **x + y = 4** ✓

![Nokta → sinüs eğrisi](figures/sinusoid.png)

---

## 5. Kesişimi bilgisayarda bulmak: akümülatör (oylama)

Bilgisayar eğrileri çizip kesişime bakamaz, onun yerine **sayar**.

### a) Boş bir tablo hazırlanır

- Sütunlar: θ = 0°, 1°, 2°, …, 179° (180 sütun)
- Satırlar: ρ = −1000, …, 0, …, +1000 (tam sayılar)
- Bütün hücreler 0 ile başlar.

### b) Her kenar pikseli oy verir

```
her kenar pikseli (x, y) için:
    her θ için (0°'den 179°'ye):
        ρ = x·cos θ + y·sin θ
        ρ'yu en yakın tam sayıya yuvarla
        tablo[ρ, θ] += 1
```

Örneğimizde 2,83 değeri 3'e yuvarlanır:

- (2, 2): θ = 45° için **[3, 45°]** hücresine +1 (θ = 0° için [2, 0°] hücresine +1, diğer açılar için de böyle)
- (4, 0): θ = 45° için **[3, 45°]** hücresine +1 (θ = 0° için [4, 0°] hücresine +1, …)
- (0, 4): θ = 45° için **[3, 45°]** hücresine +1 (θ = 0° için [0, 0°] hücresine +1, …)

Sonunda **[ρ = 3, θ = 45°] hücresi 3 oy** alır, diğer hücrelerin çoğu 1 oyda kalır.

### c) Tepe noktaları seçilir

Gerçek bir fotoğrafta binlerce kenar pikseli vardır. Gerçek bir doğrunun hücresi yüzlerce oy toplar, gürültünün hücreleri ise birkaç oyda kalır. Bu yüzden iki koşul aranır:

- Oy sayısı **eşik değerini** (threshold, ör. 150) geçmeli.
- Hücre **komşularından büyük** olmalı. Bu koşul aynı doğrunun iki kez sayılmasını önler (non-maximum suppression).

### d) Doğrular çizilir

Seçilen her (ρ, θ) için:

- doğrunun orijine en yakın noktası: **(ρ·cos θ, ρ·sin θ)**
- doğrunun yönü: **(−sin θ, cos θ)**

Bu nokta ve yön kullanılarak doğru resmin üzerine çizilir.

---

## Kısaca

1. **Kenarlar bulunur** (Canny).
2. **Her kenar pikseli**, her θ için **ρ = x·cos θ + y·sin θ** hesaplar.
3. Tablodaki **[ρ, θ] hücresine 1 oy** ekler.
4. **En çok oy alan hücreler** görüntüdeki doğrulardır.

## Projedeki karşılığı

| Adım | Kod |
|---|---|
| Kenar bulma (gri → Gaussian blur → Canny) | `src/common/preprocess.py` → `edge_map` |
| Boş tablo + oylama (2. ve 3. adım) | `src/custom_impl/hough_lines.py` → `build_accumulator` (NumPy), `build_accumulator_loop` (saf Python) |
| Tepe seçimi (4. adım) | `src/custom_impl/hough_lines.py` → `find_peaks` |
| Hepsi bir arada | `src/custom_impl/hough_lines.py` → `hough_lines` (cv2.HoughLines karşılığı) |
| Doğruları çizme | `src/common/draw.py` |

---

# Bölüm 2: Daire

## 1. Daire üç sayıyla belirlenir

Daire denklemi:

**(x − a)² + (y − b)² = r²**

- **(a, b):** dairenin merkezi
- **r:** yarıçap

Doğru için iki sayı (ρ, θ) yetiyordu. Daire için **üç sayı** gerekir: a, b ve r.

Örnek: merkezi **(5, 5)**, yarıçapı **5** olan daire. Bu dairenin üzerinde şu kenar noktaları olsun:

**(10, 5), (5, 10), (0, 5), (8, 9)**

Kontrol: (8, 9) için (8 − 5)² + (9 − 5)² = 9 + 16 = 25 = 5² ✓

Soru yine aynı: bu noktalar hangi (a, b, r) dairesinin üzerinde?

---

## 2. Önce kolay durum: yarıçap biliniyor (r = 5)

Doğrudaki gibi denklemi ters çeviririz: **noktayı sabit tut, merkezi (a, b) bilinmeyen say.**

(10, 5) noktası için:

(10 − a)² + (5 − b)² = 25

Bu denklemi sağlayan (a, b) değerleri, **(10, 5) merkezli, 5 yarıçaplı bir çemberdir.** Yani bu noktayı içeren 5 yarıçaplı bir dairenin merkezi, noktanın etrafındaki bu çemberin üzerinde bir yerde olmalıdır.

| Nokta | Olası merkezlerden bazıları (r = 5) |
|---|---|
| (10, 5) | **(5, 5)**, (15, 5), (10, 0), **(10, 10)**, (13, 9) |
| (5, 10) | **(5, 5)**, (0, 10), **(10, 10)**, (5, 15), (8, 6) |
| (0, 5) | **(5, 5)**, (−5, 5), (0, 0), (0, 10), (3, 9) |

Yani görüntüdeki **bir nokta**, merkez düzleminde **bir çembere** dönüşür (doğruda bir eğriye dönüşüyordu).

Tabloya dikkat:

- **(10, 10)** hem (10, 5) hem (5, 10) için olası merkez. İki çember iki noktada kesişebilir, bu yüzden yalnızca iki noktaya bakmak yetmez.
- **(5, 5)** üç noktanın da listesinde. (0, 5) noktası (10, 10)'u desteklemiyor, çünkü aralarındaki uzaklık √(10² + 5²) ≈ 11,2, yani 5 değil.

**Sonuç:** Bütün çemberlerin ortak kesiştiği yer **(5, 5)** merkezidir.

![Daire oylaması](sunum_gorseller/daire_oylama.png)

### Bilgisayarda oylama

Çemberin noktalarını açıyla üretiriz. φ açısı 0°'den 360°'ye kadar değişirken:

- **a = x − r·cos φ**
- **b = y − r·sin φ**

```
her kenar pikseli (x, y) için:
    her φ açısı için (ör. 100 farklı açı):
        a = x − r·cos φ
        b = y − r·sin φ
        tablo[b, a] += 1
```

Örnekte (5, 5) hücresi her noktadan bir oy alır, toplam **4 oy**. Diğer hücreler çoğunlukla 1, en fazla 2 oy alır.

---

## 3. Gerçek durum: yarıçap bilinmiyor → üç boyutlu tablo

Yarıçapı bilmediğimiz için aynı oylamayı **her olası r için** tekrarlarız:

```
her r için (minRadius'tan maxRadius'a):
    her kenar pikseli (x, y) için:
        her φ açısı için:
            a = x − r·cos φ
            b = y − r·sin φ
            tablo[r, b, a] += 1
```

Tablo artık **üç boyutludur**: tablo[r, b, a]. En çok oy alan hücre hem merkezi hem yarıçapı verir. Örneğimizde **[r = 5, b = 5, a = 5]** hücresi kazanır.

Eşik: r yarıçaplı bir dairenin çevresi yaklaşık 2πr pikseldir. Tam bir dairede merkez hücresine yaklaşık bu kadar oy gelir. Bizim kodumuz, bunun belli bir oranını (ör. %50) geçen hücreleri daire kabul eder.

### Sorun: çok yavaş ve çok bellek ister

800×600 bir görüntü, 5000 kenar pikseli, 100 farklı yarıçap ve 100 açı için:

- **Tablo boyutu:** 800 × 600 × 100 = **48 milyon hücre**
- **Oy sayısı:** 5000 × 100 × 100 = **50 milyon oy**

Bu yüzden OpenCV bu yöntemi kullanmaz.

---

## 4. Hough Gradient yöntemi: kenarın yönünü kullanmak

Klasik yöntemde her nokta, merkezin **her yönde** olabileceğini varsayar ve bütün çembere oy verir. Oysa fazladan bir bilgimiz var: **kenarın yönü.**

### Gradyan nedir?

Sobel filtresi her pikselde parlaklığın hangi yönde en hızlı değiştiğini verir:

- **gx:** yatay değişim
- **gy:** dikey değişim

Gradyan vektörü **(gx, gy)** kenara diktir. Dairede kenara dik doğrultu, **yarıçap doğrultusudur**, yani merkeze doğru (ya da merkezden dışarı) bakar.

Birim yön vektörü:

**u = (gx, gy) / √(gx² + gy²)**

Bu yüzden merkez yalnızca şu noktalardan biri olabilir:

**(a, b) = (x, y) ± r·u**   (r, minRadius ile maxRadius arasında)

Artık her piksel bütün çembere değil, **tek bir doğru parçası** boyunca oy verir.

### Örnek

Para parlak, arka plan koyu olsun. Gradyan koyudan parlağa, yani merkeze doğru bakar. Yarıçap aralığı 3–7.

| Nokta | Birim yön u | Oy verdiği merkezler (r = 3, 4, 5, 6, 7) |
|---|---|---|
| (10, 5) | (−1, 0) | (7, 5), (6, 5), **(5, 5)**, (4, 5), (3, 5) |
| (5, 10) | (0, −1) | (5, 7), (5, 6), **(5, 5)**, (5, 4), (5, 3) |
| (0, 5) | (1, 0) | (3, 5), (4, 5), **(5, 5)**, (6, 5), (7, 5) |
| (8, 9) | (−0,6, −0,8) | (6, 7), (6, 6), **(5, 5)**, (4, 4), (4, 3) |

(8, 9) için u = (−3, −4) / 5 = (−0,6, −0,8). r = 5 için merkez (8 − 3, 9 − 4) = **(5, 5)**.

Oylar sayıldığında:

- **(5, 5): 4 oy** → merkez
- (3, 5), (4, 5), (6, 5), (7, 5): 2'şer oy
- diğerleri: 1 oy

Kenarın hangi tarafının daire içi olduğunu bilmediğimiz için gerçekte her piksel **iki yöne de** (+u ve −u) oy verir. Bizim kodumuz da böyle yapar.

### Yarıçapın seçilmesi

Tablo iki boyutlu (yalnızca a ve b) olduğu için yarıçap ayrıca bulunur. Seçilen her merkez için bütün kenar piksellerinin merkeze uzaklığı hesaplanır:

| Kenar pikseli | (5, 5)'e uzaklık |
|---|---|
| (10, 5) | 5 |
| (5, 10) | 5 |
| (0, 5) | 5 |
| (8, 9) | √(9 + 16) = 5 |

Bu uzaklıkların histogramında **en çok tekrar eden değer** yarıçaptır: **r = 5.** Gerçek görüntüde uzaklıklar 4,8; 5,1; 5,3 gibi dağılır. Yuvarlanınca yine 5 en kalabalık değer olur.

### Neden çok daha hızlı?

Aynı 5000 piksel ve 100 yarıçap için:

| | Klasik (3B) | Gradyan (2B) |
|---|---|---|
| Tablo | 800 × 600 × 100 = 48 milyon hücre | 800 × 600 = 480 bin hücre |
| Oy sayısı | 5000 × 100 × 100 = 50 milyon | 5000 × 100 × 2 = 1 milyon |

**Not:** Gradyan yönü gürültüye çok duyarlıdır. Bu yüzden görüntü önce Gaussian ile bulanıklaştırılır.

---

## 5. Seçilen merkezlerin elenmesi

Merkez tablosunda iki koşul aranır:

- **param2:** Merkez hücresinin oy sayısı bu eşiği geçmeli. Küçük değer sahte daire, büyük değer kayıp daire demektir.
- **Yerel tepe:** Hücre komşularından büyük olmalı.

Sonra adaylar oy sayısına göre sıralanır. Daha güçlü bir merkeze **minDist**'ten daha yakın olan adaylar atılır. Böylece aynı daire iki kez bulunmaz.

---

## Kısaca (daire)

1. **Görüntü bulanıklaştırılır, kenarlar bulunur** (Gaussian + Canny).
2. **Sobel** ile her kenar pikselinin gradyan yönü **u** bulunur.
3. Her kenar pikseli, **(x, y) ± r·u** noktalarına (her r için) **1 oy** verir.
4. **param2** eşiğini geçen ve **minDist** kuralına uyan tepeler **merkezdir.**
5. Her merkez için **uzaklık histogramının tepesi yarıçaptır.**

## Projedeki karşılığı (daire)

| Adım | Kod |
|---|---|
| Klasik 3B akümülatör | `src/custom_impl/hough_circles.py` → `hough_circles_3d` |
| Hough Gradient (Canny, Sobel, iki yönlü oylama, param2 + minDist, yarıçap histogramı) | `src/custom_impl/hough_circles.py` → `hough_circles_gradient` |
| OpenCV karşılığı (Gaussian blur + cv2.HoughCircles) | `src/opencv_impl/circles.py` → `opencv_hough_circles` |
| Daireleri çizme | `src/common/draw.py` → `draw_circles` |

| OpenCV parametresi | Anlamı |
|---|---|
| `dp` | Merkez tablosunun küçültme oranı. dp = 2 ise tablo görüntünün yarı boyutundadır. |
| `minDist` | İki dairenin merkezleri arasındaki en küçük uzaklık |
| `param1` | Canny'nin üst eşiği (alt eşik bunun yarısı) |
| `param2` | Merkez için gereken oy sayısı |
| `minRadius`, `maxRadius` | Aranacak yarıçap aralığı |

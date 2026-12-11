# Hough Transform ile Doğru, Daire ve Yol Şeridi Tespiti

## Hough Transform Nedir?
Hough Transform, bir görüntüdeki doğru ve daire gibi geometrik şekilleri bulmaya yarayan bir yöntemdir. Önce görüntüdeki kenar noktaları bulunur. Sonra her kenar noktası, kendisinden geçebilecek tüm şekillere "oy" verir. En çok oyu toplayan şekiller görüntüde gerçekten var kabul edilir. Bu oylama sayesinde yöntem gürültüye, kopuk çizgilere ve kısmen kapanmış nesnelere karşı dayanıklıdır.

Bu projede Hough Transform; görüntülerdeki **doğruları** ve **daireleri** bulmak, ardından yol görüntülerinde ve videolarında **şeritleri** tespit etmek için kullanılır.

## Amaç
Hough Transform yöntemini OpenCV ile uygulamak, aynı yöntemleri sıfırdan Python/NumPy ile yazarak sonuçları OpenCV ile doğruluk ve hız açısından kıyaslamak ve bu altyapıyı yol şeridi tespiti uygulamasında kullanmak.

## Bileşenler
- **OpenCV uygulaması:** `HoughLines`, `HoughLinesP` ve `HoughCircles` ile doğru ve daire tespiti.
- **Sıfırdan uygulama:** Standart Hough, olasılıksal Hough ve Hough Gradient (daire) yöntemlerinin kendi yazdığımız sürümleri.
- **Kıyaslama:** İki uygulamanın doğruluk, hız ve gürültüye dayanıklılık karşılaştırması.
- **Yol şeridi tespiti:** Kenar bulma, ilgi bölgesi (ROI) ve Hough ile görüntü ve videoda sol/sağ şerit tespiti.
- **Demo:** Parametrelerin canlı değiştirilebildiği etkileşimli arayüz.

## Kurulum
```powershell
git clone https://github.com/amineilayda/hough-transform.git
cd hough-transform
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python data/generate_synthetic.py
```

## Çalıştırma
Komutlar proje klasöründe çalıştırılır. `.venv\Scripts\python` ile sanal ortamın Python'u doğrudan kullanıldığı için ortamı etkinleştirmeye (`activate`) gerek yoktur.

**Etkileşimli demo (Streamlit):** Tarayıcıda açılır, parametreler kaydırma çubuklarıyla ayarlanır. Kapatmak için terminalde `Ctrl+C`.
```powershell
.venv\Scripts\python -m streamlit run demo/app.py
```

**Tek görüntü:** Sonuç `results/` klasörüne kaydedilir; pencerede görmek için sona `--show` eklenir.
```powershell
.venv\Scripts\python main.py --mode opencv --task lanes --input data/real/yol1.jpg
```

**OpenCV ile kendi uygulamamızın kıyası (tespit sayısı ve süre):**
```powershell
.venv\Scripts\python main.py --mode compare --task circles --input data/real/para3.jpg
```

**Paralarda sahte daire fazlaysa oy eşiğini yükseltmek:**
```powershell
.venv\Scripts\python main.py --mode opencv --task circles --input data/real/para3.jpg --param2 70
```

**Toplu kıyaslama (hız grafiği, gürültüye göre doğruluk tablosu ve grafikleri → `results/`):**
```powershell
.venv\Scripts\python -m src.compare.benchmark
```

### Seçenekler
| Seçenek | Değerler / Açıklama |
|---|---|
| `--task` | `lines` (doğru), `linesp` (doğru parçası), `circles` (daire), `lanes` (şerit) |
| `--mode` | `opencv`, `custom` (kendi uygulamamız), `compare` (ikisi, süreleriyle) |
| `--input` | Görüntü veya video dosyası (`data/real/`, `data/synthetic/`, `data/videos/`) |
| `--max-dim` | Uzun kenarı bundan büyük görüntüler küçültülür; varsayılan 800, `0` = küçültme |
| `--param2` | Daire merkez oy eşiği; büyütünce sahte daire azalır (varsayılan 40) |
| `--min-radius`, `--max-radius` | Daire yarıçap aralığı (varsayılan: uzun kenarın %3'ü – %20'si) |
| `--min-dist` | Daire merkezleri arası en küçük mesafe |
| `--show` | Sonucu pencerede göster |

Tüm seçenekler için: `.venv\Scripts\python main.py --help`

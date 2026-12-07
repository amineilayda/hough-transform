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

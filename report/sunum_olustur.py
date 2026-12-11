"""Hough Transform proje sunumunu (.pptx) üretir.

Kullanım (python-pptx ve Pillow kurulu bir ortamda, proje kökünden):
    python report/sunum_olustur.py
Çıktı: report/Hough_Transform_Sunum.pptx
       report/sunum_onizleme/slayt-NN.png  (kontrol için yaklaşık önizleme)

Görseller report/sunum_gorseller/ klasöründen okunur; sayılar projenin
results/ çıktılarından (benchmark_timing.csv, synthetic_metrics.csv) alınmıştır.
"""
import os
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree

ROOT = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(ROOT, "sunum_gorseller")
OUT = os.path.join(ROOT, "Hough_Transform_Sunum.pptx")
PREV = os.path.join(ROOT, "sunum_onizleme")

W, H = 13.333, 7.5
DARK, WHITE, INK, MUTE = "0B0F0D", "FFFFFF", "15191A", "5A625D"
ACC, HOT, PANEL, LINE = "00A862", "E0307A", "EEF4F0", "D5DFD8"
LIGHT_ON_DARK, MUTE_ON_DARK = "E8EEE9", "9FB0A6"
FONT = "Calibri"

# --------------------------------------------------------------------------
# Slayt tanımı: her slayt {bg, items, notes}; item türleri: rect, text, img, chart
# --------------------------------------------------------------------------
def rect(x, y, w, h, fill, radius=0.0, line=None, shape="rect"):
    return dict(k="rect", x=x, y=y, w=w, h=h, fill=fill, radius=radius, line=line, shape=shape)

def text(x, y, w, h, paras, size=16, color=INK, bold=False, align="l", anchor="t", bullets=False, spacing=6):
    if isinstance(paras, str):
        paras = [paras]
    return dict(k="text", x=x, y=y, w=w, h=h, paras=paras, size=size, color=color, bold=bold,
                align=align, anchor=anchor, bullets=bullets, spacing=spacing)

def img(name, x, y, w, h, frame=None):
    return dict(k="img", path=os.path.join(IMG, name), x=x, y=y, w=w, h=h, frame=frame)

def chart(x, y, w, h, kind, cats, series, colors, title, number_format='0', max_v=None):
    return dict(k="chart", x=x, y=y, w=w, h=h, kind=kind, cats=cats, series=series,
                colors=colors, title=title, fmt=number_format, max_v=max_v)

def title(t, dark=False):
    return text(0.6, 0.45, W - 1.2, 0.9, t, size=36, bold=True, color=LIGHT_ON_DARK if dark else INK, anchor="t")

def caption(x, y, w, t, dark=False, size=12, h=0.4):
    return text(x, y, w, h, t, size=size, color=MUTE_ON_DARK if dark else MUTE)

def step_dot(x, y, n, d=0.42):
    return [rect(x, y, d, d, ACC, shape="oval"),
            text(x, y, d, d, str(n), size=16, bold=True, color=WHITE, align="c", anchor="m")]

def label_chip(x, y, w, t, fill=ACC, color=WHITE, h=0.42, size=14):
    return [rect(x, y, w, h, fill, radius=0.5), text(x, y, w, h, t, size=size, bold=True, color=color, align="c", anchor="m")]

S = []

# 1 — Kapak
S.append(dict(bg=DARK, notes=(
    "Merhaba. Projemizin konusu Hough Transform. Önce yöntemin nasıl çalıştığını anlatacağım, "
    "sonra projemizde OpenCV ile yaptığımız uygulamayı, aynı yöntemleri sıfırdan nasıl yazdığımızı "
    "ve sonuçları nasıl karşılaştırdığımızı göstereceğim. Sağdaki görsel bizim kodumuzun ürettiği bir Hough uzayı."),
    items=[
        text(0.7, 1.7, 5.9, 2.4, "Hough Transform ile doğru, daire ve yol şeridi tespiti", size=44, bold=True, color=LIGHT_ON_DARK),
        text(0.7, 4.25, 5.6, 1.0, "OpenCV uygulaması, sıfırdan Python/NumPy uygulaması ve ikisinin karşılaştırması",
             size=18, color=MUTE_ON_DARK),
        text(0.7, 5.6, 5.6, 0.5, "Bilgisayarlı Görü dersi · Dönem projesi", size=16, color=ACC, bold=True),
        img("acc_sentetik.png", 6.9, 1.3, 5.9, 4.9),
    ]))

# 1b — Nedir
items = [title("Hough Transform nedir?"),
         text(0.6, 1.45, 12.1, 1.3,
              "Görüntüde dağınık duran noktalardan doğru, daire gibi parametrik şekilleri bulan bir oylama yöntemidir. "
              "Her kenar pikseli, kendisinden geçebilecek bütün şekillere oy verir; en çok oy toplayan şekiller görüntüde gerçekten vardır.",
              size=20),
         rect(0.6, 2.95, 12.1, 1.05, PANEL, radius=0.08)]
for i, (a, b) in enumerate([("Girdi", "kenar pikselleri"), ("Dönüşüm", "piksel → parametre uzayında eğri"),
                            ("Oylama", "akümülatör tablosu"), ("Çıktı", "en çok oy alan şekiller")]):
    x0 = 0.85 + i * 3.0
    items += [text(x0, 3.05, 2.6, 0.45, a, size=17, bold=True, color=ACC),
              text(x0, 3.47, 2.7, 0.45, b, size=14, color=INK)]
    if i < 3:
        items.append(rect(x0 + 2.62, 3.33, 0.25, 0.3, LINE, shape="arrow"))
items.append(text(0.6, 4.3, 6.0, 0.5, "Tarihçe", size=18, bold=True))
hist = [("1962", "Paul Hough", "Kabarcık odasında parçacık izlerini bulmak için patent"),
        ("1972", "Duda ve Hart", "Bugün kullanılan ρ–θ gösterimi; dikey doğru sorunu çözüldü"),
        ("1981", "Ballard", "Genelleştirilmiş Hough: herhangi bir şekil"),
        ("2000", "Matas ve ark.", "Olasılıksal Hough (OpenCV HoughLinesP)")]
items.append(rect(0.6, 5.22, 12.1, 0.04, LINE))
for i, (y_, who, what) in enumerate(hist):
    x0 = 0.6 + i * 3.1
    items += [rect(x0, 5.08, 0.32, 0.32, ACC, shape="oval"),
              text(x0 + 0.42, 4.95, 2.5, 0.55, y_, size=20, bold=True, color=ACC, anchor="m"),
              text(x0, 5.5, 2.9, 0.4, who, size=15, bold=True),
              text(x0, 5.88, 2.9, 1.0, what, size=13, color=MUTE)]
S.append(dict(bg=WHITE, items=items, notes=(
    "Hough Transform, görüntüdeki dağınık kenar noktalarından doğru ve daire gibi matematiksel olarak tanımlanabilen şekilleri bulan "
    "bir yöntemdir. Temel fikir oylamadır: her kenar pikseli kendisinden geçebilecek bütün şekillere bir oy verir, en çok oy alan "
    "şekiller görüntüde gerçekten vardır. Yöntemi 1962'de Paul Hough, parçacık fiziğinde kabarcık odası fotoğraflarındaki izleri bulmak "
    "için patentledi. 1972'de Duda ve Hart bugün kullandığımız rho-teta gösterimini önerdi. 1981'de Ballard yöntemi herhangi bir şekle "
    "genelleştirdi, 2000'de de OpenCV'deki olasılıksal sürüm geliştirildi.")))

# 1c — Nerede kullanılır
apps = [("yol3_serit_opencv.jpg", "Otonom sürüş", "Şerit takibi, şeritten çıkma uyarısı"),
        ("bina_lines_opencv.jpg", "Mimari ve belge", "Perspektif düzeltme, taranan belgeyi düzleştirme"),
        ("para3_iyi.jpg", "Endüstri ve sayım", "Para, hap, şişe kapağı sayma; delik ve vida kontrolü"),
        ("satranc_linesp_opencv.jpg", "Kamera kalibrasyonu", "Satranç tahtası köşeleri, saha çizgileri")]
items = [title("Nerede kullanılır?")]
for i, (f, a, b) in enumerate(apps):
    x0 = 0.6 + i * 3.08
    items += [rect(x0, 1.5, 2.9, 2.35, PANEL, radius=0.05), img(f, x0 + 0.1, 1.6, 2.7, 2.15),
              text(x0, 3.95, 2.9, 0.45, a, size=17, bold=True),
              text(x0, 4.38, 2.9, 0.8, b, size=14, color=MUTE)]
items += [rect(0.6, 5.45, 12.1, 1.3, PANEL, radius=0.06),
          text(0.85, 5.55, 2.6, 0.5, "Diğer alanlar", size=16, bold=True, color=ACC),
          text(0.85, 6.0, 11.6, 0.7,
               "Tıp: göz bebeği ve iris tespiti, damar ve kemik kenarları  ·  Fizik: parçacık izleri  ·  Robotik: koridor ve duvar çizgileri  ·  "
               "Spor: saha ve top takibi  ·  Uydu görüntüsü: yol, pist ve tarla sınırları",
               size=14)]
S.append(dict(bg=WHITE, items=items, notes=(
    "Hough Transform düz çizgi ya da daire aranan her yerde kullanılır. Otonom araçlarda şerit takibi bunun en bilinen örneği. "
    "Belge tarayıcı uygulamaları kağıdın kenarlarını Hough ile bulup sayfayı düzleştirir. Fabrikalarda para, hap veya şişe kapağı saymak "
    "ve deliklerin yerini kontrol etmek için daire Hough'u kullanılır. Kamera kalibrasyonunda satranç tahtası çizgileri bulunur. "
    "Tıpta göz bebeği ve iris tespiti, sporda saha çizgileri, uydu görüntülerinde yollar da başka örnekler. Bu karelerin hepsi bizim "
    "projemizin çıktıları.")))

# 2 — Problem
S.append(dict(bg=WHITE, notes=(
    "Kenar bulma algoritmaları, örneğin Canny, bize sadece kenar piksellerini verir. Hangi piksellerin aynı "
    "doğruya ait olduğunu söylemez. Kenarlar kopuk, gürültülü ve kısmen kapalı olabilir. Hough Transform bu "
    "dağınık noktalardan şeklin parametrelerini çıkarır."),
    items=[title("Kenar bulmak yetmez: noktaları şekle bağlamak gerekir"),
        rect(0.6, 1.55, 3.5, 4.7, PANEL, radius=0.04), img("bina_orijinal.jpg", 0.75, 1.7, 3.2, 4.4),
        rect(4.75, 1.55, 3.5, 4.7, PANEL, radius=0.04), img("bina_kenar.png", 4.9, 1.7, 3.2, 4.4),
        rect(4.18, 3.7, 0.5, 0.42, ACC, shape="arrow"),
        caption(0.6, 6.32, 3.5, "Girdi görüntü (bina1.jpg)"), caption(4.75, 6.32, 3.5, "Canny kenar haritası"),
        text(8.75, 1.6, 4.0, 4.6, [
            "Canny yalnızca kenar piksellerini işaretler; hangi piksellerin aynı doğruya ait olduğunu bilmez",
            "Kenarlar kopuk, gürültülü ve kısmen kapalıdır",
            "Hough Transform her pikselin olası şekillere oy vermesini sağlar; en çok oy alan şekiller gerçektir",
        ], size=17, bullets=True, spacing=14),
    ]))

# 3 — ρ–θ
S.append(dict(bg=WHITE, notes=(
    "y = mx + b gösteriminde dikey doğrunun eğimi sonsuz olur, parametre uzayı sınırsızlaşır. Bunun yerine "
    "doğruyu orijinden ona inen dikmeyle tanımlarız: dikmenin uzunluğu rho, açısı teta. Teta 0 ile 180 derece, "
    "rho da artı eksi köşegen arasında kalır. İkisi de sınırlı olduğu için oyları sabit boyutlu bir tabloda toplayabiliriz."),
    items=[title("Doğruyu iki sınırlı sayıyla yazmak: ρ ve θ"),
        rect(0.6, 1.55, 5.0, 5.2, PANEL, radius=0.04), img("rho_theta.png", 0.8, 1.7, 4.6, 4.9),
        text(6.2, 1.6, 6.5, 0.9, "ρ = x·cos θ + y·sin θ", size=40, bold=True, color=ACC),
        text(6.2, 2.75, 6.4, 3.8, [
            "y = mx + b dikey doğruda çöker: eğim sonsuz olur",
            "θ: dikmenin açısı, 0° – 180°",
            "ρ: orijine uzaklık, −köşegen … +köşegen",
            "İkisi de sınırlı → oylar sabit boyutlu bir tabloya (akümülatöre) sığar",
        ], size=18, bullets=True, spacing=12),
    ]))

# 4 — Sinüs
S.append(dict(bg=WHITE, notes=(
    "Sabit bir noktadan geçen bütün doğruları düşünün. Teta değiştikçe rho bir sinüs eğrisi çizer. "
    "Yani görüntüdeki her nokta parametre uzayında bir eğri olur. Aynı doğru üzerindeki noktaların eğrileri "
    "tek bir noktada kesişir; o kesişim noktasının koordinatları doğrunun rho ve teta değeridir."),
    items=[title("Bir nokta, parametre uzayında bir sinüs eğrisidir"),
        img("sinusoid.png", 0.6, 1.5, 12.1, 4.75),
        text(0.6, 6.4, 12.1, 0.6, "Aynı doğru üzerindeki 4 noktanın eğrileri tek noktada kesişir: θ = 60°, ρ = 40. Kesişim noktası doğrunun kendisidir.",
             size=16, color=MUTE),
    ]))

# 5 — Oylama
steps = [("Kenar pikselleri", "Gri → Gaussian blur → Canny"),
         ("Akümülatör", "ρ × θ boyutlu, sıfırlarla dolu tablo"),
         ("Oylama", "Her piksel her θ için ρ hesaplar, hücreye +1"),
         ("Tepe seçimi", "Eşik + komşularından büyük olma (NMS)")]
items = [title("Her kenar pikseli oy verir, tepe noktaları doğrudur")]
for i, (h_, d_) in enumerate(steps):
    y0 = 1.65 + i * 1.18
    items += step_dot(0.6, y0, i + 1)
    items += [text(1.2, y0 - 0.06, 4.3, 0.45, h_, size=19, bold=True),
              text(1.2, y0 + 0.4, 4.3, 0.6, d_, size=15, color=MUTE)]
items += [img("acc_sentetik.png", 5.7, 1.45, 7.1, 4.95),
          caption(5.7, 6.45, 7.1, "Bizim kodumuzun akümülatörü: 4 doğrulu sentetik görüntü → 4 parlak tepe. Yeşil: bizim, mavi: OpenCV.")]
S.append(dict(bg=WHITE, items=items, notes=(
    "Algoritma dört adımdır. Önce kenar pikselleri bulunur. Sonra rho çarpı teta boyutlu bir tablo hazırlanır. "
    "Her kenar pikseli her teta değeri için rho hesaplayıp o hücreye bir oy ekler. Son olarak eşiği geçen ve "
    "komşularından büyük olan hücreler seçilir. Sağdaki ısı haritası bizim kodumuzun gerçekten ürettiği akümülatör; "
    "dört doğru dört parlak tepe olarak görünüyor ve bizim bulduğumuz tepelerle OpenCV'ninkiler üst üste biniyor.")))

# 6 — Standart vs olasılıksal
S.append(dict(bg=WHITE, notes=(
    "OpenCV iki doğru fonksiyonu sunar. HoughLines standart yöntemdir, sonsuz doğrular döndürür. HoughLinesP "
    "olasılıksal yöntemdir: noktaları rastgele sırayla işler, bir doğru eşiği geçince o doğru boyunca yürüyüp "
    "parçayı çıkarır. Daha hızlıdır ve uç noktaları verir; satranç tahtasında karelerin kenarlarını parça olarak buluyor."),
    items=[title("İki çeşit doğru: sonsuz doğrular ve doğru parçaları"),
        img("bina_lines_opencv.jpg", 0.6, 1.5, 3.4, 4.55),
        text(4.2, 1.55, 2.3, 0.5, "HoughLines", size=20, bold=True, color=ACC),
        text(4.2, 2.1, 2.3, 3.6, ["Standart Hough", "Çıktı: (ρ, θ)", "Sonsuz doğru, uç nokta yok", "Tüm pikseller oy verir"],
             size=15, bullets=True, spacing=8),
        img("satranc_linesp_opencv.jpg", 6.75, 1.5, 6.0, 4.0),
        text(6.75, 5.65, 2.6, 0.5, "HoughLinesP", size=20, bold=True, color=ACC),
        text(9.2, 5.62, 3.6, 1.4, ["Rastgele örnekleme, daha hızlı", "Çıktı: (x1, y1, x2, y2)"], size=15, bullets=True, spacing=6),
        caption(0.6, 6.15, 3.4, "bina1.jpg, OpenCV, eşik 250"),
    ]))

# 7 — Daire
S.append(dict(bg=WHITE, notes=(
    "Daire için üç parametre gerekir: merkez a, b ve yarıçap r. Klasik yöntem üç boyutlu bir akümülatör ister, "
    "çok yavaştır. OpenCV'nin kullandığı Hough Gradient yöntemi Sobel ile kenarın yönünü bulur. Merkez kenara "
    "dik doğrultuda olduğu için her nokta sadece o çizgi boyunca oy verir. Önce merkezler, sonra her merkez için "
    "yarıçap seçilir. Sağdaki sonuç bizim gradyan uygulamamızın gürültülü sentetik görüntüdeki çıktısı."),
    items=[title("Daire: üç parametreyi gradyan yönüyle ikiye indirmek"),
        text(0.6, 1.5, 6.3, 0.6, "(x − a)² + (y − b)² = r²", size=28, bold=True, color=ACC)]
    + step_dot(0.6, 2.45, 1) + [text(1.2, 2.42, 5.6, 0.9, "Sobel ile her kenar pikselinin gradyan yönü bulunur", size=17)]
    + step_dot(0.6, 3.4, 2) + [text(1.2, 3.37, 5.6, 0.9, "Merkez kenara diktir: oy yalnızca o doğrultu boyunca verilir", size=17)]
    + step_dot(0.6, 4.35, 3) + [text(1.2, 4.32, 5.6, 0.9, "Merkezler seçilir (param2, minDist), sonra her biri için yarıçap histogramı", size=17)]
    + label_chip(0.6, 5.55, 3.1, "3B arama → 2B + 1B", h=0.5, size=16)
    + [text(3.9, 5.55, 3.0, 0.5, "daha az bellek, çok daha hızlı", size=15, color=MUTE, anchor="m"),
       rect(7.4, 1.5, 5.3, 5.3, DARK, radius=0.03), img("daire_sentetik_custom.png", 7.55, 1.65, 5.0, 5.0),
       caption(7.4, 6.85, 5.3, "Bizim uygulama, gürültü σ = 25: 4 dairenin 4'ü bulundu")]))

# 8 — Bölüm: Projemiz
cards = [("Çıktı 1", "OpenCV uygulaması", "HoughLines, HoughLinesP ve HoughCircles ile doğru ve daire tespiti"),
         ("Çıktı 2", "Sıfırdan uygulama", "Aynı üç yöntemi NumPy ile yazdık, OpenCV ile doğruluk ve hız kıyasladık"),
         ("Uygulama", "Yol şeridi ve demo", "Hough altyapısıyla şerit tespiti ve canlı Streamlit arayüzü")]
items = [text(0.7, 1.0, 11.9, 1.0, "Projemiz", size=48, bold=True, color=LIGHT_ON_DARK),
         text(0.7, 2.0, 11.0, 0.6, "Ödevin istediği iki çıktı ve üzerine eklediğimiz uygulama", size=20, color=MUTE_ON_DARK)]
for i, (a, b, c) in enumerate(cards):
    x0 = 0.7 + i * 4.05
    items += [rect(x0, 3.0, 3.8, 3.4, "16201B", radius=0.05),
              text(x0 + 0.3, 3.25, 3.2, 0.45, a, size=16, bold=True, color=ACC),
              text(x0 + 0.3, 3.75, 3.2, 0.9, b, size=24, bold=True, color=LIGHT_ON_DARK),
              text(x0 + 0.3, 4.75, 3.2, 1.5, c, size=15, color=MUTE_ON_DARK)]
S.append(dict(bg=DARK, items=items, notes=(
    "Şimdi projemize geçiyorum. Ödev iki çıktı istiyordu: OpenCV ile uygulama ve OpenCV'nin kullandığı yöntemi "
    "kendimiz yazıp karşılaştırma. Biz bunun üzerine yol şeridi tespiti uygulamasını ve canlı bir demo arayüzünü ekledik.")))

# 9 — Akış
flow = [("Veri", "sentetik + gerçek", "data/"), ("Ön işleme", "blur + Canny", "preprocess.py"),
        ("OpenCV", "Çıktı 1", "opencv_impl/"), ("Bizim kod", "Çıktı 2", "custom_impl/"),
        ("Kıyaslama", "doğruluk + hız", "compare/"), ("Uygulama", "şerit + demo", "applications/, demo/")]
items = [title("Projenin akışı: aynı girdi, iki uygulama, tek kıyas")]
bw, gap = 1.78, 0.33
for i, (a, b, c) in enumerate(flow):
    x0 = 0.6 + i * (bw + gap)
    fill = ACC if i in (2, 3) else PANEL
    col = WHITE if i in (2, 3) else INK
    items += [rect(x0, 2.2, bw, 1.6, fill, radius=0.08),
              text(x0, 2.35, bw, 0.5, a, size=19, bold=True, color=col, align="c"),
              text(x0, 2.9, bw, 0.7, b, size=14, color=col, align="c"),
              text(x0, 3.95, bw, 0.6, c, size=12, color=MUTE, align="c")]
    if i < len(flow) - 1:
        items.append(rect(x0 + bw + 0.05, 2.85, 0.23, 0.3, LINE, shape="arrow"))
items += [rect(0.6, 4.9, 12.1, 1.75, PANEL, radius=0.04),
          text(0.9, 5.05, 11.6, 1.5, [
              "Aynı kenar haritası ve aynı parametrelerle iki uygulama yan yana çalışır; adil kıyas için daire tespitinde iki tarafa da aynı Gaussian ön işleme verilir",
              "Doğruluk, sentetik görüntülerin yanındaki JSON dosyalarındaki gerçek değerlere göre ölçülür; OpenCV'nin çıktısı referans alınmaz",
          ], size=15, bullets=True, spacing=8)]
S.append(dict(bg=WHITE, items=items, notes=(
    "Projenin akışı soldan sağa. Veriyi ön işleyip kenar haritası çıkarıyoruz. Aynı kenar haritası hem OpenCV'ye "
    "hem bizim koda giriyor. Sonra ikisini doğruluk ve hız açısından kıyaslıyoruz. En sonda bu altyapıyı şerit tespitinde "
    "kullanıyoruz. Kıyasın adil olması için iki tarafa aynı ön işlemeyi veriyoruz ve doğruluğu bağımsız gerçek değerlerle ölçüyoruz.")))

# 10 — Veri seti
items = [title("Veri seti: sentetik ve gerçek görüntüler")]
thumbs = [("thumb_bina2.jpg", "Bina"), ("thumb_satranc2.jpg", "Satranç"), ("thumb_para2.jpg", "Madeni para"), ("thumb_yol2.jpg", "Yol")]
for i, (f, n) in enumerate(thumbs):
    x0 = 0.6 + i * 2.05
    items += [rect(x0, 1.55, 1.9, 2.55, PANEL, radius=0.05), img(f, x0 + 0.1, 1.65, 1.7, 2.1),
              text(x0, 3.75, 1.9, 0.35, n, size=13, color=MUTE, align="c")]
items += [img("sentetik_lines.png", 0.6, 4.35, 2.3, 2.3), img("daire_sentetik_opencv.png", 3.05, 4.35, 2.3, 2.3),
          img("road_noise0_serit_opencv.jpg", 5.5, 4.35, 2.9, 2.3),
          text(8.95, 1.55, 3.8, 0.95, "12", size=54, bold=True, color=ACC),
          text(8.95, 2.5, 3.8, 0.8, "gerçek fotoğraf: bina, satranç, para, yol", size=16, color=MUTE),
          text(8.95, 3.55, 3.8, 0.95, "10", size=54, bold=True, color=ACC),
          text(8.95, 4.5, 3.8, 1.3, "sentetik görüntü, 4 gürültü seviyesi (σ = 0, 10, 25, 50); her birinin gerçek parametreleri JSON'da", size=16, color=MUTE),
          caption(0.6, 6.7, 7.8, "Sentetik doğru, daire ve yol görüntüleri: data/generate_synthetic.py")]
S.append(dict(bg=WHITE, items=items, notes=(
    "Veri setimizde iki tür görüntü var. Gerçek fotoğraflar yöntemin gerçek hayatta nasıl davrandığını gösteriyor. "
    "Sentetik görüntüleri ise kendimiz ürettik; çizdiğimiz doğruların ve dairelerin gerçek parametrelerini bildiğimiz için "
    "doğruluğu kesin olarak ölçebiliyoruz. Dört farklı gürültü seviyesi var.")))

# 11 — Çıktı 1 ve 2
items = [title("Çıktı 1 ve 2: aynı doğrular, çok farklı hız")]
for i, (f, n, a, b) in enumerate([("bina_lines_custom.jpg", "Bizim kod (NumPy)", "44 doğru", "2079 ms"),
                                    ("bina_lines_opencv.jpg", "OpenCV (C++)", "50 doğru", "34 ms")]):
    x0 = 0.6 + i * 3.75
    items += [img(f, x0, 1.5, 3.55, 4.75), text(x0, 6.32, 3.55, 0.45, n, size=16, bold=True, color=ACC if i == 0 else INK)]
items += [text(8.3, 1.5, 4.4, 0.6, "bina1.jpg · 600×800 · eşik 250", size=15, color=MUTE),
          text(8.3, 2.2, 4.4, 1.0, "~60×", size=60, bold=True, color=ACC),
          text(8.3, 3.25, 4.4, 0.9, "OpenCV bu görüntüde bizim kodumuzdan yaklaşık 60 kat hızlı", size=16, color=MUTE),
          text(8.3, 4.35, 4.4, 2.3, [
              "Bulunan doğrular aynı yerlerde: pencere ve kat kenarları",
              "Sayı farkı tepe seçiminden: OpenCV yalnızca 4 komşuya bakar, biz 5×5 pencerede bastırırız",
          ], size=15, bullets=True, spacing=8)]
S.append(dict(bg=WHITE, items=items, notes=(
    "Burada Çıktı 1 ile Çıktı 2'yi aynı görüntüde yan yana görüyorsunuz. İki uygulama da pencere ve kat kenarlarını "
    "buluyor. Sayı farkı tepe seçimi stratejisinden geliyor: biz 5'e 5 pencerede komşuları bastırıyoruz, bu da yakın "
    "doğruları birleştiriyor. Hız farkı ise çok büyük; OpenCV C++ ile yazılmış ve optimize edilmiş.")))

# 12 — Isı haritası gerçek
S.append(dict(bg=WHITE, notes=(
    "Bu görsel en sevdiğimiz çıktı. Gerçek bina fotoğrafının akümülatörü. Tepe noktaları teta sıfır ve doksan derece "
    "civarında toplanıyor, yani dikey ve yatay kenarlar. Yeşil daireler bizim bulduğumuz tepeler, mavi çarpılar OpenCV'nin "
    "doğruları. Üst üste binmeleri iki uygulamanın aynı doğruları bulduğunu gösteriyor."),
    items=[title("Hough uzayında iki uygulama üst üste biniyor"),
        img("acc_bina.png", 0.6, 1.45, 8.6, 4.3),
        text(9.5, 1.6, 3.2, 4.4, [
            "Tepeler θ ≈ 0° ve 90° civarında: binanın dikey ve yatay kenarları",
            "Yeşil daire: bizim find_peaks tepelerimiz",
            "Mavi çarpı: OpenCV'nin doğruları",
            "Üst üste binmeleri Çıktı 2'nin doğruluğunun görsel kanıtı",
        ], size=15, bullets=True, spacing=10),
        caption(0.6, 5.85, 8.6, "Renk: log(1 + oy). Bu görünüm canlı demoda da var (Streamlit → Canlı Görsel → Standart Doğru)."),
    ]))

# 13 — Doğruluk
noise = ["σ = 0", "σ = 10", "σ = 25", "σ = 50"]
S.append(dict(bg=WHITE, notes=(
    "Doğruluğu sentetik görüntülerde, bağımsız gerçek değerlerle ölçtük. Dairelerde bizim uygulamamız gürültü 25'e kadar "
    "OpenCV ile aynı, F1 skoru 1. En yüksek gürültüde iki sahte daire bulduğu için 0.8'e düşüyor. Doğrularda iki uygulama da "
    "dört doğrunun dördünü buluyor; precision düşük çünkü sentetik çizgiler 2 piksel kalın ve her çizginin iki kenarı ayrı "
    "doğru olarak bulunuyor."),
    items=[title("Doğruluk: gürültü artarken iki uygulama"),
        chart(0.6, 1.5, 7.4, 5.0, "bar", noise, [("Bizim kod", [1.0, 1.0, 1.0, 0.8]), ("OpenCV", [1.0, 1.0, 1.0, 1.0])],
              [ACC, "9AA59E"], "Daire tespiti F1 skoru (sentetik, 4 daire)", number_format='0.0#', max_v=1.2),
        text(8.4, 1.6, 4.3, 0.9, "1.0", size=54, bold=True, color=ACC),
        text(8.4, 2.5, 4.3, 0.9, "Dairede F1, gürültü σ = 25'e kadar iki uygulamada da", size=16, color=MUTE),
        text(8.4, 3.6, 4.3, 2.9, [
            "σ = 50'de bizim kod 2 sahte daire buluyor (F1 = 0.8)",
            "Doğrularda iki uygulama da 4 doğrunun 4'ünü buluyor (recall = 1.0)",
            "Doğrularda precision ~0.3: 2 px kalın çizginin iki kenarı ayrı doğru sayılıyor",
        ], size=15, bullets=True, spacing=8),
    ]))

# 14 — Hız
S.append(dict(bg=WHITE, notes=(
    "Hız tarafında üç seviye var. Akümülatörü saf Python döngüsüyle yazınca 3.6 saniye sürüyor. Aynı hesabı NumPy ile "
    "vektörize edince 128 milisaniyeye iniyor, yaklaşık 28 kat. İki sürüm birebir aynı akümülatörü üretiyor. OpenCV ise "
    "5 milisaniye; bizim tam HoughLines'ımızdan yaklaşık 29 kat hızlı, çünkü C++ ve düşük seviye optimizasyon kullanıyor."),
    items=[title("Hız: döngüden NumPy'a 28×, NumPy'dan C++'a 29×"),
        chart(0.6, 1.5, 7.6, 5.0, "barh", ["Saf Python döngü (akümülatör)", "NumPy vektörize (akümülatör)", "Bizim HoughLines (tam)", "OpenCV HoughLines"],
              [("Süre (ms)", [3616.5, 127.9, 147.9, 5.1])], [ACC], "Süre, ms (sentetik 400×400, daha kısa daha iyi)", number_format='#,##0.0'),
        text(8.6, 1.6, 4.1, 0.9, "28×", size=54, bold=True, color=ACC),
        text(8.6, 2.5, 4.1, 0.8, "döngü → NumPy; iki sürümün akümülatörü birebir aynı (fark = 0)", size=15, color=MUTE),
        text(8.6, 3.55, 4.1, 0.9, "29×", size=54, bold=True, color=INK),
        text(8.6, 4.45, 4.1, 0.8, "bizim HoughLines → OpenCV", size=15, color=MUTE),
        text(8.6, 5.3, 4.1, 1.3, "OpenCV'nin farkı: derlenmiş C++ döngüleri ve önceden hesaplanmış sin/cos tabloları", size=15),
    ]))

# 15 — Şerit
pipe = ["Top-hat", "Beyaz/sarı", "Şekil filtresi", "İskelet", "HoughLinesP", "Eğim filtresi", "(ρ, θ) kümeleme"]
items = [title("Uygulama: yol şeridi tespiti")]
x0 = 0.6
for i, p in enumerate(pipe):
    w_ = 0.32 + 0.115 * len(p)
    hl = p == "HoughLinesP"
    items += label_chip(x0, 1.5, w_, p, fill=ACC if hl else PANEL, color=WHITE if hl else INK, size=13)
    x0 += w_ + 0.12
for i, (f, n, col) in enumerate([("yol3_maske.png", "Şerit boyası maskesi (iskelet)", INK),
                                  ("yol3_serit_opencv.jpg", "OpenCV HoughLinesP: 4 şerit", INK),
                                  ("yol3_serit_custom.jpg", "Bizim hough_lines_p: 4 şerit", ACC)]):
    xi = 0.6 + i * 2.75
    items += [img(f, xi, 2.2, 2.6, 3.9), text(xi, 6.15, 2.6, 0.6, n, size=13, bold=True, color=col)]
items += [text(9.0, 2.2, 3.7, 0.5, "Ne değişti?", size=18, bold=True),
          text(9.0, 2.75, 3.7, 2.5, [
              "Kenar yerine boya maskesi: araç ve gölge kenarları Hough'a hiç girmez",
              "Kesikli şeridin parçaları (ρ, θ) yakınlığıyla tek şeride birleşir",
              "Zayıf kümeler elenir: yüzlerce parça yerine 3–6 şerit",
          ], size=14, bullets=True, spacing=8),
          rect(9.0, 5.35, 3.7, 1.35, PANEL, radius=0.06),
          text(9.2, 5.42, 3.4, 0.55, "≤ 5 px", size=28, bold=True, color=ACC),
          text(9.2, 5.98, 3.4, 0.7, "sentetik yolda (σ = 15) iki şeridin uç noktalarının gerçek değerden sapması", size=12, color=MUTE)]
S.append(dict(bg=WHITE, items=items, notes=(
    "Uygulama olarak yol şeridi tespiti yaptık. Kenar haritası yerine önce yol boyasını buluyoruz: top-hat filtresi koyu asfalt "
    "üzerindeki ince parlak yapıları öne çıkarıyor, renk kapısı yalnızca beyaz ve sarıyı tutuyor, şekil filtresi de araç gibi "
    "tıknaz bileşenleri atıyor. Maskeyi tek piksel kalınlığa indirip HoughLinesP uyguluyoruz. Son adımda aynı doğru üzerindeki "
    "parçaları rho-teta uzayında kümeleyerek kesikli şeritleri tek şeride birleştiriyoruz. Aynı hat hem OpenCV ile hem bizim "
    "olasılıksal Hough'umuzla çalışıyor ve iki taraf da bu fotoğrafta aynı dört şeridi buluyor.")))

# 16 — Zor durumlar
hard = [("para1_zor.jpg", "Eğik açıdan paralar", "Paralar elips görünür; daire modeli uymaz, sahte daireler çıkar"),
        ("satranc_lines.jpg", "Standart Hough, satranç", "Bulanık arka plan ve perspektif: eşik 250 ile tek doğru kalıyor"),
        ("yol1_varsayilan.jpg", "Yatay akan yol", "Varsayılan eğim filtresi yatay şeritleri eler: 0 şerit. Min eğim 0 ile 6 şerit")]
items = [title("Zor durumlar: yöntemin sınırları")]
for i, (f, a, b) in enumerate(hard):
    x0 = 0.6 + i * 4.1
    items += [rect(x0, 1.5, 3.9, 3.2, PANEL, radius=0.04), img(f, x0 + 0.1, 1.6, 3.7, 3.0),
              text(x0, 4.85, 3.9, 0.45, a, size=18, bold=True),
              text(x0, 5.3, 3.9, 1.0, b, size=15, color=MUTE)]
items += [rect(0.6, 6.35, 12.1, 0.62, PANEL, radius=0.3),
          text(0.85, 6.35, 11.7, 0.62, "Hough parametrik bir modele dayanır: şekil modele uymuyorsa veya parametreler veriye göre ayarlanmazsa sonuç bozulur.",
               size=15, anchor="m")]
S.append(dict(bg=WHITE, items=items, notes=(
    "Yöntemin sınırlarını da göstermek istiyoruz. Eğik açıdan çekilen paralar elips gibi göründüğü için daire modeli uymuyor. "
    "Satranç fotoğrafında standart Hough yüksek eşikte tek doğru buluyor; burada olasılıksal Hough çok daha iyi. Yolun yatay aktığı "
    "kuşbakışı fotoğrafta, araç kameraları için koyduğumuz eğim filtresi bütün şeritleri eliyor; filtreyi kapatınca altı şerit bulunuyor. "
    "Yani sonuç parametre seçimine bağlı; örneğin para3'te param2'yi 70 yapınca daire sonucu da düzeliyor.")))

# 17 — Demo
S.append(dict(bg=WHITE, notes=(
    "Şimdi canlı demoya geçiyorum. Streamlit arayüzünde görüntü seçip görevi ve modu belirliyoruz. Parametreleri "
    "kaydırdıkça bizim kodumuz ve OpenCV aynı anda çalışıyor, tespit sayıları ve süreleri üstte görünüyor."),
    items=[title("Canlı demo: Streamlit arayüzü"),
        rect(0.6, 1.5, 8.2, 5.0, DARK, radius=0.02), img("arayuz.jpg", 0.7, 1.6, 8.0, 4.8),
        text(9.2, 1.55, 3.5, 4.9, [
            "Canlı Görsel: parametreler kaydırıldıkça bizim kod ve OpenCV yan yana",
            "Hough uzayı ısı haritası",
            "Video şerit tespiti",
            "Hız ve vektörizasyon benchmark",
            "Algoritma seçim rehberi",
        ], size=15, bullets=True, spacing=10),
        caption(0.6, 6.6, 8.2, ".venv\\Scripts\\python -m streamlit run demo/app.py"),
    ]))

# 18 — Sonuç
items = [text(0.7, 0.8, 11.9, 1.0, "Sonuç", size=48, bold=True, color=LIGHT_ON_DARK)]
conc = [("Doğru ve daire tespitini OpenCV ile uyguladık ve aynı yöntemleri sıfırdan yazdık", "Çıktı 1 + Çıktı 2"),
        ("Bizim kod dairede σ = 25'e kadar OpenCV ile aynı doğrulukta (F1 = 1.0)", "Doğruluk"),
        ("NumPy döngüden 28× hızlı; OpenCV C++ sayesinde bizden 29× hızlı", "Hız"),
        ("Hough gürültüye dayanıklı ama modele ve parametreye bağımlı", "Ders")]
for i, (a, b) in enumerate(conc):
    y0 = 2.05 + i * 1.02
    items += [text(0.7, y0, 2.6, 0.6, b, size=16, bold=True, color=ACC, anchor="m"),
              text(3.3, y0, 9.3, 0.6, a, size=20, color=LIGHT_ON_DARK, anchor="m")]
items += [text(0.7, 6.3, 11.9, 0.7, "Teşekkürler · Sorular?", size=26, bold=True, color=LIGHT_ON_DARK)]
S.append(dict(bg=DARK, items=items, notes=(
    "Özetle: iki çıktıyı da tamamladık. Kendi uygulamamız doğrulukta OpenCV'ye çok yakın, hızda ise C++ optimizasyonu "
    "sayesinde OpenCV açık ara önde. Hough gürültüye dayanıklı ama parametre seçimi ve şeklin modele uyması kritik. Teşekkürler.")))

# --------------------------------------------------------------------------
# PPTX yazımı
# --------------------------------------------------------------------------
def rgb(h): return RGBColor.from_string(h)

def fit_box(path, x, y, w, h):
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    nw, nh = iw * s, ih * s
    return x + (w - nw) / 2, y + (h - nh) / 2, nw, nh

def add_bullet(p, on):
    pPr = p._p.get_or_add_pPr()
    if on:
        pPr.set("marL", str(Emu(Inches(0.28)))); pPr.set("indent", str(-Emu(Inches(0.28))))
        bu = etree.SubElement(pPr, qn("a:buFont")); bu.set("typeface", "Arial")
        bc = etree.SubElement(pPr, qn("a:buChar")); bc.set("char", "•")
    else:
        etree.SubElement(pPr, qn("a:buNone"))

SHAPES = {"rect": MSO_SHAPE.RECTANGLE, "oval": MSO_SHAPE.OVAL, "arrow": MSO_SHAPE.RIGHT_ARROW}

def build_pptx():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    blank = prs.slide_layouts[6]
    for si, sd in enumerate(S, 1):
        sl = prs.slides.add_slide(blank)
        sl.background.fill.solid(); sl.background.fill.fore_color.rgb = rgb(sd["bg"])
        for n, it in enumerate(sd["items"]):
            k = it["k"]
            if k == "rect":
                shp_type = MSO_SHAPE.ROUNDED_RECTANGLE if it["radius"] and it["shape"] == "rect" else SHAPES[it["shape"]]
                sh = sl.shapes.add_shape(shp_type, Inches(it["x"]), Inches(it["y"]), Inches(it["w"]), Inches(it["h"]))
                if shp_type == MSO_SHAPE.ROUNDED_RECTANGLE:
                    sh.adjustments[0] = min(0.5, it["radius"])
                sh.fill.solid(); sh.fill.fore_color.rgb = rgb(it["fill"])
                sh.line.fill.background(); sh.shadow.inherit = False
                sh.name = f"Sekil {n}"
            elif k == "img":
                x, y, w, h = fit_box(it["path"], it["x"], it["y"], it["w"], it["h"])
                pic = sl.shapes.add_picture(it["path"], Inches(x), Inches(y), Inches(w), Inches(h))
                pic.name = os.path.basename(it["path"])
            elif k == "text":
                tb = sl.shapes.add_textbox(Inches(it["x"]), Inches(it["y"]), Inches(it["w"]), Inches(it["h"]))
                tf = tb.text_frame; tf.word_wrap = True
                tf.margin_left = tf.margin_right = Inches(0.05); tf.margin_top = tf.margin_bottom = Inches(0.03)
                tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE}[it["anchor"]]
                for pi, ptxt in enumerate(it["paras"]):
                    p = tf.paragraphs[0] if pi == 0 else tf.add_paragraph()
                    p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER}[it["align"]]
                    if len(it["paras"]) > 1: p.space_after = Pt(it["spacing"])
                    add_bullet(p, it["bullets"])
                    r = p.add_run(); r.text = ptxt
                    f = r.font; f.name = FONT; f.size = Pt(it["size"]); f.bold = it["bold"]; f.color.rgb = rgb(it["color"])
                tb.name = f"Metin {n}"
            elif k == "chart":
                cd = CategoryChartData(); cd.categories = it["cats"]
                for name, vals in it["series"]: cd.add_series(name, vals)
                ctype = XL_CHART_TYPE.COLUMN_CLUSTERED if it["kind"] == "bar" else XL_CHART_TYPE.BAR_CLUSTERED
                gf = sl.shapes.add_chart(ctype, Inches(it["x"]), Inches(it["y"]), Inches(it["w"]), Inches(it["h"]), cd)
                ch = gf.chart
                ch.font.name = FONT; ch.font.size = Pt(13); ch.font.color.rgb = rgb(MUTE)
                ch.has_title = True; ch.chart_title.text_frame.text = it["title"]
                tp = ch.chart_title.text_frame.paragraphs[0].runs[0].font
                tp.size = Pt(15); tp.bold = True; tp.color.rgb = rgb(INK); tp.name = FONT
                plot = ch.plots[0]; plot.gap_width = 60
                if it["kind"] == "bar": plot.overlap = -10
                plot.has_data_labels = True
                dl = plot.data_labels; dl.number_format = it["fmt"]; dl.number_format_is_linked = False
                dl.position = XL_LABEL_POSITION.OUTSIDE_END; dl.font.size = Pt(13); dl.font.color.rgb = rgb(INK)
                for s_, col in zip(plot.series, it["colors"]):
                    s_.format.fill.solid(); s_.format.fill.fore_color.rgb = rgb(col)
                va = ch.value_axis; va.has_major_gridlines = True
                va.major_gridlines.format.line.color.rgb = rgb(LINE); va.format.line.fill.background()
                va.tick_labels.font.size = Pt(12)
                if it["max_v"]: va.maximum_scale = it["max_v"]; va.minimum_scale = 0
                if it["kind"] == "barh":
                    va.visible = False; va.has_major_gridlines = False
                    ch.category_axis.reverse_order = True
                ch.category_axis.tick_labels.font.size = Pt(13); ch.category_axis.format.line.color.rgb = rgb(LINE)
                ch.has_legend = len(it["series"]) > 1
                if ch.has_legend:
                    ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(13)
                gf.name = f"Grafik {n}"
        sl.notes_slide.notes_text_frame.text = sd["notes"]
    prs.core_properties.title = "Hough Transform ile doğru, daire ve yol şeridi tespiti"
    prs.save(OUT)

# --------------------------------------------------------------------------
# Önizleme (yaklaşık): aynı tanımı Pillow ile çizer, taşan metni kırmızı işaretler
# --------------------------------------------------------------------------
DPI = 110
FONTS = {}
def font(size, bold):
    key = (size, bold)
    if key not in FONTS:
        f = "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf"
        FONTS[key] = ImageFont.truetype(f, int(size * DPI / 72))
    return FONTS[key]

def wrap(d, s, f, maxw):
    lines, cur = [], ""
    for w_ in s.split():
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=f) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def px(v): return int(round(v * DPI))

def preview():
    os.makedirs(PREV, exist_ok=True)
    problems = []
    for si, sd in enumerate(S, 1):
        im = Image.new("RGB", (px(W), px(H)), "#" + sd["bg"]); d = ImageDraw.Draw(im)
        for it in sd["items"]:
            k = it["k"]
            if k == "rect":
                box = [px(it["x"]), px(it["y"]), px(it["x"] + it["w"]), px(it["y"] + it["h"])]
                if it["shape"] == "oval": d.ellipse(box, fill="#" + it["fill"])
                elif it["shape"] == "arrow": d.polygon([(box[0], box[1] + (box[3]-box[1])*.25), (box[0] + (box[2]-box[0])*.6, box[1] + (box[3]-box[1])*.25), (box[0] + (box[2]-box[0])*.6, box[1]), (box[2], (box[1]+box[3])/2), (box[0] + (box[2]-box[0])*.6, box[3]), (box[0] + (box[2]-box[0])*.6, box[1] + (box[3]-box[1])*.75), (box[0], box[1] + (box[3]-box[1])*.75)], fill="#" + it["fill"])
                else: d.rounded_rectangle(box, radius=int(min(box[2]-box[0], box[3]-box[1]) * it["radius"]), fill="#" + it["fill"])
            elif k == "img":
                x, y, w, h = fit_box(it["path"], it["x"], it["y"], it["w"], it["h"])
                pic = Image.open(it["path"]).convert("RGB").resize((max(1, px(w)), max(1, px(h))))
                im.paste(pic, (px(x), px(y)))
            elif k == "chart":
                x, y, w, h = it["x"], it["y"], it["w"], it["h"]
                d.rectangle([px(x), px(y), px(x+w), px(y+h)], outline="#" + LINE)
                d.text((px(x) + 8, px(y) + 6), it["title"], font=font(15, True), fill="#" + INK)
                allv = [v for _, vs in it["series"] for v in vs]; mx = it["max_v"] or max(allv) * 1.15
                n_c, n_s = len(it["cats"]), len(it["series"])
                for ci, c in enumerate(it["cats"]):
                    for sj, (_, vs) in enumerate(it["series"]):
                        col = "#" + it["colors"][sj]
                        if it["kind"] == "bar":
                            slot = (w - 0.8) / n_c; bw = slot * 0.7 / n_s
                            bx = x + 0.6 + ci * slot + slot * 0.15 + sj * bw; bh = (h - 1.3) * vs[ci] / mx
                            d.rectangle([px(bx), px(y + h - 0.5 - bh), px(bx + bw), px(y + h - 0.5)], fill=col)
                            d.text((px(bx), px(y + h - 0.5 - bh) - 18), f"{vs[ci]:g}", font=font(13, False), fill="#" + INK)
                        else:
                            slot = (h - 0.9) / n_c; by = y + 0.7 + ci * slot; bl = (w - 3.4) * vs[ci] / mx
                            d.rectangle([px(x + 2.9), px(by), px(x + 2.9 + bl), px(by + slot * 0.6)], fill=col)
                            d.text((px(x + 2.95 + bl) + 4, px(by)), f"{vs[ci]:,.1f}", font=font(13, False), fill="#" + INK)
                    lx = px(x + 0.6 + ci * (w - 0.8) / n_c) if it["kind"] == "bar" else px(x + 0.1)
                    ly = px(y + h - 0.42) if it["kind"] == "bar" else px(y + 0.7 + ci * (h - 0.9) / n_c)
                    d.text((lx, ly), c, font=font(13, False), fill="#" + MUTE)
            elif k == "text":
                f = font(it["size"], it["bold"]); indent = 0.28 if it["bullets"] else 0
                maxw = px(it["w"] - 0.1 - indent); lh = f.size * 1.2
                blocks = [wrap(d, p, f, maxw) for p in it["paras"]]
                total = sum(len(b) for b in blocks) * lh + (len(blocks) - 1) * it["spacing"] * DPI / 72
                widest = max((d.textlength(l, font=f) for b in blocks for l in b), default=0)
                y = px(it["y"] + 0.03)
                if it["anchor"] == "m": y = px(it["y"]) + (px(it["h"]) - total) / 2
                for b in blocks:
                    for li, line in enumerate(b):
                        x = px(it["x"] + 0.05 + indent)
                        if it["align"] == "c": x = px(it["x"]) + (px(it["w"]) - d.textlength(line, font=f)) / 2
                        if it["bullets"] and li == 0: d.text((px(it["x"] + 0.07), y), "•", font=f, fill="#" + it["color"])
                        d.text((x, y), line, font=f, fill="#" + it["color"]); y += lh
                    y += it["spacing"] * DPI / 72
                over_h = total > px(it["h"]) + 2
                over_w = widest > maxw + 2
                if over_h or over_w:
                    d.rectangle([px(it["x"]), px(it["y"]), px(it["x"] + it["w"]), px(it["y"] + it["h"])], outline="red", width=3)
                    problems.append((si, it["paras"][0][:50], "yükseklik" if over_h else "genişlik"))
            # sınır dışı kontrolü
            if k in ("rect", "img", "text", "chart") and (it["x"] < 0 or it["y"] < 0 or it["x"] + it["w"] > W + 0.01 or it["y"] + it["h"] > H + 0.01):
                problems.append((si, k, "slayt dışına taşıyor"))
        im.save(os.path.join(PREV, f"slayt-{si:02d}.png"))
    return problems

if __name__ == "__main__":
    build_pptx()
    print("Sunu:", OUT, "-", len(S), "slayt")
    probs = preview()
    print("Önizleme:", PREV)
    for p in probs: print("SORUN:", p)
    if not probs: print("Taşma tespit edilmedi")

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
ACC, PANEL, LINE = "00A862", "EEF4F0", "D5DFD8"
LIGHT_ON_DARK, MUTE_ON_DARK, CODE_FG = "E8EEE9", "9FB0A6", "D7E9DD"
FONT, MONO = "Calibri", "Courier New"


# --------------------------------------------------------------------------
# Yardımcılar: her slayt {bg, items, notes}; öğe türleri rect, text, img, chart
# --------------------------------------------------------------------------
def rect(x, y, w, h, fill, radius=0.0, shape="rect"):
    return dict(k="rect", x=x, y=y, w=w, h=h, fill=fill, radius=radius, shape=shape)


def text(x, y, w, h, paras, size=16, color=INK, bold=False, align="l", anchor="t",
         bullets=False, spacing=6, mono=False):
    if isinstance(paras, str):
        paras = [paras]
    return dict(k="text", x=x, y=y, w=w, h=h, paras=paras, size=size, color=color, bold=bold,
                align=align, anchor=anchor, bullets=bullets, spacing=spacing, mono=mono)


def img(name, x, y, w, h):
    return dict(k="img", path=os.path.join(IMG, name), x=x, y=y, w=w, h=h)


def chart(x, y, w, h, kind, cats, series, colors, ttl, number_format="0", max_v=None):
    return dict(k="chart", x=x, y=y, w=w, h=h, kind=kind, cats=cats, series=series,
                colors=colors, title=ttl, fmt=number_format, max_v=max_v)


def title(t, dark=False):
    return text(0.6, 0.45, W - 1.2, 0.9, t, size=36, bold=True, color=LIGHT_ON_DARK if dark else INK)


def caption(x, y, w, t, size=12, h=0.4):
    return text(x, y, w, h, t, size=size, color=MUTE)


def body(x, y, w, h, paras, size=15, spacing=9):
    return text(x, y, w, h, paras, size=size, bullets=True, spacing=spacing)


def code(x, y, w, h, lines, size=12):
    return [rect(x, y, w, h, DARK, radius=0.03),
            text(x + 0.2, y + 0.15, w - 0.4, h - 0.3, lines, size=size, color=CODE_FG, mono=True, spacing=0)]


def step_dot(x, y, n, d=0.42):
    return [rect(x, y, d, d, ACC, shape="oval"),
            text(x, y, d, d, str(n), size=16, bold=True, color=WHITE, align="c", anchor="m")]


def steps_list(x, y, w, rows, gap=1.0, head=17, desc=14, desc_h=0.6):
    out = []
    for i, (hd, ds) in enumerate(rows):
        y0 = y + i * gap
        out += step_dot(x, y0, i + 1)
        out += [text(x + 0.6, y0 - 0.04, w - 0.6, 0.42, hd, size=head, bold=True),
                text(x + 0.6, y0 + 0.36, w - 0.6, desc_h, ds, size=desc, color=MUTE)]
    return out


def chip(x, y, w, t, fill=ACC, color=WHITE, h=0.42, size=14):
    return [rect(x, y, w, h, fill, radius=0.5),
            text(x, y, w, h, t, size=size, bold=True, color=color, align="c", anchor="m")]


S = []


def slide(items, notes, bg=WHITE):
    S.append(dict(bg=bg, items=items, notes=notes))


# ==========================================================================
# BÖLÜM 1 — HOUGH TRANSFORM NASIL ÇALIŞIR
# ==========================================================================

# Kapak
slide([
    text(0.7, 1.6, 6.0, 2.4, "Hough Transform ile doğru, daire ve yol şeridi tespiti", size=44, bold=True, color=LIGHT_ON_DARK),
    text(0.7, 4.15, 5.7, 1.1, "Yöntemi OpenCV ile uyguladık, aynı yöntemi kendimiz sıfırdan yazdık ve iki uygulamayı karşılaştırdık.",
         size=18, color=MUTE_ON_DARK),
    text(0.7, 5.6, 5.6, 0.5, "Bilgisayarlı Görü dersi · Dönem projesi", size=16, color=ACC, bold=True),
    img("acc_sentetik.png", 6.9, 1.3, 5.9, 4.9),
], bg=DARK, notes=(
    "Merhaba. Projemizin konusu Hough Transform. Sunumun ilk bölümünde yöntemin ne olduğunu ve adım adım nasıl çalıştığını anlatacağım. "
    "İkinci bölümde aynı yöntemi kendimiz nasıl yazdığımızı, OpenCV ile nasıl karşılaştırdığımızı ve elde ettiğimiz sonuçları göstereceğim. "
    "Sağdaki görsel, kendi kodumuzun ürettiği bir Hough uzayı; ne anlama geldiğini birazdan açıklayacağım."))

# Nedir
items = [title("Hough Transform nedir?"),
         text(0.6, 1.45, 12.1, 1.35,
              "Hough Transform, görüntüde dağınık duran kenar noktalarından doğru ve daire gibi matematiksel olarak "
              "tanımlanabilen şekilleri bulan bir oylama yöntemidir. Her kenar pikseli, kendisinden geçebilecek bütün "
              "şekillere birer oy verir. En çok oy toplayan şekiller, görüntüde gerçekten bulunan şekillerdir.", size=18),
         rect(0.6, 3.0, 12.1, 1.05, PANEL, radius=0.08)]
for i, (a, b) in enumerate([("1. Girdi", "Kenar pikselleri"), ("2. Dönüşüm", "Her piksel bir eğri olur"),
                            ("3. Oylama", "Akümülatör tablosu"), ("4. Çıktı", "En çok oy alan şekiller")]):
    x0 = 0.85 + i * 3.0
    items += [text(x0, 3.1, 2.6, 0.45, a, size=17, bold=True, color=ACC),
              text(x0, 3.52, 2.6, 0.45, b, size=15)]
    if i < 3:
        items.append(rect(x0 + 2.55, 3.38, 0.25, 0.3, LINE, shape="arrow"))
items.append(text(0.6, 4.35, 6.0, 0.5, "Tarihçe", size=18, bold=True))
hist = [("1962", "Paul Hough", "Parçacık fiziğinde kabarcık odası fotoğraflarındaki izleri bulmak için patentledi."),
        ("1972", "Duda ve Hart", "Bugün kullanılan ρ–θ gösterimini önerdiler ve dikey doğru sorununu çözdüler."),
        ("1981", "Ballard", "Yöntemi herhangi bir şekli bulabilecek biçimde genelleştirdi."),
        ("2000", "Matas ve ark.", "OpenCV'deki HoughLinesP'nin temeli olan olasılıksal Hough'u geliştirdiler.")]
items.append(rect(0.6, 5.22, 12.1, 0.04, LINE))
for i, (y_, who, what) in enumerate(hist):
    x0 = 0.6 + i * 3.1
    items += [rect(x0, 5.08, 0.32, 0.32, ACC, shape="oval"),
              text(x0 + 0.42, 4.95, 2.5, 0.55, y_, size=20, bold=True, color=ACC, anchor="m"),
              text(x0, 5.5, 2.9, 0.4, who, size=15, bold=True),
              text(x0, 5.88, 2.9, 1.1, what, size=13, color=MUTE)]
slide(items, notes=(
    "Hough Transform, görüntüdeki dağınık kenar noktalarından doğru ve daire gibi şekilleri bulan bir yöntemdir. Temel fikri oylamadır: "
    "her kenar pikseli kendisinden geçebilecek bütün şekillere bir oy verir, en çok oy alan şekiller görüntüde gerçekten vardır. "
    "Yöntemi 1962'de Paul Hough, kabarcık odası fotoğraflarındaki parçacık izlerini bulmak için patentledi. 1972'de Duda ve Hart bugün "
    "kullandığımız rho-teta gösterimini önerdi. 1981'de Ballard yöntemi her şekle genelleştirdi. 2000 yılında da OpenCV'deki olasılıksal sürüm geliştirildi."))

# Nerede kullanılır
apps = [("yol3_serit_opencv.jpg", "Otonom sürüş", "Araçlar yoldaki şerit çizgilerini bulup şeridi takip eder."),
        ("bina_lines_opencv.jpg", "Mimari ve belge", "Taranan belgenin kenarları bulunur ve sayfa düzleştirilir."),
        ("para3_iyi.jpg", "Endüstri ve sayım", "Para, hap ve şişe kapağı sayılır; delik yerleri kontrol edilir."),
        ("satranc_linesp_opencv.jpg", "Kamera kalibrasyonu", "Satranç tahtasının çizgileri bulunarak kamera ayarlanır.")]
items = [title("Nerede kullanılır?")]
for i, (f, a, b) in enumerate(apps):
    x0 = 0.6 + i * 3.08
    items += [rect(x0, 1.5, 2.9, 2.35, PANEL, radius=0.05), img(f, x0 + 0.1, 1.6, 2.7, 2.15),
              text(x0, 3.95, 2.9, 0.45, a, size=17, bold=True),
              text(x0, 4.38, 2.9, 0.9, b, size=14, color=MUTE)]
items += [rect(0.6, 5.45, 12.1, 1.3, PANEL, radius=0.06),
          text(0.85, 5.55, 3.0, 0.5, "Diğer alanlar", size=16, bold=True, color=ACC),
          text(0.85, 6.0, 11.6, 0.7,
               "Tıpta göz bebeği ve iris tespitinde, robotikte koridor ve duvar çizgilerini bulmada, sporda saha çizgilerinde "
               "ve uydu görüntülerinde yol ve tarla sınırlarını çıkarmada kullanılır.", size=14)]
slide(items, notes=(
    "Hough Transform düz çizgi ya da daire aranan her yerde kullanılır. Otonom araçlarda şerit takibi en bilinen örnektir. "
    "Belge tarayıcı uygulamaları kağıdın kenarlarını Hough ile bulup sayfayı düzleştirir. Fabrikalarda para, hap veya şişe kapağı saymak "
    "için daire Hough'u kullanılır. Kamera kalibrasyonunda satranç tahtası çizgileri bulunur. Bu slayttaki görsellerin hepsi bizim projemizin çıktılarıdır."))

# Adım 1: kenar
slide([title("Adım 1: Önce görüntünün kenarları bulunur"),
    rect(0.6, 1.5, 3.4, 4.75, PANEL, radius=0.04), img("bina_orijinal.jpg", 0.75, 1.65, 3.1, 4.45),
    rect(4.65, 1.5, 3.4, 4.75, PANEL, radius=0.04), img("bina_kenar.png", 4.8, 1.65, 3.1, 4.45),
    rect(4.08, 3.65, 0.5, 0.42, ACC, shape="arrow"),
    caption(0.6, 6.32, 3.4, "Girdi görüntü (bina1.jpg)"), caption(4.65, 6.32, 3.4, "Canny kenar haritası"),
    body(8.55, 1.5, 4.2, 5.3, [
        "Görüntü önce gri tonlamaya çevrilir, çünkü kenar bulmak için yalnızca parlaklık bilgisi yeterlidir.",
        "Ardından 5×5 Gaussian bulanıklaştırma uygulanır. Bu işlem gürültünün sahte kenar üretmesini engeller.",
        "Son olarak Canny algoritması parlaklığın hızlı değiştiği pikselleri beyaz, diğerlerini siyah işaretler.",
        "Canny hangi piksellerin aynı doğruya ait olduğunu söylemez. Bu noktaları şekillere bağlamak Hough'un işidir.",
    ], size=15)],
    notes=(
        "Hough Transform doğrudan fotoğraf üzerinde değil, kenar haritası üzerinde çalışır. Bu yüzden önce görüntüyü gri tonlamaya çeviriyoruz, "
        "gürültüyü azaltmak için Gaussian bulanıklaştırma uyguluyoruz ve Canny ile kenarları buluyoruz. Ortadaki görüntüde gördüğünüz gibi Canny "
        "bize binlerce kenar pikseli veriyor ama hangilerinin aynı doğru üzerinde olduğunu söylemiyor. Kenarlar kopuk ve gürültülü olabilir. "
        "Dağınık noktalardan doğruları çıkarmak Hough Transform'un görevidir."))

# Adım 2: rho-theta
slide([title("Adım 2: Doğru, ρ ve θ ile ifade edilir"),
    rect(0.6, 1.5, 4.9, 5.25, PANEL, radius=0.04), img("rho_theta.png", 0.8, 1.65, 4.5, 4.95),
    text(6.0, 1.5, 6.7, 0.8, "ρ = x·cos θ + y·sin θ", size=36, bold=True, color=ACC),
    body(6.0, 2.5, 6.7, 4.3, [
        "Okulda öğrendiğimiz y = mx + b denklemi dikey doğrularda işe yaramaz, çünkü dikey bir doğrunun eğimi sonsuzdur.",
        "Bu yüzden doğruyu, orijinden doğruya inen dik çizgiyle tanımlarız. Bu dik çizginin uzunluğu ρ, yatayla yaptığı açı θ'dır.",
        "θ değeri 0° ile 180° arasında, ρ değeri ise eksi köşegen ile artı köşegen arasında kalır.",
        "İki değer de sınırlı olduğu için görüntüdeki bütün olası doğrular sabit boyutlu bir tabloya sığar.",
    ], size=16, spacing=10)],
    notes=(
        "Bir doğruyu bilgisayarda temsil etmemiz gerekiyor. y eşittir mx artı b gösteriminde dikey doğrunun eğimi sonsuz olur ve tabloya sığmaz. "
        "Bunun yerine doğruyu orijinden ona inen dikmeyle tanımlıyoruz: dikmenin uzunluğu rho, açısı teta. Teta 0 ile 180 derece arasında, "
        "rho da görüntünün köşegen uzunluğu kadar eksi ve artı değerler arasında kalıyor. İkisi de sınırlı olduğu için bütün olası doğruları "
        "sabit boyutlu bir tabloda tutabiliyoruz. Bu tabloya akümülatör diyoruz."))

# Adım 3: sinüs
slide([title("Adım 3: Her nokta, parametre uzayında bir eğri çizer"),
    img("sinusoid.png", 0.6, 1.45, 12.1, 4.5),
    text(0.6, 6.05, 12.1, 1.0,
         "Bir noktadan sonsuz sayıda doğru geçer. θ değerini 0°'den 180°'ye kadar değiştirip her biri için ρ'yu hesaplarsak sinüs biçiminde bir eğri elde ederiz. "
         "Aynı doğru üzerindeki dört noktanın eğrileri tek bir noktada kesişir. Kesişim noktasının koordinatları (θ = 60°, ρ = 40), o doğrunun kendisidir.",
         size=15)],
    notes=(
        "Şimdi tek bir noktayı düşünelim. Bu noktadan her yöne doğru geçebilir. Her teta açısı için rho'yu hesaplarsak, sağdaki grafikte gördüğünüz "
        "gibi bir sinüs eğrisi elde ederiz. Soldaki dört nokta aynı doğru üzerinde. Her birinin eğrisini çizdiğimizde dört eğri tek bir noktada kesişiyor. "
        "Bu kesişim noktası teta 60 derece, rho 40; yani dört noktanın üzerinde bulunduğu doğrunun parametreleri. Hough'un bütün fikri bu kesişimleri bulmaktır."))

# Adım 4: oylama örneği
rows = [("θ", "(10, 30) için ρ", "(60, 30) için ρ"), ("0°", "10", "60"), ("45°", "28", "64"),
        ("90°", "30", "30"), ("135°", "14", "−21")]
items = [title("Adım 4: Kesişimleri akümülatörde oylayarak buluruz")]
for r_i, row in enumerate(rows):
    y0 = 1.55 + r_i * 0.62
    hl = r_i == 3
    if r_i == 0:
        items.append(rect(0.6, y0, 5.6, 0.58, DARK, radius=0.1))
    elif hl:
        items.append(rect(0.6, y0, 5.6, 0.58, ACC, radius=0.1))
    elif r_i % 2 == 0:
        items.append(rect(0.6, y0, 5.6, 0.58, PANEL, radius=0.1))
    col = WHITE if r_i == 0 or hl else INK
    for c_i, cell in enumerate(row):
        items.append(text(0.7 + c_i * 1.85, y0, 1.85, 0.58, cell, size=15, bold=(r_i == 0 or hl), color=col, align="c", anchor="m"))
items += [text(0.6, 4.75, 5.6, 2.2,
               "İki nokta da y = 30 doğrusu üzerinde. Yalnızca θ = 90° satırında iki nokta aynı ρ değerini veriyor; "
               "bu yüzden (ρ = 30, θ = 90°) hücresi 2 oy alıyor. Diğer hücreler 1'er oyda kalıyor.", size=15)]
items += steps_list(6.9, 1.6, 5.8, [
    ("Boş tablo hazırlanır", "Satırlar ρ değerleri, sütunlar θ değerleridir (1 piksel, 1° adım)."),
    ("Her kenar pikseli oy verir", "Piksel her θ için ρ'yu hesaplar ve o hücrenin değerini 1 artırır."),
    ("Tepe noktaları seçilir", "Oyu eşik değerini geçen ve komşularından büyük olan hücreler seçilir."),
    ("Doğrular çizilir", "Seçilen her (ρ, θ) çifti görüntü üzerine bir doğru olarak çizilir."),
], gap=1.3, desc_h=0.8)
slide(items, notes=(
    "Kesişimleri bilgisayarda bulmak için oylama yapıyoruz. Soldaki tabloda iki nokta var: (10, 30) ve (60, 30). İkisi de y eşittir 30 doğrusu "
    "üzerinde. Her nokta için farklı teta değerlerinde rho'yu hesapladık. Sadece 90 derecede ikisi de aynı rho değerini, 30'u veriyor. "
    "Dolayısıyla akümülatörde rho 30, teta 90 hücresi iki oy alıyor. Gerçek bir görüntüde binlerce piksel olduğu için doğru üzerindeki hücreler "
    "yüzlerce oy toplar. Algoritma dört adımdan oluşur: boş tablo hazırlanır, her kenar pikseli her açı için oy verir, eşiği geçen tepe noktaları "
    "seçilir ve bu noktalar doğru olarak çizilir."))

# Adım 5: tepe seçimi
slide([title("Adım 5: Akümülatördeki parlak noktalar doğrulardır"),
    img("acc_sentetik.png", 0.6, 1.45, 7.4, 5.0),
    caption(0.6, 6.5, 7.4, "Kendi kodumuzun akümülatörü (4 doğrulu sentetik görüntü). Yeşil daire: bizim, mavi çarpı: OpenCV."),
    body(8.4, 1.5, 4.3, 5.4, [
        "Akümülatörü bir görüntü gibi çizdiğimizde, görüntüdeki her doğru parlak bir nokta olarak görünür.",
        "Eşik değeri, bir hücrenin doğru sayılması için gereken en az oy sayısıdır. Eşik düşükse sahte doğrular, yüksekse kayıp doğrular olur.",
        "Kalın bir çizgi komşu hücrelere de oy dağıtır. Aynı doğrunun iki kez bulunmasını önlemek için yalnızca komşularından büyük olan hücreleri seçeriz. Buna non-maximum suppression denir.",
    ], size=15)],
    notes=(
        "Oylamadan sonra akümülatörü bir ısı haritası olarak çizebiliriz. Soldaki görüntü, dört doğru içeren sentetik bir resim için kendi kodumuzun "
        "ürettiği akümülatör. Dört parlak nokta dört doğruya karşılık geliyor. Hangi noktaların doğru olduğuna karar vermek için iki kural kullanıyoruz: "
        "oy sayısı eşik değerini geçmeli ve hücre komşularından büyük olmalı. İkinci kural, kalın çizgilerin aynı doğruyu birkaç kez bulmasını engelliyor."))

# Olasılıksal Hough
slide([title("Olasılıksal Hough: doğru parçalarını bulmak"),
    img("satranc_linesp_opencv.jpg", 0.6, 1.5, 6.1, 4.1),
    caption(0.6, 5.65, 6.1, "satranc1.jpg, OpenCV HoughLinesP: 22 doğru parçası, 11 ms"),
    text(7.1, 1.45, 5.6, 0.9,
         "Standart Hough sonsuz doğrular verir ve doğrunun nerede başlayıp bittiğini söylemez. HoughLinesP ise uç noktaları olan parçalar döndürür.",
         size=15),
    *steps_list(7.1, 2.55, 5.6, [
        ("Rastgele bir piksel seçilir", "Seçilen piksel akümülatöre oyunu ekler."),
        ("Eşik kontrol edilir", "Bu pikselin oy verdiği hücrelerden biri eşiği geçerse doğru bulunmuş olur."),
        ("Doğru boyunca yürünür", "İki yöne ilerlenir; boşluk maxLineGap'ten büyükse durulur."),
        ("Parça kaydedilir", "Uzunluğu minLineLength'ten büyükse parça kaydedilir, pikselleri tablodan silinir."),
    ], gap=1.08, head=16, desc=13, desc_h=0.6)],
    notes=(
        "OpenCV'nin ikinci doğru fonksiyonu HoughLinesP, yani olasılıksal Hough. Standart yöntem sonsuz doğrular verirken bu yöntem başlangıç ve bitiş "
        "noktası olan parçalar verir. Pikselleri rastgele sırayla işler. Her piksel oyunu ekledikten sonra eşik kontrol edilir. Eşik geçildiyse algoritma "
        "o doğru boyunca iki yöne yürüyerek parçanın uçlarını bulur. Parça yeterince uzunsa kaydedilir ve pikselleri akümülatörden geri çıkarılır, böylece aynı "
        "parça tekrar bulunmaz. Bütün pikselleri işlemesi gerekmediği için daha hızlıdır. Satranç tahtasında karelerin kenarlarını parça olarak buluyor."))

# Daire Hough
slide([title("Daire Hough: merkez ve yarıçap için oylama"),
    img("daire_oylama.png", 0.6, 1.45, 7.6, 3.5),
    text(0.6, 5.05, 7.6, 0.55, "(x − a)² + (y − b)² = r²", size=24, bold=True, color=ACC),
    text(0.6, 5.65, 7.6, 1.3,
         "Bir daireyi tanımlamak için üç sayı gerekir: merkezin koordinatları a ve b ile yarıçap r. Bu yüzden akümülatör de üç boyutlu olur.",
         size=15),
    text(8.6, 1.45, 4.1, 0.45, "Klasik yöntem", size=18, bold=True),
    text(8.6, 1.9, 4.1, 2.0,
         "Her kenar pikseli, denenen her yarıçap için çevresinde bir merkez çemberine oy verir. Çemberlerin kesiştiği yer dairenin merkezidir. "
         "Bu yöntem çok bellek ve zaman ister.", size=14, color=MUTE),
    text(8.6, 4.0, 4.1, 0.45, "Hough Gradient (OpenCV)", size=18, bold=True, color=ACC),
    text(8.6, 4.45, 4.1, 2.5,
         "Sobel filtresiyle her kenarın yönü bulunur. Merkez kenara dik doğrultuda olduğu için piksel yalnızca bu doğru boyunca oy verir. "
         "Önce iki boyutlu tabloda merkezler bulunur, sonra her merkez için yarıçap ayrıca seçilir.", size=14, color=MUTE)],
    notes=(
        "Daire için üç parametre gerekir: merkezin x ve y koordinatı ve yarıçap. Klasik yöntemde, soldaki şekilde görüldüğü gibi, her kenar pikseli "
        "kendi etrafında r yarıçaplı bir çember çizer; bu çemberlerin kesiştiği yer dairenin merkezidir. Bunu her yarıçap için yapmak gerektiğinden "
        "üç boyutlu tablo oluşur ve çok yavaştır. OpenCV'nin kullandığı Hough Gradient yöntemi kenarın yönünü kullanır. Dairenin merkezi kenara dik "
        "doğrultuda olduğu için her piksel sadece bu doğru boyunca oy verir. Böylece önce iki boyutlu bir tabloda merkezler bulunur, sonra her merkez "
        "için en uygun yarıçap seçilir."))

# Parametreler
par = [("threshold", "HoughLines / P", "Bir doğrunun kabul edilmesi için gereken en az oy sayısı."),
       ("rho, theta", "HoughLines / P", "Akümülatörün çözünürlüğü; genellikle 1 piksel ve 1°."),
       ("minLineLength", "HoughLinesP", "Bundan kısa doğru parçaları atılır."),
       ("maxLineGap", "HoughLinesP", "Aynı parçanın iki noktası arasında izin verilen en büyük boşluk."),
       ("param1", "HoughCircles", "Canny'nin üst eşiği; kenar bulmanın hassasiyetini belirler."),
       ("param2", "HoughCircles", "Merkez için gereken oy sayısı. Küçükse sahte daire artar."),
       ("minDist", "HoughCircles", "İki dairenin merkezleri arasındaki en küçük uzaklık."),
       ("min/maxRadius", "HoughCircles", "Aranacak yarıçap aralığı.")]
items = [title("Hough'un parametreleri ne işe yarar?")]
for i, (a, b, c) in enumerate(par):
    y0 = 1.5 + i * 0.66
    if i % 2 == 0:
        items.append(rect(0.6, y0, 12.1, 0.62, PANEL, radius=0.1))
    items += [text(0.8, y0, 2.5, 0.62, a, size=16, bold=True, color=ACC, anchor="m"),
              text(3.3, y0, 2.3, 0.62, b, size=14, color=MUTE, anchor="m"),
              text(5.6, y0, 7.0, 0.62, c, size=15, anchor="m")]
slide(items, notes=(
    "Hough fonksiyonlarının parametreleri sonucu doğrudan etkiler. Doğrularda en önemlisi eşik değeri: düşük olursa gürültüden sahte doğrular çıkar, "
    "yüksek olursa gerçek doğruları kaçırırız. Olasılıksal Hough'ta minimum uzunluk ve maksimum boşluk, parçaların ne kadar uzun olacağını belirler. "
    "Dairelerde param2 merkez için gereken oy sayısıdır ve en çok bununla oynarız. minDist yan yana dairelerin birleşmesini, yarıçap aralığı da "
    "yanlış boyuttaki dairelerin bulunmasını engeller. Projemizde bu parametrelerin hepsini arayüzden canlı olarak değiştirebiliyoruz."))

# ==========================================================================
# BÖLÜM 2 — BİZİM PROJEMİZ
# ==========================================================================
cards = [("Çıktı 1", "OpenCV uygulaması", "HoughLines, HoughLinesP ve HoughCircles fonksiyonlarıyla doğru ve daire tespiti yaptık."),
         ("Çıktı 2", "Sıfırdan uygulama", "Aynı üç yöntemi Python ve NumPy ile kendimiz yazdık ve OpenCV ile karşılaştırdık."),
         ("Uygulama", "Yol şeridi ve demo", "Hough altyapısını yol şeridi tespitinde kullandık ve canlı bir arayüz hazırladık.")]
items = [text(0.7, 1.0, 11.9, 1.0, "Projemiz", size=48, bold=True, color=LIGHT_ON_DARK),
         text(0.7, 2.0, 11.0, 0.6, "Ödevin istediği iki çıktıyı tamamladık ve üzerine bir uygulama ekledik.", size=20, color=MUTE_ON_DARK)]
for i, (a, b, c) in enumerate(cards):
    x0 = 0.7 + i * 4.05
    items += [rect(x0, 3.0, 3.8, 3.4, "16201B", radius=0.05),
              text(x0 + 0.3, 3.25, 3.2, 0.45, a, size=16, bold=True, color=ACC),
              text(x0 + 0.3, 3.75, 3.2, 0.9, b, size=24, bold=True, color=LIGHT_ON_DARK),
              text(x0 + 0.3, 4.75, 3.2, 1.5, c, size=15, color=MUTE_ON_DARK)]
slide(items, bg=DARK, notes=(
    "Şimdi projemize geçiyorum. Ödev iki çıktı istiyordu: birincisi OpenCV ile Hough uygulaması, ikincisi OpenCV'nin kullandığı yöntemi kendimiz "
    "yazıp OpenCV ile karşılaştırmak. İkisini de tamamladık. Bunun üzerine yol şeridi tespiti uygulamasını ve canlı bir demo arayüzünü ekledik."))

# Akış
flow = [("Veri", "sentetik + gerçek", "data/"), ("Ön işleme", "blur + Canny", "preprocess.py"),
        ("OpenCV", "Çıktı 1", "opencv_impl/"), ("Bizim kod", "Çıktı 2", "custom_impl/"),
        ("Kıyaslama", "doğruluk + hız", "compare/"), ("Uygulama", "şerit + demo", "applications/, demo/")]
items = [title("Projenin yapısı")]
bw, gap = 1.78, 0.33
for i, (a, b, c) in enumerate(flow):
    x0 = 0.6 + i * (bw + gap)
    hl = i in (2, 3)
    items += [rect(x0, 1.6, bw, 1.5, ACC if hl else PANEL, radius=0.08),
              text(x0, 1.75, bw, 0.5, a, size=19, bold=True, color=WHITE if hl else INK, align="c"),
              text(x0, 2.3, bw, 0.6, b, size=14, color=WHITE if hl else INK, align="c"),
              text(x0, 3.2, bw, 0.5, c, size=12, color=MUTE, align="c")]
    if i < len(flow) - 1:
        items.append(rect(x0 + bw + 0.05, 2.2, 0.23, 0.3, LINE, shape="arrow"))
items += [body(0.6, 4.0, 12.1, 3.0, [
    "Her görüntü önce aynı ön işlemeden geçer: gri tonlama, 5×5 Gaussian bulanıklaştırma ve Canny kenar bulma.",
    "Elde edilen aynı kenar haritası hem OpenCV fonksiyonuna hem de kendi yazdığımız fonksiyona verilir. Böylece iki uygulama tamamen aynı girdiyle çalışır.",
    "Kıyaslama modülü iki uygulamanın hızını ölçer ve doğruluğunu, sentetik görüntülerin yanında sakladığımız gerçek değerlere göre hesaplar. OpenCV'nin çıktısını doğru kabul etmeyiz.",
    "Kendi uygulamamız, OpenCV ile aynı biçimde sonuç döndürür. Bu sayede şerit tespiti ve arayüz iki uygulamayla da çalışabilir.",
], size=15)]
slide(items, notes=(
    "Projenin yapısı soldan sağa ilerliyor. Veriyi ön işleyip kenar haritası çıkarıyoruz. Aynı kenar haritası hem OpenCV'ye hem bizim koda giriyor, "
    "böylece karşılaştırma adil oluyor. Sonra iki uygulamayı hız ve doğruluk açısından kıyaslıyoruz. Doğruluğu ölçerken OpenCV'yi referans almıyoruz; "
    "sentetik görüntüleri kendimiz ürettiğimiz için içlerindeki doğruların ve dairelerin gerçek değerlerini biliyoruz. Son olarak bu altyapıyı şerit tespitinde kullanıyoruz."))

# Veri seti
items = [title("Veri setimiz")]
thumbs = [("thumb_bina2.jpg", "Bina"), ("thumb_satranc2.jpg", "Satranç"), ("thumb_para2.jpg", "Madeni para"), ("thumb_yol2.jpg", "Yol")]
for i, (f, n) in enumerate(thumbs):
    x0 = 0.6 + i * 2.05
    items += [rect(x0, 1.5, 1.9, 2.55, PANEL, radius=0.05), img(f, x0 + 0.1, 1.6, 1.7, 2.1),
              text(x0, 3.7, 1.9, 0.35, n, size=13, color=MUTE, align="c")]
items += [img("sentetik_lines.png", 0.6, 4.3, 2.3, 2.3), img("daire_sentetik_opencv.png", 3.05, 4.3, 2.3, 2.3),
          img("road_noise0_serit_opencv.jpg", 5.5, 4.3, 2.9, 2.3),
          caption(0.6, 6.65, 7.8, "Sentetik doğru, daire ve yol görüntüleri (data/generate_synthetic.py)"),
          text(8.9, 1.5, 3.8, 0.9, "12 gerçek fotoğraf", size=26, bold=True, color=ACC),
          text(8.9, 2.3, 3.8, 1.5, "Bina, satranç tahtası, madeni para ve yol fotoğrafları. Yöntemin gerçek hayatta nasıl davrandığını gösterir.", size=15, color=MUTE),
          text(8.9, 3.95, 3.8, 0.9, "10 sentetik görüntü", size=26, bold=True, color=ACC),
          text(8.9, 4.75, 3.8, 2.0, "Kendi yazdığımız kodla ürettik. Doğruların ve dairelerin gerçek değerleri JSON dosyalarında saklı. Dört gürültü seviyesi var (σ = 0, 10, 25, 50).", size=15, color=MUTE)]
slide(items, notes=(
    "Veri setimizde iki tür görüntü var. On iki gerçek fotoğraf, yöntemin gerçek hayatta nasıl davrandığını gösteriyor. On sentetik görüntüyü ise "
    "kendimiz ürettik. Çizdiğimiz her doğrunun ve dairenin parametrelerini bir JSON dosyasına kaydettik. Bu sayede doğruluğu kesin olarak ölçebiliyoruz. "
    "Görüntülere farklı seviyelerde gürültü ekleyerek yöntemin gürültüye dayanıklılığını da test ettik."))

# Custom HoughLines - akümülatör
slide([title("Kendi HoughLines'ımız: akümülatörü nasıl doldurduk?"),
    text(0.6, 1.45, 6.0, 0.45, "1. sürüm: saf Python döngüsü", size=17, bold=True),
    *code(0.6, 1.95, 6.0, 2.5, [
        "for y, x in zip(ys, xs):",
        "    for t in range(len(thetas)):",
        "        rho = x*cos_t[t] + y*sin_t[t]",
        "        r = round((rho + diag) / rho_res)",
        "        acc[r, t] += 1",
    ]),
    text(0.6, 4.55, 6.0, 0.9, "Her piksel ve her açı için tek tek hesap yapar. Anlaşılması kolaydır ama 400×400 bir görüntüde 3,6 saniye sürer.", size=14, color=MUTE),
    text(6.9, 1.45, 5.8, 0.45, "2. sürüm: NumPy ile vektörize", size=17, bold=True, color=ACC),
    *code(6.9, 1.95, 5.8, 2.5, [
        "rho = xs[:, None] * cos_t[None, :] \\",
        "    + ys[:, None] * sin_t[None, :]",
        "r = round((rho + diag) / rho_res)",
        "t = arange(n_theta)  # her sütun",
        "np.add.at(acc, (r, t), 1)",
    ]),
    text(6.9, 4.55, 5.8, 0.9, "Bütün pikseller ve açılar için ρ değerleri tek seferde, bir matris olarak hesaplanır. Aynı işlem 128 ms sürer.", size=14, color=MUTE),
    rect(0.6, 5.6, 12.1, 1.3, PANEL, radius=0.06),
    text(0.85, 5.68, 11.6, 1.15,
         "NumPy sürümü döngüden yaklaşık 28 kat hızlıdır ve iki sürüm birebir aynı akümülatörü üretir. np.add.at kullandık, çünkü aynı hücreye birden fazla "
         "piksel oy verdiğinde normal indeksleme oyları kaybeder; add.at hepsini toplar.", size=15)],
    notes=(
        "Çıktı 2 için ilk olarak standart Hough'u yazdık. Algoritmanın en önemli parçası akümülatörü doldurmak. İlk sürümü kitaptaki gibi iç içe iki döngüyle "
        "yazdık: her kenar pikseli için her açıda rho'yu hesaplayıp ilgili hücreyi bir artırıyoruz. Bu çalışıyor ama 400'e 400 bir görüntüde 3,6 saniye sürüyor. "
        "İkinci sürümde NumPy kullandık. Bütün piksellerin bütün açılardaki rho değerlerini tek bir matris çarpımıyla hesaplıyoruz ve np.add.at ile oyları "
        "topluyoruz. Bu sürüm 128 milisaniye, yani yaklaşık 28 kat daha hızlı. İki sürümün ürettiği akümülatörün birebir aynı olduğunu da test ettik."))

# Custom HoughLines - tepe bulma
slide([title("Kendi HoughLines'ımız: tepe noktalarını nasıl seçtik?"),
    *code(0.6, 1.5, 6.3, 1.45, [
        "dilated = cv2.dilate(acc, ones((5, 5)))",
        "peaks = (acc == dilated) & (acc >= threshold)",
        "r_idx, t_idx = np.nonzero(peaks)",
        "lines = [(rhos[r], thetas[t]) ...]",
    ], size=13),
    body(0.6, 3.25, 6.3, 3.6, [
        "dilate işlemi her hücreyi 5×5 komşuluğundaki en büyük değerle değiştirir. Bir hücre bu değere eşitse komşularının en büyüğüdür.",
        "Bu koşulu eşik koşuluyla birleştirerek hem yeterince oy alan hem de yerel tepe olan hücreleri seçeriz.",
        "Sonuç OpenCV ile aynı biçimdedir: (ρ, θ) çiftlerinden oluşan bir liste.",
    ], size=15, spacing=10),
    img("acc_bina.png", 7.2, 1.5, 5.5, 2.75),
    text(7.2, 4.4, 5.5, 2.5,
         "Bu grafik bina fotoğrafının akümülatörüdür. Yeşil daireler bizim seçtiğimiz tepeler, mavi çarpılar OpenCV'nin bulduğu doğrulardır. "
         "İkisinin üst üste binmesi, kendi uygulamamızın OpenCV ile aynı doğruları bulduğunu gösterir. Tepeler θ = 0° ve 90° civarında; "
         "bunlar binanın dikey ve yatay kenarlarıdır.", size=14, color=MUTE)],
    notes=(
        "Akümülatör dolduktan sonra tepe noktalarını seçmemiz gerekiyor. Bunun için dilate işlemini kullandık. Dilate her hücreyi 5'e 5 komşuluğundaki "
        "en büyük değerle değiştiriyor. Bir hücrenin değeri değişmediyse o hücre komşularının en büyüğü demektir. Bu koşulu eşik koşuluyla birleştirerek "
        "tepe noktalarını buluyoruz. Sağdaki grafik bina fotoğrafının akümülatörü. Bizim seçtiğimiz tepeler ile OpenCV'nin doğruları üst üste biniyor; "
        "bu da kendi uygulamamızın doğru çalıştığının görsel kanıtı."))

# Custom HoughLinesP
slide([title("Kendi HoughLinesP'miz"),
    img("satranc_linesp_custom.jpg", 0.6, 1.5, 6.0, 4.0),
    caption(0.6, 5.55, 6.0, "Bizim hough_lines_p: 31 parça, 1081 ms · OpenCV: 22 parça, 11 ms"),
    body(6.9, 1.5, 5.8, 5.4, [
        "Her kenar pikselinin bütün açılardaki ρ indeksini en başta bir kez hesaplayıp sakladık. Böylece bir pikselin oyunu eklemek veya geri almak tek satırlık bir işlem oldu.",
        "Pikselleri rastgele sırayla işledik. Sabit bir tohum (seed) kullandığımız için sonuçlar her çalıştırmada aynı çıkıyor.",
        "Eşik geçildiğinde doğrunun yön vektörü (−sin θ, cos θ) boyunca iki yöne yürüyüp parçanın uçlarını bulduk.",
        "Kaydedilen parçanın piksellerini maskeden sildik ve oylarını akümülatörden geri çıkardık. Böylece aynı parça bir daha bulunmuyor.",
    ], size=14, spacing=8)],
    notes=(
        "İkinci olarak olasılıksal Hough'u yazdık. Burada pikseller tek tek işlendiği için hız önemli. Her pikselin bütün açılardaki rho indeksini en başta "
        "bir kez hesaplayıp sakladık; böylece oy eklemek ve geri almak çok hızlı oldu. Pikselleri rastgele sırayla işledik ama sabit bir tohum kullandığımız "
        "için sonuç her seferinde aynı. Eşik geçildiğinde doğru boyunca iki yöne yürüyüp parçanın uçlarını buluyoruz. Kaydettiğimiz parçanın oylarını "
        "geri çıkarıyoruz. Satranç tahtasında bizim uygulamamız 31, OpenCV 22 parça buldu; ikisi de karelerin kenarlarını yakalıyor."))

# Custom HoughCircles
slide([title("Kendi HoughCircles'ımız"),
    *code(0.6, 1.5, 7.0, 2.6, [
        "gx, gy = Sobel(gray, 1, 0), Sobel(gray, 0, 1)",
        "u = (gx, gy) / |g|          # birim yön",
        "for sign in (+1, -1):",
        "    c = p + sign * u * radii  # aday merkez",
        "    np.add.at(acc, c, 1)",
    ], size=13),
    body(0.6, 4.3, 7.0, 2.7, [
        "Her kenar pikselinden gradyan yönünde ve ters yönünde, minRadius ile maxRadius arasındaki her uzaklığa bir oy verdik. Bu işlemi de NumPy ile tek seferde yaptık.",
        "param2 eşiğini geçen yerel tepeleri merkez adayı olarak aldık. Birbirine minDist'ten yakın olanlardan yalnızca en güçlüsünü tuttuk.",
        "Her merkez için kenar piksellerinin merkeze uzaklıklarının histogramını çıkardık. En çok tekrar eden uzaklık dairenin yarıçapı oldu.",
    ], size=14, spacing=8),
    rect(7.95, 1.5, 4.75, 4.75, DARK, radius=0.03), img("daire_sentetik_custom.png", 8.1, 1.65, 4.45, 4.45),
    caption(7.95, 6.32, 4.75, "Bizim uygulama, gürültü σ = 25: 4 dairenin 4'ü bulundu.")],
    notes=(
        "Üçüncü olarak OpenCV'nin Hough Gradient yöntemini yazdık. Sobel filtresiyle her pikseldeki parlaklık değişiminin yönünü buluyoruz. Dairenin merkezi "
        "bu yön üzerinde olduğu için her kenar pikseli, yarıçap aralığındaki her uzaklık için bu doğru üzerine oy veriyor. Kenarın hangi tarafının daire içi "
        "olduğunu bilmediğimiz için iki yöne de oy veriyoruz. Sonra eşiği geçen tepe noktalarını merkez olarak seçiyoruz ve birbirine çok yakın olanları eliyoruz. "
        "En son her merkez için kenar piksellerinin uzaklık histogramından yarıçapı seçiyoruz. Karşılaştırma için klasik üç boyutlu yöntemi de yazdık."))

# Sonuç: Çıktı 1 vs 2
items = [title("Sonuç: iki uygulama aynı doğruları buluyor")]
for i, (f, n) in enumerate([("bina_lines_custom.jpg", "Bizim kod: 44 doğru, 2079 ms"),
                            ("bina_lines_opencv.jpg", "OpenCV: 50 doğru, 34 ms")]):
    x0 = 0.6 + i * 3.75
    items += [img(f, x0, 1.5, 3.55, 4.75), text(x0, 6.32, 3.55, 0.45, n, size=15, bold=True, color=ACC if i == 0 else INK)]
items += [text(8.3, 1.5, 4.4, 0.5, "bina1.jpg · 600×800 · eşik 250", size=14, color=MUTE),
          body(8.3, 2.1, 4.4, 4.9, [
              "İki uygulama da pencerelerin ve katların kenarlarını aynı yerlerde buluyor.",
              "Doğru sayısındaki fark tepe seçiminden geliyor. Biz 5×5 komşuluk kullandığımız için birbirine çok yakın doğrulardan yalnızca birini tutuyoruz.",
              "Hız farkı büyük: OpenCV bu görüntüde yaklaşık 60 kat daha hızlı. OpenCV derlenmiş C++ kodu kullanıyor, bizim kodumuz ise Python üzerinde çalışıyor.",
          ], size=15)]
slide(items, notes=(
    "Şimdi sonuçlara geçiyorum. Aynı bina fotoğrafında, aynı kenar haritası ve aynı eşikle iki uygulamayı çalıştırdık. İkisi de pencere ve kat kenarlarını "
    "buluyor. Biz 44, OpenCV 50 doğru buldu. Bu fark tepe seçimi stratejisinden geliyor; biz daha geniş bir komşulukta bastırma yaptığımız için yakın doğruları "
    "tek doğru olarak sayıyoruz. Hız tarafında OpenCV yaklaşık 60 kat önde, çünkü C++ ile yazılmış ve optimize edilmiş."))

# Doğruluk
noise = ["σ = 0", "σ = 10", "σ = 25", "σ = 50"]
slide([title("Doğruluk: gürültü arttıkça ne oluyor?"),
    chart(0.6, 1.5, 7.4, 5.0, "bar", noise, [("Bizim kod", [1.0, 1.0, 1.0, 0.8]), ("OpenCV", [1.0, 1.0, 1.0, 1.0])],
          [ACC, "9AA59E"], "Daire tespiti F1 skoru (sentetik görüntü, 4 daire)", number_format="0.0#", max_v=1.2),
    body(8.4, 1.5, 4.3, 5.4, [
        "F1 skoru, bulunan dairelerin ne kadarının doğru olduğunu ve gerçek dairelerin ne kadarının bulunduğunu birlikte ölçer. 1 en iyi değerdir.",
        "Gürültü σ = 25'e kadar iki uygulama da dört dairenin dördünü hatasız buluyor.",
        "En yüksek gürültüde bizim kodumuz iki sahte daire buluyor ve F1 skoru 0,8'e düşüyor.",
        "Doğrularda iki uygulama da dört doğrunun dördünü buluyor. Çizgiler 2 piksel kalın olduğu için her çizginin iki kenarı ayrı doğru sayılıyor.",
    ], size=14, spacing=8)],
    notes=(
        "Doğruluğu sentetik görüntülerde ölçtük. F1 skoru hem sahte tespitleri hem de kaçırılan şekilleri hesaba katan bir ölçü; 1 mükemmel demek. "
        "Dairelerde gürültü 25'e kadar iki uygulama da mükemmel sonuç veriyor. En yüksek gürültüde bizim kodumuz iki sahte daire buluyor. Doğrularda "
        "iki uygulama da bütün doğruları buluyor, ama çizgiler kalın olduğu için aynı çizginin iki kenarı ayrı doğru olarak sayılıyor ve kesinlik düşüyor."))

# Hız
slide([title("Hız: döngü, NumPy ve OpenCV"),
    chart(0.6, 1.5, 7.6, 5.0, "barh", ["Saf Python döngü", "NumPy vektörize", "Bizim HoughLines (tam)", "OpenCV HoughLines"],
          [("Süre (ms)", [3616.5, 127.9, 147.9, 5.1])], [ACC], "Süre, ms (sentetik 400×400, kısa olan daha iyi)", number_format="#,##0.0"),
    body(8.6, 1.5, 4.1, 5.4, [
        "Döngüden NumPy'a geçmek akümülatör hesabını yaklaşık 28 kat hızlandırdı.",
        "Tepe seçimi de eklendiğinde bizim HoughLines'ımız 148 ms sürüyor.",
        "OpenCV aynı işi 5 ms'de yapıyor ve bizden yaklaşık 29 kat hızlı.",
        "OpenCV'nin avantajı derlenmiş C++ döngüleri ve önceden hesaplanmış sin/cos tablolarıdır.",
    ], size=15)],
    notes=(
        "Hız tarafında üç seviye var. Akümülatörü saf Python döngüsüyle hesaplamak 3,6 saniye sürüyor. Aynı hesabı NumPy ile vektörize edince 128 milisaniyeye "
        "iniyor. Tepe seçimiyle birlikte bizim tam HoughLines fonksiyonumuz 148 milisaniye. OpenCV ise 5 milisaniye. Aradaki fark algoritmadan değil, "
        "OpenCV'nin C++ ile yazılmış ve düşük seviyede optimize edilmiş olmasından kaynaklanıyor."))

# Şerit
pipe = ["Top-hat", "Beyaz/sarı", "Şekil filtresi", "İskelet", "HoughLinesP", "Eğim filtresi", "(ρ, θ) kümeleme"]
items = [title("Uygulama: yol şeridi tespiti")]
x0 = 0.6
for p in pipe:
    w_ = 0.32 + 0.115 * len(p)
    hl = p == "HoughLinesP"
    items += chip(x0, 1.5, w_, p, fill=ACC if hl else PANEL, color=WHITE if hl else INK, size=13)
    x0 += w_ + 0.12
for i, (f, n, col) in enumerate([("yol3_maske.png", "Şerit boyası maskesi", INK),
                                  ("yol3_serit_opencv.jpg", "OpenCV: 4 şerit", INK),
                                  ("yol3_serit_custom.jpg", "Bizim kod: 4 şerit", ACC)]):
    xi = 0.6 + i * 2.75
    items += [img(f, xi, 2.2, 2.6, 3.9), text(xi, 6.15, 2.6, 0.45, n, size=14, bold=True, color=col)]
items += [body(9.0, 2.2, 3.7, 4.0, [
              "Kenar haritası yerine yol boyasını ayırdık. Top-hat filtresi koyu asfalt üzerindeki ince parlak çizgileri bulur, renk filtresi yalnızca beyaz ve sarıyı tutar.",
              "Araç gibi kısa ve geniş parçaları attık, kalan çizgileri tek piksel kalınlığa indirdik.",
              "Aynı doğru üzerindeki parçaları birleştirdik. Kesikli şeridin parçaları böylece tek şerit oldu.",
          ], size=13, spacing=7),
          rect(9.0, 6.2, 3.7, 0.75, PANEL, radius=0.1),
          text(9.15, 6.2, 3.45, 0.75, "Sentetik yolda hata en fazla 5 piksel.", size=14, bold=True, color=ACC, anchor="m")]
slide(items, notes=(
    "Uygulama olarak yol şeridi tespiti yaptık. Kenar haritası kullanınca araçların ve gölgelerin kenarları da çizgi sanılıyordu. Bu yüzden önce yol boyasını "
    "ayırdık: top-hat filtresi koyu asfalt üzerindeki ince parlak yapıları buluyor, renk filtresi de yalnızca beyaz ve sarıyı tutuyor. Araç gibi tıknaz "
    "parçaları attık ve kalan çizgileri tek piksel kalınlığa indirdik. Ardından olasılıksal Hough uyguladık ve aynı doğru üzerindeki parçaları rho-teta "
    "yakınlığına göre birleştirdik. Aynı hat hem OpenCV'nin fonksiyonuyla hem bizim fonksiyonumuzla çalışıyor ve iki taraf da bu fotoğrafta aynı dört şeridi buluyor."))

# Zor durumlar
hard = [("para1_zor.jpg", "Eğik açıdan paralar", "Paralar eğik çekildiği için elips gibi görünüyor. Daire modeli uymadığından sahte daireler çıkıyor."),
        ("satranc_lines.jpg", "Standart Hough, satranç", "Arka plan bulanık ve tahta perspektifli. Eşik 250 olduğunda yalnızca bir doğru bulunuyor."),
        ("yol1_varsayilan.jpg", "Yatay akan yol", "Eğim filtresi yataya yakın çizgileri siliyor ve hiç şerit bulunmuyor. Filtre kapatılınca 6 şerit bulunuyor.")]
items = [title("Zor durumlar: yöntemin sınırları")]
for i, (f, a, b) in enumerate(hard):
    x0 = 0.6 + i * 4.1
    items += [rect(x0, 1.5, 3.9, 3.2, PANEL, radius=0.04), img(f, x0 + 0.1, 1.6, 3.7, 3.0),
              text(x0, 4.85, 3.9, 0.45, a, size=18, bold=True),
              text(x0, 5.3, 3.9, 1.0, b, size=14, color=MUTE)]
items += [rect(0.6, 6.4, 12.1, 0.6, PANEL, radius=0.3),
          text(0.85, 6.4, 11.7, 0.6, "Hough bir şekil modeline dayanır. Şekil modele uymazsa veya parametreler veriye göre ayarlanmazsa sonuç bozulur.",
               size=15, anchor="m")]
slide(items, notes=(
    "Yöntemin sınırlarını da göstermek istiyoruz. Eğik açıdan çekilen paralar elips gibi göründüğü için daire modeli uymuyor ve sahte daireler çıkıyor. "
    "Satranç fotoğrafında standart Hough yüksek eşikte sadece bir doğru buluyor; burada olasılıksal Hough çok daha başarılı. Yolun yatay aktığı fotoğrafta "
    "araç kameraları için koyduğumuz eğim filtresi bütün şeritleri siliyor, filtre kapatılınca altı şerit bulunuyor. Yani sonuç parametre seçimine çok bağlı."))

# Demo
slide([title("Canlı demo: Streamlit arayüzü"),
    rect(0.6, 1.5, 8.2, 5.0, DARK, radius=0.02), img("arayuz.jpg", 0.7, 1.6, 8.0, 4.8),
    body(9.2, 1.5, 3.5, 5.0, [
        "Görüntüyü, görevi ve parametreleri seçiyoruz. Bizim kod ve OpenCV aynı anda çalışıyor.",
        "Tespit sayıları ve süreler üstte görünüyor.",
        "Hough uzayının ısı haritası, video şerit tespiti ve hız ölçümü ayrı sekmelerde.",
    ], size=15, spacing=10),
    caption(0.6, 6.6, 8.2, ".venv\\Scripts\\python -m streamlit run demo/app.py")],
    notes=(
        "Şimdi canlı demoya geçiyorum. Streamlit arayüzünde bir görüntü seçip görevi belirliyoruz. Parametreleri değiştirdikçe bizim kodumuz ve OpenCV "
        "aynı anda çalışıyor; tespit sayıları ve süreler üstte görünüyor. Isı haritası, video ve hız ölçümü ayrı sekmelerde."))

# Sonuç
items = [text(0.7, 0.8, 11.9, 1.0, "Sonuç", size=48, bold=True, color=LIGHT_ON_DARK)]
conc = [("Çıktı 1 ve 2", "Doğru ve daire tespitini OpenCV ile uyguladık ve aynı yöntemleri kendimiz yazdık."),
        ("Doğruluk", "Kendi kodumuz dairelerde orta gürültüye kadar OpenCV ile aynı doğrulukta çalışıyor."),
        ("Hız", "NumPy döngüden 28 kat hızlı, OpenCV ise C++ sayesinde bizden 29 kat hızlı."),
        ("Öğrendiğimiz", "Hough gürültüye dayanıklıdır ama doğru şekil modeli ve parametre seçimi gerektirir.")]
for i, (a, b) in enumerate(conc):
    y0 = 2.05 + i * 1.02
    items += [text(0.7, y0, 2.6, 0.7, a, size=17, bold=True, color=ACC, anchor="m"),
              text(3.3, y0, 9.3, 0.7, b, size=20, color=LIGHT_ON_DARK, anchor="m")]
items += [text(0.7, 6.3, 11.9, 0.7, "Teşekkürler · Sorular?", size=26, bold=True, color=LIGHT_ON_DARK)]
slide(items, bg=DARK, notes=(
    "Özetle, ödevin iki çıktısını da tamamladık. Kendi uygulamamız doğrulukta OpenCV'ye çok yakın, hızda ise C++ optimizasyonu sayesinde OpenCV açık ara önde. "
    "Hough gürültüye dayanıklı bir yöntem, ama şeklin modele uyması ve parametrelerin doğru seçilmesi gerekiyor. Dinlediğiniz için teşekkürler, sorularınızı alabilirim."))


# --------------------------------------------------------------------------
# PPTX yazımı
# --------------------------------------------------------------------------
def rgb(h):
    return RGBColor.from_string(h)


def fit_box(path, x, y, w, h):
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    nw, nh = iw * s, ih * s
    return x + (w - nw) / 2, y + (h - nh) / 2, nw, nh


def add_bullet(p, on):
    pPr = p._p.get_or_add_pPr()
    if on:
        pPr.set("marL", str(Emu(Inches(0.28))))
        pPr.set("indent", str(-Emu(Inches(0.28))))
        bu = etree.SubElement(pPr, qn("a:buFont"))
        bu.set("typeface", "Arial")
        bc = etree.SubElement(pPr, qn("a:buChar"))
        bc.set("char", "•")
    else:
        etree.SubElement(pPr, qn("a:buNone"))


SHAPES = {"rect": MSO_SHAPE.RECTANGLE, "oval": MSO_SHAPE.OVAL, "arrow": MSO_SHAPE.RIGHT_ARROW}


def build_pptx():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    blank = prs.slide_layouts[6]
    for sd in S:
        sl = prs.slides.add_slide(blank)
        sl.background.fill.solid()
        sl.background.fill.fore_color.rgb = rgb(sd["bg"])
        for n, it in enumerate(sd["items"]):
            k = it["k"]
            if k == "rect":
                st = MSO_SHAPE.ROUNDED_RECTANGLE if it["radius"] and it["shape"] == "rect" else SHAPES[it["shape"]]
                sh = sl.shapes.add_shape(st, Inches(it["x"]), Inches(it["y"]), Inches(it["w"]), Inches(it["h"]))
                if st == MSO_SHAPE.ROUNDED_RECTANGLE:
                    sh.adjustments[0] = min(0.5, it["radius"])
                sh.fill.solid()
                sh.fill.fore_color.rgb = rgb(it["fill"])
                sh.line.fill.background()
                sh.shadow.inherit = False
                sh.name = f"Sekil {n}"
            elif k == "img":
                x, y, w, h = fit_box(it["path"], it["x"], it["y"], it["w"], it["h"])
                pic = sl.shapes.add_picture(it["path"], Inches(x), Inches(y), Inches(w), Inches(h))
                pic.name = os.path.basename(it["path"])
            elif k == "text":
                tb = sl.shapes.add_textbox(Inches(it["x"]), Inches(it["y"]), Inches(it["w"]), Inches(it["h"]))
                tf = tb.text_frame
                tf.word_wrap = not it["mono"]
                tf.margin_left = tf.margin_right = Inches(0.05)
                tf.margin_top = tf.margin_bottom = Inches(0.03)
                tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE}[it["anchor"]]
                for pi, ptxt in enumerate(it["paras"]):
                    p = tf.paragraphs[0] if pi == 0 else tf.add_paragraph()
                    p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER}[it["align"]]
                    if len(it["paras"]) > 1:
                        p.space_after = Pt(it["spacing"])
                    add_bullet(p, it["bullets"])
                    r = p.add_run()
                    r.text = ptxt
                    f = r.font
                    f.name = MONO if it["mono"] else FONT
                    f.size = Pt(it["size"])
                    f.bold = it["bold"]
                    f.color.rgb = rgb(it["color"])
                tb.name = f"Kod {n}" if it["mono"] else f"Metin {n}"
            elif k == "chart":
                cd = CategoryChartData()
                cd.categories = it["cats"]
                for name, vals in it["series"]:
                    cd.add_series(name, vals)
                ctype = XL_CHART_TYPE.COLUMN_CLUSTERED if it["kind"] == "bar" else XL_CHART_TYPE.BAR_CLUSTERED
                gf = sl.shapes.add_chart(ctype, Inches(it["x"]), Inches(it["y"]), Inches(it["w"]), Inches(it["h"]), cd)
                ch = gf.chart
                ch.font.name = FONT
                ch.font.size = Pt(13)
                ch.font.color.rgb = rgb(MUTE)
                ch.has_title = True
                ch.chart_title.text_frame.text = it["title"]
                tp = ch.chart_title.text_frame.paragraphs[0].runs[0].font
                tp.size, tp.bold, tp.name = Pt(15), True, FONT
                tp.color.rgb = rgb(INK)
                plot = ch.plots[0]
                plot.gap_width = 60
                if it["kind"] == "bar":
                    plot.overlap = -10
                plot.has_data_labels = True
                dl = plot.data_labels
                dl.number_format = it["fmt"]
                dl.number_format_is_linked = False
                dl.position = XL_LABEL_POSITION.OUTSIDE_END
                dl.font.size = Pt(13)
                dl.font.color.rgb = rgb(INK)
                for s_, col in zip(plot.series, it["colors"]):
                    s_.format.fill.solid()
                    s_.format.fill.fore_color.rgb = rgb(col)
                va = ch.value_axis
                va.has_major_gridlines = True
                va.major_gridlines.format.line.color.rgb = rgb(LINE)
                va.format.line.fill.background()
                va.tick_labels.font.size = Pt(12)
                if it["max_v"]:
                    va.maximum_scale = it["max_v"]
                    va.minimum_scale = 0
                if it["kind"] == "barh":
                    va.visible = False
                    va.has_major_gridlines = False
                    ch.category_axis.reverse_order = True
                ch.category_axis.tick_labels.font.size = Pt(13)
                ch.category_axis.format.line.color.rgb = rgb(LINE)
                ch.has_legend = len(it["series"]) > 1
                if ch.has_legend:
                    ch.legend.position = XL_LEGEND_POSITION.TOP
                    ch.legend.include_in_layout = False
                    ch.legend.font.size = Pt(13)
                gf.name = f"Grafik {n}"
        sl.notes_slide.notes_text_frame.text = sd["notes"]
    prs.core_properties.title = "Hough Transform ile doğru, daire ve yol şeridi tespiti"
    prs.save(OUT)


# --------------------------------------------------------------------------
# Önizleme (yaklaşık): aynı tanımı Pillow ile çizer, taşan metni kırmızı işaretler
# --------------------------------------------------------------------------
DPI = 110
FONTS = {}


def font(size, bold, mono=False):
    key = (size, bold, mono)
    if key not in FONTS:
        if mono:
            f = "C:/Windows/Fonts/courbd.ttf" if bold else "C:/Windows/Fonts/cour.ttf"
        else:
            f = "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf"
        FONTS[key] = ImageFont.truetype(f, int(size * DPI / 72))
    return FONTS[key]


def wrap(d, s, f, maxw):
    lines, cur = [], ""
    for w_ in s.split():
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def px(v):
    return int(round(v * DPI))


def preview():
    os.makedirs(PREV, exist_ok=True)
    for old in os.listdir(PREV):
        if old.startswith("slayt-"):
            os.remove(os.path.join(PREV, old))
    problems = []
    for si, sd in enumerate(S, 1):
        im = Image.new("RGB", (px(W), px(H)), "#" + sd["bg"])
        d = ImageDraw.Draw(im)
        for it in sd["items"]:
            k = it["k"]
            if k == "rect":
                box = [px(it["x"]), px(it["y"]), px(it["x"] + it["w"]), px(it["y"] + it["h"])]
                if it["shape"] == "oval":
                    d.ellipse(box, fill="#" + it["fill"])
                elif it["shape"] == "arrow":
                    x0, y0, x1, y1 = box
                    mx = x0 + (x1 - x0) * .6
                    d.polygon([(x0, y0 + (y1 - y0) * .25), (mx, y0 + (y1 - y0) * .25), (mx, y0), (x1, (y0 + y1) / 2),
                               (mx, y1), (mx, y0 + (y1 - y0) * .75), (x0, y0 + (y1 - y0) * .75)], fill="#" + it["fill"])
                else:
                    d.rounded_rectangle(box, radius=int(min(box[2] - box[0], box[3] - box[1]) * it["radius"]), fill="#" + it["fill"])
            elif k == "img":
                x, y, w, h = fit_box(it["path"], it["x"], it["y"], it["w"], it["h"])
                pic = Image.open(it["path"]).convert("RGB").resize((max(1, px(w)), max(1, px(h))))
                im.paste(pic, (px(x), px(y)))
            elif k == "chart":
                x, y, w, h = it["x"], it["y"], it["w"], it["h"]
                d.rectangle([px(x), px(y), px(x + w), px(y + h)], outline="#" + LINE)
                d.text((px(x) + 8, px(y) + 6), it["title"], font=font(15, True), fill="#" + INK)
                allv = [v for _, vs in it["series"] for v in vs]
                mx = it["max_v"] or max(allv) * 1.15
                n_c, n_s = len(it["cats"]), len(it["series"])
                for ci, c in enumerate(it["cats"]):
                    for sj, (_, vs) in enumerate(it["series"]):
                        col = "#" + it["colors"][sj]
                        if it["kind"] == "bar":
                            slot = (w - 0.8) / n_c
                            bw_ = slot * 0.7 / n_s
                            bx = x + 0.6 + ci * slot + slot * 0.15 + sj * bw_
                            bh = (h - 1.3) * vs[ci] / mx
                            d.rectangle([px(bx), px(y + h - 0.5 - bh), px(bx + bw_), px(y + h - 0.5)], fill=col)
                        else:
                            slot = (h - 0.9) / n_c
                            by = y + 0.7 + ci * slot
                            bl = (w - 3.4) * vs[ci] / mx
                            d.rectangle([px(x + 2.9), px(by), px(x + 2.9 + bl), px(by + slot * 0.6)], fill=col)
                    lx = px(x + 0.6 + ci * (w - 0.8) / n_c) if it["kind"] == "bar" else px(x + 0.1)
                    ly = px(y + h - 0.42) if it["kind"] == "bar" else px(y + 0.7 + ci * (h - 0.9) / n_c)
                    d.text((lx, ly), c, font=font(13, False), fill="#" + MUTE)
            elif k == "text":
                f = font(it["size"], it["bold"], it["mono"])
                indent = 0.28 if it["bullets"] else 0
                maxw = px(it["w"] - 0.1 - indent)
                lh = f.size * (1.15 if it["mono"] else 1.2)
                blocks = [[p] if it["mono"] else wrap(d, p, f, maxw) for p in it["paras"]]
                total = sum(len(b) for b in blocks) * lh + (len(blocks) - 1) * it["spacing"] * DPI / 72
                widest = max((d.textlength(l, font=f) for b in blocks for l in b), default=0)
                y = px(it["y"] + 0.03)
                if it["anchor"] == "m":
                    y = px(it["y"]) + (px(it["h"]) - total) / 2
                for b in blocks:
                    for li, line in enumerate(b):
                        x = px(it["x"] + 0.05 + indent)
                        if it["align"] == "c":
                            x = px(it["x"]) + (px(it["w"]) - d.textlength(line, font=f)) / 2
                        if it["bullets"] and li == 0:
                            d.text((px(it["x"] + 0.07), y), "•", font=f, fill="#" + it["color"])
                        d.text((x, y), line, font=f, fill="#" + it["color"])
                        y += lh
                    y += it["spacing"] * DPI / 72
                over_h = total > px(it["h"]) + 2
                over_w = widest > maxw + 2
                if over_h or over_w:
                    d.rectangle([px(it["x"]), px(it["y"]), px(it["x"] + it["w"]), px(it["y"] + it["h"])], outline="red", width=3)
                    problems.append((si, it["paras"][0][:50], "yükseklik" if over_h else "genişlik"))
            if it["x"] < 0 or it["y"] < 0 or it["x"] + it["w"] > W + 0.01 or it["y"] + it["h"] > H + 0.01:
                problems.append((si, k, "slayt dışına taşıyor"))
        im.save(os.path.join(PREV, f"slayt-{si:02d}.png"))
    return problems


if __name__ == "__main__":
    if os.path.exists(OUT):
        os.remove(OUT)          # eski sunumu sil
    build_pptx()
    print("Sunu:", OUT, "-", len(S), "slayt")
    probs = preview()
    print("Önizleme:", PREV)
    for p in probs:
        print("SORUN:", p)
    if not probs:
        print("Taşma tespit edilmedi")

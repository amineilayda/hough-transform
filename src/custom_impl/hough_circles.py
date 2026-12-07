"""Çıktı 2: Hough daire tespiti (sıfırdan).

İki yöntem:
  A) hough_circles_gradient: OpenCV'nin HOUGH_GRADIENT yöntemi
     1. Canny ile kenarlar, Sobel ile gradyan (gx, gy).
     2. Her kenar noktasından gradyan yönünde (ve tersinde) r in [rmin, rmax]
        boyunca ilerleyerek 2B merkez akümülatörüne oy ver (dp ile ölçeklenmiş).
     3. Akümülatörde param2 eşiğini geçen yerel maksimumları merkez adayı al,
        min_dist ile birbirine yakın olanları ele.
     4. Her merkez için kenar noktalarının uzaklık histogramından en iyi r'yi seç.
  B) hough_circles_3d: klasik (a, b, r) 3B akümülatör (yavaş, kıyas için).
"""
import cv2
import numpy as np


def hough_circles_gradient(gray, dp=1.2, min_dist=30, param1=150, param2=40,
                           min_radius=5, max_radius=100):
    """cv2.HoughCircles(HOUGH_GRADIENT) karşılığı. Dönüş: [(x, y, r), ...]"""
    edges = cv2.Canny(gray, param1 // 2, param1)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)

    # TODO: adım 2-4
    raise NotImplementedError("hough_circles_gradient henüz yazılmadı")


def hough_circles_3d(edges, min_radius=5, max_radius=100, threshold_ratio=0.5,
                     n_angles=100):
    """Klasik 3B akümülatör. Dönüş: [(x, y, r), ...]"""
    # TODO: acc[r, b, a]; her kenar noktası ve her r için çember üzerindeki
    #       (a, b) merkezlerine oy ver; eşik = threshold_ratio * 2*pi*r
    raise NotImplementedError("hough_circles_3d henüz yazılmadı")

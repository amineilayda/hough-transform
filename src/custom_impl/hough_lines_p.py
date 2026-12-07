"""Çıktı 2: Olasılıksal (Progressive Probabilistic) Hough (sıfırdan).

OpenCV'nin HoughLinesP algoritmasının özeti (Matas et al., 2000):
  1. Kenar noktalarını rastgele sırayla dolaş.
  2. Seçilen noktanın oyunu akümülatöre ekle (tüm theta'lar için).
  3. O noktanın en yüksek oyu threshold'u geçmiyorsa sıradaki noktaya geç.
  4. Geçiyorsa: o (rho, theta) doğrusu boyunca iki yöne yürü, max_line_gap'ten
     büyük boşluk görünceye kadar kenar piksellerini topla.
  5. Parça uzunluğu >= min_line_length ise kaydet.
  6. Parçadaki piksellerin oylarını akümülatörden geri çıkar ve onları
     kenar haritasından sil (tekrar kullanılmasınlar).
"""
import numpy as np


def hough_lines_p(edges, rho_res=1.0, theta_res=np.pi / 180, threshold=50,
                  min_line_length=30, max_line_gap=10, seed=0):
    """cv2.HoughLinesP karşılığı. Dönüş: [(x1, y1, x2, y2), ...]"""
    rng = np.random.default_rng(seed)
    mask = edges.copy() > 0
    ys, xs = np.nonzero(mask)
    order = rng.permutation(len(xs))

    # TODO: yukarıdaki adımları uygula
    raise NotImplementedError("hough_lines_p henüz yazılmadı")

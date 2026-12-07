"""Çıktı 2: Standart Hough doğru dönüşümü (sıfırdan).

rho = x*cos(theta) + y*sin(theta)
"""
import numpy as np


def build_accumulator_loop(edges, rho_res=1.0, theta_res=np.pi / 180):
    """Saf Python döngü sürümü (yavaş, hız kıyası ve öğrenme için).

    Dönüş: accumulator (n_rho x n_theta), rhos, thetas
    """
    h, w = edges.shape
    diag = int(np.ceil(np.hypot(h, w)))
    rhos = np.arange(-diag, diag + 1, rho_res)
    thetas = np.arange(0, np.pi, theta_res)
    acc = np.zeros((len(rhos), len(thetas)), dtype=np.int32)

    # TODO: Her kenar pikseli (y, x) için her theta indeksinde rho'yu hesapla,
    #       rho indeksine çevir: idx = round((rho + diag) / rho_res)
    #       ve acc[idx, t] += 1
    raise NotImplementedError("build_accumulator_loop henüz yazılmadı")
    return acc, rhos, thetas


def build_accumulator(edges, rho_res=1.0, theta_res=np.pi / 180):
    """NumPy ile vektörize sürüm.

    İpucu:
      ys, xs = np.nonzero(edges)
      rho_vals = xs[:, None] * cos[None, :] + ys[:, None] * sin[None, :]   # (N, T)
      idx = np.round((rho_vals + diag) / rho_res).astype(int)
      np.add.at(acc, (idx, theta_idx_broadcast), 1)
    """
    h, w = edges.shape
    diag = int(np.ceil(np.hypot(h, w)))
    rhos = np.arange(-diag, diag + 1, rho_res)
    thetas = np.arange(0, np.pi, theta_res)
    acc = np.zeros((len(rhos), len(thetas)), dtype=np.int32)

    # TODO: vektörize oylama
    raise NotImplementedError("build_accumulator henüz yazılmadı")
    return acc, rhos, thetas


def find_peaks(acc, threshold, nms_size=5, max_lines=None):
    """Eşik + non-maximum suppression ile tepe bulma.

    Dönüş: [(rho_idx, theta_idx, votes), ...] oy sayısına göre azalan sırada.
    İpucu: scipy olmadan -> cv2.dilate ile yerel maksimum maskesi:
      local_max = acc == cv2.dilate(acc.astype(np.float32), np.ones((k, k)))
    """
    # TODO
    raise NotImplementedError("find_peaks henüz yazılmadı")


def hough_lines(edges, rho_res=1.0, theta_res=np.pi / 180, threshold=150,
                nms_size=5, max_lines=None, return_accumulator=False):
    """cv2.HoughLines karşılığı. Dönüş: [(rho, theta), ...]"""
    acc, rhos, thetas = build_accumulator(edges, rho_res, theta_res)
    peaks = find_peaks(acc, threshold, nms_size, max_lines)
    lines = [(float(rhos[r]), float(thetas[t])) for r, t, _ in peaks]
    return (lines, acc, rhos, thetas) if return_accumulator else lines

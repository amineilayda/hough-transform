"""Çıktı 2: Standart Hough doğru dönüşümü (sıfırdan).

rho = x*cos(theta) + y*sin(theta)
"""
import cv2
import numpy as np


def _get_hough_space(edges, rho_res=1.0, theta_res=np.pi / 180):
    h, w = edges.shape
    diag = int(np.ceil(np.hypot(h, w)))
    rhos = np.arange(-diag, diag + 1, rho_res, dtype=np.float64)
    thetas = np.arange(0.0, np.pi, theta_res, dtype=np.float64)
    return diag, rhos, thetas


def build_accumulator_loop(edges, rho_res=1.0, theta_res=np.pi / 180):
    """Saf Python döngü sürümü (yavaş, hız kıyası ve öğrenme için).

    Dönüş: accumulator (n_rho x n_theta), rhos, thetas
    """
    diag, rhos, thetas = _get_hough_space(edges, rho_res, theta_res)
    acc = np.zeros((len(rhos), len(thetas)), dtype=np.int32)

    ys, xs = np.nonzero(edges)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    n_rho = len(rhos)

    for y, x in zip(ys, xs):
        x_f = float(x)
        y_f = float(y)
        for t_idx in range(len(thetas)):
            rho = x_f * cos_t[t_idx] + y_f * sin_t[t_idx]
            r_idx = int(np.round((rho + diag) / rho_res))
            if 0 <= r_idx < n_rho:
                acc[r_idx, t_idx] += 1

    return acc, rhos, thetas


def build_accumulator(edges, rho_res=1.0, theta_res=np.pi / 180):
    """NumPy ile vektörize sürüm."""
    diag, rhos, thetas = _get_hough_space(edges, rho_res, theta_res)
    acc = np.zeros((len(rhos), len(thetas)), dtype=np.int32)

    ys, xs = np.nonzero(edges)
    if len(xs) == 0:
        return acc, rhos, thetas

    cos_t = np.cos(thetas)[None, :]  # (1, T)
    sin_t = np.sin(thetas)[None, :]  # (1, T)

    rho_vals = xs[:, None].astype(np.float64) * cos_t + ys[:, None].astype(np.float64) * sin_t  # (N, T)
    r_idx = np.round((rho_vals + diag) / rho_res).astype(np.int64)

    n_rho, n_theta = acc.shape
    t_idx = np.broadcast_to(np.arange(n_theta, dtype=np.int64)[None, :], r_idx.shape)

    valid = (r_idx >= 0) & (r_idx < n_rho)
    np.add.at(acc, (r_idx[valid], t_idx[valid]), 1)

    return acc, rhos, thetas


def find_peaks(acc, threshold, nms_size=5, max_lines=None):
    """Eşik + non-maximum suppression ile tepe bulma.

    Dönüş: [(rho_idx, theta_idx, votes), ...] oy sayısına göre azalan sırada.
    """
    if nms_size < 1:
        raise ValueError("nms_size en az 1 olmalıdır")
    if nms_size % 2 == 0:
        nms_size += 1

    kernel = np.ones((nms_size, nms_size), dtype=np.float32)
    dilated = cv2.dilate(acc.astype(np.float32), kernel, borderType=cv2.BORDER_CONSTANT, borderValue=0)

    local_max = (acc.astype(np.float32) == dilated) & (acc >= threshold)
    r_indices, t_indices = np.nonzero(local_max)

    peaks = [
        (int(r), int(t), int(acc[r, t]))
        for r, t in zip(r_indices, t_indices)
    ]
    peaks.sort(key=lambda item: item[2], reverse=True)

    if max_lines is not None:
        peaks = peaks[:max_lines]

    return peaks


def hough_lines(edges, rho_res=1.0, theta_res=np.pi / 180, threshold=150,
                nms_size=5, max_lines=None, return_accumulator=False):
    """cv2.HoughLines karşılığı. Dönüş: [(rho, theta), ...]"""
    acc, rhos, thetas = build_accumulator(edges, rho_res, theta_res)
    peaks = find_peaks(acc, threshold, nms_size, max_lines)
    lines = [(float(rhos[r]), float(thetas[t])) for r, t, _ in peaks]
    return (lines, acc, rhos, thetas) if return_accumulator else lines
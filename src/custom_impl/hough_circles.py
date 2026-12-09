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


def _ensure_gray(img: np.ndarray) -> np.ndarray:
    return img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def hough_circles_gradient(gray, dp=1.2, min_dist=30, param1=150, param2=40,
                           min_radius=5, max_radius=100):
    """cv2.HoughCircles(HOUGH_GRADIENT) karşılığı. Dönüş: [(x, y, r), ...]"""
    gray_u8 = _ensure_gray(gray)
    if gray_u8.dtype != np.uint8:
        gray_u8 = np.clip(gray_u8, 0, 255).astype(np.uint8)

    high = max(1, int(param1))
    low = max(1, high // 2)
    edges = cv2.Canny(gray_u8, low, high)

    gx = cv2.Sobel(gray_u8, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray_u8, cv2.CV_32F, 0, 1, ksize=3)

    ys, xs = np.nonzero(edges)
    if len(xs) == 0:
        return []

    h, w = gray_u8.shape
    scale = 1.0 / float(dp)
    acc_h = max(1, int(np.ceil(h * scale)))
    acc_w = max(1, int(np.ceil(w * scale)))
    acc = np.zeros((acc_h, acc_w), dtype=np.int32)

    edge_gx = gx[ys, xs]
    edge_gy = gy[ys, xs]
    mag = np.hypot(edge_gx, edge_gy)
    valid_grad = mag > 1e-5
    if not np.any(valid_grad):
        return []

    xs = xs[valid_grad].astype(np.float32)
    ys = ys[valid_grad].astype(np.float32)
    ux = edge_gx[valid_grad] / mag[valid_grad]
    uy = edge_gy[valid_grad] / mag[valid_grad]

    radii = np.arange(int(min_radius), int(max_radius) + 1, dtype=np.float32)
    if len(radii) == 0:
        return []

    # 2. Gradyan yönünde ve tersinde merkez oylaması
    # (N, 1) ve (1, R) yayınımı ile tüm r değerleri için aday merkezler
    for sign in (1.0, -1.0):
        cx = (xs[:, None] + sign * (ux[:, None] * radii[None, :])) * scale
        cy = (ys[:, None] + sign * (uy[:, None] * radii[None, :])) * scale

        ix = np.round(cx).astype(np.int64)
        iy = np.round(cy).astype(np.int64)

        in_bounds = (ix >= 0) & (ix < acc_w) & (iy >= 0) & (iy < acc_h)
        np.add.at(acc, (iy[in_bounds], ix[in_bounds]), 1)

    # 3. param2 eşiğini geçen yerel maksimumlar + min_dist NMS
    kernel = np.ones((3, 3), dtype=np.float32)
    dilated = cv2.dilate(acc.astype(np.float32), kernel, borderType=cv2.BORDER_CONSTANT, borderValue=0)
    cand_mask = (acc.astype(np.float32) == dilated) & (acc >= param2)

    cand_y, cand_x = np.nonzero(cand_mask)
    if len(cand_x) == 0:
        return []

    votes = acc[cand_y, cand_x]
    order = np.argsort(-votes)

    scaled_min_dist = float(min_dist) * scale
    selected_centers = []
    for idx in order:
        cx_s = float(cand_x[idx])
        cy_s = float(cand_y[idx])
        if all(np.hypot(cx_s - sx, cy_s - sy) >= scaled_min_dist for sx, sy in selected_centers):
            selected_centers.append((cx_s, cy_s))

    # 4. Her merkez için yarıçap histogramından en iyi r'yi seç
    all_ys, all_xs = np.nonzero(edges)
    all_xs_f = all_xs.astype(np.float32)
    all_ys_f = all_ys.astype(np.float32)

    r_min_i = int(min_radius)
    r_max_i = int(max_radius)
    n_bins = r_max_i - r_min_i + 1

    circles = []
    for cx_s, cy_s in selected_centers:
        cx_img = cx_s / scale
        cy_img = cy_s / scale

        dists = np.hypot(all_xs_f - cx_img, all_ys_f - cy_img)
        in_r = (dists >= (r_min_i - 0.5)) & (dists <= (r_max_i + 0.5))
        if not np.any(in_r):
            continue

        r_candidates = np.round(dists[in_r]).astype(np.int32)
        r_candidates = np.clip(r_candidates, r_min_i, r_max_i)

        hist = np.bincount(r_candidates - r_min_i, minlength=n_bins)
        # Küçük bir pencere (3 piksel) ile yarıçap oylarını yumuşat
        smooth_hist = np.convolve(hist.astype(np.float32), np.ones(3, dtype=np.float32), mode="same")
        best_idx = int(np.argmax(smooth_hist))
        if smooth_hist[best_idx] > 0:
            best_r = r_min_i + best_idx
            circles.append((int(round(cx_img)), int(round(cy_img)), int(best_r)))

    return circles


def hough_circles_3d(edges, min_radius=5, max_radius=100, threshold_ratio=0.5,
                     n_angles=100):
    """Klasik 3B akümülatör. Dönüş: [(x, y, r), ...]"""
    edge_bin = edges > 0
    ys, xs = np.nonzero(edge_bin)
    if len(xs) == 0:
        return []

    h, w = edges.shape
    r_min_i = max(1, int(min_radius))
    r_max_i = max(r_min_i, int(max_radius))
    radii = np.arange(r_min_i, r_max_i + 1, dtype=np.float32)
    n_r = len(radii)

    angles = np.linspace(0.0, 2.0 * np.pi, int(n_angles), endpoint=False, dtype=np.float32)
    cos_a = np.cos(angles)
    sin_a = np.sin(angles)

    acc = np.zeros((n_r, h, w), dtype=np.int32)

    xs_f = xs.astype(np.float32)
    ys_f = ys.astype(np.float32)

    for r_idx, r_val in enumerate(radii):
        # (N, 1) ve (1, A) -> çember üzerindeki (a, b) merkez adayları
        a_vals = np.round(xs_f[:, None] - r_val * cos_a[None, :]).astype(np.int64)
        b_vals = np.round(ys_f[:, None] - r_val * sin_a[None, :]).astype(np.int64)

        valid = (a_vals >= 0) & (a_vals < w) & (b_vals >= 0) & (b_vals < h)
        if np.any(valid):
            np.add.at(acc[r_idx], (b_vals[valid], a_vals[valid]), 1)

    circles = []
    for r_idx, r_val in enumerate(radii):
        thresh = float(threshold_ratio) * 2.0 * np.pi * float(r_val)
        layer = acc[r_idx]
        hit_y, hit_x = np.nonzero(layer >= thresh)
        for cy, cx in zip(hit_y, hit_x):
            circles.append((int(cx), int(cy), int(round(float(r_val)))))

    return circles
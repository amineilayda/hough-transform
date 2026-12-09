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


def _collect_along_direction(mask, x0, y0, dx, dy, max_line_gap, step_sign):
    """(x0, y0) noktasından (step_sign * dx, step_sign * dy) yönünde yürür."""
    h, w = mask.shape
    gap = 0
    step = 1
    found_pts = []
    last_valid = None

    while True:
        px = int(np.round(x0 + step_sign * step * dx))
        py = int(np.round(y0 + step_sign * step * dy))

        if px < 0 or px >= w or py < 0 or py >= h:
            break

        if mask[py, px]:
            found_pts.append((px, py))
            last_valid = (px, py)
            gap = 0
        else:
            gap += 1
            if gap > max_line_gap:
                break

        step += 1

    return found_pts, last_valid


def hough_lines_p(edges, rho_res=1.0, theta_res=np.pi / 180, threshold=50,
                  min_line_length=30, max_line_gap=10, seed=0):
    """cv2.HoughLinesP karşılığı. Dönüş: [(x1, y1, x2, y2), ...]"""
    rng = np.random.default_rng(seed)
    mask = edges.copy() > 0
    ys, xs = np.nonzero(mask)
    n_pts = len(xs)
    if n_pts == 0:
        return []

    h, w = edges.shape
    diag = int(np.ceil(np.hypot(h, w)))
    rhos = np.arange(-diag, diag + 1, rho_res, dtype=np.float64)
    thetas = np.arange(0.0, np.pi, theta_res, dtype=np.float64)

    n_rho = len(rhos)
    n_theta = len(thetas)
    acc = np.zeros((n_rho, n_theta), dtype=np.int32)

    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    t_indices = np.arange(n_theta, dtype=np.int64)

    # Her kenar pikseli için tüm theta'lardaki rho indeksini ve piksel->indeks eşlemesini tut
    pt_r_idx = np.round(
        (xs[:, None].astype(np.float64) * cos_t[None, :] +
         ys[:, None].astype(np.float64) * sin_t[None, :] + diag) / rho_res
    ).astype(np.int64)
    valid_r = (pt_r_idx >= 0) & (pt_r_idx < n_rho)

    coord_to_pt = {(int(x), int(y)): i for i, (x, y) in enumerate(zip(xs, ys))}
    order = rng.permutation(n_pts)
    lines = []

    for idx in order:
        if not mask[ys[idx], xs[idx]]:
            continue

        # 2. Seçilen noktanın oyunu akümülatöre ekle
        v_mask = valid_r[idx]
        r_vals = pt_r_idx[idx, v_mask]
        t_vals = t_indices[v_mask]
        np.add.at(acc, (r_vals, t_vals), 1)

        # 3. En yüksek oy eşiği kontrolü
        sub_acc = acc[r_vals, t_vals]
        if sub_acc.size == 0:
            continue

        best_pos = int(np.argmax(sub_acc))
        best_votes = int(sub_acc[best_pos])
        if best_votes < threshold:
            continue

        best_r = int(r_vals[best_pos])
        best_t = int(t_vals[best_pos])
        theta = float(thetas[best_t])

        # 4. (rho, theta) doğrusu boyunca iki yöne yürü
        # Doğrunun yön vektörü: (-sin(theta), cos(theta))
        dx = -np.sin(theta)
        dy = np.cos(theta)
        x0, y0 = int(xs[idx]), int(ys[idx])

        fwd_pts, last_fwd = _collect_along_direction(mask, x0, y0, dx, dy, max_line_gap, +1)
        bwd_pts, last_bwd = _collect_along_direction(mask, x0, y0, dx, dy, max_line_gap, -1)

        p_start = last_bwd if last_bwd is not None else (x0, y0)
        p_end = last_fwd if last_fwd is not None else (x0, y0)
        length = float(np.hypot(p_end[0] - p_start[0], p_end[1] - p_start[1]))

        # 5. Parça uzunluğu >= min_line_length ise kaydet ve temizle
        if length >= min_line_length:
            lines.append((p_start[0], p_start[1], p_end[0], p_end[1]))

            seg_pts = [(x0, y0)] + fwd_pts + bwd_pts
            for px, py in seg_pts:
                if mask[py, px]:
                    mask[py, px] = False
                    pt_i = coord_to_pt.get((px, py))
                    if pt_i is not None:
                        pm = valid_r[pt_i]
                        np.add.at(acc, (pt_r_idx[pt_i, pm], t_indices[pm]), -1)

    return lines
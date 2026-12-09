import cv2
import numpy as np

from src.common.preprocess import to_gray
from src.common.draw import draw_segments
from src.custom_impl.hough_lines_p import hough_lines_p
from src.opencv_impl.lines import opencv_hough_lines_p


def lane_color_mask(img_bgr: np.ndarray) -> np.ndarray:
    """Asfalt üzerindeki beyaz ve sarı yol çizgileri için ikili maske üretir."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    hls = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HLS)

    # Uzaktaki/üstteki daha soluk beyaz şeritleri de kapsayan maske
    white_hls = cv2.inRange(
        hls,
        np.array([0, 152, 0], dtype=np.uint8),
        np.array([180, 255, 160], dtype=np.uint8),
    )
    white_hsv = cv2.inRange(
        hsv,
        np.array([0, 0, 160], dtype=np.uint8),
        np.array([180, 95, 255], dtype=np.uint8),
    )
    white_mask = cv2.bitwise_or(white_hls, white_hsv)

    # Sarı şeritler
    yellow_mask = cv2.inRange(
        hsv,
        np.array([12, 50, 85], dtype=np.uint8),
        np.array([42, 255, 255], dtype=np.uint8),
    )

    combined = cv2.bitwise_or(white_mask, yellow_mask)
    kernel = np.ones((3, 3), np.uint8)
    return cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel, iterations=1)


def _is_valid_lane_segment(x1, y1, x2, y2, min_abs_slope: float, min_len: float) -> bool:
    """Çok kısa veya tam yatay alakasız çizgileri elemek için kontrol."""
    dx = float(x2 - x1)
    dy = float(y2 - y1)
    length = float(np.hypot(dx, dy))
    if length < min_len:
        return False
    if abs(dx) < 1e-5:
        return True
    slope = abs(dy / dx)
    return slope >= min_abs_slope


def merge_lane_segments(
    segments,
    img_shape,
    max_slope_diff=0.30,
    max_x_dist=85.0,
    extend_up_ratio=0.14,
):
    """Yakın eğim ve yatay konuma sahip şerit parçalarını birleştirir ve yukarı uzatır."""
    h, w = img_shape[:2]
    items = []
    for x1, y1, x2, y2 in segments:
        dx = float(x2 - x1)
        dy = float(y2 - y1)
        length = float(np.hypot(dx, dy))
        if length < 4.0:
            continue
        if abs(dx) < 1e-4:
            slope = 1e4 if dy >= 0 else -1e4
        else:
            slope = dy / dx
        mid_x = 0.5 * (x1 + x2)
        items.append((slope, mid_x, length, (x1, y1, x2, y2)))

    if not items:
        return []

    used = [False] * len(items)
    merged = []

    for i, (s_i, mx_i, l_i, seg_i) in enumerate(items):
        if used[i]:
            continue
        group = [items[i]]
        used[i] = True

        for j in range(i + 1, len(items)):
            if used[j]:
                continue
            s_j, mx_j, l_j, _ = items[j]
            same_sign = (s_i * s_j) >= -0.08 or (abs(s_i) > 50 and abs(s_j) > 50)
            slope_close = abs(s_i - s_j) <= max_slope_diff or (abs(s_i) > 50 and abs(s_j) > 50)
            if same_sign and slope_close and abs(mx_i - mx_j) <= max_x_dist:
                group.append(items[j])
                used[j] = True

        weights = np.array([g[2] for g in group], dtype=np.float64)
        slopes = np.array([g[0] for g in group], dtype=np.float64)
        mean_slope = float(np.average(slopes, weights=weights))

        xs = np.array([g[3][0] for g in group] + [g[3][2] for g in group], dtype=np.float64)
        ys = np.array([g[3][1] for g in group] + [g[3][3] for g in group], dtype=np.float64)

        up_pad = int(h * extend_up_ratio)
        y_min = int(max(0, ys.min() - up_pad))
        y_max = int(min(h - 1, max(ys.max() + 10, h * 0.96)))
        if y_max <= y_min:
            continue

        if abs(mean_slope) > 50.0:
            x_mean = float(np.mean(xs))
            ix = int(round(x_mean))
            if 0 <= ix < w:
                merged.append((ix, y_min, ix, y_max))
            continue

        if abs(mean_slope) < 1e-3:
            continue

        x_mean = float(np.mean(xs))
        y_mean = float(np.mean(ys))
        intercept = y_mean - mean_slope * x_mean

        x_at_min = (y_min - intercept) / mean_slope
        x_at_max = (y_max - intercept) / mean_slope

        if -w * 0.5 <= x_at_min <= w * 1.5 and -w * 0.5 <= x_at_max <= w * 1.5:
            merged.append((int(round(x_at_min)), y_min, int(round(x_at_max)), y_max))

    return merged


def detect_lanes(
    img_bgr: np.ndarray,
    use_custom: bool = True,
    top_ratio: float = 0.25,
    min_abs_slope: float = 0.15,
    use_color_filter: bool = True,
    merge_lines: bool = True,
    hough_kwargs: dict | None = None,
):
    """Yol şeritlerini üst ve alt bölgelerde tespit eder, birleştirir ve çizer."""
    hough_kwargs = hough_kwargs or {}
    h, w = img_bgr.shape[:2]

    gray = to_gray(img_bgr)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    enhanced_gray = clahe.apply(gray)
    edges = cv2.Canny(enhanced_gray, 35, 130)

    if use_color_filter:
        c_mask = lane_color_mask(img_bgr)
        dilated_color = cv2.dilate(c_mask, np.ones((7, 7), np.uint8), iterations=1)
        combined_edges = cv2.bitwise_and(edges, dilated_color)
        if cv2.countNonZero(combined_edges) < 100:
            combined_edges = edges
    else:
        combined_edges = edges

    # Geniş ROI maskesi
    roi_mask = np.zeros_like(combined_edges)
    y_top = int(h * top_ratio)
    poly = np.array(
        [[(int(w * 0.01), h), (int(w * 0.05), y_top), (int(w * 0.95), y_top), (int(w * 0.99), h)]],
        dtype=np.int32,
    )
    cv2.fillPoly(roi_mask, poly, 255)
    roi_edges = cv2.bitwise_and(combined_edges, roi_mask)

    thr = int(hough_kwargs.get("threshold", 12))
    min_len = int(hough_kwargs.get("min_line_length", 10))
    max_gap = int(hough_kwargs.get("max_line_gap", 40))

    hough_fn = hough_lines_p if use_custom else opencv_hough_lines_p

    # 1. Geçiş: Genel şerit segmentleri
    raw_segs = hough_fn(roi_edges, threshold=thr, min_line_length=min_len, max_line_gap=max_gap)

    # 2. Geçiş: Üst kısımdaki küçük/soluk şeritler için daha duyarlı tarama
    upper_mask = np.zeros_like(roi_edges)
    y_mid = int(h * 0.65)
    upper_poly = np.array(
        [[(int(w * 0.08), y_mid), (int(w * 0.12), y_top), (int(w * 0.88), y_top), (int(w * 0.92), y_mid)]],
        dtype=np.int32,
    )
    cv2.fillPoly(upper_mask, upper_poly, 255)
    upper_edges = cv2.bitwise_and(roi_edges, upper_mask)
    upper_segs = hough_fn(
        upper_edges,
        threshold=max(4, thr // 3),
        min_line_length=max(4, min_len // 2),
        max_line_gap=max_gap + 15,
    )

    all_segs = list(raw_segs) + list(upper_segs)

    filtered = [
        (x1, y1, x2, y2)
        for (x1, y1, x2, y2) in all_segs
        if _is_valid_lane_segment(
            x1,
            y1,
            x2,
            y2,
            min_abs_slope=min_abs_slope,
            min_len=max(4.0, float(min_len) * 0.4),
        )
    ]

    final_lanes = (
        merge_lane_segments(filtered, img_bgr.shape)
        if merge_lines
        else filtered
    )

    vis = draw_segments(img_bgr, final_lanes)
    return vis, final_lanes
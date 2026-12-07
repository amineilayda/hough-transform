"""Uygulama: Hough ile yol şeridi tespiti.

Hat (pipeline):
  1. Kenar haritası (gri -> blur -> Canny)
  2. ROI maskesi: yalnızca yolun bulunduğu alt yamuk bölge
  3. HoughLinesP ile doğru parçaları (OpenCV veya kendi uygulamamız)
  4. Eğime göre sol / sağ şerit ayrımı + yatay/gürültü parçaları eleme
  5. Her taraf için parçaları tek bir doğruya ortalama (uzunluk ağırlıklı)
  6. (Video) Kareler arası yumuşatma ile titremeyi azaltma
"""
import cv2
import numpy as np

from src.common.preprocess import edge_map
from src.opencv_impl.lines import opencv_hough_lines_p


def roi_mask(edges, top_ratio=0.6, top_width_ratio=0.1, bottom_margin_ratio=0.05):
    """Görüntünün alt kısmındaki yamuk bölge dışını siler."""
    h, w = edges.shape[:2]
    top_y = int(h * top_ratio)
    cx = w / 2
    poly = np.array([[
        (int(w * bottom_margin_ratio), h),
        (int(cx - w * top_width_ratio), top_y),
        (int(cx + w * top_width_ratio), top_y),
        (int(w * (1 - bottom_margin_ratio)), h),
    ]], dtype=np.int32)
    mask = np.zeros_like(edges)
    cv2.fillPoly(mask, poly, 255)
    return cv2.bitwise_and(edges, mask), poly


def split_left_right(segments, img_width, min_abs_slope=0.4):
    """Eğime göre sol (negatif eğim, görüntünün solu) / sağ şerit parçaları."""
    left, right = [], []
    for x1, y1, x2, y2 in segments:
        if x2 == x1:
            continue
        slope = (y2 - y1) / (x2 - x1)
        if abs(slope) < min_abs_slope:   # yataya yakın: şerit değil
            continue
        length = np.hypot(x2 - x1, y2 - y1)
        intercept = y1 - slope * x1
        mid_x = (x1 + x2) / 2
        if slope < 0 and mid_x < img_width / 2:
            left.append((slope, intercept, length))
        elif slope > 0 and mid_x > img_width / 2:
            right.append((slope, intercept, length))
    return left, right


def average_lane(params):
    """Uzunluk ağırlıklı ortalama (slope, intercept). Boşsa None."""
    if not params:
        return None
    arr = np.array(params)
    return tuple(np.average(arr[:, :2], axis=0, weights=arr[:, 2]))


def lane_to_points(lane, y_bottom, y_top):
    """y = m x + b doğrusunu iki uç noktaya çevirir."""
    if lane is None:
        return None
    m, b = lane
    return (int((y_bottom - b) / m), int(y_bottom), int((y_top - b) / m), int(y_top))


class LaneDetector:
    """Görüntü ve video için şerit dedektörü.

    hough_fn: (edges, **kwargs) -> [(x1, y1, x2, y2), ...]
              varsayılan OpenCV; kendi uygulama için custom_impl.hough_lines_p
    smoothing: 0 = yumuşatma yok, 0.8 = önceki karelere güçlü bağlılık (video)
    """

    def __init__(self, hough_fn=opencv_hough_lines_p, smoothing=0.0,
                 canny_low=50, canny_high=150, top_ratio=0.6,
                 hough_kwargs=None):
        self.hough_fn = hough_fn
        self.smoothing = smoothing
        self.canny_low, self.canny_high = canny_low, canny_high
        self.top_ratio = top_ratio
        self.hough_kwargs = hough_kwargs or dict(threshold=30, min_line_length=20,
                                                 max_line_gap=60)
        self._prev = {"left": None, "right": None}

    def _smooth(self, side, lane):
        prev = self._prev[side]
        if lane is None:
            return prev
        if prev is not None and self.smoothing > 0:
            a = self.smoothing
            lane = (a * prev[0] + (1 - a) * lane[0], a * prev[1] + (1 - a) * lane[1])
        self._prev[side] = lane
        return lane

    def detect(self, img):
        """Dönüş: dict(left, right, segments, edges, roi_poly)"""
        h, w = img.shape[:2]
        edges = edge_map(img, low=self.canny_low, high=self.canny_high)
        masked, poly = roi_mask(edges, top_ratio=self.top_ratio)
        segments = self.hough_fn(masked, **self.hough_kwargs)
        left_p, right_p = split_left_right(segments, w)
        left = self._smooth("left", average_lane(left_p))
        right = self._smooth("right", average_lane(right_p))
        y_top = int(h * self.top_ratio)
        return dict(left=lane_to_points(left, h, y_top),
                    right=lane_to_points(right, h, y_top),
                    segments=segments, edges=masked, roi_poly=poly)

    @staticmethod
    def draw(img, result, show_segments=True, show_roi=True):
        out = img.copy()
        if show_roi:
            cv2.polylines(out, result["roi_poly"], True, (255, 255, 0), 1)
        if show_segments:
            for x1, y1, x2, y2 in result["segments"]:
                cv2.line(out, (int(x1), int(y1)), (int(x2), int(y2)), (0, 165, 255), 1)
        left, right = result["left"], result["right"]
        if left and right:  # şerit alanını yarı saydam boya
            overlay = out.copy()
            pts = np.array([[left[0], left[1]], [left[2], left[3]],
                            [right[2], right[3]], [right[0], right[1]]], np.int32)
            cv2.fillPoly(overlay, [pts], (0, 255, 0))
            out = cv2.addWeighted(overlay, 0.25, out, 0.75, 0)
        for lane in (left, right):
            if lane:
                cv2.line(out, lane[:2], lane[2:], (0, 0, 255), 6)
        return out


def process_video(path, out_path, detector=None, show=False):
    """Videoyu kare kare işler, sonucu out_path'e yazar."""
    detector = detector or LaneDetector(smoothing=0.8)
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise FileNotFoundError(f"Video açılamadı: {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    writer = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    n = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        vis = LaneDetector.draw(frame, detector.detect(frame))
        writer.write(vis)
        n += 1
        if show:
            cv2.imshow("Serit Tespiti", vis)
            if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                break
    cap.release()
    writer.release()
    cv2.destroyAllWindows()
    return n

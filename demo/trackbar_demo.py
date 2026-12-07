"""Etkileşimli demo: trackbar ile parametreleri canlı değiştir.

Kullanım: python -m demo.trackbar_demo --input data/real/ornek.jpg [--custom]
Çıkış: q veya ESC
"""
import argparse
import cv2
import numpy as np

from src.common.preprocess import load_image, edge_map
from src.common.draw import draw_polar_lines
from src.opencv_impl.lines import opencv_hough_lines
from src.custom_impl.hough_lines import hough_lines

WIN = "Hough Demo"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--custom", action="store_true", help="Kendi uygulamayı kullan")
    args = ap.parse_args()

    img = load_image(args.input)
    detect = hough_lines if args.custom else opencv_hough_lines

    cv2.namedWindow(WIN)
    cv2.createTrackbar("Canny low", WIN, 50, 255, lambda _: None)
    cv2.createTrackbar("Canny high", WIN, 150, 255, lambda _: None)
    cv2.createTrackbar("Threshold", WIN, 120, 400, lambda _: None)

    while True:
        low = cv2.getTrackbarPos("Canny low", WIN)
        high = cv2.getTrackbarPos("Canny high", WIN)
        thr = max(1, cv2.getTrackbarPos("Threshold", WIN))
        edges = edge_map(img, low=low, high=high)
        lines = detect(edges, threshold=thr)
        vis = draw_polar_lines(img, lines)
        edges_bgr = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        cv2.imshow(WIN, np.hstack([edges_bgr, vis]))
        if cv2.waitKey(30) & 0xFF in (ord("q"), 27):
            break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

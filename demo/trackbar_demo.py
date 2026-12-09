"""Etkileşimli demo: trackbar ile parametreleri canlı değiştir.

Kullanım:
  python -m demo.trackbar_demo --input data/real/bina1.jpg [--custom]
  python -m demo.trackbar_demo --input data/real/para2.jpg --task circles [--custom]
Çıkış: q veya ESC
"""
import argparse
import cv2
import numpy as np

from src.common.preprocess import load_image, edge_map, to_gray
from src.common.draw import draw_polar_lines, draw_circles
from src.opencv_impl.lines import opencv_hough_lines
from src.custom_impl.hough_lines import hough_lines
from src.opencv_impl.circles import opencv_hough_circles
from src.custom_impl.hough_circles import hough_circles_gradient

WIN = "Hough Demo"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--task", choices=["lines", "circles"], default="lines")
    ap.add_argument("--custom", action="store_true", help="Kendi uygulamayı kullan")
    args = ap.parse_args()

    img = load_image(args.input)
    gray = to_gray(img)

    cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)

    if args.task == "lines":
        detect = hough_lines if args.custom else opencv_hough_lines
        cv2.createTrackbar("Canny low", WIN, 50, 255, lambda _: None)
        cv2.createTrackbar("Canny high", WIN, 150, 255, lambda _: None)
        cv2.createTrackbar("Threshold", WIN, 400, 1000, lambda _: None)

        while True:
            low = cv2.getTrackbarPos("Canny low", WIN)
            high = max(low + 1, cv2.getTrackbarPos("Canny high", WIN))
            thr = max(1, cv2.getTrackbarPos("Threshold", WIN))

            edges = edge_map(img, low=low, high=high)
            lines = detect(edges, threshold=thr)
            vis = draw_polar_lines(img, lines)
            edges_bgr = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
            cv2.imshow(WIN, np.hstack([edges_bgr, vis]))

            if cv2.waitKey(30) & 0xFF in (ord("q"), 27):
                break
    else:
        cv2.createTrackbar("Canny high", WIN, 150, 255, lambda _: None)
        cv2.createTrackbar("Param2 (Vote)", WIN, 50, 200, lambda _: None)
        cv2.createTrackbar("Min Dist", WIN, 40, 200, lambda _: None)

        while True:
            p1 = max(10, cv2.getTrackbarPos("Canny high", WIN))
            p2 = max(1, cv2.getTrackbarPos("Param2 (Vote)", WIN))
            md = max(1, cv2.getTrackbarPos("Min Dist", WIN))

            if args.custom:
                circles = hough_circles_gradient(
                    gray, dp=1.2, min_dist=md, param1=p1, param2=p2,
                    min_radius=15, max_radius=150
                )
            else:
                circles = opencv_hough_circles(
                    img, dp=1.2, min_dist=md, param1=p1, param2=p2,
                    min_radius=15, max_radius=150
                )

            vis = draw_circles(img, circles)
            edges = cv2.Canny(gray, max(1, p1 // 2), p1)
            edges_bgr = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
            cv2.imshow(WIN, np.hstack([edges_bgr, vis]))

            if cv2.waitKey(30) & 0xFF in (ord("q"), 27):
                break

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
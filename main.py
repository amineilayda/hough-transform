"""Hough Transform projesi giriş noktası.

Örnekler:
  python main.py --mode opencv  --task lines   --input data/synthetic/lines_noise0.png
  python main.py --mode custom  --task circles --input data/synthetic/circles_noise0.png
  python main.py --mode compare --task lines   --input data/synthetic/lines_noise10.png
  python main.py --mode opencv  --task lanes   --input data/synthetic/road_noise0.png
  python main.py --mode opencv  --task lanes   --input data/videos/yol.mp4
"""
import argparse
import os
import cv2

from src.common.preprocess import load_image, edge_map, to_gray
from src.common.draw import draw_polar_lines, draw_segments, draw_circles
from src.opencv_impl.lines import opencv_hough_lines, opencv_hough_lines_p
from src.opencv_impl.circles import opencv_hough_circles
from src.custom_impl.hough_lines import hough_lines
from src.custom_impl.hough_lines_p import hough_lines_p
from src.custom_impl.hough_circles import hough_circles_gradient
from src.applications.lane_detection import LaneDetector, process_video
from src.compare.benchmark import compare_methods, print_table

RESULTS = "results"
VIDEO_EXT = (".mp4", ".avi", ".mov", ".mkv")


def lane_detector(mode, smoothing=0.0):
    fn = opencv_hough_lines_p if mode == "opencv" else hough_lines_p
    return LaneDetector(hough_fn=fn, smoothing=smoothing)


def run(task, mode, img, edges):
    """Seçilen görev ve moda göre (tespitler, çizim fonksiyonu) döndürür."""
    if task == "lines":
        fn = opencv_hough_lines if mode == "opencv" else hough_lines
        return fn(edges, threshold=120), draw_polar_lines
    if task == "linesp":
        fn = opencv_hough_lines_p if mode == "opencv" else hough_lines_p
        return fn(edges), draw_segments
    if task == "circles":
        if mode == "opencv":
            return opencv_hough_circles(img), draw_circles
        gray = cv2.GaussianBlur(to_gray(img), (5, 5), 0)
        return hough_circles_gradient(gray), draw_circles
    if task == "lanes":
        res = lane_detector(mode).detect(img)
        return [l for l in (res["left"], res["right"]) if l], \
            lambda im, _: LaneDetector.draw(im, res)
    raise ValueError(task)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["opencv", "custom", "compare"], default="opencv")
    ap.add_argument("--task", choices=["lines", "linesp", "circles", "lanes"], default="lines")
    ap.add_argument("--input", required=True)
    ap.add_argument("--show", action="store_true", help="Sonucu pencerede göster")
    args = ap.parse_args()

    os.makedirs(RESULTS, exist_ok=True)
    base = os.path.splitext(os.path.basename(args.input))[0]

    if args.input.lower().endswith(VIDEO_EXT):
        if args.task != "lanes" or args.mode == "compare":
            raise SystemExit("Video girişi yalnızca --task lanes ve opencv/custom modunda desteklenir")
        out = os.path.join(RESULTS, f"{base}_lanes_{args.mode}.mp4")
        n = process_video(args.input, out, lane_detector(args.mode, 0.8), show=args.show)
        print(f"{n} kare işlendi -> {out}")
        return

    img = load_image(args.input)
    edges = edge_map(img)

    if args.mode == "compare":
        rows = compare_methods({
            "OpenCV": lambda: run(args.task, "opencv", img, edges)[0],
            "Custom": lambda: run(args.task, "custom", img, edges)[0],
        })
        print_table(rows)
        return

    detections, draw = run(args.task, args.mode, img, edges)
    vis = draw(img, detections)
    out = os.path.join(RESULTS, f"{base}_{args.task}_{args.mode}.png")
    cv2.imwrite(out, vis)
    print(f"{len(detections)} tespit -> {out}")
    if args.show:
        cv2.imshow("Sonuç", vis)
        cv2.waitKey(0)


if __name__ == "__main__":
    main()

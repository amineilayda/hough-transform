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
import time
import cv2
import numpy as np

from src.common.preprocess import load_image, edge_map, to_gray
from src.common.draw import draw_polar_lines, draw_segments, draw_circles
from src.opencv_impl.lines import opencv_hough_lines, opencv_hough_lines_p
from src.opencv_impl.circles import opencv_hough_circles
from src.custom_impl.hough_lines import hough_lines
from src.custom_impl.hough_lines_p import hough_lines_p
from src.custom_impl.hough_circles import hough_circles_gradient
from src.applications.lane_detection import detect_lanes

RESULTS = "results"
VIDEO_EXT = (".mp4", ".avi", ".mov", ".mkv")


def process_video(path, out_path, mode, show=False):
    """Videoyu kare kare şerit tespitinden geçirip out_path'e yazar."""
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise SystemExit(f"Video açılamadı: {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    writer = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    n = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        vis, _ = detect_lanes(frame, use_custom=(mode == "custom"))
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


def time_it(fn, repeats=3):
    """fn'i repeats kez çalıştırır. Dönüş: (son sonuç, ortalama ms, std ms)"""
    times, res = [], None
    for _ in range(repeats):
        t0 = time.perf_counter()
        res = fn()
        times.append((time.perf_counter() - t0) * 1e3)
    return res, float(np.mean(times)), float(np.std(times))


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
        vis, lanes = detect_lanes(img, use_custom=(mode == "custom"))
        return lanes, lambda im, _: vis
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
        n = process_video(args.input, out, args.mode, show=args.show)
        print(f"{n} kare işlendi -> {out}")
        return

    img = load_image(args.input)
    edges = edge_map(img)

    if args.mode == "compare":
        print(f"{'Yöntem':<10}{'Tespit':>8}{'Süre (ms)':>18}")
        for name in ("opencv", "custom"):
            res, mean_ms, std_ms = time_it(lambda: run(args.task, name, img, edges)[0])
            print(f"{name:<10}{len(res):>8}{mean_ms:>11.1f} ± {std_ms:.1f}")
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

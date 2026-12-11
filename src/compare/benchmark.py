import glob
import json
import os
import re
import time
import cv2
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from src.common.preprocess import load_image, to_gray, edge_map
from src.custom_impl.hough_lines import (
    hough_lines,
    build_accumulator,
    build_accumulator_loop,
)
from src.custom_impl.hough_circles import hough_circles_gradient
from src.opencv_impl.lines import opencv_hough_lines
from src.opencv_impl.circles import opencv_hough_circles
from src.compare.metrics import (
    evaluate_lines,
    evaluate_circles,
    plot_noise_performance,
)


def _parse_noise_level(filename: str) -> int:
    m = re.search(r"noise(\d+)", filename.lower())
    return int(m.group(1)) if m else 0


def _load_gt(img_path: str, key: str) -> list:
    """Sentetik görüntünün yanındaki JSON'dan gerçek değerleri (ground truth) okur.

    data/generate_synthetic.py her görüntü için çizdiği şekillerin parametrelerini
    aynı adla .json dosyasına yazar. Referans olarak OpenCV'nin kendi çıktısını
    kullanmak OpenCV lehine taraflı olacağından bağımsız kaynak bu dosyalardır.
    """
    json_path = os.path.splitext(img_path)[0] + ".json"
    if not os.path.exists(json_path):
        raise FileNotFoundError(
            f"Gerçek değer dosyası yok: {json_path} — önce `python data/generate_synthetic.py` çalıştırın"
        )
    with open(json_path, encoding="utf-8") as f:
        return json.load(f)[key]


def run_speed_benchmark(img_path: str = "data/synthetic/lines_noise0.png", out_dir: str = "results") -> pd.DataFrame:
    """Saf Python döngü, NumPy vektörize ve OpenCV sürelerini ölçer ve bar grafik kaydeder."""
    os.makedirs(out_dir, exist_ok=True)
    img = load_image(img_path)
    edges = edge_map(img)

    rows = []

    t0 = time.perf_counter()
    acc_loop, _, _ = build_accumulator_loop(edges)
    dt_loop = (time.perf_counter() - t0) * 1000.0
    rows.append({"yontem": "Pure Python Loop (Acc)", "sure_ms": round(dt_loop, 2)})

    t0 = time.perf_counter()
    acc_vec, _, _ = build_accumulator(edges)
    dt_vec = (time.perf_counter() - t0) * 1000.0
    rows.append({"yontem": "NumPy Vectorized (Acc)", "sure_ms": round(dt_vec, 2)})

    t0 = time.perf_counter()
    _ = hough_lines(edges, threshold=100)
    dt_custom = (time.perf_counter() - t0) * 1000.0
    rows.append({"yontem": "Custom HoughLines", "sure_ms": round(dt_custom, 2)})

    t0 = time.perf_counter()
    _ = opencv_hough_lines(edges, threshold=100)
    dt_ocv = (time.perf_counter() - t0) * 1000.0
    rows.append({"yontem": "OpenCV HoughLines", "sure_ms": round(dt_ocv, 2)})

    df_speed = pd.DataFrame(rows)
    df_speed.to_csv(os.path.join(out_dir, "benchmark_timing.csv"), index=False)

    plt.figure(figsize=(8, 4.5))
    bars = plt.bar(df_speed["yontem"], df_speed["sure_ms"])
    plt.title(f"Hız Kıyaslaması ({os.path.basename(img_path)})")
    plt.ylabel("Süre (ms)")
    plt.xticks(rotation=15, ha="right")
    plt.grid(axis="y", linestyle="--", alpha=0.4)
    for bar in bars:
        h_val = bar.get_height()
        plt.text(bar.get_x() + bar.get_width() / 2.0, h_val, f"{h_val:.1f}", ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_timing.png"), dpi=150)
    plt.close()

    diff_val = int(np.abs(acc_loop - acc_vec).max())
    print(f"[Benchmark] Akümülatör maks. farkı: {diff_val} | Döngü/Vektörize hızlanma: {dt_loop / max(dt_vec, 0.01):.2f}x")
    return df_speed


def run_synthetic_accuracy(out_dir: str = "results") -> pd.DataFrame:
    """Sentetik doğru ve daire görüntülerinde gürültü seviyesine göre metrikleri üretir."""
    os.makedirs(out_dir, exist_ok=True)
    records = []

    # 1. Doğru gürültü serisi
    line_files = sorted(glob.glob("data/synthetic/lines_noise*.png"), key=_parse_noise_level)

    for path in line_files:
        gt_lines = _load_gt(path, "lines")
        fname = os.path.basename(path)
        n_lvl = _parse_noise_level(fname)
        img = load_image(path)
        edges = edge_map(img)

        for impl_name, fn in [
            ("Custom", lambda e: hough_lines(e, threshold=120)),
            ("OpenCV", lambda e: opencv_hough_lines(e, threshold=120)),
        ]:
            t0 = time.perf_counter()
            preds = fn(edges)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            m = evaluate_lines(preds, gt_lines)
            records.append(
                {
                    "task": "HoughLines",
                    "file": fname,
                    "noise_level": n_lvl,
                    "impl": impl_name,
                    "time_ms": round(dt_ms, 2),
                    "detections": len(preds),
                    **m,
                }
            )

    # 2. Daire gürültü serisi
    circle_files = sorted(glob.glob("data/synthetic/circles_noise*.png"), key=_parse_noise_level)
    circle_params = dict(dp=1.2, min_dist=30, param1=140, param2=45, min_radius=15, max_radius=140)

    for path in circle_files:
        gt_circles = _load_gt(path, "circles")
        fname = os.path.basename(path)
        n_lvl = _parse_noise_level(fname)
        img = load_image(path)

        # Adil kıyas: opencv_hough_circles girdiyi 5x5 Gaussian ile yumuşatıyor;
        # kendi uygulamamıza da aynı ön işleme uygulanır (süreye dahil).
        for impl_name, fn in [
            ("Custom", lambda c_img: hough_circles_gradient(
                cv2.GaussianBlur(to_gray(c_img), (5, 5), 0), **circle_params)),
            ("OpenCV", lambda c_img: opencv_hough_circles(c_img, blur_ksize=5, **circle_params)),
        ]:
            t0 = time.perf_counter()
            preds = fn(img)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            m = evaluate_circles(preds, gt_circles)
            records.append(
                {
                    "task": "HoughCircles",
                    "file": fname,
                    "noise_level": n_lvl,
                    "impl": impl_name,
                    "time_ms": round(dt_ms, 2),
                    "detections": len(preds),
                    **m,
                }
            )

    df_acc = pd.DataFrame(records)
    csv_path = os.path.join(out_dir, "synthetic_metrics.csv")
    df_acc.to_csv(csv_path, index=False)

    plot_noise_performance(df_acc, "HoughLines", os.path.join(out_dir, "noise_curve_lines.png"))
    plot_noise_performance(df_acc, "HoughCircles", os.path.join(out_dir, "noise_curve_circles.png"))

    print(f"[Metrics] Kaydedildi: {csv_path} ({len(df_acc)} satır)")
    return df_acc


if __name__ == "__main__":
    run_speed_benchmark()
    run_synthetic_accuracy()
import matplotlib

matplotlib.use("Agg")

import os
import re
from typing import Iterable

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def _normalize_lines(lines: Iterable) -> list[tuple[float, float]]:
    """(rho, theta) veya (rho, theta, votes) girdilerini (rho, theta_rad) listesine çevirir."""
    out: list[tuple[float, float]] = []
    if lines is None:
        return out
    arr = np.asarray(lines, dtype=np.float64)
    if arr.size == 0:
        return out
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    if arr.ndim == 3:
        arr = arr.reshape(-1, arr.shape[-1])
    for row in arr:
        rho = float(row[0])
        theta = float(row[1])
        if abs(theta) > np.pi + 0.05:
            theta = np.deg2rad(theta)
        if rho < 0:
            rho = -rho
            theta = theta - np.pi
        theta = float((theta + np.pi) % (2 * np.pi) - np.pi)
        out.append((rho, theta))
    return out


def _normalize_circles(circles: Iterable) -> list[tuple[float, float, float]]:
    """(x, y, r) girdilerini (cx, cy, r) listesine çevirir."""
    out: list[tuple[float, float, float]] = []
    if circles is None:
        return out
    arr = np.asarray(circles, dtype=np.float64)
    if arr.size == 0:
        return out
    if arr.ndim == 3:
        arr = arr.reshape(-1, arr.shape[-1])
    elif arr.ndim == 1:
        arr = arr.reshape(1, -1)
    for row in arr:
        if len(row) >= 3:
            out.append((float(row[0]), float(row[1]), float(row[2])))
    return out


def evaluate_lines(
    pred_lines: Iterable,
    gt_lines: Iterable,
    rho_tol: float = 8.0,
    theta_tol_deg: float = 4.0,
) -> dict:
    """Doğru tespitleri için precision, recall, F1 ve rho/theta hatalarını hesaplar."""
    preds = _normalize_lines(pred_lines)
    gts = _normalize_lines(gt_lines)
    theta_tol = np.deg2rad(theta_tol_deg)

    matched_gt: set[int] = set()
    tp = 0
    rho_errors: list[float] = []
    theta_errors_deg: list[float] = []

    for p_rho, p_theta in preds:
        best_j = None
        best_score = float("inf")
        best_drho = None
        best_dtheta = None

        for j, (g_rho, g_theta) in enumerate(gts):
            if j in matched_gt:
                continue
            drho = abs(p_rho - g_rho)
            dtheta = abs((p_theta - g_theta + np.pi / 2) % np.pi - np.pi / 2)
            if drho <= rho_tol and dtheta <= theta_tol:
                score = (drho / max(rho_tol, 1e-6)) + (dtheta / max(theta_tol, 1e-6))
                if score < best_score:
                    best_score = score
                    best_j = j
                    best_drho = drho
                    best_dtheta = float(np.rad2deg(dtheta))

        if best_j is not None:
            matched_gt.add(best_j)
            tp += 1
            rho_errors.append(best_drho)
            theta_errors_deg.append(best_dtheta)

    fp = max(0, len(preds) - tp)
    fn = max(0, len(gts) - tp)

    precision = tp / (tp + fp) if (tp + fp) > 0 else (1.0 if len(gts) == 0 else 0.0)
    recall = tp / (tp + fn) if (tp + fn) > 0 else (1.0 if len(preds) == 0 else 0.0)
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1": round(float(f1), 4),
        "rho_mae": round(float(np.mean(rho_errors)), 3) if rho_errors else np.nan,
        "theta_mae_deg": round(float(np.mean(theta_errors_deg)), 3) if theta_errors_deg else np.nan,
    }


def evaluate_circles(
    pred_circles: Iterable,
    gt_circles: Iterable,
    center_tol: float = 10.0,
    radius_tol: float = 8.0,
) -> dict:
    """Daire tespitleri için precision, recall, F1 ve merkez/yarıçap hatalarını hesaplar."""
    preds = _normalize_circles(pred_circles)
    gts = _normalize_circles(gt_circles)

    matched_gt: set[int] = set()
    tp = 0
    center_errors: list[float] = []
    radius_errors: list[float] = []

    for px, py, pr in preds:
        best_j = None
        best_score = float("inf")
        best_dc = None
        best_dr = None

        for j, (gx, gy, gr) in enumerate(gts):
            if j in matched_gt:
                continue
            dc = float(np.hypot(px - gx, py - gy))
            dr = abs(pr - gr)
            if dc <= center_tol and dr <= radius_tol:
                score = (dc / max(center_tol, 1e-6)) + (dr / max(radius_tol, 1e-6))
                if score < best_score:
                    best_score = score
                    best_j = j
                    best_dc = dc
                    best_dr = dr

        if best_j is not None:
            matched_gt.add(best_j)
            tp += 1
            center_errors.append(best_dc)
            radius_errors.append(best_dr)

    fp = max(0, len(preds) - tp)
    fn = max(0, len(gts) - tp)

    precision = tp / (tp + fp) if (tp + fp) > 0 else (1.0 if len(gts) == 0 else 0.0)
    recall = tp / (tp + fn) if (tp + fn) > 0 else (1.0 if len(preds) == 0 else 0.0)
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1": round(float(f1), 4),
        "center_mae_px": round(float(np.mean(center_errors)), 3) if center_errors else np.nan,
        "radius_mae_px": round(float(np.mean(radius_errors)), 3) if radius_errors else np.nan,
    }


def extract_gt_lines_from_image(img_bgr: np.ndarray, threshold: int = 120):
    """Temiz kenar haritasından referans doğru listesi üretir."""
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    raw = cv2.HoughLines(edges, 1, np.pi / 180.0, threshold)
    return _normalize_lines(raw)


def extract_gt_circles_from_image(
    img_bgr: np.ndarray,
    param2: int = 45,
    min_r: int = 15,
    max_r: int = 140,
):
    """Temiz sentetik daire görüntüsünden referans daire listesi üretir."""
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 1.2)
    raw = cv2.HoughCircles(
        blurred,
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=30,
        param1=140,
        param2=param2,
        minRadius=min_r,
        maxRadius=max_r,
    )
    return _normalize_circles(raw)


def plot_noise_performance(df: pd.DataFrame, task_name: str, out_path: str) -> None:
    """Gürültü seviyesine göre F1 / Precision / Recall değişimini grafiğe döker."""
    if df is None or df.empty or "task" not in df.columns:
        return

    sub = df[df["task"] == task_name].copy()
    if sub.empty:
        return

    if "noise_level" in sub.columns:
        noise_col = "noise_level"
    elif "noise" in sub.columns:
        noise_col = "noise"
    elif "file" in sub.columns:
        sub["_noise"] = sub["file"].astype(str).apply(
            lambda s: int(m.group(1)) if (m := re.search(r"noise(\d+)", s.lower())) else 0
        )
        noise_col = "_noise"
    else:
        return

    if "impl" not in sub.columns or "f1" not in sub.columns:
        return

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    plt.figure(figsize=(8, 4.8))

    for impl_name, grp in sub.groupby("impl", sort=False):
        grp_sorted = grp.sort_values(noise_col)
        plt.plot(
            grp_sorted[noise_col],
            grp_sorted["f1"],
            marker="o",
            linewidth=2,
            label=f"{impl_name} — F1",
        )
        if "precision" in grp_sorted.columns:
            plt.plot(
                grp_sorted[noise_col],
                grp_sorted["precision"],
                linestyle="--",
                marker="s",
                alpha=0.75,
                label=f"{impl_name} — Precision",
            )
        if "recall" in grp_sorted.columns:
            plt.plot(
                grp_sorted[noise_col],
                grp_sorted["recall"],
                linestyle=":",
                marker="^",
                alpha=0.75,
                label=f"{impl_name} — Recall",
            )

    plt.title(f"{task_name} — Gürültü Seviyesine Göre Başarı")
    plt.xlabel("Gürültü Seviyesi")
    plt.ylabel("Skor (0 - 1)")
    plt.ylim(-0.05, 1.05)
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.legend(fontsize=8, ncol=2)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
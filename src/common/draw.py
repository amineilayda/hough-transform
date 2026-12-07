"""Tespit sonuçlarını görüntü üzerine çizme yardımcıları."""
import cv2
import numpy as np


def draw_polar_lines(img, lines, color=(0, 0, 255), thickness=2):
    """lines: [(rho, theta), ...]"""
    out = img.copy()
    L = 2 * max(img.shape[:2])
    for rho, theta in lines:
        a, b = np.cos(theta), np.sin(theta)
        x0, y0 = a * rho, b * rho
        p1 = (int(x0 - L * b), int(y0 + L * a))
        p2 = (int(x0 + L * b), int(y0 - L * a))
        cv2.line(out, p1, p2, color, thickness)
    return out


def draw_segments(img, segments, color=(0, 255, 0), thickness=2):
    """segments: [(x1, y1, x2, y2), ...]"""
    out = img.copy()
    for x1, y1, x2, y2 in segments:
        cv2.line(out, (int(x1), int(y1)), (int(x2), int(y2)), color, thickness)
    return out


def draw_circles(img, circles, color=(255, 0, 0), thickness=2):
    """circles: [(x, y, r), ...]"""
    out = img.copy()
    for x, y, r in circles:
        cv2.circle(out, (int(x), int(y)), int(r), color, thickness)
        cv2.circle(out, (int(x), int(y)), 2, (0, 0, 255), 3)
    return out

"""Çıktı 1: OpenCV ile doğru tespiti."""
import cv2
import numpy as np


def opencv_hough_lines(edges, rho=1.0, theta=np.pi / 180, threshold=150):
    """Standart Hough. Dönüş: [(rho, theta), ...]"""
    res = cv2.HoughLines(edges, rho, theta, threshold)
    return [] if res is None else [tuple(l) for l in np.asarray(res).reshape(-1, 2)]


def opencv_hough_lines_p(edges, rho=1.0, theta=np.pi / 180, threshold=50,
                         min_line_length=30, max_line_gap=10):
    """Olasılıksal Hough. Dönüş: [(x1, y1, x2, y2), ...]"""
    res = cv2.HoughLinesP(edges, rho, theta, threshold,
                          minLineLength=min_line_length, maxLineGap=max_line_gap)
    return [] if res is None else [tuple(l) for l in np.asarray(res).reshape(-1, 4)]

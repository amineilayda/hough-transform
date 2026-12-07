"""Çıktı 1: OpenCV ile daire tespiti (HOUGH_GRADIENT)."""
import cv2
import numpy as np
from src.common.preprocess import to_gray


def opencv_hough_circles(img, dp=1.2, min_dist=30, param1=150, param2=40,
                         min_radius=0, max_radius=0, blur_ksize=5):
    """Not: HoughCircles kendi içinde Canny uygular; bu yüzden gri görüntü alır.
    Dönüş: [(x, y, r), ...]"""
    gray = cv2.GaussianBlur(to_gray(img), (blur_ksize, blur_ksize), 0)
    res = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, dp, min_dist,
                           param1=param1, param2=param2,
                           minRadius=min_radius, maxRadius=max_radius)
    return [] if res is None else [tuple(c) for c in np.asarray(res).reshape(-1, 3)]

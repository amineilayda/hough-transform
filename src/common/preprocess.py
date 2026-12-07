"""Ortak ön işleme: gri tonlama -> Gaussian blur -> Canny."""
import cv2
import numpy as np


def load_image(path: str) -> np.ndarray:
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f"Görüntü okunamadı: {path}")
    return img


def to_gray(img: np.ndarray) -> np.ndarray:
    return img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def edge_map(img: np.ndarray, blur_ksize: int = 5, low: int = 50, high: int = 150) -> np.ndarray:
    """Hough'a girecek ikili kenar haritasını döndürür (0/255)."""
    gray = to_gray(img)
    blurred = cv2.GaussianBlur(gray, (blur_ksize, blur_ksize), 0)
    return cv2.Canny(blurred, low, high)

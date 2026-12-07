"""Gerçek değerleri (ground truth) bilinen sentetik test görüntüleri üretir.

Kullanım: python data/generate_synthetic.py
Çıktı: data/synthetic/*.png ve aynı adla *.json (gerçek doğrular/daireler)
"""
import json
import os
import cv2
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "synthetic")
rng = np.random.default_rng(42)


def add_noise(img, sigma):
    if sigma <= 0:
        return img
    noisy = img.astype(np.float32) + rng.normal(0, sigma, img.shape)
    return np.clip(noisy, 0, 255).astype(np.uint8)


def make_lines(n=4, size=(400, 400)):
    h, w = size
    img = np.zeros((h, w), np.uint8)
    gts = []
    for _ in range(n):
        theta = rng.uniform(0, np.pi)
        rho = rng.uniform(-0.4, 0.4) * min(h, w) + (w / 2) * np.cos(theta) + (h / 2) * np.sin(theta)
        a, b = np.cos(theta), np.sin(theta)
        L = 2 * max(h, w)
        x0, y0 = a * rho, b * rho
        cv2.line(img, (int(x0 - L * b), int(y0 + L * a)), (int(x0 + L * b), int(y0 - L * a)), 255, 2)
        gts.append([float(rho), float(theta)])
    return img, {"lines": gts}


def make_circles(n=4, size=(400, 400)):
    h, w = size
    img = np.zeros((h, w), np.uint8)
    gts = []
    while len(gts) < n:
        r = int(rng.integers(20, 70))
        x, y = int(rng.integers(r, w - r)), int(rng.integers(r, h - r))
        if all(np.hypot(x - gx, y - gy) > r + gr + 10 for gx, gy, gr in gts):
            cv2.circle(img, (x, y), r, 255, 2)
            gts.append([x, y, r])
    return img, {"circles": gts}


def make_road(size=(360, 640)):
    """Perspektifli basit yol: gri asfalt, sol düz + sağ kesikli beyaz şerit."""
    h, w = size
    img = np.full((h, w, 3), (90, 90, 90), np.uint8)
    img[: int(h * 0.55)] = (200, 160, 110)               # gökyüzü
    vy, vx = int(h * 0.55), w // 2                        # kaybolma noktası
    lb, rb = (int(w * 0.12), h), (int(w * 0.88), h)       # alt uçlar
    y_top = int(h * 0.62)
    def at(p, y):  # kaybolma noktası ile p arasındaki doğruda y'deki x
        return int(vx + (p[0] - vx) * (y - vy) / (p[1] - vy))
    cv2.line(img, (at(lb, y_top), y_top), lb, (255, 255, 255), 6)
    for y0 in range(y_top, h, 40):                        # kesikli sağ şerit
        y1 = min(y0 + 22, h)
        cv2.line(img, (at(rb, y0), y0), (at(rb, y1), y1), (255, 255, 255), 6)
    gt = {"lanes": {"left": [at(lb, y_top), y_top, lb[0], lb[1]],
                    "right": [at(rb, y_top), y_top, rb[0], rb[1]]}}
    return img, gt


def main():
    os.makedirs(OUT, exist_ok=True)
    for kind, fn in [("lines", make_lines), ("circles", make_circles)]:
        clean, gt = fn()
        for sigma in [0, 10, 25, 50]:
            name = f"{kind}_noise{sigma}"
            cv2.imwrite(os.path.join(OUT, name + ".png"), add_noise(clean, sigma))
            with open(os.path.join(OUT, name + ".json"), "w") as f:
                json.dump(gt, f, indent=2)
    road, gt = make_road()
    for sigma in [0, 15]:
        name = f"road_noise{sigma}"
        cv2.imwrite(os.path.join(OUT, name + ".png"), add_noise(road, sigma))
        with open(os.path.join(OUT, name + ".json"), "w") as f:
            json.dump(gt, f, indent=2)
    print(f"Sentetik görüntüler oluşturuldu: {OUT}")


if __name__ == "__main__":
    main()

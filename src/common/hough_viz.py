"""Hough uzayı (akümülatör) görselleştirmesi.

Akümülatördeki her hücre bir (ρ, θ) doğrusuna verilen oy sayısıdır. Isı
haritasında her kenar pikseli bir sinüs eğrisi olarak görünür; eğrilerin
kesiştiği parlak noktalar görüntüdeki doğrulardır.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot_accumulator(acc, rhos, thetas, custom_lines=None, opencv_lines=None,
                     log_scale=True, title="Hough Uzayı (Akümülatör)", figsize=(10, 4.5)):
    """Akümülatörü ısı haritası olarak çizer, bulunan doğruları işaretler.

    acc:           (n_rho, n_theta) oy matrisi
    rhos, thetas:  eksen değerleri (piksel, radyan)
    custom_lines:  [(rho, theta), ...] kendi uygulamamızın bulduğu tepeler  → yeşil daire
    opencv_lines:  [(rho, theta), ...] OpenCV'nin bulduğu doğrular        → mavi çarpı
    log_scale:     log(1 + oy); zayıf sinüs eğrilerini de görünür kılar
    Dönüş: matplotlib Figure
    """
    data = np.log1p(acc) if log_scale else acc
    fig, ax = plt.subplots(figsize=figsize)
    im = ax.imshow(
        data,
        extent=[np.rad2deg(thetas[0]), np.rad2deg(thetas[-1]), rhos[0], rhos[-1]],
        origin="lower", aspect="auto", cmap="inferno", interpolation="nearest",
    )
    cbar = fig.colorbar(im, ax=ax, pad=0.01)
    cbar.set_label("log(1 + oy)" if log_scale else "oy sayısı")

    if opencv_lines:
        r, t = np.array(opencv_lines, dtype=float).reshape(-1, 2).T
        ax.scatter(np.rad2deg(t), r, marker="x", s=70, linewidths=1.8,
                   color="#3fa9ff", label=f"OpenCV ({len(r)})")
    if custom_lines:
        r, t = np.array(custom_lines, dtype=float).reshape(-1, 2).T
        ax.scatter(np.rad2deg(t), r, marker="o", s=110, facecolors="none",
                   linewidths=1.8, edgecolors="#4dff7a", label=f"Bizim ({len(r)})")
    if custom_lines or opencv_lines:
        ax.legend(loc="upper right", framealpha=0.85, fontsize=9)

    ax.set_xlabel("θ (derece)")
    ax.set_ylabel("ρ (piksel)")
    ax.set_title(title)
    fig.tight_layout()
    return fig

"""Rapor ve sunum için teori görselleri.

Kullanım: python -m report.figures
Çıktı:   report/figures/*.png
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), "figures")


def fig_rho_theta():
    """Bir doğrunun (ρ, θ) normal temsili."""
    rho, theta = 6.0, np.deg2rad(35)
    a, b = np.cos(theta), np.sin(theta)
    x0, y0 = a * rho, b * rho
    t = np.linspace(-8, 8, 2)
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot(x0 - t * b, y0 + t * a, "b", lw=2, label="doğru")
    ax.plot([0, x0], [0, y0], "r--", lw=1.5)
    ax.annotate("ρ", ((x0) / 2 - 0.6, (y0) / 2 + 0.2), color="r", fontsize=14)
    arc = np.linspace(0, theta, 30)
    ax.plot(1.5 * np.cos(arc), 1.5 * np.sin(arc), "g")
    ax.annotate("θ", (1.7, 0.4), color="g", fontsize=14)
    ax.axhline(0, color="k", lw=0.8)
    ax.axvline(0, color="k", lw=0.8)
    ax.set_xlim(-1, 10); ax.set_ylim(-1, 10); ax.set_aspect("equal")
    ax.set_title("ρ = x·cosθ + y·sinθ"); ax.legend(loc="upper right")
    return fig


def fig_sinusoids():
    """Aynı doğru üzerindeki noktaların sinüs eğrileri tek noktada kesişir."""
    rho0, theta0 = 40.0, np.deg2rad(60)
    a, b = np.cos(theta0), np.sin(theta0)
    ts = np.array([-40, -15, 10, 35])
    pts = np.stack([a * rho0 - ts * b, b * rho0 + ts * a], axis=1)
    thetas = np.linspace(0, np.pi, 400)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))
    colors = plt.cm.tab10(np.arange(len(pts)))
    tt = np.linspace(-60, 60, 2)
    ax1.plot(a * rho0 - tt * b, b * rho0 + tt * a, "k--", lw=1, alpha=0.5)
    for (x, y), c in zip(pts, colors):
        ax1.plot(x, y, "o", color=c, ms=9)
        ax2.plot(np.rad2deg(thetas), x * np.cos(thetas) + y * np.sin(thetas), color=c, lw=2)
    ax1.set_title("Görüntü uzayı: aynı doğru üzerindeki noktalar")
    ax1.set_xlabel("x"); ax1.set_ylabel("y"); ax1.set_aspect("equal"); ax1.grid(alpha=0.3)
    ax2.plot(np.rad2deg(theta0), rho0, "ko", ms=12, mfc="none", mew=2)
    ax2.annotate(f"kesişim: θ={np.rad2deg(theta0):.0f}°, ρ={rho0:.0f}",
                 (np.rad2deg(theta0) + 5, rho0 + 8), fontsize=11)
    ax2.set_title("Parametre uzayı: her nokta bir sinüs eğrisi")
    ax2.set_xlabel("θ (derece)"); ax2.set_ylabel("ρ"); ax2.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in [("rho_theta", fig_rho_theta), ("sinusoid", fig_sinusoids)]:
        path = os.path.join(OUT, name + ".png")
        fn().savefig(path, dpi=150, bbox_inches="tight")
        print("->", path)


if __name__ == "__main__":
    main()

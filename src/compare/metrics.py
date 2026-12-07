"""Doğruluk metrikleri: tespitleri gerçek değerlerle (ground truth) eşleştirme."""
import numpy as np


def line_distance(l1, l2, rho_scale=1.0, theta_scale=np.pi / 180):
    """(rho, theta) çiftleri arası normalize uzaklık; theta~0 / pi sarmalını dikkate alır."""
    r1, t1 = l1
    r2, t2 = l2
    d_direct = abs(r1 - r2) / rho_scale + abs(t1 - t2) / theta_scale
    d_wrap = abs(r1 + r2) / rho_scale + abs(abs(t1 - t2) - np.pi) / theta_scale
    return min(d_direct, d_wrap)


def circle_distance(c1, c2):
    (x1, y1, r1), (x2, y2, r2) = c1, c2
    return np.hypot(x1 - x2, y1 - y2) + abs(r1 - r2)


def match(preds, gts, dist_fn, tol):
    """Açgözlü eşleştirme. Dönüş: dict(precision, recall, f1, mean_error)"""
    used, errors, tp = set(), [], 0
    for g in gts:
        best, best_d = None, tol
        for i, p in enumerate(preds):
            if i in used:
                continue
            d = dist_fn(p, g)
            if d <= best_d:
                best, best_d = i, d
        if best is not None:
            used.add(best)
            tp += 1
            errors.append(best_d)
    precision = tp / len(preds) if preds else 0.0
    recall = tp / len(gts) if gts else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return dict(precision=precision, recall=recall, f1=f1,
                mean_error=float(np.mean(errors)) if errors else float("nan"))

"""OpenCV ve kendi uygulamanın hız + doğruluk kıyası."""
import time
import numpy as np


def time_it(fn, *args, repeats=5, **kwargs):
    """fn'i repeats kez çalıştırır. Dönüş: (son_sonuç, ortalama_sn, std_sn)"""
    times, result = [], None
    for _ in range(repeats):
        t0 = time.perf_counter()
        result = fn(*args, **kwargs)
        times.append(time.perf_counter() - t0)
    return result, float(np.mean(times)), float(np.std(times))


def compare_methods(methods: dict, *args, repeats=5, **kwargs):
    """methods: {"OpenCV": fn1, "Custom": fn2}. Hata verenleri atlar."""
    rows = []
    for name, fn in methods.items():
        try:
            res, mean_t, std_t = time_it(fn, *args, repeats=repeats, **kwargs)
            rows.append(dict(method=name, n=len(res), mean_ms=mean_t * 1e3,
                             std_ms=std_t * 1e3, result=res))
        except NotImplementedError as e:
            rows.append(dict(method=name, n=None, mean_ms=None, std_ms=None,
                             result=None, error=str(e)))
    return rows


def print_table(rows):
    print(f"{'Yöntem':<20}{'Tespit':>8}{'Süre (ms)':>14}")
    for r in rows:
        if r.get("error"):
            print(f"{r['method']:<20}{'-':>8}{'(yazılmadı)':>14}")
        else:
            print(f"{r['method']:<20}{r['n']:>8}{r['mean_ms']:>10.2f} ± {r['std_ms']:.1f}")

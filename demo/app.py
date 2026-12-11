import glob
import os
import time
import cv2
import numpy as np
import pandas as pd
import streamlit as st

from src.common.preprocess import load_image, to_gray, edge_map
from src.common.draw import draw_polar_lines, draw_segments, draw_circles
from src.common.hough_viz import plot_accumulator
import matplotlib.pyplot as plt
from src.custom_impl.hough_lines import (
    hough_lines,
    build_accumulator,
    build_accumulator_loop,
)
from src.custom_impl.hough_lines_p import hough_lines_p
from src.custom_impl.hough_circles import hough_circles_gradient
from src.opencv_impl.lines import opencv_hough_lines, opencv_hough_lines_p
from src.opencv_impl.circles import opencv_hough_circles
from src.compare.benchmark import run_speed_benchmark, run_synthetic_accuracy
import src.applications.lane_detection as lane_mod

st.set_page_config(
    page_title="Hough Transform — Canlı Laboratuvar",
    layout="wide",
    initial_sidebar_state="expanded",
)


def run_lane_detection(
    img,
    use_custom=True,
    top_ratio=0.35,
    min_abs_slope=0.20,
    use_color_filter=True,
    merge_lines=True,
    hough_kwargs=None,
):
    hough_kwargs = hough_kwargs or {}
    preferred_names = [
        "detect_lanes",
        "detect_lane_lines",
        "lane_detection",
        "run_lane_detection",
    ]
    for name in preferred_names:
        if hasattr(lane_mod, name) and callable(getattr(lane_mod, name)):
            fn = getattr(lane_mod, name)
            try:
                out = fn(
                    img,
                    use_custom=use_custom,
                    top_ratio=top_ratio,
                    min_abs_slope=min_abs_slope,
                    use_color_filter=use_color_filter,
                    merge_lines=merge_lines,
                    hough_kwargs=hough_kwargs,
                )
            except TypeError:
                try:
                    out = fn(
                        img,
                        use_custom=use_custom,
                        top_ratio=top_ratio,
                        min_abs_slope=min_abs_slope,
                        hough_kwargs=hough_kwargs,
                    )
                except TypeError:
                    out = fn(img, use_custom=use_custom)
            if isinstance(out, tuple) and len(out) == 2:
                return out
            return out, []

    callables = [
        getattr(lane_mod, n)
        for n in dir(lane_mod)
        if not n.startswith("_") and callable(getattr(lane_mod, n))
    ]
    if callables:
        try:
            out = callables[0](img, use_custom=use_custom)
            if isinstance(out, tuple) and len(out) == 2:
                return out
            return out, []
        except Exception:
            pass

    edges = edge_map(img, low=50, high=150)
    thr = int(hough_kwargs.get("threshold", 25))
    min_len = int(hough_kwargs.get("min_line_length", 20))
    max_gap = int(hough_kwargs.get("max_line_gap", 30))
    segs = (
        hough_lines_p(edges, threshold=thr, min_line_length=min_len, max_line_gap=max_gap)
        if use_custom
        else opencv_hough_lines_p(edges, threshold=thr, min_line_length=min_len, max_line_gap=max_gap)
    )
    return draw_segments(img, segs), segs


def _seg_slope_and_x(seg):
    x1, y1, x2, y2 = seg
    dx = float(x2 - x1)
    dy = float(y2 - y1)
    slope = dy / dx if abs(dx) > 1e-4 else (1e4 if dy >= 0 else -1e4)
    x_mid = 0.5 * (x1 + x2)
    return slope, x_mid


def smooth_segments(prev_segs, curr_segs, alpha=0.35, max_match_dist=70.0):
    """Önceki karedeki en yakın konumdaki segmentle eşleştirerek yumuşatır."""
    if not curr_segs:
        return []
    if not prev_segs or alpha >= 0.99:
        return curr_segs

    used_prev = set()
    smoothed = []

    for c_seg in curr_segs:
        c_slope, c_x = _seg_slope_and_x(c_seg)
        best_idx = None
        best_dist = max_match_dist

        for idx, p_seg in enumerate(prev_segs):
            if idx in used_prev:
                continue
            p_slope, p_x = _seg_slope_and_x(p_seg)
            if (c_slope * p_slope) < -0.05 and abs(c_slope) < 50 and abs(p_slope) < 50:
                continue
            dist = abs(c_x - p_x)
            if dist < best_dist:
                best_dist = dist
                best_idx = idx

        if best_idx is not None:
            used_prev.add(best_idx)
            p = np.array(prev_segs[best_idx], dtype=np.float64)
            c = np.array(c_seg, dtype=np.float64)
            s = alpha * c + (1.0 - alpha) * p
            smoothed.append(tuple(int(round(v)) for v in s))
        else:
            smoothed.append(c_seg)

    return smoothed


def resize_keep_aspect(img: np.ndarray, max_dim: int) -> np.ndarray:
    h, w = img.shape[:2]
    if max(h, w) <= max_dim:
        return img
    scale = max_dim / float(max(h, w))
    return cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)


def explain_params(rows):
    """Kontrollerin altına kısa açıklama listesi yazar. rows: [(ad, açıklama), ...]"""
    st.caption("  \n".join(f"**{name}:** {desc}" for name, desc in rows))


def list_dataset_images():
    real = sorted(glob.glob("data/real/*.*"))
    synth = sorted(glob.glob("data/synthetic/*.*"))
    valid_ext = (".jpg", ".jpeg", ".png", ".bmp")
    return [p for p in (real + synth) if p.lower().endswith(valid_ext)]


def list_dataset_videos():
    vids = sorted(glob.glob("data/videos/*.*"))
    valid_ext = (".mp4", ".avi", ".mov", ".mkv")
    return [p for p in vids if p.lower().endswith(valid_ext)]


st.title("Hough Transform — Etkileşimli Bilgisayarlı Görme Arayüzü")
st.caption("Sıfırdan NumPy/Python Uygulamaları vs. OpenCV Karşılaştırmalı Canlı Analiz Paneli")

tab_live, tab_video, tab_bench, tab_gallery, tab_guide = st.tabs(
    [
        "Canlı Görsel & Parametre",
        "Video Şerit Tespiti",
        "Hız & Vektörizasyon Benchmark",
        "Kayıtlı Sonuçlar",
        "Algoritma Seçim Rehberi",
    ]
)

# ==============================================================================
# SEKME 1: CANLI GÖRSEL ALGILAMA
# ==============================================================================
with tab_live:
    with st.sidebar:
        st.header("1. Görüntü Seçimi")
        source_type = st.radio("Kaynak", ["Proje Veri Seti", "Bilgisayardan Yükle"], horizontal=True)

        img_bgr = None
        selected_name = "goruntu"

        if source_type == "Proje Veri Seti":
            files = list_dataset_images()
            if not files:
                st.error("data/real veya data/synthetic altında görsel bulunamadı.")
                st.stop()
            selected_path = st.selectbox("Dosya seçin", files)
            selected_name = os.path.basename(selected_path)
            img_bgr = load_image(selected_path)
        else:
            uploaded = st.file_uploader("Görsel yükleyin", type=["jpg", "jpeg", "png", "bmp"])
            if uploaded is not None:
                selected_name = uploaded.name
                file_bytes = np.asarray(bytearray(uploaded.read()), dtype=np.uint8)
                img_bgr = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)

        if img_bgr is None:
            st.info("Devam etmek için bir görsel seçin veya yükleyin.")
            st.stop()

        orig_h, orig_w = img_bgr.shape[:2]
        st.caption(f"Orijinal Boyut: **{orig_w} × {orig_h}**")

        max_dim = st.select_slider(
            "İşlem Çözünürlüğü (Hız/Donma Kontrolü)",
            options=[480, 640, 800, 1024, 1400, 2000],
            value=800,
            help="Yüksek çözünürlüklü fotoğraflarda canlı etkileşimi akıcı tutar.",
        )
        explain_params([
            ("İşlem Çözünürlüğü", "Görüntünün uzun kenarı bu piksele küçültülür. Küçük değer hızlıdır; büyük değer daha ayrıntılı ama yavaştır (özellikle bizim kodda)."),
        ])
        work_img = resize_keep_aspect(img_bgr, max_dim)

        st.divider()
        st.header("2. Görev ve Mod")
        task = st.selectbox(
            "Algoritma Görevi",
            [
                "Standart Doğru (HoughLines)",
                "Olasılıklı Doğru (HoughLinesP)",
                "Daire Tespiti (HoughCircles)",
                "Yol Şeridi Tespiti (Lane Detection)",
            ],
        )
        run_mode = st.radio(
            "Karşılaştırma Modu",
            ["Yan Yana (Custom vs OpenCV)", "Sadece Custom (Bizim Kod)", "Sadece OpenCV"],
        )
        explain_params([
            ("Algoritma Görevi", "Ne aranacağı: sonsuz doğrular, doğru parçaları, daireler veya yol şeritleri."),
            ("Karşılaştırma Modu", "Custom = sıfırdan yazdığımız kod, OpenCV = hazır kütüphane. Yan yana modda ikisi aynı girdiyle çalışır."),
        ])

    col_ctrl1, col_ctrl2, col_ctrl3, col_ctrl4 = st.columns(4)

    # Akümülatör ısı haritası için (yalnızca Standart Doğru görevinde dolar)
    hough_acc = None
    acc_lines_c, acc_lines_o = None, None

    if task == "Standart Doğru (HoughLines)":
        with col_ctrl1:
            canny_low = st.slider("Canny Low", 10, 250, 50)
        with col_ctrl2:
            canny_high = st.slider("Canny High", 20, 300, 150)
        with col_ctrl3:
            threshold = st.slider("Oy Eşiği (Threshold)", 30, 1000, 250, step=10)
        with col_ctrl4:
            max_draw = st.slider("Maks. Çizilecek Doğru", 10, 500, 150, step=10)
        explain_params([
            ("Canny Low / High", "Kenar bulmanın iki eşiği. Gradyanı High'dan büyük pikseller kesin kenar; Low ile High arasındakiler güçlü bir kenara bağlıysa kenar sayılır. Düşük değerler daha çok kenar (ve gürültü) verir."),
            ("Oy Eşiği", "Bir (ρ, θ) hücresinin doğru sayılması için gereken en az oy, yani o doğru üzerindeki en az kenar pikseli sayısı. Artırınca yalnızca uzun ve güçlü doğrular kalır."),
            ("Maks. Çizilecek Doğru", "Yalnızca görüntüye kaç doğru çizileceği; tespiti etkilemez, en çok oy alanlar önce çizilir."),
        ])

        edges = edge_map(work_img, low=canny_low, high=max(canny_low + 1, canny_high))

        res_custom, res_ocv = None, None
        t_custom, t_ocv = 0.0, 0.0
        n_custom, n_ocv = 0, 0

        if run_mode in ("Yan Yana (Custom vs OpenCV)", "Sadece Custom (Bizim Kod)"):
            t0 = time.perf_counter()
            lines_c, acc_c, rhos_c, thetas_c = hough_lines(edges, threshold=threshold, return_accumulator=True)
            t_custom = (time.perf_counter() - t0) * 1000
            n_custom = len(lines_c)
            res_custom = draw_polar_lines(work_img, lines_c[:max_draw])
            hough_acc = (acc_c, rhos_c, thetas_c)
            acc_lines_c = lines_c[:max_draw]

        if run_mode in ("Yan Yana (Custom vs OpenCV)", "Sadece OpenCV"):
            t0 = time.perf_counter()
            lines_o = opencv_hough_lines(edges, threshold=threshold)
            t_ocv = (time.perf_counter() - t0) * 1000
            n_ocv = len(lines_o)
            res_ocv = draw_polar_lines(work_img, lines_o[:max_draw])
            acc_lines_o = lines_o[:max_draw]

        if hough_acc is None:
            # "Sadece OpenCV" modunda OpenCV akümülatörü dışarı vermediği için
            # aynı kenar haritasından kendi akümülatörümüzü hesaplıyoruz
            hough_acc = build_accumulator(edges)

    elif task == "Olasılıklı Doğru (HoughLinesP)":
        with col_ctrl1:
            canny_low = st.slider("Canny Low", 10, 250, 50)
        with col_ctrl2:
            canny_high = st.slider("Canny High", 20, 300, 150)
        with col_ctrl3:
            threshold = st.slider("Oy Eşiği (Threshold)", 10, 500, 50, step=5)
        with col_ctrl4:
            min_len = st.slider("Min Çizgi Uzunluğu", 10, 300, 40)
            max_gap = st.slider("Maks Boşluk (Max Gap)", 1, 100, 15)
        explain_params([
            ("Canny Low / High", "Kenar bulmanın iki eşiği. Gradyanı High'dan büyük pikseller kesin kenar; Low ile High arasındakiler güçlü bir kenara bağlıysa kenar sayılır. Düşük değerler daha çok kenar (ve gürültü) verir."),
            ("Oy Eşiği", "Bir doğru parçası aranmaya başlamadan önce o doğrultunun toplaması gereken en az oy."),
            ("Min Çizgi Uzunluğu", "Bu pikselden kısa parçalar atılır. Kısa kırıntıları ve dokuyu eler."),
            ("Maks Boşluk", "Aynı doğru üzerindeki iki parça arasındaki boşluk bundan küçükse tek parça olarak birleştirilir. Kesik çizgiler (ör. şeritler) için artırılır."),
        ])

        edges = edge_map(work_img, low=canny_low, high=max(canny_low + 1, canny_high))

        res_custom, res_ocv = None, None
        t_custom, t_ocv = 0.0, 0.0
        n_custom, n_ocv = 0, 0

        if run_mode in ("Yan Yana (Custom vs OpenCV)", "Sadece Custom (Bizim Kod)"):
            t0 = time.perf_counter()
            segs_c = hough_lines_p(edges, threshold=threshold, min_line_length=min_len, max_line_gap=max_gap)
            t_custom = (time.perf_counter() - t0) * 1000
            n_custom = len(segs_c)
            res_custom = draw_segments(work_img, segs_c)

        if run_mode in ("Yan Yana (Custom vs OpenCV)", "Sadece OpenCV"):
            t0 = time.perf_counter()
            segs_o = opencv_hough_lines_p(edges, threshold=threshold, min_line_length=min_len, max_line_gap=max_gap)
            t_ocv = (time.perf_counter() - t0) * 1000
            n_ocv = len(segs_o)
            res_ocv = draw_segments(work_img, segs_o)

    elif task == "Daire Tespiti (HoughCircles)":
        with col_ctrl1:
            param1 = st.slider("Canny Üst Eşik (param1)", 30, 300, 150)
        with col_ctrl2:
            param2 = st.slider("Merkez Oy Eşiği (param2)", 15, 250, 65, step=5)
        with col_ctrl3:
            min_dist = st.slider("Min Merkez Mesafesi", 10, 200, 45)
        with col_ctrl4:
            r_range = st.slider("Yarıçap Aralığı (px)", 5, 250, (15, 130))
        explain_params([
            ("param1", "İçeride kullanılan Canny'nin üst eşiği (alt eşik bunun yarısı). Yükseltince yalnızca keskin kenarlar oy verir."),
            ("param2", "Bir noktanın daire merkezi sayılması için gereken oy. En etkili ayar: düşükse sahte daireler çoğalır, yüksekse bazı daireler kaçar."),
            ("Min Merkez Mesafesi", "İki daire merkezi arasındaki en küçük uzaklık. Küçükse aynı daire birkaç kez bulunur, büyükse yan yana daireler kaybolur."),
            ("Yarıçap Aralığı", "Aranacak en küçük ve en büyük yarıçap (piksel). Nesnenin boyutuna göre daraltmak hem hızı hem doğruluğu artırır."),
        ])

        gray = to_gray(work_img)
        edges = cv2.Canny(gray, max(1, param1 // 2), param1)

        res_custom, res_ocv = None, None
        t_custom, t_ocv = 0.0, 0.0
        n_custom, n_ocv = 0, 0

        if run_mode in ("Yan Yana (Custom vs OpenCV)", "Sadece Custom (Bizim Kod)"):
            t0 = time.perf_counter()
            # opencv_hough_circles girdiyi 5x5 Gaussian ile yumuşatıyor; adil kıyas için aynısı
            cs_c = hough_circles_gradient(
                cv2.GaussianBlur(gray, (5, 5), 0),
                dp=1.2,
                min_dist=min_dist,
                param1=param1,
                param2=param2,
                min_radius=r_range[0],
                max_radius=r_range[1],
            )
            t_custom = (time.perf_counter() - t0) * 1000
            n_custom = len(cs_c)
            res_custom = draw_circles(work_img, cs_c)

        if run_mode in ("Yan Yana (Custom vs OpenCV)", "Sadece OpenCV"):
            t0 = time.perf_counter()
            cs_o = opencv_hough_circles(
                work_img,
                dp=1.2,
                min_dist=min_dist,
                param1=param1,
                param2=param2,
                min_radius=r_range[0],
                max_radius=r_range[1],
            )
            t_ocv = (time.perf_counter() - t0) * 1000
            n_ocv = len(cs_o)
            res_ocv = draw_circles(work_img, cs_o)

    else:
        with col_ctrl1:
            top_ratio = st.slider("ROI Üst Oran (top_ratio)", 0.25, 0.85, 0.35, step=0.02)
            use_color = st.checkbox("Beyaz/Sarı Şerit Renk Maskesi", value=True)
        with col_ctrl2:
            min_slope = st.slider("Min Eğim (|m|)", 0.05, 1.50, 0.20, step=0.05)
            merge_lines = st.checkbox("Şerit Parçalarını Birleştir", value=True)
        with col_ctrl3:
            lane_thr = st.slider("Hough Eşiği", 6, 200, 15)
        with col_ctrl4:
            lane_min_len = st.slider("Min Segment Uzunluğu", 6, 150, 12)
        explain_params([
            ("ROI Üst Oran", "İlgi bölgesinin (yamuk) üst kenarının görüntü yüksekliğine oranı. Bunun üstü (gökyüzü, ağaçlar) yok sayılır; büyütünce bölge daralır."),
            ("Renk Maskesi", "Yalnızca beyaz ve sarı piksellerin yakınındaki kenarlar kullanılır. Gölge ve asfalt çatlaklarını eler."),
            ("Min Eğim |m|", "Eğimi bundan küçük (yataya yakın) parçalar şerit sayılmaz; araç tamponu ve gölge çizgilerini eler."),
            ("Parçaları Birleştir", "Benzer eğim ve konumdaki kısa parçaları tek bir şerit çizgisinde birleştirip yukarı uzatır."),
            ("Hough Eşiği / Min Segment Uzunluğu", "HoughLinesP'nin oy eşiği ve en kısa parça uzunluğu. Silik şeritlerde düşürülür."),
        ])

        edges = edge_map(work_img, low=50, high=150)
        res_custom, res_ocv = None, None
        t_custom, t_ocv = 0.0, 0.0
        n_custom, n_ocv = 0, 0

        if run_mode in ("Yan Yana (Custom vs OpenCV)", "Sadece Custom (Bizim Kod)"):
            t0 = time.perf_counter()
            res_custom, lanes_c = run_lane_detection(
                work_img,
                use_custom=True,
                top_ratio=top_ratio,
                min_abs_slope=min_slope,
                use_color_filter=use_color,
                merge_lines=merge_lines,
                hough_kwargs={"threshold": lane_thr, "min_line_length": lane_min_len, "max_line_gap": 30},
            )
            t_custom = (time.perf_counter() - t0) * 1000
            n_custom = len(lanes_c)

        if run_mode in ("Yan Yana (Custom vs OpenCV)", "Sadece OpenCV"):
            t0 = time.perf_counter()
            res_ocv, lanes_o = run_lane_detection(
                work_img,
                use_custom=False,
                top_ratio=top_ratio,
                min_abs_slope=min_slope,
                use_color_filter=use_color,
                merge_lines=merge_lines,
                hough_kwargs={"threshold": lane_thr, "min_line_length": lane_min_len, "max_line_gap": 30},
            )
            t_ocv = (time.perf_counter() - t0) * 1000
            n_ocv = len(lanes_o)

    m_cols = st.columns(3)
    with m_cols[0]:
        st.metric("Aktif Görsel", f"{selected_name} ({work_img.shape[1]}×{work_img.shape[0]})")
    if res_custom is not None:
        with m_cols[1]:
            st.metric("Custom (Bizim Algoritma)", f"{n_custom} tespit", f"{t_custom:.1f} ms")
    if res_ocv is not None:
        with m_cols[2]:
            st.metric("OpenCV (Referans)", f"{n_ocv} tespit", f"{t_ocv:.1f} ms")

    if run_mode == "Yan Yana (Custom vs OpenCV)":
        c1, c2, c3 = st.columns(3)
        with c1:
            st.subheader("Canny Kenar Haritası")
            st.image(edges, use_container_width=True)
        with c2:
            st.subheader("Custom (NumPy/Python)")
            st.image(cv2.cvtColor(res_custom, cv2.COLOR_BGR2RGB), use_container_width=True)
        with c3:
            st.subheader("OpenCV (C++)")
            st.image(cv2.cvtColor(res_ocv, cv2.COLOR_BGR2RGB), use_container_width=True)
    elif run_mode == "Sadece Custom (Bizim Kod)":
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Canny Kenar Haritası")
            st.image(edges, use_container_width=True)
        with c2:
            st.subheader("Custom (NumPy/Python)")
            st.image(cv2.cvtColor(res_custom, cv2.COLOR_BGR2RGB), use_container_width=True)
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Canny Kenar Haritası")
            st.image(edges, use_container_width=True)
        with c2:
            st.subheader("OpenCV (C++)")
            st.image(cv2.cvtColor(res_ocv, cv2.COLOR_BGR2RGB), use_container_width=True)

    if hough_acc is not None:
        st.divider()
        st.subheader("Hough Uzayı — Akümülatör Isı Haritası")
        st.caption(
            "Her kenar pikseli (ρ, θ) uzayında bir **sinüs eğrisi** çizer: o noktadan geçebilecek "
            "tüm doğrulara birer oy. Eğrilerin kesiştiği **parlak noktalar** görüntüdeki doğrulardır. "
            "Yeşil daire: bizim `find_peaks` ile bulduğumuz tepeler · Mavi çarpı: OpenCV'nin bulduğu doğrular. "
            "İşaretlerin üst üste binmesi iki uygulamanın aynı doğruları bulduğunu gösterir."
        )
        log_scale = st.checkbox("Logaritmik ölçek (zayıf eğrileri de göster)", value=True)
        explain_params([
            ("Logaritmik ölçek", "Renkler log(1 + oy) ile çizilir; tek pikselin zayıf sinüs eğrileri de görünür. Kapatınca yalnızca güçlü tepeler parlar."),
        ])
        acc_v, rhos_v, thetas_v = hough_acc
        fig_acc = plot_accumulator(acc_v, rhos_v, thetas_v,
                                   custom_lines=acc_lines_c, opencv_lines=acc_lines_o,
                                   log_scale=log_scale)
        st.pyplot(fig_acc, use_container_width=True)
        plt.close(fig_acc)
        st.caption(
            f"Akümülatör boyutu: {acc_v.shape[0]} ρ × {acc_v.shape[1]} θ hücre · "
            f"En yüksek oy: {int(acc_v.max())} · Oy eşiği: {threshold}"
        )


# ==============================================================================
# SEKME 2: VIDEO ŞERİT TESPİTİ
# ==============================================================================
with tab_video:
    st.subheader("Dashcam / Yol Videolarında Şerit Tespiti (Custom vs. OpenCV)")
    videos = list_dataset_videos()
    if not videos:
        st.warning("data/videos/ altında video dosyası bulunamadı.")
    else:
        v_col1, v_col2, v_col3, v_col4 = st.columns(4)
        with v_col1:
            selected_vid = st.selectbox("Video Seçin", videos)
        with v_col2:
            vid_max_dim = st.select_slider("Video İşlem Genişliği", options=[480, 640, 800, 960], value=640)
        with v_col3:
            frame_step = st.slider("Kare Adımı (Frame Step)", 1, 15, 3, help="Her N. kareyi işler; sunumda akıcılık sağlar.")
        with v_col4:
            max_frames = st.slider("Maks. İşlenecek Kare", 10, 120, 40, step=10)

        s_col1, s_col2, s_col3 = st.columns(3)
        with s_col1:
            v_top_ratio = st.slider("Video ROI Üst Oran", 0.30, 0.80, 0.50, step=0.05)
        with s_col2:
            v_min_slope = st.slider("Video Min Eğim (|m|)", 0.10, 1.20, 0.30, step=0.05)
        with s_col3:
            smooth_alpha = st.slider("Yumuşatma Katsayısı (Alpha)", 0.0, 1.0, 0.35, step=0.05)

        explain_params([
            ("Video İşlem Genişliği", "Her kare bu genişliğe küçültülür; küçük değer daha hızlı işler."),
            ("Kare Adımı", "Her N. kare işlenir. 3 ise karelerin üçte biri işlenir; sunumda akıcılık için artırılır."),
            ("Maks. İşlenecek Kare", "En fazla kaç kare işleneceği; uzun videolarda süreyi sınırlar."),
            ("Video ROI Üst Oran / Min Eğim", "Görsel sekmesindeki ROI ve eğim ayarlarıyla aynı, video için ayrı tutulur."),
            ("Yumuşatma (Alpha)", "Şerit konumunun önceki karelere ne kadar bağlı kalacağı. 0 = her kare bağımsız (titrek), 1'e yaklaştıkça daha kararlı ama geç tepki verir."),
        ])

        if st.button("Videoyu İşle ve Karşılaştır", type="primary"):
            cap = cv2.VideoCapture(selected_vid)
            if not cap.isOpened():
                st.error(f"Video açılamadı: {selected_vid}")
            else:
                total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                fps_orig = cap.get(cv2.CAP_PROP_FPS) or 30.0
                st.caption(
                    f"Dosya: **{os.path.basename(selected_vid)}** | "
                    f"Toplam Kare: **{total_f}** | Orijinal FPS: **{fps_orig:.1f}**"
                )

                prev_c, prev_o = [], []
                times_c, times_o = [], []
                processed_rows = []

                prog = st.progress(0)
                slot_c = st.empty()
                col_vc, col_vo = st.columns(2)
                ph_c = col_vc.empty()
                ph_o = col_vo.empty()

                idx = 0
                taken = 0
                while taken < max_frames:
                    ret, frame = cap.read()
                    if not ret:
                        break
                    if idx % frame_step == 0:
                        w_frame = resize_keep_aspect(frame, vid_max_dim)

                        t0 = time.perf_counter()
                        _, segs_c = run_lane_detection(
                            w_frame,
                            use_custom=True,
                            top_ratio=v_top_ratio,
                            min_abs_slope=v_min_slope,
                            use_color_filter=True,
                            merge_lines=True,
                            hough_kwargs={"threshold": 20, "min_line_length": 16, "max_line_gap": 30},
                        )
                        dt_c = (time.perf_counter() - t0) * 1000
                        smooth_c = smooth_segments(prev_c, segs_c, alpha=smooth_alpha)
                        prev_c = smooth_c
                        vis_c = draw_segments(w_frame, smooth_c)

                        t0 = time.perf_counter()
                        _, segs_o = run_lane_detection(
                            w_frame,
                            use_custom=False,
                            top_ratio=v_top_ratio,
                            min_abs_slope=v_min_slope,
                            use_color_filter=True,
                            merge_lines=True,
                            hough_kwargs={"threshold": 20, "min_line_length": 16, "max_line_gap": 30},
                        )
                        dt_o = (time.perf_counter() - t0) * 1000
                        smooth_o = smooth_segments(prev_o, segs_o, alpha=smooth_alpha)
                        prev_o = smooth_o
                        vis_o = draw_segments(w_frame, smooth_o)

                        times_c.append(dt_c)
                        times_o.append(dt_o)
                        taken += 1
                        prog.progress(min(1.0, taken / float(max_frames)))
                        slot_c.info(f"İşlenen Kare: **{taken}/{max_frames}** (Video Kare #{idx})")

                        ph_c.image(
                            cv2.cvtColor(vis_c, cv2.COLOR_BGR2RGB),
                            caption=f"Custom ({dt_c:.1f} ms | {len(smooth_c)} çizgi)",
                            use_container_width=True,
                        )
                        ph_o.image(
                            cv2.cvtColor(vis_o, cv2.COLOR_BGR2RGB),
                            caption=f"OpenCV ({dt_o:.1f} ms | {len(smooth_o)} çizgi)",
                            use_container_width=True,
                        )

                        processed_rows.append(
                            {
                                "Kare": idx,
                                "Custom Süre (ms)": round(dt_c, 2),
                                "OpenCV Süre (ms)": round(dt_o, 2),
                                "Custom Çizgi": len(smooth_c),
                                "OpenCV Çizgi": len(smooth_o),
                            }
                        )
                    idx += 1

                cap.release()
                if times_c and times_o:
                    m1, m2, m3 = st.columns(3)
                    m1.metric("İşlenen Kare Sayısı", f"{taken} kare")
                    m2.metric("Ort. Custom Kare Süresi", f"{np.mean(times_c):.1f} ms")
                    m3.metric("Ort. OpenCV Kare Süresi", f"{np.mean(times_o):.1f} ms")
                    st.dataframe(pd.DataFrame(processed_rows), use_container_width=True, hide_index=True)


# ==============================================================================
# SEKME 3: HIZ & VEKTÖRİZASYON BENCHMARK + SENTETİK METRİKLER
# ==============================================================================
with tab_bench:
    st.subheader("Hız Kıyaslaması & Sentetik Doğruluk Metrikleri")
    st.write(
        "Saf Python döngüsü, NumPy vektörize uygulama ve OpenCV hızlarını ölçer; "
        "ayrıca sentetik gürültü serilerinde Precision, Recall, F1 ve hata metriklerini hesaplayıp kaydeder."
    )

    bench_img_path = st.selectbox(
        "Hız Benchmark Görseli",
        ["data/synthetic/lines_noise0.png", "data/synthetic/lines_noise10.png", "data/real/bina1.jpg"],
    )
    include_loop = st.checkbox("Saf Python Döngüsünü (build_accumulator_loop) Dahil Et", value=True)
    explain_params([
        ("Hız Benchmark Görseli", "Hız ölçümünün yapılacağı görüntü. Çok kenarlı görüntülerde (bina) fark daha belirgin olur."),
        ("Saf Python Döngüsü", "Akümülatörün döngüyle yazılmış yavaş sürümünü de ölçer; NumPy sürümünün kaç kat hızlı olduğunu gösterir. Büyük görüntüde birkaç saniye sürebilir."),
    ])

    b_col1, b_col2 = st.columns(2)
    run_speed_clicked = b_col1.button("Canlı Hız Benchmark Çalıştır", type="primary")
    run_acc_clicked = b_col2.button("Sentetik Metrik & Gürültü Analizi Çalıştır")

    if run_speed_clicked:
        b_img = resize_keep_aspect(load_image(bench_img_path), 640)
        b_edges = edge_map(b_img)

        records = []
        acc_loop = None
        if include_loop:
            t0 = time.perf_counter()
            acc_loop, _, _ = build_accumulator_loop(b_edges)
            dt_loop = (time.perf_counter() - t0) * 1000
            records.append({"Yöntem": "1. Saf Python Döngü (Akümülatör)", "Süre (ms)": round(dt_loop, 2), "Tespit": "-"})

        t0 = time.perf_counter()
        acc_vec, _, _ = build_accumulator(b_edges)
        dt_vec = (time.perf_counter() - t0) * 1000
        records.append({"Yöntem": "2. NumPy Vektörize (Akümülatör)", "Süre (ms)": round(dt_vec, 2), "Tespit": "-"})

        t0 = time.perf_counter()
        l_custom = hough_lines(b_edges, threshold=100)
        dt_custom = (time.perf_counter() - t0) * 1000
        records.append({"Yöntem": "3. Custom HoughLines (Tam)", "Süre (ms)": round(dt_custom, 2), "Tespit": len(l_custom)})

        t0 = time.perf_counter()
        l_ocv = opencv_hough_lines(b_edges, threshold=100)
        dt_ocv = (time.perf_counter() - t0) * 1000
        records.append({"Yöntem": "4. OpenCV HoughLines (C++)", "Süre (ms)": round(dt_ocv, 2), "Tespit": len(l_ocv)})

        df = pd.DataFrame(records)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.bar_chart(df.set_index("Yöntem")["Süre (ms)"])

        if include_loop and acc_loop is not None:
            max_diff = int(np.abs(acc_loop - acc_vec).max())
            st.success(
                f"Döngülü ve Vektörize Akümülatör Matris Farkı: **{max_diff}** "
                f"(Birebir Özdeş) | Hızlanma: **{dt_loop / max(dt_vec, 0.01):.1f}x**"
            )

    if run_acc_clicked:
        with st.spinner("Sentetik gürültü metrikleri ve grafikler hesaplanıyor..."):
            run_speed_benchmark(img_path=bench_img_path, out_dir="results")
            df_acc = run_synthetic_accuracy(out_dir="results")

        st.success("Metrik tablosu ve grafikler `results/` klasörüne kaydedildi.")
        st.dataframe(df_acc, use_container_width=True, hide_index=True)

        g_col1, g_col2, g_col3 = st.columns(3)
        for col, fname, cap in [
            (g_col1, "results/benchmark_timing.png", "Hız Kıyaslaması"),
            (g_col2, "results/noise_curve_lines.png", "HoughLines Gürültü Eğrisi"),
            (g_col3, "results/noise_curve_circles.png", "HoughCircles Gürültü Eğrisi"),
        ]:
            if os.path.exists(fname):
                col.image(fname, caption=cap, use_container_width=True)


# ==============================================================================
# SEKME 4: KAYITLI SONUÇLAR GALERİSİ
# ==============================================================================
with tab_gallery:
    st.subheader("results/ Klasöründeki Kayıtlı Deney Çıktıları")
    saved_imgs = sorted(glob.glob("results/*.png") + glob.glob("results/*.jpg"))
    if not saved_imgs:
        st.info("results/ klasöründe henüz kayıtlı görsel yok.")
    else:
        cols = st.columns(3)
        for idx, path in enumerate(saved_imgs):
            with cols[idx % 3]:
                st.image(path, caption=os.path.basename(path), use_container_width=True)


# ==============================================================================
# SEKME 5: ALGORİTMA SEÇİM REHBERİ
# ==============================================================================
with tab_guide:
    st.subheader("Hangi Görevde Hangi Algoritmayı ve Parametreyi Seçmeli?")
    st.markdown(
        """
        * **Standart Doğru (`HoughLines`):** Sahnedeki tüm kenar piksellerini $(\\rho, \\theta)$ uzayında oylar. Bina cepheleri veya uzun yapısal doğruların genel yönelimini görmek için uygundur; yoğun kenarlarda **Oy Eşiği (`Threshold`)** yükseltilmelidir.
        * **Olasılıklı Doğru (`HoughLinesP`):** Rastgele nokta örneklemesiyle çalışır ve **başlangıç-bitiş noktaları belli doğru parçaları** üretir. Parçalı/kesikli kenarlarda veya çizgi uzunluğu/boşluk filtresi (`min_line_length`, `max_line_gap`) gerektiren senaryolarda tercih edilir.
        * **Daire Tespiti (`HoughCircles`):** Merkez oylaması ve yarıçap aramasına dayanır. Dairesel nesnelerde (`param2`, `min_dist` ve yarıçap aralığı ayarlandığında) çalışır; eğik açıdaki elipslerde veya üst üste kapanmalarda sahte/çakışan çemberler görülebilir.
        * **Yol Şeridi Tespiti (`Lane Detection`):** Renk maskesi + ROI + eğim filtresi + parça birleştirme kullanır. Kamera açısına, ışık/gölgeye ve araç/nesne kenarlarına duyarlıdır; videoda **Yumuşatma Katsayısı (`Alpha`)** ile kareler arası geçişler dengelenebilir.
        * **Custom vs. OpenCV ve Çözünürlük:** Custom uygulamalar algoritmanın çalışma mantığını ve vektörizasyon kazancını göstermek içindir; OpenCV C++ daha hızlıdır. Canlı denemelerde akıcılık için işlem çözünürlüğünü `640–1024` bandında tutabilirsin.
        """
    )
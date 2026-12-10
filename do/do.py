#!/usr/bin/env python3
"""Đo trên máy GitHub bằng dữ liệu giả lập: chép lời tiếng Việt, phụ đề có dấu, nhìn ảnh tại chỗ, thời gian dựng."""
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
T = "/tmp/do"
os.makedirs(T, exist_ok=True)
KQ = {}

VIET = ("Hôm nay cả nhà mình đi công viên chơi. Trời nắng đẹp lắm, con gái thích ơi là thích. "
        "À, mình có mang theo cơm nắm với trà lạnh. Ừm, lát nữa ăn trưa xong thì đi xem hoa anh đào. "
        "Bố ơi, chụp cho con một tấm ảnh ở đây đi. Được rồi, đứng yên nhé, một hai ba. "
        "Cuối tuần sau mình sẽ về thăm ông bà ở quê. Tiền vé tàu hết khoảng hai mươi nghìn yên.")
NHAT = "今日は家族で公園に行きました。天気がとても良くて、桜がきれいでした。お昼はお弁当を食べました。"


def chay(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        raise RuntimeError(f"{cmd[0]} lỗi: {r.stderr[-400:]}")
    return r


def dai(p):
    return float(chay(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).stdout)


def buoc(ten):
    def boc(f):
        t = time.time()
        try:
            f()
        except Exception as e:      # một bước hỏng không làm mất số của bước khác
            KQ[ten + "_loi"] = str(e)[:300]
        KQ[ten + "_giay"] = round(time.time() - t, 1)
        print(f"[{ten}] xong sau {KQ[ten + '_giay']}s", flush=True)
    return boc


@buoc("may")
def _():
    KQ["nhan_cpu"] = os.cpu_count()
    KQ["ram_gb"] = round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9, 1)
    KQ["o_trong_gb"] = round(shutil.disk_usage("/tmp").free / 1e9, 1)
    KQ["ffmpeg"] = chay(["ffmpeg", "-version"]).stdout.split("\n")[0][:60]
    loc = chay(["ffmpeg", "-hide_banner", "-filters"]).stdout
    KQ["bo_loc"] = {b: f" {b} " in loc for b in ["subtitles", "ass", "drawtext", "vidstabdetect", "sidechaincompress"]}
    KQ["font_noto"] = len(chay(["fc-list", ":family=Noto Sans"]).stdout.strip().split("\n"))


@buoc("giong_doc")
def _():
    async def doc(chu, giong, ra):
        import edge_tts
        await edge_tts.Communicate(chu, giong).save(ra)
    try:
        asyncio.run(doc(VIET, "vi-VN-HoaiMyNeural", f"{T}/viet.mp3"))
        asyncio.run(doc(NHAT, "ja-JP-NanamiNeural", f"{T}/nhat.mp3"))
        KQ["giong"] = "edge-tts"
    except Exception as e:
        KQ["giong"] = f"espeak-ng (edge-tts lỗi: {str(e)[:80]})"
        chay(["espeak-ng", "-v", "vi", "-s", "140", "-w", f"{T}/viet.wav", VIET])
        chay(["espeak-ng", "-v", "ja", "-s", "140", "-w", f"{T}/nhat.wav", NHAT])
        for n in ("viet", "nhat"):
            chay(["ffmpeg", "-v", "error", "-y", "-i", f"{T}/{n}.wav", f"{T}/{n}.mp3"])
    KQ["viet_dai"] = round(dai(f"{T}/viet.mp3"), 1)
    # 5 phút tiếng Việt, có tiếng ồn nền nhẹ như quay ngoài trời
    chay(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", f"{T}/viet.mp3", "-f", "lavfi", "-i",
          "anoisesrc=c=pink:a=0.02", "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first:normalize=0",
          "-t", "300", "-ar", "16000", "-ac", "1", f"{T}/5phut.wav"])


def nap_tieng(p):
    """Đọc tiếng thành mảng 16 kHz bằng ffmpeg (tránh lỗi lệch phiên bản PyAV của faster-whisper)."""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32)


def chu_thuong(s):
    return re.sub(r"[^\w\s]", " ", s.lower()).split()


def sai_tu(goc, ra):
    a, b = chu_thuong(goc), chu_thuong(ra)
    d = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        truoc, d[0] = d[0], i
        for j in range(1, len(b) + 1):
            truoc, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, truoc + (a[i - 1] != b[j - 1]))
    return round(d[-1] / max(len(a), 1), 3)


@buoc("chep_loi")
def _():
    from faster_whisper import WhisperModel
    KQ["chep_loi"] = {}
    for co in ["base", "small"]:
        t = time.time()
        m = WhisperModel(co, device="cpu", compute_type="int8", cpu_threads=os.cpu_count())
        tai = time.time() - t
        t = time.time()
        doan, tt = m.transcribe(nap_tieng(f"{T}/5phut.wav"), language="vi", word_timestamps=True, vad_filter=True)
        doan = list(doan)
        chep = time.time() - t
        ngan, _ = m.transcribe(nap_tieng(f"{T}/viet.mp3"), language="vi")
        loi = " ".join(x.text for x in ngan)
        _, tt_nhat = m.transcribe(nap_tieng(f"{T}/nhat.mp3"))
        _, tt_viet = m.transcribe(nap_tieng(f"{T}/viet.mp3"))
        KQ["chep_loi"][co] = {"tai_mo_hinh_giay": round(tai, 1), "chep_5_phut_giay": round(chep, 1),
                              "uoc_20_phut_phut": round(chep * 4 / 60, 1), "ti_le_sai_tu": sai_tu(VIET, loi),
                              "giu_tu_dem": [w for w in ("à", "ừm") if w in chu_thuong(loi)],
                              "nhan_tieng_nhat": f"{tt_nhat.language} {tt_nhat.language_probability:.2f}",
                              "nhan_tieng_viet": f"{tt_viet.language} {tt_viet.language_probability:.2f}"}
        if co == "small":
            with open(f"{T}/phu_de.ass", "w") as f:
                f.write("[Script Info]\nPlayResX: 1920\nPlayResY: 1080\n\n[V4+ Styles]\n"
                        "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginV\n"
                        "Style: D,Noto Sans,58,&H00FFFFFF,&H00000000,1,1,3,0,2,70\n\n[Events]\n"
                        "Format: Layer, Start, End, Style, Text\n")
                for x in doan:
                    gio = lambda s: f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"
                    f.write(f"Dialogue: 0,{gio(x.start)},{gio(x.end)},D,{x.text.strip()}\n")
        del m


@buoc("nhin_anh")
def _():
    from PIL import Image
    import numpy as np
    import nhin_anh
    KQ["nhin_anh"] = {}
    anh = [Image.fromarray(np.random.randint(0, 255, (360, 640, 3), dtype=np.uint8)) for _ in range(20)]
    for tep in ["onnx/model_quantized.onnx", "onnx/model.onnx"]:
        t = time.time()
        mo = nhin_anh.nap(tep)
        nap = time.time() - t
        nhin_anh.xep_loai(mo, anh[:1])
        t = time.time()
        nhin_anh.xep_loai(mo, anh)
        KQ["nhin_anh"][tep] = {"dung_luong_mb": round(mo["mb"]), "tai_va_nap_giay": round(nap, 1),
                               "giay_moi_anh": round((time.time() - t) / len(anh), 3)}


@buoc("dung")
def _():
    KQ["dung"] = {}
    x264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p"]
    t = time.time()
    # nguồn 5 phút 1080p30 12 Mbps, cỡ video điện thoại quay
    chay(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=30,noise=alls=4:allf=t",
          "-i", f"{T}/5phut.wav", "-t", "300", "-c:v", "libx264", "-preset", "veryfast", "-b:v", "12M", "-pix_fmt", "yuv420p", "-c:a", "aac", f"{T}/goc.mp4"])
    KQ["dung"]["tao_nguon_giay"] = round(time.time() - t, 1)
    KQ["dung"]["nguon_mb"] = round(os.path.getsize(f"{T}/goc.mp4") / 1e6)
    chay(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=330:d=60", f"{T}/nhac.mp3"])
    am = ("[0:a]asplit[g][k];[1:a]loudnorm=I=-24,aresample=48000[n];"
          "[n][k]sidechaincompress=threshold=0.02:ratio=10[d];[g][d]amix=inputs=2:duration=first:normalize=0[a]")
    viec = {
        "ngang_16_9_co_phu_de_nhac": f"[0:v]subtitles={T}/phu_de.ass[v];{am}",
        "doc_9_16_co_phu_de_nhac": f"[0:v]crop=608:1080,scale=1080:1920,subtitles={T}/phu_de.ass[v];{am}",
        "xem_thu_480p": f"[0:v]scale=854:480[v];{am}",
    }
    for ten, loc in viec.items():
        t = time.time()
        ra = f"{T}/{ten}.mp4"
        ma = x264 if ten != "xem_thu_480p" else ["-c:v", "libx264", "-preset", "veryfast", "-crf", "28"]
        chay(["ffmpeg", "-v", "error", "-y", "-i", f"{T}/goc.mp4", "-stream_loop", "-1", "-i", f"{T}/nhac.mp3",
              "-filter_complex", loc, "-map", "[v]", "-map", "[a]", "-t", "300", *ma, "-c:a", "aac", ra])
        g = time.time() - t
        KQ["dung"][ten] = {"giay_cho_5_phut": round(g, 1), "uoc_20_phut_phut": round(g * 4 / 60, 1),
                           "mb": round(os.path.getsize(ra) / 1e6)}
    # một khung hình có phụ đề để xem dấu tiếng Việt
    chay(["ffmpeg", "-v", "error", "-y", "-ss", "3", "-i", f"{T}/ngang_16_9_co_phu_de_nhac.mp4", "-frames:v", "1",
          "-vf", "scale=960:-1", f"{T}/khung_phu_de.jpg"])


print("\n=== KET QUA ===\n" + json.dumps(KQ, ensure_ascii=False, indent=1))
with open(f"{T}/ket_qua.json", "w") as f:
    json.dump(KQ, f, ensure_ascii=False, indent=1)

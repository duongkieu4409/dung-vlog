#!/usr/bin/env python3
"""Phân tích video thô thành bảng cảnh. Mọi thứ chạy trên máy xử lý, không gửi gì ra ngoài.

Mỗi video -> danh sách cảnh: {id, tu, den, loai, loi, tu_ngu, do: {sang, net, rung, dong, to, to_dinh}, dau}
"""
import json
import subprocess
import numpy as np

W, H, FPS = 160, 90, 10          # khung nhỏ để đo hình
SR = 16000                        # âm thanh để đo và chép lời
AO_GIAC = ("subscribe", "đăng ký kênh", "ghiền mì gõ", "like và share", "cảm ơn các bạn đã theo dõi",
           "hẹn gặp lại các bạn trong những video", "ご視聴ありがとうございました")


def thong_tin(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", p],
                       capture_output=True, check=True)
    d = json.loads(r.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    xoay = 0
    for sd in v.get("side_data_list", []):
        xoay = int(sd.get("rotation", xoay) or 0)
    w, h = v["width"], v["height"]
    if abs(xoay) % 180 == 90:
        w, h = h, w
    return {"dai": float(d["format"]["duration"]), "rong": w, "cao": h,
            "luc_quay": (d["format"].get("tags") or {}).get("creation_time"),
            "co_tieng": any(s["codec_type"] == "audio" for s in d["streams"])}


def do_hinh(p):
    """Đo từng khung hình (10 khung/giây): độ sáng, độ nét, độ rung, chuyển động, và ảnh dấu 16x9."""
    cmd = ["ffmpeg", "-v", "error", "-i", p, "-vf", f"fps={FPS},scale={W}:{H},format=gray", "-f", "rawvideo", "-"]
    ps = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    sang, net, dong, lech, dau = [], [], [], [], []
    truoc = truoc_f = None
    n = W * H
    while True:
        buf = ps.stdout.read(n)
        if len(buf) < n:
            break
        f = np.frombuffer(buf, np.uint8).reshape(H, W).astype(np.float32)
        sang.append(f.mean())
        lap = 4 * f[1:-1, 1:-1] - f[:-2, 1:-1] - f[2:, 1:-1] - f[1:-1, :-2] - f[1:-1, 2:]
        net.append(lap.var())
        dau.append(f.reshape(9, 10, 16, 10).mean(axis=(1, 3)))
        F = np.fft.rfft2(f - f.mean())
        if truoc is None:
            dong.append(0.0)
            lech.append((0.0, 0.0))
        else:
            dong.append(np.abs(f - truoc).mean())
            R = F * np.conj(truoc_f)
            c = np.fft.irfft2(R / (np.abs(R) + 1e-6), s=(H, W))   # tương quan pha -> độ lệch cả khung
            y, x = np.unravel_index(np.argmax(c), c.shape)
            if c[y, x] < 0.08 and lech:           # hai khung không khớp nhau (đổi cảnh, quá tối): coi như không lệch thêm
                lech.append(lech[-1])
            else:
                lech.append((x - W if x > W // 2 else x, y - H if y > H // 2 else y))
        truoc, truoc_f = f, F
    ps.wait()
    lech = np.array(lech, np.float32).reshape(-1, 2)
    # rung = độ lệch đổi hướng đột ngột giữa các khung (lia máy đều tay thì nhỏ, run tay thì lớn)
    rung = np.zeros(len(lech), np.float32)
    if len(lech) > 1:
        rung[1:] = np.hypot(*(lech[1:] - lech[:-1]).T)
    return {"sang": np.array(sang), "net": np.array(net), "dong": np.array(dong), "rung": rung,
            "dau": np.array(dau, np.float32).reshape(len(dau), -1)}


def doc_tieng(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                       capture_output=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768.0


def do_to(a):
    """Độ to theo từng 0,1 giây (dB)."""
    k = SR // FPS
    m = len(a) // k
    if m == 0:
        return np.full(1, -90.0)
    rms = np.sqrt((a[:m * k].reshape(m, k) ** 2).mean(axis=1) + 1e-12)
    return 20 * np.log10(rms + 1e-9)


def tieng_nguoi(a, to):
    """Từng 0,1 giây: có phải tiếng người (có cao độ rõ, 150-800 Hz) hay chỉ là tiếng ồn, gió, va chạm.
    Chỉ là phép đo âm thanh, không phải mô hình nhận diện tiếng cười."""
    k, nen = SR // FPS, float(np.percentile(to, 20))
    kq = np.zeros(len(to), bool)
    for i in np.nonzero(to > nen + 15)[0]:
        x = a[i * k:(i + 1) * k]
        if len(x) < k:
            continue
        x = x - x.mean()
        f = np.fft.rfft(x, 2 * k)
        r = np.fft.irfft(f * np.conj(f))[:k]
        if r[0] > 0:
            kq[i] = (r[20:107].max() / r[0]) > 0.5
    return kq


_mo_hinh = None
MOI = "À, ừm, ờ... thì hôm nay, ờ, cả nhà mình đi chơi."


def _whisper(a, ngon_ngu, co):
    """Chép lời. Ưu tiên faster-whisper (nhanh gấp vài lần trên máy không có card hình), không có thì dùng openai-whisper.
    Trả về (câu [{start, end, text, no_speech_prob, words}], ngôn ngữ, hàm đoán ngôn ngữ của một đoạn tiếng)."""
    global _mo_hinh
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        import whisper
        if _mo_hinh is None:
            _mo_hinh = whisper.load_model(co)
        kq = _mo_hinh.transcribe(a, language=ngon_ngu, word_timestamps=True, condition_on_previous_text=False,
                                 initial_prompt=MOI, fp16=False, verbose=None)
        return kq["segments"], kq.get("language"), None
    if _mo_hinh is None:
        _mo_hinh = WhisperModel(co, device="cpu", compute_type="int8")
    ds, tt = _mo_hinh.transcribe(a, language=ngon_ngu, word_timestamps=True, condition_on_previous_text=False,
                                 initial_prompt=MOI)
    cau = [{"start": s.start, "end": s.end, "text": s.text, "no_speech_prob": s.no_speech_prob,
            "words": [{"start": w.start, "end": w.end, "word": w.word} for w in (s.words or [])]} for s in ds]

    def doan(x):
        try:
            nn, chac, _ = _mo_hinh.detect_language(x)
            return nn, chac
        except Exception:
            return None, 0.0
    return cau, tt.language, doan


def chep_loi(a, to, ngon_ngu=None, co="small"):
    """Whisper chép lời kèm mốc từng từ. Bỏ câu máy tự bịa ở đoạn im lặng."""
    doan_cau, nn_chung, doan_nn = _whisper(a, ngon_ngu, co)
    kq = {"segments": doan_cau, "language": nn_chung}
    nen = float(np.percentile(to, 20))
    cau = []
    for s in kq["segments"]:
        chu = s["text"].strip()
        i0, i1 = int(s["start"] * FPS), max(int(s["end"] * FPS), int(s["start"] * FPS) + 1)
        dinh = float(to[i0:i1].max()) if i0 < len(to) else -90
        if not chu or s.get("no_speech_prob", 0) > 0.6 or dinh < max(nen + 6, -50):
            continue
        if any(x in chu.lower() for x in AO_GIAC):
            continue
        tu = [{"tu": round(float(w["start"]), 2), "den": round(float(w["end"]), 2), "chu": w["word"].strip()}
              for w in s.get("words", []) if w["word"].strip()]
        nhom = []
        for i, w in enumerate(tu):            # tách thành từng câu theo dấu chấm câu, để duyệt và cắt riêng từng câu
            nhom.append(w)
            if w["chu"][-1:] in ".?!。？！" or i + 1 == len(tu):
                cau.append({"tu": nhom[0]["tu"], "den": nhom[-1]["den"], "loi": " ".join(x["chu"] for x in nhom),
                            "tu_ngu": nhom})
                nhom = []
    if doan_nn:                               # câu nào là tiếng Nhật thì đánh dấu, phụ đề sẽ bỏ qua
        for c in cau:
            if c["den"] - c["tu"] >= 1.0:
                nn, chac = doan_nn(a[int(max(c["tu"] - 0.3, 0) * SR):int((c["den"] + 0.3) * SR)])
                if nn and nn != "vi" and chac > 0.7:
                    c["ngon_ngu"] = nn
    return cau, kq.get("language")


def moc_doi(hinh, a, b, rung_nguong=2.5, toi_nguong=28):
    """Các mốc trong (a, b) mà hình đổi trạng thái xấu/tốt (rung, tối), để tách phần hỏng khỏi phần dùng được."""
    i0, i1 = int(a * FPS), min(int(b * FPS), len(hinh["rung"]))
    if i1 - i0 < 2 * FPS:
        return []
    k = np.ones(5) / 5
    xau = (np.convolve(hinh["rung"][i0:i1], k, "same") > rung_nguong) * 1 + (hinh["sang"][i0:i1] < toi_nguong) * 2
    moc, truoc = [], 0
    for i in range(1, len(xau)):
        if xau[i] != xau[i - 1] and i - truoc >= FPS and len(xau) - i >= FPS:
            moc.append((i0 + i) / FPS)
            truoc = i
    return moc


def khit_theo_tieng(cau, to, nguong):
    """Whisper hay lệch mốc đầu/cuối câu. Kéo mốc về đúng chỗ tiếng nói bắt đầu và kết thúc."""
    def lon(i):
        return 0 <= i < len(to) and to[i] > nguong
    truoc = 0.0
    for c in cau:
        i = int(c["tu"] * FPS)
        if lon(i):
            j = i
            while lon(j - 1) and i - j < 6 and (j - 1) / FPS >= truoc:
                j -= 1
        else:
            j = i
            while not lon(j) and j - i < 10 and j / FPS < c["den"] - 0.2:
                j += 1
        c["tu"] = max(truoc, j / FPS)
        i = int(c["den"] * FPS)
        if lon(i):
            j = i
            while lon(j + 1) and j - i < 6:
                j += 1
            j += 1
        else:
            j = i
            while not lon(j - 1) and i - j < 10 and (j - 1) / FPS > c["tu"] + 0.2:
                j -= 1
        c["den"] = max(c["tu"] + 0.1, j / FPS)
        c["tu_ngu"][0]["tu"] = round(max(c["tu"], min(c["tu_ngu"][0]["tu"], c["tu_ngu"][0]["den"] - 0.05)), 2)
        c["tu_ngu"][-1]["den"] = round(c["den"], 2)
        truoc = c["den"]
    for a, b in zip(cau, cau[1:]):
        a["den"] = min(a["den"], b["tu"])
    return cau


def chia_canh(dai, cau, hinh, toi_da=6.0):
    """Câu nói là một cảnh 'lời'. Khoảng giữa các câu là cảnh 'không lời', đoạn dài thì chia nhỏ ở chỗ hình đổi mạnh."""
    canh, t = [], 0.0
    moc = [(c["tu"], c["den"], c) for c in cau] + [(dai, dai, None)]
    for a, b, c in moc:
        a = max(a, t)
        if a - t >= 0.7:                      # khoảng không lời đủ dài
            x = t
            for y in moc_doi(hinh, t, a):
                canh.append({"tu": x, "den": y, "loai": "khong_loi"})
                x = y
            while a - x > toi_da * 1.5:
                i0, i1 = int((x + toi_da * 0.5) * FPS), int((x + toi_da * 1.5) * FPS)
                j = i0 + int(np.argmax(hinh["dong"][i0:i1])) if i1 > i0 and i0 < len(hinh["dong"]) else i1
                y = j / FPS
                canh.append({"tu": x, "den": y, "loai": "khong_loi"})
                x = y
            canh.append({"tu": x, "den": a, "loai": "khong_loi"})
        elif canh and a > t:                  # khoảng ngắn: nhập vào cảnh trước cho tự nhiên
            canh[-1]["den"] = a
        elif a > t:
            a = t
        if c:
            canh.append({"tu": a, "den": b, "loai": "loi", "loi": c["loi"], "tu_ngu": c["tu_ngu"],
                         **({"ngon_ngu": c["ngon_ngu"]} if c.get("ngon_ngu") else {})})
            t = b
    return [k for k in canh if k["den"] - k["tu"] > 0.05]


def tim_nghi(to, i0, i1, nguong, it_nhat=0.8):
    """Các quãng lặng (dưới ngưỡng) dài từ it_nhat giây trong một cảnh có lời."""
    kq, bd = [], None
    for i in range(i0, min(i1, len(to)) + 1):
        lang = i < min(i1, len(to)) and to[i] < nguong
        if lang and bd is None:
            bd = i
        elif not lang and bd is not None:
            if (i - bd) / FPS >= it_nhat:
                kq.append((bd / FPS, i / FPS))
            bd = None
    return kq


def phan_tich(p, ngon_ngu=None, bao=print):
    tt = thong_tin(p)
    bao("đo hình")
    hinh = do_hinh(p)
    a = doc_tieng(p) if tt["co_tieng"] else np.zeros(int(tt["dai"] * SR), np.float32)
    to = do_to(a)
    nguoi = tieng_nguoi(a, to)
    cau, nn = [], None
    if tt["co_tieng"] and to.max() > -45:
        bao("chép lời")
        cau, nn = chep_loi(a, to, ngon_ngu)
        cau = khit_theo_tieng(cau, to, float(np.percentile(to, 20)) + 10)
    canh = chia_canh(tt["dai"], cau, hinh)
    for i, k in enumerate(canh):
        i0 = int(k["tu"] * FPS)
        i1 = max(int(k["den"] * FPS), i0 + 1)
        lat = lambda v: v[i0:i1] if i0 < len(v) else v[-1:]
        k["id"] = i
        k["tu"], k["den"] = round(k["tu"], 2), round(k["den"], 2)
        k["do"] = {"sang": round(float(lat(hinh["sang"]).mean()), 1),
                   "net": round(float(np.median(lat(hinh["net"]))), 1),
                   "rung": round(float(lat(hinh["rung"]).mean()), 2),
                   "dong": round(float(lat(hinh["dong"]).mean()), 2),
                   "to": round(float(lat(to).mean()), 1),
                   "to_dinh": round(float(lat(to).max()), 1),
                   "nguoi": round(float(lat(nguoi).sum()) / FPS, 1),
                   "to_lon": round(float((lat(to) > np.percentile(to, 20) + 25).sum()) / FPS, 1)}
        k["dau"] = [round(float(x)) for x in lat(hinh["dau"]).mean(axis=0)]
        if k["loai"] == "loi":
            nguong = max(float(np.percentile(to, 20)) + 6, k["do"]["to_dinh"] - 25)
            k["nghi"] = [{"tu": round(a, 2), "den": round(b, 2),
                          "dong": round(float(hinh["dong"][int(a * FPS):int(b * FPS) + 1].mean()), 2)}
                         for a, b in tim_nghi(to, i0, i1, nguong)]
    co_loi = [k["do"]["to"] for k in canh if k["loai"] == "loi"]
    return {"tep": p, **tt, "ngon_ngu": nn, "net_giua": round(float(np.median(hinh["net"])), 1),
            "to_nen": round(float(np.percentile(to, 20)), 1),
            "to_loi": round(float(np.mean(co_loi)), 1) if co_loi else None, "canh": canh}

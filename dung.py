#!/usr/bin/env python3
"""Dựng vlog từ bảng cảnh đã duyệt: cắt từ video gốc, làm sạch tiếng, ghép lại. Video gốc không bị sửa."""
import os
import subprocess
import sys
import tempfile

PHONG = 1.08     # phóng nhẹ để che chỗ cắt giữa một cảnh quay liền
PHONG_CHU = ["/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
             "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
             "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/System/Library/Fonts/Supplemental/Arial.ttf"]


_bo_loc = None


def co_bo_loc(ten):
    global _bo_loc
    if _bo_loc is None:
        _bo_loc = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return f" {ten} " in _bo_loc


def khoang_canh(k):
    """Các khoảng (từ, đến) được giữ của một cảnh, theo quyết định cuối: duyệt của người dùng > đề xuất."""
    qd = k.get("duyet") or k.get("de_xuat", "giu")
    if qd == "cat":
        return []
    a, b = k["tu"], k["den"]
    if qd == "rut":
        con = min(k.get("rut_con", 3.0), b - a)
        a = a + (b - a - con) / 2
        return [[a, a + con]]
    kq = []
    for c in ([] if k.get("bo_cat_trong") else k.get("cat_trong", [])):
        if c["tu"] - a > 0.15:
            kq.append([a, c["tu"]])
        a = c["den"]
    if b - a > 0.15:
        kq.append([a, b])
    return kq


def ds_doan(bang, thu_tu=None):
    """Các đoạn sẽ dựng [(video, cảnh, từ, đến)]. Mặc định theo thứ tự video rồi giờ trong video;
    thu_tu = ["<số video>:<mã cảnh>", ...] là thứ tự người dùng đã xếp."""
    tat_ca = {f"{vi}:{k['id']}": (v, k) for vi, v in enumerate(bang["video"]) for k in v["canh"]}
    khoa = [x for x in (thu_tu or []) if x in tat_ca] 
    khoa += [x for x in tat_ca if x not in set(khoa)]
    kq = []
    for x in khoa:
        v, k = tat_ca[x]
        for a, b in khoang_canh(k):
            if kq and kq[-1][0] is v and 0 <= a - kq[-1][3] < 0.05:     # liền nhau: nối lại, khỏi cắt thừa
                kq[-1][3] = b
            else:
                kq.append([v, k, a, b])
    return kq


def khoang_giu(v):
    return [[a, b] for _, _, a, b in ds_doan({"video": [v]})]


def tong_giu(bang, thu_tu=None):
    return sum(b - a for _, _, a, b in ds_doan(bang, thu_tu))


def bo_loc_hinh(v, R, C, phong, sang, on="", lech=0.0):
    doc_nguon, doc_ra = v["cao"] > v["rong"], C > R
    f = on + (f"crop=iw/{PHONG}:ih/{PHONG}," if phong else "")
    if sang < 75:                               # cảnh hơi tối: nâng sáng nhẹ cho đều với cảnh khác
        f += f"eq=gamma={min(1.6, 1 + (75 - sang) / 75):.2f},"
    if doc_nguon == doc_ra:
        f += f"scale={R}:{C}:force_original_aspect_ratio=increase,crop={R}:{C}"
    else:   # khác chiều (ngang vào bản dọc, dọc vào bản ngang): giữ nguyên cả hình, đặt lên nền mờ của chính nó
        f += (f"split[a][b];[a]scale={R}:{C}:force_original_aspect_ratio=increase,crop={R}:{C},boxblur=20:5[n];"
              f"[b]scale={R}:{C}:force_original_aspect_ratio=decrease[h];[n][h]overlay=(W-w)/2:(H-h)/2")
    return f + ",fps=30,format=yuv420p,setsar=1"


def tu_cua_canh(k):
    """Từng từ kèm mốc giờ của một cảnh có lời. Người dùng đã sửa chữ thì rải chữ mới đều trên quãng nói cũ."""
    if k["loai"] != "loi" or k.get("ngon_ngu") or k.get("loi_sua") == "":
        return []                      # tiếng Nhật hoặc người dùng xoá hết chữ: không có phụ đề
    w = k["tu_ngu"]
    if k.get("loi_sua") is None or not w:
        return w
    chu = k["loi_sua"].split()
    if len(chu) == len(w):             # cùng số từ (thường là AI sửa chính tả): giữ nguyên mốc giờ từng từ
        return [{"tu": x["tu"], "den": x["den"], "chu": c} for x, c in zip(w, chu)]
    a, b = w[0]["tu"], w[-1]["den"]
    buoc = (b - a) / max(len(chu), 1)
    return [{"tu": a + i * buoc, "den": a + (i + 1) * buoc, "chu": c} for i, c in enumerate(chu)]


def dong_phu_de(v, a, b, moi_dong=6):
    """Các dòng phụ đề (từ, đến, chữ) trong khoảng [a, b], giờ tính từ đầu khoảng."""
    tu = [w for k in v["canh"] for w in tu_cua_canh(k) if w["tu"] >= a - 0.05 and w["den"] <= b + 0.05]
    dong, nhom = [], []
    for i, w in enumerate(tu):
        nhom.append(w)
        het_cau = w["chu"][-1:] in ".?!。？！"
        xa = i + 1 < len(tu) and tu[i + 1]["tu"] - w["den"] > 0.7
        if len(nhom) >= moi_dong or het_cau or xa or i + 1 == len(tu):
            dong.append((max(nhom[0]["tu"] - a, 0), min(nhom[-1]["den"] - a + 0.15, b - a), " ".join(x["chu"] for x in nhom)))
            nhom = []
    return dong


def ve_chu(chu, R, C, tep):
    from PIL import Image, ImageDraw, ImageFont
    co = int(min(R, C) * 0.052)
    font = next((ImageFont.truetype(p, co) for p in PHONG_CHU if os.path.exists(p)), None) or ImageFont.load_default()
    anh = Image.new("RGBA", (R, int(co * 2.2)), (0, 0, 0, 0))
    ve = ImageDraw.Draw(anh)
    w = ve.textlength(chu, font=font)
    ve.text(((R - w) / 2, co * 0.4), chu, font=font, fill="white", stroke_width=max(2, co // 12), stroke_fill="black")
    anh.save(tep)


def dung(bang, ra, bao=print, phu_de=False, nhac=None, chong_rung=True, khung=None, thu_tu=None, net_cao=False):
    vs = bang["video"]
    doc = sum(v["dai"] for v in vs if v["cao"] > v["rong"]) > sum(v["dai"] for v in vs) / 2
    if khung:                                  # "ngang" 16:9 hoặc "doc" 9:16; không nêu thì theo đa số video gốc
        doc = khung == "doc"
    R, C = (1080, 1920) if doc else (1920, 1080)
    # mức thường khoảng 3,5 Mbps (đủ cho mạng xã hội, file nhẹ); "Chất lượng cao" khoảng 8 Mbps
    if sys.platform == "darwin":
        ma = ["-c:v", "h264_videotoolbox", "-b:v", "8M" if net_cao else "3500k"]
    else:
        ma = ["-c:v", "libx264", "-preset", "veryfast"] + (["-crf", "20"] if net_cao else ["-crf", "23", "-maxrate", "4M", "-bufsize", "8M"])
    viec, phong, truoc = [], False, None
    for v, canh, a, b in ds_doan(bang, thu_tu):
        tang = max(-10.0, min(15.0, -20.0 - v["to_loi"])) if v.get("to_loi") is not None else 0.0
        lien = truoc is not None and truoc[0] is v and 0 <= a - truoc[1] < 3.0
        phong = (not phong) if lien else False          # cắt trong cùng cảnh quay: đổi mức phóng để che chỗ cắt
        rung = chong_rung and canh["do"]["rung"] > 1.0
        viec.append((v, a, b, phong, tang, canh["do"]["sang"], rung, float(canh.get("lech") or 0)))
        truoc = (v, b)
    if not viec:
        raise RuntimeError("Không còn cảnh nào được giữ.")
    with tempfile.TemporaryDirectory() as tam:
        ds = os.path.join(tam, "ds.txt")
        with open(ds, "w") as f:
            for i, (v, a, b, phong, tang, sang, rung, lech) in enumerate(viec):
                d = b - a
                on = ""
                if rung and co_bo_loc("vidstabdetect"):      # chống rung 2 lượt (máy chủ Linux có sẵn)
                    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", os.path.abspath(v["tep"]),
                                        "-vf", f"vidstabdetect=shakiness=6:result={i:04d}.trf", "-f", "null", "-"],
                                       capture_output=True, cwd=tam)
                    if r.returncode == 0:
                        on = f"vidstabtransform=input={i:04d}.trf:smoothing=12:optzoom=1,"
                elif rung and co_bo_loc("deshake"):          # bộ chống rung đơn giản (máy Mac)
                    on = "deshake=rx=32:ry=32:edge=mirror,"
                doan = os.path.join(tam, f"{i:04d}.mkv")
                am = (f"highpass=f=90,afftdn=nf=-25,volume={tang:.1f}dB,afade=t=in:d=0.03,"
                      f"afade=t=out:st={max(d - 0.03, 0):.3f}:d=0.03,aresample=48000")
                cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", os.path.abspath(v["tep"])]
                n_vao = 1
                if not v["co_tieng"]:
                    cmd += ["-f", "lavfi", "-t", f"{d:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
                    n_vao, am_vao, am = 2, "[1:a]", "anull"
                else:
                    am_vao = "[0:a]"
                loc, nhan = f"[0:v]{bo_loc_hinh(v, R, C, phong, sang, on, lech)}[v0]", "v0"
                for j, (t0, t1, chu) in enumerate(dong_phu_de(v, a, b, 5 if doc else 6) if phu_de else []):
                    png = os.path.join(tam, f"{i:04d}_{j}.png")
                    ve_chu(chu, R, C, png)
                    cmd += ["-i", png]
                    loc += f";[{nhan}][{n_vao}:v]overlay=0:H-h-H*{0.20 if doc else 0.07}:enable='between(t,{t0:.2f},{t1:.2f})'[v{j + 1}]"
                    nhan, n_vao = f"v{j + 1}", n_vao + 1
                cmd += ["-filter_complex", f"{loc};{am_vao}{am}[a]", "-map", f"[{nhan}]", "-map", "[a]", "-r", "30",
                        *ma, "-c:a", "pcm_s16le", "-ac", "2", "-t", f"{d:.3f}", doan]
                r = subprocess.run(cmd, capture_output=True, text=True, cwd=tam)
                if r.returncode:
                    raise RuntimeError(f"Lỗi dựng đoạn {i}: {r.stderr[-300:]}")
                f.write(f"file '{doan}'\n")
                bao(f"dựng {i + 1}/{len(viec)}")
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", ds]
        if nhac:   # nhạc nền lặp lại, tự nhỏ đi khi có tiếng nói, nhỏ dần ở cuối
            tong = sum(b - a for _, a, b, *_ in viec)
            cmd += ["-stream_loop", "-1", "-i", nhac, "-filter_complex",
                    f"[0:a]asplit[g][k];[1:a]loudnorm=I=-24:TP=-3:LRA=11,aresample=48000[n];"
                    f"[n][k]sidechaincompress=threshold=0.02:ratio=10:attack=150:release=900[d];"
                    f"[g][d]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={max(tong - 1.5, 0):.2f}:d=1.5,"
                    f"alimiter=limit=0.9[a]", "-map", "0:v", "-map", "[a]"]
        else:
            cmd += ["-af", "alimiter=limit=0.9"]
        cmd += ["-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-map_metadata", "-1", "-movflags", "+faststart", ra]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"Lỗi ghép: {r.stderr[-300:]}")
    return {"doan": len(viec), "dai": round(sum(b - a for _, a, b, *_ in viec), 1), "khung": f"{R}x{C}",
            "chong_rung": sum(1 for x in viec if x[6])}

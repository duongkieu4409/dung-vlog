#!/usr/bin/env python3
"""Đề xuất giữ / cắt / rút cho từng cảnh, kèm lý do. Nguyên tắc: không chắc thì giữ."""
import json
import os
import re
import urllib.request
import numpy as np

NGUONG = {"toi": 28, "hoi_toi": 45, "rung": 2.5, "mo": 0.3, "dung_yen": 0.6, "trung": 0.92,
          "nghi_dai": 1.5, "nghi_con": 0.5, "chac": 0.7}
TU_DEM = {"à", "ờ", "ừ", "ừm", "ờm", "ơ", "ưm", "um", "uh", "uhm", "hmm", "ừmm", "àm",
          "えー", "えーと", "えっと", "あのー", "うーん"}


def sach(chu):
    return re.sub(r"[\W_]+", "", chu.lower())


def diem(k, v):
    d, x = k["do"], 50.0
    if k["loai"] == "loi":
        x += 20
    x += min(d["dong"], 6) * 2.5
    if k["loai"] != "loi":
        x += 15 if d.get("nguoi", 0) >= 0.4 else 5 if d.get("to_lon", 0) >= 0.4 else 0
    x -= min(d["rung"], 5) * 6
    if d["sang"] < NGUONG["hoi_toi"]:
        x -= (NGUONG["hoi_toi"] - d["sang"]) * 1.2
    if v["net_giua"] > 0 and d["net"] < 0.5 * v["net_giua"]:
        x -= 12
    return int(max(0, min(100, x)))


def cat_trong_loi(k):
    """Chỗ định cắt bên trong một câu nói: từ đệm (à, ừm) và quãng lặng dài."""
    cat, w = [], k.get("tu_ngu", [])
    for i, t in enumerate(w):
        if sach(t["chu"]) in TU_DEM:
            le = 0.25 if i and w[i - 1]["chu"][-1:] in ".?!。？！" else 0.1   # sau dấu chấm câu thì chừa quãng nghỉ dài hơn
            a = w[i - 1]["den"] + le if i else k["tu"]
            b = w[i + 1]["tu"] - le if i + 1 < len(w) else k["den"]
            if b - a >= 0.25:
                cat.append({"tu": round(a, 2), "den": round(b, 2), "ly_do": f"từ đệm “{t['chu']}”", "chac": 0.8})
    for n in k.get("nghi", []):
        dai = n["den"] - n["tu"]
        if dai < NGUONG["nghi_dai"]:
            continue
        if n["dong"] > 3:                     # hình đang có chuyển động: lặng có thể có ý nghĩa -> giữ
            continue
        giu = NGUONG["nghi_con"] / 2
        cat.append({"tu": round(n["tu"] + giu, 2), "den": round(n["den"] - giu, 2),
                    "ly_do": f"lặng {dai:.1f} giây giữa câu, rút còn {NGUONG['nghi_con']} giây", "chac": 0.75})
    cat.sort(key=lambda c: c["tu"])
    gop = []
    for c in cat:                             # gộp chỗ cắt chồng nhau
        if gop and c["tu"] <= gop[-1]["den"] + 0.35:
            gop[-1]["den"] = max(gop[-1]["den"], c["den"])
            gop[-1]["ly_do"] += " + " + c["ly_do"]
        else:
            gop.append(c)
    return gop


def de_xuat(bang, dai_muon=None):
    tat_ca = []
    for v in bang["video"]:
        for k in v["canh"]:
            d, dai = k["do"], k["den"] - k["tu"]
            k["diem"] = diem(k, v)
            k["de_xuat"], k["ly_do"], k["chac"], k["ghi_chu"] = "giu", "", 1.0, []
            if d["sang"] < NGUONG["hoi_toi"]:
                k["ghi_chu"].append("hơi tối")
            if d["rung"] > NGUONG["rung"] * 0.6:
                k["ghi_chu"].append("hơi rung")
            if k["loai"] == "loi":
                k["cat_trong"] = cat_trong_loi(k)
                tat_ca.append((v, k))
                continue
            co_tieng_lon = d.get("to_lon", 0) >= 0.4 or d.get("nguoi", 0) >= 0.4
            if d.get("nguoi", 0) >= 0.4:
                k["ghi_chu"].append("có tiếng người không thành lời (cười, reo?)")
            elif co_tieng_lon:
                k["ghi_chu"].append("có tiếng động lớn")
            ung = None
            if d["sang"] < NGUONG["toi"]:
                ung = ("cat", "quá tối", 0.9)
            elif d["rung"] > NGUONG["rung"]:
                ung = ("cat", "rung mạnh", 0.8)
            elif v["net_giua"] > 0 and d["net"] < NGUONG["mo"] * v["net_giua"]:
                ung = ("cat", "mờ, mất nét", 0.7)
            elif d["dong"] < NGUONG["dung_yen"] and not co_tieng_lon and dai > 4:
                ung = ("rut", "hình đứng yên, ít tiếng: rút còn 3 giây", 0.75)
            if ung and co_tieng_lon and ung[0] == "cat":
                k["ghi_chu"].append(f"{ung[1]} nhưng có tiếng đáng chú ý, không chắc nên giữ")
                ung = None
            if ung and ung[2] >= NGUONG["chac"]:
                k["de_xuat"], k["ly_do"], k["chac"] = ung
                if ung[0] == "rut":
                    k["rut_con"] = 3.0
            tat_ca.append((v, k))
    # cảnh không lời trùng nhau: giữ cảnh điểm cao hơn
    kl = [(v, k) for v, k in tat_ca if k["loai"] != "loi" and k["de_xuat"] != "cat"]
    for i, (v1, a) in enumerate(kl):
        for v2, b in kl[i + 1:]:
            if a["de_xuat"] == "cat" or b["de_xuat"] == "cat":
                continue
            if any("tiếng" in g for g in a["ghi_chu"] + b["ghi_chu"]):
                continue
            if max(a["do"]["dong"], b["do"]["dong"]) > 3:
                continue
            x, y = np.array(a["dau"]), np.array(b["dau"])
            if x.std() < 1 or y.std() < 1 or np.corrcoef(x, y)[0, 1] < NGUONG["trung"]:
                continue
            bo, giu = (b, a) if a["diem"] >= b["diem"] else (a, b)
            bo["de_xuat"], bo["chac"] = "cat", 0.7
            bo["ly_do"] = f"trùng với cảnh lúc {giu['tu']:.0f} giây" + ("" if v1 is v2 else " ở video khác")
    if dai_muon:
        vua_do_dai(tat_ca, dai_muon)
    return bang


def dai_giu(k):
    if k["de_xuat"] == "cat":
        return 0.0
    if k["de_xuat"] == "rut":
        return min(k.get("rut_con", 3.0), k["den"] - k["tu"])
    return k["den"] - k["tu"] - sum(c["den"] - c["tu"] for c in k.get("cat_trong", []))


def vua_do_dai(tat_ca, dai_muon):
    tong = sum(dai_giu(k) for _, k in tat_ca)
    ung = sorted((k for _, k in tat_ca if k["loai"] != "loi" and k["de_xuat"] != "cat"), key=lambda k: k["diem"])
    for k in ung:
        if tong <= dai_muon:
            break
        tong -= dai_giu(k)
        k["de_xuat"], k["chac"] = "cat", 0.6
        k["ly_do"] = f"điểm thấp ({k['diem']}), bỏ cho vừa {dai_muon:.0f} giây"


def ai_xem_loi(bang, khoa=None, mo_hinh="gemini-3.5-flash-lite"):
    """Tuỳ chọn: AI ngoài chỉ nhận LỜI CHÉP (không ảnh, không video) để tìm câu nói lại, nói nhầm, câu thừa."""
    khoa = khoa or os.environ.get("GEMINI_API_KEY")
    cau = [(vi, k) for vi, v in enumerate(bang["video"]) for k in v["canh"] if k["loai"] == "loi"]
    if not khoa or not cau:
        return 0
    ds = "\n".join(f"{i}. [video {vi + 1}, {k['tu']:.0f}s] {k['loi']}" for i, (vi, k) in enumerate(cau))
    loi_nhac = ("Đây là lời chép từ các video gia đình quay thô, sẽ dựng thành một vlog. "
                "Chỉ ra câu nên CẮT vì: nói lại câu trước, nói nhầm rồi sửa, nói dở bỏ lửng, lời nhắc quay phim "
                "(ví dụ 'quay chưa', 'tắt máy đi'). Câu dẫn dắt, câu chuyển ý, câu có cảm xúc thì GIỮ. "
                "Nếu một ý được nói lại thì cắt câu nói hỏng, giữ câu nói trọn vẹn. "
                "Không chắc thì không đưa vào. Lý do viết tiếng Việt có dấu. Trả về JSON: [{\"so\": số thứ tự, \"ly_do\": lý do ngắn, \"chac\": 0-1}]\n\n" + ds)
    body = json.dumps({"contents": [{"parts": [{"text": loi_nhac}]}],
                       "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}).encode()
    rq = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{mo_hinh}:generateContent",
                                data=body, headers={"Content-Type": "application/json", "x-goog-api-key": khoa})
    try:
        try:
            import certifi, ssl
            ngu_canh = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            ngu_canh = None
        kq = json.loads(urllib.request.urlopen(rq, timeout=60, context=ngu_canh).read())
        ds_cat = json.loads(kq["candidates"][0]["content"]["parts"][0]["text"])
    except Exception as e:                    # AI lỗi hoặc hết lượt: bỏ qua, không cắt gì thêm
        print("AI xem lời: bỏ qua (", type(e).__name__, ")")
        return 0
    n = 0
    for c in ds_cat:
        try:
            _, k = cau[int(c["so"])]
        except (KeyError, ValueError, IndexError, TypeError):
            continue
        if float(c.get("chac", 0)) >= NGUONG["chac"]:
            k["de_xuat"], k["ly_do"], k["chac"] = "cat", "AI đọc lời: " + str(c.get("ly_do", "")), float(c["chac"])
            n += 1
    return n

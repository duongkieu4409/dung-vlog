#!/usr/bin/env python3
"""Chạy trên máy: python3 chay.py <thư mục hoặc các file video> [--dai GIÂY] [--ra vlog.mp4] [--chi-phan-tich] [--dung-lai]

Bước 1 phân tích + đề xuất -> bang_canh.json (sửa "duyet": "giu"/"cat" để đổi ý). Bước 2 dựng video.
"""
import argparse
import json
import os
import time

DUOI = (".mov", ".mp4", ".m4v", ".mkv")


def bao_cao(bang):
    from de_xuat import dai_giu
    for i, v in enumerate(bang["video"]):
        print(f"\nVideo {i + 1}: {os.path.basename(v['tep'])} · {v['dai']:.1f}s · {v['rong']}x{v['cao']}")
        for k in v["canh"]:
            qd = {"giu": "GIỮ", "cat": "CẮT", "rut": "RÚT"}[k.get("duyet") or k["de_xuat"]]
            dong = f"  {qd} {k['tu']:6.1f}-{k['den']:6.1f} điểm {k['diem']:3d} "
            dong += f"“{k['loi']}”" if k["loai"] == "loi" else "(không lời)"
            if k["ly_do"]:
                dong += f" ← {k['ly_do']}"
            if k["ghi_chu"]:
                dong += f" [{'; '.join(k['ghi_chu'])}]"
            print(dong)
            for c in k.get("cat_trong", []):
                print(f"        cắt {c['tu']:.2f}-{c['den']:.2f}: {c['ly_do']}")
    goc = sum(v["dai"] for v in bang["video"])
    con = sum(dai_giu(k) for v in bang["video"] for k in v["canh"])
    print(f"\nTổng: {goc:.1f}s gốc → {con:.1f}s sau khi sửa")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("nguon", nargs="+")
    ap.add_argument("--dai", type=float)
    ap.add_argument("--ra", default="vlog.mp4")
    ap.add_argument("--ngon-ngu")
    ap.add_argument("--ai-loi", action="store_true", help="cho AI ngoài đọc LỜI CHÉP (không ảnh, không video)")
    ap.add_argument("--phu-de", action="store_true")
    ap.add_argument("--nhac", help="file nhạc nền")
    ap.add_argument("--khong-chong-rung", action="store_true")
    ap.add_argument("--chi-phan-tich", action="store_true")
    ap.add_argument("--dung-lai", action="store_true", help="dùng bang_canh.json đã có, không phân tích lại")
    a = ap.parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(a.ra)), exist_ok=True)
    tep_bang = os.path.splitext(a.ra)[0] + ".bang_canh.json"
    if a.dung_lai and os.path.exists(tep_bang):
        bang = json.load(open(tep_bang))
    else:
        from phan_tich import phan_tich
        from de_xuat import de_xuat, ai_xem_loi
        ds = []
        for p in a.nguon:
            ds += sorted(os.path.join(p, f) for f in os.listdir(p) if f.lower().endswith(DUOI)) if os.path.isdir(p) else [p]
        bang, t0 = {"video": []}, time.time()
        for i, p in enumerate(ds):
            bang["video"].append(phan_tich(p, a.ngon_ngu, bao=lambda s, i=i: print(f"[{i + 1}/{len(ds)}] {s}")))
        de_xuat(bang, a.dai)
        if a.ai_loi:
            ai_xem_loi(bang)
        bang["giay_phan_tich"] = round(time.time() - t0, 1)
        json.dump(bang, open(tep_bang, "w"), ensure_ascii=False, indent=1)
    bao_cao(bang)
    if not a.chi_phan_tich:
        from dung import dung
        t0 = time.time()
        kq = dung(bang, a.ra, bao=lambda s: None, phu_de=a.phu_de, nhac=a.nhac, chong_rung=not a.khong_chong_rung)
        print(f"Đã dựng {a.ra}: {kq['doan']} đoạn, {kq['dai']}s, {kq['khung']}, mất {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()

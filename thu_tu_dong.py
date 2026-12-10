#!/usr/bin/env python3
"""Tự kiểm tra bộ dựng bằng video GIẢ LẬP tạo tại chỗ (không dùng video thật). Chạy: python3 thu_tu_dong.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time


def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


def tao_loi(tep):
    cau = "Hôm nay cả nhà mình, à, ừm, đi chơi công viên. Trời hôm nay đẹp quá."
    if sys.platform == "darwin":
        subprocess.run(["say", "-v", "Linh", "-o", tep + ".aiff", cau], check=True)
        ff("-i", tep + ".aiff", tep)
    elif shutil.which("espeak-ng"):
        subprocess.run(["espeak-ng", "-v", "vi", "-s", "140", "-w", tep, cau], check=True)
    else:
        return False
    return True


def main():
    from phan_tich import phan_tich
    from de_xuat import de_xuat
    from dung import dung, co_bo_loc
    t0 = time.time()
    with tempfile.TemporaryDirectory() as th:
        a, b, loi, ra = (os.path.join(th, x) for x in ("a.mp4", "b.mp4", "loi.wav", "vlog.mp4"))
        nen = ["-f", "lavfi", "-i", "anoisesrc=c=pink:a=0.004"]
        if tao_loi(loi):
            ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30", "-i", loi, *nen, "-filter_complex",
               "[1:a]adelay=800:all=1,apad[l];[l][2:a]amix=inputs=2:duration=first:normalize=0[a]",
               "-map", "0:v", "-map", "[a]", "-t", "11", "-pix_fmt", "yuv420p", a)
        else:
            ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30", *nen, "-t", "6", "-pix_fmt", "yuv420p", "-shortest", a)
        ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30", *nen, "-filter_complex",
           "[0:v]split=3[x][y][z];[x]trim=0:4,setpts=PTS-STARTPTS[tot];"
           "[y]trim=0:4,setpts=PTS-STARTPTS,eq=brightness=-0.6[toi];"
           "[z]trim=0:4,setpts=PTS-STARTPTS,crop=w=iw-120:h=ih-120:x='60+55*(2*random(1)-1)':y='60+55*(2*random(2)-1)',"
           "scale=1280:720,setsar=1[rung];[tot][toi][rung]concat=n=3:v=1[v]",
           "-map", "[v]", "-map", "1:a", "-t", "12", "-pix_fmt", "yuv420p", b)
        bang = {"video": [phan_tich(a, "vi", bao=lambda s: None), phan_tich(b, bao=lambda s: None)]}
        de_xuat(bang)
        t1 = time.time()
        kq = dung(bang, ra, bao=lambda s: None, phu_de=True)
        t2 = time.time()
        d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", ra],
                                      capture_output=True, check=True).stdout)
        rong = next(s["width"] for s in d["streams"] if s["codec_type"] == "video")
        dai = float(d["format"]["duration"])
        ly_do = [k["ly_do"] for k in bang["video"][1]["canh"] if k["de_xuat"] == "cat"]
        cau = [k for k in bang["video"][0]["canh"] if k["loai"] == "loi"]
        dem = sum(len(k.get("cat_trong", [])) for k in cau)
        print(f"Phân tích 23 giây video: {t1 - t0:.0f} giây. Dựng: {t2 - t1:.0f} giây.")
        print(f"Câu nói nhận được: {len(cau)}, chỗ cắt từ đệm hoặc quãng lặng: {dem}")
        print(f"Cảnh bị cắt ở video 2: {ly_do}")
        print(f"Kết quả: {dai:.1f} giây, rộng {rong}, {kq['doan']} đoạn. Chống rung 2 lượt: {'có' if co_bo_loc('vidstabdetect') else 'không'}")
        assert any("tối" in x for x in ly_do), "không phát hiện cảnh tối"
        assert any("rung" in x for x in ly_do), "không phát hiện cảnh rung"
        assert rong == 1920 and 5 < dai < 20, "video ra sai kích thước hoặc độ dài"
        assert "tags" not in d["format"] or "location" not in str(d["format"]["tags"]).lower(), "còn toạ độ trong file"
    print("ĐẠT")


if __name__ == "__main__":
    main()

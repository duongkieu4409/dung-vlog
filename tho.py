#!/usr/bin/env python3
"""Thợ xử lý của web dựng vlog. Mỗi lệnh là một việc nhỏ, chạy riêng được, nên nhiều thợ làm cùng lúc:

  python3 tho.py dem <việc>                 số video của việc (để chia thợ)
  python3 tho.py phan-tich <việc> <số>      một thợ lo một video: đo hình, chép lời, AI xếp loại, bản xem thử
  python3 tho.py gop <việc>                 gộp kết quả, đề xuất, xếp 3 khay
  python3 tho.py dung <việc> ngang|doc      một thợ dựng một khung
  python3 tho.py xong <việc>                đánh dấu xong, gửi email
  python3 tho.py chay <việc> phan-tich|dung chạy cả pha trên máy này, các thợ song song
  python3 tho.py don                        xoá việc cũ quá 72 giờ

Mọi dữ liệu đọc và ghi qua kho (Drive hoặc thư mục thử). Không in tên file, lời chép ra màn hình."""
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import tempfile
import time

from kho import mo_kho, doc_json, ghi_json

DAY = os.path.dirname(os.path.abspath(__file__))
HAN_XOA = 72 * 3600


def tien(kho, viec, ten, buoc, **them):
    ghi_json(kho, f"viec/{viec}/tien/{ten}.json", {"buoc": buoc, "luc": time.time(), **them})


def trang_thai(kho, viec, pha, **them):
    ghi_json(kho, f"viec/{viec}/trang_thai.json", {"pha": pha, "luc": time.time(), **them})


def duoi(ten):
    d = os.path.splitext(ten)[1].lower()
    return d if re.fullmatch(r"\.[a-z0-9]{2,4}", d) else ".mp4"


def khung_hinh(tep, giay):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{giay:.2f}", "-i", tep, "-frames:v", "1",
                        "-vf", "scale=512:-2", "-q:v", "6", "-f", "image2pipe", "-c:v", "mjpeg", "-"], capture_output=True)
    return r.stdout


O_ANH = {"cot": 10, "rong": 256, "cao": 144}


def luoi_anh(ds_anh, tep):
    """Ghép khung hình của mọi cảnh thành một ảnh lưới, để web hiện ảnh từng cảnh mà chỉ tải một file."""
    import io
    from PIL import Image
    r, c, cot = O_ANH["rong"], O_ANH["cao"], O_ANH["cot"]
    luoi = Image.new("RGB", (r * cot, c * max(1, -(-len(ds_anh) // cot))), "black")
    for n, a in enumerate(ds_anh):
        try:
            anh = Image.open(io.BytesIO(a)).convert("RGB")
        except Exception:
            continue
        anh.thumbnail((r, c))
        luoi.paste(anh, ((n % cot) * r + (r - anh.width) // 2, (n // cot) * c + (c - anh.height) // 2))
    luoi.save(tep, quality=72)


def phan_tich_mot(viec, i):
    from phan_tich import phan_tich
    from de_xuat import ai_nhin_hinh
    kho = mo_kho()
    vj = doc_json(kho, f"viec/{viec}/viec.json")
    v, ten = vj["video"][i], f"v{i}"
    with tempfile.TemporaryDirectory() as tam:
        goc = os.path.join(tam, "goc" + duoi(v["ten"]))
        tien(kho, viec, ten, "tải video")
        kho.tai_nguon(v["ma"], goc)
        # bản xem thử 480p chạy nền, cùng lúc với đo hình và chép lời
        xem = os.path.join(tam, "xem.mp4")
        nen = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", goc, "-vf", "scale=-2:480,fps=30", "-c:v", "libx264",
                                "-preset", "veryfast", "-crf", "28", "-c:a", "aac", "-b:a", "96k", "-ac", "2",
                                "-map_metadata", "-1", "-movflags", "+faststart", xem], stderr=subprocess.DEVNULL)
        bang = phan_tich(goc, "vi", bao=lambda b: tien(kho, viec, ten, b))
        bang["tep"], bang["so"], bang["ten"] = "", i, v["ten"]
        ds_anh = [khung_hinh(goc, (k["tu"] + k["den"]) / 2) for k in bang["canh"]]
        luoi_anh(ds_anh, os.path.join(tam, "anh.jpg"))
        kho.ghi(f"viec/{viec}/anh/{i}.jpg", tep=os.path.join(tam, "anh.jpg"))
        bang["o_anh"] = O_ANH
        if vj.get("ai_nhin", True):
            tien(kho, viec, ten, "AI xếp loại cảnh")
            kq = ai_nhin_hinh(ds_anh)
            for k, x in zip(bang["canh"], kq):
                k["loai_ai"], k["mo_ta"] = x["loai"], x["mo_ta"]
            bang["ai_nhin"] = bool(kq)
        tien(kho, viec, ten, "tạo bản xem thử")
        if nen.wait() == 0:
            kho.ghi(f"viec/{viec}/xem/{i}.mp4", tep=xem)
        ghi_json(kho, f"viec/{viec}/pt/{i}.json", bang)
    tien(kho, viec, ten, "xong", canh=len(bang["canh"]))


def gop(viec):
    from de_xuat import de_xuat, xep_khay
    kho = mo_kho()
    vj = doc_json(kho, f"viec/{viec}/viec.json")
    ds = [doc_json(kho, f"viec/{viec}/pt/{i}.json") for i in range(len(vj["video"]))]
    hong = [i for i, x in enumerate(ds) if x is None]
    ds = [x for x in ds if x]
    if not ds:
        trang_thai(kho, viec, "loi", loi="Không phân tích được video nào.")
        return
    if all(x.get("luc_quay") for x in ds):        # đủ giờ quay thì xếp theo giờ quay, thiếu thì theo thứ tự bạn chọn
        ds.sort(key=lambda x: x["luc_quay"])
    bang = {"video": ds, "hong": hong}
    xep_khay(de_xuat(bang))
    if vj.get("ai_nhin", True):                    # 5 AI nhỏ chạy cùng lúc: phụ đề, chọn cảnh, tiêu đề, ảnh bìa, nhạc
        from ai import chay_ca_nam
        tien(kho, viec, "ai", "5 AI đang chạy cùng lúc")
        luoi = {v["so"]: kho.doc(f"viec/{viec}/anh/{v['so']}.jpg") for v in ds}
        kq = chay_ca_nam(bang, {so: a for so, a in luoi.items() if a}, vj.get("nhac_co") or [],
                         bao=lambda b: tien(kho, viec, "ai", b))
        for v in ds:
            for k in v["canh"]:
                if k.get("ai_bo") and k["khay"] == "chinh":      # AI chỉ gợi ý: cảnh sang khay Nên xem lại, không bị xoá
                    k["khay"], k["ly_do"] = "vang", "AI gợi ý bỏ: " + k["ai_bo"]
        tien(kho, viec, "ai", "xong", ket_qua=kq)
    for v in ds:
        for k in v["canh"]:
            k.pop("dau", None)
    ghi_json(kho, f"viec/{viec}/bang.json", bang)
    trang_thai(kho, viec, "cho_duyet")


def ap_duyet(bang, duyet):
    """Đưa quyết định của người dùng (duyet.json) vào bảng cảnh."""
    for vi, v in enumerate(bang["video"]):
        for k in v["canh"]:
            d = (duyet.get("canh") or {}).get(f"{vi}:{k['id']}", {})
            khay = d.get("khay", k["khay"])
            if khay != "chinh":
                k["duyet"] = "cat"
            elif d.get("day_du") or k["de_xuat"] == "cat":     # người dùng kéo lên, hoặc muốn giữ nguyên cả cảnh
                k["duyet"] = "giu"
            for x in ("bo_cat_trong", "lech", "loi_sua"):
                if x in d:
                    k[x] = d[x]
            if "loi_sua" not in d and k.get("loi_ai"):        # người dùng không sửa thì dùng bản AI đã sửa chính tả
                k["loi_sua"] = k["loi_ai"]
    return bang


def anh_bia(kho, viec, bang, duyet, can, tam):
    """Ảnh bìa: cảnh AI đã chọn nếu cảnh đó còn trong vlog, không thì cảnh đầu tiên của vlog. Lấy khung hình nét gốc."""
    from dung import ds_doan
    doan = ds_doan(bang, duyet.get("thu_tu"))
    if not doan:
        return
    v, a, b = doan[0][0], doan[0][2], doan[0][3]
    bia = (bang.get("ai") or {}).get("bia")
    if bia and bia["vi"] < len(bang["video"]) and bang["video"][bia["vi"]] in can:
        k = next((k for k in bang["video"][bia["vi"]]["canh"] if k["id"] == bia["id"]), None)
        if k and k.get("duyet") != "cat":
            v, a, b = bang["video"][bia["vi"]], k["tu"], k["den"]
    tep = os.path.join(tam, "bia.jpg")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{(a + b) / 2:.2f}", "-i", v["tep"], "-frames:v", "1",
                        "-vf", "scale='min(1920,iw)':-2", "-q:v", "3", tep], capture_output=True)
    if r.returncode == 0 and os.path.exists(tep):
        kho.ghi(f"viec/{viec}/ra/bia.jpg", tep=tep)


def dung_mot(viec, khung):
    from dung import dung, ds_doan
    kho = mo_kho()
    vj = doc_json(kho, f"viec/{viec}/viec.json")
    duyet = doc_json(kho, f"viec/{viec}/duyet.json", {})
    bang = ap_duyet(doc_json(kho, f"viec/{viec}/bang.json"), duyet)
    ten = f"dung_{khung}"
    with tempfile.TemporaryDirectory() as tam:
        can = [v for v in bang["video"] if any(d[0] is v for d in ds_doan(bang, duyet.get("thu_tu")))]
        tien(kho, viec, ten, "tải video")

        def tai(v):
            v["tep"] = os.path.join(tam, f"goc{v['so']}" + duoi(v["ten"]))
            kho.tai_nguon(vj["video"][v["so"]]["ma"], v["tep"])
        with cf.ThreadPoolExecutor(3) as nhom:
            list(nhom.map(tai, can))
        nhac = None
        if duyet.get("nhac"):
            nhac = os.path.join(tam, "nhac" + duoi(duyet["nhac"].get("ten", ".mp3")))
            kho.tai_nguon(duyet["nhac"]["ma"], nhac, nhac=True)
        ra = os.path.join(tam, "ra.mp4")
        kq = dung(bang, ra, bao=lambda b: tien(kho, viec, ten, b), phu_de=duyet.get("phu_de", True), nhac=nhac,
                  chong_rung=duyet.get("chong_rung", True), khung=khung, net_cao=bool(duyet.get("net_cao")), thu_tu=duyet.get("thu_tu"))
        if khung == "ngang":
            anh_bia(kho, viec, bang, duyet, can, tam)
        tien(kho, viec, ten, "đẩy vlog lên kho")
        kho.ghi(f"viec/{viec}/ra/{khung}.mp4", tep=ra)
    tien(kho, viec, ten, "xong", **kq)


def xong(viec):
    kho = mo_kho()
    co = [k for k in ("ngang", "doc") if f"{k}.mp4" in kho.liet_ke(f"viec/{viec}/ra")]
    if not co:
        trang_thai(kho, viec, "loi", loi="Dựng không ra được file nào.")
        return
    trang_thai(kho, viec, "xong", ra=co)
    den, web = os.environ.get("VLOG_EMAIL_BAO"), os.environ.get("VLOG_WEB", "")
    if den and hasattr(kho, "gui_email"):
        try:
            kho.gui_email(den, "Vlog đã dựng xong", f"Vlog của bạn đã dựng xong.\n{web}/vlog/{viec}\n")
        except Exception as e:
            print("email: bỏ qua (", type(e).__name__, ")")


def san_sang(kho, viec):
    """Tạo sẵn mọi thư mục con của việc, trước khi các thợ chạy song song (Drive cho phép trùng tên)."""
    kho.tao_muc(*(f"viec/{viec}/{m}" for m in ("tien", "pt", "anh", "xem", "ra")))
    time.sleep(3)       # chờ Drive kịp thấy thư mục mới ở mọi nơi


def chay(viec, pha):
    """Chạy cả pha trên máy này. Mỗi video (hoặc mỗi khung) là một thợ riêng, tối đa 3 thợ cùng lúc."""
    kho = mo_kho()
    trang_thai(kho, viec, "phan_tich" if pha == "phan-tich" else "dung")
    san_sang(kho, viec)
    me = [sys.executable, os.path.join(DAY, "tho.py")]
    if pha == "phan-tich":
        n = len(doc_json(kho, f"viec/{viec}/viec.json")["video"])
        lenh = [me + ["phan-tich", viec, str(i)] for i in range(n)]
    else:
        lenh = [me + ["dung", viec, k] for k in ("ngang", "doc")]
    with cf.ThreadPoolExecutor(3) as nhom:
        kq = list(nhom.map(lambda c: subprocess.run(c, capture_output=True, text=True), lenh))
    loi = [r.stderr.strip().split("\n")[-1][:300] for r in kq if r.returncode]
    if pha == "phan-tich":
        gop(viec)
    else:
        xong(viec)
    if loi and len(loi) == len(lenh):
        trang_thai(kho, viec, "loi", loi=loi[0])


def don():
    kho = mo_kho()
    n = 0
    for viec in kho.liet_ke("viec"):
        tt = doc_json(kho, f"viec/{viec}/trang_thai.json")
        if tt and time.time() - tt.get("luc", 0) > HAN_XOA and re.fullmatch(r"[a-f0-9]{16}", viec):
            kho.xoa(f"viec/{viec}")
            n += 1
    print("đã xoá", n, "việc cũ")


def main():
    a = sys.argv[1:]
    if a and a[0] == "don":
        return don()
    if len(a) < 2 or not re.fullmatch(r"[a-f0-9]{16}", a[1]):
        sys.exit("Mã việc không hợp lệ.")
    lenh, viec = a[0], a[1]
    try:
        if lenh == "dem":
            san_sang(mo_kho(), viec)
            print(json.dumps(list(range(len(doc_json(mo_kho(), f"viec/{viec}/viec.json")["video"])))))
        elif lenh == "phan-tich":
            phan_tich_mot(viec, int(a[2]))
        elif lenh == "gop":
            gop(viec)
        elif lenh == "dung" and a[2] in ("ngang", "doc"):
            dung_mot(viec, a[2])
        elif lenh == "xong":
            xong(viec)
        elif lenh == "chay" and a[2] in ("phan-tich", "dung"):
            chay(viec, a[2])
        else:
            sys.exit("Lệnh không hợp lệ.")
    except Exception as e:
        if os.environ.get("GITHUB_ACTIONS"):      # nhật ký GitHub là công khai: chỉ in loại lỗi
            ten = f"v{a[2]}" if lenh == "phan-tich" else f"dung_{a[2]}" if lenh == "dung" else lenh
            try:
                tien(mo_kho(), viec, ten, "lỗi", loi=str(e)[:300])
            except Exception:
                pass
            sys.exit(f"Lỗi: {type(e).__name__}")
        raise


if __name__ == "__main__":
    main()

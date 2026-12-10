#!/usr/bin/env python3
"""Web dựng vlog chạy ngay trên máy: python3 may_chu.py  ->  http://localhost:3458

Video chỉ nằm trong thư mục du-an/ của máy này. Không gửi gì ra ngoài.
"""
import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from urllib.parse import unquote
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

GOC = os.path.dirname(os.path.abspath(__file__))
KHO = os.path.join(GOC, "du-an")
CONG = int(os.environ.get("CONG", 3458))
TRAN_GB, TRAN_PHUT = 3.0, 20.0            # giới hạn mỗi dự án
XOA_SAU_NGAY = float(os.environ.get("XOA_SAU_NGAY", 3))
DUOI = (".mov", ".mp4", ".m4v", ".mkv")
khoa_viec = threading.Lock()              # mỗi lúc chỉ chạy một việc nặng


def duong(da, *p):
    if not re.fullmatch(r"[0-9a-f]{12}", da):
        raise ValueError("mã dự án sai")
    return os.path.join(KHO, da, *p)


def doc(da, ten="trang_thai.json"):
    with open(duong(da, ten)) as f:
        return json.load(f)


def ghi(da, d, ten="trang_thai.json"):
    tam = duong(da, ten + ".tam")
    with open(tam, "w") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(tam, duong(da, ten))


def cap_nhat(da, **k):
    d = doc(da)
    d.update(k)
    ghi(da, d)


def ds_goc(da):
    p = duong(da, "goc")
    return sorted(f for f in os.listdir(p) if f.lower().endswith(DUOI)) if os.path.isdir(p) else []


def viec_phan_tich(da):
    from phan_tich import phan_tich, thong_tin
    from de_xuat import de_xuat, ai_xem_loi
    with khoa_viec:
        try:
            teps = ds_goc(da)
            tong = sum(thong_tin(duong(da, "goc", t))["dai"] for t in teps)
            if tong > TRAN_PHUT * 60:
                raise RuntimeError(f"Tổng {tong / 60:.1f} phút, vượt giới hạn {TRAN_PHUT:.0f} phút mỗi dự án.")
            os.makedirs(duong(da, "nho"), exist_ok=True)
            bang = {"video": []}
            for i, t in enumerate(teps):
                goc, nho = duong(da, "goc", t), duong(da, "nho", f"{i}.mp4")
                cap_nhat(da, tien_trinh=f"Video {i + 1}/{len(teps)}: tạo bản nhỏ", phan_tram=int(100 * i / len(teps)))
                r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", goc, "-vf", "scale=-2:360,fps=30", "-c:v", "libx264",
                                    "-preset", "veryfast", "-crf", "28", "-c:a", "aac", "-ac", "1", "-b:a", "64k",
                                    "-movflags", "+faststart", nho], capture_output=True, text=True)
                if r.returncode:
                    raise RuntimeError(f"Không đọc được {t}")
                tt = thong_tin(goc)
                v = phan_tich(nho, bao=lambda s, i=i: cap_nhat(da, tien_trinh=f"Video {i + 1}/{len(teps)}: {s}"))
                v.update(tep=goc, ten=t, rong=tt["rong"], cao=tt["cao"], co_tieng=tt["co_tieng"])
                for k in v["canh"]:                        # ảnh nhỏ cho từng cảnh
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{(k['tu'] + k['den']) / 2:.2f}", "-i", nho,
                                    "-frames:v", "1", "-vf", "scale=-2:180", duong(da, "nho", f"{i}_{k['id']}.jpg")])
                bang["video"].append(v)
            de_xuat(bang, doc(da).get("dai_muon"))
            if doc(da).get("ai_loi"):            # chỉ khi người dùng bật: gửi LỜI CHÉP cho AI ngoài
                cap_nhat(da, tien_trinh="AI đọc lời chép", ai_cat=ai_xem_loi(bang))
            ghi(da, bang, "bang_canh.json")
            cap_nhat(da, buoc="cho_duyet", tien_trinh="", phan_tram=100)
        except Exception as e:
            cap_nhat(da, buoc="loi", tien_trinh=str(e)[:300])


def viec_dung(da, phu_de, chong_rung=True):
    from dung import dung
    with khoa_viec:
        try:
            os.makedirs(duong(da, "ra"), exist_ok=True)
            nhac = next((duong(da, "nhac", f) for f in sorted(os.listdir(duong(da, "nhac")))), None) \
                if os.path.isdir(duong(da, "nhac")) else None

            def bao(s):
                m = re.search(r"(\d+)/(\d+)", s)
                cap_nhat(da, tien_trinh=s, phan_tram=int(100 * int(m[1]) / int(m[2])) if m else 0)
            kq = dung(doc(da, "bang_canh.json"), duong(da, "ra", "vlog.mp4"), bao=bao, phu_de=phu_de, nhac=nhac, chong_rung=chong_rung)
            cap_nhat(da, buoc="xong", tien_trinh="", phan_tram=100, ket_qua=kq, xong_luc=time.time())
        except Exception as e:
            cap_nhat(da, buoc="loi", tien_trinh=str(e)[:300])


def xoa_goc(da):
    for th in ("goc", "nhac"):
        shutil.rmtree(duong(da, th), ignore_errors=True)
    cap_nhat(da, da_xoa_goc=True)


def don_dep():
    """Tự xoá video gốc sau XOA_SAU_NGAY ngày kể từ khi dựng xong."""
    while True:
        for da in os.listdir(KHO) if os.path.isdir(KHO) else []:
            try:
                d = doc(da)
                if d.get("xong_luc") and not d.get("da_xoa_goc") and time.time() - d["xong_luc"] > XOA_SAU_NGAY * 86400:
                    xoa_goc(da)
            except Exception:
                pass
        time.sleep(3600)


def tom_tat(da):
    d = doc(da)
    d["id"] = da
    d["tep"] = [{"ten": t, "mb": round(os.path.getsize(duong(da, "goc", t)) / 1e6, 1)} for t in ds_goc(da)]
    d["nhac"] = (os.listdir(duong(da, "nhac")) or [None])[0] if os.path.isdir(duong(da, "nhac")) else None
    return d


class XuLy(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def tra(self, d, ma=200):
        b = json.dumps(d, ensure_ascii=False).encode()
        self.send_response(ma)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def tra_tep(self, p, loai):
        if not os.path.isfile(p):
            return self.tra({"loi": "không có"}, 404)
        n = os.path.getsize(p)
        a, b = 0, n - 1
        m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if m and (m[1] or m[2]):
            a = int(m[1]) if m[1] else n - int(m[2])
            b = min(int(m[2]), n - 1) if m[1] and m[2] else n - 1
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {a}-{b}/{n}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", loai)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(b - a + 1))
        self.end_headers()
        with open(p, "rb") as f:
            f.seek(a)
            con = b - a + 1
            try:
                while con > 0:
                    buf = f.read(min(1 << 20, con))
                    if not buf:
                        break
                    self.wfile.write(buf)
                    con -= len(buf)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def than(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def do_GET(self):
        try:
            p = self.path.split("?")[0].strip("/").split("/")
            if p == [""]:
                return self.tra_tep(os.path.join(GOC, "giao_dien.html"), "text/html; charset=utf-8")
            if p == ["api", "du-an"]:
                ds = [tom_tat(d) for d in os.listdir(KHO) if os.path.isfile(os.path.join(KHO, d, "trang_thai.json"))]
                return self.tra(sorted(ds, key=lambda d: -d["tao_luc"]))
            if p[:2] == ["api", "du-an"] and len(p) == 3:
                d = tom_tat(p[2])
                if os.path.isfile(duong(p[2], "bang_canh.json")):
                    bang = doc(p[2], "bang_canh.json")
                    for v in bang["video"]:
                        v.pop("tep", None)
                        for k in v["canh"]:
                            k.pop("dau", None)
                    d["bang"] = bang
                return self.tra(d)
            if p[0] == "tep" and len(p) == 4 and p[2] in ("nho", "ra") and re.fullmatch(r"[\w.]+", p[3]):
                return self.tra_tep(duong(p[1], p[2], p[3]), "image/jpeg" if p[3].endswith(".jpg") else "video/mp4")
            self.tra({"loi": "không có"}, 404)
        except (ValueError, FileNotFoundError) as e:
            self.tra({"loi": str(e)}, 404)

    def do_POST(self):
        try:
            p = self.path.strip("/").split("/")
            d = self.than()
            if p == ["api", "du-an"]:
                da = uuid.uuid4().hex[:12]
                os.makedirs(duong(da, "goc"))
                ghi(da, {"ten": str(d.get("ten") or "Vlog mới")[:80], "buoc": "moi", "tao_luc": time.time()})
                return self.tra({"id": da})
            da, viec = p[2], p[3]
            if viec == "phan-tich":
                if not ds_goc(da):
                    return self.tra({"loi": "Chưa có video nào."}, 400)
                cap_nhat(da, buoc="dang_phan_tich", tien_trinh="Đang chờ", phan_tram=0, dai_muon=d.get("dai_muon"), ai_loi=bool(d.get("ai_loi")))
                threading.Thread(target=viec_phan_tich, args=(da,), daemon=True).start()
            elif viec == "duyet":            # đổi quyết định một cảnh: duyet = "giu" | "cat" | None (theo đề xuất)
                bang = doc(da, "bang_canh.json")
                k = bang["video"][int(d["video"])]["canh"][int(d["canh"])]
                if "duyet" in d:
                    k["duyet"] = d["duyet"] if d["duyet"] in ("giu", "cat") else None
                if "bo_cat_trong" in d:
                    k["bo_cat_trong"] = bool(d["bo_cat_trong"])
                ghi(da, bang, "bang_canh.json")
            elif viec == "dung":
                cap_nhat(da, buoc="dang_dung", tien_trinh="Đang chờ", phan_tram=0)
                threading.Thread(target=viec_dung, args=(da, bool(d.get("phu_de")), d.get("chong_rung", True) is not False), daemon=True).start()
            else:
                return self.tra({"loi": "không có"}, 404)
            self.tra({"ok": True})
        except (ValueError, KeyError, IndexError, FileNotFoundError) as e:
            self.tra({"loi": str(e)}, 400)

    def do_PUT(self):
        """Tải một file lên: PUT /api/du-an/<id>/tep/<tên> (video) hoặc /nhac/<tên>."""
        try:
            p = self.path.strip("/").split("/")
            da, loai = p[2], p[3]
            ten = re.sub(r"[^\w.\-]", "_", os.path.basename(unquote(p[4])))[:120]
            n = int(self.headers.get("Content-Length", 0))
            th = duong(da, "goc" if loai == "tep" else "nhac")
            if loai == "tep" and not ten.lower().endswith(DUOI):
                self.rfile.read(n)
                return self.tra({"loi": "Chỉ nhận mov, mp4, m4v, mkv."}, 400)
            da_co = sum(os.path.getsize(os.path.join(th, f)) for f in os.listdir(th)) if os.path.isdir(th) else 0
            if loai == "tep" and da_co + n > TRAN_GB * 1e9:
                self.close_connection = True
                return self.tra({"loi": f"Vượt giới hạn {TRAN_GB:.0f} GB mỗi dự án."}, 413)
            if loai == "nhac":
                shutil.rmtree(th, ignore_errors=True)
            os.makedirs(th, exist_ok=True)
            with open(os.path.join(th, ten), "wb") as f:
                while n > 0:
                    buf = self.rfile.read(min(1 << 20, n))
                    if not buf:
                        break
                    f.write(buf)
                    n -= len(buf)
            self.tra({"ok": True})
        except (ValueError, IndexError, FileNotFoundError) as e:
            self.tra({"loi": str(e)}, 400)

    def do_DELETE(self):
        try:
            p = self.path.strip("/").split("/")
            da = p[2]
            if len(p) == 4 and p[3] == "goc":
                xoa_goc(da)
            elif len(p) == 5 and p[3] == "tep":
                os.remove(duong(da, "goc", os.path.basename(unquote(p[4]))))
            elif len(p) == 3:
                shutil.rmtree(duong(da))
            self.tra({"ok": True})
        except (ValueError, FileNotFoundError) as e:
            self.tra({"loi": str(e)}, 400)


if __name__ == "__main__":
    os.makedirs(KHO, exist_ok=True)
    os.chdir(GOC)
    threading.Thread(target=don_dep, daemon=True).start()
    print(f"Mở http://localhost:{CONG}")
    ThreadingHTTPServer(("127.0.0.1", CONG), XuLy).serve_forever()

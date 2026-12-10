#!/usr/bin/env python3
"""Kho lưu của web dựng vlog. Hai loại, cùng cách gọi:
- KhoDrive: Google Drive (bản chạy thật).  - KhoThuMuc: một thư mục trên máy (để thử).
Ba thư mục gốc: "Video gốc" (bạn tải lên), "Nhạc nền", "Vlog web" (web tự ghi: việc, bản xem thử, vlog)."""
import json
import os
import shutil
import urllib.error
import urllib.parse
import urllib.request

GOC, NHAC, WEB = "Video gốc", "Nhạc nền", "Vlog web"
DUOI_VIDEO = (".mov", ".mp4", ".m4v", ".mkv")
DUOI_NHAC = (".mp3", ".m4a", ".wav", ".aac")


try:  # Python tải từ python.org trên Mac không có sẵn chứng chỉ gốc
    import ssl
    import certifi
    urllib.request.install_opener(urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=certifi.where()))))
except ImportError:
    pass


class KhoThuMuc:
    def __init__(self, goc):
        self.goc = goc
        for t in (GOC, NHAC, WEB):
            os.makedirs(os.path.join(goc, t), exist_ok=True)

    def _p(self, duong):
        p = os.path.normpath(os.path.join(self.goc, WEB, duong))
        if not p.startswith(os.path.join(self.goc, WEB)):
            raise ValueError("đường dẫn ngoài kho")
        return p

    def tai_nguon(self, ma, dich, nhac=False):
        nguon = os.path.join(self.goc, NHAC if nhac else GOC, os.path.basename(ma))
        shutil.copyfile(nguon, dich)

    def doc(self, duong):
        try:
            return open(self._p(duong), "rb").read()
        except FileNotFoundError:
            return None

    def ghi(self, duong, du_lieu=None, tep=None):
        p = self._p(duong)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if tep:
            shutil.copyfile(tep, p + ".tam")
        else:
            open(p + ".tam", "wb").write(du_lieu)
        os.replace(p + ".tam", p)

    def tai(self, duong, dich):
        shutil.copyfile(self._p(duong), dich)

    def liet_ke(self, duong):
        try:
            return sorted(os.listdir(self._p(duong)))
        except FileNotFoundError:
            return []

    def tao_muc(self, *duong):
        """Tạo sẵn thư mục trước khi nhiều thợ cùng ghi, để không ai tạo trùng."""
        pass

    def xoa(self, duong):
        shutil.rmtree(self._p(duong), ignore_errors=True)


class KhoDrive:
    API = "https://www.googleapis.com/drive/v3"
    TAI_LEN = "https://www.googleapis.com/upload/drive/v3"

    def __init__(self, ma_khach, bi_mat, lam_moi):
        self._xin = urllib.parse.urlencode({"client_id": ma_khach, "client_secret": bi_mat, "refresh_token": lam_moi,
                                            "grant_type": "refresh_token"}).encode()
        self._the, self._muc = None, {}

    def _goi(self, url, data=None, cach=None, dau=None, tho=False):
        if self._the is None:
            self._the = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", self._xin))["access_token"]
        rq = urllib.request.Request(url, data=data, method=cach, headers={"Authorization": "Bearer " + self._the, **(dau or {})})
        try:
            r = urllib.request.urlopen(rq, timeout=600)
        except urllib.error.HTTPError as e:
            if e.code == 401:                 # thẻ hết hạn giữa chừng: xin lại một lần
                self._the = None
                return self._goi(url, data, cach, dau, tho)
            raise RuntimeError(f"Drive lỗi {e.code}") from None      # không in đường dẫn hay tên file
        return r if tho else json.load(r) if r.status != 204 else None

    def _tim(self, ten, cha, la_muc=None):
        q = f"name = '{ten.replace(chr(39), chr(92) + chr(39))}' and '{cha}' in parents and trashed = false"
        if la_muc is not None:
            q += " and mimeType " + ("=" if la_muc else "!=") + " 'application/vnd.google-apps.folder'"
        # Nhiều thợ chạy cùng lúc có thể tạo trùng tên: mọi bên cùng chọn bản tạo sớm nhất để không lệch nhau.
        ds = self._goi(f"{self.API}/files?" + urllib.parse.urlencode(
            {"q": q, "fields": "files(id,createdTime)", "pageSize": 20}))["files"]
        return min(ds, key=lambda f: (f["createdTime"], f["id"]))["id"] if ds else None

    def _thu_muc(self, duong, tao=True):
        """Mã thư mục theo đường dẫn tính từ gốc Drive; tạo nếu chưa có."""
        if duong in self._muc:
            return self._muc[duong]
        cha = "root"
        for i, ten in enumerate(p for p in duong.split("/") if p):
            khoa = "/".join(duong.split("/")[:i + 1])
            ma = self._muc.get(khoa) or self._tim(ten, cha, True)
            if not ma:
                if not tao:
                    return None
                ma = self._goi(f"{self.API}/files?fields=id", json.dumps(
                    {"name": ten, "parents": [cha], "mimeType": "application/vnd.google-apps.folder"}).encode(),
                    dau={"Content-Type": "application/json"})["id"]
            self._muc[khoa] = cha = ma
        return cha

    def _tai_ve(self, ma, dich):
        r = self._goi(f"{self.API}/files/{ma}?alt=media", tho=True)
        with open(dich, "wb") as f:
            shutil.copyfileobj(r, f, 4 << 20)

    def tai_nguon(self, ma, dich, nhac=False):
        self._tai_ve(ma, dich)

    def _tep(self, duong, tao_muc=False):
        muc, ten = os.path.split(duong)
        cha = self._thu_muc(f"{WEB}/{muc}".rstrip("/"), tao_muc)
        return cha, ten, (self._tim(ten, cha, False) if cha else None)

    def doc(self, duong):
        _, _, ma = self._tep(duong)
        return self._goi(f"{self.API}/files/{ma}?alt=media", tho=True).read() if ma else None

    def ghi(self, duong, du_lieu=None, tep=None):
        cha, ten, ma = self._tep(duong, True)
        dai = os.path.getsize(tep) if tep else len(du_lieu)
        if ma:      # ghi đè nội dung file đã có
            url, cach, mo_ta = f"{self.TAI_LEN}/files/{ma}?uploadType=resumable", "PATCH", {}
        else:
            url, cach, mo_ta = f"{self.TAI_LEN}/files?uploadType=resumable", "POST", {"name": ten, "parents": [cha]}
        r = self._goi(url, json.dumps(mo_ta).encode(), cach, {"Content-Type": "application/json; charset=UTF-8",
                                                               "X-Upload-Content-Length": str(dai)}, tho=True)
        than = open(tep, "rb") if tep else du_lieu
        try:
            self._goi(r.headers["Location"], than, "PUT", {"Content-Length": str(dai)}, tho=True)
        finally:
            if tep:
                than.close()

    def tai(self, duong, dich):
        _, _, ma = self._tep(duong)
        if not ma:
            raise FileNotFoundError(duong)
        self._tai_ve(ma, dich)

    def liet_ke(self, duong):
        cha = self._thu_muc(f"{WEB}/{duong}".rstrip("/"), False)
        if not cha:
            return []
        q = urllib.parse.urlencode({"q": f"'{cha}' in parents and trashed = false", "fields": "files(name)", "pageSize": 1000})
        return sorted(f["name"] for f in self._goi(f"{self.API}/files?{q}")["files"])


    def tao_muc(self, *duong):
        """Tạo sẵn thư mục trước khi nhiều thợ cùng ghi, để không ai tạo trùng."""
        for d in duong:
            self._thu_muc(f"{WEB}/{d}")

    def xoa(self, duong):
        ma = self._thu_muc(f"{WEB}/{duong}".rstrip("/"), False)
        if ma:
            self._goi(f"{self.API}/files/{ma}", cach="DELETE", tho=True)      # xoá hẳn, không qua thùng rác
            self._muc = {k: v for k, v in self._muc.items() if not k.startswith(f"{WEB}/{duong}")}

    def gui_email(self, den, tieu_de, noi_dung):
        import base64
        from email.message import EmailMessage
        m = EmailMessage()
        m["To"], m["Subject"] = den, tieu_de
        m.set_content(noi_dung)
        self._goi("https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
                  json.dumps({"raw": base64.urlsafe_b64encode(m.as_bytes()).decode()}).encode(),
                  dau={"Content-Type": "application/json"})


def mo_kho():
    if os.environ.get("VLOG_KHO_THU_MUC"):
        return KhoThuMuc(os.environ["VLOG_KHO_THU_MUC"])
    e = os.environ
    return KhoDrive(e["GDRIVE_CLIENT_ID"], e["GDRIVE_CLIENT_SECRET"], e["GDRIVE_REFRESH_TOKEN"])


def doc_json(kho, duong, mac_dinh=None):
    d = kho.doc(duong)
    return json.loads(d) if d else mac_dinh


def ghi_json(kho, duong, x):
    kho.ghi(duong, json.dumps(x, ensure_ascii=False).encode())

#!/usr/bin/env python3
"""Lấy khoá vào Google Drive cho web dựng vlog. Chạy một lần trên máy của bạn:

    python3 lay-khoa-drive.py

Bạn dán Client ID và Client secret (lấy ở Google Cloud), trình duyệt mở ra, bạn chọn Gmail của web vlog và bấm Cho phép.
Khoá được ghi thẳng vào web/.env.local (file này không lên GitHub), không in ra màn hình."""
import getpass
import http.server
import json
import os
import secrets
import ssl
import urllib.parse
import urllib.request
import webbrowser

CONG = 8765
QUYEN = "https://www.googleapis.com/auth/drive"
TEP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", ".env.local")


def ghi(moi):
    cu = [d for d in (open(TEP).read().splitlines() if os.path.exists(TEP) else []) if d.split("=")[0] not in moi]
    with open(TEP, "w") as f:
        f.write("\n".join(cu + [f"{k}={v}" for k, v in moi.items()]) + "\n")
    os.chmod(TEP, 0o600)


def main():
    try:
        import certifi
        ngu_canh = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ngu_canh = ssl.create_default_context()
    da_co = dict(d.split("=", 1) for d in (open(TEP).read().splitlines() if os.path.exists(TEP) else []) if "=" in d)
    ma_khach = da_co.get("GDRIVE_CLIENT_ID") or input("Client ID: ").strip()
    bi_mat = da_co.get("GDRIVE_CLIENT_SECRET") or getpass.getpass("Client secret (gõ hoặc dán, không hiện chữ): ").strip()
    ghi({"GDRIVE_CLIENT_ID": ma_khach, "GDRIVE_CLIENT_SECRET": bi_mat})
    ve, dau = f"http://127.0.0.1:{CONG}", secrets.token_urlsafe(16)
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": ma_khach, "redirect_uri": ve, "response_type": "code", "scope": QUYEN,
        "access_type": "offline", "prompt": "consent", "state": dau})
    nhan = {}

    class Nghe(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get("state", [""])[0] == dau:
                nhan.update({k: v[0] for k, v in q.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("<h2>Xong. Bạn đóng trang này được rồi.</h2>".encode())

        def log_message(self, *a):
            pass

    may = http.server.HTTPServer(("127.0.0.1", CONG), Nghe)
    print("Đang mở trình duyệt. Chọn Gmail của web vlog rồi bấm Cho phép.")
    webbrowser.open(url)
    while not nhan:
        may.handle_request()
    if "code" not in nhan:
        raise SystemExit("Google không cấp quyền: " + nhan.get("error", "không rõ"))
    r = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", urllib.parse.urlencode({
        "code": nhan["code"], "client_id": ma_khach, "client_secret": bi_mat, "redirect_uri": ve,
        "grant_type": "authorization_code"}).encode(), context=ngu_canh))
    if "refresh_token" not in r:
        raise SystemExit("Google không trả khoá lâu dài. Chạy lại lệnh này.")
    ghi({"GDRIVE_REFRESH_TOKEN": r["refresh_token"]})
    print("Đã ghi khoá vào web/.env.local. Báo lại là xong.")


if __name__ == "__main__":
    main()

"""Năm AI nhỏ, mỗi AI một việc, chạy cùng lúc sau khi phân tích xong (tho.py gop gọi chay_ca_nam).

  phu_de    đọc lại lời chép, sửa chữ nghe sai, thêm dấu câu          -> canh["loi_ai"]
  chon_canh đọc lời và mô tả hình, gợi ý cảnh trùng ý hoặc thừa       -> canh["ai_bo"] (chỉ gợi ý, người dùng quyết)
  tieu_de   đặt tiêu đề, viết caption, hashtag                        -> bang["ai"]["tieu_de" | "caption" | "hashtag"]
  anh_bia   nhìn khung hình các cảnh, chọn một cảnh làm ảnh bìa       -> bang["ai"]["bia"] = {"vi", "id"}
  nhac      đọc không khí vlog, chọn một bài trong thư mục Nhạc nền   -> bang["ai"]["nhac"] = tên file

AI nào lỗi hoặc hết lượt thì bỏ qua AI đó, web vẫn chạy. Không AI nào tự xoá cảnh."""
import base64
import concurrent.futures as cf
import io
import json
import os
import time
import urllib.request

MO_HINH = "gemini-3.5-flash-lite"


def _goi(phan, khoa, lan_thu=3):
    """Gọi Gemini, trả về JSON đã đọc. Lỗi tạm (503, 429) thì chờ rồi thử lại."""
    try:
        import certifi, ssl
        ngu_canh = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ngu_canh = None
    body = json.dumps({"contents": [{"parts": phan}],
                       "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}).encode()
    rq = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MO_HINH}:generateContent",
                                data=body, headers={"Content-Type": "application/json", "x-goog-api-key": khoa})
    for lan in range(lan_thu):
        try:
            r = json.loads(urllib.request.urlopen(rq, timeout=90, context=ngu_canh).read())
            return json.loads(r["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e:
            cuoi = e
            time.sleep(8 * (lan + 1))
    raise cuoi


def _canh_chinh(bang):
    """Các cảnh đang nằm ở khay Vào vlog, theo thứ tự video."""
    return [(vi, k) for vi, v in enumerate(bang["video"]) for k in v["canh"] if k.get("khay") == "chinh"]


def _tom_tat(bang, gioi_han=120):
    """Một dòng cho mỗi cảnh chính: số, video, độ dài, mô tả hình, lời nói. Không có tên file."""
    ds = []
    for i, (vi, k) in enumerate(_canh_chinh(bang)[:gioi_han]):
        loi = k.get("loi_ai") or k.get("loi") or ""
        ds.append(f"{i}. [video {vi + 1}, dài {k['den'] - k['tu']:.0f}s]"
                  + (f" hình: {k['mo_ta']}" if k.get("mo_ta") else " (chưa có mô tả hình, đừng bỏ cảnh này vì hình)")
                  + (f" | lời: {loi}" if k["loai"] == "loi" and not k.get("ngon_ngu") else ""))
    return "\n".join(ds)


def phu_de(bang, khoa):
    cau = [k for v in bang["video"] for k in v["canh"] if k["loai"] == "loi" and not k.get("ngon_ngu") and k.get("loi")]
    n = 0
    for bd in range(0, len(cau), 60):
        nhom = cau[bd:bd + 60]
        ds = "\n".join(f"{i}. {k['loi']}" for i, k in enumerate(nhom))
        kq = _goi([{"text":
                    "Đây là lời do máy chép từ video tiếng Việt, có chữ nghe sai. Sửa từng câu: chữ sai chính tả, chữ nghe nhầm "
                    "(đoán theo nghĩa cả đoạn), viết hoa tên riêng, dấu câu. KHÔNG viết lại câu, không thêm bớt ý, "
                    "giữ đúng số từ nếu được. Câu đã đúng thì không đưa vào. "
                    "Trả về JSON: [{\"so\": số thứ tự, \"sua\": \"câu đã sửa\"}]\n\n" + ds}], khoa)
        for x in kq:
            try:
                k, moi = nhom[int(x["so"])], " ".join(str(x["sua"]).split())
            except (KeyError, ValueError, IndexError, TypeError):
                continue
            # chỉ nhận bản sửa có độ dài gần bản gốc: AI viết lại cả câu thì bỏ
            if moi and moi != k["loi"] and 0.7 <= len(moi.split()) / max(len(k["loi"].split()), 1) <= 1.3:
                k["loi_ai"] = moi
                n += 1
    return f"sửa {n} câu"


def chon_canh(bang, khoa):
    ds = _canh_chinh(bang)
    if len(ds) < 4:
        return "ít cảnh, không gợi ý"
    kq = _goi([{"text":
                "Đây là các cảnh sẽ vào một vlog gia đình, theo đúng thứ tự. Chỉ ra cảnh NÊN BỎ vì: lặp lại ý hoặc hình của "
                "cảnh ngay trước, nói dở bỏ lửng, lời nhắc quay phim (ví dụ 'quay chưa'), hình không có gì đáng xem. "
                "Cảnh có người nói trọn ý, cảnh có cảm xúc, cảnh mở đầu và kết thúc thì GIỮ. Không chắc thì không đưa vào. "
                "Không bỏ quá một phần tư số cảnh. Lý do viết tiếng Việt có dấu, dưới 12 từ. "
                "Trả về JSON: [{\"so\": số thứ tự, \"ly_do\": \"...\"}]\n\n" + _tom_tat(bang)}], khoa)
    n = 0
    for x in kq[:max(1, len(ds) // 4)]:
        try:
            _, k = ds[int(x["so"])]
        except (KeyError, ValueError, IndexError, TypeError):
            continue
        k["ai_bo"] = str(x.get("ly_do", ""))[:90]
        n += 1
    return f"gợi ý bỏ {n} cảnh"


def tieu_de(bang, khoa):
    kq = _goi([{"text":
                "Đây là các cảnh của một vlog gia đình người Việt. Viết: tieu_de (dưới 60 ký tự, nói đúng việc trong video, "
                "không giật gân), caption (2 đến 3 câu, giọng kể tự nhiên như người trong nhà viết, không sáo rỗng, không emoji), "
                "hashtag (5 từ khoá viết liền không dấu, không có dấu #). tieu_de và caption viết tiếng Việt CÓ DẤU đầy đủ. Chỉ dùng điều có trong các cảnh, không bịa địa danh hay tên người. "
                "Trả về JSON: {\"tieu_de\": \"...\", \"caption\": \"...\", \"hashtag\": [\"...\"]}\n\n" + _tom_tat(bang)}], khoa)
    bang["ai"].update({"tieu_de": str(kq.get("tieu_de", ""))[:90], "caption": str(kq.get("caption", ""))[:600],
                       "hashtag": [str(h).lstrip("#").replace(" ", "")[:30] for h in kq.get("hashtag", [])][:8]})
    return "có tiêu đề và caption"


def anh_bia(bang, khoa, luoi):
    """luoi: {số video: bytes ảnh lưới}. Cắt ô của từng cảnh chính, gửi tối đa 40 ô, AI chọn một."""
    from PIL import Image
    ds = [(vi, k) for vi, k in _canh_chinh(bang) if bang["video"][vi]["so"] in luoi]
    if not ds:
        return "không có khung hình"
    ds = ds[::max(1, -(-len(ds) // 40))][:40]
    mo, phan = {}, [{"text":
                     "Mỗi ảnh là một cảnh của vlog gia đình. Chọn MỘT ảnh làm ảnh bìa: rõ nét, đủ sáng, có người hoặc cảnh đẹp, "
                     "nhìn là muốn xem. Tránh ảnh nhoè, ảnh toàn chữ, ảnh người nhắm mắt. "
                     "Trả về JSON: {\"so\": số thứ tự ảnh tính từ 0, \"ly_do\": \"dưới 12 từ, tiếng Việt có dấu\"}"}]
    for vi, k in ds:
        v = bang["video"][vi]
        if v["so"] not in mo:
            mo[v["so"]] = Image.open(io.BytesIO(luoi[v["so"]]))
        o, n = v["o_anh"], v["canh"].index(k)
        x, y = (n % o["cot"]) * o["rong"], (n // o["cot"]) * o["cao"]
        tam = io.BytesIO()
        mo[v["so"]].crop((x, y, x + o["rong"], y + o["cao"])).save(tam, "JPEG", quality=80)
        phan.append({"text": f"Ảnh số {len(phan) // 2}:"})     # ghi số trước từng ảnh để AI không đếm lệch
        phan.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(tam.getvalue()).decode()}})
    kq = _goi(phan, khoa)
    vi, k = ds[max(0, min(len(ds) - 1, int(kq.get("so", 0))))]
    bang["ai"]["bia"] = {"vi": vi, "id": k["id"], "ly_do": str(kq.get("ly_do", ""))[:90]}
    return "đã chọn ảnh bìa"


def nhac(bang, khoa, ds_nhac):
    if not ds_nhac:
        return "thư mục Nhạc nền trống"
    if len(ds_nhac) == 1:
        bang["ai"]["nhac"] = ds_nhac[0]
        return "chỉ có một bài"
    kq = _goi([{"text":
                "Đây là các cảnh của một vlog gia đình và danh sách tên file nhạc nền. Chỉ biết tên file, không nghe được nhạc. "
                "Chọn một bài có tên hợp không khí vlog nhất. Không tên nào gợi ý được gì thì chọn bài đầu. "
                "Trả về JSON: {\"so\": số thứ tự bài, \"ly_do\": \"dưới 12 từ\"}\n\nCẢNH:\n" + _tom_tat(bang, 40)
                + "\n\nNHẠC:\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(ds_nhac[:50]))}], khoa)
    bang["ai"]["nhac"] = ds_nhac[max(0, min(len(ds_nhac) - 1, int(kq.get("so", 0))))]
    return "đã chọn nhạc"


def chay_ca_nam(bang, luoi=None, ds_nhac=None, khoa=None, bao=None):
    """Chạy 5 AI cùng lúc. Trả về {tên AI: kết quả hoặc 'lỗi ...'} và ghi vào bang["ai"]["viec"]."""
    khoa = khoa or os.environ.get("GEMINI_API_KEY")
    bang.setdefault("ai", {})
    if not khoa:
        bang["ai"]["viec"] = {}
        return {}
    # phu_de chạy trước một nhịp để tieu_de và chon_canh đọc được lời đã sửa; ba AI còn lại không phụ thuộc
    viec = {"phu_de": lambda: phu_de(bang, khoa), "anh_bia": lambda: anh_bia(bang, khoa, luoi or {}),
            "nhac": lambda: nhac(bang, khoa, ds_nhac or [])}
    sau = {"chon_canh": lambda: chon_canh(bang, khoa), "tieu_de": lambda: tieu_de(bang, khoa)}
    kq, xong = {}, [0]

    def chay(ten, ham):
        try:
            kq[ten] = ham()
        except Exception as e:
            kq[ten] = f"lỗi ({type(e).__name__})"
        xong[0] += 1
        if bao:
            bao(f"AI xong {xong[0]}/5")

    with cf.ThreadPoolExecutor(5) as nhom:
        dau = {ten: nhom.submit(chay, ten, ham) for ten, ham in viec.items()}
        dau["phu_de"].result()
        for ten, ham in sau.items():
            nhom.submit(chay, ten, ham)
    bang["ai"]["viec"] = kq
    return kq

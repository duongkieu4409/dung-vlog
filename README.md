# Dựng vlog

Bộ máy tự dựng vlog từ nhiều video quay thô: đo hình và tiếng, chép lời bằng Whisper, đề xuất chỗ cắt kèm lý do, rồi cắt ghép bằng FFmpeg.

## Chạy trên máy

Cần Python 3, FFmpeg và các thư viện trong `requirements.txt`.

- Mở web: `python3 may_chu.py` rồi vào http://localhost:3458
- Chạy bằng lệnh: `python3 chay.py thu-muc-video --ra vlog.mp4`
- Tự kiểm tra bằng video giả lập: `python3 thu_tu_dong.py`

## Các file

- `phan_tich.py`: đo sáng, nét, rung, chuyển động, độ to, chép lời từng từ, chia cảnh.
- `de_xuat.py`: đề xuất giữ, cắt hoặc rút từng cảnh. Không chắc thì giữ.
- `dung.py`: cắt từ video gốc, che chỗ cắt, lọc ồn, phụ đề, nhạc nền, xuất 1080p.
- `may_chu.py`, `giao_dien.html`: web chạy trên máy để gửi video, duyệt cảnh, dựng và tải về.

## Riêng tư

Video, ảnh và âm thanh chỉ được xử lý trên máy đang chạy. Chỉ khi bật tuỳ chọn "AI đọc lời chép" thì phần chữ của lời nói mới được gửi tới Gemini. File xuất ra đã xoá thông tin máy quay và toạ độ.

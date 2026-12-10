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

## Web dựng vlog (thư mục `web/`)

Web Next.js 15 để dùng trên điện thoại: chọn video trong Google Drive, máy xử lý tự phân tích, bạn duyệt cảnh rồi dựng ra hai bản 16:9 và 9:16.

Bốn phần:

- `web/`: giao diện và các hàm trung gian (đăng nhập, đọc Drive, gọi máy xử lý). Chạy trên Vercel.
- `tho.py`: thợ xử lý. Mỗi lệnh là một việc nhỏ nên nhiều thợ chạy cùng lúc: mỗi video một thợ phân tích, mỗi khung một thợ dựng.
- `.github/workflows/vlog.yml`: chạy các thợ trên GitHub Actions, mỗi thợ một máy. Web chỉ gửi một mã việc ngẫu nhiên.
- `kho.py` và `web/src/lib/vlog/kho.ts`: kho lưu, có hai loại cùng cách gọi là Google Drive và thư mục trên máy.

Thử trên máy (đăng nhập `thu` / `thu`):

```bash
cd web && npm install
VLOG_KHO_THU_MUC=/duong/dan/kho-thu npx next dev -p 3459
```

Bỏ vài video vào `kho-thu/Video gốc/` rồi mở http://localhost:3459.

Chạy thật cần các biến trong `web/.env.example` (đặt ở Vercel) và các secret cùng tên `GDRIVE_*`, `GEMINI_API_KEY` ở repo này.

### Ghép vào web Edit Video sau này

Phần vlog nằm gọn trong bốn thư mục, cùng phiên bản Next.js, Tailwind, font và bộ màu với web Edit Video:

1. Chép `web/src/app/vlog` → `src/app/vlog`, `web/src/app/api/vlog` → `src/app/api/vlog`, `web/src/lib/vlog` → `src/lib/vlog`.
2. `web/src/components/vlog/PillTabs.tsx` và `StepLine.tsx` là bản sao của `src/components/lucian/`: đổi import sang bản có sẵn, bỏ bản sao.
3. Chép phần "Dựng vlog" ở cuối `web/src/app/vlog/vlog.css` vào `lucian.css` (phần trên của file đã có sẵn ở đó).
4. Bỏ `web/src/middleware.ts`, `lib/vlog/phien.ts`, `lib/vlog/xac-thuc.ts`, trang `vlog/dang-nhap` và đường `api/vlog/dang-nhap`: web Edit Video đã có đăng nhập Supabase che mọi trang.
5. Thêm mục "Dựng vlog" vào `src/lib/nav.ts`, thay `vlog/layout.tsx` bằng khung chung.
6. Thợ xử lý giữ nguyên ở repo này. Web gọi nó qua `VLOG_GITHUB_TOKEN`.

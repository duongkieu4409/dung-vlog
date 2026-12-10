import Link from "next/link";

export const metadata = { title: "Dựng vlog", description: "Web riêng của một gia đình, dựng vlog từ video quay bằng điện thoại lưu trong Google Drive." };

// Trang giới thiệu công khai. Google yêu cầu ứng dụng dùng Drive phải có trang này và trang chính sách riêng tư.
export default function Trang() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-xl flex-col gap-5 px-5 py-12 text-[15px] leading-relaxed">
      <h1 className="text-3xl font-bold">Dựng vlog</h1>
      <p>Đây là web riêng của một gia đình. Web lấy video quay bằng điện thoại trong Google Drive của chủ web và dựng thành vlog.</p>
      <ul className="list-disc space-y-2 pl-5 text-muted">
        <li>Đọc video trong thư mục "Video gốc" và nhạc trong thư mục "Nhạc nền" của Drive.</li>
        <li>Tìm cảnh rung, mờ, quá tối, đoạn im lặng và đề xuất cắt. Chủ web duyệt từng cảnh trước khi dựng.</li>
        <li>Chép lời nói thành phụ đề tiếng Việt.</li>
        <li>Xuất hai bản 16:9 và 9:16, lưu vào thư mục "Vlog web" trong chính Drive đó.</li>
      </ul>
      <p className="text-muted">Web chỉ có một tài khoản và không mở đăng ký.</p>
      <div className="mt-2 flex flex-wrap gap-3">
        <Link href="/vlog" className="rounded-xl bg-brand px-5 py-3 font-semibold text-white">Đăng nhập</Link>
        <Link href="/rieng-tu" className="rounded-xl px-5 py-3 font-semibold ring-1 ring-line">Chính sách riêng tư</Link>
      </div>
    </main>
  );
}

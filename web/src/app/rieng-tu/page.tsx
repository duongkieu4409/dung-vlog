import Link from "next/link";

export const metadata = { title: "Chính sách riêng tư · Dựng vlog" };

const MUC: [string, string[]][] = [
  ["Ai dùng web này", [
    "Web có một người dùng là chủ web. Web không mở đăng ký và không nhận dữ liệu của ai khác.",
  ]],
  ["Web đọc và ghi gì trong Google Drive", [
    "Web xin quyền truy cập Google Drive của chủ web để làm ba việc: đọc video trong thư mục \"Video gốc\", đọc nhạc trong thư mục \"Nhạc nền\", và ghi kết quả vào thư mục \"Vlog web\".",
    "Web không sửa, không xoá video gốc. Web không đọc file nằm ngoài ba thư mục trên.",
  ]],
  ["Dữ liệu được xử lý ở đâu", [
    "Video được tải về một máy tạm của GitHub Actions để phân tích và dựng. Máy tạm bị xoá khi chạy xong, video không lưu lại ở đó.",
    "Kết quả (bản xem thử, bảng cảnh, vlog) chỉ lưu trong Google Drive của chủ web. Vlog và bản xem thử tự xoá sau 72 giờ.",
    "Web không có cơ sở dữ liệu riêng và không lưu video ở máy chủ web.",
  ]],
  ["Dữ liệu gửi cho bên thứ ba", [
    "Khi chủ web bật \"Dùng AI\", khung hình thu nhỏ của từng cảnh và lời chép được gửi tới Gemini API của Google để xếp loại cảnh, sửa phụ đề, gợi ý tiêu đề và chọn ảnh bìa. Tắt tuỳ chọn này thì không có gì được gửi.",
    "Ngoài trường hợp trên, web không gửi, không bán, không chia sẻ dữ liệu cho ai.",
    "Dữ liệu lấy từ Google Drive không dùng để quảng cáo và không dùng để huấn luyện mô hình AI. Web tuân theo Chính sách dữ liệu người dùng của Google API Services, gồm cả yêu cầu Sử dụng hạn chế (Limited Use).",
  ]],
  ["Cookie", [
    "Web dùng một cookie để giữ phiên đăng nhập. Web không dùng cookie theo dõi hay công cụ đo lường.",
  ]],
  ["Thu hồi quyền và xoá dữ liệu", [
    "Chủ web thu hồi quyền truy cập Drive bất cứ lúc nào tại myaccount.google.com/permissions.",
    "Xoá thư mục \"Vlog web\" trong Drive là xoá toàn bộ dữ liệu web đã tạo.",
  ]],
  ["Liên hệ", [
    "Liên hệ qua địa chỉ email hỗ trợ hiện trên màn hình xin quyền của Google.",
  ]],
];

export default function Trang() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-xl flex-col gap-6 px-5 py-12 text-[15px] leading-relaxed">
      <h1 className="text-3xl font-bold">Chính sách riêng tư</h1>
      <p className="text-sm text-muted">Áp dụng cho web Dựng vlog tại dung-vlog.vercel.app. Cập nhật ngày 11/12/2026.</p>
      {MUC.map(([ten, doan]) => (
        <section key={ten} className="flex flex-col gap-2">
          <h2 className="text-lg font-semibold">{ten}</h2>
          {doan.map((d) => <p key={d} className="text-muted">{d}</p>)}
        </section>
      ))}
      <Link href="/" className="font-semibold underline">Về trang giới thiệu</Link>
    </main>
  );
}
